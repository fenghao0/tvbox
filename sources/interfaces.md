# 本地接口清单（红果短剧 + 7 个 py 源）

> 来源：**冯浩（GitHub 账号 fenghao0）**｜外部 7 个 py 接口源出自作者本地接口档 `使用接口新` 目录（原始出处，非本项目生成），本项目内落在 `23_多源巡检\py\` 并按日实测维护；红果短剧源码来自 DSH「红果短剧档案」整体移植后由本机维护

> 由豆包侧「红果短剧」项目 23_多源巡检 维护 ｜ 最近更新 2027-01-01 17:11:23（北京时间）

每个分项都能单独取：文件本体在 `sources/local/` 下，直接下载对应 `.py` 放进影视壳的 Python 源目录即可；下表最后几列是当日实测能力，判定为 ⚠️/❌ 的先别用。**「详情」列是抽测第一条内容的集数**（不是全站总量），`不适用` 表示该源没有这个入口（如红果短剧没有首页/分类），`-` 表示当日没测到。

**仓库文件名规则**：文件名只跟「源身份」绑定、不带版本号；版本与内容指纹看「MD5」列，改动只覆盖同名文件（git 保留历史），要靠名字变化来绕壳缓存时按下面「接入方式」一节做。

| # | 接口 | 文件 | MD5 | 站点 | 判定 | 首页 | 分类 | 搜索 | 详情 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 红果短剧 v2027.01.01.2 | `sources/local/红果短剧.py` | 7e101e2b | 红果短剧官方 | ✅ | 不适用 | 不适用 | 17 季 | 575 集 |
| 2 | Auete影视 | `sources/local/Auete影视.py` | 71468ddb | https://www.au1080.top | ✅ | 43条 | 20条 | 20条 | 24集 |
| 3 | TVB云播2改 | `sources/local/TVB云播2改.py` | 55623559 | https://fjcgs.cc | ✅ | 36条 | 36条 | 30条 | 1集 |
| 4 | fjcgs_tvb | `sources/local/fjcgs_tvb.py` | d3b8f610 | https://fjcgs.cc | ✅ | 36条 | 36条 | 30条 | 1集 |
| 5 | 彩虹影视 | `sources/local/彩虹影视.py` | e4b76530 | https://u.gslock.com | ✅ | 37条 | 20条 | 20条 | 21集 |
| 6 | 看看鸭 | `sources/local/看看鸭.py` | 77663b18 | https://www.kankanya.me | ✅ | 69条 | 39条 | 16条 | 10集 |
| 7 | 茉莉 | `sources/local/茉莉.py` | 85ea3686 | http://103.236.72.182:3688 | ✅ | 30条 | 30条 | 20条 | 1集 |
| 8 | 面朝大海_优化版 | `sources/local/面朝大海_优化版.py` | 5e6793f8 | https://dmxq22.com | ✅ | 48条 | 30条 | 12条 | 24集 |

## 直接下载链接（每项单取，已挂 `?v=<MD5 前 8 位>`）

> `?v=` 是给壳看的：壳的远程 py 缓存 key 是 `md5(URL)`，内容一变 `v` 就变，壳会重新下载，不会命中旧副本。中文文件名已 URL 编码，可直接粘进壳。

- **1. 红果短剧 v2027.01.01.2**（MD5 7e101e2b）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E7%BA%A2%E6%9E%9C%E7%9F%AD%E5%89%A7.py?v=7e101e2b`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E7%BA%A2%E6%9E%9C%E7%9F%AD%E5%89%A7.py?v=7e101e2b`
- **2. Auete影视**（MD5 71468ddb）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/Auete%E5%BD%B1%E8%A7%86.py?v=71468ddb`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/Auete%E5%BD%B1%E8%A7%86.py?v=71468ddb`
- **3. TVB云播2改**（MD5 55623559）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/TVB%E4%BA%91%E6%92%AD2%E6%94%B9.py?v=55623559`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/TVB%E4%BA%91%E6%92%AD2%E6%94%B9.py?v=55623559`
- **4. fjcgs_tvb**（MD5 d3b8f610）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/fjcgs_tvb.py?v=d3b8f610`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/fjcgs_tvb.py?v=d3b8f610`
- **5. 彩虹影视**（MD5 e4b76530）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E5%BD%A9%E8%99%B9%E5%BD%B1%E8%A7%86.py?v=e4b76530`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E5%BD%A9%E8%99%B9%E5%BD%B1%E8%A7%86.py?v=e4b76530`
- **6. 看看鸭**（MD5 77663b18）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E7%9C%8B%E7%9C%8B%E9%B8%AD.py?v=77663b18`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E7%9C%8B%E7%9C%8B%E9%B8%AD.py?v=77663b18`
- **7. 茉莉**（MD5 85ea3686）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E8%8C%89%E8%8E%89.py?v=85ea3686`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E8%8C%89%E8%8E%89.py?v=85ea3686`
- **8. 面朝大海_优化版**（MD5 5e6793f8）
  - 快通道：`https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/sources/local/%E9%9D%A2%E6%9C%9D%E5%A4%A7%E6%B5%B7_%E4%BC%98%E5%8C%96%E7%89%88.py?v=5e6793f8`
  - 实时通道：`https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/sources/local/%E9%9D%A2%E6%9C%9D%E5%A4%A7%E6%B5%B7_%E4%BC%98%E5%8C%96%E7%89%88.py?v=5e6793f8`

> 直连可用 GitHub 的设备也可用 `https://raw.githubusercontent.com/fenghao0/tvbox/main/<上面的路径>`。


## 用法

1. 下载 `sources/local/<源名>.py`，放进壳的 Python 源目录（FongMi 影视 / TVBox 的 py 源目录）。
2. 部分源依赖 `Crypto`（pycryptodome）、`pyquery`；缺依赖时壳会报 import 错，装上即可。
3. 源名里的括号与空格保持原样（壳按文件名做模块缓存，改名等于换一个新源；本仓库已把带空格/副本序号的清掉）。
4. 红果短剧是整份源码（约 425 KB），手机副本与它 MD5 相同，改个文件名即可绕过壳的模块缓存。

## 接入方式（防壳用旧缓存）

- **file:// 本地接入（推荐）**：站点 `key` 与落地文件名带 `MD5 前 8 位`，如 `py_红果短剧_<md5>` / `红果短剧_<md5>.py`；内容变了 key 就变，壳会当成新站点，不会命中旧缓存。
- **http 直链接入**：壳的远程 py 缓存 key 是 `md5(URL)`，URL 不变就一直用缓存副本；所以内容更新后要给 URL 挂 `?v=<MD5 前 8 位>`（缓存 key 随之变化），不必改文件名。另外本机实测直连仓库 raw 域名不稳（TLS 握手超时/连接被重置），建议走自己的域名或 file://。
- **只换同名文件**：壳按 size/mtime 能察觉变化，但进程内已 import 的模块要重启壳才彻底换。

## 各源当前状态说明

- **1. 红果短剧 v2027.01.01.2** — ✅ 正常 ｜ 搜索 17 季、验活 encv / 1080x1920 / 5 档 / 0.49s、手机副本 ✅ 一致、回滚点 24 个
- **2. Auete影视** — ✅ 正常 ｜ 无异常
- **3. TVB云播2改** — ✅ 正常 ｜ 无异常
- **4. fjcgs_tvb** — ✅ 正常 ｜ 无异常
- **5. 彩虹影视** — ✅ 正常 ｜ 域名已从硬编码改为候选池探活（init 时逐个试 /api/type/get_list，首个能解出数据的胜出）；运营方换域名时，把新域名加到源文件顶部 HOSTS 最前面即可，或在壳里给该源配 ext 为 {"host": "https://新域名"} 临时覆盖，逻辑不用改
- **6. 看看鸭** — ✅ 正常 ｜ 无异常
- **7. 茉莉** — ✅ 正常 ｜ 无异常
- **8. 面朝大海_优化版** — ✅ 正常 ｜ 无异常
