#!/usr/bin/python
# -*- coding: utf-8 -*-
# 茉莉 • APP（csp_AppGet / com.github.catvod.spider.AppGet）
# 配置入口：https://allinadmin.oss-cn-hangzhou.aliyuncs.com/bk/9.txt -> 站点地址
# 接口：POST {HOST}/api.php/getappapi.index/{initV119|typeFilterVodList?page=N|searchList|vodDetail}
#   body 必须 Content-Type: application/json（用 form 编码服务端会静默返回空 vod）
#   headers: app-version-code / app-user-device-id / app-api-verify-time(秒) / app-ui-mode: light / UA okhttp
# 响应 {"data": base64, "code": 1}，data 为 AES/CBC/PKCS5，key = dataKey，iv = dataIv
# 播放：vod_play_list[].urls[] 的 parse_api_url
#   是 http 开头 -> 直接拼「集名$parse_api_url|片名|nid」
#   否则 -> parse_api 加密后拼「集名$parse_api={密文}&url={密文url}&token={token}|片名|nid」
import re
import json
import sys
import os
import time
import base64
import urllib.parse
import urllib.request

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider(object):
        def __init__(self, query_params=None, t4_api=None):
            self.query_params = query_params or {}
            self.t4_api = t4_api or ''
            self.extend = ''

try:
    from Cryptodome.Cipher import AES
    from Cryptodome.Util.Padding import pad, unpad
except ImportError:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad, unpad


# ============ 站点常量 ============
SITE_TXT = "https://allinadmin.oss-cn-hangzhou.aliyuncs.com/bk/9.txt"
HOST = "http://103.236.72.182:3688"
DATA_KEY = "88689667dce61725"
DATA_IV = "88689667dce61725"
UA = "okhttp/3.14.9"

# 首页不展示的分类（原实现同样过滤）
SKIP_TYPES = ("伦理", "福利", "小影院")

SEARCH_PAGE_SIZE = 20


# 线路过滤：旧实现把带「限」的线路整条丢掉，理由是"限额线路只回广告占位 mp4"。
# 2027-01-01 实测推翻了这个结论：抽样 6 部片的「限」线路，其 parse_api_url 指向的
# wmm.php 均返回 code=200 "解析成功"，解出的 m3u8 是真 VOD 清单（#EXTM3U + 分片）。
# 且当日全站抽样 6/6 只剩「限」线路 —— 整条丢掉等于把源打死。
# 现在的口径：保留限额线路，但排在其他线路之后，并在线路名后标「[限额]」提示用户。
LIMITED_KEYWORD = "限"


def _is_limited(show):
    return LIMITED_KEYWORD in str(show or "")


def _keep_line(show):
    # 不再丢弃限额线路（旧行为见上方注释），一律保留，靠排序把限额压后
    return True


def _line_tag(show):
    return "·限额" if _is_limited(show) else ""


class Spider(BaseSpider):
    def __init__(self, query_params=None, t4_api=None):
        try:
            BaseSpider.__init__(self, query_params, t4_api)
        except Exception:
            pass
        self.timeout = 15
        self.host = HOST
        self.key = DATA_KEY.encode("utf-8")
        self.iv = DATA_IV.encode("utf-8")
        self.device_id = ""
        self.version = ""
        self.ua = UA
        self._filters = None

    def getName(self):
        return "茉莉"

    def init(self, extend=""):
        self.extend = extend or ""
        cfg = {}
        if self.extend.strip():
            try:
                cfg = json.loads(self.extend)
            except Exception:
                cfg = {}
        if not isinstance(cfg, dict):
            cfg = {}
        self.device_id = str(cfg.get("deviceId") or "")
        self.version = str(cfg.get("version") or "")
        self.ua = str(cfg.get("ua") if cfg.get("ua") is not None else UA)
        key = str(cfg.get("dataKey") or DATA_KEY)
        iv = str(cfg.get("dataIv") or DATA_IV)
        self.key = key.encode("utf-8")
        self.iv = iv.encode("utf-8")
        host = str(cfg.get("url") or "").strip()
        if host:
            self.host = host.rstrip("/")
        else:
            txt = self._fetch_text(str(cfg.get("site") or SITE_TXT).strip())
            for one in txt.replace("\r", "\n").split("\n"):
                one = one.strip()
                if one.startswith("http"):
                    self.host = one.rstrip("/")
                    break
        return {"status": 0}

    def _fetch_text(self, url):
        """site 指向的是存放站点地址的文本文件，需要先下载再解析。"""
        if not url or not url.startswith("http"):
            return ""
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            raw = urllib.request.urlopen(req, timeout=self.timeout).read()
            if raw[:2] == b"\x1f\x8b":
                import gzip
                raw = gzip.decompress(raw)
            return raw.decode("utf-8", "replace")
        except Exception:
            return ""

    # ---------------- 加解密 ----------------
    def _encrypt(self, text):
        raw = AES.new(self.key, AES.MODE_CBC, self.iv).encrypt(
            pad(str(text).encode("utf-8"), 16))
        return base64.b64encode(raw).decode()

    def _decrypt(self, text):
        raw = base64.b64decode(text)
        return unpad(AES.new(self.key, AES.MODE_CBC, self.iv).decrypt(raw), 16).decode("utf-8")

    # ---------------- 接口 ----------------
    def _post(self, path, body, form=False, sign=False):
        ts = str(int(time.time()))
        headers = {
            "Content-Type": ("application/x-www-form-urlencoded; charset=utf-8"
                             if form else "application/json; charset=utf-8"),
            "app-user-device-id": self.device_id,
            "app-version-code": self.version,
            "app-api-verify-time": ts,
            "app-ui-mode": "light",
            "Connection": "Keep-Alive",
        }
        if self.ua:
            headers["User-Agent"] = self.ua
        if sign:
            # vodParse 要签：base64(AES-CBC(秒级时间戳))，key/iv 同 dataKey/dataIv
            headers["app-api-verify-sign"] = self._encrypt(ts)
        req = urllib.request.Request(
            self.host + "/api.php" + path,
            data=body.encode("utf-8"), headers=headers, method="POST")
        resp = urllib.request.urlopen(req, timeout=self.timeout)
        raw = resp.read()
        if raw[:2] == b"\x1f\x8b":
            import gzip
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8", "replace"))

    def _api(self, path, data):
        """data 传 dict，按 JSON 提交；返回解密后的 JSON 对象。"""
        try:
            j = self._post(path, json.dumps(data, ensure_ascii=False))
        except Exception:
            return {}
        try:
            return json.loads(self._decrypt(j.get("data") or ""))
        except Exception:
            return {}

    # ---------------- 列表项 ----------------
    @staticmethod
    def _vod_list(arr):
        out = []
        for it in arr or []:
            if not isinstance(it, dict):
                continue
            vid = str(it.get("vod_id") or "").strip()
            name = str(it.get("vod_name") or "").strip()
            if not vid or not name:
                continue
            out.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": str(it.get("vod_pic") or ""),
                "vod_remarks": str(it.get("vod_remarks") or ""),
            })
        return out

    # ---------------- 首页 ----------------
    def homeContent(self, filter=False):
        data = self._api("/getappapi.index/initV119", {})
        classes, filters = [], {}
        for t in data.get("type_list") or []:
            if not isinstance(t, dict):
                continue
            tid = str(t.get("type_id") or "").strip()
            tname = str(t.get("type_name") or "").strip()
            if not tid or not tname or tid == "0" or tname in SKIP_TYPES:
                continue
            classes.append({"type_id": tid, "type_name": tname})
            one = self._filters_of(t)
            if one:
                filters[tid] = one
        self._filters = filters
        lst = self._vod_list(data.get("recommend_list"))
        if not lst:
            lst = self.categoryContent(classes[0]["type_id"] if classes else "1",
                                       "1", False, {}).get("list") or []
        res = {"class": classes, "list": lst}
        if str(filter).lower() in ("true", "1", "yes"):
            res["filters"] = filters
        else:
            res["filters"] = {}
        return res

    def _filters_of(self, t):
        """type_extend 是 JSON 字符串，值为逗号分隔的可选值。"""
        raw = t.get("type_extend")
        if isinstance(raw, str) and raw.strip():
            try:
                ext = json.loads(raw)
            except Exception:
                ext = {}
        elif isinstance(raw, dict):
            ext = raw
        else:
            ext = {}
        if not ext:
            for f in t.get("filter_type_list") or []:
                if not isinstance(f, dict):
                    continue
                name = str(f.get("name") or "")
                vals = [str(x) for x in (f.get("list") or []) if str(x).strip()]
                if name and vals:
                    ext[name] = ",".join(vals)
        names = {"class": "类型", "area": "地区", "lang": "语言",
                 "year": "年份", "sort": "排序", "by": "排序"}
        out = []
        for key in ("class", "area", "lang", "year", "sort"):
            val = ext.get(key)
            if not val:
                continue
            vals = [v for v in str(val).replace("，", ",").split(",") if v.strip()]
            if not vals:
                continue
            out.append({
                "key": key,
                "name": names.get(key, key),
                "value": [{"n": "全部", "v": ""}] + [{"n": v, "v": v} for v in vals],
            })
        if out:
            out.append({
                "key": "sort",
                "name": "排序",
                "value": [
                    {"n": "默认", "v": ""},
                    {"n": "最新", "v": "time"},
                    {"n": "最热", "v": "hits"},
                    {"n": "评分", "v": "score"},
                ],
            })
        return out

    def homeVideoContent(self):
        data = self._api("/getappapi.index/initV119", {})
        lst = self._vod_list(data.get("recommend_list"))
        if not lst:
            # 接口 recommend_list 常为空，用电影首页补位，避免首页空白
            lst = self.categoryContent("1", "1", False, {}).get("list") or []
        return {"list": lst}

    # ---------------- 分类 ----------------
    def categoryContent(self, tid, pg, filter, extend):
        pg = max(1, int(pg or 1))
        tid = str(tid or "").strip()
        body = {"type_id": tid, "page": str(pg)}
        ext = extend if isinstance(extend, dict) else {}
        if not ext and isinstance(extend, str) and extend.strip():
            try:
                ext = json.loads(extend) or {}
            except Exception:
                ext = {}
        for k in ("class", "area", "lang", "year"):
            v = str(ext.get(k) or "").strip()
            if v:
                body[k] = v
        by = str(ext.get("sort") or ext.get("by") or "").strip()
        if by:
            body["sort"] = by
        data = self._api("/getappapi.index/typeFilterVodList?page=%d" % pg, body)
        lst = self._vod_list(data.get("recommend_list"))
        pagecount = pg + 1 if len(lst) >= SEARCH_PAGE_SIZE else pg
        return {
            "list": lst,
            "page": pg,
            "pagecount": max(1, pagecount),
            "limit": len(lst) or SEARCH_PAGE_SIZE,
            "total": 999999,
        }

    # ---------------- 搜索 ----------------
    def searchContent(self, key, quick, pg="1"):
        data = self._api("/getappapi.index/searchList",
                         {"type_id": 0, "keywords": str(key), "page": 1})
        lst = self._vod_list(data.get("search_list"))
        if str(quick).lower() in ("true", "1") and len(lst) > 12:
            lst = lst[:12]
        return {"list": lst}

    # ---------------- 详情 ----------------
    def detailContent(self, array):
        ids = array if isinstance(array, list) else [array]
        vid = str(ids[0] if ids else "").strip()
        if not vid:
            return {"list": []}
        data = self._api("/getappapi.index/vodDetail", {"vod_id": vid})
        vod = data.get("vod")
        if not isinstance(vod, dict):
            return {"list": []}

        play_from, play_url = [], []
        lines = [x for x in (data.get("vod_play_list") or []) if isinstance(x, dict)]
        picked = [x for x in lines
                  if _keep_line(str((x.get("player_info") or {}).get("show") or ""))]
        # 排序：非限额线路优先，其次真正的 4K（限额一律压后，见 _keep_line 注释）
        picked.sort(key=lambda x: (_is_limited(str((x.get("player_info") or {}).get("show") or "")),
                                   0 if str((x.get("player_info") or {}).get("show") or "").strip() == "4K" else 1))
        if not picked:
            # 全片只剩限额线路：不放，否则点进去只能看到广告占位
            return {"list": [{
                "vod_id": vid,
                "vod_name": str(vod.get("vod_name") or ""),
                "vod_pic": str(vod.get("vod_pic") or ""),
                "vod_remarks": "仅限额线路",
                "vod_content": (str(vod.get("vod_content") or "")
                                + "\n\n本片仅有限额线路，需在 App 里扫码领取次数才能播放。"),
                "vod_play_from": "无可用线路",
                "vod_play_url": "提示$该片仅有限额线路，需扫码领取次数",
            }]}
        for line in picked:
            if not isinstance(line, dict):
                continue
            info = line.get("player_info") or {}
            show = str(info.get("show") or "").strip() or "4K"
            show = show + _line_tag(show)
            parse_api = str(info.get("parse") or "").strip()
            urls = line.get("urls") or []
            eps = []
            for u in urls:
                if not isinstance(u, dict):
                    continue
                name = str(u.get("name") or "").strip().replace("$", "_")
                url = str(u.get("url") or "").strip()
                nid = str(u.get("nid") or "").strip()
                token = str(u.get("token") or "").strip()
                if not name or not url:
                    continue
                # 原实现判断的是本集自己的 parse_api_url 是不是 http
                api_url = str(u.get("parse_api_url") or "").strip()
                if re.match(r"^https?://", api_url):
                    play = "%s$%s|%s|%s" % (name, api_url, vod.get("vod_name") or "", nid)
                else:
                    play = "%s$parse_api=%s&url=%s&token=%s|%s|%s" % (
                        name, parse_api, self._encrypt(url), token,
                        vod.get("vod_name") or "", nid)
                eps.append(play)
            if not eps or not show:
                continue
            play_from.append(show)
            play_url.append("#".join(eps))

        pic = str(vod.get("vod_pic") or "")
        return {"list": [{
            "vod_id": vid,
            "vod_name": str(vod.get("vod_name") or ""),
            "vod_pic": pic,
            "vod_remarks": str(vod.get("vod_remarks") or ""),
            "vod_actor": str(vod.get("vod_actor") or ""),
            "vod_director": str(vod.get("vod_director") or ""),
            "vod_content": str(vod.get("vod_content") or ""),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
        }]}

    # ---------------- 播放 ----------------
    def playerContent(self, flag, vid, vip_flags):
        raw = str(vid or "").strip()
        hdr = json.dumps({"User-Agent": UA})

        # 壳回传的是「集名$地址|片名|nid」，先把集名去掉，只留地址
        if "|" in raw:
            segs = raw.split("|")
            if len(segs) >= 3:
                # [集名$地址, 片名, nid]
                raw = segs[0]
            else:
                raw = segs[0]
        if "$" in raw:
            head, _, tail = raw.partition("$")
            # 集名里的 $ 已在详情侧换成 _，这里第一个 $ 就是分隔符
            raw = tail if tail else head

        if raw.startswith("parse_api="):
            # 原实现 edu()：只对 url= 的值做 URL 编码，再交 vodParse 签名请求
            query = re.sub(r"(url=)(.*?)(?=&token|$)",
                           lambda mm: mm.group(1) + urllib.parse.quote_plus(mm.group(2)),
                           raw)
            real = self._vod_parse(query)
            if real.startswith("http"):
                return {"parse": 0, "playUrl": "", "url": real, "header": hdr}
            return {"parse": 1, "playUrl": "", "url": raw, "header": hdr}

        if re.match(r"^https?://.*\.(m3u8|mp4|mkv)", raw, re.I):
            return {"parse": 0, "playUrl": "", "url": raw, "header": hdr}

        if "?url=" in raw or "?key=" in raw:
            # 原实现：先请求解析接口拿 url，返回体里还带 url= 就交给壳嗅探
            try:
                req = urllib.request.Request(raw, headers={"User-Agent": UA})
                txt = urllib.request.urlopen(req, timeout=self.timeout).read().decode("utf-8", "replace")
                real = ""
                try:
                    real = str(json.loads(txt).get("url") or "")
                except Exception:
                    m = re.search(r'"url"\s*:\s*"([^"]+)"', txt)
                    real = m.group(1) if m else ""
                if real.startswith("http"):
                    return {"parse": 1 if "url=" in real else 0,
                            "playUrl": "", "url": real, "header": hdr}
            except Exception:
                pass
            return {"parse": 1, "playUrl": "", "url": raw, "header": hdr}

        if re.match(r"^https?://", raw):
            return {"parse": 1, "playUrl": "", "url": raw, "header": hdr}
        return {"parse": 1, "playUrl": "", "url": raw, "header": hdr}

    def _vod_parse(self, query):
        """POST /getappapi.index/vodParse，body 就是 parse_api=..&url=..&token=..
        明文。响应 data 里是 {json: "<字符串>"}，json 里取 url。"""
        try:
            j = self._post("/getappapi.index/vodParse", query, form=True, sign=True)
            inner = json.loads(self._decrypt(j.get("data") or ""))
        except Exception:
            return ""
        if not isinstance(inner, dict):
            return ""
        raw = inner.get("json")
        if isinstance(raw, str) and raw.strip():
            try:
                return str(json.loads(raw).get("url") or "")
            except Exception:
                m = re.search(r'"url"\s*:\s*"([^"]+)"', raw)
                return m.group(1) if m else ""
        return str(inner.get("url") or "")
