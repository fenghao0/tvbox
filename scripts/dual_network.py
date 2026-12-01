# -*- coding: utf-8 -*-
"""双网络对照（P3）：合并本机与境外两条链路的结果，给出可执行结论。

输入：
  config/status.json            本机 DSH 验活结果（每天 4 次）
  config/offshore-status.json   GitHub Actions（美国机房）每日一次

输出：
  config/dual-network.json      每个源的四方对照结论
  LINKS.md 的「网络对照」段     由 probe_sources 读入后渲染

四种结论：
  both_ok       两边都通      -> 源健康，无需处理
  local_only    仅本机通      -> 源限境外，国内用户可用，无需处理
  offshore_only 仅境外通      -> 本机/国内被拦，这才值得考虑代理
  both_fail     两边都不通    -> 源站已死，建议剔除
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATUS = os.path.join(ROOT, "config", "status.json")
OFFSHORE = os.path.join(ROOT, "config", "offshore-status.json")
OUT = os.path.join(ROOT, "config", "dual-network.json")


def norm(api):
    try:
        p = urllib.parse.urlsplit(str(api).strip())
        return urllib.parse.urlunsplit(
            (p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), p.query, ""))
    except ValueError:
        return str(api).strip()


def main():
    if not os.path.exists(STATUS):
        print("[跳过] 缺少 config/status.json", file=sys.stderr)
        return 1
    with open(STATUS, encoding="utf-8-sig") as f:
        local = json.load(f)

    local_map = {}
    for e in local.get("sites") or []:
        local_map[norm(e["api"])] = e

    if not os.path.exists(OFFSHORE):
        print("[跳过] 缺少 config/offshore-status.json（境外对照尚未生成）")
        return 0
    with open(OFFSHORE, encoding="utf-8-sig") as f:
        offshore = json.load(f)
    off_map = {}
    for e in offshore.get("results") or []:
        off_map[norm(e["api"])] = e

    rows = []
    tally = {"both_ok": 0, "local_only": 0, "offshore_only": 0, "both_fail": 0, "local_unknown": 0}
    for key, le in local_map.items():
        oe = off_map.get(key)
        l_ok = bool(le.get("ok"))
        if oe is None:
            verdict = "local_unknown"     # 境外那次没测到（清单变动）
        else:
            o_ok = bool(oe.get("ok"))
            if l_ok and o_ok:
                verdict = "both_ok"
            elif l_ok and not o_ok:
                verdict = "local_only"
            elif not l_ok and o_ok:
                verdict = "offshore_only"
            else:
                verdict = "both_fail"
        tally[verdict] += 1
        rows.append({
            "name": le.get("name"),
            "api": le.get("api"),
            "local_ok": l_ok,
            "local_status": le.get("status"),
            "offshore_ok": None if oe is None else bool(oe.get("ok")),
            "offshore_status": None if oe is None else oe.get("status"),
            "verdict": verdict,
        })

    payload = {
        "generated_at": local.get("generated_at_text"),
        "offshore_at": offshore.get("at"),
        "offshore_total": offshore.get("total"),
        "offshore_ok": offshore.get("ok"),
        "local_total": local.get("total"),
        "local_ok": local.get("ok"),
        "tally": tally,
        "sites": rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, OUT)

    print("[对照] 本机 %s/%s　境外 %s/%s" % (
        payload["local_ok"], payload["local_total"],
        payload["offshore_ok"], payload["offshore_total"]))
    for k, v in tally.items():
        if v:
            print("  %-15s %d" % (k, v))
    if tally["offshore_only"]:
        print("  ⚠ 仅境外通的源 %d 个，这些才值得考虑代理：" % tally["offshore_only"])
        for r in rows:
            if r["verdict"] == "offshore_only":
                print("     %s" % r["api"])
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
