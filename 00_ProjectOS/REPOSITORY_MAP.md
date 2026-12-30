# Repository Map — GitHub 目录地图

**UPDATED:** 2026-12-28

本文件回答一个问题：**这个仓库里什么是当前工作区，什么只是历史遗留？**

## 1. 当前工作区（默认只看这里）

### `00_ProjectOS/`
项目控制面与制度真源。

- `README.md`：统一工作制度
- `ACTIVE_INDEX.md`：当前项目入口
- `projects/`：各项目唯一 PROJECT_HOME
- `workflows/`：标准工作流
- `skills/runtime-dispatcher/SKILL.md`：制片技术路由真源；`tools/runtime_dispatcher.py`：轻量执行计划器
- `skills/cinematic-papercraft/SKILL.md`：插画主导的电影化混合动画制作方法、镜头验收和 V3 案例；由 Runtime Dispatcher 按需调用
- `skills/creative-pipeline/SKILL.md`：跨端创意、转译、接棒和归档协议；按需调用
- `skills/procedural-ink-art/SKILL.md`：程序黑白插画与场景美术规程；Runtime Dispatcher 按需调用，非已安装统一引擎
- `skills/quad-retopology/SKILL.md`：Blender 已有模型四边面重拓扑、追环和测量。角色头部见 [专项验收](skills/quad-retopology/PROJECT_OS.md)，来源 YILING0013，MIT。
- `STORAGE_AND_RETENTION.md`：跨平台储存规则
- `REPOSITORY_MAP.md`：本文件

### `AgentCut/`
`SW-01 AgentCut` 当前代码与技术文档目录。

这是历史原因保留的短名称；在所有 ProjectOS / Drive / Library / handoff 中仍以项目 ID `SW-01` 标识。除非单独执行迁移任务，不为了目录美观重命名此路径，避免破坏构建、workflow 或既有引用。

### `CT-06_七智秘闻录/relay/`
现有 CT-06 导演台代码入口；由该项目 PROJECT_HOME 管理，不列为 Frozen Legacy。

### `.github/`
GitHub Actions 与仓库自动化。属于当前基础设施。

### `AGENTS.md`
Codex / AI 的仓库级执行规则。

### `README.md`
人类与 AI 的根入口。

## 2. 归档区

### `90_Legacy/`
已经明确归档的旧制度、旧分类说明和未来迁移后的历史内容。

默认行为：**不搜索、不修改、不用于新项目决策**，除非任务明确要求恢复历史资料。

## 3. 根目录历史遗留区（冻结 Legacy）

以下目录来自本仓库早期作为个人知识库/网页分类系统的时期：

- `其他/`
- `化学/`
- `思想/`
- `教育/`
- `数学/`
- `文学/`
- `术数/`
- `电脑/`
- `templates/`
- 以及与旧网页生成体系直接绑定的根文件，如 `index.*`、`build.py`、`gen_css.py`、`make_indexorg.py` 等。

这些内容当前统一标记为 **Frozen Legacy**：

1. 不属于 ProjectOS 活跃项目；
2. 不作为 Codex / ChatGPT 正常检索入口；
3. 不继续往这些目录加入新项目资产；
4. 普通任务不改。只有明确覆盖该区的维护才按[存储规则](STORAGE_AND_RETENTION.md)核实依赖、保留价值和清理授权。
5. 有明确历史、展示或复现价值的内容才迁入 `90_Legacy/legacy_site/`；无价值且无依赖的内容直接删除。

## 4. 根目录准入规则

从 2026-09-03 起，**禁止随意新增顶层目录或散落文件**。

允许的新增内容原则上只能进入：

- `00_ProjectOS/`：制度、PROJECT_HOME、workflow、索引；
- 已有明确的软件代码目录（当前为 `AgentCut/`）；
- `.github/`：CI / Actions；
- `90_Legacy/`：明确归档。

若未来新增独立软件项目，应先建立项目 ID 和 PROJECT_HOME，再决定是否创建独立 repo；不要直接在本仓库根目录生成 `new-project`、`test2`、`final` 一类目录。

## 5. AI / Codex 默认搜索边界

正常任务已知 Project ID 时，直接读取对应 PROJECT_HOME，再进入任务相关文件；未知 ID 时先用 `CODEX_ROUTER.md` 映射，只有归属确实不清楚才读 `ACTIVE_INDEX.md`。完整规则见 `CODEX_ROUTER.md`，不再要求每轮串行读完全局控制面。

`PROJECT_HOME -> TASK 相关文件 -> 执行/验证 -> SYNC_BACK`

下列路径只用于 ProjectOS 治理、跨项目冲突或恢复任务，不是普通项目的必读链：

`README.md / AGENTS.md -> 00_ProjectOS/README.md / REPOSITORY_MAP.md -> 相关 PROJECT_HOME`

**禁止在正常任务中递归扫描 Frozen Legacy 根目录**；只有明确的历史恢复或依赖审计任务才按范围进入。

## 6. 当前推荐视觉结构

```text
uinwzio/
├─ README.md
├─ AGENTS.md
├─ .github/                 # CI / automation
├─ 00_ProjectOS/            # 控制面 / PROJECT_HOME / workflow
├─ AgentCut/                # SW-01 当前代码
├─ CT-06_七智秘闻录/relay/    # CT-06 导演台
├─ 90_Legacy/               # 已归档历史
└─ [Frozen Legacy roots]    # 旧知识库，仅暂存，默认忽略
```

这不是最终物理迁移结果，而是**当前唯一逻辑结构**。后续治理应一次性完成依赖审计、必要迁移、引用修复与无价值内容删除，不让 Frozen Legacy 成为永久垃圾场。
