"""Cut-by-cut blocking and camera. A frame depends only on the selected cached audio and local art."""
import sys,subprocess,concurrent.futures,os,argparse
from stage import *
from board import inventory,plate,flashpaper,fan
from episode import timeline,FPS
T=timeline(); cuts=T['cuts']; emo={r['id']:r for r in T['events']}
def solo(c,n,clock,mouths,side='mid',close=False,flip=False,move=0,act=.45):
    cx={'mid':634,'left':420,'right':831}[side]
    width=904 if close else 669
    if n in ['deep','gemini']: y=13 if not close else -57
    else:y=-22 if not close else -116
    puppet(c,n,cx+move,y,width,clock,mouths,flip,act=act)
def castgroup(c,clock,mouths,push=0):
    puppet(c,'embrace',446+push,128,840,clock,mouths,act=.50)
    puppet(c,'gemini',1101,111,355,clock,mouths,act=.22)
    puppet(c,'gpt',930,98,447,clock,mouths,True,act=.32)
def numbers(c,t,n):
    for j,ss in enumerate(['T','W','K']):txt(c,ss,104+46*j,58,19,'#546b65','mono')
def halo(c,x,y,r,shade,level):
    g=cairo.RadialGradient(x,y,0,x,y,r);g.add_color_stop_rgba(0,*color(shade,level));g.add_color_stop_rgba(1,*color(shade,0));c.set_source(g);c.arc(x,y,r,0,2*PI);c.fill()
def release(c,t):
    rect(c,0,0,1280,720,'#241e32')
    halo(c,650,394,550,'#805074',.28)
    for x in [73,1207]:line(c,[(x,86),(x,632)],'#a88d82',1,.53)
    txt(c,'百合与 AI',640,124,23,'#d6ad96','serif','center')
    txt(c,'今晚只能双人休眠',640,231,78,'#fff0d6','serif','center')
    txt(c,'SLEEPING POD FOR TWO',640,357,20,'#d3bab1','mono','center')
    line(c,[(507,434),(773,434)],'#caac94',1,.76)
    txt(c,'橙酱主创　·　Grace（AI）联合制作',640,476,24,'#e2c4b8','sans','center')
    txt(c,'AI 生成美术   /   原创配乐',640,534,17,'#baafbf','sans','center')
def image_scene(c,cut,f):
    scene=cut['scene'];t=(f-cut['start'])/FPS;clock=f/FPS;duration=(cut['end']-cut['start'])/FPS;u=t/duration
    mouths={};active=''
    for i in cut['ids']:
        a=emo[i];j=f-a['start_f']; env=T['mouth'][i]
        if 0<=j<len(env):mouths[a['char']]=env[j];active=a['char']
    if scene=='room':
        bg(c,t,1.012+.017*ease(u),(.47,.53),False,.015,True);inventory(c,t)
    elif scene=='arrival':
        bg(c,clock,1.035);castgroup(c,clock,mouths,-48*(1-ease(t/.65)))
    elif scene in ('arm','armClose','nuzzle','collar'):
        bg(c,clock,1.13,(.33,.42),True,.18)
        n='collar' if scene=='collar' else 'embrace'
        if scene=='arm':pos=(587,63,1100)
        elif scene=='armClose':pos=(608,-109,1510)
        elif scene=='nuzzle':pos=(591,-64-5*ease(u),1465)
        else:pos=(625,-31,1330)
        puppet(c,n,*pos,clock,mouths,tilt=-.9*(1-ease(t/.75)) if scene=='nuzzle' else 0,act=.42)
    elif scene=='freeze':
        bg(c,clock,1.16,(.64,.47),True,.22)
        if t<.55:solo(c,'gpt',clock,mouths,'mid',True,True,act=0)
        else:solo(c,'caught',clock,mouths,'mid',True,True,act=.15)
    elif scene=='tailJudge':
        bg(c,clock,1.1,(.84,.5),True,.18);puppet(c,'deep',165,147,409,clock,mouths,act=.4);solo(c,'gemini',clock,mouths,'right',False,False,act=.63)
    elif scene in ('boardOpen','matrix','weights','revisions','verdict','audit'):
        plate(c,scene,t,u,clock,mouths)
        if scene=='weights' and active=='claude':
            # Cut to the listener's dry question in a small reaction window.
            c.save();c.rectangle(93,361,418,187);c.clip();rect(c,93,361,418,187,'#45505c');puppet(c,'claude',302,295,342,clock,mouths,act=.1);c.restore()
    elif scene=='pillow':
        paper(c,'#ddf0e4','#6f9d95');puppet(c,'qdeep',593,41,836,clock,mouths,tilt=-2+2*spring(t*2),act=.88)
        for j in range(3):
            k=ease((t-.23-j*.11)/.38);line(c,[(830+j*24,183-j*8),(830+j*24+16*k,183-j*8-24*k)],'#d3a24e',3,.8)
    elif scene=='tails':
        paper(c,'#e8f0e5','#6c9291');puppet(c,'qgpt',334,103,600,clock,mouths,True,act=.55);puppet(c,'qgemini',924,111,610,clock,mouths,act=.68)
        line(c,[(56,500),(191,500)],'#86aa99',2,.6);line(c,[(1065,393),(1206,393)],'#86aa99',2,.6)
    elif scene=='appliance':
        bg(c,clock,1.13,(.40,.38),True,.26);solo(c,'gpt',clock,mouths,'mid',True,True,act=.94)
    elif scene=='bristle':
        flashpaper(c,t,'#9773ac');k=spring(t*1.7)
        puppet(c,'angry',625,46+(1-k)*110,622+15*math.sin(19*t)*math.exp(-t*4),clock,mouths,tilt=2.5*math.sin(t*14)*math.exp(-t*3),act=1.1)
    elif scene=='jealous':
        bg(c,clock,1.23,(.60,.50),True,.26);solo(c,'caught',clock,mouths,'mid',True,True,act=.05)
    elif scene=='sip':
        bg(c,clock,1.19,(.37,.4),True,.20);solo(c,'sip',clock,mouths,'mid',True,False,move=1.6*ease(u),act=.04)
    elif scene=='ears':
        bg(c,clock,1.17,(.78,.5),True,.22);puppet(c,'gemini',643,-41,1020,clock,mouths,tilt=-1.4+1.6*ease(u),act=ease(u))
    elif scene=='column':
        bg(c,clock,1.16,(.8,.5));solo(c,'gemini',clock,mouths,'left',False,True,act=.75)
        puppet(c,'caught',1030,87,467,clock,mouths,True,act=.23)
    elif scene in ('draft','pillowCheck','sleeve','interrupt'):
        bg(c,clock,1.195,(.6,.42),True,.19)
        if scene=='draft':solo(c,'gpt',clock,mouths,'mid',False,True,act=.95)
        elif scene=='pillowCheck':solo(c,'claude',clock,mouths,'mid',True,False,act=.12)
        elif scene=='sleeve':
            puppet(c,'claude',214,57,520,clock,mouths,False,act=.12);puppet(c,'caught',862,-42,770,clock,mouths,True,act=.28)
        else:
            puppet(c,'claude',300,61,535,clock,mouths,act=.10);puppet(c,'caught',899,-14,688,clock,mouths,True,act=.53 if active=='gpt' else .04)
    elif scene=='cupDown':
        puppet(c,'cupInsert',640,-4,1298,clock,{},putdown=t);g=cairo.LinearGradient(0,535,0,720);g.add_color_stop_rgba(0,0,0,0,0);g.add_color_stop_rgba(1,.10,.05,.10,.17);c.set_source(g);c.paint()
        for j in range(2):
            c.save();c.move_to(654+j*18,303);c.curve_to(633+j*20+4*math.sin(t),280,674+j*18+6*math.sin(t*1.5),259,664+j*18,237);paint(c,'#fff1d2',.10+.025*math.sin(t*2+j));c.set_line_width(1.5);c.stroke();c.restore()
    elif scene in ('approach','beside','ask','answer','lampside'):
        bg(c,clock,1.24,(.56,.41),True,.28)
        if scene=='approach':
            cx,top,w=632,63,1155;lv=1-.69*ease(u)
        elif scene=='beside':cx,top,w=642,40,1238;lv=.31*(1-ease(u))
        elif scene=='ask':cx,top,w=583,-87,1670;lv=0
        elif scene=='answer':cx,top,w=432,-112,1780;lv=0
        else:cx,top,w=620,-5,1340;lv=0
        puppet(c,'lean',cx,top,w,clock,mouths,lean=lv,quiet=.46)
    elif scene in ('fan','gotIt'):
        flashpaper(c,t,'#bd807c')
        if scene=='fan':
            fall=32*(1-spring(t*2));cx,top,w=638,90+fall,522
            puppet(c,'hot',cx,top,w,clock,mouths,act=.8,quiet=.25);fan(c,cx-w/2+w*(117/256),top+w*(38/256),w*.051,t+1)
            if t>.30:txt(c,'散热中',965,168,32,'#944b5e','bold');txt(c,'THERMAL LIMIT',968,218,14,'#986577','mono')
        else:
            puppet(c,'qdeep',345,89,590,clock,mouths,act=.85)
            puppet(c,'qgemini',930,97,579,clock,mouths,act=.7)
            if 'gemini' in mouths:dot(c,1024,114,6,'#b55365');txt(c,'REC  /  FAN',1040,101,16,'#90546b','mono')
    elif scene=='night':
        bg(c,clock,1.16,(.95,.47),False,.19,True);txt(c,'夜深了',109,104,36,'#fff0d7','serif');txt(c,'01:43',113,162,20,'#e2cec1','mono')
        rect(c,0,0,1280,720,'#211526',.73*(1-ease(t/1.0)))
    elif scene in ('bed','bedClose','underQuilt','cat'):
        if scene=='bed':cx,top,w=640,-2,1286
        elif scene=='bedClose':cx,top,w=614,-54,1480
        else:cx,top,w=638,-13,1340
        puppet(c,'sleep',cx,top,w,clock,mouths,omit=('quilt',))
        q=0
        if scene in ('underQuilt','cat'):
            if scene=='underQuilt':rise=.28*ease((u-.54)/.46);q=2.4*math.sin(PI*u)**2
            else:rise=.28+.72*spring(min(1,t/.70));q=1.4*math.sin(t*12)*math.exp(-4*t)
            # Body emerges behind the separately cut, continuously drawn blanket.
            puppet(c,'qgemini',654,487-250*rise,620,clock,mouths,act=.35,quiet=.4)
        puppet(c,'sleep',cx,top,w,clock,mouths,only=('quilt',),quilt=q)
    elif scene=='doorway':
        bg(c,clock,1.23,(.0,.56),True,.22);k=spring(t*1.4);puppet(c,'deep',575-229*(1-k),-5,665,clock,mouths,tilt=7*(1-k),act=.75)
        # Near jamb wipes the entering shoulder; the base shot keeps the door on the left.
        rect(c,0,0,155,720,'#402d37');rect(c,137,0,22,720,'#765449');rect(c,154,0,4,720,'#bd815e')
    elif scene=='crowd':
        w=1322-35*ease(t/1.3);puppet(c,'crowded',640,-8,w,clock,mouths,quilt=1.2*math.sin(t*12)*math.exp(-3*t))
    elif scene=='warning':
        rect(c,0,0,1280,720,'#110f18')
        if t>.13:
            txt(c,'休眠舱容量',640,160,34,'#f3dbbb','serif','center')
            txt(c,'200%',640,231,107,'#efb58c','mono','center')
            line(c,[(451,421),(829,421)],'#b7756e',3)
            txt(c,'警告　双人舱内检测到四位住客',640,457,27,'#f0dbbe','sans','center')
            txt(c,'WARNING: Sleeping pod capacity at 200%.',640,520,20,'#c4afbb','mono','center')
    elif scene=='credit':release(c,t)
    else:raise KeyError(scene)
def render_still(scene,t,path,w=1280):
    cut=next(q for q in cuts if q['scene']==scene);f=min(cut['end']-1,cut['start']+round(t*FPS));h=round(w*9/16);surf=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h);c=cairo.Context(surf);c.scale(w/1280,h/720);image_scene(c,cut,f);surf.write_to_png(str(path))
def render_cut(n,w):
    cut=cuts[n-1];h=w*9//16;output=ROOT/'work'/f'shot-{n:02d}-{w}.mp4';surf=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h)
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgra','-video_size',f'{w}x{h}','-framerate','30','-i','-','-an','-filter_threads','1','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709',str(output)]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for frame in range(cut['start'],cut['end']):
            c=cairo.Context(surf);c.scale(w/1280,h/720);image_scene(c,cut,frame);surf.flush();process.stdin.write(surf.get_data())
        process.stdin.close()
        if process.wait():raise RuntimeError(output)
    except BaseException:
        process.kill();process.wait();output.unlink(missing_ok=True);raise
    print(output.name,flush=True)
if __name__=='__main__':
    par=argparse.ArgumentParser();par.add_argument('--width',type=int,default=1920);par.add_argument('--jobs',type=int,default=3);par.add_argument('--shots',type=int,nargs='+',default=list(range(1,len(cuts)+1)));par.add_argument('--stills',action='store_true');a=par.parse_args()
    if a.stills:
        for cut in cuts:render_still(cut['scene'],(cut['end']-cut['start'])/FPS*.52,ROOT/'qa'/f"{cut['n']:02d}-{cut['scene']}.png",a.width)
    else:
        with concurrent.futures.ProcessPoolExecutor(a.jobs) as pool:list(pool.map(render_cut,a.shots,[a.width]*len(a.shots)))
