#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
立绘成品化：抠图透明底 → docs/18 §2.C 三步后期（压色/加脏/上绢纹）→ 三联自检。

输入白底人像（ImageGen 出的），输出可直接进 index.html 的透明底立绘。
后期全程只作用于 alpha>0 的像素，透明区保持干净（不污染 alpha）。

用法：
  python scripts/finish-portrait.py --src <白底图> --out <输出路径不含扩展名> --erode 2
依赖：Pillow + numpy
"""
import argparse
import importlib.util
import os

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

# 文件名是连字符，Python 不能直接 import，用路径动态加载抠图模块
_SPEC = importlib.util.spec_from_file_location(
    "cutout_portrait", os.path.join(os.path.dirname(__file__), "cutout-portrait.py"))
cp = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(cp)


def grade(rgb, alpha, sat=0.86, lift=5, grain=0.05, vignette=0.12, warm=(3, 0, -2)):
    """docs/18 §2.C 步1+步2：压色 + 加脏。只处理主体，透明区不动。"""
    im = Image.fromarray(rgb, "RGB")
    im = ImageEnhance.Color(im).enhance(sat)
    a = np.asarray(im).astype(np.float32)
    a = a * (255 - lift) / 255 + lift
    a[..., 0] += warm[0]
    a[..., 2] += warm[2]
    # 单色颗粒（不逐通道独立，否则彩色噪点）
    n = np.random.default_rng(1399).normal(0, 255 * grain, a.shape[:2])
    a = np.clip(a + n[..., None], 0, 255)
    # 暗角
    h, w = a.shape[:2]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rectangle((int(w*.08), int(h*.08), int(w*.92), int(h*.92)), fill=255)
    mask = np.asarray(mask.filter(ImageFilter.GaussianBlur(min(w, h)//6))).astype(np.float32) / 255
    vg = 1 - vignette * (1 - mask)
    a = a * vg[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


def silk_texture(h, w, strength=0.07):
    """程序化绢纹：细密横竖交错 + 轻微不规则，multiply 叠加。"""
    rng = np.random.default_rng(1400)
    # 横向丝（间距 3px）+ 纵向丝（间距 4px），加少量抖动
    ypat = np.ones(h)
    for y in range(h):
        if y % 3 == 0:
            ypat[y] = 0.93 + rng.uniform(-0.02, 0.02)
    xpat = np.ones(w)
    for x in range(w):
        if x % 4 == 0:
            xpat[x] = 0.95 + rng.uniform(-0.02, 0.02)
    base = np.clip(ypat[:, None] * xpat[None, :], 0, 1)
    # 低频不均匀（绢面老化）
    small = rng.normal(0, 0.015, (max(1, h//64), max(1, w//64)))
    small = np.asarray(Image.fromarray(((small+0.05)*255).clip(0,255).astype(np.uint8))
                       .resize((w, h), Image.BILINEAR)).astype(np.float32) / 255
    tex = np.clip(base * (0.97 + 0.06 * small), 0, 1)
    return 1 - strength * (1 - tex)  # 返回 multiply 系数（接近 1）


def finish(rgb_src, erode=2):
    bg = cp.flood_bg(rgb_src)
    alpha = cp.make_alpha(rgb_src, bg)
    if erode > 0:
        from PIL import ImageFilter as IF
        hard = Image.fromarray((alpha > 127).astype(np.uint8) * 255, "L").filter(IF.MinFilter(erode*2+1))
        alpha = (alpha.astype(np.float32) * (np.asarray(hard).astype(np.float32)/255)).astype(np.uint8)

    graded = grade(rgb_src, alpha)
    h, w = graded.shape[:2]
    tex = silk_texture(h, w, 0.07)[..., None]
    final = np.clip(graded.astype(np.float32) * tex, 0, 255).astype(np.uint8)
    rgba = np.dstack([final, alpha])
    return rgba, alpha


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--erode", type=int, default=2)
    args = ap.parse_args()

    rgb = np.asarray(Image.open(args.src).convert("RGB"))
    rgba, alpha = finish(rgb, args.erode)

    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(out + ".png")
    cp.check_sheet(rgba, out + "-check.png")

    # 360px 游戏尺寸合成预览
    im = Image.fromarray(rgba, "RGBA")
    small = im.resize((360, round(360 * im.height / im.width)), Image.LANCZOS)
    bg = Image.new("RGBA", small.size, (14, 27, 20, 255))
    bg.alpha_composite(small)
    bg.convert("RGB").save(out + "-game360.png")

    mn = rgb.min(2).astype(np.int16); mx = rgb.max(2).astype(np.int16); ch = mx - mn
    residual = ((alpha > 8) & (mn >= 210) & (ch <= 18)).sum()
    print(f"输出: {out}.png / {out}-check.png / {out}-game360.png")
    print(f"残留亮中性像素: {int(residual)} (0 为干净)")


if __name__ == "__main__":
    main()
