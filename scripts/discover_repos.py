# -*- coding: utf-8 -*-
"""搜索新的 TVBox 配置仓库，评估是否值得加入跟踪。

评判标准（不看 star，看实际）：
  1. 最近 30 天有推送（活跃）
  2. 根目录或常见路径下能找到 type=1 源的配置
  3. 与现有来源不重复

用法：
  python discover_repos.py            # 只搜索并评估
  python discover_repos.py --apply    # 把合格的写入清单
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
TOKEN_FILE = os.path.join(os.path.dirname(ROOT), ".secrets", "github-token.txt")

# 常见配置文件名（按优先级）
CANDIDATE_PATHS = [
    "tvbox.json", "box.json", "js.json", "api.json", "config.json",
    "tvbox-config.json", "single.json", "proxy.json",
    "json/tvbox.json", "dist/tvbox.json", "config/tvbox.json",
    "output/tvbox.json",
]

SEARCH_QUERIES = [
    "tvbox in:name pushed:>2026-11-01",
    "tvbox 接口 in:description pushed:>2026-11-01",
    "影视仓 in:name pushed:>2026-11-01",
    "tvbox config in:name pushed:>2026-11-01",
]


def token():
    if os.path.exists(TOKEN_FILE):
        return open(TOKEN_FILE, encoding="utf-8-sig").read().strip()
    return ""


def api(url, accept="application/vnd.github+json"):
    h = {"User-Agent": "dsh", "Accept": accept}
    tk = token()
    if tk:
        h["Authorization"] = "token " + tk
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30).read()


def api_json(url):
    return json.loads(api(url))


def search_repos():
    """按多个查询搜索，合并去重，只留近 30 天有推送的。"""
    seen = {}
    for q in SEARCH_QUERIES:
        try:
            u = "https://api.github.com/search/repositories?q=%s&sort=updated&per_page=30" % urllib.parse.quote(q)
            d = api_json(u)
            for it in d.get("items") or []:
                fn = it["full_name"]
                if fn in seen:
                    continue
                seen[fn] = {
                    "full_name": fn,
                    "branch": it.get("default_branch", "main"),
                    "pushed_at": it.get("pushed_at", ""),
                    "stars": it.get("stargazers_count", 0),
                    "desc": (it.get("description") or "")[:60],
                }
        except urllib.error.HTTPError as e:
            print("  查询失败 %s: %s" % (q[:30], e.code))
        except Exception:  # noqa: BLE001
            continue
        time.sleep(2)   # 搜索 API 有限流
    return seen


def http_text(url, timeout=15):
    """普通 HTTP 取文本（raw / jsDelivr 都用它）。"""
    req = urllib.request.Request(url, headers={"User-Agent": "dsh"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")


def fetch_text(repo, branch, path):
    quoted = urllib.parse.quote(path)
    for u in ("https://raw.githubusercontent.com/%s/%s/%s" % (repo, branch, quoted),
              "https://cdn.jsdelivr.net/gh/%s@%s/%s" % (repo, branch, quoted)):
        try:
            return http_text(u)
        except Exception:  # noqa: BLE001
            continue
    return None


def strip_json(t):
    return "\n".join(l for l in t.splitlines() if not l.strip().startswith(("//", "#")))


def count_type1(text):
    for cand in (text, strip_json(text)):
        try:
            j = json.loads(cand.lstrip("\ufeff"))
        except (json.JSONDecodeError, ValueError):
            continue
        # 顶层可能是 list（少数仓库直接给 sites 数组）
        if isinstance(j, list):
            sites = j
        elif isinstance(j, dict):
            conf = j.get("conf") if isinstance(j.get("conf"), dict) else j
            sites = conf.get("sites") if isinstance(conf, dict) else None
        else:
            continue
        if isinstance(sites, list):
            return sum(1 for s in sites
                       if isinstance(s, dict) and s.get("type") == 1
                       and str(s.get("api", "")).lower().startswith("http"))
    return 0


def main():
    apply = "--apply" in sys.argv

    # 配额检查：规模达上限或可用源仍充足时，拒绝扩大
    sys.path.insert(0, HERE)
    try:
        import source_quota as Q
        allowed, reason, _ = Q.evaluate()
    except Exception:  # noqa: BLE001 - 配额模块缺失时不阻塞
        allowed, reason = True, "配额模块不可用，跳过检查"
    if not allowed:
        print("[配额] ⛔ 暂停扩大：%s" % reason)
        print("       如需强制运行，先调整 scripts/source_quota.py 的上限或阈值")
        return 0
    print("[配额] ✅ 允许扩大：%s" % reason)
    print()

    with open(MANIFEST, encoding="utf-8-sig") as f:
        manifest = json.load(f)
    sources = manifest.get("sources") or []
    have_repo = {s["repo"] for s in sources if "/" in s["repo"]}

    print("[搜索] 查找近期有更新的 TVBox 配置仓库…")
    found = search_repos()
    print("  搜到 %d 个仓库" % len(found), flush=True)
    print()

    # 先用文件树定位候选，再逐个测试 —— 避免仓库数 × 路径数 的盲目探测
    qualified, skipped = [], []
    todo = [(fn, info) for fn, info in found.items() if fn not in have_repo]
    # 排除自己的仓库与已知镜像，避免把本仓库产物当新源
    EXCLUDE = {"fenghao0/tvbox", "fenghao0/tvbox-jk", "zknjjjx/tvbox"}
    todo = [(fn, info) for fn, info in todo if fn not in EXCLUDE]
    todo = todo[:40]          # 限制上限，避免一次跑太久
    print("[探测] %d 个候选仓库（上限 40）" % len(todo), flush=True)

    for idx, (fn, info) in enumerate(todo, 1):
        branch = info["branch"]
        # 一次拿到整棵文件树，从中挑 json
        paths = []
        try:
            tree = api_json("https://api.github.com/repos/%s/git/trees/%s?recursive=1"
                            % (fn, branch))
            for f in tree.get("tree") or []:
                p = f.get("path", "")
                if (f.get("type") == "blob" and p.lower().endswith(".json")
                        and (not f.get("size") or f["size"] < 2_000_000)
                        and not any(x in p for x in ("node_modules", "package", ".github"))):
                    paths.append(p)
        except Exception:  # noqa: BLE001
            pass
        # 优先测名字像配置的
        paths.sort(key=lambda p: (0 if any(k in p.lower() for k in
                                          ("tvbox", "box", "api", "config", "js"))
                                  else 1, len(p)))

        best = None
        for p in paths[:4]:
            txt = fetch_text(fn, branch, p)
            if not txt:
                continue
            n = count_type1(txt)
            if n > 0:
                best = (p, n)
                break
        if best:
            print("  [%d/%d] ✓ %-38s %-20s type1=%d" % (
                idx, len(todo), fn[:38], best[0], best[1]), flush=True)
            qualified.append({
                "repo": fn, "branch": branch, "path": best[0],
                "_note": "discover: %d 个直连源（%s）" % (best[1], info["pushed_at"][:10]),
            })
        else:
            skipped.append(fn)
            if idx % 5 == 0:
                print("  [%d/%d] …已跳过 %d 个无配置" % (idx, len(todo), len(skipped)), flush=True)

    print()
    print("[合格] %d 个新仓库可加入" % len(qualified))
    print("[跳过] %d 个无可用配置" % len(skipped))

    if not apply:
        print()
        print("（未写入，加 --apply 执行）")
        return 0

    if qualified:
        sources.extend(qualified)
        manifest["sources"] = sources
        tmp = MANIFEST + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, MANIFEST)
        print()
        print("[写入] 新增 %d 个，现共 %d 个来源" % (len(qualified), len(sources)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
