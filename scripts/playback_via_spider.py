# -*- coding: utf-8 -*-
"""用 MisaTV 的 spider 获取真实播放地址，再做可达性验证。

与之前「直接拿 m3u8 测」的区别：
  之前：从 CMS 的 detail 接口拿 vod_play_url，正则提 m3u8
  现在：走 spider 的 detailContent -> playerContent，让解析器自己给出最终播放地址
        （包含签名、headers、parse 标志等真实播放所需信息）

这样能测到之前测不到的部分：spider 类源的播放链路。

限制（必须如实说明）：
  playerContent 只返回「播放地址 + 请求头 + 是否需二次解析」，
  不能真正解码播放。所以这里只能验证「地址可达」，不能验证「真能播」。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
CACHE = os.path.join(ROOT, "spider-cache")
OUT = os.path.join(ROOT, "config", "playback-via-spider.json")

MISA = os.environ.get("MISA_HOME", r"D:\Program Files\MisaTV")
PY = os.path.join(MISA, "runtime", "python", "python.exe")
RUNNER_DIR = os.path.join(MISA, "data", "flutter_assets", "assets", "python_runner")
RUNNER = os.path.join(RUNNER_DIR, "runner.py")
BASE_DIR = os.path.join(RUNNER_DIR, "base")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Connection": "close"}


def env_for_runner():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([
        RUNNER_DIR, BASE_DIR,
        os.path.join(MISA, "runtime", "python", "Lib", "site-packages")])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def call(py_path, method, ext="", args=None, timeout=60):
    cmd = [PY, RUNNER, py_path, "Spider", method, ext] + (args or [])
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout, env=env_for_runner(), cwd=RUNNER_DIR)
    except subprocess.TimeoutExpired:
        return False, "超时 %ds" % timeout
    out = (p.stdout or "").strip()
    err = (p.stderr or "").strip()
    if p.returncode != 0 or "[SpiderRunner.ERROR]" in err:
        return False, (err or out)[:150]
    if not out:
        return False, "无输出"
    try:
        return True, json.loads(out)
    except json.JSONDecodeError:
        return False, "非 JSON: " + out[:100]


def probe_url(url, headers=None, cap=256 * 1024, timeout=15, parse_flag=0):
    """用 playback_verify 做真实内容校验（阶段 1+2）。

    与旧版的区别：旧版只看 HTTP 200，导致 97 字节的跳转页被判为可播放。
    现在校验文件头魔数（#EXTM3U / ftyp / 0x47 / FLV），并处理 parse=1 的二次解析。
    """
    try:
        import playback_verify as PV
    except ImportError:
        # 兜底：退化为旧逻辑
        h = dict(UA)
        if headers and isinstance(headers, dict):
            for k, v in headers.items():
                if isinstance(k, str) and isinstance(v, str):
                    h[k] = v
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(cap)
                code = getattr(r, "status", 200)
                return (code == 200 and len(data) > 0), "HTTP %s %dB" % (code, len(data)), len(data)
        except Exception as e:  # noqa: BLE001
            return False, "%s: %s" % (type(e).__name__, str(e)[:50]), 0

    res = PV.probe(url, headers=headers, parse_flag=parse_flag, cap=cap, timeout=timeout)
    detail = res.get("detail", "")
    if res.get("resolved"):
        detail = "解析:" + detail
    if res.get("needs_resolve"):
        detail = "需解析:" + detail
    return bool(res.get("ok")), detail, res.get("bytes", 0)


def test_spider(py_path, ext=""):
    """完整链路：homeContent -> detailContent -> playerContent -> 探测地址。"""
    rec = {"path": os.path.basename(py_path), "stages": {}, "ok": False, "note": ""}

    # 1) 拿一个内容
    ok, home = call(py_path, "homeContent", ext)
    if not ok:
        rec["stages"]["home"] = str(home)[:100]
        rec["note"] = "homeContent 失败"
        return rec
    lst = (home or {}).get("list") or [] if isinstance(home, dict) else []
    rec["stages"]["home"] = "列表 %d 条" % len(lst)
    if not lst:
        # 退一步用分类
        cls = (home or {}).get("class") or []
        if not cls:
            rec["note"] = "首页无内容也无分类"
            return rec
        tid = cls[0].get("type_id")
        ok, cat = call(py_path, "categoryContent", ext, [str(tid), "1", "0", "{}"])
        if not ok:
            rec["stages"]["category"] = str(cat)[:100]
            rec["note"] = "categoryContent 失败"
            return rec
        lst = (cat or {}).get("list") or []
        rec["stages"]["category"] = "列表 %d 条" % len(lst)
        if not lst:
            rec["note"] = "分类也无内容"
            return rec

    vid = lst[0].get("vod_id")
    rec["sample"] = lst[0].get("vod_name")

    # 2) 详情拿播放串
    ok, det = call(py_path, "detailContent", ext, [json.dumps([str(vid)])])
    if not ok:
        rec["stages"]["detail"] = str(det)[:100]
        rec["note"] = "detailContent 失败"
        return rec
    dl = ((det or {}).get("list") or [{}])[0] if isinstance(det, dict) else {}
    play_from = str(dl.get("vod_play_from") or "")
    play_url = str(dl.get("vod_play_url") or "")
    rec["stages"]["detail"] = "from=%s url长度=%d" % (play_from[:20], len(play_url))
    if not play_url:
        rec["note"] = "无播放串"
        return rec

    # 3) playerContent 拿最终地址
    flag = play_from.split("$$$")[0] if play_from else ""
    first = play_url.split("#")[0]
    pid = first.split("$", 1)[1] if "$" in first else first
    ok, pl = call(py_path, "playerContent", ext, [flag, pid, "[]"])
    if not ok:
        rec["stages"]["player"] = str(pl)[:100]
        rec["note"] = "playerContent 失败"
        return rec
    purl = str((pl or {}).get("url") or "")
    parse = (pl or {}).get("parse")
    hdr = (pl or {}).get("header") or {}
    rec["stages"]["player"] = "parse=%s url=%s" % (parse, purl[:60])
    rec["parse"] = parse
    if not purl:
        rec["note"] = "playerContent 返回空 url"
        return rec

    # 4) 探测地址（带 parse 标志，处理二次解析）
    pf = 0
    try:
        pf = int(parse) if parse is not None else 0
    except (TypeError, ValueError):
        pf = 0
    can, detail, nbytes = probe_url(purl, hdr, parse_flag=pf)
    rec["stages"]["probe"] = detail
    rec["ok"] = can
    rec["kind"] = "resolved" if "解析:" in detail else ""
    rec["needs_resolve"] = "需解析:" in detail
    rec["note"] = "内容有效" if can else detail
    return rec


def main():
    if not os.path.exists(PY):
        print("[错误] 找不到 MisaTV python", file=sys.stderr)
        return 2
    cache = CACHE if os.path.isdir(CACHE) else None
    if not cache:
        print("[错误] 缺少 spider-cache/，先跑 sample_py_spiders.py", file=sys.stderr)
        return 2

    files = sorted(f for f in os.listdir(cache) if f.endswith(".py"))
    print("[MisaTV 全量播放测试] 缓存中 %d 个 .py spider" % len(files))

    results = []
    t0 = time.monotonic()
    for i, f in enumerate(files, 1):
        p = os.path.join(cache, f)
        rec = test_spider(p)
        results.append(rec)
        print("  %2d/%-2d %-28s %-6s %s" % (
            i, len(files), f[:28],
            "可达" if rec["ok"] else "失败", rec["note"][:50]))

    okn = sum(1 for r in results if r["ok"])
    print()
    print("[结果] %d/%d 播放地址可达，用时 %.0fs" % (okn, len(results), time.monotonic() - t0))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"tested_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "total": len(results), "reachable": okn,
                   "note": "playerContent 只验证地址可达，不代表能解码播放",
                   "results": results}, f, ensure_ascii=False, indent=1)
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
