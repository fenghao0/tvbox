# -*- coding: utf-8 -*-
"""热播源统计：片库规模 + 跨源收录热度 + 源更新及时度（2026-12-03）。

为什么需要这个脚本
------------------
现有的 status/playback 数据只回答「源能不能用」，不回答「源好不好用」。
用户关心的是：哪个源内容新、内容全、热门片上架快。

三个指标
--------
1. **片库规模**：ac=list 返回的 total 字段（实测 63/64 源可用）
2. **跨源收录热度**：同一部片被多少个源收录 —— 热门新片几乎所有源都上，
   这是比 vod_hits 更可靠的替代（实测 vod_hits 只有 4/64 源有值且量级不可信）
3. **源更新及时度**：该源收录了多少部「跨源热门片」，反映更新滞后程度

镜像去重
--------
实测同一后端换不同入口会产生大量重复（茅台×3、最大×3、闪电×4）。
用 probe_sources.dedupe_by_fingerprint 的分类指纹识别，只保留代表源参与排名。

用法
----
    python scripts/build_hot_rank.py            # 全量
    python scripts/build_hot_rank.py --top 50   # 只看前 50
    HOT_PAGES=3 python scripts/build_hot_rank.py  # 每源采 3 页

输出
----
    config/hot-rank.json
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import hashlib
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
# 2026-12-04：统一网络出口（必须直连，见 scripts/net.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from probe_sources import (  # noqa: E402
    dedupe_by_fingerprint, normalize_api,
)

CONFIG = os.path.join(ROOT, "config")
STATUS = os.path.join(CONFIG, "status.json")
OUT = os.path.join(CONFIG, "hot-rank.json")
CATEGORY_CACHE = os.path.join(CONFIG, "category-probe.json")

# 探测 UA 必须与播放器一致（2026-12-03 实测：部分源按 UA 返回不同内容）
UA = {"User-Agent": os.environ.get("PB_UA", "okhttp/3.15"), "Connection": "close"}
# 每源采几页（每页 20-50 条，视源而定）
PAGES = int(os.environ.get("HOT_PAGES", "2"))
# 并发
WORKERS = int(os.environ.get("HOT_WORKERS", "8"))
TIMEOUT = int(os.environ.get("HOT_TIMEOUT", "20"))
CAP = 4 * 1024 * 1024

_TLS = ssl.create_default_context()
_TLS.check_hostname = False
_TLS.verify_mode = ssl.CERT_NONE


def build_url(api, **kw):
    """在 api 后附加查询参数（去掉已有的 ac）。"""
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
         if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit(
        (p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), ""))


def fetch(url, timeout=None, cap=CAP):
    """GET，证书过期时自动降级重试（与 playback_probe.get 行为一致）。"""
    req = urllib.request.Request(url, headers=UA)
    try:
        with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
            return r.read(cap)
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(getattr(e, "reason", e)):
            raise
        with net.open_direct(req, timeout=timeout or TIMEOUT,
                                    context=_TLS) as r:
            return r.read(cap)


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default if default is not None else {}


def norm_title(name):
    """片名规范化，用于跨源比对。

    去掉：年份括号、季数标记、所有标点与空白。
    注意不能去掉「第X季」以外的数字 —— 那会误合并不同影片。
    """
    s = str(name or "").strip()
    s = re.sub(r"[（(]\s*\d{4}\s*[)）]", "", s)
    s = re.sub(r"第[0-9一二三四五六七八九十]+季", "", s)
    s = re.sub(r"[\s·・:：\-—_、,，.。!！?？\"'“”‘’/|]", "", s)
    return s


def fetch_source(entry):
    """采集单个源：片库总数 + 前 N 页片名。"""
    api = entry["api"]
    rec = {"name": entry.get("name"), "api": api,
           "total": 0, "titles": [], "error": ""}
    # 先取 list 拿 total
    try:
        body = fetch(build_url(api, ac="list"))
        d = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
        rec["total"] = int(d.get("total") or 0)
    except Exception as e:  # noqa: BLE001
        rec["error"] = "%s: %s" % (type(e).__name__, str(e)[:40])

    # 再取详情列表拿片名（detail 比 list 信息全）
    for pg in range(1, PAGES + 1):
        try:
            body = fetch(build_url(api, ac="detail", pg=str(pg)))
            d = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
            for it in (d.get("list") or []):
                t = norm_title(it.get("vod_name"))
                if t:
                    rec["titles"].append(
                        {"norm": t, "raw": it.get("vod_name"),
                         "year": it.get("vod_year")})
        except Exception:  # noqa: BLE001
            break
    if not rec["titles"] and not rec["error"]:
        rec["error"] = "无片名"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=50, help="热播榜展示条数")
    ap.add_argument("--include-adult", action="store_true",
                    help="包含成人/三级源（默认排除）")
    args = ap.parse_args()

    status = load_json(STATUS)
    sites = status.get("sites") or []
    if not sites:
        print("[错误] status.json 为空，先跑 probe_sources.py", file=sys.stderr)
        return 2

    pool = [e for e in sites if e.get("ok") and e.get("items")]
    if not args.include_adult:
        pool = [e for e in pool
                if e.get("adult_kind") not in ("adult", "triple")
                and not (e.get("adult_kind") is None and e.get("adult"))]
    print("[范围] 可用源 %d 个（%s）"
          % (len(pool), "含成人" if args.include_adult else "仅普通/未确定"))

    # ---- 指纹采集：必须覆盖**全部**源（含镜像），否则换域名的同库抓不到 ----
    # 排名只用代表源，但指纹要给 playback_probe 的去重当依据，
    # 它需要知道「哪些不同域名其实是同一个库」，所以这里也要采镜像。
    all_pool = list(pool)
    _, mirror_map, merged = dedupe_by_fingerprint(sites)
    reps = [e for e in pool
            if normalize_api(e.get("api", "")) not in mirror_map]
    if merged:
        print("[镜像] 排名用 %d 个独立后端（排除 %d 个镜像入口）；"
              "指纹仍采集全部 %d 个"
              % (len(reps), len(pool) - len(reps), len(all_pool)))

    # ---- 采集指纹（全量源，每源 1 页足够）----
    print("[指纹] 采集 %d 个源的片名…" % len(all_pool))
    fp_results = []
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {ex.submit(fetch_source, e): e for e in all_pool}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            try:
                fp_results.append(fut.result())
            except Exception:  # noqa: BLE001
                pass
            if i % 20 == 0 or i == len(all_pool):
                print("  %d/%d" % (i, len(all_pool)), flush=True)

    fp_entries = []
    for r in fp_results:
        norms = {t["norm"] for t in (r.get("titles") or []) if t.get("norm")}
        if len(norms) < 5:
            continue
        top = sorted(norms)[:30]
        fp_entries.append({
            "api": r["api"], "name": r["name"], "titles": top,
            "fingerprint": hashlib.md5("|".join(top).encode("utf-8")).hexdigest(),
        })
    fp_path = os.path.join(CONFIG, "title-fingerprint.json")
    with open(fp_path, "w", encoding="utf-8") as f:
        json.dump({"at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "entries": fp_entries}, f, ensure_ascii=False, indent=1)
    fp_groups = collections.Counter(e["fingerprint"] for e in fp_entries)
    dup_groups = sum(1 for v in fp_groups.values() if v > 1)
    print("[指纹] %d 个源，%d 组重复（同库换域名）→ %s"
          % (len(fp_entries), dup_groups, fp_path))

    pool = reps

    # 排名复用指纹采集结果（代表源的数据已在 fp_results 里）
    fp_by_api = {r["api"]: r for r in fp_results}
    results = [fp_by_api[e["api"]] for e in pool if e["api"] in fp_by_api]
    if not results:
        print("[采集] 代表源数据缺失，重新采集")
        results = []
        with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs = {ex.submit(fetch_source, e): e for e in pool}
            for fut in cf.as_completed(futs):
                try:
                    results.append(fut.result())
                except Exception:  # noqa: BLE001
                    pass
    print("[采集] 排名用 %d 个源" % len(results))
    t0 = time.monotonic()

    ok = [r for r in results if r.get("titles")]
    print("[采集] 成功 %d / 失败 %d，用时 %.0fs"
          % (len(ok), len(results) - len(ok), elapsed))

    # ---- 跨源收录热度 ----
    cnt = collections.Counter()
    raw_of, year_of = {}, {}
    src_norms = {}
    for r in ok:
        seen = set()
        norms = set()
        for t in r["titles"]:
            n = t["norm"]
            norms.add(n)
            if n in seen:
                continue
            seen.add(n)
            cnt[n] += 1
            raw_of.setdefault(n, t["raw"])
            if t.get("year") and n not in year_of:
                year_of[n] = t["year"]
        src_norms[r["api"]] = norms

    # 片名指纹已在采集阶段写入 config/title-fingerprint.json（覆盖全部源，含镜像），
    # 这里不再重复生成。

    # 热度门槛：被至少 3 个源收录才算「热门片」
    HOT_MIN = 3
    hot = {t for t, c in cnt.items() if c >= HOT_MIN}
    print("[统计] %d 部不同影片，其中 %d 部被 ≥%d 个源收录（热门片）"
          % (len(cnt), len(hot), HOT_MIN))

    # ---- 源更新及时度：收录了多少热门片 ----
    timely = []
    for r in ok:
        norms = src_norms[r["api"]]
        hit = len(norms & hot)
        timely.append({
            "name": r["name"], "api": r["api"], "total": r["total"],
            "hot_hit": hit,
            "hot_rate": round(hit / len(hot), 3) if hot else 0,
        })
    timely.sort(key=lambda x: (-x["hot_hit"], -x["total"]))

    # ---- 片库规模榜 ----
    by_size = sorted([r for r in ok if r["total"] > 0],
                     key=lambda x: -x["total"])
    size_rank = [{"name": r["name"], "api": r["api"], "total": r["total"]}
                 for r in by_size[:args.top]]

    # ---- 热播榜 ----
    top_titles = []
    for n, c in cnt.most_common(args.top):
        top_titles.append({
            "title": raw_of.get(n, n),
            "year": year_of.get(n, ""),
            "sources": c,
            "coverage": round(c / len(ok), 3) if ok else 0,
        })

    payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sources_scanned": len(pool),
        "sources_ok": len(ok),
        "mirrors_excluded": merged,
        "unique_titles": len(cnt),
        "hot_min_sources": HOT_MIN,
        "hot_titles": len(hot),
        "elapsed_sec": round(elapsed, 1),
        "top_titles": top_titles,
        "source_size_rank": size_rank,
        "source_timeliness_rank": timely[:args.top],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print("输出：%s" % OUT)

    # ---- 终端摘要 ----
    print("\n=== 跨源热播 TOP 20 ===")
    for i, t in enumerate(top_titles[:20], 1):
        y = " (%s)" % t["year"] if t["year"] else ""
        print("  %2d. %-32s %2d 个源%s" % (i, str(t["title"])[:32],
                                           t["sources"], y))

    print("\n=== 源更新及时度 TOP 15（收录热门片数 / 片库规模）===")
    for i, s in enumerate(timely[:15], 1):
        print("  %2d. %-26s 热门 %2d/%d (%.0f%%)  片库 %d"
              % (i, str(s["name"])[:26], s["hot_hit"], len(hot),
                 s["hot_rate"] * 100, s["total"]))

    print("\n=== 源更新滞后 TOP 10（同批源里热门片收录最少）===")
    lag = [s for s in timely if s["total"] > 10000][-10:]
    for s in reversed(lag):
        print("  %-26s 热门 %2d  片库 %d"
              % (str(s["name"])[:26], s["hot_hit"], s["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
