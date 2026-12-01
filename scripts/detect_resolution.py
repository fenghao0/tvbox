# -*- coding: utf-8 -*-
"""检测源的视频规格：分辨率、方向、声明带宽。

数据来源：m3u8 清单里的标签，不需要下载视频。
  #EXT-X-STREAM-INF:BANDWIDTH=1500000,RESOLUTION=720x406

  · RESOLUTION   —— 分辨率，可推出画面方向（横屏/竖屏）
  · BANDWIDTH   —— 源自报的码率（仅参照，实际可能虚标）

用途：
  1. 给配置加 orientation 标记，客户端可按需过滤
  2. 与实测码率对照，能识别「声明带宽虚标」的源

抽样执行（每轮 N 个），结果写 config/resolution-map.json。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "resolution-map.json")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}
TIMEOUT = int(os.environ.get("RES_TIMEOUT", "8"))
SAMPLE_N = int(os.environ.get("RES_SAMPLE_N", "20"))
GAP = float(os.environ.get("RES_GAP", "1.5"))


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def get(url, cap=256 * 1024):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read(cap).decode("utf-8", "replace")


def orientation_of(w, h):
    """按宽高比判断画面方向。

    竖屏短视频的典型特征：宽 < 高，或宽高比 < 0.8
    （0.8~1.2 的接近方形算横屏，避免把 1:1 的老片误判）
    """
    try:
        w, h = int(w), int(h)
    except (TypeError, ValueError):
        return ""
    if not w or not h:
        return ""
    if w < h:
        return "竖屏"
    if w / h < 0.8:
        return "竖屏"
    return "横屏"


def parse_m3u8(text):
    """从 m3u8 文本里解析各清晰度的分辨率与带宽。"""
    out = []
    # 形式一：#EXT-X-STREAM-INF:...,RESOLUTION=720x406,BANDWIDTH=1500000
    for m in re.finditer(r"RESOLUTION=(\d+)x(\d+)", text):
        w, h = m.group(1), m.group(2)
        # 找同一行里的 BANDWIDTH
        start = text.rfind("\n", 0, m.start()) + 1
        line = text[start:m.start()]
        bw = re.search(r"BANDWIDTH=(\d+)", line)
        out.append({"w": int(w), "h": int(h),
                    "bandwidth": int(bw.group(1)) if bw else 0})
    # 形式二：只有分辨率没有 BANDWIDTH（部分源）
    if not out:
        for m in re.finditer(r"RESOLUTION=(\d+)x(\d+)", text):
            out.append({"w": int(m.group(1)), "h": int(m.group(2)), "bandwidth": 0})
    # 去重
    seen, uniq = set(), []
    for r in out:
        k = (r["w"], r["h"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq


def pick_source(api):
    """取该源第一个能用的 m3u8。"""
    try:
        d = json.loads(get(build(api, ac="list")))
        lst = d.get("list") or []
        if not lst:
            return None
        det = json.loads(get(build(api, ac="detail", ids=lst[0].get("vod_id"))))
        play = str((det.get("list") or [{}])[0].get("vod_play_url") or "")
    except Exception:  # noqa: BLE001
        return None
    urls = re.findall(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", play)
    return urls[0] if urls else None


def main():
    if not os.path.exists(STATUS):
        print("[错误] 缺少 config/status.json", file=sys.stderr)
        return 2
    with open(STATUS, encoding="utf-8-sig") as f:
        status = json.load(f)

    # 读上轮结果，优先复查已知有分辨率的源（跟踪其变化）
    prev = {}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding="utf-8-sig") as f:
                for e in json.load(f).get("entries") or []:
                    prev[e["api"]] = e
        except (OSError, ValueError):
            prev = {}

    pool = [e for e in status.get("sites") or [] if e.get("ok") and e.get("items")]
    known = [e for e in pool if e["api"] in prev]
    fresh = [e for e in pool if e["api"] not in prev]
    # 三分之一名额给老源（看分辨率是否变化），其余给新源（扩覆盖）
    n_old = min(len(known), max(1, SAMPLE_N // 3))
    picked = known[:n_old] + fresh[:SAMPLE_N - n_old]

    print("[分辨率检测] %d 个源（老源 %d，新源 %d）"
          % (len(picked), n_old, len(picked) - n_old), flush=True)

    entries = []
    for i, e in enumerate(picked, 1):
        rec = {"api": e["api"], "name": e.get("name"),
               "resolutions": [], "orientation": "", "max_bandwidth": 0}
        try:
            m3u8 = pick_source(e["api"])
            if m3u8:
                rec["m3u8"] = m3u8
                res = parse_m3u8(get(m3u8))
                rec["resolutions"] = res
                if res:
                    best = max(res, key=lambda r: r["w"] * r["h"])
                    rec["max_w"], rec["max_h"] = best["w"], best["h"]
                    rec["orientation"] = orientation_of(best["w"], best["h"])
                    rec["max_bandwidth"] = max(r["bandwidth"] for r in res)
                    rec["declared_kbps"] = rec["max_bandwidth"] // 1000
            else:
                rec["error"] = "无 m3u8"
        except Exception as e:  # noqa: BLE001
            rec["error"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        entries.append(rec)
        if i % 5 == 0 or rec.get("orientation"):
            print("  %2d/%d %-24s %-6s %s" % (
                i, len(picked), str(rec.get("name"))[:24],
                rec.get("orientation") or "-",
                ("%dx%d" % (rec.get("max_w", 0), rec.get("max_h", 0)))
                if rec.get("max_w") else (rec.get("error") or "")[:30]), flush=True)
        if i < len(picked):
            time.sleep(GAP)

    # 合并历史（覆盖累积）
    merged = {}
    for r in (prev.get(k) or {} for k in []):
        merged[r["api"]] = r
    for r in entries:
        merged[r["api"]] = r
    all_entries = list(merged.values())

    with_res = [r for r in all_entries if r.get("orientation")]
    vertical = [r for r in with_res if r["orientation"] == "竖屏"]
    payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(all_entries),
        "with_resolution": len(with_res),
        "vertical": len(vertical),
        "vertical_ratio": round(len(vertical) / len(with_res), 2) if with_res else 0,
        "note": "分辨率取自 m3u8 的 RESOLUTION 标签；bandwidth 为源自报，可能虚标",
        "entries": all_entries,
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print()
    print("[完成] 累计 %d 个源，其中 %d 个有分辨率，竖屏 %d 个（%.0f%%）"
          % (len(all_entries), len(with_res), len(vertical), payload["vertical_ratio"] * 100))
    print("[输出] %s" % OUT)

    # 精简版：只保留有分辨率的条目，供远程快速查阅（完整版已含错误信息，较冗长）
    slim = {
        "at": payload["at"],
        "total": payload["total"],
        "with_resolution": payload["with_resolution"],
        "vertical": payload["vertical"],
        "vertical_ratio": payload["vertical_ratio"],
        "note": payload["note"],
        "entries": [
            {"api": r["api"], "name": r.get("name"),
             "orientation": r.get("orientation", ""),
             "resolution": ("%dx%d" % (r["max_w"], r["max_h"]))
                           if r.get("max_w") and r.get("max_h") else "",
             "declared_kbps": r.get("declared_kbps", 0)}
            for r in all_entries if r.get("orientation")
        ],
    }
    slim_out = os.path.join(ROOT, "config", "resolution-slim.json")
    with open(slim_out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(slim, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("[输出] %s（%d 个有分辨率的源）" % (slim_out, len(slim["entries"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
