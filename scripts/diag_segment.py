# -*- coding: utf-8 -*-
"""诊断：7 个「分片非视频 65536B」到底是什么内容。

65536 = 恰好是我设置的读取上限，说明服务器给了更多数据，
被截断后头部字节特征不属于 ts/mp4/flv/m3u8 —— 需要看真实内容。
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from playback_verify import sniff  # noqa: E402

CMS = os.path.join(ROOT, "config", "playback-cms.json")
OUT = os.path.join(ROOT, "config", "segment-diag.json")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}


def get(url, cap):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read(cap), r.headers.get("Content-Type", "")


def main():
    with open(CMS, encoding="utf-8-sig") as f:
        data = json.load(f)
    targets = [r for r in data["results"]
               if r["stage"] == "segment" and "65536B" in str(r["note"])]
    print("[诊断] %d 个「分片非视频 65536B」" % len(targets))

    rows = []
    for r in targets:
        m3u8 = r.get("m3u8") or ""
        rec = {"name": r.get("name"), "m3u8": m3u8, "detail": {}}
        try:
            body, ctype = get(m3u8, 256 * 1024)
        except Exception as e:  # noqa: BLE001
            rec["detail"]["m3u8_err"] = str(e)[:60]
            rows.append(rec)
            continue
        text = body.decode("utf-8", "replace")
        segs = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")]
        rec["detail"]["m3u8_kind"] = sniff(body)
        rec["detail"]["segments"] = len(segs)
        if not segs:
            rows.append(rec)
            continue
        base = m3u8.rsplit("/", 1)[0]
        seg = segs[0] if segs[0].startswith("http") else base + "/" + segs[0]
        rec["detail"]["seg_url"] = seg[:120]
        try:
            sbody, sctype = get(seg, 3 * 1024 * 1024)   # 读大一点，看完整头
        except Exception as e:  # noqa: BLE001
            rec["detail"]["seg_err"] = str(e)[:60]
            rows.append(rec)
            continue
        rec["detail"]["seg_bytes"] = len(sbody)
        rec["detail"]["seg_ctype"] = sctype[:40]
        rec["detail"]["seg_kind"] = sniff(sbody)
        rec["detail"]["head_hex"] = sbody[:32].hex()
        rec["detail"]["head_ascii"] = "".join(
            chr(b) if 32 <= b < 127 else "." for b in sbody[:64])
        rows.append(rec)
        print("  %-22s seg=%s %dB ctype=%s" % (
            str(r.get("name"))[:22], rec["detail"].get("seg_kind"),
            rec["detail"].get("seg_bytes", 0), sctype[:30]))
        print("     头字节: %s" % rec["detail"]["head_hex"][:48])
        print("     可读  : %s" % rec["detail"]["head_ascii"])

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
