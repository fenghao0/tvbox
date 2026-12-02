# TVBox 配置地址（自动生成）

生成时间：2026-12-02 10:29 (UTC+8)　上游数据更新：2026-12-02 10:07 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **252** 个，本轮实测通过 **191** 个，兜底保留 **0** 个，不可用 **61** 个。验活版合计 **191** 个（**75.8%**）。

失败分层：`TLS` 38　`CONTENT` 13　`HTTP` 7　`TCP` 2　`NET` 1

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
```

> 接口体检（2026-12-02 10:13:08）：3/5 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）
>
> - ✅ `raw`：143 站
> - ✅ `jsdelivr-cdn`：143 站
> - ⚠️ `jsdelivr-fastly`：136 站
> - ⚠️ `jsdelivr-gcore`：136 站
> - ⚠️ `jsdelivr-testingcf`：136 站

## 全量版（包含暂时不可用的源）

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-all.json
```

## 跟踪快照（机器可读）

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/status.json
```

## GitHub 原始直链（备用）

```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json
```

## 更新与验活说明

- 每天 4 次（北京 07:00 / 12:00 / 18:00 / 23:00）在本机同步上游并验活，结果推送到本仓库。
- 验活口径：请求接口 `?ac=list`，解析出 CMS JSON（含 list/class）或 XML（含 list 节点）才算通过。
- 同一 API 只测一次；同一域名的源串行探测，避免触发源站限速。
- 自适应超时：首次 10s，超时类失败再放宽到 25s 重试——慢但能用的源不再被误杀。
- 失败按层记录（DNS / TCP / TLS / HTTP / CONTENT），区分「域名没了」「握手被重置」「网页拦截」。
- 兜底只针对临时性失败（超时/重置/5xx）；DNS 失败、端口拒连、4xx 属确定性死亡，不保留。
- **排序规则**：前排普通源、后排成人源；各自内部按活跃度（可用 > 历史可用率 > 延迟 > 内容量）排列。

## 本轮实测可用源（191）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 6077ms | 28 | 50 | 94% |
| 2 | 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | 13921ms | 33 | 50 | 96% |
| 3 | [120ms\|apple] 黑料 「tvyuan」 [2.4s] | `https://www.heiliaozyapi.com/api.php/provide/vod/` | 3765ms | 24 | 50 | 100% |
| 4 | 🔞奥斯卡 | `https://aosikazy.com/api.php/provide/vod/?ac=list` | 3797ms | 28 | 50 | 100% |
| 5 | · 盘搜\|集合 | `http://so.yinpai.xyz/wanpan.php?type=quark%7Cuc%7Cbaidu%7Ctianyi%7Cxunlei%7C123` | 13905ms | 4 | 48 | 100% |
| 6 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 2843ms | 20 | 30 | 94% |
| 7 | · *麻豆视频2 | `https://madouse.la/api.php/provide/vod/` | 6297ms | 8 | 30 | 100% |
| 8 | · 91md | `https://91md.me/api.php/provide/vod/from/mdm3u8/` | 4234ms | 20 | 30 | 100% |
| 9 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 2172ms | 20 | 30 | 100% |
| 10 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 2531ms | 53 | 30 | 100% |
| 11 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 24375ms | 30 | 30 | 100% |
| 12 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 3186ms | 8 | 30 | 100% |
| 13 | 💝分享猫眼 | `https://api.maoyanapi.top/api.php/provide/vod/at/json` | 4844ms | 53 | 30 | 100% |
| 14 | 💝分享亢龙 | `http://110.42.66.100:12678/api.php` | 234ms | 7 | 20 | 72% |
| 15 | [595ms\|直播] 🐝非凡资源 「tvyuan」 [1.7s] | `http://cj.ffzyapi.com/api.php/provide/vod/?ac=list` | 3547ms | 31 | 20 | 78% |
| 16 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 4579ms | 62 | 20 | 81% |
| 17 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 4827ms | 43 | 20 | 85% |
| 18 | 杏吧 - NSFW | `https://xingba222.com/api.php/provide/vod` | 3890ms | 42 | 20 | 87% |
| 19 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 7063ms | 29 | 20 | 87% |
| 20 | 百度云 | `https://api.apibdzy.com/api.php/provide/vod` | 5312ms | 54 | 20 | 87% |
| 21 | 百花 | `https://bhziyuan.com/api.php/provide/vod` | 2795ms | 23 | 20 | 87% |
| 22 | 新极品 | `https://jipinvip1.com/api.php/provide/vod` | 7515ms | 41 | 20 | 89% |
| 23 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 1405ms | 25 | 20 | 89% |
| 24 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 5703ms | 31 | 20 | 89% |
| 25 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 4625ms | 31 | 20 | 89% |
| 26 | 桃花 - NSFW | `https://thzy1.me/api.php/provide/vod` | 5390ms | 15 | 20 | 89% |
| 27 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 5062ms | 17 | 20 | 89% |
| 28 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 6344ms | 54 | 20 | 89% |
| 29 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 2687ms | 31 | 20 | 89% |
| 30 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 3077ms | 24 | 20 | 91% |
| 31 | 森林 - NSFW | `https://beiyong.slapibf.com/api.php/provide/vod` | 5733ms | 42 | 20 | 94% |
| 32 | X色仓库 | `https://hsckzy888.com/api.php/provide/vod` | 3952ms | 41 | 20 | 94% |
| 33 | 鸭鸭 | `https://cj.yayazy.net/api.php/provide/vod` | 6687ms | 59 | 20 | 94% |
| 34 | 1080资源 | `https://api.1080zyku.com/inc/api_mac10.php` | 6609ms | 62 | 20 | 94% |
| 35 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 5452ms | 30 | 20 | 96% |
| 36 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 4171ms | 42 | 20 | 96% |
| 37 | 黄色仓库 | `https://hsckzy.xyz/api.php/provide/vod` | 3342ms | 41 | 20 | 96% |
| 38 | U酷资源┃采集 | `https://api.ukuapi.com/api.php/provide/vod/` | 5765ms | 29 | 20 | 96% |
| 39 | 影视 • 尤酷[直连] | `https://api.ukuapi.com/api.php/provide/vod/?ac=list` | 6000ms | 29 | 20 | 97% |
| 40 | 创享 \| 采集 | `https://ys.cxkjg.cn/api/provide/vod/` | 11405ms | 9 | 20 | 97% |
| 41 | 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | 4983ms | 22 | 20 | 98% |
| 42 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 5046ms | 25 | 20 | 100% |
| 43 | 大地 - NSFW | `https://dadiapi.com/feifei` | 11186ms | 29 | 20 | 100% |
| 44 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 5561ms | 36 | 20 | 100% |
| 45 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 3094ms | 29 | 20 | 100% |
| 46 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 3671ms | 70 | 20 | 100% |
| 47 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 2875ms | 32 | 20 | 100% |
| 48 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 3297ms | 42 | 20 | 100% |
| 49 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 4983ms | 21 | 20 | 100% |
| 50 | · *辣椒资源 | `https://apilj.com/api.php/provide/vod/at/json/` | 3453ms | 30 | 20 | 100% |
| 51 | 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | 4202ms | 30 | 20 | 100% |
| 52 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 2140ms | 30 | 20 | 100% |
| 53 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 5640ms | 2 | 20 | 100% |
| 54 | 越南 | `https://api.vnzyz.com/api.php/provide/vod` | 4967ms | 21 | 20 | 100% |
| 55 | 艾旦 | `https://lovedan.net/api.php/provide/vod` | 5000ms | 70 | 20 | 100% |
| 56 | 大地 | `https://dadiapi.com/api.php` | 3891ms | 29 | 20 | 100% |
| 57 | [595ms\|直播] 🌼如意┃影视🌼 「tvyuan」 [2.6s] | `http://cj.rycjapi.com/api.php/provide/vod` | 3765ms | 39 | 20 | 100% |
| 58 | [595ms\|直播] 👖裤佬丨采集 「tvyuan」 [1.3s] | `https://api.wsyzy.net/api.php/provide/vod` | 6984ms | 60 | 20 | 100% |
| 59 | [386ms\|123] 电影天堂 「tvyuan」 [0.1s] | `http://caiji.dyttzyapi.com/api.php/provide/vod/?ac=list` | 2062ms | 32 | 20 | 100% |
| 60 | [595ms\|直播] 🐝量子资源 「tvyuan」 [0.3s] | `http://cj.lziapi.com/api.php/provide/vod/?ac=list` | 3875ms | 40 | 20 | 100% |
| 61 | 快车 (caiji.kuaichezy.org 2) | `https://caiji.kuaichezy.org/api.php/provide/vod` | 7046ms | 59 | 20 | 100% |
| 62 | 闪电 (xsd.sdzyapi.com 2) | `https://xsd.sdzyapi.com/api.php/provide/vod` | 23640ms | 59 | 20 | 100% |
| 63 | 最大 (api.zuidapi.com 2) | `https://api.zuidapi.com/api.php/provide/vod` | 4718ms | 59 | 20 | 100% |
| 64 | 速播 (suboziyuan.net 2) | `https://www.suboziyuan.net/api.php/provide/vod` | 2687ms | 44 | 20 | 100% |
| 65 | api.1080zyku.com┃采集 | `http://api.1080zyku.com/inc/api.php/provide/vod/` | 3515ms | 62 | 20 | 100% |
| 66 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 3515ms | 44 | 20 | 100% |
| 67 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 5359ms | 44 | 20 | 100% |
| 68 | cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | 3390ms | 40 | 20 | 100% |
| 69 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 5297ms | 51 | 20 | 100% |
| 70 | 🍀┃巨量┃资源 1442ms | `https://api.juliang.live/api/provide/vod` | 5547ms | 72 | 20 | 100% |
| 71 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 3077ms | 44 | 20 | 100% |
| 72 | 🍀┃天堂┃资源 335ms | `https://api.dyttcj.com/api.php/provide/vod` | 4359ms | 32 | 20 | 100% |
| 73 | 黄AVZY - NSFW | `https://www.pgxdy.com/api/json.php` | 7031ms | 0 | 20 | 100% |
| 74 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 2687ms | 31 | 20 | 100% |
| 75 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 4030ms | 48 | 20 | 100% |
| 76 | 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | 2797ms | 49 | 20 | 100% |
| 77 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 3219ms | 103 | 20 | 100% |
| 78 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 4094ms | 63 | 20 | 100% |
| 79 | 优质库1080zyk | `https://api.yyzy-tv.vip/inc/api_mac10.php` | 4436ms | 62 | 20 | 100% |
| 80 | 美少女 - NSFW | `https://www.msnii.com/api/json.php` | 4437ms | 0 | 20 | 100% |
| 81 | · iQIYI｜采集 | `https://www.iqiyizyapi.com/api.php/provide/vod/` | 4437ms | 43 | 20 | 100% |
| 82 | iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | 2891ms | 53 | 20 | 100% |
| 83 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 5812ms | 29 | 20 | 100% |
| 84 | 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | 2484ms | 32 | 20 | 100% |
| 85 | 白嫖 - NSFW | `https://www.kxgav.com/api/json.php` | 14905ms | 0 | 20 | 100% |
| 86 | 豆豆 - NSFW | `https://api.douapi.cc/api.php/provide/vod` | 5516ms | 28 | 20 | 100% |
| 87 | 小鸡 - NSFW | `https://api.xiaojizy.live/provide/vod` | 5172ms | 38 | 20 | 100% |
| 88 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 2655ms | 51 | 20 | 100% |
| 89 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 2484ms | 63 | 20 | 100% |
| 90 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 2702ms | 24 | 20 | 100% |
| 91 | ★360m3u8 | `https://360zy.com/api.php/provide/vod/from/360zy/ac/detail` | 13140ms | 0 | 20 | 100% |
| 92 | 🍀｜360｜采集 | `https://360zy.com/api.php/seaxml/vod/` | 3905ms | 51 | 20 | 100% |
| 93 | 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | 3312ms | 49 | 20 | 100% |
| 94 | 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | 3078ms | 40 | 20 | 100% |
| 95 | 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | 2843ms | 33 | 20 | 100% |
| 96 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 3907ms | 42 | 20 | 100% |
| 97 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 2968ms | 44 | 20 | 100% |
| 98 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 2781ms | 48 | 20 | 100% |
| 99 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 5733ms | 54 | 20 | 100% |
| 100 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 10077ms | 44 | 20 | 100% |
| 101 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 2515ms | 48 | 20 | 100% |
| 102 | 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | 3094ms | 44 | 20 | 100% |
| 103 | 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | 3875ms | 39 | 20 | 100% |
| 104 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 5297ms | 44 | 20 | 100% |
| 105 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 2655ms | 44 | 20 | 100% |
| 106 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 4594ms | 39 | 20 | 100% |
| 107 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 3032ms | 39 | 20 | 100% |
| 108 | 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | 4452ms | 61 | 20 | 100% |
| 109 | 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | 2202ms | 31 | 20 | 100% |
| 110 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 3500ms | 40 | 20 | 100% |
| 111 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 2234ms | 39 | 20 | 100% |
| 112 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 2312ms | 21 | 20 | 100% |
| 113 | 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | 2188ms | 40 | 20 | 100% |
| 114 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 6875ms | 59 | 20 | 100% |
| 115 | 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 2875ms | 48 | 20 | 100% |
| 116 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 2327ms | 48 | 20 | 100% |
| 117 | 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | 5452ms | 61 | 20 | 100% |
| 118 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 6218ms | 63 | 20 | 100% |
| 119 | 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 4202ms | 48 | 20 | 100% |
| 120 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 3531ms | 62 | 20 | 100% |
| 121 | ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | 3217ms | 53 | 20 | 100% |
| 122 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 3062ms | 44 | 20 | 100% |
| 123 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 4437ms | 103 | 20 | 100% |
| 124 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 2532ms | 28 | 20 | 100% |
| 125 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 6562ms | 6 | 20 | 100% |
| 126 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 14342ms | 65 | 20 | 100% |
| 127 | 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | 8906ms | 17 | 20 | 100% |
| 128 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 3140ms | 28 | 20 | 100% |
| 129 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 1405ms | 32 | 20 | 100% |
| 130 | 🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 1655ms | 31 | 20 | 100% |
| 131 | ★爱奇艺www | `https://www.iqiyizyapi.com/api.php/provide/vod/ac/detail` | 11766ms | 0 | 20 | 100% |
| 132 | ★魔都m3u8 | `https://www.mdzyapi.com/api.php/provide/vod/from/modum3u8/ac/detail` | 12625ms | 0 | 20 | 100% |
| 133 | ️✈️极速采集 | `https://jszyapi.com/api.php/provide/vod/at/json` | 5922ms | 48 | 20 | 100% |
| 134 | · 如意｜采集 | `https://cj.rycjapi.com/api.php/provide/vod/at/json/` | 2905ms | 39 | 20 | 100% |
| 135 | · 最大｜采集 | `https://zuida.xyz/api.php/provide/vod/` | 10405ms | 59 | 20 | 100% |
| 136 | · 丫丫｜采集 | `https://yayazy2.com/api.php/provide/vod/` | 8609ms | 59 | 20 | 100% |
| 137 | 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | 6844ms | 49 | 20 | 100% |
| 138 | ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | 2968ms | 32 | 20 | 100% |
| 139 | ★非凡www | `https://www.ffzy.tv/api.php/provide/vod/ac/detail` | 13047ms | 0 | 20 | 100% |
| 140 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 1812ms | 44 | 20 | 100% |
| 141 | ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | 4406ms | 48 | 20 | 100% |
| 142 | 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | 3109ms | 61 | 20 | 100% |
| 143 | ❤光速资源 | `https://api.guangsuapi.com/api.php/provide/vod/from/gsm3u8/` | 2672ms | 44 | 20 | 100% |
| 144 | 🎬黄果短剧 | `https://huangguo-cms.jiahua151526.workers.dev` | 17609ms | 3 | 20 | 100% |
| 145 | 360资源 | `https://360zy.com/api.php/provide/vod/?ac=list` | 8702ms | 51 | 20 | 100% |
| 146 | ★暴风资源 | `https://apibfzy.com/api.php/provide/vod/ac/detail` | 3454ms | 49 | 20 | 100% |
| 147 | ★电影天堂 | `https://api.dyttcj.com/api.php/provide/vod/at/json/ac/detail` | 12563ms | 0 | 20 | 100% |
| 148 | ★百度资源 | `https://api.apibdzy.com/api.php/provide/vod/ac/detail` | 18812ms | 0 | 20 | 100% |
| 149 | ★则奇资源 | `https://api.zeqaht.com/api.php/provide/vod/ac/detail` | 9359ms | 0 | 20 | 100% |
| 150 | 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | 4155ms | 39 | 20 | 100% |
| 151 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 9046ms | 42 | 20 | 100% |
| 152 | 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | 2407ms | 44 | 20 | 100% |
| 153 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3156ms | 43 | 20 | 100% |
| 154 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 11797ms | 32 | 20 | 100% |
| 155 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 4672ms | 59 | 20 | 100% |
| 156 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 4358ms | 42 | 20 | 100% |
| 157 | 閃電资源 | `https://sdzyapi.com/api.php/provide/vod` | 7891ms | 59 | 20 | 100% |
| 158 | 采集影视 | `https://dy.7772888.xyz/api.php/tvbox` | 4562ms | 4 | 20 | 100% |
| 159 | 天涯资源 | `https://tyyszy.com/api.php/provide/vod/?ac=list` | 3905ms | 39 | 20 | 100% |
| 160 | 非凡影视 | `http://ffzy5.tv/api.php/provide/vod/?ac=list` | 2484ms | 31 | 20 | 100% |
| 161 | 茅台资源 | `https://caiji.maotaizy.cc/api.php/provide/vod/?ac=list` | 6375ms | 54 | 20 | 100% |
| 162 | 樱花资源 | `https://api.ukuapi88.com/api.php/provide/vod/?ac=list` | 10000ms | 29 | 20 | 100% |
| 163 | 虎牙资源 | `https://www.huyaapi.com/api.php/provide/vod/?ac=list` | 3594ms | 44 | 20 | 100% |
| 164 | 量子资源 | `https://cj.lziapi.com/api.php/provide/vod/?ac=list` | 3516ms | 40 | 20 | 100% |
| 165 | 无尽资源 | `https://api.wujinapi.me/api.php/provide/vod/?ac=list` | 7640ms | 63 | 20 | 100% |
| 166 | 索尼资源 | `https://www.hongniuzy2.com/api.php/provide/vod/?ac=list` | 2937ms | 44 | 20 | 100% |
| 167 | 闪电资源 | `http://sdzyapi.com/api.php/provide/vod/?ac=list` | 10327ms | 59 | 20 | 100% |
| 168 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod/?ac=list` | 7016ms | 59 | 20 | 100% |
| 169 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 3109ms | 31 | 20 | 100% |
| 170 | 香系源 | `https://www.gdlsp.com/api/json.php` | 7344ms | 0 | 20 | 100% |
| 171 | 清水源 | `https://www.xrbsp.com/api/json.php` | 4952ms | 0 | 20 | 100% |
| 172 | 神马云 | `https://api.1080zyku.com/inc/apijson.php/` | 9891ms | 62 | 20 | 100% |
| 173 | IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | 2547ms | 53 | 20 | 100% |
| 174 | 无尽 | `https://api.wujinapi.me/api.php/provide/vod` | 2483ms | 63 | 20 | 100% |
| 175 | 索尼 | `https://suonizy.net/api.php/provide/vod` | 9405ms | 61 | 20 | 100% |
| 176 | 红牛 | `http://hongniuzy2.com/api.php/provide/vod` | 5250ms | 44 | 20 | 100% |
| 177 | 牛牛 | `https://api.niuniuzy.me/api.php/provide/vod` | 6047ms | 59 | 20 | 100% |
| 178 | 虎牙 | `https://huyazy.net/api.php/provide/vod` | 4859ms | 44 | 20 | 100% |
| 179 | 最大 | `http://zuidazy.me/api.php/provide/vod` | 3297ms | 59 | 20 | 100% |
| 180 | 豪华 | `https://haohuazy.com/api.php/provide/vod` | 3405ms | 48 | 20 | 100% |
| 181 | 非凡 | `https://ffzy5.tv/api.php/provide/vod` | 4452ms | 31 | 20 | 100% |
| 182 | 茅台 | `https://mtzy5.com/api.php/provide/vod` | 7608ms | 54 | 20 | 100% |
| 183 | 番茄 | `https://fqzy.me/api.php/provide/vod` | 4843ms | 30 | 20 | 100% |
| 184 | 金鹰 | `https://jyzyapi.com/provide/vod` | 4452ms | 44 | 20 | 100% |
| 185 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 5515ms | 25 | 10 | 83% |
| 186 | 老色逼 - NSFW | `https://apilsbzy1.com/api.php/provide/vod` | 5358ms | 25 | 10 | 100% |
| 187 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 3609ms | 25 | 10 | 100% |
| 188 | 🔞玉兔 | `https://apiyutu.com/api.php/provide/vod/?ac=list` | 3140ms | 25 | 10 | 100% |
| 189 | · 玉兔资源 | `https://yutuzy3.com/api.php/provide/vod/` | 7547ms | 25 | 10 | 100% |
| 190 | · ⚽┃酷克┃体育 | `http://jiduo.3116598.xyz/PHP/pkty.php` | 3952ms | 4 | 0 | 100% |
| 191 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 7045ms | 27 | 0 | 100% |

### 空库源（2）：能连上但无内容，壳里会显示「暂无数据」

- · ⚽┃酷克┃体育 `http://jiduo.3116598.xyz/PHP/pkty.php`
- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`

## 4K 内容（24 个源有 4K 分类，其中 21 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

| 源 | 4K 分类 | 该类条目数 | 备注 |
|---|---|---|---|
| 💕越南(直连) | 4K岛国 | 1659 | `https://vnzyz.com/api.php/provide/vod/?ac=list` |
| 越南 | 4K岛国 | 1659 | `https://api.vnzyz.com/api.php/provide/vod` |
| [595ms\|直播] 👖裤佬丨采集 「tvyuan」 [1.3s] | 4K电影 | 848 | `https://api.wsyzy.net/api.php/provide/vod` |
| 🐉┃索尼┃高清 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/?ac=list` |
| 🎥┃索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/` |
| 索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` |
| 索尼 | 4K电影 | 838 | `https://suonizy.net/api.php/provide/vod` |
| 🍀┃巨量┃资源 1442ms | 4K电影 | 693 | `https://api.juliang.live/api/provide/vod` |
| 快车 (caiji.kuaichezy.org 2) | 4K电影 | 256 | `https://caiji.kuaichezy.org/api.php/provide/vod` |
| 牛牛 | 4K电影 | 253 | `https://api.niuniuzy.me/api.php/provide/vod` |
| · 丫丫｜采集 | 4K电影 | 243 | `https://yayazy2.com/api.php/provide/vod/` |
| 丫丫资源 | 4K电影 | 243 | `https://cj.yayazy.net/api.php/provide/vod/?ac=list` |
| 鸭鸭 | 4K电影 | 243 | `https://cj.yayazy.net/api.php/provide/vod` |
| 最大 (api.zuidapi.com 2) | 4K电影 | 212 | `https://api.zuidapi.com/api.php/provide/vod` |
| · 最大｜采集 | 4K电影 | 212 | `https://zuida.xyz/api.php/provide/vod/` |
| 最大资源 | 4K电影 | 212 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` |
| 最大 | 4K电影 | 212 | `http://zuidazy.me/api.php/provide/vod` |
| 闪电 (xsd.sdzyapi.com 2) | 4K电影 | 166 | `https://xsd.sdzyapi.com/api.php/provide/vod` |
| 闪电资源(切) | 4K电影 | 166 | `http://sdzyapi.com/api.php/provide/vod/` |
| 閃電资源 | 4K电影 | 166 | `https://sdzyapi.com/api.php/provide/vod` |
| 闪电资源 | 4K电影 | 166 | `http://sdzyapi.com/api.php/provide/vod/?ac=list` |

### 4K 空壳源（3）：有分类但无内容

- 小鸡 - NSFW（蓝光超清）
- 🎏百度┃采集（4K电影）
- 百度云（4K电影）

## 建议剔除（61）：连续失败 ≥3 次且历史可用率 <30%

- **松视3 | 采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://api.sexnguon.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **caiji.dbzy5.com┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 46 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 46 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **卧龙资源·wolongzyw┃采集**（连续失败 46 次，历史可用率 0%，HTML） `https://wolongzyw.com/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://to.to-long.com/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 46 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 46 次，历史可用率 0%，CONN_ABORTED） `https://zy.sh0o.cn/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://dbzy.tv/api.php/provide/vod/`
- **a.uezy.pw┃采集**（连续失败 46 次，历史可用率 0%，HTML） `https://a.uezy.pw/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://fqzy4.me/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://gayapi.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://huawei8.live/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 46 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.xmm.hk/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 46 次，历史可用率 0%，TIMEOUT） `https://api.jmzy.com/api.php/provide/vod/`
- **黑木耳点播┃采集**（连续失败 46 次，历史可用率 0%，HTML） `https://json02.heimuer.xyz/api.php/provide/vod/`

## 本轮未通过验活（61）

| 源 | 结果 | 层级 | 原因 |
|---|---|---|---|
| 松视3 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 成人23 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 成人27 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| zy.jinchancaiji.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| caiji.dbzy5.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| vs.okcdn100.top┃采集 | HTTP_404 | HTTP | HTTP 404 |
| www.yyzywcj.com┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 示例源A（替换为你的自有源后再启用） | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 示例源B（替换为你的自有源后再启用） | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 卧龙资源·wolongzyw┃采集 | HTML | CONTENT | - |
| to.to-long.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| www.fantuan.tv┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| www.heimuer.tv┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 卧龙资源·collect┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 豆瓣资源·caiji┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| zy.sh0o.cn┃采集 | CONN_ABORTED | TCP | 连接被本机/对端中止：[WinError 10053] 你的主机中的软件中止了一个已建立的连接。 |
| 影视 • 卧龙资源[直连] | HTML | CONTENT | - |
| 豆瓣资源·dbzy┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| a.uezy.pw┃采集 | HTML | CONTENT | - |
| fqzy4.me┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快播资源网站┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 华为吧资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 小猫咪资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 金马资源网┃采集 | TIMEOUT | TCP | 连接超时：_ssl.c:993: The handshake operation timed out |
| 黑木耳点播┃采集 | HTML | CONTENT | - |
| 👒┃小胡┃资源┃ | CONNECTION_ERROR | NET | 其它网络错误：'ascii' codec can't encode characters in position 13-14: ordinal not in range(128) |
| 色猫2 \| 采集 | HTTP_523 | HTTP | HTTP 523 |
| *抖阴 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 523 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 飘零资源┃采集 | HTTP_403 | HTTP | HTTP 403 |
| 旺旺短剧┃采集 | HTML | CONTENT | - |
| 卧龙点播┃采集 | HTML | CONTENT | - |
| 魔爪资源┃采集 | HTML | CONTENT | - |
| 旺旺资源┃采集 | HTML | CONTENT | - |
| 七七影视┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 蜂巢片库┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 三九影視┃采集 | HTTP_523 | HTTP | HTTP 523 |
| 四九资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 奇虎资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快云资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快车资源┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 每天资源┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 熊掌资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 种子短剧┃采集 | HTML | CONTENT | - |
| 飘花影院┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 飞速资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 🦁┃四九┃资源 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 🛰️飞速┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| ⛱┃可可┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 🔥┃小胡┃4K | HTTP_502 | HTTP | HTTP 502 |
| 🧡┃初恋┃官源 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 四圈 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 茅台 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 易看 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 探探 \| 采集 | HTML | CONTENT | - |
| 芒果 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 黑木耳┃采集 | HTML | CONTENT | - |
| 海外看┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 🎶明星┃MV | HTML | CONTENT | - |
| 旺旺短剧 | HTML | CONTENT | - |
| 豆瓣资源 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |

## 与上一轮相比

新增可用 **2** 个；本轮失效 **0** 个（相对上轮验活版）。

### 新增可用

- 影视 • 尤酷[直连]  https://api.ukuapi.com/api.php/provide/vod/?ac=list
- U酷资源┃采集  https://api.ukuapi.com/api.php/provide/vod/

### 本轮失效

- 无
