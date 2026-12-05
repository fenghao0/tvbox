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
# 2026-12-04：统一网络出口（必须直连，见 scripts/net.py）
import net  # noqa: E402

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
# 单次 API 调用的总预算（含 DNS 解析）。urlopen 的 timeout 只管 socket，
# DNS 卡住时不会超时，所以额外用线程 + future 计时兜底。
API_BUDGET = float(os.environ.get("REFRESH_API_BUDGET", "15"))
_started_at = time.monotonic()


def time_left():
    return DEADLINE - (time.monotonic() - _started_at)


def out_of_time():
    return time_left() <= 0


def _pool_budget(n_items, workers=8):
    """并发批次的等待预算：按批次数 × 单次 API 预算估算，并受 DEADLINE 约束。"""
    batches = max(1, -(-n_items // max(1, workers)))   # 向上取整
    rough = batches * API_BUDGET
    return max(10.0, min(rough, max(10.0, time_left())))


def out_of_time():
    return time_left() <= 5

STALE_DAYS = int(os.environ.get("STALE_DAYS", "90"))
MAX_NEW_PER_REPO = int(os.environ.get("MAX_NEW_PER_REPO", "2"))
# 每个仓库最多查多少个候选文件的 commit 时间（每次一个 API 请求，是主要耗时）
MAX_CANDIDATES = int(os.environ.get("MAX_CANDIDATES", "12"))
MIN_NEWER_DAYS = int(os.environ.get("MIN_NEWER_DAYS", "3"))
# A2/C1：来源连续拉取失败达到该轮数后，自动从清单剔除。
# 解决的问题：
#   - 自建站来源（_url）没有提交时间，age 恒为 None，永远不会被 stale 剔除
#   - 仓库改名/文件删除的来源，提交时间还停在旧日期，要等 90 天才被发现失效
# 依据 manifests/fetch-failures.json（上一轮聚合时记录的失败清单）累计。
FAIL_STREAK = int(os.environ.get("FAIL_STREAK", "3"))
FAIL_HISTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "manifests", "fetch-fail-history.json")
FETCH_TIMEOUT = 20

UA = {"User-Agent": "tvbox-refresh", "Accept": "application/vnd.github+json"}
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

    # 2026-12-02：urlopen 的 timeout 不覆盖 DNS 解析。
    # 实测新仓库发现阶段会整体卡在 getaddrinfo 上（CPU 不动、无 TCP 连接），
    # 一卡就是几分钟。用守护线程 + Event 计时，保证单次 API 调用最多占
    # API_BUDGET 秒。
    #
    # 注意：不能用 ThreadPoolExecutor 的 with 块 —— 它退出时会 join 所有线程，
    # 卡在 DNS 的线程照样会把调用方拖住（实测验证过）。这里用裸线程 + Event，
    # 超时后直接放弃等待，让卡住的线程自己慢慢烂在后台。
    import threading

    box = {}
    done = threading.Event()

    def _do():
        try:
            with net.open_direct(req, timeout=API_TIMEOUT) as r:
                box["data"] = json.loads(r.read().decode("utf-8"))
        except Exception as error:  # noqa: BLE001
            box["error"] = error
        finally:
            done.set()

    worker = threading.Thread(target=_do, name="gh-api", daemon=True)
    worker.start()
    if not done.wait(API_BUDGET):
        raise TimeoutError("API 超过 %.0fs 预算（可能卡在 DNS）" % API_BUDGET)
    if "error" in box:
        raise box["error"]
    return box.get("data")


def fetch_text(repo, branch, path):
    for base in ("https://raw.githubusercontent.com/%s/%s/%s",
                 "https://cdn.jsdelivr.net/gh/%s@%s/%s"):
        url = base % (repo, branch, urllib.parse.quote(path))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "tvbox"})
            with net.open_direct(req, timeout=FETCH_TIMEOUT) as r:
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
    """单个文件的最后提交时间（保留给兼容调用）。"""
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


def repo_file_times(repo, branch, per_page=100):
    """一次拉取仓库最近 N 条提交，在本地算出每个文件的最后提交时间。

    局限：GitHub 的 commits 列表默认不返回 files 字段（需要逐条再请求），
    因此本函数只在「文件路径出现在提交标题里」时有效，实际多数返回空。
    保留它作为快速路径，真正的并发优化见 fetch_all_times()。
    """
    url = ("https://api.github.com/repos/%s/commits?sha=%s&per_page=%d"
           % (repo, branch, per_page))
    try:
        data = api(url)
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(data, list):
        return {}
    out = {}
    for c in data:
        try:
            ts = c["commit"]["committer"]["date"]
            dt = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except (KeyError, TypeError, ValueError):
            continue
        for f in (c.get("files") or []):
            p = f.get("filename")
            if not p:
                continue
            if p not in out or dt > out[p]:
                out[p] = dt
    return out


def looks_like_config(path):
    """粗筛：文件名看起来像「采集源配置」才值得精确查提交时间。

    目的：避免对仓库里上百个 json（upstream 镜像快照、package-lock 等）
    逐个查提交时间 —— 那一步要 100 秒以上。

    放行：文件名含 tvbox/box/config/api/js/spider/provide 等特征词
    拦下：明确非配置（lock、changelog、license 等）与 upstream/ 镜像目录
    """
    low = path.lower()
    name = low.rsplit("/", 1)[-1]

    if any(k in name for k in ("lock", "changelog", "license", "readme",
                               "contributing", "issue", "pull_request",
                               "funding", "codeowners", "gitignore",
                               "requirements", "package", "status.json",
                               "refresh-log", "quality-report")):
        return False
    if "/upstream/" in low or low.startswith("upstream/"):
        return False
    if any(k in name for k in ("tvbox", "box", "config", "api", "js",
                               "spider", "provide", "source", "vip",
                               "interface", "cms", "resource")):
        return True
    return False


def fetch_all_times(entries, workers=8):
    """并发查询所有来源文件的最后提交时间。

    实测单次 API 调用约 2.1 秒，46 个来源串行要 92 秒；
    加上 repo_files 的 31 次调用，共约 157 秒。
    改成并发（上限 8）后应降到 20~30 秒。

    注意：只查 GitHub 仓库；自建站直链（_url）没有提交时间，直接跳过。
    """
    import concurrent.futures as cf

    targets = [s for s in entries
               if not s.get("_url") and "/" in s.get("repo", "")]

    def one(s):
        try:
            return (s["repo"], s.get("branch", "main"), s["path"],
                    last_commit(s["repo"], s["path"], s.get("branch", "main")))
        except Exception:  # noqa: BLE001
            return (s["repo"], s.get("branch", "main"), s["path"], None)

    out = {}
    # 2026-12-03：改用显式 shutdown(wait=False)，不用 with 块
    # —— with 退出时会 join 卡在 DNS 的线程，把主流程拖住。
    pool = cf.ThreadPoolExecutor(max_workers=workers)
    try:
        futs = [pool.submit(one, s) for s in targets]
        try:
            for fut in cf.as_completed(futs, timeout=_pool_budget(len(targets), workers)):
                try:
                    repo, branch, path, dt = fut.result()
                except Exception:  # noqa: BLE001
                    continue
                out[(repo, branch, path)] = dt
        except cf.TimeoutError:
            print("[刷新] 提交时间查询超时，已查到 %d/%d 个"
                  % (len(out), len(targets)), flush=True)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return out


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

    # ---- 0) 加载上一轮的拉取失败记录（A2/C1）----
    # manifests/fetch-failures.json 由 aggregate_sources 写入，
    # 这里累计每个来源的连续失败次数，达到 FAIL_STREAK 就剔除。
    fail_hist = {}
    fh_path = os.path.join(os.path.dirname(MANIFEST), "fetch-fail-history.json")
    if os.path.exists(fh_path):
        try:
            with open(fh_path, encoding="utf-8-sig") as f:
                fail_hist = json.load(f).get("streaks") or {}
        except (OSError, ValueError):
            fail_hist = {}
    # 上一轮聚合报告的失败清单
    last_failed = set()
    ff_path = os.path.join(os.path.dirname(MANIFEST), "fetch-failures.json")
    if os.path.exists(ff_path):
        try:
            with open(ff_path, encoding="utf-8-sig") as f:
                last_failed = set(json.load(f).get("failed") or [])
        except (OSError, ValueError):
            last_failed = set()
    if last_failed:
        print("[刷新] 上一轮 %d 个来源拉取失败" % len(last_failed))

    # ---- 1) 剔除陈旧 ----
    # 并发查询所有来源文件的最后提交时间（串行约 92 秒，并发约 15 秒）
    refresh_workers = int(os.environ.get("REFRESH_WORKERS", "8"))
    if not out_of_time():
        print("[刷新] 并发查询 %d 个来源的提交时间（并发 %d）"
              % (len(sources), refresh_workers), flush=True)
        all_times = fetch_all_times(sources, workers=refresh_workers)
    else:
        all_times = {}

    for s in sources:
        if out_of_time():
            # 超时：不再逐个查，直接当作新鲜保留（宁可留旧也不卡死主流程）
            s["_last_commit"] = None
            s["_age_days"] = None
            kept.append(s)
            continue
        repo, branch, path = s["repo"], s.get("branch", "main"), s["path"]
        dt = all_times.get((repo, branch, path))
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

        # A2/C1：连续拉取失败达阈值 -> 剔除。
        # 自建站（_url）没有提交时间，stale 判定对它无效；
        # 仓库改名/文件删除的来源，提交时间还停在旧日期，要等 90 天才被发现。
        label = "%s/%s" % (repo, path)
        if label in last_failed:
            streak = int(fail_hist.get(label) or 0) + 1
        else:
            streak = 0
        fail_hist[label] = streak
        if streak >= FAIL_STREAK and not is_own:
            removed.append({"repo": repo, "branch": branch, "path": path,
                            "last_commit": s["_last_commit"], "age_days": age,
                            "fail_streak": streak,
                            "reason": "fetch-failed x%d" % streak})
            # 2026-12-03 修复：原来格式串有 3 个占位符但只传了 2 个参数
            # （"%-34s 连续拉取失败 %d 轮" % (repo, path[:24], streak)），
            # 导致 TypeError: %d format: a real number is required, not str，
            # 每次有源达到剔除阈值时整个 refresh_sources 就崩掉。
            print("[剔除] %-34s %-24s 连续拉取失败 %d 轮"
                  % (repo, path[:24], streak))
            continue

        kept.append(s)
        print("[保留] %-34s %-24s %s（%s 天）%s" % (
            repo, path[:24], s["_last_commit"] or "未知",
            age if age is not None else "?",
            "  拉取失败 %d 轮" % streak if streak else ""))

    # ---- 2) 自动发现新文件 ----
    tracked = {(s["repo"], s["path"]) for s in kept}
    repos = {}
    for s in kept:
        repos.setdefault((s["repo"], s.get("branch", "main")), []).append(s)

    # ---- 2) 自动发现新文件 ----
    tracked = {(s["repo"], s["path"]) for s in kept}
    repos = {}
    for s in kept:
        repos.setdefault((s["repo"], s.get("branch", "main")), []).append(s)

    # 并发拿各仓库的文件列表（原先串行 31 次 ≈ 65 秒）
    repo_keys = [k for k in repos if not k[0].startswith("fenghao0/")]
    files_cache = {}
    if repo_keys and not out_of_time():
        import concurrent.futures as cf
        # 2026-12-03：不能用 with 块 —— ThreadPoolExecutor.__exit__ 会 join
        # 所有线程，卡在 DNS 的 worker 即使 future 已超时也照样把主线程拖住。
        # 这里显式 shutdown(wait=False, cancel_futures=True)，超时直接放弃。
        pool = cf.ThreadPoolExecutor(max_workers=refresh_workers)
        try:
            futs = {pool.submit(repo_files, k[0], k[1]): k for k in repo_keys}
            for fut in cf.as_completed(futs, timeout=_pool_budget(len(repo_keys))):
                key = futs[fut]
                try:
                    files_cache[key] = fut.result()
                except Exception:  # noqa: BLE001
                    files_cache[key] = []
        except cf.TimeoutError:
            print("[刷新] 仓库文件列表查询超时，已查到的 %d 个继续用"
                  % len(files_cache), flush=True)
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    # 收集所有待查的候选文件，一次并发查时间
    cand_all = []
    for (repo, branch), mine in repos.items():
        if out_of_time():
            break
        if repo.startswith("fenghao0/"):
            continue          # 自己的产物不参与发现
        ages = [m["_age_days"] for m in mine if m.get("_age_days") is not None]
        if not ages:
            continue
        # 基准用「最旧」的跟踪文件：只要有候选比它新，就说明可能有更好的替代。
        oldest_age = max(ages)
        files = files_cache.get((repo, branch)) or []
        if not files:
            continue
        cands = [f["path"] for f in files if (repo, f["path"]) not in tracked]
        # 只对「像源配置」的文件名做精确查询。
        # 实测一个仓库有上百个 json（多为 upstream/ 下的镜像快照、package-lock 等），
        # 逐个查提交时间要 100 秒以上；先按文件名粗筛能砍掉绝大部分。
        cands = [c for c in cands if looks_like_config(c)]
        # 每仓库硬上限：即使粗筛后仍多，也只查前 N 个
        cands = cands[:MAX_CANDIDATES]
        for c in cands:
            cand_all.append((repo, branch, c, oldest_age))

    # 并发查候选文件的提交时间
    cand_times = {}
    if cand_all and not out_of_time():
        import concurrent.futures as cf
        with cf.ThreadPoolExecutor(max_workers=refresh_workers) as pool:
            for (repo, branch, path, oldest_age), dt in zip(
                    cand_all,
                    pool.map(lambda t: last_commit(t[0], t[2], t[1]), cand_all)):
                cand_times[(repo, path)] = (dt, oldest_age)

    # ---- 3) 挑选并纳入新文件 ----
    scored_by_repo = {}
    for (repo, path), (dt, oldest_age) in cand_times.items():
        if not dt:
            continue
        age = (now - dt).days
        # 必须比现有最旧的文件新，且差距达到阈值
        if age + MIN_NEWER_DAYS <= oldest_age:
            branch = next((b for (r, b, p, _a) in cand_all
                           if r == repo and p == path), "main")
            scored_by_repo.setdefault((repo, branch), []).append((age, path, dt))

    for (repo, branch), scored in scored_by_repo.items():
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

    # 保存拉取失败计数，供下一轮累计
    with open(fh_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"streaks": fail_hist,
                   "updated_at": now.strftime("%Y-%m-%d %H:%M UTC")},
                  f, ensure_ascii=False, indent=1)
        f.write("\n")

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


# 2026-12-04：确认本批从国内直连视角跑（非 CN 出口直接中止）
net.assert_direct()

if __name__ == "__main__":
    sys.exit(main())
