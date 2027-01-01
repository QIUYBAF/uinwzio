"""Tests create only synthetic local media in a private temporary folder."""
from __future__ import annotations
import csv
import io
import json
from pathlib import Path
import shutil
import os
import threading
import subprocess
import sys
import tempfile
import unittest
import contextlib

from checks import command, environment, digest, run_job, Cancelled
from grace_qc import main, HEADERS, batch, run
from report import write_reports, tc

FULL = "--full" in sys.argv
ENV = None


def encode(*args):
    result = command([ENV[0]["ffmpeg"], "-n", "-nostdin", "-hide_banner", "-loglevel", "error",
                      *map(str,args)], capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode("utf8","replace"))


def sample(root, name, size="320x180", fps="30", seconds=".40", video=None, audio="noise", multi=False):
    path=root/name
    d=str(float(seconds))
    args=["-f","lavfi","-i",f"smptebars=size={size}:rate={fps}:duration={d}"]
    if audio:
        src="anullsrc=r=48000:cl=mono" if audio=="silence" else "anoisesrc=r=48000:c=pink:a=0.025:seed=37"
        if audio=="gap":
            src+=",volume=0:enable='between(t,0.65,2.41)'"
        args+=["-f","lavfi","-i",src+",atrim=end="+d,"-map","0:v","-map","1:a"]
        if multi:
            args+=["-map","1:a"]
    if video:
        args+=["-vf",video]
    encode(*args, "-pix_fmt", "yuv420p", "-c:v", "libx264", "-threads", "3",
           "-preset", "ultrafast", "-crf", "18", "-c:a", "aac", path)
    return path


def proxy(root, src, title, extra="", audio="copy", trim=None):
    dst=root/title
    filters="scale=1920:1080:flags=area"+extra
    args=["-i",src,"-vf",filters,"-c:v","libx264","-preset","ultrafast","-crf","19",
          "-threads","3","-c:a",audio]
    if trim:
        args+=["-t",str(trim)]
    if audio=="aac":
        args+=["-af","volume=0.4"]
    encode(*args,dst)
    return dst


def example(root):
    primary=sample(root,"QC_Master_30.mp4","3840x2160",seconds="2.8",
                   video="drawbox=w=iw:h=ih:color=black:t=fill:enable='between(t,0.25,0.6)'",audio="gap")
    preview=proxy(root,primary,"QC_Review_30.mp4",",drawbox=w=iw/2:h=ih:color=orange:t=fill:enable='between(t,1.20,1.58)'")
    return primary,preview


def evaluate(*a,**kw):
    return run_job(*a,env=ENV,notify=lambda _:None,**kw)


def codes(r):
    return {i["code"] for i in r["issues"]}


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global ENV
        ENV=environment()
        cls.scratch=tempfile.TemporaryDirectory(prefix="grace-selftest-")
        cls.root=Path(cls.scratch.name)
        cls.fixture=sample(cls.root,"小样 & A.mp4")
        cls.good=sample(cls.root,"通过.mp4","1920x1080")

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def test_01_normal_1080p_hash_and_count(self):
        before=digest(self.good)
        r=evaluate(self.good,profile="1080p30",expected_frames=12,expected_sha256=before.upper())
        self.assertEqual(r["status"],"pass",r["issues"])
        self.assertEqual(digest(self.good),before)

    def test_02_profile_and_fingerprint(self):
        r=evaluate(self.fixture,profile="4k60",expected_frames=42,expected_sha256="0"*64)
        self.assertTrue({"fps","size","cadence","expected_frames","fingerprint"}<=codes(r),r["issues"])

    def test_03_missing_audio(self):
        p=sample(self.root,"无音轨.mp4",audio=None)
        self.assertIn("missing_audio",codes(evaluate(p)))

    def test_04_black_and_silence(self):
        p=sample(self.root,"静音全黑.mp4",seconds="2",video="drawbox=w=iw:h=ih:color=black:t=fill",audio="silence")
        r=evaluate(p)
        self.assertTrue({"black","silence"}<=codes(r),r["issues"])

    def test_05_multi_track(self):
        p=sample(self.root,"多轨.mp4",multi=True)
        self.assertIn("multi_track",codes(evaluate(p)))

    def test_06_bad_inputs(self):
        bad=self.root/"坏片.mp4"
        bad.write_bytes(b"not a movie")
        for p in (bad,self.root/"no.mov",self.root/"no.url"):
            self.assertEqual(evaluate(p)["status"],"error")
        for args in ({"preview":self.fixture},{"expected_sha256":"123"},{"expected_frames":"-4"},{"profile":"720p"}):
            self.assertEqual(evaluate(self.fixture,**args)["status"],"error")

    def test_07_audio_disagreement(self):
        other=proxy(self.root,self.good,"audio.mp4",audio="aac")
        r=evaluate(self.good,other,"1080p30")
        self.assertIn("pcm",codes(r))
        self.assertEqual(r["status"],"review",r["issues"])

    def test_08_different_frame_counts(self):
        short=proxy(self.root,self.good,"short.mp4",trim=.2)
        r=evaluate(self.good,short,"1080p30")
        self.assertIn("length",codes(r),r["issues"])

    def test_09_csv_relative_paths_and_isolation(self):
        csvpath=self.root/"批量.csv"
        with csvpath.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f)
            w.writerow(HEADERS)
            w.writerow(["不存在.mp4","","4k30","",""])
            w.writerow([self.good.name,"","1080p30","12",""])
        rows=batch(csvpath)
        self.assertEqual(rows[1]["master"],self.good)
        out=self.root/"receipts"
        with contextlib.redirect_stdout(io.StringIO()):
            exit_code=main(["--batch",str(csvpath),"--out",str(out)])
        self.assertEqual(exit_code,3)
        data=json.loads(next(out.glob("*/report.json")).read_text(encoding="utf8"))
        self.assertEqual([j["status"] for j in data["jobs"]],["error","pass"])
        csvpath.write_text("master,invalid\na,b\n")
        with self.assertRaises(ValueError):
            batch(csvpath)

    def test_10_report_escaping_and_no_overwrite(self):
        r=evaluate(self.fixture)
        r["master"]='</h2><script>alert(1)</script>'
        reports=[write_reports([r],self.root) for _ in range(2)]
        self.assertNotEqual(*reports)
        html=reports[0].read_text(encoding="utf8")
        self.assertNotIn("<script>alert",html)
        self.assertIn("小样 &amp; A.mp4",html)
        self.assertNotIn(str(self.root),html)
        self.assertEqual(tc(59.9999),"00:01:00.000")

    def test_11_fractional_rate(self):
        p=sample(self.root,"fractional.mp4",fps="30000/1001",seconds="1")
        self.assertIn("fps",codes(evaluate(p)), "29.97 must be distinguished from 30")

    def test_12_av_duration(self):
        p=self.root/"long_audio.mp4"
        encode("-i",self.good,"-af","apad=pad_dur=0.8","-c:v","copy","-c:a","aac",p)
        self.assertIn("duration",codes(evaluate(p)))

    def test_13_timing_change(self):
        p=self.root/"vfr.mp4"
        encode("-i",self.good,"-vf","setpts='PTS+gte(N,6)/(30*TB)'","-fps_mode","passthrough",
               "-c:v","libx264","-preset","ultrafast","-c:a","copy",p)
        r=evaluate(self.good,p,"1080p30")
        self.assertTrue({"cadence","pts"}<=codes(r),r["issues"])

    @unittest.skipUnless(FULL,"add --full for 4K")
    def test_14_4k30_clean_pair(self):
        p=sample(self.root,"master30.mp4","3840x2160")
        r=evaluate(p,proxy(self.root,p,"review30.mp4"),"4k30",12)
        self.assertEqual(r["status"],"pass",r["issues"])
        self.assertTrue(r["comparison"]["pcm_match"])

    @unittest.skipUnless(FULL,"add --full for 4K")
    def test_15_4k60_clean_pair(self):
        p=sample(self.root,"master60.mp4","3840x2160","60")
        r=evaluate(p,proxy(self.root,p,"review60.mp4"),"4k60",24)
        self.assertEqual(r["status"],"pass",r["issues"])
        self.assertTrue(r["comparison"]["pcm_match"])

    @unittest.skipUnless(FULL,"add --full for 4K")
    def test_16_4k30_planted_issues(self):
        p,q=example(self.root)
        r=evaluate(p,q,"4k30",84)
        self.assertEqual(r["status"],"review",r["issues"])
        self.assertTrue({"black","silence","picture"}<=codes(r),r["issues"])
        self.assertEqual(sum(i["code"]=="black" for i in r["issues"]),2)
        self.assertEqual(sum(i["code"]=="silence" for i in r["issues"]),2)
        self.assertEqual(r["comparison"]["flagged_frames"],12)
        self.assertEqual([i["start"] for i in r["issues"] if i["code"]=="picture"],[1.2])


    def test_17_refuse_source_as_report_path(self):
        before=digest(self.good)
        with contextlib.redirect_stderr(io.StringIO()):
            code=main(["--master",str(self.good),"--out",str(self.good)])
        self.assertEqual(code,3)
        self.assertEqual(before,digest(self.good))

    def test_18_leave_unrelated_files_untouched(self):
        d=self.root/"报告冲突"
        d.mkdir()
        sentinel=d/"report.html"
        sentinel.write_bytes(b"do not touch")
        copy=d/"old.mp4"
        shutil.copyfile(self.fixture,copy)
        before={p:digest(p) for p in [sentinel,copy]}
        output,_=run([dict(master=copy,profile="4k30")],d,lambda _:None)
        self.assertEqual(output.parent.parent,d)
        self.assertNotEqual(output.parent,d)
        self.assertTrue(output.is_file())
        self.assertEqual(before,{p:digest(p) for p in before})

    def test_19_cancel_during_decode(self):
        before=digest(self.good)
        event=threading.Event()
        def cancel_on_decode(msg):
            if "正在解码" in msg:
                event.set()
        d=self.root/"stopped"
        with self.assertRaises(Cancelled):
            run([dict(master=self.good)],d,cancel_on_decode,event)
        self.assertFalse(d.exists())
        self.assertEqual(before,digest(self.good))

    def test_20_changed_source_never_passes(self):
        copy=self.root/"changed.mp4"
        shutil.copyfile(self.fixture,copy)
        def simulate_timestamp_change(msg):
            if "正在解码" in msg:
                old=copy.stat()
                os.utime(copy,(old.st_atime,old.st_mtime+4))
        r=run_job(copy,notify=simulate_timestamp_change,env=ENV)
        self.assertEqual(r["status"],"error")
        self.assertIn("文件发生变化",r["issues"][-1]["message"])

    def test_21_container_variants(self):
        for extension in ("mkv","mov"):
            path=self.root/("check."+extension)
            encode("-i",self.good,"-c","copy",path)
            r=evaluate(path,profile="1080p30")
            self.assertIn(r["status"],("pass","review"),r["issues"])
            self.assertEqual(r["files"][0]["frames"],12)

    def test_22_short_transients(self):
        p=sample(self.root,"短场.mp4",seconds="1",
                 video="drawbox=w=iw:h=ih:color=black:t=fill:enable='between(t,0.25,0.35)'",audio="silence")
        r=evaluate(p)
        self.assertTrue({"black","silence"}.isdisjoint(codes(r)))
        self.assertNotEqual(r["status"],"error",r["issues"])

    def test_23_timeline_bars_have_targets(self):
        r=evaluate(self.good,proxy(self.root,self.good,"visual.mp4",",drawbox=w=iw:h=ih:color=blue:t=fill"),"1080p30")
        self.assertIn("picture",codes(r))
        self.assertEqual(len(r["comparison"]["peaks"]),12)
        html=write_reports([r],self.root).read_text(encoding="utf8")
        self.assertIn('data-keys="1-0,1-1"',html)
        self.assertIn('data-key="1-1"',html)

    def test_24_absent_tools(self):
        with self.assertRaises(FileNotFoundError):
            command([str(self.root/"tool_missing_123")])
        r=run_job(self.good,env=({"ffprobe":str(self.root/"missing_exe")},{}),notify=lambda _:None)
        self.assertEqual(r["status"],"error")


    def test_25_setup_check(self):
        log=io.StringIO()
        with contextlib.redirect_stdout(log):
            self.assertEqual(main(["--doctor"]),0)
        self.assertIn("ffprobe",log.getvalue())

if __name__=="__main__":
    unittest.main(argv=[arg for arg in sys.argv if arg!="--full"],verbosity=2)
