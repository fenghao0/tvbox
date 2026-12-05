#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""影视壳（TVBox 类）源接口跟踪与验活。

设计要点（相对仓库原有 build_config.py 的改动）：
1. 由本机（DSH 定时任务）调度，每天 1 次（北京 01:00），
   不走 GitHub Actions，产物推送到 fenghao0/tvbox。
2. 先去重再验活：同一 API 只测一次；同一域名串行、不同域名并行，
   避免把同一个源站打爆被限速。
3. 验活口径与 build_config.py 保持一致：请求 `?ac=list`，
   能解析出 CMS JSON（含 list/class）或 XML（含 list 节点）才算通过。
4. 新增两样产物：
   - status.json：机器可读跟踪快照，含历史健康度、连续失败次数、成功次数。
   - LINKS.md：在原内容基础上追加“本轮可用源清单”和“状态变化”。
5. 复用上一轮成功的验活结果做兜底：某源本轮只是临时超时，
   不会立刻从 tvbox-ok.json 里消失（可用 OK_GRACE 控制）。

只在 GitHub Actions 里运行，仅用 Python 标准库，无第三方依赖。
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import http.client
import json
import os
import random
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from collections import defaultdict
from datetime import datetime, timedelta, timezone

SRC = "cmstv.json"
UPSTREAM_DIR = "upstream"
OUT_DIR = "config"
# 绝对路径版本：读中间产物（如 play-rank.json）必须用它，
# 否则在非项目根目录运行时会找不到文件（实测踩过：单独在 scripts/ 下跑，
# play-rank.json 读不到，导致「只保留流畅源」的过滤静默失效）。
OUT_DIR_ABS = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "config")
ALL_OUT = os.path.join(OUT_DIR, "tvbox-all.json")   # 已废弃（2026-12-03），仅保留常量避免旧脚本报错
OK_OUT = os.path.join(OUT_DIR, "tvbox-ok.json")
# 普通源 / 成人源分开出档：便于按类使用与按类判定
OK_NORMAL_OUT = os.path.join(OUT_DIR, "tvbox-ok-normal.json")
OK_ADULT_OUT = os.path.join(OUT_DIR, "tvbox-ok-adult.json")
STATUS_OUT = os.path.join(OUT_DIR, "status.json")
LINKS_OUT = "LINKS.md"

REPO = os.environ.get("TARGET_REPO", "fenghao0/tvbox")
BRANCH = "main"
TIMEOUT = int(os.environ.get("PROBE_TIMEOUT", "10"))
# 慢源放宽档：实测有源站 TCP 握手就要 8 秒，只给 10s 会被误杀
TIMEOUT_MAX = int(os.environ.get("PROBE_TIMEOUT_MAX", "25"))
RETRIES = int(os.environ.get("PROBE_RETRIES", "1"))
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
# 同一域名两次请求之间的最小间隔（秒），带抖动，进一步降速
# 2026-12-03 限流防护②：0.3 -> 0.5
HOST_DELAY = float(os.environ.get("PROBE_HOST_DELAY", "0.5"))
# 2026-12-03 限流防护①：不同域名并发上限 32 -> 8。
# 实测涉及 176 个域名，32 并发对源站压力偏大。
# 2026-12-04：统一网络出口。必须直连 —— 本机开着 Clash 系统代理，
# urllib 会自动读注册表走代理，导致所有请求从东京出口发出。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import net  # noqa: E402

HOST_CONCURRENCY = int(os.environ.get("PROBE_HOST_CONCURRENCY", "8"))
# 2026-12-03 限流防护③：多形态变体只在首个形态失败时启用。
# 设为 0 可恢复「每个变体都试」的旧行为。
VARIANT_FIRST_ONLY = os.environ.get("PROBE_VARIANT_FIRST_ONLY", "1") not in ("0", "false", "False")
# 2026-12-03：IP 级去重。不同域名解析到同一 IP 时视为同一个源站，
# 归到同一组串行，避免「域名不同」却物理上并发打同一台机器。
IP_DEDUP = os.environ.get("PROBE_IP_DEDUP", "1") not in ("0", "false", "False")
# 分类复核的并发数（拉的是各源站自己的分类接口，不是同一家）
CAT_WORKERS = int(os.environ.get("PROBE_CAT_WORKERS", "8"))
# 是否用接口分类名复核成人判定（默认开）。设 0 只按名称/域名关键字判。
CATEGORY_CHECK = os.environ.get("PROBE_CATEGORY_CHECK", "1") not in ("0", "false", "False")
# 分类抓取的重试轮数（2026-12-03）：单次 ac=list 常拿不到 class，
# 导致源恒为「未确定」。多试几轮配合多形态可显著提高覆盖率。
CAT_RETRIES = int(os.environ.get("PROBE_CAT_RETRIES", "2"))
_IP_CACHE = {}
# 兜底：上轮可用、本轮只是超时/连不上的源，继续保留在验活版里，避免一次抖动就掉源
OK_GRACE = os.environ.get("OK_GRACE", "1") not in ("0", "false", "False")
# A1：连续失败达到该轮数才剔除（0 = 沿用旧行为：本轮失败且上轮失败即剔）
DROP_STREAK = int(os.environ.get("DROP_STREAK", "3"))
# 且历史成功率低于该值才剔除（避免把偶发抖动的老源误杀）
DROP_MAX_OKRATE = float(os.environ.get("DROP_MAX_OKRATE", "0.3"))
# 兜底门槛：网络层失败但历史成功率 ≥ 该值的源继续保留。
# 实测 94 个网络失败的源 ok_rate 在 0.67~0.92，都是「曾经好用」的，
# 不该因连续两轮网络波动就出局。
GRACE_MIN_OKRATE = float(os.environ.get("GRACE_MIN_OKRATE", "0.5"))
# 4K 内容检测：对每个验活通过的源，翻一次分类找 4K 类，再拉该类确认是否有货。
# 每源额外最多 4 个请求（1 次分类 + 3 次 4K 分类），仅对可用源生效。
FOUR_K_SCAN = os.environ.get("FOUR_K_SCAN", "1") not in ("0", "false", "False")
# 证书降级：证书链不完整/自签时，跳过校验再试一次。
# 实测能救回一批「服务器本身是通的，只是证书不被信任」的源。
CERT_FALLBACK = os.environ.get("CERT_FALLBACK", "1") not in ("0", "false", "False")
# 轮换验活：A/B 只测一半，未测的那半沿用上一轮结论。
# 留空或 all = 全量验活。由 run_track.py 按轮次自动传入。
ROTATE_GROUP = os.environ.get("ROTATE_GROUP", "").strip()

UA = {
    "User-Agent": "Mozilla/5.0 (compatible; CineNest-TVBox-Mirror/1.0)",
    "Accept": "application/json, application/xml, text/xml, */*",
    "Connection": "close",
}
FLAGS = [
    "youku", "qq", "iqiyi", "qiyi", "letv", "sohu",
    "tudou", "pptv", "mgtv", "wasu", "bilibili",
]
VALID_STATUSES = ("JSON", "XML")
# limited 状态：主机应答了，但拿不到可用列表。
#   HTML        反爬页/挑战页/跳转页
#   INVALID_JSON 不是 CMS JSON（参数错、接口改版）
#   INVALID_XML  不是合法 XML
#   EMPTY        应答为空
# 这些不是「源站死了」，而是「当前取不到可用数据」——和 404/连接失败分开记。
LIMITED_STATUSES = ("HTML", "INVALID_JSON", "INVALID_XML", "EMPTY",
                    "NO_PLAYABLE", "LIMITED_NOTFOUND", "LIMITED_SERVER")


# ---------------------------------------------------------------- 数据装载

def normalize_api(api):
    """规范化去重键，不改变写入配置的 API 原文。"""
    api = str(api or "").strip()
    if not api:
        return ""
    try:
        p = urllib.parse.urlsplit(api)
        if p.scheme and p.netloc:
            return urllib.parse.urlunsplit((
                p.scheme.lower(), p.netloc.lower(),
                p.path.rstrip("/"), p.query, ""
            ))
    except ValueError:
        pass
    return api.rstrip("/")


def make_probe_url(api, ac="list", extra=None):
    """兼容已有查询参数，正确添加 ac 与额外参数。"""
    p = urllib.parse.urlsplit(api)
    query = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    drop = {"ac"} | set(extra or {})
    query = [(k, v) for k, v in query if k.lower() not in drop]
    query.append(("ac", ac))
    for k, v in (extra or {}).items():
        query.append((k, v))
    return urllib.parse.urlunsplit((
        p.scheme, p.netloc, p.path, urllib.parse.urlencode(query), ""
    ))


# 验活请求的多种形态（P0-1，借鉴 looomix/TVbox-Configs 的 variants）。
# 不同 CMS 认的 ac 参数不一样：
#   · ac=list       最常见的「分类+列表」接口
#   · ac=videolist  老式苹果CMS，只认这个
#   · ac=detail     按详情返回，部分源没有 list 接口但 detail 可用
# 固定只发 ac=list 会把「活着但参数不同」的源误判成失效。
# 顺序即优先级：先试最常见、最省流量的形态。
PROBE_VARIANTS = (
    ("list", None),
    ("detail", {"pg": "1"}),
    ("videolist", {"pg": "1"}),
)


def probe_urls(api):
    """生成该源的候选验活地址（按优先级）。"""
    out = []
    for ac, extra in PROBE_VARIANTS:
        try:
            out.append(make_probe_url(api, ac=ac, extra=extra))
        except ValueError:
            continue
    return out or [make_probe_url(api)]


def load_upstream_repos():
    """从已镜像的 upstream/*.json 提取可独立使用的 type=1 采集源。"""
    import glob
    found, skipped = [], 0
    paths = sorted(glob.glob(os.path.join(UPSTREAM_DIR, "*.json")))
    for path in paths:
        repo = os.path.splitext(os.path.basename(path))[0]
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
        except (OSError, ValueError) as error:
            print("警告：读取 %s 失败（%s）" % (path, error))
            continue
        conf = data.get("conf") if isinstance(data, dict) else None
        if not isinstance(conf, dict):
            conf = data
        if not isinstance(conf, dict):
            continue
        for item in conf.get("sites") or []:
            if not isinstance(item, dict):
                continue
            api = str(item.get("api") or "").strip()
            if item.get("type") != 1 or not api.lower().startswith(("http://", "https://")):
                skipped += 1
                continue
            found.append({
                "name": "%s·%s" % (repo, str(item.get("name") or repo).strip()),
                "api": api, "hot": 0, "first": "", "group": "单仓",
            })
    print("单仓快照：%d 个文件，提取直连源 %d 个（跳过 type3/非 http %d 个）"
          % (len(paths), len(found), skipped))
    return found


def load_sites():
    with open(SRC, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("上游 cmstv.json 顶层必须是 JSON 对象")
    raw = data.get("sites", [])
    if not isinstance(raw, list):
        raise ValueError("上游 cmstv.json 的 sites 必须是数组")

    collected, seen = [], set()
    skipped_empty = skipped_duplicate = 0
    for item in raw:
        if not isinstance(item, dict):
            continue
        api = str(item.get("api") or "").strip()
        if not api:
            skipped_empty += 1
            continue
        key = normalize_api(api)
        if key in seen:
            skipped_duplicate += 1
            continue
        seen.add(key)
        collected.append({
            "name": str(item.get("name") or api).strip() or api,
            "api": api,
            "hot": int(item.get("hot") or 0),
            "first": str(item.get("first") or ""),
            "group": "采集源",
            "source": str(item.get("source") or ""),
            "adult": bool(item.get("adult")),
        })

    added = 0
    for item in load_upstream_repos():
        key = normalize_api(item["api"])
        if not key or key in seen:
            continue
        seen.add(key)
        collected.append(item)
        added += 1

    collected.sort(key=lambda s: (-s["hot"], s.get("first") or "9999"))
    sites = []
    for index, item in enumerate(collected, 1):
        entry = {
            "key": "c%03d" % index,
            "name": item["name"],
            "type": 1,
            "api": item["api"],
            "searchable": 1,
            "quickSearch": 1,
            "filterable": 1,
            "ext": "",
            "group": item["group"],
        }
        # 内部字段不写进壳配置（TVBox 对未知字段容忍，但保持配置干净）
        if item.get("source"):
            entry["_source"] = item["source"]
        # adult 必须一路带到 status.json，否则过滤统计全是 0
        if item.get("adult"):
            entry["_adult"] = True
        sites.append(entry)
    return (str(data.get("updated") or ""), len(raw), sites,
            skipped_empty, skipped_duplicate, added)


def host_of(api):
    try:
        return (urllib.parse.urlsplit(api).netloc or "").lower() or "_"
    except ValueError:
        return "_"


# ---------------------------------------------------------------- 验活

def backoff(attempt):
    time.sleep(0.5 * (2 ** attempt) + random.uniform(0, 0.3))


def check_response(body):
    body = body.lstrip("\ufeff \r\n\t")
    if not body:
        return "EMPTY"
    if body.startswith("{") or body.startswith("["):
        try:
            obj = json.loads(body)
        except (json.JSONDecodeError, ValueError):
            return "INVALID_JSON"
        if isinstance(obj, dict) and ("list" in obj or "class" in obj):
            return "JSON"
        return "INVALID_JSON"
    if body.startswith("<"):
        # 先剥掉 XML/HTML 注释与声明，再判断是不是网页。
        # 很多源站返回 <!--数字--> <!DOCTYPE html> ...（Cloudflare 类挑战页或
        # 广告跳转页），只看前 256 字节会被注释头挡住，误判成 INVALID_XML。
        head = body[:2048]
        head = re.sub(r"<!--.*?-->", "", head, flags=re.S).lstrip()
        if head[:9].lower().startswith("<!doctype"):
            head = head[9:].lstrip()
        lowered = head[:512].lower()
        if lowered.startswith(("html", "<html")):
            return "HTML"
        if any(marker in lowered for marker in (
                "<title>", "<meta ", "<body", "</head>", "javascript")):
            return "HTML"
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            return "INVALID_XML"
        for node in root.iter():
            if isinstance(node.tag, str) and node.tag.split("}")[-1].lower() == "list":
                return "XML"
        return "INVALID_XML"
    return "UNKNOWN"


class ProbeResult:
    """一次探测的完整结果。

    与旧版（只返回 status 字符串）相比，多了两样东西：
      - layer：失败发生在哪一层（DNS / TCP / TLS / HTTP / FORBIDDEN / CONTENT），
        这样「握手 8 秒被超时杀掉」和「域名解析不了」不再是同一个红标签。
      - quality：返回内容的量（分类数、条目数），用于区分「能连上但空库」。

    ★ 判定契约（必须遵守，来自实测教训，见 经验记录.md）：
      网络层失败（DNS / TCP / TLS 超时、握手中断、连接重置）**永远不判「源已死」**。
      这些只说明「探测端到当前网络路径不通」，不代表源站没了 ——
      换网络（国内→境外、家宽→机房）、换时段、关代理都可能恢复。
      证书错误尤其如此：实测 MisaTV 日志里 5 个 network 失败全是「证书校验失败」，
      源本身完好，是本机代理导致的。

      真正能判死的只有两类：
        · HTTP 404/410  —— 端点确实不存在
        · 连续多轮失败且历史成功率极低 —— 见 DROP_STREAK 逻辑
      其余一律保留观察。
    """

    __slots__ = ("site", "status", "ms", "error", "layer", "classes", "items",
                 "attempts", "timeout_used", "four_k", "bytes", "kb_s")

    def __init__(self, site, status, ms=0, error="", layer="", classes=0,
                 items=0, attempts=1, timeout_used=TIMEOUT, four_k=None,
                 bytes=0):
        self.site = site
        self.status = status
        self.ms = ms
        self.error = error
        self.layer = layer
        self.classes = classes
        self.items = items
        self.attempts = attempts
        self.timeout_used = timeout_used
        self.four_k = four_k
        # 测速（零成本）：bytes 来自本次响应的实际字节数
        self.bytes = bytes
        self.kb_s = (bytes / 1024.0 / (ms / 1000.0)) if (bytes and ms) else 0.0

    @property
    def ok(self):
        return self.status in VALID_STATUSES


def has_playable(body):
    """条目里是否带播放链接（P1，借鉴 looomix 的 judgeItems）。

    返回 (有条目的数量, 带 http 链接的数量)。

    为什么需要：`?ac=list` 返回 20 条但条目里全是空标题、没有播放地址，
    壳里点进去一样是空白。只看「有没有 list 字段」会把这种源算成可用。
    """
    named = playable = 0
    stripped = body.lstrip("\ufeff \r\n\t")
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            obj = json.loads(stripped)
        except (json.JSONDecodeError, ValueError):
            return 0, 0
        rows = obj.get("list") if isinstance(obj, dict) else obj
        if not isinstance(rows, list):
            return 0, 0
        for it in rows:
            if not isinstance(it, dict):
                continue
            if str(it.get("vod_name") or "").strip():
                named += 1
            blob = " ".join(str(it.get(k) or "") for k in
                            ("vod_play_url", "vod_down_url", "vod_url"))
            if "http" in blob.lower():
                playable += 1
        return named, playable
    # XML：粗判 <dd> 或 <dl> 里是否有 http
    if stripped.startswith("<"):
        named = len(re.findall(r"<name>", stripped, re.I))
        playable = len(re.findall(r"<dd>\s*http", stripped, re.I))
        return named, playable
    return 0, 0


def parse_quality(body):
    """从 CMS JSON/XML 响应里抽出分类数与条目数。

    目的：`{"list":[]}` 也算通过验活，但那是个空库——
    壳里打开就是「暂无数据」。有了这两个数字才能区分。
    """
    classes = items = 0
    stripped = body.lstrip("\ufeff \r\n\t")
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            obj = json.loads(stripped)
        except (json.JSONDecodeError, ValueError):
            return 0, 0
        if isinstance(obj, dict):
            for key in ("class", "classes"):
                value = obj.get(key)
                if isinstance(value, list):
                    classes = max(classes, len(value))
            for key in ("list", "data"):
                value = obj.get(key)
                if isinstance(value, list):
                    items = max(items, len(value))
            # 有的源把分类塞在 class 字符串里："电影$电视剧"
            if not classes and isinstance(obj.get("class"), str):
                classes = len([x for x in obj["class"].split("$") if x.strip()])
        elif isinstance(obj, list):
            items = len(obj)
        return classes, items
    if stripped.startswith("<"):
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            return 0, 0
        for node in root.iter():
            tag = node.tag.split("}")[-1].lower() if isinstance(node.tag, str) else ""
            if tag == "ty":
                classes += 1
            elif tag in ("video", "videoitem"):
                items += 1
    return classes, items


# 4K 相关分类名关键字。注意「高清」太宽（大量源都有「高清资源」类），
# 这里只认真正指向 4K/2160/UHD 的。
FOUR_K_HINTS = ("4K", "2160", "UHD", "HDR")
FOUR_K_CN = ("超清", "蓝光4K", "原生4K")


def find_4k_categories(body):
    """从 CACMS 的 class 列表里找出 4K 相关分类。

    返回 [{"type_id": 62, "type_name": "4K电影"}]。
    只解析 JSON 的 class 数组；XML 源（<ty>）较少且格式不一，跳过。
    """
    stripped = body.lstrip("\ufeff \r\n\t")
    if not stripped.startswith("{"):
        return []
    try:
        obj = json.loads(stripped)
    except (json.JSONDecodeError, ValueError):
        return []
    if not isinstance(obj, dict):
        return []
    found = []
    for item in obj.get("class") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("type_name") or "")
        upper = name.upper()
        if any(h in upper for h in FOUR_K_HINTS) or any(k in name for k in FOUR_K_CN):
            found.append({"type_id": item.get("type_id"), "type_name": name})
    return found


def parse_items_4k(body):
    """统计一个分类页里真正带 4K 标记的条目数。

    判定依据：vod_remarks 里出现 4K/2160，或分类名本身含 4K
    （分类已经叫「4K电影」，则整页条目都算 4K 内容）。
    """
    stripped = body.lstrip("\ufeff \r\n\t")
    if not stripped.startswith("{"):
        return 0
    try:
        obj = json.loads(stripped)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(obj, dict):
        return 0
    count = 0
    for item in obj.get("list") or []:
        if not isinstance(item, dict):
            continue
        text = " ".join(str(item.get(k) or "") for k in
                        ("vod_remarks", "vod_name", "type_name", "vod_blurb")).upper()
        if any(h in text for h in FOUR_K_HINTS):
            count += 1
    return count


def probe_4k(site, url):
    """对单个源做 4K 内容检测。

    返回 None 表示该源没有 4K 分类；否则返回:
      {"categories": [...], "items_4k": N, "total_4k": N, "empty": bool}
    额外请求：1 次分类页 + 最多 3 次 4K 分类列表（取第一个非空即止）。
    """
    try:
        request = urllib.request.Request(url, headers=UA, method="GET")
        with net.open_direct(request, timeout=TIMEOUT) as response:
            body = response.read(MAX_RESPONSE_BYTES).decode("utf-8", errors="replace")
    except Exception:  # noqa: BLE001 - 4K 检测失败不影响主验活结论
        return None

    cats = find_4k_categories(body)
    if not cats:
        return None

    items_4k = 0
    total_4k = 0
    for cat in cats[:3]:
        tid = cat.get("type_id")
        if tid is None:
            continue
        try:
            cat_url = "%s&t=%s" % (url, urllib.parse.quote(str(tid)))
            request = urllib.request.Request(cat_url, headers=UA, method="GET")
            with net.open_direct(request, timeout=TIMEOUT) as response:
                cat_body = response.read(MAX_RESPONSE_BYTES).decode("utf-8", errors="replace")
            obj = json.loads(cat_body.lstrip("\ufeff \r\n\t"))
            page_items = obj.get("list") or []
            total_4k = max(total_4k, int(obj.get("total") or 0))
            # 分类本身叫 4K，则整页都算；否则按 remarks 过滤
            if any(h in str(cat.get("type_name") or "").upper() for h in FOUR_K_HINTS):
                items_4k += len(page_items)
            else:
                items_4k += parse_items_4k(cat_body)
            if items_4k > 0:
                break
        except Exception:  # noqa: BLE001
            continue

    return {
        "categories": cats,
        "items_4k": items_4k,
        "total_4k": total_4k,
        # 分类在但一条内容都没有 → 壳里点进去是空的，这是最该暴露的情况
        "empty": total_4k == 0,
    }


def classify_network_error(error):
    """把底层异常翻译成 (状态码, 层级, 人话)。

    注意 ssl.SSLEOFError / SSLError 的 args 是 (errno, message)，
    直接取 args[0] 会拿到整数 8，之前因此把错误信息显示成「其它网络错误（8）」。
    """
    if isinstance(error, socket.gaierror):
        return "DNS_ERROR", "DNS", "域名解析失败（DNS 无记录/被污染）"

    # SSL 类错误优先于字符串匹配：SSLEOFError 属于 ssl.SSLError 子类
    if isinstance(error, ssl.SSLEOFError):
        # 对照实验（2026-12-01，美国出口）表明：TLS_EOF 的域名绝大多数
        # 在境外同样解析不到，属于「域名已废 / 源站下线」，
        # 而不是被 TLS 层干扰。归类为 DEAD_DOMAIN 更利于决策。
        return "DEAD_DOMAIN", "TLS", "握手时对端关闭（多数为域名已废或源站下线）"
    if isinstance(error, ssl.SSLError):
        detail = str(error)
        if "CERTIFICATE" in detail.upper():
            return "TLS_CERT", "TLS", "证书链不完整或自签"
        return "TLS_ERROR", "TLS", "TLS 握手失败（%s）" % detail[:60]

    if isinstance(error, ConnectionResetError):
        return "TLS_RESET", "TLS", "连接被重置（中间设备或源站反爬）"
    if isinstance(error, ConnectionRefusedError):
        return "CONN_REFUSED", "TCP", "端口拒绝连接"
    if isinstance(error, ConnectionAbortedError):
        return "CONN_ABORTED", "TCP", "连接被本机/对端中止"
    if isinstance(error, TimeoutError) or isinstance(error, socket.timeout):
        return "TIMEOUT", "TCP", "连接超时"

    text = str(error).lower()
    if "getaddrinfo" in text or "name or service not known" in text:
        return "DNS_ERROR", "DNS", "域名解析失败（DNS 无记录/被污染）"
    if "reset" in text or "10054" in text:
        return "TLS_RESET", "TLS", "连接被重置（中间设备或源站反爬）"
    if "ssl" in text or "certificate" in text:
        return "TLS_ERROR", "TLS", "TLS/证书错误"
    if "refused" in text or "10061" in text:
        return "CONN_REFUSED", "TCP", "端口拒绝连接"
    if "unreachable" in text or "10051" in text or "10065" in text:
        return "CONN_UNREACHABLE", "TCP", "网络不可达"
    if "timed out" in text or "timeout" in text:
        return "TIMEOUT", "TCP", "连接超时（握手未完成）"
    if "disconnected" in text or "10053" in text:
        return "CONN_ABORTED", "TCP", "连接被对端中断"
    return "CONNECTION_ERROR", "NET", "其它网络错误"


def error_summary(error):
    """把任意异常变成简短可读字符串，避免把 errno 当消息。"""
    if isinstance(error, OSError) and error.args and isinstance(error.args[-1], str):
        return error.args[-1][:120]
    return (str(error) or type(error).__name__)[:120]


def is_cert_error(error):
    """判断是否属于「证书链不完整/自签」这类可降级重试的错误。

    实测：一批 CMS 源的证书链缺中间证书，Python 默认校验必然失败，
    但服务器本身是通的（TLS 握手能完成，只是证书不被信任）。
    这类源对壳来说完全可用，不该判死。
    """
    if isinstance(error, ssl.SSLCertVerificationError):
        return True
    if isinstance(error, ssl.SSLError):
        detail = str(error).upper()
        return ("CERTIFICATE_VERIFY_FAILED" in detail
                or "UNKNOWN_CA" in detail
                or "SELF-SIGNED" in detail
                or "CERTIFICATE" in detail and "VERIFY" in detail)
    if isinstance(error, urllib.error.URLError):
        reason = getattr(error, "reason", None)
        if reason is not None and reason is not error:
            return is_cert_error(reason)
    text = str(error).upper()
    return "CERTIFICATE_VERIFY_FAILED" in text


def _make_insecure_opener():
    """构造一个不校验证书的 urllib opener。

    只在一轮「证书校验失败」之后才使用，且仅用于取 CMS JSON，
    不涉及任何凭据传输，风险可控。
    """
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    handler = urllib.request.HTTPSHandler(context=ctx)
    return urllib.request.build_opener(handler)


def fetch_with_relaxed_tls(url, timeout):
    """降级重试：跳过证书校验再取一次。返回 (status, body_text, note)。"""
    opener = _make_insecure_opener()
    req = urllib.request.Request(url, headers=UA, method="GET")
    with opener.open(req, timeout=timeout) as response:
        status = getattr(response, "status", 200)
        body = response.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError("TOO_LARGE")
        charset = response.headers.get_content_charset() or "utf-8"
        return status, body.decode(charset, errors="replace"), "证书链不完整，已降级跳过校验"


def try_relaxed_once(site, url, timeout, started):
    """证书错误后的一次降级尝试。成功返回 ProbeResult，失败返回 None。"""
    try:
        status, text, note = fetch_with_relaxed_tls(url, timeout)
    except Exception:  # noqa: BLE001 - 降级失败就走原错误路径
        return None
    if status != 200:
        return None
    result = check_response(text)
    if result not in VALID_STATUSES:
        return None
    classes, items = parse_quality(text)
    four_k = probe_4k(site, url) if FOUR_K_SCAN else None
    ms = int((time.monotonic() - started) * 1000)
    return ProbeResult(site, result, ms, note, "CONTENT",
                       classes=classes, items=items,
                       attempts=2, timeout_used=timeout, four_k=four_k)


def probe(site):
    """探测单个源，返回 ProbeResult。

    与旧版的关键差异：
      1. 超时是「总预算」而不是「单次预算」。实测有些源 TCP 握手就要 8 秒，
         旧版 10s/次 × 2 次仍会被误判成不可用。
      2. **多形态尝试（P0-1）**：不同 CMS 认的 ac 参数不一样（list / detail /
         videolist），固定只发 ac=list 会把「活着但参数不同」的源误判失效。
         按 PROBE_VARIANTS 顺序试，任一形态通过即算可用。
      3. **双次确认才判死（P0-2）**：单个 404/5xx 通常是网关或 CDN 抖动，
         不该删源。同一失败类型出现 2 次才下结论（借鉴 looomix）。
      4. **连续网络失败就收手**：连续 2 个形态都是网络层失败，说明换参数
         也没用，把预算留给其他源。
    """
    api = site["api"]
    started = time.monotonic()
    try:
        parts = urllib.parse.urlsplit(api)
        if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
            return ProbeResult(site, "INVALID_URL", 0, "scheme/netloc 非法", "URL")
        targets = probe_urls(api)
    except (TypeError, ValueError) as error:
        return ProbeResult(site, "INVALID_URL", 0, str(error)[:160], "URL")

    elapsed = lambda: int((time.monotonic() - started) * 1000)  # noqa: E731
    attempts = 0
    best = None            # 目前最好的结果（ok 优先，其次按严重度）
    net_fails = 0          # 连续网络层失败次数
    notfound_hits = 0      # 404/410 出现次数
    server_hits = 0        # 5xx 出现次数

    for variant_i, url in enumerate(targets):
        if variant_i and net_fails >= 2:
            # 连续两个形态都网络层失败：换参数不会有用，收手
            break
        # 限流防护③（2026-12-03）：多形态变体只在「首个形态失败」时启用。
        # 首个形态（ac=list）成功就直接返回（上面 already 见效），失败才试
        # detail/videolist。同时：若首个形态明确是「主机应答但内容不对」
        # （HTML/INVALID_JSON 等 CONTENT 类），说明接口在但参数不认，值得再试；
        # 若首个形态是 404/410，也试一次确认。其余情况按原逻辑收手。
        if variant_i and VARIANT_FIRST_ONLY:
            first = best.status if best else ""
            if first not in LIMITED_STATUSES and first not in (
                    "HTTP_404", "HTTP_410", "TIMEOUT", "INVALID_JSON"):
                break
        # 请求级间隔（2026-12-03）：同一源的第二个及以后的形态请求之间也等待。
        # 原来 HOST_DELAY 只作用于「源与源之间」，同域名的多形态请求是紧密连续
        # 发出的 —— 「同域名串行」的规则没有覆盖到请求粒度。
        if variant_i and HOST_DELAY > 0:
            time.sleep(HOST_DELAY + random.uniform(0, HOST_DELAY))
        res = _probe_one_url(site, url, started, elapsed)
        attempts += res.attempts
        if res.ok:
            return res          # 任一形态通过即算可用
        # 统计失败类型，用于双次确认
        st = res.status or ""
        if st in ("HTTP_404", "HTTP_410"):
            notfound_hits += 1
        elif st.startswith("HTTP_5"):
            server_hits += 1
        if res.layer in ("DNS", "TCP", "TLS", "NET"):
            net_fails += 1
        else:
            net_fails = 0
        # 保留「最接近成功」的结果：ok > limited > 其它
        if best is None or _result_rank(res) > _result_rank(best):
            best = res

    if best is None:
        return ProbeResult(site, "CONNECTION_ERROR", elapsed(), "所有请求形态均失败", "NET")

    # 双次确认（P0-2）：只出现 1 次 404/5xx 时降级为 limited，不判死
    if best.status in ("HTTP_404", "HTTP_410") and notfound_hits < 2:
        best.status = "LIMITED_NOTFOUND"
        best.layer = "CONTENT"
        best.error = (best.error or "") + "（仅 1 次，疑似网关抖动，降级观察）"
    elif best.status and best.status.startswith("HTTP_5") and server_hits < 2:
        best.status = "LIMITED_SERVER"
        best.layer = "CONTENT"
        best.error = (best.error or "") + "（仅 1 次，疑似 CDN 抖动，降级观察）"
    best.attempts = attempts
    return best


def _result_rank(res):
    """结果严重度排序，数值越大越接近成功。用于在多个形态里挑最优。"""
    if res.ok:
        return 100
    st = res.status or ""
    if st in LIMITED_STATUSES:
        return 80
    if st.startswith("LIMITED_"):
        return 60
    if st in ("HTTP_403", "HTTP_429"):
        return 40          # 被拦/限流：源活着
    if st in ("HTTP_404", "HTTP_410"):
        return 30
    if st.startswith("HTTP_5"):
        return 20
    return 10              # 网络层失败：最不确定


def _probe_one_url(site, url, started, elapsed):
    """对单个候选地址做一次完整探测（含超时放宽重试）。"""
    last_error = ""
    attempts = 0
    # 超时档位：首次 TIMEOUT，之后放宽到 TIMEOUT_MAX
    timeouts = [TIMEOUT] + [TIMEOUT_MAX] * RETRIES
    seen_layers = []

    for attempt, timeout in enumerate(timeouts):
        attempts += 1
        try:
            request = urllib.request.Request(url, headers=UA, method="GET")
            with net.open_direct(request, timeout=timeout) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    result = "HTTP_%s" % status
                    if attempt < len(timeouts) - 1 and (status in (408, 425, 429)
                                                        or status >= 500):
                        seen_layers.append("HTTP")
                        backoff(attempt)
                        continue
                    return ProbeResult(site, result, elapsed(),
                                       "HTTP %s" % status,
                                       "FORBIDDEN" if status in (403, 429) else "HTTP",
                                       attempts=attempts, timeout_used=timeout)
                body = response.read(MAX_RESPONSE_BYTES + 1)
                if len(body) > MAX_RESPONSE_BYTES:
                    return ProbeResult(site, "TOO_LARGE", elapsed(),
                                       "响应超过 8MB", "CONTENT",
                                       attempts=attempts, timeout_used=timeout)
                charset = response.headers.get_content_charset() or "utf-8"
                text = body.decode(charset, errors="replace")
                result = check_response(text)
                classes, items = (0, 0)
                four_k = None
                if result in VALID_STATUSES:
                    classes, items = parse_quality(text)
                    # P1：条目级可用性检查。有列表但条目里没有播放链接，
                    # 壳里点进去一样是空白 —— 降级为 limited，不算真正可用。
                    named, playable = has_playable(text)
                    if items and playable == 0:
                        result = "NO_PLAYABLE"
                    # 4K 检测：只对验活通过的源做，且每源额外最多 4 个请求
                    if FOUR_K_SCAN and result in VALID_STATUSES:
                        four_k = probe_4k(site, url)
                # 测速（零成本）：复用这次请求的字节数与耗时
                elapsed_ms = elapsed()
                return ProbeResult(site, result, elapsed_ms, "", "CONTENT",
                                   classes=classes, items=items,
                                   attempts=attempts, timeout_used=timeout,
                                   four_k=four_k, bytes=len(body))

        except urllib.error.HTTPError as error:
            code = error.code
            last_error = "HTTP %s" % code
            if attempt < len(timeouts) - 1 and (code in (408, 425, 429) or code >= 500):
                seen_layers.append("HTTP")
                backoff(attempt)
                continue
            # 403/429 单独归为 FORBIDDEN：这是「被拦截/被限流」，
            # 不等于源站死掉 —— 换 UA、换 IP、等一会儿都可能恢复。
            # 和 404/410（端点确实不存在）必须分开，否则会误删好源。
            return ProbeResult(site, "HTTP_%s" % code, elapsed(),
                               last_error,
                               "FORBIDDEN" if code in (403, 429) else "HTTP",
                               attempts=attempts, timeout_used=timeout)

        except (socket.timeout, TimeoutError):
            last_error = "超时（%ss）" % timeout
            seen_layers.append("TCP")
            if attempt < len(timeouts) - 1:
                backoff(attempt)
                continue
            return ProbeResult(site, "TIMEOUT", elapsed(), last_error, "TCP",
                               attempts=attempts, timeout_used=timeout)

        except urllib.error.URLError as error:
            # URLError.reason 可能是异常对象，也可能是字符串；
            # ssl.SSLEOFError 的 args[0] 是 errno 整数，不能直接拿来当消息。
            reason = getattr(error, "reason", error)

            # 证书链不完整 -> 降级重试（实测可救回部分源）
            if is_cert_error(reason) and CERT_FALLBACK:
                relaxed = try_relaxed_once(site, url, timeout, started)
                if relaxed is not None:
                    return relaxed
                last_error = "证书错误（降级重试后仍失败）：%s" % error_summary(reason)
                return ProbeResult(site, "TLS_CERT", elapsed(), last_error, "TLS",
                                   attempts=attempts + 1, timeout_used=timeout)

            status_code, layer, human = classify_network_error(reason)
            last_error = "%s：%s" % (human, error_summary(reason))
            seen_layers.append(layer)
            if attempt < len(timeouts) - 1:
                backoff(attempt)
                continue
            return ProbeResult(site, status_code, elapsed(), last_error, layer,
                               attempts=attempts, timeout_used=timeout)

        except http.client.IncompleteRead:
            last_error = "响应不完整（连接中途断开）"
            seen_layers.append("HTTP")
            if attempt < len(timeouts) - 1:
                backoff(attempt)
                continue
            return ProbeResult(site, "INCOMPLETE_RESPONSE", elapsed(),
                               last_error, "HTTP",
                               attempts=attempts, timeout_used=timeout)

        except Exception as error:  # noqa: BLE001 - 单源异常不能中断整轮
            status_code, layer, human = classify_network_error(error)
            last_error = "%s：%s" % (human, error_summary(error))
            seen_layers.append(layer)
            if attempt < len(timeouts) - 1:
                backoff(attempt)
                continue
            return ProbeResult(site, status_code, elapsed(), last_error, layer,
                               attempts=attempts, timeout_used=timeout)

    return ProbeResult(site, "ERROR", elapsed(), last_error, "NET",
                       attempts=attempts)


def assign_group(api):
    """把源稳定地分到 A/B 两组（轮换验活用）。

    约束：**同一域名必须分到同一组**。
    否则一个域名下的多个源会分属两组，每轮都会收到请求，轮换就白做了。
    所以按「域名」做哈希，而不是按完整 URL。
    """
    try:
        host = (urllib.parse.urlsplit(str(api)).hostname or "").lower()
    except ValueError:
        host = str(api)
    if not host:
        host = str(api)
    return "A" if (zlib.crc32(host.encode("utf-8")) & 1) == 0 else "B"


def balanced_groups(sites, previous=None):
    """把源均衡分到 A/B 两组，同时保证同域名不拆开。

    纯哈希分组会让两组严重不均（实测 A 组 99 源 / B 组 83 源，
    且慢源分布不均），导致每轮耗时波动大。
    这里改为：
      1. 按域名聚类（同域名必须在同组）
      2. 每个域名簇按「历史耗时」估价，用贪心装入较少的一组
      3. 同估价时用域名哈希打散，保证结果稳定
    previous: {normalized_api: entry}，用来估每个域的耗时；没有则按 2000ms。
    """
    previous = previous or {}

    # 1) 按域名聚类
    by_host = defaultdict(list)
    for s in sites:
        by_host[host_of(s.get("api", ""))].append(s)

    # 2) 给每个域名簇估值（本轮历史耗时之和，失败源按 3000ms 估）
    scored = []
    for host, group in by_host.items():
        cost = 0
        for s in group:
            e = previous.get(normalize_api(s.get("api", ""))) or {}
            ms = e.get("ms")
            cost += int(ms) if ms else 3000
        tiebreak = zlib.crc32(host.encode("utf-8"))
        scored.append((cost, tiebreak, host, group))

    # 3) 贪心：大的先放，每次放进当前累计较小的一组
    scored.sort(key=lambda x: (-x[0], x[1]))
    buckets = {"A": [], "B": []}
    load = {"A": 0, "B": 0}
    for cost, tiebreak, host, group in scored:
        target = "A" if load["A"] <= load["B"] else "B"
        buckets[target].extend(group)
        load[target] += cost

    return buckets["A"], buckets["B"], load


def split_sites_by_group(sites, group, previous=None):
    """按均衡分组返回本轮要验活的源。"""
    a, b, _ = balanced_groups(sites, previous)
    return a if group == "A" else b


def _resolve_ip(host, timeout=3.0):
    """解析域名到 IP，失败返回 None。带缓存与超时保护。

    用途：IP 级去重。不同域名指向同一台服务器（同 IP）时，物理上仍是
    打同一台机器，只按域名分组会让 32/8 并发「穿透」到同一源站。
    DNS 解析本身也可能卡住（不受 socket timeout 约束），所以放守护线程。
    """
    if host in _IP_CACHE:
        return _IP_CACHE[host]
    import threading

    box = {}
    done = threading.Event()

    def _do():
        try:
            box["ip"] = socket.getaddrinfo(host, None, socket.AF_INET)[0][4][0]
        except Exception:  # noqa: BLE001 - 解析失败就退化为按域名分组
            box["ip"] = None
        finally:
            done.set()

    threading.Thread(target=_do, name="dns", daemon=True).start()
    done.wait(timeout)
    _IP_CACHE[host] = box.get("ip")
    return _IP_CACHE[host]


def probe_all(sites):
    """同域名（以及同 IP）串行、其余并行；返回值与 sites 顺序一一对应。"""
    # 2026-12-03 核验修复：空列表早退。
    # 增量模式下「没有新源」时 targets=[]，若直接往下走，
    # workers = max(1, min(HOST_CONCURRENCY, len(hosts)//3)) 里
    # len(hosts)//3 = 0 → min(8,0)=0 → max(1,0)=1，虽然不至于崩，
    # 但 ThreadPoolExecutor 空跑 + 无意义日志很误导。直接返回空。
    if not sites:
        print("[并发] 无待验活源，跳过", flush=True)
        return []
    if IP_DEDUP:
        # IP 级去重：把「不同域名但同一 IP」归到同一组串行处理。
        # 否则 api-a.com 与 api-b.com 指向同一台机器时会被并发打到。
        groups = defaultdict(list)
        for index, site in enumerate(sites):
            host = host_of(site["api"])
            ip = _resolve_ip(host)
            # 同 IP 的域名归并；解析失败的域名各自成组（退化为按域名分组）
            groups[("ip", ip) if ip else ("host", host)].append(index)
        buckets = dict(groups)
        merged = sum(1 for k in buckets if k[0] == "ip")
        if merged:
            print("[并发] IP 级去重：%d 个组按 IP 归并（同 IP 多域名串行）"
                  % merged, flush=True)
    else:
        buckets = defaultdict(list)
        for index, site in enumerate(sites):
            buckets[host_of(site["api"])].append(index)

    results = {}

    def run_host(indices):
        out = []
        for position, index in enumerate(indices):
            if position and HOST_DELAY > 0:
                time.sleep(HOST_DELAY + random.uniform(0, HOST_DELAY))
            out.append((index, probe(sites[index])))
        return out

    hosts = list(buckets.values())
    # 并发数只看域名数，不受 CPU 核数限制 —— 这是 IO 密集任务（等网络），
    # 不是 CPU 密集。
    # 2026-12-03 限流防护①：上限 32 -> HOST_CONCURRENCY（默认 8）。
    workers = max(1, min(HOST_CONCURRENCY, len(hosts)))
    total = len(sites)
    done = 0
    with cf.ThreadPoolExecutor(max_workers=workers) as executor:
        # 用 as_completed 而不是 map：map 按提交顺序返回结果，
        # 一个慢域名（比如等 10 秒超时）会挡住它后面所有已完成的结果，
        # 进度输出会长时间不动。as_completed 是「谁先完成谁先出」。
        futures = {executor.submit(run_host, idx): idx for idx in hosts}
        for fut in cf.as_completed(futures):
            for index, result in fut.result():
                results[index] = result
                done += 1
                tag = result.status
                if result.ok:
                    tag = "%s/%s" % (result.status, result.items)
                print("[%d/%d] %-36s %-14s %5dms %s" % (
                    done, total, sites[index]["name"][:36], tag, result.ms,
                    result.layer if not result.ok else ""))

    return [results.get(i) or ProbeResult(sites[i], "ERROR", 0, "未执行", "NET")
            for i in range(len(sites))]


# ---------------------------------------------------------------- 状态与产物

def load_blacklist():
    """读取 config/blacklist.json，返回 (被拉黑的 api 集合, 被拉黑的名称集合)。

    2026-12-03 新增（用户要求）：拉黑「播放内容与元数据不符」的源。

    ## 为什么需要黑名单

    有些源验活通过、分类正常、剧名正常，但**实际播放的内容是假的** ——
    实测猫眼系：分类 53 个正常、剧名《午夜规则》是真实的泰国剧，
    但 m3u8 端点按请求随机轮询，8 次里有 2 次返回 22 秒假片段，
    且这个假片段被所有剧集复用（用户看到「每部剧都播同一个成人内容」）。

    这类源无法靠现有的任何检测稳定拦截（轮询是随机的，单次测不到），
    只能人工判定后拉黑。

    ## 为什么按组拉黑

    同库的不同入口内容相同，只拉黑其中一个，另一个会顶上来 ——
    用户要求「重复的同源一起进」。所以 blacklist.json 里按组组织，
    members/apis 里的全部条目一起拉黑。

    返回 (apis: set[规范化api], names: set[str])
    """
    path = os.path.join(OUT_DIR, "blacklist.json")
    if not os.path.exists(path):
        return set(), set()
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return set(), set()
    apis, names = set(), set()
    for e in data.get("entries") or []:
        for a in e.get("apis") or []:
            apis.add(normalize_api(a))
        for n in e.get("members") or []:
            names.add(str(n).strip())
    return apis, names


def is_blacklisted(entry, apis, names):
    """判断源是否在黑名单里（按 api 或名称任一命中）。"""
    if not apis and not names:
        return False
    if normalize_api(entry.get("api", "")) in apis:
        return True
    return str(entry.get("name") or "").strip() in names


def load_previous_status():
    """读取上一轮跟踪快照：{key: {...}}，缺失时返回空。"""
    if not os.path.exists(STATUS_OUT):
        return {}
    try:
        with open(STATUS_OUT, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    previous = {}
    for item in (data.get("sites") or []):
        if not isinstance(item, dict):
            continue
        key = normalize_api(item.get("api"))
        if key:
            previous[key] = item
    return previous


def dedupe_by_library(sites):
    """按「同一片库」去重（2026-12-03，依据全量实测真值）。

    ## 为什么需要

    实测 68 个播放池源只有 **32 个独立片库**。同一库被多个前端收录时，
    配置里会出现「同一部片在 4 个源里重复刷屏」，而 TVBox 不做自动 failover，
    用户看到的就是一堆内容一样的站。

    实测库分组（config/library-truth.json，由 verify_duplicates.py 产出）：
      · 闪电/最大/丫丫/牛牛/鸭鸭  11 个前端 = 1 库
      · 金鹰/豪华/虎牙/光速/极速   9 个前端 = 1 库
      · 天涯系 5 个、非凡系 4 个 …

    ## 为什么不用内容指纹现算

    片名指纹会假分裂（同库不同排序判成两个，金鹰点播前 20 条只重合 2 条），
    分类名指纹会假合并（所有苹果 CMS 站模板雷同）。
    唯一可靠的判据是总量差<1% + 分类名一致 + **同一分类内**抽样交集≥80%，
    这正是 verify_duplicates.py 做的事，结果存进 library-truth.json。

    本函数只消费那份真值，不重复联网判定。

    返回 (去重后列表, 被合并数)
    """
    path = os.path.join(OUT_DIR, "library-truth.json")
    if not os.path.exists(path):
        return sites, 0
    try:
        with open(path, encoding="utf-8-sig") as f:
            truth = json.load(f)
    except (OSError, ValueError):
        return sites, 0

    # 2026-12-03 核验修复（问题 12）：真值过期检查。
    # library-truth.json 只在 verify_duplicates.py 跑过之后才更新。
    # 如果段一某次因时间不足跳过了同库校验，真值就是旧的 ——
    # 新源无法与旧库归并，配置里会重新出现重复。
    # 这里超过 TRUTH_MAX_DAYS 天就告警（由段一决定是否强制重跑）。
    try:
        at_txt = str(truth.get("at") or "")
        if at_txt:
            from datetime import datetime as _dt
            age_days = (_dt.now() - _dt.fromisoformat(at_txt)).days
            truth_max_days = int(os.environ.get("PROBE_TRUTH_MAX_DAYS", "7"))
            if age_days > truth_max_days:
                print("[库去重] ⚠ library-truth 已 %d 天未更新（阈值 %d 天），"
                      "建议重跑 verify_duplicates.py"
                      % (age_days, truth_max_days))
        # 2026-12-03 核验（问题 D）：更长期的强制全量复核。
        # --only-new 只比「新源 vs 旧库代表」，发现不了「两个旧源内容趋同」
        # （比如被同一上游收购、或同一模板换了片源）。
        # last_full_at 超过 PROBE_FULL_VERIFY_DAYS（默认 90 天）就告警，
        # 提示该跑一次不带 --only-new 的全量比对。
        full_txt = str(truth.get("last_full_at") or "")
        if full_txt:
            from datetime import datetime as _dt2
            full_age = (_dt2.now() - _dt2.fromisoformat(full_txt)).days
            full_max = int(os.environ.get("PROBE_FULL_VERIFY_DAYS", "90"))
            if full_age > full_max:
                print("[库去重] ⚠ 距上次全量同库比对已 %d 天（阈值 %d 天），"
                      "建议跑 verify_duplicates.py --all（不带 --only-new）"
                      % (full_age, full_max))
    except (ValueError, TypeError):
        pass

    # 建 api → 组代表 的映射（组内选第一个成员为代表）
    # 2026-12-03 修复：库分组里只有 name，但同一源的名称在 status 与
    # verify 结果里可能不一致（一个叫「艾旦」一个叫「艾旦 | 采集」），
    # 用名称匹配会漏掉大半。改为「组内所有成员的 name → 该组」，
    # 再按名称回查 API，两边都不匹配时才放弃。
    # 2026-12-03 核验修复：代表源不能按「名字最短」选。
    # 初版 `sorted(members, key=len)[0]` 只按名称长度挑代表，完全不看质量 ——
    # 组内「金鹰」(2 字) 会压过「金鹰资源┃采集」(7 字)，
    # 哪怕后者是流畅、前者是卡顿。
    # 现在：先建 name → group 索引，再按**实测播放质量**在组内选代表。
    name_to_group = {}
    for g in truth.get("groups") or []:
        members = [str(m) for m in (g.get("members") or [])]
        if len(members) < 2:
            continue
        gid = "|".join(sorted(members))
        for m in members:
            name_to_group[m] = gid

    if not name_to_group:
        return sites, 0

    # 读播放排名（决定组内代表的质量优先级）
    # 2026-12-03 核验（问题 15）：这是隐式依赖 —— 若 probe_sources.py 先于
    # build_play_rank.py 运行，存量 play-rank.json 是旧的，代表选择会基于过期数据。
    # 这里检测文件年龄，超过 2 天就告警（段一正常顺序是先 build 再 probe）。
    play_rank = {}
    try:
        pr_path = os.path.join(OUT_DIR, "play-rank.json")
        with open(pr_path, encoding="utf-8-sig") as f:
            for e in (json.load(f).get("sites") or []):
                play_rank[normalize_api(e.get("api", ""))] = e
        import os.path as _osp
        import time as _t
        age_h = (_t.time() - _osp.getmtime(pr_path)) / 3600.0
        if age_h > 48:
            print("[库去重] ⚠ play-rank.json 已 %.0f 小时未更新，"
                  "代表源选择可能基于过期数据" % age_h)
    except (OSError, ValueError):
        play_rank = {}
    PLAY_BETTER = {"流畅": 0, "偶卡": 1, "卡顿": 2, "卡": 3, "不能播": 4}
    STAB_BETTER = {"steady": 0, "jittery": 1, "volatile": 2}

    # 2026-12-04（豆包 53 修法 B/C）：**硬闸**。
    #
    # 背景：play-rank.json 是 11:19 生成的，那时播放层还没测完，
    # 用的是 extract_m3u8 逻辑，**把 HTML 播放页也当成能播**。
    # 实测 36 个不可播源被判「流畅/偶卡/卡顿」。
    #
    # 后果（豆包 53 第四节）：13 人组「光速/索尼/红牛/豪华/金鹰」里有 5 个是
    # html_player 被判「偶卡」，而真正可播的可能被判「卡顿」——
    #   html_player 偶卡(1) < 可播但卡顿(2)
    # **去重会保留一个播不了的源，把能播的删掉，比不去重更糟。**
    #
    # 所以这里不信 play-rank，直接按本轮 m3u8 实测结果压：
    # 不可播的一律返回 (9, 9, 9, 9, 99)，排到最后，不参与代表竞争。
    _BAD_VERDICTS = {"html_player", "html_junk", "dead_404", "dead_dns",
                     "dead_http", "dead_api"}
    _m3u8_verdict = {}
    try:
        _mp = os.path.join(OUT_DIR_ABS, "..", "data", "m3u8-tvbox-real-v2.json")
        if not os.path.exists(_mp):
            _mp = os.path.join(OUT_DIR_ABS, "m3u8-tvbox-real-v2.json")
        if os.path.exists(_mp):
            with open(_mp, encoding="utf-8") as _f:
                for _nm, _v in (json.load(_f).get("sources") or {}).items():
                    _k = normalize_api(_v.get("api", ""))
                    if _k:
                        _m3u8_verdict[_k] = _v.get("verdict")
    except (OSError, ValueError):
        _m3u8_verdict = {}

    def quality(s):
        """组内选代表的质量键：越小越好。

        顺序：流畅度 > 稳定性 > 本轮可用 > 条目多 > 名字短

        2026-12-04（豆包 53）：m3u8 实测不可播的源直接排到最后。
        """
        k = normalize_api(s.get("api", ""))
        # 硬闸：实测不可播 → 不参与代表竞争
        if _m3u8_verdict.get(k) in _BAD_VERDICTS:
            return (9, 9, 9, 9, 99)
        pe = play_rank.get(k) or {}
        return (
            PLAY_BETTER.get(pe.get("verdict"), 9),      # 播放判定
            STAB_BETTER.get(pe.get("stability"), 3),    # 稳定性
            0 if s.get("ok") else 1,                    # 本轮可用
            -(s.get("items") or 0),                     # 条目多
            len(str(s.get("name") or "")),              # 名字短
        )

    # 先分组，每组按质量排序，第一个就是代表
    by_group = defaultdict(list)
    for s in sites:
        gid = name_to_group.get(str(s.get("name") or ""))
        if gid:
            by_group[gid].append(s)

    rep_name_of = {}
    for gid, members in by_group.items():
        best = sorted(members, key=quality)[0]
        rep_name_of[gid] = best.get("api")

    kept, seen_rep, merged = [], set(), 0
    for s in sites:
        gid = name_to_group.get(str(s.get("name") or ""))
        if not gid:
            kept.append(s)          # 不在任何库组里 → 保留
            continue
        best_api = rep_name_of.get(gid)
        key = normalize_api(s.get("api", ""))
        if best_api and key != normalize_api(best_api):
            # 不是代表 → 合并掉（同一库只留质量最好的那条）
            merged += 1
            continue
        if gid in seen_rep:
            merged += 1
            continue
        seen_rep.add(gid)
        kept.append(s)
    return kept, merged


def dedupe_same_endpoint(sites):
    """去重「同域名 + 同路径」的源（P2）。

    注意只按域名去重是错的：同一域名下 /api.php/provide/vod/ 和
    /api.php/provide/vod/from/ikm3u8/ 是不同线路，都能用，砍掉会少线路。

    真正的重复是「域名 + 路径」完全相同，只是名称不同（上游多位作者
    收录同一后端时会产生这种冗余）。这里保留内容量更大、可用率更高的那个。
    """
    groups = defaultdict(list)
    for s in sites:
        try:
            p = urllib.parse.urlsplit(s["api"])
            key = ((p.hostname or "").lower(), p.path.rstrip("/").lower())
        except ValueError:
            key = (s["api"], "")
        groups[key].append(s)

    kept = []
    removed = 0
    for key, group in groups.items():
        if len(group) == 1:
            kept.append(group[0])
            continue
        # 排序：可用 > 条目多 > 名称短（名字短通常更"正宗"）
        best = sorted(group, key=lambda s: (
            not s.get("ok"),
            -(s.get("items") or 0),
            len(s.get("name") or ""),
        ))[0]
        kept.append(best)
        removed += len(group) - 1
    return kept, removed


def dedupe_by_fingerprint(status_sites):
    """按内容指纹去重镜像源（2026-12-03 v2，依据豆包实测）。

    问题：同一个后端换了不同入口，会被当成多个独立源。
    实测 138 个源里有 36 条是镜像（金鹰系 7 个、虎牙系 3 个、红牛/索尼各 2 个），
    实际只有约 100 个独立后端。不去重会：
      · 同一个后端被判多次，还可能出现互相矛盾的结论
      · 测试时间浪费 1/4

    指纹来源：category-probe.json 里缓存的分类列表 md5
    （同后端必然返回相同分类表）。没有缓存的源不参与归并。

    返回 (保留列表, 镜像映射 {api: 代表api}, 归并数)。
    """
    if not os.path.exists(CATEGORY_CACHE):
        return status_sites, {}, 0
    try:
        with open(CATEGORY_CACHE, encoding="utf-8-sig") as f:
            entries = json.load(f).get("entries") or []
    except (OSError, ValueError):
        return status_sites, {}, 0
    fp_of = {}
    for e in entries:
        cats = e.get("cats") or []
        if len(cats) < 5:       # 分类太少，指纹不可靠
            continue
        k = normalize_api(e.get("api", ""))
        if k:
            fp_of[k] = hashlib.md5(
                ("|".join(sorted(str(c) for c in cats))).encode("utf-8")
            ).hexdigest()
    if not fp_of:
        return status_sites, {}, 0

    groups = defaultdict(list)
    for s in status_sites:
        k = normalize_api(s.get("api", ""))
        fp = fp_of.get(k)
        if fp:
            groups[fp].append(s)

    mirror_of = {}
    merged = 0
    for fp, group in groups.items():
        if len(group) < 2:
            continue
        # 选代表：可用 > 条目多 > 名称短
        rep = sorted(group, key=lambda s: (
            not s.get("ok"),
            -(s.get("items") or 0),
            len(s.get("name") or ""),
        ))[0]
        rep_key = normalize_api(rep.get("api", ""))
        rep["mirror_count"] = len(group)
        for s in group:
            k = normalize_api(s.get("api", ""))
            if k != rep_key:
                mirror_of[k] = rep_key
                merged += 1
    if merged:
        print("[镜像归并] %d 个重复源归并到代表源（同内容指纹）" % merged)
    return status_sites, mirror_of, merged


def apply_mirror_marks(status):
    """按**同库真值**标记镜像源，并把判定结果同步给同库成员（就地修改 status）。

    ## 2026-12-03 核验（问题 32）：分组依据必须和 dedupe_by_library 一致

    初版用 `dedupe_by_fingerprint`（分类名列表 md5）分组，
    但 `dedupe_by_library` 用 library-truth.json（三层判据实测真值）。
    两套分组实测只有 2/26 组一致 —— **92% 的库组在分类指纹里被拆散**。

    后果：同一库的 A、B 两个源，在分类指纹里不同组 →
    这里的 adult_kind 同步不会作用于它们 → A 判 normal、B 判 adult →
    dedupe_by_library 在各自档位子集里选代表时互不可见 → **可能丢源**。

    现在统一到 library-truth.json：与配置分档用同一份真值，
    同库成员必定共享 adult_kind，跨档丢源的风险从根上消除。

    ⚠ 必须在 save_json(STATUS_OUT) 之前调用，否则 mirror_of 不会落盘。
    """
    sites = status.get("sites") or []
    if not sites:
        return 0
    by_api = {normalize_api(e.get("api", "")): e for e in sites}
    by_name = {str(e.get("name") or ""): e for e in sites}

    # 读 library-truth 分组（与 dedupe_by_library 同源）
    merged = 0
    try:
        lt_path = os.path.join(OUT_DIR, "library-truth.json")
        with open(lt_path, encoding="utf-8-sig") as f:
            truth = json.load(f)
    except (OSError, ValueError):
        truth = {}

    groups = [g for g in (truth.get("groups") or [])
              if len(g.get("members") or []) > 1]
    if not groups:
        # 没有真值时退化为分类指纹（保持旧行为）
        _, mirror_map, merged = dedupe_by_fingerprint(sites)
        for m, rep in mirror_map.items():
            src = by_api.get(rep) or {}
            dst = by_api.get(m)
            if dst and src.get("adult_kind"):
                dst["mirror_of"] = src.get("name") or ""
                dst["adult_kind"] = src["adult_kind"]
                dst["adult"] = bool(src.get("adult"))
        return merged

    def _quality(e):
        """组内选「代表」的质量键（越小越好）：可用 > 条目多 > 名字短。"""
        return (not e.get("ok"), -(e.get("items") or 0),
                len(str(e.get("name") or "")))

    for g in groups:
        members = [str(m) for m in g.get("members") or []]
        ents = [by_name[m] for m in members if m in by_name]
        if len(ents) < 2:
            continue
        rep = sorted(ents, key=_quality)[0]
        rep_kind = rep.get("adult_kind")
        for e in ents:
            if e is rep:
                continue
            e["mirror_of"] = rep.get("name") or ""
            merged += 1
            # 判定同步：整组统一到代表源的结论
            if rep_kind:
                e["adult_kind"] = rep_kind
                e["adult"] = bool(rep.get("adult"))
    return merged


# 成人源判定关键字（与 aggregate_sources.looks_adult 保持一致，并有补充）
ADULT_HINTS = (
    # 2026-12-03：NSFW 是最可靠的自标记，原表漏掉导致「白嫖 - NSFW」
    # 「桃花 - NSFW」等 5 个源被误判为普通源混进推荐档。
    "NSFW", "白嫖", "KXGAV", "MSNII",
    "AV-", "AV |", "AV|", "AV_", "AV资源", "ADULT", "18+", "🈲",
    "麻豆", "老色", "黄色", "色嗨", "性吧", "细胞采集", "番号", "成人",
    "抖阴", "色猫", "色狼", "色播", "情色", "艳照", "伦理片",
    # 黑料/吃瓜类：域名常以 heiliao / heiliaozyapi 命名，名称也可能看不出来
    "HEILIAO", "黑料", "黑色料理", "吃瓜",
    # 用户 2026-12-01 实测确认的成人源（名称看不出，须按域名 token 判）
    "HEIAPI", "DDAPI", "DOUAPI", "MADOUSE", "魔法",
    "SOUAV", "HSCK", "91AV", "91JP", "91MD", "JKUNZY", "DADIAPI",
    "SEXNGUON", "LOVEDAN", "SIWAZY", "VNZYZ", "XXAVS", "APIDANAIZI",
    "XINGBA", "SLAPIBF", "BWZYZ", "CKZY", "APILS", "APILJ", "SHAYUAPI",
    "JINGPINX", "NAIXXZY", "APIYUTU", "AOSIKAZY", "888DAV", "SEMAOZY",
    "MAOZYAPI", "APILYZY", "KKZY", "155API", "LBAPI", "FHAPI",
)


def looks_adult_local(name, api):
    """本地二次判定：聚合器可能漏标，这里再查一遍。"""
    text = (str(name or "") + " " + str(api or "")).upper()
    return any(h in text for h in ADULT_HINTS)


# ---------------------------------------------------------------- 分类级判定
# 2026-12-03：仅靠名称/域名关键字不够准。实测发现两类错误：
#   · 漏判：「新极品」「百花」「番茄」是明确的成人站，但名字看不出来；
#   · 误判：「艾旦」名字命中 LOVEDAN，实际有 29 个主流分类（电影/电视剧/综艺…），
#           只有 2 个成人分类，是综合影视站。
# 以接口返回的分类名为准最可靠。实测「伦理片」是正常影视类型
# （内容是《男与女》《恋爱的味道》这类韩片），不能算成人。
# 2026-12-03 重大修正：「伦理片」从主流分类移除。
# 实测 40 个含「伦理片」分类的源里，内容两极分化：
#   · 猫眼资源：韩国剧情片（男与女/恋爱的味道）—— 正常
#   · 速播/豪华/光速/红牛/金鹰/虎牙等约 30 个源：
#     《偷香窃欲》《单纯的小姨子，与姐夫的成长教育》—— 成人
# 分类名相同、内容完全不同，不能按名字一刀切。
# 「伦理片」现在作为触发内容抽检的信号，见 check_ethnic_category()。
# 2026-12-03 占比阈值（豆包 v2 建议）
# 三级分类占全部分类的比例达到该值才判「三级」
TRIPLE_RATIO = float(os.environ.get("PROBE_TRIPLE_RATIO", "0.25"))
# 成人+三级分类合计占比达到该值才判「成人」
ADULT_RATIO = float(os.environ.get("PROBE_ADULT_RATIO", "0.20"))
# 「伦理片」内容检查的触发阈值：成人分类占比低于此值的综合站不触发
# （实测艾旦 32 主流 / 9 成人 = 14%，若一刀切会误伤害 69 个综合站）
ETHNIC_MIN_RATIO = float(os.environ.get("PROBE_ETHNIC_RATIO", "0.10"))
# 成人分类内容命中率阈值（2026-12-03，依据豆包实测）：
# 定向抽成人分类的内容，片名命中成人词的比例达到此值即判成人。
# 分档参考豆包 09 文档 1.4：≥50% 硬核成人、25-50% 灰区保守归档。
ADULT_HIT_RATE = float(os.environ.get("PROBE_ADULT_HIT", "0.50"))

CAT_MAINSTREAM = (
    "电影", "电视剧", "连续剧", "综艺", "动漫", "动作片", "喜剧片", "爱情片",
    "科幻片", "恐怖片", "剧情片", "战争片", "国产剧", "欧美剧", "韩剧", "日剧",
    "港剧", "台剧", "泰剧", "纪录片", "记录片", "香港剧", "韩国剧", "美国剧",
    "惊悚片", "家庭片", "古装片", "历史片", "体育", "资讯", "公告", "头条",
    "动漫电影", "犯罪片", "动画电影", "日韩综艺", "港台综艺", "欧美综艺",
    "国产动漫", "港台剧", "日韩剧", "教程",
    # 2026-12-03 补：实测这些是镜像源的高频分类，缺失会导致 m=0 掉进未确定
    # AI漫剧 是红牛/金鹰/虎牙/巨量的第一大分类
    "AI漫剧", "漫剧", "短剧", "篮球", "足球", "台球", "体育赛事",
    "马泰剧", "影视解说", "斯诺克", "预告片",
)
# 三级片专属分类：2026-12-03 用户要求「三级片必须归入成人源」。
# 实测佐证（最大资源「港台三级」）：《玉蒲团之偷情宝鉴》《新金瓶梅》
# 《喜爱夜蒲》《偷情客》；日本伦理：《实录阿部定》《新任女教师之地狱》。
TRIPLE_CATS = (
    "三级", "伦理三级", "港台三级", "韩国三级", "日本三级", "国产三级",
    "经典三级", "三级电影", "三级片", "韩国伦理", "日本伦理", "西方伦理",
    "国产伦理", "香港伦理", "台湾伦理", "伦理",
)
CAT_ADULT = (
    "无码", "有码", "人妻", "自拍", "偷拍", "乱伦", "巨乳", "素人", "日本AV",
    "强奸", "SM", "口交", "颜射", "自慰", "嫩模", "人兽", "会所", "约炮", "FC2",
    "里番", "黑料", "传媒", "AI换脸", "变态", "深夜", "探花", "三区",
    "国产精品", "AV解说", "三级伦理", "福利视频",
    # 2026-12-03：成人站常见的分区命名（视频一区/二区/三区），
    # 实测「新极品」「番茄」等明确成人站都只有这类分类。
    "视频一区", "视频二区", "视频三区", "一区", "二区",
    "精品视频", "制服诱惑", "黑料网曝",
    # 2026-12-03 补（豆包 v2 建议）：
    # 伦理片 是最大漏网点 —— 它不在任何旧表里，导致整源被判成人
    # 擦边短剧 必须归成人（「擦边」即软色情，不能和「短剧」同档）
    "伦理片", "两性课堂", "写真热舞", "擦边短剧",
    "国产自拍", "主播", "网红", "福利",
)


def classify_by_category(cats):
    """按分类名判定。返回 (verdict, mainstream_n, adult_n)。

    verdict 取值（2026-12-03 四档结构）：
      "triple"  三级片分类占比高 → 三级档
      "adult"   成人分类占比高 → 成人档
      "normal"  主流分类占主体 → 普通档
      "unknown" 分类不足以判断 → 未确定档

    2026-12-03 v2 修订（依据豆包全量实测 138 源）：
      旧规则「出现任何三级分类就判三级」(t≥1) 太绝对 ——
      最大资源 59 个分类里混 5 个三级分类（占比 11.9%），却被整源归档三级，
      而它是 NBA + 港台综艺 + 韩剧的主力源。
      现改为按占比判定：
        r_risk = (成人分类 + 三级分类) / 分类总数
        r_risk ≥ 60%          → adult（整源成人）
        20% ≤ r_risk < 60%    → adult（偏混合，按严格口径仍归档成人）
        0 < r_risk < 20%      → normal（轻度混合，保留源，靠第2层内容检查兜底）
        r_risk = 0            → normal
      其中三级分类占比 ≥ 25% 时单独记为 triple。

    判定顺序：
      1. 三级分类占比 ≥ 25% → triple
      2. 风险分类占比 ≥ 20% → adult
      3. 有主流分类 → normal
      4. 其余 → unknown
    """
    cats = [str(x) for x in (cats or [])]
    if not cats:
        return "unknown", 0, 0
    n = len(cats)
    m = sum(1 for x in cats if any(k in x for k in CAT_MAINSTREAM))
    a = sum(1 for x in cats if any(k in x for k in CAT_ADULT))
    triple = [x for x in cats if any(k in x for k in TRIPLE_CATS)]
    t = len(triple)
    # 三级占比 ≥25% → 真正的三级站
    if t and t / n >= TRIPLE_RATIO:
        return "triple", m, max(a, t)
    # 风险分类（成人+三级）占比 → 成人/普通
    risk_ratio = (a + t) / n
    if risk_ratio >= ADULT_RATIO:
        return "adult", m, a + t
    if m >= 1:
        return "normal", m, a + t
    return "unknown", m, a + t


# 内容级判定词：出现在片名里才算成人（比分类名更实在）
# 2026-12-03 补充「小姨子/姐夫」：实测多数源的「伦理片」分类下是
# 《单纯的小姨子，与姐夫的成长教育》这类内容，靠这两个词才能与
# 猫眼资源的韩国剧情片（男与女/恋爱的味道）区分开。
CONTENT_ADULT = (
    "性爱", "做爱", "后门", "人妻", "儿媳", "公公", "偷情", "出轨", "淫", "骚",
    "肉体", "色情", "情色", "裸", "乳", "巨乳", "呻吟", "高潮", "插入", "口交",
    "自慰", "SM", "调教", "强奸", "轮奸", "乱伦", "母", "表姐", "熟女", "少妇",
    "嫩模", "无码", "有码", "AV", "痴女", "欲", "淫荡", "发情", "射精", "内射",
    "小姨子", "姐夫",
    # 2026-12-03 补充（豆包「巨量」实测）：日系写真/事务所作片。
    # 实测「写真热舞」分类下全是这类：《Yuna4 锁着的房间里的叹息–椎名由奈》
    # 《REBDB-262 赤城碧》《Kikka：粉红序幕 桃崎绮花》——中文成人词一个都不命中，
    # 但内容确属成人。日系片名特征：番号前缀 + 女优名 + 「～…～」抒情标题。
    "椎名", "赤木", "桃崎", "由奈", "绫月", "东条", "天川",
    "REBDB", "Sora2", "Yuna", "Kikka",
)


def classify_by_content(api, timeout=None):
    """按片名抽样判定是否成人。

    返回 True/False/None（None = 取不到，无法判断）。

    2026-12-03 补强：很多 CMS 不返回 class 列表（实测「清水源」class=null），
    但 ac=list 的首屏 list 里就有片名，足以判断内容性质。
    原来 class 为空就直接放弃，导致这类成人源只能落进「未确定」档。
    现在改为：
      1. 有 class → 取第一个分类的 videolist 片名
      2. 无 class → 直接用 ac=list 首屏的 list 片名
    """
    try:
        p = urllib.parse.urlsplit(api)
        q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
             if k.lower() not in ("ac", "t", "pg")]
        url = make_probe_url(api, ac="list")
        req = urllib.request.Request(url, headers=UA, method="GET")
        with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
            data = json.loads(r.read(3 * 1024 * 1024).decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(data, dict):
        return None

    classes = [x for x in (data.get("class") or []) if isinstance(x, dict)]
    d2 = None
    if classes:
        # 有分类：按第一个分类取片名（更聚焦）
        tid = classes[0].get("type_id")
        q += [("ac", "videolist"), ("t", str(tid)), ("pg", "1")]
        url2 = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                        urllib.parse.urlencode(q), ""))
        try:
            req2 = urllib.request.Request(url2, headers=UA, method="GET")
            with net.open_direct(req2, timeout=timeout or TIMEOUT) as r2:
                d2 = json.loads(r2.read(3 * 1024 * 1024).decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            d2 = None

    # 无分类，或按分类取失败：回退到 ac=list 首屏的 list
    if not isinstance(d2, dict) or not (d2.get("list") or []):
        d2 = data

    names = [str(x.get("vod_name") or "") for x in (d2.get("list") or [])][:10]
    if not names:
        return None
    hits = sum(1 for n in names if any(k in n for k in CONTENT_ADULT))
    # 片名里成人词占一半以上 → 判成人
    return hits >= max(3, len(names) // 2)


def check_ethnic_category(api, timeout=None):
    """定向检查「伦理片」分类的实际内容（2026-12-03 新增）。

    背景：实测 40 个含「伦理片」的源里，内容两极分化：
      · 猫眼资源：韩国剧情片（男与女/恋爱的味道）→ 正常
      · 速播/豪华/光速等约 30 个源：《偷香窃欲》《小姨子与姐夫》→ 成人
    分类名相同、内容完全不同，必须取实际片名判定。

    返回 "adult"（内容成人）/ "normal"（内容正常）/ None（取不到）。
    """
    try:
        url = make_probe_url(api, ac="list")
        req = urllib.request.Request(url, headers=UA, method="GET")
        with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
            data = json.loads(r.read(3 * 1024 * 1024).decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(data, dict):
        return None
    p = urllib.parse.urlsplit(api)
    base_q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
              if k.lower() not in ("ac", "t", "pg")]

    for cl in data.get("class") or []:
        if not isinstance(cl, dict):
            continue
        nm = str(cl.get("type_name") or "")
        if "伦理" not in nm:
            continue
        q = base_q + [("ac", "videolist"), ("t", str(cl.get("type_id"))), ("pg", "1")]
        u = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                     urllib.parse.urlencode(q), ""))
        try:
            req2 = urllib.request.Request(u, headers=UA, method="GET")
            with net.open_direct(req2, timeout=timeout or TIMEOUT) as r2:
                d2 = json.loads(r2.read(3 * 1024 * 1024).decode("utf-8", "replace"))
            names = [str(x.get("vod_name") or "")
                     for x in (d2.get("list") or [])][:8]
        except Exception:  # noqa: BLE001
            continue
        if not names:
            continue
        hits = sum(1 for n in names if any(k in n for k in CONTENT_ADULT))
        # 确证信号 A：片名直白命中成人词 ≥2 条 → 成人
        if hits >= 2:
            return "adult"
        # 确证信号 B（2026-12-03）：时长缺失率是艳情短视频站的典型特征。
        # 实测对比（各取 8 条）：
        #   猫眼（正常韩剧长片）：115/96/83/101… 全部有时长 → 缺失率 0%
        #   速播（艳情短视频）：6/8 为空，仅 2 条有"100分钟" → 缺失率 75%
        # 缺失率 ≥50% → 判成人（艳情短视频站不标注时长）。
        entries = (d2.get("list") or [])[:8]
        if len(entries) >= 4:
            durs = [str(x.get("vod_duration") or "") for x in entries]
            non_empty = sum(1 for d in durs
                            if d and any(ch.isdigit() for ch in d))
            missing_rate = 1 - non_empty / len(durs)
            if missing_rate >= 0.5:
                return "adult"
        # 其余：时长齐全（长片）→ 正常
        return "normal"
    return None


def check_adult_cats_content(api, timeout=None, sample_n=None, max_cats=None):
    """遍历源里**所有成人分类**做定向抽样，返回最高命中率（2026-12-03 新增）。

    为什么需要（豆包实测反证）：
      只看「成人分类占比」会漏判。实测「巨量」72 个分类里只有 4 个成人分类
      （占比 5.6%，低于 10% 阈值 → 判 normal），但定向抽那 4 个分类，
      内容命中率高达 65%（性爱娃娃/花与蛇/情陷夜巴黎）。
      「分类少 ≠ 内容干净」——必须实测内容。

    做法（照豆包 09 文档 1.3）：
      1. 对每个命中成人词表的分类，取其前 N 条片名
      2. rate = 命中成人词的条数 / 抽样条数
      3. 取所有成人分类里的 max_rate

    注意：分类必须按**名称**识别，不能用 type_id ——
    实测同一个「伦理片」，金鹰是 47、红牛是 21+50、光速是 51、虎牙是 49，
    type_id 在镜像间会漂移。

    返回 (max_rate, detail) ；取不到返回 (None, "")。
    """
    try:
        url = make_probe_url(api, ac="list")
        req = urllib.request.Request(url, headers=UA, method="GET")
        with net.open_direct(req, timeout=timeout or TIMEOUT) as r:
            data = json.loads(r.read(3 * 1024 * 1024).decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        return None, ""
    if not isinstance(data, dict):
        return None, ""

    all_cats = [c for c in (data.get("class") or []) if isinstance(c, dict)]
    # 按名称识别成人分类（含三级词表，因为三级片也属成人内容）
    adult_cats = []
    for cl in all_cats:
        nm = str(cl.get("type_name") or "")
        if not nm:
            continue
        if any(k in nm for k in CAT_ADULT) or any(k in nm for k in TRIPLE_CATS):
            adult_cats.append(cl)
    if not adult_cats:
        return 0.0, "无成人分类"

    n = sample_n if sample_n is not None else int(
        os.environ.get("PROBE_ADULT_SAMPLE", "20"))
    # 2026-12-03 核验：默认从 3 提到 5。
    # 源可能有 10+ 个成人分类，最脏的常在后几个（如「写真热舞」排在「伦理片」后面），
    # 只查前 3 个会漏检。每源多 2 次请求，代价可接受。
    limit = max_cats if max_cats is not None else int(
        os.environ.get("PROBE_ADULT_MAXCATS", "5"))
    p = urllib.parse.urlsplit(api)
    base_q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
              if k.lower() not in ("ac", "t", "pg")]

    best_rate, best_detail = 0.0, ""
    for cl in adult_cats[:limit]:
        nm = str(cl.get("type_name") or "")
        q = base_q + [("ac", "videolist"), ("t", str(cl.get("type_id"))),
                      ("pg", "1")]
        u = urllib.parse.urlunsplit((p.scheme, p.netloc, p.path,
                                     urllib.parse.urlencode(q), ""))
        try:
            req2 = urllib.request.Request(u, headers=UA, method="GET")
            with net.open_direct(req2, timeout=timeout or TIMEOUT) as r2:
                d2 = json.loads(r2.read(3 * 1024 * 1024).decode("utf-8", "replace"))
            entries = (d2.get("list") or [])[:n]
        except Exception:  # noqa: BLE001
            continue
        if not entries:
            continue
        names = [str(x.get("vod_name") or "") for x in entries]
        hits = sum(1 for x in names if any(k in x for k in CONTENT_ADULT))
        rate = hits / len(entries)
        if rate > best_rate:
            best_rate = rate
            best_detail = "%s 命中 %d/%d" % (nm, hits, len(entries))
    return best_rate, best_detail


def _parse_class_list(data):
    """从接口返回里抽取分类名列表。"""
    if not isinstance(data, dict):
        return []
    out = []
    for x in data.get("class") or []:
        if isinstance(x, dict):
            nm = x.get("type_name") or x.get("type_id")
            if nm is not None:
                out.append(str(nm))
    return out


def fetch_categories(api, timeout=None, retries=None):
    """拉取源的分类名列表。失败返回 None（区分「没有分类」与「取不到」）。

    2026-12-03 增强：原来只试一次 ac=list。
    实测大量源在 ac=list 下不返回 class（或响应超时），
    导致 40 个源恒为「未确定」，永远没有出路。
    现在按 PROBE_VARIANTS 依次尝试（list / videolist / detail），
    并允许整轮重试，任一形态拿到 class 即返回。
    """
    tries = retries if retries is not None else CAT_RETRIES
    last = None
    for attempt in range(max(1, tries)):
        # 第一轮试所有形态；重试只补 ac=list（最可能返回 class，
        # 避免对 40 个顽固源各发 3×2=6 次请求，实测一轮要 10 分钟以上）
        variants = PROBE_VARIANTS if attempt == 0 else (PROBE_VARIANTS[0],)
        for ac, extra in variants:
            try:
                url = make_probe_url(api, ac=ac, extra=extra)
                req = urllib.request.Request(url, headers=UA, method="GET")
                # DNS 卡住时 urlopen 的 timeout 不生效，用短超时 + 守护线程兜底
                import threading

                box = {}
                done = threading.Event()

                def _do():
                    try:
                        with net.open_direct(
                                req, timeout=min(timeout or TIMEOUT, 8)) as r:
                            box["data"] = json.loads(
                                r.read(3 * 1024 * 1024).decode("utf-8", "replace"))
                    except Exception:  # noqa: BLE001
                        pass
                    finally:
                        done.set()

                threading.Thread(target=_do, name="cat-fetch", daemon=True).start()
                if not done.wait(min(timeout or TIMEOUT, 10)):
                    continue
                data = box.get("data")
                cats = _parse_class_list(data)
                if cats:
                    return cats
                if last is None:
                    last = []
            except Exception:  # noqa: BLE001 - 换下一个形态
                continue
        if attempt < tries - 1 and HOST_DELAY > 0:
            time.sleep(HOST_DELAY + random.uniform(0, HOST_DELAY))
    return last


CATEGORY_CACHE = os.path.join(OUT_DIR, "category-probe.json")


def refine_adult_by_category(status):
    """用接口分类名复核 status 里每个源的 adult 标记（就地修改）。

    只在能取到分类时才改判；取不到分类的源保持原有判定不变。
    结果缓存到 config/category-probe.json，便于审计。
    """
    sites = status.get("sites") or []
    targets = [e for e in sites if e.get("effective") in ("available", "grace_kept")]
    if not targets:
        return 0
    print("[分类复核] 拉取 %d 个可用源的分类名…" % len(targets), flush=True)

    def one(e):
        api = e.get("api", "")
        cats = fetch_categories(api)
        verdict, m, a, how = "unknown", 0, 0, ""
        if cats:
            verdict, m, a = classify_by_category(cats)
            how = "分类"
        # 「伦理片」定向内容检查（2026-12-03 v2 修订）
        # 旧逻辑：只要源被判普通且含「伦理」分类，内容查到艳情就整源判成人。
        # 实测问题：69 个源因这条被整源归档成人，但它们的成人分类占比只有
        # 2-9 / 25-53 = 不到 10%，本质是综合影视站（如「艾旦」32 主流 / 9 成人）。
        # 豆包 v2 的正确做法是「排除该分类而非归档整源」，但 TVBox 壳不支持
        # 分类级排除（已核实 SourceBean 无此能力）。
        # 折中：只有成人分类占比接近阈值（≥10%）时才让伦理内容检查生效，
        # 占比极低的综合站保持普通档 —— 用户点到那 1 个分类的概率很小，
        # 而整源踢走会损失几十个正常分类。
        if (verdict == "normal" and cats and any("伦理" in x for x in cats)
                and len(cats) > 0 and (a + 1) / len(cats) >= ETHNIC_MIN_RATIO):
            eth = check_ethnic_category(api)
            if eth == "adult":
                verdict, how = "adult", "伦理内容"
        # 2026-12-03 新增（豆包实测反证）：「分类少 ≠ 内容干净」。
        # 巨量 72 个分类里仅 4 个成人分类（5.6%，低于阈值 → 判 normal），
        # 但定向抽那 4 个分类，命中率高达 65%。
        # 所以只要存在成人分类，就抽样实测内容；命中率 ≥50% 判成人。
        if verdict == "normal" and cats and a > 0 and a < 3:
            rate, detail = check_adult_cats_content(api)
            if rate is not None and rate >= ADULT_HIT_RATE:
                verdict, how = "adult", "内容命中%.0f%%（%s）" % (rate * 100, detail)
        # 分类判不了（或干脆取不到分类）：退回按片名抽样判定
        # 2026-12-03 严格口径：内容抽样「命中成人」是明确证据，可以判成人；
        # 但「没命中」不等于确认干净（只抽 10 条，可能恰好都是普通片），
        # 因此内容判普通时保持 unknown，不让它单独把源送进普通档。
        if verdict == "unknown":
            by_content = classify_by_content(api)
            if by_content is True:
                verdict, how = "adult", "内容"
        # 关键字证据优先于「内容判普通」：片名抽样只有 10 条，可能恰好没命中；
        # 而名字里写着 NSFW/黑料/麻豆 是明确无误的证据。
        if verdict == "normal" and looks_adult_local(e.get("name"), e.get("api")):
            verdict, how = "adult", "关键字"
        return e, cats, (verdict, m, a), how

    changed = []
    cache = []
    with cf.ThreadPoolExecutor(max_workers=CAT_WORKERS) as pool:
        for e, cats, res, how in pool.map(one, targets):
            verdict, m, a = res
            before = bool(e.get("adult"))
            # 2026-12-03 修复：关键字是「底线证据」，不能被 unknown 推翻。
            # 实测「白嫖 - NSFW」「黄AVZY - NSFW」「美少女 - NSFW」名字里
            # 明确带 NSFW，但分类抓取失败（cats=[]）→ unknown → adult=False，
            # 结果落进未确定档。这是错的：名字已构成明确证据。
            # 现在：只要名称/域名命中成人关键字，未知一律按成人处理。
            if verdict == "unknown" and looks_adult_local(e.get("name"), e.get("api")):
                verdict = "adult"
                how = "关键字"
            elif verdict == "unknown" and before:
                verdict = "adult"
                how = how or "keyword"
            # 四档归属写在 adult_kind 上：adult / triple / normal / unknown
            e["adult_kind"] = verdict
            # adult 布尔值兼容旧逻辑：三级与成人都是 True
            now = verdict in ("adult", "triple")
            cache.append({"name": e.get("name"), "api": e.get("api"),
                          "adult_before": before, "adult_after": now,
                          "kind": verdict, "cats": cats or [],
                          "judged_by": how, "mainstream": m, "adult_cats": a})
            if now != before:
                changed.append((e.get("name"), before, now, verdict, m, a, how))
                e["adult"] = now
                e["adult_source"] = how or "keyword"
            elif verdict in ("adult", "triple") and not e.get("adult_source"):
                e["adult_source"] = "keyword"
    try:
        save_json(CATEGORY_CACHE, {
            "at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "note": "按接口分类名的复核结果，供审计。",
            "entries": cache,
        })
    except OSError:
        pass
    if changed:
        print("[分类复核] 改判 %d 个：" % len(changed))
        for name, b, now, verdict, m, a, how in changed:
            print("    %-28s %s -> %s（%s：主流 %d / 成人 %d）"
                  % (str(name)[:28], "成人" if b else "普通",
                     "成人" if now else "普通", how or verdict, m, a))
    else:
        print("[分类复核] 无需改判")
    uncertain = sum(1 for c in cache if c.get("kind") == "unknown")
    if uncertain:
        print("[分类复核] 无法证实分类的源 %d 个 → 移入「未确定」档" % uncertain)
    return len(changed)


def build_status(updated, results, previous, grace_keys=None):
    """汇总本轮结果。

    grace_keys：被兜底保留（本轮失败、上轮可用）的源。
    旧版只在 tvbox-ok.json 里保留它们，status 里却写 ok:false——
    同一个源两处状态不一致，看久了必然困惑。这里用 effective 字段说明清楚：
      available   本轮实测通过
      grace_kept  本轮失败但按兜底策略保留在验活版里
      failed      本轮失败且未保留
    """
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8)))
    grace_keys = grace_keys or set()
    entries = []
    for item in results:
        site = item.site
        api = site.get("api", "")
        key = normalize_api(api)
        old = previous.get(key, {})
        ok = item.ok
        if ok:
            effective = "available"
        elif key in grace_keys:
            effective = "grace_kept"
        elif item.status in LIMITED_STATUSES:
            # limited：主机活着，但不是可用列表（反爬页/参数错/空结果/格式不符）。
            # 和 failed 分开：failed 是「明确拒绝或连不上」（404/410/连接失败），
            # limited 是「应答了但用不了」，换参数、换 UA、过段时间都可能恢复。
            # 参考 looomix/TVbox-Configs 的四档判定（ok/limited/down/off）。
            effective = "limited"
        else:
            effective = "failed"
        prev_ok_runs = int(old.get("ok_runs") or 0)
        prev_runs = int(old.get("runs") or 0)
        prev_streak_fail = int(old.get("fail_streak") or 0)
        entry = {
            "name": site.get("name") or api,
            "api": api,
            "group": site.get("group", ""),
            # 来源仓库（聚合器写入），用于追溯与按源统计可用率
            "source": site.get("source") or site.get("_source") or "",
            # 双重判定：聚合器标记 + 本地关键字复核（聚合器关键字表可能不全）
            "adult": bool(site.get("adult") or site.get("_adult")
                          or looks_adult_local(site.get("name"), api)),
            "status": item.status,
            "ok": ok,
            "effective": effective,
            "layer": item.layer,
            "ms": item.ms,
            "error": item.error,
            "runs": prev_runs + 1,
            "ok_runs": prev_ok_runs + (1 if ok else 0),
            # 历史健康度：成功次数 / 总次数
            "ok_rate": round((prev_ok_runs + (1 if ok else 0)) / (prev_runs + 1), 3),
            "fail_streak": 0 if ok else prev_streak_fail + 1,
            "last_ok": now.isoformat() if ok else old.get("last_ok", ""),
            "last_checked": now.isoformat(),
            "classes": item.classes,
            "items": item.items,
            "attempts": item.attempts,
            "timeout_used": item.timeout_used,
            # 测速（零成本复用验活请求）：响应体字节数与有效速率
            "bytes": getattr(item, "bytes", 0) or 0,
            "kb_s": round(getattr(item, "kb_s", 0.0) or 0.0, 1),
        }
        # 质量分级：供客户端优先选择
        #   tier: fast(<2s) / normal(2-5s) / slow(>5s)
        #   stability: steady(>=80%) / flaky(30-80%) / poor(<30%)
        if item.ms < 2000:
            entry["tier"] = "fast"
        elif item.ms < 5000:
            entry["tier"] = "normal"
        else:
            entry["tier"] = "slow"
        rate = entry["ok_rate"]
        if rate >= 0.8:
            entry["stability"] = "steady"
        elif rate >= 0.3:
            entry["stability"] = "flaky"
        else:
            entry["stability"] = "poor"
        if item.four_k is not None:
            # four_k 有两种来源：
            #   本轮实测 -> categories 是 [{type_id, type_name}, ...] 对象列表
            #   轮换沿用 -> 已从 status.json 读出，categories 是 ["名字", ...] 字符串列表
            # 两种都要兼容，否则轮换时这里会抛 'str' object has no attribute 'get'
            raw_cats = item.four_k.get("categories") or []
            cats = []
            for c in raw_cats:
                if isinstance(c, dict):
                    cats.append(c.get("type_name"))
                else:
                    cats.append(str(c))
            entry["four_k"] = {
                "categories": [c for c in cats if c],
                "items_4k": item.four_k.get("items_4k") or 0,
                "total_4k": item.four_k.get("total_4k") or 0,
                "empty": bool(item.four_k.get("empty")),
            }
        # 空库标记：能连上但没内容，壳里打开就是「暂无数据」
        if ok and item.items == 0:
            entry["empty"] = True
        entries.append(entry)

    ok_count = sum(1 for e in entries if e["ok"])
    grace_count = sum(1 for e in entries if e["effective"] == "grace_kept")
    limited_count = sum(1 for e in entries if e["effective"] == "limited")
    empty_count = sum(1 for e in entries if e.get("empty"))
    # 4K 汇总：有 4K 分类的源里，分类为空壳的有几个
    has_4k = [e for e in entries if e.get("four_k")]
    four_k_alive = [e for e in has_4k if not e["four_k"]["empty"]]
    four_k_empty = [e for e in has_4k if e["four_k"]["empty"]]
    four_k_total_items = sum(e["four_k"]["total_4k"] for e in four_k_alive)
    # 质量分层汇总（P1）
    tiers = defaultdict(int)
    stability = defaultdict(int)
    for e in entries:
        if e["ok"]:
            tiers[e.get("tier", "normal")] += 1
            stability[e.get("stability", "steady")] += 1
    # 失败按「哪一层断的」聚合，比一个 CONNECTION_ERROR 有意义得多
    layers = defaultdict(int)
    for e in entries:
        if not e["ok"]:
            layers[e["layer"] or "UNKNOWN"] += 1
    # 2026-12-03 三分记账（依据豆包 09 文档 2.4）：
    # 失败分三类，处置完全不同 ——
    #   net_blocked  网络层失败（DNS/连接/超时）：**不判死**，换网络大概率复活
    #   api_incompat 接口能连但结构不认（HTML/无 list/json.php 型）：修解析，不是源的错
    #   stream_fail  接口正常但取流失败（m3u8/分片拉不下）：重试，多为抖动
    NET_LAYERS = {"DNS", "CONN_REFUSED", "CONN_RESET", "TIMEOUT", "TLS",
                  "NET", "NETWORK", "SSL"}
    API_LAYERS = {"HTML", "INVALID_JSON", "EMPTY", "NO_PLAYABLE", "NOT_CMS",
                  "SCHEMA"}
    tri = defaultdict(int)
    for e in entries:
        if e["ok"]:
            continue
        lay = str(e["layer"] or "UNKNOWN").upper()
        if lay in NET_LAYERS:
            tri["net_blocked"] += 1
        elif lay in API_LAYERS or lay == "LIST":
            tri["api_incompat"] += 1
        elif lay in ("DETAIL", "M3U8", "SEGMENT", "STREAM"):
            tri["stream_fail"] += 1
        else:
            tri["other"] += 1
    return {
        "generated_at": now.isoformat(),
        "generated_at_text": now.strftime("%Y-%m-%d %H:%M:%S"),
        "upstream_updated": updated or "",
        "total": len(entries),
        "ok": ok_count,
        "failed": len(entries) - ok_count,
        "ok_rate": round(ok_count / len(entries), 4) if entries else 0,
        "grace_kept": grace_count,
        "limited": limited_count,
        "empty": empty_count,
        # 验活版实际可用源 = 实测通过 + 兜底保留
        "effective": ok_count + grace_count,
        "failure_layers": dict(sorted(layers.items(), key=lambda kv: -kv[1])),
        # 三分记账（2026-12-03）：net_blocked 不判死 / api_incompat 修解析 /
        # stream_fail 重试。只有 api_incompat 与源质量有关，其余多是环境问题。
        "failure_triage": dict(tri),
        "quality": {
            "latency": dict(tiers),          # fast / normal / slow
            "stability": dict(stability),     # steady / flaky / poor
        },
        "four_k": {
            "scanned": FOUR_K_SCAN,
            "sources_with_4k": len(has_4k),
            "sources_alive": len(four_k_alive),
            "sources_empty": len(four_k_empty),
            "total_items": four_k_total_items,
        },
        "note": "本机可达率：只代表从本机网络出口能否取到数据，不代表源站全球可用性",
        "sites": entries,
    }


def load_playback_state():
    """读取播放验证结果 {normalized_api: {ok, stage, reason}}。

    验活只看接口活没活；播放验证看「点开能不能播」。
    排序时把「确认能播」的源往前放，比单纯按接口速度更有意义。
    """
    path = os.path.join(os.path.dirname(STATUS_OUT), "playback-status.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    out = {}
    for r in data.get("results") or []:
        key = normalize_api(r.get("api"))
        if key:
            out[key] = r
    return out


def rank_sites(sites, activity=None):
    """按用户要求的规则排序（P1 排序）：

        前排：普通源，活跃的在前
        后排：成人源，同样活跃的在前

    「活跃」的衡量，优先级从高到低：
      1. 播放判定（流畅 > 偶卡 > 卡顿 > 未知）—— 来自 play-rank.json
      2. 本轮是否可用（可用的永远排在不可用前面）
      3. 历史可用率 ok_rate（连续多轮稳定的更靠前）
      4. 连续失败次数 fail_streak 少
      5. 响应快（ms 小）
      6. 内容多（items 多）

    注意：kb_s（接口传输速率）不再作为排序键 ——
    它测的是列表接口返回快慢，与视频能否流畅播放无关。

    activity: {normalized_api: entry}，来自 status.json，用于取历史指标。
    """
    activity = activity or {}
    # 播放判定（P1 排序优化）：本机 > 豆包 > 境外，由 build_play_rank.py 合并。
    # 之前排序完全没用播放数据，只用接口传输速率 kb_s —— 那是错配指标
    # （kb_s 测的是列表接口返回快慢，与视频能不能播无关）。
    play_map = {}
    play_path = os.path.join(OUT_DIR_ABS, "play-rank.json")
    if os.path.exists(play_path):
        try:
            with open(play_path, encoding="utf-8-sig") as f:
                for e in (json.load(f).get("sites") or []):
                    play_map[e.get("api")] = e
        except (OSError, ValueError):
            play_map = {}

    # 2026-12-03 用户要求：「本轮探测失败」的源降权，排在本轮流畅之后。
    # playback-sample.json 的 results 即本轮全量实测结果：
    #   · verdict 非空        → 本轮测过，按其判定排序
    #   · 有记录但 verdict 空  → 本轮探测失败（三关没过）
    #   · 无记录              → 本轮没测（成人/三级按口径跳过）
    round_map = {}
    pb_path = os.path.join(OUT_DIR_ABS, "playback-sample.json")
    if os.path.exists(pb_path):
        try:
            with open(pb_path, encoding="utf-8-sig") as f:
                for r in (json.load(f).get("results") or []):
                    k = normalize_api(r.get("api", ""))
                    if k:
                        round_map[k] = r.get("verdict") or ""
        except (OSError, ValueError):
            round_map = {}

    # 判定排序值：流畅0 可播1 偶卡2 卡顿3 未知4（未知排最后，优先用已验证能播的）
    # 2026-12-03：境外数据只作参考，不再作为排序依据。
    # 「境外通」与「未测过」同级(4)；「可播」= 只有境外数据，同样不享受前置优待。
    # 2026-12-03 用户要求普通档按流畅度排序，细化四档顺序：
    #   流畅(0) → 偶卡(1) → 卡顿(2) → 卡/不能播(3) → 可播/境外通(3.5) → 无数据(4)
    PLAY_RANK = {"流畅": 0, "偶卡": 1, "卡顿": 2, "卡": 3, "不能播": 3,
                 "可播": 3, "境外通": 3}

    # 稳定性排序（2026-12-03 P1）：同一判定档内，稳定的源排前面。
    # 依据 playback_probe 的 stability 字段（跨 3 部不同剧的码率波动）：
    #   steady   < 2 倍   → 0
    #   jittery  2-5 倍   → 1
    #   volatile ≥ 5 倍   → 2
    # 理由：实测「★电影天堂」三部剧码率差 7.2 倍，给它「卡顿」标签没错，
    # 但用户点这部剧流畅、点那部掉速 —— 这种源该排在同档稳定源之后。
    STAB_RANK = {"steady": 0, "jittery": 1, "volatile": 2}

    # 失败阶段降权（2026-12-04）：无播放判定的源按「卡在哪一关」再分粗细。
    # 实测全量 179 条记录里 45 条无判定，按 stage 分布：
    #   m3u8   30  ← 占比最大。详情能拿到播放地址，但 m3u8 本身 403/404
    #               （实测 api.apibdzy.com 系：list 200、detail 200 +
    #                335 个播放地址，但 m3u8 域名 b2.bdzybf22.com 一律 403，
    #                试过同域 Referer / 主站 Referer / 完整浏览器头全部无效，
    #                判定为需要签名或已失效 —— 无法通过请求头救回）
    #               → 用户点开就是「加载失败」，降权到底
    #   segment 9  ← 分片 404，同样点开失败
    #   list/detail 5 ← 接口层问题，可能只是瞬时抖动，轻微降权
    #   duration 1 ← 内容可疑（假播放地址）
    # 这些源本来 play_rank=4（无数据），与「本轮未测」同档；
    # 现在把「测了但失败」排到「没测过」之后，让真正未知的源优先被探索。
    STAGE_PENALTY = {
        "m3u8": 3, "segment": 3, "decode": 2, "aes_key": 2,
        "duration": 2, "rotation": 2,
        "list": 1, "detail": 1,
    }

    # 四档顺序（2026-12-03 用户指定）：普通 → 未确定 → 三级 → 成人
    # 成人内容始终排在普通之后；三级排在成人之前。
    KIND_ORDER = {"normal": 0, "unknown": 1, "triple": 2, "adult": 3}

    def key(site):
        api = normalize_api(site.get("api", ""))
        e = activity.get(api, {})
        # 优先用分类复核得出的 adult_kind；没有则按旧规则退化判断
        kind = e.get("adult_kind")
        if not kind:
            is_adult = (e.get("adult")
                        or site.get("adult")
                        or site.get("_adult")
                        or looks_adult_local(site.get("name"), api))
            kind = "adult" if is_adult else "normal"
        kind_rank = KIND_ORDER.get(kind, 1)
        ok = e.get("ok")
        ok_rank = 0 if ok else (1 if ok is False else 2)
        # 播放判定优先级：已验证能播的排最前，未知排最后
        pe = play_map.get(api)
        play_rank = PLAY_RANK.get(pe.get("verdict"), 4) if pe else 4
        # 稳定性：同判定档内，steady 排在 volatile 之前（P1，2026-12-03）
        stab_rank = STAB_RANK.get(pe.get("stability"), 0) if pe else 0
        # 失败阶段降权（2026-12-04）：测了但卡在 m3u8/segment 的源排到
        # 「完全没测过」的源之后 —— 前者已知不可用，后者只是未知。
        stage_penalty = STAGE_PENALTY.get(str((pe or {}).get("stage") or ""), 0)
        # 本轮实测状态（2026-12-03 用户要求「本轮探测失败降权，紧随本轮流畅之后」）：
        #   0 = 本轮实测通过（有 verdict）
        #   1 = 本轮探测失败（有记录但无 verdict）—— 排在本轮通过的源之后
        #   2 = 本轮未测（无记录，如成人/三级按口径跳过）
        if api in round_map:
            fresh_rank = 0 if round_map[api] else 1
        else:
            fresh_rank = 2
        return (
            kind_rank,                                    # ★ 普通(0) → 未确定(1) → 三级(2) → 成人(3)
            fresh_rank,                                   # ★ 本轮通过 → 本轮失败 → 本轮未测
            play_rank,                                    # 流畅 > 偶卡 > 卡顿 > 卡
            stab_rank,                                    # ★ 稳定 > 抖动 > 剧烈波动（同档内）
            stage_penalty,                                # ★ 卡在 m3u8/分片 的排到「没测过」之后
            ok_rank,                                      # 本轮可用优先
            -(e.get("ok_rate") or 0),                     # 历史可用率高优先
            int(e.get("fail_streak") or 0),               # 连续失败少优先
            int(e.get("ms") or 99999),                    # 响应快优先
            -(e.get("items") or 0),                       # 条目多优先
            # kb_s 不再作为主排序键：它测的是接口传输速率，不是视频播放速度
            str(site.get("name") or ""),                  # 最后按名字稳定排序
        )

    return sorted(sites, key=key)


# 壳配置里只允许出现这些字段。其它（_source/_adult 等内部标记、
# 以及聚合阶段残留的 hot/first/source/adult）一律不写出去：
# 部分影视壳对未知字段做严格校验，多余字段会导致整份配置加载失败。
SHELL_SITE_FIELDS = ("key", "name", "type", "api", "searchable",
                     "quickSearch", "filterable", "ext", "group")
# 附加的可选字段（检测到才写，没有就不写，保证壳能正常解析）
SHELL_EXTRA_FIELDS = ("orientation", "resolution")


def load_net_conditions():
    """读源的使用条件标注（2026-12-04，用户要求）。

    ## 为什么需要

    实测发现 6 个源在国内直连 + 默认 TVBox 配置下**用不了**，但源本身是活的：

    | 类别 | 数量 | 用户需要做什么 |
    |---|---|---|
    | 需代理 | 3 | 走代理/VPN（SNI 阻断 + DNS 污染双重封锁）|
    | 需改 UA | 2 | 把客户端全局 UA 改成 Mozilla（CF challenge 只拦 okhttp）|
    | 需 IP 绑定 | 1 | 用 DoH 查到的真实 IP + Host 头 |

    **用户要求：不另起档，直接在现有资料里标注。**

    所以这里给源名加前缀标记，让用户在播放失败时能立刻知道原因：
      [需代理]  [需改UA]  [需IP绑定]

    ## 数据来源

    data/fail-classify.json（由实测生成，含 net_reason / ua_ok / ip_direct_ok）

    注意：这个文件在 data/ 不在 config/ —— 它是探测过程的产物，不是配置。
    """
    # OUT_DIR 是 "config"（相对路径），fail-classify 在 data/ 下
    path = os.path.join(os.path.dirname(OUT_DIR_ABS), "data",
                        "fail-classify.json")
    if not os.path.exists(path):
        # 退化：尝试相对当前工作目录
        path = os.path.join("data", "fail-classify.json")
    if not os.path.exists(path):
        return {}
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                nm = str(r.get("name") or "")
                if not nm:
                    continue
                # 2026-12-04（豆包 33 第一节 + 用户决定）：
                # **所有需要额外网络条件的源统一标 [需代理]**。
                #
                # 原来把 ip_direct_ok 单列成 [需IP绑定]，但豆包指出
                # TVBox 写 IP 时 SNI 会跟随 URL host → 证书不匹配；
                # 站点配置也没有 Host/SNI/resolve 字段。实测三种方式全失败。
                # 所以 IP 绑定对用户不可用，本质也是「需代理」。
                #
                # 用户决定：不做反代，输出时标记需代理即可。
                #
                # ⚠ 优先级很重要（2026-12-04 修）：
                # ua_ok 必须**先判**，因为那 2 个源换 UA 就能直连用，
                # 不需要代理。如果先判 proxy_ok，会把它们误标成 [需代理]，
                # 让用户以为必须挂 VPN 才能用 —— 这是误导。
                if r.get("ua_ok") is True and r.get("dns_polluted") is not True:
                    # 只是 CF challenge，换全局 UA 就能直连
                    out[nm] = ("[需改UA]",
                               "CF challenge 只拦 okhttp，需改全局 UA")
                elif r.get("proxy_ok") is True:
                    # 细分原因只写进 info，标记统一用 [需代理]
                    if r.get("ip_direct_ok") is True:
                        why = "域名被 DNS 污染（IP 绑定对 TVBox 不可用），需走代理"
                    elif r.get("dns_polluted") is True:
                        why = "DNS 污染 + SNI 阻断，需走代理"
                    elif r.get("sni_blocked") is True:
                        why = "SNI 阻断，需走代理"
                    else:
                        why = "直连被阻断，需走代理"
                    out[nm] = ("[需代理]", why)
    except OSError:
        return {}
    return out


def build(sites, name, activity=None):
    ordered = rank_sites(sites, activity)
    net_cond = load_net_conditions()
    clean = []
    # 读分辨率/方向映射（由 detect_resolution.py 累积生成，缺失时不影响）
    res_map = {}
    res_path = os.path.join(OUT_DIR, "resolution-map.json")
    if os.path.exists(res_path):
        try:
            with open(res_path, encoding="utf-8-sig") as f:
                for e in (json.load(f).get("entries") or []):
                    if e.get("orientation"):
                        res_map[e.get("api")] = e
        except (OSError, ValueError):
            res_map = {}
    for index, s in enumerate(ordered, 1):
        item = {k: s[k] for k in SHELL_SITE_FIELDS if k in s}
        # key 重新编号，保证与最终顺序一致（部分壳按 key 排序渲染）
        item["key"] = "c%03d" % index
        # 兜底默认值，缺字段的壳可能不显示
        item.setdefault("type", 1)
        item.setdefault("searchable", 1)
        item.setdefault("quickSearch", 1)
        item.setdefault("filterable", 1)
        item.setdefault("ext", "")
        item.setdefault("group", "")
        # 附加方向/分辨率标记（只在检测到时写）
        r = res_map.get(s.get("api"))
        if r:
            item["orientation"] = r["orientation"]
            if r.get("max_w") and r.get("max_h"):
                item["resolution"] = "%dx%d" % (r["max_w"], r["max_h"])
        # 2026-12-04（用户要求）：给「需要额外条件才能用」的源加名称标记。
        # 不另起档，就在现有配置里标注，用户点开播不了时能立刻知道原因。
        cond = net_cond.get(str(s.get("name") or ""))
        if cond:
            mark, why = cond
            nm = str(item.get("name") or "")
            if not nm.startswith(mark):
                item["name"] = mark + nm
            # TVBox 会忽略 info，但生成器/排查工具能看到原因
            item["info"] = why
        clean.append(item)
    return {"name": name, "spider": "", "wallpaper": "",
            "sites": clean, "lives": [], "parses": [], "flags": FLAGS}


def save_json(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(temp_path, path)


def md_cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def save_links(status, results, previously_ok):
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=8)))
    entries = status["sites"]
    ok_entries = [e for e in entries if e["ok"]]
    grace_entries = [e for e in entries if e["effective"] == "grace_kept"]
    failed_entries = [e for e in entries if e["effective"] == "failed"]
    base = "https://cdn.jsdelivr.net/gh/%s@%s" % (REPO, BRANCH)
    raw = "https://raw.githubusercontent.com/%s/%s" % (REPO, BRANCH)
    fence = "```"

    lines = [
        "# TVBox 配置地址（自动生成）",
        "",
        "生成时间：%s (UTC+8)　上游数据更新：%s" % (
            now.strftime("%Y-%m-%d %H:%M"), status["upstream_updated"] or "未知"),
        "",
        "> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，",
        "> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。",
        "",
        "源数量：去重后共 **%d** 个，本轮实测通过 **%d** 个，兜底保留 **%d** 个，"
        "不可用 **%d** 个。验活版合计 **%d** 个（**%.1f%%**）。" % (
            status["total"], status["ok"], status["grace_kept"],
            len(failed_entries), status["effective"],
            status["effective"] * 100.0 / status["total"] if status["total"] else 0),
        "",
    ]
    if status["failure_layers"]:
        lines.append("失败分层：" + "　".join(
            "`%s` %d" % kv for kv in status["failure_layers"].items()))
        lines.append("")
    tri = status.get("failure_triage") or {}
    if tri:
        # 三分记账：net_blocked 换网络可复活，不算源死；api_incompat 需修解析
        lines.append("失败归类：" + "　".join(
            "%s %d" % kv for kv in sorted(tri.items(), key=lambda kv: -kv[1])))
        lines.append("")
        lines.append("> `net_blocked` 是网络层失败（DNS/连接/超时），换网络大概率复活，"
                     "不计入源质量；`api_incompat` 是接口结构不兼容，需修解析；"
                     "`stream_fail` 多为抖动，重试可恢复。")
        lines.append("")

    lines.extend([
        "## 推荐：验活版",
        "",
        fence, base + "/config/tvbox-ok.json", fence,
        "",
    ])

    # 接口一致性状态（由 check_endpoints.py 上一轮写入）
    ep_path = os.path.join(os.path.dirname(STATUS_OUT), "endpoint-health.json")
    if os.path.exists(ep_path):
        try:
            with open(ep_path, encoding="utf-8-sig") as f:
                ep = json.load(f)
            lines.append("> 接口体检（%s）：%s" % (
                ep.get("checked_at", ""), ep.get("summary", "")))
            lines.append(">")
            for e in ep.get("endpoints") or []:
                mark = "✅" if e.get("match") else ("❌" if not e.get("ok") else "⚠️")
                detail = ("%d 站" % e["sites"]) if e.get("sites") is not None else e.get("error", "")
                lines.append("> - %s `%s`：%s" % (mark, e.get("endpoint"), detail))
            lines.append("")
        except (OSError, ValueError):
            pass

    lines.extend([
        "## 全量版（仅含验活通过的源，不分普通/成人/三级）",
        "",
        fence, base + "/config/tvbox-ok.json", fence,
        "",
        "## 跟踪快照（机器可读）",
        "",
        fence, base + "/config/status.json", fence,
        "",
        "## GitHub 原始直链（备用）",
        "",
        fence, raw + "/config/tvbox-ok.json", fence,
        "",
        "## 更新与验活说明",
        "",
        "- 每天 1 次（北京 01:00）在本机同步上游并验活，结果推送到本仓库；"
        "轮换模式下每轮测一半源，24 小时覆盖全量两遍。",
        "- 验活口径：请求接口 `?ac=list`，解析出 CMS JSON（含 list/class）或 XML（含 list 节点）才算通过。",
        "- 同一 API 只测一次；同一域名的源串行探测，避免触发源站限速。",
        "- 自适应超时：首次 %ds，超时类失败再放宽到 %ds 重试——慢但能用的源不再被误杀。" % (
            TIMEOUT, TIMEOUT_MAX),
        "- 失败按层记录（DNS / TCP / TLS / HTTP / FORBIDDEN / CONTENT），区分「域名没了」「握手被重置」「网页拦截」「被限流」。",
        "- **403/429 单列为 `FORBIDDEN`**：这是被拦截或被限流，换 UA、换 IP、等一会儿都可能恢复，"
        "不等于源站死掉 —— 和 404/410（端点确实不存在）分开记。",
        "- **网络层失败永不判死**：DNS / TCP / TLS 超时、握手中断、连接重置只说明"
        "「探测端到当前网络路径不通」，换网络或换时段可能恢复。证书错误尤其如此（多为本机代理导致）。",
        "- 兜底只针对临时性失败（超时/重置/5xx）；DNS 失败、端口拒连、4xx 属确定性死亡，不保留。",
        "- **排序规则**：前排普通源、后排另一类源；各自内部按 "
        "**播放判定（流畅 > 偶卡 > 卡顿 > 未知）> 本轮可用 > 历史可用率 > 连续失败少 > 响应快 > 内容量** 排列。",
        "- **本清单列的是去重前的全量可用源**；配置里已按「同域名 + 同路径」去重"
        "（上游多位作者常收录同一后端），所以条目数会少于本清单，且个别源的名称与配置不同。",
        "",
        "## 本轮实测可用源（%d）" % len(ok_entries),
        "",
        "| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |",
        "|---|---|---|---|---|---|---|",
    ])
    for index, entry in enumerate(
            sorted(ok_entries, key=lambda e: (-(e.get("items") or 0), e["ok_rate"])), 1):
        api = str(entry["api"]).replace("|", "%7C")
        lines.append("| %d | %s | `%s` | %dms | %d | %d | %.0f%% |" % (
            index, md_cell(entry["name"]), api, entry["ms"],
            entry.get("classes") or 0, entry.get("items") or 0, entry["ok_rate"] * 100))

    # 空库源：能连上但 list 为空，壳里打开就是「暂无数据」
    empty = [e for e in ok_entries if e.get("empty")]
    if empty:
        lines.extend(["", "### 空库源（%d）：能连上但无内容，壳里会显示「暂无数据」" % len(empty), ""])
        for e in empty:
            lines.append("- %s `%s`" % (e["name"], str(e["api"]).replace("|", "%7C")))

    # ---- 4K 内容（A 方案：分类层面能查到多少 4K 内容）
    fk = status.get("four_k") or {}
    if fk.get("scanned"):
        alive = sorted([e for e in ok_entries if e.get("four_k") and not e["four_k"]["empty"]],
                       key=lambda x: -x["four_k"]["total_4k"])
        shells = [e for e in ok_entries if e.get("four_k") and e["four_k"]["empty"]]
        lines.extend([
            "", "## 4K 内容（%d 个源有 4K 分类，其中 %d 个有货）" % (
                fk.get("sources_with_4k", 0), fk.get("sources_alive", 0)),
            "",
            "> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。",
            "> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。",
            ""])
        if alive:
            lines.extend(["| 源 | 4K 分类 | 该类条目数 | 备注 |", "|---|---|---|---|"])
            for e in alive:
                info = e["four_k"]
                labels = "、".join(info["categories"][:3])
                lines.append("| %s | %s | %d | `%s` |" % (
                    md_cell(e["name"]), md_cell(labels), info["total_4k"],
                    str(e["api"]).replace("|", "%7C")))
        else:
            lines.append("- 无：所有有 4K 分类的源目前都是空壳，或没有源提供 4K 分类。")
        if shells:
            lines.extend(["", "### 4K 空壳源（%d）：有分类但无内容" % len(shells), ""])
            for e in shells:
                labels = "、".join(e["four_k"]["categories"][:3])
                lines.append("- %s（%s）" % (md_cell(e["name"]), md_cell(labels)))

    if grace_entries:
        lines.extend([
            "", "## 兜底保留（%d）：本轮失败但上轮可用，暂留在验活版" % len(grace_entries),
            "", "| 名称 | API | 本轮结果 | 连续失败 |", "|---|---|---|---|"])
        for e in sorted(grace_entries, key=lambda x: -(x.get("ok_rate") or 0)):
            lines.append("| %s | `%s` | %s | %d |" % (
                md_cell(e["name"]), str(e["api"]).replace("|", "%7C"),
                e["status"], e["fail_streak"]))

    # 失败升级：连续失败 >= 3 次且历史可用率低，视为建议剔除
    drop = [e for e in entries
            if e["effective"] == "failed" and e["fail_streak"] >= 3 and e["ok_rate"] < 0.3]
    if drop:
        lines.extend(["", "## 建议剔除（%d）：连续失败 ≥3 次且历史可用率 <30%%" % len(drop), ""])
        # 输出全部（原先只取前 20 条，标题却写总数，条目与数字对不上）
        for e in sorted(drop, key=lambda x: (-x["fail_streak"], x["name"])):
            lines.append("- **%s**（连续失败 %d 次，历史可用率 %.0f%%，%s） `%s`" % (
                e["name"], e["fail_streak"], e["ok_rate"] * 100, e["status"],
                str(e["api"]).replace("|", "%7C")))

    lines.extend(["", "## 本轮未通过验活（%d）" % len(failed_entries), "",
                  "| 源 | 结果 | 层级 | 原因 |", "|---|---|---|---|"])
    if failed_entries:
        for e in failed_entries:
            lines.append("| %s | %s | %s | %s |" % (
                md_cell(e["name"]), e["status"], e.get("layer") or "-",
                md_cell(e["error"] or "-")))
    else:
        lines.append("| 无 | - | - | - |")

    now_ok = {normalize_api(e["api"]) for e in ok_entries}
    newly_ok = [e for e in ok_entries if normalize_api(e["api"]) not in previously_ok]
    newly_failed = [e for e in entries
                    if not e["ok"] and normalize_api(e["api"]) in previously_ok]
    lines.extend(["", "## 与上一轮相比", "",
                  "新增可用 **%d** 个；本轮失效 **%d** 个（相对上轮验活版）。" % (
                      len(newly_ok), len(newly_failed)), ""])
    for heading, items in (
            ("新增可用", [e["name"] + "  " + e["api"] for e in newly_ok]),
            ("本轮失效", ["%s  %s" % (e["name"], e["api"]) for e in newly_failed])):
        lines.extend(["### " + heading, ""])
        lines.extend(["- " + x for x in items] if items else ["- 无"])
        lines.append("")

    with open(LINKS_OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


# ---------------------------------------------------------------- 主流程

def regroup_only(run_category=False):
    """只按当前 play-rank.json 重新分档，默认不发任何网络请求。

    场景（2026-12-03）：run_track 的 ⑦ playback_probe 测完播放后，
    需要让「本轮刚测出的判定」立刻参与分档。重跑整个 probe_sources 会再发
    几百次请求，所以提供这个纯本地入口：读 config/status.json 出档。

    run_category=True 时先补做「分类复核」（会发网络请求，约 1 分钟）——
    用于 status.json 缺少 adult_kind 字段的旧数据，否则三级/未确定会归零。

    幂等：只覆盖各档位产物与 LINKS.md。
    """
    if not os.path.exists(STATUS_OUT):
        print("[重分档] 缺少 %s，跳过" % STATUS_OUT)
        return 2
    with open(STATUS_OUT, "r", encoding="utf-8-sig") as f:
        status = json.load(f)

    # 旧数据补做分类复核：缺 adult_kind 时无法分四级
    if run_category or not any(e.get("adult_kind")
                               for e in status.get("sites") or []):
        if CATEGORY_CHECK:
            print("[重分档] status 缺少四档分类，补做分类复核…")
            refine_adult_by_category(status)

    # 2026-12-03（用户要求）：重分档也要应用黑名单。
    # 否则 status 里的黑名单源会照常进档位 —— 主流程剔除只影响当轮 sites，
    # status.json 里仍有旧记录，regroup 读 status 就会把它们带回来。
    bl_apis, bl_names = load_blacklist()
    if bl_apis or bl_names:
        sites_all = status.get("sites") or []
        kept_bl = [s for s in sites_all if not is_blacklisted(s, bl_apis, bl_names)]
        if len(kept_bl) != len(sites_all):
            print("[黑名单] 从 status 剔除 %d 个源"
                  % (len(sites_all) - len(kept_bl)), flush=True)
            status["sites"] = kept_bl

    # 2026-12-03 修复：镜像标记必须在 save 之前执行，
    # 否则 mirror_of 不会写进 status.json（旧版把它放在了 save 之后）。
    apply_mirror_marks(status)
    save_json(STATUS_OUT, status)

    previous = load_previous_status()
    all_sites_status = status.get("sites") or []
    ok_sites = [e for e in all_sites_status
                if e.get("effective") in ("available", "grace_kept")]
    if not ok_sites:
        print("[重分档] status 里没有可用源，跳过")
        return 2

    # 用 status 里已有的判定重造 results（save_links 需要），不重新探测
    results = [ProbeResult(
        {"name": e.get("name"), "api": e.get("api"), "group": e.get("group")},
        e.get("status") or "UNKNOWN", int(e.get("ms") or 0), "",
        e.get("layer") or "",
        classes=int(e.get("classes") or 0),
        items=int(e.get("items") or 0),
        four_k=(e.get("four_k") if e.get("four_k") else None),
    ) for e in all_sites_status]
    previously_ok = {k for k, v in previous.items() if v.get("ok")}

    items_by_api = {normalize_api(e["api"]): e for e in all_sites_status}
    enriched = []
    for s in ok_sites:
        e = items_by_api.get(normalize_api(s.get("api", "")), {})
        enriched.append(dict(s, ok=e.get("ok", False), items=e.get("items", 0)))
    ok_deduped, dup_removed = dedupe_same_endpoint(enriched)
    if dup_removed:
        print("[重分档] 同域名同路径冗余 %d 个已合并" % dup_removed)

    save_json(OK_OUT, build(ok_deduped, "CineNest 验活版", items_by_api))
    adult_keys = {normalize_api(e["api"]) for e in all_sites_status if e.get("adult")}
    tiers = write_tiers(ok_deduped, adult_keys, items_by_api,
                        all_sites=all_sites_status)
    save_links(status, results, previously_ok)
    print("[重分档] 完成（无网络请求）：普通 %d / 降级 %d / 成人 %d / 三级 %d / 未确定 %d"
          % (tiers["normal"], tiers["degraded"], tiers["adult"],
             tiers["triple"], tiers["unknown"]))
    return 0


# 2026-12-03 核验（问题 18）：轮换名单的写入提升为公共步骤。
# 之前写入嵌在「增量模式」分支里，全量模式跑完后名单不会被清空，
# 次日增量会重测前一天的源。现在 main() 在任意模式下都会调用
# _write_rotate_picked()，保证名单每天都是当轮的。
_ROTATE_PICKED_CACHE = {"apis": []}


def _write_rotate_picked(apis):
    """把本轮轮换复检的源写入 config/rotate-picked.json（供段一读）。"""
    try:
        rot_path = os.path.join(OUT_DIR, "rotate-picked.json")
        with open(rot_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"at": time.strftime("%Y-%m-%d %H:%M:%S"),
                       "apis": list(apis or [])},
                      f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def main():
    # 2026-12-04（豆包 58/59）：全局出口开关。
    #
    # 项目里已经三次踩同一个坑：脚本写死直连，导致 net_restricted 的源
    # （含义就是「直连不通、代理才通」）全部验活失败，被误判成死源。
    #
    #   第一次  verify_duplicates.py 强制直连 → 48/49 受限源失败
    #   第二次  retest_deadapi.py 没带 proxy → 7 个受限源判死
    #   第三次  probe_sources 18:49 那趟 → status.json 里 37 个受限源全灭
    #
    # 用环境变量 PROBE_ROUTE=proxy 让所有请求走代理，不需要改任何调用点。
    _route = os.environ.get("PROBE_ROUTE", "").strip().lower()
    if _route == "proxy":
        net.set_route("proxy")
        print("[出口] 全局代理模式（PROBE_ROUTE=proxy）", flush=True)

    if os.environ.get("PROBE_REGROUP_ONLY") in ("1", "true", "True"):
        # PROBE_CATEGORY_ONLY=1 时顺带补做分类复核（会发网络请求）
        want_cat = os.environ.get("PROBE_CATEGORY_ONLY") in ("1", "true", "True")
        return regroup_only(run_category=want_cat)

    os.makedirs(OUT_DIR, exist_ok=True)
    updated, total, sites, skipped_empty, skipped_dup, added = load_sites()
    previous = load_previous_status()

    # 2026-12-03（用户要求）：应用黑名单。
    # 黑名单里的源不参与验活、不进任何档位 —— 从 sites 里直接剔除，
    # 后续所有环节（验活/分类/分档/测速）自然都不会碰到它们。
    # 按组拉黑：blacklist.json 的一个 entry 里 members+apis 全部剔除，
    # 保证「重复的同源一起进」（只拉黑一个入口，另一个会顶上来）。
    bl_apis, bl_names = load_blacklist()
    if bl_apis or bl_names:
        before_bl = len(sites)
        removed_bl = [s for s in sites if is_blacklisted(s, bl_apis, bl_names)]
        if removed_bl:
            sites = [s for s in sites if not is_blacklisted(s, bl_apis, bl_names)]
            print("[黑名单] 剔除 %d 个源：%s"
                  % (len(removed_bl),
                     "、".join(str(x.get("name"))[:14] for x in removed_bl)),
                  flush=True)
            # status 里也要同步剔除，否则它们会从 previous 里被"沿用"回来
            for k in list(previous.keys()):
                old = previous[k] or {}
                if is_blacklisted({"api": old.get("api"), "name": old.get("name")},
                                  bl_apis, bl_names):
                    previous.pop(k, None)
        else:
            print("[黑名单] 已启用，本批无命中", flush=True)

    hosts = {host_of(s["api"]) for s in sites}
    print("=" * 60)
    print("影视壳源跟踪　上游更新时间：%s" % (updated or "未知"))
    print("上游原始 %d 条，去重后 %d 条（单仓新增 %d），跳过空 %d / 重复 %d"
          % (total, len(sites), added, skipped_empty, skipped_dup))
    print("涉及域名 %d 个；同域名串行（间隔 %.1fs），并发上限 %d，超时 %ds，重试 %d 次"
          % (len(hosts), HOST_DELAY, HOST_CONCURRENCY, TIMEOUT, RETRIES))
    print("=" * 60)

    # 2026-12-03 恢复：tvbox-all.json 存放全量源（255 个，含未验活）。
    # 与 tvbox-ok.json（仅验活通过）区分：all 是聚合全集，ok 是实测可用集。
    save_json(ALL_OUT, build(sites, "CineNest 全量采集源",
                             {normalize_api(s["api"]): s for s in sites}))
    print("[完成] %s（全量 %d 个源）" % (ALL_OUT, len(sites)))

    started = time.monotonic()

    # ---- 轮换验活：每轮只测一半，未测的一半沿用上一轮结论 ----
    # ROTATE_GROUP 为 A/B 时启用；为空或 all 时全量验活。
    rotate = (ROTATE_GROUP or "").upper()
    # 2026-12-03 增量模式（用户要求）：只验活「新源」，已验活过的直接沿用结论。
    #
    # 什么算「已验活」（2026-12-03 核验后修正）：
    #   初版只判断 `old.get("status")` 是否存在 —— 这会把**上轮失败的源**
    #   也当成「已验活」，于是网络抖动导致的失败源永远不会被重试，
    #   与「网络失败不等于源死亡」的原则直接冲突。
    #   现在只认成功态；失败态重新进 fresh 队列。
    #
    # 但失败源每天重测会让请求量回升，所以再加 fail_streak 上限：
    #   连续失败 ≥PROBE_INCR_MAX_FAIL 轮的源不再重测（等每周全量兜底）。
    #
    # 2026-12-03 核验（问题 A）：成功态改从 effective 字段派生。
    # 之前硬编码 SUCCESS_STATUS={"OK","JSON","XML","RSS","TXT"}，
    # 但实测 status.json 里 135 个成功源**全部**是 "JSON"，
    # 其余四个值从未出现 —— 判据是推测的，不是从数据归纳的，
    # 若探测层将来返回新成功态会被误判为失败。
    # effective 是脚本自己算的语义字段（available=实测通过），比 status 稳。
    SUCCESS_STATUS = {"OK", "JSON", "XML", "RSS", "TXT"}   # 保留作兜底
    incr_max_fail = int(os.environ.get("PROBE_INCR_MAX_FAIL", "3"))
    # 2026-12-03 核验修复（问题 17）：兜底保留源的独立重试周期。
    # 实测 51 个 grace_kept 源里 47 个 fail_streak ≥3（多数是 10）——
    # 它们被「连续失败跳过」永久排除，只有周日全量才重测。
    # 但 grace_kept 的定义是「网络失败但历史可用率高，保留观察」，
    # 典型场景是本机网络对该源不通（被墙 / 线路问题），换网络就能复活。
    # 永久跳过等于「永远发现不了它恢复」，违背「网络失败不等于源死亡」。
    # 现在：grace_kept 源不受 fail_streak 限制，按 PROBE_GRACE_RETRY_DAYS
    # （默认 7 天）低频重试一次。
    grace_retry_days = float(os.environ.get("PROBE_GRACE_RETRY_DAYS", "7"))
    incremental = os.environ.get("PROBE_INCREMENTAL", "0") in ("1", "true", "True")
    if incremental and rotate not in ("A", "B"):
        fresh, known, given_up = [], [], []
        now_ts = __import__("datetime").datetime.now()
        for s in sites:
            key = normalize_api(s["api"])
            old = previous.get(key)
            st_old = str((old or {}).get("status") or "").upper()
            eff_old = str((old or {}).get("effective") or "")
            # 成功判据（2026-12-03 问题 A）：effective==available 是权威信号，
            # status ∈ SUCCESS_STATUS 作为兜底（兼容旧数据没有 effective 的情况）。
            is_ok = (eff_old == "available") or (st_old in SUCCESS_STATUS)
            if old and is_ok:
                # 上轮成功 → 沿用结论（等下面轮换抽样可能挑中它）
                known.append(s)
            elif old and eff_old == "grace_kept":
                # 兜底保留源：不看 fail_streak，只看距上次检查多久
                last_txt = str(old.get("last_checked") or "")
                try:
                    from datetime import datetime as _dt
                    last = _dt.fromisoformat(last_txt) if last_txt else None
                    if last is not None and last.tzinfo is not None:
                        last = last.replace(tzinfo=None)
                except (ValueError, TypeError):
                    last = None
                aged = (last is None or
                        (now_ts - last).total_seconds() >= grace_retry_days * 86400)
                if aged:
                    fresh.append(s)      # 超过重试周期 → 再试一次
                else:
                    known.append(s)      # 近期试过 → 沿用
            elif old and int(old.get("fail_streak") or 0) >= incr_max_fail:
                # 真死源（非 grace）：连续失败太多次 → 本轮跳过（每周全量兜底）
                given_up.append(s)
            else:
                # 新源，或上轮失败但还没到放弃阈值 → 重测
                fresh.append(s)

        # ---- 每日轮换抽样（2026-12-03 用户要求）----
        # 为什么要这个：增量模式只测新源，老源只要上轮成功就永远不重测 ——
        # 源会「渐渐死去」（域名没变、接口还在，但内容/线路慢慢失效），
        # 只靠每周全量兜底会让死源在配置里挂一整周。
        # 现在每天额外抽 N 个老源复检，让「慢死」在一周内被发现。
        #
        # 数量：PROBE_ROTATE_N 默认 27（2026-12-03 核验后从 20 调整）。
        #   可轮换池实测 186 个（available 145 + grace_kept 41 里未到期的），
        #   186 ÷ 27 ≈ 7 天，与「每周全量」节奏对齐；
        #   每天额外开销 27 × 约 0.5s ≈ 14 秒，可以忽略。
        #   原值 20 会让周期拉长到 9.3 天，与周度全量错开太多。
        #
        # 挑选优先级（最需要复查的排前面）：
        #   1. 上次检查时间最早的（last_checked 升序）—— 最久没看过的先看
        #   2. fail_streak > 0 的 —— 曾经失败过的优先
        #   3. 历史 ok_rate 低的 —— 本来就摇摇欲坠的
        # 轮换选中的源从 known 移到 targets，本轮会真的发请求。
        rotate_n = int(os.environ.get("PROBE_ROTATE_N", "27"))
        rotate_picked = []
        if rotate_n > 0 and known:
            def recheck_rank(s):
                old = previous.get(normalize_api(s["api"])) or {}
                # status 里的字段名是 last_checked（不是 checked_at）
                # 2026-12-03 核验（问题 14）：用 datetime 解析而非字符串比较，
                # 避免「带/不带时区偏移」等格式差异导致排序错乱。
                last_txt = str(old.get("last_checked") or "")
                try:
                    from datetime import datetime as _dt
                    last = _dt.fromisoformat(last_txt) if last_txt else _dt.min.replace(tzinfo=None)
                    if last.tzinfo is not None:
                        last = last.replace(tzinfo=None)
                except (ValueError, TypeError):
                    last = _dt.min.replace(tzinfo=None)
                fs = int(old.get("fail_streak") or 0)
                rate = float(old.get("ok_rate") or 0)
                return (last, -fs, rate)

            candidates = sorted(known, key=recheck_rank)

            # 2026-12-03 核验（问题 B）：轮换池里 grace_kept 要占固定比例。
            # 背景：grace_kept 源按 7 天周期到期，若全在"整整 7 天后"同时到期，
            # 那天会突然多出 47 个待测源，把 30-40 分钟推到爆炸。
            # 做法：每天从 grace_kept 里固定抽 GRACE_QUOTA 个先复检，
            # 让它们自然错峰摊到 7 天（51 / 7 ≈ 7 个/天）。
            #
            # 2026-12-03 核验（问题 21）：grace 配额不能超过 rotate_n 本身 ——
            # 实测 PROBE_ROTATE_N=3 时仍抽了 7 个 grace，逻辑上超配。
            grace_quota = min(
                int(os.environ.get("PROBE_GRACE_QUOTA", "7")), rotate_n)
            grace_pool = [s for s in candidates
                          if (previous.get(normalize_api(s["api"])) or {}
                              ).get("effective") == "grace_kept"]
            other_pool = [s for s in candidates
                          if s not in grace_pool]
            grace_pick = grace_pool[:grace_quota]
            rotate_picked = grace_pick + other_pool[:max(0, rotate_n - len(grace_pick))]
            if grace_pick:
                print("[轮换] 其中 grace_kept %d 个（错峰复检，"
                      "日均 %d 个覆盖全部 %d 个）"
                      % (len(grace_pick), grace_quota, len(grace_pool)))
            picked_keys = {normalize_api(s["api"]) for s in rotate_picked}
            known = [s for s in known
                     if normalize_api(s["api"]) not in picked_keys]
            fresh.extend(rotate_picked)
            # 2026-12-03 核验（问题 20）：轮完天数要按「可轮换池」算，
            # 不是全量源数。实测写 255/3=85 天，而实际可轮换池只有 179 个，
            # 且 rotate_n 是测试值 3，正确算式应为 可轮换池 / rotate_n。
            if rotate_n > 0:
                cycle_days = len(candidates) / rotate_n
                print("[轮换] 每日复检抽取 %d 个老源（最久未检查优先，"
                      "约 %.0f 天轮完 %d 个可轮换源）"
                      % (len(rotate_picked), cycle_days, len(candidates)))

        # 落盘轮换名单，供段一判断「这些源本轮也要重测播放」。
        # 2026-12-03 核验（问题 13）：每次运行都重写，即使名单为空。
        # 2026-12-03 核验（问题 18）：但上面的写入只在「增量模式」内执行 ——
        # 全量模式跑完后名单不会被清空，次日增量会重测前一天的源。
        # 因此把写入提升为「所有模式都会执行」的公共步骤（见下方
        # _write_rotate_picked() 调用，位于模式分支之外）。
        _ROTATE_PICKED_CACHE["apis"] = [s["api"] for s in rotate_picked]

        if fresh:
            targets = fresh
            skipped_group = known + given_up
            print("[增量] 待验活 %d 个（新源/上轮失败/轮换复检）、"
                  "沿用旧结论 %d 个、连续失败跳过 %d 个"
                  % (len(fresh), len(known), len(given_up)))
        else:
            # 没有待验活源：不发任何验活请求
            targets = []
            skipped_group = known + given_up
            print("[增量] 无新源且轮换为空，跳过验活（沿用全部 %d 个旧结论）"
                  % len(known))
    elif rotate in ("A", "B"):
        group_a, group_b, load = balanced_groups(sites, previous)
        targets = group_a if rotate == "A" else group_b
        skipped_group = group_b if rotate == "A" else group_a
        print("[轮换] 本轮测 %s 组：%d 个源（预计耗时 %.0fs）；跳过 %s 组：%d 个源"
              % (rotate, len(targets),
                 (load[rotate] / 1000.0) / max(1, min(HOST_CONCURRENCY, len(targets) // 3)),
                 "B" if rotate == "A" else "A", len(skipped_group)))
        print("[轮换] 两组规模：A=%d 源 / B=%d 源（按历史耗时均衡）"
              % (len(group_a), len(group_b)))
    else:
        targets = sites
        skipped_group = []
        print("[全量] 本轮测全部 %d 个源" % len(sites))

    # 2026-12-03 核验（问题 18）：无论哪种模式都写一次轮换名单。
    # 全量模式没有轮换 → 写成空列表，把前一天的残留清掉。
    _write_rotate_picked(_ROTATE_PICKED_CACHE.get("apis") or [])

    results = probe_all(targets) if targets else []
    print("[验证] 本组完成，用时 %.1fs" % (time.monotonic() - started))

    # 未测组：构造「沿用上一轮」的结果，参与后续统一处理。
    # 关键：不能简单丢弃，否则它们会从 tvbox-ok.json 里消失。
    if skipped_group:
        carried = 0
        for s in skipped_group:
            key = normalize_api(s["api"])
            old = previous.get(key)
            if not old:
                # 上一轮没有记录（新源），本轮没测到 → 标为未知，不纳入可用
                results.append(ProbeResult(s, "NOT_PROBED", 0,
                                           "本轮未测（轮换）", "ROTATE"))
                continue
            st = old.get("status") or "UNKNOWN"
            results.append(ProbeResult(
                s, st, int(old.get("ms") or 0),
                "沿用上轮结论（轮换跳过）", old.get("layer") or "",
                classes=int(old.get("classes") or 0),
                items=int(old.get("items") or 0),
                four_k=(old.get("four_k") if old.get("four_k") else None),
            ))
            carried += 1
        print("[轮换] 沿用上轮结论 %d 个源" % carried)

    ok_sites = [r.site for r in results if r.ok]
    grace_keys = set()
    if OK_GRACE:
        kept = list(ok_sites)
        ok_keys = {normalize_api(s["api"]) for s in ok_sites}
        # 只对「临时性失败」兜底：域名解析失败/端口拒连/HTTP 4xx 属于确定性死亡，
        # 不该继续留在验活版里污染结果。
        TRANSIENT = ("TIMEOUT", "TLS_RESET", "CONN_ABORTED", "INCOMPLETE_RESPONSE",
                     "CONNECTION_ERROR", "HTTP_502", "HTTP_503", "HTTP_504",
                     "HTTP_523", "HTTP_429")
        # 网络层失败（DNS/TLS/TCP/NET）也纳入兜底：它们只说明「探测端到源站
        # 当前路径不通」，不代表源站死了 —— 换网络、换时段、关代理都可能恢复。
        # 详见 ProbeResult 的判定契约。
        NET_LAYERS = ("DNS", "TLS", "TCP", "NET")
        for r in results:
            key = normalize_api(r.site["api"])
            if key in ok_keys:
                continue
            old = previous.get(key) or {}
            # 判据一：临时性失败 + 上轮可用（原有逻辑）
            cond_prev_ok = r.status in TRANSIENT and old.get("ok")
            # 判据二：网络层失败 + 历史成功率高（新增）
            #   实测有 94 个网络层失败的源 ok_rate 高达 0.67~0.92，
            #   它们历史上大部分时间是好的，不该因连续两轮网络波动就出局。
            rate = float(old.get("ok_rate") or 0)
            runs = int(old.get("runs") or 0)
            cond_high_rate = (r.layer in NET_LAYERS or r.status in TRANSIENT) \
                and runs >= 2 and rate >= GRACE_MIN_OKRATE
            if cond_prev_ok or cond_high_rate:
                kept.append(r.site)
                grace_keys.add(key)
        ok_sites = kept
        print("[兜底] 临时/网络失败但历史可用的源保留 %d 个（ok_rate≥%.1f）"
              % (len(grace_keys), GRACE_MIN_OKRATE))

    previously_ok = {k for k, v in previous.items() if v.get("ok")}
    status = build_status(updated, results, previous, grace_keys)

    # A1：连续失败达到阈值才剔除，避免源因单次抖动就消失。
    # 判定依据用 status 里算好的 fail_streak（连续失败次数）。
    # 之前只判「本轮失败 且 上轮失败」就剔，源临时故障 + 上一轮恰好也失败
    # 就会立刻消失；fail_streak 字段记录了却没被用于决策。
    #
    # 注意：status 里的 fail_streak 已含本轮（build_status 里 +1），
    # 所以「连续失败 3 轮」对应 streak >= 3。
    # 只作用于「兜底保留」的源 —— 本轮实测通过的 streak 必为 0，不受影响。
    if DROP_STREAK > 0:
        by_key = {normalize_api(e["api"]): e for e in status["sites"]}
        kept2 = []
        dropped = []
        for s in ok_sites:
            e = by_key.get(normalize_api(s["api"])) or {}
            streak = int(e.get("fail_streak") or 0)
            rate = float(e.get("ok_rate") or 0)
            if streak >= DROP_STREAK and rate < DROP_MAX_OKRATE:
                dropped.append((s, streak, rate))
                continue
            kept2.append(s)
        if dropped:
            for s, streak, rate in dropped:
                print("[剔除] 连续失败 %d 轮且历史成功率 %.0f%%：%s" % (
                    streak, rate * 100, s.get("name", "")[:36]))
            ok_sites = kept2

    # P2：去掉「同域名 + 同路径」的真重复（不同路径的上游线路全部保留）
    items_by_api = {normalize_api(e["api"]): e for e in status["sites"]}
    enriched = []
    for s in ok_sites:
        e = items_by_api.get(normalize_api(s["api"]), {})
        enriched.append(dict(s, ok=e.get("ok", False), items=e.get("items", 0)))
    ok_deduped, dup_removed = dedupe_same_endpoint(enriched)
    if dup_removed:
        print("[去重] 同域名同路径冗余 %d 个已合并" % dup_removed)

    # 判定统一走 status 里已算好的 adult 字段
    adult_keys = {normalize_api(e["api"]) for e in status["sites"] if e.get("adult")}

    # 合并版：全部可用源（已恢复到 2026-12-02 口径）
    save_json(OK_OUT, build(ok_deduped, "CineNest 验活版", items_by_api))

    # 分类复核（2026-12-03）：用接口真实分类名修正 adult 标记。
    # 必须放在 build_status 之后、分档之前 —— adult_keys 依赖修正后的结果。
    if CATEGORY_CHECK:
        refine_adult_by_category(status)
        adult_keys = {normalize_api(e["api"]) for e in status["sites"]
                      if e.get("adult")}

    # 普通源 / 成人源分开出档（含播放判定分档，见 write_tiers）
    # 增量模式下，去重只需「新源 vs 旧库」：
    #   library-truth.json 已含历史同库分组，dedupe_by_library 会按名称命中组，
    #   新源若落在某个旧组里就会被合并掉；不在任何组里的视为新库，保留。
    write_tiers(ok_deduped, adult_keys, items_by_api, all_sites=sites)

    save_json(STATUS_OUT, status)
    save_links(status, results, previously_ok)

    print()
    print("=" * 60)
    print("实测通过 %d，兜底保留 %d，验活版合计 %d（去重后 %d）/ %d（%.1f%%）" % (
        status["ok"], status["grace_kept"], len(ok_sites), len(ok_deduped), len(sites),
        len(ok_deduped) * 100.0 / len(sites) if sites else 0))
    if status.get("limited"):
        print("受限 %d（主机应答但拿不到可用列表，不计入失败）" % status["limited"])
    quality = status.get("quality") or {}
    if quality:
        lat = quality.get("latency") or {}
        sta = quality.get("stability") or {}
        print("质量分层：延迟 %s　稳定性 %s" % (
            " ".join("%s=%d" % kv for kv in lat.items()) or "-",
            " ".join("%s=%d" % kv for kv in sta.items()) or "-"))
    if status["failure_layers"]:
        print("失败分层：%s" % "　".join(
            "%s=%d" % kv for kv in status["failure_layers"].items()))
    if status["empty"]:
        print("空库源（能连但无内容）：%d 个" % status["empty"])
    print("输出：%s / %s / %s" % (OK_OUT, STATUS_OUT, LINKS_OUT))
    print("=" * 60)
    return 0


def write_uncertain(sites, items_by_api, reason_map):
    """「不确定」档：无法证实是否为正常影视的源，单独建档。

    2026-12-03 用户口径：宁可误伤，不让成人内容进普通档，除非有确切证据。
    这些源不进普通档，但也不丢弃 —— 放在清单里，等下一轮拿到分类后再判。

    产出：
      config/tvbox-uncertain.json  壳可导入（与普通档同结构，但明确标为待证）
      config/uncertain.txt         人读清单，带原因
    """
    out = os.path.join(OUT_DIR, "tvbox-uncertain.json")
    save_json(out, build(sites, "CineNest·待证源（未确认非成人）", items_by_api))

    txt = os.path.join(OUT_DIR, "uncertain.txt")
    lines = ["# 待证源清单  %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
             "# 无法取得分类或分类不足以判定，未确认是非成人内容。",
             "# 共 %d 个" % len(sites), ""]
    for s in sites:
        r = reason_map.get(normalize_api(s.get("api", "")), "无分类数据")
        lines.append("%s | %s\t# %s" % (s.get("name", ""), s.get("api", ""), r))
    with open(txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("[待证] %d 个未确认源 -> %s" % (len(sites), os.path.basename(out)))
    return out


def write_tiers(ok_deduped, adult_keys, items_by_api, all_sites=None):
    """按播放判定把可用源分成 普通/降级/成人 三档并写出。"""
    # 播放判定（P4）：普通档只保留「流畅」的源，卡顿的另出降级档。
    # 依据：实测 26 个卡顿/卡的源混在配置里，用户点开才发现卡。
    # 另一类源（adult）不做这个过滤，保持原样。
    play_map = {}
    play_path = os.path.join(OUT_DIR_ABS, "play-rank.json")
    if os.path.exists(play_path):
        try:
            with open(play_path, encoding="utf-8-sig") as f:
                for e in (json.load(f).get("sites") or []):
                    play_map[e.get("api")] = e
        except (OSError, ValueError):
            play_map = {}

    def tier_of(site):
        """普通档 / 降级档 的归属（2026-12-03 最终口径）。

        · 流畅            → 普通档（只有实测流畅的源才进推荐档）
        · 偶卡/卡顿/卡/不能播 → 降级档
        · 境外通/可播     → 降级档（境外数据只作参考，不参与实质判断）
        · 无数据          → 降级档（未测过不能进推荐档；测出流畅后自动升档）

        注意：play_map 的键是 normalize_api 之后的（build_play_rank 写入时已规范化），
        查表必须用 normalize_api，否则末尾带 ?ac=list 之类的源会匹配不上，
        被当成「无数据」——这正是 2026-12-03 修复的分档漏洞。
        """
        e = play_map.get(normalize_api(site.get("api", "")))
        return "normal" if (e and e.get("verdict") == "流畅") else "degraded"

    # ---------------- 四档结构（2026-12-03 用户口径）----------------
    # 普通 / 成人 / 三级 / 未确定
    # 「缩减其他类型」：原来的 degraded（播放卡顿）不再单独出档，
    # 播放判定只用于「普通档内筛流畅」，不额外制造第五个档位。
    kind_of = {}
    for e in (items_by_api or {}).values():
        k = e.get("adult_kind")
        if not k:
            # 没经过分类复核的源：按 adult 布尔值退化判定
            k = "adult" if e.get("adult") else "normal"
        kind_of[normalize_api(e.get("api", ""))] = k

    # 靠关键字命中、但没经过分类复核的源，无法确认是否三级 —— 归「未确定」
    # （严格口径：没有分类证据就不算「确认普通」）
    all_kinds = {}
    for s in ok_deduped:
        k = kind_of.get(normalize_api(s.get("api", "")), "unknown")
        all_kinds[normalize_api(s.get("api", ""))] = k

    triple_sites = [s for s in ok_deduped
                    if all_kinds[normalize_api(s.get("api", ""))] == "triple"]
    adult_sites = [s for s in ok_deduped
                   if all_kinds[normalize_api(s.get("api", ""))] == "adult"
                   or (normalize_api(s.get("api", "")) in adult_keys
                       and all_kinds[normalize_api(s.get("api", ""))] != "triple")]
    normal_all = [s for s in ok_deduped
                  if all_kinds[normalize_api(s.get("api", ""))] == "normal"]
    unknown_sites = [s for s in ok_deduped
                     if all_kinds[normalize_api(s.get("api", ""))] == "unknown"]

    # 2026-12-03 P0：按「同一片库」去重（依据 config/library-truth.json 实测真值）。
    # 实测 68 个播放池源只有 32 个独立片库，同一库多前端会让配置里
    # 同一部片重复刷屏（普通档前 12 条里金鹰系占 4 条）。
    # TVBox 不做自动 failover，同库只保留一条最优的。
    lib_dropped = 0
    if os.environ.get("PROBE_LIB_DEDUPE", "1") not in ("0", "false", "False"):
        before_lib = len(normal_all) + len(adult_sites) + len(triple_sites) + len(unknown_sites)
        normal_all, d1 = dedupe_by_library(normal_all)
        adult_sites, d2 = dedupe_by_library(adult_sites)
        triple_sites, d3 = dedupe_by_library(triple_sites)
        unknown_sites, d4 = dedupe_by_library(unknown_sites)
        lib_dropped = d1 + d2 + d3 + d4
        if lib_dropped:
            print("[库去重] 同一片库的多前端合并 %d 条：%d → %d"
                  % (lib_dropped, before_lib, before_lib - lib_dropped))

    # 在配置里给卡顿源打标记（另类源不做过滤，但也标出来）。
    # 注意：不能加自定义字段（如 degraded），部分壳对未知字段做严格校验
    # 会整份配置加载失败。改用 group 后缀标记，壳只当分组名显示。
    # 必须在 build() 之前改，因为 build() 按 SHELL_SITE_FIELDS 白名单取值。
    # 普通类别内再按播放判定分「流畅」与「降级」：
    # 流畅 → 普通档（推荐）；非流畅/未测 → 降级档（备用）
    # 2026-12-03 用户要求：普通档 = 普通类全集（原普通 + 原降级合并），
    # 按流畅度排序；降级档保留原来的「非流畅」子集，不受影响。
    # 流畅度排序键：流畅(0) → 偶卡(1) → 卡顿(2) → 卡/不能播(3) → 无数据(4)。
    PLAY_ORDER = {"流畅": 0, "偶卡": 1, "卡顿": 2, "卡": 3, "不能播": 3,
                  "可播": 3, "境外通": 4}

    def smooth_key(s):
        e = play_map.get(normalize_api(s.get("api", "")))
        return PLAY_ORDER.get((e or {}).get("verdict"), 4)

    normal_smooth = sorted(normal_all, key=smooth_key)   # 普通档：全集，按流畅度排
    # 2026-12-03：普通档已包含全部普通类源（流畅+偶卡+探测失败），
    # 降级档与其内容完全重叠，不再生成，避免同一 API 出现在两个档位。
    # 需要「只看非流畅」的视图，可看 healthy.json 的统计或 play-rank.json。
    normal_degraded = []

    # ---- 五档输出（降级档保留为普通类的备用档）----
    # 2026-12-03：tvbox-all.json 与 tvbox-ok.json 内容完全重复（都是验活通过的源），
    # 只保留 tvbox-ok.json（壳端默认文件名，被 check_endpoints/weekly_probe 等依赖）。
    save_json(OK_OUT, build(ok_deduped, "CineNest 全量验活源", items_by_api))
    print("[完成] %s（%d 个验活通过的源）" % (OK_OUT, len(ok_deduped)))

    # 全量档：优先用调用方传入的完整站点清单（含未验活）；
    # 没传则退化为 ok_deduped（此时只含验活通过的源）。
    all_pool = all_sites or ok_deduped
    all_sites_clean = []
    seen_all = set()
    for e in all_pool:
        k = normalize_api(e.get("api", ""))
        if k and k not in seen_all:
            seen_all.add(k)
            all_sites_clean.append(e)
    save_json(ALL_OUT, build(all_sites_clean, "CineNest 全量采集源", items_by_api))
    print("[完成] %s（全量 %d 个源）" % (ALL_OUT, len(all_sites_clean)))

    save_json(OK_NORMAL_OUT, build(normal_smooth, "CineNest 验活版·普通源", items_by_api))
    save_json(OK_ADULT_OUT, build(adult_sites, "CineNest 验活版·成人源", items_by_api))
    triple_out = os.path.join(OUT_DIR, "tvbox-ok-triple.json")
    save_json(triple_out, build(triple_sites, "CineNest·三级片源", items_by_api))
    # 降级档：普通档已含全部普通类源，此档不再生成（2026-12-03）。
    # 清理历史文件，避免壳端读到与普通档重复的内容。
    degraded_out = os.path.join(OUT_DIR, "tvbox-ok-degraded.json")
    try:
        if os.path.exists(degraded_out):
            os.remove(degraded_out)
            print("[清理] 已移除 %s（并入普通档，避免重复）"
                  % os.path.basename(degraded_out))
    except OSError:
        pass

    # 未确定档：无法证实非成人的源，单独建档（复用 write_uncertain）
    reason_map = {}
    try:
        with open(CATEGORY_CACHE, encoding="utf-8-sig") as f:
            for c in (json.load(f).get("entries") or []):
                if c.get("kind") == "unknown":
                    reason_map[normalize_api(c.get("api", ""))] = (
                        "分类不足（%d 个）" % len(c.get("cats") or [])
                        if c.get("cats") else "取不到分类")
    except (OSError, ValueError):
        pass
    unknown_out = write_uncertain(unknown_sites, items_by_api, reason_map)

    print("[分档] 普通源 %d 个（普通类全集，按流畅度排序）-> %s"
          % (len(normal_smooth), os.path.basename(OK_NORMAL_OUT)))
    print("[分档] 成人源 %d 个 -> %s" % (len(adult_sites), os.path.basename(OK_ADULT_OUT)))
    print("[分档] 三级源 %d 个 -> %s" % (len(triple_sites), os.path.basename(triple_out)))
    print("[分档] 未确定 %d 个 -> %s" % (len(unknown_sites), os.path.basename(unknown_out)))
    print("[分档] 降级档已并入普通档，不再单独生成")
    return {
        "normal": len(normal_smooth),
        "degraded": len(normal_degraded),
        "adult": len(adult_sites),
        "triple": len(triple_sites),
        "unknown": len(unknown_sites),
        "degraded_out": degraded_out,
        "triple_out": triple_out,
        "unknown_out": unknown_out,
    }


# 2026-12-04：确认本批从国内直连视角跑（非 CN 出口直接中止）
net.assert_direct()

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print("[跟踪失败] %s" % error, file=sys.stderr)
        sys.exit(1)
