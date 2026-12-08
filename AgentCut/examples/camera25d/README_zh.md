# AgentCut Camera25D · 独立模块 1.1.0

目标：保留 AgentCut 1.0.1 原生剪辑流程，添加可复用的世界坐标分层运镜。此补丁只新增文件；没有改变现有 project.json / project.schema.json、渲染器、操作网关、缓存和版本号。第一版采用「可编辑 sidecar + 代理视频」适配路径，尚未原生接入 Renderer.render_single_scene 或 Remotion；避免旧工程行为变化。新模块本身已实测。

新增光学接口、希区柯克变焦、跟焦、拉焦、景深详见同目录 `OPTICS_zh.md`。旧场景默认不变。

## 应用到本地

在 uinwzio 仓库根目录（其下有 AgentCut/）运行：

```powershell
git status --short
git apply --check "D:/Downloads/AgentCut_Camera25D_v1.1_full.patch"
git apply "D:/Downloads/AgentCut_Camera25D_v1.1_full.patch"
cd AgentCut
python -m pytest -q tests/test_camera25d.py
python examples/camera25d/make_demo.py --out ./camera25d_sandbox --render
python -m agentcut.camera25d ./camera25d_sandbox/push.json --validate --duration 2
python -m agentcut.camera25d ./camera25d_sandbox/push.json --output ./camera25d_sandbox/push_retake.mp4 --width 640 --height 360 --fps 12 --duration 2
```

前提 Python >=3.11, NumPy >=1.26, Pillow >=10.0, FFmpeg 在 PATH；测试还需要 pytest。没有安装 GPU 模型、Blender、Chromium、额外视频依赖的需求。首次运行只生成独立测试目录，不修改任何现有动画工程。`make_demo.py --render` 会覆盖其输出目录内同名测试素材/视频；务必使用新建测试目录。常规 CLI 输出拒绝覆盖已有 MP4，只有显式 `--force` 才替换。样例生成器独立于成片。

## 接入已核对的 AgentCut CLI（仅在新建测试工程中）

在 AgentCut/ 内：

```powershell
python run.py quickstart ./camera25d_edit_sandbox --create --task "Camera25D proxy integration smoke test"
python run.py add-asset ./camera25d_edit_sandbox ./camera25d_sandbox/push_retake.mp4 --id c25d_proxy_push
python run.py add-scene ./camera25d_edit_sandbox c25d_proxy_push 2.0 --id c25d_test_push
python run.py camera ./camera25d_edit_sandbox c25d_test_push static --amount 0
```

`add-scene` 默认即为 static、cover、无 crop_zoom。不要对已烘焙摄影机的素材二次推拉。输出画幅必须与目标工程一致；低清代理用于审片，正式单镜头以相同 sidecar 和对应画幅/帧率重新渲染后更新测试工程中的素材；不要将代理超分冒充原始细节。上述原有 CLI 签名及默认值已从 GitHub 源码核对，但本次云端未运行完整 AgentCut checkout；请本地做接入冒烟及全量回归。完成后可删除独立测试输出，不删可编辑 sidecar 和原素材。

## 场景格式

- `version: 1`, `camera`, `surfaces`（1–48 张平面）, 可选 `reference`, `background`。
- 世界坐标约定：X 向右、Y 向上、Z 朝远处；相机只平移，固定朝 +Z，焦距由垂直视角 `vfov` 决定，`horizon` 是画面高度比例（主点 Y）。这不是可任意旋转的六自由度摄影机。近面 0.08；任何采样帧有平面角点穿越近面即拒绝渲染，不自动拉伸或裁切修复。
- 传统平面：`origin` 是纹理左上角世界位置，`u` 是纹理向右的世界向量，`v` 是纹理向下的世界向量。纹理不应预先带错误透视；保持 U/V 与原图长宽比一致。`opacity` 0–1，`order` 仅在同深度时决定叠放；遮挡按逐像素深度计算。透明使用预乘 alpha 双线性采样。
- `camera.preset`: `static`, `slow_push`, `slow_pull`, `truck_left`, `truck_right`。`position` 世界坐标，`distance` 世界单位；`slow_pull` 反转相同推镜端点。或者 `camera.path`: 1–24 个严格递增、归一化时间点 `{"t":0,"position":[0,1.35,0]}`；目标关键帧 `easing` 可用 `smooth`, `linear`, `ease_in`, `ease_out`, `ease`, `ease_in_out`，`cut:true` 保持前值直到目标帧。这与 AgentCut 已有 cosine ease 约定相同；**不是**既有 shot_path 的裁切 x/y/zoom，不能直接混用。
- 参考构图导入：`reference` 设初始相机位置和像素画布尺寸（必须与目标宽高比相同），`billboard` 定义参考构图矩形 `[left, top, width, height]` 与 `depth`（相对参考摄影机的 Z）。例如近景 3.1 / 中景 6.1 / 后景 24。三者共享参考相机；拉镜不是用起始推近位重新反解。建议超出边界留出 10–20% overscan。真实地面和书页不用 billboard。
- `ground` 指定 `x`, `z`, `width`, `length`, `degrees`，默认 Y=0，用于贴地脚印、道路标记；长宽固定，方向是地面航向而非屏幕旋转。设脚印 `order:1`、地面 `order:0`，同平面深度稳定排序。
- `hinge` 只用于显式 origin/u/v 平面，以 origin 为轴上点，`axis` 为世界轴，`path` 为 1–24 个 `t/degrees/easing/cut`；静态封面和独立双面书页分开。页背 `back_texture` 自动按 U 反向映射；单张刚性书页示范，不是纸张弯曲物理或厚书碰撞系统。
- 所有图片相对于 sidecar 目录，禁止绝对路径及跳出目录。应保留 sidecar 与纹理，不只保留 MP4。现阶段支持静态 PNG 等 Pillow 图像，不支持视频纹理或通用逐顶点变形。无灯光或自动拆层；1.1.0 可选有限孔径景深，见 OPTICS_zh.md。复杂素材仍需干净抠图、补全背景及合理分层。
- 默认 640×360 / 12fps / 3s；偶数尺寸 ≤4096、1–60 fps、单段 ≤60s。`--ss 2` 为超采样抗锯齿，可用于少量静帧或后续质量测试，CPU 成本明显上升。高分辨率速度未测试；此次不要执行4K整片渲染。

## 推荐制作语法

每个需要运镜的镜头，先用 `reference` 锁初始构图，将背景、远山、角色、前景枝叶分别布置深度；推镜保持静态主体的世界尺寸；横移只移动摄影机 x；地面脚印按真实坐标摆放。选择少数有叙事动机的强调镜头，不给所有对白镜头套同一个循环。可复用 `push.json` 的场景结构；使用 `book.json` 作为书本样例。所有样例由生成器创建，素材是原创程序化测试图，并非《葬送的GPT》或《Last Camp》原工程。

## 后续原生接入（下一阶段，不在本补丁内）

若代理流程通过验收，在单独分支评估 opt-in `scene.camera25d`：将几何/纹理/摄影机路径纳入 canonical state、JSON schema、project.validate_project、agent preflight 和操作网关；在 `Renderer._render_scene_base` 前创建空间合成帧，复用现有 FFmpeg 编码、滤镜、effects、字幕和 render profile；在 `_apply_layers` 中只叠加屏幕 UI，排除已参与世界合成的图层，保留普通场景完全不变。缓存键应包含 sidecar、所有纹理内容哈希、算法版本、目标画幅/FPS；原生模式必须明确 fallback，不要让 Remotion 静默忽略 2.5D。优先修复现存 camera.shot_path JSON schema 与 Python 校验不一致，再对 preflight/undo/render 做全量回归。不直接替换任何正式作品的镜头。

## 本次核对的只读源码

- `AgentCut/agentcut/render.py` blob `3c2703b343db7e51e389a03a8c9375dca650379d`：164–245, 332–365, 419–526, 639–662 行。
- `AgentCut/agentcut/graphics.py`：`_state`, `_prepare_content`, `generate_graphics_video`。
- `AgentCut/agentcut/project.py` blob `817c7dd53e2ad0b93177353a9a9eda4d5449c354`：182–245 行；已有 shot_path 验证。
- `AgentCut/project.schema.json` blob `f55c3cdc261d1f735752f937c1ac242371979e22`：camera additionalProperties:false，properties 中未列 shot_path。
- `AgentCut/agentcut/cli.py` blob `ae56432632a0ca746b0ec232ff36bdada691f3c8`：138–150 行；`editor.py` 487–563 行。
- `AgentCut/pyproject.toml`：Python >=3.11, NumPy/Pillow。
- ProjectOS Last Camp V4R 恢复校验提交 `33ed8ff3ee5533eb74d49963b1372b3fd10bc041`；没有读取/观看该作品素材。

原始源码链接：https://github.com/QIUYBAF/uinwzio/tree/master/AgentCut 。
