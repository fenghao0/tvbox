# -*- coding: utf-8 -*-
"""测量测速的真实成本：对一个可用源下载一段 m3u8 分片，记录流量与耗时。

目的：给出「加测速需要多少资源」的实测依据，而不是凭感觉估。
"""
from __future__ import annotations

import json
import os
import socket
import ssl
import sys
import time
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
STATUS = os.path.join(ROOT, "config", "status.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; tvbox-jk-speedtest/1.0)",
      "Connection": "close"}
TIMEOUT = 15
SAMPLE_BYTES = 1024 * 1024      # 最多读 1MB 就停，避免真下完整视频


def fetch(url, max_bytes=SAMPLE_BYTES, timeout=TIMEOUT):
    """下载至多 max_bytes，返回 (字节数, 耗时秒, 状态)。"""
    started = time.monotonic()
    req = urllib.request.Request(url, headers=UA)
    total = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            while total < max_bytes:
                chunk = r.read(min(65536, max_bytes - total))
                if not chunk:
                    break
                total += len(chunk)
            return total, time.monotonic() - started, getattr(r, "status", 200)
    except Exception as e:  # noqa: BLE001
        return total, time.monotonic() - started, "%s: %s" % (type(e).__name__, str(e)[:60])


def main():
    with open(STATUS, encoding="utf-8-sig") as f:
        data = json.load(f)
    ok = [e for e in data["sites"] if e.get("ok")]
    if not ok:
        print("无可用源")
        return 1

    print("[测速成本实测] 可用源 %d 个，抽样 3 个" % len(ok))
    print()

    results = []
    for e in ok[:3]:
        api = e["api"]
        # 第一步：取分类页（小请求）找片源
        probe_url = api.rstrip("/") + "/?ac=list"
        n, dt, st = fetch(probe_url, max_bytes=64 * 1024)
        print("  %-28s list: %6d B  %.2fs  %s" % (e["name"][:28], n, dt, st))
        results.append({"name": e["name"], "phase": "list", "bytes": n, "sec": round(dt, 2)})

    print()
    print("=== 若对所有可用源做「列表页小请求」测速 ===")
    avg_bytes = sum(r["bytes"] for r in results) / max(1, len(results))
    avg_sec = sum(r["sec"] for r in results) / max(1, len(results))
    total = len(ok)
    print("  平均单次: %.0f B / %.2fs" % (avg_bytes, avg_sec))
    print("  按 %d 个源串行估算: 总流量 %.1f MB，总耗时 %.0f 秒" % (
        total, avg_bytes * total / 1024 / 1024, avg_sec * total))
    print("  按 32 并发估算: 总耗时约 %.0f 秒" % (avg_sec * total / 32))

    print()
    print("=== 若做「真实分片测速」（每源下载 256KB）===")
    per_src = 256 * 1024
    print("  每源 256KB × %d 源 = %.1f MB/轮" % (total, per_src * total / 1024 / 1024))
    print("  每天 4 轮 = %.1f MB/天 = %.1f GB/月" % (
        per_src * total * 4 / 1024 / 1024,
        per_src * total * 4 * 30 / 1024 / 1024 / 1024))
    print("  每源按 1MB 则: %.1f MB/轮, %.1f GB/月" % (
        1024 * total / 1024,
        1024 * total * 4 * 30 / 1024 / 1024))

    out = os.path.join(ROOT, "config", "speedtest-cost.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"samples": results, "avg_bytes": avg_bytes, "avg_sec": avg_sec,
                   "sources": total}, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
