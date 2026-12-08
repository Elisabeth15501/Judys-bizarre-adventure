#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
人像抠图：把 AI 出的「白底人物立绘」变成干净透明底，专治白色/灰白网格纹残留。

与 cutout-ui.py 的区别：
  - ui 版靠「色差」判主体（纸=暖米色、金=暖金），人物不能用（皮肤/头发色差跨度大）。
  - 本版针对人像：主体多为暗色（发/衣），白底是「亮且中性」。除了四角泛洪，
    额外做两道清理：
      1) 孤立亮中性区域清除 —— 头顶白底被碎发包围、不与四角连通，泛洪清不掉，
         会在暗底上留一圈白色月牙。这里用「亮且中性 + 非皮肤色」直接判掉。
      2) 边缘 decontamination —— 半透明边缘像素若是亮中性，说明是白底 matte
         污染，alpha 归零；只保留带主体色（暗绿袍/肤色/发色）的边缘。

输出：
  <out>/<name>.png            透明底 RGBA
  <out>/<name>-check.png      三联自检（暗绿 / 棋盘格 / 米白），放大看白边

用法：
  python scripts/cutout-portrait.py --src <白底图> --out <输出目录/名字>
依赖：Pillow + numpy
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw

# 白底判据：三通道都亮、且彼此接近（中性）。皮肤再亮也有暖色偏（R 明显 > B），不会误伤。
LIGHT = 210       # 亮度下限；白底 245~255、灰阴影可低到 210
NEUTRAL = 18      # max-min 色差上限；纸/金/皮肤色差都 > 25，安全


def is_white_bg(rgb):
    mn = rgb.min(axis=2).astype(np.int16)
    mx = rgb.max(axis=2).astype(np.int16)
    chroma = mx - mn
    # 亮且中性 = 白底或白底上的灰阴影
    return (mn >= LIGHT) & (chroma <= NEUTRAL)


def flood_bg(rgb):
    """从四角泛洪找连通白底；再用 is_white_bg 全图兜底清孤立白区。"""
    h, w = rgb.shape[:2]
    seedmask = is_white_bg(rgb)
    m = Image.fromarray((seedmask * 255).astype(np.uint8), "L").copy()
    for s in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if m.getpixel(s) == 255:
            ImageDraw.floodfill(m, s, 128, thresh=0)
    bg = np.asarray(m) == 128
    # 孤立亮中性区（头顶月牙）：全图判一遍，直接并入背景
    bg = bg | seedmask
    return bg


def make_alpha(rgb, bg):
    """主体=非背景。边缘 2px 羽化；亮中性的半透明像素 alpha 归零（去白 matte）。

    关键：白底人像的碎发边缘，发丝又细又亮，纯色判据会把「发丝间的白底」
    判成主体，在暗底上形成一圈白毛边。这里用「边缘亮度」二次约束——
    主体发丝是暗的（亮度远低于白底），任何偏亮的孤立细丝一律清掉。
    """
    from PIL import ImageFilter

    mn = rgb.min(axis=2).astype(np.int16)
    mx = rgb.max(axis=2).astype(np.int16)
    chroma = mx - mn
    bright = (mn >= LIGHT) & (chroma <= NEUTRAL)

    # 第一遍：亮中性一律不是主体（含头顶月牙、发丝间白底）
    inside = ~bg & ~bright
    alpha = (inside.astype(np.float32) * 255.0)

    # 轻微羽化，压掉阶梯
    am = Image.fromarray(alpha.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8))
    alpha = np.asarray(am).astype(np.float32)

    # 去白 matte：半透明且亮中性的像素 => 白底残留，清成 0
    fringe = (alpha > 8) & (alpha < 250) & bright
    alpha[fringe] = 0.0

    # 三通道不一致的细丝（白底混色，色差大但亮）也清：发丝是暗色，不会命中
    warm_bright = (mx >= 200) & (mn >= 150) & (chroma > NEUTRAL)
    alpha[warm_bright & (alpha < 250)] = 0.0

    # 最终兜底：任何亮中性像素 alpha 强制 0
    alpha[bright] = 0.0
    return np.clip(alpha, 0, 255).astype(np.uint8)


def unpremultiply(rgb, alpha):
    """反解边缘色：F=(C-(1-a)*255)/a，去掉白污染；alpha 低的直接用原色。"""
    a = alpha.astype(np.float32) / 255.0
    a3 = np.maximum(a, 1e-3)[:, :, None]
    f = (rgb.astype(np.float32) - (1.0 - a3) * 255.0) / a3
    f = np.clip(f, 0, 255)
    low = (a < 0.05)[:, :, None]
    f = np.where(low, rgb.astype(np.float32), f)
    return np.clip(f, 0, 255).astype(np.uint8)


def check_sheet(rgba, path):
    """三联自检：暗绿 / 棋盘格 / 米白。白边在暗底上一眼可见。"""
    im = Image.fromarray(rgba, "RGBA")
    W, H = 900, 900
    tiles = []
    # 暗绿
    d = Image.new("RGBA", (W, H), (14, 27, 20, 255))
    r = im.copy(); r.thumbnail((W, H), Image.LANCZOS)
    d.alpha_composite(r, ((W - r.width) // 2, (H - r.height) // 2))
    tiles.append(d.convert("RGB"))
    # 棋盘格
    c = Image.new("RGB", (W, H), (250, 250, 250))
    dr = ImageDraw.Draw(c); s = 24
    for y in range(0, H, s):
        for x in range(0, W, s):
            if (x // s + y // s) % 2 == 0:
                dr.rectangle([x, y, x + s - 1, y + s - 1], fill=(205, 205, 205))
    cr = c.convert("RGBA"); cr.alpha_composite(r, ((W - r.width) // 2, (H - r.height) // 2))
    tiles.append(cr.convert("RGB"))
    # 米白
    l = Image.new("RGBA", (W, H), (239, 233, 214, 255))
    l.alpha_composite(r, ((W - r.width) // 2, (H - r.height) // 2))
    tiles.append(l.convert("RGB"))
    sheet = Image.new("RGB", (W * 3 + 24, H), (60, 60, 60))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * (W + 12), 0))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True, help="输出路径（含目录与名字，不含扩展名）")
    ap.add_argument("--erode", type=int, default=0,
                    help="边缘收缩像素数。白底人像的碎发/高光细丝在暗底上会显白毛边，"
                         "收缩 1-2px 丢掉最外圈污染像素即可彻底消除；360px 显示下肉眼无差。")
    args = ap.parse_args()

    rgb = np.asarray(Image.open(args.src).convert("RGB"))
    bg = flood_bg(rgb)
    alpha = make_alpha(rgb, bg)

    if args.erode > 0:
        from PIL import ImageFilter
        k = args.erode * 2 + 1
        hard = Image.fromarray((alpha > 127).astype(np.uint8) * 255, "L")
        hard = hard.filter(ImageFilter.MinFilter(k))  # 收缩：任何邻域含 0 就变 0
        er = np.asarray(hard).astype(np.float32) / 255.0
        alpha = (alpha.astype(np.float32) * er).astype(np.uint8)
    f = unpremultiply(rgb, alpha)
    rgba = np.dstack([f, alpha])

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(out + ".png")
    check_sheet(rgba, out + "-check.png")

    # 残留自检数字
    mn = rgb.min(axis=2).astype(np.int16)
    mx = rgb.max(axis=2).astype(np.int16)
    chroma = mx - mn
    residual = ((alpha > 8) & (mn >= LIGHT) & (chroma <= NEUTRAL)).sum()
    print(f"输出: {out}.png / {out}-check.png")
    print(f"残留亮中性像素(alpha>8): {int(residual)}  (0 为干净)")


if __name__ == "__main__":
    main()
