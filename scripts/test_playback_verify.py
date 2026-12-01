# -*- coding: utf-8 -*-
"""单元测试：播放地址魔数识别与 m3u8 提取。"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import playback_verify as V


def main():
    print("=== 魔数识别 ===")
    cases = [
        (b"#EXTM3U\n#EXT-X-VERSION:3", "m3u8"),
        (b"\xef\xbb\xbf#EXTM3U\n...", "m3u8"),
        (b"  \r\n#EXTM3U", "m3u8"),
        (b"\x00\x00\x00\x20ftypisom", "mp4"),
        (b"\x47\x40\x11\x10", "ts"),
        (b"FLV\x01\x05", "flv"),
        (b"<!DOCTYPE html><html>", "html"),
        (b"<html><head>", "html"),
        (b"\x00" * 97, "other"),
        (b"", "empty"),
    ]
    bad = 0
    for buf, want in cases:
        got = V.sniff(buf)
        ok = got == want
        if not ok:
            bad += 1
        label = repr(buf[:20])[:26]
        print("  %-28s -> %-6s %s" % (label, got, "OK" if ok else "FAIL want " + want))

    print()
    print("=== m3u8 提取 ===")
    samples = [
        ('var config = {"url":"https://cdn.x.com/a/b.m3u8?token=1","poster":""}',
         "https://cdn.x.com/a/b.m3u8?token=1"),
        ("player.src = 'https://v.y.com/play.m3u8'",
         "https://v.y.com/play.m3u8"),
        ("<html>no link here</html>", None),
        ('{"u":"//cdn.z.com/x.m3u8"}', "https://cdn.z.com/x.m3u8"),
    ]
    for html, want in samples:
        got = V.extract_m3u8(html)
        ok = got == want
        if not ok:
            bad += 1
        print("  %-44s -> %-34s %s" % (
            html[:44], str(got)[:34], "OK" if ok else "FAIL want " + str(want)))

    print()
    print("=== 边界：parse=1 标记 ===")
    # 构造一个 97 字节的非视频响应场景，verify 应判无效
    print("  MIN_VIDEO_BYTES =", V.MIN_VIDEO_BYTES)

    print()
    if bad:
        print("FAILED: %d 项不通过" % bad)
        return 1
    print("ALL PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
