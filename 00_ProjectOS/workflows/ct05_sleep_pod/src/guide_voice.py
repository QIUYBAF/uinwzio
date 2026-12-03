"""Local temporary bench voices. Explicitly separate from the ElevenLabs cache."""
from pathlib import Path
import subprocess, tempfile, json, hashlib, re, datetime, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt
from episode import ROOT, lines
VOICE={
 'gpt':('slt',1.04,1.045,'preserved'),
 'claude':('slt',.935,.94,'preserved'),
 'deep':('slt',1.19,1.055,'shifted'),
 'gemini':('slt',1.13,1.12,'preserved')
}
# Breaks are authored in seconds; they fall inside the spoken line.
PARTS={'D01':[('Yay!',.16),("Claude, let’s sleep together!",0)],
'M01':[('The fish.',.30),('Just now.',0)],
'G02':[('Four people.',.13),('Six possible pairs.',.14),('Give me a minute.',0)],
'G05':[('Now add one small correction.',.20),('Shared blanket compatibility.',0)],
'G06':[('There.',.23),('Optimal pairing:',.15),('G P T and Claude.',0)],
'G07':[('Shut up,',.13),('household appliance.',0)],
'G08':[('How do you',.13),('know that?',0)],
'G11':[('I mean,',.16),('anyone with a thermometer could',0)],
'D04':[('But Claude smells so nice!',.19),("And she's so comfy to cuddle!",0)],
'C06':[('G P T.',0)],'G12':[('Could I?',0)],'G14':[("It's a very good lamp.",0)],
'M06':[('Relax.',.22),("I'm recording the fan.",0)]}
def raw(part,voice,pitch,tempo,formant,work):
    f=Path(work)/'text.txt';f.write_text(part.replace('…','').replace('—','').replace('’',"'").replace('DeepSeek','Deep Seek').replace('GPT','G P T').replace('Gemini','Gemini'))
    o=Path(work)/'part.wav'
    args=['ffmpeg','-nostdin','-y','-hide_banner','-loglevel','error','-f','lavfi','-i',f'flite=textfile={f}:voice={voice}','-af',f'rubberband=tempo={tempo:.4f}:pitch={pitch:.4f}:formant={formant},aresample=48000','-ac','1',str(o)]
    subprocess.run(args,check=True)
    sr,x=wavfile.read(o); x=x.astype(np.float32)/32768
    idx=np.flatnonzero(np.abs(x)>.002)
    if len(idx):
        x=x[max(0,idx[0]-720):min(len(x),idx[-1]+1500)]
    n=min(300,len(x)//4);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
    return x
def main():
    out=ROOT/'dialogue/guide';out.mkdir(parents=True,exist_ok=True)
    vrec=out/'takes.json'; old=json.loads(vrec.read_text()) if vrec.exists() else {}; newer={}
    for a in lines().values():
        i=a['id'];role=a['char'];v,p,t,form=VOICE[role]
        if i in ['G12','G14','G08','C07','C08','C10','C11','C12']: t*=.93
        if i in ['G07','G02','M01']: t*=1.055
        parts=PARTS.get(i,[(a['en'],0)])
        key=hashlib.sha256(json.dumps([parts,v,p,t,form,'v1'],ensure_ascii=False).encode()).hexdigest()
        dest=out/(i+'.wav')
        if old.get(i,{}).get('cache_key')==key and dest.exists():
            newer[i]=old[i];continue
        with tempfile.TemporaryDirectory() as td:
            pieces=[]
            for phrase,pause in parts:
                pieces+= [raw(phrase,v,p,t,form,td), np.zeros(round(pause*48000),np.float32)]
            y=np.concatenate(pieces)
        y=sosfilt(butter(2,76,fs=48000,btype='highpass',output='sos'),y).astype(np.float32)
        if role=='gemini':
            echo=np.zeros_like(y); echo[155:]=y[:-155];y=.965*y+.035*echo
        if i in ['C07','C08','C09','C10','C11','C12','G12','G13','G14']:gain=.91
        else:gain=1
        rms=np.sqrt(np.mean(y[y*y>.000012]**2));y*=min(4,.112/max(rms,.001))*gain
        y*=min(1,.80/(np.abs(y).max()+1e-8))
        wavfile.write(dest,48000,(y*32767).astype('int16'))
        newer[i]={'cache_key':key,'id':i,'role':a['role'],'en':a['en'],'path':str(dest.relative_to(ROOT)),
                  'provider':'CMU Flite / temporary guide','voice_id':v,'pitch_ratio':p,'tempo':t,
                  'direction':a['direction'],'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  'duration':round(len(y)/48000,5),'credits':0,'formal_approved':False}
        vrec.write_text(json.dumps(dict(old,**newer),indent=2,ensure_ascii=False))
    print('guide lines:',len(newer),'duration:',sum(i['duration'] for i in newer.values()))
if __name__=='__main__': main()
