# -*- coding: utf-8 -*-
"""spider 跟踪总入口（每日 1 次）。

串联四步，产出 config/spiders-ok.json：
  1. scan_spiders.py          扫描上游，找出全部 .py spider
  2. sample_py_spiders.py     下载并做 homeContent 验活（可用性）
  3. playback_via_spider.py   走 detail→player 链路，验证播放地址可达性
  4. 本脚本                   合并结果、生成摘要，供 LINKS.md 展示

为什么单独一条流水线：
  - .py spider 需要 MisaTV 的 Python 运行时（含 requests/lxml/bs4）
  - 与 CMS 源的验活逻辑完全不同，混在一起会让主流程变脆
  - 变化慢，每天 1 次足够，不占用每轮的请求预算

重要：本流水线测的是「spider 能跑通 + 播放地址可达」，
      不代表「能解码播放」——真实播放只能在 MisaTV 里人工确认。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable

INVENTORY = os.path.join(ROOT, "config", "spider-inventory.json")
SAMPLE = os.path.join(ROOT, "config", "spider-sample.json")
PLAYBACK = os.path.join(ROOT, "config", "playback-via-spider.json")
OUT = os.path.join(ROOT, "config", "spiders-ok.json")


def run(script, timeout=900, extra_env=None):
    cmd = [PY, os.path.join(HERE, script)]
    print("[运行] %s" % script, flush=True)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    if extra_env:
        env.update(extra_env)
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        print("  [超时] %ds" % timeout, flush=True)
        return 124
    tail = (p.stdout or "").strip().splitlines()[-6:]
    for line in tail:
        print("  " + line, flush=True)
    print("  (%.1fs)" % (time.monotonic() - t0), flush=True)
    if p.returncode != 0 and p.stderr:
        print((p.stderr or "")[-400:], file=sys.stderr)
    return p.returncode


def load(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def main():
    t_all = time.monotonic()
    print("=" * 56, flush=True)
    print("spider 跟踪（MisaTV 运行时）", flush=True)
    print("=" * 56, flush=True)

    steps = {}
    steps["scan"] = run("scan_spiders.py", timeout=600)
    inv = load(INVENTORY) or {}
    py_count = len(inv.get("py_spiders") or [])
    print("[统计] 上游 .py spider: %d 个" % py_count, flush=True)

    if py_count == 0:
        print("[结束] 上游没有可验活的 .py spider", flush=True)
        return 0

    # 下载+验活（环境变量控制抽样数；默认全量）
    steps["sample"] = run("sample_py_spiders.py", timeout=1800,
                          extra_env={"SPIDER_SAMPLE": os.environ.get("SPIDER_SAMPLE", "999")})
    sample = load(SAMPLE) or {}
    results = sample.get("results") or []

    # 播放地址可达性
    steps["playback"] = run("playback_via_spider.py", timeout=1800)
    playback = load(PLAYBACK) or {}
    pb_map = {r.get("path"): r for r in (playback.get("results") or [])}

    # 合并
    merged = []
    for r in results:
        # sample 侧可能是完整路径或文件名，playback 侧一定是文件名，统一取 basename
        raw_path = str(r.get("path") or "")
        base = os.path.basename(raw_path) if raw_path else ""
        pb = pb_map.get(base) or {}
        merged.append({
            "file": base,
            "name": r.get("name"),
            "api": r.get("api"),
            "alive": bool(r.get("ok")),
            "classes": r.get("classes", 0),
            "items": r.get("items", 0),
            "playback_reachable": bool(pb.get("ok")),
            "playback_note": pb.get("note", ""),
            "parse": pb.get("parse"),
        })

    alive = sum(1 for m in merged if m["alive"])
    reachable = sum(1 for m in merged if m["playback_reachable"])
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8)))

    payload = {
        "checked_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "runtime": "MisaTV Python 3.11",
        "disclaimer": "本结果验证「spider 能运行」和「播放地址可达」，"
                      "不代表能解码播放。真实播放请在 MisaTV 中人工确认。",
        "total": len(merged),
        "alive": alive,
        "playback_reachable": reachable,
        "steps": steps,
        "elapsed_sec": round(time.monotonic() - t_all, 1),
        "spiders": sorted(merged, key=lambda x: (not x["playback_reachable"],
                                                 not x["alive"], str(x["name"]))),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, OUT)

    print()
    print("[完成] spider %d 个，可运行 %d，播放地址可达 %d，用时 %.0fs"
          % (len(merged), alive, reachable, payload["elapsed_sec"]))
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
