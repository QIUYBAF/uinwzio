# uinwzio — ProjectOS workspace

[统一工作制度](00_ProjectOS/README.md)维护跨端规则。[项目路由](00_ProjectOS/CODEX_ROUTER.md)定位当前工程。历史区仅在有明确恢复或维护任务时进入。

## Codex 最短入口

**已有任务 / handoff 已给 Project ID：**

```text
对应 PROJECT_HOME → task files → execute/test → SYNC_BACK
```

不需要先通读本 README、完整 ProjectOS 制度或 ACTIVE_INDEX。

**Project ID 未知：** 读 `00_ProjectOS/CODEX_ROUTER.md`。只有跨项目调度、制度维护或恢复任务才进入完整控制面。

## 人类 / 仓库治理入口

- `AGENTS.md` — Codex / AI 仓库级执行规则
- `00_ProjectOS/CODEX_ROUTER.md` — 最小执行路由
- `00_ProjectOS/README.md` — ProjectOS 制度真源
- `00_ProjectOS/ACTIVE_INDEX.md` — 跨项目状态板，不是常规任务必读
- `00_ProjectOS/REPOSITORY_MAP.md` — GitHub 目录地图
- `00_ProjectOS/projects/` — 各项目唯一 PROJECT_HOME
- `00_ProjectOS/workflows/` — 按需标准工作流
- `00_ProjectOS/STORAGE_AND_RETENTION.md` — 储存与保留规则

## 当前有效区域

| 路径 | 角色 | 默认是否搜索 |
|---|---|---|
| `00_ProjectOS/` | 控制面、PROJECT_HOME、制度、workflow | 精确读取，不整目录扫描 |
| `AgentCut/` | `SW-01 AgentCut` **当前版本入口 / 协议 / 元数据**；先读 `AgentCut/README.md` 确认 latest | 对 SW-01 精确读取，不枚举历史 |
| `CT-06_七智秘闻录/relay/` | 离线导演台，试播与正篇按项目卡区分 | CT-06 工具任务 |
| `.github/` | Actions / CI / 仓库自动化 | 需要时 |
| `90_Legacy/` | 明确归档的历史内容 | 否 |
| 旧知识分类根目录 | Frozen Legacy | 否 |

> AgentCut 特别规则：截至 2026-09-05，唯一 CURRENT 是 **1.0.1 Remaster**；完整轻量源码与测试已在 `AgentCut/`，版本真源为 `AgentCut/agentcut.manifest.json`。旧 0.2/3.x 与 Director 4.x 仅属历史；Drive 中保留的 3.3.1 只作为回退点，不是启动候选。详见 `AgentCut/README.md`。

旧知识分类根目录包括 `其他/`、`化学/`、`思想/`、`教育/`、`数学/`、`文学/`、`术数/`、`电脑/`、`templates/` 以及旧网页生成文件。它们不是当前项目入口；完整规则见 `00_ProjectOS/REPOSITORY_MAP.md`。

## 根目录准入

从 2026-09-03 起，不再随意往仓库根目录新增项目文件夹、测试目录或 `final/latest/new` 类散件。

新内容原则上只能进入：
- `00_ProjectOS/`：项目控制与文本真源；
- 已登记的项目代码或工具目录；
- `.github/`：自动化；
- `90_Legacy/`：归档。

未来新软件项目先建立项目 ID 与 PROJECT_HOME，再决定建立独立 repo 或代码目录，不直接污染根目录。

## 交接与存储

- GitHub 放可公开的制度、项目卡、源码与技术版本。私有文件和页面按 [ProjectOS 分工](00_ProjectOS/README.md)查找，避免在公开仓库留下私有直链或编号。
- 已有项目沿用一份 PROJECT_HOME。按[标准交接](00_ProjectOS/README.md#6-标准交接协议)只传本轮差异，先测受改动影响的部分。版本回溯优先使用 Git 历史。

## 储存安全

大文件不得把 GitHub 变成第二个 Drive。视频、音频交付包、ZIP、可执行程序、模型权重和可再生成构建产物默认由 `.gitignore` 拦截并存入 Drive。

仓库历史若需真正瘦身，必须先完成大对象审计、Drive 真源核验和镜像备份；普通目录整理不得直接 force-push 重写历史。

## Legacy 与主动保留策略

旧根目录保持冻结。明确覆盖历史区的维护按[存储规则](00_ProjectOS/STORAGE_AND_RETENTION.md)核实依赖与保留价值。有历史、展示或复现价值的内容可迁入 `90_Legacy/`，已证实无引用、可重建且无长期价值的旧副本按授权清理。

仓库长期只保留当前可运行代码、当前 Release、必要回退点、代表性里程碑与关键经验，不保存每代完整施工现场。
