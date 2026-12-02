# -*- coding: utf-8 -*-
"""把验活版配置转成多种客户端格式。

为什么需要：不同影视壳的配置格式不兼容，输出多份就多覆盖一批客户端。
参考 looomix/TVbox-Configs 的六格式设计。

输入：config/tvbox-ok-normal.json / tvbox-ok-adult.json / tvbox-ok.json
输出（都在 config/sub/ 下）：
  tvbox.txt     多仓 TXT：每行「仓库名,json地址」
  list.json     数组格式：[{"name":..,"url":..}]（LibreTV / OuonnkiTV）
  sources.txt   纯文本：每行「名称|API」（任意文本客户端）
  moontv.json   MoonTV 系结构
  healthy.json  机器可读状态：含延迟、内容量、播放判定（脚本/看板用）
"""
from __future__ import annotations

import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = os.path.join(ROOT, "config")
OUT = os.path.join(CFG, "sub")

RAW_BASE = "https://raw.githubusercontent.com/fenghao0/tvbox/main/config"
# 多镜像，按可用性排序（国内 raw 常被拦）
MIRRORS = [
    ("ghproxy", "https://ghproxy.net/https://raw.githubusercontent.com/"
                "fenghao0/tvbox/main/config/%s"),
    ("gh-proxy", "https://gh-proxy.org/https://raw.githubusercontent.com/"
                 "fenghao0/tvbox/main/config/%s"),
    ("ghfast", "https://ghfast.top/https://raw.githubusercontent.com/"
               "fenghao0/tvbox/main/config/%s"),
    ("raw", RAW_BASE + "/%s"),
]


def load(name):
    p = os.path.join(CFG, name)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def main():
    normal = load("tvbox-ok-normal.json")
    adult = load("tvbox-ok-adult.json")
    merged = load("tvbox-ok.json")
    status = load("status.json") or {}
    rank = load("play-rank.json") or {}

    if not merged:
        print("[跳过] 缺少 config/tvbox-ok.json")
        return 0

    os.makedirs(OUT, exist_ok=True)
    now = time.strftime("%Y-%m-%d %H:%M:%S")

    # ---- 1) tvbox.txt：多仓 TXT ----
    # 格式：仓库名,json地址（每行一个），多仓壳读取后列出可切换的仓库
    lines = ["# TVBox 多仓订阅　生成于 %s" % now,
             "# 格式：仓库名,配置文件地址"]
    for label, fname in (("普通源", "tvbox-ok-normal.json"),
                         ("合并版", "tvbox-ok.json")):
        if os.path.exists(os.path.join(CFG, fname)):
            lines.append("%s,%s/%s" % (label, RAW_BASE, fname))
    write(os.path.join(OUT, "tvbox.txt"), "\n".join(lines) + "\n")

    # ---- 2) list.json：数组格式 ----
    # [{name, url}]，LibreTV / OuonnkiTV / KVideo 这类客户端用
    arr = []
    for label, fname in (("普通源", "tvbox-ok-normal.json"),
                         ("合并版", "tvbox-ok.json"),
                         ("另一类源", "tvbox-ok-adult.json")):
        if os.path.exists(os.path.join(CFG, fname)):
            arr.append({"name": label, "url": "%s/%s" % (RAW_BASE, fname)})
    write(os.path.join(OUT, "list.json"),
          json.dumps(arr, ensure_ascii=False, indent=1) + "\n")

    # ---- 3) sources.txt：纯文本「名称|API」 ----
    # 接受「名称|API」逐行格式的客户端（含部分自定义壳与脚本）
    rows = []
    for label, conf in (("普通", normal), ("合并", merged), ("其他", adult)):
        for s in (conf or {}).get("sites") or []:
            name = str(s.get("name") or "").replace("|", "/")
            api = str(s.get("api") or "")
            if api:
                rows.append("%s|%s" % (name, api))
    # 去重（合并版与分档会重复）
    seen, uniq = set(), []
    for r in rows:
        if r not in seen:
            seen.add(r)
            uniq.append(r)
    write(os.path.join(OUT, "sources.txt"),
          "# 名称|API　共 %d 个源　生成于 %s\n%s\n"
          % (len(uniq), now, "\n".join(uniq)))

    # ---- 4) moontv.json：MoonTV 系结构 ----
    # MoonTV / LunaTV / KatelyaTV / DecoTV 接受 {sites:[{key,name,type,api,...}]}
    moon = {
        "name": "CineNest",
        "updated": now,
        "sites": [],
    }
    for i, s in enumerate((merged.get("sites") or []), 1):
        moon["sites"].append({
            "key": "m%03d" % i,
            "name": s.get("name") or "",
            "type": int(s.get("type") or 1),
            "api": s.get("api") or "",
            "searchable": int(s.get("searchable") or 1),
            "quickSearch": int(s.get("quickSearch") or 1),
            "filterable": int(s.get("filterable") or 1),
            "ext": s.get("ext") or "",
            "group": s.get("group") or "",
        })
    write(os.path.join(OUT, "moontv.json"),
          json.dumps(moon, ensure_ascii=False, indent=1) + "\n")

    # ---- 5) healthy.json：机器可读状态 ----
    # 给脚本/看板用，不是给壳用。含延迟、内容量、播放判定、分辨率。
    play_map = {e.get("api"): e for e in (rank.get("sites") or [])}
    st_map = {e.get("api"): e for e in (status.get("sites") or [])}
    healthy = []
    for s in (merged.get("sites") or []):
        api = s.get("api") or ""
        st = st_map.get(api) or {}
        pl = play_map.get(api) or {}
        healthy.append({
            "api": api,
            "name": s.get("name") or "",
            "group": s.get("group") or "",
            "latency_ms": st.get("ms") or 0,
            "classes": st.get("classes") or 0,
            "items": st.get("items") or 0,
            "ok_rate": st.get("ok_rate") or 0,
            "fail_streak": st.get("fail_streak") or 0,
            "four_k": bool(st.get("four_k")),
            "orientation": s.get("orientation") or "",
            "resolution": s.get("resolution") or "",
            "play_verdict": pl.get("verdict") or "",
            "play_kbps": pl.get("kbps") or 0,
            "play_source": pl.get("source") or "",
        })
    write(os.path.join(OUT, "healthy.json"),
          json.dumps({
              "generated_at": now,
              "total": len(healthy),
              "note": "机器可读状态清单，含延迟/内容量/播放判定/分辨率，"
                      "供脚本与看板使用；不要直接填进影视壳。",
              "sites": healthy,
          }, ensure_ascii=False, indent=1) + "\n")

    # ---- 6) mirrors.json：多镜像地址 ----
    mirrors = []
    for name, tpl in MIRRORS:
        mirrors.append({"node": name, "url": tpl % "tvbox-ok-normal.json"})
    write(os.path.join(OUT, "mirrors.json"),
          json.dumps({
              "generated_at": now,
              "note": "同一份配置的多个镜像地址，按可用性排序。"
                      "国内 raw 常被拦，优先用前面的代理。",
              "config": "tvbox-ok-normal.json",
              "mirrors": mirrors,
          }, ensure_ascii=False, indent=1) + "\n")

    print("[多格式输出] 生成于 %s" % now)
    print("  tvbox.txt    %d 行（多仓）" % len(lines))
    print("  list.json    %d 条" % len(arr))
    print("  sources.txt  %d 个源" % len(uniq))
    print("  moontv.json  %d 个站点" % len(moon["sites"]))
    print("  healthy.json %d 个源" % len(healthy))
    print("  mirrors.json %d 个镜像" % len(mirrors))
    print("[输出目录] %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
