# -*- coding: utf-8 -*-
"""源黑名单管理工具（2026-12-03）。

用法
----
    # 拉黑一个源（自动带上同库的全部成员）
    python scripts/blacklist.py add "分享猫眼" --reason "播放假内容"

    # 列出当前黑名单
    python scripts/blacklist.py list

    # 解除拉黑
    python scripts/blacklist.py remove maoyan

    # 移除单个成员（从某组里拆掉一个源）
    python scripts/blacklist.py drop-member maoyan "猫眼资源┃采集"

设计要点
--------
1. **自动带同库成员**：用户要求「重复的同源一起进」。
   给一个源名，工具会查 library-truth.json 找到它所属的库组，
   把整组成员一起拉黑 —— 只拉黑一个入口，另一个必然会顶上来。

2. **双维度匹配**：members（名称）+ apis（接口）。
   名称可能在不同上游写法不一致，API 是更可靠的锚点。

3. **原子写**：黑名单变了要立刻生效，不能写坏。

4. **不改档位文件**：只维护 blacklist.json。
   下一次 probe_sources 运行（或 PROBE_REGROUP_ONLY=1）会自动剔除。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.path.join(ROOT, "config")
BLACKLIST = os.path.join(CONFIG, "blacklist.json")
TRUTH = os.path.join(CONFIG, "library-truth.json")
STATUS = os.path.join(CONFIG, "status.json")


def load(path, default=None):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default if default is not None else {}


def save(path, data):
    """原子写：先写 .tmp 再 os.replace。"""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def norm_api(api):
    import re
    s = str(api or "").strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = s.split("?", 1)[0]
    return s.rstrip("/")


def find_library_members(name):
    """查该源所属库组的全部成员名。

    三级回退（2026-12-03 核验补强）：
      1. library-truth.json 里精确同名 → 整组
      2. library-truth.json 里子串匹配 → 整组
      3. **同域名兜底**：status 里与该源同域名的所有源
         —— 实测「虎牙」系 4 个入口不在 library-truth 的任何组里
         （上次 --only-new 模式没识别出来），但它们的域名完全相同
         （www.huyaapi.com × 3 + huyazy.net × 1），必须一起拉黑，
         否则「只拉黑一个，另一个顶上来」。
    """
    truth = load(TRUTH)
    groups = [g for g in (truth.get("groups") or [])
              if len(g.get("members") or []) > 1]

    # 1) 精确
    for g in groups:
        members = [str(m) for m in (g.get("members") or [])]
        if name in members:
            return members

    # 2) 子串
    for g in groups:
        members = [str(m) for m in (g.get("members") or [])]
        for m in members:
            if name and (name in m or m in name):
                return members

    # 3) 同域名兜底
    st = load(STATUS)
    sites = st.get("sites") or []
    target_api = ""
    for e in sites:
        if str(e.get("name") or "") == name:
            target_api = str(e.get("api") or "")
            break
    if not target_api:
        for e in sites:
            n = str(e.get("name") or "")
            if name and (name in n or n in name):
                target_api = str(e.get("api") or "")
                break
    if target_api:
        import urllib.parse
        try:
            host = (urllib.parse.urlsplit(target_api).hostname or "").lower()
        except ValueError:
            host = ""
        if host:
            same_host = []
            for e in sites:
                try:
                    h = (urllib.parse.urlsplit(str(e.get("api") or "")).hostname
                         or "").lower()
                except ValueError:
                    continue
                if h == host:
                    same_host.append(str(e.get("name") or ""))
            if same_host:
                # 2026-12-03 补强：同域名可能只覆盖部分入口 ——
                # 实测「虎牙」在 huyazy.net，另三个虎牙系入口在 www.huyaapi.com，
                # 域名不同但同库（library-truth 未收录该组）。
                # 这里把「名称共享前缀」的源也带上，避免漏掉镜像。
                # 规则：取同域名集里最长公共前缀（≥2 字），
                #       把 status 里所有以该前缀开头的源并入。
                base = min(same_host, key=len) if same_host else name
                prefix = ""
                for plen in range(len(base), 1, -1):
                    cand = base[:plen]
                    if all(cand in s or s in cand for s in same_host):
                        prefix = cand
                        break
                if prefix:
                    extra = [str(e.get("name") or "") for e in sites
                             if prefix in str(e.get("name") or "")]
                    for x in extra:
                        if x not in same_host:
                            same_host.append(x)
                return same_host

    return [name]


def resolve_apis(names):
    """把成员名映射到 status 里的 API 列表。"""
    st = load(STATUS)
    by_name = {}
    for e in st.get("sites") or []:
        by_name[str(e.get("name") or "")] = str(e.get("api") or "")
    out = []
    for n in names:
        api = by_name.get(n)
        if api:
            out.append(api)
        else:
            # 子串兜底
            for k, v in by_name.items():
                if n and (n in k or k in n):
                    out.append(v)
                    break
    return list(dict.fromkeys(out))


def cmd_add(args):
    name = args.name.strip()
    members = find_library_members(name)
    apis = resolve_apis(members)

    data = load(BLACKLIST, {})
    if not data:
        data = {"note": "源黑名单：命中的源不进入任何档位、不参与验活与测速。",
                "entries": []}
    entries = data.setdefault("entries", [])

    key = args.key or norm_api(apis[0] if apis else name).split("/")[0]
    # 已存在同 key 的条目 → 合并
    existing = next((e for e in entries if e.get("key") == key), None)
    if existing:
        before = set(existing.get("members") or [])
        existing["members"] = sorted(before | set(members))
        before_api = set(existing.get("apis") or [])
        existing["apis"] = sorted(before_api | set(apis))
        if args.reason:
            existing["reason"] = args.reason
        print("[更新] 条目 %s 已有，合并新增 %d 个成员"
              % (key, len(set(members) - before)))
    else:
        entries.append({
            "key": key,
            "reason": args.reason or "",
            "added": time.strftime("%Y-%m-%d"),
            "members": sorted(set(members)),
            "apis": sorted(set(apis)),
        })
        print("[新增] 条目 %s" % key)

    data["updated"] = time.strftime("%Y-%m-%d")
    save(BLACKLIST, data)

    print("  成员 %d 个：%s" % (len(members), "、".join(members)))
    print("  接口 %d 个" % len(apis))
    print("\n下次运行 probe_sources.py（或 PROBE_REGROUP_ONLY=1）生效")
    return 0


def cmd_list(_args):
    data = load(BLACKLIST, {})
    entries = data.get("entries") or []
    if not entries:
        print("黑名单为空（%s 不存在或没有条目）" % BLACKLIST)
        return 0
    print("黑名单：%d 组，更新于 %s\n"
          % (len(entries), data.get("updated") or "?"))
    for e in entries:
        print("[%s] 加入于 %s" % (e.get("key"), e.get("added") or "?"))
        if e.get("reason"):
            print("  原因：%s" % e["reason"])
        for m in e.get("members") or []:
            print("    - %s" % m)
        for a in e.get("apis") or []:
            print("    · %s" % a)
        print()
    return 0


def cmd_remove(args):
    data = load(BLACKLIST, {})
    entries = data.get("entries") or []
    before = len(entries)
    data["entries"] = [e for e in entries if e.get("key") != args.key]
    if len(data["entries"]) == before:
        print("未找到条目 %s" % args.key)
        return 1
    data["updated"] = time.strftime("%Y-%m-%d")
    save(BLACKLIST, data)
    print("[移除] 条目 %s（%d 个成员解除）" % (args.key, before - len(data["entries"]) + 1))
    return 0


def cmd_drop_member(args):
    data = load(BLACKLIST, {})
    for e in data.get("entries") or []:
        if e.get("key") != args.key:
            continue
        mem = [m for m in (e.get("members") or []) if m != args.name]
        removed = len(e.get("members") or []) - len(mem)
        if not removed:
            print("条目 %s 里没有成员 %s" % (args.key, args.name))
            return 1
        e["members"] = mem
        data["updated"] = time.strftime("%Y-%m-%d")
        save(BLACKLIST, data)
        print("[移除成员] %s ← %s" % (args.name, args.key))
        print("  剩余成员 %d 个" % len(mem))
        return 0
    print("未找到条目 %s" % args.key)
    return 1


def main():
    ap = argparse.ArgumentParser(description="源黑名单管理")
    sub = ap.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="拉黑一个源（自动带同库成员）")
    a.add_argument("name", help="源名称")
    a.add_argument("--reason", default="", help="拉黑原因")
    a.add_argument("--key", default="", help="条目 key（默认从域名推导）")
    a.set_defaults(func=cmd_add)

    l = sub.add_parser("list", help="列出黑名单")
    l.set_defaults(func=cmd_list)

    r = sub.add_parser("remove", help="解除整个条目")
    r.add_argument("key")
    r.set_defaults(func=cmd_remove)

    d = sub.add_parser("drop-member", help="从条目里拆掉一个成员")
    d.add_argument("key")
    d.add_argument("name")
    d.set_defaults(func=cmd_drop_member)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
