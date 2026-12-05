# -*- coding: utf-8 -*-
"""对外接口一致性监控（P0）。

背景：本地产物正确 ≠ 用户拿到正确的数据。
2026-12-01 实测发现，同一 jsDelivr 地址在不同节点返回 83 / 100 / 128
三个不同版本的配置，而当时所有监控都显示「正常」。

这个脚本在每轮推送后运行，检查：
  1. GitHub raw 返回的站点数是否与本地一致
  2. 各 jsDelivr 节点返回的站点数是否与本地一致
  3. 返回内容能否正常解析、字段是否干净

结果写入 config/endpoint-health.json，并由 LINKS.md 顶部展示。
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
# 2026-12-04：统一网络出口（必须直连，见 scripts/net.py）
import net  # noqa: E402


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OK_FILE = os.path.join(ROOT, "config", "tvbox-ok.json")
OUT = os.path.join(ROOT, "config", "endpoint-health.json")

REPO = os.environ.get("TARGET_REPO", "fenghao0/tvbox")
BRANCH = "main"
PATH = "config/tvbox-ok.json"
TIMEOUT = 25
UA = {"User-Agent": "okhttp/3.15", "Cache-Control": "no-cache"}

# 需要检查的对外地址。cdn 是壳默认用的，必须重点看。
ENDPOINTS = [
    ("raw", "https://raw.githubusercontent.com/{repo}/{branch}/{path}"),
    ("jsdelivr-cdn", "https://cdn.jsdelivr.net/gh/{repo}@{branch}/{path}"),
    ("jsdelivr-fastly", "https://fastly.jsdelivr.net/gh/{repo}@{branch}/{path}"),
    ("jsdelivr-gcore", "https://gcore.jsdelivr.net/gh/{repo}@{branch}/{path}"),
    ("jsdelivr-testingcf", "https://testingcf.jsdelivr.net/gh/{repo}@{branch}/{path}"),
]

ALLOWED_FIELDS = {"key", "name", "type", "api", "searchable",
                  "quickSearch", "filterable", "ext", "group"}


def load_local():
    with open(OK_FILE, encoding="utf-8-sig") as f:
        data = json.load(f)
    return data, len(data.get("sites") or [])


def check(name, url):
    started = time.monotonic()
    result = {"endpoint": name, "url": url, "ok": False,
              "sites": None, "extra_fields": [], "error": "",
              "ms": 0, "match": False}
    try:
        req = urllib.request.Request(url, headers=UA)
        with net.open_direct(req, timeout=TIMEOUT) as r:
            body = r.read().decode("utf-8-sig", errors="replace")
        data = json.loads(body)
        sites = data.get("sites") or []
        extra = set()
        for s in sites:
            if isinstance(s, dict):
                extra |= (set(s) - ALLOWED_FIELDS)
        result.update(ok=True, sites=len(sites), extra_fields=sorted(extra))
    except urllib.error.HTTPError as e:
        result["error"] = "HTTP %s" % e.code
    except urllib.error.URLError as e:
        result["error"] = "网络错误：%s" % str(getattr(e, "reason", e))[:60]
    except json.JSONDecodeError as e:
        result["error"] = "JSON 解析失败：%s" % str(e)[:60]
    except Exception as e:  # noqa: BLE001
        result["error"] = "%s: %s" % (type(e).__name__, str(e)[:60])
    result["ms"] = int((time.monotonic() - started) * 1000)
    return result


def main():
    if not os.path.exists(OK_FILE):
        print("[跳过] 本地缺少 %s" % OK_FILE, file=sys.stderr)
        return 1

    _, local_sites = load_local()
    print("[接口] 本地 tvbox-ok.json: %d 个站点" % local_sites)

    results = []
    for name, template in ENDPOINTS:
        url = template.format(repo=REPO, branch=BRANCH, path=PATH)
        r = check(name, url)
        r["match"] = (r["sites"] == local_sites)
        results.append(r)
        if r["ok"]:
            flag = "一致" if r["match"] else "不一致"
            print("  %-20s %4dms  sites=%-4d %s%s" % (
                name, r["ms"], r["sites"], flag,
                ("  多余字段=" + ",".join(r["extra_fields"])) if r["extra_fields"] else ""))
        else:
            print("  %-20s %4dms  失败：%s" % (name, r["ms"], r["error"]))

    matched = sum(1 for r in results if r["match"])
    healthy = matched == len(results)
    payload = {
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        "local_sites": local_sites,
        "endpoints": results,
        "matched": matched,
        "total_endpoints": len(results),
        "healthy": healthy,
        # 不一致时给出人话结论
        "summary": ("全部 %d 个节点与本地一致" % len(results)) if healthy else
                   ("%d/%d 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）"
                    % (len(results) - matched, len(results))),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, OUT)

    print()
    if healthy:
        print("[结论] %s" % payload["summary"])
    else:
        print("[警告] %s" % payload["summary"])
        # 不一致不视为失败（CDN 延迟是正常现象），但明确提示
    print("输出：%s" % OUT)
    return 0


# 2026-12-04：确认本批从国内直连视角跑（非 CN 出口直接中止）
net.assert_direct()

if __name__ == "__main__":
    sys.exit(main())
