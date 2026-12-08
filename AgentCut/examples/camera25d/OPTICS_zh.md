# Camera25D 1.1.0 — 光学摄影机增量

独立模块版本 1.1.0；不是 AgentCut 主程序的版本升级。旧版 sidecar `version: 1` 继续使用，旧镜头默认针孔模式，无新增模糊、焦距变化或额外光线成本。所有新功能 opt-in。

## 摄影机字段

下列 camera 可直接替换 `static.json` 的 camera（保留场景 surfaces）。

```json
{
  "preset": "dolly_zoom",
  "direction": "push",
  "position": [0, 1.35, -2.4],
  "distance": 2.4,
  "vfov": 48,
  "horizon": 0.4,
  "size_lock": {"target": {"surface": "traveller", "uv": [0.5, 0.5]}, "reference_t": 1},
  "focus": {"target": {"surface": "traveller", "uv": [0.5, 0.35]}},
  "dof": {"aperture_radius": 0.16, "samples": 33}
}
```

- `vfov` 垂直视角 10–120°；水平视角从画幅比例自动推导。`fov_path` 可独立指定 1–24 个 `t/vfov/easing/cut` 关键帧。`reference.vfov` 可指定参考构图的固定视角，否则使用 camera.vfov；参考构图不能跟随动画视角重新反解。`size_lock` 与 `fov_path` 互斥。
- `size_lock.target`: `{"surface":"traveller","uv":[0.5,0.5]}`（跟踪指定平面上的 UV 锚点，含铰链运动）或 `{"point":[X,Y,Z]}`（固定世界坐标）。`reference_t` 默认 0，指定基准 FOV 所在的归一化时间。轴向距离 d 每帧重新求值，焦距 f(t)=f_ref*d(t)/d_ref。`dolly_zoom` 预设 `direction` 为 push/pull；普通 path 也可搭配 size_lock。相机只平移固定朝 +Z。轴向移动且主体为不变形的正面平面时主体投影尺寸不变；横移会改变画面位置，旋转/倾斜/变形不保证整个人形尺寸恒定。不是自动识别/自动取景系统。
- `focus` 三种互斥模式：`{"distance":6.1}` 固定轴向焦距（实际为对焦距离，非镜头光学焦距），`{"target":{"surface":"traveller","uv":[0.5,0.35]}}` 按帧锁定锚点轴向深度，或 `{"distance_path":[{"t":0,"distance":3.1},{"t":1,"distance":6.1,"easing":"smooth"}]}` 实现平滑拉焦。省略 focus 且存在 size_lock 时默认跟踪同一目标。对焦平面垂直光轴；不能把同一平面上的两个图层按名字强行分别模糊。
- `dof.aperture_radius` 有效虚拟光圈半径，单位与世界坐标相同；0 完全关闭。不是物理镜头的 f-stop 或毫米数值。`samples` 可选 9/17/33/65，默认 17；仅在非零光圈下计算。建议从 0.08–0.16（样例世界尺寸）起步，再按镜头检查前景与远景。模糊半径 r=f_px*a*abs(1/z-1/d)，随输出分辨率自动变化。
- 景深是有限孔径的确定性多光线积分。每条光线以偏移摄影机和主点对焦，重新完成逐像素遮挡与预乘 alpha 混合，最后按 sRGB 近似线性光积分。不是后期整图 Gaussian；也不是严格物理镜头模型。强模糊下有限采样可能产生重影/带状边缘；提高采样或减小光圈。开启 DOF 成本大致随样本数增加；仅在关键镜头使用，代理 9/17，静帧 33/65。4K 性能未测。无运动模糊、光圈形状/散景光斑定制、旋转摄影机及视频纹理。
- 预检拒绝非法 FOV、目标不存在、焦点进入近裁剪面、size_lock 造成超范围 FOV、互斥参数同时出现。预检基于实际帧采样时刻，不是连续时间碰撞证明。

## 命令

```powershell
# AgentCut/ 目录；首次使用独立新目录
python -m pytest -q tests/test_camera25d.py
python examples/camera25d/make_optics_demo.py --out ./optics_sandbox
python -m agentcut.camera25d ./optics_sandbox/dolly_push.json --optics 0.5
python -m agentcut.camera25d ./optics_sandbox/dolly_push.json --validate --width 320 --height 180 --fps 8 --duration 2
python -m agentcut.camera25d ./optics_sandbox/dolly_push.json --output ./optics_sandbox/push_proxy.mp4 --width 320 --height 180 --fps 8 --duration 2
# 需要时另开目录生成所有演示；--stills 会使用 65 采样，--render 使用 17 采样，CPU 时间较长
python examples/camera25d/make_optics_demo.py --out ./optics_render_sandbox --stills --render
```

`--optics` 输出实际 vfov、hfov、focal_px、focus_distance、aperture_radius、样本数；输出视频回执也包含首末帧光学状态。仍通过已有 AgentCut CLI add-asset / add-scene 导入代理，原生 camera 保持 static。原生 Renderer/Remotion、schema、网关和缓存尚未集成；未运行整个 AgentCut 的测试套件。禁止覆盖原工程；不将代理冒充正式画质。

## 本次验收

原 18 项 + 17 项新测试 = 35 项通过（包括真实 FFmpeg 编码、21 个时刻主体投影锁定、推拉逆向像素一致、旋转铰链锚点跟焦、FOV 关键帧、焦平面精确不变、近景遮挡虚化、零光圈兼容、错误参数拒绝）。实测 320×180 / 8 fps 演示含 5 段共 8 秒：推镜 2s、拉镜 2s、拉焦 1.5s（17 samples）、组合 1s（9 samples）、光学变焦 1.5s；组合批量渲染超时后改短并降低采样，单独实际编码成功。静帧对照的拉焦使用 480×270 / 65 samples。没有运行 4K 或正式动画工程。
