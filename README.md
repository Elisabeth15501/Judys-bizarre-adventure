# Judys-bizarre-adventure · 北平十四日

> 一款以「靖难之役前十四天」为背景的**沉浸式历史生存解谜**游戏。
> 你是燕王朱棣。皇帝是你的侄子，他已经废了五个叔叔，下一个是你。

[![冒烟测试](https://github.com/Elisabeth15501/Judys-bizarre-adventure/actions/workflows/smoke.yml/badge.svg)](https://github.com/Elisabeth15501/Judys-bizarre-adventure/actions/workflows/smoke.yml)

**线上试玩**：<https://elisabeth15501.github.io/Judys-bizarre-adventure/>

---

## 这是什么

建文元年（1399）六月，燕山百户倪谅告变，朝廷下诏逮捕燕府官校。朱棣开始装疯——在北平的街上抢酒食、卧地不起、盛夏围炉喊冷。

本作把这段史料做成一个**每日循环**：

- 每天清晨收到一条来自全国的情报（真 / 假 / 半真）
- 白天在市井里装疯，同时查证这条情报
- 入夜被朝廷试探，判断情报真假
- 判断对了多活一天，判断错了可能当天就被识破

**核心张力**：演得像，就查不到；查得深，就容易露。

历史结论不藏：朱棣最终夺位成功，建文帝下落不明。你玩的不是"会不会赢"，而是"这一次我能不能活到那一天"。

---

## 快速开始（本地运行）

### 方式一：Python（推荐，零第三方依赖）

**Windows**

```bat
dev.bat
```

**macOS / Linux**

```bash
chmod +x dev.sh
./dev.sh
```

脚本会自动：创建 `.venv` 虚拟环境 → 启动本地静态服务器 → 打开浏览器。

默认地址：<http://localhost:8000/>

**手动方式**

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python scripts/serve.py
```

### 方式二：Node（可选）

```bash
npx serve .
```

> 本项目是**纯静态单文件**（`index.html`），没有构建步骤。任何静态服务器都能跑。

---

## 项目结构

```
Judys-bizarre-adventure/
├── index.html                 # 游戏本体（单文件自包含：贴图与立绘全部内联，双击即玩）
├── scripts/
│   ├── serve.py               # 本地开发服务器（Python 标准库）
│   ├── playtest.js            # 冒烟测试：驱动原型走完三条分支
│   ├── minigame-test.js       # 小游戏点击链路测试（独立页）
│   ├── inline-minigame-test.js # 小游戏端到端测试（真正驱动 index.html 覆盖层）
│   ├── cutout-ui.py           # 白底贴图抠透明（纸本 / 金按钮），带三底自检图
│   ├── prep-backgrounds.py    # 背景入库：统一尺寸 + 转 WebP
│   ├── inline-assets.py       # assets/ 引用 ↔ data URI 互转（--restore 还原）
│   ├── build-sprite.py        # 朱棣立绘切图（五帧 + 合图 + 坐标）
│   ├── inline-portrait.py     # 立绘内联（历史遗留，现由 inline-assets.py 统一管）
│   └── shot.js                # 无头 Chrome 截图，按场景出图，用来看 UI 有没有跑偏
├── prototype/
│   └── minigames.html         # 小游戏独立验证页（先调手感，再接主线）
├── assets/
│   ├── bg/                    # 场景背景（BG-02 日/夜、BG-05 燕王府）
│   ├── ui/                    # 界面贴图（UI-01 纸本、UI-02/03 按钮、UI-14 底纹）
│   └── sprites/               # 朱棣立绘精灵图（切图 + 合图 + 坐标 JSON）
├── docs/                      # 策划与考据文档
│   ├── 00-总览与决策指南.md
│   ├── 01-历史考据.md
│   ├── 02-方案D-时间循环市井生存.md
│   ├── 03-方案E-市井推理.md
│   ├── 04-方案F-王府密室解谜.md
│   ├── 06-核心玩法-D+E融合.md
│   ├── 07-对话框脚本-第1至3日.md
│   ├── 08-对话框脚本-第4至7日.md
│   ├── 09-市井解谜小游戏方案.md
│   ├── 10-人物设定表-美术用.md
│   ├── 11-小游戏实现指南.md
│   ├── 12-美术清单.md          # 给美术的完整工单（风格圣经 + 资产表 + 已交付清单）
│   └── images/                # UI 参考截图 + 美术合并参考图
├── .github/
│   ├── ISSUE_TEMPLATE/        # 缺陷 / 剧情提案模板
│   ├── workflows/smoke.yml    # 每次推送自动跑冒烟测试
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── CODEOWNERS
├── dev.bat                    # Windows 一键启动
├── dev.sh                     # macOS / Linux 一键启动
├── requirements.txt           # Python 依赖说明（无第三方依赖）
└── README.md
```

---

## 当前进度

| 模块 | 状态 |
|---|---|
| 历史考据 | 已完成（见 `docs/01-历史考据.md`） |
| 核心玩法（D+E 融合） | 已完成（见 `docs/06-核心玩法-D+E融合.md`） |
| 可点击原型 | **第 1–7 日可玩**（`index.html`，v0.6） |
| 小游戏 | **第 2 日《验引》、第 3 日《听书》已接进主线** |
| UI 贴图化 | **v0.6 换真图**：纸本对话框（UI-01）、金按钮（UI-02/03）、整体底纹（UI-14）已替掉 CSS 合成 |
| 背景 | **3 张实景已进游戏**：北平街·日／夜、燕王府内；按地名自动切图 |
| 立绘 | 朱棣五帧已入库；府内戏出场，街市戏隐藏；仍是占位图，等 CH-02 疯态 |
| 美术资产 | 背景与核心 UI 已交付，其余见 `docs/12-美术清单.md` 的「已交付清单」 |
| 第 8–14 日 | 待开发 |
| 数值平衡 | 已有初步标定，待实机跑通过率后收敛 |

### 已实现的七天，玩法各不相同

| 日 | 史实锚点 | 玩家面对的问题 |
|---|---|---|
| 1 | 倪谅告变 | 第一次上街，学怎么演 |
| 2 | 于谅、周铎瘐死 | 今天要不要和昨天演得一样；**支线《验引》查盯梢者的路引** |
| 3 | 湘王阖宫自焚 | 借丧事演疯、照旧、或**去瓦子听书（《听书》小游戏）** |
| 4 | 抽调三护卫三千人 | **交兵 / 拖 / 藏**，这是第一次真两难 |
| 5 | 张昺谢贵探病、盛夏围炉 | 当面被试探，一句话答错就露 |
| 6 | 葛诚密告 | **在三个自己人里指认内应**，手里的证据卡来自第 2 日查到的东西 |
| 7 | 燕使入京被齐泰所讯 | 使者开口之后，怎么收尾 |

准备度按**十四日目标 300** 标定，七日走完大约在一半上下。

### 小游戏怎么接在主线上

小游戏对外只暴露一个函数、一个回调，主流程不知道它内部怎么玩：

```js
runMinigame("yan-yin", function(r){
  (r.clues || []).forEach(c => S.clues[c] = true);
  S.exp += r.exp || 0;  S.prep += r.prep || 0;
  afterYanYin(r);            // 回到对话
});
```

**铁律：找不到实现就静默回调。** 任何分支都不能让玩家卡在无路可走的地方。

两条信息链是通的：第 2 日查出的「假路引」会在**第 6 日变成证据卡**（有证据的指认是推理，没证据的是抽签）；第 3 日听懂的三个法子会在**第 5 日的表演里减暴露度**。

---

## 美术贴图怎么接进来

`index.html` 里的图全是内联的（`data:image/webp;base64,…`）——WorkBuddy 的单页托管只发 `index.html`，子目录一律 403。原件都在 `assets/`，改图走三步：

```bash
python scripts/inline-assets.py --restore   # data URI 换回 assets/ 路径，CSS 才读得懂
# …改图 / 换图…
python scripts/inline-assets.py             # 重新内联（index.html 会到 1.6MB 上下，正常）
```

新素材入库：

- 白底贴图先抠透明 → `python scripts/cutout-ui.py`。它会顺手输出 `assets/ui/cutout-preview.png`（暗底／棋盘格／米白底三联），**白毛边在这张图上一眼就能看出来**。
- 背景 → `python scripts/prep-backgrounds.py`，统一尺寸转 WebP，不调色（原图的明暗已经是设计的一部分）。
- 想看一眼效果 → `node scripts/shot.js`，无头 Chrome 按场景出四张到 `.tmp/`：标题、府内、街市选项、入夜。

UI 有三条不能破的规矩：

1. **纸本是九宫格**：`border-image: url(ui-01-paper) 108 fill / 24px round`。换纸必须重新量 108 这个切点（它对应四角那两道细描边的位置），否则描边会变粗或断开。
2. **按钮靠独立贴图换悬停**，不用 `filter: brightness()`——那会把文字一起漂白，而真金的反光不只是变亮。
3. **别在贴图件上再叠 `clip-path`**：两套造形叠一起会出双层边。旧的 CSS 纸边、切角多边形已经删干净了。

---

## 跑一次冒烟测试

改完剧情后，先跑这三个再提交：

```bash
node scripts/playtest.js            # 三策略走完七日
node scripts/minigame-test.js       # 独立页：两个小游戏点得动
node scripts/inline-minigame-test.js # 覆盖层：接进主线后仍然点得动
```

`playtest.js` 用最小 DOM 桩驱动 `index.html`，按三种策略各走一遍，确认从第 1 日能点到切片结尾。
`inline-minigame-test.js` 更进一步——它**不跳过小游戏**，而是在桩里真的把 5 张核查卡点完、把 10 句书听到底，确认覆盖层弹得出、点得动、结算结果写进了状态、关掉之后主线还能走。

三者退出码非 0 就说明链路断了——CI 会跑同一套。

---

## 多人协作

见 [CONTRIBUTING.md](CONTRIBUTING.md)。

要点：

1. **不要直接改 `main`**，开分支 → Pull Request；`main` 已开分支保护，需 1 个 review。
2. 剧情、数值改动请同步更新 `docs/` 下对应文档。
3. 所有历史信息必须带三级标注：`【史实】／【争议】／【演绎】`。
4. 提交前跑 `node scripts/playtest.js` 和 `python scripts/serve.py`。
5. 提 Issue 用模板：缺陷走「缺陷报告」，加剧情走「剧情 / 史料提案」（会强制填史料依据）。

---

## 史实纪律

- 不编造史料、不虚构出处。
- 装疯属实（《明史·成祖本纪》"佯狂称疾"）；"走呼市中、夺酒食"出自清代《明通鉴》，细节可能经文学加工，游戏内标【争议】。
- 建文年间属明初，禁止晚明符号（灯市口、棋盘街书市、《皇都积胜图》、成化瓷、宣德炉）。
- 不美化夺权、不贬损建文；湘王自焚等只做叙事暗示。

---

## 部署

推送到 `main` 后，GitHub Pages 自动从仓库根目录发布。

线上地址：<https://elisabeth15501.github.io/Judys-bizarre-adventure/>

---

## 许可证

尚未确定。在正式确定前，请勿将本项目代码或文档用于商业用途；如需引用，请先联系维护者。
