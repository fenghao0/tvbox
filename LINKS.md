# TVBox 配置地址（自动生成）

生成时间：2026-12-02 10:08 (UTC+8)　上游数据更新：2026-12-02 10:07 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **252** 个，本轮实测通过 **189** 个，兜底保留 **0** 个，不可用 **63** 个。验活版合计 **189** 个（**75.0%**）。

失败分层：`TLS` 39　`CONTENT` 15　`HTTP` 7　`TCP` 1　`NET` 1

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
```

> 接口体检（2026-12-02 09:16:44）：4/5 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）
>
> - ✅ `raw`：143 站
> - ⚠️ `jsdelivr-cdn`：136 站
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

## 本轮实测可用源（189）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 5797ms | 28 | 50 | 93% |
| 2 | 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | 8015ms | 33 | 50 | 96% |
| 3 | [120ms\|apple] 黑料 「tvyuan」 [2.4s] | `https://www.heiliaozyapi.com/api.php/provide/vod/` | 5812ms | 24 | 50 | 100% |
| 4 | 🔞奥斯卡 | `https://aosikazy.com/api.php/provide/vod/?ac=list` | 4234ms | 28 | 50 | 100% |
| 5 | · 盘搜\|集合 | `http://so.yinpai.xyz/wanpan.php?type=quark%7Cuc%7Cbaidu%7Ctianyi%7Cxunlei%7C123` | 4217ms | 4 | 48 | 100% |
| 6 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 4202ms | 20 | 30 | 93% |
| 7 | · *麻豆视频2 | `https://madouse.la/api.php/provide/vod/` | 6500ms | 8 | 30 | 100% |
| 8 | · 91md | `https://91md.me/api.php/provide/vod/from/mdm3u8/` | 5656ms | 20 | 30 | 100% |
| 9 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 1890ms | 20 | 30 | 100% |
| 10 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 2609ms | 53 | 30 | 100% |
| 11 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 9734ms | 30 | 30 | 100% |
| 12 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 2297ms | 8 | 30 | 100% |
| 13 | 💝分享猫眼 | `https://api.maoyanapi.top/api.php/provide/vod/at/json` | 2952ms | 53 | 30 | 100% |
| 14 | 💝分享亢龙 | `http://110.42.66.100:12678/api.php` | 280ms | 7 | 20 | 71% |
| 15 | [595ms\|直播] 🐝非凡资源 「tvyuan」 [1.7s] | `http://cj.ffzyapi.com/api.php/provide/vod/?ac=list` | 3187ms | 31 | 20 | 76% |
| 16 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 8358ms | 62 | 20 | 81% |
| 17 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 5530ms | 43 | 20 | 84% |
| 18 | 杏吧 - NSFW | `https://xingba222.com/api.php/provide/vod` | 9015ms | 42 | 20 | 87% |
| 19 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 5032ms | 29 | 20 | 87% |
| 20 | 百度云 | `https://api.apibdzy.com/api.php/provide/vod` | 7484ms | 54 | 20 | 87% |
| 21 | 百花 | `https://bhziyuan.com/api.php/provide/vod` | 4031ms | 23 | 20 | 87% |
| 22 | 新极品 | `https://jipinvip1.com/api.php/provide/vod` | 10827ms | 41 | 20 | 88% |
| 23 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 1843ms | 25 | 20 | 89% |
| 24 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 3422ms | 31 | 20 | 89% |
| 25 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 4234ms | 31 | 20 | 89% |
| 26 | 桃花 - NSFW | `https://thzy1.me/api.php/provide/vod` | 5827ms | 15 | 20 | 89% |
| 27 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 4234ms | 17 | 20 | 89% |
| 28 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 5968ms | 54 | 20 | 89% |
| 29 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 2858ms | 31 | 20 | 89% |
| 30 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 4858ms | 24 | 20 | 91% |
| 31 | 森林 - NSFW | `https://beiyong.slapibf.com/api.php/provide/vod` | 4750ms | 42 | 20 | 93% |
| 32 | X色仓库 | `https://hsckzy888.com/api.php/provide/vod` | 8125ms | 41 | 20 | 93% |
| 33 | 鸭鸭 | `https://cj.yayazy.net/api.php/provide/vod` | 20875ms | 59 | 20 | 93% |
| 34 | 1080资源 | `https://api.1080zyku.com/inc/api_mac10.php` | 4265ms | 62 | 20 | 94% |
| 35 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 5858ms | 30 | 20 | 96% |
| 36 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 6562ms | 42 | 20 | 96% |
| 37 | 黄色仓库 | `https://hsckzy.xyz/api.php/provide/vod` | 4405ms | 41 | 20 | 96% |
| 38 | 创享 \| 采集 | `https://ys.cxkjg.cn/api/provide/vod/` | 5422ms | 9 | 20 | 97% |
| 39 | 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | 8140ms | 22 | 20 | 98% |
| 40 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 3859ms | 25 | 20 | 100% |
| 41 | 大地 - NSFW | `https://dadiapi.com/feifei` | 11265ms | 29 | 20 | 100% |
| 42 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 12062ms | 36 | 20 | 100% |
| 43 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 5030ms | 29 | 20 | 100% |
| 44 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 6108ms | 70 | 20 | 100% |
| 45 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 3297ms | 32 | 20 | 100% |
| 46 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 3125ms | 42 | 20 | 100% |
| 47 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 10718ms | 21 | 20 | 100% |
| 48 | · *辣椒资源 | `https://apilj.com/api.php/provide/vod/at/json/` | 6202ms | 30 | 20 | 100% |
| 49 | 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | 7233ms | 30 | 20 | 100% |
| 50 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 1671ms | 30 | 20 | 100% |
| 51 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 14858ms | 2 | 20 | 100% |
| 52 | 越南 | `https://api.vnzyz.com/api.php/provide/vod` | 7718ms | 21 | 20 | 100% |
| 53 | 艾旦 | `https://lovedan.net/api.php/provide/vod` | 4672ms | 70 | 20 | 100% |
| 54 | 大地 | `https://dadiapi.com/api.php` | 4312ms | 29 | 20 | 100% |
| 55 | [595ms\|直播] 🌼如意┃影视🌼 「tvyuan」 [2.6s] | `http://cj.rycjapi.com/api.php/provide/vod` | 6577ms | 39 | 20 | 100% |
| 56 | [595ms\|直播] 👖裤佬丨采集 「tvyuan」 [1.3s] | `https://api.wsyzy.net/api.php/provide/vod` | 5687ms | 60 | 20 | 100% |
| 57 | [386ms\|123] 电影天堂 「tvyuan」 [0.1s] | `http://caiji.dyttzyapi.com/api.php/provide/vod/?ac=list` | 2890ms | 32 | 20 | 100% |
| 58 | [595ms\|直播] 🐝量子资源 「tvyuan」 [0.3s] | `http://cj.lziapi.com/api.php/provide/vod/?ac=list` | 4125ms | 40 | 20 | 100% |
| 59 | 快车 (caiji.kuaichezy.org 2) | `https://caiji.kuaichezy.org/api.php/provide/vod` | 12905ms | 59 | 20 | 100% |
| 60 | 闪电 (xsd.sdzyapi.com 2) | `https://xsd.sdzyapi.com/api.php/provide/vod` | 9500ms | 59 | 20 | 100% |
| 61 | 最大 (api.zuidapi.com 2) | `https://api.zuidapi.com/api.php/provide/vod` | 4719ms | 59 | 20 | 100% |
| 62 | 速播 (suboziyuan.net 2) | `https://www.suboziyuan.net/api.php/provide/vod` | 5969ms | 44 | 20 | 100% |
| 63 | api.1080zyku.com┃采集 | `http://api.1080zyku.com/inc/api.php/provide/vod/` | 3484ms | 62 | 20 | 100% |
| 64 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 2827ms | 44 | 20 | 100% |
| 65 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 6672ms | 44 | 20 | 100% |
| 66 | cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | 6375ms | 40 | 20 | 100% |
| 67 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 5828ms | 51 | 20 | 100% |
| 68 | 🍀┃巨量┃资源 1442ms | `https://api.juliang.live/api/provide/vod` | 9390ms | 72 | 20 | 100% |
| 69 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 3890ms | 44 | 20 | 100% |
| 70 | 🍀┃天堂┃资源 335ms | `https://api.dyttcj.com/api.php/provide/vod` | 5030ms | 32 | 20 | 100% |
| 71 | 黄AVZY - NSFW | `https://www.pgxdy.com/api/json.php` | 3719ms | 0 | 20 | 100% |
| 72 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 4375ms | 31 | 20 | 100% |
| 73 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 3547ms | 48 | 20 | 100% |
| 74 | 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | 3202ms | 49 | 20 | 100% |
| 75 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 5984ms | 103 | 20 | 100% |
| 76 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 3422ms | 63 | 20 | 100% |
| 77 | 优质库1080zyk | `https://api.yyzy-tv.vip/inc/api_mac10.php` | 7609ms | 62 | 20 | 100% |
| 78 | 美少女 - NSFW | `https://www.msnii.com/api/json.php` | 4704ms | 0 | 20 | 100% |
| 79 | · iQIYI｜采集 | `https://www.iqiyizyapi.com/api.php/provide/vod/` | 5484ms | 43 | 20 | 100% |
| 80 | iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | 3844ms | 53 | 20 | 100% |
| 81 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 3140ms | 29 | 20 | 100% |
| 82 | 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | 2500ms | 32 | 20 | 100% |
| 83 | 白嫖 - NSFW | `https://www.kxgav.com/api/json.php` | 6625ms | 0 | 20 | 100% |
| 84 | 豆豆 - NSFW | `https://api.douapi.cc/api.php/provide/vod` | 5092ms | 28 | 20 | 100% |
| 85 | 小鸡 - NSFW | `https://api.xiaojizy.live/provide/vod` | 9405ms | 38 | 20 | 100% |
| 86 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 4109ms | 51 | 20 | 100% |
| 87 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 3718ms | 63 | 20 | 100% |
| 88 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 2875ms | 24 | 20 | 100% |
| 89 | ★360m3u8 | `https://360zy.com/api.php/provide/vod/from/360zy/ac/detail` | 8421ms | 0 | 20 | 100% |
| 90 | 🍀｜360｜采集 | `https://360zy.com/api.php/seaxml/vod/` | 3234ms | 51 | 20 | 100% |
| 91 | 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | 7672ms | 49 | 20 | 100% |
| 92 | 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | 7718ms | 40 | 20 | 100% |
| 93 | 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | 4968ms | 33 | 20 | 100% |
| 94 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 6359ms | 42 | 20 | 100% |
| 95 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 8702ms | 44 | 20 | 100% |
| 96 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 2562ms | 48 | 20 | 100% |
| 97 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 6094ms | 54 | 20 | 100% |
| 98 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 2718ms | 44 | 20 | 100% |
| 99 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 5858ms | 48 | 20 | 100% |
| 100 | 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | 3250ms | 44 | 20 | 100% |
| 101 | 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | 2890ms | 39 | 20 | 100% |
| 102 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 6375ms | 44 | 20 | 100% |
| 103 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 2531ms | 44 | 20 | 100% |
| 104 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 4656ms | 39 | 20 | 100% |
| 105 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 4952ms | 39 | 20 | 100% |
| 106 | 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | 4218ms | 61 | 20 | 100% |
| 107 | 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | 2718ms | 31 | 20 | 100% |
| 108 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 4469ms | 40 | 20 | 100% |
| 109 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 4342ms | 39 | 20 | 100% |
| 110 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 1609ms | 21 | 20 | 100% |
| 111 | 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | 2422ms | 40 | 20 | 100% |
| 112 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 8297ms | 59 | 20 | 100% |
| 113 | 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 4218ms | 48 | 20 | 100% |
| 114 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 3703ms | 48 | 20 | 100% |
| 115 | 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | 3109ms | 61 | 20 | 100% |
| 116 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 5297ms | 63 | 20 | 100% |
| 117 | 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 4280ms | 48 | 20 | 100% |
| 118 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 11280ms | 62 | 20 | 100% |
| 119 | ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | 2702ms | 53 | 20 | 100% |
| 120 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 7594ms | 44 | 20 | 100% |
| 121 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 4828ms | 103 | 20 | 100% |
| 122 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 9827ms | 28 | 20 | 100% |
| 123 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 6750ms | 6 | 20 | 100% |
| 124 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 35250ms | 65 | 20 | 100% |
| 125 | 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | 2594ms | 17 | 20 | 100% |
| 126 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 6937ms | 28 | 20 | 100% |
| 127 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 5829ms | 32 | 20 | 100% |
| 128 | 🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 3594ms | 31 | 20 | 100% |
| 129 | ★爱奇艺www | `https://www.iqiyizyapi.com/api.php/provide/vod/ac/detail` | 9312ms | 0 | 20 | 100% |
| 130 | ★魔都m3u8 | `https://www.mdzyapi.com/api.php/provide/vod/from/modum3u8/ac/detail` | 5000ms | 0 | 20 | 100% |
| 131 | ️✈️极速采集 | `https://jszyapi.com/api.php/provide/vod/at/json` | 5483ms | 48 | 20 | 100% |
| 132 | · 如意｜采集 | `https://cj.rycjapi.com/api.php/provide/vod/at/json/` | 2795ms | 39 | 20 | 100% |
| 133 | · 最大｜采集 | `https://zuida.xyz/api.php/provide/vod/` | 8422ms | 59 | 20 | 100% |
| 134 | · 丫丫｜采集 | `https://yayazy2.com/api.php/provide/vod/` | 6765ms | 59 | 20 | 100% |
| 135 | 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | 4719ms | 49 | 20 | 100% |
| 136 | ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | 2890ms | 32 | 20 | 100% |
| 137 | ★非凡www | `https://www.ffzy.tv/api.php/provide/vod/ac/detail` | 24265ms | 0 | 20 | 100% |
| 138 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 3031ms | 44 | 20 | 100% |
| 139 | ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | 5765ms | 48 | 20 | 100% |
| 140 | 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | 5031ms | 61 | 20 | 100% |
| 141 | ❤光速资源 | `https://api.guangsuapi.com/api.php/provide/vod/from/gsm3u8/` | 4265ms | 44 | 20 | 100% |
| 142 | 🎬黄果短剧 | `https://huangguo-cms.jiahua151526.workers.dev` | 6577ms | 3 | 20 | 100% |
| 143 | 360资源 | `https://360zy.com/api.php/provide/vod/?ac=list` | 4047ms | 51 | 20 | 100% |
| 144 | ★暴风资源 | `https://apibfzy.com/api.php/provide/vod/ac/detail` | 4219ms | 49 | 20 | 100% |
| 145 | ★电影天堂 | `https://api.dyttcj.com/api.php/provide/vod/at/json/ac/detail` | 7922ms | 0 | 20 | 100% |
| 146 | ★百度资源 | `https://api.apibdzy.com/api.php/provide/vod/ac/detail` | 5234ms | 0 | 20 | 100% |
| 147 | ★则奇资源 | `https://api.zeqaht.com/api.php/provide/vod/ac/detail` | 6063ms | 0 | 20 | 100% |
| 148 | 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | 3577ms | 39 | 20 | 100% |
| 149 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 4032ms | 42 | 20 | 100% |
| 150 | 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | 2327ms | 44 | 20 | 100% |
| 151 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3750ms | 43 | 20 | 100% |
| 152 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 5141ms | 32 | 20 | 100% |
| 153 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 3812ms | 59 | 20 | 100% |
| 154 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 4609ms | 42 | 20 | 100% |
| 155 | 閃電资源 | `https://sdzyapi.com/api.php/provide/vod` | 13000ms | 59 | 20 | 100% |
| 156 | 采集影视 | `https://dy.7772888.xyz/api.php/tvbox` | 3844ms | 4 | 20 | 100% |
| 157 | 天涯资源 | `https://tyyszy.com/api.php/provide/vod/?ac=list` | 2750ms | 39 | 20 | 100% |
| 158 | 非凡影视 | `http://ffzy5.tv/api.php/provide/vod/?ac=list` | 3547ms | 31 | 20 | 100% |
| 159 | 茅台资源 | `https://caiji.maotaizy.cc/api.php/provide/vod/?ac=list` | 7280ms | 54 | 20 | 100% |
| 160 | 樱花资源 | `https://api.ukuapi88.com/api.php/provide/vod/?ac=list` | 2157ms | 29 | 20 | 100% |
| 161 | 虎牙资源 | `https://www.huyaapi.com/api.php/provide/vod/?ac=list` | 2078ms | 44 | 20 | 100% |
| 162 | 量子资源 | `https://cj.lziapi.com/api.php/provide/vod/?ac=list` | 2625ms | 40 | 20 | 100% |
| 163 | 无尽资源 | `https://api.wujinapi.me/api.php/provide/vod/?ac=list` | 1969ms | 63 | 20 | 100% |
| 164 | 索尼资源 | `https://www.hongniuzy2.com/api.php/provide/vod/?ac=list` | 2905ms | 44 | 20 | 100% |
| 165 | 闪电资源 | `http://sdzyapi.com/api.php/provide/vod/?ac=list` | 7687ms | 59 | 20 | 100% |
| 166 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod/?ac=list` | 8937ms | 59 | 20 | 100% |
| 167 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 3421ms | 31 | 20 | 100% |
| 168 | 香系源 | `https://www.gdlsp.com/api/json.php` | 7532ms | 0 | 20 | 100% |
| 169 | 清水源 | `https://www.xrbsp.com/api/json.php` | 9921ms | 0 | 20 | 100% |
| 170 | 神马云 | `https://api.1080zyku.com/inc/apijson.php/` | 5047ms | 62 | 20 | 100% |
| 171 | IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | 3327ms | 53 | 20 | 100% |
| 172 | 无尽 | `https://api.wujinapi.me/api.php/provide/vod` | 6219ms | 63 | 20 | 100% |
| 173 | 索尼 | `https://suonizy.net/api.php/provide/vod` | 21827ms | 61 | 20 | 100% |
| 174 | 红牛 | `http://hongniuzy2.com/api.php/provide/vod` | 4812ms | 44 | 20 | 100% |
| 175 | 牛牛 | `https://api.niuniuzy.me/api.php/provide/vod` | 11547ms | 59 | 20 | 100% |
| 176 | 虎牙 | `https://huyazy.net/api.php/provide/vod` | 8578ms | 44 | 20 | 100% |
| 177 | 最大 | `http://zuidazy.me/api.php/provide/vod` | 9625ms | 59 | 20 | 100% |
| 178 | 豪华 | `https://haohuazy.com/api.php/provide/vod` | 3422ms | 48 | 20 | 100% |
| 179 | 非凡 | `https://ffzy5.tv/api.php/provide/vod` | 3547ms | 31 | 20 | 100% |
| 180 | 茅台 | `https://mtzy5.com/api.php/provide/vod` | 7015ms | 54 | 20 | 100% |
| 181 | 番茄 | `https://fqzy.me/api.php/provide/vod` | 8655ms | 30 | 20 | 100% |
| 182 | 金鹰 | `https://jyzyapi.com/provide/vod` | 2141ms | 44 | 20 | 100% |
| 183 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 3780ms | 25 | 10 | 82% |
| 184 | 老色逼 - NSFW | `https://apilsbzy1.com/api.php/provide/vod` | 6297ms | 25 | 10 | 100% |
| 185 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 2827ms | 25 | 10 | 100% |
| 186 | 🔞玉兔 | `https://apiyutu.com/api.php/provide/vod/?ac=list` | 4890ms | 25 | 10 | 100% |
| 187 | · 玉兔资源 | `https://yutuzy3.com/api.php/provide/vod/` | 4343ms | 25 | 10 | 100% |
| 188 | · ⚽┃酷克┃体育 | `http://jiduo.3116598.xyz/PHP/pkty.php` | 2469ms | 4 | 0 | 100% |
| 189 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 18327ms | 27 | 0 | 100% |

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

- **松视3 | 采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://api.sexnguon.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **caiji.dbzy5.com┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 45 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 45 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **卧龙资源·wolongzyw┃采集**（连续失败 45 次，历史可用率 0%，HTML） `https://wolongzyw.com/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://to.to-long.com/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 45 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 45 次，历史可用率 0%，CONN_ABORTED） `https://zy.sh0o.cn/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://dbzy.tv/api.php/provide/vod/`
- **a.uezy.pw┃采集**（连续失败 45 次，历史可用率 0%，HTML） `https://a.uezy.pw/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://fqzy4.me/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://gayapi.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://huawei8.live/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.xmm.hk/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 45 次，历史可用率 0%，DEAD_DOMAIN） `https://api.jmzy.com/api.php/provide/vod/`
- **黑木耳点播┃采集**（连续失败 45 次，历史可用率 0%，HTML） `https://json02.heimuer.xyz/api.php/provide/vod/`

## 本轮未通过验活（63）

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
| 影视 • 尤酷[直连] | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快播资源网站┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 华为吧资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 小猫咪资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 金马资源网┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 黑木耳点播┃采集 | HTML | CONTENT | - |
| 👒┃小胡┃资源┃ | CONNECTION_ERROR | NET | 其它网络错误：'ascii' codec can't encode characters in position 13-14: ordinal not in range(128) |
| 色猫2 \| 采集 | HTTP_523 | HTTP | HTTP 523 |
| *抖阴 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 523 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 飘零资源┃采集 | HTTP_403 | HTTP | HTTP 403 |
| 旺旺短剧┃采集 | HTML | CONTENT | - |
| U酷资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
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
| 🧡┃初恋┃官源 | HTML | CONTENT | - |
| 四圈 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 茅台 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 易看 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 探探 \| 采集 | HTML | CONTENT | - |
| 芒果 \| 采集 | HTML | CONTENT | - |
| 黑木耳┃采集 | HTML | CONTENT | - |
| 海外看┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 🎶明星┃MV | HTML | CONTENT | - |
| 旺旺短剧 | HTML | CONTENT | - |
| 豆瓣资源 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |

## 与上一轮相比

新增可用 **8** 个；本轮失效 **1** 个（相对上轮验活版）。

### 新增可用

- ★360m3u8  https://360zy.com/api.php/provide/vod/from/360zy/ac/detail
- ★爱奇艺www  https://www.iqiyizyapi.com/api.php/provide/vod/ac/detail
- ★魔都m3u8  https://www.mdzyapi.com/api.php/provide/vod/from/modum3u8/ac/detail
- ★非凡www  https://www.ffzy.tv/api.php/provide/vod/ac/detail
- ★暴风资源  https://apibfzy.com/api.php/provide/vod/ac/detail
- ★电影天堂  https://api.dyttcj.com/api.php/provide/vod/at/json/ac/detail
- ★百度资源  https://api.apibdzy.com/api.php/provide/vod/ac/detail
- ★则奇资源  https://api.zeqaht.com/api.php/provide/vod/ac/detail

### 本轮失效

- 影视 • 尤酷[直连]  https://api.ukuapi.com/api.php/provide/vod/?ac=list
