# -*- coding: utf-8 -*-
"""把多个外部仓库的源配置聚合成一份跟踪清单。

替代原来的 sync_upstream.py（那个只拉 fenghao0/tvbox 一个 cmstv.json）。
现在 tvbox 的职责是「深挖外部源」，所以从 manifests/sources.json
里读取全部来源，逐个拉取，抽取 type=1 直连源，去重后写出 cmstv.json。

设计要点：
  - 单个来源失败不影响整体（外部仓库经常改名/删文件）
  - 每个源记录来源仓库与文件，便于追溯
  - 去重键用 normalize_api（大小写、尾斜杠归一）
  - 已知的纯 spider 站（type=3）跳过，ac=list 测不到
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
OUT = os.path.join(ROOT, "cmstv.json")

UA = {"User-Agent": "tvbox-aggregator/1.0"}
TIMEOUT = 25


def now_text():
    return datetime.now(timezone.utc).astimezone(
        timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M UTC+8")


def strip_comments(text):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("//") or s.startswith("#"):
            continue
        out.append(line)
    return "\n".join(out)


def load_json(text):
    for attempt in (text, strip_comments(text)):
        try:
            return json.loads(attempt.lstrip("\ufeff"))
        except (json.JSONDecodeError, ValueError):
            continue
    return None


def normalize_api(api):
    api = str(api or "").strip()
    if not api:
        return ""
    try:
        p = urllib.parse.urlsplit(api)
        if p.scheme and p.netloc:
            return urllib.parse.urlunsplit(
                (p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), p.query, ""))
    except ValueError:
        pass
    return api.rstrip("/")


def fetch(url):
    req = urllib.request.Request(url, headers=UA, method="GET")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        if getattr(resp, "status", 200) != 200:
            raise RuntimeError("HTTP %s" % resp.status)
        return resp.read().decode("utf-8-sig", errors="replace")


def urls_for(entry):
    """返回该来源的候选下载地址。

    两种来源：
      GitHub 文件    {repo, branch, path}        -> raw + jsDelivr 镜像
      自建站直链     {repo: 简称, _url: 完整URL} -> 直接用该地址
    """
    direct = entry.get("_url")
    if direct:
        return [direct]
    repo, branch, path = entry["repo"], entry.get("branch", "main"), entry["path"]
    quoted = urllib.parse.quote(path)
    return [
        "https://raw.githubusercontent.com/%s/%s/%s" % (repo, branch, quoted),
        "https://cdn.jsdelivr.net/gh/%s@%s/%s" % (repo, branch, quoted),
    ]


# 不可用于他人的地址：本机回环、私有网段、局域网
LOCAL_HINTS = (
    "127.0.0.1", "localhost", "0.0.0.0", "[::1]",
    "192.168.", "10.", "172.16.", "172.17.", "172.18.", "172.19.",
    "172.2", "172.30.", "172.31.",
)


def is_local_api(api):
    """判断是否是只对本机/内网有效的地址。

    这类源常见于「壳软件内置本地代理」（如 127.0.0.1:10079/p/0/proxy/...），
    对别人完全无效，聚合时必须剔除。
    """
    low = str(api or "").lower()
    if not low.startswith(("http://", "https://")):
        return True
    try:
        host = urllib.parse.urlsplit(low).hostname or ""
    except ValueError:
        return True
    if host in ("127.0.0.1", "localhost", "0.0.0.0", "::1"):
        return True
    if host.startswith(("192.168.", "10.", "169.254.")):
        return True
    if host.startswith("172."):
        try:
            second = int(host.split(".")[1])
            if 16 <= second <= 31:
                return True
        except (IndexError, ValueError):
            pass
    return False


def looks_adult(site_name, api):
    """上游很多源不带 adult 字段，需要按名字兜底判断。

    宁可多标：壳侧可以按 adult 过滤，标错只会少一个源；
    反过来漏标则会把成人内容混进默认片单。
    """
    text = (str(site_name or "") + " " + str(api or "")).upper()
    hints = ("AV-", "AV_", "ADULT", "18+", "🈲", "麻豆", "老色", "黄色", "色嗨",
             "性吧", "细胞采集", "番号", "souav", "hsck", "91AV", "91JP", "91MD",
             "DADIAPI", "SEXNGUON", "LOVEDAN", "SIWAZY", "VNZYZ", "XXAVS",
             "APIDANAIZI", "XINGBA", "SLAPIBF", "BWZYZ", "CKZY", "APILS", "APILJ",
             "SHAYUAPI", "JINGPINX", "NAIXXZY", "APIYUTU", "AOSIKAZY", "JKUNZY",
             # 黑料/吃瓜类（域名常含 heiliao，名称本身可能看不出）
             "HEILIAO", "黑料", "黑色料理", "吃瓜", "成人")
    return any(h in text for h in hints)


def extract_sites(data, label, stats=None):
    """从一份配置里抽出 type=1 源。返回 (sites, kind)。"""
    if stats is None:
        stats = {}
    if not isinstance(data, dict):
        return [], "unknown"
    if isinstance(data.get("sites"), list):
        out = []
        for item in data["sites"]:
            if not isinstance(item, dict):
                continue
            if item.get("type") != 1:
                continue
            api = str(item.get("api") or "").strip()
            if not api.lower().startswith(("http://", "https://")):
                continue
            if is_local_api(api):
                stats["local"] = stats.get("local", 0) + 1
                continue          # 本机/内网地址对他人无效
            name = str(item.get("name") or api).strip() or api
            adult = bool(item.get("adult")) or looks_adult(name, api)
            out.append({
                "name": name,
                "api": api,
                "adult": adult,
                "source": label,
            })
        return out, "single"
    if isinstance(data.get("urls"), list):
        # 多仓：只记录仓库地址，不展开（逐个展开会指数爆炸）
        return [], "multi"
    return [], "unknown"


def extract_spiders(data, label):
    """从一份配置里抽出 type=3 源（jar / js spider），单独输出。

    为什么单独成档：
      · type=3 的 api 不是 HTTP 接口，而是 Java 类名（csp_XXX）或 JS 解析器地址，
        无法用 ?ac=list 验活 —— 混进主配置会污染已验证源的可信度
      · 但影视壳（MisaTV / TVBox）原生支持这些格式，用户可能想用
      · 所以「不验活、单独文件、按需加载」，零成本扩大可用源池

    实测规模：type=1 约 479 个，type=3 约 2700 个（Java 2209 + JS 392）。

    jar 字段处理：
      Java spider 的 jar 有两种来源 —— 站点自带的 item.jar，或配置顶层 spider 字段
      （公共 jar）。实测 1878 个 Java spider 里 994 个没有 item.jar，
      必须补上顶层 spider，否则壳加载时找不到类。
    """
    if not isinstance(data, dict):
        return []
    top_jar = str(data.get("spider") or "").strip()
    out = []
    for item in (data.get("sites") or []):
        if not isinstance(item, dict) or item.get("type") != 3:
            continue
        api = str(item.get("api") or "").strip()
        if not api:
            continue
        # 相对路径（./lib/xxx.py）依赖配置仓库内的文件，远程用户拿不到，跳过
        if api.startswith("./") or api.startswith("../"):
            continue
        jar = str(item.get("jar") or "").strip() or top_jar
        out.append({
            "key": item.get("key") or "",
            "name": str(item.get("name") or api).strip(),
            "type": 3,
            "api": api,
            "ext": str(item.get("ext") or ""),
            "jar": jar,
            "searchable": int(item.get("searchable") or 0),
            "quickSearch": int(item.get("quickSearch") or 0),
            "filterable": int(item.get("filterable") or 0),
            "group": str(item.get("group") or "spider"),
            "source": label,
        })
    return out


def main():
    if not os.path.exists(MANIFEST):
        print("[错误] 找不到清单 %s" % MANIFEST, file=sys.stderr)
        return 2
    with open(MANIFEST, encoding="utf-8-sig") as f:
        manifest = json.load(f)
    entries = manifest.get("sources") or []
    print("[清单] %d 个来源" % len(entries))

    collected = {}     # key -> site dict
    ok_src = fail_src = 0
    multi_repos = []
    spider_only = 0
    stats = {}
    failed_labels = []    # 拉取/解析失败的来源，供 refresh_sources 判定是否长期失效
    spiders = {}          # type=3 源，单独成档（不验活）

    # ---- 1) 并发下载所有来源的文本 ----
    # 原来逐个源串行下载（47 个来源 ≈ 100 秒）。这里只并发「下载」，
    # 解析与合并仍串行，避免顺序错乱。并发上限 8：
    # 拉的是 GitHub raw / jsDelivr，不会触发源站限流。
    download_workers = int(os.environ.get("AGG_WORKERS", "8"))

    def download_one(entry):
        label = "%s/%s" % (entry["repo"], entry["path"])
        for url in urls_for(entry):
            try:
                return label, url, fetch(url)
            except Exception:  # noqa: BLE001 - 逐个地址试
                continue
        return label, "", None

    print("[下载] %d 个来源，并发 %d" % (len(entries), download_workers), flush=True)
    fetched = {}
    with cf.ThreadPoolExecutor(max_workers=download_workers) as pool:
        for label, used, text in pool.map(download_one, entries):
            fetched[label] = (used, text)

    # ---- 2) 串行解析与合并 ----
    for entry in entries:
        label = "%s/%s" % (entry["repo"], entry["path"])
        used, text = fetched.get(label, ("", None))
        if text is None:
            print("[失败] %s" % label)
            failed_labels.append(label)
            fail_src += 1
            continue
        data = load_json(text)
        if data is None:
            print("[跳过] %s（解析失败）" % label)
            failed_labels.append(label)
            fail_src += 1
            continue

        # type=3 spider：单独收集，不参与验活与主排序
        for sp in extract_spiders(data, entry["repo"]):
            # 去重键：type + api + jar + ext（api 可能是类名，会重复）
            sk = (sp["type"], sp["api"], sp["jar"], sp["ext"])
            if sk not in spiders:
                spiders[sk] = sp

        sites, kind = extract_sites(data, entry["repo"], stats)
        if kind == "multi":
            multi_repos.append({"repo": entry["repo"], "path": entry["path"],
                                "url": used, "count": len(data.get("urls") or [])})
            print("[多仓] %-52s %d 个仓库" % (label, len(data.get("urls") or [])))
            ok_src += 1
            continue
        if not sites:
            spider_only += 1
            print("[跳过] %-52s 无 type=1 源" % label)
            continue
        new = 0
        for s in sites:
            key = normalize_api(s["api"])
            if not key:
                continue
            if key in collected:
                continue
            collected[key] = s
            new += 1
        print("[单仓] %-52s +%d（累计 %d）" % (label, new, len(collected)))
        ok_src += 1

    if not collected:
        print("[错误] 一个源都没抽到，保留现有 cmstv.json", file=sys.stderr)
        return 1

    sites = sorted(collected.values(),
                   key=lambda s: (not s["adult"], -len(s["name"])))
    payload = {
        "name": "tvbox 聚合源",
        "format": "cmstv/1",
        "updated": now_text(),
        "count": len(sites),
        "note": "由 manifests/sources.json 聚合外部仓库得来，未验活；每个源保留 source 字段可追溯",
        "sources_ok": ok_src,
        "sources_failed": fail_src,
        "spider_only_skipped": spider_only,
        "filtered_local": stats.get("local", 0),
        "sites": sites,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, OUT)

    # 多仓清单另存，作为参考产物
    multi_out = os.path.join(ROOT, "config", "multi-repos.json")
    os.makedirs(os.path.dirname(multi_out), exist_ok=True)
    with open(multi_out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"generated_at": payload["updated"], "repos": multi_repos},
                  f, ensure_ascii=False, indent=2)

    # type=3 spider 单独成档：不验活，按来源分组，jar 类在前（数量最多）
    spider_out = os.path.join(ROOT, "config", "tvbox-spider.json")
    spider_list = sorted(
        spiders.values(),
        key=lambda s: (0 if str(s["api"]).startswith("csp_") else 1,
                       s["source"], s["name"]))
    # 站点太多电视会卡（上游文档明确提到），限制默认 300 个。
    # 按来源仓库轮流取，避免全部来自同一个仓库。
    spider_limit = int(os.environ.get("SPIDER_LIMIT", "300"))
    if spider_limit > 0 and len(spider_list) > spider_limit:
        # 按比例分配：Java 70% / JS 30%（JS 数量少但活性可能更高）
        java_list = [s for s in spider_list if str(s["api"]).startswith("csp_")]
        js_list = [s for s in spider_list if not str(s["api"]).startswith("csp_")]
        n_java = int(spider_limit * 0.7)
        n_js = spider_limit - n_java

        def round_robin(pool, n):
            """按来源仓库轮流取，避免全来自同一个仓库。"""
            by_src = {}
            for s in pool:
                by_src.setdefault(s["source"], []).append(s)
            out, i = [], 0
            while len(out) < n and by_src:
                for src in sorted(list(by_src)):
                    if i < len(by_src[src]) and len(out) < n:
                        out.append(by_src[src][i])
                    if not by_src[src]:
                        del by_src[src]
                i += 1
            return out

        spider_list = round_robin(java_list, n_java) + round_robin(js_list, n_js)
        spider_truncated = len(spiders) - len(spider_list)
    else:
        spider_truncated = 0
    spider_payload = {
        "name": "tvbox spider 源（未验活）",
        "format": "cmstv/1",
        "updated": now_text(),
        "count": len(spider_list),
        "note": "type=3 源（Java jar / JS 解析器），无法用 ?ac=list 验活。"
                "影视壳原生支持，但未经验证，按需加载。"
                "分类：csp_=Java spider，http*.js=JS 解析器。",
        "by_kind": {
            "java_csp": sum(1 for s in spider_list if str(s["api"]).startswith("csp_")),
            "js": sum(1 for s in spider_list if str(s["api"]).lower().endswith(".js")),
            "other": sum(1 for s in spider_list
                         if not str(s["api"]).startswith("csp_")
                         and not str(s["api"]).lower().endswith(".js")),
        },
        "total_collected": len(spiders),
        "truncated": spider_truncated,
        "note_limit": "限制 %d 个（上游文档提示站点太多电视会卡）；"
                      "用 SPIDER_LIMIT=0 输出全部" % spider_limit,
        "sites": spider_list,
    }
    with open(spider_out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(spider_payload, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print()
    print("[完成] 聚合 %d 个 type=1 源（来源成功 %d / 失败 %d，纯 spider 跳过 %d）"
          % (len(sites), ok_src, fail_src, spider_only))
    print("[输出] %s" % OUT)
    print("[输出] %s（%d 个多仓地址）" % (multi_out, len(multi_repos)))
    print("[输出] %s（输出 %d / 收集 %d 个 type=3 spider：Java %d / JS %d）"
          % (spider_out, len(spider_list), len(spiders),
             spider_payload["by_kind"]["java_csp"], spider_payload["by_kind"]["js"]))

    # 失败来源清单：供 refresh_sources 判断「连续拉取失败」并自动剔除。
    # 不写这个文件的话，refresh 无法知道某个来源是「这轮临时失败」还是
    # 「长期拉不到」，只能靠提交时间判断（对自建站无效）。
    fail_out = os.path.join(ROOT, "manifests", "fetch-failures.json")
    with open(fail_out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"at": payload["updated"],
                   "failed": sorted(failed_labels),
                   "failed_count": len(failed_labels)},
                  f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("[输出] %s（%d 个失败来源）" % (fail_out, len(failed_labels)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
