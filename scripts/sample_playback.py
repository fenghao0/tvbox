# -*- coding: utf-8 -*-
"""对比「测速」与「播放验证」的真实成本。

测速    ：请求 ?ac=list，量接口响应速度（已有数据）
播放验证：请求 ?ac=detail&ids=N 拿播放地址，再解析 m3u8，再下载首个分片

只抽样 2 个可用源，避免大流量。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "playback-probe.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; tvbox-jk/1.0)", "Connection": "close"}
TIMEOUT = 20
SLICE_CAP = 256 * 1024      # 每个分片最多读 256KB
SAMPLES = 2


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def fetch(url, cap=512 * 1024):
    t0 = time.monotonic()
    total = 0
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        buf = bytearray()
        while total < cap:
            chunk = r.read(32768)
            if not chunk:
                break
            buf += chunk
            total += len(chunk)
            if len(buf) > 1024 * 1024:
                break
        return bytes(buf), time.monotonic() - t0


def verify_one(name, api):
    """对单个源做完整播放验证，返回各阶段耗时与流量。"""
    result = {"name": name, "api": api, "steps": [], "ok": False,
              "total_bytes": 0, "total_sec": 0.0}
    t_all = time.monotonic()

    def step(label, url, cap=512 * 1024):
        try:
            body, dt = fetch(url, cap)
            result["steps"].append({"step": label, "bytes": len(body),
                                    "sec": round(dt, 2), "ok": True})
            result["total_bytes"] += len(body)
            return body
        except Exception as e:  # noqa: BLE001
            result["steps"].append({"step": label, "bytes": 0,
                                    "sec": 0, "ok": False,
                                    "error": "%s: %s" % (type(e).__name__, str(e)[:50])})
            return None

    # 1) 列表页：拿一个 vod_id
    body = step("list", build(api, ac="list"))
    if not body:
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    try:
        data = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
    except Exception:  # noqa: BLE001
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    lst = data.get("list") or []
    if not lst:
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    vod_id = lst[0].get("vod_id")
    result["vod_id"] = vod_id

    # 2) 详情页：拿播放地址
    body = step("detail", build(api, ac="detail", ids=vod_id))
    if not body:
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    try:
        d = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
        dl = (d.get("list") or [{}])[0]
    except Exception:  # noqa: BLE001
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    play_url = str(dl.get("vod_play_url") or "")
    m = re.search(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", play_url)
    if not m:
        result["note"] = "无 m3u8 直链（可能是网盘或需特殊解析）"
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    m3u8 = m.group(1)
    result["m3u8"] = m3u8

    # 3) m3u8 清单
    body = step("m3u8", m3u8, cap=128 * 1024)
    if not body:
        result["total_sec"] = round(time.monotonic() - t_all, 2)
        return result
    text = body.decode("utf-8", "replace")
    result["m3u8_lines"] = len(text.splitlines())

    # 4) 首个分片
    base = m3u8.rsplit("/", 1)[0]
    seg = None
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            seg = line
            break
    if seg:
        seg_url = seg if seg.startswith("http") else base + "/" + seg
        body = step("segment", seg_url, cap=SLICE_CAP)
        if body:
            result["ok"] = True
            result["segment_bytes"] = len(body)

    result["total_sec"] = round(time.monotonic() - t_all, 2)
    return result


def main():
    with open(STATUS, encoding="utf-8-sig") as f:
        data = json.load(f)
    ok = [e for e in data["sites"] if e.get("ok")][:SAMPLES]

    print("[播放验证抽样] %d 个可用源" % len(ok))
    print()
    results = []
    for e in ok:
        r = verify_one(e["name"], e["api"])
        results.append(r)
        print("  %-22s 耗时 %5.1fs  流量 %7d B  %s" % (
            r["name"][:22], r["total_sec"], r["total_bytes"],
            "成功" if r["ok"] else "未完成"))
        for s in r["steps"]:
            mark = "OK " if s["ok"] else "FAIL"
            extra = s.get("error", "")
            print("     %-8s %-4s %7dB  %5.2fs %s" % (
                s["step"], mark, s["bytes"], s["sec"], extra))
        if r.get("note"):
            print("     备注: %s" % r["note"])
        print()

    if results:
        import statistics
        tb = statistics.mean(r["total_bytes"] for r in results)
        ts = statistics.mean(r["total_sec"] for r in results)
        print("=== 平均 ===")
        print("  每源流量: %.0f KB" % (tb / 1024))
        print("  每源耗时: %.1f 秒" % ts)
        succ = sum(1 for r in results if r["ok"])
        print("  完整验证成功: %d / %d" % (succ, len(results)))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
