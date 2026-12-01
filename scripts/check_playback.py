# -*- coding: utf-8 -*-
"""播放验证抽样（每轮抽 N 个可用源，验证「点开能不能播」）。

与验活的分工：
  验活：?ac=list 能不能拿到 JSON          -> 接口活着
  播放验证：list -> detail -> m3u8 -> 首个分片 四步全通 -> 真能播

实测发现两者差异很大：有些源接口正常、列表有内容，但 m3u8 或分片
返回 404。这种源在壳里表现为「点开转圈或报错」。

成本（实测）：每源 4 个请求 / 约 16KB / 约 7 秒。
所以只抽样，不全量；每天 4 轮 × 10 个 = 40 个，约 3 天覆盖一遍。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 复用播放地址校验模块（阶段 1 魔数校验）
sys.path.insert(0, HERE)
try:
    from playback_verify import sniff
except ImportError:  # 兜底：模块缺失时退化为旧逻辑
    def sniff(buf):  # type: ignore[misc]
        return "unknown"
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "playback-status.json")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}
TIMEOUT = 20
SLICE_CAP = 256 * 1024
SAMPLE_N = int(os.environ.get("PLAYBACK_SAMPLE", "5"))

# 403 多为防盗链：影视壳播放时会带 Referer，探测器不带就会被拒。
# 这里按 CDN 常见规则重试：先用源站域名做 Referer，再用 m3u8 自身的域名。
def referer_candidates(m3u8, api):
    cands = []
    try:
        m_host = urllib.parse.urlsplit(m3u8).netloc
        a_host = urllib.parse.urlsplit(api).netloc
    except ValueError:
        return cands
    for h, scheme in ((a_host, "https"), (m_host, "https"), (m_host, "http")):
        if h:
            ref = "%s://%s/" % (scheme, h)
            if ref not in cands:
                cands.append(ref)
    return cands


def classify(err):
    """把失败原因归类，便于分辨「真失效」和「反爬/防盗链」。"""
    if not err:
        return "unknown"
    e = str(err)
    if "403" in e or "401" in e:
        return "forbidden"      # 防盗链，带 Referer 也失败
    if "404" in e:
        return "gone"           # 播放地址失效，壳里点开就是 404
    if "Disconnected" in e or "reset" in e.lower() or "timeout" in e.lower():
        return "blocked"        # 连接被拒/超时，疑似反爬
    return "other"


def build_url(api, **params):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(params.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def fetch(url, cap=512 * 1024, referer=None):
    total = 0
    headers = dict(UA)
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        chunks = []
        while total < cap:
            c = r.read(32768)
            if not c:
                break
            chunks.append(c)
            total += len(c)
        return b"".join(chunks)


def fetch_with_referer_retry(url, cap, api, m3u8):
    """先无 Referer 取；若 403/断连，再按候选 Referer 重试。

    返回 (body, referer_used, error)。error 为 None 表示成功。
    """
    last_err = None
    try:
        return fetch(url, cap), None, None
    except urllib.error.HTTPError as e:
        last_err = "HTTP %s" % e.code
        if e.code not in (403, 401, 406):
            return None, None, last_err
    except Exception as e:  # noqa: BLE001
        last_err = "%s: %s" % (type(e).__name__, str(e)[:40])
        if "Disconnected" not in str(e) and "reset" not in str(e).lower():
            return None, None, last_err

    for ref in referer_candidates(m3u8, api):
        try:
            return fetch(url, cap, referer=ref), ref, None
        except Exception:  # noqa: BLE001
            continue
    return None, None, last_err


def verify(entry):
    """四步验证。返回 dict。"""
    name = entry.get("name")
    api = entry.get("api")
    rec = {"name": name, "api": api, "ok": False, "stage": "", "note": "",
           "m3u8": "", "bytes": 0, "sec": 0.0}
    t0 = time.monotonic()

    def fail(stage, note):
        rec["stage"] = stage
        rec["note"] = note
        rec["sec"] = round(time.monotonic() - t0, 1)
        return rec

    # 1) list 拿 vod_id
    try:
        body = fetch(build_url(api, ac="list"))
        rec["bytes"] += len(body)
        data = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
        lst = data.get("list") or []
        if not lst:
            return fail("list", "列表为空")
        vod_id = lst[0].get("vod_id")
    except Exception as e:  # noqa: BLE001
        return fail("list", "%s: %s" % (type(e).__name__, str(e)[:50]))

    # 2) detail 拿播放地址
    try:
        body = fetch(build_url(api, ac="detail", ids=vod_id))
        rec["bytes"] += len(body)
        d = json.loads(body.decode("utf-8", "replace").lstrip("\ufeff"))
        dl = (d.get("list") or [{}])[0]
        play = str(dl.get("vod_play_url") or "")
    except Exception as e:  # noqa: BLE001
        return fail("detail", "%s: %s" % (type(e).__name__, str(e)[:50]))

    m = re.search(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", play)
    if not m:
        return fail("detail", "无 m3u8 直链（网盘/需解析）")
    m3u8 = m.group(1)
    rec["m3u8"] = m3u8

    # 3) m3u8 清单（带 Referer 重试）
    body, ref_used, err = fetch_with_referer_retry(m3u8, 128 * 1024, api, m3u8)
    if body is None:
        rec["reason"] = classify(err)
        return fail("m3u8", err or "未知错误")
    rec["bytes"] += len(body)
    if ref_used:
        rec["referer"] = ref_used
    text = body.decode("utf-8", "replace")

    # 4) 首个分片
    base = m3u8.rsplit("/", 1)[0]
    seg = None
    for line in text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            seg = s
            break
    if not seg:
        return fail("segment", "m3u8 无分片")
    seg_url = seg if seg.startswith("http") else base + "/" + seg
    body, ref2, err = fetch_with_referer_retry(seg_url, SLICE_CAP, api, m3u8)
    if body is None:
        rec["reason"] = classify(err)
        return fail("segment", err or "未知错误")
    rec["bytes"] += len(body)
    if ref2:
        rec["referer"] = ref2

    # 阶段 1：用魔数校验分片是不是真视频数据，而不是只看大小
    kind = sniff(body)
    rec["segment_kind"] = kind
    if kind not in ("ts", "mp4", "flv", "m3u8"):
        return fail("segment", "非视频内容(%s %dB)" % (kind, len(body)))
    if len(body) < 1024:
        return fail("segment", "分片过小(%dB)" % len(body))

    rec["ok"] = True
    rec["stage"] = "ok"
    rec["reason"] = "ok"
    rec["sec"] = round(time.monotonic() - t0, 1)
    return rec


def load_previous():
    if not os.path.exists(OUT):
        return {}
    try:
        with open(OUT, encoding="utf-8-sig") as f:
            data = json.load(f)
        return {r["api"]: r for r in data.get("results") or []}
    except (OSError, ValueError):
        return {}


def pick_samples(available, prev, n):
    """轮换抽样：优先抽「上次验证失败」和「从没验证过」的源。

    这样几天内能把所有源都覆盖一遍，且问题源会被优先复验。
    """
    never = [e for e in available if e["api"] not in prev]
    failed = [e for e in available
              if e["api"] in prev and not prev[e["api"]].get("ok")]
    rest = [e for e in available
            if e["api"] in prev and prev[e["api"]].get("ok")]
    picked = (failed + never + rest)[:n]
    return picked


def main():
    if not os.path.exists(STATUS):
        print("[跳过] 缺少 status.json", file=sys.stderr)
        return 1
    with open(STATUS, encoding="utf-8-sig") as f:
        status = json.load(f)
    available = [e for e in status.get("sites") or [] if e.get("ok")]
    if not available:
        print("[跳过] 无可用源")
        return 0

    prev = load_previous()
    samples = pick_samples(available, prev, SAMPLE_N)
    print("[播放验证] 抽样 %d / %d 个可用源" % (len(samples), len(available)))

    results = []
    ok_n = 0
    t0 = time.monotonic()
    for e in samples:
        r = verify(e)
        results.append(r)
        if r["ok"]:
            ok_n += 1
        print("  %-24s %-6s %5.1fs %7dB  %s" % (
            str(r["name"])[:24], "通过" if r["ok"] else "失败",
            r["sec"], r["bytes"],
            "" if r["ok"] else "%s: %s" % (r["stage"], r["note"])))

    # 合并历史：本轮没抽到的保留上次结论
    merged = dict(prev)
    for r in results:
        merged[r["api"]] = r

    total_known = len(merged)
    known_ok = sum(1 for r in merged.values() if r.get("ok"))
    payload = {
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        "sample_size": len(samples),
        "sample_ok": ok_n,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "coverage": "%d/%d 源已验过播放" % (total_known, len(available)),
        "known_ok": known_ok,
        "known_failed": total_known - known_ok,
        "results": sorted(merged.values(), key=lambda x: str(x.get("name"))),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, OUT)

    print()
    print("[播放验证] 本轮 %d/%d 通过；累计覆盖 %d 源，其中 %d 可播、%d 不可播"
          % (ok_n, len(samples), total_known, known_ok, total_known - known_ok))
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
