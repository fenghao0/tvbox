# -*- coding: utf-8 -*-
"""对比两套播放判定标准：本项目 vs 豆包严谨档。

豆包判定（probe_play_full.py）：
  h = min(w, h)                ← 用短边（竖屏源关键差异）
  thr = 2500 if h>=1000 else 1200 if h>=700 else 600 if h>=400 else 800
  流畅: min>=thr 且 stalls<=3
  偶卡: min>=thr*0.6 且 stalls<=5
  卡:   min<thr*0.6 或 stalls>5
  不能播: 无分片

本项目判定（playback_probe.py）：
  h = 第二个数（竖屏源的 h 是高，不是宽）
  thr = 600 if h<=480 else 1200 if h<=720 else 2500
  流畅: min>=thr 且 stalls<=1
  可播: min>=thr*0.6 且 stalls<=3
  卡顿: 其余

结论：豆包的门槛更宽（stalls 3 vs 1），且分辨率用短边。
本项目的竖屏源会被判得过严。
"""
from __future__ import annotations

import csv
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "doubao-20261202")
OUT = os.path.join(ROOT, "data", "doubao-20261202", "compare-result.json")


def doubao_verdict(min_kbps, stalls, resolution, seg_ok=1):
    h = 0
    m = re.search(r"(\d+)x(\d+)", resolution or "")
    if m:
        h = min(int(m.group(1)), int(m.group(2)))
    thr = 2500 if h >= 1000 else 1200 if h >= 700 else 600 if h >= 400 else 800
    if seg_ok == 0:
        return "不能播", thr
    if min_kbps < thr * 0.6 or stalls > 5:
        return "卡", thr
    if min_kbps < thr or stalls > 3:
        return "偶卡", thr
    return "流畅", thr


def main():
    rows = list(csv.DictReader(open(os.path.join(DB, "probe_play.csv"),
                                    encoding="utf-8-sig")))
    print("[豆包数据] %d 个源" % len(rows))

    # 用豆包自己的标准复算验证
    agree = 0
    for r in rows:
        v, thr = doubao_verdict(
            int(r.get("min_kbps") or 0), int(r.get("stalls") or 0),
            r.get("resolution", ""))
        if v == r.get("verdict"):
            agree += 1
    print("  复算一致: %d/%d" % (agree, len(rows)))

    # 看竖屏源的判定
    vertical = [r for r in rows if "x" in (r.get("resolution") or "")]
    vertical = [r for r in vertical
                if int(r["resolution"].split("x")[1]) > int(r["resolution"].split("x")[0])]
    print()
    print("[竖屏源] %d 个" % len(vertical))
    for r in vertical[:10]:
        w, h = (int(x) for x in r["resolution"].split("x"))
        short = min(w, h)
        print("  %-22s %-10s 短边=%-5s min=%-6s stalls=%s 判定=%s" % (
            str(r["name"])[:22], r["resolution"], short,
            r["min_kbps"], r["stalls"], r["verdict"]))

    # 门槛分布对比
    from collections import Counter
    c = Counter(r.get("verdict") for r in rows)
    print()
    print("[豆包判定分布]", dict(c))

    # 分辨率有无的比例
    has_res = sum(1 for r in rows if r.get("resolution") and r["resolution"] != "-")
    print("[分辨率] %d/%d 有值" % (has_res, len(rows)))

    payload = {
        "source": "豆包严谨档 2026-12-02 09:12-09:52",
        "total": len(rows),
        "verdicts": dict(c),
        "recompute_agree": agree,
        "vertical_count": len(vertical),
        "vertical_samples": [
            {"name": r["name"], "resolution": r["resolution"],
             "short_edge": min((int(x) for x in r["resolution"].split("x"))),
             "min_kbps": r["min_kbps"], "stalls": r["stalls"],
             "verdict": r["verdict"]}
            for r in vertical[:15]
        ],
        "verdict_rule": {
            "short_edge": "h = min(w,h)",
            "thresholds": ">=1000:2500, >=700:1200, >=400:600, else:800",
            "smooth": "min>=thr 且 stalls<=3",
            "occasional": "min>=thr*0.6 且 stalls<=5",
            "stuck": "min<thr*0.6 或 stalls>5",
        },
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print()
    print("[输出] %s" % OUT)


if __name__ == "__main__":
    main()
