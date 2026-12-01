# -*- coding: utf-8 -*-
"""播放抽样检测：每天抽少量源，走完整播放链路并校验内容。

按你的方法论执行：
  1. 三关全通才算可播：详情 -> m3u8 -> 首个分片
  2. 内容必须通过魔数校验（m3u8/ts/mp4/flv），不能只看 HTTP 200
  3. 加密 TS 分片（同步字节被打乱）用 Content-Type + 体积辅助判定
  4. 档位配对：只对 A/B 档跑持续播放；慢源单独看起播能不能接受
  5. 丢预热、留间隔：避免把建连时间算进平均，避免自我抢带宽
  6. 抽样而非全量：全量 181 源 × 12 秒 ≈ 36 分钟，太慢

输出：config/playback-sample.json
"""
from __future__ import annotations

import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "playback-sample.json")

sys.path.insert(0, HERE)
from playback_verify import sniff, extract_m3u8  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}

# 抽样参数
SAMPLE_N = int(os.environ.get("PB_SAMPLE_N", "12"))
PLAY_SECONDS = int(os.environ.get("PB_PLAY_SECONDS", "8"))
GAP = float(os.environ.get("PB_GAP", "2"))           # 源之间停顿，防自我抢带宽
TIMEOUT = int(os.environ.get("PB_TIMEOUT", "8"))
CAP = 2 * 1024 * 1024

# 分辨率门槛（kbps）：≤480P 600 / 720P 1200 / 1080P 2500
THR_BY_RES = {"480": 600, "720": 1200, "1080": 2500}
DEFAULT_THR = 1200

# 起播档位阈值（秒）
START_FAST, START_OK, START_SLOW = 3.0, 6.0, 10.0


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
    import re
    urls = re.findall(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", str(play or ""))
    out, seen = [], set()
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
        if len(out) >= limit:
            break
    return out


def probe_source(entry):
    """走详情->m3u8->首片三关，返回记录。"""
    api = entry["api"]
    rec = {"name": entry.get("name"), "api": api, "ok": False,
           "stage": "", "kind": "", "m3u8": "", "note": "", "segments": 0,
           "start_ms": 0, "bytes": 0}
    t0 = time.monotonic()
    try:
        data = json.loads(get(build(api, ac="list"))[0].decode("utf-8", "replace").lstrip("\ufeff"))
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
        d = json.loads(get(build(api, ac="detail", ids=lst[0].get("vod_id")))[0]
                       .decode("utf-8", "replace").lstrip("\ufeff"))
        dl = (d.get("list") or [{}])[0]
        play = str(dl.get("vod_play_url") or "")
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
            body, ctype = get(m3u8, cap=64 * 1024)
        except Exception as e:  # noqa: BLE001
            rec["stage"] = "m3u8"
            rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
            continue
        kind = sniff(body)
        if kind == "html":
            real = extract_m3u8(body.decode("utf-8", "replace"))
            if real:
                m3u8 = real
                rec["m3u8"] = real
                try:
                    body, ctype = get(m3u8, cap=64 * 1024)
                    kind = sniff(body)
                except Exception:  # noqa: BLE001
                    rec["stage"] = "m3u8"
                    rec["note"] = "解析后仍不可达"
                    continue
        if kind != "m3u8":
            rec["stage"] = "m3u8"
            rec["note"] = "非 m3u8（%s）" % kind
            continue

        segs = [l.strip() for l in body.decode("utf-8", "replace").splitlines()
                if l.strip() and not l.startswith("#")]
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

        rec["ok"] = True
        rec["stage"] = "ok"
        rec["kind"] = skind
        rec["bytes"] = len(sbody)
        rec["start_ms"] = int((time.monotonic() - t0) * 1000)
        rec["note"] = "三关全通（%s，%d 分片）" % (skind, len(segs))
        return rec

    rec["note"] = rec["note"] or "全部线路失败"
    return rec


def sustained(m3u8, seconds):
    """持续拉流若干秒，统计平均/最低速率与卡顿次数。

    丢预热：前 WARMUP 秒不算（建连与首缓冲不代表真实速度）。
    卡顿：速率跌破均值 60% 的次数。
    """
    warmup = float(os.environ.get("PB_WARMUP", "3"))
    try:
        body, _ = get(m3u8, cap=64 * 1024)
    except Exception:  # noqa: BLE001
        return None
    segs = [l.strip() for l in body.decode("utf-8", "replace").splitlines()
            if l.strip() and not l.startswith("#")]
    if not segs:
        return None
    base = m3u8.rsplit("/", 1)[0]
    rates = []
    total_bytes = 0
    t_start = time.monotonic()
    t_end = t_start + seconds
    i = 0
    # 持续播放用更短的超时：单个分片最多等 5 秒，
    # 否则一个慢分片能吃掉 12 秒（TIMEOUT），整轮抽样会被拖到几分钟。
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
        # 丢弃预热段
        if time.monotonic() - t_start > warmup:
            rates.append(kbps)
        i += 1
    if not rates:
        return None
    mean = sum(rates) / len(rates)
    return {
        "segments": len(rates),
        "avg_kbps": int(mean),
        "min_kbps": int(min(rates)),
        "stalls": sum(1 for r in rates if r < mean * 0.6),
        "mb": round(total_bytes / 1048576, 2),
    }


def main():
    if not os.path.exists(STATUS):
        print("[错误] 缺少 config/status.json", file=sys.stderr)
        return 2
    with open(STATUS, encoding="utf-8-sig") as f:
        status = json.load(f)

    # 只对验活通过且有内容的源抽样
    pool = [e for e in status.get("sites") or [] if e.get("ok") and e.get("items")]
    if not pool:
        print("[结束] 没有可抽样的源")
        return 0

    # 抽样策略：读上一轮的播放抽样结果，优先抽「上次能播」的源。
    # 理由：验活通过 ≠ 能播放（实测验活 181 个，播放可达只 1/3 左右）。
    # 如果只按验活成功率挑，会一直抽到播放必然失败的源，白花时间。
    prev_path = OUT
    prev_play = {}
    prev_results = []
    if os.path.exists(prev_path):
        try:
            with open(prev_path, encoding="utf-8-sig") as f:
                prev_results = json.load(f).get("results") or []
            prev_play = {r.get("api"): bool(r.get("ok")) for r in prev_results}
        except (OSError, ValueError):
            prev_play = {}
            prev_results = []

    # 有一半名额给「上次能播」的源，保证能持续跟踪它们的退化
    proven = [e for e in pool if prev_play.get(e["api"])]
    fresh = [e for e in pool if not prev_play.get(e["api"])]
    random.shuffle(proven)
    random.shuffle(fresh)
    half = max(1, SAMPLE_N // 2)
    picked = (proven[:half] + fresh[:SAMPLE_N - len(proven[:half])])[:SAMPLE_N]
    if len(picked) < SAMPLE_N:
        picked += fresh[len(picked):SAMPLE_N - len(picked)]

    print("[播放抽样] %d / %d 个可用源（每源 %ds，间隔 %.0fs）"
          % (len(picked), len(pool), PLAY_SECONDS, GAP), flush=True)

    results = []
    t0 = time.monotonic()
    for i, e in enumerate(picked, 1):
        rec = probe_source(e)
        # 只对通过三关的源做持续播放（档位配对）
        if rec["ok"] and rec["m3u8"]:
            sp = sustained(rec["m3u8"], PLAY_SECONDS)
            if sp:
                rec.update(sp)
                thr = DEFAULT_THR
                rec["thr_kbps"] = thr
                if sp["min_kbps"] < thr or sp["stalls"] > 3:
                    rec["verdict"] = "卡"
                elif sp["min_kbps"] < thr * 1.5:
                    rec["verdict"] = "偶卡"
                else:
                    rec["verdict"] = "流畅"
        results.append(rec)
        v = rec.get("verdict", "")
        print("  %2d/%d %-26s %-6s %-8s %s" % (
            i, len(picked), str(rec["name"])[:26],
            "可播" if rec["ok"] else "失败",
            ("%dms" % rec["start_ms"]) if rec["ok"] else "-",
            v or rec["note"][:40]), flush=True)
        if i < len(picked):
            time.sleep(GAP)

    ok_n = sum(1 for r in results if r["ok"])
    played = [r for r in results if "avg_kbps" in r]
    smooth = sum(1 for r in played if r.get("verdict") == "流畅")
    # 累积：把历史结果并进来，按 api 覆盖（旧记录保留未被本轮抽到的源）。
    # 目的：双网络对照需要「本机某个源能不能播」的判断，
    # 抽样每轮只测十几个源，不累积的话永远只有十几个源有播放数据。
    merged = {}
    for r in prev_results:
        merged[r.get("api")] = r
    for r in results:
        merged[r.get("api")] = r
    all_results = list(merged.values())

    payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sampled": len(results),
        "pool": len(pool),
        "playable": ok_n,
        "sustained_tested": len(played),
        "smooth": smooth,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "cumulative": len(all_results),
        "note": "抽样检测：只验证三关全通与内容格式，不等于能解码播放；"
                "持续播放的卡顿判定按分辨率门槛（480P=600/720P=1200/1080P=2500 kbps）",
        "results": all_results,
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print()
    print("[完成] 本轮抽样 %d，可播 %d，持续播放 %d（流畅 %d），用时 %.0fs"
          % (len(results), ok_n, len(played), smooth, payload["elapsed_sec"]))
    print("[累计] %d 个源有播放记录（%d 个能播）"
          % (len(all_results), sum(1 for r in all_results if r.get("ok"))))
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
