#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
把 index.html 里引用的 assets/ 素材内联成 data URI。

为什么要内联：WorkBuddy 的单页托管只发 index.html，子目录一律 403；
GitHub Pages 能读相对路径，但同一份文件两边都要能用，就以内联为准。
素材原件仍留在 assets/，改图后重跑本脚本即可。

用法：
  python scripts/inline-assets.py            # 路径 -> data URI
  python scripts/inline-assets.py --restore  # data URI -> 路径（改图前先还原，方便 diff）

不做 manifest：还原时按 data URI 的 sha1 去 assets/ 里反查，
查到就换回路径，查不到（比如立绘那种被别的脚本内联过的）就原样不动。
"""
import base64
import hashlib
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "index.html")

MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
REF = re.compile(r'assets/(?:bg|ui|sprites)/[A-Za-z0-9._\-]+\.(?:webp|png|jpg|jpeg)')
DATA = re.compile(r'data:image/[a-z]+;base64,[A-Za-z0-9+/=]+')


def hash_index():
    """sha1(data URI) -> 相对路径，用于反向还原。"""
    idx = {}
    for base, _dirs, files in os.walk(os.path.join(ROOT, "assets")):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in MIME:
                continue
            path = os.path.join(base, f)
            raw = open(path, "rb").read()
            uri = "data:%s;base64,%s" % (MIME[ext], base64.b64encode(raw).decode("ascii"))
            idx[hashlib.sha1(uri.encode()).hexdigest()] = os.path.relpath(path, ROOT).replace(os.sep, "/")
    return idx


def main():
    restore = "--restore" in sys.argv
    s = open(HTML, encoding="utf-8").read()
    before = len(s.encode())

    if restore:
        idx = hash_index()
        n = [0]

        def back(m):
            p = idx.get(hashlib.sha1(m.group(0).encode()).hexdigest())
            if p:
                n[0] += 1
                return p
            return m.group(0)

        s = DATA.sub(back, s)
        print("还原 %d 处引用" % n[0])
    else:
        missing = []

        def inline(m):
            rel = m.group(0)
            path = os.path.join(ROOT, rel)
            if not os.path.exists(path):
                missing.append(rel)
                return rel
            ext = os.path.splitext(path)[1].lower()
            raw = open(path, "rb").read()
            return "data:%s;base64,%s" % (MIME[ext], base64.b64encode(raw).decode("ascii"))

        # 先把已经是 data URI 的段落挖掉，免得在 base64 里误匹配到 assets/ 字样
        parts = re.split(r'(data:image/[a-z]+;base64,[A-Za-z0-9+/=]+)', s)
        count = 0
        for i in range(0, len(parts), 2):
            parts[i], k = REF.subn(inline, parts[i])
            count += k
        s = "".join(parts)
        print("内联 %d 处引用" % count)
        if missing:
            print("! 找不到的文件：" + "、".join(sorted(set(missing))))
            return 1

    open(HTML, "w", encoding="utf-8", newline="").write(s)
    after = len(s.encode())
    print("index.html: %.0f KB -> %.0f KB" % (before / 1024, after / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
