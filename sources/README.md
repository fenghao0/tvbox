# 红果短剧 + 多源接口 · 每日巡检

> 来源：**冯浩（GitHub 账号 fenghao0）**｜外部 7 个 py 接口源出自作者本地接口档 `使用接口新` 目录（原始出处，非本项目生成），本项目内落在 `23_多源巡检\py\` 并按日实测维护；红果短剧源码来自 DSH「红果短剧档案」整体移植后由本机维护

> 由豆包侧「红果短剧」项目 `24_每日任务` 每天自动跑一次（红果上游跟踪 + 7 个外部接口巡检），结果推到这里 ｜ 最近更新 2027-01-01 19:29:25（北京时间）

## 一、汇总入口（先看这个）

**合集（推荐）**：一条订阅一次拿到全部 8 个源（红果 + 7 个 py 站点），壳里只填这一个地址。

- 实时通道（始终最新，首次加载较慢 15~25 秒/个）：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/all-in-one.json`
- 快通道（加载快，有约 12 小时缓存延迟）：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/all-in-one-fast.json`

只要其中某一个源，见文末「四、可直接取用的链接」，每个都有独立地址。

> 本页只管 `sources/` 这一条链（红果短剧 + 7 个 py 接口源）。TVBox 直连源三档（普通 / 成人 / 全部 / 本地）与 CJK jar 站点包属于**主链**，链接见仓库根 `README.md`，与本页无关。


## 二、分项清单（要哪个单独取哪个）

| # | 分项 | 本地文件 | 仓库位置 | 判定 |
|---|---|---|---|---|
| 1 | 红果短剧 v2027.01.01.5 | `01_源码存档\红果短剧_v2027.01.01.5.py` | `sources/local/红果短剧.py` | ✅ |
| 2 | Auete影视 | `23_多源巡检\py\Auete影视.py` | `sources/local/Auete影视.py` | ✅ |
| 3 | TVB云播2改 | `23_多源巡检\py\TVB云播2改.py` | `sources/local/TVB云播2改.py` | ✅ |
| 4 | fjcgs_tvb | `23_多源巡检\py\fjcgs_tvb.py` | `sources/local/fjcgs_tvb.py` | ✅ |
| 5 | 彩虹影视 | `23_多源巡检\py\彩虹影视.py` | `sources/local/彩虹影视.py` | ✅ |
| 6 | 看看鸭 | `23_多源巡检\py\看看鸭.py` | `sources/local/看看鸭.py` | ✅ |
| 7 | 茉莉 | `23_多源巡检\py\茉莉.py` | `sources/local/茉莉.py` | ✅ |
| 8 | 面朝大海_优化版 | `23_多源巡检\py\面朝大海_优化版.py` | `sources/local/面朝大海_优化版.py` | ✅ |

> 红果分项 v2027.01.01.5：修复「某些机器详情只有 3 集」——真因在 DNS：部分环境（广告/统计拦截的 DNS）把播放设备注册域判成 NXDOMAIN，注册失败后详情只能退回官网 SEO 页（只 3~5 集）。现注册/详情入口先探测该域名，解析不通就用 DoH 取 IP 并在进程内改指，TLS 仍按原域名校验证书；DNS 正常的机器行为完全不变。7 条画质线 × 210 集全部可选集。（同版仍含 30 秒搜索超时修复与封面取值修复，FongMi 侧不受影响。）


共 7 个外部源：✅7 / ⚠️0 / ❌0 ｜ 巡检耗时 51.2s ｜ 红果 ✅ 正常

## 三、当日实测（外部源）

> 「详情」列是**抽测第一条内容的集数**（不是全站总量）；判 ❌ 的列表示该入口测不通。

| # | 源 | 判定 | 说明 | 首页 | 分类 | 搜索 | 详情 |
|---|---|---|---|---|---|---|---|
| 1 | Auete影视 | ✅ | 正常 | ✅ 44条 | ✅ 20条 | ✅ 20条 | ✅ 2集 |
| 2 | TVB云播2改 | ✅ | 正常 | ✅ 36条 | ✅ 36条 | ✅ 30条 | ✅ 1集 |
| 3 | fjcgs_tvb | ✅ | 正常 | ✅ 36条 | ✅ 36条 | ✅ 30条 | ✅ 1集 |
| 4 | 彩虹影视 | ✅ | 正常 | ✅ 37条 | ✅ 20条 | ✅ 20条 | ✅ 21集 |
| 5 | 看看鸭 | ✅ | 正常 | ✅ 69条 | ✅ 39条 | ✅ 16条 | ✅ 12集 |
| 6 | 茉莉 | ✅ | 正常 | ✅ 30条 | ✅ 30条 | ✅ 20条 | ✅ 1集 |
| 7 | 面朝大海_优化版 | ✅ | 正常 | ✅ 48条 | ✅ 30条 | ✅ 26条 | ✅ 35集 |

## 四、可直接取用的链接（分项单取）

> 两个通道内容一致：**快通道（jsDelivr）快但有几小时缓存延迟**，**实时通道（ghproxy）始终是最新但首次 15~25 秒**。中文文件名已做 URL 编码，TVBox / 影视壳可直接填。

- **1. 红果短剧 v2027.01.01.5**（MD5 b6e269cf）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E7%BA%A2%E6%9E%9C%E7%9F%AD%E5%89%A7.py?v=b6e269cf`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E7%BA%A2%E6%9E%9C%E7%9F%AD%E5%89%A7.py?v=b6e269cf`
- **2. Auete影视**（MD5 71468ddb）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/Auete%E5%BD%B1%E8%A7%86.py?v=71468ddb`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/Auete%E5%BD%B1%E8%A7%86.py?v=71468ddb`
- **3. TVB云播2改**（MD5 317e56f4）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/TVB%E4%BA%91%E6%92%AD2%E6%94%B9.py?v=317e56f4`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/TVB%E4%BA%91%E6%92%AD2%E6%94%B9.py?v=317e56f4`
- **4. fjcgs_tvb**（MD5 ebdc535f）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/fjcgs_tvb.py?v=ebdc535f`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/fjcgs_tvb.py?v=ebdc535f`
- **5. 彩虹影视**（MD5 ffc81256）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E5%BD%A9%E8%99%B9%E5%BD%B1%E8%A7%86.py?v=ffc81256`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E5%BD%A9%E8%99%B9%E5%BD%B1%E8%A7%86.py?v=ffc81256`
- **6. 看看鸭**（MD5 77663b18）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E7%9C%8B%E7%9C%8B%E9%B8%AD.py?v=77663b18`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E7%9C%8B%E7%9C%8B%E9%B8%AD.py?v=77663b18`
- **7. 茉莉**（MD5 85ea3686）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E8%8C%89%E8%8E%89.py?v=85ea3686`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E8%8C%89%E8%8E%89.py?v=85ea3686`
- **8. 面朝大海_优化版**（MD5 2668a541）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E9%9D%A2%E6%9C%9D%E5%A4%A7%E6%B5%B7_%E4%BC%98%E5%8C%96%E7%89%88.py?v=2668a541`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E9%9D%A2%E6%9C%9D%E5%A4%A7%E6%B5%B7_%E4%BC%98%E5%8C%96%E7%89%88.py?v=2668a541`

> 直连可用 GitHub 的设备也可用 `https://raw.githubusercontent.com/fenghao0/tvbox/main/<上面的路径>`。
> TVBox 三档订阅（普通/成人/全部）属于主链，链接见仓库根 `README.md`，与本节分项无关。


原始报告：`sources/status_2027-01-01.md` ｜ 机器可读：`sources/latest.json`
