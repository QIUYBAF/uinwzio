"""Decode release media, sample all cuts and check dialogue, edit, art and audio invariants."""
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from episode import ROOT, timeline, ranking


def main():
    t = timeline()
    qa = ROOT / "qa"
    qa.mkdir(exist_ok=True)
    suffix = "GUIDE" if t["mode"] == "guide" else "ELEVEN"
    review = next((ROOT/"video").glob(f"*-{suffix}-ZH-EN.mp4"))
    clean = next((ROOT/"video").glob(f"*-{suffix}-CLEAN.mp4"))
    result = {"frames": t["frames"], "cuts": len(t["cuts"]), "lines": len(t["events"]), "versions": {}}
    for file in (review,clean):
        metadata = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",file]))
        video,audio = metadata["streams"]
        assert (video["width"],video["height"],video["nb_frames"],video["avg_frame_rate"]) == (1920,1080,str(t["frames"]),"30/1")
        assert audio["sample_rate"] == "48000" and audio["channels"] == 2
        subprocess.run(["ffmpeg","-v","error","-xerror","-threads","2","-i",file,"-map","0:v:0","-map","0:a:0","-f","null","-"],check=True)
        result["versions"][file.name] = {"sha256":hashlib.sha256(file.read_bytes()).hexdigest(),"size":file.stat().st_size,"codec":video["codec_name"],"duration":video["duration"],"full_decode":"ok"}
    sample_ids = []
    for c in t["cuts"]:
        span = c["end"] - c["start"]
        sample_ids.extend([c["start"] + round(span*p) for p in (.09,.50,.88)])
    with tempfile.TemporaryDirectory(dir=qa) as temp:
        groups = [sample_ids[k:k+12] for k in range(0,len(sample_ids),12)]
        expr = "+".join("(" + "+".join(f"eq(n\\,{i})" for i in group) + ")" for group in groups)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-threads","3","-i",review,"-an","-vf",f"select='{expr}',scale=384:216","-fps_mode","passthrough","-q:v","3","-threads","1",f"{temp}/%03d.jpg"],check=True)
        files=sorted(Path(temp).glob("*.jpg"))
        assert len(files)==len(sample_ids)
        font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",14)
        for start in range(0,len(t["cuts"]),8):
            cuts=t["cuts"][start:start+8]
            out=Image.new("RGB",(3*384,len(cuts)*240),"#281f2a")
            draw=ImageDraw.Draw(out)
            for j,cut in enumerate(cuts):
                for k in range(3):
                    i=(start+j)*3+k
                    out.paste(Image.open(files[i]),(k*384,j*240))
                    tm=sample_ids[i]/30
                    draw.text((k*384+9,j*240+219),f"{cut['n']:02d}  {cut['scene']}    {int(tm//60)}:{tm%60:05.2f}",font=font,fill="#f5dfc1")
            out.save(qa/f"decode-{start+1:02d}.jpg",quality=87)
    loudness=subprocess.run(["ffmpeg","-nostats","-i",review,"-vn","-af","ebur128=peak=true","-f","null","-"],stderr=subprocess.PIPE,check=True,text=True)
    (qa/"loudness.txt").write_text(loudness.stderr.split("Summary:")[-1])
    cut={c["scene"]:c for c in t["cuts"]}
    sr,music=wavfile.read(ROOT/"stems/music.wav",mmap=True)
    assert sr==48000 and len(music)==t["frames"]*1600
    quiet=music[cut["jealous"]["start"]*1600:cut["collar"]["start"]*1600]
    result["silent_music_window"] = {"from":cut["jealous"]["start"]/30,"until":cut["collar"]["start"]/30,"peak_pcm16":int(np.abs(quiet).max())}
    result["first_ranking"] = ranking(.08)[:2]
    result["last_ranking"] = ranking(.56)[:2]
    events=t["events"]
    assert len({e["id"] for e in events})==len(events)
    result["dialogue_files_sha256"]={}
    for row in events:
        file=ROOT/row["path"]
        _,pcm=wavfile.read(file,mmap=True)
        assert np.max(np.abs(pcm.astype(np.int32)))>300
        result["dialogue_files_sha256"][row["id"]]=hashlib.sha256(file.read_bytes()).hexdigest()
    assert all(a["end"]<=b["start"] for a,b in zip(events,events[1:]))
    assert sorted(i for c in t["cuts"] for i in c["ids"])==sorted(e["id"] for e in events)
    result["decoded_samples"]=len(sample_ids)
    (qa/"checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
