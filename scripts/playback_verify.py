# -*- coding: utf-8 -*-
"""播放地址真实性校验（阶段 1+2）。

阶段 1：内容魔数校验
  之前只看 HTTP 200，导致「97 字节的跳转页」被判为可播放。
  现在按文件类型校验头部特征：
    m3u8  -> 必须以 #EXTM3U 开头
    mp4   -> 偏移 4 字节处含 'ftyp'
    ts    -> 首字节 0x47
    flv   -> 以 'FLV' 开头
    其他  -> 无效

阶段 2：parse=1 的二次解析
  spider 的 playerContent 返回 parse=1 时，url 是一个网页，
  需要解析出真实 m3u8。命令行无法调用 MisaTV 的解析器，
  因此这里做两手准备：
    a) 尝试从网页里正则提取 m3u8 直链
    b) 提取不到则标记 needs_resolve，不当成失败
"""
from __future__ import annotations

import re
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
      "Accept": "*/*", "Connection": "close"}

MIN_VIDEO_BYTES = 1024       # 小于这个不可能是有效视频
ENCRYPTED_TS_MIN = 256 * 1024  # 加密 TS 分片的体积下限（实测 1.2MB+）


def sniff(buf: bytes) -> str:
    """按文件头判断内容类型。返回 m3u8/mp4/ts/flv/html/other。"""
    if not buf:
        return "empty"
    head = buf[:2048]
    # m3u8：允许有 BOM 和前导空白
    text_head = head.lstrip(b"\xef\xbb\xbf \r\n\t")
    if text_head.startswith(b"#EXTM3U"):
        return "m3u8"
    # mp4：'ftyp' 在偏移 4
    if len(buf) >= 12 and buf[4:8] == b"ftyp":
        return "mp4"
    # ts 分片：首字节 0x47
    if buf[0] == 0x47:
        return "ts"
    # flv
    if buf[:3] == b"FLV":
        return "flv"
    # 图片（JPEG/PNG/WebP/GIF）—— 有些源的播放串指向封面图
    if buf[:3] == b"\xff\xd8\xff":
        return "image"
    if buf[:8] == b"\x89PNG\r\n\x1a\n":
        return "image"
    if buf[:4] == b"RIFF" and len(buf) > 12 and buf[8:12] == b"WEBP":
        return "image"
    if buf[:3] == b"GIF":
        return "image"
    # html
    low = head.lower().lstrip(b"\xef\xbb\xbf \r\n\t")
    if low.startswith((b"<!doctype", b"<html", b"<?xml", b"<head", b"<body")):
        return "html"
    if b"<html" in low[:512] or b"<!doctype" in low[:512]:
        return "html"
    return "other"


def extract_m3u8(html: str):
    """从网页里尝试提取 m3u8 直链（阶段 2 的兜底）。

    注意要处理三种形态：
      https://x.com/a.m3u8          完整地址
      //cdn.x.com/a.m3u8            协议相对地址（很常见）
      \\/\\/cdn.x.com\\/a.m3u8           JSON 转义过的协议相对地址
    """
    if not html:
        return None
    # 先把 JSON 里的 \/ 还原，避免正则被反斜杠干扰
    text = html.replace("\\/", "/")
    pats = [
        r'"url"\s*:\s*"((?:https?:)?//[^"]+\.m3u8[^"]*)"',
        r"url\s*:\s*'((?:https?:)?//[^']+\.m3u8[^']*)'",
        r'((?:https?:)?//[^\s"\'<>\\]+\.m3u8[^\s"\'<>\\]*)',
    ]
    for p in pats:
        m = re.search(p, text, re.I)
        if not m:
            continue
        u = m.group(1).strip()
        if u.startswith("//"):
            u = "https:" + u
        if u.startswith("http"):
            return u
    return None


def probe(url, headers=None, parse_flag=0, cap=256 * 1024, timeout=15):
    """校验一个播放地址。

    返回 dict:
      ok           是否通过（有效视频内容）
      kind         m3u8/mp4/ts/flv/html/other
      needs_resolve parse=1 且未能自动解析出 m3u8
      detail       人话说明
      bytes        读取字节数
    """
    out = {"url": url, "ok": False, "kind": "", "needs_resolve": False,
           "detail": "", "bytes": 0}
    h = dict(UA)
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and isinstance(v, str):
                h[k] = v
    try:
        req = urllib.request.Request(url, headers=h)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            buf = r.read(cap)
            code = getattr(r, "status", 200)
            ctype = (r.headers.get("Content-Type") or "").lower()
    except urllib.error.HTTPError as e:
        out["detail"] = "HTTP %s" % e.code
        return out
    except Exception as e:  # noqa: BLE001
        out["detail"] = "%s: %s" % (type(e).__name__, str(e)[:50])
        return out

    out["bytes"] = len(buf)
    kind = sniff(buf)
    out["kind"] = kind

    if code != 200:
        out["detail"] = "HTTP %s" % code
        return out

    # 有效视频内容
    if kind in ("m3u8", "mp4", "ts", "flv"):
        out["ok"] = True
        out["detail"] = "%s %dB" % (kind, len(buf))
        return out

    # 加密 TS 分片：同步字节 0x47 被打乱，sniff() 只能判 other。
    # 判据：服务器声明 video/mp2t，且体积达到一个完整分片的量级。
    # 实测样例：1.2MB / 2.2MB / 2.6MB，Content-Type 均为 video/mp2t。
    if kind == "other" and ctype.startswith("video/"):
        if len(buf) >= ENCRYPTED_TS_MIN:
            out["ok"] = True
            out["kind"] = "ts-encrypted"
            out["detail"] = "加密TS %dB (%s)" % (len(buf), ctype[:24])
            return out
        out["detail"] = "video/* 但体积过小(%dB)" % len(buf)
        return out

    # 图片：某些源的播放串指向封面图（常见于低质源），不是视频
    if ctype.startswith("image/") or kind == "image":
        out["kind"] = "image"
        out["detail"] = "封面图而非视频(%s %dB)" % (ctype[:24], len(buf))
        return out

    # HTML：可能是 parse=1 的解析页
    if kind == "html":
        text = buf.decode("utf-8", "replace")
        real = extract_m3u8(text)
        if real:
            # 拿到真实 m3u8，递归校验一次
            sub = probe(real, headers=None, parse_flag=0,
                        cap=128 * 1024, timeout=timeout)
            out["resolved"] = real
            out["ok"] = sub["ok"]
            out["kind"] = sub["kind"]
            out["detail"] = "从网页解析出 %s -> %s" % (
                sub["kind"] or "无效", sub["detail"])
            return out
        if parse_flag == 1:
            out["needs_resolve"] = True
            out["detail"] = "parse=1 且无法自动解析（需 MisaTV 解析器）"
        else:
            out["detail"] = "HTML 页面，无 m3u8 直链（%dB）" % len(buf)
        return out

    # 其他小响应：99% 是跳转页或错误页
    if len(buf) < MIN_VIDEO_BYTES:
        out["detail"] = "内容过小(%dB, %s)，非视频" % (len(buf), kind)
        return out

    # 其他大响应：保守判为未知
    out["detail"] = "未知格式(%s %dB ctype=%s)" % (kind, len(buf), ctype[:30])
    return out
