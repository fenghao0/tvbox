# -*- coding: utf-8 -*-
"""合并播放判定，供排序使用。

数据源优先级（高到低）：
  1. 本机 playback-sample.json  —— 用户自己的网络环境，最可信
  2. 豆包 probe_play.csv        —— 上午低峰、单线程串行，质量高
  3. 境外 offshore-playback.json —— 全量但境外视角

输出：{normalized_api: {"verdict": ..., "source": ..., "kbps": ...}}

匹配策略：
  · 本机 / 境外数据有 api，直接按 normalize_api 匹配
  · 豆包数据只有 name，按名字归一化匹配（去 emoji/空格）
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from probe_sources import normalize_api  # noqa: E402

PB_LOCAL = os.path.join(ROOT, "config", "playback-sample.json")
PB_OFFSHORE = os.path.join(ROOT, "config", "offshore-playback.json")
DB_PLAY = os.path.join(ROOT, "data", "doubao-20261202", "probe_play.csv")
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "play-rank.json")

# 判定排序值：越小越靠前
# 「境外通」= 仅境外能取到分片，只作参考，排序上与「未知」同级（均为 4）
RANK = {"流畅": 0, "可播": 1, "偶卡": 2, "流畅+偶卡": 2, "卡顿": 3, "卡": 3,
        "不能播": 4, "境外通": 4}


def norm_name(s):
    """源名归一化：只保留文字与数字，去 emoji / 符号 / 空格。"""
    if not s:
        return ""
    out = []
    for ch in str(s):
        cat = unicodedata.category(ch)
        if cat.startswith("L") or cat.startswith("N"):
            out.append(ch)
    return "".join(out).lower()


def load_json(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def main():
    # 本机 status：建立 name -> api 映射（豆包数据靠它匹配）
    st = load_json(STATUS) or {}
    name_to_api = {}
    for e in st.get("sites") or []:
        n = norm_name(e.get("name"))
        if n:
            name_to_api[n] = normalize_api(e.get("api", ""))

    merged = {}
    stats = {}

    # 优先级 3（先写，后被覆盖）：境外播放数据
    # 2026-12-03 口径修正：境外数据【只作参考，不参与实质判断】。
    # 原来境外 ok 的源记为「可播」(rank=1)，会参与排序并让源进普通档，
    # 导致「国内打不开、只有美国机房能取到分片」的源被抬进推荐档。
    # 现在改记「境外通」(rank=4，与未知同级)，并保留 offshore 字段供对照展示。
    offshore_only = {}
    off = load_json(PB_OFFSHORE)
    if off:
        n = 0
        for e in off.get("results") or []:
            if not e.get("ok"):
                continue
            api = normalize_api(e.get("api", ""))
            offshore_only[api] = {"verdict": "境外通", "source": "境外",
                                  "kbps": 0, "offshore_only": True,
                                  "rank": RANK["境外通"]}
            n += 1
        stats["境外(仅参考)"] = n

    # 优先级 2：豆包数据（按 name 匹配）
    if os.path.exists(DB_PLAY):
        n = hit = 0
        with open(DB_PLAY, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                n += 1
                api = name_to_api.get(norm_name(r.get("name")))
                if not api:
                    continue
                v = r.get("verdict") or ""
                if not v:
                    continue
                merged[api] = {
                    "verdict": v, "source": "豆包",
                    "kbps": int(r.get("avg_kbps") or 0),
                    "min_kbps": int(r.get("min_kbps") or 0),
                    "stalls": int(r.get("stalls") or 0),
                    "rank": RANK.get(v, 3),
                }
                hit += 1
        stats["豆包"] = hit

    # 优先级 1（最后写，覆盖前面）：本机播放数据
    pb = load_json(PB_LOCAL)
    if pb:
        n = 0
        n_stage = 0
        for r in pb.get("results") or []:
            v = r.get("verdict")
            api = normalize_api(r.get("api", ""))
            if not v:
                # 2026-12-04 失败阶段降权：以前无判定的源在这里被 continue 跳过，
                # 完全没进 play-rank，导致 probe_sources 排序时看不到「它卡在哪」。
                # 现在保留记录（verdict 留空）+ 带上 stage，供排序降权。
                stage = str(r.get("stage") or "")
                if stage:
                    merged[api] = {
                        "verdict": "", "source": "本机",
                        "stage": stage,
                        "note": str(r.get("note") or "")[:80],
                        "rank": 9,          # 无判定 → 最低优先级
                    }
                    n_stage += 1
                continue
            merged[api] = {
                "verdict": v, "source": "本机",
                "kbps": int(r.get("avg_kbps") or 0),
                "min_kbps": int(r.get("min_kbps") or 0),
                "stalls": int(r.get("stalls") or 0),
                # 2026-12-03 P1：把稳定性带进排名，供 probe_sources 排序用
                "stability": r.get("stability") or "",
                "stability_ratio": r.get("stability_ratio") or 0,
                "stage": "ok",
                "rank": RANK.get(v, 3),
            }
            n += 1
        stats["本机"] = n
        if n_stage:
            print("  无判定但记录了失败阶段：%d 个（供排序降权）" % n_stage)

    payload = {
        "at": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(merged),
        "by_source": stats,
        "note": "播放判定合并：本机 > 豆包 > 境外(仅参考)。"
                "「境外通」只表示境外能取到分片，不参与排序与分档；rank 越小越靠前。",
        "offshore_only": sorted(offshore_only),
        "sites": [
            {"api": api, **v} for api, v in
            sorted(merged.items(), key=lambda kv: (kv[1]["rank"], kv[0]))
        ],
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    from collections import Counter
    c = Counter(v["verdict"] for v in merged.values())
    print("[播放判定合并] %d 个源" % len(merged))
    print("  来源:", stats)
    print("  判定:", dict(c))
    print("  境外仅参考（不进 sorted_sites 排序依据）: %d 个" % len(offshore_only))
    print("输出：%s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
