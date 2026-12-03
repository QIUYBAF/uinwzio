"""Assemble all rendered cuts and cached stems into review and clean masters."""
from pathlib import Path
import argparse
import json
import subprocess
from episode import ROOT, timeline


def run(*arguments):
    subprocess.run(["ffmpeg", "-y", "-nostdin", "-v", "error", *map(str, arguments)], check=True, cwd=ROOT)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=1920)
    args = parser.parse_args()
    t = timeline()
    (ROOT / "video").mkdir(exist_ok=True)
    (ROOT / "work").mkdir(exist_ok=True)
    cuts = []
    for cut in t["cuts"]:
        shot = ROOT / "work" / f"shot-{cut['n']:02d}-{args.width}.mp4"
        info = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=width,height,nb_frames,avg_frame_rate","-of","json",shot]))["streams"][0]
        if int(info["nb_frames"]) != cut["end"] - cut["start"] or info["avg_frame_rate"] != "30/1" or info["width"] != args.width:
            raise ValueError(f"Shot needs rendering: {shot.name}")
        cuts.append(f"file '{shot.name}'")
    manifest = ROOT / "work" / "cuts.ffconcat"
    manifest.write_text("ffconcat version 1.0\n" + "\n".join(cuts) + "\n")
    picture = ROOT / "video" / "picture-only.mp4"
    run("-f","concat","-safe","0","-i",manifest,"-map","0:v:0","-c","copy","-movflags","+faststart", picture)
    # Remux using a CFR timestamp grid. FFmpeg's concat demuxer rounds the cut boundaries to ms.
    grid = ROOT / "work" / "picture-grid.mp4"
    run("-i",picture,"-map","0:v:0","-c:v","copy","-bsf:v","setts=pts=round(PTS*30*TB)/(30*TB):dts=round(DTS*30*TB)/(30*TB):duration=1/(30*TB)","-video_track_timescale","15360","-movflags","+faststart",grid)
    grid.replace(picture)
    common = ["-i",picture,"-i",ROOT/"stems/mix.wav","-map","0:v:0","-map","1:a:0"]
    audio = ["-c:a","aac","-b:a","224k","-ar","48000","-metadata:s:a:0","language=eng","-movflags","+faststart"]
    suffix = "GUIDE" if t["mode"] == "guide" else "ELEVEN"
    label = f"CT-05__SLEEP-POD__VIDEO__V01-{suffix}"
    run(*common,"-c:v","copy",*audio,ROOT/"video"/f"{label}-CLEAN.mp4")
    run(*common,"-vf","ass=subs/sleep-pod.ass","-filter_threads","2","-c:v","libx264","-threads","4","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709",*audio,ROOT/"video"/f"{label}-ZH-EN.mp4")


if __name__ == "__main__":
    main()
