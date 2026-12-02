# -*- coding: utf-8 -*-
"""仓库清理：删除与本功能无关的文件。

保留：scripts/、manifests/、config/ 的核心产物、cmstv.json、LINKS.md、README.md、
      data/run-log.txt、.github/workflows/dual-network.yml

删除：旧脚本、旧上游镜像、上游快照、assets、一次性诊断文件、已停用的 workflow

用法：python cleanup_repo.py            # 列出将删文件
      python cleanup_repo.py --apply    # 实际删除
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

TOKEN_FILE = r"E:\AI数据\DeepSeekHarnessWorkspace\.secrets\github-token.txt"
REPO = "fenghao0/tvbox"
BRANCH = "main"
API = "https://api.github.com"

# 明确删除的文件
DELETE_FILES = [
    ".github/workflows/sync.yml",
    ".github/workflows/fallback.yml",
    ".github/workflows/tls-diag.yml",
    "sync.py",
    "build_config.py",
    "tvbox.json",
    "niuniu.json",
    "multi.json",
    "README-upstream.md",
    "tls-targets.txt",
    "config/interface-status.json",
]

# 删除的目录（递归）
DELETE_DIRS = [
    "upstream",
    "assets",
]

# 必须保留（用于自检，缺一个就报警）
MUST_KEEP = [
    "README.md",
    "LINKS.md",
    "cmstv.json",
    "manifests/sources.json",
    "data/run-log.txt",
    "config/status.json",
    "config/tvbox-ok.json",
    "config/tvbox-ok-normal.json",
    "config/tvbox-ok-degraded.json",
    "config/tvbox-ok-adult.json",
    "config/tvbox-ok-triple.json",
    "config/tvbox-uncertain.json",
    "config/play-rank.json",
    "config/latest-summary.json",
    "config/sub/healthy.json",
    "config/sub/mirrors.json",
    "config/multi-repos.json",
    "config/offshore-status.json",
    "scripts/probe_sources.py",
    "scripts/run_track.py",
    ".github/workflows/dual-network.yml",
]


def token():
    return open(TOKEN_FILE, encoding="utf-8-sig").read().strip()


def req(url, method="GET", payload=None, raw=False):
    h = {"Authorization": "token " + token(), "User-Agent": "dsh",
         "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        h["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    body = urllib.request.urlopen(r, timeout=40).read()
    return body if raw else (json.loads(body) if body else {})


def get_sha(path):
    try:
        d = req("%s/repos/%s/contents/%s?ref=%s" % (
            API, REPO, urllib.parse.quote(path), BRANCH))
        return d.get("sha")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def list_dir(path):
    try:
        return req("%s/repos/%s/contents/%s?ref=%s" % (
            API, REPO, urllib.parse.quote(path), BRANCH))
    except urllib.error.HTTPError:
        return []


def delete_file(path, msg):
    sha = get_sha(path)
    if not sha:
        return False
    req("%s/repos/%s/contents/%s" % (API, REPO, urllib.parse.quote(path)),
        method="DELETE", payload={"message": msg, "sha": sha, "branch": BRANCH})
    return True


def main():
    import urllib.parse  # noqa: F401
    apply = "--apply" in sys.argv

    todo = list(DELETE_FILES)
    for d in DELETE_DIRS:
        for x in list_dir(d):
            if x.get("type") == "file":
                todo.append(x["path"])

    print("[清理] 待删除 %d 个文件" % len(todo))
    for p in todo:
        print("  - %s" % p)

    if not apply:
        print()
        print("（未删除，加 --apply 执行）")
        return 0

    ok = fail = 0
    for p in todo:
        try:
            if delete_file(p, "chore: 清理无关文件 %s" % p):
                ok += 1
                print("  删除 %s" % p)
        except Exception as e:  # noqa: BLE001
            fail += 1
            print("  失败 %s: %s" % (p, str(e)[:60]))

    print()
    print("[结果] 删除 %d，失败 %d" % (ok, fail))

    # 自检保留项
    print()
    print("[自检] 关键文件是否仍在：")
    missing = []
    for p in MUST_KEEP:
        if get_sha(p) is None:
            missing.append(p)
            print("  缺失 %s" % p)
    print("  保留 %d/%d" % (len(MUST_KEEP) - len(missing), len(MUST_KEEP)))
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
