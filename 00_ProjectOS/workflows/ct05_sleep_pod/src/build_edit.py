"""Build the Blender video editor project, with editable shot boundaries and five audio tracks.

Run with Blender 4.3+ in background after export.py.
"""
from pathlib import Path
import json
import bpy


root = Path(__file__).resolve().parents[1]
timeline = json.loads((root / "docs/timeline.json").read_text())
project = root / "edit" / "sleep-pod.blend"
project.parent.mkdir(exist_ok=True)
scene = bpy.context.scene
scene.name = "今晚只能双人休眠"
scene.frame_start = 1
scene.frame_end = timeline["frames"]
scene.render.fps = 30
scene.render.fps_base = 1
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
editor = scene.sequence_editor_create()
strips = editor.strips if hasattr(editor, "strips") else editor.sequences

picture = root / "video/picture-only.mp4"
for cut in timeline["cuts"]:
    name = f"{cut['n']:02d} · {cut['scene']}"
    clip = strips.new_movie(name, str(picture), 1, 1)
    clip.frame_offset_start = cut["start"]
    clip.frame_offset_end = clip.frame_duration - cut["end"]
    clip.filepath = "//../video/picture-only.mp4"
    assert clip.frame_final_start == 1 + cut["start"] and clip.frame_final_end == 1 + cut["end"]
    scene.timeline_markers.new(name, frame=1 + cut["start"])

for channel, key in enumerate(["ambience", "music", "foley", "system", "dialogue"], start=2):
    sound = strips.new_sound(key, str(root / f"stems/{key}.wav"), channel, 1)
    sound.sound.filepath = f"//../stems/{key}.wav"
    sound.show_waveform = True

readme = bpy.data.texts.new("工程说明 · Read me")
readme.write("第 1 轨可重排每个镜头，第 2 至 6 轨分别为环境、音乐、拟音、系统和对白。\n")
readme.write("视频第 1 帧对应时间码 00:00:00:00。角色内部演出可在 src/picture.py、src/stage.py 与 art/layers/ 编辑。\n")
readme.write("The picture strip contains no dialogue or captions. Import subs/sleep-pod.zh-en.srt into your subtitle editor.\n")
for screen in bpy.data.screens:
    if screen.name == "Layout":
        largest = max(screen.areas, key=lambda a: a.width*a.height)
        largest.type = "SEQUENCE_EDITOR"
        largest.spaces.active.view_type = "SEQUENCER_PREVIEW"
for strip in strips:
    strip.select = False
bpy.context.preferences.filepaths.save_version = 0
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(project), relative_remap=False, compress=True)
