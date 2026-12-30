---
name: runtime-dispatcher
description: Mandatory ProjectOS routing for video production, animation, dynamic comics, MVs, science visualization, editing, camera work and proxy/final rendering in Chat, Work and Codex. Select the cheapest verified-capable backend per shot, preserve AgentCut project state, and do not silently degrade required effects.
---
# Runtime Dispatcher · 1.0

## 作品优先，工具可替换（2026-12-09）

Runtime Dispatcher 是决策规范，不是强制工具清单。AgentCut、Camera25D、Remotion、FFmpeg、Adobe、CapCut 及其他工具均可依实际质量、可用性和成本替换、停用或改进；不要为了使用工具而制造额外任务。简单剪辑可使用可复现 FFmpeg 总装，不必恢复完整 AgentCut；复杂工程仍保护其现有可编辑状态，迁移需验证一致性。路由器的 `assembly_mode: simple` 优先 FFmpeg，默认 `structured` 保持原 AgentCut 路由；其他确实更优的实现可由 Agent 按本原则选择并记录证据，不把路由器未列出误判为工具禁止。用户创作目标、质量与既有授权边界不变。

## 唯一执行入口
用户提出制片、修改镜头或视频交付任务时，读取本文件（同一任务只读一次），然后按 PROJECT_HOME 的限制和本轮验收要求执行。不得把本 Skill 当作平台授权或自动安装。纯讨论不执行生产。

1. 定位 Project ID / PROJECT_HOME、已有可复用素材、验收规格和素材所在端；本地独有大素材或本地 GPU 任务优先本地，已有云端资产优先原有授权云端。不为切换执行端重复上传或下载。
2. 只检测本轮需要的能力：AgentCut 用 `python AgentCut/run.py discover` / `backend` / 必要时 `doctor`；FFmpeg 要有实际可执行文件，Camera25D 要有源码、Python 3.11+、NumPy/Pillow、FFmpeg，首次使用或版本/环境变化运行其最小测试；Remotion 必须以真实可用后端为证，Node/npm 存在不算；Blender 必须可运行，角色动画还要有适用 rig；Adobe / CapCut 及 AI 视频必须先确认所需工具、素材权限和实际费用。未知=不可用，不自动安装重依赖或消费付费额度。
3. 按镜头而非整片选择主渲染器。能用简单工具做好不启动复杂工具。把已核实能力与镜头类型交给 `python 00_ProjectOS/tools/runtime_dispatcher.py route_request.json`；脚本不能运行时，严格沿用下表并返回同样的 ready / preview_only / blocked 判断。脚本只规划，不执行工具，也不自行检测连接器或授予权限。
4. 需要结构化编辑时由 AgentCut 建立/维护 project.json 和时间轴；简单总装可直接走 FFmpeg，保存可复现的镜头清单、素材路径、剪辑/音频参数和脚本；完成镜头资产后导入、剪辑、处理音轨字幕；优先局部代理、审片、修正必要镜头；验收通过才按正式规格重新渲染对应镜头，FFmpeg 统一编码/检查。不要把代理超分称作母版。现有项目优先 scoped context → preflight → apply，保护 history / undo。
5. 最小回写：实际环境、选中的每镜头后端、关键降级/阻塞、版本与验收证据、sidecar/工程入口。只保存独有素材与可编辑真源，不重复归档可重建缓存。同步与发布服从 ProjectOS 现行权限和预算。

## 技术自主权与复用闭环（常设）

实际制片任务包含必要的技术选型、调用已有 Skill/组件、开发缺失的辅助工具、相关测试及符合 ProjectOS 的 GitHub 同步，不需要逐项指定或批准。先复用，再补缺。交付前将可复用源码、必要测试、触发条件、用法、依赖及限制写入 canonical 位置并更新调用入口；单镜头重建逻辑归内容项目。验证后才替换稳定默认入口，未验收实现保持非默认，旧版本由 Git 历史保留；失败保全并标 UNSYNCED。详见 `00_ProjectOS/AGENT_EXECUTION_CONTRACT.md` §3.1。

素材从 Drive 原有 canonical 路径按需取用，GitHub 提供工具和规则，Library 提供当前轻量参考、必要的高频工作素材、交接及审片反馈；本地/云端为执行现场。依据执行合同 §3.1，Agent 可自主选择并调整三端技术性组织、按需同步和保留工作副本，无需普通技术操作的逐项授权；按实际环境核实可读性，不假设 Chat/Work/Codex 自动共享 Library 文件。按 `00_ProjectOS/STORAGE_AND_RETENTION.md` §2 关联三端，不做镜像，不为读取上下文搬运母版。

## 专项制作 Skill（按需）

实际制作插画主导的动态漫、奇幻/旅行动画、抒情 MV，或涉及多深度环境、电影化运镜、角色融合、三维道具时，读取 `00_ProjectOS/skills/cinematic-papercraft/SKILL.md` 一次，再按本表选择后端。该 Skill 负责镜头制作与视觉验收；本 Dispatcher 仍负责工具/环境调度。纯基础剪辑无需加载；不强制更改系列风格。

当实际制作纯程序黑白插画、1-bit 漫画背景、版画式遗迹或高反差场景资产时，按需读取 `00_ProjectOS/skills/procedural-ink-art/SKILL.md`。静态绘制优先 Python/Pillow 二值画布；动画按既有 spatial/basic 等路由合成。该 Skill 是美术与验收规程，不是已安装的统一绘图引擎；不新增强制 route kind，不自动调用图像生成模型，不改变现有系列风格。

已有 Blender 模型需要重拓扑、整理边流或核验布线时，按需读取 [quad-retopology](../quad-retopology/SKILL.md)。角色头部另见 [眼口与表情检查](../quad-retopology/PROJECT_OS.md)。脚本根目录为该 Skill 所在目录。只有参考图时先完成形体制作，普通渲染无需启动重拓扑。

## 路由表
| kind / job | 首选 → 可用替代 | 限制 |
|---|---|---|
| basic：静态插画/基础裁切/简单推拉/实拍剪辑 | FFmpeg | AgentCut 调度剪辑、编解码；不用重型引擎 |
| spatial：分层透视、地面脚印、刚性书页、FOV、dolly zoom、跟焦、DOF | Camera25D → 已具备适用场景能力的 Blender | FFmpeg 只能做获准的二维预览，不等价；缺失真实空间能力则 blocked |
| motion_graphics：公式、图表、动态排版、矢量及复杂转场 | Remotion | 获准时用 AgentCut 简化预览；复杂效果不可冒充已完成 |
| three_d：物理实验、真实三维物体/光影/任意旋转 | Blender | 无可用后端则 blocked |
| character_motion：复杂肢体/打斗/自然表演 | 已有适用 Blender rig → 经授权 AI 视频 | 不擅自发起付费生成 |
| image_cleanup / speech_enhancement：确需外部高级修图、扩图、抠图、人声增强 | Adobe | 基础本地处理足够时不列该 job；连接器能力以实测为准 |
| auto_caption | 可用 AgentCut ASR → CapCut | 检查双语、时间码、说话人 |
| template_effects | CapCut | 仅确需模板/成熟商业效果时；保护原工程 |
| 总装、时间轴 / 最终编码 | 结构化 AgentCut；简单 FFmpeg / FFmpeg | 按作品需求选择，保留可编辑真源 |

## Camera25D 固定入口（SW-01）
- 当前独立模块 1.1.0：`AgentCut/agentcut/camera25d.py`。含前中后景统一投影、逐像素深度遮挡、地面、刚性铰链、平滑推拉横移、动态 FOV、希区柯克变焦、尺寸锁定、跟焦、拉焦、有限孔径景深。AgentCut 主 release 仍以 manifest 为准（当前 1.0.1）。
- 代码已经入库，checkout 中存在时绝不再应用旧补丁。接口参考 `AgentCut/examples/camera25d/OPTICS_zh.md` 和 `README_zh.md`；文档里的旧补丁安装步骤只适用于尚无源码的旧 checkout。
- 从 AgentCut/ 执行：`python -m pytest -q tests/test_camera25d.py`；需要示范时在独立新目录运行 `python examples/camera25d/make_optics_demo.py --out ./optics_sandbox`。优先验证并渲染目标 sidecar 的局部代理：
  ```sh
  python -m agentcut.camera25d SHOT.json --validate --width 320 --height 180 --fps 8 --duration 2
  python -m agentcut.camera25d SHOT.json --output SHOT_proxy.mp4 --width 320 --height 180 --fps 8 --duration 2
  ```
- 示例规格需按实际镜头与画幅调整；低分辨率保持目标宽高比。保留 sidecar、纹理和参考构图；用 AgentCut add-asset / add-scene 导入烘焙镜头，原生 camera 保持 static、无二次裁切缩放；已有工程编辑采用受控预检/事务。正式单镜头重渲染用对应画幅/FPS，不使用代理代替母版。
- 景深仅在有叙事动机时启用；代理 9/17 samples，少量质量静帧 33/65；强模糊若重影应提高采样或减小光圈。镜头原地旋转、动态视频纹理、曲面纸张不支持；必要时走 Blender。原生 Renderer、Remotion、schema、网关/缓存尚未接入，不得声称支持自动原生 2.5D 渲染。

### 可选平行平面加速器

`AgentCut/agentcut/camera25d_planar.py` 的 `PlanarRenderer(scene).render(t,width,height,approx_dof=...)` 使用原 Camera25D 位置、投影和尺寸锁定；仅支持固定轴对齐的前向平行平面，依赖可选 OpenCV。非相交层用深度排序及预乘透明合成；景深为每平面弥散圆尺度的 Gaussian 近似，非原多光线积分，调用必须显式 `approx_dof=True`。倾斜、铰链、曲面、相交几何或需精确景深时使用原渲染器；默认不改变旧行为。实测20秒1080p24短片全部480帧解码通过；Camera25D原35项+加速器4项测试通过。主 release 未改变。测试 `python -m pytest -q tests/test_camera25d.py tests/test_camera25d_planar.py`（从AgentCut/运行；OpenCV缺失时加速器测试跳过，不能称已通过）。

## 可选 Papercraft 制作组件（V4）

在真实镜头需要有限动画、场景约束或光照融合时按 `00_ProjectOS/skills/cinematic-papercraft/SKILL.md` §3 B2 / V4 模块说明调用 `AgentCut/agentcut/papercraft_rig.py`、`papercraft_scene.py`、`papercraft_lighting.py`。依赖 NumPy / OpenCV，可独立运行，不要求 AgentCut 原生总装；用 `python -m pytest -q tests/test_papercraft.py` 验证（AgentCut 目录）。几何/美术共同核验；自动建议不得替代人工关键分层或默认覆盖已确认透视。无需新增强制 route kind 或在不适用镜头启动这些组件。

## 可选独立布景与局部拆件（V5）

当连续深度重投影出现液化或整图蒙皮导致衣服/身体连带变形，按 Cinematic Papercraft 1.3 调用 `AgentCut/agentcut/papercraft_stage.py` 与 `papercraft_parts.py`，优先人工标定独立几何、UV、透明部件、锚点及独立眼睑状态，实际画面验证后采用。测试 `python -m pytest -q tests/test_papercraft_stage_parts.py`（AgentCut 目录；NumPy/OpenCV）。独立可选模块不改变原生总装，无需扩大强制 route kind；复杂交叉透明/相机旋转交合适后端。不能因为几何测试通过或画面覆盖充分就认定美术合格。

## 可选边缘与接缝精修（V6）

当实际镜头出现小块 alpha 杂点或不规则拆件接缝时，按 Cinematic Papercraft 1.4 使用 `AgentCut/agentcut/papercraft_finish.py`；由 Agent 标定真实固定区域和位移边界，保留细发丝，必要时补画遮挡面。统一画布重采样后再拆件；对齐并独立绘制表情状态。测试 `python -m pytest -q tests/test_papercraft_finish.py tests/test_papercraft_stage_parts.py`（AgentCut 目录）。无需改变原生 Renderer 或强制 route kind；实际视觉与测试共同决定采用。

## 可选注册表情贴图（V7）

同姿态原画的有限眨眼/表情修补优先按 Cinematic Papercraft 1.4.2 使用 `AgentCut/agentcut/papercraft_expression.py` 的 `apply_registered_rgb`；人工标定二值支持及注册位置，贴图只替换RGB、人物alpha保持不变。仅有局部瑕疵且旧镜头已验证时优先重生成实际受影响的区域/帧，利用原相机与时间码对齐，再用FFmpeg局部总装；未改镜头可在确认编码兼容及关键帧边界后复制码流，以实际解码、时序、对比证据验收。不为调用工具而重新渲染整片；若画面不自然则减少或取消不必要动作。测试入口见对应Skill，不改变原生Renderer及主release。

## 跨环境与机器调用
Chat / Work / Codex / dots 使用同一 GitHub 真源和同一张表，不依赖聊天记忆；需要仓库访问或 checkout，以及实际可执行环境。只有当前能访问、能运行的工具才标 available。无 Python 时按表人工规划，无法渲染的镜头保留 OPEN 并用最小 handoff 传给合适环境；不声称其他环境自动安装或同步 Skill。
```json
{
  "environment": "work-local",
  "asset_location": "local",
  "available": ["agentcut", "ffmpeg", "camera25d"],
  "shots": [{"id": "snow", "kind": "spatial"}, {"id": "cut", "kind": "basic"}],
  "needs": [],
  "allow_approximate_preview": false
}
```
上述 available 是示例而非环境探测结果。用 `python 00_ProjectOS/tools/runtime_dispatcher.py --self-test` 验证路由规则。遇到复杂混合镜头，拆成可合成的多个子镜头或资产，各自按此表选路；只在需要时跨端交接，不要求每个项目调用所有工具。

## 资源与验收闸门

薇纷芳橙 B 站正片按[OPS-01 片中互动与片尾致谢](../../projects/OPS-01_B站运营发布.md#片中互动与片尾致谢)安排剪辑。审片时在现有记录中写下关注与三连提示、充电成员集体鸣谢各自的成片时间码和检查结果。局部镜头任务不因此扩展为全片重制。
已有成果优先。确认实际可播放版本、完整解码、关键时间码/抽帧与声音证据。required 特效缺失不得默默降级或标完成；preview_only 必须显式获准用于预览。平台拒绝、新费用、新发布、权限扩大遵循 AGENT_EXECUTION_CONTRACT，不能由路由器绕过。完成验收并确认本次新增可复用代码/规范的同步结果后即停止。
