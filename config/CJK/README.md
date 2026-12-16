# CJK 订阅包（jar 站点包）

> **这个目录和主任务没有关系，是两套独立的东西。**
> 主任务产出的是 `type=1` 直连源（`config/tvbox-*.json`），这里是 `type=3` jar 站点。
> 两边的站点、判活口径、更新节奏、失败原因都不一样，**不要合并、不要互相覆盖、不要互相引用**。

## 一、和主任务的分界线

| | 主任务（type=1 直连） | 本目录 CJK（type=3 jar） |
|---|---|---|
| 位置 | `config/tvbox-ok.json`、`tvbox-ok-adult.json`、`tvbox-local.json`、`tvbox-all.json` | `config/CJK/*.json` |
| 站点结构 | `api` 是 CMS 接口，壳直接请求 | `api` 是 jar 里的类名（`csp_Xxx`），必须加载 jar |
| 数据来源 | 自己抓源 → 判活 → 三档 | 四条第三方订阅解包（牛二/饭太硬/肥猫/潇洒） |
| 判活方式 | `?ac=list` 实测、播放可播、测速 | 壳内点播，无法离线判活 |
| 更新方式 | 主链 `s10…s80`，每天一轮 | 手工：抓新包 → 比 md5 → 改配置 → 提交 |
| 失败表现 | 单个源死掉，其它照常 | jar 拿不到 → 整份订阅全空 |
| 能否进主任务源池 | 可以（只要 `type=1`） | **不行**，四条对主任务源池贡献 0 条 |

**结论**：主链跑批不会读写本目录，本目录更新也不会进主任务源池。两者只共享同一个仓库位置，业务上完全隔离。

仓库根 `README.md` 末尾的「两类产物」一节（含本套的订阅地址表）也归本分支维护，由 `分支-新连接对比\push_root_readme.py` 按标题切分整体替换，主任务正文段落一字不动。主任务那边**不要改这一节**，同理本分支不改主任务的档位说明。

## 二、入口（一个链接）

**主入口（实测整包可下，json 和 jar 都 200，1MB 级 jar 0.6～2.5s）：**

```
https://gh-proxy.com/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK/index.json
```

**备用一（ghfast.top，只兜本仓 json/jar；EXT 仓库 403，ext 站点会空白）：**

```
https://ghfast.top/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK/index.json
```

**备用二（需要能连 GitHub）：**

```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK/index.json
```

**不要用 jsDelivr 做入口。** 它的 json 能取（200），但 `.jar` 一律 **403 Forbidden**（实测四个 jar 全是 9 字节的 `Forbidden`），壳会报 `Cannot load spider JAR`。`config/tvbox-*.json` 那套纯 json 的用 jsDelivr 没问题，这套带 jar 的不行。

配置里的 `spider` 是相对路径，壳按配置文件所在 URL 解析；走镜像前缀时相对路径会落在同一个前缀下，jar 照样能下。raw / 镜像两种宿主都不用改文件。

jsDelivr 若有缓存（约 12h），改完想立刻生效在地址后加 `?v=2`。

## 三、四个接口

| 文件 | 站点 | jar | 解包来源 |
|---|---|---|---|
| nuer.json | 96 | nuer.jar 1,070,203 B<br>md5 `c46facad4c413b8e959aeedb1413e1ba` | 牛二 `https://9280.kstore.vip/newwex.json`（双活 `9280.kstore.space/wex.json` 同字节） |
| fty.json | 50 | fty.jar 1,378,698 B<br>md5 `95f26899d1e3329c032aff66d595eed2` | 饭太硬 `http://www.饭太硬.net/tv`（图片+base64 封装），明文镜像 `http://qist.wyfc.qzz.io/fty.json` |
| feimao.json | 40 | feimao.jar 843,716 B<br>md5 `a7d4ca5539460a39346caec03c650475` | 肥猫 `http://肥猫.net/tv`（hex 封装），侧门 `http://w.junce.dpdns.org/fm.gif` |
| xiaosa.json | 113 | xiaosa.jar 1,777,940 B<br>md5 `eed94600331e52c853b7d62f621967c8` | 潇洒 `https://space.四次元.com`（加密包），明文镜像 `https://qist.wyfc.qzz.io/xiaosa/api.json` |

合计 299 个站点条目，跨四份重复 10 条；按「csp 类 + ext」去重后 289 条，其中站点类 239（独立后端 213）、榜单类 34、工具类 16。

配置里的 `spider` 全部写成相对路径 `./xxx.jar;md5;...`，jar 与配置同目录，raw / 镜像两种宿主都能解析，换 hosting 不用改文件（jsDelivr 不行，见上节）。

抓取侧也已调整：上游清单里饭太硬、肥猫、潇洒三条改成「**镜像优先、原站兜底**」——主地址是镜像或侧门，原站在 `fallback` 里，只在镜像挂掉时才试一次。原站那三次是密文壳，本来也解不开，这样每天少两次必然失败的请求。

## 四、为什么是 4 份而不是 1 份

四个 jar 的类完全不重叠：

- 牛二 148 个类，覆盖自己 225 个引用类中的 85 个
- 饭太硬 80 个类，覆盖 39 个
- 肥猫 445 个类，覆盖 28 个
- 潇洒 3221 个类，覆盖 93 个
- 四家交集 **0**

而 TVBox 一个配置只能声明一个 `spider`。合成一份的结果是站点列得出、点进去空白。四家还都有 `com.github.catvod.spider.mergeguard.*` 同包名混淆类，强行合并 dex 会互相覆盖，出的是「某些站点不定时空」这种最难查的 bug。本机只有 JRE 8，没有 javac/d8，也做不了重打包。

**所以：想四个都用，就得接受 4 个接口；想只留一个，就只留 xiaosa（113 站点最多）。**

## 五、已知限制（别当成 bug 修）

- **jar 只是壳**，片源列表由 jar 运行时向作者服务器拉取（牛二 dex 里 482 个字符串只有 1 个 URL，肥猫 0 个）。作者关掉后端，本地 jar 完好也会空。
- 牛二/饭太硬 assets 里有 `wexguard`/`ftyguard` 的 `.so` 与 `shinidie.guard`，可能带设备/域名/时间校验，自托管后行为是否等效未实测。
- 饭太硬 3 条用 `./FTY/drpy2.min.js`、1 条用 `./py/世界听书.py`，需要壳自带 drpy / python 运行时。
- 少量站点 `ext` 是相对路径（共 11 个文件，涉及饭太硬 11 条、肥猫 2 条、潇洒 5 条站点），例如 `tvfan/Cloud-drive.txt`、`./FTY/虎牙.js`、`./json/SEJY.json`。实测原站对这些路径时好时坏：`tvfan/Cloud-drive.txt` 一度 200 / 13,012 B，而 `./FTY/*.js` 一律 301 回首页。**这 18 条点进去可能空白**，属于上游不给外链，不是配置写错。
- 站点「能不能流畅播」无法离线测：每站是聚合器，真源在 jar 内部，只能壳内点播。

## 六、更新流程

jar 的 md5 一改，配置里的校验就会失败 —— 这是有意的，不会静默加载新代码。

1. 抓新包，算 md5，和本文件第三节比对
2. 看站点数变化（基线 96 / 50 / 40 / 113）
3. 决定要不要跟：别盲目跟，新版本可能加广告、砍站点
4. 跟的话：替换 jar → 改配置里的 md5 → 提交 → jsDelivr 加 `?v=N` 刷新

## 七、巡检与定时

目录里带一套轻量巡检，分工是「**脚本进仓库，执行留在能代表盒子视角的机器上，云端只做防篡改**」：

| 文件 | 干什么 | 在哪跑 |
|---|---|---|
| `tools/watch.py` | 取上游配置 / 上游 jar / 本仓库 jar / 三个入口，比 sha1 与 md5，写 `status.json` | 本机或国内云主机，每天 1 次 |
| `tools/verify_local.py` | 纯离线：四个 jar 的 md5、四份配置的站点数、`spider` 指向是否与基线一致 | CI 或本机 |
| `baseline.json` | 基线数据（站点数、jar md5、上游地址） | 只读参照 |
| `status.json` | 最近一次巡检结果 | 自动生成 |

`.github/workflows/cjk-tamper.yml` 每天北京 03:00 跑一次 `verify_local.py`，另外只要有人改动 `config/CJK/` 就立刻校验。它**只验仓库有没有被意外改动，不测能不能用** —— Actions 跑在境外机房，节点、DNS、GFW 都不是盒子的真实环境，测出来的可用性会误导。

`watch.py` 退出码：`0` 正常 / `2` 上游有变化（需要人工判断是否跟进）/ `3` 明确故障（jar 取不到、入口挂掉）。

**执行位置：本机**，由 Windows 计划任务 `DoubaoTVBox-CJKWatch` 每天 04:00 跑一次，日志追加到 `logs\cjk-watch.log`。启动脚本是分支目录里的 `cjk-watch.ps1`（UTF-8 带 BOM，否则 5.1 会读乱中文路径）；它按绝对路径找 Python，因为计划任务的环境变量里没有 `python`。云端 Actions 与它并行，各管一段，互不替代。

## 八、来源与免责

站点与 jar 均来自第三方公开订阅，本仓库仅做解包、校验与再分发，不对内容与可用性负责。
jar 是可执行代码，会在你的设备上运行；已固定版本（带 md5），不会被上游静默替换。