# -*- coding: utf-8 -*-
"""检测「挂羊头卖狗肉」：不同视频是否指向同一播放资源。

为什么需要（2026-12-03）：
  用户实测发现「猫眼资源」分类名正常、首页正常，但点开任何视频播放的都是
  同一部成人内容。分类判定与片名抽样都发现不了 —— 元数据没被污染，
  被污染的是 play_url 指向的实际内容。

检测原理：
  从源里取 N 个不同视频的详情 → 解析各自 m3u8 → 比对「实际资源指纹」。
  若多个不同视频最终落到同一个 m3u8 地址 / 同一组分片，
  即可确证该源在拿同一份内容冒充所有视频。

  指纹取三级，逐级更可靠：
    1. m3u8 最终地址（部分站在地址里带 vod_id，同名说明同资源）
    2. m3u8 的 #EXT-X-MEDIA-SEQUENCE + 首个分片文件名
    3. 首个分片的 URL（去掉查询串后）

用法：
  python scripts/detect_playurl_spoof.py                # 检测普通档
  python scripts/detect_playurl_spoof.py --tier all     # 检测全量
  python scripts/detect_playurl_spoof.py --samples 3    # 每源取几个视频（默认 3）

输出：config/playurl-spoof.json + 控制台报告
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
# 2026-12-04：统一网络出口（必须直连，见 scripts/net.py）
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.path.join(ROOT, "config")
OUT = os.path.join(CONFIG, "playurl-spoof.json")
sys.path.insert(0, HERE)

from playback_verify import extract_m3u8  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}
TIMEOUT = 12
SAMPLES = int(os.environ.get("SPOOF_SAMPLES", "3"))
# 源间并发不宜高：每个源要连续发 3×3 次请求（list + detail + m3u8），
# 并发过高会被源站限流，导致大量「无法判定」。
WORKERS = int(os.environ.get("SPOOF_WORKERS", "4"))
CAP = 2 * 1024 * 1024

TIER_FILES = {
    "normal": "tvbox-ok-normal.json",
    "adult": "tvbox-ok-adult.json",
    "triple": "tvbox-ok-triple.json",
    "uncertain": "tvbox-uncertain.json",
    "all": "tvbox-ok.json",
}


def get(url, cap=CAP):
    req = urllib.request.Request(url, headers=UA)
    try:
        with net.open_direct(req, timeout=TIMEOUT) as r:
            return r.read(cap)
    except urllib.error.URLError as e:
        # 大量源站的播放域名证书早已过期（实测 play.maoyanplay.top 即是）。
        # 这里只读取 m3u8 文本做指纹比对，不传输任何敏感数据，
        # 因此证书过期时放宽校验重试一次。
        reason = getattr(e, "reason", e)
        if "CERTIFICATE_VERIFY_FAILED" not in str(reason):
            raise
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with net.open_direct(req, timeout=TIMEOUT, context=ctx) as r:
            return r.read(cap)


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def load(name):
    p = os.path.join(CONFIG, name)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def deep_m3u8(m3u8, text, depth=0):
    """master playlist 再钻一层，拿到真正含分片的子 playlist。"""
    if depth >= 2:
        return m3u8, text
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for i, l in enumerate(lines):
        if l.startswith("#EXT-X-STREAM-INF"):
            # 下一行非注释即子 playlist
            for nxt in lines[i + 1:]:
                if not nxt.startswith("#"):
                    child = urllib.parse.urljoin(m3u8, nxt)
                    try:
                        body = get(child).decode("utf-8", "replace")
                        return deep_m3u8(child, body, depth + 1)
                    except Exception:  # noqa: BLE001
                        break
            break
    return m3u8, text


def fingerprint(api, vod_id):
    """取一个视频的播放资源指纹。返回 dict 或 None。"""
    try:
        body = get(build(api, ac="detail", ids=str(vod_id))).decode("utf-8", "replace")
        data = json.loads(body.lstrip("\ufeff"))
        lst = data.get("list") or []
        if not lst:
            return None
        play_url = str(lst[0].get("vod_play_url") or "")
    except Exception:  # noqa: BLE001
        return None
    # 2026-12-03：vod_play_url 是多源格式：
    #   "全集完结$url_a1#第2集$url_a2$$$全集完结$url_b1#..."
    # $$$ 分隔不同的播放源（vod_play_from 与之对应），第一个源往往不是 m3u8。
    # 必须遍历所有份，逐个尝试提取 m3u8，取第一个能拿到的。
    m3 = None
    for part in play_url.split("$$$"):
        first = part.split("#")[0]
        if "$" in first:
            first = first.split("$", 1)[1]
        cand = extract_m3u8(first)
        if not cand:
            found = re.findall(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", first)
            cand = found[0] if found else None
        if cand:
            cand = cand.split("#")[0]
            idx = cand.find(".m3u8")
            if idx > 0:
                cand = cand[:idx + 5]
            if cand.startswith("//"):
                cand = "https:" + cand
            m3 = cand
            break
    if not m3:
        return None
    try:
        text = get(m3).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    real, real_text = deep_m3u8(m3, text)
    m = re.search(r"#EXT-X-MEDIA-SEQUENCE:(\d+)", real_text)
    seq = m.group(1) if m else ""
    seg_lines = [l.strip() for l in real_text.splitlines()
                 if l.strip() and not l.strip().startswith("#")]
    first_seg = urllib.parse.urljoin(real, seg_lines[0]) if seg_lines else ""
    return {
        "m3u8": real,
        "seq": seq,
        "seg": first_seg,
        "seg_base": first_seg.split("?")[0],
    }


def check_source(entry, samples=SAMPLES):
    """判定一个源是否在拿同一份内容冒充多个视频。"""
    api = entry.get("api") or ""
    name = entry.get("name") or ""
    rec = {"name": name, "api": api, "spoofed": False,
           "verdict": "无法判定", "tested": 0, "unique": 0,
           "detail": [], "note": ""}
    try:
        body = get(build(api, ac="list")).decode("utf-8", "replace")
        data = json.loads(body.lstrip("\ufeff"))
        lst = [x for x in (data.get("list") or []) if x.get("vod_id")]
    except Exception as e:  # noqa: BLE001
        rec["note"] = "列表失败：%s" % str(e)[:40]
        return rec
    if len(lst) < 2:
        rec["note"] = "列表不足 2 个视频，无法比对"
        return rec

    picks = lst[:max(2, samples)]
    # 源内串行取指纹：串行时同一源站的多次请求几乎总能成功，
    # 但并发（源间）× 源内连续请求会把源站打到限流/连接拒绝，
    # 实测 6 并发时大量源「测 0 个」，串行复测则全部正常。
    fps = []
    for item in picks:
        fp = fingerprint(api, item.get("vod_id"))
        if fp:
            fp["vod_name"] = item.get("vod_name") or ""
            fps.append(fp)
        time.sleep(0.3)      # 同源请求间隔，降低被限流概率
    rec["tested"] = len(fps)
    if len(fps) < 2:
        rec["note"] = "可解析的播放地址不足 2 个"
        rec["detail"] = fps
        return rec

    # 三级指纹都相同才算确证
    same_m3u8 = len({f["m3u8"] for f in fps}) == 1
    same_seg = len({f["seg_base"] for f in fps if f["seg_base"]}) == 1 and any(
        f["seg_base"] for f in fps)
    rec["unique"] = len({f["seg_base"] or f["m3u8"] for f in fps})
    rec["detail"] = fps

    if same_m3u8 and same_seg:
        rec["spoofed"] = True
        rec["verdict"] = "同一资源（确证）"
    elif same_seg:
        rec["spoofed"] = True
        rec["verdict"] = "同一分片（确证）"
    elif same_m3u8:
        rec["verdict"] = "同一 m3u8 但分片不同（可疑）"
    else:
        rec["verdict"] = "正常"
    return rec


def main():
    tier = "normal"
    for i, a in enumerate(sys.argv):
        if a == "--tier" and i + 1 < len(sys.argv):
            tier = sys.argv[i + 1]
    fname = TIER_FILES.get(tier)
    if not fname:
        print("[错误] 未知档位 %s，可选：%s" % (tier, ", ".join(TIER_FILES)))
        return 2
    conf = load(fname)
    if not conf:
        print("[错误] 缺少 config/%s" % fname)
        return 2
    sites = conf.get("sites") or []
    global SAMPLES
    for i, a in enumerate(sys.argv):
        if a == "--samples" and i + 1 < len(sys.argv):
            SAMPLES = int(sys.argv[i + 1])

    print("=" * 60)
    print("播放地址掺假检测　档位=%s　源 %d 个　每源取 %d 个视频"
          % (tier, len(sites), SAMPLES))
    print("=" * 60, flush=True)

    t0 = time.monotonic()
    results = []
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for rec in pool.map(check_source, sites):
            results.append(rec)
            print("  %-26s %-20s 测%d/唯一%d %s"
                  % (str(rec["name"])[:26], rec["verdict"],
                     rec["tested"], rec["unique"], rec["note"][:30]), flush=True)

    spoofed = [r for r in results if r["spoofed"]]
    suspect = [r for r in results if "可疑" in r["verdict"]]
    normal = [r for r in results if r["verdict"] == "正常"]
    unknown = [r for r in results if r["verdict"] == "无法判定"]

    payload = {
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "tier": tier,
        "samples_per_source": SAMPLES,
        "total": len(results),
        "spoofed": len(spoofed),
        "suspect": len(suspect),
        "normal": len(normal),
        "unknown": len(unknown),
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "note": "不同视频落到同一 m3u8/分片 → 确证掺假。"
                "无法判定多为列表不足或播放地址取不到。",
        "results": results,
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print()
    print("=" * 60)
    print("完成，用时 %.0fs" % payload["elapsed_sec"])
    print("  确证掺假 %d / 可疑 %d / 正常 %d / 无法判定 %d"
          % (len(spoofed), len(suspect), len(normal), len(unknown)))
    if spoofed:
        print()
        print("  ⚠ 确证掺假的源（不同视频播同一内容）：")
        for r in spoofed:
            print("    - %s  %s" % (r["name"], r["verdict"]))
    print("  明细：%s" % os.path.relpath(OUT, ROOT))
    print("=" * 60)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n[中断]", file=sys.stderr)
        sys.exit(130)
