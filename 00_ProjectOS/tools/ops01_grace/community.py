"""Live, single-group selection. Keep no member history or content on disk."""
from collections import Counter, deque
from datetime import datetime
import re
import time
import unicodedata

from conversation_control import is_peer_input, relation
from policy import CHAT_ZONE
from gate import Gate, Item, digest, PRIVATE, FOLLOW, SUBMIT, topics

NAME=re.compile(r"(?i)^[\s@]*(?:grace|astr[ao]|格蕾丝|格蕾斯|格雷斯)(?![a-z])[\s，,:：。!！~～、]*")
NAMED=re.compile(r"(?i)(?:^|[，,、 ])(?:grace|astr[ao]|格蕾丝|格蕾斯|格雷斯)(?:呢|你|在吗|[?？!！,，：: ]|$)")
ACK=re.compile(r"^(?:嗯+|好[的吧啊]?|哦+|行|知道了|OK|谢谢|收到|哈+|[6]+|晚安|拜拜)[呀啦呢哦哈~。!！ ]*$",re.I)
END=re.compile(r"(?:不要|先别|别再|不想|别|不用)(?:再)?(?:回复我|回我|回了|回复|聊了|搭理我)|先不聊|停止测试|结束测试|暂停测试|退订|不要统计|不参与统计|别统计|别打扰")
PING=re.compile(r"^(?:在[吗嘛么不]?|在不在|在不在呀|人呢|还在吗|测试|测试一下|能看见吗|能看到吗|看得到吗|收到吗|听得见吗|醒醒|出来一下|你好|hi|hello|嗨|早|早安|早上好|晚上好|中午好|[?？]+)[呀啊呢嘛么哇啦]?[。！？!?~～.，, ]*$",re.I)
ASK=re.compile(r"大家|大伙|你们|有人|有谁|求推荐|怎么看|觉得|为啥|为什么|怎么|是不是|有没|哪[个部一]|[?？]")
INVITE=re.compile(r"^(?:(?:群里|这里|今天)(?:怎么|也)?(?:这么|这么的|好|真|有点|太)?(?:安静|冷清)|(?:来|找|开|起|抛|挑起|整)(?:点|一?个)(?:有趣的|新)?话题|有(?:没有|啥|什么)话题(?:可以聊|聊聊|聊)?|聊点(?:啥|什么)(?:好呢)?)[了啊呀吧嘛呢吗哦~?？!！。 ]*$")
REST=re.compile(r"晚安|先睡|休息了|不想聊|别接话|别插话|别起话题|安静一下|让.{0,3}安静|闭嘴|别说了|别吵")
THEME=re.compile(r"战地|BF[1-6V]|我的世界|天际线|MC\b|游戏|动画|二次元|漫画|同人|少女终末|一光年|物理|相对论|科学|橙酱|薇纷芳橙|壁纸|有栖|校园|AI娘|剪辑|新作|新视频|群里的AI",re.I)
SENSITIVE=re.compile(r"事故|重病|自伤|自杀|去世|葬礼|吵架|救命|霸凌|诈骗|维权|投诉|举报|隐私|账户|特效药|武器|枪械|弹药|爆炸物")
HELP_REPLY="我是橙酱的 AI 搭档。想提交可发「自愿反馈 批评：开头太慢」。好评、批评、建议、问题、选题、管理都行，只汇总类别和次数，闲聊不统计。"
OPENINGS=(
    "如果能给战地加一个赛后奖项，我提名「全队唯一记得占点的人」。你们加哪个？",
    "旧 MC 存档里最舍不得拆的，往往是第一晚那个火柴盒。你们的还在吗？",
    "假如动画里有个角色能看见鼠标，第一件事是跟它握手，还是把它赶出画面？",
    "要是能把一段游戏回忆拍成动画，我想看大家第一次配合成功时的语音现场。",
)


def community_profile(profile,pin):
    if not profile:
        return False
    if (profile.get("authorized_binding")!=pin or profile.get("mode")!="community"
            or profile.get("channel_scope")!="original_group_only"
            or type(profile.get("allow_scoped_topic")) is not bool):
        raise PermissionError("group_authorization")
    return True


class CommunityGate(Gate):
    def __init__(self, bot, group, limits, key, now, ledger,allow_topic=True):
        super().__init__(bot, group, limits, key, now)
        self.code=""
        self.ledger=ledger
        self.counts=Counter()
        self.last_seen=0
        self.last_kind=""
        self.dialogues={}
        self.muted=set()
        self.interest=deque(maxlen=6)
        self.last_activity=0
        self.allow_topic=allow_topic
        self.last_spontaneous=ledger.day.get("last_join_at",0)
        self.answered=ledger.day.get("last_answer_at",0)
        self.quiet_until=0
        self.last_by_key={}
        self.opener_wait=ledger.day.get("opener_wait",False)

    def expire(self,now):
        self.dialogues={k:v for k,v in self.dialogues.items() if now-v["at"]<=self.limits["follow_seconds"]}
        while self.interest and now-self.interest[0][0]>180:
            self.interest.popleft()
        self.last_by_key={k:t for k,t in self.last_by_key.items() if now-t<12}
        if self.opener_wait and not self.ledger.day.get("opener_wait"):
            self.opener_wait=False

    def forget(self,uid):
        self.dialogues.pop(uid,None)
        self.interest.clear()
        self.context=[]

    def reject(self,code):
        self.counts[code]+=1
        self.last_kind=code

    def inspect(self, event, now, duplicate=lambda k:False):
        if (not isinstance(event,dict) or event.get("post_type")!="message"
                or event.get("message_type")!="group" or str(event.get("self_id"))!=self.bot
                or str(event.get("group_id"))!=self.group):
            return
        self.last_seen=round(now,1)
        self.counts["group_events"]+=1
        uid=str(event.get("user_id") or (event.get("sender") or {}).get("user_id") or "")
        mid=str(event.get("message_id",""))
        stamp=event.get("time")
        if not is_peer_input({**event,"sender_id":uid},self.bot) or any(
                event.get(k) for k in ("virtual","is_notify","is_system")):
            return self.reject("self_or_system")
        if (not re.fullmatch(r"[1-9][0-9]{3,18}",uid) or not re.fullmatch(r"-?[1-9]\d{0,19}",mid)
                or type(stamp) not in (int,float)):
            return self.reject("invalid_identity")
        if stamp>1e12:
            stamp=stamp/1000
        if not max(self.start,now-45)<=stamp<=now+5:
            return self.reject("old_or_skewed")
        key=digest(self.key,self.bot,self.group,mid)
        if duplicate(key):
            return self.reject("duplicate_event")
        raw=event.get("message")
        if isinstance(raw,str):
            raw=[dict(type="text",data={"text":raw})]
        if not isinstance(raw,list) or not 1<=len(raw)<=32:
            return self.reject("unknown_format")
        texts,ats,refs=[],set(),[]
        media=False
        for part in raw:
            if not isinstance(part,dict) or not isinstance(part.get("data"),dict):
                return self.reject("unknown_format")
            kind,d=part.get("type"),part["data"]
            if kind=="text" and isinstance(d.get("text"),str):
                texts.append(d["text"][:600])
            elif kind=="at":
                ats.add(str(d.get("qq","")))
            elif kind=="reply":
                refs.append(str(d.get("id","")))
            elif kind not in ("face","emoji"):
                media=True
        msg=" ".join(unicodedata.normalize("NFKC","".join(texts)).split()).strip("\u200b\ufeff")
        direct=self.bot in ats
        if direct:
            self.counts["real_mentions"]+=1
        quote=next((ref for ref in refs if ref in self.replies
                    or self.ledger.own_reply(self.bot,self.group,ref,now)),"")
        if (ats and not direct) or (refs and not quote and not direct):
            return self.reject("other_target")
        named=bool(NAME.match(msg) or NAMED.search(msg))
        explicit=direct or named or bool(quote)
        if named:
            msg=NAME.sub("",msg).strip()
        # Do not forward a retired pairing code or treat it as an authorization.
        msg=re.sub(r"^测试\s+[a-fA-F0-9]{12}(?:\s+|$)","",msg)
        if len(msg)>360 or any(unicodedata.category(c).startswith("C") for c in msg):
            return self.reject("unsupported_text")
        if END.search(msg) or (explicit and REST.search(msg) and "晚安" not in msg):
            self.muted.add(uid)
            self.forget(uid)
            self.quiet_until=now+300
            return self.reject("quiet_request")
        if PRIVATE.search(msg):
            return self.reject("private_or_unsafe")
        if not explicit and (REST.search(msg) or SENSITIVE.search(msg)):
            self.interest.clear()
            self.quiet_until=now+300
            return self.reject("rest_or_sensitive")
        if uid in self.muted:
            if not explicit:
                return self.reject("quiet")
            self.muted.discard(uid)
        if not msg and not explicit:
            return self.reject("no_text")
        key2=digest(self.key,uid,msg or "(ping)",quote)
        if now-self.last_by_key.get(key2,0)<10:
            return self.reject("duplicate_text")
        self.expire(now)
        previous=self.dialogues.get(uid,{})
        fresh=0<=now-previous.get("at",0)<=self.limits["follow_seconds"]
        kind="quote" if quote else "mention" if direct else "named" if named else ""
        feedback=()
        if msg.startswith("自愿反馈"):
            sub=SUBMIT.fullmatch(msg)
            if sub:
                feedback=(sub[1],tuple(sorted(topics(sub[2]) or {"其他"})))
                kind,msg="feedback",""
            else:
                kind,msg="help",""
        elif explicit and msg in ("反馈说明","如何反馈","反馈规则","怎么反馈"):
            kind,msg="help",""
        elif explicit and not msg and media:
            kind="media"
        elif explicit and (not msg or PING.fullmatch(msg)):
            kind="ping"
        elif explicit and msg in ("你是谁","你是谁?","你是什么","你是AI吗","你是AI吗?"):
            kind="identity"
        elif not explicit:
            if media or not msg or ACK.fullmatch(msg):
                return self.reject("smalltalk")
            focus=[dict(sender_id=uid,received_at=previous.get("at",0))] if fresh else []
            same=relation(dict(sender_id=uid,content=msg),focus,account=self.bot,now=now,
                          window=self.limits["follow_seconds"]) in ("supplement","correction")
            if same and (FOLLOW.search(msg) or topics(msg)&previous.get("topics",set())
                         or now-previous["at"]<=6 or (now-previous["at"]<=35 and ASK.search(msg))):
                kind="follow"
            else:
                invitation=bool(INVITE.fullmatch(msg))
                if not invitation and not THEME.search(msg):
                    return self.reject("unrelated")
                tags=topics(msg)
                if re.search("动画|二次元|漫画|同人|少女终末|有栖|校园|AI娘",msg,re.I):
                    tags.add("动画")
                if re.search("橙酱|薇纷芳橙|新作|新视频|剪辑",msg):
                    tags.add("创作")
                if re.search("物理|相对论|一光年",msg):
                    tags.add("科学")
                another=any(who!=uid and previous_tags & tags for _,who,previous_tags in self.interest)
                self.interest.append((now,uid,tags))
                d=self.ledger.day
                used=d["kinds"].get("topic",0)+d["kinds"].get("join",0)
                if (not self.allow_topic or self.opener_wait or now<self.quiet_until
                        or self.ledger.blocked() or d["receipt_ok"]>=self.limits["messages_per_day"]
                        or d["turn_requests"]>=max(0,self.limits["calls_per_day"]-3)
                        or used>=self.limits["joins_per_day"]
                        or now-self.last_spontaneous<self.limits["join_cooldown_seconds"]
                        or now-self.answered<300 or not 8<=datetime.fromtimestamp(now,CHAT_ZONE).hour<23):
                    return self.reject("participation_budget")
                if not invitation and ASK.search(msg):
                    kind="join"
                elif (invitation or another) and d["kinds"].get("topic",0)<self.limits["openers_per_day"]:
                    kind="topic"
                else:
                    return self.reject("no_opening")
                self.last_spontaneous=now
                d["last_join_at"]=int(now)
        if kind in ("mention","quote","named","follow","ping"):
            self.opener_wait=False
            self.ledger.day["opener_wait"]=False
        self.last_by_key[key2]=now
        self.counts["eligible"]+=1
        self.last_kind=kind
        self.last_activity=now
        if kind not in ("feedback","help"):
            self.dialogues[uid]=dict(at=now,topics=topics(msg)|previous.get("topics",set()),
                                     context=previous.get("context",[]))
        return Item(uid,mid,int(stamp),now,msg,kind,key,quote,feedback)

    def prepare(self,batch):
        self.context=list(self.dialogues.get(batch[0].uid,{}).get("context",[]))

    def confirm(self,batch,mid,reply):
        self.turns+=1
        self.answered=time.time()
        self.ledger.day["last_answer_at"]=int(self.answered)
        self.ledger.remember_reply(self.bot,self.group,mid,self.answered)
        self.has_notice=True
        self.replies[str(mid)]=reply[:122]
        if len(self.replies)>32:
            self.replies.pop(next(iter(self.replies)))
        uid=batch[0].uid
        if all(i.kind in ("topic","join") for i in batch):
            self.opener_wait=True
            self.ledger.day["opener_wait"]=True
        if uid in self.dialogues:
            slot=self.dialogues[uid]
            slot["at"]=self.answered
            slot["context"]=(slot["context"]+[" ".join(i.text for i in batch)[:240],reply[:122]])[-4:]
            slot["topics"] |= topics(reply)


def local_reply(batch):
    kinds={x.kind for x in batch}
    if len(batch)==1 and batch[0].kind=="topic" and INVITE.fullmatch(batch[0].text):
        return OPENINGS[datetime.fromtimestamp(batch[0].stamp,CHAT_ZONE).toordinal()%len(OPENINGS)]
    if kinds-{"help","feedback","media","ping","identity"}:
        return None
    if "help" in kinds:
        return HELP_REPLY
    if "feedback" in kinds:
        return "这条我只记匿名分类和次数，原话不进总结。"
    if "identity" in kinds:
        return "我是 Grace，橙酱的 AI 搭档。平时帮她做节目，偶尔负责拆台。"
    if "media" in kinds:
        return "我在，这轮只看文字，没读附件。"
    return ("在呢，刚才潜水去了。","嗯？我在。","在，没掉线。")[int(batch[0].key[:4],16)%3]
