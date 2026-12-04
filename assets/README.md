# assets/ · 美术资源

三层目录，一层一件事：**背景是照片，UI 是透明贴图，sprites 是角色切图**。

```
assets/
├── bg/        场景背景（16:9 全幅，无透明）
├── ui/        界面贴图（透明底，多为九宫格可拉伸件）
└── sprites/   朱棣立绘切图（见 sprites/README.md）
```

## bg/

| 文件 | 尺寸 | 用途 | 代码里的场景键 |
|---|---|---|---|
| `bg-02-street-day.webp` | 2048×1152 | 北平街市·白天 | `street-day` |
| `bg-02-street-night.webp` | 2048×1152 | 北平街市·入夜（日终、被识破） | `street-night` |
| `bg-05-hall.webp` | 1920×1080 | 燕王府内（后堂／寝室／门廊／西角门／后苑） | `palace` |

场景键由剧情里的地名自动判定（`燕王府` → palace，`北平` → street-day，`结束／结局` → street-night），
不用逐句配图。判定表在 `index.html` 的 `SCENE_RULES`。

## ui/

| 文件 | 尺寸 | 用途 | 接法 |
|---|---|---|---|
| `ui-01-paper.png/.webp` | 1870×1219 | UI-01 纸本对话框底 | 九宫格 `border-image … 108 fill / 24px round` |
| `ui-02-button.png/.webp` | 1273×278 | UI-02 金按钮·常态 | `background-size:100% 100%` |
| `ui-03-button-hover.png/.webp` | 1273×278 | UI-03 金按钮·悬停 | 同上，悬停时换图 |
| `ui-14-frame.webp` | 1536×1536 | UI-14 整体底纹（暗绿渐变＋四角描金） | 覆盖全屏，`mix-blend-mode:multiply`，opacity .42 |
| `cutout-preview.png` | — | 抠图自检图（暗底／棋盘格／米白底三联） | 不进游戏，只用于验收 |

PNG 是原件（改图用），WebP 是进游戏的那份。**别把 PNG 接进页面**——纸底 PNG 2MB，换 WebP 只要 148KB。

## 素材来源与再生成

- 抠图：`python scripts/cutout-ui.py`（需要 Pillow + numpy）。
  白底贴图不能按亮度直接算 alpha：AI 图的白底是 245~255 的噪点，还混着伪透明棋盘格，
  按亮度算会把棋盘格留成一格格灰印。脚本用「四角泛洪判背景 + 边界反解 alpha」，
  细节写在脚本头部注释里。
- 背景入库：`python scripts/prep-backgrounds.py`，只做尺寸统一与转码，不调色。
- 内联：`python scripts/inline-assets.py`（`--restore` 还原成路径）。

## 缺什么

见 `docs/12-美术清单.md` 的「已交付清单」与「还缺的」两段。当前最要紧的是 **CH-02 朱棣疯态**——
全作封面、街上装疯的所有戏都指着它，现在只能用人像占位。
