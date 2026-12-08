"""Deterministic illustrated test assets, no external downloads."""
import argparse,json,math,random,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from agentcut.camera25d import Scene,render_frame,render_video

def _font(size):
    try: return ImageFont.load_default(size=size)
    except TypeError: return ImageFont.load_default()

def assets(root):
    a=root/'textures'; a.mkdir(parents=True,exist_ok=True); rng=random.Random(2718)
    def save(im,name): im.save(a/f'{name}.png')
    def blank(w,h): return Image.new('RGBA',(w,h))
    im=Image.new('RGBA',(1100,640)); d=ImageDraw.Draw(im)
    for y in range(640):
        t=y/640; d.line((0,y,1100,y),fill=(int(58+119*t),int(81+112*t),int(117+95*t),255))
    d.ellipse((790,100,860,170),fill='#f6e4c5'); save(im,'sky')
    im=blank(1200,360); d=ImageDraw.Draw(im)
    d.polygon([(0,230),(92,138),(177,190),(286,56),(398,176),(484,108),(592,232),(721,70),(825,146),(941,40),(1070,185),(1200,105),(1200,360),(0,360)],fill='#647b94')
    d.polygon([(0,271),(160,203),(290,260),(471,199),(632,280),(836,213),(1000,269),(1200,191),(1200,360),(0,360)],fill='#9eafbd'); save(im,'mountains')
    im=blank(1200,280); d=ImageDraw.Draw(im)
    for x in range(-10,1240,39):
        h=rng.randint(80,195); w=rng.randint(27,51); y=269; c=rng.choice(['#526b79','#667f8c','#78939f'])
        d.polygon([(x,y-h),(x-w*.25,y-h*.54),(x-w*.1,y-h*.54),(x-w*.5,y-h*.18),(x-w*.24,y-h*.19),(x-w*.66,y),(x+w*.66,y),(x+w*.24,y-h*.19),(x+w*.5,y-h*.18),(x+w*.1,y-h*.54),(x+w*.25,y-h*.54)],fill=c)
    d.rectangle((0,267,1200,279),fill='#8fa4b0'); save(im,'forest')
    im=Image.new('RGBA',(1200,1300),'#c7d6de'); d=ImageDraw.Draw(im)
    d.rectangle((516,0,684,1300),fill='#b4c8d3'); d.line((516,0,516,1300),fill='#91aab9',width=3); d.line((684,0,684,1300),fill='#91aab9',width=3)
    for _ in range(700):
        x=rng.randrange(1200); y=rng.randrange(1300); r=rng.choice([1,2,3,5]); d.ellipse((x,y,x+r*2,y+r),fill=rng.choice(['#becfd8','#d6e2e6','#b9ccd7']))
    for y in range(60,1300,95): d.line((516,y,684,y),fill='#a6bcc9',width=2)
    save(im,'ground')
    im=blank(64,124); d=ImageDraw.Draw(im); d.ellipse((7,2,56,83),fill=(69,92,110,195)); d.rounded_rectangle((15,89,49,121),radius=9,fill=(69,92,110,195)); d.line((12,35,51,35),fill=(142,164,177,180),width=3); d.line((13,52,50,52),fill=(142,164,177,180),width=3); save(im,'foot')
    im=blank(320,510); d=ImageDraw.Draw(im)
    d.rounded_rectangle((113,354,153,479),14,fill='#354458'); d.rounded_rectangle((174,354,214,479),14,fill='#354458'); d.ellipse((100,462,161,490),fill='#243245'); d.ellipse((168,462,230,490),fill='#243245'); d.rounded_rectangle((95,218,222,385),radius=40,fill='#667e89'); d.polygon([(95,265),(43,340),(75,359),(124,310)],fill='#526d7e'); d.polygon([(218,263),(269,338),(244,355),(199,309)],fill='#526d7e'); d.rounded_rectangle((73,212,240,244),12,fill='#a06569'); d.ellipse((68,42,246,231),fill='#ede5d5'); d.polygon([(66,142),(72,71),(114,34),(204,33),(246,74),(252,152),(212,132),(196,83),(175,126),(137,85),(114,137)],fill='#e4d7c4'); d.ellipse((103,146,123,169),fill='#34485e'); d.ellipse((190,146,210,169),fill='#34485e'); d.line((147,190,164,190),fill='#946e72',width=3); d.polygon([(81,49),(116,14),(206,13),(244,52),(250,87),(67,87)],fill='#3d566b'); d.rounded_rectangle((57,74,259,100),radius=12,fill='#344a5d'); d.rectangle((116,78,197,89),fill='#c1a475'); save(im,'traveller')
    im=blank(460,660); d=ImageDraw.Draw(im); d.polygon([(190,660),(198,0),(245,0),(269,660)],fill='#394d5a')
    for y,w in [(25,110),(145,170),(260,215)]:
        d.polygon([(220,y),(220-w,y+225),(220-w*.5,y+233),(220,y+120),(220+w*.5,y+233),(220+w,y+225)],fill='#2d414e'); d.line((220-w,y+215,220,y+120,220+w,y+215),fill='#a4bbc7',width=8)
    save(im,'tree')
    im=blank(620,210); d=ImageDraw.Draw(im); d.polygon([(0,140),(54,102),(108,116),(144,63),(206,114),(290,98),(342,152),(421,91),(510,112),(600,71),(620,210),(0,210)],fill='#718c9b'); d.line((0,140,54,102,108,116,144,63,206,114,290,98,342,152,421,91,510,112,600,71),fill='#d8e4e9',width=18); save(im,'bank')
    im=Image.new('RGBA',(450,600),'#365064'); d=ImageDraw.Draw(im); d.rounded_rectangle((15,15,434,584),radius=12,outline='#d9b279',width=9); d.rounded_rectangle((33,33,416,566),radius=8,outline='#8ca4ad',width=3); d.ellipse((134,200,316,382),outline='#d9b279',width=9); save(im,'cover')
    for name,title in [('left','FIELD NOTES'),('right','CHAPTER 02'),('turn','TURN / A'),('back','TURN / B')]:
        im=Image.new('RGBA',(390,540),'#f1e9d4'); d=ImageDraw.Draw(im); d.rectangle((9,9,380,530),outline='#b5a484',width=3); d.text((28,36),title,fill='#425361',font=_font(25)); d.line((28,79,358,79),fill='#b5a484',width=3)
        for y in range(107,454,27): d.line((30,y,346-(y%4)*12,y),fill='#8a8b81',width=3)
        d.rectangle((28,467,134,505),outline='#9e7d59',width=3); save(im,name)
    im=Image.new('RGBA',(900,900),'#927a69'); d=ImageDraw.Draw(im)
    for i in range(0,900,90): d.line((i,0,i,900),fill='#6c5f59',width=3)
    for _ in range(85):
        x=rng.randrange(900); y=rng.randrange(900); d.line((x,y,x,min(y+rng.randrange(30,210),899)),fill='#ad9280',width=2)
    save(im,'table')

def plane(sid,texture,o,u,v,**kw): return {'id':sid,'texture':f'textures/{texture}.png','origin':o,'u':u,'v':v,**kw}

def landscape(preset):
    a=[plane('sky','sky',[-42,25,30],[84,0,0],[0,-48,0]),plane('mountains','mountains',[-26,9.5,24],[52,0,0],[0,-10,0]),plane('forest','forest',[-18,4.7,16],[36,0,0],[0,-4.8,0]),plane('ground','ground',[-12,0,30],[24,0,0],[0,0,-28.85])]
    for i in range(12):
        a.append({'id':f'foot_{i:02}','texture':'textures/foot.png','ground':{'x':(-.24 if i%2==0 else .24)+.06*math.sin(i*.4),'z':3.2+i*.64,'width':.20,'length':.37,'degrees':(-9 if i%2==0 else 9)},'order':1})
    a += [plane('traveller','traveller',[.40,1.85,6.1],[1.16,0,0],[0,-1.85,0]),plane('foreground_tree','tree',[-3.1,3.55,3.1],[2.28,0,0],[0,-3.55,0]),plane('right_tree','tree',[1.75,3.0,4.1],[1.95,0,0],[0,-3,0]),plane('snowbank','bank',[-2.9,.65,2.3],[2.6,0,0],[0,-.65,0])]
    return {'version':1,'background':[165,185,199],'camera':{'preset':preset,'position':[0,1.35,0],'distance':.48 if 'truck' not in preset else .55,'vfov':48,'horizon':.40},'surfaces':a}

def book():
    a=[plane('wall','sky',[-9,7,9],[18,0,0],[0,-10,0]),plane('desk','table',[-3,.855,6],[6,0,0],[0,0,-4.8]),plane('cover_l','cover',[-1.14,.90,4.25],[1.14,0,0],[0,0,-1.52]),plane('cover_r','cover',[0,.90,4.25],[1.14,0,0],[0,0,-1.52]),plane('paper_l','left',[-1.06,.925,4.20],[1.06,0,0],[0,0,-1.42]),plane('paper_r','right',[0,.925,4.20],[1.06,0,0],[0,0,-1.42]),plane('page_turn','turn',[0,.94,4.20],[1.06,0,0],[0,0,-1.42],back_texture='textures/back.png',hinge={'axis':[0,0,1],'path':[{'t':0,'degrees':0},{'t':.18,'degrees':0},{'t':.82,'degrees':180},{'t':1,'degrees':180}]}),plane('cover_edge','cover',[-1.14,.90,2.73],[2.28,0,0],[0,-.045,0]),plane('book_block','left',[-1.06,.925,2.78],[2.12,0,0],[0,-.025,0])]
    return {'version':1,'background':[56,76,92],'camera':{'preset':'slow_push','position':[.40,2.0,0],'distance':.25,'vfov':39,'horizon':.14},'surfaces':a}

def create(root):
    root.mkdir(parents=True,exist_ok=True); assets(root)
    specs={'static':landscape('static'),'push':landscape('slow_push'),'pull':landscape('slow_pull'),'truck':landscape('truck_right'),'book':book()}
    for name,spec in specs.items(): (root/f'{name}.json').write_text(json.dumps(spec,indent=2),encoding='utf-8')
    return specs

def main():
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--render',action='store_true'); args=p.parse_args(); root=args.out.resolve(); specs=create(root)
    if args.render:
        for name in specs:
            scene=Scene.load(root/f'{name}.json'); print(render_video(scene,root/f'{name}.mp4',640,360,12,2.5 if name=='book' else 2.,force=True),flush=True)
            for t,lab in [(0,'start'),(.5,'mid'),(1,'end')]: render_frame(scene,t,640,360,ss=2).save(root/f'{name}_{lab}.png')
if __name__=='__main__': main()
