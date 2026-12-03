"""Import an auditioned ElevenLabs take and keep its original audio. No network access."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import wave
from episode import ROOT, lines


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def atomic_json(path, obj):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2)
        temporary = Path(stream.name)
    os.replace(temporary, path)


def main():
    script = lines()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", choices=script)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--voice-id", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--params", required=True, help="Actual settings as a JSON object, including performance tags")
    parser.add_argument("--credits", type=int, help="Omit if no amount is confirmed")
    parser.add_argument("--generated-utc", required=True)
    parser.add_argument("--approve", action="store_true", required=True)
    parser.add_argument("--replace-reason", help="A concrete audition note for selecting a different take with identical inputs")
    args = parser.parse_args()
    row = script[args.id]
    params = json.loads(args.params)
    if not isinstance(params, dict) or (args.credits is not None and args.credits < 0):
        parser.error("Expected a JSON object for settings and a nonnegative known credit charge")
    date = datetime.datetime.fromisoformat(args.generated_utc.replace("Z", "+00:00"))
    if date.tzinfo is None:
        parser.error("Use an ISO timestamp with timezone")
    inputs = [row["en"], args.voice_id, args.model, params]
    key = hashlib.sha256(json.dumps(inputs, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    root = ROOT / "dialogue/eleven"
    root.mkdir(parents=True, exist_ok=True)
    index = root / "takes.json"
    original_dir = root / "originals"
    original_dir.mkdir(exist_ok=True)
    received = digest(args.audio)
    with (root / ".manifest.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        selected = json.loads(index.read_text()) if index.exists() else {}
        previous = selected.get(args.id)
        if previous and previous["cache_key"] == key:
            last = ROOT / previous["path"]
            if not last.exists() or digest(last) != previous["sha256"]:
                raise ValueError("Selected take is missing or damaged")
            if previous.get("source_sha256") == received or not args.replace_reason:
                print("Existing approved take retained.")
                return
        prefix = f"{args.id}-{key[:12]}-{received[:12]}"
        extension = args.audio.suffix.lower()
        extension = extension if re.fullmatch(r"\.[a-z0-9]{1,6}",extension) else ".audio"
        source = original_dir / (prefix + extension)
        if not source.exists():
            with tempfile.NamedTemporaryFile(dir=original_dir, delete=False) as f:
                with args.audio.open("rb") as original:
                    shutil.copyfileobj(original, f)
                tmp = Path(f.name)
            os.replace(tmp, source)
        dest = root / (prefix+".wav")
        with tempfile.NamedTemporaryFile(dir=root, suffix=".wav", delete=False) as f:
            temp = Path(f.name)
        try:
            subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-i",source,"-ac","1","-ar","48000","-c:a","pcm_s16le",temp],check=True)
            with wave.open(str(temp), "rb") as wav:
                duration = wav.getnframes() / wav.getframerate()
                if duration <= 0:
                    raise ValueError("Empty audio")
            os.replace(temp, dest)
        finally:
            temp.unlink(missing_ok=True)
        record = {"id":args.id,"en":row["en"],"role":row["role"],"provider":"ElevenLabs",
                  "model":args.model,"voice_id":args.voice_id,"direction":row["direction"],"params":params,
                  "generated_utc":date.astimezone(datetime.timezone.utc).isoformat(),"credits":args.credits,
                  "formal_approved":True,"cache_key":key,"path":str(dest.relative_to(ROOT)),"sha256":digest(dest),
                  "source":str(source.relative_to(ROOT)),"source_sha256":received,"duration":duration,
                  "selection_note":args.replace_reason}
        atomic_json(original_dir/(prefix+".json"), record)
        selected[args.id] = record
        atomic_json(index, selected)


if __name__ == "__main__":
    main()
