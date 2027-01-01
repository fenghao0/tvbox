# -*- coding: utf-8 -*-
# Hdcre.py v2.0.0 — com.hjmore.hdcre (彩虹短剧, 网关 u.gslock.com)
# 协议(抓包实证):
#   请求 POST x-www-form-urlencoded 明文体
#   请求头 sign=MD5("zD9[bM4~sF4~uY2)"+device_id+cur_time_ms) 大写; token=Fernet串(固定)
#   响应体 base64(AES-256-CBC/PKCS5(key32B, iv16B)) → JSON {code:10000, result:{...}}
#   首页  /api/channel/get_info?psize&channel_id&pn → 模块列表(block_list)
#   筛选  /api/type/get_list → 分类+type/area/year/sort 选项
#   分类  /api/search/screen?area&year&type_id&sort&type&pn → vod 列表
#   搜索  /api/search/result?kw&pn
#   详情  /api/video/result?vod_id=N → vod_collection[]: {id,title_desc,vod_token,cur_time}
#   播放  /api/video/collection?collection_id&vod_token&vod_id&cur_time
#         result.vod_url 为无令牌裸链(直取 403)，可用地址在 result.m3u8_json[].url
import json, base64, hashlib, time, sys, os, re
from urllib.parse import urlencode
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        def __init__(self, query_params=None, t4_api=None):
            self.query_params = query_params or {}
            self.t4_api = t4_api or ''
            self.extend = ''
        def fetch(self, url, params=None, headers=None, cookies=None, timeout=10, **kw):
            import requests
            return requests.get(url, params=params, headers=headers, cookies=cookies, timeout=timeout, verify=False)

try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import unpad
    _HAS_AES = True
except ImportError:
    try:
        from Cryptodome.Cipher import AES
        from Cryptodome.Util.Padding import unpad
        _HAS_AES = True
    except ImportError:
        _HAS_AES = False


class Spider(BaseSpider):
    # 站点域名：这类 App 会周期性换域名（旧域名 302 或直接死），所以这里放候选池，
    # init 时按顺序探活（POST /api/type/get_list 能正常解出数据即算活），首个可用的胜出。
    # 拿到新域名时，只需把新域名加到 HOSTS 最前面，逻辑不用动；也可以在壳里用
    # extend 传 {"host": "https://新域名"} 临时覆盖。
    HOSTS = (
        'https://u.gslock.com',
    )
    HOST = HOSTS[0]
    API = HOST + '/api'
    APP_ID = 'caihongshipin'
    CHANNEL = 'chsp_sp01'
    VERSION = '43000'
    PACKAGE = 'com.hjmore.hdcre'
    DEVICE_ID = '8cbb6c974ebf7b72'
    TOKEN = ('gAAAAABq4EpLs_ySReoENnU7_tCnyeunViEr4eUyMUO7otCXM_FYj6bfGaBxSgkDUZYDz80mbFYeuLtegb26xAn__'
             'KzrD-eeXS9LxGe4H8c0NkxD11PFUmR-kkbghNuz32FlWiYXAaOxM2E1O35fAOIijwiLDrTzCluJsY01VG5AQsRDy'
             'EX0rXEeSb3hujutDm1E6egkVCPYFlNpKLoDuCLj88dwhxpZ3CcXC3GsJYXx1UsbdSzENQSDyV74slBzzqGhV2XGk'
             'w30')
    SIGN_SALT = 'zD9[bM4~sF4~uY2)'
    AES_KEY = base64.b64decode('YVo5JGtVNSVxSTc9eUMyPXpIMiNnTTBAcFg3XndGM2E=')
    AES_IV = base64.b64decode('aFkyJnROM11rRjcsZEw3PQ==')
    UA = 'okhttp/4.11.0'
    HOME_CHANNEL = '608'
    FILTER_KEYS = ('type', 'area', 'year', 'sort')

    def init(self, extend=''):
        self.extend = extend or ''
        self.timeout = 15
        self._cache = {}
        self._types = None
        self.HOST = self._pick_host(self.extend)
        self.API = self.HOST + '/api'
        return {'status': 0}

    # ---------- 域名探活 ----------
    def _pick_host(self, extend):
        """候选域名逐个探活，首个能用 /api/type/get_list 解出数据的胜出。

        全失败时退回默认域名（让上游报错暴露出来，而不是静默换到无效域名）。
        """
        cands = []
        ext_host = ''
        s = str(extend or '').strip()
        if s.startswith('{'):
            try:
                ext_host = str((json.loads(s) or {}).get('host') or '').strip()
            except Exception:
                ext_host = ''
        if ext_host:
            cands.append(ext_host.rstrip('/'))
        for h in self.HOSTS:
            h = str(h or '').strip().rstrip('/')
            if h and h not in cands:
                cands.append(h)
        for h in cands:
            if self._probe_host(h):
                return h
        return cands[0] if cands else self.HOST

    def _probe_host(self, host):
        old_api = self.API
        self.API = host + '/api'
        try:
            obj = self._post('/type/get_list', {})
            if not isinstance(obj, dict):
                return False
            if self._ok(obj):
                return True
            return obj.get('data') is not None
        except Exception:
            return False
        finally:
            self.API = old_api

    def getName(self):
        return '彩虹短剧'

    # ---------- crypto / protocol ----------
    def _aes_dec(self, b64text):
        if not _HAS_AES:
            raise RuntimeError('need pycryptodome (AES)')
        data = base64.b64decode(b64text)
        c = AES.new(self.AES_KEY, AES.MODE_CBC, self.AES_IV)
        return unpad(c.decrypt(data), AES.block_size).decode('utf-8', 'ignore')

    def _headers(self, ct):
        sign = hashlib.md5((self.SIGN_SALT + self.DEVICE_ID + str(ct)).encode()).hexdigest().upper()
        return {
            'User-Agent': self.UA,
            'Content-Type': 'application/x-www-form-urlencoded',
            'app_id': self.APP_ID,
            'channel_code': self.CHANNEL,
            'cur_time': str(ct),
            'device_id': self.DEVICE_ID,
            'package_name': self.PACKAGE,
            'sign': sign,
            'sys_platform': '2',
            'token': self.TOKEN,
            'version': self.VERSION,
        }

    def _post(self, path, form=None):
        form = dict(form or {})
        for k in ('sig', 'nc_token', 'code', 'phone', 'session_id'):
            form.setdefault(k, '')
        ct = int(time.time() * 1000)
        url = self.API + path
        body = urlencode(form)
        hdr = self._headers(ct)
        txt = self._raw_post(url, body, hdr)
        txt = (txt or '').strip()
        if not txt.startswith('{') and not self._looks_b64(txt):
            return None
        if txt.startswith('{'):
            try:
                return json.loads(txt)
            except Exception:
                return None
        try:
            return json.loads(self._aes_dec(txt))
        except Exception:
            return None

    def _looks_b64(self, txt):
        s = (txt or '').strip()
        return len(s) > 32 and len(s) % 4 == 0 and s.isascii() and s[:1].isalnum()

    def _raw_post(self, url, body, hdr):
        # 壳内 fetch 对 POST body 的支持不一致，优先走 urllib，失败再退回壳
        import urllib.request, ssl
        try:
            req = urllib.request.Request(url, data=body.encode('utf-8'), headers=hdr)
            with urllib.request.urlopen(req, timeout=self.timeout,
                                        context=ssl._create_unverified_context()) as r:
                return r.read().decode('utf-8', 'ignore')
        except Exception:
            pass
        rsp = self.fetch(url, headers=hdr, timeout=self.timeout, data=body.encode('utf-8'))
        return rsp.text or ''

    def _ok(self, obj):
        return isinstance(obj, dict) and str(obj.get('code')) == '10000'

    # ---------- parsing ----------
    def _vod(self, n):
        vid = n.get('id') or n.get('vod_id')
        if vid is None:
            return None
        remark = n.get('remarks') or n.get('collection_new_title') or ''
        if n.get('collection_new_title'):
            remark = '更新至%s集' % n['collection_new_title'] if remark == n['collection_new_title'] else remark
        return {'vod_id': str(vid),
                'vod_name': str(n.get('vod_name') or ''),
                'vod_pic': str(n.get('vod_pic') or ''),
                'vod_remarks': str(remark)}

    def _list_from(self, result, limit=40):
        out, seen = [], set()
        stack = [result]
        while stack and len(out) < limit:
            n = stack.pop(0)
            if isinstance(n, dict):
                if n.get('vod_name') and (n.get('id') or n.get('vod_id')):
                    v = self._vod(n)
                    if v and v['vod_id'] not in seen:
                        seen.add(v['vod_id'])
                        out.append(v)
                for key in ('vod_list', 'block_list', 'vod_info'):
                    if isinstance(n.get(key), (list, dict)):
                        stack.append(n[key])
            elif isinstance(n, list):
                stack.extend(n)
        return out[:limit]

    def _play_headers(self):
        # 片源 CDN 对带 Referer 的请求一律 403，只给 UA
        return {'User-Agent': self.UA}

    # ---------- filters ----------
    def _type_list(self):
        if self._types is not None:
            return self._types
        obj = self._post('/type/get_list', {})
        self._types = obj.get('result') if self._ok(obj) else []
        return self._types or []

    def _filters(self):
        out = {}
        for c in self._type_list():
            groups = []
            for m in c.get('msg') or []:
                name = m.get('name')
                if name not in self.FILTER_KEYS:
                    continue
                vals = [{'n': str(x), 'v': '' if str(x) in ('全部', '排序') else str(x)}
                        for x in (m.get('data') or [])]
                if vals:
                    groups.append({'key': name, 'name': name, 'value': vals})
            if groups:
                out[str(c.get('id'))] = groups
        return out

    def _classes(self):
        return [{'type_id': str(c.get('id')), 'type_name': str(c.get('name'))}
                for c in self._type_list() if c.get('id') is not None]

    # ---------- interfaces ----------
    def homeContent(self, filter):
        want = str(filter).lower() in ('true', '1', 'yes')
        classes = self._classes()
        if not classes:
            classes = [{'type_id': '2', 'type_name': '连续剧'},
                       {'type_id': '1', 'type_name': '电影'},
                       {'type_id': '31', 'type_name': '短剧'}]
        return {'class': classes,
                'filters': self._filters() if want else {},
                'list': self.homeVideoContent().get('list', [])}

    def homeVideoContent(self):
        lst = []
        try:
            obj = self._post('/channel/get_info',
                             {'psize': '100', 'channel_id': self.HOME_CHANNEL, 'pn': '1'})
            if self._ok(obj):
                lst = self._list_from(obj.get('result'), 40)
        except Exception:
            pass
        return {'list': lst}

    def _extend(self, extend):
        if isinstance(extend, str):
            try:
                extend = json.loads(extend) if extend.strip() else {}
            except Exception:
                extend = {}
        extend = extend or {}
        return {k: str(extend.get(k) or '').strip() for k in self.FILTER_KEYS}

    def categoryContent(self, tid, pg, filter, extend):
        pg = max(1, int(pg or 1))
        fl = self._extend(extend)
        form = {'area': fl['area'], 'year': fl['year'], 'type_id': str(tid),
                'sort': fl['sort'], 'type': fl['type'], 'pn': str(pg)}
        obj = self._post('/search/screen', form)
        lst = self._list_from(obj.get('result'), 40) if self._ok(obj) else []
        has_more = len(lst) >= 20
        return {'list': lst, 'page': pg,
                'pagecount': pg + 1 if has_more else pg,
                'limit': 20, 'total': 999999}

    # ---------- 多季剧的翻页合并（2027-01-01） ----------
    # 现象：《万妖图录传》搜出来缺「第四季」。实测本站收录了全部 16 季，
    # 但同一季被不同上传者重复收录（第一页里第七/九/十/六/八季各两份），
    # 重复条目占掉首屏格子，把第四季挤到第 2 页（第 2 页第一条就是它）。
    # 处理：第 1 页出现「同季重复」或「季号有缺口」时自动再取第 2 页，
    # 合并后按「主标题+季号」去重（同季保留排在前面的那条），不必改文件名。
    _SEASON_RE = re.compile(u'第\\s*([0-9]{1,3}|[一二三四五六七八九十]{1,3})\\s*[季部]')
    _CN_NUM = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}

    def _season_no(self, name):
        m = self._SEASON_RE.search(str(name or ''))
        if not m:
            return 0
        s = m.group(1)
        if s.isdigit():
            return int(s)
        if s == '十':
            return 10
        if s.startswith('十'):
            return 10 + self._CN_NUM.get(s[1:2], 0)
        if s.endswith('十'):
            return self._CN_NUM.get(s[0:1], 0) * 10
        if '十' in s:
            a, b = s.split('十', 1)
            return self._CN_NUM.get(a, 0) * 10 + self._CN_NUM.get(b[:1], 0)
        return self._CN_NUM.get(s, 0)

    def _season_base(self, name):
        return self._SEASON_RE.sub('', str(name or '')).strip(u' ：:·-—_　')

    def _need_more(self, lst):
        """同主标题出现重复季号，或 1..max 有季号缺口 → 值得再取一页。"""
        grp = {}
        for v in lst:
            nm = str(v.get('vod_name') or '')
            no = self._season_no(nm)
            if no <= 0:
                continue
            grp.setdefault(self._season_base(nm), []).append(no)
        for _b, nos in grp.items():
            if len(nos) != len(set(nos)):
                return True
            if len(set(nos)) >= 2:
                mx = min(max(nos), 30)
                if set(range(1, mx + 1)) - set(nos):
                    return True
        return False

    def _season_dedupe(self, lst):
        """同一主标题的同一季只留一条（不同上传者的重复条目），无季号的按 vod_id 保留。"""
        out, seen = [], set()
        for v in lst:
            nm = str(v.get('vod_name') or '')
            no = self._season_no(nm)
            k = (self._season_base(nm), no) if no > 0 else ('#', str(v.get('vod_id') or id(v)))
            if k in seen:
                continue
            seen.add(k)
            out.append(v)
        return out

    def searchContent(self, key, quick, pg=1):
        pg = max(1, int(pg or 1))
        obj = self._post('/search/result', {'kw': str(key or ''), 'pn': str(pg)})
        lst = self._list_from(obj.get('result'), 12 if quick else 40) if self._ok(obj) else []
        # 首屏有重复季/季号缺口时补取第 2 页（只在第 1 页做，翻页时不再合并）
        _q = str(quick).lower() in ('true', '1')
        _merged = False
        if lst and not _q and pg == 1 and self._need_more(lst):
            try:
                obj2 = self._post('/search/result', {'kw': str(key or ''), 'pn': '2'})
                if self._ok(obj2):
                    lst = lst + self._list_from(obj2.get('result'), 40)
                    _merged = True
            except Exception:
                pass
        if lst and not _q:
            lst = self._season_dedupe(lst)
        # 已把第 2 页并进来，就不再让壳继续往后翻（避免重复同一批结果）
        pagecount = pg if _merged else (pg + 1 if len(lst) >= 20 else pg)
        return {'list': lst, 'page': pg, 'pagecount': pagecount,
                'limit': 20, 'total': 999999}

    def detailContent(self, ids):
        vid = str((ids or [''])[0]).lstrip('/')
        vod = {'vod_id': vid, 'vod_name': '', 'vod_pic': '', 'vod_content': '',
               'vod_play_from': '彩虹短剧', 'vod_play_url': ''}
        obj = self._post('/video/result', {'vod_id': vid})
        if not self._ok(obj) or not isinstance(obj.get('result'), dict):
            return {'list': [vod]}
        r = obj['result']
        vod['vod_name'] = str(r.get('vod_name') or '')
        vod['vod_pic'] = str(r.get('vod_pic') or '')
        vod['vod_content'] = str(r.get('vod_blurb') or '')
        vod['vod_actor'] = str(r.get('vod_actor') or '')
        vod['vod_director'] = str(r.get('vod_director') or '')
        vod['vod_year'] = str(r.get('vod_year') or '')
        vod['vod_area'] = str(r.get('vod_area') or '')
        vod['vod_remarks'] = str(r.get('collection_new_title') or '')
        vod['type_name'] = str(r.get('vod_tag') or '')
        eps = []
        for c in (r.get('vod_collection') or []):
            eid, tok = str(c.get('id') or ''), str(c.get('vod_token') or '')
            ct = str(c.get('cur_time') or '')
            title = str(c.get('title_desc') or c.get('title') or eid).replace('$', '_')
            if eid and tok and ct:
                eps.append('%s$%s@%s@%s@%s' % (title, vid, eid, tok, ct))
        if eps:
            line = '#'.join(eps)
            vod['vod_play_from'] = '线路1 备用高清$$$线路2 备用高清2'
            vod['vod_play_url'] = line + '$$$' + line
        return {'list': [vod]}

    def _play_urls(self, r):
        """App 两条线路：m3u8_json 带令牌链 + out_vod_url 裸链，均在同一 CDN。"""
        urls = []
        try:
            for item in json.loads(r.get('m3u8_json') or '[]'):
                u = str(item.get('url') or '').strip()
                if u.startswith('http'):
                    urls.append(u)
        except Exception:
            pass
        plain = str(r.get('out_vod_url') or '').strip()
        if plain.startswith('http') and plain not in urls:
            urls.append(plain)
        return urls

    def _player(self, url):
        return {'parse': 0, 'jx': 0, 'url': url,
                'header': json.dumps(self._play_headers(), ensure_ascii=False)}

    def playerContent(self, flag, vid, vip_flags):
        parts = str(vid).split('@')
        if len(parts) < 3:
            return {'parse': 1, 'jx': 0, 'url': '', 'header': '{}'}
        vod_id, eid, tok = parts[0], parts[1], parts[2]
        cur = parts[3] if len(parts) > 3 and parts[3] else int(time.time())
        obj = self._post('/video/collection',
                         {'collection_id': eid, 'vod_token': tok,
                          'vod_id': vod_id, 'cur_time': str(cur)})
        r = obj.get('result') if self._ok(obj) else None
        if not isinstance(r, dict):
            return {'parse': 1, 'jx': 0, 'url': '', 'header': '{}'}
        urls = self._play_urls(r)
        if not urls:
            return {'parse': 1, 'jx': 0, 'url': '', 'header': '{}'}
        # flag 形如「线路1 备用高清」，按序号落位
        idx = 0
        for seg in str(flag or '').replace('$$$', ' ').split(' '):
            digits = ''.join(ch for ch in seg if ch.isdigit())
            if digits:
                idx = max(0, int(digits) - 1)
                break
        return self._player(urls[idx] if idx < len(urls) else urls[0])

    def isVideoFormat(self, url):
        return True

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return None
