# -*- coding: utf-8 -*-
"""用人工实测结果校准播放判定，算出真实误判率。

输入：用户对 12 个去重地址的人工结论（能播/不能播/竖屏/横屏）
输出：config/calibration.json —— 每源的判定 vs 实际，误判率统计
"""
from __future__ import annotations

import json
import os

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
CMS = os.path.join(ROOT, "config", "playback-cms.json")
OUT = os.path.join(ROOT, "config", "calibration.json")

# 用户实测结果：url -> (能否播放, 画面方向)
MANUAL = {
    "https://vod12.wgslsw.com/20261201/KF6VVs2uws93/index.m3u8": (True, "竖屏"),
    "https://t27.cdn2020.com/video/m3u8/2026/10/23/3764b15d/index.m3u8": (True, "横屏"),
    "https://t0.97img.com/b1001016/a.m3u8": (True, "竖屏"),
    "https://bf3.qrtuv.com/smv1/202503/13/Vf2rbDsu7W2/video/index.m3u8": (True, "横屏"),
    "https://v14.kuaichezym3u8.com/yyv14/202507/28/tChXCiZyew20/video/index.m3u8": (True, "竖屏"),
    "https://v15.rstuuv.com/yyv15/202612/01/rqav5y749L24/video/index.m3u8": (True, "横屏"),
    "https://super.ffzy-online6.com/20261117/45760_41d72769/index.m3u8": (True, "横屏"),
    "https://cdn.yzzy30-play.com/20261201/62401_5925b70a/index.m3u8": (False, "-"),
    "https://svip.ryiplay18.com/20261115/16335_f756d2f8/index.m3u8": (True, "横屏"),
    "https://v15.rstu6.com/202610/13/3DaDXJJCWS27/video/index.m3u8": (True, "横屏"),
    "https://vip.dytt-kan.com/20261115/14996_cc535d66/index.m3u8": (True, "横屏"),
    "https://v14.gghijk.com/yyv14/202507/28/tChXCiZyew20/video/index.m3u8": (True, "竖屏"),
}


def main():
    with open(CMS, encoding="utf-8-sig") as f:
        data = json.load(f)

    # 把我的判定按 url 建索引
    auto = {}
    for r in data.get("results") or []:
        u = r.get("m3u8")
        if u:
            auto[u] = r

    rows = []
    for url, (playable, orientation) in MANUAL.items():
        a = auto.get(url) or {}
        rows.append({
            "url": url,
            "auto_ok": bool(a.get("ok")),
            "auto_notes": a.get("name"),
            "manual_playable": playable,
            "orientation": orientation,
            "agree": bool(a.get("ok")) == playable,
        })

    tp = sum(1 for r in rows if r["auto_ok"] and r["manual_playable"])
    tn = sum(1 for r in rows if not r["auto_ok"] and not r["manual_playable"])
    fp = sum(1 for r in rows if r["auto_ok"] and not r["manual_playable"])
    fn = sum(1 for r in rows if not r["auto_ok"] and r["manual_playable"])
    total = len(rows)
    acc = (tp + tn) / total if total else 0

    # 竖屏占比
    vertical = sum(1 for r in rows if r["orientation"] == "竖屏")

    print("[校准] 人工实测 %d 个去重地址" % total)
    print("  自动判定通过:", tp + fp)
    print("  人工能播    :", tp + fn)
    print()
    print("  真阳性(都通过): %d" % tp)
    print("  真阴性(都失败): %d" % tn)
    print("  假阳性(自动过/人工不能): %d" % fp)
    print("  假阴性(自动否/人工能): %d" % fn)
    print()
    print("  准确率: %.0f%%" % (acc * 100))
    print("  竖屏内容占比: %d/%d = %.0f%%" % (vertical, total, vertical * 100 / total))

    payload = {
        "total": total,
        "confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        "accuracy": round(acc, 3),
        "vertical_ratio": round(vertical / total, 2) if total else 0,
        "rows": rows,
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % OUT)

    # 列出不一致的
    bad = [r for r in rows if not r["agree"]]
    if bad:
        print()
        print("[不一致]")
        for r in bad:
            print("  %s  自动=%s 人工=%s" % (
                r["url"][:60], r["auto_ok"], r["manual_playable"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
