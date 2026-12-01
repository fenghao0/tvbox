# -*- coding: utf-8 -*-
"""历史归档：按天聚合 + 保留 30 天，用于趋势分析。

旧版只留最近 5 份 status 快照，每天跑 4 次 →
历史深度只有 30 小时，无法回答「这个源这周稳不稳」。

这里分两层：
  data/history/daily.json     每天一个记录（当天最后一次结果），保留 30 天
  data/history/status-*.json  保留最近 12 份轮次快照（约 3 天），供工单式排查

daily.json 结构：
{
  "days": {
    "2026-11-30": {
      "ok": 61, "total": 123, "effective": 63,
      "layers": {"TCP": 20, "DNS": 4, ...},
      "empty": 2,
      "sites": {"<normalized api>": {"name": "...", "ok": 1, "ms": 1200, "items": 30}}
    }, ...
  }
}
按 site 存 0/1 便于算周稳定性。
"""
from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timedelta, timezone

KEEP_SNAPSHOTS = 12
KEEP_DAYS = 30


def resolve(paths):
    return paths


def update_daily(root, status):
    """把本轮 status 写进当天记录（同一天内后写覆盖先写）。"""
    hist_dir = os.path.join(root, "data", "history")
    os.makedirs(hist_dir, exist_ok=True)
    daily_path = os.path.join(hist_dir, "daily.json")

    days = {}
    if os.path.exists(daily_path):
        try:
            with open(daily_path, encoding="utf-8-sig") as f:
                days = json.load(f).get("days") or {}
        except (OSError, ValueError):
            days = {}

    day = (status.get("generated_at_text") or "")[:10]
    if not day:
        day = datetime.now(timezone.utc).astimezone(
            timezone(timedelta(hours=8))).strftime("%Y-%m-%d")

    sites = {}
    for e in status.get("sites") or []:
        key = e.get("api", "")
        if not key:
            continue
        sites[key] = {
            "name": e.get("name", ""),
            "ok": 1 if e.get("ok") else 0,
            "ms": e.get("ms", 0),
            "items": e.get("items", 0),
            "effective": e.get("effective", ""),
        }

    days[day] = {
        "ok": status.get("ok", 0),
        "total": status.get("total", 0),
        "effective": status.get("effective", status.get("ok", 0)),
        "grace": status.get("grace_kept", 0),
        "empty": status.get("empty", 0),
        "layers": status.get("failure_layers", {}),
        "sites": sites,
    }

    # 只保留最近 KEEP_DAYS 天
    ordered = sorted(days.keys())
    for old in ordered[:-KEEP_DAYS]:
        days.pop(old, None)

    tmp = daily_path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"days": days, "kept_days": KEEP_DAYS}, f, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, daily_path)
    return daily_path, len(days)


def summarize_trends(root, min_days=3):
    """从 daily.json 算每个源近 N 天的稳定性，返回 (稳定, 波动, 新挂)。"""
    daily_path = os.path.join(root, "data", "history", "daily.json")
    if not os.path.exists(daily_path):
        return {}, {}
    try:
        with open(daily_path, encoding="utf-8-sig") as f:
            days = json.load(f).get("days") or {}
    except (OSError, ValueError):
        return {}, {}

    ordered = sorted(days.keys())[-min_days:]
    if len(ordered) < 2:
        return {}, {}

    stat = {}
    for day in ordered:
        for api, rec in (days[day].get("sites") or {}).items():
            s = stat.setdefault(api, {"name": rec.get("name", ""), "hits": 0, "days": 0})
            s["days"] += 1
            s["hits"] += int(rec.get("ok") or 0)
            if rec.get("name"):
                s["name"] = rec["name"]

    stable, flaky, newly_dead = [], [], []
    for api, s in stat.items():
        if s["days"] < 2:
            continue
        rate = s["hits"] / s["days"]
        item = {"api": api, "name": s["name"], "days": s["days"],
                "hits": s["hits"], "rate": round(rate, 2)}
        if rate >= 0.99:
            stable.append(item)
        elif rate == 0:
            newly_dead.append(item)
        elif rate < 0.6:
            flaky.append(item)
    return {"stable": stable, "flaky": flaky, "dead": newly_dead}, {"days": ordered}


def prune_snapshots(root, keep=KEEP_SNAPSHOTS):
    hist_dir = os.path.join(root, "data", "history")
    if not os.path.isdir(hist_dir):
        return 0
    snaps = sorted(f for f in os.listdir(hist_dir)
                   if f.startswith("status-") and f.endswith(".json"))
    removed = 0
    for old in snaps[:-keep]:
        try:
            os.remove(os.path.join(hist_dir, old))
            removed += 1
        except OSError:
            pass
    return removed
