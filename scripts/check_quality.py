# -*- coding: utf-8 -*-
"""质量核查：检查清单里每个来源文件的最后提交时间，并发现同仓库的更新文件。

输出：
  - 每个来源的 age_days（距今天数）、status（fresh/aging/stale/dead）
  - 同一仓库中比当前跟踪文件更新的同类型文件（可能是作者换文件名了）
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
OUT = os.path.join(ROOT, "manifests", "quality-report.json")

UA = {"User-Agent": "tvbox-jk-quality", "Accept": "application/vnd.github+json"}
TOKEN = (os.environ.get("GH_TOKEN") or "").strip() or None
if not TOKEN:
    tf = os.path.join(os.path.dirname(ROOT), ".secrets", "github-token.txt")
    if os.path.exists(tf):
        TOKEN = open(tf, encoding="utf-8-sig").read().strip()


def api(url):
    headers = dict(UA)
    if TOKEN:
        headers["Authorization"] = "token " + TOKEN
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def last_commit_date(repo, path, branch):
    """返回该文件最后一次提交时间（UTC aware）或 None。"""
    url = ("https://api.github.com/repos/%s/commits?path=%s&sha=%s&per_page=1"
           % (repo, urllib.parse.quote(path), branch))
    try:
        data = api(url)
        if isinstance(data, list) and data:
            ts = data[0]["commit"]["committer"]["date"]
            return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001
        return None
    return None


def repo_tree(repo, branch):
    url = "https://api.github.com/repos/%s/git/trees/%s?recursive=1" % (repo, branch)
    try:
        j = api(url)
        return [f for f in (j.get("tree") or []) if f.get("type") == "blob"]
    except Exception:  # noqa: BLE001
        return []


def grade(age_days):
    if age_days is None:
        return "unknown"
    if age_days <= 7:
        return "fresh"
    if age_days <= 30:
        return "recent"
    if age_days <= 90:
        return "aging"
    return "stale"


def main():
    with open(MANIFEST, encoding="utf-8-sig") as f:
        manifest = json.load(f)
    sources = manifest.get("sources") or []
    now = datetime.now(timezone.utc)
    print("[核查] %d 个来源，基准时间 %s UTC" % (len(sources), now.strftime("%Y-%m-%d %H:%M")))

    # 缓存每个仓库的 tree 与已知提交时间，减少 API 调用
    tree_cache = {}
    results = []
    for s in sources:
        repo, branch, path = s["repo"], s.get("branch", "main"), s["path"]
        dt = last_commit_date(repo, path, branch)
        age = (now - dt).days if dt else None
        results.append({
            "repo": repo, "branch": branch, "path": path,
            "last_commit": dt.strftime("%Y-%m-%d") if dt else None,
            "age_days": age,
            "grade": grade(age),
            "note": s.get("_note", ""),
        })
        # 同一仓库的候选新文件（延迟到后面统一处理）
        key = (repo, branch)
        if key not in tree_cache:
            tree_cache[key] = repo_tree(repo, branch)

    # 为每个仓库生成「可能的新文件」：同类型、路径不在清单里、文件名含日期较新
    tracked = {(r["repo"], r["path"]) for r in results}
    suggestions = []
    for (repo, branch), tree in tree_cache.items():
        mine = [r for r in results if r["repo"] == repo]
        if not mine:
            continue
        newest_tracked = max((r["age_days"] for r in mine if r["age_days"] is not None), default=9999)
        cands = [f for f in tree
                 if f["path"].lower().endswith((".json", ".txt"))
                 and (repo, f["path"]) not in tracked
                 and not any(x in f["path"] for x in ("node_modules", "/.github/", "package"))
                 and (not f.get("size") or f["size"] < 3_000_000)]
        # 只对「当前跟踪文件明显陈旧」的仓库给建议
        if newest_tracked > 30 and cands:
            suggestions.append({
                "repo": repo,
                "stale_tracked_days": newest_tracked,
                "candidates": [c["path"] for c in cands[:8]],
            })

    report = {
        "checked_at": now.strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(results),
        "by_grade": {},
        "sources": results,
        "refresh_suggestions": suggestions,
    }
    for r in results:
        report["by_grade"][r["grade"]] = report["by_grade"].get(r["grade"], 0) + 1

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print()
    for r in sorted(results, key=lambda x: -(x["age_days"] or 9999)):
        flag = {"fresh": "✓", "recent": "✓", "aging": "~", "stale": "✗", "unknown": "?"}[r["grade"]]
        print("%s %-34s %-26s %s (%s 天)" % (
            flag, r["repo"], r["path"][:26],
            r["last_commit"] or "未知", r["age_days"] if r["age_days"] is not None else "?"))
    print()
    print("[汇总] %s" % report["by_grade"])
    if suggestions:
        print()
        print("[建议] 以下仓库的跟踪文件偏旧，同仓库有其它候选文件：")
        for s in suggestions:
            print("  %s（最旧 %s 天）候选：%s" % (s["repo"], s["stale_tracked_days"],
                                            ", ".join(s["candidates"][:5])))
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
