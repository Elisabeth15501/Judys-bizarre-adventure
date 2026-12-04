#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
背景与整体底纹入库：把 AI 出的原图整理成游戏能直接吃的 WebP。

输入（AI 出图，16:9 / 1:1）：
  BG-02 北平街·日      2048x1152
  BG-02 北平街·夜      2048x1152
  BG-05 燕王府·后堂    1920x1080
  UI-14 整体底纹/边框  1536x1536

输出：
  assets/bg/bg-02-street-day.webp     2048x1152  q82
  assets/bg/bg-02-street-night.webp   2048x1152  q82
  assets/bg/bg-05-hall.webp           1920x1080  q82
  assets/ui/ui-14-frame.webp          1536x1536  q84（要盖满全屏，压缩比留一手）
  docs/images/art-reference.jpg       1000 宽，给美术同学看的合并参考图

只做「尺寸统一 + 转码」，不调色、不裁构图——原图的明暗关系已经是设计的一部分，
在脚本里偷偷调色，下次换图就会前后不一致。

用法（需要 Pillow）：
  python scripts/prep-backgrounds.py
"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get(
    "BG_SRC",
    r"C:\Users\elisa\OneDrive\xwechat_files\wxid_won24uirfp5g22_f40a\temp\RWTemp\2026-12",
)

JOBS = [
    # (源文件, 目标相对路径, 目标宽度, 目标高度, 质量)
    ("4fd326396b92029c94f0dfe9e30a6324.png", "assets/bg/bg-02-street-day.webp", 2048, 1152, 82),
    ("66fb3b68e1c08eb3f29502cd4aa3be66.png", "assets/bg/bg-02-street-night.webp", 2048, 1152, 82),
    ("6b85b3673c83ea4e76bcafacb9982cd9.png", "assets/bg/bg-05-hall.webp", 1920, 1080, 82),
    ("912fe1e71a6ac32fe36a2a277963961c.png", "assets/ui/ui-14-frame.webp", 1536, 1536, 84),
]


def main():
    for src, rel, w, h, q in JOBS:
        p = os.path.join(SRC, src)
        if not os.path.exists(p):
            print(f"! 缺少 {src}")
            continue
        im = Image.open(p).convert("RGB")
        if im.size != (w, h):
            im = im.resize((w, h), Image.LANCZOS)
        out = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out, "WEBP", quality=q, method=6)
        kb = os.path.getsize(out) / 1024
        print(f"  {rel}: {w}x{h}  {kb:.0f} KB")

    # 参考图（美术给的那张 UI 总览）存进 docs，方便以后对稿
    ref = os.path.join(SRC, "a771ec20c9a03c809819d63586042f15.jpg")
    if os.path.exists(ref):
        im = Image.open(ref).convert("RGB")
        w, h = 1000, round(im.height * 1000 / im.width)
        out = os.path.join(ROOT, "docs", "images", "ui-reference-sheet.jpg")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.resize((w, h), Image.LANCZOS).save(out, "JPEG", quality=86, optimize=True)
        print(f"  docs/images/ui-reference-sheet.jpg: {w}x{h}  {os.path.getsize(out)/1024:.0f} KB")


if __name__ == "__main__":
    main()
