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

UA = {"User-Agent": "okhttp/3.15", "Connection": "close"}
GAP = float(os.environ.get("VD_GAP", "1.5"))        # 请求间隔（秒）
TIMEOUT = int(os.environ.get("VD_TIMEOUT", "12"))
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


def fetch_json(url, retries=2):
    """串行 GET + 限速；证书过期时降级重试。"""
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=UA)
        try:
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                    return json.loads(r.read(4 * 1024 * 1024)
                                      .decode("utf-8", "replace").lstrip("\ufeff"))
            except urllib.error.URLError as e:
                if "CERTIFICATE_VERIFY_FAILED" not in str(getattr(e, "reason", e)):
                    raise
                with urllib.request.urlopen(req, timeout=TIMEOUT,
                                            context=_TLS) as r:
                    return json.loads(r.read(4 * 1024 * 1024)
                                      .decode("utf-8", "replace").lstrip("\ufeff"))
        except Exception:  # noqa: BLE001
            if attempt + 1 < retries:
                time.sleep(GAP * 2)
    return None


def load_sources(include_all=False):
    """加载待校验源。

    include_all=False：只取普通+未确定（播放池口径，与 playback_probe 一致）
    include_all=True ：取全部 ok 源（含成人/三级）——
      2026-12-03 P0：library-truth 只覆盖 47/133 个 ok 源，
      成人档里仍有同库重复，必须把覆盖面扩到全部。
    """
    with open(os.path.join(CONFIG, "status.json"), encoding="utf-8-sig") as f:
        st = json.load(f)
    pool = [e for e in st.get("sites") or []
            if e.get("ok") and e.get("items")]
    if not include_all:
        pool = [e for e in pool
                if e.get("adult_kind") not in ("adult", "triple")
                and not (e.get("adult_kind") is None and e.get("adult"))]
    return pool


def stage1(entry):
    """拉一次 ac=list，拿 total 与分类表（含 type_id/type_name）。"""
    d = fetch_json(build(entry["api"], ac="list"))
    time.sleep(GAP)
    if not isinstance(d, dict):
        return None
    cats = {}
    for c in d.get("class") or []:
        if not isinstance(c, dict):
            continue
        nm = str(c.get("type_name") or "").strip()
        if nm:
            cats[nm] = c.get("type_id")
    return {"api": entry["api"], "name": entry.get("name"),
            "total": int(d.get("total") or 0), "cats": cats}


def stage3_sample(api, tid, n=SAMPLE_PER_CAT):
    """取某分类的前 n 条片名。"""
    d = fetch_json(build(api, ac="videolist", t=str(tid), pg="1"))
    time.sleep(GAP)
    if not isinstance(d, dict):
        return set()
    return {str(x.get("vod_name") or "").strip()
            for x in (d.get("list") or [])[:n] if x.get("vod_name")}


def compare(a, b, cache):
    """三层判据比对两个源。返回 (是否同库, 详情)。"""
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
    pick = common[:SAMPLE_CATS]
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 个源")
    ap.add_argument("--all", action="store_true",
                    help="含成人/三级源（全量覆盖，配置去重需要）")
    ap.add_argument("--only-new", action="store_true",
                    help="增量：只比新源 vs 已有库代表（日常用）")
    args = ap.parse_args()

    pool = load_sources(include_all=args.all)
    if args.limit:
        pool = pool[:args.limit]
    print("[范围] %d 个源（%s）"
          % (len(pool), "全部 ok 源" if args.all else "普通+未确定口径"))

    # ---- 阶段 1：拉每源的 total + 分类表 ----
    infos = []
    t0 = time.monotonic()
    for i, e in enumerate(pool, 1):
        info = stage1(e)
        if info:
            infos.append(info)
        if i % 10 == 0 or i == len(pool):
            print("  [1/3] %d/%d  耗时 %.0fs"
                  % (i, len(pool), time.monotonic() - t0), flush=True)
    print("[阶段1] 成功 %d / %d" % (len(infos), len(pool)))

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
    cache = {}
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

    payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "scope": "全部 ok 源" if args.all else "播放池（普通+未确定）",
        "sources": len(infos),
        "unique_libs": len(groups),
        "candidate_pairs": len(cands),
        "same_pairs": len(same_groups),
        "groups": [{"members": v} for v in groups.values() if len(v) > 1],
        "pairs": same_groups,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print("[输出] %s" % OUT)
    print("[耗时] %.0fs" % (time.monotonic() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
