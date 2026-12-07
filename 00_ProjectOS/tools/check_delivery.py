#!/usr/bin/env python3
"""Read-only video delivery preflight. Run on the machine that holds the files."""
import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path
import re
import subprocess
import sys


def probe(path):
    if not Path(path).is_file():
        raise ValueError("file missing")
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,avg_frame_rate,r_frame_rate:stream_disposition=attached_pic:format=duration",
         "-of", "json", "-i", str(Path(path).resolve())],
        capture_output=True, text=True, check=True, timeout=30,
    )
    return json.loads(result.stdout)


def run(args):
    errors = []
    result = {"master": {}, "covers": {}, "sync": {"status": "NOT_CHECKED"},
              "scope": "metadata and optional original-byte comparison; not playback or creative review"}

    def video(path):
        doc = probe(path)
        stream = next(s for s in doc["streams"]
                      if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic"))
        return doc, stream

    try:
        doc, s = video(args.master)
        w, h = s["width"], s["height"]
        fr = Fraction(s["avg_frame_rate"])
        nominal = Fraction(s["r_frame_rate"])
        dur = float(doc["format"]["duration"])
        size = Path(args.master).stat().st_size
        result["master"] = {"width": w, "height": h, "avg_fps": str(fr), "nominal_fps": str(nominal),
                            "duration_seconds": dur, "bytes": size}
        if (w, h) != args.size:
            errors.append("master: wrong dimensions")
        if fr != args.fps or nominal != args.fps:
            errors.append("master: frame rates do not match expected FPS")
        if not math.isfinite(dur) or abs(dur - args.seconds) > 0.15:
            errors.append("master: duration not within 0.15 seconds of expected")
    except (OSError, ValueError, KeyError, StopIteration, ZeroDivisionError, subprocess.SubprocessError) as exc:
        errors.append(f"master: {exc}")

    if not args.no_covers:
        for role, path, (x, y) in (("4:3", args.cover_4_3, (4, 3)), ("16:9", args.cover_16_9, (16, 9))):
            try:
                if not path:
                    raise ValueError("file not provided")
                if Path(path).suffix.lower() not in {".png", ".jpeg", ".jpg", ".webp"}:
                    raise ValueError("expected PNG, JPEG or WebP cover")
                _, s = video(path)
                w, h = s["width"], s["height"]
                result["covers"][role] = {"width": w, "height": h}
                if w <= 0 or h <= 0 or w * y != h * x:
                    errors.append(f"cover {role}: wrong aspect ratio")
            except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as exc:
                errors.append(f"cover {role}: {exc}")

    if args.drive_sha256 or args.drive_bytes is not None:
        result["sync"] = {"status": "UNSYNCED"}
        try:
            if args.drive_bytes is None or not re.fullmatch(r"[0-9a-fA-F]{64}", args.drive_sha256 or ""):
                raise ValueError("supply both read-back Drive size and SHA-256")
            h = hashlib.sha256()
            with open(args.master, "rb") as f:
                before = Path(args.master).stat()
                for chunk in iter(lambda: f.read(1024 * 1024), b""):
                    h.update(chunk)
                after = Path(args.master).stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError("master changed during check")
            if after.st_size != args.drive_bytes or h.hexdigest() != args.drive_sha256.lower():
                raise ValueError("Drive size or SHA-256 differs from local master")
            result["sync"]["status"] = "MATCHED"
        except (OSError, ValueError) as exc:
            errors.append(f"sync: {exc}")

    result["errors"] = errors
    result["status"] = "FAIL" if errors else "PASS"
    return result


def dims(value):
    if not re.fullmatch(r"[1-9][0-9]*x[1-9][0-9]*", value):
        raise argparse.ArgumentTypeError("expected WIDTHxHEIGHT")
    return tuple(map(int, value.split("x")))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master", required=True)
    p.add_argument("--size", type=dims, required=True)
    p.add_argument("--fps", type=Fraction, required=True)
    p.add_argument("--seconds", type=float, required=True)
    p.add_argument("--cover-4-3")
    p.add_argument("--cover-16-9")
    p.add_argument("--no-covers", action="store_true", help="only when this delivery explicitly excludes covers")
    p.add_argument("--drive-bytes", type=int)
    p.add_argument("--drive-sha256")
    args = p.parse_args()
    if not math.isfinite(args.seconds) or args.seconds <= 0 or args.fps <= 0:
        p.error("--seconds and --fps must be positive")
    if args.no_covers and (args.cover_4_3 or args.cover_16_9):
        p.error("--no-covers cannot be combined with cover paths")
    result = run(args)
    print(json.dumps(result, ensure_ascii=False))
    return bool(result["errors"])


if __name__ == "__main__":
    sys.exit(main())
