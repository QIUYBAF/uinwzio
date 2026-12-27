# Project OS v1.4 — 统一工作制度

**UPDATED:** 2026-12-28

> 目标：让 ChatGPT / Codex / 本地 / Google Drive / Library / GitHub / B站之间只传递最小必要信息，同时优化执行效率、AI额度、状态同步、关键素材保全及本地网络流量。素材安全、授权、隐私及已确认的交付质量是硬约束；不以节省资源为由丢弃唯一资产或降低交付标准。

## 1. 平台唯一职责

- **GitHub = 工具库 + 控制面**：Skill、程序、Runtime Dispatcher、项目编号、PROJECT_HOME、工作流与技术版本真源。实际任务中的必要辅助工具按执行合同 §3.1 自主开发、验证、及时同步。
- **Google Drive = 素材库 + 作品库**：长期可复用原画/背景/音效/模型等素材、必要可编辑创作工程、母版、最终交付及必要大型发布包。并非只存大文件，不承担源码仓库。
- **ChatGPT Library = AI 工作台**：当前任务卡、轻量参考图/素材、剧本分镜、审片反馈与交接、待归档输入。不是 Drive 的镜像，不另建长期版本库；唯一未同步资产必须保护。三端协作详见 STORAGE_AND_RETENTION.md §2.1。三端技术性组织、工具开发、工作素材选取与必要同步由 Agent 在已授权范围内自主决定和迭代，遵循执行合同 §3.1，不逐项请示。
- **Codex / 本地 = 执行现场**：允许缓存和中间产物，但任何关键决定、状态变化和交付物位置必须显式同步；本地不是长期真源。
- **B站 = 发布终点 + 数据反馈**：发布文件与数据结论回流到 OPS-01，不作为素材仓库。

平台详细路由与文件命名以 `FILE_NAMING_AND_ROUTING.md` 和 `STORAGE_AND_RETENTION.md` 为准。

### 从哪里接手

- 有编号先查对应的 [PROJECT_HOME](projects/)。同号附录按[直达表](CODEX_ROUTER.md)消歧。安排先后查[状态板](ACTIVE_INDEX.md)。
- 授权账号在 Drive 的 `00_项目管理` 打开 `PROJECT_OS_入口（制度真源见GitHub）`。该页保留 Library 快速入口、OPS-01 唯一运营台账、协作记录与制片入口。只找工作卡时可在 Library 查 `00_START_HERE`。
- 公开仓库只写可公开的稳定名称、相对路径与结论。私有直链、文件和页面 ID、原始回执留在对应私有入口。迁移入口前先验证新位置，保留原有权限。

### 主创素材（Creator Assets）

Drive 的 `04_主创素材/` 是跨项目独立的原件保全区，不参与 ACTIVE 制作排程。主创明确指定的原创小说、诗文、角色与世界观设定、手绘、摄影等重要创作原件，分配稳定的 `CREATOR-NN` 藏品编号；原件与 AI 衍生稿严格区分。保护、命名、隐私与维护规则见 [STORAGE_AND_RETENTION.md §2.2](STORAGE_AND_RETENTION.md)。公开 GitHub 仅存通用制度，私有素材与索引归 Drive。

## 2. 记忆边界：默认不共享

[Google Agent 协作流程](workflows/GOOGLE_AGENT.md)规定 Gemini 在授权项目内自主巡检、分析、审片及维护私有索引、质检记录和草稿的范围。复用已有相关触发，账号权限与排程不变。

ChatGPT 云端项目/个人上下文与 Codex 的项目线程、repo 和本地会话默认视为**不同记忆域**。制度上禁止假设“另一个端已经知道我们聊过什么”。

跨端连续性依靠显式外部状态层：
1. `PROJECT_HOME`：长期项目事实、固定规则与当前状态；
2. 本轮 `DELTA + TASK + acceptance criteria`：执行增量；
3. `SYNC_BACK`：Codex / 本地 / Agent → 控制面的结果增量；
4. canonical filename：文件本身携带 Project / Track / Module / Role；
5. Git / Drive：代码与大型文件的实际真源。

只有 PROJECT_HOME 缺失、不可访问或首次建立项目时才需要较完整 HANDOFF。正常后续会话不要重复整个聊天历史。

**项目状态查项目卡与实际证据。** 维护端、Codex、新对话和其他 Agent 不得只根据聊天历史、时间戳或“看起来像最终版”来推断状态。

## 3. 项目编号与跨端命名

所有地方使用同一编号：
- CT-*：内容/视频系列
- IP-*：原创 IP / 世界观项目
- SW-*：软件/工具开发
- OPS-*：运营/发布/复盘
- LAB-*：研究/学习/实验

ChatGPT group、Codex 本地目录、Drive 文件夹、GitHub 项目卡都以同一编号开头。编号稳定优先于项目显示名稳定。

正式上传文件使用：
`<PROJECT_ID>__<TRACK>__<MODULE>__<ROLE>[__<SPEC>].<ext>`

TRACK 表示业务分支/期数/子项目，不是 Git branch。上传前必须先完成 canonical rename；未能确定归属的新输入只能进入 `99_待整理` 并标 `UNASSIGNED / NEEDS-HUMAN`。

## 4. 状态机

项目业务状态：`ACTIVE / WAITING / DONE / ARCHIVE`。

- ACTIVE 表示有明确的推进范围。排期按最近一次已确认的周决策，候选主项目最多 3 个，同时只开 1 个重制作，另可有 1 个低负担备选。运营维护、赛前就绪等须注明范围，不能凭 ACTIVE 开工。跨周保留原交接，不自动生成新一周的安排。
- WAITING：保留但不主动消耗算力。
- DONE：已完成，等待发布/复盘/收尾。
- ARCHIVE：停止搜索，除非明确恢复。

同步状态：`SYNCED / UNSYNCED / NEEDS-HUMAN`。

- SYNCED：关键状态、产物和位置已经写入 canonical 真源。
- UNSYNCED：某端已经产生实际变化，但尚未完成跨端落盘。
- NEEDS-HUMAN：唯一性、归属或引用关系确实无法可靠自动判断。

`UNSYNCED` 项目不得自动归档、删除关键资产或宣告交付完成。

## 5. 项目入口文件

每个项目必须有且只有一个权威 `PROJECT_HOME`（集中在 `00_ProjectOS/projects/`）。已知 Project ID 的任务直接读取它；不需要先读所有全局制度。

PROJECT_HOME 控制在约 100 行以内，只记录：
1. 项目目标与观众/用户承诺
2. 固定风格或不可破坏约束
3. 当前业务状态与必要同步状态
4. 当前主交付和唯一 NEXT，等待中的项目写触发条件
5. 标准工作流
6. 完成定义（DoD）
7. 文件真源位置
8. 当前交付物/母版位置
9. 最新交接摘要
10. 最近关键决定与 CHANGES

详细聊天史、长日志、旧方案不塞进 PROJECT_HOME，只链接到日志或归档。

## 6. 标准交接协议

[开工交接](CODEX_HANDOFF_TEMPLATE.md)沿用 `PROJECT_ID + DELTA + TASK + ACCEPTANCE`。外部动作补一句 `AUTH_SCOPE`，只传已有授权和仍需审批的关口。已有同一作品、版本和目标的在途工作时，先核对原负责人和已交结果，直接续做差异。

[收尾回传](CODEX_SYNC_BACK_TEMPLATE.md)沿用 `RESULT / CHANGED / TEST / OPEN / NEXT / SYNC_BACK`。沿用原交接或回执，简单修改可用一句话。不同检查人给出的建议先留在各自记录，只有项目卡的 NEXT 表示当前接续动作。没有后续事项可写 `NONE`。

### Write-before-exit

1. **有实质变化才回写。** 交付前核对项目、用途、版本和命名。按既有授权和保留规则保存必要产物，回读目标、版本与访问范围。只同步发生变化的事实。状态、NEXT 或长期规则改变时更新对应项目卡。
2. **先说明查了哪一份。** 先按作品、版本、用途对照交付清单与原回执。只看过某个目录，或发现跳号，就写“本处未见”并查负责端。清单明确要求且在应交位置核实缺少，才判该项缺件。未核实的验收项继续保留，必要检查未通过不能放行。
3. **分清完成与同步。** 例如本地已核、私有交接已回读、母版未归档可同时成立。必要同步失败保全原件并标 `UNSYNCED`，写明待补位置和下一步。未要求复制的工作副本不触发上传。投稿与换源按[发布流程](workflows/PUBLISH.md)核对。

## 7. 文件生命周期

`INBOX -> ACTIVE -> DELIVERY -> KEEP / DELETE`

- 临时文件先进 `99_待整理/99_收件箱`。
- 正式上传前必须按 `FILE_NAMING_AND_ROUTING.md` 重命名。
- 中间文件只保留能继续工作的最小集合。
- 发布后长期保留：必要源/母版、最终成片、封面、字幕/脚本、PROJECT_HOME、必要授权/素材说明。
- 可再生成缓存、重复导出、旧 Handoff、无意义 AI 中间图可以删除；不确定项进入 NEEDS-HUMAN。
- 软件项目的源码/文档/测试/Git 历史只认 GitHub；Drive 中 GitHub 已覆盖的源码快照应清理。

## 8. Codex 最小路由（Usage 防浪费）

详细规则以 `CODEX_ROUTER.md` 为准。默认原则：**已知 ID 直达，未知 ID 才路由。**

### 已知 Project ID
1. 读取唯一 PROJECT_HOME；
2. 读取 TASK 直接相关的代码/文件；
3. 执行与最小相关测试；
4. 按 canonical naming + platform routing 落盘；
5. 回传 SYNC_BACK。

不默认读取：根 README、完整 ProjectOS README、ACTIVE_INDEX、其他 PROJECT_HOME、历史 notes。

### 未知 Project ID
1. 用 `CODEX_ROUTER.md` 映射；
2. 只有归属确实模糊时才读 `ACTIVE_INDEX.md`；
3. 仍然无法定位时才逐级扩大搜索。

### 搜索升级
`已知路径 -> 项目内搜索 -> 当前工作区 -> 全仓恢复搜索`

一旦 PROJECT_HOME、TASK、验收标准和目标文件都明确，就停止“继续了解情况”，转入执行。

禁止把 Library 根目录历史散件、Drive 根目录、Frozen Legacy 或整个 GitHub repo 当作每轮默认搜索起点。

## 9. AI 默认行为

AI 接手已有项目时：
1. 已知编号就直接读 PROJECT_HOME；
2. 不重新询问已写明的信息；
3. 不因为换模型/线程/平台就重做已验证成功的风格或架构；
4. 先完成最小可靠交付，再升级；
5. 先跑最小相关测试，再按风险扩大回归；
6. 发现混乱优先修入口、索引、文件名和真源，不进行无依据的大规模搬家；
7. 新创意默认进入 INBOX/WAITING，不自动抢占 ACTIVE；
8. 同一会话已读取且未变化的控制文档不重复读取；
9. 不依赖自身对另一个 Agent/线程的记忆；冲突时以 PROJECT_HOME + canonical 文件 + Git/Drive 实物为准。

### 9.1 Agent 自主执行契约（v1.4 增量）

`AGENT_EXECUTION_CONTRACT.md` 是 ProjectOS 对 Agent 自主执行、重复确认与授权边界的统一规则真源。它补充而不取代原有的文件命名、存储保留、项目身份与项目专属限制：

- `AGENTS.md` 只保留简短的默认执行边界和按需入口，避免每轮加载长制度。
- `PROJECT_HOME` 可按需记录 `ACTION_SCOPE`（AUTO / REVIEW / BLOCK / BASIS），项目明确限制优先于一般默认值；旧项目不强制批量补写。
- 只有任务含外部写入、授权模糊或持续重复确认时，才需要加载详细契约。
- 连接器权限、平台强制审批、dots 自定义规则、Codex 本地配置各自独立；ProjectOS 不产生新的账号访问权。
- 本次升级不改变任何项目既有发布审批关口，也不放宽 `STORAGE_AND_RETENTION.md` 对唯一资产与 UNSYNCED 文件的保护。

其余 v1.3 模块规范保持有效；v1.4 是增加执行契约层，不是重构现有存储或项目结构。

### 9.2 资源调度与成本控制（2026-12-07）

- 执行策略、模型与工具投入、停止条件及资源反馈统一以 [AGENT_EXECUTION_CONTRACT.md 第8节](AGENT_EXECUTION_CONTRACT.md) 为准；轻量任务不默认升级模型或启动额外 Agent。
- 文件保留、云端直传、本地传输预算及大文件审批统一以 [STORAGE_AND_RETENTION.md 第7节](STORAGE_AND_RETENTION.md) 为准。按资产现有位置和真实执行路径选路，不把云端模型等同于云端文件传输。
- 已有项目入口、交接协议和维护排程继续使用；资源信息只在必要时附加到现有 SYNC_BACK，不新增平行台账或重复规则全文。各端权限和真实计量能力独立；未知标明未知。
- 周维护关注实际效率损失、重复消耗、同步冲突、唯一资产风险和不必要本地传输，优先解决有证据的关键瓶颈。无实质问题只报告 healthy。

- 「按默认规程上传审片」直接执行 [STORAGE_AND_RETENTION.md 第7节默认审片规程](STORAGE_AND_RETENTION.md)：现有获授权私有审片站低流量预览优先，Drive 专用预览兜底、保留母版，Library 只留轻量审片资料与反馈；提供流量估算，不重复询问普通审片规格。

### 9.3 创意生产协议（2026-12-10）

复杂创作默认采用 Chat（创意草样/脚本）→ 本地 Work（技术转译）→ Codex（主执行）→ Chat + 用户审片。独立 dot Grace 同时承担长期管理、云端并行工作和 Codex 不足时的备用执行；Chat Pro 可在适合的独立任务中合并阶段。按实际额度、环境与能力简并，不假设无限额度或跨端记忆共享。

跨 AI 环境的创意、技术转译、接棒与恢复任务按需读取 [Creative Pipeline Protocol](skills/creative-pipeline/SKILL.md)；它位于 Runtime Dispatcher 之上，延用既有 PROJECT_HOME、DELTA/TASK/ACCEPTANCE 与 SYNC_BACK，不复制动态状态，不改变审批、权限和排程。

「按照 ProjectOS 保存」（含 Project OS 等同义写法）直接执行该协议的保存快捷指令及现有归档规则；Agent 在已授权范围内自主沉淀必要成果与经验，不逐项请示，不做三端镜像。

## 10. 系列连续性规则

已经定型的内容系列，把“观众预期得到的影视体验”视为产品接口。除非有明确数据、制作问题或创作理由证明需要改变，否则下一期默认继承：视觉语言、角色设定、镜头/剪辑语法、节奏区间、字幕/声音体系与核心叙事气质。

改变这些规则必须写入 `CHANGES`，说明原因和预期收益；实验优先局部 A/B，而不是整期突然换体系。

## 11. 增量维护与现有排程

“每日增量”是检查最近 7 天新增/修改内容的操作方式，不代表已经存在独立的每日自动任务。实际执行以现有启用排程或用户明确的维护请求为准，详细规则见 `STORAGE_AND_RETENTION.md` 第 8 节。

下列为制度登记的时段（Asia/Shanghai）。实际启用情况按执行端核实。
- 每周一 11:00「B站周决策会」：项目优先级决策，并在同一轮完成 ProjectOS 完整周维护与结构检查。
- 每周四 19:00「周中存储整理」：轻量跨平台增量整理。

不另设周日全检或重复的每日维护任务；文档更新不等于创建或修改自动化。维护检查项：
- 检查候选主项目是否超过 3 个、同时重制作是否超过 1 个；
- 各项目卡的 NEXT 是否唯一，状态板有无把旧周计划、审片建议或定时记录写成新任务；
- 检查最近新增文件是否符合 canonical filename；
- 优先按文件名 + PROJECT_HOME 判断归属，不用聊天记忆猜测；
- Drive/GitHub 是否出现多个“最新版”；
- GitHub 已覆盖的软件源码/文档是否仍冗余留在 Drive；
- DONE/旧版本是否应提取代表性成品与经验后删除完整副本；
- 是否存在重复存储或无意义中间产物；
- UNSYNCED 项目只报告并收敛，不自动归档/删关键文件；
- 证据充分时可直接删除可重建、重复、过期且无引用的内容；唯一资产、当前版本和最终成品不得自动删除。
- 无实质问题只报告 `healthy`，不为维护制造文件。

修改路由、项目卡或交接模板后，可在仓库根目录运行 [`python -B 00_ProjectOS/tools/check_project_os.py`](tools/check_project_os.py)（Python 3.9+，只读）。检查根目录 README、AGENTS、制度与项目卡以及 workflows 直属 Markdown 中常见私有定位信息，核对直达表、状态板、项目卡状态、NEXT 与回传字段。只查结构，业务事实和实际权限仍由对应证据确认。日常制作无需运行。

## 12. 当前物理结构

### Library
`00_工作台 / 10_内容项目 / 20_软件项目 / 30_运营 / 40_学习研究 / 90_归档 / 99_收件箱`

Library 根目录历史散件按 Legacy 处理，不参与正常检索。

### Drive
`00_项目管理 / 01_进行中 / 02_发布交付 / 03_原始素材 / 04_主创素材 / 90_归档 / 99_待整理`

### GitHub
常规执行逻辑入口：`CODEX_ROUTER.md -> PROJECT_HOME -> task files`。

仓库治理入口：`README.md / AGENTS.md -> 00_ProjectOS/README.md / FILE_NAMING_AND_ROUTING.md / REPOSITORY_MAP.md`。

历史根目录文件默认 Frozen Legacy，除非任务明确要求恢复。
