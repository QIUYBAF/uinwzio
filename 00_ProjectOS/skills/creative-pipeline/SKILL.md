---
name: creative-pipeline
description: Creative Pipeline Protocol for Chat, local Work, Codex and independent dots. Use for creative briefs, technical translation, execution routing, cross-agent handoff and recovery when a production environment or quota is unavailable. Preserve creative intent and ProjectOS canonical state.
version: 1.0.0
updated: 2026-12-10
---
# Creative Pipeline Protocol · 1.0
创意生产协议：创意 → 技术转译 → 执行 → 审片 → 经验回流。

## 1. 适用范围与优先级
本协议是 Runtime Dispatcher 之上的执行环境编排层，不是另一套工具路由、项目状态、存储制度或权限合同。遵守 PROJECT_HOME、AGENT_EXECUTION_CONTRACT（尤其 §3.1、§8）、STORAGE_AND_RETENTION、FILE_NAMING_AND_ROUTING；用户已确定的创意与验收优先。已知 ID 直达 PROJECT_HOME；只读取本轮相关 Skill。纯创意讨论不自动开启生产、渲染、发布或并行任务。

## 2. 角色与默认主链路
| 角色 | 职责 | 交付物 |
|---|---|---|
| 用户 / 主创 | 灵感选择、作品目标、审美判断、最终验收及资源边界 | 已确认创意与反馈 |
| Chat | 创意工作室：集思广益、研究、脚本、分镜与高层视觉意图 | CREATIVE_BRIEF（草样，不是 Codex 施工提示词） |
| 本地 Work | 技术导演 / Creative Compiler：查实际本机环境、项目、素材与 Skill，转译创意成可直接执行的工程指令 | EXECUTION_BRIEF |
| Codex | 主执行节点：编程、素材处理、动画、剪辑、渲染、自检与交付 | 可运行工程、作品、验收证据与 SYNC_BACK |
| 独立 dot（Grace） | 长期管理、运营、维护、云端并行生产；Codex 不可用时的备用执行者，可在能力已核实且确有必要时协调子代理 | 实际成果、恢复点、SYNC_BACK |
| Chat Pro | 可用时承担独立高难度任务，或在简并流程中兼任技术转译与执行 | 可验证成果或明确阻塞 |
默认复杂作品：用户 + Chat → 本地 Work → Codex → 用户 + Chat 审片。Grace 可并行处理独立、互不冲突的素材准备、核查、网站及归档，亦可接棒执行，不只是监工。技术方案可替换，已确认的创意不得因实现便利而擅自改变。

## 3. 按可用性与资源简并
| 条件 | 路由 |
|---|---|
| 复杂制作，本地工具与额度均可用 | Chat → 本地 Work → Codex |
| Work 不可用/额度不足 | Chat 兼技术导演 → Codex；显式记录未核实本地前置条件，由执行端核查 |
| Codex 不可用/额度不足 | Chat 或可用 Work 形成最小执行单 → Grace 原生云电脑/工具；可用子代理只承担明确独立子任务 |
| Work 与 Codex 均不足 | Chat → Grace；适合云端资产及可用工具支持的任务 |
| 独立、短小或可在单会话完成 | Chat / Chat Pro 直接完成，不为形式而分三段 |
| 任务依赖本地独有素材、GPU、不可移植插件或私有凭据，且本地不可用 | 仅执行云端可独立完成的部分，保全已有工作，余项 OPEN；不得冒充完整替代 |
优先选足够且已验证可用的路径，而非机械选最强模型或最多 Agent。Grace 的独立额度是资源路由上的优势，不视为永久无限承诺；具体额度、模型、云电脑、子代理、连接器能力以当前实际可用为准，未知记 UNKNOWN。Grace 接棒优先使用自身原生执行能力，另行启动 Work/Codex 可能消耗相应额度；不通过换节点绕过平台拒绝、登录限制、收费或授权边界。不自动启动新收费任务，不默认并行重做同一成果。

## 4. 三类最小交接
### A. CREATIVE_BRIEF（Chat → 技术导演）
- PROJECT_ID / TRACK（已知则写明；新想法按现行 INBOX/WAITING 规则，不虚构编号或自动抢占 ACTIVE）。
- GOAL / AUDIENCE：作品想表达什么、观众要获得什么体验。
- CREATIVE_INTENT：风格、概念、脚本、分镜/关键画面、节奏、声音；只写有意义的需求。
- LOCKED / FLEXIBLE：已确认的不可破坏约束 vs 允许技术导演自主决定之处。
- INPUT_REFS：原素材、已有项目和真实参考入口；未知不编造。
- ACCEPTANCE：画面、声音、内容事实、交付质量等可验收目标。
不要求用户提前决定实现库、命令、逐帧参数；技术建议可以是非绑定备选。创意稿不是执行授权，也不是已执行结果。

### B. EXECUTION_BRIEF（本地 Work / 简并技术导演 → 执行者）
沿用既有 PROJECT_ID + DELTA + TASK + ACCEPTANCE + 必要 AUTH_SCOPE；附真实环境预检、可复用资产与具体路径/版本、相关 Skill 链接、工具与执行顺序、目标交付规格、测试与审片方法、阻塞与允许的替代。实际视频任务按 runtime-dispatcher/SKILL.md 选每镜头后端，不为了使用某工具制造需求。执行提示词可以直接交给目标环境，不把未核实路径或工具写成事实。只读必要上下文，不复述完整聊天史。

### C. SYNC_BACK / 接棒（执行者 → 控制面 / 下一节点）
沿用 RESULT / CHANGED / TEST / OPEN / NEXT / SYNC_BACK。记录实际执行节点、对应代码 commit/工程版本、素材及产物位置、已验证范围、未通过项、最近成功可恢复点、必要资源事实。NEXT 唯一且具体。只在相关状态改变时同步 PROJECT_HOME。已成功的部分默认复用，不从头做。交接时确认现有写入者停止或分配互不冲突的模块，避免覆盖未提交更改；新执行者核验当前真源、可读资产、依赖与验收，再继续未完成项。子代理成果由主执行者统一核验，不能把子任务启动/报告当成成品。

## 5. 三端持久化与闭环
- GitHub：唯一规则/Skill/程序/技术版本与 PROJECT_HOME 真源；仅公开适宜的技术内容。短入口引用本 Skill，不复制规则全文。
- Drive：私有、长期可复用素材、必要可编辑工程、母版与正式交付；遵循既有目录、命名、权限和传输预算。原有项目管理入口保存短路由。
- Library：当前 CREATIVE_BRIEF / EXECUTION_BRIEF、轻量参考、审片与恢复交接；原有 Start Here 保存短路由。不是 Drive 的镜像或第二份状态台账。
- 本地与云电脑是执行现场，可能重置，关键不可重建资产必须及时按既有 write-before-exit 规则同步并回读；失败标 UNSYNCED，保全文件。
- 审片使用现行低流量规程，依据实际可播文件/关键帧/音轨与验收证据；只按反馈修改必要部分，复用已验证成果。变更技术方案记录理由，不变更创意目标。验收与同步完成即停止，必要经验归 canonical Skill 或项目记录。
不假定 Chat、Work、Codex、dot 共享记忆、文件、登录或工具。未验证访问/上传/渲染不声称成功。此协议不改变任何发布审批、删除保护、权限或现有排程。

## 6. 调用条件与验收
跨 AI 环境的创意生产、技术转译、额度/环境不足导致换执行者，以及长期协同维护时读取本文件一次。普通单端任务可直接执行。验收：高层意图与工程指令分离；可确认接棒路径；未丢失创意/验收/关键资产；有真实可验证产物或明确 OPEN；同步可回读。执行端选择允许因证据、成本或能力改变而迭代；变更规则在 GitHub 更新、另外两端仅维护路由。新增规则不等于安装 Skill、改变产品额度或创建自动化。

### 保存快捷指令（2026-12-10，用户确认）
用户说「按照 ProjectOS 保存」「按照 Project OS 保存」或同义指令，即要求按既有规则实际归档本轮应保留的成果、技术经验与交接，而不是只提供保存建议。按用途确定 canonical 真源、Project ID、命名和最小必要同步；规则/可复用工具与项目状态归 GitHub，正式素材和交付归 Drive，当前草样、必要参考和交接归 Library；三端入口引用真源，不要求每份文件三端复制。执行者在已授权范围内可主动识别并保存具有长期复用价值的规则、经验、独有资产、关键成果和必要恢复点，无需用户逐项提醒；纯讨论不自动启动生产任务，避免保存整段聊天、重复文件及可再生成缓存。先核验现有版本与归属，保留已确认决定，写入后回读并报告实际同步结果；失败保全并标 UNSYNCED。具体边界仍以执行合同、存储保留及项目限制为准，不扩大共享、收费或删除权限。

## CHANGES
- 2026-12-10 v1.0：根据用户确认的 Chat → 本地 Work → Codex 主链路、Grace 独立备用执行与并行长期工作，以及 Chat Pro 简并路径，建立可跨端恢复的协作协议。与现行 Runtime Dispatcher/执行合同/三端规则兼容。
