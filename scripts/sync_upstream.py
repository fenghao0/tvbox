# -*- coding: utf-8 -*-
"""同步上游源清单到本地仓库。

替代原 GitHub Actions 里的 sync.py：不再下载上游整包，只拉源清单。
数据源优先级（任一成功即可）：
  1. GitHub raw（国内常不稳）
  2. jsDelivr CDN（缓存约 12 小时，够用）
  3. 本地已有 cmstv.json（兜底：上游全挂时用上一份，不让链断）

用法：
  python scripts/sync_upstream.py            # 正常同步
  python scripts/sync_upstream.py --seed     # 用 data/seed.json 初始化（首次部署用）
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

UPSTREAM_REPO = os.environ.get("UPSTREAM_REPO", "fenghao0/tvbox")
BRANCH = os.environ.get("UPSTREAM_BRANCH", "main")
TARGET = "cmstv.json"
SEED = os.path.join("data", "seed.json")

SOURCES = [
    "https://raw.githubusercontent.com/{repo}/{branch}/cmstv.json",
    "https://cdn.jsdelivr.net/gh/{repo}@{branch}/cmstv.json",
    "https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/{branch}/cmstv.json",
]
UA = {"User-Agent": "Mozilla/5.0 (compatible; dsh-tvbox-tracker/1.0)"}
TIMEOUT = 25


def fetch(url):
    request = urllib.request.Request(url, headers=UA, method="GET")
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        if getattr(response, "status", 200) != 200:
            raise RuntimeError("HTTP %s" % response.status)
        return response.read().decode("utf-8-sig", errors="replace")


def validate(text):
    """必须能解析、有 sites 数组、条目数量合理，避免抓到错误页覆盖好数据。"""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("顶层不是 JSON 对象")
    sites = data.get("sites")
    if not isinstance(sites, list) or not sites:
        raise ValueError("sites 为空或不是数组")
    if len(sites) < 10:
        raise ValueError("sites 只有 %d 条，疑似异常，拒绝覆盖" % len(sites))
    return data


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    temp = path + ".tmp"
    with open(temp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(temp, path)


def main():
    if "--seed" in sys.argv:
        if not os.path.exists(SEED):
            print("[失败] 找不到种子文件 %s" % SEED, file=sys.stderr)
            return 1
        text = open(SEED, encoding="utf-8-sig").read()
        data = validate(text)
        write_atomic(TARGET, text)
        print("[种子] 已用 %s 初始化，%d 条源" % (SEED, len(data["sites"])))
        return 0

    old = None
    if os.path.exists(TARGET):
        try:
            old = validate(open(TARGET, encoding="utf-8-sig").read())
        except Exception:  # noqa: BLE001 - 旧文件坏了就直接重拉
            old = None

    errors = []
    for template in SOURCES:
        url = template.format(repo=UPSTREAM_REPO, branch=BRANCH)
        started = time.time()
        try:
            text = fetch(url)
            data = validate(text)
        except Exception as error:  # noqa: BLE001 - 挨个源试
            errors.append("%s -> %s" % (url, error))
            print("[跳过] %s（%s）" % (url, str(error)[:120]))
            continue
        write_atomic(TARGET, text)
        print("[成功] %s　%d 条源　用时 %.1fs　上游更新时间：%s" % (
            url, len(data["sites"]), time.time() - started, data.get("updated") or "未知"))
        return 0

    print("[全部失败] 上游 %d 个通道都拿不到" % len(SOURCES), file=sys.stderr)
    for line in errors:
        print("  " + line, file=sys.stderr)
    if old:
        print("[兜底] 沿用上一份 %s（%d 条源），本轮继续验活" % (TARGET, len(old["sites"])))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
