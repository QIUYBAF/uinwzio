"""Offline release QA. Inputs stay read-only. Python 3.10+, FFmpeg 6+."""
from __future__ import annotations

import hashlib
from itertools import chain
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from fractions import Fraction

VERSION = "1.0.0"
BASE = Path(__file__).resolve().parent
FRAME_BYTES = 32 * 18 * 3
PROFILES = {"4k30": (3840, 2160, 30), "4k60": (3840, 2160, 60),
            "1080p30": (1920, 1080, 30), "1080p60": (1920, 1080, 60)}
LEVELS = ("pass", "review", "fail", "error")
LIMITS = {"black_seconds": 0.20, "black_frame_ratio": .98, "black_pixel_ratio": .1,
          "silence_seconds": 1.5, "silence_db": -50, "thumbnail_mae": 8,
          "clock_tolerance_us": 1200}
EXTENSIONS = {".mp4", ".mov", ".mkv", ".m4v", ".webm"}
WINDOWS = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


def find_tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    candidate = BASE / "bin" / exe
    if candidate.is_file():
        return str(candidate)
    # Do not search for binaries beside arbitrary user media.
    path = os.pathsep.join(p for p in os.get_exec_path() if os.path.isabs(p))
    resolved = shutil.which(exe, path=path)
    if not resolved:
        raise RuntimeError(f"缺少 {exe}，请将可信版本放入程序的 bin 文件夹或 PATH。")
    return resolved


def command(args, **kwargs):
    return subprocess.run(args, stdin=subprocess.DEVNULL, **WINDOWS, **kwargs)


def environment():
    paths = {n: find_tool(n) for n in ("ffprobe", "ffmpeg")}
    versions = {}
    for name, path in paths.items():
        cp = command([path, "-version"], capture_output=True, timeout=20)
        if cp.returncode or not cp.stdout:
            raise RuntimeError(f"{name} 无法运行，请检查安装。")
        versions[name] = cp.stdout.decode("utf8", "replace").splitlines()[0][:150]
    return paths, versions


class Cancelled(Exception):
    """User cancelled a scan; never treat partial results as finished."""


def checkpoint(cancel):
    if cancel is not None and cancel.is_set():
        raise Cancelled("已停止检查，未保存不完整的报告。")


def digest(path, cancel=None):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b""):
            checkpoint(cancel)
            h.update(block)
    return h.hexdigest()


def number(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None


def rate(x):
    try:
        return float(Fraction(x))
    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0


def probe(path, ffprobe):
    args = [ffprobe, "-v", "error", "-protocol_whitelist", "file",
            "-format_whitelist", "mov,matroska,webm", "-show_streams", "-show_format",
            "-of", "json", str(path)]
    p = command(args, capture_output=True, timeout=60)
    if p.returncode:
        raise RuntimeError("无法读取封装，请核对是否为完整的 MP4、MOV 或 MKV/WebM 视频。")
    data = json.loads(p.stdout)
    streams = data.get("streams", [])
    vids = [s for s in streams if s.get("codec_type") == "video"
            and not s.get("disposition", {}).get("attached_pic")]
    auds = [s for s in streams if s.get("codec_type") == "audio"]
    if not vids:
        raise RuntimeError("没有可用视频轨。")
    v = vids[0]
    rot = next((d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d),
               v.get("tags", {}).get("rotate", 0))
    a = auds[0] if auds else {}
    dur = number(v.get("duration"))
    fr = v.get("avg_frame_rate", "0/0")
    return {
        "name": path.name, "size": path.stat().st_size,
        "video_count": len(vids), "video_index": v["index"],
        "codec": v.get("codec_name"), "pixel_format": v.get("pix_fmt"),
        "width": v.get("width"), "height": v.get("height"),
        "rotation": number(rot), "sar": v.get("sample_aspect_ratio"),
        "rate_fraction": fr, "fps": round(rate(fr), 6),
        "video_start": number(v.get("start_time")), "video_seconds": dur,
        "container_seconds": number(data.get("format", {}).get("duration")),
        "declared_frames": int(v["nb_frames"]) if str(v.get("nb_frames", "")).isdigit() else None,
        "audio_count": len(auds), "audio_index": a.get("index"),
        "audio_codec": a.get("codec_name"), "sample_rate": a.get("sample_rate"),
        "channels": a.get("channels"), "layout": a.get("channel_layout"),
        "audio_start": number(a.get("start_time")), "audio_seconds": number(a.get("duration")),
        "color": [v.get(k) for k in ("color_range", "color_space", "color_transfer", "color_primaries")],
    }


def decode(cmd, log, cancel, notify, role, declared):
    # Kill only the FFmpeg child launched for this file if cancelled.
    with log.open("xb") as fp, subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=fp, **WINDOWS) as proc:
        try:
            ticks = 0
            while True:
                checkpoint(cancel)
                try:
                    return proc.wait(timeout=.4)
                except subprocess.TimeoutExpired:
                    ticks += 1
                    if ticks % 12 == 0:
                        with log.open("rb") as tail:
                            tail.seek(max(0, log.stat().st_size - 8192))
                            matches = re.findall(rb"Parsed_showinfo[^\n]*?\bn:\s*(\d+)\s+pts:", tail.read())
                        if matches:
                            frame = int(matches[-1]) + 1
                            total = f" / {declared:,}" if declared else ""
                            notify(f"{role} · 已解码 {frame:,}{total} 帧")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def scan(path, target, role, tmp, tools, issue, notify, cancel=None):
    checkpoint(cancel)
    path = Path(path).expanduser().resolve()
    if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
        raise RuntimeError("文件不存在或格式不支持。可用 MP4、M4V、MOV、MKV 或 WebM。")
    before = path.stat()
    meta = probe(path, tools["ffprobe"])
    meta["role"] = role
    meta["target"] = list(target)
    notify(f'{role} · {path.name} · 正在计算文件指纹')
    meta["sha256"] = digest(path, cancel)
    w, h, fps = target
    if (meta["width"], meta["height"]) != (w, h):
        issue("fail", role, "size", f'尺寸为 {meta["width"]} × {meta["height"]}，目标为 {w} × {h}。')
    if abs(meta["fps"] - fps) > .005:
        issue("fail", role, "fps", f'平均帧率 {meta["rate_fraction"]}，目标为整数 {fps} fps。')
    if meta["rotation"] or meta["sar"] not in ("1:1", "N/A", None):
        issue("review", role, "display", "有旋转或非方形像素，请核对实际显示方向与比例。")
    if meta["video_count"] > 1 or meta["audio_count"] > 1:
        issue("review", role, "multi_track", "存在多轨。本次只解码首条非封面视频轨和首条音轨，请核对播放默认轨。")
    if not meta["audio_count"]:
        issue("fail", role, "missing_audio", "缺少音轨。请检查导出时是否勾选音频。")
    if meta["video_start"] is not None and meta["audio_start"] is not None:
        delta = meta["audio_start"] - meta["video_start"]
        meta["audio_offset"] = round(delta, 6)
        if abs(delta) > max(.05, 1 / fps):
            issue("review", role, "offset", f"音轨相对视频起点偏移 {delta:+.3f} 秒，请听开头。")
    if meta["audio_count"] and meta["audio_seconds"] is None:
        issue("review", role, "no_audio_duration", "封装未给出音轨独立时长，无法用元数据核对音画尾点。")
    raw = tmp / (role + ".yuv")
    hashed = tmp / (role + ".hash")
    log = tmp / (role + ".log")
    audio_log = tmp / (role + ".audio.log")
    filters = (f"blackdetect=d={LIMITS['black_seconds']}:pic_th={LIMITS['black_frame_ratio']}:"
               f"pix_th={LIMITS['black_pixel_ratio']},scale=32:18:flags=area,format=yuv444p,"
               "settb=AVTB,showinfo=checksum=0")
    common = [tools["ffmpeg"], "-n", "-nostdin", "-hide_banner", "-nostats", "-xerror",
           "-err_detect", "explode", "-protocol_whitelist", "file", "-format_whitelist",
           "mov,matroska,webm", "-noautorotate", "-i", str(path)]
    cmd = common + ["-map", f'0:{meta["video_index"]}',
           "-vf", filters, "-fps_mode", "passthrough", "-threads", "1", "-c:v", "rawvideo",
           "-f", "rawvideo", str(raw)]
    notify(f"{role} · 正在解码全部视频帧")
    if decode(cmd, log, cancel, notify, role, meta["declared_frames"]):
        raise RuntimeError("视频解码未完成。请检查源文件、临时盘空间与 FFmpeg 的 blackdetect 和 showinfo。")
    # Keep audio and video logs distinct. Concurrent filters can interleave stderr.
    if meta["audio_count"]:
        checkpoint(cancel)
        notify(f"{role} · 正在检查首条音轨")
        af = f"silencedetect=n={LIMITS['silence_db']}dB:d={LIMITS['silence_seconds']}"
        audio_cmd = common + ["-map", f'0:{meta["audio_index"]}', "-af", af, "-c:a", "pcm_s32le",
                              "-f", "hash", "-hash", "sha256", str(hashed)]
        if decode(audio_cmd, audio_log, cancel, notify, role, None):
            raise RuntimeError("音轨解码未完成。请检查音频和 FFmpeg 的 silencedetect 与 hash。")
    else:
        audio_log.touch(exist_ok=False)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
        raise RuntimeError("检查期间文件发生变化，请等导出结束再检查。")
    if meta["audio_count"]:
        match = re.fullmatch(r"SHA256=([0-9a-f]{64})", hashed.read_text().strip(), re.I)
        if not match or match[1] == hashlib.sha256(b"").hexdigest():
            raise RuntimeError("没有获得有效的解码音频指纹。")
        meta["pcm_sha256"] = match[1]
    pts, events = [], []
    silence = None
    with log.open(encoding="utf-8", errors="replace") as f, audio_log.open(encoding="utf-8", errors="replace") as fa:
        for line in chain(f, fa):
            if line.startswith("[Parsed_showinfo") and " pts:" in line:
                m = re.search(r"\bpts:\s*(-?\d+)", line)
                if m:
                    pts.append(int(m[1]))
            elif line.startswith(("[blackdetect", "[Parsed_blackdetect")) and "black_start:" in line:
                m = re.search(r"black_start:\s*(\S+)\s+black_end:\s*(\S+)", line)
                if m:
                    events.append(("black", float(m[1]), float(m[2])))
            elif line.startswith(("[silencedetect", "[Parsed_silencedetect")):
                m = re.search(r"silence_(start|end):\s*(\S+)", line)
                if m and m[1] == "start":
                    silence = float(m[2])
                elif m and silence is not None:
                    events.append(("silence", silence, float(m[2])))
                    silence = None
    if silence is not None:
        issue("review", role, "incomplete_silence", "缺少对应的静音终点，请复核此处至片尾。", silence)
    if not pts or len(pts) * FRAME_BYTES != raw.stat().st_size:
        raise RuntimeError("未能核实逐帧时间戳，当前 FFmpeg 输出可能不兼容。")
    meta["frames"] = len(pts)
    if meta["declared_frames"] is not None and meta["declared_frames"] != len(pts):
        issue("fail", role, "frame_count", f'标记 {meta["declared_frames"]} 帧，实际解码 {len(pts)} 帧。')
    meta["decoded_span"] = round((pts[-1] - pts[0]) / 1e6 + 1 / (meta["fps"] or fps), 6)
    if meta["audio_seconds"] is not None:
        skew = meta["audio_seconds"] - meta["decoded_span"]
        meta["audio_minus_video"] = round(skew, 6)
        if abs(skew) > max(.15, 3 / fps):
            issue("fail", role, "duration", f"音频时长减视频时长为 {skew:+.3f} 秒，请检查片尾。")
    if meta["video_seconds"] is not None and abs(meta["video_seconds"] - meta["decoded_span"]) > max(.05, 1.2 / fps):
        issue("review", role, "span", "视频声明时长与解码时间跨度不符，请核对片尾。")
    drift = [i for i in range(1, len(pts))
             if abs(pts[i] - pts[i-1] - 1e6 / fps) > LIMITS["clock_tolerance_us"]]
    meta["irregular_intervals"] = len(drift)
    if drift:
        issue("fail", role, "cadence", f"{len(drift)} 处帧间隔偏离目标，首处在第 {drift[0]+1} 帧。",
              pts[drift[0]] / 1e6)
    for kind, start, end in sorted(events, key=lambda x: x[1]):
        label = "接近全黑" if kind == "black" else "接近静音"
        issue("review", role, kind, f"{label} {end-start:.2f} 秒，请确认是否有意留白。", start, end)
    return meta, pts, raw


def compare(first, second, issue, cancel=None):
    ma, p, a = first
    mb, q, b = second
    n = min(len(p), len(q))
    result = {"overlap_frames": n, "frame_delta": len(q) - len(p)}
    if len(p) != len(q):
        issue("fail", "对照", "length", f"母版 {len(p)} 帧，审片版 {len(q)} 帧，画面对照仅覆盖两者重叠部分。", min(ma["decoded_span"], mb["decoded_span"]))
    diffs = [abs(p[i] - q[i]) for i in range(n)]
    result["max_pts_delta_us"] = max(diffs)
    if max(diffs) > LIMITS["clock_tolerance_us"]:
        i = next(i for i, d in enumerate(diffs) if d > LIMITS["clock_tolerance_us"])
        issue("fail", "对照", "pts", f"首处时间轴差异在第 {i+1} 帧，最大差值 {max(diffs)/1000:.2f} 毫秒。", p[i]/1e6)
    if ma["color"] != mb["color"]:
        issue("review", "对照", "color", "两个版本的色彩标记不同，请核对亮度和肤色。")
    if ma.get("pcm_sha256") and mb.get("pcm_sha256"):
        key = lambda m: (m["pcm_sha256"], m["channels"], m["sample_rate"], m["layout"])
        result["pcm_match"] = key(ma) == key(mb)
        if not result["pcm_match"]:
            issue("review", "对照", "pcm", "首轨解码指纹或声道规格不同。独立有损编码也可能造成差异，请试听。")
    if "audio_offset" in ma and "audio_offset" in mb:
        result["offset_delta"] = round(mb["audio_offset"] - ma["audio_offset"], 6)
        if abs(result["offset_delta"]) > .005:
            issue("review", "对照", "audio_timeline", "两版音画起点偏移相差超过 5 毫秒，请核对同步。")
    errors = []
    with a.open("rb") as fa, b.open("rb") as fb:
        for _ in range(n):
            if _ % 200 == 0:
                checkpoint(cancel)
            x, y = fa.read(FRAME_BYTES), fb.read(FRAME_BYTES)
            errors.append(sum(abs(l-r) for l, r in zip(x, y))/FRAME_BYTES)
    result["max_mae"] = round(max(errors), 3)
    result["mean_mae"] = round(sum(errors)/n, 3)
    # Equal frame-count bins. Keep each peak to avoid hiding short discontinuities.
    bins = min(100, n)
    result["peaks"] = []
    for k in range(bins):
        lo, hi = k * n // bins, (k+1) * n // bins
        peak = max(errors[lo:hi])
        i = errors.index(peak, lo, hi)
        result["peaks"].append([round(p[i]/1e6, 6), round(peak, 4)])
    result["flagged_frames"] = sum(x >= LIMITS["thumbnail_mae"] for x in errors)
    start = None
    for i, err in enumerate(errors + [0]):
        if err >= LIMITS["thumbnail_mae"]:
            if start is None:
                start = i
        elif start is not None:
            end = p[i]/1e6 if i < len(p) else p[0]/1e6 + ma["decoded_span"]
            issue("review", "对照", "picture", f"第 {start+1} 至 {i} 帧的缩略画面差异较大，峰值 {max(errors[start:i]):.1f}。请检查错帧或换镜。",
                  p[start]/1e6, end)
            start = None
    return result


def run_job(master, preview=None, profile="4k30", expected_frames=None, expected_sha256="", notify=print, env=None, cancel=None):
    result = {"profile": profile, "files": [], "issues": [], "comparison": None,
              "expected_frames": expected_frames, "expected_sha256": expected_sha256 or None,
              "master": Path(master).name, "preview": Path(preview).name if preview else None}
    def issue(level, role, code, message, start=None, end=None):
        result["issues"].append(dict(level=level, role=role, code=code, message=message,
                                     start=start, end=end))
    role = "参数"
    try:
        if profile not in PROFILES:
            raise ValueError("目标规格应为 4k30、4k60、1080p30 或 1080p60。")
        target = PROFILES[profile]
        if expected_frames is not None and (not str(expected_frames).isdigit() or int(expected_frames) < 1):
            raise ValueError("预期总帧数须为正整数。")
        if expected_sha256 and not re.fullmatch("[0-9a-fA-F]{64}", expected_sha256):
            raise ValueError("母版 SHA-256 应为 64 位十六进制。")
        if preview and (Path(master).expanduser().resolve() == Path(preview).expanduser().resolve()
                        or (Path(master).is_file() and Path(preview).is_file() and os.path.samefile(master, preview))):
            raise ValueError("不能用同一个文件作双版本对照。")
        checkpoint(cancel)
        paths, versions = env or environment()
        result["runtime"] = versions
        with tempfile.TemporaryDirectory(prefix="grace-qc-") as td:
            role = "母版"
            first = scan(master, target, role, Path(td), paths, issue, notify, cancel)
            result["files"].append(first[0])
            if expected_frames and first[0]["frames"] != int(expected_frames):
                issue("fail", role, "expected_frames", f'应有 {expected_frames} 帧，解码得到 {first[0]["frames"]} 帧。')
            if expected_sha256 and first[0]["sha256"] != expected_sha256.lower():
                issue("fail", role, "fingerprint", "母版与指定的 SHA-256 不一致，请确认交付版本。")
            if preview:
                role = "审片版"
                second = scan(preview, (1920, 1080, target[2]), role, Path(td), paths, issue, notify, cancel)
                result["files"].append(second[0])
                role = "对照"
                notify("正在对照逐帧时间戳、画面特征和音频指纹")
                result["comparison"] = compare(first, second, issue, cancel)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        issue("error", role, "incomplete", str(e) if isinstance(e, (RuntimeError, ValueError))
              else f"读取或运行中断（{type(e).__name__}），请检查本机权限、空间与工具。")
    result["status"] = LEVELS[max([0] + [LEVELS.index(i["level"]) for i in result["issues"]])]
    return result
