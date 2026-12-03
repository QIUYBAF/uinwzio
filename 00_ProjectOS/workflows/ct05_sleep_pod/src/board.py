from stage import *
from episode import ranking,WEIGHTS
def tile(c,x,y,label,num,unit):
    roundbox(c,x,y,276,81,12,'#f6f0df',.97);txt(c,label,x+17,y+12,18,'#41453f','bold')
    txt(c,num,x+254,y+6,36,'#41453f','mono','right');txt(c,unit,x+17,y+48,12,'#686c62','mono')
def inventory(c,t):
    a=ease((t-.27)/.34)
    if a<=0:return
    c.save();c.translate(-19*(1-a),0)
    roundbox(c,43,46,337,261,13,'#272333',a*.92)
    txt(c,'夜间入住',65,69,32,'#fff4dc','serif',alpha=a)
    txt(c,'DORMITORY   /   02',66,118,14,'#cbb4a5','mono',alpha=a)
    if t>.55:tile(c,66,155,'双人休眠舱','×1','DOUBLE SLEEPING POD')
    if t>1.02:
        roundbox(c,66,240,276,55,8,'#51434b');txt(c,'临时休息位',82,246,18,'#f5e4cf','bold');txt(c,'TEMPORARY BERTHS',83,272,12,'#e4cdb8','mono');txt(c,'×2',324,252,23,'#f5e4cf','mono','right')
    c.restore()
def plate(c,scene,t,u,clock,mouths):
    bg(c,clock,1.07,(.48,.55),True,.40)
    expand=spring(t*1.8) if scene=='boardOpen' else 1
    c.save();c.translate(592,323);c.scale(max(.03,expand),max(.05,expand));c.translate(-592,-323)
    roundbox(c,49,38,1122,555,20,'#191d29',.95,'#9aaba7',1.2)
    roundbox(c,61,50,1098,529,12,'#edf1dc',1)
    for x in range(73,1158,30):line(c,[(x,109),(x,565)],'#70847e',.56,.19)
    for y in range(115,568,30):line(c,[(72,y),(1147,y)],'#70847e',.55,.20)
    rect(c,61,50,1098,61,'#283e43');txt(c,'休眠配对演算',81,64,27,'#f7efcf','bold')
    txt(c,'DORM 02   /   PAIR OPTIMIZER',720,69,17,'#b9d9ca','mono','right')
    txt(c,'GPT',1123,65,22,'#f2d5a1','mono','right');dot(c,1055,80,4,'#e9b692')
    if scene=='verdict':
        w=WEIGHTS[-1];best=ranking(w)[0]
        txt(c,'最优组合',116,152,52,'#37464b','serif');txt(c,'OPTIMAL PAIRING',120,222,19,'#61706a','mono')
        line(c,[(118,276),(790,276)],'#7b8d7d',1.4)
        txt(c,'GPT  +  Claude',113,306,70,'#40324c','en')
        txt(c,f'S = {best[2]:.3f}',123,418,26,'#317e70','mono');txt(c,'修订 07',421,421,21,'#865b53','bold')
        roundbox(c,114,481,466,54,8,'#d7e1cd');txt(c,'模型已收敛。本人非常满意。',133,493,23,'#41594f','sans')
    elif scene in ['audit','revisions']:
        idx=7 if scene=='audit' else max(0,min(7,math.floor((t-.16)/.34)+1))
        txt(c,'权重修改记录',106,137,42,'#314b4c','serif')
        txt(c,'REVISION HISTORY',110,196,17,'#66766c','mono')
        xx,yy=124,395;line(c,[(xx,258),(xx,yy),(773,yy)],'#7b8b81',2)
        pts=[]
        for j,w in enumerate(WEIGHTS[:idx+1]):
            pt=(xx+28+j*80,yy-(w-.08)*244);pts.append(pt)
            if len(pts)>1:line(c,pts[-2:],'#a35a73',4)
            dot(c,*pt,6,'#6c415d');txt(c,str(j),pt[0],yy+14,15,'#4f6158','mono','center')
        txt(c,f'w = {WEIGHTS[idx]:.2f}',113,457,37,'#894d69','mono')
        txt(c,f'{idx} / 7',732,467,23,'#53625a','mono','right')
        txt(c,'合盖被子默契度',114,513,20,'#5b675e','sans')
    else:
        w=WEIGHTS[0];lst=ranking(w);txt(c,'S = (1 − w) B + w K',103,132,37,'#2d4849','en')
        txt(c,'B = 0.6 T + 0.4 W',106,193,24,'#556a63','mono')
        if scene=='weights':
            roundbox(c,94,257,647,83,10,'#e0cfd5');txt(c,'K',112,270,36,'#76435f','serif')
            txt(c,'合盖一床被子的默契度',160,270,30,'#543f4e','bold');txt(c,'SHARED BLANKET COMPATIBILITY',161,312,13,'#7f6271','mono')
            txt(c,'w = 0.08',108,367,46,'#8b516c','mono');line(c,[(118,450),(680,450)],'#9aa99a',7);dot(c,164,450,12,'#ac7187')
        else:
            txt(c,'T  温度适配',109,252,20,'#3f5d56','bold');txt(c,'W  起床同步',339,252,20,'#3f5d56','bold')
            for i,(a,b,val) in enumerate(lst):
                yy=302+i*36;txt(c,a+'  /  '+b,112,yy,17,'#394c4d','en')
                rect(c,305,yy+10,279,6,'#c1cbb8');rect(c,305,yy+10,279*val*ease((t+.3-i*.03)/.57),6,'#8b6989' if a=='GPT' and b=='Claude' else '#5b8d80')
                txt(c,f'{val:.3f}',668,yy-1,15,'#506456','mono','right')
    c.restore()
    if scene=='audit':puppet(c,'qgemini',1015,167,520,clock,mouths,act=.8)
    else:puppet(c,'qgpt',1015,148+(1-expand)*170,558,clock,mouths,act=.78 if scene!='revisions' else 1.1)
def flashpaper(c,t,accent):
    paper(c)
    for j in range(34):
        a=j*2*PI/34+.024*math.sin(j*11);x=640+math.cos(a)*690;y=335+math.sin(a)*400
        line(c,[(x,y),(x+math.cos(a)*(180+25*math.sin(j)),y+math.sin(a)*146)],accent,1.5+int(j%3),.48)
def fan(c,x,y,rad,t):
    c.save();c.translate(x,y);c.scale(1,.56);dot(c,0,0,rad+2,'#69596c');dot(c,0,0,rad,'#b3b7b4')
    c.rotate(6*t*t+38*t)
    for i in range(6):
        c.rotate(PI/3);c.move_to(1,-1);c.curve_to(rad*.15,-rad*.77,rad*.66,-rad*.9,rad*.79,-rad*.48);c.curve_to(rad*.81,-rad*.12,rad*.26,0,1,2);c.close_path();paint(c,'#514e65');c.fill()
    dot(c,0,0,rad*.17,'#d1c4ad');c.restore()
