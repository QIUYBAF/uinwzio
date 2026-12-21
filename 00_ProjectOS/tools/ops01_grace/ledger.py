"""Only counters, keyed deduplication and short-lived operating state. Never log chat."""
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import secrets
import time

from gate import EFFORT, LABELS, TOPICS, digest


def save(path, data):
    tmp = path.with_suffix(path.suffix+".partial")
    with tmp.open("w",encoding="utf8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
        f.flush()
        os.fsync(f.fileno())
    for retry in range(5):
        try:
            os.replace(tmp,path)
            return
        except PermissionError:
            if retry==4:
                raise
            time.sleep(.05)


def read(path,default=None):
    return json.loads(path.read_text("utf-8-sig")) if path.exists() else default


def limits_at(folder):
    cfg = read(folder/"limits.json")
    bounds = {"calls_per_day":(0,100),"middle_per_day":(0,20),"tokens_per_day":(0,250000),
        "joins_per_day":(0,12),"openers_per_day":(0,4),"join_cooldown_seconds":(90,3600),
        "messages_per_day":(1,100),
        "calls_per_test":(1,12),"test_seconds":(60,1200),"follow_seconds":(5,180),
        "merge_seconds":(.5,6),"max_collect_seconds":(2,15),"turn_timeout_seconds":(10,100)}
    if set(cfg)!=set(bounds):
        raise ValueError("limits_fields")
    for k,(low,high) in bounds.items():
        if type(cfg[k]) not in (int,float) or not low<=cfg[k]<=high:
            raise ValueError("limits_range")
        if k!="merge_seconds" and type(cfg[k]) is not int:
            raise ValueError("limits_type")
    if cfg["merge_seconds"]>cfg["max_collect_seconds"]:
        raise ValueError("limits_merge")
    return cfg


def today():
    return datetime.now().date().isoformat()


def empty_day():
    return {"date":today(),"accepted":0,"batches":0,"merged":0,"turn_requests":0,
            "Light":0,"Middle":0,"completed":0,"usage_missing":0,"totalTokens":0,
            "inputTokens":0,"cachedInputTokens":0,"outputTokens":0,"reasoningOutputTokens":0,
            "ipc_prompt_bytes":0,"receipt_ok":0,"unknown":0,"failed":0,"latency_s":[],
            "kinds":{},"feedback":{},"model_seconds":[],"last_model":None}


class Ledger:
    def __init__(self,local,limits):
        self.local, self.limits = local,limits
        self.file = local/"ledger.json"
        self.state = read(self.file)
        if self.state is None:
            self.state = dict(salt=secrets.token_hex(32),pinned="",seen={},pending=None,
                              review="",day=empty_day(),previous=[])
        self.key = bytes.fromhex(self.state["salt"])
        if self.state["pending"]:
            self.state["review"] = "delivery_review" if self.state["pending"]=="dispatch" else "usage_review"
        self.roll()
        self.persist()

    def persist(self):
        save(self.file,self.state)

    @property
    def day(self):
        return self.state["day"]

    def roll(self):
        if self.day["date"]!=today():
            self.state["previous"]=(self.state["previous"]+[self.day])[-7:]
            self.state["day"]=empty_day()
            self.state["seen"]={k:v for k,v in self.state["seen"].items() if v>time.time()-172800}
            self.persist()

    def seen(self,key):
        return key in self.state["seen"]

    def remember_reply(self,bot,group,mid,at):
        # Retain only keyed matches to our own confirmed bubbles, never quoted text.
        refs=self.state.setdefault("confirmed_refs",{})
        refs[digest(self.key,"own",bot,group,mid)]=int(at)
        self.state["confirmed_refs"]={k:v for k,v in list(refs.items())[-32:] if at-v<=86400}

    def own_reply(self,bot,group,mid,now):
        stamp=self.state.get("confirmed_refs",{}).get(digest(self.key,"own",bot,group,mid))
        return stamp is not None and 0<=now-stamp<=86400

    def accept(self,item,pinned):
        self.roll()
        if self.seen(item.key):
            raise RuntimeError("duplicate")
        if pinned:
            self.state["pinned"] = pinned
        self.state["seen"][item.key]=item.arrived
        self.day["accepted"]+=1
        kinds = self.day["kinds"]
        kinds[item.kind]=kinds.get(item.kind,0)+1
        if item.feedback:
            label,tags = item.feedback
            for tag in tags:
                if label in LABELS and (tag in TOPICS or tag=="其他"):
                    k=label+"/"+tag
                    self.day["feedback"][k]=self.day["feedback"].get(k,0)+1
        self.persist()

    def blocked(self,level="Light"):
        self.roll()
        d=self.day
        if self.state["review"] or self.state["pending"]:
            return "review"
        if (d["usage_missing"] or d["turn_requests"]>=self.limits["calls_per_day"]
                or d["totalTokens"]>=self.limits["tokens_per_day"]
                or (level=="Middle" and d["Middle"]>=self.limits["middle_per_day"])):
            return "budget"
        return ""

    def reserve(self,level,size):
        if level not in EFFORT or self.blocked(level):
            return False
        d=self.day
        d["turn_requests"]+=1
        d[level]+=1
        d["ipc_prompt_bytes"]+=size
        self.state["pending"]="inference"
        self.persist()
        return True

    def record(self,metrics):
        d=self.day
        d["last_model"]={k:metrics[k] for k in ("model","level","effort","status")}
        d["model_seconds"].append(metrics["model_seconds"])
        d["completed"]+=int(metrics["status"]=="completed")
        if metrics["usage"] is None:
            d["usage_missing"]+=1
        else:
            for k,v in metrics["usage"].items():
                if k.endswith("Tokens") and k in d and type(v) is int:
                    d[k]+=v
        self.state["pending"]=None
        self.persist()

    def sending(self):
        if self.state["pending"] or self.state["review"]:
            raise RuntimeError("uncertain")
        self.state["pending"]="dispatch"
        self.persist()

    def result(self,status,arrived):
        d=self.day
        self.state["pending"]=None
        if status=="SUCCEEDED":
            d["receipt_ok"]+=1
            d["latency_s"].append(round(time.time()-arrived,3))
        elif status=="UNKNOWN":
            d["unknown"]+=1
            self.state["review"]="delivery_review"
        else:
            d["failed"]+=1
        self.persist()

    def digest_report(self):
        d=self.day
        fb=d["feedback"]
        def section(labels,minimum=1):
            return [{"category":k,"count":v} for k,v in sorted(fb.items())
                    if k.split("/")[0] in labels and v>=minimum]
        return dict(project="OPS-01",date=d["date"],sample="仅本群有明确意愿的反馈，不代表群体",
                    topics="未对闲聊采样",feedback=section(("好评","批评","建议","问题")),
                    repeated=section(("问题","建议"),2),ideas=section(("选题",)),
                    management=section(("管理",)),daily=d,review=self.state["review"] or None,
                    qq_external_bytes=None,bot_external_bytes=None)
