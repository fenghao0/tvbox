# -*- coding: utf-8 -*-
"""CJK 包巡检（只读，不修改任何配置）

检查四件事：
  1. 上游配置是否还在、内容有没有变（sha1）
  2. 上游 jar 是否还在、md5 有没有变（作者换版本）
  3. 仓库里托管的 jar 是否与原文件一致（防被篡改/传坏）
  4. 三个入口（ghproxy / raw / jsDelivr）能不能取到 index.json

产出 config/CJK/status.json，并打印人类可读摘要。
退出码：0 全部正常且无变化 ｜ 2 有变化（需人工决定是否跟） ｜ 3 有错误（取不到）
只做 GET + 哈希，绝不写配置、绝不 commit。
"""
import hashlib
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                     # config/CJK
BASELINE = os.path.join(ROOT, "baseline.json")
STATUS = os.path.join(ROOT, "status.json")
UA = "okhttp/3.12.13"
TIMEOUT = 30
RAW = "https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK"
ENTRIES = {
    "ghproxy": "https://ghproxy.net/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK/index.json",
    "raw": RAW + "/index.json",
    "jsdelivr": "https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/CJK/index.json",
}


def _opener():
    """有代理走代理（HTTPS_PROXY / HTTP_PROXY 环境变量），没有就直连"""
    px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or \
         os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy")
    if px:
        return urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": px, "https": px}))
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))


OPENER = _opener()


def fetch(url, timeout=TIMEOUT):
    """返回 (状态, 字节, 错误说明)；状态为 'OK' / 'HTTP_404' / 'ERR:xxx'"""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with OPENER.open(req, timeout=timeout) as r:
            return "OK", r.read(), ""
    except urllib.error.HTTPError as e:
        return "HTTP_%d" % e.code, b"", "HTTP %d" % e.code
    except Exception as e:                                    # noqa: BLE001
        return "ERR:%s" % type(e).__name__, b"", str(e)[:120]


def md5(b):
    return hashlib.md5(b).hexdigest()


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    base = json.load(open(BASELINE, encoding="utf-8"))
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    items, changes, errors = [], [], []

    # ---- 逐条订阅 ----
    for name, cfg in base["packages"].items():
        it = {"package": name, "sites_expected": cfg["sites"], "checks": []}

        # 上游配置：按顺序试，第一个 200 的作为基准
        up_ok = None
        for u in cfg["upstreams"]:
            st, b, err = fetch(u)
            if st == "OK":
                up_ok = {"url": u, "bytes": len(b), "sha1": sha1(b)}
                break
            it["checks"].append({"what": "upstream", "url": u, "status": st, "err": err})
        if up_ok:
            it["checks"].append({"what": "upstream", "status": "OK", **up_ok})
            if cfg.get("upstream_sha1_baseline") and up_ok["sha1"] != cfg["upstream_sha1_baseline"]:
                changes.append("%s 上游配置内容变了（sha1 %s…）" % (name, up_ok["sha1"][:10]))
        else:
            errors.append("%s 上游配置全部取不到" % name)

        # 上游 jar：md5 变了说明作者换版本
        for ju in cfg["jar_upstreams"]:
            st, b, err = fetch(ju, timeout=60)
            if st != "OK":
                it["checks"].append({"what": "jar_upstream", "url": ju, "status": st, "err": err})
                errors.append("%s 上游 jar 取不到（%s）" % (name, st))
                continue
            h = md5(b)
            same = h == cfg["jar_md5"]
            it["checks"].append({"what": "jar_upstream", "url": ju, "status": "OK",
                                 "bytes": len(b), "md5": h, "same_as_baseline": same})
            if not same:
                changes.append("%s 上游 jar 换版本了（新 md5 %s…，基线 %s…）"
                               % (name, h[:10], cfg["jar_md5"][:10]))
            break

        # 仓库里的 jar（走 ghproxy 取，验证分发链本身）
        repo_jar = "https://ghproxy.net/%s/%s" % (RAW, cfg["jar_file"])
        st, b, err = fetch(repo_jar, timeout=90)
        if st == "OK":
            h = md5(b)
            ok = h == cfg["jar_md5"]
            it["checks"].append({"what": "repo_jar", "status": "OK", "bytes": len(b),
                                 "md5": h, "match": ok})
            if not ok:
                errors.append("%s 仓库里的 jar 与基线 md5 不一致（可能传坏/被改）" % name)
        else:
            it["checks"].append({"what": "repo_jar", "url": repo_jar, "status": st, "err": err})
            errors.append("%s 仓库 jar 取不到（%s）" % (name, st))

        items.append(it)

    # ---- 入口探活 ----
    ent = {}
    for k, u in ENTRIES.items():
        st, b, err = fetch(u)
        ent[k] = {"status": st, "bytes": len(b), "err": err}
    if ent["ghproxy"]["status"] != "OK":
        errors.append("主入口 ghproxy 取不到 index.json")

    # jsDelivr 对 .jar 403 是已知情况，单独记一笔，不计错误
    st, b, _ = fetch("https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/CJK/xiaosa.jar")
    ent["jsdelivr_jar"] = {"status": st, "bytes": len(b),
                           "note": "403 属预期（jsDelivr 不给 jar），入口不要用 jsDelivr"}

    overall = "error" if errors else ("change" if changes else "ok")
    out = {"generated_at": now, "overall": overall, "entries": ent,
           "changes": changes, "errors": errors, "packages": items}
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("== CJK 巡检 %s ==" % now)
    for name, it in [(i["package"], i) for i in items]:
        print("  %-7s 基线 %3d 站点" % (name, it["sites_expected"]))
    print("  入口：" + "  ".join("%s=%s" % (k, v["status"]) for k, v in ent.items()))
    for c in changes:
        print("  [变化] " + c)
    for e in errors:
        print("  [错误] " + e)
    print("  结论：%s（status.json 已更新）" % overall)
    return {"ok": 0, "change": 2, "error": 3}[overall]


if __name__ == "__main__":
    sys.exit(main())