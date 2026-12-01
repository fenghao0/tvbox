# -*- coding: utf-8 -*-
"""TLS_EOF 根因对照实验。

对同一批 TLS_EOF 域名，分别尝试不同 TLS 配置，看哪种能握手成功：
  A. 默认配置（当前探测用的就是这个）
  B. 降低安全级别 / 放宽密码套件（兼容老旧服务器）
  C. 指定 TLS 1.2（排除 TLS 1.3 被干扰的可能）
  D. 带 SNI 但关闭证书校验（区分"证书问题"和"连接被断"）
  E. 不发送 SNI（部分干扰设备靠 SNI 做阻断）
  F. 换 ALPN（h2 / http/1.1 / 不声明）

结论用于判断：是服务器兼容性问题，还是网络层干扰。
"""
from __future__ import annotations

import json
import os
import socket
import ssl
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone

ROOT = r"E:\AI数据\DeepSeekHarnessWorkspace\tvbox-jk"
STATUS = os.path.join(ROOT, "config", "status.json")
OUT = os.path.join(ROOT, "config", "tls-diagnosis.json")
TIMEOUT = 12
SAMPLE = int(os.environ.get("SAMPLE", "20"))


def load_targets():
    with open(STATUS, encoding="utf-8-sig") as f:
        data = json.load(f)
    tls = [e for e in data["sites"] if not e["ok"] and e.get("layer") == "TLS"]
    return tls[:SAMPLE]


def make_ctx(variant):
    if variant == "A_default":
        return ssl.create_default_context()
    if variant == "B_relaxed":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        try:
            ctx.set_ciphers("DEFAULT@SECLEVEL=1")
        except ssl.SSLError:
            pass
        return ctx
    if variant == "C_tls12":
        ctx = ssl.create_default_context()
        try:
            ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        except AttributeError:
            pass
        return ctx
    if variant == "D_noverify":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    if variant == "E_nosni":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx          # server_hostname=None 时不发 SNI
    if variant == "F_alpn_h1":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.set_alpn_protocols(["http/1.1"])
        return ctx
    raise ValueError(variant)


VARIANTS = ["A_default", "B_relaxed", "C_tls12", "D_noverify", "E_nosni", "F_alpn_h1"]


def try_handshake(host, port, variant):
    """返回 (ok, detail, ms)。"""
    started = time.monotonic()
    sock = None
    try:
        sock = socket.create_connection((host, port), timeout=TIMEOUT)
        ctx = make_ctx(variant)
        sni = None if variant == "E_nosni" else host
        ssock = ctx.wrap_socket(sock, server_hostname=sni)
        ver = ssock.version()
        cipher = ssock.cipher()[0] if ssock.cipher() else "?"
        ssock.close()
        return True, "%s/%s" % (ver, cipher), int((time.monotonic() - started) * 1000)
    except Exception as error:  # noqa: BLE001
        return False, "%s: %s" % (type(error).__name__, str(error)[:70]), int((time.monotonic() - started) * 1000)
    finally:
        try:
            if sock:
                sock.close()
        except OSError:
            pass


def main():
    targets = load_targets()
    print("[样本] %d 个 TLS 失败域名，超时 %ds" % (len(targets), TIMEOUT))
    print()

    results = []
    tally = {v: 0 for v in VARIANTS}

    for entry in targets:
        api = entry["api"]
        parts = urllib.parse.urlsplit(api)
        host = parts.hostname
        port = parts.port or (443 if parts.scheme == "https" else 80)
        row = {"name": entry["name"], "api": api, "host": host,
               "status": entry["status"], "variants": {}}
        line = "%-30s %-16s " % (host[:30], entry["status"])
        for v in VARIANTS:
            ok, detail, ms = try_handshake(host, port, v)
            row["variants"][v] = {"ok": ok, "detail": detail, "ms": ms}
            if ok:
                tally[v] += 1
            line += ("✓" if ok else "✗")
        results.append(row)
        print(line)

    print()
    print("=== 各配置握手成功数（共 %d 个样本）===" % len(targets))
    for v in VARIANTS:
        print("  %-12s %2d / %d" % (v, tally[v], len(targets)))

    report = {
        "checked_at": datetime.now(timezone.utc).astimezone(
            timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M UTC+8"),
        "samples": len(targets),
        "success_by_variant": tally,
        "details": results,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print()
    print("[输出] %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
