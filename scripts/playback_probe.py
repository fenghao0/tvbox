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
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OUT_PB = os.path.join(ROOT, "config", "playback-sample.json")
OUT_RES = os.path.join(ROOT, "config", "resolution-map.json")

sys.path.insert(0, HERE)
from playback_verify import sniff, extract_m3u8  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}

TIMEOUT = int(os.environ.get("PB_TIMEOUT", "8"))
CAP = 2 * 1024 * 1024
SAMPLE_N = int(os.environ.get("PB_SAMPLE_N", "12"))
PLAY_SECONDS = int(os.environ.get("PB_PLAY_SECONDS", "8"))
# 每个源测几条片源：
#   1 = 只测第一条（最快，但单样本不可靠）
#   2 = 测前两条取最差（日常默认：比 1 可靠，比 3 省 1/3 时间）
#   3 = 测前三条取最差（周度细测用）
# 参考豆包 probe_play_multi.py 与 yingsu（每接口测 5 个链接算平均）。
PLAYS = int(os.environ.get("PB_PLAYS", "2"))
GAP = float(os.environ.get("PB_GAP", "2"))
WARMUP = float(os.environ.get("PB_WARMUP", "3"))

# 分辨率门槛（kbps）：≤480P 600 / 720P 1200 / 1080P 2500
THR_BY_RES = {"480": 600, "720": 1200, "1080": 2500}
DEFAULT_THR = 800   # 无分辨率时用默认门槛（对齐豆包严谨档的 else 800）


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def get(url, cap=CAP, timeout=None):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout or TIMEOUT) as r:
        return r.read(cap), (r.headers.get("Content-Type") or "").lower()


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
        body, _ = get(child, cap=64 * 1024)
    except Exception:  # noqa: BLE001
        return m3u8, text, segs_of(text)
    child_text = body.decode("utf-8", "replace")
    return resolve_m3u8(child, child_text, depth + 1)


def segs_of(text):
    """从 m3u8 文本取分片地址（非注释行）。"""
    return [l.strip() for l in text.splitlines()
            if l.strip() and not l.startswith("#")]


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


def sustained(m3u8, seconds, segs_hint=None):
    """持续拉流若干秒，统计平均/最低速率与卡顿次数。丢前 WARMUP 秒。"""
    try:
        body, _ = get(m3u8, cap=64 * 1024)
    except Exception:  # noqa: BLE001
        return None
    segs = segs_hint or [l.strip() for l in body.decode("utf-8", "replace").splitlines()
                          if l.strip() and not l.startswith("#")]
    if not segs:
        return None
    # 2026-12-03：分片路径可能是根相对（/xxx/yyy.ts）或子目录相对，
    # 字符串拼接会拼出错误 URL（实测大量 404）。urljoin 正确处理两者。
    base = m3u8
    rates, total_bytes = [], 0
    t_start = time.monotonic()
    t_end = t_start + seconds
    i = 0
    seg_timeout = min(TIMEOUT, 5)
    while time.monotonic() < t_end:
        seg = segs[i % len(segs)]
        url = seg if seg.startswith("http") else urllib.parse.urljoin(base, seg)
        t1 = time.monotonic()
        try:
            data, _ = get(url, cap=CAP, timeout=seg_timeout)
        except Exception:  # noqa: BLE001
            data = b""
        dt = max(0.05, time.monotonic() - t1)
        kbps = len(data) * 8 / dt / 1000.0
        total_bytes += len(data)
        if time.monotonic() - t_start > WARMUP:
            rates.append(kbps)
        i += 1
    if not rates:
        return None
    mean = sum(rates) / len(rates)
    return {"segments": len(rates), "avg_kbps": int(mean),
            "min_kbps": int(min(rates)),
            "stalls": sum(1 for r in rates if r < mean * 0.6),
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
    rec = {"name": entry.get("name"), "api": api, "ok": False, "stage": "",
           "kind": "", "m3u8": "", "note": "", "segments": 0,
           "start_ms": 0, "bytes": 0,
           "orientation": "", "resolution": "", "declared_kbps": 0,
           "plays_tested": 0, "plays_ok": 0, "worst_verdict": ""}
    t0 = time.monotonic()
    try:
        body, _ = get(build(api, ac="list"), cap=2_000_000)
        data = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
        lst = data.get("list") or []
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "list"
        rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        return rec
    if not lst:
        rec["stage"] = "list"
        rec["note"] = "列表为空"
        return rec

    # 多片源：取列表前 plays 条，每条各测一次
    samples = [s for s in lst[:max(1, plays)] if s.get("vod_id")]
    if not samples:
        samples = [lst[0]]

    per_play = []      # 每条片源的探测结果
    for sample in samples:
        one = _probe_one_play(api, sample)
        per_play.append(one)

    # 汇总：任一成功就算源可用；分辨率/方向取第一个成功的
    ok_ones = [p for p in per_play if p["ok"]]
    rec["plays_tested"] = len(per_play)
    rec["plays_ok"] = len(ok_ones)
    if ok_ones:
        rec.update({k: ok_ones[0][k] for k in
                    ("ok", "stage", "kind", "m3u8", "segments", "start_ms",
                     "bytes", "orientation", "resolution", "declared_kbps")})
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


def _probe_one_play(api, sample):
    """测单个片源：详情 → m3u8 → 首片。"""
    rec = {"ok": False, "stage": "", "kind": "", "m3u8": "", "note": "",
           "segments": 0, "start_ms": 0, "bytes": 0,
           "orientation": "", "resolution": "", "declared_kbps": 0}
    t0 = time.monotonic()
    try:
        dbody, _ = get(build(api, ac="detail", ids=sample.get("vod_id")), cap=2_000_000)
        det = json.loads(dbody.decode("utf-8", "replace").lstrip("\ufeff"))
        play = str((det.get("list") or [{}])[0].get("vod_play_url") or "")
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "detail"
        rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        return rec

    cands = all_m3u8(play)
    if not cands:
        rec["stage"] = "detail"
        rec["note"] = "无 m3u8 直链"
        return rec

    for m3u8 in cands:
        rec["m3u8"] = m3u8
        try:
            mbody, _ = get(m3u8, cap=64 * 1024)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "m3u8"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            continue
        text = mbody.decode("utf-8", "replace")
        kind = sniff(mbody)
        if kind == "html":
            real = extract_m3u8(text)
            if real:
                m3u8 = real
                rec["m3u8"] = real
                try:
                    mbody, _ = get(m3u8, cap=64 * 1024)
                    text = mbody.decode("utf-8", "replace")
                    kind = sniff(mbody)
                except Exception:  # noqa: BLE001
                    rec["stage"] = "m3u8"
                    rec["note"] = "解析后仍不可达"
                    continue
        if kind != "m3u8":
            rec["stage"] = "m3u8"
            rec["note"] = "非 m3u8（%s）" % kind
            continue

        # 分辨率（同一份 m3u8，不用额外请求）
        res = parse_m3u8_resolutions(text)
        if res:
            best = max(res, key=lambda r: r["w"] * r["h"])
            rec["orientation"] = orientation_of(best["w"], best["h"])
            rec["resolution"] = "%dx%d" % (best["w"], best["h"])
            rec["declared_kbps"] = max(r["bandwidth"] for r in res) // 1000

        # P2：master playlist 要再钻一层才能拿到真正的分片
        real_url, real_text, real_segs = resolve_m3u8(m3u8, text)
        if real_segs:
            m3u8 = real_url
            text = real_text
            rec["m3u8"] = real_url
        segs = segs_of(text)
        rec["segments"] = len(segs)
        if not segs:
            rec["stage"] = "segment"
            rec["note"] = "m3u8 无分片"
            continue
        base = m3u8
        seg = segs[0] if segs[0].startswith("http") else urllib.parse.urljoin(base, segs[0])
        try:
            sbody, sctype = get(seg)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "segment"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            continue
        skind = sniff(sbody)
        if skind == "other" and sctype.startswith("video/") and len(sbody) >= 256 * 1024:
            skind = "ts-encrypted"
        if skind not in ("ts", "mp4", "flv", "m3u8", "ts-encrypted"):
            rec["stage"] = "segment"
            rec["note"] = "分片非视频（%s %dB）" % (skind, len(sbody))
            continue

        rec.update({"ok": True, "stage": "ok", "kind": skind,
                    "bytes": len(sbody),
                    "start_ms": int((time.monotonic() - t0) * 1000),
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
        for rec in executor.map(lambda e: probe_source(e, PLAYS), picked):
            probed.append(rec)
            print("  探测 %-26s %-6s %s" % (
                str(rec["name"])[:26], "可播" if rec["ok"] else "失败",
                rec.get("note", "")[:40]), flush=True)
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
    for i, rec in enumerate(playable, 1):
        worst, worst_sp = None, None
        for p in rec["_per_play"]:
            if not p.get("ok") or not p.get("m3u8"):
                continue
            segs = p.pop("_segs", None)
            sp = sustained(p["m3u8"], PLAY_SECONDS, segs_hint=segs)
            if not sp:
                continue
            thr = threshold_for_resolution(p.get("resolution") or rec.get("resolution"))
            p["thr_kbps"] = thr
            if sp["min_kbps"] >= thr and sp["stalls"] <= 3:
                p["verdict"] = "流畅"
            elif sp["min_kbps"] >= thr * 0.6 and sp["stalls"] <= 5:
                p["verdict"] = "偶卡"
            else:
                p["verdict"] = "卡顿"
            p.update(sp)
            if worst is None or SEVERITY.get(p["verdict"], 0) < SEVERITY.get(worst, 3):
                worst, worst_sp = p["verdict"], p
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
            for k in ("thr_kbps", "segments"):
                if k in worst_sp:
                    rec[k] = worst_sp[k]
        elif rec.get("plays_ok") == 0:
            rec["verdict"] = "不能播"
            rec["worst_verdict"] = "不能播"
        if i < len(playable):
            time.sleep(GAP)
    print("[持续播放] %d 个源，用时 %.0fs" % (len(playable), time.monotonic() - t1), flush=True)

    for rec in probed:
        rec.pop("_segs", None)
        rec.pop("_per_play", None)
    results = probed
    print("  %-26s %-8s %-9s %-8s %s" % ("源", "片源", "起播", "判定", "备注"))
    for rec in results:
        plays_txt = ("%d/%d" % (rec.get("plays_ok", 0), rec.get("plays_tested", 0))
                     if rec.get("plays_tested", 0) > 1 else "-")
        print("  %-26s %-8s %-9s %-8s %s" % (
            str(rec["name"])[:26], plays_txt,
            ("%dms" % rec["start_ms"]) if rec["ok"] else "-",
            rec.get("verdict", "-"),
            (rec.get("note") or "")[:30]))

    # ---- 播放结果（累积）----
    merged = {}
    for r in (prev_pb.get("results") or []):
        merged[r.get("api")] = r
    for r in results:
        merged[r.get("api")] = r
    all_pb = list(merged.values())
    played = [r for r in all_pb if "avg_kbps" in r]
    pb_payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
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
    print("[输出] %s" % OUT_PB)
    print("[输出] %s" % OUT_RES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
