# -*- coding: utf-8 -*-
"""把验活版配置转成客户端格式。

为什么需要：不同影视壳的配置格式不兼容，输出多份就多覆盖一批客户端。

输入：config/tvbox-ok-normal.json / tvbox-ok-adult.json / tvbox-ok.json
输出（都在 config/sub/ 下）：
  tvbox.txt     多仓 TXT：每行「仓库名,json地址」
  list.json     数组格式：[{"name":..,"url":..}]（LibreTV / OuonnkiTV）
  healthy.json  机器可读状态：含延迟、内容量、播放判定（脚本/看板用）
  mirrors.json  同一配置的多镜像地址

已停用（2026-12-03）：sources.txt、moontv.json —— 用户不再需要这两种格式。
"""
from __future__ import annotations

import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = os.path.join(ROOT, "config")
OUT = os.path.join(CFG, "sub")

RAW_BASE = "https://raw.githubusercontent.com/fenghao0/tvbox/main/config"
# 多镜像，按可用性排序（国内 raw 常被拦）
MIRRORS = [
    ("ghproxy", "https://ghproxy.net/https://raw.githubusercontent.com/"
                "fenghao0/tvbox/main/config/%s"),
    ("gh-proxy", "https://gh-proxy.org/https://raw.githubusercontent.com/"
                 "fenghao0/tvbox/main/config/%s"),
    ("ghfast", "https://ghfast.top/https://raw.githubusercontent.com/"
               "fenghao0/tvbox/main/config/%s"),
    ("raw", RAW_BASE + "/%s"),
]


def load(name):
    p = os.path.join(CFG, name)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def main():
    normal = load("tvbox-ok-normal.json")
    adult = load("tvbox-ok-adult.json")
    merged = load("tvbox-ok.json")
    status = load("status.json") or {}
    rank = load("play-rank.json") or {}

    if not merged:
        print("[跳过] 缺少 config/tvbox-ok.json")
        return 0

    os.makedirs(OUT, exist_ok=True)
    now = time.strftime("%Y-%m-%d %H:%M:%S")

    # ---- 1) 已停用的格式（2026-12-03）----
    # 用户明确不再需要这些格式，也不再推送。删除本地历史文件。
    for stale in ("sources.txt", "moontv.json", "tvbox.txt", "list.json"):
        p = os.path.join(OUT, stale)
        try:
            if os.path.exists(p):
                os.remove(p)
                print("  已移除 %s（格式停用）" % stale)
        except OSError:
            pass


    # ---- 2) healthy.json：只统计各档位数量，不列出源明细 ----
    # 2026-12-03 用户要求：不再输出源列表（体积大、含敏感信息），
    # 只给出档位规模与质量分布，供看板/脚本判断整体健康度。
    tiers = [
        ("normal", "tvbox-ok-normal.json", "普通（实测流畅）"),
        ("degraded", "tvbox-ok-degraded.json", "降级（普通类·播放不佳）"),
        ("adult", "tvbox-ok-adult.json", "成人"),
        ("triple", "tvbox-ok-triple.json", "三级"),
        ("uncertain", "tvbox-uncertain.json", "未确定"),
        ("all", "tvbox-ok.json", "全量（仅验活通过）"),
    ]
    tier_counts = {}
    for key, fname, _label in tiers:
        conf = load(fname) or {}
        tier_counts[key] = len(conf.get("sites") or [])

    # 播放判定分布（来自 play-rank.json，只统计数量）
    verdict_dist = {}
    for e in (rank.get("sites") or []):
        v = e.get("verdict") or "未知"
        verdict_dist[v] = verdict_dist.get(v, 0) + 1

    # 验活状态分布（来自 status.json，只统计数量）
    eff_dist = {}
    for e in (status.get("sites") or []):
        k = e.get("effective") or "未知"
        eff_dist[k] = eff_dist.get(k, 0) + 1

    write(os.path.join(OUT, "healthy.json"),
          json.dumps({
              "generated_at": now,
              "note": "档位规模与质量分布统计（不含源明细）。"
                      "要具体源请用各档位配置文件。",
              "tiers": tier_counts,
              "tier_labels": {k: lbl for k, _f, lbl in tiers},
              "verify_status": eff_dist,
              "play_verdict": verdict_dist,
              "total_sources": len((status.get("sites") or [])),
          }, ensure_ascii=False, indent=1) + "\n")

    # ---- 3) mirrors.json：多镜像地址 ----
    mirrors = []
    for name, tpl in MIRRORS:
        mirrors.append({"node": name, "url": tpl % "tvbox-ok-normal.json"})
    write(os.path.join(OUT, "mirrors.json"),
          json.dumps({
              "generated_at": now,
              "note": "同一份配置的多个镜像地址，按可用性排序。"
                      "国内 raw 常被拦，优先用前面的代理。",
              "config": "tvbox-ok-normal.json",
              "mirrors": mirrors,
          }, ensure_ascii=False, indent=1) + "\n")

    print("[多格式输出] 生成于 %s" % now)
    print("  healthy.json 档位统计：%s"
          % " / ".join("%s=%d" % (k, v) for k, v in tier_counts.items()))
    print("  mirrors.json %d 个镜像" % len(mirrors))
    print("  （tvbox.txt / list.json / sources.txt / moontv.json 已停用）")
    print("[输出目录] %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
