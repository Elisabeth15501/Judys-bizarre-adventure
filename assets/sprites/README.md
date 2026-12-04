# 朱棣立绘精灵图（程序占位，非最终美术）

从两张角色设定图切出来的图集，供原型和后续引擎直接取用。
**正式立绘请等 `docs/12-美术清单.md` 里 CH-00~CH-04 的五态约稿**——本目录只解决"程序现在没图可用"。

## 文件

| 文件 | 尺寸 | 用途 |
|---|---|---|
| `zhudi-half.png` | 768×989 | 半身立绘，主界面/对话（带透明通道） |
| `zhudi-half.webp` | 768×989 | 同上，网页用，91KB |
| `zhudi-bust.png` | 512×415 | 头肩像，对话框头像 |
| `zhudi-head.png` | 340×384 | 头部特写，表情差分的底 |
| `zhudi-full.png` | 376×767 | 全身，站位/结局 |
| `zhudi-shadow.png` | 376×767 | 剪影，未出场或"疯态"底衬 |
| `zhudi-atlas.png` | 1792×1216 | 合图（五格） |
| `zhudi-atlas.json` | — | 合图坐标，字段见下 |

## 合图坐标

```json
{ "name": "half", "x": 0, "y": 0, "w": 768, "h": 1024,
  "contentW": 737, "contentH": 950,
  "offsetX": 15, "offsetY": 37,
  "pivot": { "x": 0.5, "y": 1.0 } }
```

- 取帧用 `x/y/w/h`（格子），实际像素在 `offsetX/offsetY` 起、`contentW/contentH` 大小。
- `pivot` 是脚底中心，方便按"站在地上"对齐，不用自己算偏移。
- 五格依次为 `half` / `bust` / `head` / `full` / `shadow`。

## 在网页里怎么用

```html
<img src="assets/sprites/zhudi-half.webp" alt="朱棣">
```

**实际发布版是内联的**：`index.html` 里这张图已经以 base64 写进 `src`（+约 122KB），原因是单页托管只发 index.html，子目录一律 403。换了立绘后重跑：

```bash
python scripts/inline-portrait.py
```

`index.html` 里已经接好：`.portrait` 只在 `speaker === "朱棣"` 时加 `.on` 淡入；图片加载失败会自动隐藏整块，不会破版。

## 已知缺陷（别当成品用）

1. **半身像的左袖被原图裁掉了**——原设定图本身就把袖子切在画框外，不是切图失误。正式立绘请要求画师留出完整袖口。
2. **全身图分辨率低**（原图仅 270×360），放大后有软边，只适合小尺寸站位图。
3. **缺三态**：疯态（最关键的封面图）、甲胄态、夜戏侧影。`zhudi-atlas.json` 的 `pending` 字段列了待补帧。
4. 本图集是**照片质感**，与目标风格（水粉 + 岩彩 + 磨砂）不一致，仅作占位。

## 重新生成

需要 Pillow + numpy：

```bash
python scripts/build-sprite.py
```

脚本会从两张原图重新抠底、裁切、出五帧并合成图集。原图路径可用环境变量覆盖：

```bash
ZHUDI_GREEN=... ZHUDI_WHITE=... ZHUDI_OUT=... python scripts/build-sprite.py
```

抠图用的是「颜色判据 + 边缘连通」：绿幕背景里 G 明显高于 R（实测 G−R 在 17~67），而袍子是棕红（R≥G）、黑发是中性灰，所以能整片抠掉背景，又不会把胸前的青绿色团龙当成背景吃掉——**单纯按色差泛洪会把整件深色袍子一起吃掉，这条路已经试过并失败**。
