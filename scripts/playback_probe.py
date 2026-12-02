# -*- coding: utf-8 -*-
"""播放抽样 + 分辨率检测（合并版）。

合并原因：
  原 playback_sample.py 和 detect_resolution.py 各自独立抽样，
  都要走 list → detail → m3u8 → 首片 这条链路，请求重复一半。
  实测两者合计占一轮耗时的 62%（206s + 112s）。

合并后：
  一次抽样同时产出两���结果，共用 list/detail/m3u8/首片的请求。
  抽样池也可以合并 —— 播放抽样想覆盖「能播的源」，分辨率检测想覆盖
  「所有有 m3u8 的源」，合并后用一个池子，各取所需。

输出：
  config/playback-sample.json   播放链路 + 持续播放测速
  config/resolution-map.json    分辨率与画面方向
"""
from __future__ import annotations

import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OUT_PB = os.path.join(ROOT, "config", "playback-sample.json")
OUT_RES = os.path.join(ROOT, "config", "resolution-map.json")

sys.path.insert(0, HERE)
from playback_verify import sniff, extract_m3u8  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}

TIMEOUT = int(os.environ.get("PB_TIMEOUT", "8"))
CAP = 2 * 1024 * 1024
SAMPLE_N = int(os.environ.get("PB_SAMPLE_N", "12"))
PLAY_SECONDS = int(os.environ.get("PB_PLAY_SECONDS", "8"))
GAP = float(os.environ.get("PB_GAP", "2"))
WARMUP = float(os.environ.get("PB_WARMUP", "3"))

# 分辨率门槛（kbps）：≤480P 600 / 720P 1200 / 1080P 2500
THR_BY_RES = {"480": 600, "720": 1200, "1080": 2500}
DEFAULT_THR = 1200


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def get(url, cap=CAP, timeout=None):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout or TIMEOUT) as r:
        return r.read(cap), (r.headers.get("Content-Type") or "").lower()


def all_m3u8(play, limit=3):
    urls = re.findall(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", str(play or ""))
    out, seen = [], set()
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
        if len(out) >= limit:
            break
    return out


def parse_m3u8_resolutions(text):
    """从 m3u8 文本解析各清晰度的分辨率与带宽。"""
    out = []
    for m in re.finditer(r"RESOLUTION=(\d+)x(\d+)", text):
        w, h = int(m.group(1)), int(m.group(2))
        start = text.rfind("\n", 0, m.start()) + 1
        line = text[start:m.start()]
        bw = re.search(r"BANDWIDTH=(\d+)", line)
        out.append({"w": w, "h": h, "bandwidth": int(bw.group(1)) if bw else 0})
    seen, uniq = set(), []
    for r in out:
        k = (r["w"], r["h"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq


def orientation_of(w, h):
    """宽 < 高 或 宽高比 < 0.8 → 竖屏。0.8~1.2 的方形算横屏。"""
    try:
        w, h = int(w), int(h)
    except (TypeError, ValueError):
        return ""
    if not w or not h:
        return ""
    if w < h or w / h < 0.8:
        return "竖屏"
    return "横屏"


def threshold_for_resolution(resolution):
    """按分辨率给出门槛 kbps。≤480P 600 / 720P 1200 / 1080P+ 2500。"""
    if not resolution:
        return DEFAULT_THR
    try:
        w, h = (int(x) for x in resolution.split("x"))
    except (ValueError, AttributeError):
        return DEFAULT_THR
    if h <= 480:
        return THR_BY_RES["480"]
    if h <= 720:
        return THR_BY_RES["720"]
    return THR_BY_RES["1080"]


def sustained(m3u8, seconds, segs_hint=None):
    """持续拉流若干秒，统计平均/最低速率与卡顿次数。丢前 WARMUP 秒。"""
    try:
        body, _ = get(m3u8, cap=64 * 1024)
    except Exception:  # noqa: BLE001
        return None
    segs = segs_hint or [l.strip() for l in body.decode("utf-8", "replace").splitlines()
                          if l.strip() and not l.startswith("#")]
    if not segs:
        return None
    base = m3u8.rsplit("/", 1)[0]
    rates, total_bytes = [], 0
    t_start = time.monotonic()
    t_end = t_start + seconds
    i = 0
    seg_timeout = min(TIMEOUT, 5)
    while time.monotonic() < t_end:
        seg = segs[i % len(segs)]
        url = seg if seg.startswith("http") else base + "/" + seg
        t1 = time.monotonic()
        try:
            data, _ = get(url, cap=CAP, timeout=seg_timeout)
        except Exception:  # noqa: BLE001
            data = b""
        dt = max(0.05, time.monotonic() - t1)
        kbps = len(data) * 8 / dt / 1000.0
        total_bytes += len(data)
        if time.monotonic() - t_start > WARMUP:
            rates.append(kbps)
        i += 1
    if not rates:
        return None
    mean = sum(rates) / len(rates)
    return {"segments": len(rates), "avg_kbps": int(mean),
            "min_kbps": int(min(rates)),
            "stalls": sum(1 for r in rates if r < mean * 0.6),
            "mb": round(total_bytes / 1048576, 2)}


def probe_source(entry):
    """一次请求链路，产出播放判定 + 分辨率信息。"""
    api = entry["api"]
    rec = {"name": entry.get("name"), "api": api, "ok": False, "stage": "",
           "kind": "", "m3u8": "", "note": "", "segments": 0,
           "start_ms": 0, "bytes": 0,
           "orientation": "", "resolution": "", "declared_kbps": 0}
    t0 = time.monotonic()
    try:
        body, _ = get(build(api, ac="list"), cap=2_000_000)
        data = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
        lst = data.get("list") or []
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "list"
        rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        return rec
    if not lst:
        rec["stage"] = "list"
        rec["note"] = "列表为空"
        return rec

    try:
        dbody, _ = get(build(api, ac="detail", ids=lst[0].get("vod_id")), cap=2_000_000)
        det = json.loads(dbody.decode("utf-8", "replace").lstrip("\ufeff"))
        play = str((det.get("list") or [{}])[0].get("vod_play_url") or "")
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "detail"
        rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        return rec

    cands = all_m3u8(play)
    if not cands:
        rec["stage"] = "detail"
        rec["note"] = "无 m3u8 直链"
        return rec

    for m3u8 in cands:
        rec["m3u8"] = m3u8
        try:
            mbody, _ = get(m3u8, cap=64 * 1024)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "m3u8"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            continue
        text = mbody.decode("utf-8", "replace")
        kind = sniff(mbody)
        if kind == "html":
            real = extract_m3u8(text)
            if real:
                m3u8 = real
                rec["m3u8"] = real
                try:
                    mbody, _ = get(m3u8, cap=64 * 1024)
                    text = mbody.decode("utf-8", "replace")
                    kind = sniff(mbody)
                except Exception:  # noqa: BLE001
                    rec["stage"] = "m3u8"
                    rec["note"] = "解析后仍不可达"
                    continue
        if kind != "m3u8":
            rec["stage"] = "m3u8"
            rec["note"] = "非 m3u8（%s）" % kind
            continue

        # 分辨率（同一份 m3u8，不用额外请求）
        res = parse_m3u8_resolutions(text)
        if res:
            best = max(res, key=lambda r: r["w"] * r["h"])
            rec["orientation"] = orientation_of(best["w"], best["h"])
            rec["resolution"] = "%dx%d" % (best["w"], best["h"])
            rec["declared_kbps"] = max(r["bandwidth"] for r in res) // 1000

        segs = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
        rec["segments"] = len(segs)
        if not segs:
            rec["stage"] = "segment"
            rec["note"] = "m3u8 无分片"
            continue
        base = m3u8.rsplit("/", 1)[0]
        seg = segs[0] if segs[0].startswith("http") else base + "/" + segs[0]
        try:
            sbody, sctype = get(seg)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "segment"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            continue
        skind = sniff(sbody)
        if skind == "other" and sctype.startswith("video/") and len(sbody) >= 256 * 1024:
            skind = "ts-encrypted"
        if skind not in ("ts", "mp4", "flv", "m3u8", "ts-encrypted"):
            rec["stage"] = "segment"
            rec["note"] = "分片非视频（%s %dB）" % (skind, len(sbody))
            continue

        rec.update({"ok": True, "stage": "ok", "kind": skind,
                    "bytes": len(sbody),
                    "start_ms": int((time.monotonic() - t0) * 1000),
                    "note": "三关全通（%s，%d 分片）" % (skind, len(segs))})
        rec["_segs"] = segs
        return rec

    rec["note"] = rec["note"] or "全部线路失败"
    return rec


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def main():
    if not os.path.exists(STATUS):
        print("[错误] 缺少 config/status.json", file=sys.stderr)
        return 2
    status = load_json(STATUS, {}) or {}
    pool = [e for e in status.get("sites") or [] if e.get("ok") and e.get("items")]
    if not pool:
        print("[结束] 没有可抽样的源")
        return 0

    # 抽样：一半给「上次能播」的源（跟踪退化），一半给没测过的（扩覆盖）
    prev_pb = load_json(OUT_PB, {}) or {}
    prev_play = {r.get("api"): bool(r.get("ok")) for r in (prev_pb.get("results") or [])}
    prev_res = load_json(OUT_RES, {}) or {}
    res_known = {e.get("api") for e in (prev_res.get("entries") or [])}

    proven = [e for e in pool if prev_play.get(e["api"])]
    fresh = [e for e in pool if not prev_play.get(e["api"])]
    random.shuffle(proven)
    random.shuffle(fresh)
    half = max(1, SAMPLE_N // 2)
    picked = (proven[:half] + fresh[:SAMPLE_N - len(proven[:half])])[:SAMPLE_N]

    print("[抽样] %d / %d 个可用源（每源 %ds，间隔 %.0fs）"
          % (len(picked), len(pool), PLAY_SECONDS, GAP), flush=True)

    results = []
    t0 = time.monotonic()
    for i, e in enumerate(picked, 1):
        rec = probe_source(e)
        segs = rec.pop("_segs", None)
        if rec["ok"] and rec["m3u8"]:
            sp = sustained(rec["m3u8"], PLAY_SECONDS, segs_hint=segs)
            if sp:
                rec.update(sp)
                thr = threshold_for_resolution(rec.get("resolution"))
                rec["thr_kbps"] = thr
                if sp["min_kbps"] < thr or sp["stalls"] > 3:
                    rec["verdict"] = "卡"
                elif sp["min_kbps"] < thr * 1.5:
                    rec["verdict"] = "偶卡"
                else:
                    rec["verdict"] = "流畅"
        results.append(rec)
        print("  %2d/%d %-26s %-6s %-9s %s" % (
            i, len(picked), str(rec["name"])[:26],
            "可播" if rec["ok"] else "失败",
            ("%dms" % rec["start_ms"]) if rec["ok"] else "-",
            rec.get("verdict") or rec["note"][:40]), flush=True)
        if i < len(picked):
            time.sleep(GAP)

    # ---- 播放结果（累积）----
    merged = {}
    for r in (prev_pb.get("results") or []):
        merged[r.get("api")] = r
    for r in results:
        merged[r.get("api")] = r
    all_pb = list(merged.values())
    played = [r for r in all_pb if "avg_kbps" in r]
    pb_payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sampled": len(results),
        "pool": len(pool),
        "playable": sum(1 for r in results if r["ok"]),
        "sustained_tested": len([r for r in results if "avg_kbps" in r]),
        "smooth": sum(1 for r in results if r.get("verdict") == "流畅"),
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "cumulative": len(all_pb),
        "note": "抽样检测：只验证三关全通与内容格式，不等于能解码播放；"
                "卡顿判定按分辨率门槛（480P=600/720P=1200/1080P=2500 kbps）",
        "results": all_pb,
    }
    with open(OUT_PB, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pb_payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    # ---- 分辨率结果（累积）----
    res_merged = {}
    for e in (prev_res.get("entries") or []):
        res_merged[e.get("api")] = e
    for r in results:
        res_merged[r["api"]] = {
            "api": r["api"], "name": r.get("name"),
            "resolutions": [], "orientation": r.get("orientation", ""),
            "max_bandwidth": (r.get("declared_kbps") or 0) * 1000,
            "declared_kbps": r.get("declared_kbps", 0),
        }
        if r.get("resolution"):
            w, h = (int(x) for x in r["resolution"].split("x"))
            res_merged[r["api"]]["max_w"] = w
            res_merged[r["api"]]["max_h"] = h
    all_res = list(res_merged.values())
    with_res = [r for r in all_res if r.get("orientation")]
    vertical = [r for r in with_res if r["orientation"] == "竖屏"]
    res_payload = {
        "at": pb_payload["at"],
        "total": len(all_res),
        "with_resolution": len(with_res),
        "vertical": len(vertical),
        "vertical_ratio": round(len(vertical) / len(with_res), 2) if with_res else 0,
        "note": "分辨率取自 m3u8 的 RESOLUTION 标签；bandwidth 为源自报，可能虚标",
        "entries": all_res,
    }
    with open(OUT_RES, "w", encoding="utf-8", newline="\n") as f:
        json.dump(res_payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print()
    print("[完成] 本轮 %d 个，可播 %d，流畅 %d；用时 %.0fs"
          % (len(results), pb_payload["playable"], pb_payload["smooth"],
             pb_payload["elapsed_sec"]))
    print("  播放累计 %d 条（能播 %d）"
          % (len(all_pb), sum(1 for r in all_pb if r.get("ok"))))
    print("  分辨率累计 %d 条（有分辨率 %d，竖屏 %d）"
          % (len(all_res), len(with_res), len(vertical)))
    print("[输出] %s" % OUT_PB)
    print("[输出] %s" % OUT_RES)
    return 0


if __name__ == "__main__":
    sys.exit(main())
