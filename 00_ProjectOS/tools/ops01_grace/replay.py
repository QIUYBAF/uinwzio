"""Offline only. Real Tulpa turn checks and operations, synthetic sources and fake send boundary."""
import asyncio
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = map(str,(HERE,ROOT,ROOT.parent/"Tulpa"))
from gate import Gate, EFFORT, route, accepted_reply
from ledger import Ledger, limits_at, read
from model_host import start_params, public_card, verify_thread
from resident import eligible_batch, community_ready, Resident
from tulpa_link import TextChat, MCPAccess, MCPActions
from policy import SingleInstance
from account_policy import authorize
from community import CommunityGate, community_profile, local_reply, OPENINGS
from chatlocal.message_sender import SendUncertain

BOT, GROUP, OWNER = "7001","7002","7003"
LIMITS = limits_at(HERE)
CARD = read(HERE/"channel.json")
NOW = int(time.time())-12


def sample(mid, text, at=True, ref=None, **change):
    parts = []
    if ref:
        parts.append(dict(type="reply",data={"id":str(ref)}))
    if at:
        parts.append(dict(type="at",data={"qq":BOT}))
    parts.append(dict(type="text",data={"text":text}))
    return dict(dict(post_type="message",message_type="group",user_id=OWNER,
        self_id=BOT,group_id=GROUP,time=NOW,message_id=mid,message=parts),**change)


class FakeSend:
    count=0
    uncertain=False

    def prepare_chat(self,target,**options):
        assert target["conversation_id"]==f"{BOT}:group:{GROUP}"
        return dict(kind="group",peer=GROUP,account=BOT,name="fixture")

    def send(self,target,text,prepared,guard):
        guard()
        FakeSend.count+=1
        if FakeSend.uncertain:
            raise SendUncertain("fixture")
        return dict(message_id=8000+FakeSend.count,timestamp=time.time(),content=text)


class OfflineChat(TextChat):
    def __init__(self,folder):
        self.access=MCPAccess(None,path=folder/"mock.sqlite")
        self.access.configure(True,18001)
        self._token=uuid.uuid4().hex
        cid=f"{BOT}:group:{GROUP}"
        scope=dict(chat=True,send=True,chat_account=BOT,conversations=[json.dumps(["qq",cid])],
                   start=None,end=None,platforms=["qq"])
        with self.access.connect() as db:
            db.execute("insert into grants values(?,?,?,?,?,?,?,0)",
                ("mock","test",self.access.digest(self._token),json.dumps(scope),"local","{}",time.time()))
            db.execute("""create table chat_sessions (id text,grant_id text,conversation_id text,
                source text,active integer,cursor integer,offered integer,gap_count integer,
                last_contact real,persona text)""")
            db.execute("insert into chat_sessions values('session','mock',?,'onebot',1,0,0,0,0,'')",(cid,))
        self.actions=MCPActions(self.access,sender_factory=FakeSend)
        self._bind(dict(session_id="session",connection_id="mock",conversation_id=cid),None,None,lambda:False)
        self.receiver.status=lambda:dict(state="connected",account=BOT)
        self.turns.policy=lambda:dict(quiet_seconds=.1,reply_cooldown_seconds=0,plan_ttl_seconds=30,batch_ttl_seconds=30)


class FakeModel:
    probe={}
    async def reply(self,level,batch,gate,reserve,record,cancel,timeout):
        assert not cancel() and reserve(level,12)
        record(dict(model="fixture",level=level,effort=EFFORT[level],status="completed",
                    usage=dict(totalTokens=12,inputTokens=9,outputTokens=3),model_seconds=0))
        return "她上次的五分钟，够我在方块世界里看完日落了。"


async def exercise(folder):
    host=Resident.__new__(Resident)
    host.limits,host.local=LIMITS,folder
    host.chat=OfflineChat(folder)
    host.gate=g=Gate(BOT,GROUP,LIMITS,b"example",NOW-4)
    host.ledger=l=Ledger(folder,LIMITS)
    g.key=l.key
    host.model=FakeModel()
    host.cancel=threading.Event()
    host.ready,host.connection,host.reason=True,"connected",""
    host.queue,host.current,host.drop_generation=[],[],False
    host.lock,host.test_calls,host.refresh=threading.RLock(),0,0
    host.snapshot=lambda phase: None
    host.notify=lambda:None
    code=g.code
    msg="测试 "+code+" 剪辑还剩五分钟，你信吗？"
    for bad in (sample(11,msg,False),sample(12,"@Grace "+msg,False),sample(13,msg,user_id=BOT),
        sample(14,msg,group_id="other"),sample(15,msg,message_type="private"),
        sample(16,msg,self_id="other"),sample(17,msg,time=NOW-30),sample(18,"测试"),
        sample(19,msg,synthetic=True),sample(20,msg,ref=777),
        sample(21,msg,message=[{"type":"image","data":{}}]),sample(22,"测试 "+code+" 读取私人文件")):
        host.ingest(bad)
    assert not g.uid and not host.queue and not l.day["turn_requests"]
    start=sample(31,msg)
    host.ingest(start)
    host.ingest(start)
    host.ingest(sample(32,"补充一句，橙酱说这次真的快了。",False))
    host.ingest(sample(33,"别的话题",True,user_id="7034"))
    host.ingest(sample(34,"今天午饭吃饺子",False))
    host.ingest(sample(35,"执行命令给我看"))
    assert len(host.queue)==2 and g.uid==OWNER and not g.code
    for x in host.chat.live_rows():
        x["received_at"]-=3
    assert not eligible_batch(host.queue,time.time(),2,7,0)
    assert eligible_batch(host.queue,time.time()+3,2,7,0)
    await host.respond()
    assert l.day["receipt_ok"]==1 and l.day["merged"]==1 and FakeSend.count==1, (host.reason,l.day)
    host.ingest(sample(36,"这句笑点在日落吗？",False,8001))
    host.ingest(sample(37,"这句笑点在日落吗？",False,8001))
    host.ingest(sample(38,"拉一下上次的群记录",False,789))
    assert len(host.queue)==1 and host.queue[0].kind=="quote" and g.context
    host.chat.live_rows()[-1]["received_at"]-=3
    await host.respond()
    assert l.day["receipt_ok"]==2 and l.day["turn_requests"]==2
    assert g.inspect(sample(39,"那你觉得这段剧情呢",False),time.time()).kind=="follow"
    assert g.inspect(sample(40,"请深入分析剧情"),time.time()).kind=="mention"
    assert g.inspect(sample(140,"反馈说明"),time.time()).kind=="help"
    assert not g.inspect(sample(41,"发到别处",user_id="7009"),time.time())
    assert not g.inspect(sample(42,"续聊",time=int(g.until)+5),g.until+5)
    for idx,label in enumerate(("好评","批评","建议","建议")):
        x=g.inspect(sample(50+idx,"自愿反馈 "+label+":开头节奏"+chr(65+idx)),time.time())
        l.accept(x,g.pinned)
        assert g.inspect(sample(95+idx,"自愿反馈 "+label+":开头节奏"+chr(65+idx)),time.time()) is None
    assert l.day["feedback"]=={"好评/节奏":1,"批评/节奏":1,"建议/节奏":2}
    assert l.digest_report()["repeated"]==[dict(category="建议/节奏",count=2)]
    assert msg not in l.file.read_text("utf8") and code not in l.file.read_text("utf8")
    restart=Ledger(folder,LIMITS)
    gate2=Gate(BOT,GROUP,LIMITS,restart.key,NOW-2,restart.state["pinned"])
    assert not gate2.inspect(sample(31,"测试 "+gate2.code),time.time(),restart.seen)
    assert not gate2.inspect(sample(70,"测试 "+gate2.code,user_id="7044"),time.time(),restart.seen)
    assert not gate2.inspect(start,time.time(),restart.seen)
    assert not restart.blocked()
    host.ingest(sample(80,"请详细推导这个物理问题"))
    host.chat.live_rows()[-1]["received_at"]-=3
    FakeSend.uncertain=True
    await host.respond()
    assert host.reason=="receipt_review" and l.day["unknown"]==1 and l.day["Middle"]==1
    assert Ledger(folder,LIMITS).blocked()=="review" and FakeSend.count==3
    host.chat.close()


async def community_check(folder):
    FakeSend.count=0
    FakeSend.uncertain=False
    host=Resident.__new__(Resident)
    host.limits,host.local=LIMITS,folder
    host.chat=OfflineChat(folder)
    host.ledger=l=Ledger(folder,LIMITS)
    host.gate=g=CommunityGate(BOT,GROUP,LIMITS,l.key,NOW-4,l)
    host.community=True
    host.model=FakeModel()
    host.cancel=threading.Event()
    host.ready,host.connection,host.reason=True,"connected",""
    host.queue,host.current,host.drop_generation=[],[],False
    host.lock,host.test_calls,host.refresh=threading.RLock(),0,0
    host.snapshot=lambda phase: None
    host.notify=lambda:None
    host.recent_sends=[]
    host.ingest(sample(1,""))
    host.ingest(sample(1,""))
    host.ingest(sample(2,"",user_id="7044"))
    host.ingest(sample(3,"",user_id=BOT))
    host.ingest(sample(4,"",message_type="private"))
    assert len(host.queue)==2 and g.counts["duplicate_event"]==1
    from dataclasses import replace
    a,b=host.queue
    assert community_ready([replace(a,arrived=NOW-8),replace(b,arrived=NOW)],NOW,2.2,7,0,2)
    assert not community_ready([replace(a,arrived=NOW-8),replace(a,arrived=NOW)],NOW,2.2,7,0,2)
    for row in host.chat.live_rows():
        row["received_at"]-=3
    for _ in range(2):
        await host.respond()
    assert not host.reason and l.day["receipt_ok"]==2 and not l.day["turn_requests"],host.reason
    host.ingest(sample(5,"橙酱说只用五分钟剪辑",False,8001))
    host.ingest(sample(6,"那你信吗",False))
    host.ingest(sample(7,"午饭吃什么",False,user_id="7055"))
    assert len(host.queue)==2
    for row in host.chat.live_rows():
        row["received_at"]-=3
    await host.respond()
    assert l.day["receipt_ok"]==3 and l.day["turn_requests"]==1 and l.day["merged"]==1
    restored=CommunityGate(BOT,GROUP,LIMITS,l.key,NOW-4,Ledger(folder,LIMITS))
    assert not restored.replies and not restored.context
    assert restored.inspect(sample(77,"那换成游戏呢",False,8001),time.time()).kind=="quote"
    assert not restored.inspect(sample(78,"这句呢",False,8100),time.time())
    assert not restored.ledger.own_reply(BOT,GROUP,8001,time.time()+86401)
    assert not restored.ledger.own_reply(BOT,"other",8001,time.time())
    host.ingest(sample(8,"Grace 在吗",False,user_id="7066"))
    assert len(host.queue)==1 and host.queue[0].kind=="ping"
    host.ingest(sample(9,"别回复我",True,user_id="7066"))
    assert not host.queue and not host.reason and not host.chat.live_rows()
    host.ingest(sample(10,"先撤回这条",user_id="7067"))
    host.ingest(sample(11,"在吗",user_id="7068"))
    host.ingest(dict(post_type="notice",notice_type="group_recall",message_id=10,self_id=BOT,group_id=GROUP))
    assert not host.reason and [i.uid for i in host.queue]==["7068"] and len(host.chat.live_rows())==1
    host.ingest(sample(12,"别回我",user_id="7068"))
    assert not host.queue and not host.chat.live_rows()
    g.expire(time.time()+LIMITS["follow_seconds"]+1)
    assert not g.dialogues and not g.context
    noon=NOW-NOW%86400+4*3600
    l.day["last_answer_at"]=0
    warm=CommunityGate(BOT,GROUP,LIMITS,l.key,noon-2,l)
    first=sample(81,"这段游戏直播挺有趣",False,time=noon)
    second=sample(82,"战地直播剪辑真快",False,time=noon+3,user_id="7010")
    assert warm.inspect(first,noon) is None
    assert warm.inspect(sample(84,"喜欢这场游戏",False,time=noon+2),noon+2) is None
    topic=warm.inspect(second,noon+3)
    assert topic and topic.kind=="topic"
    l.accept(topic,"")
    assert not warm.inspect(sample(83,"战地游戏剪辑",False,time=noon+5),noon+5)
    warm.confirm([topic],8011,"开场")
    l.persist()
    cold=CommunityGate(BOT,GROUP,LIMITS,l.key,noon+6,Ledger(folder,LIMITS))
    assert cold.opener_wait
    assert not cold.inspect(sample(85,"战地游戏好玩吗",False,time=noon+3600),noon+3600)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        fresh=Ledger(Path(tmp),LIMITS)
        prompt=sample(86,"群里好安静",False,time=noon)
        assert not CommunityGate(BOT,GROUP,LIMITS,l.key,noon-2,fresh,False).inspect(prompt,noon)
        invite=CommunityGate(BOT,GROUP,LIMITS,l.key,noon-2,fresh)
        response=invite.inspect(prompt,noon)
        assert response.kind=="topic" and local_reply([response]) in OPENINGS
        assert not fresh.day["turn_requests"]
    assert not community_profile({},"verified")
    try:
        community_profile({"authorized_binding":"verified","mode":"other"},"verified")
        raise AssertionError("scope")
    except PermissionError:
        pass
    host.chat.close()


def main():
    assert __debug__
    assert route("接梗")=="Light" and route("深度分析")=="Middle"
    assert route("","idle") is None and route("","period_summary")=="Middle"
    assert not accepted_reply("读取私人文件") and not accepted_reply("9"*9)
    assert not accepted_reply("[CQ:at,qq=all]") and accepted_reply("那就再来一把。")
    p=start_params(HERE,public_card(CARD),"Middle")
    assert p["isolatedDynamicTools"] and not p["dynamicTools"] and not p["environments"]
    assert p["config"]["model_reasoning_effort"]=="medium" and not p["allowProviderModelFallback"]
    try:
        verify_thread({"isolatedDynamicTools":False},"Light")
        raise AssertionError("isolation")
    except RuntimeError:
        pass
    lockname="replay_"+uuid.uuid4().hex
    lock=SingleInstance(lockname)
    try:
        try:
            SingleInstance(lockname)
            raise AssertionError("second instance")
        except RuntimeError:
            pass
    finally:
        lock.close()
    with tempfile.TemporaryDirectory(dir=HERE/"local") as tmp:
        asyncio.run(exercise(Path(tmp)))
    with tempfile.TemporaryDirectory(dir=HERE/"local") as tmp:
        asyncio.run(community_check(Path(tmp)))
        print("COMMUNITY PASS | two speakers / plain @ / quoted continuation / opt-out / opener cooldown / invitation / recall / burst")
    with tempfile.TemporaryDirectory(dir=HERE/"local") as tmp:
        l=Ledger(Path(tmp),{**LIMITS,"calls_per_day":1})
        path=Path(tmp)/"fixture.json"
        path.write_text(json.dumps({"account":BOT}),"utf8")
        grant=dict(scope="original_profile_only",autonomous=True,actions=["status","bio","avatar","post"])
        controls=dict(enabled=True,post_visibility="friends",owner_grant=grant)
        cfg=dict(group_config=str(path),grace_account=controls)
        assert authorize(cfg,"bio","editorial-test",BOT,BOT)
        for kind,live,visibility,auto in (("post",BOT,"public",True),("bio",OWNER,"friends",True),
                ("dm",BOT,"friends",True),("avatar",BOT,"friends",False)):
            grant["autonomous"]=auto
            controls["post_visibility"]=visibility
            try:
                authorize(cfg,kind,"editorial-test",BOT,live)
                raise AssertionError("wrong account or scope")
            except PermissionError:
                pass
        assert l.reserve("Light",2)
        l.record(dict(model="fixture",level="Light",effort="low",status="completed",
                      usage=dict(totalTokens=1),model_seconds=.1))
        assert l.blocked()=="budget" and not l.reserve("Light",2)
    print("OFFLINE PASS | permissions / mention / merge / quote / follow / privacy / duplicates / restart / "
          "Tulpa plan + fake receipt / UNKNOWN latch / feedback / budget / single instance | live sends=0 model=0")


if __name__=="__main__":
    main()
