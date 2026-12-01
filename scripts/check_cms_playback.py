# -*- coding: utf-8 -*-
"""对全部可用 CMS 源做播放地址校验，导出「可人工实测」的地址清单。

两段产出：
  1. config/playback-cms.json   机器可读：每源的阶段、内容类型、m3u8、判定
  2. playback-manual-test.md    人读：按状态分组的 m3u8 地址，供在 MisaTV 里点开验证

判定口径（阶段 1）：内容魔数必须是 m3u8/ts/mp4/flv 之一，
                    不能只看 HTTP 200 —— 跳转页、错误页也有 200。

限速：同 CDN 串行 + 间隔，避免触发源站风控。
"""
from __future__ import annotations

import json
import os
import re
import socket
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OUT_JSON = os.path.join(ROOT, "config", "playback-cms.json")
OUT_MD = os.path.join(ROOT, "playback-manual-test.md")

sys.path.insert(0, HERE)
from playback_verify import sniff, extract_m3u8  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}
TIMEOUT = 15
HOST_DELAY = 1.0          # 同 CDN 请求间隔，降速避风控
CAP = 128 * 1024

# ── 强制 IPv4 ──────────────────────────────────────────────────────────
# 实测（豆包报告 + 本机观察）：部分 Cloudflare 前置的站点，IPv6 路径不通，
# 报 RemoteDisconnected / SSL EOF，但域名与端口本身是好的。
# 把 getaddrinfo 限制为 AF_INET，可消除这一类假失败。
FORCE_IPV4 = os.environ.get("FORCE_IPV4", "1") not in ("0", "false", "False")
if FORCE_IPV4:
    _orig_getaddrinfo = socket.getaddrinfo

    def _ipv4_only(host, port, family=0, type=0, proto=0, flags=0):
        return _orig_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)

    socket.getaddrinfo = _ipv4_only


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                    urllib.parse.urlencode(q), ""))


def get(url, cap=CAP, with_ctype=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        data = r.read(cap)
        if with_ctype:
            return data, (r.headers.get("Content-Type") or "").lower()
        return data


def host_of(url):
    try:
        return urllib.parse.urlsplit(url).netloc.lower()
    except ValueError:
        return ""


def extract_all_m3u8(play_text, limit=3):
    """从 vod_play_url 里提取全部线路的 m3u8 地址（最多 limit 条）。

    格式形如：
      第1集$http://a/1.m3u8#http://b/1.m3u8#http://c/1.m3u8
    也可能没有 $ 前缀，或多集用 # 分隔，这里按出现顺序去重取前 N 条。
    """
    if not play_text:
        return []
    urls = re.findall(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", str(play_text))
    seen, out = set(), []
    for u in urls:
        if u in seen:
            continue
        seen.add(u)
        out.append(u)
        if len(out) >= limit:
            break
    return out


def check_one(entry):
    """对单个 CMS 源做四步校验，返回记录。"""
    api = entry["api"]
    rec = {"name": entry.get("name"), "api": api, "stage": "", "kind": "",
           "m3u8": "", "ok": False, "note": "", "segments": 0}
    # 1) 列表
    try:
        data = json.loads(get(build(api, ac="list")).decode("utf-8", "replace").lstrip("\ufeff"))
        lst = data.get("list") or []
        if not lst:
            rec["stage"] = "list"; rec["note"] = "列表为空"
            return rec
        vid = lst[0].get("vod_id")
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "list"; rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        return rec

    # 2) 详情
    try:
        d = json.loads(get(build(api, ac="detail", ids=vid)).decode("utf-8", "replace").lstrip("\ufeff"))
        dl = (d.get("list") or [{}])[0]
        play = str(dl.get("vod_play_url") or "")
    except Exception as e:  # noqa: BLE001
        rec["stage"] = "detail"; rec["note"] = "%s: %s" % (type(e).__name__, str(e)[:40])
        return rec

    # 提取全部线路：vod_play_url 形如 "第1集$url1#url2#url3"
    # 豆包的实测表明「一条线路坏、另两条可能好」，只测第一条会大量假阴性。
    candidates = extract_all_m3u8(play)
    if not candidates:
        rec["stage"] = "detail"; rec["note"] = "无 m3u8 直链"
        return rec
    rec["lines_total"] = len(candidates)

    tried = 0
    last_note = ""
    for m3u8 in candidates:
        tried += 1
        rec["m3u8"] = m3u8
        # 3) m3u8 内容校验
        try:
            body = get(m3u8, cap=64 * 1024)
        except Exception as e:  # noqa: BLE001
            last_note = "%s: %s" % (type(e).__name__, str(e)[:40])
            rec["stage"] = "m3u8"
            continue
        kind = sniff(body)
        if kind == "html":
            real = extract_m3u8(body.decode("utf-8", "replace"))
            if real:
                rec["resolved_from"] = m3u8
                m3u8 = real
                rec["m3u8"] = real
                try:
                    body = get(m3u8, cap=64 * 1024)
                    kind = sniff(body)
                except Exception:  # noqa: BLE001
                    last_note = "解析后仍不可达"
                    rec["stage"] = "m3u8"
                    continue
        rec["kind"] = kind
        if kind != "m3u8":
            last_note = "非 m3u8（%s %dB）" % (kind, len(body))
            rec["stage"] = "m3u8"
            continue

        # 4) 首个分片
        text = body.decode("utf-8", "replace")
        segs = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
        rec["segments"] = len(segs)
        if not segs:
            last_note = "m3u8 无分片"
            rec["stage"] = "segment"
            continue
        base = m3u8.rsplit("/", 1)[0]
        seg_url = segs[0] if segs[0].startswith("http") else base + "/" + segs[0]
        try:
            # 读 2MB：加密 TS 分片体积常在 1~3MB，64KB 窗口看不到头部特征
            sbody, sctype = get(seg_url, cap=2 * 1024 * 1024, with_ctype=True)
        except Exception as e:  # noqa: BLE001
            last_note = "%s: %s" % (type(e).__name__, str(e)[:40])
            rec["stage"] = "segment"
            continue
        rec["segment_ctype"] = sctype[:30]
        skind = sniff(sbody)
        rec["segment_kind"] = skind
        if skind == "other" and sctype.startswith("video/") and len(sbody) >= 256 * 1024:
            skind = "ts-encrypted"
            rec["segment_kind"] = skind
        if skind not in ("ts", "mp4", "flv", "m3u8", "ts-encrypted"):
            last_note = "分片非视频（%s %dB, %s）" % (skind, len(sbody), sctype[:20])
            rec["stage"] = "segment"
            continue

        # 这条线路全通
        rec["ok"] = True
        rec["stage"] = "ok"
        rec["line_used"] = tried
        rec["lines_ok"] = True
        rec["note"] = "线路 %d/%d 通；m3u8+分片均有效" % (tried, len(candidates))
        return rec

    # 所有线路都没通过
    rec["note"] = "全部 %d 条线路失败，最后：%s" % (tried, last_note)
    return rec


def main():
    if not os.path.exists(STATUS):
        print("[错误] 缺少 status.json", file=sys.stderr)
        return 2
    with open(STATUS, encoding="utf-8-sig") as f:
        status = json.load(f)
    available = [e for e in status.get("sites") or [] if e.get("ok")]
    print("[CMS 播放校验] 可用源 %d 个" % len(available))

    # 按 CDN 分组，同 CDN 串行并加间隔
    by_host = defaultdict(list)
    for e in available:
        by_host[host_of(e["api"])].append(e)

    results = []
    t0 = time.monotonic()
    done = 0
    for host, group in by_host.items():
        for i, e in enumerate(group):
            if i:
                time.sleep(HOST_DELAY)
            rec = check_one(e)
            results.append(rec)
            done += 1
            if done % 10 == 0 or rec["ok"]:
                print("  %3d/%d  %-22s %-6s %s" % (
                    done, len(available), str(rec["name"])[:22],
                    "通过" if rec["ok"] else "失败", rec["note"][:44]))

    okn = sum(1 for r in results if r["ok"])
    elapsed = time.monotonic() - t0
    payload = {
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(results),
        "ok": okn,
        "elapsed_sec": round(elapsed, 1),
        "note": "阶段1：m3u8 与首分片均通过魔数校验；仍未验证解码播放",
        "results": sorted(results, key=lambda x: (not x["ok"], str(x["name"]))),
    }
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)

    # 生成人工实测清单
    lines = [
        "# CMS 源播放实测清单",
        "",
        "校验时间：%s　可用源 %d 个，其中内容有效 **%d** 个" % (
            payload["checked_at"], len(results), okn),
        "",
        "> 说明：这里的「通过」只代表 m3u8 与首个分片的内容格式正确，",
        "> **不代表能解码播放**。请在 MisaTV 里逐个点开，把结果反馈给我。",
        "",
        "## 优先实测（内容有效）",
        "",
        "| # | 源 | m3u8 地址 | 分片数 |",
        "|---|---|---|---|",
    ]
    idx = 0
    for r in payload["results"]:
        if not r["ok"]:
            continue
        idx += 1
        lines.append("| %d | %s | `%s` | %d |" % (
            idx, str(r["name"]).replace("|", "\\|"), r["m3u8"], r.get("segments", 0)))
    lines.extend(["", "## 失败明细（供参考）", "", "| 源 | 阶段 | 原因 |", "|---|---|---|"])
    for r in payload["results"]:
        if r["ok"]:
            continue
        lines.append("| %s | %s | %s |" % (
            str(r["name"]).replace("|", "\\|"), r["stage"], str(r["note"]).replace("|", "\\|")))

    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    print()
    print("[结果] %d/%d 内容有效，用时 %.0fs" % (okn, len(results), elapsed))
    print("[输出] %s" % OUT_JSON)
    print("[输出] %s" % OUT_MD)
    return 0


if __name__ == "__main__":
    sys.exit(main())
