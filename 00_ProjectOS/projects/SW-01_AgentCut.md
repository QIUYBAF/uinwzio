# SW-01 AgentCut — PROJECT_HOME

**STATUS:** WAITING  
**UPDATED:** 2026-12-09

## 1. 一句话目标
构建 Agent-native 剪辑运行时，让 Codex / ChatGPT Work 以最少上下文定位、启动、编辑和渲染项目，同时保留结构化状态、本地编辑、撤销 / diff / 历史与确定性回退。

## 2. 项目身份 / PROJECT IDENTITY
### 核心体验
Agent 能沿唯一入口迅速发现能力、项目状态和可用后端，执行可审计的非破坏编辑；可选运行时缺失时仍能明确降级，不把环境搜索当成剪辑工作。

### 识别特征
- `agentcut.manifest.json` 是唯一版本真源，`AGENTS.md` 是默认入口。
- `project.json` 或等价 canonical state 是项目真源。
- 语义 / API 操作优先；保留 history、undo、diff 与非破坏资产。
- 先预览 / 本地渲染，再进行昂贵最终渲染。
- Remotion 是可选呈现后端；FFmpeg / Pillow 提供确定性回退。
- 已知 manifest、任务、项目和后端后停止搜索，直接执行。

### 可变化区
- 可增加向后兼容的语义操作、可选后端、诊断与工作流。
- `1.0.x` 只做部署、缺陷、可靠性与兼容性；`1.x.0` 承载兼容新能力；破坏状态 / API 才进入 `2.0.0`。

### 不可无声变化
- 不能从 manifest 之外推断“最新版”，也不能复活旧 0.2 / 3.x 编号。
- 不能把 GUI 点击变成唯一控制面，或因 Remotion 缺失而让项目不可编辑。
- 不能破坏 canonical state、历史 / 撤销 / diff、非破坏资产与确定性回退。
- 状态格式、API 或版本线变化必须记录迁移依据与影响。

## 3. 用户承诺
用户或 Agent 能从下载后的 checkout 直接发现能力、诊断环境、打开 / 创建项目并完成可回退编辑；环境不满足时得到明确的降级路径。

## 4. 当前真源与状态
**Current release line:** AgentCut 1.x  
**LATEST:** 1.0.1 Remaster — Quick Connect  
旧 0.2 / 3.x 为冻结历史；AgentCut Director 4.0 不作为发布基线。

唯一启动路线：
```text
AgentCut/agentcut.manifest.json
→ AgentCut/AGENTS.md
→ python AgentCut/run.py discover
→ python AgentCut/run.py quickstart PROJECT [--create] --task "..."
→ scoped context / preflight / apply
```

1.0.1 已验证：
- full regression 164 / 164；
- 严格 release / version / source 检查；
- Python compile；
- 直接 checkout 的 discover / doctor / quickstart smoke；
- 自动选择 FFmpeg / Pillow，未把仅有 Node / npm 误判为 Remotion。
- 未完成真实 npm + Chromium / Remotion E2E，因此不作相关声明。

### 独立兼容模块与执行规范（2026-12-09）
- Camera25D 1.1.0 源码 `AgentCut/agentcut/camera25d.py`、示例 `AgentCut/examples/camera25d/`、测试 `AgentCut/tests/test_camera25d.py` 已归入唯一代码真源；前后景透视、刚性书页、地面、动态 FOV、dolly zoom、尺寸锁定、跟焦、拉焦及景深。
- 独立模块测试 35/35（本轮重新执行）；未完成 AgentCut 原生集成、完整套件回归、4K 性能验证。以 sidecar + 局部渲染 + static camera 素材导入为当前路径。禁止在已含源码的 checkout 重复应用补丁。
- 统一制片 Skill：`00_ProjectOS/skills/runtime-dispatcher/SKILL.md`；机器入口 `00_ProjectOS/tools/runtime_dispatcher.py`（13 项路由自测通过）。按镜头选择后端，不依赖会话记忆。主 release 仍为 1.0.1，模块版本独立；未修改原生 renderer、schema 或网关。

### 技术维护常设授权（2026-12-09）

遵循 `00_ProjectOS/AGENT_EXECUTION_CONTRACT.md` §3.1。实际制片/开发发现必要技术缺口时，自主实现向后兼容组件、测试并同步 GitHub、更新调用入口，无需单独授权，不因 WAITING 拒绝任务驱动的必要改进。已验收新版本及时更新唯一默认入口与版本真源；未验收扩展不冒充主 release。保留兼容性和回退能力，不启动无关大规模开发。

## 5. 当前唯一交付物
当前主 release 已稳定，保持 WAITING；本次用户授权的独立 Camera25D 和 Runtime Dispatcher 已归档。下一次实际制片需要空间运镜时，在新建测试工程验收 sidecar 导入；Remotion E2E 保留为待具备真实运行时的后续验证，不主动启动。

## 6. 文件真源
- **GitHub:** `AgentCut/` + `00_ProjectOS/projects/SW-01_AgentCut.md`；源码、文档、测试、配置、manifest、版本历史只认这里。
- **Drive:** 不再保存当前源码/文档/repo ZIP。仅允许无法重建的大型资产、必要演示媒体、或 GitHub Release 不适合承载的正式二进制交付。
- **Legacy Drive rollback:** `ROLLBACK_AgentCut_v3.3.1` 暂作为历史回退点保留；其中源码 ZIP / handoff / wheel / validation 的冗余关系尚未完全核验，在确认 Git 历史覆盖前不得整包自动删除。
- **Naming:** 新增正式文件必须遵循 `SW-01__<TRACK>__<MODULE>__<ROLE>[__<SPEC>].ext`。
- **Git history:** 代码版本、旧实现和 release 演进。

## 7. HANDOFF
**DONE:** 1.0.1 Remaster 已通过 164 / 164 回归及直接 checkout smoke；ProjectOS v1.3 已明确 AgentCut 软件源码只归 GitHub，Drive 不再作为源码仓库。  
**NEXT:** 下次需要 2.5D 的实际制片时，运行 Camera25D 测试并在独立测试工程做一次代理导入冒烟验收；保持 WAITING，不主动重渲染正式作品。  
**BLOCKERS:** 当前环境不具备真实 Remotion E2E 条件；Legacy 3.3.1 Drive rollback 是否可进一步瘦身需先核验 Git 历史覆盖。  
**CHANGES:** **WHAT** 明确 GitHub/Drive 路由与 canonical filename；**WHY** 跨 Agent 记忆不互通导致 Drive 混入源码与难以检索；**IMPACT** 后续 AgentCut 源码不再上传 Drive，旧 Drive 内容仅按证据逐步收敛。

## 8. 决策记录
- 2026-09-04 — 1.0.1 Remaster / Quick Connect 成为唯一当前版本。
- 2026-09-07 — 完成身份四项补齐并转 WAITING；可选 Remotion E2E 保留为唯一未来 NEXT。
- 2026-09-09 — ProjectOS v1.3：AgentCut 软件源码/文档/测试只归 GitHub；Drive 仅承载必要大型资产或交付物，新文件强制 Project/Track/Module/Role 命名。

- 2026-12-09 — 用户明确要求保存 Camera25D 全部升级并统一 Runtime Dispatcher；归档已测独立模块、Skill 与计划器，保留主 release 版本，禁止将未验证的原生集成标为完成。

- 2026-12-09 — 用户确认常设技术自主权：实际生产按需开发、验证、同步可复用技术组件并维护当前入口；边界见执行合同第3.1节。

- 2026-12-09 — 作品优先，不强制 AgentCut 总装。新增独立可选 `agentcut/camera25d_planar.py` 与4项相关测试；原35项+新增4项通过。仅适用于平行平面及显式近似景深；不修改精确渲染路径及主release。Runtime Dispatcher 增加 simple 总装（16项路由检查通过）。真实20秒1080p24样片经 Camera25D+平面加速+FFmpeg 生成、480帧解码通过；未验证 AgentCut 原生集成。

- 2026-12-09 — Papercraft 三个可选组件（rig / scene / lighting）及23项通过测试入库，在 V4 真实短片运行。默认锁定已确认消失点；透视建议、人工作图/分层和程序几何验证结合。单图小幅蒙皮、约束深度场与近似 AO，不声称全自动拆件、完整三维或光追。AgentCut 主 release 与原生渲染入口不变。

- 2026-12-09 — 新增可选 `papercraft_stage.py` / `papercraft_parts.py`（17 项新增测试通过），在《记忆的重量》V5 重渲染378帧，独立平面投影、深度测试、局部拆件和表情状态有效运行。固定轴/非相交透明与人工素材约束，未完成全角色绑定或任意三维场景；不修改 AgentCut 主 release/默认 renderer。详见 Cinematic Papercraft 1.3。

- 2026-12-09 — 新增可选 `papercraft_finish.py` 与7项测试，真实接缝保护/透明杂点清理用于 V6；24项相关测试和108次实际素材保护检查通过。保持独立布景与原生接口，不声称完成语义抠图或完整角色绑定；调用见 Cinematic Papercraft 1.4。
