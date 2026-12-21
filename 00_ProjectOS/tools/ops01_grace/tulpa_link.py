"""Use the installed Tulpa planner, dispatch guard and durable operation ledger.

No history queries. Test inputs and plans are memory-only. Existing chat sessions,
grants and native operation receipts stay authoritative.
"""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3
import threading
import time
import tomllib
from types import SimpleNamespace
from urllib.parse import urlparse

from astra_login_bootstrap import (ACCOUNT, SESSION, imported_binding,
                                    start_imported_service)
from chatlocal.mcp_access import MCPAccess
from chatlocal.mcp_actions import MCPActions
from chatlocal.mcp_chat import MCPChat
from chatlocal.mcp_chat_turns import ChatTurns
from chatlocal.onebot import Client, configuration as http_config
from chatlocal.onebot_events import EventReceiver, configuration as ws_config
from chatlocal.snowluma_runtime import SnowLumaAPI
from chatlocal.snowluma_secure import SecretVault


def read(path):
    return json.loads(Path(path).read_text("utf-8-sig"))


def binding(target):
    return hashlib.sha256(json.dumps([str(target[k]) for k in
        ("account","group_id","conversation_id","session_id","connection_id")]).encode()).hexdigest()


def configured(root):
    cfg = read(root/"scheduler_config.json")
    target = read(cfg["group_config"])
    if (str(target["account"]) != ACCOUNT or target["session_id"] != SESSION
            or target["conversation_id"] != f"{ACCOUNT}:group:{target['group_id']}"
            or Path(cfg["database"]).resolve() != (root.parent/"Tulpa/data/mcp-access.sqlite3").resolve()
            or not imported_binding(cfg)):
        raise PermissionError("deployment_changed")
    return cfg,target


def verify(root, pin):
    cfg, t = configured(root)
    if pin != binding(t):
        raise PermissionError("target_changed")
    params = tomllib.loads((Path(cfg["project"])/".codex/config.toml").read_text("utf-8-sig"))["mcp_servers"]["tulpa"]
    server = urlparse(params["url"])
    header = params["http_headers"]["Authorization"]
    if (server.hostname!="127.0.0.1" or not header.startswith("Bearer ")
            or any(params["tools"].get(k,{}).get("approval_mode")!="approve" for k in ("plan_chat_reply","send_chat_reply"))):
        raise PermissionError("mcp_configuration")
    token = header[7:]
    dbfile = Path(cfg["database"])
    with sqlite3.connect(dbfile.as_uri()+"?mode=ro",uri=True) as db:
        db.execute("pragma query_only=on")
        setting = db.execute("select enabled,port from settings where id=1").fetchone()
        row = db.execute("select scope,token_hash from grants where id=? and revoked=0",(t["connection_id"],)).fetchone()
        if not row or setting != (1,server.port) or hashlib.sha256(token.encode()).hexdigest()!=row[1]:
            raise PermissionError("mcp_grant")
        scope = json.loads(row[0])
        if ([json.loads(x) if isinstance(x,str) else x for x in scope["conversations"]]!=[["qq",t["conversation_id"]]]
                or str(scope.get("chat_account"))!=ACCOUNT or not scope.get("chat") or not scope.get("send")):
            raise PermissionError("mcp_scope")
        if db.execute("select id,conversation_id,grant_id,source from chat_sessions where active=1").fetchall()!=[
                (SESSION,t["conversation_id"],t["connection_id"],"onebot")]:
            raise PermissionError("active_session")
        if db.execute("select 1 from operations where conversation_id=? and state in ('UNKNOWN','EXECUTING') limit 1",
                      (t["conversation_id"],)).fetchone():
            raise RuntimeError("native_receipt_review")
        if db.execute("""select 1 from chat_turn_plans where session_id=? and
                    (state in ('UNKNOWN','SENDING','WAITING') or
                     (state='READY' and (queue!='[]' or queue_signature!=''))) limit 1""",(SESSION,)).fetchone():
            raise RuntimeError("native_plan_review")
    historic = read(root/"state.json")
    if (historic.get("current_turn_id") or historic.get("job_phase") in ("running","review")
            or historic.get("blocked") not in (None,False,"","Bounded turn failed to close a native plan; input preserved")):
        raise RuntimeError("old_job_review")
    return t,dbfile,token


def connect_original(root):
    cfg, t = configured(root)
    app = root.parent/"Tulpa"
    snow = root.parent.parent/"SnowLuma-Astra"
    runtime = read(snow/"config/runtime.json")
    ports = read(app/"data/snowluma-managed/state.json")["ports"]
    if (runtime.get("hookAutoLoad") is not False or runtime.get("webuiHost")!="127.0.0.1"
            or runtime["webuiPort"]!=ports["admin"]):
        raise PermissionError("external_connection_changed")
    for f in ("onebot.json", "onebot_"+ACCOUNT+".json"):
        profile = read(snow/"config"/f)
        if profile.get("historySync",{}).get("enabled") is not False:
            raise PermissionError("history_sync")
        for k, rows in profile.get("networks",{}).items():
            if rows and (k not in ("httpServers","wsServers") or any(x.get("host")!="127.0.0.1" for x in rows)):
                raise PermissionError("nonlocal_endpoint")
    for typ, conf in (("http",http_config()), ("ws",ws_config())):
        url = urlparse(conf["url"])
        if url.hostname!="127.0.0.1" or url.port!=ports[typ] or not conf.get("token"):
            raise PermissionError("onebot_endpoint")
    start_imported_service()
    admin = SnowLumaAPI(ports["admin"])
    password = SecretVault(app/"data/snowluma-managed").read()["admin_password"]
    for attempt in range(9):
        try:
            admin.token = admin.request("POST","/api/login",{"password":password})["token"]
            break
        except Exception as exc:
            if attempt==8 or getattr(exc,"code",None) not in ("admin_unreachable","admin_not_ready"):
                raise RuntimeError("snow_admin") from None
            time.sleep(1)
    accounts = admin.accounts()
    if not accounts:
        proc = admin.processes()
        candidates = [p for p in proc if isinstance(p.get("pid"),int) and admin.probe(p["pid"])==ACCOUNT]
        if len(candidates)!=1:
            raise RuntimeError("need_qq_login")
        q = candidates[0]
        if not q.get("injected") and not q.get("connected") and q.get("status")=="available":
            if admin.probe(q["pid"])!=ACCOUNT:
                raise RuntimeError("account_changed")
            admin.load(q["pid"])
        for _ in range(18):
            time.sleep(.7)
            accounts = admin.accounts()
            if accounts:
                break
    if accounts!=[ACCOUNT]:
        raise PermissionError("qq_identity")
    client = Client(timeout=5)
    if client.login()!=ACCOUNT:
        raise PermissionError("http_identity")
    group = client.call("get_group_info",{"group_id":int(t["group_id"]),"no_cache":True})
    if not isinstance(group,dict) or str(group.get("group_id"))!=str(t["group_id"]):
        raise PermissionError("live_group")
    return {"account_match":True,"http":True,"group_id_match":True,
            "group_name_match":group.get("group_name")==t["group_name"]}


class Plans:
    """Use Tulpa's own transient planner schema, leaving the old session queue untouched."""
    def __init__(self, native):
        self.path = native.path
        self.begin_call, self.finish_call = native.begin_call,native.finish_call
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row

    @contextmanager
    def connect(self):
        with self.db:
            yield self.db


class LiveTurns(ChatTurns):
    def __init__(self, chat):
        super().__init__(SimpleNamespace(access=Plans(chat.access)))
        self.chat = chat

    def data(self,sid):
        if sid != self.chat.target["session_id"]:
            raise PermissionError("wrong_session")
        return self.chat.live_rows()

    def check(self, p, cancel, *, cooldown=False):
        if self.chat.abort():
            raise ValueError("test_interrupted")
        return super().check(p,cancel,cooldown=cooldown)


class TextChat(MCPChat):
    """A text-only Tulpa host with no learning, archives, member lists or media handlers."""
    def __init__(self, root, pin, callback, on_state, abort):
        self.target, dbfile, self._token = verify(root,pin)
        self.access = MCPAccess(None,path=dbfile)
        self.store = None
        self.actions = MCPActions(self.access)
        self._bind(self.target,callback,on_state,abort)
        self.validate(SESSION,self.target["connection_id"])

    def _bind(self,target,callback,on_state,abort):
        self.target = target
        self.available = True
        self.abort = abort
        self.rows = {}
        self.counter = 0
        self.receiver = EventReceiver(callback,on_state)
        self.turns = LiveTurns(self)

    def validate(self, sid, gid, active=True):
        if sid != self.target["session_id"] or gid!=self.target["connection_id"]:
            raise PermissionError("bad_session")
        grant = self.access.authorize(self._token,source=False)
        scope = grant["scope"]
        if (grant["id"]!=gid or [json.loads(x) if isinstance(x,str) else x for x in scope["conversations"]]
                !=[["qq",self.target["conversation_id"]]]):
            raise PermissionError("scope_changed")
        allowed = self.access.plan(grant)
        if allowed.end is not None and time.time()*1000>=allowed.end:
            raise PermissionError("grant_expired")
        grant,row = super().validate(sid,gid,active)
        if row["conversation_id"]!=self.target["conversation_id"] or row["source"]!="onebot":
            raise PermissionError("target_changed")
        return grant,row

    def receive(self, event, *, send_request=None):
        # Native send() calls this with an echo. Only its verified operation receipt counts.
        return None

    def live_rows(self):
        return list(self.rows.values())

    def stage(self,item):
        self.counter += 1
        self.rows[item.key] = dict(id=self.counter,sender_id=item.uid,
            onebot_message_id=item.mid, timestamp=item.stamp*1000, received_at=item.arrived,
            conversation_id=self.target["conversation_id"],delivered=True,is_self=False,
            synthetic=False,recalled=False,segments=[],content="")

    def response_target(self,row,event_id):
        event = next((x for x in self.live_rows() if x["id"]==event_id),None)
        if (not event or event.get("recalled") or not event["delivered"]
                or event["conversation_id"]!=row["conversation_id"] or self.abort()):
            raise ValueError("stale_target")
        return dict(event_id=event_id,**{k:event[k] for k in
            ("sender_id","conversation_id","onebot_message_id","timestamp")})

    def _tool(self,grant,name,args,cancel):
        if name not in ("plan_chat_reply","send_chat_reply"):
            raise PermissionError("text_only")
        start = time.monotonic()
        call_id = self.access.begin_call(grant["id"],name)
        status = "failed"
        try:
            out = self.call(grant,name,args,cancel)
            status = out.get("state","failed").lower()
            return out
        finally:
            self.access.finish_call(call_id,status,time.monotonic()-start)

    def dispatch(self, items, reply, cancel):
        sid, gid = self.target["session_id"], self.target["connection_id"]
        grant,row = self.validate(sid,gid)
        if self.abort() or cancel.is_set() or not reply or len(reply)>200:
            return "CANCELLED",None
        focus = [self.rows[m.key] for m in items]
        if len({r["sender_id"] for r in focus})!=1:
            raise PermissionError("mixed_senders")
        batch = self.turns.batch(row,focus)
        key = "test-"+items[0].key
        p = self._tool(grant,"plan_chat_reply",dict(session_id=sid,batch_id=batch["id"],
            idempotency_key=key,action="reply",intent="回应当前已授权群的实时文字话题",
            expressions=["text"],target_event_id=focus[-1]["id"]),cancel)
        if p.get("state")!="READY":
            return "REJECTED",None
        out = self._tool(grant,"send_chat_reply",dict(session_id=sid,plan_id=p["plan_id"],
            idempotency_key=key,bubbles=[{"kind":"text","text":reply}]),cancel)
        bubbles = out.get("bubbles",[])
        receipt = bubbles[0].get("receipt",{}) if len(bubbles)==1 else {}
        if out.get("state")!="SUCCEEDED" or receipt.get("state")!="SUCCEEDED":
            return ("FAILED" if receipt.get("state")=="FAILED" else "UNKNOWN"),None
        # Verify the durable Tulpa operation, not just an RPC success or echo.
        op = self.actions.get(receipt["id"],gid)
        mid = op["result"].get("message_id")
        if (op["state"]!="SUCCEEDED" or op["kind"]!="send" or op["conversation_id"]!=self.target["conversation_id"]
                or type(mid) is not int or not mid or mid!=receipt["result"].get("message_id")
                or op["result"].get("content")!=reply):
            return "UNKNOWN",None
        return "SUCCEEDED",mid

    def close(self):
        self.available = False
        self.receiver.stop()
        self.turns.access.db.close()
