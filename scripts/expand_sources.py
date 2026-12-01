# -*- coding: utf-8 -*-
"""扩大跟踪来源：从 zknjjjx/tvbox 的 repos.py 自动提取上游仓库清单。

为什么这样做：
  zknjjjx/tvbox 的 scripts/repos.py 维护着一份「按人气排序」的上游仓库列表
  （饭太硬、肥猫、王二小、摸鱼儿、南风…共 17 个）。这是现成的扩展入口，
  比自己猜哪些仓库值得跟踪可靠得多。

产出：
  1. 解析 repos.py 里每个仓库的主地址/备用地址
  2. GitHub 上的文件：自动解析出 repo/branch/path 直接收录
  3. 自建站：地址本身就是配置接口的也能收录；仅主页的列入人工确认清单

用法：
  python expand_sources.py            # 只分析，打印候选
  python expand_sources.py --apply    # 写入 manifests/sources.json
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
REPOS_PY = "https://raw.githubusercontent.com/zknjjjx/tvbox/main/scripts/repos.py"
TOKEN_FILE = os.path.join(os.path.dirname(ROOT), ".secrets", "github-token.txt")


def token():
    if os.path.exists(TOKEN_FILE):
        return open(TOKEN_FILE, encoding="utf-8-sig").read().strip()
    return ""


def fetch(url):
    h = {"User-Agent": "dsh"}
    tk = token()
    if tk and "api.github.com" in url:
        h["Authorization"] = "token " + tk
        h["Accept"] = "application/vnd.github.raw"
    return urllib.request.urlopen(
        urllib.request.Request(url, headers=h), timeout=30
    ).read().decode("utf-8", "replace")


def parse_repos():
    """解析 REPOS = [("简称", ["url1","url2"]), ...]，返回 [(简称, [urls])]。"""
    text = fetch(REPOS_PY)
    m = re.search(r"REPOS\s*=\s*\[(.*?)\n\]", text, re.S)
    if not m:
        raise SystemExit("未找到 REPOS 定义")
    block = m.group(1)
    entries = []
    for em in re.finditer(r'\(\s*"([^"]+)"\s*,\s*\[(.*?)\]\s*\)', block, re.S):
        entries.append((em.group(1), re.findall(r'"([^"]+)"', em.group(2))))
    return entries


def github_to_raw(url):
    """把 github 地址转成 {repo, branch, path}；不是 github 文件则返回 None。"""
    if url.startswith("https://raw.githubusercontent.com/"):
        parts = url[len("https://raw.githubusercontent.com/"):].split("/", 3)
        if len(parts) == 4:
            return {"repo": parts[0] + "/" + parts[1],
                    "branch": parts[2], "path": parts[3]}
        return None
    m = re.match(r"https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)", url)
    if m:
        return {"repo": m.group(1) + "/" + m.group(2),
                "branch": m.group(3), "path": m.group(4)}
    return None


def classify(url):
    """判断地址能否直接当配置源使用。

    github —— 已解析出 repo/branch/path
    direct —— 自建站，但地址本身就是一个配置接口（能直接下载）
    page   —— 看起来是站点主页，需人工再找具体配置文件
    """
    g = github_to_raw(url)
    if g:
        return "github", g
    low = url.lower()
    if low.endswith(".json") or re.search(r"/(tv|box|m)(/|$)", low) or "tvbox" in low:
        return "direct", None
    return "page", None


def main():
    apply = "--apply" in sys.argv

    # 配额检查
    sys.path.insert(0, HERE)
    try:
        import source_quota as Q
        allowed, reason, _ = Q.evaluate()
    except Exception:  # noqa: BLE001
        allowed, reason = True, "配额模块不可用，跳过检查"
    if not allowed:
        print("[配额] ⛔ 暂停扩大：%s" % reason)
        return 0
    print("[配额] ✅ 允许扩大：%s" % reason)
    print()

    with open(MANIFEST, encoding="utf-8-sig") as f:
        manifest = json.load(f)
    sources = manifest.get("sources") or []
    have = {(s["repo"], s["path"]) for s in sources}
    have_url = {s.get("_url") for s in sources if s.get("_url")}

    entries = parse_repos()
    print("[解析] repos.py 中 %d 个上游仓库" % len(entries))
    print()

    addable, manual = [], []
    for name, urls in entries:
        kind = page = None
        for u in urls:
            k, g = classify(u)
            if k in ("github", "direct"):
                kind, page = k, u
                break
        if kind == "github":
            key = (g["repo"], g["path"]) if (g := github_to_raw(page)) else None
            if key and key in have:
                print("  %-8s %-44s 已收录" % (name, page[:44]))
                continue
            print("  %-8s %-44s 可加入(GitHub)" % (name, page[:44]))
            addable.append({"repo": g["repo"], "branch": g["branch"],
                            "path": g["path"],
                            "_note": "expand: %s（zknjjjx repos.py）" % name})
            if key:
                have.add(key)
        elif kind == "direct":
            if page in have_url:
                print("  %-8s %-44s 已收录" % (name, page[:44]))
                continue
            print("  %-8s %-44s 可加入(自建站)" % (name, page[:44]))
            addable.append({"repo": name, "branch": "", "path": page,
                            "_url": page,
                            "_note": "expand: 自建站直链（zknjjjx repos.py）"})
            have_url.add(page)
        else:
            manual.append((name, urls[0] if urls else ""))
            print("  %-8s %-44s 仅主页，需人工找配置路径" % (name, (urls[0] if urls else "")[:44]))

    print()
    print("[可加入] %d 个" % len(addable))
    print("[需人工确认] %d 个" % len(manual))

    if not apply:
        print()
        print("（未写入，加 --apply 执行）")
        return 0

    if addable:
        sources.extend(addable)
        manifest["sources"] = sources
        tmp = MANIFEST + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, MANIFEST)
        print()
        print("[写入] 新增 %d 个，现共 %d 个来源" % (len(addable), len(sources)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
