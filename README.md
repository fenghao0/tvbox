# tvbox-jk　影视壳源深度跟踪

**深挖外部可跟踪源并验活**，不再只镜像单一上游。

与 [fenghao0/tvbox](https://github.com/fenghao0/tvbox) 的分工：

| 仓库 | 职责 | 频率 |
|---|---|---|
| `fenghao0/tvbox` | 镜像 `zknjjjx/tvbox` + 验活，走 GitHub Actions | 每天 05:30 |
| **`tvbox-jk`（本仓库）** | **聚合多个外部仓库的源，去重后验活**，走本机定时 | 每天 4 次 |

## 跟踪来源

来源清单在 [`manifests/sources.json`](manifests/sources.json)，当前 41 个来源，覆盖 9 个仓库：

| 仓库 | 贡献源数 | 说明 |
|---|---|---|
| fenghao0/tvbox | 92 | 现有主源（zknjjjx 镜像） |
| franksun1211/TVBOX | 73 | 多份 txt/json 配置 |
| xiongjian83/TvBox | 59 | `19.json` 直连最多 |
| cluntop/tvbox | 30 | |
| mcp2016/TVBox | 27 | backup 目录多份线路 |
| Lightconer/tvbox-ysc-config | 26 | 含 4K 专用配置 |
| dlgt7/TVbox-interface | 18 | 几乎全直连 |
| qist/tvbox | 15 | |
| niubihu1/tvbox | 12 | |

**新增一个来源**：在 `manifests/sources.json` 的 `sources` 数组里追加 `{repo, branch, path}` 即可，下一轮自动生效。

## 产物

| 文件 | 说明 |
|---|---|
| `config/tvbox-ok.json` | **验活版**，可直接填影视壳「配置地址」 |
| `config/tvbox-all.json` | 全量版（352 个源，含未验活的） |
| `config/status.json` | 机器可读快照：每源历史可用率、连续失败、层级诊断、4K 标记 |
| `config/multi-repos.json` | 收集到的**多仓地址**（784 个），供支持仓库切换的壳使用 |
| `LINKS.md` | 人读报告 |

## 接口地址

```
https://cdn.jsdelivr.net/gh/fenghao0/tvbox-jk@main/config/tvbox-ok.json
```

## 验活口径

请求 `?ac=list`，能解析出 CMS JSON（含 `list`/`class`）或 XML（含 `list` 节点）才算通过。

失败按**层级**记录，而不是笼统的「连接失败」：

| 层级 | 典型原因 |
|---|---|
| `TLS` | `TLS_EOF`（反爬/GFW）、`TLS_RESET`、证书错误 |
| `TCP` | 超时、端口拒连、网络不可达 |
| `DNS` | 域名解析失败 |
| `HTTP` | 403 / 404 / 502 / 523 |
| `CONTENT` | 返回 HTML 拦截页、非法 XML |

## 4K 内容检测

对验活通过的源，翻一次分类找 4K 相关类（`4K`/`2160`/`UHD`/`HDR`，**排除宽泛的「高清」**），
再拉该类确认是否真有内容。能区分「有 4K 分类但一条内容都没有」的空壳源。

> 注意：这是**内容可得性**，不是解码验证实际分辨率。

## 请求量控制

- 同一 API 只测一次（大小写、尾斜杠归一化去重）
- **同域名串行**，间隔 0.5~1.0s 抖动
- 自适应超时：首次 10s，超时类失败放宽到 25s 重试
- 8MB 响应上限

## 运行

```bash
python scripts/aggregate_sources.py   # 1) 聚合外部源
python scripts/probe_sources.py       # 2) 验活
python scripts/push_to_github.py      # 3) 推送产物
# 或一条命令：
python scripts/run_track.py
```

## 免责

源均为第三方影视采集站，内容版权归原站，仅供个人技术研究与自用，请勿传播或商用。
上游清单含标注/判定为成人的源，本项目**不额外过滤**（`status.json` 里以 `adult` 字段标记），
如需过滤请在客户端侧处理。
