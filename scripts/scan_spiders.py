# -*- coding: utf-8 -*-
"""扫描上游配置，找出可被 MisaTV Python 运行时验活的 .py spider。

type:3 的 api 字段有三种形态：
  ./lib/drpy2.min.js        -> JS 解析器（QuickJS，命令行不可达）
  csp_XXXGuard              -> Java spider 类（需 JVM bridge，runner 不暴露）
  ./py/xxx.py 或 http://x.py -> Python spider（可验活）

这个脚本把上游所有 type:3 站按形态分类，并统计各类占比，
为「要不要做 spider 跟踪」提供依据。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from collections import Counter

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
OUT = os.path.join(ROOT, "config", "spider-inventory.json")

TOKEN_FILE = r"E:\AI数据\DeepSeekHarnessWorkspace\.secrets\github-token.txt"


def token():
    if os.path.exists(TOKEN_FILE):
        return open(TOKEN_FILE, encoding="utf-8-sig").read().strip()
    return ""


def fetch_raw(repo, branch, path):
    tk = token()
    h = {"User-Agent": "dsh", "Authorization": "token " + tk,
         "Accept": "application/vnd.github.raw"}
    u = "https://api.github.com/repos/%s/contents/%s?ref=%s" % (
        repo, urllib.parse.quote(path), branch)
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=25).read().decode("utf-8-sig", "replace")
    except Exception:  # noqa: BLE001
        return None


def classify(api):
    a = str(api or "").strip()
    low = a.lower()
    if low.startswith("csp_"):
        return "java_csp"
    if low.endswith(".js") or ".min.js" in low:
        return "js"
    if low.endswith(".py") or "/py/" in low:
        return "py"
    if low.endswith(".jar") or ".jar;" in low:
        return "jar"
    return "other"


def main():
    with open(MANIFEST, encoding="utf-8-sig") as f:
        sources = json.load(f)["sources"]

    seen = {}
    inventory = []
    for s in sources:
        repo, branch, path = s["repo"], s.get("branch", "main"), s["path"]
        text = fetch_raw(repo, branch, path)
        if not text:
            continue
        try:
            data = json.loads(text)
        except (json.JSONDecodeError, ValueError):
            continue
        conf = data.get("conf") if isinstance(data.get("conf"), dict) else data
        sites = conf.get("sites") or []
        spider = str(data.get("spider") or "")
        kinds = Counter()
        for st in sites:
            if not isinstance(st, dict) or st.get("type") != 3:
                continue
            k = classify(st.get("api"))
            kinds[k] += 1
            if k == "py":
                key = (repo, str(st.get("api")))
                if key not in seen:
                    seen[key] = True
                    inventory.append({
                        "repo": repo, "name": st.get("name"),
                        "api": st.get("api"), "spot": st.get("ext") or "",
                        "spider": spider[:100],
                    })
        if kinds:
            print("  %-32s type3=%-4d 形态: %s" % (
                repo + "/" + path[:20], sum(kinds.values()),
                " ".join("%s=%d" % kv for kv in kinds.most_common())))

    print()
    print("=== 汇总 ===")
    print("  可验活的 .py spider: %d 个" % len(inventory))
    for i in inventory[:10]:
        print("    %-24s %s" % (str(i["name"])[:24], str(i["api"])[:50]))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"py_spiders": inventory}, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
