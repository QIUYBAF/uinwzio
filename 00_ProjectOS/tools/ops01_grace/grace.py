"""Manual OPS-01 controls. No registration, cron, or system-wide settings."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import string
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
LOCAL=HERE/"local"
LOCAL.mkdir(exist_ok=True)
sys.path[:0]=map(str,(HERE,ROOT,ROOT.parent/"Tulpa"))
from astra_login_bootstrap import SESSION, scheduler_exists
from astra_lifecycle import process_running
from ledger import Ledger, limits_at, read, save
from policy import SingleInstance


def active():
    record=read(LOCAL/"status.json",{})
    return (record.get("status") not in (None,"paused","stopped","error")
            and process_running(record.get("pid",0)) and scheduler_exists())


def status(show_code=False):
    data=read(LOCAL/"status.json",{})
    running=active()
    print(json.dumps({**data,"running":bool(running)},ensure_ascii=False,indent=2))
    challenge=LOCAL/"challenge.txt"
    if running and show_code and data.get("status")=="armed" and challenge.exists():
        print("请用橙酱的账号在已绑定老群选中真实 @，再输入  测试 "+challenge.read_text("ascii")+" 橙酱说剪辑只剩最后五分钟，你信吗？")


def panel():
    states={"armed":"静默等候你的真实 @","testing":"限时测试中","processing":"正在处理消息","listening":"原群正常互动中",
            "paused":"已暂停","stopped":"已停止","starting":"启动中","connecting":"连接中",
            "error":"已停，需检查"}
    while True:
        v=read(LOCAL/"status.json",{})
        d=v.get("day",{})
        live=active()
        label=states.get(v.get("status"),"未启动")
        if not live and v.get("status") in ("armed","testing","processing","connecting","starting","listening"):
            label="进程已退出"
        print("\nGrace QQ 群聊   "+label+"  "+v.get("reason",""))
        if v.get("mode")=="community":
            stats=v.get("diagnostics",{})
            print("群聊模式，不需要口令。本次群事件 {}，真实 @ {}，入选 {}。".format(
                stats.get("group_events",0),stats.get("real_mentions",0),stats.get("eligible",0)))
            if v.get("model_hold"):
                print("模型已暂停，原因 "+v["model_hold"])
        print("今日调用 {} 次，成功回执 {} 条，待核 {} 条。".format(
              d.get("turn_requests",0),d.get("receipt_ok",0),d.get("unknown",0)))
        if live and v.get("status")=="armed" and (LOCAL/"challenge.txt").exists():
            print("请在原群使用自己的 QQ，从列表真正 @Grace，再发送")
            print("测试 "+(LOCAL/"challenge.txt").read_text("ascii")+" 橙酱说剪辑只剩最后五分钟，你信吗？")
        print("1 启动或恢复    2 暂停    3 停止    4 刷新    5 查看统计    0 关闭面板")
        try:
            choice=input("> ").lstrip("\ufeff").strip()
            if choice=="0":
                return
            if choice=="1":
                start()
            elif choice in ("2","3"):
                stop("pause" if choice=="2" else "stop")
            elif choice=="5":
                status()
        except (EOFError,KeyboardInterrupt):
            return


def serve():
    from resident import Resident
    login=SingleInstance("login_"+SESSION)
    try:
        worker=SingleInstance(SESSION)
        try:
            async def work():
                agent=Resident(HERE)
                # Retain an unused first challenge only across an explicit short maintenance pause.
                carry=LOCAL/"unused.json"
                if carry.exists():
                    one=read(carry)
                    carry.unlink()
                    if (not agent.gate.pinned and not agent.ledger.day["accepted"] and
                            0<=time.time()-one["at"]<=90 and len(one["code"])==12 and
                            all(x in string.hexdigits.lower() for x in one["code"])):
                        agent.gate.code=one["code"]
                await agent.run()
            try:
                asyncio.run(work())
            except Exception as exc:
                reasons={"deployment_changed","target_changed","mcp_configuration","mcp_grant","mcp_scope",
                    "active_session","native_receipt_review","native_plan_review","old_job_review",
                    "external_connection_changed","history_sync","nonlocal_endpoint","onebot_endpoint",
                    "snow_admin","need_qq_login","account_changed","qq_identity","http_identity","live_group",
                    "grant_expired","scope_changed","limits_fields","limits_range","limits_type","limits_merge",
                    "public_card_fields","public_card_list","public_card_text","group_authorization"}
                save(LOCAL/"status.json",dict(status="error",at=time.time(),pid=os.getpid(),
                    reason=str(exc) if str(exc) in reasons else type(exc).__name__,
                    location=[f"{Path(f.filename).name}:{f.lineno}" for f in
                      __import__("traceback").extract_tb(exc.__traceback__)[-4:]]))
                (LOCAL/"challenge.txt").unlink(missing_ok=True)
                return 2
        finally:
            worker.close()
    finally:
        login.close()
    return 0


def start():
    if active():
        print("已有实例在运行，保留原连接。")
        status(True)
        return
    if scheduler_exists():
        raise RuntimeError("原调度器正在运行，本入口不会创建第二条连接。")
    if not (LOCAL/"pin").is_file():
        raise RuntimeError("缺少本机核验过的绑定，已停止。")
    for flag in ("stop","pause","challenge.txt"):
        (LOCAL/flag).unlink(missing_ok=True)
    py=Path(sys.executable).with_name("pythonw.exe")
    child=subprocess.Popen([str(py),"-B","-X","utf8",str(HERE/"grace.py"),"serve"],
        cwd=HERE,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW)
    until=time.monotonic()+48
    while time.monotonic()<until:
        data=read(LOCAL/"status.json",{})
        if child.poll() is not None or (data.get("pid")==child.pid and
            data.get("status") in ("armed","testing","paused","error","listening")):
            break
        time.sleep(.4)
    status(True)


def stop(verb):
    before=read(LOCAL/"status.json",{})
    nonce=LOCAL/"challenge.txt"
    carry=LOCAL/"unused.json"
    carry.unlink(missing_ok=True)
    if (verb=="pause" and before.get("status")=="armed" and not before.get("owner_bound")
            and active() and nonce.exists()):
        save(carry,dict(at=time.time(),code=nonce.read_text("ascii")))
    (LOCAL/verb).touch()
    for _ in range(60):
        if not active():
            break
        time.sleep(.25)
    if active():
        print("已请求暂停，正在收尾，请用 status 核实。")
    else:
        print("已停止本地互动。旧版保持原状态。恢复后只看新消息。")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["start","serve","status","pause","resume","stop",
        "replay","check","summary","code","rollback","sync","panel"],nargs="?",default="panel")
    arg=parser.parse_args().action
    if arg in ("start","resume"):
        start()
    elif arg=="panel":
        panel()
    elif arg=="serve":
        return serve()
    elif arg in ("pause","stop","rollback"):
        stop("pause" if arg=="pause" else "stop")
    elif arg in ("status","code"):
        status(arg=="code")
    elif arg=="replay":
        import replay
        replay.main()
    elif arg=="check":
        from model_host import Model
        from tulpa_link import verify
        verify(ROOT,(LOCAL/"pin").read_text("ascii").strip())
        result=asyncio.run(Model(LOCAL,read(HERE/"channel.json")).check())
        save(LOCAL/"probe.json",result)
        print(json.dumps(result,ensure_ascii=False))
    elif arg=="summary":
        data=read(LOCAL/"ledger.json")
        if not data:
            print("尚无本地运行记录。")
            return 1
        report=Ledger.__new__(Ledger)
        report.state=data
        summary=report.digest_report()
        summary["phase"]=read(LOCAL/"status.json",{}).get("status")
        summary["running"]=bool(active())
        save(LOCAL/"summary.json",summary)
        print(json.dumps(summary,ensure_ascii=False,indent=2))
    elif arg=="sync":
        from sync_card import update
        update(HERE)
        if active():
            print("运行中的群聊继续使用原快照，新卡下次启动时生效。")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
