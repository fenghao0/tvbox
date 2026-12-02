# TVBox 配置地址（自动生成）

生成时间：2026-12-02 15:59 (UTC+8)　上游数据更新：2026-12-02 12:07 UTC+8

> **口径说明**：这里的「可用」指**从本机网络出口**能否取到数据，
> 不代表源站在全球范围内是否可用。换网络环境数字会明显变化。

源数量：去重后共 **254** 个，本轮实测通过 **135** 个，兜底保留 **2** 个，不可用 **100** 个。验活版合计 **137** 个（**53.9%**）。

失败分层：`TCP` 41　`TLS` 28　`DNS` 26　`CONTENT` 18　`HTTP` 5　`NET` 1

## 推荐：验活版

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
```

> 接口体检（2026-12-02 12:07:34）：4/5 个节点与本地不一致（CDN 缓存滞后，用户可能拿到旧配置）
>
> - ✅ `raw`：144 站
> - ⚠️ `jsdelivr-cdn`：143 站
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

## 本轮实测可用源（135）

| # | 名称 | API | 响应 | 分类 | 条目 | 历史可用率 |
|---|---|---|---|---|---|---|
| 1 | 奥斯卡 \| 采集 | `https://aosikazy.com/api.php/provide/vod/` | 7437ms | 0 | 50 | 94% |
| 2 | 🔞奥斯卡 | `https://aosikazy.com/api.php/provide/vod/?ac=list` | 4078ms | 0 | 50 | 100% |
| 3 | [120ms\|apple] 黑料 「tvyuan」 [2.4s] | `https://www.heiliaozyapi.com/api.php/provide/vod/` | 2266ms | 0 | 50 | 100% |
| 4 | 猫眼资源┃采集 | `https://api.maoyanapi.top/api.php/provide/vod/` | 1344ms | 0 | 30 | 100% |
| 5 | 💝分享猫眼 | `https://api.maoyanapi.top/api.php/provide/vod/at/json` | 3218ms | 0 | 30 | 100% |
| 6 | 🕹️淘片┃采集 | `https://taopianapi.com/cjapi/mc/vod/json.html` | 9858ms | 30 | 30 | 100% |
| 7 | 爱奇艺┃采集 | `https://iqiyizyapi.com/api.php/provide/vod/` | 10281ms | 0 | 20 | 86% |
| 8 | 百度云 | `https://api.apibdzy.com/api.php/provide/vod` | 35155ms | 0 | 20 | 88% |
| 9 | 杏吧 - NSFW | `https://xingba222.com/api.php/provide/vod` | 4047ms | 0 | 20 | 88% |
| 10 | 百花 | `https://bhziyuan.com/api.php/provide/vod` | 922ms | 0 | 20 | 88% |
| 11 | 桃花 - NSFW | `https://thzy1.me/api.php/provide/vod` | 6031ms | 0 | 20 | 88% |
| 12 | 鸡坤 \| 采集 | `https://jkunzyapi.com/api.php/provide/vod/` | 2484ms | 0 | 20 | 90% |
| 13 | 非凡资源·api┃采集 | `https://api.ffzyapi.com/api.php/provide/vod/` | 8858ms | 0 | 20 | 90% |
| 14 | 🎏百度┃采集 | `https://api.apibdzy.com/api.php/provide/vod/?ac=list` | 34780ms | 0 | 20 | 91% |
| 15 | 新极品 | `https://jipinvip1.com/api.php/provide/vod` | 35500ms | 0 | 20 | 92% |
| 16 | 辣椒 \| 采集 | `https://apilj.com/api.php/provide/vod/` | 21093ms | 0 | 20 | 92% |
| 17 | 155 \| 采集 | `https://155api.com/api.php/provide/vod/` | 3391ms | 0 | 20 | 92% |
| 18 | 鸭鸭 | `https://cj.yayazy.net/api.php/provide/vod` | 4656ms | 0 | 20 | 94% |
| 19 | 森林 - NSFW | `https://beiyong.slapibf.com/api.php/provide/vod` | 7000ms | 0 | 20 | 94% |
| 20 | X色仓库 | `https://hsckzy888.com/api.php/provide/vod` | 5688ms | 0 | 20 | 94% |
| 21 | 森林 \| 采集 | `https://slapibf.com/api.php/provide/vod/` | 4797ms | 0 | 20 | 96% |
| 22 | 黄色仓库 | `https://hsckzy.xyz/api.php/provide/vod` | 4766ms | 0 | 20 | 96% |
| 23 | ★废柴(直连) | `http://fhapi9.com/api.php/provide/vod/?ac=list` | 52437ms | 0 | 20 | 98% |
| 24 | 💕越南(直连) | `https://vnzyz.com/api.php/provide/vod/?ac=list` | 3344ms | 0 | 20 | 98% |
| 25 | 番号 \| 采集 | `http://fhapi9.com/api.php/provide/vod/` | 18593ms | 0 | 20 | 100% |
| 26 | ★百度资源 | `https://api.apibdzy.com/api.php/provide/vod/ac/detail` | 24547ms | 0 | 20 | 100% |
| 27 | 豆豆 - NSFW | `https://api.douapi.cc/api.php/provide/vod` | 64937ms | 0 | 20 | 100% |
| 28 | 艾旦 \| 采集 | `https://www.lovedan.net/api.php/provide/vod/` | 37531ms | 0 | 20 | 100% |
| 29 | 大众影视 | `https://cdn.dzzyapi.com/api.php/provide/vod/` | 34593ms | 0 | 20 | 100% |
| 30 | 魔都资源┃采集 | `https://www.mdzyapi.com/api.php/provide/vod/` | 7859ms | 0 | 20 | 100% |
| 31 | ★魔都m3u8 | `https://www.mdzyapi.com/api.php/provide/vod/from/modum3u8/ac/detail` | 5766ms | 0 | 20 | 100% |
| 32 | 魔都资源 | `https://www.mdzyapi.com/api.php/provide/vod/?ac=list` | 6655ms | 0 | 20 | 100% |
| 33 | 360zyzz.com┃采集 | `https://360zyzz.com/api.php/provide/vod/` | 26797ms | 0 | 20 | 100% |
| 34 | souav \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/?ac=list` | 5531ms | 0 | 20 | 100% |
| 35 | AV \| 采集 | `https://api.souavzy.vip/api.php/provide/vod/at/json` | 5141ms | 0 | 20 | 100% |
| 36 | 茅台资源┃采集 | `https://caiji.maotaizy.cc/api.php/provide/vod/` | 8500ms | 0 | 20 | 100% |
| 37 | 茅台资源 | `https://caiji.maotaizy.cc/api.php/provide/vod/?ac=list` | 9750ms | 0 | 20 | 100% |
| 38 | 🍀┃天堂┃资源 335ms | `https://api.dyttcj.com/api.php/provide/vod` | 5031ms | 0 | 20 | 100% |
| 39 | ★电影天堂 | `https://api.dyttcj.com/api.php/provide/vod/at/json/ac/detail` | 6140ms | 0 | 20 | 100% |
| 40 | 影视 \| 极速[直连] | `https://jszyapi.com/api.php/provide/vod/?ac=list` | 3734ms | 0 | 20 | 100% |
| 41 | 极速资源┃采集 | `https://jszyapi.com/api.php/provide/vod/` | 4718ms | 0 | 20 | 100% |
| 42 | ️✈️极速采集 | `https://jszyapi.com/api.php/provide/vod/at/json` | 3577ms | 0 | 20 | 100% |
| 43 | 虎牙资源┃采集 | `https://www.huyaapi.com/api.php/provide/vod/` | 2656ms | 0 | 20 | 100% |
| 44 | 🐯虎牙采集 | `https://www.huyaapi.com/api.php/provide/vod/from/hym3u8` | 3093ms | 0 | 20 | 100% |
| 45 | 虎牙资源 | `https://www.huyaapi.com/api.php/provide/vod/?ac=list` | 4406ms | 0 | 20 | 100% |
| 46 | 天涯资源┃采集 | `https://tyyszy.com/api.php/provide/vod/` | 5031ms | 0 | 20 | 100% |
| 47 | 影视 \| 天涯 | `http://tyyszy.com/api.php/provide/vod` | 2328ms | 0 | 20 | 100% |
| 48 | 天涯资源 | `https://tyyszy.com/api.php/provide/vod/?ac=list` | 4250ms | 0 | 20 | 100% |
| 49 | ★非凡www | `https://www.ffzy.tv/api.php/provide/vod/ac/detail` | 2140ms | 0 | 20 | 100% |
| 50 | 💕jkun(直连) | `https://jkunzyapi.com/api.php/provide/vod/?ac=list` | 3781ms | 0 | 20 | 100% |
| 51 | ♥森林(直连) | `https://slapibf.com/api.php/provide/vod/?ac=list` | 9125ms | 0 | 20 | 100% |
| 52 | ★则奇资源 | `https://api.zeqaht.com/api.php/provide/vod/ac/detail` | 7328ms | 0 | 20 | 100% |
| 53 | 无尽资源 | `https://api.wujinapi.me/api.php/provide/vod/?ac=list` | 14531ms | 0 | 20 | 100% |
| 54 | 无尽 | `https://api.wujinapi.me/api.php/provide/vod` | 3936ms | 0 | 20 | 100% |
| 55 | 🍀┃非凡┃资源 | `http://ffzy5.tv/api.php/provide/vod` | 2905ms | 0 | 20 | 100% |
| 56 | 非凡影视 | `http://ffzy5.tv/api.php/provide/vod/?ac=list` | 2937ms | 0 | 20 | 100% |
| 57 | 非凡 | `https://ffzy5.tv/api.php/provide/vod` | 3250ms | 0 | 20 | 100% |
| 58 | 滴滴 \| 采集 | `https://api.ddapi.cc/api.php/provide/vod/` | 3297ms | 0 | 20 | 100% |
| 59 | ♥滴滴(直连) | `https://api.ddapi.cc/api.php/provide/vod/?ac=list` | 3390ms | 0 | 20 | 100% |
| 60 | 采集影视 | `https://dy.7772888.xyz/api.php/tvbox` | 8483ms | 0 | 20 | 100% |
| 61 | 天涯影视┃采集 | `https://tyyszyapi.com/api.php/provide/vod/` | 3172ms | 0 | 20 | 100% |
| 62 | 大奶子 \| 采集 | `https://apidanaizi.com/api.php/provide/vod` | 3922ms | 0 | 20 | 100% |
| 63 | 虎牙 | `https://huyazy.net/api.php/provide/vod` | 4327ms | 0 | 20 | 100% |
| 64 | 红牛资源·hongniuzy2┃采集 | `https://www.hongniuzy2.com/api.php/provide/vod/` | 4296ms | 0 | 20 | 100% |
| 65 | 索尼资源 | `https://www.hongniuzy2.com/api.php/provide/vod/?ac=list` | 2547ms | 0 | 20 | 100% |
| 66 | ★精品下(直连) | `http://www.jingpinx.com/api.php/provide/vod/?ac=list` | 5202ms | 0 | 20 | 100% |
| 67 | 香系源 | `https://www.gdlsp.com/api/json.php` | 1625ms | 0 | 20 | 100% |
| 68 | 🥑┃量子┃资源 | `https://lzizy1.com/api.php/provide/vod/` | 6202ms | 0 | 20 | 100% |
| 69 | 嘿嘿 \| 采集 | `https://api.heiapi.cc/api.php/provide/vod/` | 35063ms | 0 | 20 | 100% |
| 70 | · 丫丫｜采集 | `https://yayazy2.com/api.php/provide/vod/` | 3608ms | 0 | 20 | 100% |
| 71 | 红牛资源·hongniuzy3┃采集 | `https://www.hongniuzy3.com/api.php/provide/vod/` | 2375ms | 0 | 20 | 100% |
| 72 | · 最大｜采集 | `https://zuida.xyz/api.php/provide/vod/` | 4780ms | 0 | 20 | 100% |
| 73 | 牛牛 | `https://api.niuniuzy.me/api.php/provide/vod` | 4577ms | 0 | 20 | 100% |
| 74 | 🍀┃巨量┃资源 1442ms | `https://api.juliang.live/api/provide/vod` | 2983ms | 0 | 20 | 100% |
| 75 | 黄AVZY - NSFW | `https://www.pgxdy.com/api/json.php` | 2844ms | 0 | 20 | 100% |
| 76 | 影视 \| 建安 | `http://154.219.117.232:9981/jacloudapi.php/provide/vod` | 1827ms | 0 | 20 | 100% |
| 77 | ❤ckzy | `https://ckzy.me/api.php/provide/vod/?ac=list` | 64000ms | 0 | 20 | 100% |
| 78 | CK资源 | `https://ckzy.me/api.php/provide/vod` | 66031ms | 0 | 20 | 100% |
| 79 | · *辣椒资源 | `https://apilj.com/api.php/provide/vod/at/json/` | 32531ms | 0 | 20 | 100% |
| 80 | 成人06 | `http://apilj.com/api.php/provide/vod/at/json/` | 16718ms | 0 | 20 | 100% |
| 81 | 360资源┃采集 | `https://360zy.com/api.php/provide/vod/` | 15172ms | 0 | 20 | 100% |
| 82 | ★360m3u8 | `https://360zy.com/api.php/provide/vod/from/360zy/ac/detail` | 14844ms | 0 | 20 | 100% |
| 83 | 🍀｜360｜采集 | `https://360zy.com/api.php/seaxml/vod/` | 12186ms | 0 | 20 | 100% |
| 84 | 360资源 | `https://360zy.com/api.php/provide/vod/?ac=list` | 9172ms | 0 | 20 | 100% |
| 85 | 艾旦 | `https://lovedan.net/api.php/provide/vod` | 38172ms | 0 | 20 | 100% |
| 86 | · iQIYI｜采集 | `https://www.iqiyizyapi.com/api.php/provide/vod/` | 14655ms | 0 | 20 | 100% |
| 87 | ★爱奇艺www | `https://www.iqiyizyapi.com/api.php/provide/vod/ac/detail` | 5734ms | 0 | 20 | 100% |
| 88 | [205ms\|我的] 闪电API 「tvyuan」 [1.5s] | `https://sdzyapi.com/api.php/provide/vod` | 3250ms | 0 | 20 | 100% |
| 89 | 闪电资源(切) | `http://sdzyapi.com/api.php/provide/vod/` | 4375ms | 0 | 20 | 100% |
| 90 | ❤闪电资源 | `https://sdzyapi.com/api.php/provide/vod/?ac=list` | 4281ms | 0 | 20 | 100% |
| 91 | 闪电资源 | `http://sdzyapi.com/api.php/provide/vod/?ac=list` | 2750ms | 0 | 20 | 100% |
| 92 | 影视 \| 非凡[直连] | `http://ffzy.tv/api.php/provide/vod/` | 6000ms | 0 | 20 | 100% |
| 93 | 非凡2 | `https://ffzy.tv/api.php/provide/vod/` | 8046ms | 0 | 20 | 100% |
| 94 | 光速资源┃采集 | `https://api.guangsuapi.com/api.php/provide/vod/` | 5953ms | 0 | 20 | 100% |
| 95 | ❤光速资源 | `https://api.guangsuapi.com/api.php/provide/vod/from/gsm3u8/` | 5359ms | 0 | 20 | 100% |
| 96 | 优质库1080zyk | `https://api.yyzy-tv.vip/inc/api_mac10.php` | 3797ms | 0 | 20 | 100% |
| 97 | 优质 \| 采集 | `https://api.yyzy-tv.vip/inc/apijson.php` | 6765ms | 0 | 20 | 100% |
| 98 | U酷资源88┃采集 | `https://api.ukuapi88.com/api.php/provide/vod/` | 6468ms | 0 | 20 | 100% |
| 99 | 樱花资源 | `https://api.ukuapi88.com/api.php/provide/vod/?ac=list` | 3328ms | 0 | 20 | 100% |
| 100 | 丫丫资源 | `https://cj.yayazy.net/api.php/provide/vod/?ac=list` | 4702ms | 0 | 20 | 100% |
| 101 | 茅台 | `https://mtzy5.com/api.php/provide/vod` | 9234ms | 0 | 20 | 100% |
| 102 | ★暴风资源 | `https://apibfzy.com/api.php/provide/vod/ac/detail` | 8608ms | 0 | 20 | 100% |
| 103 | 番茄 | `https://fqzy.me/api.php/provide/vod` | 8062ms | 0 | 20 | 100% |
| 104 | 豪华资源┃采集 | `https://hhzyapi.com/api.php/provide/vod/` | 3469ms | 0 | 20 | 100% |
| 105 | 🎥┃豪华┃资源 | `https://hhzyapi.com/api.php/provide/vod/?ac=list` | 3921ms | 0 | 20 | 100% |
| 106 | 最大 (api.zuidapi.com 2) | `https://api.zuidapi.com/api.php/provide/vod` | 3531ms | 0 | 20 | 100% |
| 107 | 最大资源 | `https://api.zuidapi.com/api.php/provide/vod/?ac=list` | 3813ms | 0 | 20 | 100% |
| 108 | ♥155(直连) | `https://155api.com/api.php/provide/vod/?ac=list` | 3672ms | 0 | 20 | 100% |
| 109 | 豪华 | `https://haohuazy.com/api.php/provide/vod` | 6938ms | 0 | 20 | 100% |
| 110 | 红牛 | `http://hongniuzy2.com/api.php/provide/vod` | 6875ms | 0 | 20 | 100% |
| 111 | 魔都动漫 | `https://caiji.moduapi.cc/api.php/provide/vod` | 6719ms | 0 | 20 | 100% |
| 112 | 金鹰点播┃采集 | `https://jinyingzy.com/api.php/provide/vod/` | 3187ms | 0 | 20 | 100% |
| 113 | 金鹰资源(切) | `http://jinyingzy.com/provide/vod` | 3061ms | 0 | 20 | 100% |
| 114 | 金鹰资源┃采集 | `https://jyzyapi.com/api.php/provide/vod/` | 3108ms | 0 | 20 | 100% |
| 115 | 金鹰 | `https://jyzyapi.com/provide/vod` | 3016ms | 0 | 20 | 100% |
| 116 | 小鸡 - NSFW | `https://api.xiaojizy.live/provide/vod` | 5656ms | 0 | 20 | 100% |
| 117 | 速播 (suboziyuan.net 2) | `https://www.suboziyuan.net/api.php/provide/vod` | 5235ms | 0 | 20 | 100% |
| 118 | 越南 | `https://api.vnzyz.com/api.php/provide/vod` | 4531ms | 0 | 20 | 100% |
| 119 | 无尽 \| 采集 | `https://api.wujinapi.net/api.php/provide/vod/` | 4500ms | 0 | 20 | 100% |
| 120 | subocj.com┃采集 | `https://subocj.com/api.php/provide/vod/` | 4297ms | 0 | 20 | 100% |
| 121 | 最大 | `http://zuidazy.me/api.php/provide/vod` | 3672ms | 0 | 20 | 100% |
| 122 | 火速 \| 采集 | `https://api.huosuapi.cc/api.php/provide/vod/` | 3452ms | 0 | 20 | 100% |
| 123 | [595ms\|直播] 👖裤佬丨采集 「tvyuan」 [1.3s] | `https://api.wsyzy.net/api.php/provide/vod` | 3327ms | 0 | 20 | 100% |
| 124 | 西瓜资源 | `https://xiguazy.tv/api.php/provide/vod/` | 3219ms | 0 | 20 | 100% |
| 125 | wujinapi无尽 | `https://api.wujinapi.cc/api.php/provide/vod` | 2781ms | 0 | 20 | 100% |
| 126 | ♾️┃无尽┃采集 | `https://api.wujinapi.com/api.php/provide/vod/` | 2625ms | 0 | 20 | 100% |
| 127 | 美少女 - NSFW | `https://www.msnii.com/api/json.php` | 2063ms | 0 | 20 | 100% |
| 128 | 白嫖 - NSFW | `https://www.kxgav.com/api/json.php` | 1640ms | 0 | 20 | 100% |
| 129 | 清水源 | `https://www.xrbsp.com/api/json.php` | 1546ms | 0 | 20 | 100% |
| 130 | 玉兔 \| 采集 | `https://apiyutu.com/api.php/provide/vod/` | 4828ms | 0 | 10 | 85% |
| 131 | 老色逼 - NSFW | `https://apilsbzy1.com/api.php/provide/vod` | 4906ms | 0 | 10 | 100% |
| 132 | 💕老色逼(直连) | `https://apilsbzy1.com/api.php/provide/vod/?ac=list` | 3906ms | 0 | 10 | 100% |
| 133 | 🔞玉兔 | `https://apiyutu.com/api.php/provide/vod/?ac=list` | 5656ms | 0 | 10 | 100% |
| 134 | · ⚽┃酷克┃体育 | `http://jiduo.3116598.xyz/PHP/pkty.php` | 1125ms | 4 | 0 | 100% |
| 135 | 色猫 \| 采集 | `https://caiji.semaozy.net/inc/apijson_vod.php` | 2313ms | 27 | 0 | 100% |

### 空库源（2）：能连上但无内容，壳里会显示「暂无数据」

- · ⚽┃酷克┃体育 `http://jiduo.3116598.xyz/PHP/pkty.php`
- 色猫 | 采集 `https://caiji.semaozy.net/inc/apijson_vod.php`

## 4K 内容（0 个源有 4K 分类，其中 0 个有货）

> 这里查的是**分类/备注层面有没有 4K 内容**，不是解码验证视频实际分辨率。
> 「空壳」指分类存在但一条内容都没有——壳里点进去就是空白。

- 无：所有有 4K 分类的源目前都是空壳，或没有源提供 4K 分类。

## 兜底保留（2）：本轮失败但上轮可用，暂留在验活版

| 名称 | API | 本轮结果 | 连续失败 |
|---|---|---|---|
| ★魔法(直连) | `http://madouse.la/api.php/provide/vod/` | TIMEOUT | 1 |
| · *麻豆视频2 | `https://madouse.la/api.php/provide/vod/` | TIMEOUT | 1 |

## 建议剔除（50）：连续失败 ≥3 次且历史可用率 <30%

- **caiji.dbzy5.com┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://caiji.dbzy5.com/api.php/provide/vod/`
- **fqzy4.me┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://fqzy4.me/api.php/provide/vod/`
- **to.to-long.com┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://to.to-long.com/api.php/provide/vod/`
- **vs.okcdn100.top┃采集**（连续失败 52 次，历史可用率 0%，HTTP_404） `https://vs.okcdn100.top/api.php/provide/vod/`
- **www.fantuan.tv┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://www.fantuan.tv/api.php/provide/vod/`
- **www.heimuer.tv┃采集**（连续失败 52 次，历史可用率 0%，TLS_CERT） `https://www.heimuer.tv/api.php/provide/vod/`
- **www.yyzywcj.com┃采集**（连续失败 52 次，历史可用率 0%，TLS_CERT） `https://www.yyzywcj.com/api.php/provide/vod/`
- **zy.jinchancaiji.com┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://zy.jinchancaiji.com/api.php/provide/vod/`
- **zy.sh0o.cn┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://zy.sh0o.cn/api.php/provide/vod/`
- **七七影视┃采集**（连续失败 52 次，历史可用率 0%，TLS_RESET） `https://www.qiqidys.com/api.php/provide/vod/`
- **三九影視┃采集**（连续失败 52 次，历史可用率 0%，HTTP_523） `https://www.39kan.com/api.php/provide/vod/`
- **华为吧资源┃采集**（连续失败 52 次，历史可用率 0%，TIMEOUT） `https://huawei8.live/api.php/provide/vod/`
- **卧龙资源·collect┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://collect.wolongzy.cc/api.php/provide/vod/`
- **四九资源┃采集**（连续失败 52 次，历史可用率 0%，CONN_REFUSED） `https://49zyw.com/api.php/provide/vod/`
- **奇虎资源┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://caiji.qhzyapi.com/api.php/provide/vod/`
- **小猫咪资源┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://zy.xmm.hk/api.php/provide/vod/`
- **快云资源┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://www.kuaiyunzy.com/api.php/provide/vod/`
- **快播资源网站┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://gayapi.com/api.php/provide/vod/`
- **快车资源┃采集**（连续失败 52 次，历史可用率 0%，TLS_CERT） `https://caiji.kczyapi.com/api.php/provide/vod/`
- **旺旺短剧┃采集**（连续失败 52 次，历史可用率 0%，TLS_RESET） `https://wwzy.tv/api.php/provide/vod/`
- **旺旺资源┃采集**（连续失败 52 次，历史可用率 0%，TIMEOUT） `https://api.wwzy.tv/api.php/provide/vod/`
- **松视3 | 采集**（连续失败 52 次，历史可用率 0%，CONN_REFUSED） `https://api.sexnguon.com/api.php/provide/vod/`
- **每天资源┃采集**（连续失败 52 次，历史可用率 0%，HTTP_404） `http://47.113.126.237:1234/api.php/provide/vod/`
- **海外看┃采集**（连续失败 52 次，历史可用率 0%，TLS_RESET） `https://haiwaikan.com/api.php/provide/vod/`
- **熊掌资源┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://xzcjz.com/api.php/provide/vod/`
- **蜂巢片库┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://api.fczy888.me/api.php/provide/vod/`
- **豆瓣资源·caiji┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://caiji.dbzy.tv/api.php/provide/vod/`
- **豆瓣资源·dbzy┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://dbzy.tv/api.php/provide/vod/`
- **金马资源网┃采集**（连续失败 52 次，历史可用率 0%，TLS_ERROR） `https://api.jmzy.com/api.php/provide/vod/`
- **飘花影院┃采集**（连续失败 52 次，历史可用率 0%，HTTP_404） `http://www.ahjiuman.com/api.php/provide/vod/`
- **飘零资源┃采集**（连续失败 52 次，历史可用率 0%，UNKNOWN） `https://p2100.net/api.php/provide/vod/`
- **飞速资源┃采集**（连续失败 52 次，历史可用率 0%，DNS_ERROR） `https://www.feisuzyapi.com/api.php/provide/vod/`
- ***抖阴 | 采集**（连续失败 43 次，历史可用率 0%，TIMEOUT） `https://www.888dav.com/api.php/provide/vod/`
- **523 | 采集**（连续失败 43 次，历史可用率 0%，CONN_REFUSED） `https://523zyw.me/inc/apijson_vod.php`
- **⛱┃可可┃采集**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `https://kekezy1.com/api.php/provide/vod/?ac=list`
- **四圈 | 采集**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `https://pg.fenwe078.cf/api.php/provide/vod/`
- **成人23**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `https://kkzy.me/api.php/provide/vod/`
- **成人27**（连续失败 43 次，历史可用率 0%，TLS_CERT） `https://api.apilyzy.com/api.php/provide/vod/`
- **易看 | 采集**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `https://api.yikanapi.com/api.php/provide/vod/`
- **色猫2 | 采集**（连续失败 43 次，历史可用率 0%，HTTP_523） `https://api.maozyapi.com/inc/apijson_vod.php`
- **芒果 | 采集**（连续失败 43 次，历史可用率 0%，TIMEOUT） `https://mgzyz1.com/api.php/provide/vod/`
- **茅台 | 采集**（连续失败 43 次，历史可用率 0%，TLS_ERROR） `https://mtzy.me/api.php/provide/vod/`
- **👒┃小胡┃资源┃**（连续失败 43 次，历史可用率 0%，CONNECTION_ERROR） `http://c.小胡.icu/api.php/provide/vod/`
- **🔥┃小胡┃4K**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `http://xh1.xn--yetu07f.icu/api.php/provide/vod/`
- **🛰️飞速┃采集**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `https://www.feisuzyapi.com/api.php/provide/vod/?ac=list`
- **🦁┃四九┃资源**（连续失败 43 次，历史可用率 0%，DNS_ERROR） `https://49zy1.com/api.php/provide/vod/?ac=list`
- **旺旺短剧**（连续失败 24 次，历史可用率 0%，TIMEOUT） `https://wwzy.tv/api.php/provide/vod/?ac=list`
- **示例源A（替换为你的自有源后再启用）**（连续失败 24 次，历史可用率 0%，DNS_ERROR） `https://api-a.example.com/api.php/provide/vod/`
- **示例源B（替换为你的自有源后再启用）**（连续失败 24 次，历史可用率 0%，DNS_ERROR） `https://api-b.example.com/api.php/provide/vod/`
- **豆瓣资源**（连续失败 24 次，历史可用率 0%，DNS_ERROR） `https://dbzy.tv/api.php/provide/vod/?ac=list`

## 本轮未通过验活（100）

| 源 | 结果 | 层级 | 原因 |
|---|---|---|---|
| api.1080zyku.com┃采集 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| 1080资源 | CONN_REFUSED | TCP | 端口拒绝连接：[WinError 10061] 由于目标计算机积极拒绝，无法连接。 |
| ❤优质资源 | CONN_REFUSED | TCP | 端口拒绝连接：[WinError 10061] 由于目标计算机积极拒绝，无法连接。 |
| 神马云 | CONN_REFUSED | TCP | 端口拒绝连接：[WinError 10061] 由于目标计算机积极拒绝，无法连接。 |
| [595ms\|直播] 🐝非凡资源 「tvyuan」 [1.7s] | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 非凡资源·cj┃采集 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 非凡┃影视 | CONN_REFUSED | TCP | 端口拒绝连接：[WinError 10061] 由于目标计算机积极拒绝，无法连接。 |
| 新浪资源(切) | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 新浪 \| 采集 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| ❤新浪资源 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 速博资源┃采集 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 速博资源 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 乐播 \| 采集 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 💕乐播(直连) | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 闪电 (xsd.sdzyapi.com 2) | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 🌪️暴风影音 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 🎬黄果短剧 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 樱花资源┃采集 | TIMEOUT | TCP | 连接超时：[WinError 10060] 由于连接方在一段时间后没有正确答复或连接的主机没有反应，连接尝试失败。 |
| 松视3 \| 采集 | CONN_REFUSED | TCP | 端口拒绝连接：[WinError 10061] 由于目标计算机积极拒绝，无法连接。 |
| 成人27 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 四九资源┃采集 | CONN_REFUSED | TCP | 端口拒绝连接：[WinError 10061] 由于目标计算机积极拒绝，无法连接。 |
| 精品 \| 采集 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| 色猫2 \| 采集 | HTTP_523 | HTTP | HTTP 523 |
| iKun资源┃采集 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| ❤ikun资源 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| IK | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| 沙鱼 \| 采集 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| · 玉兔资源 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| vs.okcdn100.top┃采集 | HTTP_404 | HTTP | HTTP 404 |
| 七七影视┃采集 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| www.heimuer.tv┃采集 | TLS_CERT | TLS | 证书错误（降级重试后仍失败）：[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1010) |
| 飞速资源┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 🛰️飞速┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 豆瓣资源·dbzy┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 豆瓣资源 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 奶香 \| 采集 | TLS_RESET | TLS | 连接被重置（中间设备或源站反爬）：[WinError 10054] 远程主机强迫关闭了一个现有的连接。 |
| 快播资源网站┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 示例源A（替换为你的自有源后再启用） | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 易看 \| 采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| caiji.dbzy5.com┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 🦁┃四九┃资源 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 豆瓣资源·caiji┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| to.to-long.com┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| www.fantuan.tv┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 👒┃小胡┃资源┃ | CONNECTION_ERROR | NET | 其它网络错误：'latin-1' codec can't encode characters in position 2-3: ordinal not in range(256) |
| 四圈 \| 采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 奇虎资源┃采集 | DNS_ERROR | DNS | 域名解析失败（DNS 无记录/被污染）：getaddrinfo failed |
| 每天资源┃采集 | HTTP_404 | HTTP | HTTP 404 |
| [595ms\|直播] 🐝量子资源 「tvyuan」 [0.3s] | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 量子资源┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 量子资源(切) | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 量子资源 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| [386ms\|123] 电影天堂 「tvyuan」 [0.1s] | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 影视 \| 电影天堂 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| ️天堂┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 🐉┃索尼┃高清 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 🎥┃索尼┃资源 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 索尼┃资源 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 影视 • 尤酷[直连] | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| U酷资源┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 影视 \| 暴風[直连] | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 暴风资源┃采集 | CONN_REFUSED | TCP | 沿用上轮结论（轮换跳过） |
| 旺旺短剧┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 旺旺短剧 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 芒果 \| 采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 🥗┃非凡┃资源 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 快车 (caiji.kuaichezy.org 2) | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 旺旺资源┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 华为吧资源┃采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| *抖阴 \| 采集 | TIMEOUT | TCP | 沿用上轮结论（轮换跳过） |
| 金马资源网┃采集 | TLS_ERROR | TLS | 沿用上轮结论（轮换跳过） |
| 523 \| 采集 | CONN_REFUSED | TCP | 沿用上轮结论（轮换跳过） |
| 三九影視┃采集 | HTTP_523 | HTTP | 沿用上轮结论（轮换跳过） |
| 麻豆 \| 采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| · 91md | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 91麻豆 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 茅台 \| 采集 | TLS_ERROR | TLS | 沿用上轮结论（轮换跳过） |
| [595ms\|直播] 🌼如意┃影视🌼 「tvyuan」 [2.6s] | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 如意资源┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| · 如意｜采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 如意资源 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| www.yyzywcj.com┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 索尼 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 快车资源┃采集 | TLS_CERT | TLS | 沿用上轮结论（轮换跳过） |
| 海外看┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| cj.lzcaiji.com┃采集 | TLS_RESET | TLS | 沿用上轮结论（轮换跳过） |
| 示例源B（替换为你的自有源后再启用） | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| zy.jinchancaiji.com┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 快云资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 熊掌资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| ⛱┃可可┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 卧龙资源·collect┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 成人23 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 蜂巢片库┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 飘零资源┃采集 | UNKNOWN | CONTENT | 沿用上轮结论（轮换跳过） |
| fqzy4.me┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 小猫咪资源┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| zy.sh0o.cn┃采集 | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 🔥┃小胡┃4K | DNS_ERROR | DNS | 沿用上轮结论（轮换跳过） |
| 飘花影院┃采集 | HTTP_404 | HTTP | 沿用上轮结论（轮换跳过） |

## 与上一轮相比

新增可用 **0** 个；本轮失效 **2** 个（相对上轮验活版）。

### 新增可用

- 无

### 本轮失效

- · *麻豆视频2  https://madouse.la/api.php/provide/vod/
- ★魔法(直连)  http://madouse.la/api.php/provide/vod/
