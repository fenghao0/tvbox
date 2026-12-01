# -*- coding: utf-8 -*-
"""对比实验：无头 Chrome（可信）vs urllib（轻量），测同一批源。

目的：算出 urllib 探测的误判率，判断它是否值得用在定时任务里。

用法：
  1) python prepare_compare.py        -> 产出 compareset.json（固定的 20 个源 + 各自 m3u8）
  2) 对每个源跑 node sandbox/cdp_playback.mjs <m3u8>
  3) python prepare_compare.py --urllib  -> 用 urllib 测同一批，输出对比
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
STATUS = os.path.join(ROOT, "config", "status.json")
SET_FILE = os.path.join(ROOT, "config", "compareset.json")
RESULT = os.path.join(ROOT, "config", "compare-result.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; tvbox-jk-cmp/1.0)", "Connection": "close"}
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


def prepare():
    with open(STATUS, encoding="utf-8-sig") as f:
        ok = [e for e in json.load(f)["sites"] if e.get("ok")][:N]
    items = []
    for e in ok:
        rec = {"name": e["name"], "api": e["api"], "m3u8": None}
        try:
            lst = json.loads(get(build(e["api"], ac="list")).decode("utf-8", "replace").lstrip("\ufeff"))
            vid = (lst.get("list") or [{}])[0].get("vod_id")
            det = json.loads(get(build(e["api"], ac="detail", ids=vid)).decode("utf-8", "replace").lstrip("\ufeff"))
            play = str((det.get("list") or [{}])[0].get("vod_play_url") or "")
            m = re.search(r"(https?://[^\s#$]+\.m3u8[^\s#$]*)", play)
            if m:
                rec["m3u8"] = m.group(1)
        except Exception as ex:  # noqa: BLE001
            rec["err"] = str(ex)[:60]
        items.append(rec)
    # 只保留拿到 m3u8 的，保证两边测同一视频
    items = [i for i in items if i["m3u8"]]
    with open(SET_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print("[准备] %d 个源有 m3u8，已写入 %s" % (len(items), SET_FILE))
    return 0


def urllib_test(url):
    """urllib 方式：只取 m3u8 + 首分片，返回 (ok, detail)。"""
    try:
        body = get(url, cap=128 * 1024)
        text = body.decode("utf-8", "replace")
        if "#EXTM3U" not in text:
            return False, "非m3u8"
        base = url.rsplit("/", 1)[0]
        seg = None
        for line in text.splitlines():
            s = line.strip()
            if s and not s.startswith("#"):
                seg = s
                break
        if not seg:
            return False, "无分片"
        seg_url = seg if seg.startswith("http") else base + "/" + seg
        data = get(seg_url, cap=64 * 1024)
        if len(data) < 1024:
            return False, "分片过小(%dB)" % len(data)
        return True, "OK %dB" % len(data)
    except urllib.error.HTTPError as e:
        return False, "HTTP %s" % e.code
    except Exception as e:  # noqa: BLE001
        return False, "%s: %s" % (type(e).__name__, str(e)[:40])


def run_urllib():
    with open(SET_FILE, encoding="utf-8-sig") as f:
        items = json.load(f)
    out = []
    for it in items:
        ok, detail = urllib_test(it["m3u8"])
        it["urllib_ok"] = ok
        it["urllib_detail"] = detail
        out.append(it)
        print("  %-24s %-6s %s" % (it["name"][:24], "通过" if ok else "失败", detail))
    with open(SET_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    okn = sum(1 for i in out if i.get("urllib_ok"))
    print()
    print("[urllib] %d/%d 通过" % (okn, len(out)))
    return 0


def compare():
    with open(SET_FILE, encoding="utf-8-sig") as f:
        items = json.load(f)
    both_ok = both_fail = chrome_only = urllib_only = 0
    missing = []
    for it in items:
        c = it.get("chrome_ok")
        u = it.get("urllib_ok")
        if c is None:
            missing.append(it["name"])
            continue
        if c and u:
            both_ok += 1
        elif (not c) and (not u):
            both_fail += 1
        elif c and not u:
            chrome_only += 1      # urllib 误判为失败
        else:
            urllib_only += 1      # urllib 误判为成功
    total = both_ok + both_fail + chrome_only + urllib_only
    print("[对比] 有效样本 %d（未跑 Chrome 的 %d 个）" % (total, len(missing)))
    print("  两边都通过     : %d" % both_ok)
    print("  两边都失败     : %d" % both_fail)
    print("  Chrome通过/urllib失败（urllib误判）: %d" % chrome_only)
    print("  urllib通过/Chrome失败: %d" % urllib_only)
    if total:
        fp = chrome_only * 100.0 / total
        print()
        print("  urllib 误判率: %.0f%%（把能播的判成不能播）" % fp)
    with open(RESULT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"total": total, "both_ok": both_ok, "both_fail": both_fail,
                   "chrome_only": chrome_only, "urllib_only": urllib_only,
                   "items": items}, f, ensure_ascii=False, indent=1)
    print("[输出] %s" % RESULT)
    return 0


if __name__ == "__main__":
    if "--urllib" in sys.argv:
        sys.exit(run_urllib())
    if "--compare" in sys.argv:
        sys.exit(compare())
    sys.exit(prepare())
