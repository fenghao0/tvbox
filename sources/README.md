# 红果短剧 + 多源接口 · 每日巡检

> 来源：**冯浩（GitHub 账号 fenghao0）**｜外部 7 个 py 接口源出自作者本地接口档 `使用接口新` 目录（原始出处，非本项目生成），本项目内落在 `23_多源巡检\py\` 并按日实测维护；红果短剧源码来自 DSH「红果短剧档案」整体移植后由本机维护

> 由豆包侧「红果短剧」项目 `24_每日任务` 每天自动跑一次（红果上游跟踪 + 7 个外部接口巡检），结果推到这里 ｜ 最近更新 2027-01-01 17:11:23（北京时间）

## 一、汇总入口（先看这个）

> 每个入口都有两条通道，内容一致：**快通道快但有几小时缓存延迟**，**实时通道始终最新但首次 15~25 秒**。直连 GitHub 的设备也可用 `https://raw.githubusercontent.com/fenghao0/tvbox/main/<路径>`。

| 类别 | 用途 | 快通道（jsDelivr） | 实时通道（ghproxy） |
|---|---|---|---|
| TVBox 普通档 | 无成人内容，日常观影 | `https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json` | `https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json` |
| TVBox 成人档 | 仅成人内容（已验证可播） | `https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok-adult.json` | `https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-adult.json` |
| TVBox 全部档 | 普通 + 成人，一次装齐 | `https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-all.json` | `https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-all.json` |
| TVBox 本地档 | 需代理/分流，仅本机可用 | `https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-local.json` | `https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-local.json` |
| CJK jar 站点包 | 299 条 type=3 站点，整套必须走 ghproxy | 不适用（jsDelivr 对 `.jar` 返回 403） | `https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK/index.json` |
| 8 个 py 分项 | 单取某一个接口源（红果 + 7 个） | 见本页「三、可直接取用的链接」 | 同左 |

> 三档与 CJK 的当前条数以 `config/*.json` 与仓库根 `README.md` 的订阅表为准（本页由巡检链生成，不重复写条数，避免两条链各写一份后对不上）。


## 二、分项清单（要哪个单独取哪个）

| # | 分项 | 本地文件 | 仓库位置 | 判定 |
|---|---|---|---|---|
| 1 | 红果短剧 v2027.01.01.1 | `01_源码存档\红果短剧_v2027.01.01.1.py` | `sources/local/红果短剧.py` | ✅ |
| 2 | Auete影视 | `23_多源巡检\py\Auete影视.py` | `sources/local/Auete影视.py` | ✅ |
| 3 | TVB云播2改 | `23_多源巡检\py\TVB云播2改.py` | `sources/local/TVB云播2改.py` | ✅ |
| 4 | fjcgs_tvb | `23_多源巡检\py\fjcgs_tvb.py` | `sources/local/fjcgs_tvb.py` | ✅ |
| 5 | 彩虹影视 | `23_多源巡检\py\彩虹影视.py` | `sources/local/彩虹影视.py` | ✅ |
| 6 | 看看鸭 | `23_多源巡检\py\看看鸭.py` | `sources/local/看看鸭.py` | ✅ |
| 7 | 茉莉 | `23_多源巡检\py\茉莉.py` | `sources/local/茉莉.py` | ✅ |
| 8 | 面朝大海_优化版 | `23_多源巡检\py\面朝大海_优化版.py` | `sources/local/面朝大海_优化版.py` | ✅ |

共 7 个外部源：✅7 / ⚠️0 / ❌0 ｜ 巡检耗时 45.1s ｜ 红果 ✅ 正常

## 四、当日实测（外部源）

> 「详情」列是**抽测第一条内容的集数**（不是全站总量）；判 ❌ 的列表示该入口测不通。

| # | 源 | 判定 | 说明 | 首页 | 分类 | 搜索 | 详情 |
|---|---|---|---|---|---|---|---|
| 1 | Auete影视 | ✅ | 正常 | ✅ 43条 | ✅ 20条 | ✅ 20条 | ✅ 24集 |
| 2 | TVB云播2改 | ✅ | 正常 | ✅ 36条 | ✅ 36条 | ✅ 30条 | ✅ 1集 |
| 3 | fjcgs_tvb | ✅ | 正常 | ✅ 36条 | ✅ 36条 | ✅ 30条 | ✅ 1集 |
| 4 | 彩虹影视 | ✅ | 正常 | ✅ 37条 | ✅ 20条 | ✅ 20条 | ✅ 21集 |
| 5 | 看看鸭 | ✅ | 正常 | ✅ 69条 | ✅ 39条 | ✅ 16条 | ✅ 10集 |
| 6 | 茉莉 | ✅ | 正常 | ✅ 30条 | ✅ 30条 | ✅ 20条 | ✅ 1集 |
| 7 | 面朝大海_优化版 | ✅ | 正常 | ✅ 48条 | ✅ 30条 | ✅ 12条 | ✅ 24集 |

## 三、可直接取用的链接（分项单取）

> 两个通道内容一致：**快通道（jsDelivr）快但有几小时缓存延迟**，**实时通道（ghproxy）始终是最新但首次 15~25 秒**。中文文件名已做 URL 编码，TVBox / 影视壳可直接填。

- **1. 红果短剧 v2027.01.01.1**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E7%BA%A2%E6%9E%9C%E7%9F%AD%E5%89%A7.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E7%BA%A2%E6%9E%9C%E7%9F%AD%E5%89%A7.py`
- **2. Auete影视**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/Auete%E5%BD%B1%E8%A7%86.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/Auete%E5%BD%B1%E8%A7%86.py`
- **3. TVB云播2改**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/TVB%E4%BA%91%E6%92%AD2%E6%94%B9.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/TVB%E4%BA%91%E6%92%AD2%E6%94%B9.py`
- **4. fjcgs_tvb**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/fjcgs_tvb.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/fjcgs_tvb.py`
- **5. 彩虹影视**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E5%BD%A9%E8%99%B9%E5%BD%B1%E8%A7%86.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E5%BD%A9%E8%99%B9%E5%BD%B1%E8%A7%86.py`
- **6. 看看鸭**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E7%9C%8B%E7%9C%8B%E9%B8%AD.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E7%9C%8B%E7%9C%8B%E9%B8%AD.py`
- **7. 茉莉**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E8%8C%89%E8%8E%89.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E8%8C%89%E8%8E%89.py`
- **8. 面朝大海_优化版**
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E9%9D%A2%E6%9C%9D%E5%A4%A7%E6%B5%B7_%E4%BC%98%E5%8C%96%E7%89%88.py`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E9%9D%A2%E6%9C%9D%E5%A4%A7%E6%B5%B7_%E4%BC%98%E5%8C%96%E7%89%88.py`

> 直连可用 GitHub 的设备也可用 `https://raw.githubusercontent.com/fenghao0/tvbox/main/<上面的路径>`。
> TVBox 三档订阅（普通/成人/全部）属于主链，链接见仓库根 `README.md`，与本节分项无关。


原始报告：`sources/status_2027-01-01.md` ｜ 机器可读：`sources/latest.json`
