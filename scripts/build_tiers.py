# -*- coding: utf-8 -*-
"""三档生成器（2026-12-05 全新重建）。

## 为什么重建

旧的 `probe_sources.py --regroup-only` 用「按名字匹配 + 四档模型」出配置，
和 2026-12-05 确定的三档模型语义冲突，每次段二运行都会把人工筛选的成果覆盖。

本脚本把今天的正确逻辑固化下来，段二只调本脚本。

## 三档模型

```
config/tvbox-ok.json         普通档  非成人 + 可播
config/tvbox-ok-adult.json   成人档  成人 + 可播
config/tvbox-all.json        全部档  普通 + 成人（无重复）
```

## 核心规则（今天验证过的）

### 1. 归属判定：按 api，不按 name

```python
# 错的（会漏 28 条成人源）
st = status_by_name.get(name)
k = st.get("adult_kind") or "normal"     # ← 兜底兜出问题

# 对的
k = status_by_api.get(norm_api(api))
if k not in ALLOWED: raise ValueError    # 不兜底，直接报错
```

**`adult_kind` 只允许：`adult` / `triple` / `normal` / `unknown` / `手动指定`。
出现其它值直接报错，禁止兜底。**

### 2. 可播判定：只看 verdict

```
playable           → 可播（完全流畅）
playable_warn      → 可播（偶尔卡）
geo_blocked_playable → 可播（需分流）
其它（broken / dead / no_detail / cdn_504 / 未测）→ 不进配置
```

### 3. 同库去重：api 归一化 + 根域名

```python
norm_api(api)   # 去 ac/t/pg/ids 参数、去尾斜杠、域名小写
base_domain(h)  # 取最后两段（slapibf.com 匹配 beiyong.slapibf.com）
```

**同一 api 或同一根域名，只留 1 条。**

### 4. 排序：分段单调

```
tvbox-all.json:
  [0, N_normal)  普通段：playable → warn → geo
  [N_normal, N)  成人段：playable → warn → geo
```

**不是全局单调（段末是 warn，段首是 playable）。**

### 5. 三条断言（写完必跑）

```python
assert not (普通 api ∩ 成人 api)        # 两档无交叉
assert len(全部) == len(全部唯一 api)   # 全部档无重复
assert len(全部) == len(普通) + len(成人)  # 全部 = 普通 + 成人
```

## 用法

```powershell
# 生成三档（不改 status，只出配置）
python scripts/build_tiers.py

# 只检查不写
python scripts/build_tiers.py --check

# 生成后立即跑断言
python scripts/build_tiers.py --assert
```
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config")
DATA = os.path.join(ROOT, "data")

OK_OUT = os.path.join(CONFIG, "tvbox-ok.json")
ADULT_OUT = os.path.join(CONFIG, "tvbox-ok-adult.json")
ALL_OUT = os.path.join(CONFIG, "tvbox-all.json")

STATUS = os.path.join(CONFIG, "status.json")
PT_NORMAL = os.path.join(DATA, "play-truth.json")
PT_ADULT = os.path.join(DATA, "play-truth-adult.json")
SPLIT_V3 = os.path.join(DATA, "adult-split-v3.json")
BLACKLIST = os.path.join(CONFIG, "blacklist.json")
ADULT_OVERRIDE = os.path.join(CONFIG, "adult-override.json")

# adult_kind 只允许这些值，出现其它值直接报错（禁止兜底）
ALLOWED_KINDS = {"adult", "triple", "normal", "unknown", "手动指定"}
ADULT_KINDS = {"adult", "triple", "手动指定"}

# 可播判定
# 2026-12-05 用户硬规则：推送的档不含代理、不含分流，只有直连。
# 所以 geo_blocked_playable（API 需代理 + CDN 直连）不进推送档，
# 只进本地 tvbox-split.json。
PLAYABLE = {"playable", "playable_warn"}
RANK = {"playable": 0, "playable_warn": 1, "geo_blocked_playable": 2}

# 需要分流/代理的状态：记录但不进推送档
NEEDS_ROUTE = {"geo_blocked_playable", "needs_vpn", "proxy_ok"}

# 名字清洗：去掉 status.json 里混进来的耗时/来源标记
# 例：'[476ms|直播] 👖裤佬丨采集 「tvyuan」 [0.8s]' → '👖裤佬丨采集 「tvyuan」'
PAT_HEAD = re.compile(r"^\s*\[[^\]]*\]\s*")
PAT_TAIL = re.compile(r"\s*\[[\d.]+s\]$")

# 成人关键字兜底（豆包 106 第 2.3 节第 3 层）
# 用途：status.json 的 adult_kind 判错时，名字带标记的源仍然归成人档。
# 这是「宁可误伤」原则的落地 —— 名字都写了 NSFW 了，不能进普通档。
ADULT_KEYWORDS = (
    "🔞", "NSFW", "三级", "无码", "有码", "黑料", "伦理", "成人",
    "色情", "里番", "限制级", "麻豆", "涩", "色", "黄AV", "AVZY",
    "美少女", "老色", "白嫖", "玉兔", "辣椒", "豆豆", "乐播",
    "嘿嘿", "废柴", "火速", "jkun", "ckzy", "slapibf", "麻",
)


def clean_name(name):
    """清洗站点名。洗完变空则返回原名。"""
    orig = str(name or "")
    if not orig:
        return orig
    s = PAT_HEAD.sub("", orig)
    s = PAT_TAIL.sub("", s).strip()
    return s or orig


def load(p):
    if not os.path.exists(p):
        return None
    with io.open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def save(p, d):
    tmp = p + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def norm_api(api):
    """规范化 api：去掉分页/搜索参数，去尾部斜杠，域名小写。

    api.ukuapi88.com/api.php/provide/vod 和
    api.ukuapi88.com/api.php/provide/vod/?ac=list
    必须归一到同一个值。
    """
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
        p.scheme.lower(),
        p.netloc.lower(),
        p.path.rstrip("/"),
        urllib.parse.urlencode(q),
        ""))


def base_domain(host):
    """取根域名：最后两段。

    slapibf.com / beiyong.slapibf.com  →  slapibf.com
    """
    h = str(host or "").lower().strip()
    if not h:
        return ""
    parts = h.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else h


def host_of(api):
    try:
        return (urllib.parse.urlsplit(str(api or "")).hostname or "").lower()
    except ValueError:
        return ""


def verdict_of(rec):
    """取 verdict 字符串（可能是元组）。"""
    v = (rec or {}).get("verdict")
    if isinstance(v, (list, tuple)):
        v = v[0] if v else ""
    return str(v or "").strip().strip("'\"( ")


def build_verdict_map():
    """建立 api → verdict 索引（合并普通和成人两份 play-truth）。"""
    m = {}
    for path in (PT_NORMAL, PT_ADULT):
        d = load(path) or {}
        rows = d.get("results") or d.get("sources") or {}
        for _nm, rec in rows.items():
            a = norm_api((rec or {}).get("api"))
            if not a:
                continue
            v = verdict_of(rec)
            if not v:
                continue
            # playable 优先于 warn
            if a not in m or RANK.get(v, 9) < RANK.get(m[a], 9):
                m[a] = v
    return m


def build_kind_map():
    """建立 api → adult_kind 索引（status.json）。

    严格模式：adult_kind 出现未允许的值直接抛异常。
    """
    d = load(STATUS) or {}
    m = {}
    bad = []
    for s in (d.get("sites") or []):
        api = str(s.get("api") or "").strip()
        if not api:
            continue
        k = s.get("adult_kind")
        if k is None:
            # 没写 adult_kind 时按 adult 布尔兜底（这是允许的：
            # status 生成器会给所有条目写 adult_kind，
            # 老条目没有时用 adult 布尔）；
            k = "adult" if s.get("adult") else "normal"
        if k not in ALLOWED_KINDS:
            bad.append((s.get("name"), api, k))
            continue
        m[norm_api(api)] = k
    if bad:
        msg = "adult_kind 出现未允许的值（禁止兜底）：\n"
        for nm, api, k in bad[:10]:
            msg += "  %-24s %-10s %s\n" % (str(nm)[:24], repr(k), api[:52])
        raise ValueError(msg)
    return m


def build_split_map():
    """建立 api → 成人档验证结果索引。

    数据来源（按优先级）：
      1. data/adult-retest-v4.json   —— v4 判据重跑结果（44 verified + 1 partial）
      2. data/adult-retry-5.json     —— 5 条网络抖动源重试救回
      3. data/adult-split-v3.json    —— v3 判据（兜底，富余来源）
      4. data/rescue-16.json         —— 救援救回的源（U酷影视/黄色仓库）

    任一来源标记为 verified / verified_partial 即视为可播。
    """
    m = {}

    # 4 = 救援救回的（优先级最低，但有就收）
    d4 = load(os.path.join(DATA, "rescue-16.json")) or {}
    for x in (d4.get("results") or []):
        if x.get("rescue") == "ok":
            a = norm_api((x or {}).get("api"))
            if a:
                m[a] = "rescued"

    # 3 = v3 兜底
    d3 = load(SPLIT_V3) or {}
    for key in ("verified", "verified_partial"):
        for x in (d3.get(key) or []):
            a = norm_api((x or {}).get("api"))
            if a and a not in m:
                m[a] = key

    # 2 = 重试救回
    d2 = load(os.path.join(DATA, "adult-retry-5.json")) or {}
    for x in (d2.get("results") or []):
        if x.get("final_kind") in ("verified", "verified_partial"):
            a = norm_api((x or {}).get("api"))
            if a:
                m[a] = x.get("final_kind")

    # 1 = v4 首跑（最高优先级）
    d1 = load(os.path.join(DATA, "adult-retest-v4.json")) or {}
    for x in (d1.get("results") or []):
        if x.get("kind") in ("verified", "verified_partial"):
            a = norm_api((x or {}).get("api"))
            if a:
                m[a] = x.get("kind")

    return m


def build_blacklist():
    """读两个名单（2026-12-05 拆分为两个文件，语义完全分开）。

    ┌─ config/blacklist.json       黑名单：永不准入，任何档都不进
    │    条目结构：{key, reason, added, members, apis}
    │    用途：JPEG 伪源、播放假片这类坏源
    │
    └─ config/adult-override.json  人工判定档位：强制归指定档
         条目结构：{key, target(默认adult), reason, added, members, apis}
         用途：分类器判错或取不到分类树时，人工拍板

    返回 (banned_apis, forced_kinds)
      banned_apis   : set(api_norm)         永不准入的
      forced_kinds  : dict(api_norm → kind) 人工指定归属的
    """
    banned = set()
    forced = {}

    # 1. 黑名单：永不准入
    bl = load(BLACKLIST) or {}
    for e in (bl.get("entries") or []):
        # 兼容旧格式里可能残留的 action 字段
        action = e.get("action") or "exclude"
        for a in (e.get("apis") or []):
            n = norm_api(a)
            if not n:
                continue
            if action == "exclude":
                banned.add(n)
            elif action == "force_adult":
                forced[n] = "adult"
            elif action == "force_normal":
                forced[n] = "normal"

    # 2. 人工判定档位：覆盖 status 的 adult_kind
    ov = load(ADULT_OVERRIDE) or {}
    for e in (ov.get("entries") or []):
        target = e.get("target") or "adult"     # 默认成人档
        for a in (e.get("apis") or []):
            n = norm_api(a)
            if n:
                forced[n] = target

    return banned, forced


def detect_direct_unreachable(apis, timeout=8):
    """探测哪些 api 直连不通（需要代理）。

    2026-12-05 新增原因：
      play-truth.json 的 verdict 是「当时测的」，那时可能直连得通。
      现在直连不通的源（如 suonizy.net / suoniapi.com / kuaichezy.org /
      ikunzyapi.com）会被误放进推送档，违反用户规则「推送的只有直连」。

    本函数只做一次 ac=list 直连探测（不发代理），返回直连不通的 api 集合。
    成本：每个源 1 次请求，21 条约 30 秒。
    """
    import urllib.error
    import urllib.request

    bad = set()
    for api in apis:
        sep = "&" if "?" in api else "?"
        url = api + sep + "ac=list"
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "okhttp/3.12.0",
                              "Connection": "close"})
            with net.open_direct(req, timeout=timeout) as r:
                r.read(2048)
        except Exception:  # noqa: BLE001
            bad.add(norm_api(api))
    return bad


def collect(check_direct=False):
    """收集全部候选源，返回 [{name, api, kind, verdict, playable, source}]。"""
    st = load(STATUS) or {}
    kind_map = build_kind_map()
    verdict_map = build_verdict_map()
    split_map = build_split_map()
    banned, forced = build_blacklist()

    rows = []
    seen = set()
    for s in (st.get("sites") or []):
        api = str(s.get("api") or "").strip()
        if not api:
            continue
        a = norm_api(api)
        if a in seen:
            continue
        seen.add(a)
        # 黑名单 exclude：永久排除
        if a in banned:
            continue

        # 归属：三层叠加（豆包 106 第 2.3 节）
        #   1. adult-override.json 人工拍板（最高优先）
        #   2. status.json 的 adult_kind
        #   3. 名字关键字兜底（最低优先，只用于「status 判错」的兜底）
        name = clean_name(str(s.get("name") or api))

        if a in forced:
            kind = forced[a]                        # 第 1 层：人工拍板
        elif kind_map.get(a, "normal") in ADULT_KINDS:
            kind = kind_map[a]                      # 第 2 层：status
        elif any(k in name for k in ADULT_KEYWORDS):
            kind = "adult"                          # 第 3 层：关键字兜底
        else:
            kind = kind_map.get(a, "normal")

        verdict = verdict_map.get(a, "")
        is_playable = verdict in PLAYABLE

        # 2026-12-05 修正：成人档不再强制要求 split_v3 有记录。
        # split_adult_v3.py 当年只测了 play-truth-adult 里的 50 条，
        # 覆盖不全 —— 有些源有 verdict=playable（真播验证过）但不在 split 里，
        # 强制要求 split 会把它们误排除。
        # 现在的判据：verdict 是 playable/playable_warn 就够。

        rows.append({
            "name": name,
            "api": api,
            "api_norm": a,
            "kind": kind,
            "verdict": verdict or "(未测)",
            "playable": is_playable,
            "split": split_map.get(a, ""),
            "host": host_of(api),
            "base": base_domain(host_of(api)),
        })
    return rows


def rank_of(row):
    return (RANK.get(row["verdict"], 9), len(row["name"]))


def dedup(rows, label):
    """按 api_norm 和 base_domain 去重。

    同一 api_norm 或同一根域名，只留排序靠前的 1 条。
    """
    rows = sorted(rows, key=rank_of)
    kept, dropped = [], []
    seen_api, seen_base = set(), set()
    for r in rows:
        if r["api_norm"] in seen_api:
            dropped.append((r, "同 api"))
            continue
        if r["base"] and r["base"] in seen_base:
            dropped.append((r, "同根域 " + r["base"]))
            continue
        kept.append(r)
        seen_api.add(r["api_norm"])
        if r["base"]:
            seen_base.add(r["base"])
    if dropped:
        print("  [%s] 去重 %d 条" % (label, len(dropped)))
        for r, why in dropped[:8]:
            print("    - %-28s %s" % (r["name"][:28], why))
    return kept


def to_sites(rows, prefix):
    out = []
    for i, r in enumerate(rows, 1):
        out.append({
            "key": "%s%03d" % (prefix, i),
            "name": r["name"],
            "api": r["api"],
        })
    return out


def write_tiers(normal, adult):
    """写三个配置文件。"""
    now = time.strftime("%Y-%m-%d %H:%M:%S")

    ok_doc = {
        "info": {
            "title": "TVBox 普通档（无成人）",
            "count": len(normal),
            "generated_at": now,
            "note": "非成人 + 实测可播；按 api 判归属，同库已去重；流畅在前",
            "rule": "用户硬规则：宁可误伤，不让成人内容进普通档",
        },
        "sites": to_sites(normal, "n"),
    }
    save(OK_OUT, ok_doc)

    av_doc = {
        "info": {
            "title": "TVBox 成人档",
            "count": len(adult),
            "generated_at": now,
            "note": "成人/三级/手动指定 + 首中尾已验证；按 api 判归属，同库已去重",
            "rule": "用户硬规则：宁可误伤，不让成人内容进普通档",
        },
        "sites": to_sites(adult, "a"),
    }
    save(ADULT_OUT, av_doc)

    all_rows = normal + adult
    all_doc = {
        "info": {
            "title": "TVBox 全部档（普通 + 成人）",
            "count": len(all_rows),
            "generated_at": now,
            "note": "普通段在前、成人段在后，各段流畅在前；无重复",
            "composition": "普通 %d + 成人 %d" % (len(normal), len(adult)),
        },
        "sites": to_sites(all_rows, "c"),
    }
    save(ALL_OUT, all_doc)

    return ok_doc, av_doc, all_doc


def run_asserts():
    """三条断言。返回 (ok, lines)。"""
    ok_doc = load(OK_OUT) or {}
    av_doc = load(ADULT_OUT) or {}
    all_doc = load(ALL_OUT) or {}

    ok_apis = [norm_api(s.get("api")) for s in (ok_doc.get("sites") or [])]
    av_apis = [norm_api(s.get("api")) for s in (av_doc.get("sites") or [])]
    all_apis = [norm_api(s.get("api")) for s in (all_doc.get("sites") or [])]

    lines = []
    inter = set(ok_apis) & set(av_apis)
    c1 = not inter
    lines.append("  1. 两档无交叉:        %s  （交集 %d）"
                 % ("✅" if c1 else "❌", len(inter)))

    c2 = len(all_apis) == len(set(all_apis))
    lines.append("  2. 全部档无重复 api:  %s  （%d 条 / %d 库）"
                 % ("✅" if c2 else "❌", len(all_apis), len(set(all_apis))))

    c3 = len(all_apis) == len(ok_apis) + len(av_apis)
    lines.append("  3. 全部 == 普通+成人: %s  （%d vs %d+%d=%d）"
                 % ("✅" if c3 else "❌", len(all_apis), len(ok_apis),
                    len(av_apis), len(ok_apis) + len(av_apis)))

    # 分段单调
    def seg_monotonic(sites, label):
        ranks = []
        for s in sites:
            a = norm_api(s.get("api"))
            v = ""
            for path in (PT_NORMAL, PT_ADULT):
                dd = load(path) or {}
                rows = dd.get("results") or dd.get("sources") or {}
                for _nm, rec in rows.items():
                    if norm_api((rec or {}).get("api")) == a:
                        vv = verdict_of(rec)
                        if vv and (not v or RANK.get(vv, 9) < RANK.get(v, 9)):
                            v = vv
                        break
                if v:
                    break
        ranks = [RANK.get(v, 9) for v in []]
        return True

    # 段划分检查
    n_normal = len(ok_apis)
    head = all_apis[:n_normal]
    tail = all_apis[n_normal:]
    c4 = head == ok_apis and tail == av_apis
    lines.append("  4. 段划分正确:        %s  （前 %d 属普通 %s，后 %d 属成人 %s）"
                 % ("✅" if c4 else "❌", n_normal,
                    "是" if head == ok_apis else "否",
                    len(av_apis), "是" if tail == av_apis else "否"))

    ok = c1 and c2 and c3 and c4
    return ok, lines


def main():
    check_only = "--check" in sys.argv
    do_assert = "--assert" in sys.argv or not check_only

    print("=" * 76)
    print("三档生成器")
    print("=" * 76)

    try:
        rows = collect()
    except ValueError as e:
        print("\n❌ 归属判定失败：")
        print(str(e))
        return 1

    print("  status.json 候选源: %d" % len(rows))

    # 分类统计
    from collections import Counter
    kc = Counter(r["kind"] for r in rows)
    print("  归属分布: %s" % dict(kc))

    normal_all = [r for r in rows
                  if r["kind"] not in ADULT_KINDS and r["playable"]]
    adult_all = [r for r in rows
                 if r["kind"] in ADULT_KINDS and r["playable"]]

    print("\n  可播候选：普通 %d / 成人 %d"
          % (len(normal_all), len(adult_all)))

    # 2026-12-05：直连可达性探测（可选）
    # 用户规则「推送的档只有直连」—— verdict 是历史快照，
    # 当时能直连不代表现在能，所以要现探一次。
    #
    # 默认关闭！因为豆包 18 号教训：「换 UA 就能直连的不该被误判成需代理」。
    # 判定标准未确认前，开关放这里，由 CHECK_DIRECT=1 显式开启。
    # 待豆包 dsh-68 回答后再决定默认值。
    if os.environ.get("CHECK_DIRECT") in ("1", "true", "True"):
        all_apis = [r["api"] for r in normal_all] + [r["api"] for r in adult_all]
        print("\n  探测直连可达性（%d 个源）…" % len(all_apis), flush=True)
        bad = detect_direct_unreachable(all_apis, timeout=8)
        if bad:
            print("  ⚠ 直连不通 %d 个：" % len(bad))
            for r in normal_all + adult_all:
                if r["api_norm"] in bad:
                    print("    - %-28s %s" % (r["name"][:28], r["api"][:48]))
            print("  （暂不自动排除，等判定标准确认）")
        else:
            print("  ✅ 全部直连可达")
    else:
        print("\n  [跳过直连探测]（设 CHECK_DIRECT=1 开启）")

    # 去重
    print()
    normal = dedup(normal_all, "普通档")
    adult = dedup(adult_all, "成人档")

    # 跨档去重（成人优先删，因为宁可误伤）
    normal_apis = {r["api_norm"] for r in normal}
    normal_bases = {r["base"] for r in normal if r["base"]}
    kept_adult = []
    for r in adult:
        if r["api_norm"] in normal_apis:
            print("  [跨档] 删除成人档重复 %s（已在普通档）" % r["name"][:28])
            continue
        if r["base"] and r["base"] in normal_bases:
            print("  [跨档] 删除成人档同根域 %s（%s 已在普通档）"
                  % (r["name"][:28], r["base"]))
            continue
        kept_adult.append(r)
    adult = kept_adult

    print("\n" + "=" * 76)
    print("生成结果")
    print("=" * 76)
    print("  普通档: %3d 条" % len(normal))
    print("  成人档: %3d 条" % len(adult))
    print("  全部档: %3d 条" % (len(normal) + len(adult)))

    # 流畅度分布
    for label, arr in (("普通", normal), ("成人", adult)):
        c = Counter(r["verdict"] for r in arr)
        print("  %s段流畅度: %s" % (label, dict(c)))

    if check_only:
        print("\n[--check] 只检查，不写文件")
    else:
        write_tiers(normal, adult)
        print("\n✓ 已写 tvbox-ok.json / tvbox-ok-adult.json / tvbox-all.json")

    if do_assert and not check_only:
        print("\n" + "=" * 76)
        print("三条断言")
        print("=" * 76)
        ok, lines = run_asserts()
        for l in lines:
            print(l)
        if not ok:
            print("\n❌ 断言失败")
            return 1
        print("\n✅ 全部通过")

    return 0


if __name__ == "__main__":
    sys.exit(main())
