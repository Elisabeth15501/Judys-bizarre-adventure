#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把朱棣立绘内联成 data URI 写进 index.html。

为什么要内联：
  1. 单页托管（如 WorkBuddy 应用分享链接）只发 index.html，子目录一律 403；
  2. 双击打开时，相对路径在某些沙箱预览里也会被拦。
  内联后 index.html 真正自包含，任何环境都能看到立绘。

代价：HTML 体积 +约 122KB。源文件仍在 assets/sprites/，替换立绘后重跑本脚本。

用法：python scripts/inline-portrait.py
"""
import base64
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets", "sprites", "zhudi-half.webp")
HTML = os.path.join(ROOT, "index.html")

MARK = 'src="assets/sprites/zhudi-half.webp"'


def main():
    raw = open(SRC, "rb").read()
    data = "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")
    s = io.open(HTML, encoding="utf-8").read()

    if data[:60] in s:
        print("已经内联过了，无需重做")
        return

    if MARK not in s:
        # 已经内联过旧图：把旧 data URI 换掉
        s2 = re.sub(r'src="data:image/webp;base64,[^"]+"', 'src="%s"' % data, s, count=1)
        if s2 == s:
            raise SystemExit("没找到立绘的 img src，请检查 index.html")
        s = s2
    else:
        s = s.replace(MARK, 'src="%s"' % data, 1)

    io.open(HTML, "w", encoding="utf-8", newline="").write(s)
    print("已内联 %.0f KB → %s" % (len(raw) / 1024, os.path.basename(HTML)))


if __name__ == "__main__":
    main()
