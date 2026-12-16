# -*- coding: utf-8 -*-
"""CJK 包巡检（只读，不修改任何配置）

检查四件事：
  1. 上游配置是否还在、内容有没有变（sha1，逐条镜像各比各的）
  2. 上游 jar 是否还在、md5 有没有变（作者换版本）
  3. 仓库里托管的 jar 是否与基线一致（防传坏/被改）
  4. 三个入口（ghproxy / raw / jsDelivr）能不能取到 index.json

取数策略（2026-12-09 改）：
  * 每个地址先**直连**（壳的处境就是直连），直连失败才退到本机代理 127.0.0.1:7892；
  * 回来是 HTML 拦截页（而非预期 JSON/JPEG/ZIP）时判 BLOCKED，不算"内容变了"；
  * 同一家的多个镜像全部试一遍，但只和**自己那条 URL**的基线比
    （不同镜像格式不同：JSON / JPEG 封装 / BMP 封装，横向比会误报）。

产出 status.json + 人类可读摘要。退出码：0 正常 ｜ 2 有变化 ｜ 3 有错误。
只做 GET + 哈希，绝不写配置、绝不 commit。
"""
import hashlib
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                     # config/CJK
BASELINE = os.path.join(ROOT, "baseline.json")
STATUS = os.path.join(ROOT, "status.json")
UA = "okhttp/3.12.13"
TIMEOUT = 15
CURL = "curl.exe"
socket.setdefaulttimeout(15)
PROXY = "http://127.0.0.1:7892"
RAW = "https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK"
ENTRIES = {
    "ghproxy": "https://gh-proxy.com/https://raw.githubusercontent.com/fenghao0/tvbox/main/config/CJK/index.json",
    "raw": RAW + "/index.json",
    "jsdelivr": "https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/CJK/index.json",
}


def _ctx():
    c = ssl.create_default_context()
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    return c


OPENER_DIRECT = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ctx()))
OPENER_PROXY = urllib.request.build_opener(
    urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}),
    urllib.request.HTTPSHandler(context=_ctx()))


def _get(opener, url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with opener.open(req, timeout=timeout) as r:
        return r.read()


def looks_blocked(b):
    """HTML 拦截页 / 空体 / 极短体，一律不当作内容。

    注意：360 之类的 WAF 页会带 UTF-8 BOM，开头是 EF BB BF <!DOCTYPE，必须先去 BOM 再判。
    """
    if not b or len(b) < 200:
        return True
    head = b[:1024].replace(b"\xef\xbb\xbf", b"").lstrip().lower()
    return (head.startswith(b"<!doctype") or head.startswith(b"<html")
            or b"<title>" in head or b"<head>" in head)


def _curl(url, proxy, timeout):
    """用 curl 取（urllib 在本机会卡在 DNS/SSL 上，--connect-timeout 才守得住）"""
    fd, tmp = tempfile.mkstemp(prefix="cw_", dir=os.environ.get("TEMP", "."))
    os.close(fd)
    cmd = [CURL, "-sSL", "--max-time", str(timeout), "--connect-timeout", "6",
           "--max-redirs", "5",
           "-A", UA, "-o", tmp, "-w", "%{http_code}", url]
    if proxy:
        cmd[1:1] = ["-x", PROXY]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout + 10)
        code = r.stdout.decode("utf-8", "replace").strip()
        b = open(tmp, "rb").read() if os.path.exists(tmp) else b""
        if r.returncode != 0:          # 超时/中断：文件可能是半截，不能当成功
            code = "000"
            b = b""
    except Exception:                                          # noqa: BLE001
        code, b = "000", b""
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    return code, b


def fetch(url, timeout=TIMEOUT):
    """返回 (status, bytes, err, via)。status: OK / HTTP_404 / ERR:xxx / BLOCKED

    本机实测：GitHub / jsDelivr / ghproxy 直连必然卡死，先走代理；国内站先直连。
    """
    host = url.split("/")[2].lower()
    proxy_first = any(k in host for k in (
        "githubusercontent", "github.com", "jsdelivr", "ghproxy", "gh-proxy"))
    order = ((True, "proxy"), (False, "direct")) if proxy_first else \
            ((False, "direct"), (True, "proxy"))
    last = ("ERR:Unknown", b"", "")
    for attempt in range(2):                      # 国内 WAF 时好时坏，被拦了再试一次
        for use_proxy, via in order:
            code, b = _curl(url, use_proxy, timeout)
            if code == "200":
                if looks_blocked(b):
                    last = ("BLOCKED", b"", "拦截页/空体 %d B (%s)" % (len(b), via))
                    continue
                return "OK", b, "", via
            if code == "000":
                last = ("ERR:NoConnect", b"", "连不上 (%s)" % via)
            elif code == "404":
                last = ("HTTP_404", b"", "HTTP 404 (%s)" % via)
            else:
                last = ("HTTP_%s" % code, b"", "HTTP %s (%s)" % (code, via))
        if last[0] != "BLOCKED":
            break
        time.sleep(3)
    return last[0], last[1], last[2], "none"


def md5(b):
    return hashlib.md5(b).hexdigest()


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def main():
    base = json.load(open(BASELINE, encoding="utf-8"))
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    items, changes, errors = [], [], []

    for name, cfg in base["packages"].items():
        it = {"package": name, "sites_expected": cfg["sites"], "checks": []}

        # ---- 上游配置：所有镜像都试，每条只跟自己的基线比 ----
        good = []
        for u in cfg["upstreams"]:
            st, b, err, via = fetch(u)
            rec = {"what": "upstream", "url": u, "status": st, "via": via}
            if st == "OK":
                rec.update({"bytes": len(b), "sha1": sha1(b)})
                good.append(rec)
            else:
                rec["err"] = err
            it["checks"].append(rec)

        if not good:
            errors.append("%s 上游配置全部取不到" % name)
        else:
            it["upstream_used"] = good[0]["url"]
            per = cfg.get("upstream_sha1_map") or {}
            for g in good:
                # jsDelivr 天生慢一版，它"追平"原站会造成隔夜误报，只记录不计变化
                if "jsdelivr" in g["url"]:
                    g["note"] = "滞后镜像，只记录不计变化"
                    g["change"] = False
                    continue
                want = per.get(g["url"])
                g["change"] = bool(want and want != g["sha1"])
                if g["change"]:
                    changes.append("%s 上游 %s 内容变了（%s… → %s…）"
                                   % (name, g["url"].split("/")[2], want[:10], g["sha1"][:10]))

        # ---- 上游 jar ----
        got_jar = None
        for ju in cfg["jar_upstreams"]:
            st, b, err, via = fetch(ju, timeout=180)
            rec = {"what": "jar_upstream", "url": ju, "status": st, "via": via}
            if st == "OK":
                h = md5(b)
                rec.update({"bytes": len(b), "md5": h, "same_as_baseline": h == cfg["jar_md5"]})
                got_jar = rec
            else:
                rec["err"] = err
            it["checks"].append(rec)
            if got_jar:
                break
        if not got_jar:
            errors.append("%s 上游 jar 全部取不到" % name)
        elif not got_jar["same_as_baseline"]:
            changes.append("%s 上游 jar 换版本了（新 md5 %s…，基线 %s…）"
                           % (name, got_jar["md5"][:10], cfg["jar_md5"][:10]))

        # ---- 仓库里托管的 jar ----
        # 主镜像 gh-proxy.com 有 CDN 缓存，刚推完会读到旧版；主镜像失败/不一致时
        # 改用 raw 复核，若 raw 与基线一致即判 OK（缓存滞后，不算仓库坏）。
        repo_jar = "https://gh-proxy.com/%s/%s" % (RAW, cfg["jar_file"])
        st, b, err, via = fetch(repo_jar, timeout=180)
        if st != "OK":
            st2, b2, err2, via2 = fetch("%s/%s" % (RAW, cfg["jar_file"]), timeout=180)
            if st2 == "OK":
                st, b, err, via = st2, b2, err2, via2
        if st == "OK":
            h = md5(b)
            ok = h == cfg["jar_md5"]
            note = ""
            if not ok:
                st2, b2, _, via2 = fetch("%s/%s" % (RAW, cfg["jar_file"]), timeout=180)
                if st2 == "OK" and md5(b2) == cfg["jar_md5"]:
                    ok = True
                    note = "镜像缓存滞后（主镜像给 %s…，raw 给 %s…）" % (h[:10], md5(b2)[:10])
                    via = via2
                    b = b2
                    h = md5(b2)
            it["checks"].append({"what": "repo_jar", "status": "OK", "via": via,
                                 "bytes": len(b), "md5": h, "match": ok, "note": note})
            if not ok:
                errors.append("%s 仓库里的 jar 与基线 md5 不一致（可能传坏/被改）" % name)
        else:
            it["checks"].append({"what": "repo_jar", "url": repo_jar, "status": st,
                                 "via": via, "err": err})
            errors.append("%s 仓库 jar 取不到（%s）" % (name, st))

        items.append(it)

    # ---- 入口探活 ----
    ent = {}
    for k, u in ENTRIES.items():
        st, b, err, via = fetch(u)
        ent[k] = {"status": st, "bytes": len(b), "via": via, "err": err}
    if ent["ghproxy"]["status"] != "OK":
        errors.append("主入口 ghproxy 取不到 index.json")

    st, b, _, _ = fetch("https://cdn.jsdelivr.net/gh/fenghao0/tvbox@main/config/CJK/xiaosa.jar")
    ent["jsdelivr_jar"] = {"status": st, "bytes": len(b),
                           "note": "403 属预期（jsDelivr 不给 jar），入口不要用 jsDelivr"}

    overall = "error" if errors else ("change" if changes else "ok")
    out = {"generated_at": now, "overall": overall,
           "policy": "直连优先、失败退代理；HTML 拦截页判 BLOCKED 不计变化；逐条上游各比各的基线",
           "entries": ent, "changes": changes, "errors": errors, "packages": items}
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("== CJK 巡检 %s ==" % now)
    for it in items:
        ups = [c for c in it["checks"] if c["what"] == "upstream"]
        okn = sum(1 for c in ups if c["status"] == "OK")
        print("  %-7s 基线 %3d 站 ｜ 上游 %d/%d 可用 ｜ 判据 %s"
              % (it["package"], it["sites_expected"], okn, len(ups),
                 (it.get("upstream_used") or "-").split("/")[2]))
    print("  入口：" + "  ".join("%s=%s(%s)" % (k, v["status"], v.get("via", ""))
                                for k, v in ent.items()))
    for c in changes:
        print("  [变化] " + c)
    for e in errors:
        print("  [错误] " + e)
    print("  结论：%s（status.json 已更新）" % overall)
    return {"ok": 0, "change": 2, "error": 3}[overall]


if __name__ == "__main__":
    sys.exit(main())