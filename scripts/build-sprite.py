#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
构建朱棣立绘精灵图（sprite atlas）。

输入：两张原始立绘（一张绿幕半身、一张白底全身）
输出：
  assets/sprites/zhudi-half.png    半身立绘（透明底，主用）
  assets/sprites/zhudi-bust.png    头肩像（对话框头像）
  assets/sprites/zhudi-head.png    头部特写（表情用）
  assets/sprites/zhudi-full.png    全身立绘（透明底）
  assets/sprites/zhudi-shadow.png  剪影（未出场 / 疯态底衬）
  assets/sprites/zhudi-atlas.png   合图
  assets/sprites/zhudi-atlas.json  合图坐标（给引擎读）

用法（需要 Pillow + numpy）：
  python scripts/build-sprite.py
路径可用环境变量覆盖：
  ZHUDI_GREEN=...  ZHUDI_WHITE=...  ZHUDI_OUT=...
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_GREEN = os.environ.get(
    "ZHUDI_GREEN",
    os.path.expanduser(r"~\.workbuddy\clipboard-images\clipboard-2026-12-04T15-45-32-011Z-2cce33a5.jpg"),
)
SRC_WHITE = os.environ.get(
    "ZHUDI_WHITE",
    r"C:\Users\elisa\OneDrive\xwechat_files\wxid_won24uirfp5g22_f40a\temp\RWTemp\2026-12\45b505bf3a365c7a4b88c850be5b4b2b.png",
)
OUT = os.environ.get("ZHUDI_OUT", os.path.join(ROOT, "assets", "sprites"))


def key_out(im, pred, edges=("t", "l", "r", "b"), feather=1.0, erode=1):
    """按颜色判据 + 连通性抠背景。

    只用「颜色像背景」不够：深色袍子的 RGB 和深绿色背景亮度接近，单靠
    色差泛洪会把整件袍子吃掉（第一次就是这么废的）。所以判据取绿幕的
    光谱特征——背景里 G 明显高于 R（实测 G-R 在 17~67 之间），而袍子是
    棕红（R≥G）、黑发是中性灰。再加上「必须与边缘连通」，胸前的青龙是
    青绿色但被袍子包住，不会被误伤。
    """
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    h, w, _ = a.shape
    ok = pred(a[:, :, 0], a[:, :, 1], a[:, :, 2])

    mask = np.zeros((h, w), dtype=bool)
    if "t" in edges:
        mask[0, :] = ok[0, :]
    if "b" in edges:
        mask[h - 1, :] = ok[h - 1, :]
    if "l" in edges:
        mask[:, 0] = ok[:, 0]
    if "r" in edges:
        mask[:, w - 1] = ok[:, w - 1]

    for _ in range(w + h):
        grow = np.zeros_like(mask)
        grow[1:, :] |= mask[:-1, :]
        grow[:-1, :] |= mask[1:, :]
        grow[:, 1:] |= mask[:, :-1]
        grow[:, :-1] |= mask[:, 1:]
        grow &= ok
        if np.array_equal(grow | mask, mask):
            break
        mask = grow | mask

    alpha = np.where(mask, 0, 255).astype(np.uint8)
    m = Image.fromarray(alpha, "L")
    for _ in range(erode):
        m = m.filter(ImageFilter.MinFilter(3))   # 向内收 1px，压掉背景残留的光边
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    out = im.convert("RGBA")
    out.putalpha(m)
    return out


def green_key(r, g, b):
    return (g - r >= 11) & (g >= b - 3)


def white_key(r, g, b):
    hi = np.minimum(np.minimum(r, g), b)
    spread = np.maximum(np.maximum(r, g), b) - hi
    return (hi >= 232) & (spread <= 20)


def trim(im, pad=0):
    bbox = im.split()[-1].point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    l = max(0, l - pad)
    t = max(0, t - pad)
    r = min(im.width, r + pad)
    b = min(im.height, b + pad)
    return im.crop((l, t, r, b))


def fit(im, box_w, box_h):
    """等比缩放塞进 box，保持透明底，居中。"""
    ratio = min(box_w / im.width, box_h / im.height)
    nw, nh = max(1, int(im.width * ratio)), max(1, int(im.height * ratio))
    return im.resize((nw, nh), Image.LANCZOS)


def place(canvas, im, x, y, box_w, box_h, inset=0.04):
    """等比缩放后居中放进 (x,y,box_w,box_h) 单元格，留一点边距。"""
    pad_w, pad_h = int(box_w * inset), int(box_h * inset)
    scaled = fit(im, box_w - pad_w * 2, box_h - pad_h * 2)
    ox = x + (box_w - scaled.width) // 2
    oy = y + (box_h - scaled.height) // 2
    canvas.alpha_composite(scaled, (ox, oy))
    return scaled


def silhouette(im, color=(6, 11, 9), opacity=235):
    solid = Image.new("RGBA", im.size, color + (opacity,))
    solid.putalpha(im.split()[-1].point(lambda v: int(v * opacity / 255)))
    return solid


def main():
    for p in (SRC_GREEN, SRC_WHITE):
        if not os.path.exists(p):
            sys.exit("找不到原图：%s" % p)

    green = Image.open(SRC_GREEN)
    white = Image.open(SRC_WHITE)

    # 绿幕：不从底边泛洪，因为半身像的衣服压在底边上
    half_src = trim(key_out(green, green_key, edges=("t", "l", "r")))
    # 白底：四边都干净，可从四边泛洪
    full_src = trim(key_out(white, white_key, edges=("t", "l", "r")), pad=2)

    # 头肩像 / 头部特写：按比例裁切（人脸中心实测在 0.505W / 0.162H，
    # 王冠压在画面上沿，所以纵向一律从 0 起裁，别把帽子切掉）
    gw, gh = half_src.size
    bust = half_src.crop((int(gw * 0.12), 0, int(gw * 0.88), int(gh * 0.48)))
    head = half_src.crop((int(gw * 0.26), 0, int(gw * 0.74), int(gh * 0.42)))

    shadow = silhouette(full_src)

    os.makedirs(OUT, exist_ok=True)

    # 单帧导出
    singles = {
        "zhudi-half": fit(half_src, 768, 1024),
        "zhudi-bust": fit(bust, 512, 512),
        "zhudi-head": fit(head, 384, 384),
        "zhudi-full": fit(full_src, 512, 768),
        "zhudi-shadow": fit(shadow, 512, 768),
    }
    for name, im in singles.items():
        im.save(os.path.join(OUT, name + ".png"), optimize=True)
        if name in ("zhudi-half", "zhudi-bust", "zhudi-head"):
            # 网页用：同样的像素，体积小一个量级
            im.save(os.path.join(OUT, name + ".webp"), quality=90, method=6)

    # 合图：1792×1216，五格
    CW, CH = 1792, 1216
    atlas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    cells = [
        ("half",   0,    0,    768, 1024, half_src,  "半身立绘｜对话/主界面"),
        ("bust",   768,  0,    512, 512,  bust,      "头肩像｜对话框头像"),
        ("head",   1280, 0,    512, 512,  head,      "头部特写｜表情差分底"),
        ("full",   768,  512,  512, 704,  full_src,  "全身立绘｜站位/结局"),
        ("shadow", 1280, 512,  512, 704,  shadow,    "剪影｜未出场/疯态底衬"),
    ]
    frames = []
    for name, x, y, w, h, im, use in cells:
        placed = place(atlas, im, x, y, w, h)
        frames.append({
            "name": name,
            "x": x, "y": y, "w": w, "h": h,
            "contentW": placed.width, "contentH": placed.height,
            "offsetX": x + (w - placed.width) // 2,
            "offsetY": y + (h - placed.height) // 2,
            "pivot": {"x": 0.5, "y": 1.0},
            "usage": use,
        })

    atlas.save(os.path.join(OUT, "zhudi-atlas.png"), optimize=True)

    meta = {
        "name": "zhudi",
        "image": "zhudi-atlas.png",
        "size": {"w": CW, "h": CH},
        "state": "备用手工切图（非最终美术）",
        "note": "半身/头肩/头部/全身来自两张设定图；疯态、常服、甲胄三态仍需正式约稿补帧",
        "frames": frames,
        "pending": [
            {"name": "mad", "usage": "装疯态立绘（乱发、污衣、赤足），全作最关键的一帧"},
            {"name": "armor", "usage": "甲胄态（起兵/终章）"},
            {"name": "seal", "usage": "印章态：只露侧脸与手，用于夜戏"},
        ],
    }
    with open(os.path.join(OUT, "zhudi-atlas.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    for name, im in singles.items():
        print("%-14s %s" % (name, im.size))
    print("atlas          %s" % ((CW, CH),))
    print("out            %s" % OUT)


if __name__ == "__main__":
    main()
