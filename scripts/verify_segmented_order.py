# -*- coding: utf-8 -*-
"""分段排序验证（2026-12-05 重写：按 api 查 verdict）。

## 为什么重写

旧版按 name 查 play-truth.json：
```python
def verdict_of(name, srcs):
    r = srcs.get(name) or {}       # ← 名字一改就查不到
```

2026-12-05 起：
- `build_tiers.py` 会清洗名字（去掉 `[476ms|直播]` 这类标记）
- 同一个库有多个名字

**按 name 查必然漏。改成按 api。**

## 验证内容

1. 段划分：前 N 条属普通档，后 M 条属成人档
2. 段内单调：各段内 playable → playable_warn 不能回退
3. 三档 api 集合关系
"""
from __future__ import annotations

import io
import json
import os
import sys
import urllib.parse

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox"
CONFIG = os.path.join(ROOT, "config")
DATA = os.path.join(ROOT, "data")

RANK = {"playable": 0, "playable_warn": 1}


def load(p):
    if not os.path.exists(p):
        return None
    with io.open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def norm_api(api):
    s = str(api or "").strip()
    if not s:
        return ""
    try:
        p = urllib.parse.urlsplit(s)
    except ValueError:
        return s.lower()
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
         if k.lower() not in ("ac", "t", "pg", "ids", "id", "wd")]
    return urllib.parse.urlunsplit((
        p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"),
        urllib.parse.urlencode(q), ""))


def verdict_str(rec):
    v = (rec or {}).get("verdict")
    if isinstance(v, (list, tuple)):
        v = v[0] if v else ""
    return str(v or "").strip().strip("'\"( ")


def build_verdict_map():
    """api_norm → verdict（合并普通和成人两份 play-truth）。"""
    m = {}
    for path in (os.path.join(DATA, "play-truth.json"),
                 os.path.join(DATA, "play-truth-adult.json")):
        d = load(path) or {}
        rows = d.get("results") or d.get("sources") or {}
        for _nm, rec in rows.items():
            a = norm_api((rec or {}).get("api"))
            v = verdict_str(rec)
            if a and v:
                if a not in m or RANK.get(v, 9) < RANK.get(m[a], 9):
                    m[a] = v
    return m


def main():
    vm = build_verdict_map()

    normal = (load(os.path.join(CONFIG, "tvbox-ok.json")) or {}).get("sites") or []
    adult = (load(os.path.join(CONFIG, "tvbox-ok-adult.json")) or {}).get("sites") or []
    allsites = (load(os.path.join(CONFIG, "tvbox-all.json")) or {}).get("sites") or []

    n_norm = len(normal)
    n_adult = len(adult)

    print("=" * 74)
    print("分段排序验证（按 api 查 verdict）")
    print("=" * 74)
    print("  普通 %d 条 / 成人 %d 条 / 全部 %d 条"
          % (n_norm, n_adult, len(allsites)))

    def info(s, label):
        a = norm_api(s.get("api"))
        v = vm.get(a, "(无)")
        r = RANK.get(v, 2)
        return {"api": a, "name": str(s.get("name")), "verdict": v,
                "rank": r, "tier": label}

    n_rows = [info(s, "normal") for s in normal]
    a_rows = [info(s, "adult") for s in adult]
    all_rows = [info(s, "") for s in allsites]

    # 1. 段划分
    print("\n【段划分】")
    head = all_rows[:n_norm]
    tail = all_rows[n_norm:]
    n_apis = {r["api"] for r in n_rows}
    a_apis = {r["api"] for r in a_rows}

    ok_head = all(r["api"] in n_apis for r in head)
    ok_tail = all(r["api"] in a_apis for r in tail)
    print("  前 %d 条全属普通档: %s" % (n_norm, "是" if ok_head else "否"))
    print("  后 %d 条全属成人档: %s" % (n_adult, "是" if ok_tail else "否"))
    if not ok_head:
        bad = [r for r in head if r["api"] not in n_apis]
        for r in bad[:5]:
            print("    越界: %s" % r["name"][:40])
    if not ok_tail:
        bad = [r for r in tail if r["api"] not in a_apis]
        for r in bad[:5]:
            print("    越界: %s" % r["name"][:40])

    # 2. 段内单调
    print("\n【段内流畅度排序】")

    def check_mono(rows, label):
        ranks = [r["rank"] for r in rows]
        mono = all(ranks[i] <= ranks[i + 1] for i in range(len(ranks) - 1))
        from collections import Counter
        c = Counter(r["verdict"] for r in rows)
        print("  %s段: %d 条  单调=%s  （%s）"
              % (label, len(rows), "是" if mono else "否",
                 " / ".join("%s %d" % (k, v) for k, v in c.most_common())))
        if not mono:
            for i in range(len(ranks) - 1):
                if ranks[i] > ranks[i + 1]:
                    print("    回退: 第 %d 条 %s(%s) → 第 %d 条 %s(%s)"
                          % (i + 1, rows[i]["name"][:24], rows[i]["verdict"],
                             i + 2, rows[i + 1]["name"][:24],
                             rows[i + 1]["verdict"]))
                    break
        return mono

    ok_n = check_mono(n_rows, "普通")
    ok_a = check_mono(a_rows, "成人")

    # 「全部段」不要求全局单调 —— 这是分段结构的设计：
    #   [0, N)   普通段：playable → warn
    #   [N, N+M) 成人段：playable → warn
    # 段边界处必然出现「warn → playable」的回退，那是分段标志，不是排序错误。
    # 只在下面提示一下边界位置，不作为失败判据。
    print("\n【段边界（这里必然出现 warn → playable，是分段标志，不是错误）】")
    if n_norm > 0 and n_norm < len(all_rows):
        print("  第 %d→%d 条: %s(%s) → %s(%s)"
              % (n_norm, n_norm + 1,
                 all_rows[n_norm - 1]["name"][:24],
                 all_rows[n_norm - 1]["verdict"],
                 all_rows[n_norm]["name"][:24],
                 all_rows[n_norm]["verdict"]))
    print("  全部段: %d 条（不要求全局单调）" % len(all_rows))

    # 3. 集合关系
    print("\n【三档集合关系】")
    all_apis = [r["api"] for r in all_rows]
    c1 = not (n_apis & a_apis)
    c2 = len(all_apis) == len(set(all_apis))
    c3 = len(all_apis) == len(n_apis) + len(a_apis)
    print("  两档无交叉:        %s  （交集 %d）"
          % ("✅" if c1 else "❌", len(n_apis & a_apis)))
    print("  全部档无重复:      %s  （%d 条 / %d 库）"
          % ("✅" if c2 else "❌", len(all_apis), len(set(all_apis))))
    print("  全部 == 普通+成人:  %s  （%d vs %d+%d=%d）"
          % ("✅" if c3 else "❌", len(all_apis), len(n_apis), len(a_apis),
             len(n_apis) + len(a_apis)))

    # 4. 未查到 verdict 的（不是错误，但要知道）
    unknown = [r for r in all_rows if r["verdict"] == "(无)"]
    if unknown:
        print("\n【没有 verdict 记录的（正常：段一未测到）】%d 条"
              % len(unknown))
        for r in unknown[:5]:
            print("    %s" % r["name"][:40])

    overall = (ok_head and ok_tail and ok_n and ok_a
               and c1 and c2 and c3)
    print("\n结论：%s"
          % ("分段排序完全正确 ✅" if overall else "有问题，需要修正 ❌"))

    # 预览
    if all_rows:
        print("\n  tvbox-all.json 顺序预览：")
        print("    第 1 条:   %-28s %s"
              % (all_rows[0]["name"][:28], all_rows[0]["verdict"]))
        if n_norm > 0:
            print("    第 %d 条: %-28s %s"
                  % (n_norm, all_rows[n_norm - 1]["name"][:28],
                     all_rows[n_norm - 1]["verdict"]))
        if n_norm < len(all_rows):
            print("    第 %d 条: %-28s %s"
                  % (n_norm + 1, all_rows[n_norm]["name"][:28],
                     all_rows[n_norm]["verdict"]))
            print("    第 %d 条: %-28s %s"
                  % (len(all_rows), all_rows[-1]["name"][:28],
                     all_rows[-1]["verdict"]))

    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
