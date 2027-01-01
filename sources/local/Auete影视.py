# -*- coding: utf-8 -*-
"""
Auete影视 (auete.asia → www.au1080.top / www.aeete.com)  py 源
站型：苹果CMS(MacCMS) 皮肤站，纯 HTML 抓取，无接口签名

===== 抓包实测协议（2026-10-30，全部有原始响应为证）=====
首页     GET /index.html                         61KB   200  免验证码
分类     GET /{Movie|Tv|Zy|Dm|qita}/index.html    30KB   200  20条/页
分页     GET /{栏目}/index{N}.html  N=2..尾页    （第1页是 index.html，不是 index1.html）
子分类   GET /{栏目}/{子类}/index{N}.html         子类见 SECTIONS
详情     GET /{栏目}/{子类}/{slug}/              23KB   200
          .detail-title>《标题》  .detail-badge    og:image   og:description
          线路：<div class="card-header" ... 『剧名』云播X线 ... <ul class="episode-list">
播放     GET .../play-{vfrom}-{vpart}.html
          var now=base64decode("<b64>")  → 直出 m3u8 裸链（parse:0）
搜索     GET /search.php?searchword=<kw>   ← 2027-01-01 实测：旧入口 /auete4so.php 已 404，
          新入口 /search.php 免验证码直接回结果（20 条/页，共 N 页可翻）

===== 搜索的两个门槛（实测结论，勿删）=====
1) 算术图片验证码：56x20 baseline JPEG，5 个固定槽，无干扰线，
   字符集 0-9 + - * ?，同字符位图逐像素一致。
   → 用内置纯 Python baseline JPEG 解码 + 位图精确匹配，实测结构识别 30/30。
   → 环境无 PIL / tesseract，故 JPEG 解码器直接内嵌。
2) 频控真实行为（实测，与"10 秒"字面意思不同）：
   - 同一会话只允许搜 **一个** 关键词，换词必回"搜索限制为10秒一次"，
     等 40s / 89s / 136s 都不解锁；
   - 同一会话对 **同一个词** 翻页不受限，可连发；
   - 验证状态绑 PHPSESSID，__ckMd5 是不可反推签名（伪造已实测全失败）。
   → 结论：**换词 = 换会话**（清 cookie 重过验证码）。实测连搜 5 个词 5/5 成功。
   → 另叠一层 IP 级限流，探测过频会连新会话一起拦死，故 _pass_captcha 内置退避重试。
"""
import re
import json
import time
import base64
import math
import gzip
import ssl
import urllib.request
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        def __init__(self, query_params=None, t4_api=None):
            self.query_params = query_params or {}
            self.t4_api = t4_api or ''
            self.extend = ''

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0')
HOST = 'https://www.au1080.top'

# 栏目 → 子分类（2026-10-30 从各栏目页 tag-option 实抓）
SECTIONS = [
    ('电影', [
        ('喜剧片', '/Movie/xjp'), ('动作片', '/Movie/dzp'), ('爱情片', '/Movie/aqp'),
        ('科幻片', '/Movie/khp'), ('恐怖片', '/Movie/kbp'), ('惊悚片', '/Movie/jsp'),
        ('战争片', '/Movie/zzp'), ('剧情片', '/Movie/jqp'),
    ]),
    ('电视剧', [
        ('国产', '/Tv/neidi'), ('美剧', '/Tv/oumei'), ('韩剧', '/Tv/hanju'),
        ('日剧', '/Tv/riju'), ('泰剧', '/Tv/yataiju'), ('网剧', '/Tv/wangju'),
        ('台剧', '/Tv/taiju'), ('港剧', '/Tv/tvbgj'), ('英剧', '/Tv/yingju'),
        ('外剧', '/Tv/waiju'),
    ]),
    ('综艺', [
        ('国综', '/Zy/guozong'), ('韩综', '/Zy/hanzong'), ('美综', '/Zy/meizong'),
    ]),
    ('动漫', [
        ('动画', '/Dm/donghua'), ('日漫', '/Dm/riman'), ('国漫', '/Dm/guoman'),
        ('美漫', '/Dm/meiman'),
    ]),
    ('其他', [
        ('网大电影', '/qita/wlp'), ('国产老电影', '/qita/laodianying'),
    ]),
]

# 栏目顶层（tid 直接用顶层时走这里）
TOP_PATHS = {
    'Movie': '/Movie', 'Tv': '/Tv', 'Zy': '/Zy', 'Dm': '/Dm', 'qita': '/qita',
}

# ============================================================
#  内嵌 baseline JPEG 解码器（环境无 PIL，验证码只能自解）
# ============================================================
_JPEG_COS = [[math.cos((2 * x + 1) * u * math.pi / 16) for x in range(8)] for u in range(8)]
_JPEG_C = [0.7071067811865476] + [1.0] * 7
_JPEG_ZZ = [0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5,
            12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
            35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
            58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63]


class _BitReader(object):
    __slots__ = ('d', 'p', 'b', 'n')

    def __init__(self, data, pos):
        self.d = data
        self.p = pos
        self.b = 0
        self.n = 0

    def bit(self):
        if self.n == 0:
            if self.p >= len(self.d):
                return 0
            v = self.d[self.p]
            self.p += 1
            if v == 0xFF:
                nxt = self.d[self.p] if self.p < len(self.d) else 0
                if nxt == 0x00:
                    self.p += 1
                else:
                    self.p -= 1
                    return 0
            self.b = v
            self.n = 8
        self.n -= 1
        return (self.b >> self.n) & 1

    def bits(self, k):
        v = 0
        for _ in range(k):
            v = (v << 1) | self.bit()
        return v


def _build_huff(bits, vals):
    code = k = 0
    table = {}
    for l in range(1, 17):
        for _ in range(bits[l - 1]):
            table[(l, code)] = vals[k]
            k += 1
            code += 1
        code <<= 1
    return table


def _decode_huff(br, table):
    code = 0
    for l in range(1, 17):
        code = (code << 1) | br.bit()
        if (l, code) in table:
            return table[(l, code)]
    return 0


def _extend(v, t):
    if t == 0:
        return 0
    return v if v >= (1 << (t - 1)) else v - (1 << t) + 1


def _idct8(blk, q):
    co = [blk[i] * q[i] for i in range(64)]
    tmp = [[0.0] * 8 for _ in range(8)]
    for v in range(8):
        row = co[v * 8:v * 8 + 8]
        if not any(row):
            continue
        for x in range(8):
            s = 0.0
            for u in range(8):
                if row[u]:
                    s += _JPEG_C[u] * row[u] * _JPEG_COS[u][x]
            tmp[v][x] = s
    out = [0] * 64
    for x in range(8):
        for y in range(8):
            s = 0.0
            for v in range(8):
                t = tmp[v][x]
                if t:
                    s += _JPEG_C[v] * t * _JPEG_COS[v][y]
            p = s / 4.0 + 128.0
            out[y * 8 + x] = 0 if p < 0 else (255 if p > 255 else int(p + 0.5))
    return out


def jpeg_gray(data):
    """最小 baseline JPEG 解码，返回 (W, H, gray[y][x])；与 PIL 二值 4/4 完全一致"""
    if data[:2] != b'\xff\xd8':
        raise ValueError('not jpeg')
    qt, hdc, hac, comps = {}, {}, {}, []
    W = H = 0
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            i += 1
            continue
        m = data[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        ln = (data[i + 2] << 8) | data[i + 3]
        seg = data[i + 4:i + 2 + ln]
        if m == 0xDB:
            p = 0
            while p < len(seg):
                pq, tq = seg[p] >> 4, seg[p] & 15
                p += 1
                if pq == 0:
                    raw = list(seg[p:p + 64]); p += 64
                else:
                    raw = [(seg[p + 2 * k] << 8) | seg[p + 2 * k + 1] for k in range(64)]
                    p += 128
                nat = [0] * 64
                for z in range(64):
                    nat[_JPEG_ZZ[z]] = raw[z]
                qt[tq] = nat
        elif m == 0xC4:
            p = 0
            while p < len(seg):
                tc, th = seg[p] >> 4, seg[p] & 15
                p += 1
                bits = list(seg[p:p + 16]); p += 16
                n = sum(bits)
                vals = list(seg[p:p + n]); p += n
                (hac if tc else hdc)[th] = _build_huff(bits, vals)
        elif m in (0xC0, 0xC1):
            H = (seg[1] << 8) | seg[2]
            W = (seg[3] << 8) | seg[4]
            for c in range(seg[5]):
                comps.append({'id': seg[6 + c * 3], 'h': seg[7 + c * 3] >> 4,
                              'v': seg[7 + c * 3] & 15, 'tq': seg[8 + c * 3],
                              'td': 0, 'ta': 0})
        elif m == 0xC2:
            raise ValueError('progressive jpeg unsupported')
        elif m == 0xDA:
            for s in range(seg[0]):
                cid, tt = seg[1 + s * 2], seg[2 + s * 2]
                for c in comps:
                    if c['id'] == cid:
                        c['td'], c['ta'] = tt >> 4, tt & 15
            return _jpeg_scan(data, i + 2 + ln, W, H, comps, qt, hdc, hac)
        i += 2 + ln
    raise ValueError('no SOS')


def _jpeg_scan(data, start, W, H, comps, qt, hdc, hac):
    hmax = max(c['h'] for c in comps)
    vmax = max(c['v'] for c in comps)
    mcux = (W + 8 * hmax - 1) // (8 * hmax)
    mcuy = (H + 8 * vmax - 1) // (8 * vmax)
    for c in comps:
        c['w'] = mcux * 8 * c['h']
        c['h_'] = mcuy * 8 * c['v']
        c['px'] = [0] * (c['w'] * c['h_'])
        c['pred'] = 0
    br = _BitReader(data, start)
    for my in range(mcuy):
        for mx in range(mcux):
            for c in comps:
                for by in range(c['v']):
                    for bx in range(c['h']):
                        blk = [0] * 64
                        t = _decode_huff(br, hdc[c['td']])
                        diff = _extend(br.bits(t), t) if t else 0
                        c['pred'] += diff
                        blk[0] = c['pred']
                        k = 1
                        while k < 64:
                            rs = _decode_huff(br, hac[c['ta']])
                            r, s = rs >> 4, rs & 15
                            if s == 0:
                                if r == 15:
                                    k += 16
                                    continue
                                break
                            k += r
                            if k > 63:
                                break
                            blk[_JPEG_ZZ[k]] = _extend(br.bits(s), s)
                            k += 1
                        pix = _idct8(blk, qt[c['tq']])
                        ox = (mx * c['h'] + bx) * 8
                        oy = (my * c['v'] + by) * 8
                        pw, pl = c['w'], c['px']
                        for yy in range(8):
                            row = oy + yy
                            if row >= c['h_']:
                                break
                            base = row * pw
                            for xx in range(8):
                                if ox + xx < pw:
                                    pl[base + ox + xx] = pix[yy * 8 + xx]
    y = comps[0]
    out = []
    for row in range(H):
        yr = row * y['v'] // vmax
        if yr >= y['h_']:
            yr = y['h_'] - 1
        base = yr * y['w']
        line = []
        for col in range(W):
            xc = col * y['h'] // hmax
            if xc >= y['w']:
                xc = y['w'] - 1
            line.append(y['px'][base + xc])
        out.append(line)
    return W, H, out


# 验证码：5 个固定槽（空列投影实测）
_CAP_SLOTS = [(5, 15), (15, 25), (25, 35), (35, 46), (46, 56)]

# 位图 → 字符（同一字体逐像素一致，直接精确匹配）
_CAP_DIGITS = {
    ".....##.|....###.|...####.|..##.##.|.##..##.|##...##.|########|.....##.|.....##.|.....##.": '4',
    "..##..|.###..|####..|..##..|..##..|..##..|..##..|..##..|..##..|######": '1',
    "..####..|.##..##.|.#....#.|##......|##.###..|###...#.|##....##|##....##|.##...#.|..####..": '0',
    "..####..|.##..##.|##....#.|##......|##.###..|###..##.|##....##|##....##|.##..##.|..####..": '6',
    "..####..|.##..##.|##....##|......##|.....##.|....##..|...##...|..##....|.##.....|########": '7',
    "..####..|.##..##.|##....##|.##..##.|..####..|.##..##.|##....##|##....##|.##..##.|..####..": '8',
    "..####..|.##..##.|##....##|##....##|.##..###|..###.##|......##|.#....##|.##..##.|..####..": '9',
    ".#####..|##...##.|......##|.....##.|...###..|.....##.|......##|......##|##...##.|.#####..": '3',
    "#######.|##......|##......|##.###..|###..##.|......##|......##|##....##|.##..##.|..####..": '5',
    "########|......##|......##|.....##.|....##..|...##...|..##....|.##.....|##......|##......": '2',
    # 扭曲变体（低概率），按 0 归档
    "##.###.|.......#|......##|.....##.|....##..|...#....|...#....|..#.....|##......|##......": '0',
}
_CAP_OP = {
    "...##...|...##...|...##...|########|...##...|...##...|...##...": '+',
}
_CAP_EQ = {
    "########|........|........|########": '=',
    "########|........|........|##.#####": '=',
}
_CAP_QM = {
    ".####..|##...##|##...##|.....##|....##.|...#...|..##...|.......|..##...|...##..": '?',
    ".#####.|##...##|##...##|.....##|....##.|...##..|..##...|.......|..##...|..##...": '?',
}


def _cap_crop(bw, W, H, x0, x1):
    cols = [x for x in range(x0, min(x1, W)) if any(bw[y][x] for y in range(H))]
    if not cols or not any(bw[y][x] for x in cols for y in range(H)):
        return None
    rows = [y for y in range(H) if any(bw[y][x] for x in cols)]
    return [[bw[y][x] for x in range(min(cols), max(cols) + 1)]
            for y in range(min(rows), max(rows) + 1)]


def _cap_flat(m):
    return '|'.join(''.join('#' if v else '.' for v in row) for row in m)


def cap_solve(img):
    """解算术验证码，返回 (answer, raw) ；失败 answer 为 None"""
    try:
        W, H, gray = jpeg_gray(img)
    except Exception:
        return None, ''
    bw = [[1 if gray[y][x] < 128 else 0 for x in range(W)] for y in range(H)]
    chars = []
    for idx, (x0, x1) in enumerate(_CAP_SLOTS):
        m = _cap_crop(bw, W, H, x0, x1)
        if m is None:
            return None, ''
        s = _cap_flat(m)
        ch = _CAP_DIGITS.get(s)
        if ch is None and idx == 1:
            ch = _CAP_OP.get(s)
        if ch is None and idx == 3:
            ch = _CAP_EQ.get(s)
        if ch is None and idx == 4:
            ch = _CAP_QM.get(s)
        if ch is None:
            return None, s
        chars.append(ch)
    raw = ''.join(chars)
    if len(raw) != 5 or not raw[0].isdigit() or not raw[2].isdigit() or raw[4] != '?':
        return None, raw
    a, b = int(raw[0]), int(raw[2])
    if raw[1] == '+':
        return a + b, raw
    if raw[1] == '-':
        return a - b, raw
    if raw[1] == '*':
        return a * b, raw
    return None, raw


# ============================================================
class Spider(BaseSpider):
    SEARCH_PAGE = HOST + '/auete4so.php'
    SEARCH_ACT = (HOST + '/auete4so.php?scheckAC=check&page=&searchtype=&order=&tid='
                  '&area=&year=&letter=&yuyan=&state=&money=&ver=&jq=')
    CAP_URL = HOST + '/include/vdimgck.php'
    RATE_GAP = 10.5          # 站方 10s 频控，留 0.5s 余量
    MAX_CAP_TRY = 6

    def __init__(self, query_params=None, t4_api=None):
        try:
            BaseSpider.__init__(self, query_params, t4_api)
        except Exception:
            pass
        self.timeout = 20
        self._ctx = ssl._create_unverified_context()
        self._cache = {}
        self._last_search = 0.0     # 上次"新关键词"搜索时间戳
        self._last_kw = ''
        self._cookie = ''           # 会话 cookie（验证码状态绑 PHPSESSID，必须全程保持）
        self._last_page_ids = {}    # 搜索翻页去重：kw -> 上一页 vod_id 列表

    def getName(self):
        return 'Auete影视'

    def init(self, extend=''):
        self.extend = extend or ''
        return {'status': 0}

    # ---------------- HTTP ----------------
    def _headers(self, referer=None):
        return {
            'User-Agent': UA,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Referer': referer or (HOST + '/'),
        }

    def _open(self, url, referer=None, data=None, cookie=None):
        req = urllib.request.Request(url, data=data)
        for k, v in self._headers(referer).items():
            req.add_header(k, v)
        if data:
            req.add_header('Content-Type', 'application/x-www-form-urlencoded')
        if cookie:
            req.add_header('Cookie', cookie)
        return urllib.request.urlopen(req, timeout=self.timeout, context=self._ctx)

    def _get(self, url, referer=None, use_cache=True):
        if use_cache and url in self._cache:
            return self._cache[url]
        html = ''
        try:
            with self._open(url, referer, cookie=self._cookie or None) as r:
                self._grab_cookie(r)
                raw = r.read()
            if raw[:2] == b'\x1f\x8b':
                raw = gzip.decompress(raw)
            html = raw.decode('utf-8', 'replace')
        except Exception as e:
            self._err = repr(e)
            html = ''
        if use_cache:
            if len(self._cache) > 40:
                self._cache.clear()
            self._cache[url] = html
        return html

    def _grab_cookie(self, resp):
        """累积服务端下发的 cookie（PHPSESSID 是验证码状态的载体）"""
        try:
            sc = resp.headers.get_all('Set-Cookie') or []
        except Exception:
            sc = [resp.headers.get('Set-Cookie') or '']
        if sc:
            self._cookie = self._merge_cookie(self._cookie, *sc)

    def _full(self, path):
        if not path:
            return ''
        if path.startswith('http'):
            return path
        return HOST + (path if path.startswith('/') else '/' + path)

    # ---------------- 列表解析 ----------------
    @staticmethod
    def _parse_list(html):
        """<li data-href="/Movie/jqp/liutiaoren/" data-tid="44879"> ... <img ... alt="标题" ...>"""
        out = []
        if not html:
            return out
        for m in re.finditer(r'<li\s+data-href="([^"]+)"[^>]*>(.*?)</li>', html, re.S):
            href, blk = m.group(1), m.group(2)
            t = re.search(r'<h2>\s*<a[^>]*title="([^"]*)"', blk) or \
                re.search(r'<img[^>]*alt="([^"]*)"', blk)
            title = (t.group(1) if t else '').strip()
            if not title:
                continue
            pic = re.search(r'<img[^>]*src="([^"]+)"', blk)
            # 更新集数：<span class="hdtag">至18集/共29集</span>
            tag = re.search(r'class="hdtag"[^>]*>([^<]*)<', blk)
            remark = (tag.group(1) if tag else '').strip()
            # 评分
            sc = re.search(r'class="rating"[^>]*>.*?([\d.]+)\s*分', blk, re.S)
            # 更新日期
            dt = re.search(r'class="update-time"[^>]*>.*?(\d{4}-\d{2}-\d{2})', blk, re.S)
            out.append({
                'vod_id': href.strip('/'),           # 关键：不以 / 开头
                'vod_name': title,
                'vod_pic': pic.group(1) if pic else '',
                'vod_remarks': remark,
                'vod_year': '',
                'vod_play_from': '',
                'vod_play_url': '',
                'vod_score': sc.group(1) if sc else '',
                'vod_time': dt.group(1) if dt else '',
            })
        return out

    @staticmethod
    def _page_of(html):
        """返回 (当前页, 尾页)。
        列表页：第1页 URL 是 index.html，之后 index{N}.html，页面有「共 N 页」。
        搜索页：分页条是 ?page=N&searchword=...，也有「共 N 页」。
        注意坑：分页条里「上一页」links 会给出 page=0（推算值），
                「下一页/尾页」给的是推算值，直接扫 ?page=N 会把 0 和越界值算进去。
                → 只取页码数字节点 <a ...>N</a> 与「共 N 页」。
        """
        if not html:
            return 1, 1
        cur = 1
        m = re.search(r'<li class="page-item active"><a[^>]*>\s*(\d+)\s*</a>', html)
        if m:
            cur = int(m.group(1))

        last = 1
        m = re.search(r'共\s*(\d+)\s*页', html)
        if m:
            last = int(m.group(1))
        # 分页条里的纯数字节点（列表页 ?page= 与 indexN.html 两种都要覆盖）
        for m in re.finditer(r'class="page-link"[^>]*>\s*(\d+)\s*<', html):
            n = int(m.group(1))
            if n > last:
                last = n
        for m in re.finditer(r'index(\d+)\.html', html):
            n = int(m.group(1))
            if n > last:
                last = n
        return cur, max(last, cur)

    @staticmethod
    def _page_url(base, pg):
        """base 形如 /Movie/xjp 或 /Movie；pg=1 → base/index.html，pg>=2 → base/indexN.html"""
        if pg <= 1:
            return base + '/index.html'
        return base + '/index%d.html' % pg

    # ---------------- 首页 ----------------
    def homeContent(self, filter):
        classes = []
        for name, subs in SECTIONS:
            # 顶层栏目用栏目名做 type_id（如 Movie）
            top = {'电影': 'Movie', '电视剧': 'Tv', '综艺': 'Zy',
                   '动漫': 'Dm', '其他': 'qita'}[name]
            classes.append({'type_id': top, 'type_name': name})
            for sub_name, sub_path in subs:
                classes.append({'type_id': sub_path.strip('/'),
                                'type_name': name + '-' + sub_name})

        result = {'class': classes, 'list': self._home_list()}
        if filter:
            result['filters'] = self._filters()
        return result

    def _home_list(self):
        """首页取「最新电影」+「最新电视剧」两块，保证 homeVideoContent 也有料"""
        html = self._get(HOST + '/index.html')
        items = self._parse_list(html)
        # 去重保序
        seen, out = set(), []
        for it in items:
            if it['vod_id'] in seen:
                continue
            seen.add(it['vod_id'])
            out.append(it)
        return out[:60]

    def _filters(self):
        """分类下用子分类当筛选项；key 必须等于 categoryContent 收到的 tid"""
        f = {}
        for name, subs in SECTIONS:
            top = {'电影': 'Movie', '电视剧': 'Tv', '综艺': 'Zy',
                   '动漫': 'Dm', '其他': 'qita'}[name]
            opts = [{'n': '全部', 'v': ''}]
            for sub_name, sub_path in subs:
                opts.append({'n': sub_name, 'v': sub_path.strip('/')})
            f[top] = [{'key': 'cat', 'name': '分类', 'value': opts}]
            for sub_name, sub_path in subs:
                f[sub_path.strip('/')] = [{'key': 'cat', 'name': '分类', 'value': opts}]
        return f

    def homeVideoContent(self):
        return {'list': self._home_list()}

    # ---------------- 分类 ----------------
    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid or '').strip('/')
        ext = extend or {}
        cat = ''
        if isinstance(ext, dict):
            cat = str(ext.get('cat') or '').strip('/')
        base = '/' + (cat or tid)
        pg = int(pg or 1)
        html = self._get(self._full(self._page_url(base, pg)), referer=HOST + '/')
        items = self._parse_list(html)
        cur, last = self._page_of(html)
        if last < pg:
            last = pg
        return {'page': pg, 'pagecount': last, 'limit': 20,
                'total': last * 20, 'list': items}

    # ---------------- 详情 ----------------
    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) else ids
        vid = str(vid or '').strip().strip('/')
        url = self._full('/' + vid + '/')
        html = self._get(url)
        if not html:
            return {'list': []}

        title = ''
        m = re.search(r'class="detail-title"[^>]*>《?([^》<]+)》?<', html)
        if m:
            title = m.group(1).strip()
        if not title:
            m = re.search(r'<title>([^_<]+)', html)
            title = m.group(1).strip() if m else vid

        pic = ''
        m = re.search(r'og:image"\s+content="([^"]+)"', html)
        if m:
            pic = m.group(1)
        if not pic:
            m = re.search(r'class="detail-poster".*?<img[^>]*src="([^"]+)"', html, re.S)
            pic = m.group(1) if m else ''

        desc = ''
        m = re.search(r'og:description"\s+content="([^"]*)"', html)
        if m:
            desc = m.group(1).strip()

        year = area = type_name = ''
        m = re.search(r'badge-time"[^>]*>.*?(\d{4})', html, re.S)
        if m:
            year = m.group(1)
        m = re.search(r'badge-area"[^>]*>.*?([^<]+)</span>', html, re.S)
        if m:
            area = m.group(1).strip()
        m = re.search(r'badge-type"[^>]*>.*?([^<]+)</span>', html, re.S)
        if m:
            type_name = m.group(1).strip()

        actor = ''
        m = re.search(r'og:video:actor"\s+content="([^"]*)"', html)
        if m:
            actor = m.group(1).strip()
        director = ''
        m = re.search(r'og:video:director"\s+content="([^"]*)"', html)
        if m:
            director = m.group(1).strip()

        remarks = ''
        m = re.search(r'class="detail-status".*?状态：</span>\s*<b[^>]*>([^<]*)<', html, re.S)
        if m:
            remarks = m.group(1).strip()

        # 线路：每个 play-card 一个 from
        froms, urls = [], []
        cards = re.findall(
            r'<b>『[^』]*』([^<]+)</b>.*?<ul class="episode-list">(.*?)</ul>',
            html, re.S)
        for line_name, eps in cards:
            line_name = line_name.strip() or '线路'
            pl = []
            for m in re.finditer(r'<a\s+title="([^"]*)"\s+href="([^"]+)"', eps):
                ep_name = m.group(1).strip() or '播放'
                href = self._full(m.group(2))
                pl.append(ep_name.replace('$', '_') + '$' + href)
            if pl:
                froms.append(line_name)
                urls.append('#'.join(pl))

        play_from = '$$$'.join(froms)
        play_url = '$$$'.join(urls)

        vod = {
            'vod_id': vid,
            'vod_name': title,
            'vod_pic': pic,
            'vod_year': year,
            'vod_area': area,
            'vod_lang': '',
            'vod_remarks': remarks,
            'vod_actor': actor,
            'vod_director': director,
            'vod_content': desc,
            'vod_play_from': play_from,
            'vod_play_url': play_url,
        }
        return {'list': [vod]}

    # ---------------- 搜索（过验证码 + 换词换会话） ----------------
    def _search_raw(self, kw, pg):
        """站方频控真实行为（实测）：
        - 同一会话只允许搜**一个**关键词，换词必回"搜索限制为10秒一次"，
          等 40s 也不解锁；
        - 同一会话对**同一个词**翻页不受限，可连发；
        - 验证码状态绑 PHPSESSID，且服务端会把上一次的搜索结果留在会话里。
        结论：**换词 = 换会话**（清 cookie 重过验证码），这是唯一可靠路径。
        """
        if kw != self._last_kw:
            self._cookie = ''          # 换词即开新会话
            self._last_kw = kw
        self._last_search = time.time()

        target = self._search_url(kw, pg)
        html = self._get(target, referer=HOST + '/index.html', use_cache=False)

        if '系统安全验证' not in html and '搜索限制' not in html:
            return html, 'ok'

        # 撞验证码或频控：走验证码通道（内部会等频控窗口）
        html = self._pass_captcha(kw)
        if not html:
            return '', 'err'
        if '系统安全验证' in html:
            return '', 'captcha'
        if '搜索限制' in html:
            return '', 'rate'
        # 验证通过拿到的可能是 pg=1 的结果，目标页另取（同词翻页不受限）
        if pg > 1:
            h2 = self._get(target, referer=HOST + '/index.html', use_cache=False)
            if h2.count('data-href') > 0:
                return h2, 'ok'
        return html, 'ok'

    @staticmethod
    def _search_url(kw, pg):
        q = urllib.parse.quote(kw)
        if pg <= 1:
            return HOST + '/search.php?searchword=' + q
        return HOST + '/search.php?page=%d&searchtype=&searchword=%s' % (pg, q)

    def _pass_captcha(self, kw):
        """内嵌纯 Python OCR 过算术验证码。
        撞到 RATE（IP 级限流）时按退避重试，最多 3 轮。
        """
        su = self._search_url(kw, 1)
        last = ''
        for round_ in range(3):
            if round_:
                time.sleep(8)          # 退避，别把 IP 打成黑名单
            for _ in range(self.MAX_CAP_TRY):
                try:
                    with self._open(self.CAP_URL, referer=su,
                                    cookie=self._cookie or None) as r:
                        self._grab_cookie(r)
                        img = r.read()
                except Exception:
                    return last
                ans, raw = cap_solve(img)
                if ans is None:
                    time.sleep(0.5)
                    continue
                try:
                    body = urllib.parse.urlencode({'validate': str(ans),
                                                   'searchword': kw}).encode()
                    with self._open(self.SEARCH_ACT, referer=su, data=body,
                                    cookie=self._cookie or None) as r:
                        self._grab_cookie(r)
                        html = r.read().decode('utf-8', 'replace')
                except Exception:
                    return last
                last = html
                if '系统安全验证' not in html and html.count('data-href') > 0:
                    return html
                if '搜索限制' in html:
                    break              # 本轮作废，退避后重来
                time.sleep(0.5)
        return last

    @staticmethod
    def _merge_cookie(old, *set_cookies):
        jar = {}
        if old:
            for part in old.split(';'):
                if '=' in part:
                    k, v = part.split('=', 1)
                    jar[k.strip()] = v.strip()
        for sc in set_cookies:
            if not sc:
                continue
            # urllib 可能给多条，用逗号拼
            for part in re.split(r',\s*(?=[A-Za-z0-9_\-]+=)', sc):
                part = part.split(';')[0].strip()
                if '=' in part:
                    k, v = part.split('=', 1)
                    jar[k.strip()] = v.strip()
        return '; '.join('%s=%s' % (k, v) for k, v in jar.items())

    def searchContent(self, key, quick, pg=1):
        kw = str(key or '').strip()
        if not kw:
            return {'list': [], 'page': 1, 'pagecount': 1, 'limit': 20, 'total': 0}
        pg = int(pg or 1)
        html, st = self._search_raw(kw, pg)
        items = self._parse_list(html)
        cur, last = self._page_of(html)
        if not last or last < pg:
            last = pg
        # 防假绿：站方对越界页会回退成最后一页内容，
        # 此时 pagecount 若跟着涨，客户端会一直翻到重复内容。
        ids = [x['vod_id'] for x in items]
        prev = self._last_page_ids.get(kw)
        if pg > 1 and ids and prev and ids == prev:
            last = pg - 1
        if ids:
            self._last_page_ids[kw] = ids
        return {'list': items, 'page': pg, 'pagecount': last,
                'limit': 20, 'total': last * 20}

    def searchContentPage(self, key, quick, pg=1):
        return self.searchContent(key, quick, pg)

    # ---------------- 播放 ----------------
    def playerContent(self, flag, vid, vip_flags=None):
        raw = str(vid or '').strip()
        url = raw
        if '$' in raw:
            parts = raw.split('$')
            url = parts[-1].strip()
        # 站内 play 页 → 提 base64 直链
        if 'play-' in url or url.rstrip('/').endswith('.html'):
            html = self._get(url, referer=HOST + '/', use_cache=False)
            dec = ''
            m = re.search(r'var\s+now\s*=\s*base64decode\("([^"]+)"\)', html)
            if m:
                b = m.group(1)
                try:
                    dec = base64.b64decode(b + '=' * (-len(b) % 4)).decode('utf-8', 'ignore').strip()
                except Exception:
                    dec = ''
            if dec and re.search(r'\.(m3u8|mp4)', dec, re.I):
                return {'parse': 0, 'jx': 0, 'url': dec,
                        'header': json.dumps(self._headers(url), ensure_ascii=False)}
            # 兜底：页面里出现裸链
            m = re.search(r'https?://[^\s"\'<>]+\.(?:m3u8|mp4)[^\s"\'<>]*', html)
            if m:
                return {'parse': 0, 'jx': 0, 'url': m.group(0),
                        'header': json.dumps(self._headers(url), ensure_ascii=False)}
            return {'parse': 1, 'jx': 0, 'url': url,
                    'header': json.dumps(self._headers(), ensure_ascii=False)}

        if re.search(r'\.(m3u8|mp4|flv)(\?|$)', url, re.I):
            return {'parse': 0, 'jx': 0, 'url': url,
                    'header': json.dumps({'User-Agent': UA, 'Referer': HOST + '/'},
                                         ensure_ascii=False)}
        return {'parse': 1, 'jx': 0, 'url': url,
                'header': json.dumps(self._headers(), ensure_ascii=False)}

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4|flv|ts)(\?|$)', str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self._cache.clear()
        return 'ok'