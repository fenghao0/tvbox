# -*- coding: utf-8 -*-
"""删除仓库里用不上的文件（备份/归档/旧配置）。

## 用户要求
> 仓库里其他的用不上的都删掉

## 要删除的（按类别）

### 1. 备份/归档/临时
- `BACKUP-NOTE.md`（备份说明）
- `经验记录.md`（历史归档）
- `资料归档.md`（历史归档）

### 2. 旧配置（被新三档取代）
- `config/tvbox-ok-normal.json`（被 tvbox-ok.json 取代）
- `config/tvbox-ok-degraded.json`（本地保留，仓库不推）
- `config/tvbox-ok-triple.json`（三级并入成人档）
- `config/tvbox-uncertain.json`（未确定档）
- `config/latest-summary.json`（旧摘要）

### 3. 测试脚本（用不上）
- `scripts/measure_speedtest_cost.py`
- `scripts/test_classify.py`
- `scripts/test_playback_verify.py`

## 保留的

- `README.md` / `HANDOFF.md` / `LINKS.md` / `TIMING.md`（要更新）
- `cmstv.json`（主源）
- `config/tvbox-all.json` / `tvbox-ok.json` / `tvbox-ok-adult.json`（新三档）
- `config/clash-rules.yaml`
- `config/blacklist.json` / `status.json` / 其他数据文件
- `tools/` 目录
- `workflows/` 目录
"""
from __future__ import annotations

import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox"
TOKEN_FILE = r"E:\AI数据\DeepSeekHarnessWorkspace\.secrets\github-token.txt"
REPO = "fenghao0/tvbox"
API = "https://api.github.com"

# 要删除的文件
TO_DELETE = [
    # 1. 备份/归档/临时
    "BACKUP-NOTE.md",
    "经验记录.md",
    "资料归档.md",
    # 2. 旧配置
    "config/tvbox-ok-normal.json",
    "config/tvbox-ok-degraded.json",
    "config/tvbox-ok-triple.json",
    "config/tvbox-uncertain.json",
    "config/latest-summary.json",
    # 3. 测试脚本
    "scripts/measure_speedtest_cost.py",
    "scripts/test_classify.py",
    "scripts/test_playback_verify.py",
]


def read_token():
    with io.open(TOKEN_FILE, encoding="utf-8") as f:
        return f.read().strip()


def api_get(path, token):
    url = API + path
    req = urllib.request.Request(url, headers={
        "Authorization": "token %s" % token,
        "User-Agent": "DSH-Release",
        "Accept": "application/vnd.github+json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"error": e.code, "body": e.read().decode("utf-8", "replace")[:200]}
    except Exception as e:  # noqa: BLE001
        return {"error": type(e).__name__, "body": str(e)[:200]}


def api_delete(path, sha, token, message):
    """删除单个文件（Contents API）。URL-encode 中文路径。"""
    # URL-encode 路径（中文文件名必需）
    encoded_path = urllib.parse.quote(path, safe="/")
    url = API + "/repos/%s/contents/%s" % (REPO, encoded_path)
    data = json.dumps({
        "message": message,
        "sha": sha,
        "branch": "main",
    }).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="DELETE", headers={
        "Authorization": "token %s" % token,
        "User-Agent": "DSH-Release",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except Exception as e:  # noqa: BLE001
        return 0, str(e)[:200]


def main():
    token = read_token()
    print("=" * 74)
    print("删除仓库里用不上的文件")
    print("=" * 74)

    # 取文件树
    tree = api_get("/repos/%s/git/trees/main?recursive=1" % REPO, token)
    if "error" in tree:
        print("  ❌ 取不到文件树: %s" % tree)
        return 1

    sha_of = {i["path"]: i["sha"] for i in tree.get("tree", [])
              if i["type"] == "blob"}

    to_delete = []
    for p in TO_DELETE:
        if p in sha_of:
            to_delete.append((p, sha_of[p]))
        else:
            print("  跳过（不存在）: %s" % p)

    print("\n  待删除: %d 个文件" % len(to_delete))
    for p, _ in to_delete:
        print("    - %s" % p)

    # 执行删除
    print("\n" + "=" * 74)
    print("执行删除")
    print("=" * 74)
    success = 0
    fail = 0
    for p, sha in to_delete:
        code, body = api_delete(p, sha, token,
                                "chore: 删除用不上的文件（备份/旧配置/测试脚本）")
        if code in (200, 201):
            print("  ✅ %s" % p)
            success += 1
        else:
            print("  ❌ %s (HTTP %s) %s" % (p, code, body))
            fail += 1

    print("\n  成功: %d  失败: %d" % (success, fail))

    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
