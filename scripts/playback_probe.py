# -*- coding: utf-8 -*-
"""播放抽样 + 分辨率检测（合并版）。

合并原因：
  原 playback_sample.py 和 detect_resolution.py 各自独立抽样，
  都要走 list → detail → m3u8 → 首片 这条链路，请求重复一半。
  实测两者合计占一轮耗时的 62%（206s + 112s）。

合并后：
  一次抽样同时产出两���结果，共用 list/detail/m3u8/首片的请求。
  抽样池也可以合并 —— 播放抽样想覆盖「能播的源」，分辨率检测想覆盖
  「所有有 m3u8 的源」，合并后用一个池子，各取所需。

输出：
  config/playback-sample.json   播放链路 + 持续播放测速
  config/resolution-map.json    分辨率与画面方向
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import random
import re
import ssl
import subprocess
import sys
import threading
import time

try:
    from progress_heartbeat import begin as _hb_begin
except Exception:  # 心跳缺失不影响主流程
    def _hb_begin(*a, **kw):
        return None
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OUT_PB = os.path.join(ROOT, "config", "playback-sample.json")
OUT_RES = os.path.join(ROOT, "config", "resolution-map.json")
DATA_DIR = os.path.join(ROOT, "data")
# 详细过程日志（2026-12-03）：PB_VERBOSE=1 时自动落盘，路径由 main() 里设置
_LOG_FH = None


def log(msg, verbose_only=False):
    """打印过程信息；若已开启日志文件，同时写入。

    verbose_only=True 的内容只在 PB_VERBOSE=1 时输出（避免日常刷屏）。
    """
    if verbose_only and os.environ.get("PB_VERBOSE", "0") not in ("1", "true", "True"):
        return
    print(msg, flush=True)
    if _LOG_FH is not None:
        try:
            _LOG_FH.write(msg + "\n")
            _LOG_FH.flush()
        except (OSError, ValueError):
            pass


def open_log():
    """PB_VERBOSE=1 时打开详细日志文件，返回路径。"""
    global _LOG_FH
    os.makedirs(DATA_DIR, exist_ok=True)
    cleanup_logs()          # 先清理旧日志，保留最近 N 个
    path = os.path.join(DATA_DIR, "playback-%s.log" % time.strftime("%Y%m%d-%H%M%S"))
    try:
        _LOG_FH = open(path, "w", encoding="utf-8", newline="\n")
        return path
    except OSError:
        _LOG_FH = None
        return None


def cleanup_logs(keep=None):
    """清理 playback-*.log，保留最近 N 个（默认 PB_LOG_KEEP=10）。"""
    keep = keep if keep is not None else int(os.environ.get("PB_LOG_KEEP", "10"))
    try:
        logs = sorted(f for f in os.listdir(DATA_DIR)
                      if f.startswith("playback-") and f.endswith(".log"))
    except OSError:
        return 0
    removed = 0
    for f in logs[:-keep] if len(logs) > keep else []:
        try:
            os.remove(os.path.join(DATA_DIR, f))
            removed += 1
        except OSError:
            pass
    return removed


def close_log():
    global _LOG_FH
    if _LOG_FH is not None:
        try:
            _LOG_FH.close()
        except OSError:
            pass
        _LOG_FH = None

sys.path.insert(0, HERE)
from playback_verify import sniff, extract_m3u8  # noqa: E402

# 2026-12-03 重大修正：探测 UA 必须模拟真实播放器。
# 实测猫眼源（play.maoyanplay.top）按 UA 分流：
#   · 无 UA / 爬虫类 UA  → 返回 116 字节 master playlist，
#                          指向 709kb 子目录，1407 分片 / 2841 秒（真正的剧集）
#   · okhttp/3.15（MisaTV、TVBox 用的正是这个）→ 返回 184 字节 playlist，
#                          只有 4 个分片 / 22 秒（假内容，且所有剧集共用）
#   · 浏览器 UA          → 直接断开连接
# 用浏览器 UA 做探测等于「看到源站给检测方的诱饵」，永远抓不到用户实际
# 遇到的假内容。因此主用播放器 UA，与 MisaTV/TVBox 行为一致。
#
# 2026-12-03 核验（问题 26）：单一 okhttp UA 会被部分源直接拒绝。
# 实测 jyzyapi.com（金鹰系）：
#   · okhttp/3.15 / okhttp/3.12.13 / 无 UA → HTTP 403
#   · Mozilla/5.0（带不带 Referer）        → HTTP 200
# 而金鹰系在普通档占了 8 条（库去重后），全部无播放判定 —— 就是这个原因。
# 解法：**主用 okhttp（能发现投毒），403 时回退 Mozilla（至少拿到数据）**。
# 两种视角都覆盖，不用二选一。
# 2026-12-04：统一网络出口（必须直连，否则会读系统代理从东京出去）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

PLAYER_UA = os.environ.get("PB_UA", "okhttp/3.15")
UA = {"User-Agent": PLAYER_UA, "Connection": "close"}
# 回退 UA：部分源拒绝 okhttp 类
BROWSER_UA = os.environ.get(
    "PB_UA_FALLBACK",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
UA_FALLBACK = {"User-Agent": BROWSER_UA, "Connection": "close"}
# 分流检测用的第二个 UA（不带 UA，源站常给「干净版」）
UA_PLAIN = {"Connection": "close"}

TIMEOUT = int(os.environ.get("PB_TIMEOUT", "8"))
CAP = 2 * 1024 * 1024


def normalize_api(api):
    """规范化 API 用于比对：去掉协议/查询串/末尾斜杠，小写。

    与 probe_sources.normalize_api 口径保持一致（两份实现是有意的：
    playback_probe 不 import probe_sources，避免循环依赖与启动开销）。
    2026-12-03 核验：P1 清理逻辑需要按 api 匹配 status，此处补上。
    """
    s = str(api or "").strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = s.split("?", 1)[0]
    return s.rstrip("/")


# ---- 同域名请求级限流（2026-12-04 问题 45）----
# 实测证据：
#   · 单独测「量子资源」→ list 200 / detail 200 / 拿到播放地址，完全正常
#   · 批量跑 6-10 个源 → 大量 404/403/timeout
#   · 单源 full 模式要发 60-90 个请求（list+detail+m3u8+首片+轮询采样+AES+解码+分片）
#   · 64 源 × 75 ≈ 4800 请求挤在 43 分钟里，是突发式的
# 根因：原有的 HOST_DELAY 是「同域名多个源之间」的间隔，
# 不是「同域名每个请求」的间隔 —— 一个源内部连发 60 个请求时毫无节流。
#
# 解法：按域名的令牌桶。每个 host 独立计数，互不影响；
# 令牌不足时只睡这个请求需要的时间，不阻塞别的域名。
PB_RATE = float(os.environ.get("PB_RATE", "2.0"))      # 每秒补充令牌
PB_BURST = int(os.environ.get("PB_BURST", "5"))        # 桶容量


class HostRateLimiter:
    """同域名令牌桶：每个 host 每秒最多 PB_RATE 个请求，允许 PB_BURST 的突发。"""

    def __init__(self, rate=None, burst=None):
        self.rate = PB_RATE if rate is None else rate
        self.burst = PB_BURST if burst is None else burst
        self._state = {}          # host -> [tokens, last_ts]
        self._lock = threading.Lock()
        self.waited_ms = 0        # 统计：累计等待时间

    def acquire(self, host):
        """取一个令牌；不足则等待。返回实际等待秒数。"""
        if self.rate <= 0:
            return 0.0
        now = time.monotonic()
        with self._lock:
            tok, ts = self._state.get(host, (float(self.burst), now))
            tok = min(float(self.burst), tok + (now - ts) * self.rate)
            if tok >= 1.0:
                self._state[host] = [tok - 1.0, now]
                return 0.0
            # 令牌不足：算出需要等多久，先记账再释放锁
            need = (1.0 - tok) / self.rate
            self._state[host] = [0.0, now + need]
            self.waited_ms += int(need * 1000)
        time.sleep(need)
        return need


LIMITER = HostRateLimiter()


class AdaptiveBackoff:
    """自适应降速：遇到 403/429 就把该域名的间隔翻倍，成功则缓慢恢复。

    固定重试（3s/6s）不知道源站的真实限制 —— 被限流的域名会被反复撞墙。
    这里按域名维护一个惩罚倍数：撞墙翻倍（最多 8x），成功乘 0.9 缓慢回落。
    """

    def __init__(self):
        self._penalty = {}
        self._lock = threading.Lock()

    def penalty(self, host):
        with self._lock:
            return self._penalty.get(host, 1.0)

    def on_block(self, host):
        with self._lock:
            self._penalty[host] = min(8.0, self._penalty.get(host, 1.0) * 2)

    def on_success(self, host):
        with self._lock:
            p = self._penalty.get(host, 1.0)
            if p > 1.0:
                self._penalty[host] = max(1.0, p * 0.9)


BACKOFF = AdaptiveBackoff()


def host_of_url(url):
    try:
        return (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


# m3u8 读取上限：2026-12-03 实测猫眼「午夜规则」一集有 1407 个分片，
# playlist 体积 79KB，旧的 64KB 上限会截断 —— 只读到前 4 个分片，
# 总时长被算成 21.5 秒（实际 2841 秒），误判成「假播放地址」。
M3U8_CAP = 512 * 1024
SAMPLE_N = int(os.environ.get("PB_SAMPLE_N", "12"))
PLAY_SECONDS = int(os.environ.get("PB_PLAY_SECONDS", "8"))
# 每个源测几条片源：
#   1 = 只测第一条（最快，但单样本不可靠）
#   2 = 测前两条取最差（日常默认：比 1 可靠，比 3 省 1/3 时间）
#   3 = 测前三条取最差（周度细测用）
# 参考豆包 probe_play_multi.py 与 yingsu（每接口测 5 个链接算平均）。
PLAYS = int(os.environ.get("PB_PLAYS", "3"))
GAP = float(os.environ.get("PB_GAP", "2"))
WARMUP = float(os.environ.get("PB_WARMUP", "3"))
# 列表请求重试次数（2026-12-03 问题 22：限流导致 63% 源无播放判定）
PLAY_LIST_RETRIES = int(os.environ.get("PB_LIST_RETRIES", "3"))

# ---- 请求量分级（2026-12-03 核验问题 37）----
# 实测 `probe_source` 单源要发 50+ 请求：
#   list 1 + detail 3（3部剧）+ m3u8 3 + 首片 3 + 轮询采样 15（3剧×5次）
#   + AES key 2 + ffmpeg 2 + 持续播放几十个分片
# 全量 107 源 = 5000+ 请求，必然触发源站限流（实测批量跑时大量 404/403/timeout，
# 而单独测同一个源却完全正常）。
#
# 三档模式：
#   quick    快检：1 list + 1 detail + 1 m3u8 + 1 分片 ≈ 5 请求
#            用于每日轮换复检（只要知道"还活着吗"，不需要完整测速）
#   standard 标准：3 部剧但跳过轮询/AES/解码 ≈ 20 请求（新源默认）
#   full     全量：当前完整检测 ≈ 50+ 请求（每周全量）
PB_MODE = os.environ.get("PB_MODE", "standard").lower()
MODE_PLAYS = {"ping": 1, "quick": 1, "standard": 3, "full": 3}
# 各模式下是否启用重检测
MODE_ROTATION = {"ping": False, "quick": False, "standard": False, "full": True}
MODE_AES = {"ping": False, "quick": False, "standard": True, "full": True}
MODE_DECODE = {"ping": False, "quick": False, "standard": True, "full": True}
# 单源请求预算（软上限，超过后跳过非必需步骤）
MODE_BUDGET = {"ping": 5, "quick": 8, "standard": 30, "full": 200}


class _ReqCounter:
    """轻量请求计数器（每源重置），用于请求预算控制。"""

    def __init__(self):
        self.n = 0

    def inc(self):
        self.n += 1
        return self.n

    def over(self, limit):
        return self.n > limit


REQ = _ReqCounter()
# 同一部剧重复测几轮（2026-12-03 最终口径）
# 改为「3 部不同剧 × 各 1 轮」后，同一部剧不再重复测：
#   · 豆包实测同剧不同分钟差 1.8 倍，但那是「同一条链路」的抖动；
#   · 用户实际点开的是不同剧，跨剧覆盖比同剧复测更有价值；
#   · 豆包原话：「严格要求应该是 3 个不同剧 × 各播 8 秒，取最差」。
# 需要同剧复测时设 PB_ROUNDS=2/3。
PLAY_ROUNDS = int(os.environ.get("PB_ROUNDS", "1"))
# 轮与轮之间的间隔（秒）
PLAY_ROUND_GAP = float(os.environ.get("PB_ROUND_GAP", "1.5"))

# 分辨率门槛（kbps）：≤480P 600 / 720P 1200 / 1080P 2500
THR_BY_RES = {"480": 600, "720": 1200, "1080": 2500}
DEFAULT_THR = 800   # 无分辨率时用默认门槛（对齐豆包严谨档的 else 800）

# ---- P0（2026-12-03）：首片 TTFB + AES key 检查 ----
# 依据《测速方法评估与优化建议》：脚本测「能不能拉到」，用户要「几秒出画面」，
# 两者不等价。TTFB（首字节到达时间）比 min_kbps 更贴近真实起播体验。
# 门槛按真播放器 initialize 实测标定：
TTFB_FAST = int(os.environ.get("PB_TTFB_FAST", "800"))      # ≤800ms  快
TTFB_OK = int(os.environ.get("PB_TTFB_OK", "2500"))         # ≤2500ms 正常
TTFB_SLOW = int(os.environ.get("PB_TTFB_SLOW", "5000"))     # ≤5000ms 偏慢
# 是否检查 AES-128 key 可达性（key 拿不到时播放器必失败，但脚本会照常算码率）
CHECK_AES_KEY = os.environ.get("PB_CHECK_AES", "1") not in ("0", "false", "False")
# 是否用 ffmpeg 做解码试跑（能抓到「能拉到但解不了」的源）
FFMPEG_BIN = os.environ.get("PB_FFMPEG") or os.path.join(
    ROOT, "tools", "ffmpeg", "bin", "ffmpeg.exe")
CHECK_DECODE = os.environ.get("PB_CHECK_DECODE", "1") not in ("0", "false", "False")
DECODE_SECONDS = int(os.environ.get("PB_DECODE_SECONDS", "3"))


def ttfb_grade(ms):
    """TTFB 分级：fast / ok / slow / very_slow。"""
    if ms <= 0:
        return "unknown"
    if ms <= TTFB_FAST:
        return "fast"
    if ms <= TTFB_OK:
        return "ok"
    if ms <= TTFB_SLOW:
        return "slow"
    return "very_slow"


def fetch_ttfb(url, read_bytes=65536, timeout=None):
    """下载 url 并测首字节时间（TTFB）+ 总耗时。

    返回 {"ttfb_ms": int, "total_ms": int, "bytes": int} 或 None。
    """
    req = urllib.request.Request(url, headers=UA)
    t0 = time.monotonic()
    try:
        with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
            t_first = time.monotonic()
            data = r.read(read_bytes)
    except Exception:  # noqa: BLE001
        return None
    t_end = time.monotonic()
    return {
        "ttfb_ms": int((t_first - t0) * 1000),
        "total_ms": int((t_end - t0) * 1000),
        "bytes": len(data),
    }


def check_aes_key(m3u8_url, text, timeout=None):
    """检查 playlist 里声明的 AES-128 key 是否可达。

    返回 None（无加密）或 dict：
      {"status": "ok"/"missing"/"error", "url": ..., "note": ...}
    key 拿不到时播放器必然失败，必须在判定里体现。
    """
    if not CHECK_AES_KEY:
        return None
    m = re.search(r'#EXT-X-KEY:[^\n]*METHOD=AES-128[^\n]*URI="([^"]+)"', text)
    if not m:
        return None
    key_url = urllib.parse.urljoin(m3u8_url, m.group(1))
    try:
        req = urllib.request.Request(key_url, headers=UA)
        with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
            data = r.read(64)
        # 合法 AES key 应为 16 字节
        if len(data) == 16:
            return {"status": "ok", "url": key_url, "note": ""}
        return {"status": "error", "url": key_url,
                "note": "key 长度异常 %d 字节" % len(data)}
    except Exception as e:  # noqa: BLE001
        return {"status": "missing", "url": key_url,
                "note": "key 不可达：%s" % str(e)[:40]}


def check_decode(m3u8_url, m3u8_text="", timeout=None):
    """用 ffmpeg 做一次真实解码尝试。

    2026-12-03 两次修正：
    ① 豆包实测指出「ffmpeg 读不了 https」是误判 —— 真实原因是
       这个 build 走 libcurl 后端时没有 TLS 能力（报 0x8009030e/0x80090328），
       默认 schannel 路径是正常的。所以**先试直读**，不要预设失败。
    ② 报文显示本机沙箱环境下直读确实报 0x8009030e（可能与凭据访问受限有关），
       因此直读失败后**回退本地化**：用 urllib 下载 m3u8 + 前 3 个分片，
       再用 ffmpeg 解码本地文件。两条路都试过才算真的解不了。

    加密流不再无条件跳过：豆包实测 ffmpeg 会自己读 #EXT-X-KEY 拉 key 解密。
    只有 key 拿不到（防盗链）才跳过，并标记 key_locked。

    返回 None（未启用/无 ffmpeg）或 dict：
      {"ok": bool, "note": str, "mode": "direct"/"local"}
    """
    if not CHECK_DECODE or not os.path.exists(FFMPEG_BIN):
        return None

    # ---- 路径 A：直读（省去下载与落盘，最接近播放器真实行为）----
    if os.environ.get("PB_DECODE_DIRECT", "1") not in ("0", "false", "False"):
        cmd = [FFMPEG_BIN, "-v", "error", "-i", m3u8_url,
               "-t", str(DECODE_SECONDS), "-f", "null", "NUL"]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace",
                               timeout=int(timeout or 60))
        except Exception:  # noqa: BLE001
            p = None
        if p is not None:
            err = (p.stderr or "").strip()
            if p.returncode == 0 and not err:
                return {"ok": True, "note": "", "mode": "direct"}
            # 只是本机 TLS 能力问题 → 不算源的错，转本地化
            if "0x8009030" in err or "0x8009032" in err:
                pass
            elif "EXT-X-KEY" in m3u8_text and ("403" in err or "404" in err):
                return {"ok": False, "note": "key_locked（key 被防盗链挡住）",
                        "mode": "direct"}
            elif err:
                # 明确的解码类错误：直接下结论，不再浪费一次下载
                first = err.splitlines()[0][:80]
                if ("Invalid data" in first or "unsupported" in first
                        or "moov atom" in first or "codec" in first.lower()):
                    return {"ok": False, "note": first, "mode": "direct"}

    import uuid

    # 2026-12-03 修复（验证时发现的误伤）：
    # 本地化路径把分片原样拼接，**没有解密能力**。
    # 加密流拼接后 ffmpeg 必然报 Invalid data —— 实测「★360m3u8」因此被
    # 判「解码失败」，但它是正常加密流，播放器能放。
    # 本地化不做解密，所以加密流在此路径无法判定解码能力 → 返回 None（未知），
    # 不返回 False。AES key 可达性已由 check_aes_key 单独检查。
    if "#EXT-X-KEY:METHOD=AES-128" in m3u8_text:
        return None

    # 临时目录必须放在项目 data/ 下：系统 %TEMP% 在 C 盘且受沙箱限制，
    # 实测 mkdtemp() 默认路径会 Permission denied（2026-12-03）。
    # 用 uuid 保证并发（5 线程）下目录不冲突。
    dec_root = os.path.join(DATA_DIR, "_decode_tmp")
    try:
        os.makedirs(dec_root, exist_ok=True)
    except OSError:
        return None
    tmpdir = None
    try:
        tmpdir = os.path.join(dec_root, uuid.uuid4().hex[:12])
        os.makedirs(tmpdir, exist_ok=True)
        # 1) 取 m3u8（可能嵌一层），定位真实分片
        try:
            mbody, _ = get(m3u8_url, cap=M3U8_CAP)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "note": "取 m3u8 失败：%s" % str(e)[:40]}
        text = mbody.decode("utf-8", "replace")
        real_url, real_text, segs = resolve_m3u8(m3u8_url, text)
        if not segs:
            return {"ok": False, "note": "无分片可解码"}
        # 2) 下载前 3 个分片
        files = []
        for i, rel in enumerate(segs[:3]):
            su = rel if rel.startswith("http") else urllib.parse.urljoin(real_url, rel)
            try:
                data, _ = get(su)
            except Exception:  # noqa: BLE001
                continue
            fp = os.path.join(tmpdir, "s%02d.ts" % i)
            with open(fp, "wb") as f:
                f.write(data)
            files.append(fp)
        if not files:
            return {"ok": False, "note": "分片下载失败", "mode": "local"}
        # 3) ffmpeg 解码本地分片
        # 2026-12-03 修复：concat 列表里写 Windows 路径含中文/空格时
        # ffmpeg 报 "Impossible to open"（safe=0 也救不了，编码问题）。
        # 改为把分片按序号拼成一个文件直接喂 ffmpeg —— TS 流本身就是
        # 可拼接的，不需要 concat 协议，也就没有路径解析问题。
        merged = os.path.join(tmpdir, "all.ts")
        try:
            with open(merged, "wb") as out:
                for fp in files:
                    with open(fp, "rb") as src:
                        out.write(src.read())
        except OSError as e:  # noqa: BLE001
            return {"ok": False, "note": "合并分片失败：%s" % str(e)[:40],
                    "mode": "local"}
        cmd = [FFMPEG_BIN, "-v", "error", "-i", merged,
               "-t", str(DECODE_SECONDS), "-f", "null", "NUL"]
        p = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=int(timeout or 60))
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "note": "解码检查异常：%s" % str(e)[:40]}
    finally:
        # Windows 上 ffmpeg 释放文件句柄有延迟，rmtree 默认会抛 PermissionError。
        # ignore_errors=True 保证清理失败不影响结果；残留目录下次自动覆盖。
        try:
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass

    err = (p.stderr or "").strip()
    if p.returncode == 0 and not err:
        return {"ok": True, "note": "", "mode": "local"}
    first = err.splitlines()[0][:80] if err else "exit=%d" % p.returncode
    return {"ok": False, "note": first, "mode": "local"}



def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def get(url, cap=CAP, timeout=None, ua=None, allow_ua_fallback=True,
        allow_referer_fallback=True):
    """GET 并返回 (body, content_type)。

    2026-12-03：证书过期是播放探测失败的主因之一。
    实测 play.maoyanplay.top 证书早已过期（MisaTV 日志同样记录
    CERTIFICATE_VERIFY_FAILED，它用「兼容模式重试」绕过）。
    播放探测只读 m3u8/分片做质量判定，不传输敏感数据，
    因此证书校验失败时用无校验上下文重试一次 —— 与主流播放器行为一致。
    设 PB_STRICT_TLS=1 可关闭此降级（严格校验）。

    2026-12-03 核验（问题 26）：403 时回退浏览器 UA。
    实测 jyzyapi.com（金鹰系）对 okhttp/3.15 和 TVBox 的 okhttp/3.12.13
    都返回 403，只有 Mozilla/5.0 能拿到 200。
    主用 okhttp 是为了发现「给播放器返回假内容」的投毒；
    但被拒绝时至少要能拿到数据，所以 403 时用浏览器 UA 再试一次。
    回退成功时在 content_type 前缀标 "ua-fallback|"，便于统计。
    """
    hdrs = ua if ua is not None else UA
    req = urllib.request.Request(url, headers=hdrs)
    REQ.inc()          # 2026-12-03 问题 37：计入单源请求预算
    _host = host_of_url(url)

    def _read(reqobj, ctx=None):
        # 2026-12-04 问题 45：请求级限流 —— 同域名令牌桶 + 自适应降速。
        # 令牌桶保证不突发；惩罚倍数保证被限流过的域名自动放慢。
        if _host:
            LIMITER.acquire(_host)
            pen = BACKOFF.penalty(_host)
            if pen > 1.0:
                time.sleep(min(3.0, 0.2 * (pen - 1.0)))
        try:
            if ctx is None:
                with net.open_direct(reqobj, timeout=timeout or TIMEOUT) as r:
                    out = (r.read(cap), (r.headers.get("Content-Type") or "").lower())
            else:
                with net.open_direct(reqobj, timeout=timeout or TIMEOUT, lenient_tls=True) as r:
                    out = (r.read(cap), (r.headers.get("Content-Type") or "").lower())
            if _host:
                BACKOFF.on_success(_host)
            return out
        except urllib.error.HTTPError as e:
            if _host and e.code in (403, 429):
                BACKOFF.on_block(_host)
            raise

    try:
        return _read(req)
    except urllib.error.HTTPError as e:
        # 403/401：源站拒绝当前 UA → 回退浏览器 UA
        if (e.code in (401, 403) and allow_ua_fallback and ua is None
                and os.environ.get("PB_UA_FALLBACK_ON", "1")
                not in ("0", "false", "False")):
            try:
                body, ctype = _read(urllib.request.Request(url, headers=UA_FALLBACK))
                return body, "ua-fallback|" + ctype
            except Exception:  # noqa: BLE001
                pass
            # 2026-12-04：UA 回退也失败 → 再试 Referer 防盗链。
            # 实测 api.apibdzy.com（百度云/百度资源系）：
            #   list 200（拿到 total=49920）、detail 200（拿到 335 个播放地址），
            #   但 m3u8 域名 b2.bdzybf22.com 对裸请求返回 403。
            # 这是典型防盗链：播放地址能拿到，只允许从指定页面发起请求。
            # 带上与 m3u8 同域的 Referer 再试一次（多数防盗链只校验同域来源）。
            if e.code == 403 and allow_referer_fallback:
                try:
                    hdrs2 = dict(UA_FALLBACK)
                    hdrs2["Referer"] = "https://%s/" % _host if _host else "https:///"
                    body, ctype = _read(urllib.request.Request(url, headers=hdrs2))
                    return body, "referer-fallback|" + ctype
                except Exception:  # noqa: BLE001
                    pass
        raise
    except urllib.error.URLError as e:
        reason = str(getattr(e, "reason", e))
        if "CERTIFICATE_VERIFY_FAILED" not in reason:
            raise
        if os.environ.get("PB_STRICT_TLS", "0") in ("1", "true", "True"):
            raise
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return _read(req, ctx)


def all_m3u8(play, limit=3):
    urls = re.findall(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", str(play or ""))
    out, seen = [], set()
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
        if len(out) >= limit:
            break
    return out


def resolve_m3u8(m3u8, text, depth=0):
    """递归解析 M3U8：master playlist 里的子 playlist 要再钻一层（P2）。

    借鉴 yingsu 的 parseM3u8：很多源给出的是 master.m3u8，
    里面列出各清晰度的子 playlist（.m3u8），真正的分片在子 playlist 里。
    只解析一层会拿不到分片，误判成「无分片」。

    2026-12-03 修复：旧版返回的第三个元素（分片列表）永远是 [] ——
    递归基线 `return m3u8, text, []` 导致所有层的分片都被丢弃，
    调用方 `if real_segs:` 判断失效，segs_of 拿到的还是 master 层文本，
    用 master 的 base 拼分片 URL → 大量 404（实测 57 个源因此误判失败）。
    现在正确返回最深层的文本，分片由调用方用 segs_of() 提取。

    返回 (最终 m3u8 地址, 对应文本, 分片相对路径列表)。
    最多钻 3 层，避免无限递归。
    """
    if depth >= 3:
        return m3u8, text, segs_of(text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    has_stream_inf = any(l.startswith("#EXT-X-STREAM-INF") for l in lines)
    if not has_stream_inf:
        return m3u8, text, segs_of(text)
    # 找出 master 里的子 playlist 地址（STREAM-INF 后第一个非注释行）
    children = []
    for i, l in enumerate(lines):
        if not l.startswith("#EXT-X-STREAM-INF"):
            continue
        for nxt in lines[i + 1:]:
            if nxt.startswith("#"):
                continue
            if nxt.lower().endswith(".m3u8") or ".m3u8" in nxt.lower():
                children.append(nxt)
            break
    if not children:
        return m3u8, text, segs_of(text)
    # 取第一个子 playlist 继续钻
    child = children[0]
    if not child.startswith("http"):
        child = urllib.parse.urljoin(m3u8, child)
    try:
        body, _ = get(child, cap=M3U8_CAP)
    except Exception:  # noqa: BLE001
        return m3u8, text, segs_of(text)
    child_text = body.decode("utf-8", "replace")
    return resolve_m3u8(child, child_text, depth + 1)


def segs_of(text):
    """从 m3u8 文本取分片地址（非注释行）。"""
    return [l.strip() for l in text.splitlines()
            if l.strip() and not l.startswith("#")]


# ---- 时长检测（2026-12-03 新增，依据猫眼源实测）----
# 发现：猫眼源的「午夜规则」（泰国剧，更新至第07集）m3u8 只有 4 个分片、
# 总时长 21.5 秒。正常剧集单集 40-60 分钟，22 秒是用短片段冒充正片。
# 但短剧/预告片本身就是短的，不能一刀切，因此分级判定：

# 短内容分类关键词：出现这些分类的源不惩罚
SHORT_CONTENT_CATS = ("短剧", "预告", "花絮", "片花", "解说", "漫剧", "AI漫剧")

# 时长门槛（秒）
DUR_SHORT_OK = int(os.environ.get("PB_DUR_SHORT_OK", "120"))    # 短剧：≥120s 算正常
DUR_LONG_MIN = int(os.environ.get("PB_DUR_LONG_MIN", "300"))    # 长剧：≥300s 才算正常


def m3u8_duration(text):
    """累加 m3u8 里所有 #EXTINF 的时长（秒）。取不到返回 0。"""
    total = 0.0
    for m in re.finditer(r"#EXTINF:\s*([\d.]+)", text):
        try:
            total += float(m.group(1))
        except ValueError:
            continue
    return total


def dur_verdict(seconds, is_short_content=False):
    """按时长判定是否可疑。返回 (是否可疑, 说明)。

    · 短剧/预告片源：≥120s 正常
    · 其他源：≥300s 正常
    · 时长 0（解析不到）→ 不判可疑（可能不是标准 EXTINF，不能冤枉）
    """
    if seconds <= 0:
        return False, ""
    if is_short_content:
        if seconds < DUR_SHORT_OK:
            return True, "短剧源但单集仅 %ds（< %ds）" % (seconds, DUR_SHORT_OK)
        return False, "短内容 %ds" % seconds
    if seconds < DUR_LONG_MIN:
        return True, "单集仅 %ds（< %ds，疑似假播放地址）" % (seconds, DUR_LONG_MIN)
    return False, "时长 %ds" % seconds


def check_ua_split(m3u8_url, player_text, timeout=None):
    """检测源站是否按 UA 分流返回不同内容。

    2026-12-03 实测（猫眼源）：同一 m3u8 地址
      · 播放器 UA（okhttp）→ 4 分片 / 22 秒（假内容）
      · 不带 UA             → master playlist → 1407 分片 / 2841 秒（真剧集）
    这是「按 UA 投毒」：检测方看到正常内容，用户播放器看到假内容。

    做法：用不带 UA 的头再请求一次，比对与播放器版是否一致。
    返回 None（无法判定）或 dict：
      {"split": bool, "player_dur": int, "plain_dur": int, "note": str}
    """
    if os.environ.get("PB_CHECK_UA_SPLIT", "1") in ("0", "false", "False"):
        return None
    req = urllib.request.Request(m3u8_url, headers=UA_PLAIN)
    try:
        sctx = None
        try:
            with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
                plain = r.read(M3U8_CAP)
        except urllib.error.URLError as e:
            if "CERTIFICATE_VERIFY_FAILED" not in str(getattr(e, "reason", e)):
                raise
            sctx = ssl.create_default_context()
            sctx.check_hostname = False
            sctx.verify_mode = ssl.CERT_NONE
            with net.open_direct(req, timeout=timeout or TIMEOUT,
                                 lenient_tls=True) as r:
                plain = r.read(M3U8_CAP)
    except Exception:  # noqa: BLE001
        return None

    plain_text = plain.decode("utf-8", "replace")
    # 无 UA 版若是 master，要钻一层才是可比的分片列表
    _u, plain_text2, plain_segs = resolve_m3u8(m3u8_url, plain_text)
    if plain_segs:
        plain_text = plain_text2
    player_dur = int(m3u8_duration(player_text))
    plain_dur = int(m3u8_duration(plain_text))
    if plain_dur <= 0 and player_dur <= 0:
        return None
    # 时长差异超过 2 倍 → 判定按 UA 分流
    split = (plain_dur > 0 and player_dur > 0
             and max(plain_dur, player_dur) / max(1, min(plain_dur, player_dur)) >= 2)
    return {
        "split": split,
        "player_dur": player_dur,
        "plain_dur": plain_dur,
        "note": ("无UA版 %ds vs 播放器版 %ds" % (plain_dur, player_dur))
                if split else "",
    }


def check_rotation(m3u8_url, first_text, samples=None, timeout=None):
    """检测源站是否「随机轮询」返回不同内容（2026-12-03 实测发现的作弊手法）。

    背景：实测猫眼源 play.maoyanplay.top 的同一 m3u8 地址，用固定 UA
    连续请求 8 次，返回两种不同内容：
      · 6 次 master playlist（116 字节）→ 指向真实 48 分钟剧集
      · 2 次假 playlist（4 分片 / 22 秒）→ 且被所有剧集复用
    用户点开若干次就会命中假片，看起来「每部剧都播同一个内容」。

    单次请求有约 75% 概率碰到正常版，会漏判。因此多次采样：
    只要出现任意一次「短时长版本」，就判定内容不稳定。

    返回 None 或 dict：
      {"unstable": bool, "durations": [..], "bad": int, "note": str}
    """
    if os.environ.get("PB_CHECK_ROTATION", "1") in ("0", "false", "False"):
        return None
    n = samples if samples is not None else int(os.environ.get("PB_ROTATION_N", "5"))
    durations = [int(m3u8_duration(first_text))]
    kinds = [len(segs_of(first_text))]
    for _ in range(max(0, n - 1)):
        try:
            # 2026-12-03 核验（问题 27）：轮询采样必须**固定同一个 UA**。
            # 若允许 UA 回退，一次采样用 okhttp、下一次回退到 Mozilla，
            # 会把「UA 分流」（不同 UA 给不同内容）误判成「轮询不稳定」。
            # 实测猫眼正是 UA 分流源，这类误判会给出错误的「内容轮询不稳定」。
            body, _ = get(m3u8_url, cap=M3U8_CAP, timeout=timeout,
                          allow_ua_fallback=False)
        except Exception:  # noqa: BLE001
            continue
        txt = body.decode("utf-8", "replace")
        # 若这次拿到 master，钻一层再算时长
        _u, txt2, segs = resolve_m3u8(m3u8_url, txt)
        if segs:
            txt = txt2
        durations.append(int(m3u8_duration(txt)))
        kinds.append(len(segs_of(txt)))
    valid = [d for d in durations if d > 0]
    if len(valid) < 2:
        return None
    longest = max(valid)
    # 短版本：不到最长版本的一半，且绝对值很短
    bad = [d for d in valid if d < longest / 2 and d < DUR_LONG_MIN]
    unstable = bool(bad)
    return {
        "unstable": unstable,
        "durations": durations,
        "bad": len(bad),
        "note": ("采样 %d 次，时长 %s 秒，其中 %d 次为短版本"
                 % (len(valid), "/".join(str(d) for d in valid), len(bad)))
                if unstable else
                ("采样 %d 次，时长一致（%s 秒）" % (len(valid), longest)),
    }


def dedupe_backends(pool):
    """按「同一后端」去重播放测速池（2026-12-03，两层判据）。

    ## 为什么需要两层

    实测池子里 78 个源，API 字符串全唯一，但同一后端被反复收录：

    **第一层：内容指纹**（抓「同库换域名」）
      实测金鹰 jinyingzy.com / 豪华 hhzyapi.com / 光速 guangsuapi.com /
      极速 jszyapi.com 是**同一个片库**（total 118k~120k，前 20 条 20/20 相同），
      只是各自首页排序不同。仅按域名判会把它们当 4 个独立源测 4 次。
      指纹 = md5(sorted(前 20 条片名)) —— 排序后做 hash，
      所以「同库不同排序」不影响判定，这正是豆包 v6 的做法。

    **第二层：域名+路径**（兜住指纹漏掉的）
      指纹对「更新进度差一条」会产生假分裂（一个站刚上新，前 20 条集合就变了）。
      这时域名+路径相同仍能兜住。且不同路径（如 /inc/apijson.php 与
      /inc/api_mac10.php）是不同接口格式，必须分开算。

    ## 保留规则
      实测倍速高 > 名称短 > API 短（与豆包 v6 的保留规则一致）

    返回 (去重后的池, 被合并的条数, {被合并api: 代表api})
    """
    import hashlib
    import urllib.parse as _up

    # ---- 载入内容指纹 ----
    # 2026-12-03 核验修复：统一到 library-truth.json（实测真值）。
    # 之前用 title-fingerprint.json（片名前 30 条 md5）当指纹，
    # 它只会「假分裂」（同库不同排序判成两个），结果是**上界不是真值**：
    #   播放池实测：指纹算 42 个，真值其实是 32 个。
    #   两个口径并存还导致测速池（133→85）与配置分档（137→107）不一致。
    # 现在两处都用 library-truth.json（verify_duplicates.py 产出的三层判据真值）。
    fp_of = {}
    try:
        with open(os.path.join(ROOT, "config", "library-truth.json"),
                  encoding="utf-8-sig") as f:
            truth = json.load(f)
        for g in truth.get("groups") or []:
            members = [str(m) for m in (g.get("members") or [])]
            if len(members) < 2:
                continue
            gid = hashlib.md5("|".join(sorted(members)).encode()).hexdigest()
            for m in members:
                fp_of[m] = gid
    except (OSError, ValueError):
        fp_of = {}

    def _key(e):
        # library-truth 的 groups 里只有名称，所以按名称查组
        nm = str(e.get("name") or "")
        fp = fp_of.get(nm)
        if fp:
            return ("fp", fp)
        api = str(e.get("api") or "")
        try:
            p = _up.urlsplit(api)
            return ("url", (p.hostname or "").lower(), p.path.rstrip("/").lower())
        except ValueError:
            return ("url", api, "")

    def _rank(e):
        """代表源优先级：播放判定好 > 稳定性 > 名称短 > API 短。

        2026-12-03 核验：加入播放判定，避免「卡顿入口」压过「流畅入口」。
        """
        play_rank = {"流畅": 0, "偶卡": 1, "卡顿": 2, "卡": 3, "不能播": 4}
        stab_rank = {"steady": 0, "jittery": 1, "volatile": 2}
        v = e.get("verdict") or e.get("play_verdict")
        s = e.get("stability")
        ratio = e.get("ratio") or e.get("net_ratio") or 0
        try:
            ratio = float(ratio)
        except (TypeError, ValueError):
            ratio = 0
        return (play_rank.get(v, 9), stab_rank.get(s, 3), -ratio,
                len(str(e.get("name") or "")), len(str(e.get("api") or "")))

    groups = {}
    for e in pool:
        groups.setdefault(_key(e), []).append(e)

    kept, merged, rep_of = [], 0, {}
    fp_used = 0
    for key, group in groups.items():
        if len(group) == 1:
            kept.append(group[0])
            continue
        if key[0] == "fp":
            fp_used += 1
        rep = sorted(group, key=_rank)[0]
        kept.append(rep)
        rep_api = rep.get("api")
        for s in group:
            if s is not rep:
                rep_of[s.get("api")] = rep_api
        merged += len(group) - 1
    if fp_used:
        print("[去重] 其中 %d 组由内容指纹识别（同库换域名）" % fp_used, flush=True)
    return kept, merged, rep_of


def source_is_short_content(entry):
    """判断源是否「主打短内容」（短剧站）。

    2026-12-03 修正：初版按「短内容分类 ≥15%」判定，导致综合影视站
    （如分享猫眼，53 个分类里有短剧/漫剧）被误判成短剧站，
    时长门槛从 300s 降到 120s，反而放松了对假片的检测。

    现在更严格：
      · 源名称含「短剧」（明确自称短剧站）→ 是
      · 或者短内容分类占 **50% 以上**（真正的纯短剧站）→ 是
      · 其余一律按长剧标准（300s）
    """
    name = str(entry.get("name") or "")
    if "短剧" in name:
        return True
    api = entry.get("api") or ""
    try:
        with open(os.path.join(ROOT, "config", "category-probe.json"),
                  encoding="utf-8-sig") as f:
            for e in (json.load(f).get("entries") or []):
                if e.get("api") == api:
                    cats = [str(c) for c in (e.get("cats") or [])]
                    if not cats:
                        return False
                    hit = sum(1 for c in cats
                              if any(k in c for k in SHORT_CONTENT_CATS))
                    # 严格：短内容分类占一半以上才算短剧站
                    return hit / len(cats) >= 0.5
    except (OSError, ValueError):
        pass
    return False


def parse_m3u8_resolutions(text):
    """从 m3u8 文本解析各清晰度的分辨率与带宽。"""
    out = []
    for m in re.finditer(r"RESOLUTION=(\d+)x(\d+)", text):
        w, h = int(m.group(1)), int(m.group(2))
        start = text.rfind("\n", 0, m.start()) + 1
        line = text[start:m.start()]
        bw = re.search(r"BANDWIDTH=(\d+)", line)
        out.append({"w": w, "h": h, "bandwidth": int(bw.group(1)) if bw else 0})
    seen, uniq = set(), []
    for r in out:
        k = (r["w"], r["h"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq


def orientation_of(w, h):
    """宽 < 高 或 宽高比 < 0.8 → 竖屏。0.8~1.2 的方形算横屏。"""
    try:
        w, h = int(w), int(h)
    except (TypeError, ValueError):
        return ""
    if not w or not h:
        return ""
    if w < h or w / h < 0.8:
        return "竖屏"
    return "横屏"


def threshold_for_resolution(resolution):
    """按分辨率短边给门槛 kbps（对齐豆包严谨档口径）。

    关键：竖屏源 720x1280 的短边是 720，不是 1280。
    用第二个数会把竖屏短视频按 1080P 门槛判，严重过严。
    """
    if not resolution:
        return DEFAULT_THR
    try:
        m = re.search(r"(\d+)x(\d+)", str(resolution))
        if not m:
            return DEFAULT_THR
        h = min(int(m.group(1)), int(m.group(2)))   # 短边
    except (ValueError, AttributeError):
        return DEFAULT_THR
    if h >= 1000:
        return THR_BY_RES["1080"]
    if h >= 700:
        return THR_BY_RES["720"]
    if h >= 400:
        return THR_BY_RES["480"]
    return DEFAULT_THR


def _parse_segs_with_dur(text, base):
    """解析分片列表，同时返回每个分片的 EXTINF 时长（虚拟播放时钟用）。

    返回 (segs, durs)；segs 为完整 URL 或相对路径，durs 与之一一对应。
    """
    segs, durs = [], []
    cur = 3.0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            try:
                cur = float(line.split(":", 1)[1].split(",")[0])
            except (ValueError, IndexError):
                cur = 3.0
            continue
        if line.startswith("#"):
            continue
        segs.append(line)
        durs.append(cur)
    return segs, durs


def sustained(m3u8, seconds, segs_hint=None):
    """持续拉流若干秒，统计平均/最低速率与卡顿次数。丢前 WARMUP 秒。

    2026-12-03 融合豆包 play_probe 的「虚拟播放时钟」思路：
    额外维护「已下载媒体时长 - 已播放时长 = 缓冲余量」，
    余量跌破 0 记一次真实卡顿（播放头必须停下等数据）。

    这比原来「速率低于均值 60% 计一次」更贴近用户感知：
    前者是带宽抖动，后者才是屏幕上真的卡住了。

    注意：不采用 play_probe 的「单点 t_8s」口径 ——
    实测同一源三次跑出 0.27x / 4.45x / 4.83x（差 18 倍），
    单点测量被起播抖动绑架。本函数坚持固定窗口多采样取最差。
    """
    body, _ = get(m3u8, cap=M3U8_CAP) if not segs_hint else (None, None)
    if segs_hint:
        segs = segs_hint
        seg_durs = None
    else:
        text = (body or b"").decode("utf-8", "replace")
        # 同时解析每个分片的 EXTINF 时长（虚拟播放时钟需要）
        segs, seg_durs = _parse_segs_with_dur(text, m3u8)
        if not segs:
            segs = [l.strip() for l in text.splitlines()
                    if l.strip() and not l.startswith("#")]
            seg_durs = None
    if not segs:
        return None
    base = m3u8
    rates, total_bytes = [], 0
    t_start = time.monotonic()
    t_end = t_start + seconds
    i = 0
    seg_timeout = min(TIMEOUT, 5)
    # 2026-12-03 P2 + 核验修复：
    # 这里测的是「首个分片下载完成耗时」，**不是**首字节时间（TTFB）。
    # 之前把它写进 ttfb_ms，又用 p.update(sp) 覆盖了 fetch_ttfb 测的真 TTFB，
    # 语义混淆且数值偏大（含整个分片的下载时间）。
    # 现在改名 first_seg_ms，ttfb_ms 由 check_decode 之前的 fetch_ttfb 独占。
    first_seg_ms = 0
    # 虚拟播放时钟：已下载媒体时长 - 已播放时长 = 缓冲余量
    media_dl = 0.0          # 已下载的媒体秒数
    play_t0 = None          # 起播时刻（拿到第一片后设置）
    buf_events = []         # 每次采样后的缓冲余量
    underruns = 0           # 缓冲跌破 0 的次数
    # 2026-12-04 问题 45（P1）：限制单次测速的分片请求数。
    # 原来只受 8 秒墙钟约束 —— 分片小的源（1-2 秒一片）能拉 30-50 个，
    # 单个源就发出几十个请求，是限流的主因之一。
    # 现在按「秒数 × 1.5」封顶（8 秒 → 12 片），小分片源也不会打爆。
    max_segs = max(6, int(seconds * 1.5))
    while time.monotonic() < t_end and i < max_segs:
        seg = segs[i % len(segs)]
        url = seg if seg.startswith("http") else urllib.parse.urljoin(base, seg)
        t1 = time.monotonic()
        try:
            data, _ = get(url, cap=CAP, timeout=seg_timeout)
        except Exception:  # noqa: BLE001
            data = b""
        dt = max(0.05, time.monotonic() - t1)
        if i == 0:
            # 首片完整下载耗时（含 DNS/连接/TLS/首字节/传输）
            first_seg_ms = int(dt * 1000)
        kbps = len(data) * 8 / dt / 1000.0
        total_bytes += len(data)
        # 媒体时长累加（无 EXTINF 时按 3 秒估算）
        dur = 3.0
        if seg_durs and i < len(seg_durs):
            dur = seg_durs[i]
        if data:
            media_dl += dur
            if play_t0 is None:
                play_t0 = time.monotonic()
        now = time.monotonic()
        if play_t0 is not None:
            played = now - play_t0
            buf = media_dl - played
            buf_events.append(buf)
            if buf < 0:
                underruns += 1
                # 播放头断流：把播放时钟重置到当前已下载量，模拟缓冲重建
                play_t0 = now - media_dl
        if now - t_start > WARMUP:
            rates.append(kbps)
        i += 1
        if i > 4000:        # 防御：分片数异常多时避免死循环
            break
    if not rates:
        return None
    mean = sum(rates) / len(rates)
    return {"segments": len(rates), "avg_kbps": int(mean),
            "min_kbps": int(min(rates)),
            "stalls": underruns or sum(1 for r in rates if r < mean * 0.6),
            "underruns": underruns,
            "buf_min": round(min(buf_events), 2) if buf_events else 0,
            "first_seg_ms": first_seg_ms,   # 首片完整下载耗时（≠ TTFB）
            "mb": round(total_bytes / 1048576, 2)}


def probe_source(entry, plays=1):
    """走详情→m3u8→首片三关，产出播放判定 + 分辨率信息。

    plays > 1 时测多个片源（列表里前 N 条），每条单独判定，
    最后取**最差**结果（保守口径）—— 单个片源能播不代表整个源可靠。
    这是参考豆包 probe_play_multi.py 的多线路方法论。

    返回记录里多两个字段：
      plays_tested  实际测了几个片源
      plays_ok      其中三关全通的有几个
      worst_verdict 最差判定（plays>1 时才有意义）
    """
    api = entry["api"]
    verbose = os.environ.get("PB_VERBOSE", "0") in ("1", "true", "True")
    rec = {"name": entry.get("name"), "api": api, "ok": False, "stage": "",
           "kind": "", "m3u8": "", "note": "", "segments": 0,
           "start_ms": 0, "bytes": 0,
           "orientation": "", "resolution": "", "declared_kbps": 0,
           "ttfb_ms": 0, "ttfb_grade": "", "seg_dl_ms": 0,
           "aes_key": None, "decode_ok": None, "decode_note": "",
           "ua_fallback": False,
           "plays_tested": 0, "plays_ok": 0, "worst_verdict": ""}
    t0 = time.monotonic()
    if verbose:
        log("\n" + "#" * 60)
        log("# %s" % str(entry.get("name") or "")[:50])
        log("# 接口: %s" % api)
        log("#" * 60)
    # 2026-12-03 核验（问题 22）：列表请求加重试。
    # 实测普通档 57 站里 36 个没有播放判定（63%），其中 22 个是
    # `available`（验活通过）却在播放测速时 stage=list 失败 ——
    # 原因是验活和播放测速间隔数小时，届时接口被限流（403）。
    # 验活说"活着"、播放测速说"打不开"，两个结论打架，配置排序失真。
    # 这里对列表请求做指数退避重试（3s / 6s），显著提高成功率。
    #
    # 2026-12-03 问题 37：按模式确定本轮要测几部剧 / 是否做重检测。
    # 优先用 entry 上标记的 _mode（新源 standard / 轮换源 quick），
    # 没有标记时退回全局 PB_MODE。
    REQ.n = 0                      # 每源重置请求计数
    _mode = str(entry.get("_mode") or PB_MODE).lower()
    if _mode not in MODE_PLAYS:
        _mode = PB_MODE
    _eff_plays = max(1, min(plays, MODE_PLAYS.get(_mode, 3)))
    _budget = MODE_BUDGET.get(_mode, 30)
    rec["mode"] = _mode
    lst = []
    last_err = None
    for _attempt in range(PLAY_LIST_RETRIES):
        try:
            body, _ctype = get(build(api, ac="list"), cap=2_000_000)
            # 2026-12-03 核验（问题 28）：记录是否走了 UA 回退。
            # 金鹰/虎牙/光速系对 okhttp 返回 403、只有 Mozilla 能通，
            # 这些源的实际数据来自浏览器视角而非播放器视角。
            # 不记录的话无法评估「okhttp 视角 vs 浏览器视角」的差异，
            # 也无法统计有多少源依赖回退。
            if str(_ctype).startswith("ua-fallback|"):
                rec["ua_fallback"] = True
            data = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
            lst = data.get("list") or []
            if lst:
                if lst[0].get("vod_play_url"):
                    # 该接口直接返回 detail 格式（json.php 型），后续不用再请求详情
                    rec["_inline_detail"] = True
                break
            # 列表为空也重试一次（可能是限流返回空壳）
            last_err = "list_empty"
        except Exception as e:  # noqa: BLE001
            last_err = e
        if _attempt + 1 < PLAY_LIST_RETRIES:
            time.sleep(3 + _attempt * 3)
    if not lst and isinstance(last_err, Exception):
        rec["stage"] = "list"
        rec["note"] = "%s: %s" % (type(last_err).__name__, str(last_err)[:40])
        # 2026-12-04：区分失败类型（豆包 16/18）。
        # WinError 10053 是本机中止，不该计入源质量；
        # CF challenge 说明换 UA 可解，不是死源。
        try:
            _kind, _detail = failure_classify.classify_failure(exc=last_err)
            rec["fail_kind"] = _kind
            rec["fail_detail"] = _detail
        except Exception:  # noqa: BLE001
            pass
        return rec
    if not lst:
        # 2026-12-03（豆包指出的 5 个源）：/api/json.php 型接口不认 ac 参数，
        # 但裸请求就返回完整 detail（含 vod_play_url）。
        # 实测 xrbsp/msnii/kxgav/gdlsp/pgxdy 都属于这类，
        # 用 ac=list 拿不到时回退裸请求。
        if "json.php" in api:
            try:
                body, _ = get(api, cap=2_000_000)
                data = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
                lst = data.get("list") or []
                if lst and lst[0].get("vod_play_url"):
                    rec["_inline_detail"] = True
            except Exception:  # noqa: BLE001
                pass
    if not lst:
        rec["stage"] = "list"
        rec["note"] = "列表为空"
        return rec

    # 多片源：取列表前 plays 条**不同的剧**，每条各测一次
    # 2026-12-03：去重按 vod_name —— 有的源列表前几条是同一部剧的不同线路，
    # 只按 vod_id 去重会测成「同一部剧测 3 次」，失去跨剧覆盖的意义。
    samples, seen_names = [], set()
    for s in lst:
        if not s.get("vod_id"):
            continue
        nm = str(s.get("vod_name") or "").strip()
        if nm and nm in seen_names:
            continue
        if nm:
            seen_names.add(nm)
        samples.append(s)
        if len(samples) >= _eff_plays:      # 按模式决定测几部剧
            break
    if not samples:
        samples = [lst[0]]
    if _mode != "full":
        log("    [请求分级] 模式=%s 测 %d 部剧 预算 %d 请求"
            % (_mode, len(samples), _budget), verbose_only=True)

    per_play = []      # 每条片源的探测结果
    # 提前判断源是否主打短内容（短剧/预告片），时长检测据此选阈值
    is_short = source_is_short_content(entry)
    if is_short:
        print("    [短内容源] %s → 时长门槛 %ds"
              % (str(entry.get("name"))[:24], DUR_SHORT_OK), flush=True)
    inline = rec.get("_inline_detail")
    for i, sample in enumerate(samples, 1):
        one = _probe_one_play(api, sample, verbose=verbose,
                              idx=i, total=len(samples),
                              is_short_content=is_short,
                              inline_detail=inline, mode=_mode)
        per_play.append(one)

    # 汇总：任一成功就算源可用；分辨率/方向取第一个成功的
    ok_ones = [p for p in per_play if p["ok"]]
    rec["plays_tested"] = len(per_play)
    rec["plays_ok"] = len(ok_ones)
    if ok_ones:
        # 2026-12-03：把 TTFB / AES / 解码结果一并汇总（之前漏了，导致全部为 0）
        rec.update({k: ok_ones[0].get(k) for k in
                    ("ok", "stage", "kind", "m3u8", "segments", "start_ms",
                     "bytes", "orientation", "resolution", "declared_kbps",
                     "ttfb_ms", "ttfb_grade", "seg_dl_ms",
                     "aes_key", "decode_ok", "decode_note")
                    if k in ok_ones[0]})
        # 多片源时 TTFB 取最慢的（保守口径，与判定取最差一致）
        ttfbs = [p.get("ttfb_ms") or 0 for p in ok_ones]
        if ttfbs and max(ttfbs) > 0:
            rec["ttfb_ms"] = max(ttfbs)
            rec["ttfb_grade"] = ttfb_grade(rec["ttfb_ms"])
        if len(per_play) == 1:
            rec["note"] = ok_ones[0]["note"]
        else:
            rec["note"] = "多片源 %d/%d 三关全通" % (len(ok_ones), len(per_play))
    else:
        rec.update({k: per_play[0][k] for k in ("stage", "note")})
        if len(per_play) > 1:
            rec["note"] = "多片源全部失败：%s" % per_play[0]["note"][:40]

    rec["_per_play"] = per_play
    return rec


def _probe_one_play(api, sample, verbose=False, idx=0, total=0,
                    is_short_content=False, inline_detail=False, mode=None):
    """测单个片源：详情 → m3u8 → 首片。

    mode: quick/standard/full，控制是否做轮询/AES/解码等重检测。
    verbose=True 时打印每一步的详细过程（2026-12-03 用户要求的过程输出）。
    """
    rec = {"ok": False, "stage": "", "kind": "", "m3u8": "", "note": "",
           "segments": 0, "start_ms": 0, "probe_ms": 0, "bytes": 0,
           "orientation": "", "resolution": "", "declared_kbps": 0,
           "ttfb_ms": 0, "ttfb_grade": "", "seg_dl_ms": 0,
           "duration_s": 0, "dur_note": "", "rotation": None,
           "aes_key": None, "decode_ok": None, "decode_note": "",
           "ua_fallback": False}
    t0 = time.monotonic()
    vname = str(sample.get("vod_name") or sample.get("vod_id") or "")[:30]

    def vprint(msg):
        if verbose:
            log("    " + msg)

    try:
        if verbose:
            log("  " + "-" * 40)
            log("    测试链接 %d/%d: %s" % (idx, total, vname))
        t_det = time.monotonic()
        if inline_detail:
            # json.php 型接口的列表本身就是 detail，直接用，省一次请求
            play = str(sample.get("vod_play_url") or "")
            vprint("详情内联（列表已含播放地址）")
        else:
            dbody, _ = get(build(api, ac="detail", ids=sample.get("vod_id")),
                           cap=2_000_000)
            det = json.loads(dbody.decode("utf-8", "replace").lstrip("\ufeff"))
            play = str((det.get("list") or [{}])[0].get("vod_play_url") or "")
            vprint("详情响应时间: %dms" % ((time.monotonic() - t_det) * 1000))
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "detail"
        rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        vprint("详情请求失败: %s" % rec["note"])
        return rec

    cands = all_m3u8(play)
    if not cands:
        rec["stage"] = "detail"
        rec["note"] = "无 m3u8 直链"
        vprint("未找到 m3u8 直链")
        return rec
    vprint("找到 %d 个流媒体链接" % len(cands))

    for m3u8 in cands:
        rec["m3u8"] = m3u8
        vprint("M3U8: %s" % m3u8)
        t_m3 = time.monotonic()
        try:
            mbody, _ = get(m3u8, cap=M3U8_CAP)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "m3u8"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            vprint("M3U8 下载失败: %s" % rec["note"])
            continue
        vprint("M3U8 响应时间: %dms" % ((time.monotonic() - t_m3) * 1000))
        text = mbody.decode("utf-8", "replace")
        kind = sniff(mbody)
        if kind == "html":
            real = extract_m3u8(text)
            if real:
                m3u8 = real
                rec["m3u8"] = real
                vprint("从 HTML 解析到真实 M3U8: %s" % real)
                try:
                    mbody, _ = get(m3u8, cap=M3U8_CAP)
                    text = mbody.decode("utf-8", "replace")
                    kind = sniff(mbody)
                except Exception:  # noqa: BLE001
                    rec["stage"] = "m3u8"
                    rec["note"] = "解析后仍不可达"
                    vprint("解析后仍不可达")
                    continue
        if kind != "m3u8":
            rec["stage"] = "m3u8"
            rec["note"] = "非 m3u8（%s）" % kind
            vprint("非 m3u8 内容: %s" % kind)
            continue

        # 分辨率（同一份 m3u8，不用额外请求）
        res = parse_m3u8_resolutions(text)
        if res:
            best = max(res, key=lambda r: r["w"] * r["h"])
            rec["orientation"] = orientation_of(best["w"], best["h"])
            rec["resolution"] = "%dx%d" % (best["w"], best["h"])
            rec["declared_kbps"] = max(r["bandwidth"] for r in res) // 1000
            vprint("分辨率: %s (%s, 自报 %dkbps)"
                   % (rec["resolution"], rec["orientation"], rec["declared_kbps"]))

        # P2：master playlist 要再钻一层才能拿到真正的分片
        real_url, real_text, real_segs = resolve_m3u8(m3u8, text)
        if real_segs:
            if real_url != m3u8:
                vprint("发现嵌套 M3U8: %s" % real_url)
            m3u8 = real_url
            text = real_text
            rec["m3u8"] = real_url
        segs = segs_of(text)
        rec["segments"] = len(segs)
        if not segs:
            rec["stage"] = "segment"
            rec["note"] = "m3u8 无分片"
            vprint("M3U8 中无分片")
            continue

        # ---- 时长检测（2026-12-03）：识别「短片段冒充正片」----
        # 必须在 master playlist 展开之后算，才是真实分段时长。
        dur = m3u8_duration(text)
        if dur > 0:
            rec["duration_s"] = int(dur)
            suspect, why = dur_verdict(dur, is_short_content)
            rec["dur_note"] = why
            vprint("总时长: %.0fs（%s）%s"
                   % (dur, why, " ⚠ 可疑" if suspect else ""))
            if suspect:
                rec["stage"] = "duration"
                rec["note"] = why
                continue

        # ---- 轮询掺假检测（2026-12-03）----
        # 源站可能对同一地址随机返回正常/假内容。单次请求有 ~75% 概率
        # 拿到正常版而漏判，因此多次采样，出现短版本即判定不稳定。
        # 2026-12-03 问题 37：这项要 5 次采样，只在 full 模式做。
        rot = check_rotation(m3u8, text) if MODE_ROTATION.get(mode or PB_MODE) else None
        if rot:
            rec["rotation"] = rot
            if rot["unstable"]:
                rec["stage"] = "rotation"
                rec["note"] = "内容轮询不稳定：%s（用户可能看到假内容）" % rot["note"]
                vprint("⚠ 内容轮询不稳定：%s" % rot["note"])
                continue
            vprint("轮询检测：%s" % rot["note"])

        vprint("分片数: %d" % len(segs))
        base = m3u8
        seg = segs[0] if segs[0].startswith("http") else urllib.parse.urljoin(base, segs[0])
        vprint("真实媒体文件: %s" % seg)
        t_seg = time.monotonic()
        try:
            sbody, sctype = get(seg)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "segment"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            vprint("分片下载失败: %s" % rec["note"])
            continue
        dt = time.monotonic() - t_seg
        vprint("媒体文件大小: %d 字节, 下载时间: %dms, 速度: %.1f KB/s"
               % (len(sbody), dt * 1000, (len(sbody) / 1024) / max(dt, 0.001)))
        # 2026-12-03 核验修复：首片成功后立即记 TTFB，不等后面各分支。
        # 之前 TTFB 采集放在分片类型判断之后，走到 continue 分支就没记录，
        # 导致 169 条里只有 12 条有值（7%）。这里与下面的 fetch_ttfb 互补：
        # 这一条保证「只要首片下载成功就有 TTFB」，下面的精确值覆盖它。
        if not rec.get("ttfb_ms"):
            rec["ttfb_ms"] = int(dt * 1000)
            rec["ttfb_grade"] = ttfb_grade(rec["ttfb_ms"])
        skind = sniff(sbody)
        # 2026-12-03 顺序调整：AES 检查必须在「分片类型判断」之前。
        # 加密分片的字节流不是标准 TS（0x47 开头），sniff 会识别成 other，
        # 旧逻辑直接判「分片非视频」就 continue 了 —— 导致大量加密源被误杀，
        # 而且 AES key 检查根本没机会执行（实测 360/猫眼等源均如此）。
        aes = check_aes_key(m3u8, text) if MODE_AES.get(mode or PB_MODE) else None
        if aes:
            rec["aes_key"] = aes
            if aes["status"] != "ok":
                rec["stage"] = "aes_key"
                rec["note"] = aes["note"]
                vprint("AES key 检查失败: %s" % aes["note"])
                continue
            vprint("AES-128 key 可达: %s" % aes["url"][:60])
            # 有可用 key 且分片非标准 TS → 判定为加密流，视为可播（播放器会自行解密）
            if skind == "other" and len(sbody) >= 64 * 1024:
                skind = "ts-encrypted"
        if skind == "other" and sctype.startswith("video/") and len(sbody) >= 256 * 1024:
            skind = "ts-encrypted"
        if skind not in ("ts", "mp4", "flv", "m3u8", "ts-encrypted"):
            rec["stage"] = "segment"
            rec["note"] = "分片非视频（%s %dB）" % (skind, len(sbody))
            continue

        # ---- P0-2：首片 TTFB（首字节到达时间）----
        ttfb = fetch_ttfb(seg)
        if ttfb:
            rec["ttfb_ms"] = ttfb["ttfb_ms"]
            rec["ttfb_grade"] = ttfb_grade(ttfb["ttfb_ms"])
            rec["seg_dl_ms"] = ttfb["total_ms"]
            vprint("首片 TTFB: %dms（%s），整片下载: %dms"
                   % (ttfb["ttfb_ms"], rec["ttfb_grade"], ttfb["total_ms"]))

        # ---- P2：ffmpeg 解码试跑（能拉到≠能解码）----
        dec = check_decode(m3u8, text) if MODE_DECODE.get(mode or PB_MODE) else None
        if dec is not None:
            rec["decode_ok"] = dec["ok"]
            rec["decode_note"] = dec["note"]
            if not dec["ok"]:
                # 能下载但解不了 —— 必须判失败，否则用户点开就是「不支持的格式」
                rec["stage"] = "decode"
                rec["note"] = "解码失败：%s" % dec["note"][:60]
                vprint("解码失败: %s" % dec["note"][:60])
                continue
            vprint("解码通过")

        # 2026-12-03 修正：start_ms 语义应是「起播耗时」（用户点开多久出画面），
        # 之前记的是「整个探测流程耗时」—— 包含了轮询检测的 5 次采样，
        # 实测显示成 85422ms（85 秒），完全失真。
        # 现在优先用 TTFB（首字节到达），它才是真实的起播延迟。
        rec.update({"ok": True, "stage": "ok", "kind": skind,
                    "bytes": len(sbody),
                    "start_ms": rec.get("ttfb_ms") or int((time.monotonic() - t0) * 1000),
                    "probe_ms": int((time.monotonic() - t0) * 1000),
                    "note": "三关全通（%s，%d 分片）" % (skind, len(segs))})
        rec["_segs"] = segs
        return rec

    rec["note"] = rec["note"] or "全部线路失败"
    return rec


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def main():
    if not os.path.exists(STATUS):
        print("[错误] 缺少 config/status.json", file=sys.stderr)
        return 2
    # 2026-12-03：PB_VERBOSE=1 时把详细过程写入 data/playback-<时间>.log
    log_path = None
    if os.environ.get("PB_VERBOSE", "0") in ("1", "true", "True"):
        log_path = open_log()
        if log_path:
            print("[日志] 详细过程写入 %s" % os.path.relpath(log_path, ROOT))
    try:
        return _main_impl()
    finally:
        if log_path:
            log("[日志] 结束，共记录详细过程")
            close_log()
            print("[日志] %s" % os.path.relpath(log_path, ROOT))


def _main_impl():
    status = load_json(STATUS, {}) or {}
    pool = [e for e in status.get("sites") or [] if e.get("ok") and e.get("items")]

    # 2026-12-03 用户口径：播放测速只做「验活通过的普通源」，成人/三级/未确定源不测。
    # adult_kind 由 probe_sources 的分类复核写入；缺失时退化为只排除 adult=True 的源。
    # 设 PB_TEST_ADULT=1 可恢复「所有可用源都测」的旧行为。
    # PB_ALL_SCOPE=1 时放开范围（全量可用源都测）。
    all_scope = os.environ.get("PB_ALL_SCOPE", "0") in ("1", "true", "True")
    test_adult = all_scope or os.environ.get("PB_TEST_ADULT", "0") not in ("0", "false", "False")
    if not test_adult:
        before = len(pool)
        kept = []
        for e in pool:
            kind = e.get("adult_kind")
            if kind in ("adult", "triple"):
                continue          # 成人 / 三级：不测
            if kind is None and e.get("adult"):
                continue          # 没有分类依据但已标成人：同样不测
            kept.append(e)
        pool = kept
        print("[范围] 只测普通源（含未确定）：%d -> %d 个（跳过成人/三级 %d 个）"
              % (before, len(pool), before - len(pool)), flush=True)
    elif all_scope:
        print("[范围] 全量模式：%d 个可用源全部测" % len(pool), flush=True)

    if not pool:
        print("[结束] 没有可抽样的源")
        return 0

    # 2026-12-03 问题 37（用户确认的口径）：
    #   新源（从未测过）→ standard（3 部剧 + AES/解码，约 19 请求）
    #   轮换复检的老源 → quick（1 部剧，快速验证还活着，约 8 请求）
    # 轮换名单由 probe_sources.py 写入 config/rotate-picked.json。
    rotate_apis = set()
    try:
        with open(os.path.join(ROOT, "config", "rotate-picked.json"),
                  encoding="utf-8-sig") as _rf:
            rotate_apis = set(json.load(_rf).get("apis") or [])
    except (OSError, ValueError):
        rotate_apis = set()
    _prev_pb = load_json(OUT_PB, {}) or {}
    _measured = {r.get("api") for r in (_prev_pb.get("results") or [])
                 if r.get("verdict")}
    for e in pool:
        api = e.get("api")
        if api in rotate_apis and api in _measured:
            # 2026-12-04 问题 45（P2）：轮换复检从 quick 降到 ping。
            # 轮换的目的只是"确认还活着"，不需要完整测速 ——
            # ping 模式只发 list + detail + 1 个分片（约 3 请求），
            # 每天 27 个轮换源从 216 请求降到约 81，降幅 62%。
            e["_mode"] = "ping"
        else:
            e["_mode"] = PB_MODE       # 新源/未测：按全局模式（默认 standard）
    _n_quick = sum(1 for e in pool if e.get("_mode") == "ping")
    if _n_quick:
        # 文案说明：轮换复检单独按 ping（只验活），其余按全局 PB_MODE
        print("[分级] 轮换复检 %d 个 → ping；其余 %d 个 → %s"
              % (_n_quick, len(pool) - _n_quick, PB_MODE), flush=True)

    # 2026-12-03：按「同一后端」去重（同域名+同路径），只测代表源，
    # 结果再复制给镜像。实测 78 个源里 50 个属于 20 组同域名重复，
    # 实际独立后端只有 48 个 —— 不去重会重复测 30 次、浪费 1/3 时间。
    if os.environ.get("PB_DEDUPE_BACKEND", "1") not in ("0", "false", "False"):
        before_dd = len(pool)
        pool, merged_n, backend_rep = dedupe_backends(pool)
        if merged_n:
            print("[去重] 同一后端的多个入口合并 %d 个：%d → %d 个独立后端"
                  % (merged_n, before_dd, len(pool)), flush=True)
    else:
        backend_rep = {}

    # ---- PB_FRESH=1：完全重测，忽略历史数据，普通源优先 ----
    if os.environ.get("PB_FRESH", "0") in ("1", "true", "True"):
        KIND_ORDER = {"normal": 0, "unknown": 1, "adult": 2, "triple": 3}

        def kind_key(e):
            k = e.get("adult_kind")
            if not k:
                k = "adult" if e.get("adult") else "normal"
            return KIND_ORDER.get(k, 1)

        pool.sort(key=kind_key)
        picked = pool[:]     # 全部重测
        print("[重测] PB_FRESH=1：忽略历史记录，全部 %d 个重测（普通优先）"
              % len(picked), flush=True)
    else:
        picked = None        # 走正常抽样路径

    # ---- 抽样：按双网络对照结论定向（P1）----
    # 之前是「一半给上次能播的 + 一半给没测过的」，这是随机覆盖。
    # 现在改成按对照结论的优先级，把有限的名额花在最需要判断的源上：
    #   1) play_none   两边都播不了 —— 最需要确认（真失效？还是我方误判？）
    #   2) 未测过的源  —— 扩覆盖
    #   3) 已确认能播的 —— 跟踪退化
    prev_pb = load_json(OUT_PB, {}) or {}
    prev_play = {r.get("api"): bool(r.get("ok")) for r in (prev_pb.get("results") or [])}
    prev_res = load_json(OUT_RES, {}) or {}
    res_known = {e.get("api") for e in (prev_res.get("entries") or [])}

    # 读双网络对照，找出 play_none / play_offshore 的源
    dual = load_json(os.path.join(ROOT, "config", "dual-network.json"), {}) or {}
    play_verdict_map = {}
    for r in dual.get("sites") or []:
        play_verdict_map[r.get("api")] = r.get("play_verdict", "")

    if picked is None:
        # 正常抽样路径（PB_FRESH 未开启）
        need_check = []      # play_none / play_offshore：最该确认的
        untested = []        # 从没测过的
        proven = []          # 已确认能播的
        for e in pool:
            api = e["api"]
            pv = play_verdict_map.get(api, "")
            if pv in ("play_none", "play_offshore"):
                need_check.append(e)
            elif not prev_play.get(api):
                untested.append(e)
            else:
                proven.append(e)

        random.shuffle(need_check)
        random.shuffle(untested)
        random.shuffle(proven)
        # 名额分配：4 : 5 : 3（12 个时）—— 偏向「待确认」和「未覆盖」
        n1 = max(1, SAMPLE_N // 3)
        n2 = max(1, SAMPLE_N // 2)
        # 2026-12-03 修复：A 方案（全量，SAMPLE_N≈池子大小）下，
        # 原来的 picked = need_a + untested_b + proven_c 会重复选源 ——
        # proven 里包含已被 need_check/untested 抽走的源，且各段切片长度
        # 之和可能超过实际可用数量，导致同一个源被测两次、结果互相覆盖。
        # 现在按 api 去重，并按池子实际规模动态分配名额。
        picked, seen = [], set()

        def take(bucket, limit):
            for e in bucket:
                if len(picked) >= SAMPLE_N or limit <= 0:
                    break
                key = e["api"]
                if key in seen:
                    continue
                seen.add(key)
                picked.append(e)
                limit -= 1

        take(need_check, n1)
        take(untested, n2)
        # 剩余名额：先补未覆盖，再补已能播（全量模式下会把池子吃满）
        take(untested, SAMPLE_N)
        take(need_check, SAMPLE_N)
        take(proven, SAMPLE_N)
        print("[抽样] %d 个（池子 %d）：待确认候选 %d，未覆盖候选 %d，已能播候选 %d"
              % (len(picked), len(pool), len(need_check), len(untested), len(proven)))

    print("[抽样] %d / %d 个可用源（每源 %ds，间隔 %.0fs）"
          % (len(picked), len(pool), PLAY_SECONDS, GAP), flush=True)

    results = []
    t0 = time.monotonic()

    # ---- 阶段一：三关探测，并发执行（P0）----
    # 这一步只判断「能不能通、是不是视频」，不看速率，
    # 所以并发不会造成带宽竞争导致的误判（不同源不同域名）。
    # 实测并发后这一阶段从 ~90 秒降到 ~25 秒。
    probe_workers = int(os.environ.get("PB_PROBE_WORKERS", "5"))
    print("[探测] %d 个源，并发 %d" % (len(picked), probe_workers), flush=True)
    probed = []
    with cf.ThreadPoolExecutor(max_workers=probe_workers) as executor:
        _hb1 = _hb_begin("阶段一·三关探测", len(picked))
        for rec in executor.map(lambda e: probe_source(e, PLAYS), picked):
            probed.append(rec)
            if _hb1:
                _hb1.tick()
            print("  探测 %-26s %-6s %s" % (
                str(rec["name"])[:26], "可播" if rec["ok"] else "失败",
                rec.get("note", "")[:40]), flush=True)
    if _hb1:
        _hb1.stop(silent=True)      # 阶段一静默收尾，交给阶段二报完成
    print("[探测] 用时 %.0fs" % (time.monotonic() - t0), flush=True)

    # ---- 阶段二：持续播放，严格串行 ----
    # 这里必须串行：并发拉流会自己抢带宽，速率读数失真
    # （实测并发时读数只有真实值的 1/6~1/7）。
    # 多片源时每条片源各测一次，最后取最差判定（保守口径）。
    print("[持续播放] 串行，每个源最多 %d 条片源 × %d 秒"
          % (PLAYS, PLAY_SECONDS), flush=True)
    t1 = time.monotonic()
    # 判定严重度：数值越小越差，用于取最差
    SEVERITY = {"不能播": 0, "卡顿": 1, "偶卡": 2, "流畅": 3}
    playable = [r for r in probed if r["ok"] and r.get("_per_play")]
    _hb2 = _hb_begin("阶段二·持续播放", len(playable))
    for i, rec in enumerate(playable, 1):
        if _hb2:
            _hb2.tick()
        worst, worst_sp = None, None
        log("\n  [持续播放 %d/%d] %s"
            % (i, len(playable), str(rec.get("name"))[:30]), verbose_only=True)
        for pi, p in enumerate(rec["_per_play"], 1):
            if not p.get("ok") or not p.get("m3u8"):
                continue
            segs = p.pop("_segs", None)
            # 补测需要复用分片列表，留在 p 上（_segs 会在源级清理时去掉）
            p["_segs"] = segs
            log("    片源 %d/%d 测速 %ds: %s"
                % (pi, len(rec["_per_play"]), PLAY_SECONDS,
                   str(p.get("m3u8") or "")[:70]), verbose_only=True)
            # 2026-12-03 C 方案：
            #   3 部不同剧各测 1 轮（跨剧覆盖，24 秒），
            #   测完后对「读最差的那部剧」再补 2 轮确认（+16 秒）。
            #   这样既能发现跨剧差异，又能区分「真的差」还是「恰好那轮网络抖」。
            # 第一轮在这里跑；补测在循环结束后统一做（见 worst_sp 处理处）。
            rounds = []
            for ri in range(max(1, PLAY_ROUNDS)):
                sp1 = sustained(p["m3u8"], PLAY_SECONDS, segs_hint=segs)
                if sp1:
                    rounds.append(sp1)
                if ri + 1 < PLAY_ROUNDS:
                    time.sleep(PLAY_ROUND_GAP)
            if not rounds:
                log("      测速无结果（取流失败）", verbose_only=True)
                continue
            # 口径（2026-12-03 最终）：3 部不同剧 × 各 1 轮，取最差。
            # 每部剧的读数先"剔除异常值"：
            #   实测红牛3 八轮读数 467/226/425/562/444/1844/2447/247，
            #   偶发的 0 或极低值（取流瞬断）不代表源的真实能力。
            #   这里丢弃 min_kbps<=0 的轮次；若都是 0 则保留原值反映真实失败。
            valid = [r for r in rounds if r["min_kbps"] > 0]
            pool_r = valid or rounds
            pool_r = sorted(pool_r, key=lambda x: (x["min_kbps"], -x["stalls"]))
            # 同一部剧测了 ≥3 轮时，丢掉最低那轮再取（避免一次抖动定命）；
            # 只测 1 轮（默认）时直接用该轮读数。
            sp = pool_r[1] if len(pool_r) >= 3 else pool_r[0]
            reads = [r["min_kbps"] for r in rounds]
            # 波动等级：极差越大越不可信，单给一个档位标签会掩盖这个事实
            lo, hi = (min(reads), max(reads)) if reads else (0, 0)
            spread = (hi / lo) if lo > 0 else 0
            p["reads"] = reads
            p["kbps_range"] = [lo, hi]
            p["stability"] = ("volatile" if spread >= 5
                              else "jittery" if spread >= 2
                              else "steady")
            if PLAY_ROUNDS > 1:
                log("      %d 轮读数 min_kbps=%s → 取 %d（波动 %.1f 倍 %s）"
                    % (len(rounds), "/".join(str(x) for x in reads),
                       sp["min_kbps"], spread, p["stability"]), verbose_only=True)
            p["rounds"] = len(rounds)
            thr = threshold_for_resolution(p.get("resolution") or rec.get("resolution"))
            p["thr_kbps"] = thr
            if sp["min_kbps"] >= thr and sp["stalls"] <= 3:
                p["verdict"] = "流畅"
            elif sp["min_kbps"] >= thr * 0.6 and sp["stalls"] <= 5:
                p["verdict"] = "偶卡"
            else:
                p["verdict"] = "卡顿"
            p.update(sp)
            # ---- TTFB 纳入判定（2026-12-03，依据豆包实测）----
            # 码率够但首字节要等 5 秒，用户感知就是「打不开」，
            # 不能因为峰值码率高就判流畅。TTFB 慢 → 降级。
            ttfb_ms = p.get("ttfb_ms") or 0
            if ttfb_ms > 0:
                base_verdict = p["verdict"]
                if ttfb_ms > TTFB_SLOW:                 # >5000ms
                    # 极慢：等同不可用
                    p["verdict"] = "卡顿"
                elif ttfb_ms > TTFB_OK and base_verdict == "流畅":
                    # 偏慢（2500-5000ms）：最多给到偶卡
                    p["verdict"] = "偶卡"
            log("      avg %dkbps / min %dkbps / 卡顿 %d 次 / 门槛 %dkbps / TTFB %dms → %s"
                % (sp.get("avg_kbps", 0), sp.get("min_kbps", 0),
                   sp.get("stalls", 0), thr, ttfb_ms, p["verdict"]), verbose_only=True)
            if worst is None or SEVERITY.get(p["verdict"], 0) < SEVERITY.get(worst, 3):
                worst, worst_sp = p["verdict"], p

        # ---- C 方案补测（2026-12-03）：对最差的那部剧再测 2 轮确认 ----
        # 目的：区分「真的差」和「恰好那轮网络抖」。
        # 实测同剧多轮波动 10-11 倍（红牛3：226~2447），单轮读数不可信；
        # 但如果补测后仍然差，那就是源的真问题，降档有据。
        if worst_sp is not None and os.environ.get(
                "PB_WORST_RECHECK", "1") not in ("0", "false", "False"):
            wm = worst_sp.get("m3u8")
            if wm:
                extra = []
                for _ in range(2):
                    time.sleep(PLAY_ROUND_GAP)
                    sp2 = sustained(wm, PLAY_SECONDS,
                                    segs_hint=worst_sp.get("_segs"))
                    if sp2:
                        extra.append(sp2)
                if extra:
                    all_reads = (worst_sp.get("reads") or []) + \
                                [e["min_kbps"] for e in extra]
                    # 剔除 0 值后取最差
                    valid = [r for r in all_reads if r > 0] or all_reads
                    best_effort = min(valid)
                    old_min = worst_sp.get("min_kbps") or 0
                    worst_sp["reads"] = all_reads
                    worst_sp["min_kbps"] = best_effort
                    lo, hi = min(all_reads), max(all_reads)
                    worst_sp["kbps_range"] = [lo, hi]
                    spread = (hi / lo) if lo > 0 else 0
                    worst_sp["stability"] = ("volatile" if spread >= 5
                                             else "jittery" if spread >= 2
                                             else "steady")
                    log("      最差剧补测 2 轮：%d → %d kbps（读数 %s，波动 %.1f 倍 %s）"
                        % (old_min, best_effort,
                           "/".join(str(x) for x in all_reads), spread,
                           worst_sp["stability"]), verbose_only=True)
                    # 补测后如果明显改善（≥1.5 倍），判定重算
                    if old_min and best_effort >= old_min * 1.5:
                        thr_w = worst_sp.get("thr_kbps") or 0
                        if thr_w:
                            if best_effort >= thr_w and worst_sp.get("stalls", 0) <= 3:
                                new_v = "流畅"
                            elif best_effort >= thr_w * 0.6 and worst_sp.get("stalls", 0) <= 5:
                                new_v = "偶卡"
                            else:
                                new_v = "卡顿"
                            if SEVERITY.get(new_v, 0) > SEVERITY.get(worst, 0):
                                log("      补测后判定上调：%s → %s"
                                    % (worst, new_v), verbose_only=True)
                                worst = new_v
                                worst_sp["verdict"] = new_v
                                rec["verdict"] = worst

        if worst:
            rec["verdict"] = worst
            rec["worst_verdict"] = worst
            # P1：判定取最差（保守，反映「最坏情况」）；
            # 但 avg_kbps 取所有成功片源的平均（反映「典型体验」）。
            # 只取最差那条的读数会让排序失真——一个片源慢不代表整体差。
            # 参考 yingsu：它对每条接口测 5 个链接后算平均值。
            ok_plays = [p for p in rec["_per_play"]
                        if p.get("ok") and "avg_kbps" in p]
            if ok_plays:
                rec["avg_kbps"] = int(sum(p["avg_kbps"] for p in ok_plays)
                                      / len(ok_plays))
                rec["min_kbps"] = min(p["min_kbps"] for p in ok_plays)
                rec["stalls"] = sum(p.get("stalls", 0) for p in ok_plays)
                rec["mb"] = round(sum(p.get("mb", 0) for p in ok_plays), 2)
                rec["plays_measured"] = len(ok_plays)
                # 2026-12-03 核验（问题 E）：单条结果加时间戳。
                # 之前只有顶层 at，无法判断「某个源上次测播放是什么时候」，
                # 也就不可能做「播放轮换」或清理过期记录。
                rec["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                # 2026-12-03 stability：跨剧读数的波动。
                # 3 部不同剧的 min_kbps 若是 1500/1500/1500，源稳定；
                # 若是 200/2400/1800，说明这个源时好时坏 ——
                # 单给「卡顿」或「流畅」都在撒谎，必须把这个事实记下来。
                vreads = [p["min_kbps"] for p in ok_plays if p.get("min_kbps")]
                if vreads:
                    vlo, vhi = min(vreads), max(vreads)
                    vspread = (vhi / vlo) if vlo > 0 else 0
                    # 2026-12-03 C 方案：综合稳定性 = max(跨剧波动, 最差剧多轮波动)
                    # 跨剧看内容差异，多轮看负载抖动，两者都算不稳定。
                    wreads = (worst_sp or {}).get("reads") or []
                    wlo = min([r for r in wreads if r > 0] or [0])
                    whi = max(wreads or [0])
                    wspread = (whi / wlo) if wlo > 0 else 0
                    spread_final = max(vspread, wspread)
                    rec["reads"] = vreads
                    rec["kbps_range"] = [vlo, vhi]
                    rec["stability"] = ("volatile" if spread_final >= 5
                                        else "jittery" if spread_final >= 2
                                        else "steady")
                    rec["stability_ratio"] = round(spread_final, 2)
                    if wspread > vspread:
                        # 记录是多轮抖动主导
                        rec["stability_source"] = "同剧多轮"
                    else:
                        rec["stability_source"] = "跨剧"
            for k in ("thr_kbps", "segments"):
                if k in worst_sp:
                    rec[k] = worst_sp[k]
        elif rec.get("plays_ok") == 0:
            rec["verdict"] = "不能播"
            rec["worst_verdict"] = "不能播"
        if i < len(playable):
            time.sleep(GAP)
    if _hb2:
        _hb2.stop()
    print("[持续播放] %d 个源，用时 %.0fs" % (len(playable), time.monotonic() - t1), flush=True)

    for rec in probed:
        rec.pop("_segs", None)
        # 清理每个片源上的临时字段（分片列表可能上千条，不能写进结果文件）
        for p in rec.get("_per_play") or []:
            p.pop("_segs", None)
        rec.pop("_per_play", None)
    results = probed
    print("  %-26s %-8s %-9s %-8s %-9s %s"
          % ("源", "片源", "起播", "判定", "稳定性", "备注"))
    for rec in results:
        plays_txt = ("%d/%d" % (rec.get("plays_ok", 0), rec.get("plays_tested", 0))
                     if rec.get("plays_tested", 0) > 1 else "-")
        stab = rec.get("stability") or "-"
        if rec.get("stability_ratio"):
            stab = "%s %.1fx" % (stab, rec["stability_ratio"])
        print("  %-26s %-8s %-9s %-8s %-9s %s" % (
            str(rec["name"])[:26], plays_txt,
            ("%dms" % rec["start_ms"]) if rec["ok"] else "-",
            rec.get("verdict", "-"), stab,
            (rec.get("note") or "")[:26]))

    # ---- 播放结果（累积）----
    merged = {}
    for r in (prev_pb.get("results") or []):
        merged[r.get("api")] = r
    for r in results:
        merged[r.get("api")] = r
    # 2026-12-03：把代表源的判定复制给被合并的镜像入口，
    # 保证同一后端的所有入口结论一致（否则会出现一个流畅一个卡顿）。
    mirror_copied = 0
    if backend_rep:
        for mirror_api, rep_api in backend_rep.items():
            src = merged.get(rep_api)
            if not src:
                continue
            dup = dict(src)
            dup["api"] = mirror_api
            dup["mirror_of"] = src.get("api")
            merged[mirror_api] = dup
            mirror_copied += 1
        if mirror_copied:
            print("[去重] 判定已同步给 %d 个镜像入口" % mirror_copied, flush=True)

    # 2026-12-03 核验（问题 34）：清理过期记录。
    # 实测 playback-sample 累积 169 条，但配置里只有 107 个源 ——
    # 62 条是已删除/合并源的历史数据，永远留着只会让文件膨胀、
    # 让「播放累计 N 条」这类统计失真。
    # 清理规则（两条任一满足即删）：
    #   1. 该 api 已不在 status.json 里（源被上游删了）
    #   2. 记录带 at 时间戳且超过 PB_KEEP_DAYS 天（默认 30）
    #      —— 老数据没有 at 字段，按第 1 条判断
    try:
        with open(STATUS, encoding="utf-8-sig") as _f:
            _live = {normalize_api(e.get("api", ""))
                     for e in (json.load(_f).get("sites") or [])}
    except (OSError, ValueError):
        _live = set()
    keep_days = int(os.environ.get("PB_KEEP_DAYS", "30"))
    cutoff = time.strftime("%Y-%m-%d %H:%M:%S",
                           time.localtime(time.time() - keep_days * 86400))
    dropped_dead = dropped_old = 0
    # 2026-12-03 核验（问题 38）：清理前做安全阀。
    # 实测出现过一次「移除 170 条」把 playback-sample 几乎清空的情况
    # （status 当时处于中间状态，导致 normalize 后全不匹配），
    # 靠远端仓库才恢复。这里加匹配率保护：
    # 如果「能匹配 status 的比例」低于 30%，说明 status 可能不可信，
    # 整轮跳过清理，避免误删历史数据。
    if _live and merged:
        # merged 的键是**原始 api**，_live 是**规范化后**的 —— 必须两边都规范化再比。
        # 2026-12-03 核验（问题 38）：初版直接拿原始键查规范集合，
        # 匹配率恒为 0，安全阀误触发（虽然保护了数据，但清理永远不生效）。
        _match = sum(1 for k in merged if normalize_api(k) in _live)
        _rate = _match / len(merged)
        if _rate < 0.30:
            print("[清理] ⚠ 匹配率仅 %.0f%%（%d/%d），status 可能处于中间状态，"
                  "跳过本轮清理" % (_rate * 100, _match, len(merged)), flush=True)
            _live = set()      # 置空 → 下面的清理逻辑不执行
        else:
            print("[清理] 匹配率 %.0f%%（%d/%d），执行清理"
                  % (_rate * 100, _match, len(merged)), flush=True)
    if _live:
        for k in list(merged.keys()):
            nk = normalize_api(k)
            if nk not in _live:
                merged.pop(k, None)
                dropped_dead += 1
                continue
            at = str((merged[k] or {}).get("at") or "")
            if at and at < cutoff:
                merged.pop(k, None)
                dropped_old += 1
    if dropped_dead or dropped_old:
        print("[清理] playback 记录：移除已下架源 %d 条、超过 %d 天的旧记录 %d 条"
              % (dropped_dead, keep_days, dropped_old), flush=True)

    all_pb = list(merged.values())
    played = [r for r in all_pb if "avg_kbps" in r]
    pb_payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        # 2026-12-04：把「这批数据从哪测的」写进产物本身。
        # 豆包 16 的核心建议 —— 此前所有数据都没记录出口，
        # 导致「不知道是东京还是南京」，排查了整个下午。
        "probe": net.probe_mode(),
        "sampled": len(results),
        "pool": len(pool),
        "playable": sum(1 for r in results if r["ok"]),
        "sustained_tested": len([r for r in results if "avg_kbps" in r]),
        "smooth": sum(1 for r in results if r.get("verdict") == "流畅"),
        "occasional": sum(1 for r in results if r.get("verdict") == "偶卡"),
        "stalled": sum(1 for r in results if r.get("verdict") == "卡顿"),
        "unplayable": sum(1 for r in results if r.get("verdict") == "不能播"),
        "plays_per_source": PLAYS,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "cumulative": len(all_pb),
        "note": "抽样检测：只验证三关全通与内容格式，不等于能解码播放；"
                "每个源测 %d 条片源取最差判定（多线路保守口径）；"
                "判定四档对齐豆包严谨档：流畅(min≥门槛且卡顿≤3) / 偶卡(min≥门槛×0.6且卡顿≤5) / "
                "卡顿(其余)/不能播，门槛按分辨率短边（≥1000=2500/≥700=1200/≥400=600/其他800）"
                % PLAYS,
        "results": all_pb,
    }
    with open(OUT_PB, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pb_payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # ---- 分辨率结果（累积）----
    res_merged = {}
    for e in (prev_res.get("entries") or []):
        res_merged[e.get("api")] = e
    for r in results:
        res_merged[r["api"]] = {
            "api": r["api"], "name": r.get("name"),
            "resolutions": [], "orientation": r.get("orientation", ""),
            "max_bandwidth": (r.get("declared_kbps") or 0) * 1000,
            "declared_kbps": r.get("declared_kbps", 0),
        }
        if r.get("resolution"):
            w, h = (int(x) for x in r["resolution"].split("x"))
            res_merged[r["api"]]["max_w"] = w
            res_merged[r["api"]]["max_h"] = h
    all_res = list(res_merged.values())
    with_res = [r for r in all_res if r.get("orientation")]
    vertical = [r for r in with_res if r["orientation"] == "竖屏"]
    res_payload = {
        "at": pb_payload["at"],
        "total": len(all_res),
        "with_resolution": len(with_res),
        "vertical": len(vertical),
        "vertical_ratio": round(len(vertical) / len(with_res), 2) if with_res else 0,
        "note": "分辨率取自 m3u8 的 RESOLUTION 标签；bandwidth 为源自报，可能虚标",
        "entries": all_res,
    }
    with open(OUT_RES, "w", encoding="utf-8", newline="\n") as f:
        json.dump(res_payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print()
    print("[完成] 本轮 %d 个，可播 %d；用时 %.0fs"
          % (len(results), pb_payload["playable"], pb_payload["elapsed_sec"]))
    print("  判定：流畅 %d，偶卡 %d，卡顿 %d，不能播 %d"
          % (pb_payload["smooth"], pb_payload["occasional"],
             pb_payload["stalled"], pb_payload["unplayable"]))
    print("  播放累计 %d 条（能播 %d）"
          % (len(all_pb), sum(1 for r in all_pb if r.get("ok"))))
    print("  分辨率累计 %d 条（有分辨率 %d，竖屏 %d）"
          % (len(all_res), len(with_res), len(vertical)))
    print("输出：%s" % OUT_PB)
    print("输出：%s" % OUT_RES)
    return 0


# 2026-12-04：确认本批从国内直连视角跑（非 CN 出口直接中止）
net.assert_direct()

if __name__ == "__main__":
    sys.exit(main())
