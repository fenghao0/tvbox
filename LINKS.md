# TVBox 配置地址（自动生成）

生成时间：2026-12-01 12:21 (UTC+8)　上游数据更新：2026-12-01 12:20 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **185** 个，本轮实测通过 **128** 个，兜底保留 **0** 个，不可用 **57** 个。验活版合计 **128** 个（**69.2%**）。

失败分层：`TLS` 35　`CONTENT` 13　`HTTP` 7　`TCP` 1　`NET` 1

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox-jk@main/config/tvbox-ok.json
```

## 全量版（包含暂时不可用的源）

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox-jk@main/config/tvbox-all.json
```

## 跟踪快照（机器可读）

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox-jk@main/config/status.json
```

## GitHub 原始直链（备用）

```
https://raw.githubusercontent.com/fenghao0/tvbox-jk/main/config/tvbox-ok.json
```

## 更新与验活说明

- 每天 4 次（北京 07:00 / 12:00 / 18:00 / 23:00）在本机同步上游并验活，结果推送到本仓库。
- 验活口径：请求接口 `?ac=list`，解析出 CMS JSON（含 list/class）或 XML（含 list 节点）才算通过。
- 同一 API 只测一次；同一域名的源串行探测，避免触发源站限速。
- 自适应超时：首次 10s，超时类失败再放宽到 25s 重试——慢但能用的源不再被误杀。
- 失败按层记录（DNS / TCP / TLS / HTTP / CONTENT），区分「域名没了」「握手被重置」「网页拦截」。
- 兜底只针对临时性失败（超时/重置/5xx）；DNS 失败、端口拒连、4xx 属确定性死亡，不保留。

## 本轮实测可用源（128）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 4172ms | 28 | 50 | 81% |
| 2 | 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | 14719ms | 33 | 50 | 88% |
| 3 | www.heiliaozyapi.com | `https://www.heiliaozyapi.com/api.php/provide/vod` | 2765ms | 24 | 50 | 100% |
| 4 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 1890ms | 20 | 30 | 81% |
| 5 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 2234ms | 20 | 30 | 100% |
| 6 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 3155ms | 53 | 30 | 100% |
| 7 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 7234ms | 30 | 30 | 100% |
| 8 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 3187ms | 8 | 30 | 100% |
| 9 | vnzyz.com | `https://vnzyz.com/api.php/provide/vod` | 5717ms | 21 | 20 | 50% |
| 10 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 4266ms | 43 | 20 | 56% |
| 11 | xingba222.com | `https://xingba222.com/api.php/provide/vod` | 5515ms | 42 | 20 | 62% |
| 12 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 4937ms | 29 | 20 | 62% |
| 13 | bhziyuan.com | `https://bhziyuan.com/api.php/provide/vod` | 3047ms | 23 | 20 | 62% |
| 14 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 2031ms | 25 | 20 | 69% |
| 15 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 3827ms | 31 | 20 | 69% |
| 16 | thzy1.me | `https://thzy1.me/api.php/provide/vod` | 5077ms | 15 | 20 | 69% |
| 17 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 3391ms | 17 | 20 | 69% |
| 18 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 2469ms | 24 | 20 | 75% |
| 19 | beiyong.slapibf.com | `https://beiyong.slapibf.com/api.php/provide/vod` | 4545ms | 42 | 20 | 81% |
| 20 | AV-souav资源 | `https://api.souavzy.vip/api.php/provide/vod` | 4765ms | 103 | 20 | 81% |
| 21 | 黄色资源啊啊 | `https://hsckzy888.com/api.php/provide/vod` | 3312ms | 41 | 20 | 81% |
| 22 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod` | 4827ms | 59 | 20 | 81% |
| 23 | 创享 \| 采集 | `https://ys.cxkjg.cn/api/provide/vod/` | 10000ms | 9 | 20 | 86% |
| 24 | hsckzy.xyz | `https://hsckzy.xyz/api.php/provide/vod` | 3937ms | 41 | 20 | 88% |
| 25 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 4593ms | 30 | 20 | 88% |
| 26 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 5141ms | 42 | 20 | 88% |
| 27 | 性吧资源 | `https://xingba111.com/api.php/provide/vod` | 3077ms | 42 | 20 | 88% |
| 28 | 百度资源 | `https://api.apibdzy.com/api.php/provide/vod` | 5280ms | 54 | 20 | 88% |
| 29 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 5405ms | 31 | 20 | 94% |
| 30 | lovedan.net | `https://lovedan.net/api.php/provide/vod` | 3577ms | 70 | 20 | 100% |
| 31 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 4577ms | 25 | 20 | 100% |
| 32 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 5140ms | 36 | 20 | 100% |
| 33 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 3515ms | 29 | 20 | 100% |
| 34 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 4672ms | 70 | 20 | 100% |
| 35 | 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | 5344ms | 22 | 20 | 100% |
| 36 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 2546ms | 32 | 20 | 100% |
| 37 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 3500ms | 42 | 20 | 100% |
| 38 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 5686ms | 21 | 20 | 100% |
| 39 | 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | 2859ms | 30 | 20 | 100% |
| 40 | 大地资源网络 | `https://dadiapi.com/api.php/provide/vod` | 6547ms | 29 | 20 | 100% |
| 41 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 2702ms | 30 | 20 | 100% |
| 42 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 3702ms | 2 | 20 | 100% |
| 43 | api.1080zyku.com┃采集 | `http://api.1080zyku.com/inc/api.php/provide/vod/` | 3342ms | 62 | 20 | 100% |
| 44 | caiji.kuaichezy.org | `https://caiji.kuaichezy.org/api.php/provide/vod` | 7547ms | 59 | 20 | 100% |
| 45 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 2047ms | 44 | 20 | 100% |
| 46 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 4202ms | 44 | 20 | 100% |
| 47 | cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | 3937ms | 40 | 20 | 100% |
| 48 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 4422ms | 51 | 20 | 100% |
| 49 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 2702ms | 44 | 20 | 100% |
| 50 | api.douapi.cc | `https://api.douapi.cc/api.php/provide/vod` | 4046ms | 28 | 20 | 100% |
| 51 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 2515ms | 31 | 20 | 100% |
| 52 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 5421ms | 48 | 20 | 100% |
| 53 | 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | 2329ms | 49 | 20 | 100% |
| 54 | 影视 • 尤酷[直连] | `https://api.ukuapi.com/api.php/provide/vod/?ac=list` | 5327ms | 29 | 20 | 100% |
| 55 | 二月红·🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 2828ms | 31 | 20 | 100% |
| 56 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 5140ms | 103 | 20 | 100% |
| 57 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 2734ms | 63 | 20 | 100% |
| 58 | iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | 2750ms | 53 | 20 | 100% |
| 59 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 3046ms | 29 | 20 | 100% |
| 60 | 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | 1905ms | 32 | 20 | 100% |
| 61 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 3063ms | 51 | 20 | 100% |
| 62 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 3750ms | 63 | 20 | 100% |
| 63 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 2921ms | 24 | 20 | 100% |
| 64 | 无尽资源·api | `https://api.wujinapi.me/api.php/provide/vod` | 2640ms | 63 | 20 | 100% |
| 65 | dxawi·IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | 2344ms | 53 | 20 | 100% |
| 66 | 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | 3515ms | 49 | 20 | 100% |
| 67 | 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | 6155ms | 40 | 20 | 100% |
| 68 | 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | 4265ms | 33 | 20 | 100% |
| 69 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 2827ms | 42 | 20 | 100% |
| 70 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 5172ms | 44 | 20 | 100% |
| 71 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 3125ms | 48 | 20 | 100% |
| 72 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 6422ms | 54 | 20 | 100% |
| 73 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 4045ms | 44 | 20 | 100% |
| 74 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 2655ms | 48 | 20 | 100% |
| 75 | 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | 3342ms | 44 | 20 | 100% |
| 76 | U酷资源┃采集 | `https://api.ukuapi.com/api.php/provide/vod/` | 3905ms | 29 | 20 | 100% |
| 77 | 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | 3640ms | 39 | 20 | 100% |
| 78 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 2969ms | 44 | 20 | 100% |
| 79 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 2750ms | 44 | 20 | 100% |
| 80 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 4062ms | 39 | 20 | 100% |
| 81 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 2015ms | 39 | 20 | 100% |
| 82 | 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | 3375ms | 61 | 20 | 100% |
| 83 | 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | 1577ms | 31 | 20 | 100% |
| 84 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 3952ms | 40 | 20 | 100% |
| 85 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 2265ms | 39 | 20 | 100% |
| 86 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 1719ms | 21 | 20 | 100% |
| 87 | 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | 2265ms | 40 | 20 | 100% |
| 88 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 3640ms | 59 | 20 | 100% |
| 89 | 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 2766ms | 48 | 20 | 100% |
| 90 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 2094ms | 48 | 20 | 100% |
| 91 | 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | 3562ms | 61 | 20 | 100% |
| 92 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 4093ms | 63 | 20 | 100% |
| 93 | 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 3406ms | 48 | 20 | 100% |
| 94 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 6234ms | 62 | 20 | 100% |
| 95 | ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | 2406ms | 53 | 20 | 100% |
| 96 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 5282ms | 44 | 20 | 100% |
| 97 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 3937ms | 103 | 20 | 100% |
| 98 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 7297ms | 28 | 20 | 100% |
| 99 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 2672ms | 6 | 20 | 100% |
| 100 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 4469ms | 65 | 20 | 100% |
| 101 | 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | 2390ms | 17 | 20 | 100% |
| 102 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 2015ms | 28 | 20 | 100% |
| 103 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 3297ms | 32 | 20 | 100% |
| 104 | 索尼-闪电资源 | `https://xsd.sdzyapi.com/api.php/provide/vod` | 4657ms | 59 | 20 | 100% |
| 105 | 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | 2967ms | 49 | 20 | 100% |
| 106 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 4483ms | 54 | 20 | 100% |
| 107 | ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | 2547ms | 32 | 20 | 100% |
| 108 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 2312ms | 31 | 20 | 100% |
| 109 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 2437ms | 44 | 20 | 100% |
| 110 | ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | 2765ms | 48 | 20 | 100% |
| 111 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 3938ms | 62 | 20 | 100% |
| 112 | 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | 3297ms | 61 | 20 | 100% |
| 113 | 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | 2655ms | 39 | 20 | 100% |
| 114 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 4702ms | 42 | 20 | 100% |
| 115 | 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | 2656ms | 44 | 20 | 100% |
| 116 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3641ms | 43 | 20 | 100% |
| 117 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 2468ms | 32 | 20 | 100% |
| 118 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 3452ms | 59 | 20 | 100% |
| 119 | 最大点播 | `https://zuidazy.me/api.php/provide/vod` | 4500ms | 59 | 20 | 100% |
| 120 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 3750ms | 42 | 20 | 100% |
| 121 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod` | 2702ms | 59 | 20 | 100% |
| 122 | 闪电资源 | `https://sdzyapi.com/api.php/provide/vod` | 5390ms | 59 | 20 | 100% |
| 123 | 牛牛点播 | `https://api.niuniuzy.me/api.php/provide/vod` | 4905ms | 59 | 20 | 100% |
| 124 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 2827ms | 31 | 20 | 100% |
| 125 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 3594ms | 25 | 10 | 50% |
| 126 | AV-老色逼资源 | `https://apilsbzy1.com/api.php/provide/vod` | 4202ms | 25 | 10 | 56% |
| 127 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 2844ms | 25 | 10 | 100% |
| 128 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 2281ms | 27 | 0 | 100% |

### 空库源（1）：能连上但无内容，壳里会显示「暂无数据」

- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`

## 4K 内容（16 个源有 4K 分类，其中 14 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

| 源 | 4K 分类 | 该类条目数 | 备注 |
|---|---|---|---|
| vnzyz.com | 4K岛国 | 1659 | `https://vnzyz.com/api.php/provide/vod` |
| 💕越南(直连) | 4K岛国 | 1659 | `https://vnzyz.com/api.php/provide/vod/?ac=list` |
| 🐉┃索尼┃高清 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/?ac=list` |
| 🎥┃索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/` |
| 索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` |
| caiji.kuaichezy.org | 4K电影 | 256 | `https://caiji.kuaichezy.org/api.php/provide/vod` |
| 牛牛点播 | 4K电影 | 253 | `https://api.niuniuzy.me/api.php/provide/vod` |
| 丫丫资源 | 4K电影 | 243 | `https://cj.yayazy.net/api.php/provide/vod` |
| 最大资源 | 4K电影 | 212 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` |
| 最大点播 | 4K电影 | 212 | `https://zuidazy.me/api.php/provide/vod` |
| 最大资源 | 4K电影 | 212 | `https://api.zuidapi.com/api.php/provide/vod` |
| 闪电资源(切) | 4K电影 | 166 | `http://sdzyapi.com/api.php/provide/vod/` |
| 索尼-闪电资源 | 4K电影 | 166 | `https://xsd.sdzyapi.com/api.php/provide/vod` |
| 闪电资源 | 4K电影 | 166 | `https://sdzyapi.com/api.php/provide/vod` |

### 4K 空壳源（2）：有分类但无内容

- 🎏百度┃采集（4K电影）
- 百度资源（4K电影）

## 建议剔除（57）：连续失败 ≥3 次且历史可用率 <30%

- **松视3 | 采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://api.sexnguon.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **caiji.dbzy5.com┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 16 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 16 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **卧龙资源·wolongzyw┃采集**（连续失败 16 次，历史可用率 0%，HTML） `https://wolongzyw.com/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://to.to-long.com/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 16 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 16 次，历史可用率 0%，CONN_ABORTED） `https://zy.sh0o.cn/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://dbzy.tv/api.php/provide/vod/`
- **a.uezy.pw┃采集**（连续失败 16 次，历史可用率 0%，HTML） `https://a.uezy.pw/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://fqzy4.me/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://gayapi.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://huawei8.live/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 16 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.xmm.hk/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 16 次，历史可用率 0%，TLS_ERROR） `https://api.jmzy.com/api.php/provide/vod/`
- **黑木耳点播┃采集**（连续失败 16 次，历史可用率 0%，HTML） `https://json02.heimuer.xyz/api.php/provide/vod/`

## 本轮未通过验活（57）

| 源 | 结果 | 层级 | 原因 |
|---|---|---|---|
| 松视3 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| zy.jinchancaiji.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| caiji.dbzy5.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| vs.okcdn100.top┃采集 | HTTP_404 | HTTP | HTTP 404 |
| www.yyzywcj.com┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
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
| 金马资源网┃采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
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
| 🧡┃初恋┃官源 | EMPTY | CONTENT | - |
| 四圈 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 茅台 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 易看 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 探探 \| 采集 | HTML | CONTENT | - |
| 芒果 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 黑木耳┃采集 | HTML | CONTENT | - |
| 海外看┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 🎶明星┃MV | HTML | CONTENT | - |
| 成人23 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 成人27 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |

## 与上一轮相比

新增可用 **0** 个；本轮失效 **0** 个（相对上轮验活版）。

### 新增可用

- 无

### 本轮失效

- 无
