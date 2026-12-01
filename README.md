# TVBox 源跟踪（fenghao0/tvbox）

聚合多个上游仓库的采集源，验活后生成可直接使用的配置。

> **架构**：产物由本机定时任务生成并推送，仓库只负责存放。
> GitHub Actions 中会改写产物的 workflow 已停用，避免互相覆盖。

## 接口地址

**普通源**（推荐日常使用）
```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-normal.json
```

**合并版**（普通 + 其他）
```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json
```

**全量版**（含未通过验活的源，供排查）
```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-all.json
```

> 另有一份 `config/tvbox-ok-adult.json` 单独存放另一类源，内容性质不同，
> 这里不展开说明，需要的自行查阅文件本身。
>
> raw 地址在各地区表现不一，连不上时可改用
> `https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/...`，
> 但 CDN 有数小时缓存延迟，可能拿到旧版本。

## 产物说明

| 文件 | 说明 |
|---|---|
| `config/tvbox-ok-normal.json` | 验活通过的**普通源**，按活跃度排序 |
| `config/tvbox-ok.json` | 验活版合并档 |
| `config/tvbox-all.json` | 全量清单（含未验活的） |
| `config/status.json` | 机器可读快照：每源历史可用率、失败层级、内容量、4K 标记 |
| `config/multi-repos.json` | 收集到的多仓地址，供支持仓库切换的客户端使用 |
| `LINKS.md` | 人读报告：本轮可用清单、失败原因、与上轮对比 |

## 排序规则

```
普通源在前 → 本轮可用优先 → 历史可用率高优先
→ 连续失败少优先 → 有效速率高优先 → 响应快优先
```

不常见的源单独成档，排在后面，不与普通源混排。

## 上游来源

来源清单在 [`manifests/sources.json`](manifests/sources.json)，当前 22 个配置文件，覆盖 5 个活跃仓库：

| 仓库 | 配置文件 | 贡献源数 |
|---|---|---|
| fenghao0/tvbox | 2 | 93 |
| cluntop/tvbox | 3 | 34 |
| Lightconer/tvbox-ysc-config | 7 | 26 |
| qist/tvbox | 5 | 17 |
| niubihu1/tvbox | 3 | 12 |

更早加入的若干仓库因文件长期未更新，已被自动剔除（记录在 `manifests/sources.json` 的 `retired` 字段里）。

**新增来源**：在 `sources` 数组追加 `{repo, branch, path}` 即可，下一轮自动生效。

## 验活口径

请求 `?ac=list`，能解析出 CMS JSON（含 `list`/`class`）或 XML（含 `list` 节点）才算通过。

失败按**层级**记录，不笼统写「连接失败」：

| 层级 | 典型原因 |
|---|---|
| `TLS` | 握手被中断、证书链不完整 |
| `TCP` | 超时、端口拒连、网络不可达 |
| `DNS` | 域名解析失败 |
| `HTTP` | 403 / 404 / 502 / 523 |
| `CONTENT` | 返回 HTML 拦截页、非法 XML |

> 说明：证书类失败多为本地代理或系统时间导致，不一定代表源不可用。

## 请求量控制

- 同一 API 只测一次（大小写、尾斜杠归一化）
- **同域名串行**，间隔 0.5~1.0s 抖动
- **轮级轮换**：每轮测一半，24 小时内覆盖全量两遍
- 自适应超时：首次 10s，超时类失败放宽到 25s 重试
- 单轮约 60~80 秒，流量约 1MB

## 4K 内容检测

对验活通过的源翻一次分类，找 4K 相关类（`4K`/`2160`/`UHD`/`HDR`），
再拉该类确认是否真有内容。可区分「有分类但空壳」的源。

> 这是**内容可得性**，不是解码验证实际分辨率。

## 运行

```bash
python scripts/run_track.py           # 一条命令跑完整流程
```

或分步：

```bash
python scripts/refresh_sources.py     # 1) 剔除陈旧来源、发现同仓库新文件
python scripts/aggregate_sources.py   # 2) 聚合外部源
python scripts/probe_sources.py       # 3) 验活
python scripts/dual_network.py        # 4) 双网络对照（可选）
python scripts/check_endpoints.py     # 5) 检查对外接口是否同步
python scripts/push_to_github.py      # 6) 推送产物
```

## 关于分层出档

按源的内容性质分成多档，各自独立成文件：

- 常规档：`tvbox-ok-normal.json`
- 其他档：内容性质不同的源单独存放，不混入常规档

分类由脚本统一判定，规则集中在 `scripts/probe_sources.py` 的关键字表里。
两档互不重叠，合计等于合并档。

**这样分开的原因**：不同性质的源在片库内容、码率分布、判定标准上都不一样，
混排会导致排序失真，也不便于按需取用。

## 免责

源均为第三方采集站，内容版权归原站，仅供个人技术研究与自用，请勿传播或商用。
上游清单包含各类来源，本项目不做内容审核，使用前请自行确认合规性。
