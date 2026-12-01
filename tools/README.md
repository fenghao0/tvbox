# 独立工具

这里的脚本**不参与每日主流程**，是按需手动运行的诊断/测量工具。
主流程的脚本在 `scripts/`，两者的定位不同。

---

## `tvbox_probe.py` —— 独立链路探针

**用途**：测一份 TVBox 配置里各源的真实可用性与起播速度，产出 CSV + 精简配置 + HTML 报告。

与 `scripts/probe_sources.py` 的区别：

| 维度 | `tools/tvbox_probe.py` | `scripts/probe_sources.py` |
|---|---|---|
| 定位 | 一次性测量工具 | 每日跟踪主流程 |
| 输入 | 任意配置（本地路径或 URL） | 仓库内聚合清单 |
| 输出 | CSV / slim / HTML 报告 | 仓库产物（分档配置） |
| 线路 | 每源抽 3 条 | 轮换测一半源，每源 1 条 |
| 持续播放 | ✅ `--play` | ❌（仓库用 `scripts/playback_sample.py` 抽样做） |
| 档位阈值 | A/B/C/C-/E/D 六档 | A~D 四档（按失败层级） |

**用法**：
```bash
python tools/tvbox_probe.py <配置.json|URL> \
  --out 结果.csv --workers 5 --lines 3 --recheck \
  --slim 精简配置.json --report 报告.html
```

需要真实播放速度时追加：
```bash
  --play 12 --play-tier A,B --play-warmup 3 --play-gap 3
```

**四个关键参数**（实测踩过的坑）：

| 参数 | 说明 |
|---|---|
| 带浏览器 UA | 不带会被大量源站 403，误判为失效 |
| 强制 IPv4 | 部分 Cloudflare 前置站走 IPv6 连接失败，但域名端口其实正常 |
| 并发 ≤ 8 | 超过会因源站限流成片抛「连接失败」，全是误判 |
| 每源 3 条线路 | 只抽 1 条会把「偶尔能播」误判成「可播」 |

**起播速度 ≠ 播放速度**：首片只读 3MB，测到的是瞬时峰值（实测某源首片 51 Mbps，
连续播只有 1.3 Mbps，虚高约 40 倍）。判断能否顺畅看完要看 `--play` 的
`avg_kbps` / `min_kbps` / `stalls`。

---

## `misa_log_parse.py` —— MisaTV 日志解析

**用途**：解析 MisaTV 的日志文件，提取搜索/播放的真实记录。

MisaTV 是 Flutter 应用，播放内核在 GUI 进程内，命令行无法直接调用。
但它**每次搜索、每次播放都会写日志**，播放器实测的结论全在日志里。

日志路径（按你的实际安装位置找）：
```
D:\Program Files\MisaTV\userdata\logs\app-YYYY-MM-DD.log
G:\Program Files\MisaTV\userdata\logs\app-YYYY-MM-DD.log
```
脚本会自动在用户目录里搜索，找不到可用 `--log` 显式指定。

**用法**：
```bash
python tools/misa_log_parse.py --after "2026-12-01 20:06" \
  --config tvbox-ok-latest.json --outdir misa_实测
```

**产物**：

| 文件 | 内容 |
|---|---|
| `misa_search.csv` | 全源搜索体检：命中数、耗时、失败分类（network/sourceBroken/unknown） |
| `misa_play.csv` | 每次播放的 resolve/initialize 耗时与失败原文 |
| `misa_home.csv` | 首页加载延迟 |

**日志能给而脚本给不了的**：

| 结论 | 日志依据 |
|---|---|
| 真实起播耗时 | `initialize=Nms`（播放器自己报的，含本地 relay 拉流） |
| 失败归因分类 | `network` / `sourceBroken` / `unknown` + error 原文 |
| 全源一次扫描 | 一次搜索 = 91 行结果，十几秒搞定，不占带宽 |

**四个坑**：

1. 日志里的 `key` 与配置的 `key` 不是一套，**必须按源名归一化匹配**（去空格、去 emoji）
2. `缓存 空 0ms` 不是失败，是缓存没命中
3. **没有留下日志的源 ≠ 坏源**（超时的可能一行都没写）
4. `证书校验失败` 多为本地代理导致，**不是源的问题**

---

## 两者如何配合

```
tools/tvbox_probe.py   测「源能不能播」        —— 脚本侧，批量
tools/misa_log_parse.py 测「播放器实测的结果」   —— 真实播放器侧，取样校准
```

用 MisaTV 日志的结果去校准脚本判定的误判率，比只看脚本数字可靠。
