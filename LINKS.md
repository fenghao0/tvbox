# TVBox 配置地址索引

> 最后更新：2026-12-05
> 本文件列出所有可用的订阅地址。详细说明见 `README.md`。

---

## 一、订阅地址（推荐用这三个）

### 普通档 —— 日常用这个

```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok.json
```
**25 条 · 无成人内容 · 全部实测可播**

### 全部档 —— 普通 + 成人

```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-all.json
```
**59 条 · 普通 25 在前 + 成人 34 在后**

### 成人档 —— 仅成人

```
https://raw.githubusercontent.com/fenghao0/tvbox/main/config/tvbox-ok-adult.json
```
**34 条 · 首片+中片已验证（MPEG-TS 0x47）**

---

## 二、国内访问加速

raw.githubusercontent.com 在国内经常被拦，可用 jsDelivr 镜像：

```
普通档  https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok.json
全部档  https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-all.json
成人档  https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/tvbox-ok-adult.json
```

> jsDelivr 有 CDN 缓存（十几分钟到几小时），刚推送的新版本可能还没生效。
> 要立刻拿到最新版，用 raw 地址并加随机参数绕过缓存：`?t=时间戳`

---

## 三、数据快照（给需要分析的人用）

| 文件 | 地址 | 内容 |
|---|---|---|
| 验活快照 | `https://raw.githubusercontent.com/fenghao0/tvbox/main/config/status.json` | 全部源的验活结果，含失败原因分层 |
| 播放排名 | `https://raw.githubusercontent.com/fenghao0/tvbox/main/config/play-rank.json` | 播放测速排名 |
| 热播统计 | `https://raw.githubusercontent.com/fenghao0/tvbox/main/config/hot-rank.json` | 热播剧统计 |
| 同库记录 | `https://raw.githubusercontent.com/fenghao0/tvbox/main/config/library-truth.json` | 同库去重记录 |
| 黑名单 | `https://raw.githubusercontent.com/fenghao0/tvbox/main/config/blacklist.json` | 已排除的源 |

---

## 四、上游源

本仓库聚合的源来自以下上游仓库，如需溯源可查：

```
cmstv.json    https://raw.githubusercontent.com/fenghao0/tvbox/main/cmstv.json
```

上游源的具体清单随每轮聚合更新，见 `config/status.json` 里每个条目的 `source` 字段。

---

## 五、口径说明（重要）

### 「可播」是怎么判的

**不是接口有返回就算可播，而是实际取播放地址验分片：**

```
取 vod_play_url 第一条线路的前几个分片
首片 512 字节取魔数，必须是 0x47（MPEG-TS 同步字节）
HTTP 必须 200 或 206
```

**为什么不用「HTTP 200」判**：有源站用 JPEG 图片伪装成 `.ts`，
返回 200 但播不出画面。

### 「可用」的数字范围

验活快照里的「可用」指**从本机网络出口**能否取到数据，
不代表源站在全球范围内可用。换网络环境数字会明显变化。

### 为什么本仓库只有直连源

配置里不放需要代理或分流规则的源——公开订阅是给别人用的，
别人的网络环境没有你的 Clash 规则。

需要代理的源（API 域名在境外可通、境内不通）和需要分流的源
（API 走代理 + CDN 走直连）都只保留在本地，不进公开仓库。
