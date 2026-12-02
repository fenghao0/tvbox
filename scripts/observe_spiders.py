# -*- coding: utf-8 -*-
"""从 MisaTV 日志观测 spider（type=3）生态状态。

为什么这样做：
  主动探测 spider（run_spider_track.py）要 218 秒/轮，而收益极低
  （实测 49 个 .py spider 里只有 11 个能运行、4 个播放可达）。
  但 MisaTV 每次搜索都会把 spider 的执行结果写进日志 —— 那是零成本的观测源。

  日志样例：
    [I][source] home key=点我切源 type=3 4291ms items=20 classes=7
    [E][source] home key=虎牙js type=3 31800ms api=... | error=JS 蜘蛛执行超时（home）

  所以只要读日志就能知道：哪些 spider 活着、哪些超时、耗时多少。

输出：config/spider-observe.json
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "config", "spider-observe.json")

# 日志位置候选（按实际安装位置）
LOG_GLOBS = [
    r"D:\Program Files\MisaTV\userdata\logs\app-*.log",
    r"G:\Program Files\MisaTV\userdata\logs\app-*.log",
    os.path.join(os.environ.get("USERPROFILE", ""),
                 "AppData", "Roaming", "MisaTV", "userdata", "logs", "app-*.log"),
]

# [I][source] home key=xxx type=3 1234ms items=20 classes=7
RE_OK = re.compile(r"\[I\]\[source\]\s+home\s+key=(?P<key>\S+)\s+type=3\s+"
                    r"(?P<ms>\d+)ms\s+items=(?P<items>\d+)\s+classes=(?P<classes>\d+)")
# [E][source] home key=xxx type=3 1234ms api=... | error=...
RE_ERR = re.compile(r"\[E\]\[source\]\s+home\s+key=(?P<key>\S+)\s+type=3\s+"
                    r"(?P<ms>\d+)ms.*?error=(?P<err>[^|]{0,80})")
# 搜索侧：type=3 的源在搜索时也会记录
RE_SEARCH = re.compile(r"\[I\]\[search\]\s+源\s+(?P<key>\S+)\s+(?P<hits>\d+)\s*条\s+(?P<ms>\d+)ms")
RE_SEARCH_ERR = re.compile(r"\[E\]\[search\]\s+源\s+(?P<key>\S+)\s+失败")


def find_logs():
    found = []
    for g in LOG_GLOBS:
        found.extend(glob.glob(g))
    # 也按用户目录搜
    home = os.environ.get("USERPROFILE", "")
    if home:
        found.extend(glob.glob(os.path.join(
            home, "**", "MisaTV", "userdata", "logs", "app-*.log"), recursive=True))
    # 去重，按修改时间倒序
    uniq = {}
    for p in found:
        uniq[p] = os.path.getmtime(p)
    return [p for p, _ in sorted(uniq.items(), key=lambda kv: -kv[1])]


def main():
    logs = find_logs()
    if not logs:
        print("[结束] 未找到 MisaTV 日志（spider 观测不可用）")
        print("  尝试过的路径：")
        for g in LOG_GLOBS[:3]:
            print("    %s" % g)
        return 0

    print("[日志] 找到 %d 个" % len(logs))
    spiders = {}      # key -> 聚合信息
    searched = set()
    search_failed = set()

    for path in logs[:3]:      # 只看最近 3 天
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if "type=3" not in line:
                        continue
                    m = RE_OK.search(line)
                    if m:
                        k = m.group("key")
                        rec = spiders.setdefault(k, {"key": k, "ok": 0, "err": 0,
                                                    "items": 0, "classes": 0,
                                                    "ms": [], "last_err": ""})
                        rec["ok"] += 1
                        rec["items"] = max(rec["items"], int(m.group("items")))
                        rec["classes"] = max(rec["classes"], int(m.group("classes")))
                        rec["ms"].append(int(m.group("ms")))
                        continue
                    m = RE_ERR.search(line)
                    if m:
                        k = m.group("key")
                        rec = spiders.setdefault(k, {"key": k, "ok": 0, "err": 0,
                                                    "items": 0, "classes": 0,
                                                    "ms": [], "last_err": ""})
                        rec["err"] += 1
                        rec["last_err"] = m.group("err").strip()[:70]
                        rec["ms"].append(int(m.group("ms")))
        except OSError:
            continue

    # 搜索侧的记录（不限定 type=3，只统计总数作参考）
    for path in logs[:1]:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    m = RE_SEARCH.search(line)
                    if m:
                        searched.add(m.group("key"))
                    m2 = RE_SEARCH_ERR.search(line)
                    if m2:
                        search_failed.add(m2.group("key"))
                        searched.add(m2.group("key"))   # 失败的也是参与过的源
        except OSError:
            continue

    alive = [s for s in spiders.values() if s["ok"] > 0]
    broken = [s for s in spiders.values() if s["ok"] == 0]
    err_kinds = Counter()
    for s in broken:
        e = s["last_err"]
        if "超时" in e:
            err_kinds["执行超时"] += 1
        elif "网络" in e:
            err_kinds["网络失败"] += 1
        elif "证书" in e:
            err_kinds["证书问题"] += 1
        else:
            err_kinds[e[:20] or "未知"] += 1

    payload = {
        "at": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "logs_checked": [os.path.basename(p) for p in logs[:3]],
        "spider_seen": len(spiders),
        "spider_alive": len(alive),
        "spider_broken": len(broken),
        "failure_kinds": dict(err_kinds),
        "search_sources": len(searched),
        "search_failed": len(search_failed),
        "note": "数据来自 MisaTV 日志（零成本观测，不主动探测）。"
                "spider_alive=最近 3 天日志里有成功 home 记录的 type=3 源数。",
        "spiders": [
            {"key": s["key"], "alive": s["ok"] > 0, "ok_runs": s["ok"],
             "err_runs": s["err"], "items": s["items"], "classes": s["classes"],
             "avg_ms": int(sum(s["ms"]) / len(s["ms"])) if s["ms"] else 0,
             "last_err": s["last_err"]}
            for s in sorted(spiders.values(),
                            key=lambda x: (-x["ok"], x["key"]))
        ],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print()
    print("[结果] 见到 %d 个 spider：存活 %d，异常 %d" % (
        payload["spider_seen"], payload["spider_alive"], payload["spider_broken"]))
    if err_kinds:
        print("  异常类型: %s" % " ".join("%s=%d" % kv for kv in err_kinds.most_common()))
    print("  搜索侧: %d 个源参与，%d 个失败" % (
        payload["search_sources"], payload["search_failed"]))
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
