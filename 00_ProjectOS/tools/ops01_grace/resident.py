"""One authorized group, local routing, one native Tulpa sender."""
import asyncio
import os
import threading
import time

from gate import Gate, NOTICE, FEEDBACK_HELP, route
from community import CommunityGate, community_profile, local_reply
from ledger import Ledger, limits_at, read, save
from model_host import Model
from tulpa_link import TextChat, connect_original, verify


def eligible_batch(items, now, quiet, maximum, not_before):
    if not items or now<not_before:
        return False
    return now-items[-1].arrived>=quiet or now-items[0].arrived>=maximum


def community_ready(items,now,quiet,maximum,not_before,minimum_quiet):
    if not items:
        return False
    focus=[x for x in items if x.uid==items[0].uid]
    return (now-focus[-1].arrived>=minimum_quiet and
            eligible_batch(focus,now,quiet,maximum,not_before))


class Resident:
    community=False
    ending=False
    diag_dirty=False

    def __init__(self,here):
        self.here, self.root, self.local = here,here.parent,here/"local"
        self.limits = limits_at(here)
        self.pin = (self.local/"pin").read_text("ascii").strip()
        t,_,_ = verify(self.root,self.pin)
        self.ledger = Ledger(self.local,self.limits)
        self.gate = Gate(t["account"],t["group_id"],self.limits,self.ledger.key,
                         time.time(),self.ledger.state["pinned"])
        profile=read(self.local/"group_mode.json",{})
        self.community=community_profile(profile,self.pin)
        if self.community:
            self.gate=CommunityGate(t["account"],t["group_id"],self.limits,self.ledger.key,
                                    time.time(),self.ledger,profile["allow_scoped_topic"])
            self.recent_sends=[]
        self.chat = TextChat(self.root,self.pin,self.ingest,self.on_state,self.abort)
        self.card = read(here/"channel.json")
        self.model = Model(self.local,self.card)
        self.live = {}
        self.queue, self.current = [],[]
        self.cancel = threading.Event()
        self.last_status, self.reason, self.connection = "", "", ""
        self.sent_at, self.test_calls = 0,0
        self.begin = time.time()
        self.ready = False
        self.drop_generation = False
        self.lock = threading.RLock()
        self.refresh = 0
        self.wake = asyncio.Event()
        self.loop = asyncio.get_running_loop()

    def command(self,name):
        return (self.local/name).exists()

    def abort(self):
        return (self.cancel.is_set() or self.command("stop") or self.command("pause")
                or self.connection!="connected" or not self.ready or self.drop_generation
                or (not self.community and time.time()>=self.gate.until) or self.ending or bool(self.reason))

    def cancel_inference(self):
        # A late supplement invalidates the draft. Finish the one charged request so
        # we can account for it, then merge once. Never override a stop or disconnect.
        if self.community and self.drop_generation and self.ledger.state["pending"]=="inference":
            return (self.cancel.is_set() or self.command("stop") or self.command("pause")
                    or self.connection!="connected" or not self.ready or self.ending or bool(self.reason))
        return self.abort()

    def cancel_speaker(self,uid):
        for i in self.queue:
            if i.uid==uid:
                self.chat.rows.pop(i.key,None)
        self.queue=[i for i in self.queue if i.uid!=uid]
        self.gate.forget(uid)
        if self.current and self.current[0].uid==uid:
            self.ending=True
        self.notify()

    def notify(self):
        if not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.wake.set)

    def on_state(self,state):
        with self.lock:
            self.connection = state
            if state!="connected":
                self.ready=False
                self.cancel.set()
                if self.gate.uid or self.current or self.queue:
                    self.reason = "connection_lost"
            if state in ("account_mismatch","auth_error","handshake_error"):
                self.reason = "connection_review"
        self.notify()

    def ingest(self,e):
        # Discard every unrelated event before reading any text.
        if (str(e.get("self_id"))!=self.gate.bot or str(e.get("group_id"))!=self.gate.group
                or e.get("post_type") not in ("message","notice")):
            return
        with self.lock:
            if not self.ready or self.reason or self.command("stop") or self.command("pause"):
                return
            if e.get("post_type")=="notice":
                if e.get("notice_type")=="group_recall":
                    mid=str(e.get("message_id"))
                    for row in self.chat.live_rows():
                        if mid==row["onebot_message_id"]:
                            row["recalled"]=True
                            if self.community:
                                self.cancel_speaker(row["sender_id"])
                                break
                            self.reason="recalled"
                            self.cancel.set()
                            self.notify()
                            break
                return
            try:
                if self.community:
                    self.ledger.roll()
                    self.diag_dirty=True
                    self.notify()
                item = self.gate.inspect(e,time.time(),self.ledger.seen)
                if item is None:
                    if self.community and self.gate.last_kind=="quiet_request":
                        uid=str(e.get("user_id") or (e.get("sender") or {}).get("user_id") or "")
                        self.cancel_speaker(uid)
                    return
                if item.kind=="stop":
                    self.reason="ended_by_owner"
                    self.cancel.set()
                elif self.community:
                    if len(self.queue)+len(self.current)>=8:
                        self.gate.reject("queue_full")
                        return
                    self.ledger.accept(item,"")
                    self.chat.stage(item)
                    self.queue.append(item)
                    if self.current and self.current[0].uid==item.uid:
                        self.drop_generation=True
                elif len(self.queue)+len(self.current)>=6 or len(self.gate.seen)>32:
                    self.reason="batch_limit"
                    self.cancel.set()
                else:
                    self.ledger.accept(item,self.gate.pinned)
                    self.chat.stage(item)
                    self.queue.append(item)
                    if self.current:
                        self.drop_generation=True
            except Exception:
                self.reason="input_review"
                self.cancel.set()
        self.notify()

    def snapshot(self,status):
        now=time.time()
        with self.lock:
            data=dict(status=status,reason=self.reason,pid=os.getpid(),started=self.begin,
                at=now,connection=self.connection,checks=self.live,
                card=self.card["revision"],owner_bound=bool(self.gate.pinned),
                until=self.gate.until or None,waiting=len(self.queue),model_busy=bool(self.current),
                day=self.ledger.day,quota=self.model.probe or read(self.local/"probe.json",{}),
                cpu_seconds=round(time.process_time(),3),test_calls=self.test_calls)
            if self.community:
                data.update(mode="community",diagnostics=dict(self.gate.counts),last_filter=self.gate.last_kind,
                            last_group_event_at=self.gate.last_seen or None,model_hold=self.ledger.blocked() or None)
                self.diag_dirty=False
            save(self.local/"status.json",data)
            self.last_status=status
            challenge=self.local/"challenge.txt"
            if status=="armed" and not self.gate.uid:
                if not challenge.exists() or challenge.read_text("ascii")!=self.gate.code:
                    challenge.write_text(self.gate.code,"ascii")
            else:
                challenge.unlink(missing_ok=True)
            self.snapshot_at=now

    def reserve(self,level,size):
        with self.lock:
            if self.abort() or (not self.community and self.test_calls>=self.limits["calls_per_test"]):
                return False
            if self.ledger.reserve(level,size):
                self.test_calls+=1
                return True
            return False

    def recorded(self,metrics):
        with self.lock:
            self.ledger.record(metrics)

    async def respond(self):
        with self.lock:
            if self.abort() or not self.queue:
                return
            if self.community:
                uid=self.queue[0].uid
                batch=[x for x in self.queue if x.uid==uid]
                self.queue=[x for x in self.queue if x.uid!=uid]
                self.gate.prepare(batch)
            else:
                batch,self.queue = self.queue,[]
            self.current = batch
            self.drop_generation = False
            self.ledger.day["batches"]+=1
            self.ledger.day["merged"]+=max(0,len(batch)-1)
            self.ledger.persist()
            self.snapshot("processing")
        text=" ".join(x.text for x in batch if x.text)
        feedback=any(x.feedback for x in batch)
        level=route(text)
        try:
            local=local_reply(batch) if self.community else None
            if self.community and (self.ledger.day["receipt_ok"]>=self.limits["messages_per_day"]
                    or time.time()-batch[-1].arrived>55):
                self.gate.reject("daily_or_stale")
                return
            if local is not None:
                reply=local
            elif text:
                if self.ledger.blocked(level) or (not self.community and self.test_calls>=self.limits["calls_per_test"]):
                    if self.community:
                        self.gate.reject("model_budget")
                    else:
                        self.reason="budget"
                    return
                reply=await self.model.reply(level,batch,self.gate,self.reserve,self.recorded,
                                             self.cancel_inference,self.limits["turn_timeout_seconds"])
                if not reply and not self.abort():
                    return
            elif any(x.kind=="help" for x in batch):
                reply=FEEDBACK_HELP
            elif feedback:
                reply="只记匿名分类和次数，原话不进总结。"
            elif not self.gate.has_notice:
                reply=""
            else:
                return
            if not self.community and not self.gate.has_notice:
                reply=NOTICE+(" "+reply if reply else "")
            elif feedback and text and local is None:
                reply+=" 反馈仅记匿名分类。"
            if not reply or self.abort():
                return
            # A new eligible message during inference invalidates the draft before dispatch.
            with self.lock:
                if self.abort():
                    return
                self.ledger.sending()
            status,mid=self.chat.dispatch(batch,reply,self.cancel)
            with self.lock:
                self.ledger.result(status,batch[0].arrived)
                if status=="SUCCEEDED":
                    self.gate.confirm(batch,mid,reply)
                    self.sent_at=time.time()
                    if self.community:
                        self.recent_sends.append(self.sent_at)
                        self.ledger.persist()
                    self.refresh=0
                else:
                    self.reason="receipt_review" if status=="UNKNOWN" else "send_stopped"
        except Exception as exc:
            with self.lock:
                if self.ledger.state["pending"]=="dispatch":
                    self.ledger.result("UNKNOWN",batch[0].arrived)
                    self.reason="receipt_review"
                else:
                    self.reason=str(exc) if str(exc) in ("model_isolation_or_effort","quota_unavailable",
                        "model_turn_failed","model_timeout","effort_unavailable","chatgpt_subscription_required",
                        "unexpected_activity","unexpected_model_or_tool","codex_missing") else "model_unavailable"
        finally:
            with self.lock:
                if self.drop_generation and not self.ending and not self.reason and not self.cancel.is_set():
                    if self.refresh<1 and not self.ledger.blocked():
                        self.queue=batch+self.queue
                        self.refresh+=1
                    elif not self.community:
                        self.reason="messages_changed"
                if self.community:
                    for x in batch:
                        if x not in self.queue:
                            self.chat.rows.pop(x.key,None)
                    self.gate.context=[]
                    if not any(x in self.queue for x in batch):
                        self.refresh=0
                    self.ending=False
                self.current=[]
                self.drop_generation=False
                if not self.community and not self.reason and (self.ledger.blocked() or self.test_calls>=self.limits["calls_per_test"]
                        or self.gate.turns>=self.limits["calls_per_test"]):
                    self.reason="budget"
                self.snapshot("paused" if self.reason else ("listening" if self.community else "testing"))

    async def run(self):
        self.snapshot("starting")
        try:
            if self.ledger.blocked()=="review" or (not self.community and self.ledger.blocked()):
                self.reason=self.ledger.blocked()
                return
            self.live=connect_original(self.root)
            if not self.live["group_name_match"]:
                self.reason="group_name_changed"
                return
            self.chat.receiver.start()
            policy=self.chat.turns.policy()
            quiet=max(self.limits["merge_seconds"],policy["quiet_seconds"]+.08)
            deadline=time.time()+45
            while not self.command("stop"):
                paused=self.command("pause")
                if paused or self.reason:
                    break
                now=time.time()
                if self.connection=="connected":
                    if not self.ready:
                        status=self.chat.receiver.status()
                        if status["account"]!=self.gate.bot or not self.chat.receiver.matches_client(self.chat.actions.client_factory(timeout=3)):
                            self.reason="connection_review"
                            break
                        with self.lock:
                            self.gate.start=int(now)+1
                            self.cancel.clear()
                            self.ready=True
                            self.live["ws_account_match"]=True
                            self.snapshot("listening" if self.community else "armed")
                    deadline=now+45
                    if self.gate.uid and now>=self.gate.until:
                        self.reason="test_expired"
                        break
                    if self.community:
                        with self.lock:
                            self.gate.expire(now)
                        self.recent_sends=[t for t in self.recent_sends if now-t<60]
                        if len(self.recent_sends)>=5 and self.queue:
                            with self.lock:
                                for item in self.queue:
                                    self.chat.rows.pop(item.key,None)
                                self.queue.clear()
                                self.gate.reject("rate_limit")
                        if self.model.rpc and not self.queue and now-self.gate.last_activity>120:
                            await self.model.close()
                    not_before=self.sent_at+policy["reply_cooldown_seconds"]+.08
                    with self.lock:
                        if self.community:
                            ready=community_ready(self.queue,now,quiet,self.limits["max_collect_seconds"],
                                                  not_before,policy["quiet_seconds"]+.05)
                        else:
                            ready=self.gate.uid and eligible_batch(self.queue,now,quiet,
                                        self.limits["max_collect_seconds"],not_before)
                    if ready:
                        if not self.community and now-self.queue[-1].arrived<policy["quiet_seconds"]:
                            self.reason="burst_limit"
                            break
                        await self.respond()
                        continue
                    phase="listening" if self.community else ("testing" if self.gate.uid else "armed")
                else:
                    phase="connecting"
                    if now>deadline:
                        self.reason="connection_timeout"
                        break
                if phase!=self.last_status or now-self.snapshot_at>=30 or (self.diag_dirty and now-self.snapshot_at>=1):
                    self.snapshot(phase)
                try:
                    await asyncio.wait_for(self.wake.wait(), .15 if self.queue else 1.0)
                except asyncio.TimeoutError:
                    pass
                self.wake.clear()
        finally:
            self.ready=False
            self.cancel.set()
            self.chat.close()
            self.connection="stopped"
            await self.model.close()
            self.snapshot("stopped" if self.command("stop") else "paused")
