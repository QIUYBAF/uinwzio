"""Extract editable cels and adjacent eyelid/mouth drawings from the original art."""
import json,math
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from PIL import Image,ImageDraw,ImageFilter
from episode import ROOT
from rig_data import FACES,PARTS
A=ROOT/'art'; L=A/'layers';L.mkdir(exist_ok=True);library={}
def original(n):
    img=Image.open(A/(n+'.png')).convert('RGBA')
    if img.getchannel('A').getextrema()!=(255,255):
        img.putalpha(img.getchannel('A').point(lambda a:max(0,min(255,(a-5)*255/248))))
    return img
def cut_sheet(n):
    names={'qgpt':(0,0),'qclaude':(1,0),'qdeep':(0,1),'qgemini':(1,1),'hot':(0,0),'angry':(1,0)}
    if n not in names:return original(n)
    q=original('reaction' if n in ['hot','angry'] else 'chibis')
    x,y=names[n];w=q.width//2;h=q.height if n in ['hot','angry'] else q.height//2
    return q.crop((x*w,y*h,(x+1)*w,(y+1)*h))
def split_mask(img,pts,s,under):
    mask=Image.new('L',img.size);ImageDraw.Draw(mask).polygon([(round(x*s),round(y*s)) for x,y in pts],fill=255)
    source=np.array(img);pick=np.array(mask)>0
    out=source.copy();out[~pick,3]=0
    rest=source.copy();rest[pick,3]=0
    if under:
        dist,nearest=distance_transform_edt(~((~pick)&(source[:,:,3]>128)),return_indices=True)
        m=pick & (dist<under*s) & (source[:,:,3]>0)
        rest[m]=source[nearest[0][m],nearest[1][m]]
        rest[m,3]=source[m,3]
    return Image.fromarray(out),Image.fromarray(rest)
def feature(im,s,vals,kind,state):
    cx,cy,w,h,angle=vals;theta=math.radians(angle);c=math.cos(theta);sn=math.sin(theta)
    x0=max(0,int((cx-w*.85)*s));y0=max(0,int((cy-max(h,w*.65))*s))
    x1=min(im.width,math.ceil((cx+w*.85)*s));y1=min(im.height,math.ceil((cy+max(h,w*.65))*s))
    src=np.asarray(im.crop((x0,y0,x1,y1)),dtype=float);yy,xx=np.mgrid[y0:y1,x0:x1];X=xx/s-cx;Y=yy/s-cy
    U=X*c+Y*sn;V=-X*sn+Y*c
    def at(u,v):
        xy=np.array([s*(cy+u*sn+v*c)-y0,s*(cx+u*c-v*sn)-x0])
        return np.stack([map_coordinates(src[:,:,k],xy,order=1,mode='nearest') for k in range(3)],axis=-1)
    def clip(a):return np.clip(a,0,1)
    # Infer the local cheek separately on both sides. A single point below a wide-open
    # mouth can land on the pajama collar; the lower corner of an eye can fall on hair.
    r,g,b=src[:,:,0],src[:,:,1],src[:,:,2]
    warm=(src[:,:,3]>190)&(r>145)&(g>89)&(b>63)&(r>g+6)&(r>b+10)&(g>b*.90)&(r-g<91)
    if kind=='eye':
        ring=((V>h*.61)&(V<max(w*.60,h*1.20))&(abs(U)<w*.70))|((abs(U)>w*.55)&(abs(V)<h*.55))
    else:
        ring=(abs(U)>w*.52)&(abs(U)<w*.82)&(V>-h*.66)&(V<h*.41)
    valid=warm&ring
    def cheek(mask,fallback):
        values=src[:,:,:3][mask]
        if len(values)<3:return fallback
        light=values[:,0]*.27+values[:,1]*.55+values[:,2]*.18
        return np.median(values[light>=np.percentile(light,33)],axis=0)
    centre=cheek(valid,cheek(warm,np.array([238.,190.,169.])))
    left=cheek(valid&(U<0),centre);right=cheek(valid&(U>=0),centre)
    ramp=clip(.5+U/(w*1.32))[:,:,None]
    samples=left*(1-ramp)+right*ramp
    if kind=='eye' and state=='gaze':
        strength=np.exp(-((U/(.28*w))**4+(V/(.31*h))**4))
        rgb=at(U-0.032*w*strength,V);alpha=clip((1.02-np.sqrt((U/(.52*w))**2+(V/(.56*h))**2))*12)
    else:
        R=np.sqrt((U/(.57*w))**2+(V/(.65*h+.5))**2)
        alpha=clip((1.09-R)*7)
        rgb=samples.copy()
        if kind=='eye':
            span=w*.44; arch=1.9*(h/18)*(1-(U/span)**2); line=V-h*.12-arch
            if state=='half':
                m=clip((1-np.sqrt((U/(.52*w))**2+((V-h*.10)/(.245*h))**2))*9)
                rgb=rgb*(1-m[:,:,None])+at(U,(V-h*.10)*2.35)*m[:,:,None]
            else:
                width=(.55+.045*h)*(1-.72*clip(abs(U)/span)**2)
                ink=clip((width-abs(line))*s+.5)*clip((span-abs(U))*s+.5)
                rgb=rgb*(1-ink[:,:,None])+np.array([75,45,58])*ink[:,:,None]
        else:
            grade=int(state);span=w*([.40,.24,.33,.42][grade]);gap=(0 if grade==0 else (w*.245)*[0,.36,.67,1.][grade])
            k=clip(1-(U/span)**2);curve=.035*w*(1-(U/span)**2)
            if grade:
                upper=-gap*.46*k+curve;lower=gap*.67*k+curve
                fill=clip((V-upper)*s+.55)*clip((lower-V)*s+.55)*clip((span-abs(U))*s+.5)
                lip=np.broadcast_to(np.array([114.,54.,64.]),rgb.shape).copy()
                tongue=clip((V-(lower-gap*.28))*s)*.67
                lip=lip*(1-tongue[:,:,None])+np.array([221,123,119])*tongue[:,:,None]
                rgb=rgb*(1-fill[:,:,None])+lip*fill[:,:,None]
            else:
                line=clip((max(.30,w*.023)-abs(V-curve))*s+.5)*clip((span-abs(U))*s+.5)
                rgb=rgb*(1-line[:,:,None])+np.array([119,65,68])*line[:,:,None]
    out=np.dstack((rgb,alpha*src[:,:,3])).clip(0,255).astype('uint8')
    return Image.fromarray(out),(x0,y0)
def rig(n):
    im=cut_sheet(n);s=im.width/512.;directory=L/n;directory.mkdir(exist_ok=True)
    rec={'unit_width':512,'unit_height':im.height/s,'layers':{},'pivots':{},'owners':{},'draw':[]};library[n]=rec
    def save(k,img,off=(0,0)):
        if k=='base' and n=='lean':return
        box=img.getchannel('A').getbbox()
        if not box:return
        p=directory/(k+'.png');img.crop(box).save(p,compress_level=3)
        rec['layers'][k]=[round((off[0]+box[0])/s,4),round((off[1]+box[1])/s,4),round((box[2]-box[0])/s,4),round((box[3]-box[1])/s,4)]
    rest=im
    if n=='lean':
        # Both silhouettes are completely separated by alpha. Preserve local hair gaps.
        a=np.array(im.getchannel('A'));from scipy.ndimage import label
        lab,_=label(a>20); ix=np.bincount(lab.ravel());ix[0]=0;top=np.argsort(ix)[-2:]
        top=sorted(top,key=lambda v:np.nonzero(lab==v)[1].mean())
        for nm,component,piv in zip(['left','right'],top,[(171,265),(373,271)]):
            dist=distance_transform_edt(lab!=component);other=distance_transform_edt(lab!=top[1] if component==top[0] else lab!=top[0]);m=dist<=other
            p=np.array(im);p[~m,3]=0;save(nm,Image.fromarray(p));rec['draw'].append(nm);rec['pivots'][nm]=piv
    else:
        for k,pivot,points,under in PARTS.get(n,[]):
            elem,rest=split_mask(rest,points,s,under);save(k,elem);rec['pivots'][k]=pivot
        save('base',rest);rec['draw']=['base']+[k for k,*_ in reversed(PARTS.get(n,[]))]
    for role,(parent,eyes,mouth) in FACES.get(n,{}).items():
        rec['owners'][role]={'parent':parent,'eyes':len(eyes)}
        for j,e in enumerate(eyes):
            for state in ('half','closed','gaze'):
                p,off=feature(im,s,e,'eye',state);save(f'{role}-eye{j}-{state}',p,off)
        for v in range(4):
            p,off=feature(im,s,mouth,'mouth',v);save(f'{role}-mouth{v}',p,off)
    return rec
if __name__=='__main__':
    for n in ['gpt','claude','deep','gemini','caught','sip','embrace','collar','cupInsert','lean','sleep','crowded','qgpt','qclaude','qdeep','qgemini','hot','angry']:
        rig(n)
    # Room layers share one projection. A narrow underlap behind each curtain permits a subtle independent drift.
    room=original('room'); s=room.width/512
    poly=[(131,104),(138,82),(140,64),(146,55),(157,49),(326,48),(336,54),(341,65),(343,106),(315,107),(292,119),(187,117),(176,108),(163,103),(149,106)]
    window,shell=split_mask(room,poly,s,5)
    window.save(L/'room-window.png',compress_level=3); shell.save(L/'room-shell.png',compress_level=3)
    # Soft focus is computed once from the same camera; it never changes furniture geometry.
    room.filter(ImageFilter.GaussianBlur(6)).convert('RGB').save(L/'room-focus.jpg',quality=95)
    (L/'rigs.json').write_text(json.dumps(library,indent=1))
    print('character/scene layers',sum(len(r['layers']) for r in library.values()))
