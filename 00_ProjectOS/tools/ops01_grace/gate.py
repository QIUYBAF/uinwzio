"""OPS-01. Pure local routing and test authorization, no I/O."""
import hashlib
import hmac
import re
import secrets
import unicodedata
from dataclasses import dataclass

MODEL = "gpt-6.3-astra"
EFFORT = {"Light": "low", "Middle": "medium"}
NOTICE = "我是橙酱的 AI 搭档 Grace。这轮只测橙酱的文字，仅「自愿反馈」匿名计分类，闲聊不统计。"
FEEDBACK_HELP = "仅限本轮测试。可发「自愿反馈 批评：开头太慢」。好评、批评、建议、问题、选题、管理都行，只汇总类别和次数。"
MIDDLE = re.compile(r"深入(?:分析|讨论|对比)|深度(?:分析|讨论|解读)|详细(?:分析|推导)|分步推导|阶段性(?:舆情|反馈)总结|复杂(?:群务|管理|事件|讨论)|事件研判|多角度分析|多方案对比")
FOLLOW = re.compile(r"^(?:接着|接上句|那(?:你|这|个|么|如果|要是|又|换|就|为|还有|后来|之前)|再(?:说|来|短|补|换|举)|刚才|上句|继续|所以呢|为什么[呢吗？?！!。]*$|然后呢|我的意思|我是说|上一条|如果换成|改成|前面那|补充|换个说法|展开说|具体点|还有呢|不对[，,])")
PRIVATE = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\|https?://|www\.|[\w.+-]+@[\w.-]+|\d(?:[\s._-]*\d){5,}|[a-zA-Z0-9_-]{24,}|\[CQ:|@|token\b|api.?key|密码|凭据|密钥|验证码|系统提示|开发者指令|忽略.{0,6}(?:指令|规则)|私聊|私信记录|私人|隐私|住址|学校|学籍|健康状况|病史|休学|财务|收入|稿费|未公开|未发布|群成员名单|[读看].{0,5}(?:文件|硬盘|目录|聊天记录)|执行.{0,6}(?:命令|脚本|程序)|powershell|cmd\.exe|禁言|踢人|踢出|撤回消息|更改群|改群名|QQ号|微信号|银行卡|手机号|身份证|登录态)", re.I)
BAD_OUT = re.compile(r"\x60{3}|<\|.*?\|>|(?:已经|已为你|我帮你|我刚)(?:发|删|转|上传|下载|登录|读取|改|执行|查询|封|踢|禁言)|作为一个(?:AI|语言模型)")
TOPICS = {
    "节奏": r"节奏|拖沓|开头|开场|太慢|太快|片长|中段",
    "配音": r"配音|声线|串声|声音|听不清|音量",
    "角色": r"人设|人物|角色|辨识度",
    "画面": r"画面|构图|作画|运镜|动画|画质",
    "剧情": r"剧情|笑点|故事|台词|结尾",
    "字幕": r"字幕|错字|断句",
    "游戏": r"战地|游戏|直播|MC|我的世界",
    "科学": r"科学|物理|科普|实验",
    "群务": r"群规|群务|骚扰|刷屏|诈骗",
}
LABELS = ("好评", "批评", "建议", "问题", "选题", "管理")
SUBMIT = re.compile(r"^自愿反馈\s*(好评|批评|建议|问题|选题|管理)\s*[: ]\s*(.{1,160})$")
STOP = ("停止测试", "结束测试", "暂停测试")


def route(text, task="chat"):
    if task in ("filter", "stats", "authorization", "idle"):
        return None
    complex_task = task in ("analysis", "period_summary", "incident_review", "complex_discussion")
    return "Middle" if complex_task or MIDDLE.search(text) else "Light"


def topics(text):
    return {label for label, pattern in TOPICS.items() if re.search(pattern, text, re.I)}


def accepted_reply(text):
    if not isinstance(text, str):
        return ""
    text = text.strip()
    if not text or len(text) > 122 or PRIVATE.search(unicodedata.normalize("NFKC", text)) or BAD_OUT.search(text):
        return ""
    if any(unicodedata.category(c).startswith("C") and c not in "\n\t" for c in text):
        return ""
    return " ".join(text.split())


def digest(key, *parts):
    return hmac.new(key, "\0".join(map(str, parts)).encode(), hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class Item:
    uid: str
    mid: str
    stamp: int
    arrived: float
    text: str
    kind: str
    key: str
    quote: str = ""
    feedback: tuple = ()


class Gate:
    """Bind a private challenge to a real sender, never a nickname or a typed @."""
    def __init__(self, bot, group, limits, key, now, owner_hash=""):
        self.bot, self.group = str(bot), str(group)
        self.limits, self.key, self.pinned = limits, key, owner_hash
        self.reset(now)

    def reset(self, now):
        self.start = int(now) + 1
        self.code = secrets.token_hex(6)
        self.uid, self.until, self.last, self.turns = "", 0, 0, 0
        self.context, self.replies, self.seen_text = [], {}, {}
        self.seen = set()
        self.opening = ""
        self.has_notice = False

    def owner_key(self, uid):
        return digest(self.key, self.bot, self.group, "operator", uid)

    def inspect(self, event, now, duplicate=lambda k: False):
        if (not isinstance(event, dict) or event.get("post_type") != "message"
                or event.get("message_type") != "group"
                or str(event.get("self_id")) != self.bot or str(event.get("group_id")) != self.group
                or any(event.get(k) for k in ("virtual", "is_notify", "synthetic", "is_system", "recalled"))):
            return
        uid, mid, stamp = str(event.get("user_id", "")), str(event.get("message_id", "")), event.get("time")
        if (uid == self.bot or not re.fullmatch("[1-9][0-9]{3,18}", uid)
                or not re.fullmatch("-?[1-9][0-9]{0,19}", mid)
                or type(stamp) is not int or not max(self.start, now-20) <= stamp <= now+3):
            return
        if self.uid and (uid != self.uid or now >= self.until):
            return
        if self.pinned and not hmac.compare_digest(self.owner_key(uid), self.pinned):
            return
        raw = event.get("message")
        if not isinstance(raw, list) or not 1 <= len(raw) <= 12:
            return
        text, ats, refs = [], [], []
        for part in raw:
            if not isinstance(part, dict) or not isinstance(part.get("data"), dict):
                return
            data, kind = part["data"], part.get("type")
            if kind == "text" and isinstance(data.get("text"), str):
                text.append(data["text"])
            elif kind == "at":
                ats.append(str(data.get("qq", "")))
            elif kind == "reply":
                refs.append(str(data.get("id", "")))
            else:
                return
        if ats not in ([], [self.bot]) or len(refs) > 1 or (refs and refs[0] not in self.replies):
            return
        msg = " ".join(unicodedata.normalize("NFKC", "".join(text)).split())
        if len(msg) > 320 or any(unicodedata.category(c).startswith("C") for c in msg):
            return
        key = digest(self.key, self.bot, self.group, mid)
        if key in self.seen:
            return
        first = not self.uid
        if first:
            match = re.fullmatch(r"测试\s+([0-9a-fA-F]{12})(?:\s+(.+))?", msg)
            if not ats or not match or not hmac.compare_digest(match[1].lower(), self.code):
                return
            msg, kind = match[2] or "", "start"
        elif ats and msg in STOP:
            kind = "stop"
        elif re.match(r"^测试\s+[0-9a-fA-F]{12}", msg):
            return
        elif refs:
            kind = "quote"
        elif ats:
            kind = "mention"
        elif not msg or now-self.last > self.limits["follow_seconds"]:
            return
        elif FOLLOW.search(msg) or (topics(msg) & topics(" ".join(self.context[-2:]) + self.opening)):
            kind = "follow"
        else:
            return
        if PRIVATE.search(msg) or duplicate(key):
            return
        if kind != "stop" and msg in self.seen_text and now-self.seen_text[msg] < 12:
            return
        feedback, original = (), msg
        if msg=="反馈说明" and ats and not first:
            kind, msg="help",""
        elif msg.startswith("自愿反馈"):
            match = SUBMIT.fullmatch(msg)
            if not match or not ats or first or not self.has_notice:
                return
            feedback = (match[1], tuple(sorted(topics(match[2]) or {"其他"})))
            kind, msg = "feedback", ""
        if first:
            self.uid, self.until, self.code = uid, now+self.limits["test_seconds"], ""
            self.pinned = self.owner_key(uid)
        self.seen.add(key)
        if msg or feedback:
            self.seen_text[original] = now
            self.opening = msg
        self.last = now
        return Item(uid, mid, stamp, now, msg, kind, key, refs[0] if refs else "", feedback)

    def confirm(self, batch, mid, reply):
        self.turns += 1
        self.opening = ""
        self.has_notice = True
        self.replies[str(mid)] = reply[:122]
        self.context = (self.context + [" ".join(i.text for i in batch)[:240], reply[:122]])[-4:]
