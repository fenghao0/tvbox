# -*- coding: utf-8 -*-
"""每轮跟踪前的「来源刷新」：剔除陈旧文件、自动发现同仓库的新文件。

用户要求：关注每次跟踪时的新文件再判断分析。
所以这个脚本在聚合之前跑，负责把 manifests/sources.json 保持在新鲜状态。

规则：
  1. stale 判定：文件最后提交 > STALE_DAYS 天视为陈旧，从清单移除（移到 retired）
  2. 自动补新：对每个仍在清单里的仓库，扫描其树，找出
     - 与已跟踪文件「同类」（json/txt）
     - 最后提交时间比当前跟踪的最新文件还新
     的候选，实测拉取后若是有效配置则纳入
  3. 所有变更写进 manifests/refresh-log.json，便于审计
  4. 每轮限制新增数量，避免一次涌入太多拖慢验活

API 配额：每轮约 1 + 仓库数×2 次调用（有 token 时 5000/小时，足够）。
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
REFRESH_LOG = os.path.join(ROOT, "manifests", "refresh-log.json")

# 整个刷新阶段的硬超时。超过就放弃本轮的「发现新文件」，
# 只做剔除陈旧，保证主流程（聚合+验活）能继续跑。
# 2026-12-01 曾因逐文件请求 commits API 累积超时，卡住 20 分钟。
DEADLINE = float(os.environ.get("REFRESH_DEADLINE", "180"))
API_TIMEOUT = 12
_started_at = time.monotonic()


def time_left():
    return DEADLINE - (time.monotonic() - _started_at)


def out_of_time():
    return time_left() <= 5

STALE_DAYS = int(os.environ.get("STALE_DAYS", "90"))
MAX_NEW_PER_REPO = int(os.environ.get("MAX_NEW_PER_REPO", "2"))
# 每个仓库最多查多少个候选文件的 commit 时间（每次一个 API 请求，是主要耗时）
MAX_CANDIDATES = int(os.environ.get("MAX_CANDIDATES", "40"))
MIN_NEWER_DAYS = int(os.environ.get("MIN_NEWER_DAYS", "3"))
FETCH_TIMEOUT = 20

UA = {"User-Agent": "tvbox-jk-refresh", "Accept": "application/vnd.github+json"}
TOKEN = (os.environ.get("GH_TOKEN") or "").strip() or None
if not TOKEN:
    tf = os.path.join(os.path.dirname(ROOT), ".secrets", "github-token.txt")
    if os.path.exists(tf):
        TOKEN = open(tf, encoding="utf-8-sig").read().strip()

# 明显不是源配置的路径关键词
SKIP_HINTS = (
    "node_modules", "/.github/", ".gitignore", "package.json", "package-lock",
    "requirements", "tsconfig", ".md",
)


def api(url):
    headers = dict(UA)
    if TOKEN:
        headers["Authorization"] = "token " + TOKEN
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=API_TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_text(repo, branch, path):
    for base in ("https://raw.githubusercontent.com/%s/%s/%s",
                 "https://cdn.jsdelivr.net/gh/%s@%s/%s"):
        url = base % (repo, branch, urllib.parse.quote(path))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tvbox-jk"})
            with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as r:
                if getattr(r, "status", 200) == 200:
                    return r.read().decode("utf-8-sig", errors="replace")
        except Exception:  # noqa: BLE001
            continue
    return None


def parse_any(text):
    """尽量解析成 dict；支持 // 注释行。"""
    if not text:
        return None
    for candidate in (text, "\n".join(
            l for l in text.splitlines() if not l.strip().startswith(("//", "#")))):
        try:
            return json.loads(candidate.lstrip("\ufeff"))
        except (json.JSONDecodeError, ValueError):
            continue
    return None


def config_value(data):
    """评估一份配置的可用价值：有 type=1 源或有多仓地址。"""
    if not isinstance(data, dict):
        return 0, ""
    if isinstance(data.get("sites"), list):
        t1 = sum(1 for s in data["sites"]
                 if isinstance(s, dict) and s.get("type") == 1
                 and str(s.get("api", "")).lower().startswith(("http://", "https://")))
        return t1, "single"
    if isinstance(data.get("urls"), list):
        return len([u for u in data["urls"] if isinstance(u, dict)]), "multi"
    return 0, ""


def last_commit(repo, path, branch):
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


def repo_files(repo, branch):
    try:
        j = api("https://api.github.com/repos/%s/git/trees/%s?recursive=1" % (repo, branch))
        return [f for f in (j.get("tree") or [])
                if f.get("type") == "blob"
                and f["path"].lower().endswith((".json", ".txt"))
                and not any(h in ("/" + f["path"]) for h in SKIP_HINTS)
                and (not f.get("size") or f["size"] < 3_000_000)]
    except Exception:  # noqa: BLE001
        return []


def main():
    if not os.path.exists(MANIFEST):
        print("[错误] 缺少 %s" % MANIFEST, file=sys.stderr)
        return 2
    with open(MANIFEST, encoding="utf-8-sig") as f:
        manifest = json.load(f)

    sources = manifest.get("sources") or []
    retired = manifest.get("retired") or []
    now = datetime.now(timezone.utc)
    print("[刷新] 现有来源 %d 个，陈旧阈值 %d 天" % (len(sources), STALE_DAYS))

    kept, removed, added = [], [], []

    # ---- 1) 剔除陈旧 ----
    for s in sources:
        if out_of_time():
            # 超时：不再逐个查，直接当作新鲜保留（宁可留旧也不卡死主流程）
            s["_last_commit"] = None
            s["_age_days"] = None
            kept.append(s)
            continue
        repo, branch, path = s["repo"], s.get("branch", "main"), s["path"]
        dt = last_commit(repo, path, branch)
        s["_last_commit"] = dt.strftime("%Y-%m-%d") if dt else None
        age = (now - dt).days if dt else None
        s["_age_days"] = age
        # 只剔除「源配置」类文件；fenghao0/tvbox 自己的产物始终保留
        is_own = repo.startswith("fenghao0/")
        # 4K 类配置稀缺，放宽到 2 倍阈值再剔，避免把唯一 4K 源清掉
        is_4k = "4k" in path.lower()
        limit = STALE_DAYS * 2 if is_4k else STALE_DAYS
        if age is not None and age > limit and not is_own:
            removed.append({"repo": repo, "branch": branch, "path": path,
                            "last_commit": s["_last_commit"], "age_days": age,
                            "reason": "stale>%dd" % STALE_DAYS})
            print("[剔除] %-34s %-24s %s（%d 天）" % (repo, path[:24], s["_last_commit"], age))
            continue
        kept.append(s)
        print("[保留] %-34s %-24s %s（%s 天）" % (
            repo, path[:24], s["_last_commit"] or "未知",
            age if age is not None else "?"))

    # ---- 2) 自动发现新文件 ----
    tracked = {(s["repo"], s["path"]) for s in kept}
    repos = {}
    for s in kept:
        repos.setdefault((s["repo"], s.get("branch", "main")), []).append(s)

    for (repo, branch), mine in repos.items():
        if out_of_time():
            print("[超时] 跳过新文件发现（已用时 %.0fs）" % (time.monotonic() - _started_at))
            break
        if repo.startswith("fenghao0/"):
            continue          # 自己的产物不参与发现
        ages = [m["_age_days"] for m in mine if m.get("_age_days") is not None]
        if not ages:
            continue
        # 基准用「最旧」的跟踪文件：只要有候选比它新，就说明可能有更好的替代。
        # 之前用 min(ages)（最新那个）做基准，导致 age + MIN_NEWER_DAYS <= 0 恒不成立，
        # 永远发现不到新文件。
        oldest_age = max(ages)
        files = repo_files(repo, branch)
        if not files:
            continue
        cands = [f["path"] for f in files if (repo, f["path"]) not in tracked]
        # 逐文件查 commit 时间是主要耗时来源，限制上限避免卡死
        scored = []
        for c in cands[:MAX_CANDIDATES]:
            if out_of_time():
                break
            dt = last_commit(repo, c, branch)
            if not dt:
                continue
            age = (now - dt).days
            # 必须比现有最旧的文件新，且差距达到阈值
            if age + MIN_NEWER_DAYS <= oldest_age:
                scored.append((age, c, dt))
        scored.sort()
        picked = 0
        for age, path, dt in scored:
            if picked >= MAX_NEW_PER_REPO or out_of_time():
                break
            text = fetch_text(repo, branch, path)
            data = parse_any(text)
            n, kind = config_value(data)
            if n <= 0:
                continue
            kept.append({"repo": repo, "branch": branch, "path": path,
                         "_note": "auto-discovered %s" % dt.strftime("%Y-%m-%d"),
                         "_last_commit": dt.strftime("%Y-%m-%d"), "_age_days": age})
            added.append({"repo": repo, "branch": branch, "path": path,
                          "kind": kind, "value": n,
                          "last_commit": dt.strftime("%Y-%m-%d"), "age_days": age})
            print("[新增] %-34s %-24s %s（%d 天，%s=%d）" % (
                repo, path[:24], dt.strftime("%Y-%m-%d"), age, kind, n))
            picked += 1

    # ---- 3) 写回清单 ----
    manifest["sources"] = kept
    manifest["retired"] = (retired + removed)[-200:]
    tmp = MANIFEST + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, MANIFEST)

    # ---- 4) 审计日志 ----
    log = {"runs": []}
    if os.path.exists(REFRESH_LOG):
        try:
            with open(REFRESH_LOG, encoding="utf-8-sig") as f:
                log = json.load(f)
        except (OSError, ValueError):
            log = {"runs": []}
    log["runs"].append({
        "at": now.strftime("%Y-%m-%d %H:%M UTC"),
        "removed": removed, "added": added,
        "kept": len(kept),
    })
    log["runs"] = log["runs"][-60:]
    with open(REFRESH_LOG, "w", encoding="utf-8", newline="\n") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)

    print()
    print("[完成] 保留 %d，剔除 %d，新增 %d" % (len(kept), len(removed), len(added)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
