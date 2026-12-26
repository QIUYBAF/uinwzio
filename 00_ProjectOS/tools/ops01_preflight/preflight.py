"""Offline release preflight. This command never submits or authorizes a post."""
import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    CN = ZoneInfo("Asia/Shanghai")
except ZoneInfoNotFoundError:  # Windows without an IANA database, for modern dates only
    CN = timezone(timedelta(hours=8), "Asia/Shanghai")

def parse_time(value):
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d\+08:00", value or ""):
        raise ValueError("时间须写成 2031-04-09T15:40+08:00 这样的北京时间")
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError("无效日期或时刻")
    return stamp.astimezone(CN)

def check_schedule(args, now):
    if not args.at:
        raise ValueError("缺少目标时间，保留为库存，不提交")
    target = parse_time(args.at)
    if target <= now:
        raise ValueError("目标时间已过或已到，不能改为立即发布")
    lead = target - now
    if lead < timedelta(minutes=5):
        raise ValueError("距离目标时间不足 5 分钟")
    if lead > timedelta(days=15):
        raise ValueError("距离目标时间超过 15 天")
    if target in [parse_time(item) for item in args.busy]:
        raise ValueError("目标时间与提供的占用档期重合")
    if args.mode == "immediate":
        raise ValueError("观察到立即发布，必须停止")
    if args.shown_at and parse_time(args.shown_at) != target:
        raise ValueError("页面显示的时间与目标不一致")
    has_evidence = bool(args.mode == "scheduled" and args.shown_at and args.snapshot)
    return "有截图及一致的手录信息，仍须人工核验" if has_evidence else "缺少完整选中态证据，待人工核验"

def local(path):
    if not path or str(path).replace(chr(92), "/").startswith("//") or "://" in str(path):
        raise ValueError("只接受显式指定的本地文件")
    p = Path(path).resolve(strict=True)
    if str(p).replace(chr(92), "/").startswith("//") or not p.is_file() or p.stat().st_size < 1:
        raise ValueError("需要本机非空普通文件")
    return p

def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def run(*args):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
    if result.returncode or result.stderr.strip():
        raise ValueError(args[0] + " 检测到读取或解码错误")
    return result.stdout

def inspect(path, role):
    p = local(path)
    prior = p.stat()
    movie = role == "video"
    if p.suffix.lower() not in ((".mp4",) if movie else (".jpg", ".jpeg", ".png")):
        raise ValueError("文件扩展名不符，视频用 MP4，图像用 JPG 或 PNG")
    opts = ["-v", "error", "-protocol_whitelist", "file", "-f"]
    opts += ["mov"] if movie else ["image2", "-pattern_type", "none"]
    fields = "stream=codec_type,codec_name,width,height,avg_frame_rate,pix_fmt,duration,sample_rate"
    raw = run("ffprobe", *opts, "-show_entries", fields, "-of", "json", str(p))
    streams = json.loads(raw)["streams"]
    v = [s for s in streams if s.get("codec_type") == "video"]
    a = [s for s in streams if s.get("codec_type") == "audio"]
    if len(v) != 1:
        raise ValueError("需要唯一画面流")
    v = v[0]
    w, h = v["width"], v["height"]
    if min(w, h) <= 0:
        raise ValueError("无效画幅")
    info = {"name": p.name, "bytes": prior.st_size, "width": w, "height": h}
    if movie:
        if len(a) != 1 or a[0]["codec_name"] != "aac" or v["codec_name"] != "h264":
            raise ValueError("预期应有一条 H.264 视频和一条 AAC 音频")
        if (w, h) != (1920, 1080) or Fraction(v["avg_frame_rate"]) != 30:
            raise ValueError("预期为 1920×1080，平均帧率 30")
        vd, ad = float(v["duration"]), float(a[0]["duration"])
        if not all(math.isfinite(d) and d > 0 for d in (vd, ad)) or abs(ad - vd) > 0.10:
            raise ValueError("音画时长无效或相差超过 0.1 秒")
        info.update(video_seconds=vd, audio_seconds=ad, fps=30, video=v["codec_name"],
                    audio=a[0]["codec_name"], sample_rate=int(a[0]["sample_rate"]))
    else:
        if v["codec_name"] not in ("mjpeg", "png"):
            raise ValueError("图片内容必须为 JPEG 或 PNG")
        ratio = {"cover": (16, 9), "alt_cover": (4, 3)}.get(role)
        if ratio and w*ratio[1] != h*ratio[0]:
            raise ValueError("封面比例应为 %d∶%d" % ratio)
    run("ffmpeg", "-nostdin", "-xerror", *opts, "-i", str(p), "-map", "0:v:0",
        *(["-map", "0:a:0"] if movie else ["-frames:v", "1"]), "-f", "null", "-")
    info["sha256"] = digest(p)
    if (prior.st_size, prior.st_mtime_ns) != (p.stat().st_size, p.stat().st_mtime_ns):
        raise ValueError("检查途中原文件有变动")
    return info

def verify_manifest(report, checked):
    for key in ("video", "cover", "alt_cover"):
        previous, current = report["files"].get(key), checked.get(key)
        if previous is None and current is None and key == "alt_cover":
            continue
        if not previous or not current or previous["sha256"] != current["sha256"]:
            raise ValueError("与上次清单不同或缺项，请核对 " + key)

def main():
    p = argparse.ArgumentParser(description="只读检查 1080p30 稿件，不连接或操作投稿平台")
    p.add_argument("--video", help="待检 MP4")
    p.add_argument("--cover", help="16∶9 横封 JPG/PNG")
    p.add_argument("--alt-cover", help="可选的 4∶3 封面")
    p.add_argument("--at", help="目标时刻，例 2031-04-09T15:40+08:00")
    p.add_argument("--shown-at", help="手工抄录的完整页面时间，格式同 --at")
    p.add_argument("--snapshot", help="可选的本地截图，仅解码和计算哈希")
    p.add_argument("--compare", help="上次的物料清单 JSON")
    p.add_argument("--mode", choices=["unknown", "scheduled", "immediate"], default="unknown",
                   help="手工观察到的发布模式")
    p.add_argument("--busy", action="append", default=[], help="已占时刻，可重复，格式同 --at")
    args = p.parse_args()
    files, errors = {}, []
    def task(label, fn):
        try:
            return fn()
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError,
                AttributeError, ArithmeticError) as e:
            msg = str(e) if type(e) is ValueError else "检查失败，核对本地文件、格式或依赖"
            errors.append(label + " · " + msg)
    for key in ("video", "cover", "alt_cover", "snapshot"):
        path = getattr(args, key)
        if key in ("video", "cover") or path:
            data = task(key, lambda: inspect(path, key))
            if data:
                files[key] = data
    if args.compare:
        task("清单", lambda: verify_manifest(json.loads(local(args.compare).read_text("utf-8-sig")), files))
    now = datetime.now(CN)
    note = task("定时", lambda: check_schedule(args, now))
    if args.snapshot and "snapshot" not in files:
        note = "截图无效，停止核验"
    result = dict(status="BLOCKED" if errors else "MANUAL_REVIEW", allow_submit=False,
                  checked_at=now.isoformat(timespec="seconds"), timezone="Asia/Shanghai",
                  target=args.at, busy_supplied=args.busy, mode_reported=args.mode,
                  shown_at_reported=args.shown_at, note=note, errors=errors, files=files,
                  scope="离线检查不代表授权、已排期或已发布。请核对实时选中态与完整档期。")
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2)+"\n").encode())
    return 2 if errors else 3

if __name__ == "__main__":
    raise SystemExit(main())
