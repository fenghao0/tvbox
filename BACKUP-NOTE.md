# 备份说明

备份时间：2026-12-01 21:44
备份来源：探测机 `E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk`

## 内容

| 目录 | 文件数 | 说明 |
|---|---|---|
| `scripts/` | 29 | 全部 Python 脚本（核心流程 + 诊断工具） |
| `manifests/` | 4 | 来源清单及刷新日志 |
| `workflows/` | 3 | 历史 GitHub Actions 定义（均已停用，仅存档） |
| `README.md` | 1 | 工作流程说明 |

## 脚本分类

### 核心流程（日常运行必需）

| 脚本 | 作用 |
|---|---|
| `run_track.py` | 总入口，串起下面六步 |
| `refresh_sources.py` | 刷新来源清单，剔除陈旧、发现新文件 |
| `aggregate_sources.py` | 聚合外部仓库的配置 |
| `probe_sources.py` | 验活 + 分档输出（核心，最大文件） |
| `dual_network.py` | 双网络对照 |
| `check_endpoints.py` | 对外接口一致性检查 |
| `push_to_github.py` | 推送产物 |
| `history.py` | 按天归档历史 |
| `cleanup_repo.py` | 仓库清理工具 |

### 播放链路检测

| 脚本 | 作用 |
|---|---|
| `playback_verify.py` | 内容魔数校验（m3u8/mp4/ts/flv/图片识别） |
| `check_playback.py` | 批量播放探测（含 Referer 重试） |
| `check_cms_playback.py` | CMS 源全量播放校验（IPv4 强制 + 多线路） |
| `sample_playback.py` | 播放链路抽样 |
| `calibrate_playback.py` | 用人工实测结果校准判定 |
| `test_playback_verify.py` | 魔数识别单元测试 |

### 诊断工具（一次性分析用）

| 脚本 | 作用 |
|---|---|
| `diagnose_tls.py` | TLS 失败根因分析（多种握手配置对比） |
| `diag_segment.py` | 分片内容诊断（识别加密 TS） |
| `check_quality.py` | 来源文件质量核查 |
| `probe_cdn_concentration.py` | 视频 CDN 域名集中度分析 |
| `measure_speedtest_cost.py` | 测速成本测算 |
| `sample_speed.py` | 单源测速采样 |
| `prepare_compare.py` | urllib vs 无头浏览器对比 |
| `test_classify.py` | 失败分类单元测试 |

### spider 生态（已停用）

| 脚本 | 作用 |
|---|---|
| `run_spider_track.py` | spider 跟踪总入口 |
| `scan_spiders.py` | 扫描上游 .py spider |
| `sample_py_spiders.py` | 下载并验活 spider |
| `playback_via_spider.py` | 走 spider 链路取播放地址 |
| `misatv_spider_check.py` | MisaTV 运行时验活 |

> 停用原因：49 个 .py spider 中只有 11 个能运行、4 个播放可达，
> 单次耗时 218 秒，收益不足以进日常流程。脚本保留供手动诊断。

### 历史遗留

| 脚本 | 状态 |
|---|---|
| `sync_upstream.py` | 旧的上游同步，已被 aggregate_sources 取代 |

## 恢复方法

```bash
# 把 scripts/ 和 manifests/ 拷回工作目录即可
cp -r scripts manifests /path/to/tvbox-jk/
```

## 注意

- `manifests/sources.json.bak` 是刷新前的旧版本，可删
- `workflows/` 里的三个 workflow 线上已停用，恢复时不要直接启用，
  它们会与本机流程抢写同一批文件
