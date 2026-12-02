# 新会话交接文档

> 生成时间：2026-12-02 17:00（北京）
> 用途：在本对话结束后于新会话继续工作。**先读完这份再动手。**

---

## 一、一句话说明项目

从多个上游 GitHub 仓库聚合影视壳（TVBox 类）采集源，在**本机**验活 + 测播放速度，
产出多档配置并推送到 `fenghao0/tvbox`，供远程订阅使用。

**不是** GitHub Actions 自动跑，**是本机定时任务**跑（01:00 等，见第五节）。

---

## 二、环境与路径（必须准确）

| 项 | 值 |
|---|---|
| 项目目录 | `E:\AI数据\DeepSeekHarnessWorkspace\tvbox` |
| Python | `E:\AI数据\DeepSeekHarnessData\dot-dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe` |
| Token | `E:\AI数据\DeepSeekHarnessWorkspace\.secrets\github-token.txt`（repo+workflow+actions 权限） |
| 仓库 | `fenghao0/tvbox`（分支 `main`） |
| 旧仓库 | `fenghao0/tvbox-jk` 已 **ARCHIVED**，不要再用 |

**注意**：跑脚本必须用上面的绝对路径 Python，系统 `python` 可能不是同一个。
`run_track.py` 内部用 `cwd=ROOT` 启动子进程，所以从任意目录调用都行。

### 关键参数实测值（2026-12-02 核实）

| 变量 | 值 | 位置 |
|---|---|---|
| `PROBE_HOST_DELAY` | **0.3** 秒 | probe_sources |
| `PROBE_TIMEOUT` / `_MAX` | 10 / 25 秒 | probe_sources |
| `PROBE_RETRIES` | 1 | probe_sources |
| `DROP_STREAK` | 3 | probe_sources |
| `DROP_MAX_OKRATE` | 0.3 | probe_sources |
| `GRACE_MIN_OKRATE` | **0.5** | probe_sources |
| `PB_PLAYS` | **2** | playback_probe |
| `PB_SAMPLE_N` | 12 | playback_probe |
| `PB_PLAY_SECONDS` | 8 | playback_probe |
| `PB_GAP` | 2 | playback_probe |
| `PB_WARMUP` | 3 | playback_probe |
| `PB_PROBE_WORKERS` | 5 | playback_probe |

> ⚠️ `probe_sources.py` 里另有一个 `HOST_DELAY = 1.0`（同 CDN 请求间隔），
> 与上面的 `PROBE_HOST_DELAY` 是**两个不同变量**，别搞混。

---

## 三、当前数据状态（2026-12-02 17:00）

```
聚合源总数      254
验活通过        137 (53.9%)
兜底保留         47   ← 网络失败但 ok_rate≥0.5，保留观察
受限(limited)    16   ← 主机应答但拿不到可用列表（反爬页）
失败            54

失败分层：TCP 39 / TLS 29 / DNS 26 / CONTENT 17 / HTTP 5 / NET 1
```

### 各输出档

| 文件 | 源数 | 说明 |
|---|---|---|
| `config/tvbox-ok-normal.json` | **83** | **纯流畅源（推荐日常用）** |
| `config/tvbox-ok-degraded.json` | **21** | 卡顿源（偶卡/卡顿/卡） |
| `config/tvbox-ok-adult.json` | 32 | 另一类源（不过滤，`group` 加`·降级`标记） |
| `config/tvbox-ok.json` | 136 | 合并版 |
| `config/tvbox-all.json` | 254 | 全量聚合（未验活） |

### 播放判定数据

`config/play-rank.json`：**111 条**（本机 43 + 豆包 87 + 境外 27，去重后）

```
流畅 48 / 可播 6 / 偶卡 19 / 卡 28 / 卡顿 10
```

覆盖率 **111/254 = 44%**，其余源无播放数据（按规则保留在普通档）。

---

## 四、代码架构

### 主流程 `scripts/run_track.py`（10 个环节）

```
① refresh_sources.py    刷新上游清单（GitHub API 查提交时间）
② aggregate_sources.py  下载 51 个来源文件，抽 type=1 源，去重
③ build_play_rank.py    合并播放判定 → config/play-rank.json
④ probe_sources.py      ★验活（重网络，约 430 秒）+ 排序 + 分档
⑤ dual_network.py       双网络对照（纯本地计算）
⑥ observe_spiders.py    读 MisaTV 日志（零请求）
⑦ playback_probe.py     ★播放抽样（网络，约 100 秒）
⑧ export_formats.py     转 6 种客户端格式（纯本地）
⑨ push_to_github.py     推送（GitHub API）
⑩ check_endpoints.py    查 CDN 节点一致性
```

### 关键脚本职责

| 脚本 | 关键参数 | 注意事项 |
|---|---|---|
| `probe_sources.py` | `ROTATE=0` 全量 / 默认轮换；`HOST_DELAY=0.3`；`DROP_STREAK=3`；`GRACE_MIN_OKRATE=0.5` | **最大文件（67KB+）**，改动需谨慎 |
| `playback_probe.py` | `PB_SAMPLE_N=12`、`PB_PLAYS=2`、`PB_PLAY_SECONDS=8`、`PB_GAP=2`、`PB_PROBE_WORKERS=5` | 判定四档，门槛按**短边** |
| `build_play_rank.py` | 优先级：本机 > 豆包 > 境外 | 豆包数据只有 name，按名字归一化匹配 |
| `export_formats.py` | 输出到 `config/sub/` | 6 种格式，见下 |

### 判定口径（重要，别改错）

**验活四态**：

| effective | 含义 |
|---|---|
| `available` | 实测通过 |
| `grace_kept` | 临时/网络失败但历史 ok_rate≥0.5 |
| `limited` | 主机应答但拿不到可用列表（HTML/INVALID_JSON/NO_PLAYABLE/单次404等） |
| `failed` | 明确拒绝或反复失败 |

**播放四档**（阈值按分辨率短边 `min(w,h)`）：

| 判定 | 条件 |
|---|---|
| 流畅 | `min_kbps ≥ 门槛` 且 `stalls ≤ 3` |
| 偶卡 | `min_kbps ≥ 门槛×0.6` 且 `stalls ≤ 5` |
| 卡顿 | 其余 |
| 不能播 | 三关未过 |

门槛：`≥1000→2500 / ≥700→1200 / ≥400→600 / 其他→800`
（无分辨率时用 **800**，这是与豆包数据校准后的结论）

**判定契约**：网络层失败（DNS/TCP/TLS）**永不判源死亡**。只有 HTTP 404/410
或「连续多轮失败且 ok_rate<0.3」才真正剔除。

---

## 五、定时任务（本机，北京时间）

**已核实：5 个任务全部 active。**

| 时间 | 任务 | 脚本/命令 | 任务 ID |
|---|---|---|---|
| **01:00** | 主流程 | `python scripts/run_track.py` | `schedule-191f2e6` |
| **02:30** | 境外检测（接口+播放） | GitHub Actions `dual-network.yml` | — |
| **03:00** | 双网络补跑 | `python scripts/catchup.py --dual-refresh` | `schedule-6067048` |
| **04:00** | 补偿检查 | `python scripts/catchup.py --check` | `schedule-1df8f2d` |
| **周日 06:00** | 周度全量细测 | `python scripts/weekly_probe.py` | `schedule-363ce88` |

任务配置存在 `E:\AI数据\DeepSeekHarnessData\dot-dsh\storages\schedule.json`，
结构是 `tables.tasks.<id>.record.{title,rrule,prompt}`。

**GitHub Actions 只有一个 workflow**（`dual-network.yml`），只写两个文件：
`config/offshore-status.json`、`config/offshore-playback.json`，不与本机抢写其他产物。

---

## 六、输出接口（远程订阅地址）

```
纯流畅（推荐）  https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-normal.json
卡顿备用        https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-degraded.json
合并版          https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json
全量            https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-all.json
```

### 6 种客户端格式（`config/sub/`）

| 文件 | 用途 |
|---|---|
| `tvbox.txt` | 多仓 TVBox |
| `list.json` | LibreTV / OuonnkiTV |
| `sources.txt` | 纯文本「名称\|API」 |
| `moontv.json` | MoonTV / LunaTV / KatelyaTV |
| `healthy.json` | 机器可读（含延迟/播放判定/分辨率） |
| `mirrors.json` | 4 个镜像地址（国内 raw 常被拦） |

---

## 七、⏳ 待决定的方案（**新会话第一件事**）

### 用户在问的：改成「两段式」流程

**用户设想**：集中时间测活+测播放，然后其他脚本读资料判断输出，不要随时检测，防止限流。

**现状问题**：
- `probe_sources` 430 秒 + `playback_probe` 102 秒 = **532/558 秒都在发网络请求**
- 播放只测 12 个/轮（覆盖率 44%），是**碎片化检测**
- 加了多形态变体后，`probe_sources` 每源最多 3 次请求 = **最多 762 次/轮**

**我提了三个方案，用户还没选**：

| 方案 | 内容 | 检测时长 | 播放覆盖率 |
|---|---|---|---|
| **A** | 全量测播放 | 70 分钟 | 100% |
| **B（推荐）** | 验活全量 + 播放测一半 | 40 分钟 | 50% |
| **C** | 验活全量 + 播放测 1/4 | 25 分钟 | 25% |

**两段式结构**：
```
段一：集中检测（含 refresh/aggregate/验活/播放）→ 产出 verified-YYYYMMDD.json
段二：纯本地产出（排序/分档/导出/推送）→ 零网络，随时可跑
```

**限流防护措施（待实施）**：
1. 域名间并发 32 → 8
2. 每源间隔 0.3s → 0.5s
3. 多形态变体只对「首个形态失败」的源启用（762 → 约 400 次）

**新会话应该**：先问用户选 A/B/C，再实施。

---

## 八、其他待办（优先级低）

| 项 | 状态 |
|---|---|
| 播放覆盖率 44% | 靠每日抽样慢慢涨，或按上面方案集中测一次解决 |
| `PB_PLAYS=2` 是否限流 | 已分析：不担心，实际只增约 4 次请求 |
| `tvbox.txt`/`list.json` 用 raw 直链 | 国内可能打不开，可考虑改镜像优先 |
| 30 个普通档源无播放数据 | 抽样会轮换覆盖 |

---

## 九、踩过的坑（别重犯）

| 坑 | 说明 |
|---|---|
| **相对路径** | `OUT_DIR="config"` 是相对路径，从 `scripts/` 下跑会找不到文件。已加 `OUT_DIR_ABS` |
| **自定义字段** | 配置里不能加 `degraded` 之类字段，部分壳严格校验会整份加载失败。用 `group` 后缀 |
| **jsDelivr 缓存** | `@main` 会滞后数小时，**raw 才是准的** |
| **视频号识别** | 源名常带前缀噪音（`[120ms\|apple]`），去重前要清洗 |
| **豆包数据匹配** | 豆包 CSV 只有 `name` 没有 `api`，必须按名字归一化匹配 |
| **GitHub API 限流** | 5000/小时，做审计时容易打满，等 1 小时恢复 |
| **DELETE 请求 404** | `urllib.parse.quote()` 会把 `?ref=main` 的 `?` 也转义，要分开处理 |

---

## 十、文档索引

| 文件 | 内容 |
|---|---|
| `README.md` | 完整工作流程、时间线、判定口径、接口说明 |
| `经验记录.md` | 17 条实测结论（判定标准、排序、TLS、限流等） |
| `资料归档.md` | 脚本/产物/上游来源索引 |
| `LINKS.md` | 每轮自动生成的人读报告（可用清单、失败原因） |
| `TIMING.md` | 环节耗时统计 |
| `data/doubao-20261202/` | 豆包两批实测数据（严谨档 + 三播法），用于校准 |

---

## 十一、常用命令

```powershell
$root = "E:\AI数据\DeepSeekHarnessWorkspace\tvbox"
$py = "E:\AI数据\DeepSeekHarnessData\dot-dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"

# 完整跑一轮（约 9 分钟）
cd $root; & $py scripts\run_track.py

# 只验活+分档（不推送不播放）
$env:ROTATE="0"; & $py scripts\probe_sources.py

# 只测播放
$env:PB_SAMPLE_N="12"; & $py scripts\playback_probe.py

# 只重新生成格式/推送
& $py scripts\export_formats.py
& $py scripts\push_to_github.py

# 审计 LINKS.md 与数据是否一致
& $py scripts\audit_links.py

# 检查配额
& $py scripts\source_quota.py
```

---

## 十二、新会话开场建议

**第一句可以直接问**：

> 继续 tvbox 项目。先读 `E:\AI数据\DeepSeekHarnessWorkspace\tvbox\HANDOFF.md`，
> 然后告诉我当前流程和待决定的两段式方案，等我选 A/B/C 再实施。

这样新会话能立刻接上，不用重新摸索。
