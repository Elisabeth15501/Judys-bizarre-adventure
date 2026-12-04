#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
UI 素材抠图：把 AI 出的「白底贴图」变成可用的透明底九宫格件。

输入（AI 出的原始图，白底/近似白底）：
  UI-01 纸本对话框底      1920x1280
  UI-02 金色切角按钮      2176x1088

输出：
  assets/ui/ui-01-paper.png / .webp        透明底，裁到纸边，留 padding 给外发光
  assets/ui/ui-02-button.png / .webp       透明底，常态
  assets/ui/ui-03-button-hover.png / .webp 悬停（整体提亮一档，色相不动）
  assets/ui/cutout-preview.png             抠图自检图（暗底 / 棋盘格 / 白底三联）

为什么要这么麻烦：
  1. AI 图里的「白底」不是纯白，是 246~255 的噪点，还混着伪透明棋盘格。
     直接按亮度算 alpha，棋盘格会留成一格一格的灰印子。
     所以先用「从四角泛洪」把整块背景判出去，只在物体边界 3px 内算渐变 alpha。
  2. 物体边界像素是「纸色 × 白」的 matte，颜色被白污染了。
     直接留着会在深色背景上出现一圈白边，所以按 alpha 反解出原色（unpremultiply）。

用法（需要 Pillow + numpy）：
  python scripts/cutout-ui.py
路径可用环境变量覆盖：
  CUT_SRC=...  CUT_OUT=...
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.environ.get(
    "CUT_SRC",
    r"C:\Users\elisa\OneDrive\xwechat_files\wxid_won24uirfp5g22_f40a\temp\RWTemp\2026-12",
)
OUT = os.environ.get("CUT_OUT", os.path.join(ROOT, "assets", "ui"))

SOURCES = [
    # (源文件, 输出名, 是否生成悬停版)
    ("fef32896021ef7aa9d45132ae8638d19.png", "ui-01-paper", False),
    ("13184d9b0d0d9023fa36397afdceca5a.png", "ui-02-button", True),
]


def background_mask(rgb, light=180, chroma=12):
    """判「中等以上亮度且不偏色」的像素为背景候选，再从四角泛洪，只保留与边相连的那片。

    为什么不是"接近纯白才算背景"：这两张图都自带一圈中性灰软阴影（205~250），
    阴影和白底在色差上都接近 0，只有亮度不同。把亮度下限放宽到 180，
    阴影就一起被泛掉，真正的物体会因为「暖」而把泛洪挡住——
    纸是米色（色差 26+）、金是暖金（色差 60+），边界天然停得住。

    AI 图的白底里还常撒着几颗暗噪点，它们不是候选、也不与主体相连，
    泛洪永远清不掉，会变成边界上的白芝麻，所以最后再做一次「只留主体连通域」。
    """
    a = rgb.astype(np.int16)
    minc = a.min(axis=2)
    chroma_a = a.max(axis=2) - minc
    cand = (minc >= light) & (chroma_a <= chroma)

    m = Image.fromarray((cand * 255).astype(np.uint8), "L").copy()
    # 注意 .copy()：fromarray 出来的图是 readonly，floodfill 内部会吞掉 ValueError 静默不做事
    # 四角可能落在同一片背景里，连泛四次不吃亏
    for seed in ((0, 0), (m.width - 1, 0), (0, m.height - 1), (m.width - 1, m.height - 1)):
        if m.getpixel(seed) == 255:
            ImageDraw.floodfill(m, seed, 128, thresh=0)
    outside = np.asarray(m) == 128  # True = 背景（外部）

    # 只保留主体：从画面中心起泛一次，泛不到的都算背景
    body = Image.fromarray(((~outside) * 255).astype(np.uint8), "L").copy()
    seed = (body.width // 2, body.height // 2)
    if body.getpixel(seed) != 255:
        ys, xs = np.nonzero(~outside)
        if not len(ys):
            raise RuntimeError("抠图失败：整张图都被判成背景，检查背景判据")
        seed = (int(xs[len(xs) // 2]), int(ys[len(ys) // 2]))
    ImageDraw.floodfill(body, seed, 128, thresh=0)
    keep = np.asarray(body) == 128
    if keep.sum() < 0.02 * keep.size:
        raise RuntimeError("抠图失败：主体面积异常小，检查背景判据")
    return ~keep


def _box(a, r, axis):
    """沿单一轴做半径 r 的盒式模糊（含边界 reflect）。numpy 手写，比 PIL 的 F 模式可靠。"""
    if r <= 0:
        return a
    pad = [(0, 0), (0, 0)]
    pad[axis] = (r, r)
    ap = np.pad(a, pad, mode="reflect")
    c = np.cumsum(ap, axis=axis, dtype=np.float64)
    n = a.shape[axis]
    zero_shape = list(c.shape)
    zero_shape[axis] = 1
    c = np.concatenate([np.zeros(zero_shape, np.float64), c], axis=axis)
    idx_hi = np.arange(2 * r + 1, 2 * r + 1 + n)
    idx_lo = np.arange(0, n)
    hi = np.take(c, idx_hi, axis=axis)
    lo = np.take(c, idx_lo, axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def gauss(a, sigma):
    """三次盒式模糊近似高斯（误差肉眼不可见，速度是逐像素卷积的几十倍）。"""
    r = max(1, int(round(sigma * 0.9)))
    for _ in range(3):
        a = _box(a, r, 1)
        a = _box(a, r, 0)
    return a


def matte(rgb, outside, band=3, sigma=2.6):
    """按 matte 模型反解 alpha，并去掉白色污染。

    假设边缘像素 C = α·F + (1-α)·255（F 是物体本色）。
    F 用「只在物体内取的高斯加权局部均值」估，边界 3px 内逐像素解 α。
    """
    h, w = outside.shape
    inside = ~outside

    # 物体内部核心（腐蚀 band 像素），核心一律 α=1，避免纸纹噪点把 alpha 打花
    core = np.asarray(
        Image.fromarray((inside * 255).astype(np.uint8), "L").filter(
            ImageFilter.MinFilter(band * 2 + 1)
        )
    ) > 127

    if not core.any():  # 退化保护：整张图都被判成背景
        raise RuntimeError("抠图失败：没有找到主体，检查背景判据")

    # 局部物体本色：只在 inside 上做归一化高斯
    m = inside.astype(np.float32)
    num = np.stack([gauss(rgb[:, :, c] * m, sigma) for c in range(3)], axis=2)
    den = gauss(m, sigma)[:, :, None]
    f_est = num / np.maximum(den, 1e-3)
    f_est = np.nan_to_num(f_est, nan=255.0)

    # α = (255 - C) / (255 - F)，逐通道算。真边缘三个通道解出来应该一致；
    # AI 图里那圈灰白的软阴影／云状噪点三个通道会差很多，用离散度把它们判掉，
    # 否则深色背景上会出现一圈白毛边（这是抠图最常见、最显脏的失败）。
    denom = np.maximum(255.0 - f_est, 12.0)
    ach = (255.0 - rgb) / denom
    alpha = np.median(ach, axis=2)
    spread = ach.max(axis=2) - ach.min(axis=2)
    alpha = np.where(spread > 0.35, 0.0, alpha)
    alpha = np.clip(alpha, 0.0, 1.0)

    # 再判一遍「亮且中性」：这类像素只可能是白底或白底上那层灰软阴影。
    # 纸是暖米色（色差 26+）、金是暖金（色差 60+），都不会落进来。
    # 不做这一步，AI 图自带的外发光会在深底上留一圈白毛。
    a_i = rgb.astype(np.int16)
    chroma_px = (a_i.max(axis=2) - a_i.min(axis=2)).astype(np.float32)
    alpha = np.where(chroma_px < 12, 0.0, alpha)
    # 色差本身也是覆盖率的一个好用代理：边界从「暖」渐变到「中性」，
    # 直接拿色差当 key，和中性的灰阴影天然不重合
    alpha = np.minimum(alpha, np.clip((chroma_px - 3.0) / 16.0, 0.0, 1.0))
    alpha = alpha ** 1.3  # 压掉尾巴上的半透明，边缘更实

    # 只信边界环里的解，环外按 0 / 1 处理
    ring = inside & ~core
    out_alpha = np.zeros((h, w), np.float32)
    out_alpha[core] = 1.0
    out_alpha[ring] = alpha[ring]

    # 轻微羽化，压掉阶梯
    out_alpha = gauss(out_alpha, 0.7)

    # 反解物体本色：F = (C - (1-α)·255) / α
    a3 = np.maximum(out_alpha, 1e-3)[:, :, None]
    f = (rgb - (1.0 - a3) * 255.0) / a3
    f = np.clip(f, 0, 255)

    # α 很低的像素没资格反解，直接用原色（反正看不见）
    low = (out_alpha < 0.05)[:, :, None]
    f = np.where(low, rgb, f)
    return f, out_alpha


def cut(src_path, out_name, hover=False, pad=6):
    rgb = np.asarray(Image.open(src_path).convert("RGB"), dtype=np.float32)
    outside = background_mask(rgb)
    f, alpha = matte(rgb, outside)

    rgba = np.dstack([f, alpha * 255.0]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")

    ys, xs = np.nonzero(alpha > 0.02)
    box = (max(0, xs.min() - pad), max(0, ys.min() - pad),
           min(im.width, xs.max() + 1 + pad), min(im.height, ys.max() + 1 + pad))
    im = im.crop(box)

    os.makedirs(OUT, exist_ok=True)
    png = os.path.join(OUT, out_name + ".png")
    im.save(png)
    im.save(os.path.join(OUT, out_name + ".webp"), "WEBP", quality=88, method=6)
    print(f"  {out_name}: {im.size[0]}x{im.size[1]}  bbox={box}")

    if hover:
        # 悬停态：只提亮，不动色相（改色相会让金色发黄绿，最难看）
        hi = im.copy()
        px = np.asarray(hi).astype(np.float32)
        px[:, :, :3] = np.clip(px[:, :, :3] * 1.10 + 8.0, 0, 255)
        hi = Image.fromarray(px.astype(np.uint8), "RGBA")
        hi.save(os.path.join(OUT, out_name.replace("ui-02", "ui-03") + "-hover.png"))
        hi.save(os.path.join(OUT, out_name.replace("ui-02", "ui-03") + "-hover.webp"),
                "WEBP", quality=88, method=6)
        print(f"  {out_name}-hover: 提亮 1.10")

    return im


def preview(items, path):
    """三联自检：暗绿底（游戏里真实环境）/ 棋盘格 / 米白底。看不看得见白边一眼就知道。"""
    W = 900
    tiles = []
    for bg_name in ("dark", "checker", "light"):
        canvas = Image.new("RGB", (W, 620), (0, 0, 0))
        if bg_name == "dark":
            canvas.paste((14, 27, 20), (0, 0, W, 620))
        elif bg_name == "light":
            canvas.paste((239, 233, 214), (0, 0, W, 620))
        else:
            d = ImageDraw.Draw(canvas)
            s = 20
            for y in range(0, 620, s):
                for x in range(0, W, s):
                    if (x // s + y // s) % 2 == 0:
                        d.rectangle([x, y, x + s - 1, y + s - 1], fill=(210, 210, 210))
                    else:
                        d.rectangle([x, y, x + s - 1, y + s - 1], fill=(250, 250, 250))
        y = 20
        for im in items:
            w = min(W - 40, im.width)
            h = round(im.height * w / im.width)
            if h > 260:
                h = 260
                w = round(im.width * h / im.height)
            canvas.paste(im.resize((w, h), Image.LANCZOS), (20, y), im.resize((w, h), Image.LANCZOS))
            y += h + 24
        tiles.append(canvas)

    sheet = Image.new("RGB", (W * 3 + 24, 620), (60, 60, 60))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * (W + 12), 0))
    sheet.save(path)
    print(f"  自检图 -> {os.path.relpath(path, ROOT)}")


def main():
    print("抠 UI 素材：")
    made = []
    for src, name, hover in SOURCES:
        p = os.path.join(SRC, src)
        if not os.path.exists(p):
            print(f"  ! 缺少源文件 {src}，跳过")
            continue
        made.append(cut(p, name, hover))
    if made:
        preview(made, os.path.join(OUT, "cutout-preview.png"))


if __name__ == "__main__":
    main()
