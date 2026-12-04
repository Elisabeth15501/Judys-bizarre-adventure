# 协作指南

## 分支策略

- `main`：可发布版本，受保护，不直接提交。
- `feat/xxx`：新功能（如 `feat/day4-7`）。
- `fix/xxx`：修 bug。
- `docs/xxx`：文档与考据。

流程：开分支 → 提交 → Pull Request → 至少 1 人 review → 合并。

## 提交信息

```
feat: 接入第 4-5 日剧情
fix: 修复情报判断后双轴未刷新
docs: 补充张信倒戈的史料出处
```

## 改剧情 / 数值时

1. 剧情文案写在 `docs/07-对话框脚本-*.md`，格式：`▲` 旁白、`【角色｜身份】` 对白、`▷ 选择`、`※` 状态。
2. 改数值前先读 `docs/06-核心玩法-D+E融合.md` 的「双轴数值骨架」，所有系数标【待原型验证】。
3. 改完在本地跑一遍 `python scripts/serve.py`，确认三日流程能走通。

## 历史内容纪律

- 所有展示给玩家的历史信息，必须能归入以下三类之一：
  - `【史实】`：有明确史料支撑，注明出处。
  - `【争议】`：史料或学界有分歧，写清分歧点。
  - `【演绎】`：史料留白、为游戏设计的合理虚构。
- 不编造史料原文、不虚构书名与出处。
- 引用史料请给到篇目（如《明史·成祖本纪》《明通鉴》卷十二）。

## 代码风格

- 当前是单文件 `index.html`，内联 CSS/JS。
- 用 `const`/`let`，避免内联 `onclick`（统一 `addEventListener`）。
- 新增界面文案用中文，历史术语首次出现可括注原文。

## 本地环境

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python scripts/serve.py
```

无需安装第三方依赖。

## 提问

开 Issue，标签用 `question` / `bug` / `content`。
