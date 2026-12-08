# Craft 生图工具暴露调查

> 版本：v1.0｜产出时间：2026-12-08｜owner：甄可行（tech-planner）
> 性质：**纯只读技术调查**。未改任何游戏文件，未调用任何付费生成，未改 docs/18/22/23/24/26。
> 方法：读本机 Craft MCP 已安装源码与 WorkBuddy 连接配置 + 尝试只读工具调用；凡调用失败如实记录，不以源码推断冒充实测。

---

## 0. 结论速览（主理人先看）

| 项 | 结论 |
|---|---|
| aigc 可用类型实测值 | **未取到**。本子会话里 `craft_game_info` 与 `craft_assets_*` 都不可见、不可调（见 §1）。不能报"实测值" |
| 源码层 aigc 类型目录 | 从已安装 v0.1.35 `resource-catalog.mjs` 读到 8 种 kind：`image / image_edit / static_mesh / skeletal_mesh / music / video / sprite_sheet / animation`；`sfx / effect / text_animation` 明确 unavailable（sfx 平台已禁用） |
| **阻塞根因** | **不是"工具存在但没暴露给对话"，而是当前实际运行的 v0.1.35 服务端二进制根本没有注册 `craft_assets_*` 工具**——17 个已注册工具里 0 个 assets；`craft_game_info` handler 的返回对象里也没有 `aigc` / `library` 字段 |
| 重连能否解决 | **不能（在当前 v0.1.35 下）**。重连/重启只重建连接，不会给服务端增加未注册的工具。真正的恢复路径是**升级到注册了 assets 工具的新版**，见 §3 |
| 决策建议 | **选 (b) 本轮先只出 prompt 规格 + 后期脚本方案，不生成**；把生图作为"待工具升级"的 P1 并行项，不绑死 17:00。见 §5 |

---

## 1. 任务 1：craft_game_info 的 aigc / library 字段实测

### 1.1 实际调用结果（如实记录）

| 尝试 | 调用 | 结果 |
|---|---|---|
| ToolSearch 精确名 `mcp__craft__craft_game_info` | 工具发现 | 返回的却是无关的 `mcp__sheetagent__run_command`，**craft 工具未被发现** |
| ToolSearch 关键词 `craft_game_info / aigc / library` | 工具发现 | 返回 TeamCreate / LibraryUpload / LSP，**无 craft 任何工具** |
| DeferExecuteTool `mcp__craft__craft_game_info`（空参） | 只读调用 | `Error: Tool 'mcp__craft__craft_game_info' is not an available deferred tool in this run` |
| DeferExecuteTool `craft_game_info`（空参） | 只读调用 | `Error: Tool 'craft_game_info' is not an available deferred tool in this run` |

> **重要差异**：主理人在主会话里 `craft_game_info` 可见可调；本子会话（team 子 agent）的工具白名单更窄，连 `craft_game_info` 都不可见。这是两个层面的问题叠加：
> 1. **子会话层**：我这边所有 craft 工具不可见——只影响我能否亲自调用，不影响主理人。
> 2. **服务端层**（关键，见 §2）：即使在主会话，`craft_assets_*` 也调不到，因为服务端没注册。

### 1.2 源码层 aigc 类型目录（非本会话实测，来自已安装源码）

从 `dist-server/game-workflow/resource-catalog.mjs` 的 `generationTypes` 与 `assetCapabilities()` 读到：

| kind | assetType | pipeline | 可用 |
|---|---|---|---|
| `image` | Texture2D | image_2d_text | ✅ |
| `image_edit` | Texture2D | image_2d_text_image | ✅ |
| `static_mesh` | StaticMesh | model_3d_props | ✅ |
| `skeletal_mesh` | SkeletalMesh | model_3d_character | ✅ |
| `music` | SoundWave | music_generate | ✅（与"短音效已下线但 music 可生成"一致） |
| `video` | Video | video_generate | ✅ |
| `sprite_sheet` | PaperFlipbook | sprite_sheet_generate | ✅ |
| `animation` | AnimSequence | mocap_generate | ✅ |
| `sfx` | — | — | ❌ `Platform GenerateSfx is disabled.` |
| `effect` | — | — | ❌ 需 UE，无浏览器粒子适配器 |
| `text_animation` | — | — | ❌ 请求无 resource_name，无法安全恢复不确定提交 |

`image` 可选模型：`hunyuan_3_0 / seedream_5_0_pro / gemini_flash`；尺寸 `1024×1024 / 1024×768 / 768×1024 / 1280×720 / 720×1280`；支持 `transparent:true`。

> **口径纪律**：上表是**源码目录值**，不是 `craft_game_info.aigc` 的返回实测值。二者当前无法对齐——因为 v0.1.35 的 `craft_game_info` 根本不返回 `aigc` 字段（§2.2）。

---

## 2. 任务 2：不可见根因与恢复路径

### 2.1 服务端只注册了 17 个工具，`craft_assets_*` 一个都没有

对当前实际运行的包逐层核对：

| 检查点 | 路径 | 结果 |
|---|---|---|
| 实际运行的 runtime | `installations/388bad49a8fc5f2aa2eafda2.json` → `anchor` | `@craft_eco/craft-mcp@0.1.35`，build_id `a862c111cd10e4e69778bc594e7fa155a8ff34a48b18c5ed7c87f042863778df` |
| 实际运行的入口 | 同上 `.entry` | `runtimes/0.1.35-eb1c81c6e06bd4a4/.../bin/craft-mcp.mjs` |
| `server.mjs` 注册的 `tool('craft_*')` | `dist-server/mcp/server.mjs` | **恰好 17 个**：`craft_update_check, craft_update, craft_game_info, craft_game_prepare, craft_game_release, craft_game_check, craft_task_status, craft_task_cancel, craft_game_review, craft_game_deliver, craft_game_upload, craft_game_upload_status, craft_game_text_review, craft_preview_stop, craft_auth_open, craft_auth_status, craft_auth_logout` |
| `craft_assets_generate/import/search/status` 字符串 | 全 `dist-server` | **0 命中** |
| schema 片段文件 | `dist-server/mcp/asset-tools.mjs` | 文件**存在**（定义了 `generationFields/importFields/searchFields` 等 schema），但**没有任何文件 import 它**（`grep -rn "asset-tools" dist-server` → 0 命中），因此不会被注册 |
| 宿主缓存的工具清单 | `~/.workbuddy/mcp-tool-list.json`（12-07 23:03） | 17 个 craft 工具，`craft_assets` 命中数 **0** |

**结论**：`craft_assets_*` 是"**文档与 schema 片段存在、但服务端入口未接线**"的状态。这不是客户端过滤，也不是连接没信任——重连不会让未注册的工具出现。

### 2.2 `craft_game_info` 返回对象里没有 `aigc` / `library`

`server.mjs` 的 `case 'craft_game_info'` 返回字段逐项读过：`version, server_id, channel, runtime, update, host, mcp_produce_location, workspace, workspace_layout, platform, engine, supported_engines, context_binding, project_install, version_status, pending_hosts, conflicting_hosts, integrity, preparation, registration_required, occupancy, project_context, project, preview, llm, draft_upload, publish_in_web, concurrency, lifecycle, instructions, context, installed_contexts`。

**没有 `aigc`，没有 `library`**。全 `server.mjs` grep `aigc|library` → 0 命中。

这直接解释了为什么 skill 文档要求"先读 `craft_game_info.aigc`"却做不到：**文档描述的是另一个版本的行为，与本机 v0.1.35 实现不一致**。

### 2.3 版本对比：0.1.33（npx 缓存）也只注册 17 个

`~/.workbuddy/plugins/cache/.../craft-game-maker/0.1.33-wb.../.mcp.json` 指向 npx `@craft_eco/craft-mcp@0.1.33`（该插件在 settings.json 里 `enabledPlugins["craft-game-maker@..."] = false`，即**已禁用**）。本机 npx 缓存里的 0.1.33：

- 同样只注册 17 个 `craft_*` 工具（无 assets）；
- 但 `server.mjs` 顶部 `import { CraftAigc } from '../upstream/craft-aigc.mjs'` —— **0.1.35 里这个 import 消失了**。

即：0.1.33 有上游 AIGC 客户端对象但没有暴露成工具；0.1.35 连对象 import 都移除，只剩 schema 片段与文档。**启用旧插件不是恢复路径**（版本更旧、且会与全局 craft 同名冲突）。

### 2.4 连接配置现状（排除"未授权/未信任"假设）

| 检查项 | 实际值 | 判定 |
|---|---|---|
| `~/.workbuddy/mcp.json` 的 `craft` | `type:stdio`，launcher + `--workspace C:\Users\elisa\CraftGames`，`CRAFT_CLIENT_IDE=workbuddy`，`CRAFT_SERVER_ID=craft`，`CRAFT_WEB_URL=https://craft.qq.com`；**无 `disabled:true`** | 已启用 |
| `~/.workbuddy/mcp-approvals.json` | 存在 `...::craft` 审批记录 | 已信任 |
| installation `connection_verification` | `version 0.1.35 / build_id a862c111… / active_verified`，`confirmed_at 2026-12-08T01:19:39Z` | 已核验 |
| `runtimes/.connections/launcher-*.json` | pid 63400，同上 build_id | 进程在跑 |
| npm registry | `latest` tag = 0.1.34；已 published 0.1.35；本地装的就是 0.1.35 | **无更新可升**（0.1.35 已是现有最高） |

### 2.5 用户可执行的具体步骤（按有效性排序）

> 说明：前两步能恢复"连接层"问题，但**不能**让 `craft_assets_*` 出现（服务端未注册）。列出是为了排除假设与留证据，不承诺结果。

| 步骤 | 具体操作 | 预期 / 实际效果 |
|---|---|---|
| 1. 验证主会话工具面 | 主理人在**主会话**（非子 agent）执行 ToolSearch `craft_assets_generate`；再用 `craft_game_info`（空参）读返回，确认有无 `aigc` 字段 | 大概率：assets 工具仍搜不到、`aigc` 字段仍缺失 → 坐实服务端未注册 |
| 2. 断开重连 Craft 连接器 | WorkBuddy → 设置/连接器 → 找到「游点灵 Craft」→ 断开 → 重新连接；重连后用主会话 `craft_game_info` 重新核验 `version/build_id/active_verified/host`。注意 skill 规定：**WorkBuddy 重连仍旧时，从托盘完整退出再打开**，只有出现信任提示才确认 | 重建连接、刷新工具缓存；**不会新增未注册工具**。若重连后仍只有 17 个工具，即可定论 |
| 3. 重启宿主 | 完全退出 WorkBuddy（托盘图标退出，不是关窗口）→ 重新打开 → 重复步骤 1 | 排除会话级工具白名单残留；同样不新增服务端工具 |
| 4. 检查上游是否有新版 | 待 Craft 上游发布**注册了 assets 工具**的新版后，按 craft-update skill 用 `craft_update_check(request_key)` → `craft_update(mode:auto)` → 下次启动/重连生效 → 用 `craft_game_info` 核对新 `version/build_id` | 这才是真正能解锁的路径；当前 npm 上 0.1.35 已是最高，暂无可升版本 |
| 5. 不要做的事 | 不要启用已禁用的 `craft-game-maker@0.1.33` 插件顶替：版本更旧、同名 `craft` 会与全局配置冲突；不要手动改 `~/.workbuddy/mcp.json` 指到未核验包 | 避免把连接搞坏 |

---

## 3. 任务 3：契约风险——若只能在 Craft Web 生图，能否接回单文件 index.html

### 3.1 规范原文（AigcWiring.md + AssetUrl.md）

| 约束 | 规范原句 / 含义 |
|---|---|
| 产物写平台地址 | "生成资源保留原始 URL，库资源保留原始 Path"；按 `config_file` 与 `slot` 写入配置，**配置更新不代表素材已被游戏使用** |
| 禁止 curl 下载 | craft-game-maker SKILL.md："已有 AIGC 任务用 `craft_assets_import` 按 resource_id 导入，**禁止另行 curl 下载或重复付费生成**" |
| 不用 AssetId 冒充 resource_id | "不能把 AssetId 当作生成任务的 resource_id" |
| 运行时解析 | 运行时用 `resolveAssetUrl(path, {cdnBaseUrl})` 解析相对资源，`cdnBaseUrl` 取 `game-runtime.json` 的 `cdnBase`；保留 HTTP/data/blob 语义 |
| 本地素材边界 | "用户提供的本地素材可作为项目资源使用；平台导入的远端素材保持其返回地址，**不为平台资源另造本地副本**" |

### 3.2 对本项目的结论

**结论：不能把 Craft Web 生图结果直接接回当前这个自包含单文件 `index.html`。** 三条独立理由：

1. **交付形态冲突**：本作 `index.html` 1.6 MB 的立绘/背景全是 `data:image/webp;base64,…`（README §美术贴图怎么接进来；`inline-assets.py` 管互转）。Craft 平台规范是"产物保留原始 URL + 由运行时 `resolveAssetUrl` 解析 + 配置里写 config_file/slot"——这是**多文件 + 配置驱动**的工程，与"单文件内联"是两套交付模型。平台远端素材要求保持返回地址，不允许为平台资源另造本地副本；要内联就必须下载，而规范禁止 curl 下载生成产物。

2. **拿到 result_url 也缺导入工具**：即使主理人在 Craft Web 页面拿到 `result_url`，规范要求的下一步是 `craft_assets_import(resource_id)` 写入平台配置——而 `craft_assets_import` 与 `craft_assets_generate` 同样**未注册**（§2.1）。也就是说：**生出来也导不进**。只剩一条"把 URL 硬编码进 index.html img src"的路，但这既违反 AssetUrl 语义约束，又让单文件依赖外部 CDN 可用性（参赛作品在评审环境断网即白屏）。

3. **"未公开发表"与可复现性**：平台 URL 是评审时可访问的远端资源，稳定性不由本仓控制；而当前 base64 内联方案双击即玩、离线可跑，是可复现性优势。

**可行折中（若将来工具恢复）**：用 `craft_assets_generate` 生成 → `craft_assets_status` 拿 result_url → `craft_assets_import` 导入平台配置 → 在**Craft 项目工程内**用配置驱动方式运行（不是继续维护本地单文件）→ 按 AigcWiring 完成"配置正确 + 真实截图验证"再记完成。这是一次**交付模型迁移**，不是往 index.html 里贴个 URL。

---

## 4. 任务 4：决策建议（a 等工具 vs b 只出规格）

| 选项 | 前置条件 | 对 17:00 节点的影响 | 结论 |
|---|---|---|---|
| **(a) 等用户重连后走 Craft AIGC** | 需要上游先发布"注册了 `craft_assets_*`"的新版；当前 0.1.35 无此工具、npm 无更高版。**重连/重启不满足前置** | 时间不可控，可能无限期阻塞；且即使生成成功，还要做 §3 的交付模型迁移，不是当天能收口 | ❌ 不建议作为主线 |
| **(b) 本轮只出 prompt 规格 + 后期脚本方案，不生成** | 无额外前置；art-director 已有 docs/18 去 AI 味提示词与 docs/23 配乐规划（均为规划/待实装口径） | 不阻塞 17:00 第一版上传；第一版按现有 7 日可玩 + 已内联素材走 | ✅ **建议采纳** |

**建议执行方式**：

1. **本轮（17:00 前）**：AIGC 相关产出冻结在"规格层"——art-director 的 prompt 与后期脚本照 docs/18/23 走，状态标"待生成/规划"，**不写"已用 Craft 生成"**，不调用任何付费生成。
2. **并行排查**：主理人按 §2.5 步骤 1–3 在主会话留一次证据（工具面截图 + `craft_game_info` 返回），若仍无 assets 工具，就把"升级 Craft 到注册 assets 工具的版本"登记为 P1 依赖，不再等。
3. **待工具恢复后**：按 §3 的迁移路径评估是否把整作迁到 Craft 配置驱动工程；是否迁移属**产品/交付模型决策**，需用户与主理人裁决，不由我单方面改单文件架构。
4. **诚信口径**：提交材料里 AI 能力陈述只写"真实在用"的——Craft 平台自动化验证（check/review）、AI 多专家协作可写；**AIGC 生图若未实际生成，一律不得写入**。

---

## 5. 需主理人裁决 / 用户确认

| # | 问题 | 为什么必须问 |
|---|---|---|
| Q1 | 采纳选项 (b) 吗？即本轮不生成、17:00 按现有内联素材交第一版 | 决定 AIGC 是否成为 17:00 阻塞项 |
| Q2 | 若将来 Craft 工具恢复，是否接受"从单文件迁到 Craft 配置驱动工程"的交付模型变更 | 这是架构级决策，牵动 README/换图三步/离线可玩等既有约定 |
| Q3 | 主会话里 `craft_game_info` 的返回能否贴一份给 art-director 存档 | 我子会话取不到，需主会话补一次实测证据，坐实 `aigc` 字段缺失 |

---

## 7. 主会话补充实测：重连 + 登录 + 版本核验（2026-12-08 11:36 GMT+8）

> 用户明确要求"重新连接 Craft MCP、确认最新版、看能否调用生图资源"。以下全部为**主会话真实工具调用结果**，非源码推断。此节由主理人执行并记录。

### 7.1 逐项实测

| 步骤 | 调用 | 实测结果 |
|---|---|---|
| 1. 连接器状态 | `list_installed_plugins` | `craft-game-maker@workbuddy-connector-plugins-official`：`connected` / `bound:true` / `enabled:true`，mcpServer=`craft-game-maker` |
| 2. 主动重连 | `reconnect_plugin` | **`tools_unavailable`** — "授权或主机连接本身不会让工具在本会话可用；不要为网络/发现失败重复请求授权" |
| 3. 登录态（重连后） | `craft_auth_status` | **`authenticated:false`**，`/api/auth/me` → **HTTP 401「未登录」**，`backend_code:10104`，`auth_mode:local_page` |
| 4. 版本核验 | `craft_update_check`（无 name） | 当前 = 远端 = **0.1.35**（build `a862c111`），`update_available:false`，`integrity_matches`，`active_verified`，`reconnect_required:false`，channel=stable |
| 5. 用户登录后 | `craft_auth_open` → 用户本机输入 Token → `craft_auth_status` | **`authenticated:true`**，user_id `99191`，昵称"流放岭南的一粒沙"，roles=`[creator]` |
| 6. 登录后工具发现 | `ToolSearch` 关键词 + 精确名（两命名空间） | 出现**两套** Craft 工具：`mcp__craft__*`（17 个）与 `mcp__craft-game-maker__*`（流程工具）；**两套均无 `craft_assets_*`** |
| 7. 精确名核对 | `ToolSearch` 精确查 8 个名字（`craft_assets_generate/import/search/status` × 2 命名空间） | **8 个全部 0 匹配**，只模糊命中无关的 `craft_update_check` / `craft_auth_status` / `craft_game_check` / `craft_game_upload_status` |

### 7.2 对 §2.4 的修正

§2.4 说"连接配置现状（排除未授权/未信任假设）"——那排除的是**连接层审批**（`mcp-approvals.json` 已信任）。本次实测发现的是**另一层**：Craft 后端账号登录态（`craft.qq.com/api/auth/me`）当时是 401 未登录，与连接层无关。两者不矛盾。

### 7.3 结论（比 v1.0 更硬）

- **版本**：0.1.35 已是 stable 最新，`update_available:false`，无更高版可升。用户"确保最新版"的要求已满足——无需升级。
- **登录**：已从 401 未登录恢复为 `authenticated:true`（真实登录，非缓存）。
- **生图工具**：在"版本最新 + 登录成功 + 重连过 + 两个命名空间"四项条件全部满足后，`craft_assets_*` **仍然 0 个**。这彻底排除了"登录态导致工具隐藏"的最后一种可能，坐实 §2.1 的根因——**服务端未注册，与客户端状态无关**。
- **决策**：§4 的选项 (b) 维持不变——本轮不生成，AIGC 产出冻结在规格层。提交材料不得写"已用 Craft 生成"。
- **WorkBuddy 自带 `ImageGen` / `VideoGen`**：工具发现里确实存在，但这是 WorkBuddy 通用生图能力，**不属于游点灵 Craft 的 AIGC 资源**，不满足用户"用游点灵资源生成"的约束；如要用需单独报积分消耗并取得用户同意，且要重新评估 docs/18 去 AI 味适配。

---

## 6. 我域边界声明

- 本调查**未改** `index.html`、`docs/18/22/23/24/26` 及任何游戏文件；未调用 `craft_update` / 任何生成工具。
- `docs/27` 为本轮唯一新增文件。
- aigc kind 目录、工具注册数、配置状态均带来源路径可复核；**凡未实测的一律标注"源码层/非实测"**，不冒充实测值。
