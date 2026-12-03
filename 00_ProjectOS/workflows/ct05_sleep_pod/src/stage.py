"""Drawing primitives and paper-puppet staging, in 1280 x 720 design coordinates."""
import math,json,io
from functools import lru_cache
import cairo
from PIL import Image,ImageDraw,ImageFont
from episode import ROOT,COLORS
A=ROOT/'art';L=A/'layers'; R=json.loads((L/'rigs.json').read_text())
PI=math.pi
def ease(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def real(v):return max(0.,min(1.,v))
def spring(t):return 1-math.exp(-6.5*max(0,t))*math.cos(9.7*max(0,t))
def color(c,a=1):
    c=c.lstrip('#');return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))+(a,)
def paint(c,hexv,alpha=1):c.set_source_rgba(*color(hexv,alpha))
def rect(c,x,y,w,h,hue,alpha=1):
    paint(c,hue,alpha);c.rectangle(x,y,w,h);c.fill()
def roundbox(c,x,y,w,h,rad,fill,alpha=1,stroke=None,weight=1):
    c.new_sub_path();rad=max(.1,min(rad,w/2,h/2))
    for xx,yy,aa,bb in [(x+w-rad,y+rad,-90,0),(x+w-rad,y+h-rad,0,90),(x+rad,y+h-rad,90,180),(x+rad,y+rad,180,270)]:
        c.arc(xx,yy,rad,math.radians(aa),math.radians(bb))
    c.close_path();paint(c,fill,alpha);c.fill_preserve()
    if stroke:paint(c,stroke);c.set_line_width(weight);c.stroke()
    else:c.new_path()
def line(c,coords,hue,width=1,alpha=1):
    if len(coords)<2:return
    c.new_path();c.move_to(*coords[0]);[c.line_to(*p) for p in coords[1:]];paint(c,hue,alpha);c.set_line_width(width);c.set_line_cap(cairo.LINE_CAP_ROUND);c.stroke()
def dot(c,x,y,r,hue,alpha=1):
    c.new_path();c.arc(x,y,r,0,2*PI);paint(c,hue,alpha);c.fill()
@lru_cache(maxsize=192)
def surface(path):
    p=str(path)
    if p.endswith('.png'):return cairo.ImageSurface.create_from_png(p)
    im=Image.open(p).convert('RGB');buf=io.BytesIO();im.save(buf,'PNG');buf.seek(0);return cairo.ImageSurface.create_from_png(buf)
def bitmap(c,img,x,y,w,h=None,a=1):
    if isinstance(img,(str,type(ROOT))):img=surface(img)
    if not h:h=w*img.get_height()/img.get_width()
    c.save();c.translate(x,y);c.scale(w/img.get_width(),h/img.get_height());c.set_source_surface(img,0,0);c.get_source().set_filter(cairo.FILTER_BILINEAR)
    if a>=.999:c.paint()
    elif a>0:c.paint_with_alpha(a)
    c.restore()
FONTS={'sans':'/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','bold':'/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc','serif':'/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc','mono':'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf','en':'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'}
@lru_cache(maxsize=128)
def font(kind,size):return ImageFont.truetype(FONTS[kind],size,index=2 if kind in ('serif','bold','sans') else 0)
@lru_cache(maxsize=540)
def glyph(s,size,hue,kind):
    f=font(kind,round(size*1.5));b=f.getbbox(s);w=max(2,b[2]-b[0]+6);h=max(2,b[3]-b[1]+6)
    im=Image.new('RGBA',(w,h));ImageDraw.Draw(im).text((3-b[0],3-b[1]),s,font=f,fill=hue,stroke_width=0)
    tmp=io.BytesIO();im.save(tmp,'PNG');tmp.seek(0);return cairo.ImageSurface.create_from_png(tmp),w/1.5,h/1.5
def txt(c,s,x,y,size=20,hue='#fef6ea',kind='sans',align='left',alpha=1):
    g,w,h=glyph(str(s),size,hue,kind);dx=0 if align=='left' else w/2 if align=='center' else w
    bitmap(c,g,x-dx,y,w,h,alpha)
def gradient(c,y0,y1,c0,c1):
    g=cairo.LinearGradient(0,y0,0,y1);g.add_color_stop_rgba(0,*c0);g.add_color_stop_rgba(1,*c1);c.set_source(g);c.rectangle(0,y0,1280,y1-y0);c.fill()
def spin_at(c,x,y,ang):c.translate(x,y);c.rotate(math.radians(ang));c.translate(-x,-y)
def bg(c,t,zoom=1.035,focus=(.5,.5),blur=True,dim=.12,parallax=False):
    w=1280*zoom;h=w*941/1672;px=(1280-w)*focus[0];py=(720-h)*focus[1]
    if parallax:
        bitmap(c,L/'room-window.png',px-1.6+2.4*math.sin(t*.22),py,w,h)
        bitmap(c,L/'room-shell.png',px,py,w,h)
    else:bitmap(c,L/'room-focus.jpg' if blur else A/'room.png',px,py,w,h)
    if dim:rect(c,0,0,1280,720,'#23182e',dim)
    gradient(c,525,720,color('#292038',0),color('#201626',.26))
def paper(c,hue='#f5dec0',accent='#ae794f'):
    rect(c,0,0,1280,720,hue)
    for y in range(8,720,14):
        for x in range(7+(y%2)*5,1280,17):dot(c,x,y,.9,accent,.15)
    gradient(c,0,720,color('#fff8d9',.13),color('#d39b8f',.24))
def part(c,n,k):
    loc=R[n]['layers'].get(k)
    if loc:bitmap(c,L/n/(k+'.png'),*loc)
def facial(c,n,role,mouth,clock,pauseblink=False):
    f=R[n]['owners'][role]; phase={'gpt':.42,'deep':1.87,'claude':.95,'gemini':.17}[role]
    rate={'gpt':3.53,'deep':3.07,'claude':4.61,'gemini':3.94}[role]
    l=(clock+phase)%rate; state='closed' if .052<l<.14 else 'half' if l<.052 or .14<=l<.195 else 'gaze' if math.sin(clock*.94+phase)>.56 else ''
    if pauseblink:state=''
    if state:
        for j in range(f['eyes']):part(c,n,f'{role}-eye{j}-{state}')
    if mouth is not None:part(c,n,f'{role}-mouth{mouth}')
def puppet(c,n,cx,y,width,clock,mouths,flip=False,tilt=0,act=0,lean=0,quiet=1,omit=(),only=None,quilt=0,putdown=0):
    rec=R[n];hh=rec['unit_height']
    cast={'caught':'gpt','sip':'claude','angry':'gemini','hot':'gpt'}.get(n,n.lstrip('q'))
    off={'gpt':.81,'claude':1.52,'deep':2.12,'gemini':3.28}.get(cast,1)
    special=n in ['sleep','crowded','lean','cupInsert']
    freq={'gpt':2.22,'claude':1.40,'deep':2.82,'gemini':1.89}.get(cast,1.45)
    b=math.sin(clock*freq+off); beat=math.sin(clock*(freq*2.43)+off*2)
    c.save();c.translate(cx,y);c.scale((-1 if flip else 1)*width/512,width/512);c.translate(-256,0)
    if not special:
        c.translate(0,-(b*.9+abs(beat)*act*.7)*quiet);spin_at(c,256,hh*.88,tilt+quiet*(.22*b+.26*act*beat))
        c.translate(256,hh*.86);c.scale(1+(b*.0014)*quiet,1+(.0022*b+.003*act*beat)*quiet);c.translate(-256,-hh*.86)
    for key in rec['draw']:
        if key in omit or (only is not None and key not in only):continue
        c.save();p=rec['pivots'].get(key,(256,hh*.7))
        if key=='left':c.translate(-lean*31, -lean*6);spin_at(c,*p,-lean*4.5+.28*b)
        elif key=='right':c.translate(lean*3,0);spin_at(c,*p,.34*math.sin(clock*1.15))
        elif key=='head':spin_at(c,*p,(.52*b+.26*act*beat)*quiet);c.translate(0,-.48*b*quiet)
        elif key.startswith('ear'):
            side=1 if key=='earR' else -1;burst=math.exp(-((clock+off)%3.5-.21)**2/.07)
            spin_at(c,*p,side*(2.4*b+burst*6.5+act*2.3)*quiet)
        elif key=='tail':spin_at(c,*p,(2.1+2.3*act)*math.sin(clock*(1.85 if cast=='deep' else 2.62)+off)*quiet)
        elif key=='release':
            retreat=ease((putdown-.56)/.86)
            c.translate(-5.6*retreat,-3.4*retreat-3.0*(1-ease(putdown/.54)))
            spin_at(c,*p,-.55*retreat)
        elif key=='vessel':c.translate(0,-3.0*(1-ease(putdown/.54)))
        elif key in ['hand','cup','pillow','cuff','hair']:
            amp={'hand':1.45,'cup':.39,'pillow':.9,'cuff':1.,'hair':.72}[key];spin_at(c,*p,amp*(.8*b+act*beat)*quiet)
        elif key=='quilt':
            c.translate(0,-(math.sin(clock*1.3)*.34+quilt)*quiet)
        part(c,n,key)
        for role,record in rec['owners'].items():
            if record['parent']==key:facial(c,n,role,mouths.get(role),clock,False)
        c.restore()
    c.restore()
