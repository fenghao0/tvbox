# TVBox 配置地址（自动生成）

生成时间：2026-12-01 13:25 (UTC+8)　上游数据更新：2026-12-01 13:23 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **182** 个，本轮实测通过 **125** 个，兜底保留 **0** 个，不可用 **57** 个。验活版合计 **125** 个（**68.7%**）。

失败分层：`TLS` 33　`CONTENT` 14　`HTTP` 7　`TCP` 2　`NET` 1

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox-jk@main/config/tvbox-ok.json
```

> 接口体检（2026-12-01 12:57:43）：3/5 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）
>
> - ✅ `raw`：100 站
> - ⚠️ `jsdelivr-cdn`：128 站
> - ⚠️ `jsdelivr-fastly`：128 站
> - ✅ `jsdelivr-gcore`：100 站
> - ⚠️ `jsdelivr-testingcf`：128 站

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
- **排序规则**：前排普通源、后排成人源；各自内部按活跃度（可用 > 历史可用率 > 延迟 > 内容量）排列。

## 本轮实测可用源（125）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 4375ms | 28 | 50 | 85% |
| 2 | 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | 5484ms | 33 | 50 | 90% |
| 3 | www.heiliaozyapi.com | `https://www.heiliaozyapi.com/api.php/provide/vod` | 8484ms | 24 | 50 | 100% |
| 4 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 2905ms | 20 | 30 | 85% |
| 5 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 4905ms | 20 | 30 | 100% |
| 6 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 3905ms | 53 | 30 | 100% |
| 7 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 15282ms | 30 | 30 | 100% |
| 8 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 2829ms | 8 | 30 | 100% |
| 9 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 4890ms | 43 | 20 | 65% |
| 10 | xingba222.com | `https://xingba222.com/api.php/provide/vod` | 5530ms | 42 | 20 | 70% |
| 11 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 5467ms | 29 | 20 | 70% |
| 12 | bhziyuan.com | `https://bhziyuan.com/api.php/provide/vod` | 4547ms | 23 | 20 | 70% |
| 13 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 2687ms | 25 | 20 | 75% |
| 14 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 4047ms | 31 | 20 | 75% |
| 15 | thzy1.me | `https://thzy1.me/api.php/provide/vod` | 5515ms | 15 | 20 | 75% |
| 16 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 4545ms | 17 | 20 | 75% |
| 17 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 7765ms | 24 | 20 | 80% |
| 18 | beiyong.slapibf.com | `https://beiyong.slapibf.com/api.php/provide/vod` | 3859ms | 42 | 20 | 85% |
| 19 | AV-souav资源 | `https://api.souavzy.vip/api.php/provide/vod` | 5625ms | 103 | 20 | 85% |
| 20 | 黄色资源啊啊 | `https://hsckzy888.com/api.php/provide/vod` | 7359ms | 41 | 20 | 85% |
| 21 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod` | 5327ms | 59 | 20 | 85% |
| 22 | hsckzy.xyz | `https://hsckzy.xyz/api.php/provide/vod` | 4280ms | 41 | 20 | 90% |
| 23 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 6952ms | 30 | 20 | 90% |
| 24 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 4952ms | 42 | 20 | 90% |
| 25 | 性吧资源 | `https://xingba111.com/api.php/provide/vod` | 4782ms | 42 | 20 | 90% |
| 26 | 百度资源 | `https://api.apibdzy.com/api.php/provide/vod` | 12000ms | 54 | 20 | 90% |
| 27 | 创享 \| 采集 | `https://ys.cxkjg.cn/api/provide/vod/` | 19967ms | 9 | 20 | 91% |
| 28 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 5045ms | 31 | 20 | 95% |
| 29 | lovedan.net | `https://lovedan.net/api.php/provide/vod` | 5405ms | 70 | 20 | 100% |
| 30 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 5422ms | 25 | 20 | 100% |
| 31 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 5672ms | 36 | 20 | 100% |
| 32 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 3218ms | 29 | 20 | 100% |
| 33 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 7954ms | 70 | 20 | 100% |
| 34 | 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | 12922ms | 22 | 20 | 100% |
| 35 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 3765ms | 32 | 20 | 100% |
| 36 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 3515ms | 42 | 20 | 100% |
| 37 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 5219ms | 21 | 20 | 100% |
| 38 | 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | 6375ms | 30 | 20 | 100% |
| 39 | 大地资源网络 | `https://dadiapi.com/api.php/provide/vod` | 4328ms | 29 | 20 | 100% |
| 40 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 3765ms | 30 | 20 | 100% |
| 41 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 2703ms | 2 | 20 | 100% |
| 42 | api.1080zyku.com┃采集 | `http://api.1080zyku.com/inc/api.php/provide/vod/` | 12687ms | 62 | 20 | 100% |
| 43 | caiji.kuaichezy.org | `https://caiji.kuaichezy.org/api.php/provide/vod` | 16218ms | 59 | 20 | 100% |
| 44 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 5625ms | 44 | 20 | 100% |
| 45 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 3734ms | 44 | 20 | 100% |
| 46 | cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | 6375ms | 40 | 20 | 100% |
| 47 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 4297ms | 51 | 20 | 100% |
| 48 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 3734ms | 44 | 20 | 100% |
| 49 | api.douapi.cc | `https://api.douapi.cc/api.php/provide/vod` | 3750ms | 28 | 20 | 100% |
| 50 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 11859ms | 31 | 20 | 100% |
| 51 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 3454ms | 48 | 20 | 100% |
| 52 | 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | 3500ms | 49 | 20 | 100% |
| 53 | 影视 • 尤酷[直连] | `https://api.ukuapi.com/api.php/provide/vod/?ac=list` | 5640ms | 29 | 20 | 100% |
| 54 | 二月红·🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 4405ms | 31 | 20 | 100% |
| 55 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 3187ms | 103 | 20 | 100% |
| 56 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 6077ms | 63 | 20 | 100% |
| 57 | iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | 3265ms | 53 | 20 | 100% |
| 58 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 3202ms | 29 | 20 | 100% |
| 59 | 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | 2594ms | 32 | 20 | 100% |
| 60 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 4530ms | 51 | 20 | 100% |
| 61 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 5515ms | 63 | 20 | 100% |
| 62 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 4077ms | 24 | 20 | 100% |
| 63 | 无尽资源·api | `https://api.wujinapi.me/api.php/provide/vod` | 3547ms | 63 | 20 | 100% |
| 64 | dxawi·IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | 4875ms | 53 | 20 | 100% |
| 65 | 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | 5250ms | 49 | 20 | 100% |
| 66 | 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | 5202ms | 40 | 20 | 100% |
| 67 | 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | 6875ms | 33 | 20 | 100% |
| 68 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 3780ms | 42 | 20 | 100% |
| 69 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 4719ms | 44 | 20 | 100% |
| 70 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 2859ms | 48 | 20 | 100% |
| 71 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 9609ms | 54 | 20 | 100% |
| 72 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 2827ms | 44 | 20 | 100% |
| 73 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 14375ms | 48 | 20 | 100% |
| 74 | 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | 4265ms | 44 | 20 | 100% |
| 75 | U酷资源┃采集 | `https://api.ukuapi.com/api.php/provide/vod/` | 21015ms | 29 | 20 | 100% |
| 76 | 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | 5280ms | 39 | 20 | 100% |
| 77 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 3717ms | 44 | 20 | 100% |
| 78 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 4452ms | 44 | 20 | 100% |
| 79 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 13202ms | 39 | 20 | 100% |
| 80 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 2891ms | 39 | 20 | 100% |
| 81 | 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | 3829ms | 61 | 20 | 100% |
| 82 | 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | 1907ms | 31 | 20 | 100% |
| 83 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 4032ms | 40 | 20 | 100% |
| 84 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 1844ms | 39 | 20 | 100% |
| 85 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 2000ms | 21 | 20 | 100% |
| 86 | 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | 10844ms | 40 | 20 | 100% |
| 87 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 4202ms | 59 | 20 | 100% |
| 88 | 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 3391ms | 48 | 20 | 100% |
| 89 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 2030ms | 48 | 20 | 100% |
| 90 | 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | 15344ms | 61 | 20 | 100% |
| 91 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 3672ms | 63 | 20 | 100% |
| 92 | 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 3532ms | 48 | 20 | 100% |
| 93 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 4125ms | 62 | 20 | 100% |
| 94 | ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | 3844ms | 53 | 20 | 100% |
| 95 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 1875ms | 44 | 20 | 100% |
| 96 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 7046ms | 103 | 20 | 100% |
| 97 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 3577ms | 28 | 20 | 100% |
| 98 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 13031ms | 6 | 20 | 100% |
| 99 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 5922ms | 65 | 20 | 100% |
| 100 | 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | 4329ms | 17 | 20 | 100% |
| 101 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 3797ms | 28 | 20 | 100% |
| 102 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 2452ms | 32 | 20 | 100% |
| 103 | 索尼-闪电资源 | `https://xsd.sdzyapi.com/api.php/provide/vod` | 4000ms | 59 | 20 | 100% |
| 104 | 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | 4375ms | 49 | 20 | 100% |
| 105 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 3969ms | 54 | 20 | 100% |
| 106 | ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | 3311ms | 32 | 20 | 100% |
| 107 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 2844ms | 31 | 20 | 100% |
| 108 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 2905ms | 44 | 20 | 100% |
| 109 | ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | 4500ms | 48 | 20 | 100% |
| 110 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 4342ms | 62 | 20 | 100% |
| 111 | 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | 3765ms | 61 | 20 | 100% |
| 112 | 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | 12015ms | 39 | 20 | 100% |
| 113 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 4672ms | 42 | 20 | 100% |
| 114 | 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | 3062ms | 44 | 20 | 100% |
| 115 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3484ms | 43 | 20 | 100% |
| 116 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 2516ms | 32 | 20 | 100% |
| 117 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 4842ms | 59 | 20 | 100% |
| 118 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 4421ms | 42 | 20 | 100% |
| 119 | 最大点播 | `https://zuidazy.me/api.php/provide/vod` | 4780ms | 59 | 20 | 100% |
| 120 | 闪电资源 | `https://sdzyapi.com/api.php/provide/vod` | 4782ms | 59 | 20 | 100% |
| 121 | 牛牛点播 | `https://api.niuniuzy.me/api.php/provide/vod` | 14281ms | 59 | 20 | 100% |
| 122 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 5702ms | 31 | 20 | 100% |
| 123 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 5905ms | 25 | 10 | 60% |
| 124 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 6922ms | 25 | 10 | 100% |
| 125 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 2578ms | 27 | 0 | 100% |

### 空库源（1）：能连上但无内容，壳里会显示「暂无数据」

- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`

## 4K 内容（12 个源有 4K 分类，其中 10 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

| 源 | 4K 分类 | 该类条目数 | 备注 |
|---|---|---|---|
| 💕越南(直连) | 4K岛国 | 1659 | `https://vnzyz.com/api.php/provide/vod/?ac=list` |
| 🐉┃索尼┃高清 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/?ac=list` |
| 🎥┃索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/` |
| 索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` |
| 丫丫资源 | 4K电影 | 243 | `https://cj.yayazy.net/api.php/provide/vod` |
| 最大资源 | 4K电影 | 212 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` |
| 最大点播 | 4K电影 | 212 | `https://zuidazy.me/api.php/provide/vod` |
| 闪电资源(切) | 4K电影 | 166 | `http://sdzyapi.com/api.php/provide/vod/` |
| 索尼-闪电资源 | 4K电影 | 166 | `https://xsd.sdzyapi.com/api.php/provide/vod` |
| 闪电资源 | 4K电影 | 166 | `https://sdzyapi.com/api.php/provide/vod` |

### 4K 空壳源（2）：有分类但无内容

- 🎏百度┃采集（4K电影）
- 牛牛点播（4K电影）

## 建议剔除（57）：连续失败 ≥3 次且历史可用率 <30%

- **松视3 | 采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://api.sexnguon.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **caiji.dbzy5.com┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 20 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 20 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **卧龙资源·wolongzyw┃采集**（连续失败 20 次，历史可用率 0%，HTML） `https://wolongzyw.com/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://to.to-long.com/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 20 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 20 次，历史可用率 0%，CONN_ABORTED） `https://zy.sh0o.cn/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://dbzy.tv/api.php/provide/vod/`
- **a.uezy.pw┃采集**（连续失败 20 次，历史可用率 0%，HTML） `https://a.uezy.pw/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://fqzy4.me/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://gayapi.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://huawei8.live/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 20 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.xmm.hk/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 20 次，历史可用率 0%，TIMEOUT） `https://api.jmzy.com/api.php/provide/vod/`
- **黑木耳点播┃采集**（连续失败 20 次，历史可用率 0%，HTML） `https://json02.heimuer.xyz/api.php/provide/vod/`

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
| 🧡┃初恋┃官源 | EMPTY | CONTENT | - |
| 四圈 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 茅台 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 易看 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 探探 \| 采集 | HTML | CONTENT | - |
| 芒果 \| 采集 | HTML | CONTENT | - |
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
