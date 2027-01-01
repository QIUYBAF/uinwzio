"""Grace Studio delivery QA · use --help or double click START.cmd."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
import queue
import threading
import sys
import subprocess
import os

from checks import (environment, run_job, PROFILES, VERSION, EXTENSIONS,
                    checkpoint, Cancelled, command)
from report import write_reports, LABELS

EXIT = {"pass":0, "review":1, "fail":2, "error":3}
HEADERS = ("master", "preview", "profile", "expected_frames", "expected_sha256")


def batch(path):
    source = Path(path).expanduser().resolve()
    rows = []
    with source.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or set(reader.fieldnames) != set(HEADERS) or len(reader.fieldnames) != len(HEADERS):
            raise ValueError("CSV 表头必须与 jobs.example.csv 一致。")
        for n,row in enumerate(reader,2):
            if None in row or any(x is None for x in row.values()):
                raise ValueError(f"CSV 第 {n} 行列数不符。")
            values = {k:v.strip() for k,v in row.items()}
            if not values["master"] or not values["profile"]:
                raise ValueError(f"CSV 第 {n} 行须填写 master 和 profile。")
            for col in ("master","preview"):
                if values[col]:
                    values[col] = source.parent / values[col]
            values["expected_frames"] = values["expected_frames"] or None
            rows.append(values)
    if not rows:
        raise ValueError("清单里没有稿件。")
    return rows


def run(jobs, out, notify=print, cancel=None):
    checkpoint(cancel)
    out = Path(out).expanduser().resolve()
    if out.exists() and not out.is_dir():
        raise ValueError("报告目录指向现有文件，请选择文件夹。原件未改动。")
    env = environment()
    results = []
    for idx, job in enumerate(jobs,1):
        checkpoint(cancel)
        notify(f"[{idx}/{len(jobs)}] {Path(job['master']).name}")
        result = run_job(**job, notify=notify, env=env, cancel=cancel)
        notify(f"    {LABELS[result['status']]} · {len(result['issues'])} 项提示")
        results.append(result)
    checkpoint(cancel)
    target = write_reports(results, out)
    return target, max(EXIT[r["status"]] for r in results)


def gui():
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except (ImportError, RuntimeError) as e:
        raise RuntimeError("无法加载 Tk。请用命令行，或安装带 Tcl/Tk 的 Python。") from e
    try:
        app = tk.Tk()
    except tk.TclError as e:
        raise RuntimeError("当前环境没有可用的桌面窗口。请在终端使用 --master 或 --batch。") from e
    app.title(f"Grace Studio  ·  交付质检  {VERSION}")
    app.geometry("780x590")
    app.minsize(670,555)
    app.columnconfigure(0, weight=1)
    app.rowconfigure(0, weight=1)
    pane = ttk.Frame(app, padding=22)
    pane.grid(sticky="nsew")
    pane.columnconfigure(1,weight=1)
    pane.rowconfigure(10,weight=1)
    ttk.Label(pane,text="母版与审片版核对",font=("Microsoft YaHei UI",17,"bold")).grid(row=0,column=0,columnspan=3,sticky="w")
    ttk.Label(pane,text="只检查母版时可留空审片版。双版本对照要求审片版为同帧率的 1080p。").grid(row=1,column=0,columnspan=3,sticky="w",pady=(4,15))
    fields = {name:tk.StringVar(value="") for name in (*HEADERS, "out")}
    fields["profile"].set("4k30")
    fields["out"].set(str(Path.home()/"GraceQC"))
    media = [("视频", " ".join("*"+x for x in sorted(EXTENSIONS))),("所有文件","*")]
    def browse(key):
        path = filedialog.askdirectory(parent=app) if key=="out" else filedialog.askopenfilename(parent=app,filetypes=media)
        if path:
            fields[key].set(path)
    for row,(key,title) in enumerate([("master","母版"),("preview","审片版（可选）"),("profile","目标规格"),
                                     ("expected_frames","总帧数（可选）"),("expected_sha256","SHA-256（可选）"),("out","报告目录")],2):
        ttk.Label(pane,text=title).grid(row=row,column=0,sticky="w",padx=(0,12),pady=4)
        if key == "profile":
            ttk.Combobox(pane,textvariable=fields[key],state="readonly",values=list(PROFILES),width=15).grid(row=row,column=1,sticky="w")
        else:
            ttk.Entry(pane,textvariable=fields[key]).grid(row=row,column=1,sticky="ew",ipady=3)
        if key in ("master","preview","out"):
            ttk.Button(pane,text="选择…",command=lambda k=key:browse(k)).grid(row=row,column=2,padx=(10,0))
    buttons=ttk.Frame(pane)
    buttons.grid(row=8,columnspan=3,sticky="w",pady=(16,10))
    log=tk.Text(pane,wrap="word",height=7,state="disabled",background="#f3f6f6",foreground="#193345",relief="flat",padx=10,pady=8)
    log.grid(row=10,columnspan=3,sticky="nsew")
    def append(text):
        log.config(state="normal")
        log.insert("end",str(text)+"\n")
        log.see("end")
        log.config(state="disabled")
    progress=ttk.Progressbar(pane,mode="indeterminate")
    progress.grid(row=9,columnspan=3,sticky="ew",pady=(0,8))
    inbox=queue.Queue()
    cancel=threading.Event()
    state={"running":False, "report":None}
    def work(jobs, out):
        try:
            target, code=run(jobs,out,lambda msg:inbox.put(("log",msg)),cancel)
            inbox.put(("end",(target,code)))
        except Cancelled as e:
            inbox.put(("cancel",str(e)))
        except Exception as e:
            inbox.put(("error",str(e)))
    def process():
        while not inbox.empty():
            event,value=inbox.get()
            if event=="log":
                append(value)
                continue
            state["running"]=False
            progress.stop()
            start_btn.config(state="normal")
            batch_btn.config(state="normal")
            cancel_btn.config(state="disabled")
            if event=="cancel":
                append(value)
            elif event=="error":
                append("未完成 · "+value)
                messagebox.showerror("检查未完成",value,parent=app)
            else:
                state["report"]=value[0]
                append("报告已保存到 "+str(value[0]))
                open_btn.config(state="normal")
        app.after(170, process)
    def begin(many=False):
        if state["running"]:
            return
        values={k:v.get().strip() for k,v in fields.items()}
        out=values.pop("out")
        if not out:
            return messagebox.showinfo("需要报告目录","请选择报告保存位置。",parent=app)
        if many:
            path=filedialog.askopenfilename(parent=app,filetypes=[("CSV","*.csv")])
            if not path:
                return
            try:
                jobs=batch(path)
            except (OSError,ValueError,csv.Error) as e:
                return messagebox.showerror("清单读取失败",str(e),parent=app)
        else:
            if not values["master"]:
                return messagebox.showinfo("需要片源","请选择母版。",parent=app)
            values["expected_frames"]=values["expected_frames"] or None
            jobs=[values]
        state["running"]=True
        cancel.clear()
        cancel_btn.config(state="normal")
        for button in (start_btn,batch_btn,open_btn):
            button.config(state="disabled")
        progress.start()
        threading.Thread(target=work,args=(jobs,out),daemon=False).start()
    def open_report():
        if state["report"]:
            try:
                if os.name=="nt":
                    os.startfile(str(state["report"]))
                else:
                    import webbrowser
                    webbrowser.open(state["report"].as_uri())
            except OSError:
                append("请从报告目录打开 report.html。")
    def stop():
        cancel.set()
        cancel_btn.config(state="disabled")
        append("正在停止本次检查…")
    def close():
        if state["running"]:
            stop()
        else:
            app.destroy()
    start_btn=ttk.Button(buttons,text="开始检查",command=begin)
    batch_btn=ttk.Button(buttons,text="批量清单…",command=lambda:begin(True))
    open_btn=ttk.Button(buttons,text="打开最新报告",command=open_report,state="disabled")
    cancel_btn=ttk.Button(buttons,text="停止",command=stop,state="disabled")
    for button in (start_btn,batch_btn,open_btn,cancel_btn):
        button.pack(side="left",padx=(0,12))
    append("不上传、不改动片源。逐帧解码需要一些时间，批量检查将按清单顺序执行。")
    app.protocol("WM_DELETE_WINDOW",close)
    app.after(170,process)
    app.mainloop()
    return 0


def doctor():
    """Read-only environment check. It never scans user media."""
    paths, versions = environment()
    print("Grace Studio QC", VERSION, "· Python", sys.version.split()[0])
    for name in paths:
        print(versions[name])
    required = {
        "-filters": {"blackdetect", "silencedetect", "showinfo", "scale", "format", "settb"},
        "-muxers": {"hash", "rawvideo"},
        "-encoders": {"rawvideo", "pcm_s32le"},
    }
    optional = {"-filters": {"smptebars", "anoisesrc", "anullsrc", "drawbox", "volume", "atrim", "apad", "setpts"},
                "-encoders": {"libx264", "aac"}}
    missing_optional = set()
    for flag, needed in required.items():
        p = command([paths["ffmpeg"], "-hide_banner", flag], capture_output=True, timeout=20)
        lines = p.stdout.decode("utf-8", "replace").splitlines()
        available = {line.split()[1] for line in lines if len(line.split()) >= 2}
        if needed - available:
            raise RuntimeError("缺少必要能力 " + ", ".join(sorted(needed - available)))
        missing_optional.update(optional.get(flag, set()) - available)
    print("必要滤镜、编码器与输出格式已找到。")
    if missing_optional:
        print("生成自测素材还缺少", ", ".join(sorted(missing_optional)))
    try:
        import tkinter
        print("Tk 模块", tkinter.TkVersion, "· 窗口需在桌面环境打开。")
    except ImportError:
        print("未安装 Tk，可用命令行。")
    print("实际解码能力请使用一段本机样片核实。")
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description="Grace Studio · 本地交付质检")
    parser.add_argument("--version", action="version", version=VERSION)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--doctor",action="store_true",help="只检查工具和必要组件")
    mode.add_argument("--gui",action="store_true",help="打开桌面窗口")
    mode.add_argument("--batch",type=Path,help="UTF-8 CSV 逐稿检查")
    mode.add_argument("--master",type=Path,help="母版视频")
    parser.add_argument("--preview",type=Path,help="可选，同帧率的 1080p 审片版")
    parser.add_argument("--profile",choices=PROFILES,help="母版交付规格，默认 4k30")
    parser.add_argument("--frames",help="预期母版总帧数")
    parser.add_argument("--sha256",help="预期母版文件指纹")
    parser.add_argument("--out",type=Path,help="报告父目录，默认当前目录的 GraceQC")
    a=parser.parse_args(argv)
    if not a.master and any(x is not None for x in (a.preview,a.profile,a.frames,a.sha256)):
        parser.error("单稿选项只能配合 --master，批量参数请写在清单里。")
    if (a.gui or a.doctor) and a.out:
        parser.error("--out 仅适用于 --master 和 --batch。")
    try:
        if a.doctor:
            return doctor()
        if a.gui:
            return gui()
        jobs=batch(a.batch) if a.batch else [dict(master=a.master,preview=a.preview,profile=a.profile or "4k30",
                    expected_frames=a.frames,expected_sha256=a.sha256)]
        path,code=run(jobs, a.out or Path.cwd()/"GraceQC")
        print("报告", path)
        return code
    except (OSError, ValueError, RuntimeError, csv.Error, subprocess.SubprocessError) as e:
        print("未完成", e,file=sys.stderr)
        return 3


if __name__=="__main__":
    sys.exit(main())
