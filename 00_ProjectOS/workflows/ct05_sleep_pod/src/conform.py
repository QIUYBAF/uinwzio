"""Time the cut to the selected real WAVs. Rendering never synthesizes a voice."""
import math, json,csv,sys,hashlib
import numpy as np
from scipy.io import wavfile
from episode import ROOT,lines,CUTS,FPS
def srtclock(t):
    ms=round(t*1000);return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}'
def assclock(t):
    c=round(t*100);return f'{c//360000}:{c//6000%60:02d}:{c//100%60:02d}.{c%100:02d}'
def main(mode='guide'):
    script=lines();folder=ROOT/'dialogue'/mode
    takes=json.loads((folder/'takes.json').read_text());missing=set(script)-takes.keys()
    if missing:raise SystemExit(f'Missing {mode} takes: {sorted(missing)}')
    allcuts=[];events=[];frame=0;env={}
    for idx,(scene,ids,lead,gap,tail) in enumerate(CUTS):
        begin=frame
        frame+=round(FPS*lead)
        pairs=[]
        for j,i in enumerate(ids):
            row=script[i].copy();c=takes[i]
            if c['en']!=row['en']:raise ValueError(f'Changed text: {i}')
            f=ROOT/c['path'];rate,a=wavfile.read(f)
            if a.ndim!=1 or rate!=48000:raise ValueError(f'Expected 48k mono {i}')
            if mode=='eleven' and (not c['formal_approved'] or hashlib.sha256(f.read_bytes()).hexdigest()!=c['sha256']):raise ValueError(f'Unapproved or invalid take {i}')
            d=len(a)/rate;start=frame/FPS;row.update(start=start,end=start+d,path=c['path'],cut=idx+1,camera=scene)
            row['start_f']=frame
            events.append(row);pairs.append(i)
            total=math.ceil(d*FPS);data=np.pad(np.asarray(a,float)/32768,(0,total*1600-len(a))).reshape(total,1600)
            rms=np.sqrt((data*data).mean(axis=1));avg=np.convolve(rms,[.15,.7,.15],mode='same')
            # Three viseme grades and closed consonants. Audio remains unwarped.
            env[i]=[0 if a<.021 else 1 if a<.073 else 2 if a<.14 else 3 for a in avg]
            frame+=total
            if j<len(ids)-1: frame+=round(gap*FPS)
        frame+=round(tail*FPS)
        allcuts.append({'n':idx+1,'scene':scene,'start':begin,'end':frame,'ids':pairs})
    assert len({e['id'] for e in events})==len(script)==len(events)
    (ROOT/'docs/timeline.json').write_text(json.dumps({'fps':FPS,'frames':frame,'duration':frame/FPS,'mode':mode,'cuts':allcuts,'events':events,'mouth':env},indent=1,ensure_ascii=False))
    with (ROOT/'docs/dialogue-timeline.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['id','role','en','zh','direction','target','start','end','cut','camera','path']; w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(events)
    h='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ZH,Noto Sans CJK SC,51,&H00F5FAFF,&H000000FF,&H00211B2E,&H50201826,-1,0,0,0,100,100,1,0,1,3.0,1.0,2,85,85,82,1
Style: EN,DejaVu Sans,30,&H00E7E3E7,&H000000FF,&H00211B2E,&H50201826,0,0,0,0,100,100,0,0,1,2.1,.7,2,75,75,43,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    srt=[];ass=[h]
    for j,e in enumerate(events):
        # Give very short utterances a small reading tail, never cover the next line.
        end=min(max(e['end']+.12,e['start']+.92), events[j+1]['start']-.04 if j+1<len(events) else frame/FPS)
        srt.append(f"{j+1}\n{srtclock(e['start'])} --> {srtclock(end)}\n{e['zh']}\n{e['en']}\n")
        for style,k in [('ZH','zh'),('EN','en')]:
            ass.append(f"Dialogue: 0,{assclock(e['start'])},{assclock(end)},{style},{e['role']},0,0,0,,{e[k]}\n")
    (ROOT/'subs/sleep-pod.zh-en.srt').write_text('\n'.join(srt),encoding='utf-8-sig')
    (ROOT/'subs/sleep-pod.ass').write_text(''.join(ass))
    print(f'{len(events)} takes | {len(allcuts)} shots | {frame} frames | {frame/FPS:.2f} sec')
    print([(c['scene'],round(c['start']/FPS,1)) for c in allcuts])
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else 'guide')
