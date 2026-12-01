# -*- coding: utf-8 -*-
"""实测单个源的测速成本：对比「复用请求」与「独立测速」两种方式的耗时。

只测 5 个可用源，用于给方案对比提供真实数据，不做全量。
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
STATUS = os.path.join(ROOT, "config", "status.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; tvbox-jk/1.0)", "Connection": "close"}
TIMEOUT = 20
SAMPLES = 5


def build_list_url(api):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.append(("ac", "list"))
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def timed_fetch(url, cap=512 * 1024):
    """返回 (字节数, 首字节耗时, 总耗时)。"""
    t0 = time.monotonic()
    first = None
    total = 0
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        while total < cap:
            chunk = r.read(32768)
            if not chunk:
                break
            if first is None:
                first = time.monotonic() - t0
            total += len(chunk)
    return total, (first or 0), time.monotonic() - t0


def main():
    with open(STATUS, encoding="utf-8-sig") as f:
        data = json.load(f)
    ok = [e for e in data["sites"] if e.get("ok")][:SAMPLES]
    if not ok:
        print("无可用源")
        return 1

    rows = []
    print("[实测] 抽样 %d 个可用源" % len(ok))
    print()
    print("  %-24s %-10s %-12s %-12s" % ("源", "字节", "首字节", "总耗时"))
    for e in ok:
        url = build_list_url(e["api"])
        try:
            n, first, total = timed_fetch(url)
            rows.append({"bytes": n, "first": first, "total": total})
            print("  %-24s %-10d %-12s %-12s" % (
                e["name"][:24], n,
                "%.0fms" % (first * 1000), "%.0fms" % (total * 1000)))
        except Exception as ex:  # noqa: BLE001
            print("  %-24s 失败 %s" % (e["name"][:24], str(ex)[:40]))

    if not rows:
        return 1

    avg_bytes = statistics.mean(r["bytes"] for r in rows)
    avg_first = statistics.mean(r["first"] for r in rows)
    avg_total = statistics.mean(r["total"] for r in rows)
    print()
    print("=== 平均值 ===")
    print("  响应体: %.1f KB" % (avg_bytes / 1024))
    print("  首字节: %.0f ms" % (avg_first * 1000))
    print("  总耗时: %.0f ms" % (avg_total * 1000))
    print("  有效速率: %.0f KB/s" % (avg_bytes / 1024 / max(avg_total, 0.001)))

    out = os.path.join(ROOT, "config", "speedtest-sample.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"samples": len(rows), "avg_bytes": avg_bytes,
                   "avg_first_s": avg_first, "avg_total_s": avg_total}, f,
                  ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
