# -*- coding: utf-8 -*-
"""环节耗时统计：记录每轮各环节耗时，生成趋势统计。

数据流：
  run_track.run() 累计 STAGE_TIMING
    -> record(stages) 追加到 config/stage-timing.json（保留最近 200 轮）
    -> render_markdown() 生成 TIMING.md（人读，推送到仓库）

统计口径：
  · 每环节：最近 7/30 次的 中位/最小/最大
  · 总时长趋势：最近 30 轮
  · 失败率：rc != 0 或超时的占比
"""
from __future__ import annotations

import json
import os
import statistics
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "config", "stage-timing.json")
MD = os.path.join(ROOT, "TIMING.md")

KEEP_ROUNDS = 200      # 保留最近多少轮明细


def load():
    if not os.path.exists(DATA):
        return {"rounds": []}
    try:
        with open(DATA, encoding="utf-8-sig") as f:
            d = json.load(f)
        if not isinstance(d, dict) or "rounds" not in d:
            return {"rounds": []}
        return d
    except (OSError, ValueError):
        return {"rounds": []}


def record(stages, extra=None):
    """记录一轮。stages 是 [{stage, started_at, elapsed_sec, rc, timed_out}]。"""
    if not stages:
        return None
    data = load()
    rounds = data.get("rounds") or []
    total = round(sum(float(s.get("elapsed_sec") or 0) for s in stages), 1)
    entry = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_sec": total,
        "stages": stages,
    }
    if extra:
        entry.update(extra)
    rounds.append(entry)
    data["rounds"] = rounds[-KEEP_ROUNDS:]
    data["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, DATA)
    return entry


def _stat(values):
    if not values:
        return None
    return {
        "n": len(values),
        "med": round(statistics.median(values), 1),
        "min": round(min(values), 1),
        "max": round(max(values), 1),
    }


def summarize(rounds=None, recent=30):
    data = load()
    rounds = rounds if rounds is not None else (data.get("rounds") or [])
    if not rounds:
        return {}
    tail = rounds[-recent:]

    per_stage = {}
    for r in tail:
        for s in r.get("stages") or []:
            name = s.get("stage", "?")
            per_stage.setdefault(name, []).append(s)

    out = {"rounds": len(tail), "stages": {}, "total": _stat([r.get("total_sec", 0) for r in tail])}
    for name, items in per_stage.items():
        secs = [float(i.get("elapsed_sec") or 0) for i in items]
        fails = sum(1 for i in items if i.get("rc") not in (0, None) or i.get("timed_out"))
        out["stages"][name] = {
            **_stat(secs),
            "runs": len(items),
            "fail": fails,
            "fail_rate": round(fails * 100.0 / len(items), 1) if items else 0,
        }
    return out


def render_markdown():
    data = load()
    rounds = data.get("rounds") or []
    if not rounds:
        return None

    s30 = summarize(rounds, 30)
    s7 = summarize(rounds, 7)
    latest = rounds[-1]

    lines = [
        "# 环节耗时统计",
        "",
        "> 本文件由 `scripts/run_track.py` 每轮自动更新，记录各环节执行时间。",
        "> 明细数据在 `config/stage-timing.json`（保留最近 %d 轮）。" % KEEP_ROUNDS,
        "",
        "## 最近一轮（%s）" % latest.get("at", "?"),
        "",
        "| 环节 | 耗时 | 状态 |",
        "|---|---|---|",
    ]
    for s in latest.get("stages") or []:
        ok = "✅" if (s.get("rc") == 0 and not s.get("timed_out")) else "❌"
        if s.get("timed_out"):
            ok = "⏱ 超时"
        lines.append("| %s | %.1fs | %s |" % (
            s.get("stage", "?"), float(s.get("elapsed_sec") or 0), ok))
    lines.append("| **合计** | **%.1fs** | |" % latest.get("total_sec", 0))
    lines.append("")

    lines += [
        "## 近 7 轮 vs 近 30 轮",
        "",
        "| 环节 | 7轮中位 | 30轮中位 | 最小 | 最大 | 失败率 |",
        "|---|---|---|---|---|---|",
    ]
    names = sorted(set(list(s30.get("stages") or {}) + list(s7.get("stages") or {})))
    for n in names:
        a = (s7.get("stages") or {}).get(n) or {}
        b = (s30.get("stages") or {}).get(n) or {}
        lines.append("| %s | %.1fs | %.1fs | %.1fs | %.1fs | %.0f%% |" % (
            n, a.get("med", 0), b.get("med", 0),
            b.get("min", 0), b.get("max", 0), b.get("fail_rate", 0)))
    t = s30.get("total") or {}
    lines.append("| **合计** | | **%.1fs** | %.1fs | %.1fs | |" % (
        t.get("med", 0), t.get("min", 0), t.get("max", 0)))
    lines.append("")

    # 最近 20 轮总时长趋势
    trend = rounds[-20:]
    if len(trend) >= 3:
        lines += [
            "## 最近 %d 轮总时长" % len(trend),
            "",
            "| 时间 | 总耗时 | 可用源 |",
            "|---|---|---|",
        ]
        for r in trend:
            okv = r.get("ok")
            lines.append("| %s | %.0fs | %s |" % (
                str(r.get("at", ""))[5:16],
                r.get("total_sec", 0),
                ("%s/%s" % (okv, r.get("total"))) if okv is not None else "-"))
        lines.append("")

    lines += [
        "---",
        "",
        "## 说明",
        "",
        "- 耗时含子进程启动与网络等待，为本机实测值",
        "- 轮换模式（每轮测一半源）耗时约为全量模式的一半",
        "- 时间均为**北京时间（UTC+8）**",
        "- 环节超时阈值为 600 秒（`refresh_sources` 为 300 秒）",
    ]

    md = "\n".join(lines) + "\n"
    with open(MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    return MD


def main():
    import sys
    if "--render" in sys.argv:
        p = render_markdown()
        print("[输出] %s" % (p or "（无数据）"))
        return 0
    s = summarize(recent=30)
    if not s:
        print("暂无统计数据")
        return 0
    print("近 %d 轮统计" % s["rounds"])
    for n, v in sorted((s.get("stages") or {}).items()):
        print("  %-22s 中位 %6.1fs  最小 %6.1fs  最大 %6.1fs  失败率 %.0f%%" % (
            n, v["med"], v["min"], v["max"], v["fail_rate"]))
    t = s.get("total") or {}
    print("  %-22s 中位 %6.1fs  最小 %6.1fs  最大 %6.1fs" % (
        "合计", t.get("med", 0), t.get("min", 0), t.get("max", 0)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
