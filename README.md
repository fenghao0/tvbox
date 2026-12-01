# TVBox 源跟踪（fenghao0/tvbox）

> 本仓库**不运行任何自动化任务**，只存放产物。
> 所有采集、验活、检测均由一台机器（下称「探测机」）在**每天凌晨 1:00** 执行后推送。

---

## 一、时间线

| 时间 | 动作 | 位置 |
|---|---|---|
| **每天 01:00** | 拉取上游清单 → 聚合 → 轮换验活（含接口测速）→ 双网络对照 → 接口一致性检查 → 推送产物 | 探测机 |
| 01:05 左右 | 产物推送到本仓库 | GitHub |
| 随时 | 远程拉取接口地址使用 | 用户 |

**GitHub Actions 已全部停用**，仓库不参与任何计算，不会与探测机抢写文件。

---

## 二、完整工作流程

```
┌─ 探测机 每天 01:00 ────────────────────────────────────────┐
│                                                            │
│  ① 刷新来源清单  refresh_sources.py                        │
│     · 检查 manifests/sources.json 里每个文件的最后提交时间  │
│     · 超过 90 天未更新的自动剔除（4K 类放宽到 180 天）      │
│     · 同仓库里若有更新的同类文件，自动补入                  │
│                                                            │
│  ② 聚合外部源    aggregate_sources.py                      │
│     · 按清单拉取 22 个配置文件                             │
│     · 只取 type=1 的直连 CMS 源                            │
│     · 剔除本机/内网地址（对他人无效）                      │
│     · 按域名+路径归一化去重 → 约 182 个源                  │
│                                                            │
│  ③ 轮换验活      probe_sources.py                          │
│     · 按域名聚类后均衡分成 A/B 两组                        │
│     · 每轮只测其中一组（约一半），24 小时覆盖全量两遍      │
│     · 未测组沿用上一轮结论                                 │
│     · 每源请求 ?ac=list，同域名串行 + 间隔抖动              │
│     · 同时记录响应字节数与耗时（零成本接口测速）           │
│     · 失败按层级归类：DNS/TCP/TLS/HTTP/CONTENT             │
│                                                            │
│  ④ 分档输出                                                │
│     · 普通源 → config/tvbox-ok-normal.json                 │
│     · 其他档 → config/tvbox-ok-adult.json                  │
│     · 合并档 → config/tvbox-ok.json                        │
│                                                            │
│  ⑤ 双网络对照    dual_network.py                           │
│     · 合并境外出口的探测结果（如有）                       │
│     · 区分「两边都通 / 仅本地通 / 仅境外通 / 都不通」      │
│                                                            │
│  ⑥ 接口一致性    check_endpoints.py                        │
│     · 检查 raw 与各 CDN 节点返回的站点数是否与本地一致     │
│     · 不一致时写入告警（CDN 缓存滞后）                     │
│                                                            │
│  ⑦ 推送产物      push_to_github.py                         │
│     · 只推内容有变化的文件                                 │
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
普通源在前 → 本轮可用优先 → 历史可用率高优先
→ 连续失败少优先 → 有效速率高优先 → 响应快优先
```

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

来源清单在 [`manifests/sources.json`](manifests/sources.json)，当前 22 个配置文件，覆盖 5 个活跃仓库：

| 仓库 | 配置文件 | 贡献源数 |
|---|---|---|
| fenghao0/tvbox | 2 | 93 |
| cluntop/tvbox | 3 | 34 |
| Lightconer/tvbox-ysc-config | 7 | 26 |
| qist/tvbox | 5 | 17 |
| niubihu1/tvbox | 3 | 12 |

更早加入的若干仓库因文件长期未更新，已被自动剔除（记录在 `manifests/sources.json` 的 `retired` 字段）。

**新增来源**：在 `sources` 数组追加 `{repo, branch, path}` 即可，下一轮自动生效。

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

---

## 免责

源均为第三方采集站，内容版权归原站，仅供个人技术研究与自用，请勿传播或商用。
上游清单包含各类来源，本仓库不做内容审核，使用前请自行确认合规性。
