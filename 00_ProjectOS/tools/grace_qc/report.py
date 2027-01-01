"""Static, local-only HTML receipt. Seeking is optional, via a local file picker."""
from html import escape
from datetime import datetime
from pathlib import Path
import json
import tempfile

from checks import VERSION, LEVELS, LIMITS

LABELS = {"pass":"未见异常", "review":"需复看", "fail":"规格不符", "error":"未完成"}

STYLE = """
:root{color-scheme:light;--bg:#f2f1ed;--ink:#182935;--muted:#536673;--sea:#006b68;--rule:#d6dfe1}
*{box-sizing:border-box}body{background:var(--bg);color:var(--ink);font:15px/1.65 system-ui,"Microsoft YaHei",sans-serif;margin:0}
main{max-width:1060px;margin:auto;padding:38px 22px 60px}h1,h2,h3,p{margin:0}h1{letter-spacing:-1.2px;font-size:clamp(28px,5vw,44px);line-height:1.22}
h2{font-size:22px;line-height:1.4;overflow-wrap:anywhere}h3{font-size:16px;margin-bottom:8px;overflow-wrap:anywhere}
.top,.line, .chips, .find{display:flex;flex-wrap:wrap;align-items:center;gap:12px}.top,.line{justify-content:space-between}
.brand,small,.sub,footer{color:var(--muted);font-size:13px}.brand{color:var(--sea);font-weight:800;letter-spacing:2px}
header{padding-bottom:22px;border-bottom:3px solid var(--ink)}header h1{margin:12px auto}.chips{margin:18px 0}
.chip{font-size:13px;display:inline-flex;align-items:center;gap:8px;line-height:1.5;font-weight:700;padding:5px 10px;border-radius:5px;white-space:nowrap}
.pass{background:#d3efe7;color:#075f51}.review{background:#fff0c6;color:#834806}.fail{background:#ffe4db;color:#9b3222}.error{background:#ebe3f5;color:#583786}
article,.player{border:1px solid var(--rule);background:#fff;border-radius:14px;padding:24px;margin-bottom:20px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(335px,100%),1fr));gap:18px;margin-top:18px}
.file{background:#f3f6f6;border-radius:9px;padding:17px}.stat{font-size:19px;font-weight:650;letter-spacing:-.2px}
code{font:12px/1.6 ui-monospace,monospace;overflow-wrap:anywhere;color:#35485a;display:block;user-select:all}
details{border-top:1px solid var(--rule);padding-top:10px;margin-top:12px}summary{cursor:pointer;font-size:13px;font-weight:650}
.cmp{border-left:4px solid var(--sea);padding:3px 14px;margin:18px 0}.find{padding:11px 0;border-top:1px solid #e1e6e9}
.find p{flex:1 1 310px}.time{font:13px/1.5 ui-monospace,monospace;color:var(--sea);cursor:pointer;border:1px solid #9abfbb;background:#fff;border-radius:5px;padding:5px 8px}
button:hover,.pick:hover{background:#edf8f7;color:var(--sea)}.pick{cursor:pointer;background:var(--sea);border:1px solid var(--sea);border-radius:6px;padding:6px 14px;color:#fff;font-size:14px}
input{max-width:100%;font:inherit}video{display:block;max-height:53vh;width:100%;margin:12px 0;background:#13212b;border-radius:7px}video[hidden]{display:none}
details p,.notes{font-size:13px;color:var(--muted);margin-top:6px}.player{padding:16px 21px}#msg{color:var(--sea);font-size:14px;overflow-wrap:anywhere}
footer p{margin-top:10px}.issues{margin-top:18px}.ok{margin-top:15px;color:var(--sea)}
 .plot{background:#f6f8f8;padding:15px;border:1px solid #e3e9ea;border-radius:8px;margin:16px auto}
.plot-title,.ticks,.row{display:flex;justify-content:space-between;align-items:center;gap:10px}.plot-title{flex-wrap:wrap}
.row{margin:10px 0 0;font-size:13px}.row label{flex:0 0 82px;color:var(--muted)}.ticks{margin:3px 0 0 92px;font:11px/1.5 ui-monospace,monospace;color:var(--muted)}
.track{flex:1;position:relative;background:#dce6e6;border-radius:4px;height:14px;overflow:hidden;display:flex;align-items:end}
.track .time{border:none;padding:0;flex:1 1 0;min-width:0;min-height:1px;border-radius:0;width:100%;background:#17817b;display:block}
.track .time:hover,.track .time:focus-visible{background:#102c3e!important;outline:2px solid #102c3e}
.track .event{height:100%;position:absolute;top:0;min-width:2px;background:#a46117}
.track .quiet{background:#7053a3}.track .hot{background:#bf552d}
.graph{height:42px;gap:1px;flex-wrap:nowrap;background:linear-gradient(0deg,#e3ecec 1px,transparent 1px) 0 0/100% 25%}
@media(max-width:520px){main{padding:20px 12px}article,.player{padding:15px}.time{font-size:12px}.find{gap:8px}}
@media print{body{background:white}main{padding:0}.player{display:none}article{break-inside:avoid}.chip{border:1px solid currentColor}.time{border:0;color:inherit}.find{break-inside:avoid}}
"""


def tc(s):
    h, rest = divmod(round(max(0, s)*1000), 3600000)
    m, rest = divmod(rest, 60000)
    return f"{h:02d}:{m:02d}:{rest/1000:06.3f}"


def safe(x):
    return escape("—" if x is None else str(x), quote=True)


def chip(level, suffix=""):
    return f'<span class="chip {level}">{LABELS[level]}{suffix}</span>'


def file_card(m):
    audio = ((f'{safe(m["audio_codec"])} · {safe(m["channels"])} 声道 · {safe(m["sample_rate"])} Hz')
             if m["audio_count"] else "无音轨")
    drift = m.get("audio_minus_video")
    delta = "未取得独立音轨时长" if drift is None else f"音频比视频长 {drift:.3f} 秒" if drift > 0 else f"音频比视频短 {-drift:.3f} 秒" if drift < 0 else "音画时长相同"
    return f"""<section class="file">
    <small>{m['role']} · {m['size']/1048576:.2f} MiB</small><h3>{safe(m['name'])}</h3>
    <p class="stat">{m['width']} × {m['height']} · {m['fps']:g} fps</p>
    <p>{m['frames']:,} 帧 · {tc(m['decoded_span'])} · {safe(m['codec'])} / {safe(m['pixel_format'])}</p>
    <p>{audio}</p><p class="sub">{delta} · 帧间隔异常 {m['irregular_intervals']} 处</p>
    <details><summary>文件与首轨 PCM 指纹</summary><p>文件 SHA-256</p><code>{safe(m['sha256'])}</code>
    <p>解码 PCM SHA-256</p><code>{safe(m.get('pcm_sha256'))}</code></details></section>"""


def timeline(j, index):
    if not j["files"]:
        return ""
    duration = max(m["decoded_span"] for m in j["files"])
    if duration <= 0:
        return ""
    rows = []
    for idx,m in enumerate(j["files"]):
        for code, label in (("black", "黑场"), ("silence", "静音")):
            events = [i for i in j["issues"] if i["role"] == m["role"] and i["code"]==code]
            if not events:
                continue
            bars = []
            for event in events:
                a,b = event["start"],event["end"]
                left = min(99.5, max(0, a/duration*100))
                width = min(100-left,max(.5,(b-a)/duration*100))
                tip = f'{m["role"]} {label} {tc(a)} – {tc(b)}'
                cls = " quiet" if code == "silence" else ""
                bars.append(f'<button class="time event{cls}" data-keys="{index}-{idx}" data-sec="{max(0,a)}" '
                            f'style="left:{left:.4f}%;width:{width:.4f}%" aria-label="{tip}" title="{tip}"></button>')
            rows.append(f'<div class="row"><label>{m["role"]} · {label}</label><div class="track">{"".join(bars)}</div></div>')
    c = j["comparison"]
    if c:
        keys = f"{index}-0,{index}-1"
        bars = []
        cap = max(10, c["max_mae"])
        for t,amplitude in c["peaks"]:
            tip = f"{tc(t)} · 峰值 {amplitude:.2f}"
            cls = " hot" if amplitude >= LIMITS["thumbnail_mae"] else ""
            h = min(100,max(4,100*amplitude/cap))
            bars.append(f'<button class="time{cls}" title="{tip}" aria-label="{tip}" data-keys="{keys}" data-sec="{max(0,t)}" style="height:{h:.2f}%"></button>')
        portion = min(100,100 * c["overlap_frames"] / max(m["frames"] for m in j["files"]))
        rows.append(f'<div class="row"><label>画面误差</label><div style="flex:1;min-width:0"><div class="track graph" style="width:{portion:.2f}%">{"".join(bars)}</div></div></div>')
    if not rows:
        return ""
    note = "误差图按重叠帧数等分，每段取峰值。橙色标记达到阈值的段落。" if c else ""
    return (f'<section class="plot"><div class="plot-title"><b>复看时间线</b><small>点击标记定位</small></div>{"".join(rows)}'
            f'<div class="ticks"><span>0 s</span><span>{duration/2:.2f} s</span><span>{duration:.2f} s</span></div>'
            f'<p class="notes">{note} 短标记会加宽显示，精确时间见下方记录。</p></section>')


def article(j, index):
    body = f"""<article><div class="line"><div><small>{index:02d}　/　目标 {safe(j['profile']).upper()}</small>
        <h2>{safe(j['master'])}</h2></div>{chip(j['status'])}</div>"""
    if j["expected_frames"] or j["expected_sha256"]:
        body += '<p class="sub">已指定 ' + "　·　".join(k for k,v in [(f'总帧数 {safe(j["expected_frames"])}',j["expected_frames"]), ("母版文件指纹",j["expected_sha256"])] if v) + "</p>"
    body += '<div class="grid">' + "".join(file_card(m) for m in j["files"]) + "</div>"
    c = j["comparison"]
    if c:
        audio = {True:"首轨 PCM 与声道规格相同",False:"首轨 PCM 或声道规格不同",None:"无法对照音轨"}[c.get("pcm_match")]
        body += f"""<div class="cmp"><b>已对照 {c['overlap_frames']:,} 帧</b>　·　{audio}
        <p class="sub">审片版帧数减母版 {c['frame_delta']:+d}　·　最大时间戳差 {c['max_pts_delta_us']/1000:g} ms
        　·　画面差异超阈值 {c['flagged_frames']:,} 帧　·　最高平均绝对误差 {c['max_mae']:g}</p></div>"""
    body += timeline(j, index)
    if not j["issues"]:
        body += '<p class="ok">本轮自动检查未发现异常。对白、画面细节和节奏仍需审看。</p>'
    else:
        body += '<div class="issues">'
        for item in j["issues"]:
            body += f'<div class="find">{chip(item["level"])}<b>{safe(item["role"])}</b><p>{safe(item["message"])}</p>'
            if item["start"] is not None:
                start, end = item["start"], item["end"]
                text = tc(start) + (" – " + tc(end) if end is not None else "")
                indexes = [i for i,m in enumerate(j["files"]) if item["role"] in ("对照",m["role"])]
                keys = ",".join(str(index)+"-"+str(i) for i in indexes)
                body += f'<button class="time" data-sec="{max(0,start)}" data-keys="{keys}">{text}</button>'
            body += "</div>"
        body += "</div>"
    return body + "</article>"


SCRIPT = """
const q=s=>document.querySelector(s), input=q('#source'), video=q('#video'), msg=q('#msg');
let current=null, pending=null, url=null;
function seek(){
  if(!pending||!current||video.readyState<1)return;
  if(!pending.dataset.keys.split(',').some(k=>current.has(k))){
    msg.textContent='请选择对应稿件和版本的文件，再点击时间点。';return;
  }
  const t=Number(pending.dataset.sec);
  video.pause();video.currentTime=Math.max(0,Math.min(t-.35,video.duration));
  msg.textContent='已定位到标记前约 0.35 秒，按播放键复看。';pending=null;
  video.scrollIntoView({block:'center'});
}
input.addEventListener('change',()=>{
  const file=input.files[0];if(!file)return;
  current=new Set([...document.querySelectorAll('[data-key]')].filter(
    e=>e.dataset.name===file.name&&Number(e.dataset.size)===file.size).map(e=>e.dataset.key));
  video.pause();video.hidden=true;
  if(url){URL.revokeObjectURL(url);url=null}
  if(!current.size){msg.textContent='未匹配到文件名与字节数。请选生成报告时使用的片源。';return}
  msg.textContent='已匹配文件名与大小。浏览器未重算指纹。';url=URL.createObjectURL(file);
  video.src=url;video.hidden=false;
});
video.addEventListener('loadedmetadata',seek);
video.addEventListener('error',()=>{msg.textContent='浏览器未能播放该编码。可用本地播放器按报告时间复核。'});
document.querySelectorAll('.time').forEach(b=>b.addEventListener('click',()=>{
  pending=b;q('#player').scrollIntoView({block:'center'});
  if(!current||!current.size){msg.textContent='先从本机选择该段所属的片源。';input.click()}
  else seek();
}));
"""


def page(data):
    jobs = data["jobs"]
    counts = [sum(j["status"] == level for j in jobs) for level in LEVELS]
    hidden = "".join(f'<i hidden data-key="{idx}-{i}" data-name="{safe(m["name"])}" data-size="{m["size"]}"></i>'
                     for idx,j in enumerate(jobs,1) for i,m in enumerate(j["files"]))
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; media-src blob:; base-uri 'none'; form-action 'none'">
<title>交付质检 · Grace Studio</title><style>{STYLE}</style></head>
<body><main><header><div class="top"><span class="brand">GRACE STUDIO　/　QC</span><small>{data["created"]}</small></div>
<h1>交付质检 · {len(jobs)} 稿</h1><p>先核对目标规格与版本，再按时间点回看。黑场和静音可能是有意留白。</p></header>
<div class="chips">{''.join(chip(l, '　'+str(c)) for l,c in zip(LEVELS, counts))}</div>
<section class="player" id="player"><div class="line"><b>在本机复看</b><input id="source" type="file" accept="video/*,.mkv,.m4v"></div>
<p id="msg" role="status">选择参与检查的文件，点击下方时间点定位。片源仅在浏览器内读取。</p>
<video controls hidden id="video" playsinline></video>{hidden}</section>
{''.join(article(j, i) for i,j in enumerate(jobs,1))}
<footer><p>黑场提示要求至少 98% 的像素低于相对亮度阈值 10%，持续 0.20 秒。静音提示采用 −50 dB，持续 1.50 秒。时间点以片头为基准。</p>
<p>对照逐帧比较 32 × 18 的 YUV 缩略画面，平均绝对误差达到 8 时标记。字幕、口型、短闪帧、真实细节与插帧来源需要另行检查。相同指纹只证明本次参与检查的文件或解码样本相符。</p>
<p>GRACE STUDIO　/　{VERSION}　·　详细技术数据见同目录 report.json</p></footer></main>
<script>{SCRIPT}</script></body></html>"""


def write_reports(jobs, folder):
    now = datetime.now().astimezone()
    data = {"format": "grace-check-1", "version": VERSION,
            "created": now.isoformat(timespec="seconds"), "limits": LIMITS, "jobs": jobs}
    out = Path(folder).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix=now.strftime("GraceQC_%Y%m%d_%H%M%S_"),dir=out))
    with (target/"report.json").open("x", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)
    with (target/"report.html").open("x", encoding="utf-8") as handle:
        handle.write(page(data))
    return target/"report.html"
