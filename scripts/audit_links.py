# -*- coding: utf-8 -*-
"""核查 LINKS.md 与实际产物的一致性。

检查项：
  1. 各章节声明的数字 vs status.json / 配置里的实际值
  2. 「本轮实测可用源」清单的条目是否与配置一致（名称、URL、遗漏）
  3. 「建议剔除」「未通过验活」清单是否与 status 一致
  4. 4K 分类清单是否与 four_k 字段一致
  5. 链接地址是否指向实际存在的文件
"""
from __future__ import annotations

import json
import os
import re
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "LINKS.md")


def load(path):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def key(api):
    p = urlsplit(api)
    return ((p.hostname or "").lower(), p.path.rstrip("/").lower())


def norm(name):
    """源名归一化：去 emoji / 符号 / 空格，用于按名称匹配。"""
    import unicodedata
    out = []
    for ch in str(name or ""):
        cat = unicodedata.category(ch)
        if cat.startswith("L") or cat.startswith("N"):
            out.append(ch)
    return "".join(out).lower()


def parse_table(seg):
    """解析 markdown 表格行，返回 [(名称, API)]。

    表格形式：| 1 | 名称 | `api` | 6077ms | 28 | 50 | 94% |
    名称里可能含转义竖线（\\|），需先处理。
    """
    out = []
    for line in seg.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        # 去掉首尾竖线
        body = line.strip("|")
        # 按未转义的竖线切分
        parts = re.split(r"(?<!\\)\|", body)
        if len(parts) < 3:
            continue
        # 第一列是序号，第二列是名称，第三列是 api
        num = parts[0].strip()
        if not num.isdigit():
            continue
        name = parts[1].strip().replace("\\|", "|")
        api = parts[2].strip()
        m = re.match(r"`([^`]+)`", api)
        if not m:
            continue
        out.append((name, m.group(1)))
    return out


def parse_entries(seg):
    """解析一个章节里的条目，兼容三种格式：
       1. 表格行   | 1 | 名称 | `api` | ...
       2. 列表行   - **名称**（说明） `api`
       3. 列表行   - 名称 `api`
    返回 [(名称, API)]
    """
    out = []
    for line in seg.splitlines():
        line = line.strip()
        if not line:
            continue
        # 格式 1：表格
        if line.startswith("|"):
            parts = re.split(r"(?<!\\)\|", line.strip("|"))
            if len(parts) < 2:
                continue
            # 有序号列：| 1 | 名称 | `api` | ...
            if parts[0].strip().isdigit() and len(parts) >= 3:
                name = parts[1].strip().replace("\\|", "|")
                m = re.match(r"`([^`]+)`", parts[2].strip())
                if m:
                    out.append((name, m.group(1)))
                continue
            # 无序号列：| 名称 | 结果 | 层级 | 原因 |
            name = parts[0].strip().replace("\\|", "|")
            m = re.search(r"`([^`]+)`", line)
            # 跳过表头行与分隔行
            if not name or name in ("源", "名称", "#"):
                continue
            if set(name) <= set("- "):
                continue
            out.append((name, m.group(1) if m else ""))
            continue
        # 格式 2/3：列表
        if line.startswith("- "):
            body = line[2:]
            m = re.search(r"`([^`]+)`\s*$", body)
            if not m:
                continue
            api = m.group(1)
            head = body[:m.start()].strip()
            # 去掉加粗标记与括号说明
            name = re.sub(r"^\*\*|\*\*$", "", head)
            name = re.split(r"[（(]", name)[0].strip()
            if name:
                out.append((name, api))
    return out


def main():
    md = open(MD, encoding="utf-8").read()
    st = load("config/status.json")
    cfg = load("config/tvbox-ok.json")["sites"]
    problems = []

    def chk(label, doc, real, note=""):
        ok = str(doc) == str(real)
        print("  %-24s 文档=%-8s 实际=%-8s %s %s"
              % (label, doc, real, "OK" if ok else "X 不符", note))
        if not ok:
            problems.append("%s: 文档 %s vs 实际 %s %s" % (label, doc, real, note))

    print("=== 1) 章节数字 ===")
    m = re.search(r"本轮实测可用源（(\d+)）", md)
    chk("本轮实测可用源", m.group(1) if m else "?", st["ok"])
    m = re.search(r"空库源（(\d+)）", md)
    empty = sum(1 for s in st["sites"] if s.get("ok") and not s.get("items"))
    chk("空库源", m.group(1) if m else "?", empty)
    m = re.search(r"建议剔除（(\d+)）", md)
    drop = sum(1 for s in st["sites"]
               if s.get("effective") == "failed"
               and s.get("fail_streak", 0) >= 3 and s.get("ok_rate", 1) < 0.3)
    chk("建议剔除", m.group(1) if m else "?", drop)
    m = re.search(r"本轮未通过验活（(\d+)）", md)
    failed = sum(1 for s in st["sites"] if not s.get("ok"))
    chk("本轮未通过验活", m.group(1) if m else "?", failed)
    m = re.search(r"4K 内容（(\d+) 个源有 4K 分类，其中 (\d+) 个有货）", md)
    q = st.get("four_k") or {}
    chk("4K 有分类", m.group(1) if m else "?", q.get("sources_with_4k"))
    chk("4K 有货", m.group(2) if m else "?", q.get("sources_alive"))
    m = re.search(r"4K 空壳源（(\d+)）", md)
    chk("4K 空壳源", m.group(1) if m else "?", q.get("sources_empty"))

    print()
    print("=== 2) 可用源清单条目 ===")
    sec = md.split("## 本轮实测可用源")[1].split("### 空库源")[0]
    items = parse_entries(sec)
    print("  文档列出: %d 条" % len(items))
    cfgmap = {key(s["api"]): s for s in cfg}
    miss, wrong = [], []
    for name, api in items:
        k = key(api)
        if k not in cfgmap:
            miss.append((name, api))
        elif cfgmap[k]["name"] != name:
            wrong.append((name, cfgmap[k]["name"]))
    print("  文档有但配置没有: %d" % len(miss))
    for n, a in miss[:6]:
        print("     %-26s %s" % (n[:26], a[:50]))
    print("  名称与配置不一致: %d" % len(wrong))
    for a, b in wrong[:6]:
        print("     文档=%-24s 配置=%s" % (a[:24], b[:24]))
    doc_keys = {key(a) for _, a in items}
    notlisted = [s for s in cfg if key(s["api"]) not in doc_keys]
    print("  配置有但文档未列: %d" % len(notlisted))
    for s in notlisted[:6]:
        print("     %-26s %s" % (s["name"][:26], s["api"][:50]))
    if miss:
        problems.append("可用源清单有 %d 条不在配置里" % len(miss))
    if wrong:
        problems.append("可用源清单有 %d 条名称与配置不一致" % len(wrong))
    if notlisted:
        problems.append("配置有 %d 个源未在文档列出" % len(notlisted))

    print()
    print("=== 3) 剔除/未通过清单 ===")
    for title, want in (("## 建议剔除", "drop"), ("## 本轮未通过验活", "failed")):
        if title not in md:
            continue
        seg = md.split(title)[1].split("\n## ")[0]
        listed = parse_entries(seg)
        if want == "drop":
            real = {key(s["api"]) for s in st["sites"]
                    if s.get("effective") == "failed"
                    and s.get("fail_streak", 0) >= 3 and s.get("ok_rate", 1) < 0.3}
        else:
            real = {key(s["api"]) for s in st["sites"] if not s.get("ok")}
        got = {key(a) for _, a in listed if a}
        # 有些表格没有 api 列（只有名称），退化为按名称匹配
        name_only = [n for n, a in listed if not a]
        got_names = {norm(n) for n in name_only}
        real_names = {norm(s["name"]) for s in st["sites"]
                      if (not s.get("ok") if want == "failed"
                          else (s.get("effective") == "failed"
                               and s.get("fail_streak", 0) >= 3
                               and s.get("ok_rate", 1) < 0.3))}
        print("  %-16s 文档 %d 条（其中 %d 条只有名称），实际 %d 条"
              % (title, len(listed), len(name_only), len(real)))
        if got:
            print("     按 api 匹配: 文档多出 %d，缺少 %d"
                  % (len(got - real), len(real - got)))
        if name_only:
            print("     按名称匹配: 文档多出 %d，缺少 %d"
                  % (len(got_names - real_names), len(real_names - got_names)))
            for n in list(real_names - got_names)[:4]:
                print("        缺少: %s" % n[:44])
            for n in list(got_names - real_names)[:3]:
                print("        多出: %s" % n[:44])
            if real_names - got_names:
                problems.append("%s 按名称缺 %d 条" % (title, len(real_names - got_names)))
            if got_names - real_names:
                problems.append("%s 按名称多 %d 条" % (title, len(got_names - real_names)))

    print()
    print("=== 4) 链接指向的文件是否存在 ===")
    for m in re.finditer(r"`(config/[^`]+|cmstv\.json|LINKS\.md)`", md):
        p = m.group(1)
        if not os.path.exists(os.path.join(ROOT, p)):
            print("  ✗ 不存在: %s" % p)
            problems.append("文档引用了不存在的文件 %s" % p)

    print()
    print("=" * 58)
    if problems:
        print("发现问题 %d 项：" % len(problems))
        for p in problems:
            print("  · %s" % p)
    else:
        print("全部一致，无问题")


if __name__ == "__main__":
    main()
