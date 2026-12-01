# -*- coding: utf-8 -*-
"""抽样验活 .py spider，评估实际可用率。

流程：从 spider-inventory.json 取 .py 项 → 下载到本地 → 用 MisaTV runner 调 homeContent
      → 判断是否返回有效数据。

只抽 8 个（不跑全部 48），先看成功率再决定是否值得纳入常规流程。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
INV = os.path.join(ROOT, "config", "spider-inventory.json")
CACHE = os.path.join(ROOT, "spider-cache")
OUT = os.path.join(ROOT, "config", "spider-sample.json")

MISA = os.environ.get("MISA_HOME", r"D:\Program Files\MisaTV")
PY = os.path.join(MISA, "runtime", "python", "python.exe")
RUNNER_DIR = os.path.join(MISA, "data", "flutter_assets", "assets", "python_runner")
RUNNER = os.path.join(RUNNER_DIR, "runner.py")
BASE_DIR = os.path.join(RUNNER_DIR, "base")

UA = {"User-Agent": "Mozilla/5.0 (compatible; tvbox-jk-spider/1.0)"}
N = int(os.environ.get("SPIDER_SAMPLE", "999"))   # 默认全量；调试时用环境变量调小


def env_for_runner():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([
        RUNNER_DIR, BASE_DIR,
        os.path.join(MISA, "runtime", "python", "Lib", "site-packages"),
    ])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def download(url, dest):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)


def call(py_path, method="homeContent", ext="", timeout=50):
    cmd = [PY, RUNNER, py_path, "Spider", method, ext]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout, env=env_for_runner(), cwd=RUNNER_DIR)
    except subprocess.TimeoutExpired:
        return False, "超时", ""
    out = (p.stdout or "").strip()
    err = (p.stderr or "").strip()
    if p.returncode != 0 or "[SpiderRunner.ERROR]" in err:
        return False, (err or out)[:160], out
    if not out:
        return False, "无输出", ""
    try:
        return True, json.loads(out), out
    except json.JSONDecodeError:
        return False, "非 JSON: " + out[:100], out


def safe_name(name, idx):
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "_", str(name or "spider"))[:40]
    return "%02d_%s.py" % (idx, s)


def main():
    if not os.path.exists(INV):
        print("[错误] 缺少 %s，先跑 scan_spiders.py" % INV, file=sys.stderr)
        return 2
    with open(INV, encoding="utf-8-sig") as f:
        items = json.load(f).get("py_spiders") or []
    print("[抽样] 共 %d 个 .py spider，取前 %d 个" % (len(items), N))

    results = []
    for i, it in enumerate(items[:N], 1):
        api = str(it.get("api") or "")
        name = it.get("name")
        rec = {"name": name, "api": api, "ok": False, "note": ""}
        if not api.lower().startswith("http"):
            rec["note"] = "非 http 地址，跳过"
            results.append(rec)
            print("  %-20s 跳过（非 http）" % str(name)[:20])
            continue
        dest = os.path.join(CACHE, safe_name(name, i))
        # 记录本地文件名，供后续 playback_via_spider.py 的合并匹配使用
        rec["path"] = os.path.basename(dest)
        try:
            size = download(api, dest)
        except Exception as e:  # noqa: BLE001
            rec["note"] = "下载失败: %s" % str(e)[:60]
            results.append(rec)
            print("  %-20s 下载失败 %s" % (str(name)[:20], str(e)[:40]))
            continue

        ok, data, raw = call(dest, "homeContent", str(it.get("spot") or ""))
        if not ok:
            rec["note"] = str(data)[:120]
            print("  %-20s 失败  %s (%dB)" % (str(name)[:20], str(data)[:50], size))
        else:
            cls = len((data or {}).get("class") or []) if isinstance(data, dict) else 0
            lst = len((data or {}).get("list") or []) if isinstance(data, dict) else 0
            rec["ok"] = (cls > 0 or lst > 0)
            rec["classes"] = cls
            rec["items"] = lst
            rec["note"] = "分类 %d / 列表 %d" % (cls, lst)
            print("  %-20s %-4s 分类%d 列表%d (%dB)" % (
                str(name)[:20], "通过" if rec["ok"] else "空数据", cls, lst, size))
        results.append(rec)

    ok_n = sum(1 for r in results if r["ok"])
    print()
    print("[结果] %d/%d 可用" % (ok_n, len(results)))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"sampled": len(results), "ok": ok_n, "results": results},
                  f, ensure_ascii=False, indent=1)
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
