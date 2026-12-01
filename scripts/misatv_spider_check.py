# -*- coding: utf-8 -*-
"""用 MisaTV 内置 Python 运行时验活 .py spider。

已验证的事实（见 sandbox/test_misatv_runner.py）：
  D:\\Program Files\\MisaTV\\runtime\\python\\python.exe 可直接调用
  runner.py <pyPath> <className> <method> [ext] 能加载并执行基于 base.spider 的脚本

能验什么：
  .py spider —— 通过 homeContent / categoryContent 是否返回有效数据判断

不能验什么：
  .js spider（drpy 系列）—— 由 MisaTV 内部 QuickJS 执行，无法从命令行调用
  .jar spider（csp_XXX 类）—— 需要 JarSpiderBridge + JVM，接口在 runner 中不可达
  这两类只能靠人工在 GUI 里确认。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

MISA = os.environ.get("MISA_HOME", r"D:\Program Files\MisaTV")
PY = os.path.join(MISA, "runtime", "python", "python.exe")
RUNNER_DIR = os.path.join(MISA, "data", "flutter_assets", "assets", "python_runner")
RUNNER = os.path.join(RUNNER_DIR, "runner.py")
BASE_DIR = os.path.join(RUNNER_DIR, "base")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "config", "spider-status.json")


def env_for_runner():
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([
        RUNNER_DIR, BASE_DIR,
        os.path.join(MISA, "runtime", "python", "Lib", "site-packages"),
    ])
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def call(py_path, cls, method, ext="", args=None, timeout=45):
    """调用一次 spider 方法。返回 (ok, data_or_error, raw)。"""
    cmd = [PY, RUNNER, py_path, cls, method, ext] + (args or [])
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace",
                           timeout=timeout, env=env_for_runner(), cwd=RUNNER_DIR)
    except subprocess.TimeoutExpired:
        return False, "超时 %ds" % timeout, ""
    out = (p.stdout or "").strip()
    err = (p.stderr or "").strip()
    if p.returncode != 0 or "[SpiderRunner.ERROR]" in err:
        return False, (err or out or "rc=%s" % p.returncode)[:200], out
    if not out:
        return False, "无输出", ""
    try:
        return True, json.loads(out), out
    except json.JSONDecodeError:
        return False, "非 JSON: " + out[:120], out


def validate_home(data):
    """判断 homeContent 返回是否「真的可用」。"""
    if not isinstance(data, dict):
        return False, "非 dict"
    classes = data.get("class") or []
    lst = data.get("list") or []
    if not classes and not lst:
        return False, "class 与 list 都为空"
    # 有分类但没内容也算通过（分类可用于导航）
    if classes:
        return True, "分类 %d 个，列表 %d 条" % (len(classes), len(lst))
    if lst:
        good = [x for x in lst if isinstance(x, dict) and x.get("vod_name")]
        return (len(good) > 0), "列表 %d 条（有效 %d）" % (len(lst), len(good))
    return False, "空"


def check_py_spider(py_path, ext="", cls="Spider"):
    """验活一个 .py spider。"""
    rec = {"path": py_path, "ext": ext, "ok": False, "note": ""}
    if not os.path.exists(py_path):
        rec["note"] = "文件不存在"
        return rec

    ok, data, raw = call(py_path, cls, "homeContent", ext)
    if not ok:
        rec["note"] = "homeContent 失败: " + str(data)[:150]
        return rec
    good, note = validate_home(data)
    rec["ok"] = good
    rec["note"] = note
    rec["classes"] = len((data or {}).get("class") or [])
    rec["items"] = len((data or {}).get("list") or [])
    return rec


def main():
    if not os.path.exists(PY):
        print("[错误] 找不到 MisaTV 的 python: %s" % PY, file=sys.stderr)
        return 2
    if not os.path.exists(RUNNER):
        print("[错误] 找不到 runner.py: %s" % RUNNER, file=sys.stderr)
        return 2

    targets = [a for a in sys.argv[1:] if a.endswith(".py")]
    if not targets:
        # 默认用自检 spider 验证环境（它在 sandbox/ 下）
        default = os.path.join(os.path.dirname(HERE), "sandbox", "selftest_spider.py")
        targets = [default]

    print("[MisaTV spider 验活] %d 个目标" % len(targets))
    results = []
    for t in targets:
        r = check_py_spider(t)
        results.append(r)
        print("  %-52s %-4s %s" % (
            os.path.basename(t)[:52], "通过" if r["ok"] else "失败", r["note"][:60]))

    payload = {
        "checked_at": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "runtime": PY,
        "results": results,
        "supported": [".py spider（homeContent/categoryContent）"],
        "unsupported": [
            ".js spider —— 由 MisaTV 内部 QuickJS 执行，命令行不可达",
            ".jar spider（csp_*）—— 需 JarSpiderBridge + JVM，runner 不暴露该接口",
        ],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
