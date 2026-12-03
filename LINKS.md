# TVBox 配置地址（自动生成）

生成时间：2026-12-03 18:28 (UTC+8)　上游数据更新：2026-12-03 00:06 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **255** 个，本轮实测通过 **152** 个，兜底保留 **34** 个，不可用 **53** 个。验活版合计 **186** 个（**72.9%**）。

失败分层：`TCP` 29　`TLS` 28　`DNS` 24　`CONTENT` 17　`HTTP` 4　`NET` 1

失败归类：net_blocked 53　other 50

> `net_blocked` 是网络层失败（DNS/连接/超时），换网络大概率复活，不计入源质量；`api_incompat` 是接口结构不兼容，需修解析；`stream_fail` 多为抖动，重试可恢复。

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
```

> 接口体检（2026-12-03 02:00:52）：4/5 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）
>
> - ✅ `raw`：137 站
> - ⚠️ `jsdelivr-cdn`：136 站
> - ⚠️ `jsdelivr-fastly`：136 站
> - ⚠️ `jsdelivr-gcore`：136 站
> - ⚠️ `jsdelivr-testingcf`：136 站

## 全量版（仅含验活通过的源，不分普通/成人/三级）

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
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

- 每天 1 次（北京 01:00）在本机同步上游并验活，结果推送到本仓库；轮换模式下每轮测一半源，24 小时覆盖全量两遍。
- 验活口径：请求接口 `?ac=list`，解析出 CMS JSON（含 list/class）或 XML（含 list 节点）才算通过。
- 同一 API 只测一次；同一域名的源串行探测，避免触发源站限速。
- 自适应超时：首次 10s，超时类失败再放宽到 25s 重试——慢但能用的源不再被误杀。
- 失败按层记录（DNS / TCP / TLS / HTTP / FORBIDDEN / CONTENT），区分「域名没了」「握手被重置」「网页拦截」「被限流」。
- **403/429 单列为 `FORBIDDEN`**：这是被拦截或被限流，换 UA、换 IP、等一会儿都可能恢复，不等于源站死掉 —— 和 404/410（端点确实不存在）分开记。
- **网络层失败永不判死**：DNS / TCP / TLS 超时、握手中断、连接重置只说明「探测端到当前网络路径不通」，换网络或换时段可能恢复。证书错误尤其如此（多为本机代理导致）。
- 兜底只针对临时性失败（超时/重置/5xx）；DNS 失败、端口拒连、4xx 属确定性死亡，不保留。
- **排序规则**：前排普通源、后排另一类源；各自内部按 **播放判定（流畅 > 偶卡 > 卡顿 > 未知）> 本轮可用 > 历史可用率 > 连续失败少 > 响应快 > 内容量** 排列。
- **本清单列的是去重前的全量可用源**；配置里已按「同域名 + 同路径」去重（上游多位作者常收录同一后端），所以条目数会少于本清单，且个别源的名称与配置不同。

## 本轮实测可用源（152）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 7546ms | 0 | 50 | 95% |
| 2 | 黑料 - NSFW | `https://www.heiliaozyapi.com/api.php/provide/vod` | 2484ms | 0 | 50 | 100% |
| 3 | 🔞奥斯卡 | `https://aosikazy.com/api.php/provide/vod/?ac=list` | 4983ms | 0 | 50 | 100% |
| 4 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 6077ms | 0 | 30 | 75% |
| 5 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 4625ms | 0 | 30 | 77% |
| 6 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 8656ms | 0 | 30 | 94% |
| 7 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 1484ms | 0 | 30 | 100% |
| 8 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 8172ms | 30 | 30 | 100% |
| 9 | 💝分享猫眼 | `https://api.maoyanapi.top/api.php/provide/vod/at/json` | 1718ms | 0 | 30 | 100% |
| 10 | [650ms\|直播] 🐝非凡资源 「tvyuan」 [1.4s] | `http://cj.ffzyapi.com/api.php/provide/vod/?ac=list` | 6312ms | 0 | 20 | 58% |
| 11 | 1080资源 | `https://api.1080zyku.com/inc/api_mac10.php` | 6750ms | 0 | 20 | 67% |
| 12 | 量子资源 | `https://cj.lziapi.com/api.php/provide/vod/?ac=list` | 8031ms | 0 | 20 | 67% |
| 13 | 神马云 | `https://api.1080zyku.com/inc/apijson.php/` | 8453ms | 0 | 20 | 67% |
| 14 | 索尼 | `https://suonizy.net/api.php/provide/vod` | 6640ms | 0 | 20 | 67% |
| 15 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 6922ms | 0 | 20 | 67% |
| 16 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 7656ms | 0 | 20 | 69% |
| 17 | [650ms\|直播] 🌼如意┃影视🌼 「tvyuan」 [1.5s] | `http://cj.rycjapi.com/api.php/provide/vod` | 6297ms | 0 | 20 | 70% |
| 18 | [474ms\|123] 电影天堂 「tvyuan」 [0.0s] | `http://caiji.dyttzyapi.com/api.php/provide/vod/?ac=list` | 5608ms | 0 | 20 | 70% |
| 19 | [650ms\|直播] 🐝量子资源 「tvyuan」 [0.2s] | `http://cj.lziapi.com/api.php/provide/vod/?ac=list` | 5811ms | 0 | 20 | 70% |
| 20 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 10437ms | 0 | 20 | 70% |
| 21 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 8421ms | 0 | 20 | 72% |
| 22 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 7734ms | 0 | 20 | 72% |
| 23 | 影视 • 尤酷[直连] | `https://api.ukuapi.com/api.php/provide/vod/?ac=list` | 10406ms | 0 | 20 | 75% |
| 24 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 8733ms | 0 | 20 | 88% |
| 25 | 杏吧 - NSFW | `https://xingba222.com/api.php/provide/vod` | 4125ms | 0 | 20 | 90% |
| 26 | 桃花 - NSFW | `https://thzy1.me/api.php/provide/vod` | 10077ms | 0 | 20 | 90% |
| 27 | 百度云 | `https://api.apibdzy.com/api.php/provide/vod` | 5358ms | 0 | 20 | 90% |
| 28 | 百花 | `https://bhziyuan.com/api.php/provide/vod` | 4952ms | 0 | 20 | 90% |
| 29 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 4000ms | 0 | 20 | 92% |
| 30 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 22561ms | 0 | 20 | 92% |
| 31 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 14593ms | 0 | 20 | 92% |
| 32 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 7405ms | 0 | 20 | 93% |
| 33 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 6375ms | 0 | 20 | 93% |
| 34 | 新极品 | `https://jipinvip1.com/api.php/provide/vod` | 5781ms | 0 | 20 | 94% |
| 35 | 森林 - NSFW | `https://beiyong.slapibf.com/api.php/provide/vod` | 20516ms | 0 | 20 | 95% |
| 36 | X色仓库 | `https://hsckzy888.com/api.php/provide/vod` | 6719ms | 0 | 20 | 95% |
| 37 | 鸭鸭 | `https://cj.yayazy.net/api.php/provide/vod` | 7219ms | 0 | 20 | 95% |
| 38 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 5250ms | 0 | 20 | 97% |
| 39 | 黄色仓库 | `https://hsckzy.xyz/api.php/provide/vod` | 8358ms | 0 | 20 | 97% |
| 40 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 5297ms | 0 | 20 | 98% |
| 41 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 51812ms | 0 | 20 | 98% |
| 42 | 黄AVZY - NSFW | `https://www.pgxdy.com/api/json.php` | 4077ms | 0 | 20 | 100% |
| 43 | 美少女 - NSFW | `https://www.msnii.com/api/json.php` | 2265ms | 0 | 20 | 100% |
| 44 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 4593ms | 0 | 20 | 100% |
| 45 | 白嫖 - NSFW | `https://www.kxgav.com/api/json.php` | 2375ms | 0 | 20 | 100% |
| 46 | 豆豆 - NSFW | `https://api.douapi.cc/api.php/provide/vod` | 122234ms | 0 | 20 | 100% |
| 47 | 小鸡 - NSFW | `https://api.xiaojizy.live/provide/vod` | 4577ms | 0 | 20 | 100% |
| 48 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 11406ms | 0 | 20 | 100% |
| 49 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 8047ms | 0 | 20 | 100% |
| 50 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 18218ms | 0 | 20 | 100% |
| 51 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 38984ms | 0 | 20 | 100% |
| 52 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 9594ms | 0 | 20 | 100% |
| 53 | ❤ckzy | `https://ckzy.me/api.php/provide/vod/?ac=list` | 66484ms | 0 | 20 | 100% |
| 54 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 71530ms | 0 | 20 | 100% |
| 55 | 越南 | `https://api.vnzyz.com/api.php/provide/vod` | 5218ms | 0 | 20 | 100% |
| 56 | 艾旦 | `https://lovedan.net/api.php/provide/vod` | 21827ms | 0 | 20 | 100% |
| 57 | [650ms\|直播] 👖裤佬丨采集 「tvyuan」 [1.0s] | `https://api.wsyzy.net/api.php/provide/vod` | 10358ms | 0 | 20 | 100% |
| 58 | [209ms\|我的] 闪电API 「tvyuan」 [1.1s] | `https://sdzyapi.com/api.php/provide/vod` | 13483ms | 0 | 20 | 100% |
| 59 | 最大 (api.zuidapi.com 2) | `https://api.zuidapi.com/api.php/provide/vod` | 14483ms | 0 | 20 | 100% |
| 60 | 速播 (suboziyuan.net 2) | `https://www.suboziyuan.net/api.php/provide/vod` | 20610ms | 0 | 20 | 100% |
| 61 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 6953ms | 0 | 20 | 100% |
| 62 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 3421ms | 0 | 20 | 100% |
| 63 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 7250ms | 0 | 20 | 100% |
| 64 | 🍀┃巨量┃资源·1号VIP源 | `https://api.juliang.live/api/provide/vod` | 4016ms | 0 | 20 | 100% |
| 65 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 35469ms | 0 | 20 | 100% |
| 66 | 🍀┃天堂┃资源 440ms | `https://api.dyttcj.com/api.php/provide/vod` | 7686ms | 0 | 20 | 100% |
| 67 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 2750ms | 0 | 20 | 100% |
| 68 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 4858ms | 0 | 20 | 100% |
| 69 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 8640ms | 0 | 20 | 100% |
| 70 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 8202ms | 0 | 20 | 100% |
| 71 | 优质库1080zyk | `https://api.yyzy-tv.vip/inc/api_mac10.php` | 7061ms | 0 | 20 | 100% |
| 72 | · iQIYI｜采集 | `https://www.iqiyizyapi.com/api.php/provide/vod/` | 14406ms | 0 | 20 | 100% |
| 73 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 34766ms | 0 | 20 | 100% |
| 74 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 8297ms | 0 | 20 | 100% |
| 75 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 9234ms | 0 | 20 | 100% |
| 76 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 3905ms | 0 | 20 | 100% |
| 77 | ★360m3u8 | `https://360zy.com/api.php/provide/vod/from/360zy/ac/detail` | 6875ms | 0 | 20 | 100% |
| 78 | 🍀｜360｜采集 | `https://360zy.com/api.php/seaxml/vod/` | 8578ms | 0 | 20 | 100% |
| 79 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 6546ms | 0 | 20 | 100% |
| 80 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 4125ms | 0 | 20 | 100% |
| 81 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 4265ms | 0 | 20 | 100% |
| 82 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 10922ms | 0 | 20 | 100% |
| 83 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 8938ms | 0 | 20 | 100% |
| 84 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 36625ms | 0 | 20 | 100% |
| 85 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 4702ms | 0 | 20 | 100% |
| 86 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 4062ms | 0 | 20 | 100% |
| 87 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 8686ms | 0 | 20 | 100% |
| 88 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 5797ms | 0 | 20 | 100% |
| 89 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 12797ms | 0 | 20 | 100% |
| 90 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 7186ms | 0 | 20 | 100% |
| 91 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 2921ms | 0 | 20 | 100% |
| 92 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 7358ms | 0 | 20 | 100% |
| 93 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 37563ms | 0 | 20 | 100% |
| 94 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 6344ms | 0 | 20 | 100% |
| 95 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 7187ms | 0 | 20 | 100% |
| 96 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 5610ms | 0 | 20 | 100% |
| 97 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 4953ms | 0 | 20 | 100% |
| 98 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 6218ms | 0 | 20 | 100% |
| 99 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 6077ms | 0 | 20 | 100% |
| 100 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 9625ms | 0 | 20 | 100% |
| 101 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 5859ms | 0 | 20 | 100% |
| 102 | 🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 2562ms | 0 | 20 | 100% |
| 103 | ★爱奇艺www | `https://www.iqiyizyapi.com/api.php/provide/vod/ac/detail` | 9375ms | 0 | 20 | 100% |
| 104 | ★魔都m3u8 | `https://www.mdzyapi.com/api.php/provide/vod/from/modum3u8/ac/detail` | 2813ms | 0 | 20 | 100% |
| 105 | ★红牛m3u8 | `https://www.hongniuzy2.com/api.php/provide/vod/ac/detail` | 7702ms | 0 | 20 | 100% |
| 106 | ️✈️极速采集 | `https://jszyapi.com/api.php/provide/vod/at/json` | 5937ms | 0 | 20 | 100% |
| 107 | · 最大｜采集 | `https://zuida.xyz/api.php/provide/vod/` | 7500ms | 0 | 20 | 100% |
| 108 | · 丫丫｜采集 | `https://yayazy2.com/api.php/provide/vod/` | 6577ms | 0 | 20 | 100% |
| 109 | ★非凡www | `https://www.ffzy.tv/api.php/provide/vod/ac/detail` | 2391ms | 0 | 20 | 100% |
| 110 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 4155ms | 0 | 20 | 100% |
| 111 | ❤光速资源 | `https://api.guangsuapi.com/api.php/provide/vod/from/gsm3u8/` | 5062ms | 0 | 20 | 100% |
| 112 | ❤闪电资源 | `https://sdzyapi.com/api.php/provide/vod/?ac=list` | 5609ms | 0 | 20 | 100% |
| 113 | 360资源 | `https://360zy.com/api.php/provide/vod/?ac=list` | 9016ms | 0 | 20 | 100% |
| 114 | ★暴风资源 | `https://apibfzy.com/api.php/provide/vod/ac/detail` | 7577ms | 0 | 20 | 100% |
| 115 | ★电影天堂 | `https://api.dyttcj.com/api.php/provide/vod/at/json/ac/detail` | 5766ms | 0 | 20 | 100% |
| 116 | ★百度资源 | `https://api.apibdzy.com/api.php/provide/vod/ac/detail` | 23312ms | 0 | 20 | 100% |
| 117 | ★则奇资源 | `https://api.zeqaht.com/api.php/provide/vod/ac/detail` | 5890ms | 0 | 20 | 100% |
| 118 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 6608ms | 0 | 20 | 100% |
| 119 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3031ms | 0 | 20 | 100% |
| 120 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 5452ms | 0 | 20 | 100% |
| 121 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 4797ms | 0 | 20 | 100% |
| 122 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 4922ms | 0 | 20 | 100% |
| 123 | 采集影视 | `https://dy.7772888.xyz/api.php/tvbox` | 9188ms | 0 | 20 | 100% |
| 124 | 天涯资源 | `https://tyyszy.com/api.php/provide/vod/?ac=list` | 6655ms | 0 | 20 | 100% |
| 125 | 非凡影视 | `http://ffzy5.tv/api.php/provide/vod/?ac=list` | 3641ms | 0 | 20 | 100% |
| 126 | 茅台资源 | `https://caiji.maotaizy.cc/api.php/provide/vod/?ac=list` | 12406ms | 0 | 20 | 100% |
| 127 | 樱花资源 | `https://api.ukuapi88.com/api.php/provide/vod/?ac=list` | 37984ms | 0 | 20 | 100% |
| 128 | 虎牙资源 | `https://www.huyaapi.com/api.php/provide/vod/?ac=list` | 6109ms | 0 | 20 | 100% |
| 129 | 无尽资源 | `https://api.wujinapi.me/api.php/provide/vod/?ac=list` | 7171ms | 0 | 20 | 100% |
| 130 | 索尼资源 | `https://www.hongniuzy2.com/api.php/provide/vod/?ac=list` | 5875ms | 0 | 20 | 100% |
| 131 | 闪电资源 | `http://sdzyapi.com/api.php/provide/vod/?ac=list` | 5890ms | 0 | 20 | 100% |
| 132 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod/?ac=list` | 8421ms | 0 | 20 | 100% |
| 133 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 3047ms | 0 | 20 | 100% |
| 134 | 清水源 | `https://www.xrbsp.com/api/json.php` | 1625ms | 0 | 20 | 100% |
| 135 | 香系源 | `https://www.gdlsp.com/api/json.php` | 1421ms | 0 | 20 | 100% |
| 136 | 无尽 | `https://api.wujinapi.me/api.php/provide/vod` | 5953ms | 0 | 20 | 100% |
| 137 | 最大 | `http://zuidazy.me/api.php/provide/vod` | 6500ms | 0 | 20 | 100% |
| 138 | 红牛 | `http://hongniuzy2.com/api.php/provide/vod` | 8686ms | 0 | 20 | 100% |
| 139 | 牛牛 | `https://api.niuniuzy.me/api.php/provide/vod` | 6641ms | 0 | 20 | 100% |
| 140 | 虎牙 | `https://huyazy.net/api.php/provide/vod` | 4436ms | 0 | 20 | 100% |
| 141 | 豪华 | `https://haohuazy.com/api.php/provide/vod` | 5218ms | 0 | 20 | 100% |
| 142 | 非凡 | `https://ffzy5.tv/api.php/provide/vod` | 8952ms | 0 | 20 | 100% |
| 143 | 茅台 | `https://mtzy5.com/api.php/provide/vod` | 17437ms | 0 | 20 | 100% |
| 144 | 番茄 | `https://fqzy.me/api.php/provide/vod` | 9093ms | 0 | 20 | 100% |
| 145 | 金鹰 | `https://jyzyapi.com/provide/vod` | 3827ms | 0 | 20 | 100% |
| 146 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 5094ms | 0 | 10 | 87% |
| 147 | 老色逼 - NSFW | `https://apilsbzy1.com/api.php/provide/vod` | 38984ms | 0 | 10 | 100% |
| 148 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 29672ms | 0 | 10 | 100% |
| 149 | 🔞玉兔 | `https://apiyutu.com/api.php/provide/vod/?ac=list` | 6094ms | 0 | 10 | 100% |
| 150 | 🎬黄果短剧 | `https://huangguo-cms.jiahua151526.workers.dev` | 5452ms | 3 | 0 | 70% |
| 151 | · ⚽┃酷克┃体育 | `http://jiduo.3116598.xyz/PHP/pkty.php` | 2233ms | 4 | 0 | 100% |
| 152 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 2344ms | 27 | 0 | 100% |

### 空库源（3）：能连上但无内容，壳里会显示「暂无数据」

- 🎬黄果短剧 `https://huangguo-cms.jiahua151526.workers.dev`
- · ⚽┃酷克┃体育 `http://jiduo.3116598.xyz/PHP/pkty.php`
- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`

## 4K 内容（0 个源有 4K 分类，其中 0 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

- 无：所有有 4K 分类的源目前都是空壳，或没有源提供 4K 分类。

## 兜底保留（34）：本轮失败但上轮可用，暂留在验活版

| 名称 | API | 本轮结果 | 连续失败 |
|---|---|---|---|
| 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | CONN_REFUSED | 4 |
| 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | TIMEOUT | 4 |
| 快车 (caiji.kuaichezy.org 2) | `https://caiji.kuaichezy.org/api.php/provide/vod` | TIMEOUT | 13 |
| 闪电 (xsd.sdzyapi.com 2) | `https://xsd.sdzyapi.com/api.php/provide/vod` | TLS_RESET | 13 |
| api.1080zyku.com┃采集 | `http://api.1080zyku.com/inc/api.php/provide/vod/` | CONN_REFUSED | 13 |
| cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | TLS_RESET | 13 |
| iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | TLS_RESET | 13 |
| 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | TIMEOUT | 13 |
| 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | TLS_RESET | 13 |
| 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | TLS_RESET | 13 |
| 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | TLS_RESET | 6 |
| U酷资源┃采集 | `https://api.ukuapi.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | TIMEOUT | 13 |
| 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | TIMEOUT | 13 |
| 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | TIMEOUT | 13 |
| 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | TIMEOUT | 13 |
| 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | TLS_RESET | 13 |
| 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | TLS_RESET | 13 |
| ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | TLS_RESET | 13 |
| 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | TIMEOUT | 13 |
| 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | TIMEOUT | 13 |
| ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | TIMEOUT | 13 |
| ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | TLS_RESET | 13 |
| 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | TLS_RESET | 13 |
| 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | TLS_RESET | 13 |
| 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | TIMEOUT | 13 |
| IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | TLS_RESET | 13 |
| · *辣椒资源 | `https://apilj.com/api.php/provide/vod/at/json/` | TIMEOUT | 5 |
| · *麻豆视频2 | `https://madouse.la/api.php/provide/vod/` | TIMEOUT | 4 |

## 建议剔除（50）：连续失败 ≥3 次且历史可用率 <30%

- **caiji.dbzy5.com┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://fqzy4.me/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://to.to-long.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 61 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 61 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 61 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://zy.sh0o.cn/api.php/provide/vod/`
- **七七影视┃采集**（连续失败 61 次，历史可用率 0%，TLS_RESET） `https://www.qiqidys.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 61 次，历史可用率 0%，TIMEOUT） `https://huawei8.live/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **四九资源┃采集**（连续失败 61 次，历史可用率 0%，CONN_REFUSED） `https://49zyw.com/api.php/provide/vod/`
- **奇虎资源┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://caiji.qhzyapi.com/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://zy.xmm.hk/api.php/provide/vod/`
- **快云资源┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://www.kuaiyunzy.com/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://gayapi.com/api.php/provide/vod/`
- **快车资源┃采集**（连续失败 61 次，历史可用率 0%，TLS_CERT） `https://caiji.kczyapi.com/api.php/provide/vod/`
- **旺旺短剧┃采集**（连续失败 61 次，历史可用率 0%，TIMEOUT） `https://wwzy.tv/api.php/provide/vod/`
- **旺旺资源┃采集**（连续失败 61 次，历史可用率 0%，TIMEOUT） `https://api.wwzy.tv/api.php/provide/vod/`
- **松视3 | 采集**（连续失败 61 次，历史可用率 0%，CONN_REFUSED） `https://api.sexnguon.com/api.php/provide/vod/`
- **每天资源┃采集**（连续失败 61 次，历史可用率 0%，HTTP_404） `http://47.113.126.237:1234/api.php/provide/vod/`
- **海外看┃采集**（连续失败 61 次，历史可用率 0%，TLS_RESET） `https://haiwaikan.com/api.php/provide/vod/`
- **熊掌资源┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://xzcjz.com/api.php/provide/vod/`
- **蜂巢片库┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://api.fczy888.me/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 61 次，历史可用率 0%，DNS_ERROR） `https://dbzy.tv/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 61 次，历史可用率 0%，TLS_ERROR） `https://api.jmzy.com/api.php/provide/vod/`
- **飘花影院┃采集**（连续失败 61 次，历史可用率 0%，HTTP_404） `http://www.ahjiuman.com/api.php/provide/vod/`
- **飘零资源┃采集**（连续失败 61 次，历史可用率 0%，UNKNOWN） `https://p2100.net/api.php/provide/vod/`
- **飞速资源┃采集**（连续失败 61 次，历史可用率 0%，TLS_RESET） `https://www.feisuzyapi.com/api.php/provide/vod/`
- ***抖阴 | 采集**（连续失败 52 次，历史可用率 0%，TIMEOUT） `https://www.888dav.com/api.php/provide/vod/`
- **523 | 采集**（连续失败 52 次，历史可用率 0%，CONN_REFUSED） `https://523zyw.me/inc/apijson_vod.php`
- **⛱┃可可┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://kekezy1.com/api.php/provide/vod/?ac=list`
- **四圈 | 采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://pg.fenwe078.cf/api.php/provide/vod/`
- **成人23**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://kkzy.me/api.php/provide/vod/`
- **成人27**（连续失败 52 次，历史可用率 0%，TLS_CERT） `https://api.apilyzy.com/api.php/provide/vod/`
- **易看 | 采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://api.yikanapi.com/api.php/provide/vod/`
- **芒果 | 采集**（连续失败 52 次，历史可用率 0%，TLS_ERROR） `https://mgzyz1.com/api.php/provide/vod/`
- **茅台 | 采集**（连续失败 52 次，历史可用率 0%，TLS_ERROR） `https://mtzy.me/api.php/provide/vod/`
- **🎶明星┃MV**（连续失败 52 次，历史可用率 0%，HTTP_401） `https://mv.wogg.link/mv/vod`
- **👒┃小胡┃资源┃**（连续失败 52 次，历史可用率 0%，CONNECTION_ERROR） `http://c.小胡.icu/api.php/provide/vod/`
- **🔥┃小胡┃4K**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `http://xh1.xn--yetu07f.icu/api.php/provide/vod/`
- **🛰️飞速┃采集**（连续失败 52 次，历史可用率 0%，TLS_RESET） `https://www.feisuzyapi.com/api.php/provide/vod/?ac=list`
- **🦁┃四九┃资源**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://49zy1.com/api.php/provide/vod/?ac=list`
- **🧡┃初恋┃官源**（连续失败 52 次，历史可用率 0%，TLS_CERT） `https://video.adminqt.cn/api.php/provide/vod/`
- **旺旺短剧**（连续失败 33 次，历史可用率 0%，TIMEOUT） `https://wwzy.tv/api.php/provide/vod/?ac=list`
- **示例源A（替换为你的自有源后再启用）**（连续失败 33 次，历史可用率 0%，DNS_ERROR） `https://api-a.example.com/api.php/provide/vod/`
- **示例源B（替换为你的自有源后再启用）**（连续失败 33 次，历史可用率 0%，DNS_ERROR） `https://api-b.example.com/api.php/provide/vod/`
- **豆瓣资源**（连续失败 33 次，历史可用率 0%，DNS_ERROR） `https://dbzy.tv/api.php/provide/vod/?ac=list`

## 本轮未通过验活（53）

| 源 | 结果 | 层级 | 原因 |
|---|---|---|---|
| 松视3 \| 采集 | CONN_REFUSED | TCP | 沿用上轮结论（轮换跳过） |
| · 91md | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 成人23 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 成人27 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| zy.jinchancaiji.com┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| caiji.dbzy5.com┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| vs.okcdn100.top┃采集 | HTTP_404 | HTTP | 沿用上轮结论（轮换跳过） |
| www.yyzywcj.com┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 示例源A（替换为你的自有源后再启用） | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 示例源B（替换为你的自有源后再启用） | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| to.to-long.com┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| www.fantuan.tv┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| www.heimuer.tv┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 卧龙资源·collect┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 豆瓣资源·caiji┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| zy.sh0o.cn┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 豆瓣资源·dbzy┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| fqzy4.me┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 快播资源网站┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 华为吧资源┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 小猫咪资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 金马资源网┃采集 | TLS_ERROR | TLS | 沿用上轮结论（轮换跳过） |
| 👒┃小胡┃资源┃ | CONNECTION_ERROR | NET | 沿用上轮结论（轮换跳过） |
| *抖阴 \| 采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 523 \| 采集 | CONN_REFUSED | TCP | 沿用上轮结论（轮换跳过） |
| 飘零资源┃采集 | UNKNOWN | CONTENT | 沿用上轮结论（轮换跳过） |
| 旺旺短剧┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 旺旺资源┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 七七影视┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 蜂巢片库┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 四九资源┃采集 | CONN_REFUSED | TCP | 沿用上轮结论（轮换跳过） |
| 奇虎资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 快云资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 快车资源┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 每天资源┃采集 | HTTP_404 | HTTP | 沿用上轮结论（轮换跳过） |
| 熊掌资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 飘花影院┃采集 | HTTP_404 | HTTP | 沿用上轮结论（轮换跳过） |
| 飞速资源┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 🦁┃四九┃资源 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 🛰️飞速┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| ⛱┃可可┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 🔥┃小胡┃4K | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 🧡┃初恋┃官源 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 四圈 \| 采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 茅台 \| 采集 | TLS_ERROR | TLS | 沿用上轮结论（轮换跳过） |
| 易看 \| 采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 芒果 \| 采集 | TLS_ERROR | TLS | 沿用上轮结论（轮换跳过） |
| · 如意｜采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 海外看┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 🎶明星┃MV | HTTP_401 | HTTP | 沿用上轮结论（轮换跳过） |
| · 玉兔资源 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 旺旺短剧 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 豆瓣资源 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |

## 与上一轮相比

新增可用 **7** 个；本轮失效 **0** 个（相对上轮验活版）。

### 新增可用

- 非凡┃影视  http://cj.ffzyapi.com/api.php/provide/vod
- 精品 | 采集  https://www.jingpinx.com/api.php/provide/vod/
- 非凡资源·cj┃采集  https://cj.ffzyapi.com/api.php/provide/vod/
- 乐播 | 采集  https://lbapi9.com/api.php/provide/vod/
- 影视 • 尤酷[直连]  https://api.ukuapi.com/api.php/provide/vod/?ac=list
- 麻豆 | 采集  https://91md.me/api.php/provide/vod/
- 91麻豆  http://91md.me/api.php/provide/vod/

### 本轮失效

- 无
