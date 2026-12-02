# -*- coding: utf-8 -*-
"""周日全量细测（每周一次，比日常抽样更细）。

为什么需要：
  日常的 playback_probe.py 快（45 秒）但浅 —— 每源只测 1 条线路、
  抽 12 个源、没有线路通过率。
  每周一次的全量细测能补上这些：
    · 每源 3 条线路 -> 知道「偶尔能播」的源（ok_tries/tries）
    · 六档分档（A/B/C/C-/E/D）-> 可用于排序
    · 持续播放（只对 A/B 档）-> 真实播放速度
    · 失败环节细分 -> 列表连不上 / 非 JSON / m3u8 404 / 分片取不到 / 直链空

产出归档到 data/weekly/，按日期命名，保留最近 8 周。

耗时：约 20 分钟（全量 136~180 源 + 复验 + 持续播放）
不适合每天跑，所以定为每周一次。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, "tools")
PROBE = os.path.join(TOOLS, "tvbox_probe.py")
WEEKLY_DIR = os.path.join(ROOT, "data", "weekly")
CONFIG = os.path.join(ROOT, "config", "tvbox-ok.json")

KEEP_WEEKS = 8
# 持续播放只对 A/B 档，且最多测 20 个（否则太久）
PLAY_N = int(os.environ.get("WEEKLY_PLAY_N", "20"))
PLAY_SECONDS = int(os.environ.get("WEEKLY_PLAY_SECONDS", "10"))


def main():
    if not os.path.exists(PROBE):
        print("[错误] 找不到 %s" % PROBE, file=sys.stderr)
        return 2
    if not os.path.exists(CONFIG):
        print("[错误] 找不到配置 %s" % CONFIG, file=sys.stderr)
        return 2

    os.makedirs(WEEKLY_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d")
    out_csv = os.path.join(WEEKLY_DIR, "weekly-%s.csv" % stamp)
    play_csv = os.path.join(WEEKLY_DIR, "weekly-%s_play.csv" % stamp)
    report = os.path.join(WEEKLY_DIR, "weekly-%s.html" % stamp)
    slim = os.path.join(WEEKLY_DIR, "weekly-%s_slim.json" % stamp)

    cmd = [sys.executable, PROBE, CONFIG,
           "--out", out_csv,
           "--workers", "5",
           "--lines", "3",
           "--recheck",
           "--play", str(PLAY_SECONDS),
           "--play-tier", "A,B",
           "--play-n", str(PLAY_N),
           "--play-warmup", "3",
           "--play-gap", "3",
           "--slim", slim,
           "--report", report]

    print("[周度细测] 开始，全量三线路 + 六档 + 持续播放（%d 秒/源）" % PLAY_SECONDS)
    print("  配置: %s" % CONFIG)
    t0 = time.monotonic()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(cmd, cwd=TOOLS, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    out = (p.stdout or "").strip().splitlines()
    for line in out[-14:]:
        print("  " + line)
    if p.returncode != 0:
        print((p.stderr or "")[-600:], file=sys.stderr)
        print("[周度细测] 失败 exit=%s" % p.returncode, file=sys.stderr)
        return p.returncode

    # 汇总
    import csv
    rows = list(csv.DictReader(open(out_csv, encoding="utf-8-sig")))
    from collections import Counter
    tiers = Counter(r.get("tier", "?") for r in rows)
    stable = sum(1 for r in rows if r.get("ok_tries") and r.get("tries")
                 and int(r["ok_tries"]) == int(r["tries"]))
    partial = sum(1 for r in rows if r.get("ok_tries") and r.get("tries")
                  and 0 < int(r["ok_tries"]) < int(r["tries"]))

    summary = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(rows),
        "tiers": dict(tiers),
        "three_lines_ok": stable,      # 3/3 线路全通
        "partial_ok": partial,          # 部分线路通
        "play_tested": 0, "smooth": 0, "stalled": 0,
        "elapsed_sec": round(time.monotonic() - t0, 1),
    }
    if os.path.exists(play_csv):
        prows = list(csv.DictReader(open(play_csv, encoding="utf-8-sig")))
        summary["play_tested"] = len(prows)
        summary["smooth"] = sum(1 for r in prows if r.get("verdict") == "流畅")
        summary["stalled"] = sum(1 for r in prows if r.get("verdict") == "卡")
        summary["play_results"] = [
            {"name": r.get("name"), "tier": r.get("tier"),
             "avg_kbps": r.get("avg_kbps"), "min_kbps": r.get("min_kbps"),
             "stalls": r.get("stalls"), "thr_kbps": r.get("thr_kbps"),
             "verdict": r.get("verdict"), "resolution": r.get("resolution")}
            for r in prows
        ]

    sp = os.path.join(WEEKLY_DIR, "weekly-latest.json")
    with open(sp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # 清理旧周报，保留最近 KEEP_WEEKS 周
    olds = sorted(f for f in os.listdir(WEEKLY_DIR)
                  if f.startswith("weekly-2") and not f.startswith("weekly-latest"))
    for old in olds[:-KEEP_WEEKS * 4]:
        try:
            os.remove(os.path.join(WEEKLY_DIR, old))
        except OSError:
            pass

    print()
    print("[周度细测] 完成：%d 个源，全线路通 %d，部分通 %d，用时 %.0fs"
          % (summary["total"], summary["three_lines_ok"],
             summary["partial_ok"], summary["elapsed_sec"]))
    print("  持续播放 %d 个（流畅 %d）"
          % (summary["play_tested"], summary["smooth"]))
    print("  分档: %s" % " ".join("%s=%d" % kv for kv in sorted(tiers.items())))
    print("[输出] %s" % sp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
