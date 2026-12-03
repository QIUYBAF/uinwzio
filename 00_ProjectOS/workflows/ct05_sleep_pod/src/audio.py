"""Original chamber score and Foley, reconstructed from notes and independent cues."""
import ctypes as C, ctypes.util as U, math, json, shutil, subprocess
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
from episode import ROOT, timeline, FPS
SR=48000
T=timeline(); N=T['frames']*1600; CUT={c['scene']:c['start']/FPS for c in T['cuts']}; E={a['id']:a for a in T['events']}
out=ROOT/'stems';out.mkdir(exist_ok=True)
def write(name,a):
    a=np.clip(a*10**(3.3/20),-.998,.998)
    wavfile.write(out/(name+'.wav'),SR,np.round(a*32767).astype(np.int16))
def fade(t,v):
    return np.interp(t,[x for x,y in v],[y for x,y in v]).astype(np.float32)
def score():
    # The tune of the little lamp is D–F#–A–G–E; the cat interrupts on the same offbeat every time.
    events=[]
    def note(t,d,ch,midi,vel):
        if t<0 or d<.03:return
        events.extend([(int(t*SR),1,ch,int(midi),int(vel)),(int((t+d)*SR),0,ch,int(midi),0)])
    def section(start,end,mode,bpm):
        beat=60/bpm
        if mode in ('home','night','credits'): harmony=[(62,66,69,73),(59,62,66,69),(55,59,62,66),(57,61,64,67)]
        elif mode=='proof':harmony=[(59,62,66,69),(55,59,62,65),(64,67,71,74),(54,58,61,64)]
        else:harmony=[(55,59,62,66),(57,61,64,71),(54,57,61,64),(59,62,66,69)]
        bar=0
        while start+bar*4*beat<end-.2:
            bt=start+bar*4*beat;chord=harmony[bar%4]; root=chord[0]
            def add(offset,length,ch,note_num,vel):
                s=bt+offset*beat
                if s<end-.14:note(s,min(length*beat,end-.10-s),ch,note_num,vel)
            if mode=='proof':
                for j,degree in enumerate([0,2,1,3,0,1,2,1]):
                    add(j*.5,.22,2,chord[degree]+(12 if j%4==3 else 0),52+8*(j%3))
                for j in [0,1.5,2.5]:add(j,.30,4,root-12,61)
                if bar%2==1:
                    for j,d in [(1.75,1),(2.25,2),(2.75,3),(3.50,1)]:add(j,.33,1,chord[d]+12,59)
            elif mode=='tender':
                for j,d in [(0,0),(.75,2),(1.7,1),(2.5,3)]:add(j,1.45,0,chord[d],51-j*2)
                add(0,3.4,5,root-12,40)
                if bar%2==0:
                    for j,n in [(0,78),(1.6,76),(2.85,73)]:add(j,.95,6,n,43)
            elif mode=='night':
                add(0,2.15,7,root-12,41);add(.13,2.6,0,chord[1],39);add(2.35,1.3,0,chord[2],40)
                if bar%2==0:
                    for j,n in [(0,74),(1.25,78),(2.75,81)]:add(j,1.1,3,n,43)
            else:
                add(0,.65,4,root-12,60);add(2,.52,4,root-5,51)
                for j in [.48,1.52,2.48,3.52]:
                    for d in (1,2):add(j,.28,7,chord[d],56-int(j)*2)
                seq=([74,78,81,79,76],[73,74,78,76,74],[71,74,78,74,71],[73,76,74,69,73])[bar%4]
                for (j,length),n in zip([(0,.6),(.83,.55),(1.65,.68),(2.67,.32),(3.23,.62)],seq):
                    add(j,length,3 if mode=='home' else 6,n,57 if mode=='home' else 64)
            bar+=1
    section(.2,CUT['freeze'],'home',106)
    section(CUT['boardOpen'],CUT['nuzzle']-.10,'proof',116)
    section(CUT['nuzzle'],CUT['jealous']-.3,'home',94)
    section(CUT['collar']+.45,CUT['draft']-.12,'home',90)
    section(CUT['draft']+.08,CUT['cupDown']-.2,'proof',98)
    section(CUT['approach']+.35,CUT['fan']-.10,'tender',71)
    section(CUT['fan'],CUT['night']-.28,'credits',145)
    section(CUT['night']+.16,CUT['doorway'],'night',73)
    section(CUT['doorway']+.14,CUT['warning']-.08,'home',112)
    section(CUT['warning']+1.54,T['duration']-.35,'credits',124)
    lib=C.CDLL(U.find_library('fluidsynth'))
    def fn(name,ret,*args):
        f=getattr(lib,name);f.argtypes=list(args);f.restype=ret;return f
    vp=C.c_void_p; ip=C.c_int
    settings=fn('new_fluid_settings',vp)();setnum=fn('fluid_settings_setnum',ip,vp,C.c_char_p,C.c_double)
    setnum(settings,b'synth.sample-rate',SR);setnum(settings,b'synth.gain',.65)
    synth=fn('new_fluid_synth',vp,vp)(settings);sf=fn('fluid_synth_sfload',ip,vp,C.c_char_p,ip)(synth,b'/usr/share/sounds/sf2/TimGM6mb.sf2',1)
    if sf<0:raise RuntimeError('TimGM6mb.sf2 required')
    program=fn('fluid_synth_program_change',ip,vp,ip,ip);cc=fn('fluid_synth_cc',ip,vp,ip,ip,ip)
    for ch,pr in enumerate([0,71,45,8,32,48,11,24]):
        program(synth,ch,pr);cc(synth,ch,10,[59,77,46,67,57,72,79,44][ch]);cc(synth,ch,91,25)
    on=fn('fluid_synth_noteon',ip,vp,ip,ip,ip);off=fn('fluid_synth_noteoff',ip,vp,ip,ip)
    render=fn('fluid_synth_write_float',ip,vp,ip,vp,ip,ip,vp,ip,ip)
    a=np.zeros((N,2),np.float32);cur=0
    for target,active,ch,n,vel in sorted(events)+[(N,0,0,0,0)]:
        target=min(target,N)
        if target>cur:
            addr=a.ctypes.data+cur*8;render(synth,target-cur,addr,0,2,addr,1,2);cur=target
        if active:on(synth,ch,n,vel)
        elif n:off(synth,ch,n)
    fn('delete_fluid_synth',None,vp)(synth);fn('delete_fluid_settings',None,vp)(settings)
    a*=.070/max(np.percentile(np.abs(a),95),.001)
    x=np.arange(N,dtype=np.float32)/SR
    # Hard musical silence catches GPT's smile, then the question and the suspended teacup.
    for start,end in [(CUT['freeze'],CUT['boardOpen']),(CUT['jealous']-.22,CUT['collar']+.30),(CUT['cupDown'],CUT['approach']+.22),(CUT['warning']-.04,CUT['warning']+1.50)]:
        a*=fade(x,[(0,1),(start-.045,1),(start,0),(end-.02,0),(end+.18,1),(T['duration'],1)])[:,None]
    a*=fade(x,[(0,0),(.22,1),(T['duration']-.90,1),(T['duration']-.10,0)])[:,None]
    return a
def main():
    rs=np.random.default_rng(21);x=np.arange(N,dtype=np.float32)/SR
    amb=np.zeros((N,2),np.float32)
    for k in (0,1):
        ns=rs.normal(0,1,N).astype(np.float32);low=sosfilt(butter(2,[55,415],btype='band',fs=SR,output='sos'),ns).astype('f')
        amb[:,k]=.017*low+.00175*np.sin(2*np.pi*82.4*x+.4*k)+.0006*np.sin(2*np.pi*247.3*x)
    fx=np.zeros_like(amb);ui=np.zeros_like(amb);log=[]
    def put(st,mono,pan,track,label):
        idx=max(0,int(st*SR));l=min(len(mono),N-idx)
        if l<=0:return
        track[idx:idx+l,0]+=mono[:l]*np.cos((pan+1)*np.pi/4);track[idx:idx+l,1]+=mono[:l]*np.sin((pan+1)*np.pi/4)
        log.append((round(st,3),round(l/SR,3),label))
    def sound(st,dur,kind,g=.10,pan=0,pitch=1):
        n=int(dur*SR);t=np.arange(n)/SR;u=t/dur;noise=rs.normal(0,1,n)
        e=np.sin(np.pi*np.clip(u,0,1))**1.7
        filt=lambda lo,hi:sosfilt(butter(2,[lo,hi],btype='band',fs=SR,output='sos'),noise)
        if kind in ('fabric','quilt','door','step'):
            f={'fabric':(900,4100),'quilt':(180,2100),'door':(130,1300),'step':(60,600)}[kind];y=filt(*f)*e
            if kind=='step':y+=.5*np.sin(2*np.pi*(88*t-28*t*t/dur))*np.sin(np.pi*u)**2*np.exp(-4*u)
            if kind=='door':y+=.18*np.sin(2*np.pi*(195*t+50*t*t))*np.sin(np.pi*u)
        elif kind in ('cup','latch','audit','warn','servo','blip'):
            freq={'cup':1160,'latch':385,'audit':635,'warn':486,'servo':1120,'blip':805}[kind]*pitch
            y=sum(v*np.sin(2*np.pi*(freq*f*t+ (18*t*t if kind=='servo' else 0)))*np.exp(-(5.+2*j)*u) for j,(f,v) in enumerate([(1,.76),(1.54,.25),(2.62,.17),(3.73,.09)]))
            y*=np.minimum(1,t/.004)*np.minimum(1,(dur-t)/.025)
        elif kind=='fan':
            speed=18+64*np.minimum(u*3.0,1);phase=2*np.pi*np.cumsum(speed)/SR
            y=e*(.28*np.sin(phase)+.32*np.sin(phase*5)+.14*np.sin(phase*10)+.7*filt(600,3400))
        elif kind=='purr':
            phase=2*np.pi*(26*t+.54*np.sin(2*np.pi*.57*t));y=e*(.53+.36*np.sin(2*np.pi*.81*t))*(np.sin(phase)+.65*np.sin(phase*2)+.41*np.sin(phase*3)+.31*np.sin(phase*5)+.22*filt(100,600))
        elif kind=='tea':
            y=e*(.45*filt(340,2200)+.10*np.sin(2*np.pi*(930*t-210*t*t/dur)))
        else:return
        put(st,(y*g).astype('f'),pan,ui if kind in ('audit','warn','servo','blip') else fx,kind)
    sound(.06,.21,'latch',.13,-.7);sound(.18,.90,'door',.17,-.65)
    for tm,pan in [(.94,-.72),(1.31,-.46),(1.62,-.24),(2.03,-.10)]:sound(tm,.19,'step',.15,pan)
    sound(1.46,.33,'blip',.085,-.17)
    for scene,t,d,k,g,p in [('arrival',.25,.55,'fabric',.12,-.3),('arm',.16,.45,'quilt',.09,-.21),('tailJudge',.14,.12,'servo',.045,.43),('boardOpen',.18,.4,'blip',.094,-.32),('pillow',.24,.47,'quilt',.16,-.57),('nuzzle',.31,.74,'fabric',.14,-.35),('sip',1.15,.40,'tea',.090,-.10),('ears',.45,.17,'servo',.032,.55),('collar',.55,.61,'fabric',.10,-.16),('cupDown',.54,.40,'cup',.145,-.36),('approach',.26,.24,'step',.11,-.43),('approach',.88,.22,'step',.097,-.18),('beside',.18,.53,'fabric',.062,.04),('fan',.10,4.10,'fan',.14,.23),('gotIt',3.55,.10,'blip',.041,.51),('night',.35,.63,'quilt',.09,.17),('underQuilt',.2,1.05,'quilt',.16,.09),('cat',.37,.35,'fabric',.13,.02),('cat',1.08,3.6,'purr',.14,.01),('doorway',.18,.28,'door',.16,-.7),('crowd',.06,.71,'quilt',.22,-.35),('crowd',.48,.63,'quilt',.12,.33),('crowd',1.30,2.52,'purr',.078,.05)]:
        sound(CUT[scene]+t,d,k,g,p)
    for i in range(7):sound(CUT['revisions']+.20+i*.34,.14,'audit',.049,-.25+i*.07,.84+i*.085)
    for i in range(2):sound(CUT['warning']+.2+i*.42,.24,'warn',.086,0,1.0+i*.19)
    quiet=fade(x,[(0,1),(CUT['jealous']-.23,1),(CUT['jealous']-.06,.06),(CUT['sip']+.60,.06),(CUT['ears'],.44),(CUT['collar'],1),(CUT['warning']-.12,1),(CUT['warning'],0),(T['duration'],0)])
    amb*=quiet[:,None]
    music=score();speech=np.zeros_like(amb);duck=np.ones(N,dtype='f')
    for line in T['events']:
        sr,pcm=wavfile.read(ROOT/line['path']);y=pcm.astype('f')/32768; st=line['start'];idx=round(st*SR);h={'gpt':.17,'claude':-.09,'deep':-.24,'gemini':.28}[line['char']]
        put(st,y*1.30,h,speech,line['id']); a=max(0,idx-int(.09*SR));b=min(N,idx+len(y)+int(.22*SR))
        seg=np.arange(a,b)/SR
        duck[a:b]=np.minimum(duck[a:b],np.interp(seg,[st-.09,st,st+len(y)/SR,st+len(y)/SR+.22],[1,.54,.54,1]))
    music*=duck[:,None]
    mix=speech+music+amb+fx+ui
    for n,a in [('dialogue',speech),('music',music),('ambience',amb),('foley',fx),('system',ui),('mix',mix)]:
        write(n,a)
    (ROOT/'docs/sound-cues.json').write_text(json.dumps(sorted(log),ensure_ascii=False,indent=1))
    print('mix pre-master peak',float(abs(mix).max()),'samples',N)
if __name__=='__main__':main()
