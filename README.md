# TVBox 源跟踪（fenghao0/tvbox）

> 本仓库**不运行任何自动化任务**，只存放产物。
> 所有采集、验活、检测均由一台机器（下称「探测机」）在**每天凌晨 1:00** 执行后推送。

## 文档索引

| 文件 | 用途 |
|---|---|
| 本文件 | 工作流程、时间线、接口地址、判定口径 |
| [`经验记录.md`](经验记录.md) | 15 条实测经验，每条带数据支撑 |
| [`资料归档.md`](资料归档.md) | 脚本、产物、外部资料的完整索引 |
| [`TIMING.md`](TIMING.md) | 环节耗时统计（自动生成） |

---

## 一、时间线

| 时间 | 动作 | 位置 |
|---|---|---|
| **每天 01:00** | 主任务：拉取上游 → 聚合 → 轮换验活 → 播放抽样 → 双网络对照 → 推送产物 | 探测机 |
| 01:00–01:05 | 产物推送到本仓库 | GitHub |
| **每天 02:30** | 境外检测：从美国机房探测接口层 + 播放层 | GitHub Actions |
| **每天 03:00** | 双网络对照补跑：下载境外数据 + 重算双层对照（过期时自愈触发） | 探测机 |
| **每天 04:00** | 补偿检查：机器休眠错过主任务时补跑 | 探测机 |
| **每周日 06:00** | 周度全量细测：3 条线路 + 六档分档 | 探测机 |
| 随时 | 远程拉取接口地址使用 | 用户 |

**GitHub Actions 只有一个 workflow 在跑，且只写 `config/offshore-status.json` 和
`config/offshore-playback.json`**，不碰其它产物，不会与探测机抢写文件。

---

## 二、完整工作流程

```
┌─ 探测机 每天 01:00 ────────────────────────────────────────┐
│                                                            │
│  ① 刷新来源清单  refresh_sources.py                        │
│     · 并发查询各来源文件的最后提交时间                     │
│     · 超过 90 天未更新的自动剔除（4K 类放宽到 180 天）      │
│     · 连续 3 轮拉取失败的来源也自动剔除                     │
│     · 同仓库里若有更新的同类文件，自动补入                  │
│                                                            │
│  ② 聚合外部源    aggregate_sources.py                      │
│     · 并发下载 51 个来源文件（8 线程）                     │
│     · 只取 type=1 的直连 CMS 源                            │
│     · 剔除本机/内网地址（对他人无效）                      │
│     · 按域名+路径归一化去重 → 约 252 个源                  │
│                                                            │
│  ③ 轮换验活      probe_sources.py                          │
│     · 按域名聚类后均衡分成 A/B 两组                        │
│     · 每轮只测其中一组（约一半），24 小时覆盖全量两遍      │
│     · 未测组沿用上一轮结论                                 │
│     · 同域名串行 + 间隔；不同域名并发（上限 32）            │
│     · 每源请求 ?ac=list，同时记录响应字节数与耗时          │
│     · 首片读码率 kb_s 只作参考，不参与排序（测的是接口非视频）│
│     · 失败按层级归类：DNS/TCP/TLS/HTTP/CONTENT             │
│     · 连续失败 ≥3 轮且历史成功率 <30% 才剔除该源           │
│     · 生成 play-rank.json：合并本机/豆包/境外播放判定        │
│                                                            │
│  ④ 分档输出                                                │
│     · 普通源 → config/tvbox-ok-normal.json                 │
│     · 其他档 → config/tvbox-ok-adult.json                  │
│     · 合并档 → config/tvbox-ok.json                        │
│     · 排序：普通源在前 → 播放判定（流畅>偶卡>卡顿>未知）     │
│                                                            │
│  ⑤ 播放抽样 + 分辨率检测  playback_probe.py                 │
│     · 每天按价值抽 12 个源：待确认/未覆盖/已能播             │
│     · 三关探测并发 5（详情→m3u8→首片），内容过魔数校验      │
│     · 对通过三关的源串行拉流 8 秒（并发会抢带宽导致读数失真）│
│     · 丢前 3 秒预热；判定四档（流畅/偶卡/卡顿/不能播）       │
│     · PB_PLAYS 控制每源测几条片源：1=快（默认）3=取最差      │
│     · 门槛按分辨率短边（1000+→2500/700+→1200/400+→600/其他800）│
│     · 同时读 m3u8 的 RESOLUTION 标签，写 resolution-map.json│
│                                                            │
│  ⑥ spider 观测  observe_spiders.py                         │
│     · 只读 MisaTV 日志（零请求），观测 type=3 源状态         │
│                                                            │
│  ⑦ 双网络对照    dual_network.py                           │
│     · 合并境外出口的接口层 + 播放层结果                     │
│     · 双层四类对照；境外数据超 8 小时会告警                 │
│                                                            │
│  ⑧ 推送产物      push_to_github.py                         │
│     · 一次 Trees API 拿全目录树，只推内容有变化的文件       │
│     · 可用数比上轮跌超 30% 时跳过推送（保护）               │
│                                                            │
│  ⑨ 接口一致性    check_endpoints.py                        │
│     · 检查 raw 与各 CDN 节点返回的站点数是否与本地一致     │
│     · 不一致时写入告警（CDN 缓存滞后）                     │
│                                                            │
│  ⑩ 耗时统计      stage_timing.py                           │
│     · 记录每个环节耗时，写 TIMING.md                       │
│                                                            │
│  ⑨ 耗时统计      stage_timing.py                          │
│     · 记录每个环节耗时，写 config/stage-timing.json        │
│     · 生成 TIMING.md（近 7/30 轮中位、失败率、趋势）        │
│                                                            │
└────────────────────────────────────────────────────────────┘
                          ↓
                  用户远程拉取接口
```

---

## 三、接口地址

**普通源**（日常使用）
```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-normal.json
```

**合并版**
```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json
```

**全量版**（含未通过验活的源，供排查）
```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-all.json
```

> raw 地址在部分地区不稳定，可改用：
> `https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok-normal.json`
> 注意 CDN 有数小时缓存延迟，可能拿到旧版本，急用时在地址后加 `?t=时间戳`。

---

## 四、产物说明

| 文件 | 说明 | 更新频率 |
|---|---|---|
| `config/tvbox-ok-normal.json` | 验活通过的普通源，按活跃度排序 | 每天 |
| `config/tvbox-ok.json` | 验活版合并档 | 每天 |
| `config/tvbox-ok-adult.json` | 另一类源单独存放，内容性质不同，此处不展开 | 每天 |
| `config/tvbox-all.json` | 全量清单（含未验活的） | 每天 |
| `config/status.json` | 机器可读快照：历史可用率、失败层级、内容量、4K 标记 | 每天 |
| `config/multi-repos.json` | 收集到的多仓地址 | 随聚合更新 |
| `config/offshore-status.json` | 境外出口对照结果 | 随对照更新 |
| `LINKS.md` | 人读报告：本轮可用清单、失败原因、与上轮对比 | 每天 |

---

## 五、判定口径

### 验活

请求 `?ac=list`，能解析出 CMS JSON（含 `list`/`class`）或 XML（含 `list` 节点）才算通过。

失败按**层级**记录，不笼统写「连接失败」：

| 层级 | 典型原因 |
|---|---|
| `TLS` | 握手被中断、证书链不完整 |
| `TCP` | 超时、端口拒连、网络不可达 |
| `DNS` | 域名解析失败 |
| `HTTP` | 403 / 404 / 502 / 523 |
| `CONTENT` | 返回 HTML 拦截页、非法 XML |

> **重要**：证书类失败多为探测机本地代理或系统时间导致，**不代表源本身不可用**。
> 判断某源是否真失效，应看日志里的失败原文，而不是只看「连接失败」四个字。

### 排序

```
普通源在前 → 播放判定（流畅 > 偶卡 > 卡顿 > 未知）
          → 本轮可用优先 → 历史可用率高优先
          → 连续失败少 → 响应快 → 内容多
```

**播放判定来自 `config/play-rank.json`，按优先级合并三处数据：**

| 优先级 | 数据源 | 覆盖 |
|---|---|---|
| 1 | 本机 `playback-sample.json` | 每日累积，最可信 |
| 2 | 豆包 `probe_play.csv` | 90 源，上午低峰实测 |
| 3 | 境外 `offshore-playback.json` | 全量，境外视角 |

**为什么不用 `kb_s` 排序**：它测的是列表接口的传输速率，与视频能否流畅播放无关。
实测中接口最快的「★百度资源」播放质量未知，而流畅源可能被排在后面。现在播放数据优先。

不常见的源单独成档，排在后面，不与普通源混排。

---

## 六、请求量控制

| 手段 | 说明 |
|---|---|
| 去重 | 同一 API 只测一次（大小写、尾斜杠归一化） |
| 同域名串行 | 同一域名同一时刻只有 1 个请求 |
| 间隔抖动 | 同域名两次请求间隔 0.5~1.0s |
| **轮级轮换** | 每轮只测一半，24 小时覆盖全量两遍 |
| 自适应超时 | 首次 10s，超时类失败放宽到 25s 重试 |
| 响应上限 | 单次最大 8MB |

单轮约 60~80 秒，流量约 1MB。

---

## 七、上游来源

来源清单在 [`manifests/sources.json`](manifests/sources.json)，当前 51 个配置文件，覆盖 15 个有贡献的仓库（共 31 个仓库记录，其余为待观察）：

| 仓库 | 配置文件 | 贡献源数 |
|---|---|---|
| zknjjjx/tvbox | 2 | 68 |
| cluntop/tvbox | 3 | 34 |
| huye0128/tvbox-subscription | 1 | 33 |
| Lightconer/tvbox-ysc-config | 7 | 26 |
| islikai/tvbox-aggregator | 1 | 19 |
| qist/tvbox | 5 | 17 |
| jiahua151526-maker/tvbox | 3 | 13 |
| looomix/TVbox-Configs | 1 | 12 |
| niubihu1/tvbox | 3 | 12 |
| TAO-2026-beep/iptv-hub | 1 | 8 |
| Inliang/tvbox | 1 | 4 |
| 其余 4 个仓库 | 各 1 | 共 6 |

更早加入的仓库因文件长期未更新或连续拉取失败，已被自动剔除（记录在 `manifests/sources.json` 的 `retired` 字段，当前 25 条）。

**新增来源**：在 `sources` 数组追加 `{repo, branch, path}` 即可，下一轮自动生效。
也可运行 `python scripts/discover_repos.py --apply` 自动发现活跃仓库（受配额限制）。

---

## 八、维护

```bash
# 一条命令跑完整流程（探测机上每天自动执行）
python scripts/run_track.py

# 或分步
python scripts/refresh_sources.py     # 刷新来源清单
python scripts/aggregate_sources.py   # 聚合外部源
python scripts/probe_sources.py       # 验活
python scripts/dual_network.py        # 双网络对照
python scripts/check_endpoints.py     # 接口一致性检查
python scripts/push_to_github.py      # 推送产物
```

**手动跑全量验活**（跳过轮换）：

```bash
ROTATE=0 python scripts/probe_sources.py
```

---

## 九、分档说明

按源的内容性质分成多档，各自独立成文件：

- **常规档**：`tvbox-ok-normal.json`
- **其他档**：内容性质不同的源单独存放，不混入常规档

分类规则集中在 `scripts/probe_sources.py` 的关键字表里，两档互不重叠，合计等于合并档。

**分开的原因**：不同性质的源在片库内容、码率分布、判定标准上差异较大，混排会导致排序失真，也不便于按需取用。

---

## 十、已知限制

| 限制 | 说明 |
|---|---|
| 只测接口，不测播放 | `?ac=list` 通过 ≠ 能播放，详情页和分片可能已失效 |
| 轮换模式有滞后 | 每源最坏 12 小时才被发现失效 |
| 单网络视角 | 结果反映探测机的网络环境，换网络会不同 |
| CDN 缓存延迟 | 镜像节点可能返回旧版本，以 raw 为准 |
| 播放抽样只覆盖 12/252 | 每日轮换抽样，不是全量判定 |
| 双网络对照滞后 1 小时 | 本机 03:00 补跑，用的是 Actions 当日 02:30 的数据 |

---

## 十一、规模配额

跟踪规模有硬上限，避免失控：

| 项 | 上限 | 说明 |
|---|---|---|
| 来源配置文件 | 60 个 | 超过就不再新增 |
| 聚合源 | 300 个 | 超过就不再纳入新源 |
| 扩大触发线 | 可用源 < 110 | 高于这个值不扩大 |
| 单次扩大批量 | 5 个 | 一次最多新增 5 个来源 |

当前状态写在 `manifests/quota.json`，检查方式：

```bash
python scripts/source_quota.py          # 查看配额与是否允许扩大
python scripts/source_quota.py --check  # 仅判断（退出码 0=允许）
```

**扩大是触发式的**：只有当可用源掉到 110 以下才允许自动发现新仓库。
两个扩大工具（`discover_repos.py` / `expand_sources.py`）启动时都会先检查配额，
不满足条件直接拒绝执行。

---

## 十二、耗时统计

每个环节的耗时都会记录，产出两个文件：

| 文件 | 内容 |
|---|---|
| `config/stage-timing.json` | 明细，保留最近 200 轮 |
| `TIMING.md` | 人读统计：近 7/30 轮中位/最小/最大、失败率、总时长趋势 |

```bash
python scripts/stage_timing.py           # 看统计
python scripts/stage_timing.py --render  # 重新生成 TIMING.md
```

**时间均为北京时间（UTC+8）。**

当前一轮约 2~6 分钟，主要耗时在播放抽样（约 80~160 秒）、推送（约 60~90 秒）、验活（约 30~60 秒）。
历史最低 170 秒，最高 645 秒（受任务并发影响）。详见 [`TIMING.md`](TIMING.md)。

---

## 十三、源剔除规则

三层判定，各有依据：

| 层 | 判据 | 阈值 |
|---|---|---|
| **来源文件** | 最后提交时间 | > 90 天（4K 类 180 天） |
| **来源文件** | 连续拉取失败 | ≥ 3 轮 |
| **单个源** | 连续失败 + 历史成功率 | streak ≥ 3 且 ok_rate < 30% |

被剔除的来源进 `manifests/sources.json` 的 `retired` 字段（保留 200 条）。

**注意**：证书校验失败多为本地代理或系统时间导致，不代表源本身不可用。
判断某源是否真失效，应看日志里的失败原文。

---

## 免责

源均为第三方采集站，内容版权归原站，仅供个人技术研究与自用，请勿传播或商用。
上游清单包含各类来源，本仓库不做内容审核，使用前请自行确认合规性。
