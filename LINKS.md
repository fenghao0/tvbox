# TVBox 配置地址（自动生成）

生成时间：2026-12-01 21:18 (UTC+8)　上游数据更新：2026-12-01 18:03 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **182** 个，本轮实测通过 **123** 个，兜底保留 **2** 个，不可用 **57** 个。验活版合计 **125** 个（**68.7%**）。

失败分层：`TLS` 33　`CONTENT` 14　`HTTP` 8　`TCP` 3　`NET` 1

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox-jk@main/config/tvbox-ok.json
```

> 接口体检（2026-12-01 18:05:09）：4/5 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）
>
> - ✅ `raw`：99 站
> - ⚠️ `jsdelivr-cdn`：100 站
> - ⚠️ `jsdelivr-fastly`：128 站
> - ⚠️ `jsdelivr-gcore`：100 站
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

## 本轮实测可用源（123）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 5202ms | 28 | 50 | 89% |
| 2 | 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | 3140ms | 33 | 50 | 93% |
| 3 | www.heiliaozyapi.com | `https://www.heiliaozyapi.com/api.php/provide/vod` | 2968ms | 24 | 50 | 100% |
| 4 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 2218ms | 20 | 30 | 89% |
| 5 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 4155ms | 53 | 30 | 100% |
| 6 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 4547ms | 8 | 30 | 100% |
| 7 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 6265ms | 30 | 30 | 100% |
| 8 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 3172ms | 20 | 30 | 100% |
| 9 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 3702ms | 62 | 20 | 63% |
| 10 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 4109ms | 43 | 20 | 75% |
| 11 | bhziyuan.com | `https://bhziyuan.com/api.php/provide/vod` | 6672ms | 23 | 20 | 79% |
| 12 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 4516ms | 29 | 20 | 79% |
| 13 | xingba222.com | `https://xingba222.com/api.php/provide/vod` | 3172ms | 42 | 20 | 79% |
| 14 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 3672ms | 17 | 20 | 82% |
| 15 | thzy1.me | `https://thzy1.me/api.php/provide/vod` | 8483ms | 15 | 20 | 82% |
| 16 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 4250ms | 31 | 20 | 82% |
| 17 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 2796ms | 25 | 20 | 82% |
| 18 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 2375ms | 24 | 20 | 86% |
| 19 | beiyong.slapibf.com | `https://beiyong.slapibf.com/api.php/provide/vod` | 5578ms | 42 | 20 | 89% |
| 20 | 黄色资源啊啊 | `https://hsckzy888.com/api.php/provide/vod` | 5172ms | 41 | 20 | 89% |
| 21 | AV-souav资源 | `https://api.souavzy.vip/api.php/provide/vod` | 4688ms | 103 | 20 | 89% |
| 22 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod` | 4890ms | 59 | 20 | 89% |
| 23 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 5468ms | 30 | 20 | 93% |
| 24 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 4641ms | 42 | 20 | 93% |
| 25 | 性吧资源 | `https://xingba111.com/api.php/provide/vod` | 4282ms | 42 | 20 | 93% |
| 26 | hsckzy.xyz | `https://hsckzy.xyz/api.php/provide/vod` | 3094ms | 41 | 20 | 93% |
| 27 | 创享 \| 采集 | `https://ys.cxkjg.cn/api/provide/vod/` | 14827ms | 9 | 20 | 95% |
| 28 | 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | 4922ms | 22 | 20 | 96% |
| 29 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 3719ms | 31 | 20 | 96% |
| 30 | api.1080zyku.com┃采集 | `http://api.1080zyku.com/inc/api.php/provide/vod/` | 4890ms | 62 | 20 | 100% |
| 31 | 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | 6547ms | 61 | 20 | 100% |
| 32 | 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | 3219ms | 61 | 20 | 100% |
| 33 | 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | 4108ms | 61 | 20 | 100% |
| 34 | 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | 3609ms | 30 | 20 | 100% |
| 35 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 3640ms | 30 | 20 | 100% |
| 36 | 大地资源网络 | `https://dadiapi.com/api.php/provide/vod` | 9202ms | 29 | 20 | 100% |
| 37 | 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 3592ms | 48 | 20 | 100% |
| 38 | 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 5015ms | 48 | 20 | 100% |
| 39 | ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | 3172ms | 48 | 20 | 100% |
| 40 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 5797ms | 59 | 20 | 100% |
| 41 | iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | 3984ms | 53 | 20 | 100% |
| 42 | dxawi·IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | 2187ms | 53 | 20 | 100% |
| 43 | ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | 3172ms | 53 | 20 | 100% |
| 44 | 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | 3765ms | 17 | 20 | 100% |
| 45 | 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | 6187ms | 39 | 20 | 100% |
| 46 | 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | 4280ms | 39 | 20 | 100% |
| 47 | 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | 2500ms | 32 | 20 | 100% |
| 48 | ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | 3641ms | 32 | 20 | 100% |
| 49 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 4672ms | 31 | 20 | 100% |
| 50 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 3577ms | 31 | 20 | 100% |
| 51 | 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | 7625ms | 33 | 20 | 100% |
| 52 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 1750ms | 32 | 20 | 100% |
| 53 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 2108ms | 32 | 20 | 100% |
| 54 | 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | 3375ms | 49 | 20 | 100% |
| 55 | 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | 3344ms | 49 | 20 | 100% |
| 56 | 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | 6891ms | 44 | 20 | 100% |
| 57 | 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | 3329ms | 44 | 20 | 100% |
| 58 | cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | 4234ms | 40 | 20 | 100% |
| 59 | 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | 7109ms | 40 | 20 | 100% |
| 60 | 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | 5467ms | 40 | 20 | 100% |
| 61 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 2875ms | 24 | 20 | 100% |
| 62 | api.douapi.cc | `https://api.douapi.cc/api.php/provide/vod` | 2641ms | 28 | 20 | 100% |
| 63 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 5530ms | 44 | 20 | 100% |
| 64 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 5140ms | 44 | 20 | 100% |
| 65 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 7452ms | 54 | 20 | 100% |
| 66 | 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | 4437ms | 49 | 20 | 100% |
| 67 | 索尼-闪电资源 | `https://xsd.sdzyapi.com/api.php/provide/vod` | 4594ms | 59 | 20 | 100% |
| 68 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 6405ms | 51 | 20 | 100% |
| 69 | 牛牛点播 | `https://api.niuniuzy.me/api.php/provide/vod` | 8000ms | 59 | 20 | 100% |
| 70 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 4109ms | 42 | 20 | 100% |
| 71 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 6265ms | 21 | 20 | 100% |
| 72 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 3405ms | 44 | 20 | 100% |
| 73 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 4219ms | 36 | 20 | 100% |
| 74 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 2375ms | 44 | 20 | 100% |
| 75 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 7468ms | 48 | 20 | 100% |
| 76 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 3500ms | 48 | 20 | 100% |
| 77 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 2577ms | 63 | 20 | 100% |
| 78 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 3280ms | 2 | 20 | 100% |
| 79 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 6187ms | 40 | 20 | 100% |
| 80 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 2875ms | 63 | 20 | 100% |
| 81 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 4750ms | 63 | 20 | 100% |
| 82 | 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | 3202ms | 31 | 20 | 100% |
| 83 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 2797ms | 21 | 20 | 100% |
| 84 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 4843ms | 103 | 20 | 100% |
| 85 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 3859ms | 103 | 20 | 100% |
| 86 | 影视 • 尤酷[直连] | `https://api.ukuapi.com/api.php/provide/vod/?ac=list` | 6563ms | 29 | 20 | 100% |
| 87 | U酷资源┃采集 | `https://api.ukuapi.com/api.php/provide/vod/` | 4484ms | 29 | 20 | 100% |
| 88 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 4125ms | 28 | 20 | 100% |
| 89 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 4311ms | 28 | 20 | 100% |
| 90 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 3484ms | 29 | 20 | 100% |
| 91 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 2858ms | 44 | 20 | 100% |
| 92 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 4172ms | 44 | 20 | 100% |
| 93 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 3750ms | 59 | 20 | 100% |
| 94 | 闪电资源 | `https://sdzyapi.com/api.php/provide/vod` | 3140ms | 59 | 20 | 100% |
| 95 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 3531ms | 42 | 20 | 100% |
| 96 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 3188ms | 42 | 20 | 100% |
| 97 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 1984ms | 42 | 20 | 100% |
| 98 | 最大点播 | `https://zuidazy.me/api.php/provide/vod` | 6437ms | 59 | 20 | 100% |
| 99 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 2500ms | 48 | 20 | 100% |
| 100 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 3405ms | 48 | 20 | 100% |
| 101 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 5702ms | 39 | 20 | 100% |
| 102 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 1905ms | 31 | 20 | 100% |
| 103 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 2108ms | 25 | 20 | 100% |
| 104 | caiji.kuaichezy.org | `https://caiji.kuaichezy.org/api.php/provide/vod` | 4656ms | 59 | 20 | 100% |
| 105 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 4594ms | 44 | 20 | 100% |
| 106 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 2530ms | 39 | 20 | 100% |
| 107 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 2015ms | 39 | 20 | 100% |
| 108 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 4265ms | 44 | 20 | 100% |
| 109 | lovedan.net | `https://lovedan.net/api.php/provide/vod` | 3952ms | 70 | 20 | 100% |
| 110 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 3844ms | 62 | 20 | 100% |
| 111 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3780ms | 43 | 20 | 100% |
| 112 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 3625ms | 65 | 20 | 100% |
| 113 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 3515ms | 29 | 20 | 100% |
| 114 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 3280ms | 6 | 20 | 100% |
| 115 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 3156ms | 51 | 20 | 100% |
| 116 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 3062ms | 44 | 20 | 100% |
| 117 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 3015ms | 32 | 20 | 100% |
| 118 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 2500ms | 70 | 20 | 100% |
| 119 | 无尽资源·api | `https://api.wujinapi.me/api.php/provide/vod` | 2030ms | 63 | 20 | 100% |
| 120 | 二月红·🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 1827ms | 31 | 20 | 100% |
| 121 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 3766ms | 25 | 10 | 71% |
| 122 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 5328ms | 25 | 10 | 100% |
| 123 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 2842ms | 27 | 0 | 100% |

### 空库源（1）：能连上但无内容，壳里会显示「暂无数据」

- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`

## 4K 内容（12 个源有 4K 分类，其中 12 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

| 源 | 4K 分类 | 该类条目数 | 备注 |
|---|---|---|---|
| 💕越南(直连) | 4K岛国 | 1659 | `https://vnzyz.com/api.php/provide/vod/?ac=list` |
| 🐉┃索尼┃高清 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/?ac=list` |
| 🎥┃索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/` |
| 索尼┃资源 | 4K电影 | 838 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` |
| caiji.kuaichezy.org | 4K电影 | 256 | `https://caiji.kuaichezy.org/api.php/provide/vod` |
| 牛牛点播 | 4K电影 | 253 | `https://api.niuniuzy.me/api.php/provide/vod` |
| 丫丫资源 | 4K电影 | 243 | `https://cj.yayazy.net/api.php/provide/vod` |
| 最大资源 | 4K电影 | 212 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` |
| 最大点播 | 4K电影 | 212 | `https://zuidazy.me/api.php/provide/vod` |
| 索尼-闪电资源 | 4K电影 | 166 | `https://xsd.sdzyapi.com/api.php/provide/vod` |
| 闪电资源(切) | 4K电影 | 166 | `http://sdzyapi.com/api.php/provide/vod/` |
| 闪电资源 | 4K电影 | 166 | `https://sdzyapi.com/api.php/provide/vod` |

## 兜底保留（2）：本轮失败但上轮可用，暂留在验活版

| 名称 | API | 本轮结果 | 连续失败 |
|---|---|---|---|
| 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | HTTP_502 | 1 |
| 百度资源 | `https://api.apibdzy.com/api.php/provide/vod` | TIMEOUT | 1 |

## 建议剔除（57）：连续失败 ≥3 次且历史可用率 <30%

- **三九影視┃采集**（连续失败 28 次，历史可用率 0%，HTTP_523） `https://www.39kan.com/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 28 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **飞速资源┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://www.feisuzyapi.com/api.php/provide/vod/`
- **奇虎资源┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.qhzyapi.com/api.php/provide/vod/`
- **松视3 | 采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://api.sexnguon.com/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://to.to-long.com/api.php/provide/vod/`
- **快车资源┃采集**（连续失败 28 次，历史可用率 0%，TLS_CERT） `https://caiji.kczyapi.com/api.php/provide/vod/`
- **四九资源┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://49zyw.com/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://fqzy4.me/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://gayapi.com/api.php/provide/vod/`
- **蜂巢片库┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://api.fczy888.me/api.php/provide/vod/`
- **飘零资源┃采集**（连续失败 28 次，历史可用率 0%，HTTP_403） `https://p2100.net/api.php/provide/vod/`
- **黑木耳┃采集**（连续失败 28 次，历史可用率 0%，HTML） `https://json.heimuer.xyz/api.php/provide/vod/`
- **飘花影院┃采集**（连续失败 28 次，历史可用率 0%，HTTP_404） `http://www.ahjiuman.com/api.php/provide/vod/`
- **每天资源┃采集**（连续失败 28 次，历史可用率 0%，HTTP_404） `http://47.113.126.237:1234/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 28 次，历史可用率 0%，TIMEOUT） `https://api.jmzy.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 28 次，历史可用率 0%，DEAD_DOMAIN） `https://huawei8.live/api.php/provide/vod/`
- **卧龙资源·wolongzyw┃采集**（连续失败 28 次，历史可用率 0%，HTML） `https://wolongzyw.com/api.php/provide/vod/`
- **卧龙点播┃采集**（连续失败 28 次，历史可用率 0%，HTML） `https://collect.wolongzyw.com/api.php/provide/vod/`

## 本轮未通过验活（57）

| 源 | 结果 | 层级 | 原因 |
|---|---|---|---|
| 芒果 \| 采集 | HTML | CONTENT | - |
| 三九影視┃采集 | HTTP_523 | HTTP | HTTP 523 |
| 探探 \| 采集 | HTML | CONTENT | - |
| www.yyzywcj.com┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 飞速资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 🛰️飞速┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 茅台 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 奇虎资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 松视3 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| to.to-long.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快车资源┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 四九资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 卧龙资源·collect┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 易看 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 523 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| fqzy4.me┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 成人23 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 🔥┃小胡┃4K | HTTP_502 | HTTP | HTTP 502 |
| 快播资源网站┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 蜂巢片库┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 飘零资源┃采集 | HTTP_403 | HTTP | HTTP 403 |
| 黑木耳┃采集 | HTML | CONTENT | - |
| 飘花影院┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 每天资源┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 金马资源网┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 华为吧资源┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 成人27 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 色猫2 \| 采集 | HTTP_523 | HTTP | 沿用上轮结论（轮换跳过） |
| 🎶明星┃MV | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 🧡┃初恋┃官源 | EMPTY | CONTENT | 沿用上轮结论（轮换跳过） |
| 卧龙资源·wolongzyw┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 影视 • 卧龙资源[直连] | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 卧龙点播┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 旺旺资源┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 魔爪资源┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 七七影视┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| www.heimuer.tv┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| a.uezy.pw┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 豆瓣资源·caiji┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 快云资源┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 旺旺短剧┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| caiji.dbzy5.com┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| ⛱┃可可┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 海外看┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 熊掌资源┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| *抖阴 \| 采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 小猫咪资源┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| www.fantuan.tv┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 🦁┃四九┃资源 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 种子短剧┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 豆瓣资源·dbzy┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| 四圈 \| 采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| zy.jinchancaiji.com┃采集 | DEAD_DOMAIN | TLS | 沿用上轮结论（轮换跳过） |
| vs.okcdn100.top┃采集 | HTTP_404 | HTTP | 沿用上轮结论（轮换跳过） |
| zy.sh0o.cn┃采集 | CONN_ABORTED | TCP | 沿用上轮结论（轮换跳过） |
| 黑木耳点播┃采集 | HTML | CONTENT | 沿用上轮结论（轮换跳过） |
| 👒┃小胡┃资源┃ | CONNECTION_ERROR | NET | 沿用上轮结论（轮换跳过） |

## 与上一轮相比

新增可用 **1** 个；本轮失效 **2** 个（相对上轮验活版）。

### 新增可用

- ❤优质资源  https://api.1080zyku.com/inc/api_mac10.php?ac=list

### 本轮失效

- 🎏百度┃采集  https://api.apibdzy.com/api.php/provide/vod/?ac=list
- 百度资源  https://api.apibdzy.com/api.php/provide/vod
