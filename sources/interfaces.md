# 本地接口清单（7 个 py 源）

> 由豆包侧「红果短剧」项目 23_多源巡检 维护 ｜ 最近更新 2027-01-01 14:16:38

源文件本体在 `sources/local/` 下，直接下载对应 `.py` 放进影视壳的 Python 源目录即可；下表最后两列是当日实测能力，判定为 ⚠️/❌ 的先别用。

| # | 接口 | 文件 | 站点 | 判定 | 首页 | 分类 | 搜索 | 详情 |
|---|---|---|---|---|---|---|---|---|
| 1 | Auete影视 | `sources/local/Auete影视.py` | https://www.au1080.top | ✅ | 45条 | 20条 | 20条 | 40集 |
| 2 | TVB云播2改 | `sources/local/TVB云播2改.py` | https://fjcgs.cc | ✅ | 36条 | 36条 | 30条 | 1491集 |
| 3 | fjcgs_tvb (1) | `sources/local/fjcgs_tvb (1).py` | https://fjcgs.cc | ✅ | 36条 | 36条 | 30条 | 1491集 |
| 4 | 彩虹影视 | `sources/local/彩虹影视.py` | https://u.gslock.com | ✅ | 37条 | 20条 | 20条 | 41集 |
| 5 | 看看鸭 | `sources/local/看看鸭.py` | https://www.kankanya.me | ✅ | 69条 | 39条 | 16条 | 64集 |
| 6 | 茉莉 | `sources/local/茉莉.py` | http://103.236.72.182:3688 | ✅ | 30条 | 30条 | 20条 | 1集 |
| 7 | 面朝大海_优化版 | `sources/local/面朝大海_优化版.py` | https://dmxq22.com | ✅ | 48条 | 30条 | 9条 | 323集 |

## 用法

1. 下载 `sources/local/<源名>.py`，放进壳的 Python 源目录（FongMi 影视 / TVBox 的 py 源目录）。
2. 部分源依赖 `Crypto`（pycryptodome）、`pyquery`；缺依赖时壳会报 import 错，装上即可。
3. 源名里的括号与空格保持原样（壳按文件名做模块缓存，改名等于换一个新源）。

## 各源当前状态说明

- **1. Auete影视** — ✅ 正常 ｜ 无异常
- **2. TVB云播2改** — ✅ 正常 ｜ 首页列表来自 homeVideoContent（36 条）
- **3. fjcgs_tvb (1)** — ✅ 正常 ｜ 首页列表来自 homeVideoContent（36 条）
- **4. 彩虹影视** — ✅ 正常 ｜ 域名已从硬编码改为候选池探活（init 时逐个试 /api/type/get_list，首个能解出数据的胜出）；运营方换域名时，把新域名加到源文件顶部 HOSTS 最前面即可，或在壳里给该源配 ext 为 {"host": "https://新域名"} 临时覆盖，逻辑不用改
- **5. 看看鸭** — ✅ 正常 ｜ 无异常
- **6. 茉莉** — ✅ 正常 ｜ 无异常
- **7. 面朝大海_优化版** — ✅ 正常 ｜ 无异常
