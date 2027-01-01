# 新会话交接文档

> 最后更新：2026-12-05（2027-01-01 只校正工作目录、定时任务、文档索引三处；判定口径未变）
> 本文件给接手的人看：项目在做什么、代码在哪、判定口径是什么、别踩哪些坑。

---

## 一、一句话说明项目

聚合多个 TVBox 采集源，**实测验证后**分档输出，供影视壳客户端订阅。

核心原则：**只放实测能播出画面的源**，不放死链、不放占位符、不靠接口「有返回」充数。

---

## 二、环境与路径

| 项 | 值 |
|---|---|
| 工作目录 | `E:\AI数据\豆包工作目录\项目工作目录\tvbox接口`（2027-01-01 起；旧路径 `E:\AI数据\DeepSeekHarnessWorkspace\tvbox` 已迁走）|
| Python | `E:\AI数据\DeepSeekHarnessData\dot-dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe` |
| 仓库 | `fenghao0/tvbox`（分支 `main`）|
| 凭据 | `E:\AI数据\DeepSeekHarnessWorkspace\.secrets\github-token.txt`（不入库）|
| 旧仓库 | `fenghao0/tvbox-jk` 已 ARCHIVED，不要再用 |

---

## 三、当前数据状态（2026-12-05）

### 推送到仓库的三档

| 文件 | 条数 | 说明 |
|---|---|---|
| `config/tvbox-ok.json` | **25** | 普通档，无成人内容，**推荐日常用** |
| `config/tvbox-all.json` | **59** | 普通 25 + 成人 34 |
| `config/tvbox-ok-adult.json` | **34** | 仅成人，首片+中片已验证 |

### 只留在本地、不推送

| 文件 | 条数 | 说明 |
|---|---|---|
| `config/tvbox-main.json` | 35 | 直连可用的普通源 |
| `config/tvbox-needs-vpn.json` | 9 | API 域名需代理 |
| `config/tvbox-split.json` | 7 | 需 Clash 分流（API 代理 + CDN 直连）|
| `config/tvbox-adult-verified.json` | 42 | 成人已验（与推送档内容一致）|
| `config/tvbox-adult-unverified.json` | 8 | 成人未验（取不到分片/非 TS）|

**为什么不推代理/分流档**：仓库订阅是公开的，配了代理或分流规则的源在别人机器上播不了。
这些源只在本机（有 Clash）有意义。

### 判定数据

| 文件 | 内容 |
|---|---|
| `data/play-truth.json` | 普通源真播验证（69 条）|
| `data/play-truth-adult.json` | 成人源真播验证（69 条）|
| `data/adult-split-v2.json` | 成人源分档（verified 42 / unverified 8）|
| `config/status.json` | 全量验活快照（214 条，含失败原因）|

---

## 四、代码架构

### 两段式流程

```
段一 stage_verify.py     有网络请求，产出快照
段二 stage_publish.py    零网络，读快照出档推送
```

这样分开是为了：段一可以跑很久、可以失败重跑，段二几秒完成、可随时执行。

### 2026-12-05 这轮用到的脚本（按执行顺序）

| 脚本 | 作用 |
|---|---|
| `play_truth.py` | 真播验证：取播放地址 → 验分片魔数 |
| `layered_test.py` | 分层测法（API 走代理 + CDN 走直连）|
| `verify_adult_playable.py` | 成人源真播验证 |
| `split_adult_v2.py` | 成人源分 verified/unverified（**集数无关，只看首片**）|
| `build_adult_tiers.py` | 生成成人档三个文件 |
| `build_push_tiers_v3.py` | 生成普通档 / 全部档 |
| `fix_all_order.py` | 修正全部档排序 |
| `verify_segmented_order.py` | 验证分段排序 |
| `check_adult_in_tiers.py` | 检查成人源有没有混进普通档 |
| `validate_config.py` | 6 项配置校验 |
| `test_wd.py` | `wd` 参数支持测试 |
| `title_coverage.py` | 片名维度覆盖测试 |
| `clean_placeholder.py` | 清理占位符 |
| `push_tiers.py` | 推送到仓库 |

### 关键脚本职责（常驻）

| 脚本 | 职责 |
|---|---|
| `stage_verify.py` | 段一：刷新 → 聚合 → 验活 → 测速 → 写快照 |
| `stage_publish.py` | 段二：读快照 → 分档 → 导出 → 推送 |
| `probe_sources.py` | 验活主逻辑 |
| `playback_probe.py` | 播放测速 |
| `aggregate_sources.py` | 聚合上游源 |
| `task_health.py` | 任务健康判定（含静默检测 + CPU/TCP 四信号）|

---

## 五、判定口径（重要，别改错）

### 1. 可播判定 —— 看魔数，不看 HTTP 200

```
取 vod_play_url 第一条线路的前几个分片
首片 512 字节取魔数，必须是 0x47（MPEG-TS 同步字节）
HTTP 必须 200 或 206
```

**为什么要看魔数**：有源站用 JPEG 图片伪装成 `.ts`，HTTP 返回 200 但播不出画面
（实测某源 920 行全是 `.jpeg`，首片 `ffd8ff`）。

**为什么 206 也算通过**：`Range` 请求返回的是 206 不是 200。

### 2. 成人源 —— 集数无关

**成人剧绝大多数只有一集，这是正常形态，不是缺陷。**

```
单集源：验首片，0x47 就通过
多集源：抽 3 集，全 0x47 才通过
```

**不要**因为「只有 1 集」就把它降级到未验证档——实测 69 条成人源里有 32 条是单集，
把它们判成不可用会直接砍掉一半可用源。

### 3. 成人/普通分档 —— 宁可误伤

```
status.json 里 adult_kind 为 adult / triple / 手动指定  →  成人档
其余                                                     →  普通档
关键字兜底：名字或域名含 NSFW / AV / 伦理 等            →  成人档
```

**用户的硬规则：宁可误伤，不让成人内容进普通档。**

### 4. 同库去重 —— 用 total + pagecount

```
同一个后端常有多个域名入口，total 和 pagecount 完全相同的视为同库
配置里只留 1 个（域名最短的）
```

**不要用 `first_id` 当指纹**：`ac=list` 默认按更新时间排序，首条一直在变。

### 5. CDN 是按剧集轮换的，不是按域名

```
《万界独尊》506 集 → 8 个 CDN 域混排
《我独自生活》206 集 → 6 个 CDN 域混排
```

所以收集 CDN 域必须抽「集数最多的那几部」，不能只抽最新的。
**只测首片 = 只验证了 1/9 的路。**

### 6. 直连失败 ≠ 源死

```
直连失败 ≠ 源死
直连失败 + 代理失败 ≠ 源死
直连失败 + 代理失败，但 API 走代理 / 播放走直连各测一次都通
  → geo_blocked_playable（需分流，不是死）
```

### 7. 排序：分段单调，不是全局单调

```
tvbox-all.json 正确结构：
[0, 55)   普通段：playable → playable_warn
[55, 97)  成人段：playable → playable_warn
```

**这不是全局单调**（普通段末尾是 warn，成人段开头是 playable），
验证时要按段检查，不要拿全局单调去判。

---

## 六、定时任务（本机，北京时间）

现行只有三条豆包侧定时任务（下表「段一/段二」时代的 6 条已于 2026-12-23 停用）：

| 任务 | 时间 | 内容 |
|---|---|---|
| 豆包数据清理 | 每日 03:20 | 只删可再生内容（旧日志 / 安装包 / 缓存），不动业务数据 |
| CJK 上游跟版 | 每日 04:00 | 巡检 4 个爬虫包上游漂移，有改动并入本地并推送；退出码 0 无变更 / 2 已推 / 3 错误 |
| v2 主链全链巡检 | 每日 05:00 | 抓源 → 判活 → 三档 → 推送；only 全绿才自动推，否则只落本地档 |

另有「红果短剧」项目的独立任务（每日 06:10）：红果上游跟踪 + 7 个 py 接口源巡检，
产物在 `sources/`，与本文三档互不相干。

> 旧表（段一增量 00:30 / 段一全量 周日 00:00 / 段二出版 03:00 / 双网络对照 04:00 /
> 跟踪补偿 05:00 / 周度细测 周日 06:00）已作废，别再按它排查"任务没跑"。

---

## 七、输出接口（远程订阅地址）

```
普通档（推荐）  https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json
全部档         https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-all.json
成人档         https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-adult.json
```

jsDelivr 加速（国内 raw 常被拦）：
```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
```

---

## 八、踩过的坑（别重犯）

### 1. 正则写死一种格式，其它写法静默漏掉

同一天踩了 4 次：

```
[输出]  vs 输出：          →  批量改 67 个脚本
[输出]（无空格）           →  export_final.py 漏掉
新写的 9 个脚本用旧格式    →  批量替换在它们之前
[ 1/52] 方括号带空格       →  PROGRESS_RE 匹配不上，误报 progress_broken
```

**对策：宽进严出。** 匹配时尽量宽松（多认几种写法），判定时再严格。

### 2. 模块级 open 会在 import 时清空日志

```python
# 错：任何脚本 import 这个模块都会清空日志文件
logf = open(LOG, "w", encoding="utf-8")

# 对：延迟到 main() 里打开
logf = None
def open_log():
    global logf
    if logf is None:
        logf = open(LOG, "w", encoding="utf-8")
```

### 3. 别用根路径测 CDN 通不通

CDN 根路径一律 404/403，必须用**真实 m3u8 URL** 测。

实测三个域根路径都不通但真实 m3u8 是 200：
```
jimaoys92.com / tyyszywvod2.com / svip.ryiplay18.com
```

### 4. PowerShell `*>` 重定向写 UTF-16 LE

读日志必须先嗅探 BOM：
```python
raw = open(p, "rb").read()
if raw[:2] == b"\xff\xfe":
    text = raw.decode("utf-16-le")
```

### 5. `DOMAIN-SUFFIX` 按点分段比对

```
DOMAIN-SUFFIX,tyyszywvod.com   ✗ 不匹配 tyyszywvod2.com
```

所以家族域名要逐条写 + 一条 `DOMAIN-KEYWORD` 兜底。

### 6. 占位源会混在数据里

`api-a.example.com` / `api-b.example.com` 这种来自上游的占位条目，
名字带「示例源A（替换为你的自有源后再启用）」，必须清理，别让它进配置。

### 7. 「ok=True」不代表能用

`ok` 只证明接口活着，`items=0` 说明它没有内容。
状态里应该加 `no_play_url` 标记，别让它们混在可用里充数。

---

## 九、文档索引

| 文件 | 内容 |
|---|---|
| `README.md` | 用户视角：订阅地址、可用性、筛源方法 |
| `HANDOFF.md` | 本文件，开发者交接 |
| `LINKS.md` | 外部源链接索引 |
| `TIMING.md` | 各阶段耗时统计 |
| `tools/README.md` | 工具脚本说明 |
| `状态枚举.md` | 源状态 6 类判据 |
| `sources/README.md` | 红果短剧 + 7 个 py 接口源每日巡检清单（另一条链，每日 06:10）|

---

## 十、常用命令

```powershell
$py = "E:\AI数据\DeepSeekHarnessData\dot-dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
Push-Location "E:\AI数据\豆包工作目录\项目工作目录\tvbox接口"

# 段一（增量）
& $py "scripts\stage_verify.py"

# 段一（全量，约 2 小时）
$env:STAGE_MODE = "full"
& $py "scripts\stage_verify.py"
Remove-Item Env:STAGE_MODE

# 段二（零网络，几秒）
& $py "scripts\stage_publish.py"

# 配置校验（6 项）
& $py "scripts\validate_config.py"

# 任务健康
& $py "scripts\task_health.py"

# 推送到仓库
& $py "scripts\push_tiers.py"

Pop-Location
```
