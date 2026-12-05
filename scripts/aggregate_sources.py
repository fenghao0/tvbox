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
# 2026-12-04：统一网络出口（必须直连，见 scripts/net.py）
import net  # noqa: E402

from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MANIFEST = os.path.join(ROOT, "manifests", "sources.json")
OUT = os.path.join(ROOT, "cmstv.json")

UA = {"User-Agent": "tvbox-aggregator/1.0"}
TIMEOUT = 25
# 2026-12-02 修复：urllib 的 timeout 只约束 socket 读写，**不覆盖 DNS 解析**。
# 实测聚合阶段会全部线程卡在 getaddrinfo 上（raw.githubusercontent.com 在国内
# 解析不稳定），进程看起来「没反应」但 CPU 不动、无 TCP 连接，可能卡十几分钟。
# 用 socket.setdefaulttimeout 给底层 socket 加上总时限，让 DNS 阶段也受约束。
SOCKET_TIMEOUT = float(os.environ.get("AGG_SOCKET_TIMEOUT", "12"))
# 单个来源的总预算（秒）：超过就放弃，避免个别慢源拖住整批。
# 实测：51 个来源里约 10 个拉不到（raw 在国内常被拦），
# 预算 40s 时整轮 549s；调到 20s 可把整轮压到 ~4 分钟而不影响成功数。
ENTRY_BUDGET = float(os.environ.get("AGG_ENTRY_BUDGET", "20"))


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
    with net.open_direct(req, timeout=TIMEOUT) as resp:
        if getattr(resp, "status", 200) != 200:
            raise RuntimeError("HTTP %s" % resp.status)
        return resp.read().decode("utf-8-sig", errors="replace")


def fetch_with_budget(url, budget=None):
    """带总预算的下载：DNS + 连接 + 读取 全部计入，超时抛异常。

    urllib 的 timeout 只管 socket 读写；DNS 解析卡住时它不会触发。
    这里用**守护线程 + Event** 计时，超时后直接放弃等待。
    不能用 ThreadPoolExecutor 的 with 块：它退出时会 join 所有线程，
    卡在 DNS 的线程照样把调用方拖住（实测验证过）。
    """
    import threading

    budget = budget or ENTRY_BUDGET
    box = {}
    done = threading.Event()

    def _do():
        try:
            box["text"] = fetch(url)
        except Exception as error:  # noqa: BLE001
            box["error"] = error
        finally:
            done.set()

    worker = threading.Thread(target=_do, name="agg-fetch", daemon=True)
    worker.start()
    if not done.wait(budget):
        raise RuntimeError("超过单源预算 %.0fs（可能卡在 DNS）" % budget)
    if "error" in box:
        raise box["error"]
    return box.get("text")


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
    # 2026-12-03：NSFW 是最可靠的自标记，原表漏掉导致「白嫖 - NSFW」
    # 「桃花 - NSFW」等源被误判为普通源（与 probe_sources.ADULT_HINTS 对齐）
    hints = ("NSFW", "白嫖", "KXGAV", "MSNII",
             "AV-", "AV_", "ADULT", "18+", "🈲", "麻豆", "老色", "黄色", "色嗨",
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

    # ---- 1) 并发下载所有来源的文本 ----
    # 原来逐个源串行下载（47 个来源 ≈ 100 秒）。这里只并发「下载」，
    # 解析与合并仍串行，避免顺序错乱。并发上限 8：
    # 拉的是 GitHub raw / jsDelivr，不会触发源站限流。
    download_workers = int(os.environ.get("AGG_WORKERS", "8"))

    def download_one(entry):
        label = "%s/%s" % (entry["repo"], entry["path"])
        for url in urls_for(entry):
            try:
                return label, url, fetch_with_budget(url)
            except Exception:  # noqa: BLE001 - 逐个地址试
                continue
        return label, "", None

    print("[下载] %d 个来源，并发 %d，单源预算 %.0fs"
          % (len(entries), download_workers, ENTRY_BUDGET), flush=True)
    fetched = {}
    # 用 as_completed 而不是 map：map 按提交顺序返回，第一个慢源会挡住
    # 后面所有已完成的结果，进度输出长时间不动（实测卡了几分钟没输出）。
    with cf.ThreadPoolExecutor(max_workers=download_workers) as pool:
        futures = {pool.submit(download_one, e): e for e in entries}
        done = 0
        for fut in cf.as_completed(futures):
            try:
                label, used, text = fut.result()
            except Exception:  # noqa: BLE001
                e = futures[fut]
                label, used, text = ("%s/%s" % (e["repo"], e["path"]), "", None)
            fetched[label] = (used, text)
            done += 1
            if done % 10 == 0 or done == len(entries):
                print("[下载] %d/%d" % (done, len(entries)), flush=True)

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

    print()
    print("[完成] 聚合 %d 个 type=1 源（来源成功 %d / 失败 %d，纯 spider 跳过 %d）"
          % (len(sites), ok_src, fail_src, spider_only))
    print("输出：%s" % OUT)
    print("输出：%s（%d 个多仓地址）" % (multi_out, len(multi_repos)))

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
    print("输出：%s（%d 个失败来源）" % (fail_out, len(failed_labels)))
    return 0


# 2026-12-04：确认本批从国内直连视角跑（非 CN 出口直接中止）
net.assert_direct()

if __name__ == "__main__":
    sys.exit(main())
