# -*- coding: utf-8 -*-
"""离线校验（给 CI 用，不联网）：仓库里的 jar 与配置是否和 baseline 一致

构成三道锁：
  1. 四个 jar 的 md5 必须等于 baseline.json 里的 jar_md5
  2. 四份配置的 sites 条数必须等于 baseline 的 sites
  3. 每份配置的 spider 必须指向同目录的 ./xxx.jar，且 md5 与 baseline 一致
不通过则退出码 1（CI 里显示红）。
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def main():
    base = json.load(open(os.path.join(ROOT, "baseline.json"), encoding="utf-8"))
    bad = []
    for name, cfg in base["packages"].items():
        jp = os.path.join(ROOT, cfg["jar_file"])
        if not os.path.exists(jp):
            bad.append("%s 缺 jar：%s" % (name, cfg["jar_file"]))
            continue
        h = md5(jp)
        print("%-7s jar %8d B  md5 %s  %s" % (name, os.path.getsize(jp), h[:12],
                                              "OK" if h == cfg["jar_md5"] else "MISMATCH"))
        if h != cfg["jar_md5"]:
            bad.append("%s jar md5 不符（%s ≠ %s）" % (name, h, cfg["jar_md5"]))

        cp = os.path.join(ROOT, cfg["config_file"])
        if not os.path.exists(cp):
            bad.append("%s 缺配置：%s" % (name, cfg["config_file"]))
            continue
        j = json.load(open(cp, encoding="utf-8"))
        n = len(j.get("sites") or [])
        sp = str(j.get("spider") or "")
        m = re.match(r"^(?:\./|.*/)?([^/;]+\.jar);md5;([0-9a-fA-F]{32})$", sp)
        ok_sp = bool(m) and m.group(1) == cfg["jar_file"] and m.group(2).lower() == cfg["jar_md5"]
        print("        sites %3d（基线 %3d）  spider %s" % (n, cfg["sites"], "OK" if ok_sp else sp[:50]))
        if n != cfg["sites"]:
            bad.append("%s 站点数 %d ≠ 基线 %d" % (name, n, cfg["sites"]))
        if not ok_sp:
            bad.append("%s spider 不是 ./%s;md5;<基线md5>" % (name, cfg["jar_file"]))

    if bad:
        print("\n失败 %d 项：" % len(bad))
        for b in bad:
            print("  - " + b)
        return 1
    print("\n全部通过（4 个 jar + 4 份配置与 baseline 一致）")
    return 0


if __name__ == "__main__":
    sys.exit(main())