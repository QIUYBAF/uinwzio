"""Explicit incremental pull of the public card only. No chat data or credentials."""
from datetime import date
import json
import urllib.error
import urllib.request

from ledger import read, save
from model_host import public_card

URL="https://raw.githubusercontent.com/QIUYBAF/uinwzio/master/00_ProjectOS/tools/ops01_grace/channel.json"


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("unexpected_redirect")


def revision(obj):
    stamp,n=obj["revision"].split(".")
    return date.fromisoformat(stamp),int(n)


def update(here,opener=None):
    path=here/"channel.json"
    state=here/"local"/"card_sync.json"
    current=read(path)
    public_card(current)
    old=read(state,{})
    headers={"User-Agent":"OPS01-public-card/1","Accept":"application/json"}
    if old.get("etag") and old.get("revision")==current["revision"]:
        headers["If-None-Match"]=old["etag"]
    try:
        with (opener or urllib.request.build_opener(Direct)).open(
                urllib.request.Request(URL,headers=headers),timeout=12) as response:
            data=response.read(8193)
            if len(data)>8192:
                raise ValueError("card_too_big")
            new=json.loads(data.decode("utf-8-sig"))
            etag=response.headers.get("ETag")
    except urllib.error.HTTPError as exc:
        if exc.code==304 and "If-None-Match" in headers:
            print("NOT_MODIFIED",current["revision"])
            return
        raise
    public_card(new)
    if new!=current:
        if revision(new)<=revision(current):
            raise ValueError("card_conflict")
        save(path,new)
    save(state,dict(etag=etag,revision=new["revision"]))
    print("UPDATED" if new!=current else "MATCH",new["revision"],len(data),"payload bytes")
