# -*- coding: utf-8 -*-
"""探针：只取 20 个可用源的 m3u8 域名，评估「全量播放验证」的 CDN 集中度。

不下分片、不做播放，成本极低（每源 2 请求），用于回答：
  - 视频 CDN 域名会不会高度集中（集中就会被限）
  - 有多少源根本拿不到 m3u8（网盘/需解析）
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "cdn-concentration.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; tvbox-jk-probe/1.0)", "Connection": "close"}
TIMEOUT = 15
N = 20


def build(api, **kw):
    p = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if k.lower() != "ac"]
    q.extend(kw.items())
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), ""))


def get(url, cap=512 * 1024):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read(cap)


def main():
    with open(STATUS, encoding="utf-8-sig") as f:
        ok = [e for e in json.load(f)["sites"] if e.get("ok")][:N]

    hosts = Counter()
    rows = []
    no_m3u8 = 0
    for e in ok:
        api = e["api"]
        row = {"name": e["name"], "api": api, "m3u8_host": None, "note": ""}
        try:
            lst = json.loads(get(build(api, ac="list")).decode("utf-8", "replace").lstrip("\ufeff"))
            vid = (lst.get("list") or [{}])[0].get("vod_id")
            det = json.loads(get(build(api, ac="detail", ids=vid)).decode("utf-8", "replace").lstrip("\ufeff"))
            play = str((det.get("list") or [{}])[0].get("vod_play_url") or "")
            m = re.search(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", play)
            if not m:
                no_m3u8 += 1
                row["note"] = "无m3u8"
                # 看看是什么形式的播放地址
                if play:
                    proto = play.split("$")[0][:40]
                    row["note"] += " | " + ("网盘" if "http" not in proto else proto)
            else:
                host = urllib.parse.urlsplit(m.group(1)).netloc
                row["m3u8_host"] = host
                hosts[host] += 1
        except Exception as ex:  # noqa: BLE001
            row["note"] = "%s: %s" % (type(ex).__name__, str(ex)[:40])
        rows.append(row)

    print("[CDN 集中度探针] 抽样 %d 个可用源" % len(ok))
    print()
    print("  拿到 m3u8 的源: %d" % sum(1 for r in rows if r["m3u8_host"]))
    print("  无 m3u8 的源  : %d（网盘或需特殊解析）" % no_m3u8)
    print()
    print("  视频 CDN 域名分布（关键指标）:")
    for h, c in hosts.most_common(15):
        print("    %-42s %d 个源" % (h[:42], c))
    if hosts:
        print()
        print("  不同 CDN 域名数: %d" % len(hosts))
        top = hosts.most_common(1)[0]
        print("  最集中的域名承载: %d 个源（%d%%）" % (
            top[1], round(top[1] * 100 / max(1, sum(hosts.values())))))

    payload = {"sampled": len(ok), "with_m3u8": sum(1 for r in rows if r["m3u8_host"]),
               "no_m3u8": no_m3u8, "cdn_hosts": dict(hosts), "rows": rows}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
