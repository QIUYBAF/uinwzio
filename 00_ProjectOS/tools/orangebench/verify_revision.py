"""Compare a constant-rate video track before and after local insert edits.
Requires Python 3.10+ and PyAV. Does not write the input files or decode pictures.
"""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import av


def inventory(path):
    with av.open(str(path), "r") as container:
        stream = container.streams.video[0]
        ctx = stream.codec_context
        rate = Fraction(stream.average_rate)
        setup = (str(rate), ctx.codec_tag, ctx.width, ctx.height,
                 hashlib.sha256(ctx.extradata or b"").hexdigest())
        packets = []
        for packet in container.demux(stream):
            if not packet.size:
                continue
            if None in (packet.pts, packet.dts, packet.duration) or not packet.duration:
                raise ValueError("Missing packet timing")
            pts, dts, duration = (v * stream.time_base * rate
                                  for v in (packet.pts, packet.dts, packet.duration))
            if pts.denominator != 1 or dts.denominator != 1 or duration != 1:
                raise ValueError("Requires one packet per picture and integral frame timestamps")
            packets.append((int(pts), int(dts), packet.is_keyframe,
                            hashlib.sha256(packet).digest()))
    if not packets or sorted(p[0] for p in packets) != list(range(len(packets))):
        raise ValueError("PTS must cover every frame starting at zero")
    if any(p[1] != packets[0][1] + i for i, p in enumerate(packets)):
        raise ValueError("DTS sequence is not continuous")
    return setup, packets


def compare(source, result, windows):
    left, before = inventory(source)
    right, after = inventory(result)
    n = len(before)
    if left != right or n != len(after) or before[0][1] != after[0][1]:
        raise ValueError("Stream settings, count or starting DTS differ")
    allowed = bytearray(n)
    last = 0
    for start, end in sorted(windows):
        if not last <= start < end <= n:
            raise ValueError(f"Invalid or overlapping window {start},{end}")
        for track in (before, after):
            for i in (start, end):
                if i < n and not (track[i][2] and track[i][0] == i):
                    raise ValueError(f"Missing keyframe aligned to frame {i}")
            if any(not start <= p[0] < end for p in track[start:end]):
                raise ValueError(f"Picture crosses splice boundary at {start},{end}")
        allowed[start:end] = b"\x01" * (end - start)
        last = end
    different = 0
    for i, (old, new) in enumerate(zip(before, after, strict=True)):
        if old != new:
            if not allowed[i]:
                raise ValueError(f"Unexpected change at packet {i}, old frame {old[0]}")
            different += 1
    return dict(rate=left[0], frames=n, allowedFrames=sum(allowed),
                identicalOutside=n-sum(allowed), identicalTotal=n-different,
                changedPackets=different, windows=sorted(windows))


def window(pair):
    try:
        start, end = pair.split(":")
        return int(start), int(end)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected START:END (exclusive)") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("result", type=Path)
    parser.add_argument("--allow", action="append", type=window, default=[])
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.result, args.allow), indent=2))
