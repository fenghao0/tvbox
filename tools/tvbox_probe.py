# -*- coding: utf-8 -*-
"""
tvbox_probe.py —— TVBox / MisaTV 采集源链路实测工具（单文件，纯标准库）

用法：
  python tvbox_probe.py <配置.json 或 URL> [--out 结果.csv] [--workers 5]
                         [--lines 3] [--limit N] [--recheck] [--slim 精简配置.json]
                         [--report 报告.html]

设计要点（改动前请先读懂）：
  1. 模拟播放器真实链路：列表(?ac=videolist) → 详情(?ac=detail) → m3u8/master → 首个分片。
     不做"ping 域名"式的假测速，测的是播放器要走的每一步。
  2. 强制 IPv4：部分站（Cloudflare 前置）走 IPv6 会假失败，域名和端口其实都是通的。
  3. 浏览器 UA：不带 UA 会被大量源站 403，同样造成假失效。
  4. 并发默认 5，不要调大：>8 时源站限流会成片出现"连接失败/403"，把好源判死。
     控制台里如果出现大量失败，先降并发用 --recheck 串行复验。
"""
import argparse, csv, json, os, re, socket, ssl, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

_orig_gai = socket.getaddrinfo
socket.getaddrinfo = lambda h, p, f=0, t=0, pr=0, fl=0: _orig_gai(h, p, socket.AF_INET, t, pr, fl)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

API_TIMEOUT, MEDIA_TIMEOUT, SAMPLE = 8.0, 12.0, 3 * 1024 * 1024
SKIP_KEY_CHECK = False   # --skip-key-check 时置 True：只看分片可达，不验 AES key


# ---------------------------------------------------------------- 底层请求
def get(url, timeout, limit=None, referer=None):
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Language": "zh-CN,zh;q=0.9"}
    if referer:
        h["Referer"] = referer
    req = urllib.request.Request(url, headers=h)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            if limit is None:
                data = r.read()
                d = time.perf_counter() - t0
                return r.status, data, d, d
            data = r.read(min(limit, 256))
            t1 = time.perf_counter()
            while len(data) < limit:
                c = r.read(64 * 1024)
                if not c:
                    break
                data += c
            return r.status, data, t1 - t0, time.perf_counter() - t0
    except urllib.error.HTTPError as e:
        return e.code, b"", 0.0, time.perf_counter() - t0
    except Exception:
        return 0, b"", 0.0, time.perf_counter() - t0


def decode_json(body):
    for enc in ("utf-8", "gbk", "gb18030"):
        try:
            return json.loads(body.decode(enc, "strict"))
        except Exception:
            pass
    try:
        return json.loads(re.sub(r"^\s*[^\[{]*", "", body.decode("utf-8", "ignore")))
    except Exception:
        return None


def bare(api):
    p = urllib.parse.urlsplit(api)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, "", ""))


def play_urls(s):
    if not s:
        return []
    return [u for seg in str(s).split("#") if (u := (seg.split("$", 1)[1] if "$" in seg else seg)).strip().startswith("http")]


def is_m3u8(u):
    return bool(re.search(r"\.m3u8", u, re.I)) or "/m3u8" in u.lower()


def parse_master(text, base):
    bw, uri, res = 0, "", ""
    lines = [l.strip() for l in text.splitlines()]
    for i, l in enumerate(lines):
        if l.startswith("#EXT-X-STREAM-INF"):
            m = re.search(r"BANDWIDTH=(\d+)", l)
            b = int(m.group(1)) if m else 0
            r = re.search(r"RESOLUTION=(\d+x\d+)", l)
            for n in lines[i + 1:]:
                if n and not n.startswith("#"):
                    if b >= bw:
                        bw, uri, res = b, urllib.parse.urljoin(base, n), (r.group(1) if r else "")
                    break
    return uri, bw // 1000, res


def first_seg(text, base):
    for l in text.splitlines():
        l = l.strip()
        if l and not l.startswith("#"):
            return urllib.parse.urljoin(base, l)
    return ""


# ---------------------------------------------------------------- 取流探测
def probe(url):
    r = dict(ok=False, ttfb_ms=0, kbps=0, sample_kb=0, variant="", res="", note="")

    if not is_m3u8(url):
        st, data, ttfb, el = get(url, MEDIA_TIMEOUT, SAMPLE)
        r["variant"] = "直链"
        if st == 0:
            r["note"] = "直链连接失败"
            return r
        if st not in (200, 206):
            r["note"] = "直链 HTTP %d" % st
            return r
        if len(data) < 64 * 1024:
            r.update(note="直链返回空/过小（%d 字节）" % len(data), ttfb_ms=int(ttfb * 1000),
                     sample_kb=len(data) // 1024)
            return r
        r.update(ok=True, ttfb_ms=int(ttfb * 1000), sample_kb=len(data) // 1024,
                 kbps=int(len(data) * 8 / max(el, 0.001) / 1000))
        return r

    st, body, ttfb, _ = get(url, MEDIA_TIMEOUT)
    if st == 0:
        r["note"] = "m3u8 连接失败"
        return r
    if st != 200:
        r["note"] = "m3u8 HTTP %d" % st
        return r
    text = body.decode("utf-8", "ignore")
    if "#EXTM3U" not in text:
        r["note"] = "m3u8 内容异常"
        return r

    if "#EXT-X-STREAM-INF" in text:
        vurl, bwk, res = parse_master(text, url)
        r["res"] = res
        if not vurl:
            r["note"] = "master 无变体"
            return r
        st2, body2, t2, _ = get(vurl, MEDIA_TIMEOUT)
        if st2 != 200 or b"#EXTM3U" not in body2:
            r["note"] = "变体取不到"
            return r
        url, text, ttfb = vurl, body2.decode("utf-8", "ignore"), ttfb + t2
        r["variant"] = "master/%dkbps" % bwk if bwk else "master"

    seg = first_seg(text, url)
    if not seg:
        r["note"] = "播放列表无分片"
        return r

    # AES-128 加密流：分片能拉不代表能解开，key 取不到就是假可播
    km = re.search(r'#EXT-X-KEY:METHOD=AES-128,URI="([^"]+)"', text)
    if km:
        kurl = urllib.parse.urljoin(url, km.group(1))
        st_k, data_k, _, _ = get(kurl, 8.0)
        if not SKIP_KEY_CHECK and (st_k != 200 or len(data_k) not in (16, 32)):
            r["note"] = "key 取不到（HTTP %s，%dB）" % (st_k, len(data_k))
            return r
        r["variant"] = (r["variant"] or "hls") + "+aes"

    st3, data3, t3, el3 = get(seg, MEDIA_TIMEOUT, SAMPLE)
    r["ttfb_ms"] = int((ttfb + t3) * 1000)
    r["sample_kb"] = len(data3) // 1024
    if st3 == 0:
        r["note"] = "分片连接失败"
        return r
    if st3 != 200:
        r["note"] = "分片 HTTP %d" % st3
        return r
    if not data3:
        r["note"] = "分片空响应"
        return r
    r.update(ok=True, kbps=int(len(data3) * 8 / max(el3, 0.001) / 1000))
    return r


# ---------------------------------------------------------------- 持续播放测速
def resolve_playlist(play_url):
    """把 play_url 解析到真正带分片列表的 m3u8（master 时选最高码率变体）。"""
    st, body, _, _ = get(play_url, MEDIA_TIMEOUT)
    if st != 200 or b"#EXTM3U" not in body:
        return "", b"", "m3u8 HTTP %s" % st
    text = body.decode("utf-8", "ignore")
    if "#EXT-X-STREAM-INF" in text:
        vurl, _, _ = parse_master(text, play_url)
        if not vurl:
            return "", b"", "master 无变体"
        st2, body2, _, _ = get(vurl, MEDIA_TIMEOUT)
        if st2 != 200 or b"#EXTM3U" not in body2:
            return "", b"", "变体取不到"
        return vurl, body2, ""
    return play_url, body, ""


def stream_probe(url, seconds=10, maxbytes=40 * 1024 * 1024, warmup=3.0):
    """直链持续拉流。前 warmup 秒只当预热丢掉，只用稳态窗口统计。"""
    r = dict(seg_ok=0, seg_fail=0, dur_s=0.0, avg_kbps=0, min_kbps=0, p10_kbps=0,
             stalls=0, mb=0, note="")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    t0 = time.perf_counter()
    warm_end = t0 + warmup
    total, buckets, cur_t, cur_b, steady_start = 0, [], None, 0, None
    try:
        with urllib.request.urlopen(req, timeout=MEDIA_TIMEOUT, context=CTX) as resp:
            if resp.status != 200:
                r["note"] = "HTTP %d" % resp.status
                return r
            while True:
                el = time.perf_counter() - t0
                if el > seconds + warmup or total > maxbytes:
                    break
                c = resp.read(65536)
                if not c:
                    break
                now = time.perf_counter()
                if now < warm_end:          # 预热期：只读不计
                    continue
                if steady_start is None:
                    steady_start = now
                    cur_t = now
                total += len(c)
                cur_b += len(c)
                if now - cur_t >= 1.0:
                    buckets.append(cur_b * 8 / (now - cur_t) / 1000)
                    cur_t, cur_b = now, 0
    except Exception:
        if total == 0:
            r["note"] = "连接失败"
            return r
    if steady_start is None:
        r["note"] = "预热期内即结束"
        return r
    dur = max(time.perf_counter() - steady_start, 0.001)
    if cur_b:
        buckets.append(cur_b * 8 / max(dur - (cur_t - steady_start), 0.001) / 1000)
    r["dur_s"], r["mb"], r["seg_ok"] = round(dur, 2), round(total / 1048576, 2), 1
    if total == 0:
        r["note"] = "空响应"
        return r
    r["avg_kbps"] = int(total * 8 / dur / 1000)
    if dur < 2.0 or total < 1048576:
        r["note"] = "直链提前结束（仅 %.2fMB / %.2fs），读数不作准" % (total / 1048576, dur)
    if buckets:
        bs = sorted(buckets)
        r["min_kbps"] = int(bs[0])
        r["p10_kbps"] = int(bs[max(0, int(len(bs) * 0.1) - 1)])
        mean = sum(buckets) / len(buckets)
        r["stalls"] = sum(1 for x in buckets if x < mean * 0.6)
    return r


def play_probe(play_url, seconds=10, maxbytes=40 * 1024 * 1024, warmup=3.0):
    """连续拉分片。前 warmup 秒当预热丢弃，避免把建连/首缓冲算成低速率。"""
    if not is_m3u8(play_url):
        return stream_probe(play_url, seconds, maxbytes, warmup)
    r = dict(seg_ok=0, seg_fail=0, dur_s=0.0, avg_kbps=0, min_kbps=0, p10_kbps=0,
             stalls=0, mb=0, note="")
    base, body, err = resolve_playlist(play_url)
    if not base:
        r["note"] = err
        return r
    segs = [urllib.parse.urljoin(base, l.strip()) for l in body.decode("utf-8", "ignore").splitlines()
            if l.strip() and not l.startswith("#")]
    if not segs:
        r["note"] = "无分片"
        return r

    t_start = time.perf_counter()
    warm_end = t_start + warmup
    total, rates, got, steady_start = 0, [], 0, None
    for seg in segs:
        el = time.perf_counter() - t_start
        if el > seconds + warmup or total > maxbytes:
            break
        st, data, _, t_seg = get(seg, MEDIA_TIMEOUT)
        now = time.perf_counter()
        if st != 200 or not data:
            if now >= warm_end:
                r["seg_fail"] += 1
            continue
        if now < warm_end:              # 预热分片：读但不计
            continue
        if steady_start is None:
            steady_start = now - t_seg
        r["seg_ok"] += 1
        got += len(data)
        total += len(data)
        rates.append(len(data) * 8 / max(t_seg, 0.001) / 1000)
    if steady_start is None:
        r["note"] = "预热期内即结束"
        return r
    r["dur_s"] = round(max(time.perf_counter() - steady_start, 0.001), 2)
    r["mb"] = round(got / 1048576, 2)
    if r["seg_ok"] == 0:
        r["note"] = "分片全部失败"
        return r
    rates_sorted = sorted(rates)
    r["avg_kbps"] = int(got * 8 / max(r["dur_s"], 0.001) / 1000)
    r["min_kbps"] = int(rates_sorted[0])
    r["p10_kbps"] = int(rates_sorted[max(0, int(len(rates_sorted) * 0.1) - 1)])
    mean = sum(rates) / len(rates)
    r["stalls"] = sum(1 for x in rates if x < mean * 0.6)
    return r


# ---------------------------------------------------------------- 播放质量判定
def play_verdict(p, res):
    """按分辨率决定“够不够”的门槛，别用同一把尺子量 480P 和 1080P。"""
    h = 0
    m = re.search(r"(\d+)x(\d+)", res or "")
    if m:
        h = min(int(m.group(1)), int(m.group(2)))
    thr = 2500 if h >= 1000 else 1200 if h >= 700 else 600 if h >= 400 else 800
    if p["seg_ok"] == 0:
        return "不能播", thr
    if p["min_kbps"] < thr * 0.6:
        return "卡", thr
    if p["min_kbps"] < thr or p["stalls"] > 3:
        return "偶卡", thr
    return "流畅", thr


# ---------------------------------------------------------------- 单源检测
def check(site, lines):
    rec = dict(key=site.get("key", ""), name=site.get("name", ""), api=site.get("api", ""),
               api_status=0, api_ms=0, items=0, tries=0, ok_tries=0, best_start_s="",
               med_kbps=0, best_kbps=0, kbps_declared=0, resolution="", sample_kb=0,
               variant="", tier="", note="", revive="")
    base = bare(rec["api"])

    st, body, ttfb, el = get(base + "?ac=videolist&pg=1", API_TIMEOUT)
    rec["api_status"], rec["api_ms"] = st, int(el * 1000)
    if st == 0:
        rec.update(tier="D 失效", note="列表接口连不上")
        return rec
    if st != 200:
        rec.update(tier="D 失效", note="列表 HTTP %d" % st)
        return rec
    js = decode_json(body)
    if not js:
        rec.update(tier="D 失效", note="列表非 JSON")
        return rec
    lst = js.get("list") or []
    rec["items"] = len(lst)
    if not lst:
        rec.update(tier="D 失效", note="列表为空")
        return rec

    cands = [it for it in lst if play_urls(it.get("vod_play_url"))][:lines] or lst[:lines]
    starts, kbps = [], []
    for it in cands:
        rec["tries"] += 1
        st2, body2, _, el2 = get(base + "?ac=detail&ids=%s" %
                                 urllib.parse.quote(str(it.get("vod_id", ""))), API_TIMEOUT)
        detail = decode_json(body2) if st2 == 200 else None
        url = ""
        if detail and detail.get("list"):
            u = play_urls(detail["list"][0].get("vod_play_url"))
            url = u[0] if u else ""
        if not url:
            u = play_urls(it.get("vod_play_url"))
            url = u[0] if u else ""
        if not url:
            continue
        m = probe(url)
        if not m["ok"]:
            rec["note"] = m["note"]
            continue
        rec["ok_tries"] += 1
        starts.append((rec["api_ms"] + int(el2 * 1000) + m["ttfb_ms"]) / 1000.0)
        kbps.append(m["kbps"])
        if m["kbps"] > rec["best_kbps"]:
            rec.update(best_kbps=m["kbps"], sample_kb=m["sample_kb"],
                       variant=m["variant"], resolution=m["res"])
        dm = re.search(r"(\d+)", rec["variant"])
        if dm:
            rec["kbps_declared"] = int(dm.group(1))

    if not starts:
        rec.update(tier="D 失效", note=rec["note"] or "全部线路取流失败")
        return rec

    rec["best_start_s"] = round(min(starts), 2)
    rec["med_kbps"] = int(sorted(kbps)[len(kbps) // 2])
    s, k = rec["best_start_s"], rec["best_kbps"]
    if rec["ok_tries"] == rec["tries"]:
        if s <= 3.0 and k >= 3000:
            rec["tier"] = "A 优秀"
        elif s <= 6.0 and k >= 1500:
            rec["tier"] = "B 良好"
        elif s <= 10.0 and k >= 800:
            rec["tier"] = "C 可用"
        else:
            rec["tier"] = "C- 勉强"
    else:
        rec.update(tier="E 不稳", note="%d/%d 条可播，其余失败" % (rec["ok_tries"], rec["tries"]))
    return rec


def recheck_one(rec):
    """D 档串行复验：跳过列表，直取详情与 m3u8，排除并发限流的假失效。"""
    base = bare(rec["api"])
    st, body, _, _ = get(base + "?ac=videolist&pg=1", API_TIMEOUT)
    if st != 200:
        return False
    js = decode_json(body)
    lst = (js or {}).get("list") or []
    if not lst:
        return False
    for it in lst[:3]:
        vid = urllib.parse.quote(str(it.get("vod_id", "")))
        st2, body2, _, _ = get(base + "?ac=detail&ids=" + vid, API_TIMEOUT)
        if st2 != 200:
            continue
        d = decode_json(body2)
        if not d or not d.get("list"):
            continue
        u = play_urls(d["list"][0].get("vod_play_url"))
        if not u:
            continue
        m = probe(u[0])
        if m["ok"]:
            rec["revive"] = "可播"
            rec["note"] = (rec["note"] + " | 串行复验可播").strip(" |")
            rec["best_start_s"] = round((rec["api_ms"] + m["ttfb_ms"]) / 1000.0, 2)
            rec["best_kbps"] = m["kbps"]
            rec["resolution"] = m["res"]
            return True
        time.sleep(0.3)
    return False


def first_play_url(api):
    base = bare(api)
    st, body, _, _ = get(base + "?ac=videolist&pg=1", API_TIMEOUT)
    js = decode_json(body) or {}
    for it in (js.get("list") or [])[:3]:
        u = play_urls(it.get("vod_play_url"))
        if u:
            return u[0]
        st2, body2, _, _ = get(base + "?ac=detail&ids=" + urllib.parse.quote(str(it.get("vod_id", ""))), API_TIMEOUT)
        d = decode_json(body2) if st2 == 200 else None
        if d and d.get("list"):
            u2 = play_urls(d["list"][0].get("vod_play_url"))
            if u2:
                return u2[0]
    return ""


# ---------------------------------------------------------------- 输出
TCOLOR = {"A 优秀": "#22c55e", "B 良好": "#3b82f6", "C 可用": "#eab308", "C- 勉强": "#f97316",
          "E 不稳": "#a855f7", "D 失效": "#ef4444"}


def esc(s):
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def write_html(res, path, src, verdict):
    live = [r for r in res if not r["tier"].startswith(("D", "E"))]
    revive = [r for r in res if r["revive"]]
    dead = [r for r in res if r["tier"].startswith("D") and not r["revive"]]
    st = sorted([float(r["best_start_s"]) for r in live if r["best_start_s"]] or [0])
    kb = sorted([int(r["best_kbps"]) for r in live] or [0])
    med_s = st[len(st) // 2] if st else 0
    med_k = kb[len(kb) // 2] if kb else 0
    tiers = {}
    for r in res:
        tiers.setdefault(r["tier"], []).append(r)
    bar = "".join(
        '<div class="brow"><span class="bl">%s</span><div class="bt"><div class="bf" style="width:%d%%;background:%s"></div></div>'
        '<span class="bv">%d</span></div>' % (k, len(v), TCOLOR.get(k, "#666"), len(v))
        for k, v in sorted(tiers.items()))
    top = "".join(
        '<tr><td class="rk">%d</td><td class="nm">%s</td><td class="num hl">%.2fs</td><td class="num">%s</td>'
        '<td class="num dim">%s</td><td class="dim">%s</td><td><span class="tag" style="background:%s22;color:%s">%s</span></td></tr>'
        % (i + 1, esc(r["name"]), float(r["best_start_s"]), format(int(r["best_kbps"]), ","),
           format(int(r["kbps_declared"]), ",") if r["kbps_declared"] else "—",
           esc(r["resolution"] or "—"), TCOLOR[r["tier"]], TCOLOR[r["tier"]], r["tier"][0])
        for i, r in enumerate(sorted(live, key=lambda x: float(x["best_start_s"]))[:20]))
    dead_rows = "".join('<tr><td class="nm">%s</td><td class="dim api">%s</td><td class="dim">%s</td></tr>'
                        % (esc(r["name"]), esc(r["api"]), esc(r["note"])) for r in dead)
    html = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>TVBox 源实测报告</title><style>
*{{box-sizing:border-box;margin:0;padding:0}}body{{background:#0b0f17;color:#e6edf7;font:14px/1.7 "Microsoft YaHei",sans-serif;padding:40px 28px 64px}}
.wrap{{max-width:1080px;margin:0 auto}}h1{{font-size:26px}}h2{{font-size:17px;margin-bottom:14px}}
.sub,.note{{color:#8b98ad;font-size:12.5px}}.sub{{margin-top:8px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:26px 0}}
.card{{background:#141b26;border:1px solid #222d3d;border-radius:12px;padding:18px 20px}}
.k{{color:#8b98ad;font-size:12px}}.v{{font-size:26px;font-weight:600;margin-top:6px}}.v small{{font-size:13px;color:#8b98ad}}
.sec{{margin-top:34px}}.brow{{display:flex;align-items:center;gap:12px;margin:9px 0}}.bl{{width:150px;color:#c3cfe0}}
.bt{{flex:1;height:14px;background:#1a2331;border-radius:7px;overflow:hidden}}.bf{{height:100%}}
.bv{{width:34px;text-align:right;color:#e6edf7}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th{{text-align:left;color:#8b98ad;font-weight:500;padding:9px 10px;border-bottom:1px solid #222d3d;font-size:12px}}
td{{padding:9px 10px;border-bottom:1px solid #182130}}.num{{font-variant-numeric:tabular-nums;text-align:right}}
.hl{{color:#22c55e}}.dim{{color:#8b98ad}}.rk{{color:#5f6b7f;width:34px}}.nm{{color:#fff}}
.api{{font-size:11.5px;max-width:330px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.tag{{display:inline-block;width:20px;text-align:center;border-radius:5px;font-size:11.5px;font-weight:600}}
.box{{background:#111823;border:1px solid #1d2836;border-radius:10px;padding:16px 18px}}li{{margin:7px 0;color:#c3cfe0;font-size:13px}}ul{{padding-left:18px}}
</style></head><body><div class="wrap">
<h1>TVBox 采集源实测</h1><div class="sub">配置：{esc(src)} · 每源 {max([int(r["tries"] or 0) for r in res] + [0])} 条线路 · 链路 = 列表 → 详情 → m3u8 → 首片 · {time.strftime("%Y-%m-%d %H:%M")}</div>
<div class="grid">
<div class="card"><div class="k">列表接口可用</div><div class="v">{sum(1 for r in res if r["api_status"] == 200 and r["items"])}<small> / {len(res)}</small></div></div>
<div class="card"><div class="k">稳定可播</div><div class="v" style="color:#22c55e">{len(live)}<small> 个</small></div></div>
<div class="card"><div class="k">起播中位</div><div class="v">{med_s:.1f}<small> s</small></div></div>
<div class="card"><div class="k">首片带宽中位</div><div class="v">{med_k/1000:.1f}<small> Mbps</small></div></div>
</div>
<div class="sec"><h2>分档分布</h2><div class="note">A/B/C 要求全部线路跑通；E 为能播但不稳；D 为取不到流（复验可播的 {len(revive)} 个已单列）。</div>{bar}</div>
<div class="sec"><h2>起播速度 Top 20</h2><div class="note">“声明”取 m3u8 自报 BANDWIDTH，仅作参照。</div>
<table><thead><tr><th></th><th>源名</th><th class="num">起播</th><th class="num">实测 kbps</th><th class="num">声明</th><th>分辨率</th><th>档</th></tr></thead><tbody>{top}</tbody></table></div>
<div class="sec"><h2>结论</h2><div class="box"><ul>{verdict}</ul></div></div>
<div class="sec"><h2>确认取不到流的 {len(dead)} 个源</h2>
<table><thead><tr><th>源名</th><th>接口</th><th>失败环节</th></tr></thead><tbody>{dead_rows}</tbody></table></div>
</div></body></html>"""
    open(path, "w", encoding="utf-8").write(html)


def main():
    ap = argparse.ArgumentParser(description="TVBox/MisaTV 采集源链路实测")
    ap.add_argument("config", help="配置 json 的本地路径或 URL")
    ap.add_argument("--out", default="probe_result.csv")
    ap.add_argument("--workers", type=int, default=5, help="并发，默认 5，不要超过 8")
    ap.add_argument("--lines", type=int, default=3, help="每源抽样线路数")
    ap.add_argument("--limit", type=int, default=0, help="只测前 N 个源，用于试跑")
    ap.add_argument("--recheck", action="store_true", help="对 D 档串行复验")
    ap.add_argument("--slim", help="输出精简配置（只保留可播源，按档位排序）")
    ap.add_argument("--report", help="输出 HTML 报告")
    ap.add_argument("--play", type=int, default=0, help="持续播放测速，稳态采样 N 秒（0=不跑）")
    ap.add_argument("--play-n", type=int, default=0, help="持续播放只测前 N 个源（0=全部）")
    ap.add_argument("--play-tier", default="A,B", help="持续播放只测这些档位，默认 A,B（'ALL' 为全部可播源）")
    ap.add_argument("--play-warmup", type=float, default=3.0, help="预热秒数，前 N 秒丢弃不计，默认 3")
    ap.add_argument("--play-gap", type=float, default=3.0, help="每个源之间的间隔秒数，默认 3，防止自我抢带宽")
    ap.add_argument("--skip-key-check", action="store_true", help="不校验 AES-128 的 key（默认校验）")
    a = ap.parse_args()
    global SKIP_KEY_CHECK
    SKIP_KEY_CHECK = bool(a.skip_key_check)

    if re.match(r"^https?://", a.config):
        st, body, _, _ = get(a.config, 15.0)
        if st != 200 or not body:
            sys.exit("配置下载失败：HTTP %s" % st)
        data = decode_json(body)
    else:
        data = json.load(open(a.config, encoding="utf-8-sig"))
    if not data:
        sys.exit("配置不是合法 JSON")

    sites = [s for s in data.get("sites", []) if str(s.get("api", "")).startswith("http")]
    if a.limit:
        sites = sites[:a.limit]
    print("待测 %d 个源，每源 %d 条线路，并发 %d" % (len(sites), a.lines, a.workers), flush=True)

    res, n = [], 0
    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        fs = {ex.submit(check, s, a.lines): s for s in sites}
        for f in as_completed(fs):
            res.append(f.result())
            n += 1
            if n % 20 == 0:
                print("  %d/%d" % (n, len(sites)), flush=True)
    order = {s.get("key"): i for i, s in enumerate(sites)}
    res.sort(key=lambda x: order.get(x["key"], 999))

    if a.recheck:
        bad = [r for r in res if r["tier"].startswith("D")]
        print("串行复验 %d 个 D 档源…" % len(bad), flush=True)
        for r in bad:
            recheck_one(r)
            time.sleep(0.6)

    fields = ["key", "name", "api", "api_status", "api_ms", "items", "tries", "ok_tries",
              "best_start_s", "med_kbps", "best_kbps", "kbps_declared", "resolution",
              "sample_kb", "variant", "tier", "note", "revive"]
    with open(a.out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(res)

    live = [r for r in res if not r["tier"].startswith(("D", "E"))]
    edge = [r for r in res if r["revive"]]
    dead = [r for r in res if r["tier"].startswith("D") and not r["revive"]]
    tiers = {}
    for r in res:
        tiers[r["tier"]] = tiers.get(r["tier"], 0) + 1
    print("完成 → %s" % a.out)
    for k in sorted(tiers):
        print("  %-8s %3d" % (k, tiers[k]))
    print("  稳定 %d + 复验可播 %d = 可用 %d / 共 %d，确认失效 %d"
          % (len(live), len(edge), len(live) + len(edge), len(res), len(dead)))

    if a.play:
        want = [t.strip().upper() for t in a.play_tier.split(",") if t.strip()]
        allok = "ALL" in want
        cands = [r for r in res if not r["tier"].startswith(("D", "E"))
                 and (allok or r["tier"].strip().upper()[:1] in {w[:1] for w in want})]
        if a.play_n:
            cands = cands[:a.play_n]
        print("持续播放测速：%d 个源 × 稳态 %ds（预热丢弃 %.0fs，源间停 %.0fs），档位 %s…"
              % (len(cands), a.play, a.play_warmup, a.play_gap, a.play_tier), flush=True)
        prow = []
        for i, r in enumerate(cands):
            u = first_play_url(r["api"])
            if not u:
                print("  跳过 %s（取不到播放地址）" % r["name"])
                continue
            p = play_probe(u, a.play, warmup=a.play_warmup)
            vd, thr = play_verdict(p, r["resolution"])
            prow.append(dict(key=r["key"], name=r["name"], tier=r["tier"], resolution=r["resolution"],
                             seg_ok=p["seg_ok"], seg_fail=p["seg_fail"], dur_s=p["dur_s"],
                             mb=p["mb"], avg_kbps=p["avg_kbps"], min_kbps=p["min_kbps"],
                             p10_kbps=p["p10_kbps"], stalls=p["stalls"], thr_kbps=thr,
                             verdict=vd, note=p["note"]))
            print("  %-20s %2d片 %5.1fs 均%5d 最低%5d p10 %5d 卡顿%d 门槛%d → %s %s"
                  % (r["name"][:18], p["seg_ok"], p["dur_s"], p["avg_kbps"],
                     p["min_kbps"], p["p10_kbps"], p["stalls"], thr, vd, p["note"]), flush=True)
            if i < len(cands) - 1:
                time.sleep(a.play_gap)
        pout = os.path.splitext(a.out)[0] + "_play.csv"
        with open(pout, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["key", "name", "tier", "resolution", "seg_ok", "seg_fail",
                                              "dur_s", "mb", "avg_kbps", "min_kbps", "p10_kbps",
                                              "stalls", "thr_kbps", "verdict", "note"])
            w.writeheader()
            w.writerows(prow)
        print("  持续播放数据 → %s" % pout)

    if a.slim:
        rank = {"A": 0, "B": 1, "C 可用": 2, "C-": 3}
        keep = live + edge

        def kf(r):
            t = r["tier"]
            tr = 0 if t.startswith("A") else 1 if t.startswith("B") else 2 if t == "C 可用" else 3 if t.startswith("C-") else 4
            return (tr, float(r["best_start_s"]) if r["best_start_s"] else 999)
        keys = {r["key"] for r in keep}
        order2 = {r["key"]: i for i, r in enumerate(sorted(keep, key=kf))}
        slim = json.loads(json.dumps(data))
        slim["sites"] = sorted([s for s in data["sites"] if s.get("key") in keys],
                               key=lambda s: order2.get(s.get("key"), 999))
        json.dump(slim, open(a.slim, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("  精简配置 %d 个源 → %s" % (len(slim["sites"]), a.slim))

    if a.report:
        v = "<li>共 %d 个源，稳定可播 %d 个，复验可播 %d 个，确认失效 %d 个。</li>" % (len(res), len(live), len(edge), len(dead))
        if live:
            fast = sorted(live, key=lambda x: float(x["best_start_s"]))[:3]
            v += "<li>首选：%s。</li>" % "、".join("%s（%.2fs）" % (esc(r["name"]), float(r["best_start_s"])) for r in fast)
        v += "<li>并发过高会造成成片“连接失败”的假失效，已用串行复验校正；实际播放前请以播放器表现为准。</li>"
        write_html(res, a.report, a.config, v)
        print("  报告 → %s" % a.report)


if __name__ == "__main__":
    main()
