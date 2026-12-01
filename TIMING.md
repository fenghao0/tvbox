# 环节耗时统计

> 本文件由 `scripts/run_track.py` 每轮自动更新，记录各环节执行时间。
> 明细数据在 `config/stage-timing.json`（保留最近 200 轮）。

## 最近一轮（2026-12-01 22:51:51）

| 环节 | 耗时 | 状态 |
|---|---|---|
| refresh_sources | 175.5s | ✅ |
| aggregate_sources | 121.1s | ✅ |
| probe_sources | 145.5s | ✅ |
| dual_network | 0.1s | ✅ |
| push_to_github | 189.1s | ✅ |
| check_endpoints | 18.5s | ✅ |
| **合计** | **649.8s** | |

## 近 7 轮 vs 近 30 轮

| 环节 | 7轮中位 | 30轮中位 | 最小 | 最大 | 失败率 |
|---|---|---|---|---|---|
| aggregate_sources | 121.1s | 121.1s | 121.1s | 121.1s | 0% |
| check_endpoints | 18.5s | 18.5s | 18.5s | 18.5s | 0% |
| dual_network | 0.1s | 0.1s | 0.1s | 0.1s | 0% |
| probe_sources | 148.2s | 148.2s | 145.5s | 150.9s | 0% |
| push_to_github | 189.1s | 189.1s | 189.1s | 189.1s | 0% |
| refresh_sources | 175.5s | 175.5s | 175.5s | 175.5s | 0% |
| **合计** | | **400.4s** | 151.0s | 649.8s | |

---

## 说明

- 耗时含子进程启动与网络等待，为本机实测值
- 轮换模式（每轮测一半源）耗时约为全量模式的一半
- 时间均为**北京时间（UTC+8）**
- 环节超时阈值为 600 秒（`refresh_sources` 为 300 秒）
