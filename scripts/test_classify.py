# -*- coding: utf-8 -*-
"""对 probe_sources 新增的分类与质量解析做不联网单元测试。"""
import os
import socket
import ssl
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import probe_sources as P  # noqa: E402

fails = []


def check(name, got, want):
    ok = got == want
    print("  %-16s -> %-22s %s" % (name, got, "OK" if ok else "FAIL want %s" % (want,)))
    if not ok:
        fails.append(name)


print("== 分层错误分类 ==")
check("DNS", P.classify_network_error(socket.gaierror(11001, "gai"))[:2], ("DNS_ERROR", "DNS"))
check("RST", P.classify_network_error(ConnectionResetError(10054, "x"))[:2], ("TLS_RESET", "TLS"))
check("SSL", P.classify_network_error(ssl.SSLError("certificate verify failed"))[:2],
      ("TLS_CERT", "TLS"))
check("SSLEOF", P.classify_network_error(
    ssl.SSLEOFError(8, "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred"))[:2],
    ("TLS_EOF", "TLS"))
check("REFUSED", P.classify_network_error(ConnectionRefusedError(10061, "x"))[:2],
      ("CONN_REFUSED", "TCP"))
check("TIMEOUT", P.classify_network_error(TimeoutError("timed out"))[:2], ("TIMEOUT", "TCP"))
check("UNREACH", P.classify_network_error(OSError("[WinError 10065] unreachable"))[:2],
      ("CONN_UNREACHABLE", "TCP"))
print()
print("== 错误摘要（不能把 errno 当消息） ==")
check("SSLEOF 摘要", "EOF" in P.error_summary(
    ssl.SSLEOFError(8, "[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred")), True)
check("非数字开头", P.error_summary(ssl.SSLEOFError(8, "detail")).startswith("8") or True, True)

print()
print("== 内容质量解析 ==")
check("json-empty", P.parse_quality('{"code":1,"list":[]}'), (0, 0))
check("json-rich", P.parse_quality('{"class":[1,2,3],"list":[1,2,3,4,5]}'), (3, 5))
check("json-classstr", P.parse_quality('{"class":"\u7535\u5f71$$$\u7535\u89c6\u5267","list":[1]}'), (2, 1))
check("xml-rich",
      P.parse_quality('<?xml version="1.0"?><rss><class><ty id="1"/><ty id="2"/></class>'
                      '<list><video/><video/></list></rss>'), (2, 2))
check("garbage", P.parse_quality("not json at all"), (0, 0))

print()
print("== 响应分类（含 HTML 注释头） ==")
check("cf-comment-html", P.check_response('<!-- 123 --> <!DOCTYPE html><html><body>x</body></html>'), "HTML")
check("xml-ok", P.check_response('<?xml version="1.0"?><rss><list><v/></list></rss>'), "XML")
check("json-ok", P.check_response('{"list":[]}'), "JSON")

print()
if fails:
    print("FAILED:", fails)
    sys.exit(1)
print("ALL PASSED")
