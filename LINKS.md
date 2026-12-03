# TVBox 配置地址（自动生成）

生成时间：2026-12-04 01:51 (UTC+8)　上游数据更新：2026-12-04 00:01 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **252** 个，本轮实测通过 **183** 个，兜底保留 **2** 个，不可用 **44** 个。验活版合计 **185** 个（**73.4%**）。

失败分层：`TLS` 36　`CONTENT` 23　`HTTP` 3　`TCP` 3　`FORBIDDEN` 3　`NET` 1

失败归类：net_blocked 37　other 32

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

## 本轮实测可用源（183）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奶香 \| 采集 | `https://naixxzy.com/api.php/provide/vod/` | 11265ms | 0 | 50 | 77% |
| 2 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 10343ms | 0 | 50 | 95% |
| 3 | [93ms\|apple] 黑料 「tvyuan」 [1.6s] | `https://www.heiliaozyapi.com/api.php/provide/vod/` | 8358ms | 0 | 50 | 100% |
| 4 | 🔞奥斯卡 | `https://aosikazy.com/api.php/provide/vod/?ac=list` | 7202ms | 0 | 50 | 100% |
| 5 | · 91md | `https://91md.me/api.php/provide/vod/from/mdm3u8/` | 10562ms | 0 | 30 | 35% |
| 6 | · *麻豆视频2 | `https://madouse.la/api.php/provide/vod/` | 10187ms | 0 | 30 | 60% |
| 7 | 麻豆 \| 采集 | `https://91md.me/api.php/provide/vod/` | 5922ms | 0 | 30 | 76% |
| 8 | 91麻豆 | `http://91md.me/api.php/provide/vod/` | 7234ms | 0 | 30 | 77% |
| 9 | ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | 4781ms | 0 | 30 | 94% |
| 10 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 10281ms | 30 | 30 | 100% |
| 11 | · 如意｜采集 | `https://cj.rycjapi.com/api.php/provide/vod/at/json/` | 14625ms | 0 | 20 | 35% |
| 12 | [476ms\|直播] 🐝非凡资源 「tvyuan」 [1.2s] | `http://cj.ffzyapi.com/api.php/provide/vod/?ac=list` | 5593ms | 0 | 20 | 59% |
| 13 | 1080资源 | `https://api.1080zyku.com/inc/api_mac10.php` | 6390ms | 0 | 20 | 68% |
| 14 | 量子资源 | `https://cj.lziapi.com/api.php/provide/vod/?ac=list` | 29734ms | 0 | 20 | 68% |
| 15 | 神马云 | `https://api.1080zyku.com/inc/apijson.php/` | 10969ms | 0 | 20 | 68% |
| 16 | 索尼 | `https://suonizy.net/api.php/provide/vod` | 10390ms | 0 | 20 | 68% |
| 17 | ❤优质资源 | `https://api.1080zyku.com/inc/api_mac10.php?ac=list` | 10203ms | 0 | 20 | 68% |
| 18 | 非凡┃影视 | `http://cj.ffzyapi.com/api.php/provide/vod` | 6078ms | 0 | 20 | 70% |
| 19 | [476ms\|直播] 🐝量子资源 「tvyuan」 [0.2s] | `http://cj.lziapi.com/api.php/provide/vod/?ac=list` | 18063ms | 0 | 20 | 71% |
| 20 | [498ms\|123] 电影天堂 「tvyuan」 [0.0s] | `http://caiji.dyttzyapi.com/api.php/provide/vod/?ac=list` | 7202ms | 0 | 20 | 71% |
| 21 | 精品 \| 采集 | `https://www.jingpinx.com/api.php/provide/vod/` | 9438ms | 0 | 20 | 71% |
| 22 | 非凡资源·cj┃采集 | `https://cj.ffzyapi.com/api.php/provide/vod/` | 6531ms | 0 | 20 | 73% |
| 23 | 乐播 \| 采集 | `https://lbapi9.com/api.php/provide/vod/` | 8875ms | 0 | 20 | 73% |
| 24 | · *辣椒资源 | `https://apilj.com/api.php/provide/vod/at/json/` | 7812ms | 0 | 20 | 75% |
| 25 | 影视 \| 暴風[直连] | `https://bfzyapi.com/api.php/provide/vod/?ac=list` | 5297ms | 0 | 20 | 76% |
| 26 | 影视 • 尤酷[直连] | `https://api.ukuapi.com/api.php/provide/vod/?ac=list` | 11844ms | 0 | 20 | 76% |
| 27 | 🐉┃索尼┃高清 | `https://suoniapi.com/api.php/provide/vod/?ac=list` | 5984ms | 0 | 20 | 76% |
| 28 | 🥗┃非凡┃资源 | `http://ffzy1.tv/api.php/provide/vod/` | 6108ms | 0 | 20 | 76% |
| 29 | 量子资源(切) | `http://cj.lziapi.com/api.php/provide/vod/` | 11719ms | 0 | 20 | 76% |
| 30 | 新浪资源(切) | `http://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 4952ms | 0 | 20 | 76% |
| 31 | 新浪 \| 采集 | `https://api.xinlangapi.com/xinlangapi.php/provide/vod/` | 9094ms | 0 | 20 | 76% |
| 32 | ❤ikun资源 | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/at/json` | 8952ms | 0 | 20 | 76% |
| 33 | 💕乐播(直连) | `https://lbapi9.com/api.php/provide/vod/?ac=list` | 5202ms | 0 | 20 | 76% |
| 34 | 🌪️暴风影音 | `https://app.bfzyapi.com/api.php/provide/vod/` | 8859ms | 0 | 20 | 76% |
| 35 | ️天堂┃采集 | `http://caiji.dyttzyapi.com/api.php/provide/vod/from/dyttm3u8/at/m3u8/` | 5984ms | 0 | 20 | 76% |
| 36 | ❤新浪资源 | `https://api.xinlangapi.com/xinlangapi.php/provide//vod/` | 7827ms | 0 | 20 | 76% |
| 37 | 索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/from/snm3u8/` | 11608ms | 0 | 20 | 76% |
| 38 | 如意资源 | `https://cj.rycjapi.com/api.php/provide/vod/?ac=list` | 14859ms | 0 | 20 | 76% |
| 39 | 速博资源 | `https://subocaiji.com/api.php/provide/vod/?ac=list` | 5938ms | 0 | 20 | 76% |
| 40 | IK | `https://ikunzyapi.com/api.php/provide/vod/from/ikm3u8/` | 8094ms | 0 | 20 | 76% |
| 41 | U酷资源┃采集 | `https://api.ukuapi.com/api.php/provide/vod/` | 11969ms | 0 | 20 | 76% |
| 42 | 沙鱼 \| 采集 | `https://shayuapi.com/api.php/provide/vod/` | 11797ms | 0 | 20 | 77% |
| 43 | 快车 (caiji.kuaichezy.org 2) | `https://caiji.kuaichezy.org/api.php/provide/vod` | 8422ms | 0 | 20 | 79% |
| 44 | 闪电 (xsd.sdzyapi.com 2) | `https://xsd.sdzyapi.com/api.php/provide/vod` | 21813ms | 0 | 20 | 79% |
| 45 | cj.lzcaiji.com┃采集 | `https://cj.lzcaiji.com/api.php/provide/vod/` | 15561ms | 0 | 20 | 79% |
| 46 | iKun资源┃采集 | `https://ikunzyapi.com/api.php/provide/vod/` | 6437ms | 0 | 20 | 79% |
| 47 | 影视 \| 电影天堂 | `http://caiji.dyttzyapi.com/api.php/provide/vod` | 10577ms | 0 | 20 | 79% |
| 48 | 暴风资源┃采集 | `https://bfzyapi.com/api.php/provide/vod/` | 9483ms | 0 | 20 | 79% |
| 49 | 量子资源┃采集 | `https://cj.lziapi.com/api.php/provide/vod/` | 15155ms | 0 | 20 | 79% |
| 50 | 樱花资源┃采集 | `https://m3u8.apiyhzy.com/api.php/provide/vod/` | 6468ms | 0 | 20 | 79% |
| 51 | 速博资源┃采集 | `https://subocaiji.com/api.php/provide/vod/` | 6547ms | 0 | 20 | 79% |
| 52 | 如意资源┃采集 | `https://cj.rycjapi.com/api.php/provide/vod/` | 13172ms | 0 | 20 | 79% |
| 53 | 🎥┃索尼┃资源 | `https://suoniapi.com/api.php/provide/vod/` | 4952ms | 0 | 20 | 79% |
| 54 | 辣椒(FQ) | `https://apilj.com/api.php/provide/vod/at/json/?ac=list` | 9922ms | 0 | 20 | 89% |
| 55 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 10610ms | 0 | 20 | 89% |
| 56 | 杏吧 - NSFW | `https://xingba222.com/api.php/provide/vod` | 7984ms | 0 | 20 | 90% |
| 57 | 桃花 - NSFW | `https://thzy1.me/api.php/provide/vod` | 11421ms | 0 | 20 | 90% |
| 58 | 百度云 | `https://api.apibdzy.com/api.php/provide/vod` | 10921ms | 0 | 20 | 90% |
| 59 | 百花 | `https://bhziyuan.com/api.php/provide/vod` | 7452ms | 0 | 20 | 90% |
| 60 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 4359ms | 0 | 20 | 92% |
| 61 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 7968ms | 0 | 20 | 92% |
| 62 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 5125ms | 0 | 20 | 92% |
| 63 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 6500ms | 0 | 20 | 92% |
| 64 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 6734ms | 0 | 20 | 94% |
| 65 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 5046ms | 0 | 20 | 94% |
| 66 | 新极品 | `https://jipinvip1.com/api.php/provide/vod` | 5625ms | 0 | 20 | 94% |
| 67 | 森林 - NSFW | `https://beiyong.slapibf.com/api.php/provide/vod` | 13328ms | 0 | 20 | 95% |
| 68 | X色仓库 | `https://hsckzy888.com/api.php/provide/vod` | 5094ms | 0 | 20 | 95% |
| 69 | 鸭鸭 | `https://cj.yayazy.net/api.php/provide/vod` | 8280ms | 0 | 20 | 95% |
| 70 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 7000ms | 0 | 20 | 97% |
| 71 | 黄色仓库 | `https://hsckzy.xyz/api.php/provide/vod` | 6233ms | 0 | 20 | 97% |
| 72 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 10608ms | 0 | 20 | 98% |
| 73 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 4952ms | 0 | 20 | 98% |
| 74 | 黄AVZY - NSFW | `https://www.pgxdy.com/api/json.php` | 4765ms | 0 | 20 | 100% |
| 75 | 美少女 - NSFW | `https://www.msnii.com/api/json.php` | 4608ms | 0 | 20 | 100% |
| 76 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 6594ms | 0 | 20 | 100% |
| 77 | 白嫖 - NSFW | `https://www.kxgav.com/api/json.php` | 8234ms | 0 | 20 | 100% |
| 78 | 豆豆 - NSFW | `https://api.douapi.cc/api.php/provide/vod` | 11438ms | 0 | 20 | 100% |
| 79 | 小鸡 - NSFW | `https://api.xiaojizy.live/provide/vod` | 5968ms | 0 | 20 | 100% |
| 80 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 6688ms | 0 | 20 | 100% |
| 81 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 6890ms | 0 | 20 | 100% |
| 82 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 12875ms | 0 | 20 | 100% |
| 83 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 5187ms | 0 | 20 | 100% |
| 84 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 9609ms | 0 | 20 | 100% |
| 85 | ❤ckzy | `https://ckzy.me/api.php/provide/vod/?ac=list` | 6453ms | 0 | 20 | 100% |
| 86 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 5311ms | 0 | 20 | 100% |
| 87 | 越南 | `https://api.vnzyz.com/api.php/provide/vod` | 4952ms | 0 | 20 | 100% |
| 88 | 艾旦 | `https://lovedan.net/api.php/provide/vod` | 10014ms | 0 | 20 | 100% |
| 89 | [476ms\|直播] 👖裤佬丨采集 「tvyuan」 [0.8s] | `https://api.wsyzy.net/api.php/provide/vod` | 8813ms | 0 | 20 | 100% |
| 90 | [335ms\|我的] 闪电API 「tvyuan」 [1.3s] | `https://sdzyapi.com/api.php/provide/vod` | 8031ms | 0 | 20 | 100% |
| 91 | 最大 (api.zuidapi.com 2) | `https://api.zuidapi.com/api.php/provide/vod` | 5139ms | 0 | 20 | 100% |
| 92 | 速播 (suboziyuan.net 2) | `https://www.suboziyuan.net/api.php/provide/vod` | 6172ms | 0 | 20 | 100% |
| 93 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 7796ms | 0 | 20 | 100% |
| 94 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 9218ms | 0 | 20 | 100% |
| 95 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 16796ms | 0 | 20 | 100% |
| 96 | 🍀┃巨量┃资源 1054ms | `https://api.juliang.live/api/provide/vod` | 15280ms | 0 | 20 | 100% |
| 97 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 10452ms | 0 | 20 | 100% |
| 98 | 🍀┃天堂┃资源 410ms | `https://api.dyttcj.com/api.php/provide/vod` | 12014ms | 0 | 20 | 100% |
| 99 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 8703ms | 0 | 20 | 100% |
| 100 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 9577ms | 0 | 20 | 100% |
| 101 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 9640ms | 0 | 20 | 100% |
| 102 | 优质库1080zyk | `https://api.yyzy-tv.vip/inc/api_mac10.php` | 7061ms | 0 | 20 | 100% |
| 103 | · iQIYI｜采集 | `https://www.iqiyizyapi.com/api.php/provide/vod/` | 13577ms | 0 | 20 | 100% |
| 104 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 6233ms | 0 | 20 | 100% |
| 105 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 6578ms | 0 | 20 | 100% |
| 106 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 8280ms | 0 | 20 | 100% |
| 107 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 5969ms | 0 | 20 | 100% |
| 108 | ★360m3u8 | `https://360zy.com/api.php/provide/vod/from/360zy/ac/detail` | 9156ms | 0 | 20 | 100% |
| 109 | 🍀｜360｜采集 | `https://360zy.com/api.php/seaxml/vod/` | 10641ms | 0 | 20 | 100% |
| 110 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 5468ms | 0 | 20 | 100% |
| 111 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 4452ms | 0 | 20 | 100% |
| 112 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 4969ms | 0 | 20 | 100% |
| 113 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 15093ms | 0 | 20 | 100% |
| 114 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 6672ms | 0 | 20 | 100% |
| 115 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 6047ms | 0 | 20 | 100% |
| 116 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 6187ms | 0 | 20 | 100% |
| 117 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 10436ms | 0 | 20 | 100% |
| 118 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 6515ms | 0 | 20 | 100% |
| 119 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 8327ms | 0 | 20 | 100% |
| 120 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 14672ms | 0 | 20 | 100% |
| 121 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 4766ms | 0 | 20 | 100% |
| 122 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 18562ms | 0 | 20 | 100% |
| 123 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 8812ms | 0 | 20 | 100% |
| 124 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 6718ms | 0 | 20 | 100% |
| 125 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 12734ms | 0 | 20 | 100% |
| 126 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 12281ms | 0 | 20 | 100% |
| 127 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 6125ms | 0 | 20 | 100% |
| 128 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 7938ms | 0 | 20 | 100% |
| 129 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 6953ms | 0 | 20 | 100% |
| 130 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 14266ms | 0 | 20 | 100% |
| 131 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 5139ms | 0 | 20 | 100% |
| 132 | 🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 6937ms | 0 | 20 | 100% |
| 133 | ★爱奇艺www | `https://www.iqiyizyapi.com/api.php/provide/vod/ac/detail` | 8390ms | 0 | 20 | 100% |
| 134 | ★魔都m3u8 | `https://www.mdzyapi.com/api.php/provide/vod/from/modum3u8/ac/detail` | 8500ms | 0 | 20 | 100% |
| 135 | ★红牛m3u8 | `https://www.hongniuzy2.com/api.php/provide/vod/ac/detail` | 13125ms | 0 | 20 | 100% |
| 136 | ️✈️极速采集 | `https://jszyapi.com/api.php/provide/vod/at/json` | 9375ms | 0 | 20 | 100% |
| 137 | · 最大｜采集 | `https://zuida.xyz/api.php/provide/vod/` | 11453ms | 0 | 20 | 100% |
| 138 | · 丫丫｜采集 | `https://yayazy2.com/api.php/provide/vod/` | 6827ms | 0 | 20 | 100% |
| 139 | ★非凡www | `https://www.ffzy.tv/api.php/provide/vod/ac/detail` | 8655ms | 0 | 20 | 100% |
| 140 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 6875ms | 0 | 20 | 100% |
| 141 | ❤闪电资源 | `https://sdzyapi.com/api.php/provide/vod/?ac=list` | 6983ms | 0 | 20 | 100% |
| 142 | ❤光速资源 | `https://api.guangsuapi.com/api.php/provide/vod/from/gsm3u8/` | 8531ms | 0 | 20 | 100% |
| 143 | 360资源 | `https://360zy.com/api.php/provide/vod/?ac=list` | 9030ms | 0 | 20 | 100% |
| 144 | ★暴风资源 | `https://apibfzy.com/api.php/provide/vod/ac/detail` | 26875ms | 0 | 20 | 100% |
| 145 | ★电影天堂 | `https://api.dyttcj.com/api.php/provide/vod/at/json/ac/detail` | 6875ms | 0 | 20 | 100% |
| 146 | ★百度资源 | `https://api.apibdzy.com/api.php/provide/vod/ac/detail` | 3625ms | 0 | 20 | 100% |
| 147 | ★则奇资源 | `https://api.zeqaht.com/api.php/provide/vod/ac/detail` | 5577ms | 0 | 20 | 100% |
| 148 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 11281ms | 0 | 20 | 100% |
| 149 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 8952ms | 0 | 20 | 100% |
| 150 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 12172ms | 0 | 20 | 100% |
| 151 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 7438ms | 0 | 20 | 100% |
| 152 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 6594ms | 0 | 20 | 100% |
| 153 | 采集影视 | `https://dy.7772888.xyz/api.php/tvbox` | 26702ms | 0 | 20 | 100% |
| 154 | 天涯资源 | `https://tyyszy.com/api.php/provide/vod/?ac=list` | 5937ms | 0 | 20 | 100% |
| 155 | 非凡影视 | `http://ffzy5.tv/api.php/provide/vod/?ac=list` | 7328ms | 0 | 20 | 100% |
| 156 | 茅台资源 | `https://caiji.maotaizy.cc/api.php/provide/vod/?ac=list` | 12390ms | 0 | 20 | 100% |
| 157 | 樱花资源 | `https://api.ukuapi88.com/api.php/provide/vod/?ac=list` | 6952ms | 0 | 20 | 100% |
| 158 | 虎牙资源 | `https://www.huyaapi.com/api.php/provide/vod/?ac=list` | 5655ms | 0 | 20 | 100% |
| 159 | 无尽资源 | `https://api.wujinapi.me/api.php/provide/vod/?ac=list` | 20906ms | 0 | 20 | 100% |
| 160 | 索尼资源 | `https://www.hongniuzy2.com/api.php/provide/vod/?ac=list` | 4577ms | 0 | 20 | 100% |
| 161 | 闪电资源 | `http://sdzyapi.com/api.php/provide/vod/?ac=list` | 8672ms | 0 | 20 | 100% |
| 162 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod/?ac=list` | 12155ms | 0 | 20 | 100% |
| 163 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 10062ms | 0 | 20 | 100% |
| 164 | 清水源 | `https://www.xrbsp.com/api/json.php` | 5875ms | 0 | 20 | 100% |
| 165 | 香系源 | `https://www.gdlsp.com/api/json.php` | 14313ms | 0 | 20 | 100% |
| 166 | 无尽 | `https://api.wujinapi.me/api.php/provide/vod` | 10358ms | 0 | 20 | 100% |
| 167 | 红牛 | `http://hongniuzy2.com/api.php/provide/vod` | 5718ms | 0 | 20 | 100% |
| 168 | 最大 | `http://zuidazy.me/api.php/provide/vod` | 6061ms | 0 | 20 | 100% |
| 169 | 牛牛 | `https://api.niuniuzy.me/api.php/provide/vod` | 8468ms | 0 | 20 | 100% |
| 170 | 虎牙 | `https://huyazy.net/api.php/provide/vod` | 5327ms | 0 | 20 | 100% |
| 171 | 非凡 | `https://ffzy5.tv/api.php/provide/vod` | 7625ms | 0 | 20 | 100% |
| 172 | 豪华 | `https://haohuazy.com/api.php/provide/vod` | 5563ms | 0 | 20 | 100% |
| 173 | 茅台 | `https://mtzy5.com/api.php/provide/vod` | 11014ms | 0 | 20 | 100% |
| 174 | 番茄 | `https://fqzy.me/api.php/provide/vod` | 11141ms | 0 | 20 | 100% |
| 175 | 金鹰 | `https://jyzyapi.com/provide/vod` | 5250ms | 0 | 20 | 100% |
| 176 | · 玉兔资源 | `https://yutuzy3.com/api.php/provide/vod/` | 7484ms | 0 | 10 | 35% |
| 177 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 6063ms | 0 | 10 | 87% |
| 178 | 老色逼 - NSFW | `https://apilsbzy1.com/api.php/provide/vod` | 13327ms | 0 | 10 | 100% |
| 179 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 6890ms | 0 | 10 | 100% |
| 180 | 🔞玉兔 | `https://apiyutu.com/api.php/provide/vod/?ac=list` | 6000ms | 0 | 10 | 100% |
| 181 | 🎬黄果短剧 | `https://huangguo-cms.jiahua151526.workers.dev` | 6500ms | 3 | 0 | 71% |
| 182 | · ⚽┃酷克┃体育 | `http://jiduo.3116598.xyz/PHP/pkty.php` | 3186ms | 4 | 0 | 100% |
| 183 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 2719ms | 27 | 0 | 100% |

### 空库源（3）：能连上但无内容，壳里会显示「暂无数据」

- · ⚽┃酷克┃体育 `http://jiduo.3116598.xyz/PHP/pkty.php`
- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`
- 🎬黄果短剧 `https://huangguo-cms.jiahua151526.workers.dev`

## 4K 内容（0 个源有 4K 分类，其中 0 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

- 无：所有有 4K 分类的源目前都是空壳，或没有源提供 4K 分类。

## 兜底保留（2）：本轮失败但上轮可用，暂留在验活版

| 名称 | API | 本轮结果 | 连续失败 |
|---|---|---|---|
| souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | TIMEOUT | 1 |
| AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | TIMEOUT | 1 |

## 建议剔除（44）：连续失败 ≥3 次且历史可用率 <30%

- **a.uezy.pw┃采集**（连续失败 62 次，历史可用率 0%，HTTP_403） `https://a.uezy.pw/api.php/provide/vod/`
- **caiji.dbzy5.com┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://fqzy4.me/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://to.to-long.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 62 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 62 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 62 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 62 次，历史可用率 0%，CONN_ABORTED） `https://zy.sh0o.cn/api.php/provide/vod/`
- **七七影视┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://www.qiqidys.com/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **四九资源┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://49zyw.com/api.php/provide/vod/`
- **奇虎资源┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.qhzyapi.com/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://zy.xmm.hk/api.php/provide/vod/`
- **快云资源┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://www.kuaiyunzy.com/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://gayapi.com/api.php/provide/vod/`
- **快车资源┃采集**（连续失败 62 次，历史可用率 0%，TLS_CERT） `https://caiji.kczyapi.com/api.php/provide/vod/`
- **松视3 | 采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://api.sexnguon.com/api.php/provide/vod/`
- **每天资源┃采集**（连续失败 62 次，历史可用率 0%，HTTP_404） `http://47.113.126.237:1234/api.php/provide/vod/`
- **海外看┃采集**（连续失败 62 次，历史可用率 0%，TLS_CERT） `https://haiwaikan.com/api.php/provide/vod/`
- **熊掌资源┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://xzcjz.com/api.php/provide/vod/`
- **种子短剧┃采集**（连续失败 62 次，历史可用率 0%，HTTP_403） `https://zzdj.cc/api.php/provide/vod/`
- **蜂巢片库┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://api.fczy888.me/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 62 次，历史可用率 0%，DEAD_DOMAIN） `https://dbzy.tv/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 62 次，历史可用率 0%，TLS_ERROR） `https://api.jmzy.com/api.php/provide/vod/`
- **飘花影院┃采集**（连续失败 62 次，历史可用率 0%，HTTP_404） `http://www.ahjiuman.com/api.php/provide/vod/`
- **飘零资源┃采集**（连续失败 62 次，历史可用率 0%，HTTP_403） `https://p2100.net/api.php/provide/vod/`
- ***抖阴 | 采集**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://www.888dav.com/api.php/provide/vod/`
- **523 | 采集**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://523zyw.me/inc/apijson_vod.php`
- **⛱┃可可┃采集**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://kekezy1.com/api.php/provide/vod/?ac=list`
- **四圈 | 采集**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://pg.fenwe078.cf/api.php/provide/vod/`
- **成人23**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://kkzy.me/api.php/provide/vod/`
- **成人27**（连续失败 53 次，历史可用率 0%，TLS_CERT） `https://api.apilyzy.com/api.php/provide/vod/`
- **易看 | 采集**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://api.yikanapi.com/api.php/provide/vod/`
- **芒果 | 采集**（连续失败 53 次，历史可用率 0%，TLS_ERROR） `https://mgzyz1.com/api.php/provide/vod/`
- **茅台 | 采集**（连续失败 53 次，历史可用率 0%，TLS_ERROR） `https://mtzy.me/api.php/provide/vod/`
- **👒┃小胡┃资源┃**（连续失败 53 次，历史可用率 0%，CONNECTION_ERROR） `http://c.小胡.icu/api.php/provide/vod/`
- **🦁┃四九┃资源**（连续失败 53 次，历史可用率 0%，DEAD_DOMAIN） `https://49zy1.com/api.php/provide/vod/?ac=list`
- **🧡┃初恋┃官源**（连续失败 53 次，历史可用率 0%，TLS_CERT） `https://video.adminqt.cn/api.php/provide/vod/`
- **示例源A（替换为你的自有源后再启用）**（连续失败 34 次，历史可用率 0%，DEAD_DOMAIN） `https://api-a.example.com/api.php/provide/vod/`
- **示例源B（替换为你的自有源后再启用）**（连续失败 34 次，历史可用率 0%，DEAD_DOMAIN） `https://api-b.example.com/api.php/provide/vod/`
- **豆瓣资源**（连续失败 34 次，历史可用率 0%，DEAD_DOMAIN） `https://dbzy.tv/api.php/provide/vod/?ac=list`

## 本轮未通过验活（44）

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
| to.to-long.com┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| www.fantuan.tv┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| www.heimuer.tv┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 卧龙资源·collect┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 豆瓣资源·caiji┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| zy.sh0o.cn┃采集 | CONN_ABORTED | TCP | 连接被本机/对端中止：[WinError 10053] 你的主机中的软件中止了一个已建立的连接。 |
| 豆瓣资源·dbzy┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| a.uezy.pw┃采集 | HTTP_403 | FORBIDDEN | HTTP 403 |
| fqzy4.me┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快播资源网站┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 小猫咪资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 金马资源网┃采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 👒┃小胡┃资源┃ | CONNECTION_ERROR | NET | 其它网络错误：'ascii' codec can't encode characters in position 13-14: ordinal not in range(128) |
| *抖阴 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 523 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 飘零资源┃采集 | HTTP_403 | FORBIDDEN | HTTP 403 |
| 七七影视┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 蜂巢片库┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 四九资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 奇虎资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快云资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 快车资源┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 每天资源┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 熊掌资源┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 种子短剧┃采集 | HTTP_403 | FORBIDDEN | HTTP 403 |
| 飘花影院┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 🦁┃四九┃资源 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| ⛱┃可可┃采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 🧡┃初恋┃官源 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 四圈 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 茅台 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 易看 \| 采集 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |
| 芒果 \| 采集 | TLS_ERROR | TLS | TLS 握手失败（[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error）：[SSL: TLSV1_ALERT_INTERNAL_ERROR] tlsv1 alert internal error (_ssl.c:1010) |
| 海外看┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 豆瓣资源 | DEAD_DOMAIN | TLS | 握手时对端关闭（多数为域名已废或源站下线）：[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010) |

## 与上一轮相比

新增可用 **0** 个；本轮失效 **0** 个（相对上轮验活版）。

### 新增可用

- 无

### 本轮失效

- 无
