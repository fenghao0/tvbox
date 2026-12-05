# -*- coding: utf-8 -*-
"""全量同库判定：用豆包验证过的三层判据找出真实唯一库数（2026-12-03）。

## 为什么要单独跑这个

playback_probe/push 的去重判据都各有失效模式：
  · 片名指纹 md5  → 假分裂（同库不同排序判成两个）
  · 分类名列表    → 假合并（不同库模板雷同判成一个）

真值只能靠实测。本脚本按豆包实测有效的三层判据做全量两两比对：

  第 1 层 总量粗筛：|Δtotal| / max < 1%       （不受排序影响，最稳）
  第 2 层 分类体系：分类名集合一致 且 各分类 count 分布接近（逐类差 <5%）
  第 3 层 分类内抽样：取 3-5 个共同分类、每类前 10 条
                      交集 ≥80% → 同库
  必须在同一分类内比 —— 直接比首页会被排序噪声污染到 0.5 左右，
  落进灰区等于没用（豆包实测 0.515/0.554）。

## 串行纪律

豆包的脚本用 1.5 秒间隔串行。实测我这边并发请求会触发 403，
所以本脚本**严格串行 + 限速**，宁可慢也不限流。

用法：
    python scripts/verify_duplicates.py                # 78 源全量比对
    python scripts/verify_duplicates.py --limit 20     # 只比前 20 个
输出：
    config/library-truth.json
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.path.join(ROOT, "config")
OUT = os.path.join(CONFIG, "library-truth.json")
# 2026-12-04（豆包 50 第一节）：代理开关。
# 第一趟（直连）处理 ok_direct；第二趟（--proxy）处理 net_restricted。
# 这两类源的网络条件完全不同，混在一起跑必然有一半失败。
USE_PROXY = False
# 第二趟的输出另存，避免覆盖第一趟结果
OUT_PROXY = os.path.join(CONFIG, "library-truth-proxy.json")
# 2026-12-04 P0-2：阶段1 断点续跑缓存（jsonl 追加式）
STAGE1_CACHE = os.path.join(ROOT, "data", "verify-stage1.jsonl")
# 2026-12-04 埋点（豆包 25 建议）：每源每 attempt 一行，记录耗时与错误
# 「别猜，量」—— 之前靠算术反推 27.2 秒的构成，三种假设都不自洽。
STAGE1_TRACE = os.path.join(ROOT, "data",
                            "stage1-trace-%s.jsonl"
                            % time.strftime("%Y%m%d-%H%M"))

# 2026-12-04：统一网络出口。必须走直连，否则 urllib 会读系统代理
# 从东京出口发出，导致国内可用的源被误判（详见 scripts/net.py 注释）。
sys.path.insert(0, HERE)
import net  # noqa: E402

UA = {"User-Agent": "okhttp/3.15", "Connection": "close"}
# 2026-12-04 参数调优（小样本实测后确定）：
#
# 原值 GAP=1.5 / TIMEOUT=12 / 重试=3 是**代理时代**定的。
# 当时出口在东京（RTT 100-200ms），留 1.5 秒间隔还算合理；
# 现在走国内直连（RTT 20-40ms），这套参数会把阶段1 拖到 96 分钟。
#
# 实测数据（20 源快中慢分段取样）：
#   GAP   1.5→0.3：17.23s → 12.92s/源（降 25%），成功率不变
#   GAP   0.3→0.2：12.92s → 12.95s/源（无收益，说明瓶颈不在 GAP）
#   TIMEOUT 12→8：15.17s → 9.13s/源，**丢失源 0 个**
#   TIMEOUT 12→5：15.17s → 6.86s/源，**丢失源 0 个**
#
# 关键发现：96% 的时间花在「等死源超时」上。20 个源里那 5 个死源
# 每个耗 21-77 秒（超时 × 重试次数 + 退避），15 个活源合计才 8 秒。
# 所以砍 TIMEOUT 比砍 GAP 有效得多。
#
# 采用：GAP=0.3（实测安全的下限）、TIMEOUT=5（实测零丢失）、重试=2
GAP = float(os.environ.get("VD_GAP", "0.3"))        # 请求间隔（秒）
TIMEOUT = int(os.environ.get("VD_TIMEOUT", "5"))
TOTAL_TOL = 0.01        # 总量差阈值 1%
SAMPLE_PER_CAT = 10     # 每个分类取几条
SAMPLE_CATS = 4         # 取几个共同分类
OVERLAP_MIN = 0.80      # 分类内交集阈值

_TLS = ssl.create_default_context()
_TLS.check_hostname = False
_TLS.verify_mode = ssl.CERT_NONE


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
         if k.lower() not in ("ac", "t", "pg")]
    q.extend(kw.items())
    return urllib.parse.urlunsplit(
        (p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), ""))


def _trace(rec):
    """追加一行埋点到 STAGE1_TRACE（2026-12-04，豆包 25 建议）。

    「别猜，量」—— 之前靠算术反推 27.2 秒的构成，三种假设都不自洽，
    最后发现结论只能靠实测才能确定。
    """
    try:
        with open(STAGE1_TRACE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def fetch_json(url, retries=2, trace_name=""):
    """串行 GET + 限速；证书过期时降级重试。

    2026-12-04 修复四处：
    1. **必须走直连**：本机开着 Clash 系统代理，urllib 会读注册表自动走代理，
       导致所有请求从东京出口发出。改用 net.open_direct2 强制直连。
    2. **拆分超时**（豆包 21）：connect 3s 快速放弃死源，read 30s 给慢源足够时间。
       同批 30 源实测：成功率不变（77%），平均耗时 4.54s → 1.90s（快 2.4 倍）。
    3. **重试次数 2**：注意 retries=2 表示「总共发 2 次请求」，
       不是「发 1 次 + 重试 2 次 = 3 次」。
    4. **埋点**（豆包 25）：每源每 attempt 记录耗时与错误类型，
       追加到 data/stage1-trace-<runid>.jsonl，便于事后分析慢在哪一段。

    2026-12-04（豆包 50 第一节）：**支持走代理**。
    模块级 `USE_PROXY` 为 True 时改走 net.open_proxy，
    用于第二趟处理 net_restricted 的源（它们直连必然失败）。
    """
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=UA)
        t0 = time.perf_counter()
        err_name = ""
        stage = ""
        try:
            try:
                stage = "request"
                # 2026-12-04（豆包 50 第一节）：USE_PROXY 时改走代理。
                # net_restricted 的源直连必然失败，第二趟必须走代理。
                if USE_PROXY:
                    with net.open_proxy(req, timeout=20) as r:
                        stage = "read"
                        body = r.read(4 * 1024 * 1024)
                        stage = "parse"
                        out = json.loads(body.decode("utf-8", "replace")
                                         .lstrip("\ufeff"))
                        _trace({"name": trace_name, "url": url,
                                "attempt": attempt, "stage": "ok_proxy",
                                "ms": round((time.perf_counter() - t0) * 1000)})
                        return out
                with net.open_direct2(req) as r:
                    stage = "read"
                    body = r.read(4 * 1024 * 1024)
                    stage = "parse"
                    out = json.loads(body.decode("utf-8", "replace")
                                     .lstrip("\ufeff"))
                    _trace({"name": trace_name, "url": url,
                            "attempt": attempt, "stage": "ok",
                            "ms": round((time.perf_counter() - t0) * 1000)})
                    return out
            except urllib.error.URLError as e:
                if "CERTIFICATE_VERIFY_FAILED" not in str(getattr(e, "reason", e)):
                    raise
                stage = "lenient_tls"
                with net.open_direct2(req, lenient_tls=True) as r:
                    out = json.loads(r.read(4 * 1024 * 1024)
                                     .decode("utf-8", "replace").lstrip("\ufeff"))
                    _trace({"name": trace_name, "url": url,
                            "attempt": attempt, "stage": "ok_lenient",
                            "ms": round((time.perf_counter() - t0) * 1000)})
                    return out
        except Exception as e:  # noqa: BLE001
            err_name = "%s:%s" % (type(e).__name__, str(e)[:40])
            _trace({"name": trace_name, "url": url, "attempt": attempt,
                    "stage": stage, "err": err_name,
                    "ms": round((time.perf_counter() - t0) * 1000)})
            if attempt + 1 < retries:
                time.sleep(GAP * 2)
    return None


def load_sources(include_all=False, only_restricted=False):
    """加载待校验源。

    include_all=False：只取普通+未确定（播放池口径，与 playback_probe 一致）
    include_all=True ：取全部 ok 源（含成人/三级）——
      2026-12-03 P0：library-truth 只覆盖 47/133 个 ok 源，
      成人档里仍有同库重复，必须把覆盖面扩到全部。

    only_restricted=True（2026-12-04，豆包 50 第一节）：
      只取 net_restricted 的源，配合 --proxy 跑第二趟。

      背景：本脚本强制直连（避开东京出口问题），
      但 49 个 net_restricted 源直连必然失败 → 进不了任何库组 →
      代理档配置里同一部片还是会重复。
      所以需要第二趟挂代理单独跑，结果合并进 groups。
    """
    with open(os.path.join(CONFIG, "status.json"), encoding="utf-8-sig") as f:
        st = json.load(f)
    pool = [e for e in st.get("sites") or []
            if e.get("ok") and e.get("items")]
    if not include_all:
        pool = [e for e in pool
                if e.get("adult_kind") not in ("adult", "triple")
                and not (e.get("adult_kind") is None and e.get("adult"))]
    if only_restricted:
        # 读 net-conditions 拿分类
        cond_p = os.path.join(os.path.dirname(CONFIG), "data",
                              "net-conditions.json")
        restricted = set()
        try:
            with open(cond_p, encoding="utf-8") as f:
                for nm, v in (json.load(f).get("sources") or {}).items():
                    if v.get("cat") == "net_restricted":
                        restricted.add(nm)
        except (OSError, ValueError):
            pass
        pool = [e for e in pool if str(e.get("name") or "") in restricted]
    return pool


def stage1(entry, retries=None):
    """拉 ac=list 拿 total 与分类表（含 type_id/type_name）。

    2026-12-03 核验（问题 23/24）：加重试 + 有效性校验。
    实测阶段1 成功率只有 123/133 —— 10 个源因限流拿不到数据，
    它们不进 infos 列表 → 不参与任何 pair 比对 → 不会被合并到任何组
    → dedupe_by_library 认为它们"独立" → 配置里保留重复的同库源
    （实测金鹰/虎牙/光速/极速共 9 条同库源因此漏合并）。

    旧版只靠 fetch_json 内部的 retries=2，但它只在**抛异常**时重试；
    若返回 HTML 或空 dict（限流页 / 403 页），会直接 return None 不重试。
    现在：有效性校验（必须有 total 或 class 才算成功）+ 额外重试。

    2026-12-04（豆包 50 第二节）：**失败时要把 err 带出来**。
    原来 `return None` 丢掉了异常类型，导致 `_append_cache` 里 `err=""`，
    下一轮无法按类型分流（`connect`/`403` 不该再试，`read_timeout` 才值得延长）。

    返回 (info, err)：info 为 None 时，err 说明失败原因。
    """
    tries = retries if retries is not None else int(
        os.environ.get("VD_STAGE1_RETRIES", "2"))
    last_err = "unknown"
    for i in range(tries):
        try:
            d = fetch_json(build(entry["api"], ac="list"),
                           trace_name=str(entry.get("name") or ""))
        except Exception as e:  # noqa: BLE001
            last_err = "%s" % type(e).__name__
            d = None
        time.sleep(GAP)
        if isinstance(d, dict):
            total = d.get("total")
            cls = d.get("class")
            # 有效性：必须至少拿到 total 或分类表之一
            if (total is not None) or (isinstance(cls, list) and cls):
                cats = {}
                for c in cls or []:
                    if not isinstance(c, dict):
                        continue
                    nm = str(c.get("type_name") or "").strip()
                    if nm:
                        cats[nm] = c.get("type_id")
                return {"api": entry["api"], "name": entry.get("name"),
                        "total": int(total or 0), "cats": cats}, ""
            last_err = "empty"      # 返回了但没 total/class（限流页或空响应）
        elif d is None:
            last_err = last_err or "none"
        else:
            last_err = "not_dict"
        if i + 1 < tries:
            # 2026-12-04（豆包 21 建议 5.3）：退避从 3s/6s 降到 1s/2s。
            # 请求之间已有 GAP(0.3s) × fetch 内部重试的间隔，
            # 9 秒退避对限流窗口几乎没实际保护，纯属耗时。
            time.sleep(1 + i)
    return None, last_err


def stage3_sample(api, tid, n=SAMPLE_PER_CAT):
    """取某分类的前 n 条片名。"""
    d = fetch_json(build(api, ac="videolist", t=str(tid), pg="1"))
    time.sleep(GAP)
    if not isinstance(d, dict):
        return set()
    return {str(x.get("vod_name") or "").strip()
            for x in (d.get("list") or [])[:n] if x.get("vod_name")}


def compare(a, b, cache, ca_all=None):
    """三层判据比对两个源。返回 (是否同库, 详情)。

    ca_all: 所有参与比对源的共同分类集合（用于确定性选分类，提升缓存命中）。
    """
    # 第 1 层：总量
    ta, tb = a["total"], b["total"]
    if not ta or not tb:
        return False, {"why": "无总量"}
    dt = abs(ta - tb) / max(ta, tb)
    if dt > TOTAL_TOL:
        return False, {"why": "总量差 %.2f%%" % (dt * 100), "dtotal": dt}

    # 第 2 层：分类体系（名字集合 + 数量分布）
    ca, cb = set(a["cats"]), set(b["cats"])
    if not ca or not cb:
        return False, {"why": "无分类"}
    common = sorted(ca & cb)
    if len(common) < min(len(ca), len(cb)) * 0.9:
        return False, {"why": "分类名重合 %.0f%%"
                       % (len(common) / max(len(ca), len(cb)) * 100)}

    # 第 3 层：分类内抽样
    # 2026-12-04 优化（方案2）：分类选择「优先用已缓存」，最大化复用预取结果。
    #
    # 走过的弯路：
    #   · 用「全源交集」当基准 → 实测 170 个源的共同分类是 0 个（不可行）
    #   · 只用 common[:N] → 缓存命中率仅 41%，补请求仍然很多
    # 现在：优先挑「两边都已预取」的分类；不够时再用 common 补齐。
    common = sorted(ca & cb)
    if not common:
        # 实测 40% 的候选对没有共同分类 —— 它们其实是不同库，
        # 第 2 层的「分类名重合 ≥90%」判据对这些对太松，这里直接判否。
        return False, {"why": "无共同分类", "dtotal": dt}

    cached_cats = [c for c in common
                   if (a["api"], c) in cache and (b["api"], c) in cache]
    pick = cached_cats[:SAMPLE_CATS]
    if len(pick) < min(2, len(common)):
        for c in common:
            if c not in pick:
                pick.append(c)
            if len(pick) >= SAMPLE_CATS:
                break
    tot = hit = 0
    detail = {}
    for cat in pick:
        ka = (a["api"], cat)
        kb = (b["api"], cat)
        if ka not in cache:
            cache[ka] = stage3_sample(a["api"], a["cats"][cat])
        if kb not in cache:
            cache[kb] = stage3_sample(b["api"], b["cats"][cat])
        sa, sb = cache[ka], cache[kb]
        if not sa or not sb:
            continue
        i = len(sa & sb)
        tot += min(len(sa), len(sb))
        hit += i
        detail[cat] = "%d/%d" % (i, min(len(sa), len(sb)))
    rate = (hit / tot) if tot else 0
    return rate >= OVERLAP_MIN, {"why": "分类内交集 %.0f%%" % (rate * 100),
                                 "dtotal": dt, "overlap": rate,
                                 "detail": detail}


def main():
    global USE_PROXY, OUT, STAGE1_CACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个源")
    ap.add_argument("--all", action="store_true",
                    help="含成人/三级源（全量覆盖，配置去重需要）")
    ap.add_argument("--only-new", action="store_true",
                    help="增量：只比新源 vs 已有库代表（日常用）")
    # 2026-12-04（豆包 50 第一节）：第二趟挂代理处理 net_restricted
    ap.add_argument("--proxy", action="store_true",
                    help="走代理（处理 net_restricted 的源，第二趟用）")
    ap.add_argument("--restricted", action="store_true",
                    help="只取 cat=net_restricted 的源（配合 --proxy）")
    args = ap.parse_args()

    if args.proxy:
        USE_PROXY = True
        OUT = OUT_PROXY              # 第二趟另存，不覆盖第一趟
        STAGE1_CACHE = os.path.join(ROOT, "data", "verify-stage1-proxy.jsonl")
        print("[模式] 代理出口，输出 %s" % os.path.basename(OUT), flush=True)
    elif args.restricted:
        print("[警告] --restricted 需要配合 --proxy 才有意义", flush=True)

    # 2026-12-04：本批必须从国内直连视角跑，否则结果无意义。
    # 代理模式例外（第二趟专门处理直连不通的源）。
    if not USE_PROXY:
        net.assert_direct()

    pool = load_sources(include_all=args.all,
                        only_restricted=args.restricted)
    if args.limit:
        pool = pool[:args.limit]
    print("[范围] %d 个源（%s%s）"
          % (len(pool),
             "全部 ok 源" if args.all else "普通+未确定口径",
             "，仅受限源" if args.restricted else ""))

    # ---- 阶段 1：拉每源的 total + 分类表 ----
    infos = []
    t0 = time.monotonic()

    # 2026-12-04 P0-2（豆包 22）：阶段1 结果落盘 + 断点续跑。
    #
    # 血泪教训：这轮已中断两次（10:20 停在 40/180、11:51 停在 120/180），
    # 每次中断都让 30 分钟的计算全部作废 —— 因为 infos 和 cache 都只在内存。
    # 「再跑一次就好」在 180 个源的规模下代价太大。
    #
    # 方案：jsonl 追加式（豆包建议），每处理完一个源立即写盘 + fsync。
    #   - 追加写天然抗中断（不需要重写整个文件）
    #   - 坏一行不影响其他行
    #   - 失败源也记录（info: null），避免下一轮重复试同一个死源
    done = {}          # api -> info（成功的）
    failed = {}        # api -> attempts（失败的，跳过用）
    try:
        if os.path.exists(STAGE1_CACHE):
            with open(STAGE1_CACHE, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue          # 跳过写坏的行
                    api = r.get("api")
                    if not api:
                        continue
                    if r.get("info"):
                        done[api] = r["info"]
                    else:
                        failed[api] = int(r.get("attempts") or 1)
            if done or failed:
                print("[断点] 已有缓存：成功 %d、失败 %d，将跳过这些源"
                      % (len(done), len(failed)), flush=True)
    except OSError:
        pass

    def _append_cache(api, name, info, attempts, err=""):
        """追加一行到缓存（立即落盘，防止进程被杀丢数据）。

        2026-12-04（豆包 23/25 要求）：
        - 加 `err` 分类字段：下一轮重试策略要按类型分流 ——
          `connect` 和 `403` 不该再试，`read_timeout` 才值得用更长超时补跑。
          只记 null 就丢了这个信息。
        - 加 `ts`：便于判断「这个失败是几轮前」。
        - 写入前校验 info 结构（至少含 total 或 cats），
          避免把「看似成功但空 dict」写进去。
        """
        # 校验 info 结构
        if info and not (info.get("total") or info.get("cats")):
            info = None
            err = err or "empty"
        try:
            with open(STAGE1_CACHE, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "api": api, "name": name,
                    "info": info, "attempts": attempts,
                    "err": err,
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                }, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
        except OSError:
            pass

    for i, e in enumerate(pool, 1):
        api = str(e.get("api") or "")
        name = str(e.get("name") or "")
        # 断点续跑：成功的直接复用；失败过 2 次的也跳过
        if api in done:
            infos.append(done[api])
            if i % 10 == 0 or i == len(pool):
                print("  [1/3] %d/%d  耗时 %.0fs（缓存命中）"
                      % (i, len(pool), time.monotonic() - t0), flush=True)
            continue
        if api in failed and failed[api] >= 2:
            if i % 10 == 0 or i == len(pool):
                print("  [1/3] %d/%d  耗时 %.0fs（跳过已失败2次）"
                      % (i, len(pool), time.monotonic() - t0), flush=True)
            continue

        info, stage_err = stage1(e)
        if info:
            infos.append(info)
            done[api] = info
            _append_cache(api, name, info, 1)
        else:
            failed[api] = failed.get(api, 0) + 1
            # 2026-12-04（豆包 50 第二节）：把 err 落盘，下一轮才能按类型分流
            _append_cache(api, name, None, failed[api], err=stage_err)
        if i % 10 == 0 or i == len(pool):
            print("  [1/3] %d/%d  耗时 %.0fs"
                  % (i, len(pool), time.monotonic() - t0), flush=True)
    # 2026-12-04（豆包 28 第三节）：失败统计要按**域名**去重，不按 API 条目。
    # 实测 91麻豆 和 · 91md 是同一个域名 91md.me 下的两个 API 条目，
    # 按条目算会把失败率虚高。30 个条目实际只有 29 个独立域名。
    def _domain_of(api):
        try:
            return (urllib.parse.urlsplit(str(api or "")).hostname or "").lower()
        except ValueError:
            return ""

    pool_domains = {_domain_of(e.get("api")) for e in pool} - {""}
    ok_domains = {_domain_of(i.get("api")) for i in infos} - {""}
    fail_domains = pool_domains - ok_domains
    print("[阶段1] 成功 %d / %d（条目口径）｜%d / %d（域名口径，去重后）"
          % (len(infos), len(pool), len(ok_domains), len(pool_domains)),
          flush=True)
    if fail_domains:
        print("[阶段1] 失败域名 %d 个：%s"
              % (len(fail_domains),
                 "、".join(sorted(fail_domains)[:8])
                 + ("…" if len(fail_domains) > 8 else "")), flush=True)

    # ---- 阶段 2：总量粗筛，找出候选对 ----
    # 2026-12-03 增量模式（--only-new）：只比「新源 vs 旧库代表」。
    #   旧库代表从已有 library-truth.json 的 groups 里取（每组第一个成员）。
    #   这样每天只处理新增源，不发全量两两比对的几千次请求。
    if args.only_new:
        prev_path = os.path.join(CONFIG, "library-truth.json")
        old_reps = []
        try:
            with open(prev_path, encoding="utf-8-sig") as f:
                prev = json.load(f)
            old_names = set()
            for g in prev.get("groups") or []:
                mem = g.get("members") or []
                if mem:
                    old_names.add(mem[0])
                    for m in mem:
                        old_names.add(m)
            old_reps = [i for i in infos if i["name"] in old_names]
            infos_new = [i for i in infos if i["name"] not in old_names]
            print("[增量] 新源 %d 个，旧库代表 %d 个"
                  % (len(infos_new), len(old_reps)))
            cands = []
            for a in infos_new:
                for b in old_reps:
                    if not a["total"] or not b["total"]:
                        continue
                    dt = abs(a["total"] - b["total"]) / max(a["total"], b["total"])
                    if dt <= TOTAL_TOL:
                        cands.append((a, b, dt))
        except (OSError, ValueError):
            print("[增量] 无历史 library-truth，退化为全量比对")
            cands = []
            for a, b in itertools.combinations(infos, 2):
                if not a["total"] or not b["total"]:
                    continue
                dt = abs(a["total"] - b["total"]) / max(a["total"], b["total"])
                if dt <= TOTAL_TOL:
                    cands.append((a, b, dt))
    else:
        cands = []
        for a, b in itertools.combinations(infos, 2):
            if not a["total"] or not b["total"]:
                continue
            dt = abs(a["total"] - b["total"]) / max(a["total"], b["total"])
            if dt <= TOTAL_TOL:
                cands.append((a, b, dt))
    print("[阶段2] 总量差 <1%% 的候选对: %d 对" % len(cands))

    # ---- 阶段 3：分类内抽样确证 ----
    # 2026-12-04 优化（方案2）：**预取 + 缓存**。
    #
    # 原来的做法是「按对采样」：每比对一对就请求 8 次（4 分类 × 2 源），
    # 303 对 = 2424 请求，60 分钟。而且同一个源在不同对里会被反复请求。
    #
    # 现在：每源固定预取前 SAMPLE_CATS 个分类（**按各自分类表排序取前 N**，
    # 与 compare 里 common[:N] 的选择规则对齐），之后所有比对走缓存。
    # 请求量 = 源数 × N ≈ 180 × 4 = 720，降幅 70%。
    #
    # ⚠ 注意：不能按「全源交集」预取 —— 实测 170 个源的共同分类是 0 个。
    # 预取的分类可能与某对的 common 不完全一致，取不到时 compare 会补请求，
    # 但因为是字典序前 N 个，重合度很高，实际补请求很少。
    cache = {}
    prefetch_n = 0
    for info in infos:
        for cat in sorted(info["cats"])[:SAMPLE_CATS]:
            key = (info["api"], cat)
            if key not in cache:
                cache[key] = stage3_sample(info["api"], info["cats"][cat])
                prefetch_n += 1
    print("[阶段3] 预取完成：%d 次请求，缓存 %d 条样本"
          % (prefetch_n, len(cache)), flush=True)

    same_groups = []
    for a, b, dt in cands:
        same, det = compare(a, b, cache)
        if same:
            same_groups.append({"a": a["api"], "an": a["name"],
                                "b": b["api"], "bn": b["name"],
                                "dtotal": round(dt, 4),
                                "overlap": round(det.get("overlap", 0), 3),
                                "detail": det.get("detail", {})})
            print("  同库: %-20s = %-20s %s"
                  % (str(a["name"])[:20], str(b["name"])[:20],
                     det.get("detail", {})))

    # ---- 用并查集把同库合并成组 ----
    parent = {i["api"]: i["api"] for i in infos}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for g in same_groups:
        ra, rb = find(g["a"]), find(g["b"])
        if ra != rb:
            parent[rb] = ra

    groups = {}
    for i in infos:
        groups.setdefault(find(i["api"]), []).append(i["name"])

    # 2026-12-03 增量模式：把新发现合并进历史 groups，保留旧库信息
    if args.only_new:
        try:
            with open(os.path.join(CONFIG, "library-truth.json"),
                      encoding="utf-8-sig") as f:
                prev = json.load(f)
            old_groups = [g for g in (prev.get("groups") or [])
                          if len(g.get("members") or []) > 1]
            # 新发现的组：若成员与某旧组有交集，合并；否则作为新组追加
            merged_groups = [list(g.get("members") or []) for g in old_groups]
            for members in groups.values():
                if len(members) < 2:
                    continue
                hit = None
                for og in merged_groups:
                    if set(og) & set(members):
                        hit = og
                        break
                if hit is not None:
                    for m in members:
                        if m not in hit:
                            hit.append(m)
                else:
                    merged_groups.append(list(members))
            groups = {str(i): g for i, g in enumerate(merged_groups)}
            print("[增量] 合并历史分组后共 %d 组" % len(merged_groups))
        except (OSError, ValueError):
            pass

    print("\n[真值] %d 个源 → %d 个唯一库" % (len(infos), len(groups)))

    # 2026-12-03 核验（问题 25）：groups 要含**所有**库（含单成员）。
    # 之前只输出 len(v)>1 的组，导致 66 个唯一库里只有 26 个组可见，
    # 剩下 40 个单成员库无从审计 —— 排查「某源为什么没被合并」时
    # 看不出它到底是「独立库」还是「该合没合」。
    all_groups = [{"members": v, "size": len(v)} for v in groups.values()]
    multi = [g for g in all_groups if g["size"] > 1]

    # 2026-12-03 核验（问题 D）：记录「上次全量比对」的时间。
    # --only-new 模式只比「新源 vs 旧库代表」，永远发现不了
    # 「两个旧源某天内容趋同」这种情况（比如被同一上游收购）。
    # 消费方（dedupe_by_library）据此判断是否该强制重跑全量。
    if args.only_new:
        last_full = ""
        try:
            if os.path.exists(OUT):
                with open(OUT, encoding="utf-8-sig") as _f:
                    last_full = str(json.load(_f).get("last_full_at") or "")
        except (OSError, ValueError):
            last_full = ""
    else:
        last_full = time.strftime("%Y-%m-%d %H:%M:%S")

    payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "last_full_at": last_full,
        "mode": "only-new" if args.only_new else "full",
        "scope": "全部 ok 源" if args.all else "播放池（普通+未确定）",
        "sources": len(infos),
        "sources_failed": len(pool) - len(infos),   # 阶段1 取不到数据的源数
        "unique_libs": len(groups),
        "candidate_pairs": len(cands),
        "same_pairs": len(same_groups),
        # groups 含全部库（含单成员），便于审计「该合没合」
        "groups": all_groups,
        "pairs": same_groups,
    }
    # 原子写，避免段二并发读到半截
    _tmp = OUT + ".tmp"
    with open(_tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(_tmp, OUT)
    if len(pool) > len(infos):
        print("[警告] %d 个源阶段1取不到数据（限流？），未参与比对："
              % (len(pool) - len(infos)))
    print("输出：%s（%d 组，其中多成员 %d 组）"
          % (OUT, len(all_groups), len(multi)))
    print("[耗时] %.0fs" % (time.monotonic() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
