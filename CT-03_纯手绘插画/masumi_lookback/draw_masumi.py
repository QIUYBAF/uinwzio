#!/usr/bin/env python3
"""《雪中回眸》· 真栖。可编辑的 SVG 插画，用 Python 标准库绘制。
运行 python 雪中回眸-真栖.py 生成带落款的同名 SVG。
运行 python 雪中回眸-真栖.py --replay 生成可播放、暂停及拖动进度的离线 HTML。
No external assets or third-party modules are needed.
The SVG uses a 1024 by 1280 drawing field. Portrait landmarks are in reference-frame
coordinates, translated once at the character layer. All artwork is editable vector geometry.
"""
from math import sin, cos, pi, sqrt, hypot
from pathlib import Path
from random import Random
from html import escape
from contextlib import contextmanager
import sys

out = []
def put(s):
    out.append(s)

def fmt(v):
    if isinstance(v, float):
        return f'{v:.2f}'.rstrip('0').rstrip('.') or '0'
    return str(v)

def attrs(**kw):
    return ' '.join(f'{k.replace("_","-")}="{escape(fmt(v),quote=True)}"' for k,v in kw.items() if v is not None)

def path(d, fill='none', stroke=None, width=None, **kw):
    put('<path '+attrs(d=d, fill=fill, stroke=stroke, stroke_width=width, **kw)+'/>')

def line(d, c, w, op=None, **kw):
    path(d,'none',c,w,opacity=op,**kw)

def shape(d, c, edge=None, w=None, **kw):
    path(d,c,edge,w,**kw)

def rect(x,y,w,h,c,**kw):
    put('<rect '+attrs(x=x,y=y,width=w,height=h,fill=c,**kw)+'/>' )

def ellipse(x,y,rx,ry,fill, **kw):
    put('<ellipse '+attrs(cx=x,cy=y,rx=rx,ry=ry,fill=fill,**kw)+'/>' )

def dot(x,y,r,c,**kw):
    put('<circle '+attrs(cx=x,cy=y,r=r,fill=c,**kw)+'/>' )

@contextmanager
def group(**kw):
    put('<g '+attrs(**kw)+'>')
    yield
    put('</g>')

@contextmanager
def layer(i, name, **kw):
    put(f'<g id="{i}" inkscape:groupmode="layer" inkscape:label="{escape(name)}" '+attrs(**kw)+'>')
    yield
    put('</g>')

def url(i):
    return f'url(#{i})'

def clip(i,d):
    put(f'<clipPath id="{i}"><path d="{d}"/></clipPath>')

def use(i,x=0,y=0,scale=1,angle=0,**kw):
    put('<use '+attrs(**{'xlink:href':'#'+i},transform=f'translate({fmt(x)} {fmt(y)}) rotate({fmt(angle)}) scale({fmt(scale)})',**kw)+'/>')

def grad(i, stops, coords=(0,0,1,1)):
    x1,y1,x2,y2 = coords
    put(f'<linearGradient id="{i}" x1="{x1*100:g}%" y1="{y1*100:g}%" x2="{x2*100:g}%" y2="{y2*100:g}%">')
    for row in stops:
        t,c,*a=row
        put('<stop '+attrs(offset=f'{t*100:g}%',stop_color=c,stop_opacity=a[0] if a else None)+'/>')
    put('</linearGradient>')

def radial(i,stops,cx=.5,cy=.5,r=.5):
    put(f'<radialGradient id="{i}" cx="{cx*100:g}%" cy="{cy*100:g}%" r="{r*100:g}%">')
    for row in stops:
        t,c,*a=row
        put('<stop '+attrs(offset=f'{t*100:g}%',stop_color=c,stop_opacity=a[0] if a else None)+'/>')
    put('</radialGradient>')

def filter_blur(i,std):
    put(f'<filter id="{i}" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="{std}"/></filter>')

# The major cloth silhouettes also serve as shared clipping paths. The decorative
# print and its lighting are separate, so it is possible to recolour the furisode.
# The same seam describes both the folded collar and the top of the near sleeve.
# A little backing under the seam prevents the lining or scenery bleeding through.
shoulder_seam=('M950.8 842.2 C977.3 832 1013 806.1 1059.4 794.5 '
               'C1106.2 778.8 1151.7 780.1 1186.5 810.2 '
               'C1210.5 831.4 1227.6 887.1 1249.4 948.3')
robe=('M950 831 C987 790 1060 727 1101 728 Q1147 722 1187 779 '
      'C1238 833 1280 928 1293 975 Q1311 1020 1319 1077 L1321 1112 '
      'Q1314 1164 1286 1202 L1365 1448 L955 1467 Q957 1370 971 1286 '
      'C970 1189 963 1110 951 1045 Q942 948 950 831Z')
sleeve=(shoulder_seam+' C1270.3 1004.8 1292.4 1068.5 1319.0 1123.4 '
        'C1327.5 1140.9 1338.8 1154.2 1340.3 1168.0 Q1342.5 1182.3 1331.4 1191.7 '
        'Q1326.5 1196.2 1316.3 1203.4 Q1343.4 1191.4 1356.5 1200.6 '
        'C1377.8 1212.6 1387.4 1250.3 1411 1277.0 Q1432 1302 1434 1321 '
        'C1440 1374 1426 1434 1427 1488 L1100 1488 '
        'C1092.8 1432 1091.3 1388 1093.8 1329 Q1094.4 1285.0 1088.9 1239.4 '
        'C1085.7 1200.1 1073.6 1151.6 1068.9 1095.6 Q1062.9 1048.5 1062.3 990.3 '
        'C1061.8 957 1064.6 916 1062.6 881.3 Q1059.8 834.4 1051.6 811.8 '
        'Q1000.2 835.6 964.4 850.9Z')
collar=('M911.4 778.4 C949.2 759.8 1003.8 738.3 1044.5 728.9 '
        'Q1092.5 713.3 1128.0 729.5 C1184.9 749.6 1248.7 858.7 1283.2 945 '
        'Q1290.7 966.1 1291.2 976.3 L1263.0 990.5 Q1252.3 961.5 1244.4 939.5 '
        'C1225.1 885.0 1208.3 832.8 1183.7 812.8 C1149.0 783.3 1105.4 782.0 1060.8 797.2 '
        'C1015.4 809.3 978.5 834.8 951.5 845.0 Q930.8 812.5 911.4 778.4Z')
obi='M965 956 C1062 1000 1202 1015 1287 980 Q1305 1009 1317 1054 L1320 1192 Q1200 1239 1010 1209 L966 1160 Z'
obi_tail='M975 1154 Q1003 1169 1033 1165 L1094 1179 Q1102 1232 1090 1318 L1085 1396 Q1062 1405 1015 1400 Q1014 1414 1011 1421 Q980 1430 945 1426 L944 1423 Q952 1371 961 1312 Z'
bow_low='M901 972 C929 983 956 1021 974 1055 Q980 1101 989 1150 L1009 1192 Q1007 1157 1026 1165 Q1034 1168 1032 1179 L1027 1237 Q1009 1252 953 1252 L934 1249 Q914 1228 896 1174 C876 1128 861 1077 872 1028 Z'
bow_left=('M895.6 1002.0 C908.3 973.1 923.4 932.6 922.1 895.9 '
          'C921.6 861.6 903.3 828.2 881.0 814.3 Q867.1 829.5 859.1 849.6 '
          'C843.4 891.0 820.9 944.1 818.9 976 Q818 1008.1 831.2 1042.3 '
          'C839.8 1068.7 852.6 1098.7 868.0 1117.3 Q873.1 1095.6 887.2 1067.4 '
          'Q889.0 1038.0 895.6 1013.0Z')
bow_right='M898 988 C912 954 927 921 946 899 C964 877 976 834 992 813 Q1000 803 1005 809 C1015 847 1027 906 1034 948 Q1024 969 1011 986 Q1020 1016 1027 1050 Q1029 1071 1017 1090 Q997 1117 970 1147 Q962 1154 955 1148 C933 1126 912 1095 898 1069 L886 1027 Z'
neck='M1049 570 Q1068 584 1090 614 L1172 671 Q1153 686 1147 704 L1139 747 Q1126 765 1096 765 Q1062 747 1034 743 C1046 721 1044 694 1046 670 Q1049 633 1044 614 L1033 592 Z'
# The jaw and outer ear share one skin contour. The earlobe blends straight
# into the cheek at the tragus; there is no second outline across the joint.
face=('M1104 376 Q1161 351 1247 386 C1295 414 1314 464 1304 519 '
      'C1300 546 1285 578 1279 599 C1276 614 1272 632 1266 643 '
      'C1263 651 1260 656 1254 661 C1246 668 1232 675 1221 681 '
      'C1208 688 1196 695 1189 697.8 C1182 700.6 1176.3 701 1168 698.1 '
      'C1156 694.5 1143 687.8 1130 679.1 C1111 667.7 1096 657.9 1080 646.3 '
      'C1068 637.3 1058.3 628.7 1053 618 C1049.2 611.5 1047.5 604.3 1046 598.6 '
      'Q1045.2 594.4 1042.9 594.4 C1037.8 595.2 1033 603.9 1026.8 603.5 '
      'C1018 603 1008.4 586.5 1003.1 574.6 C997.1 561 996 548.5 999 537 '
      'C1001.8 526.1 1012.9 514.2 1020.8 511.5 Q1028.1 509.6 1036.8 519.7 '
      'Q1042.1 525.6 1044.1 530.8 Q1042.5 520.6 1050.9 518.6 L1061 513Z')
hair_front=('M1034 326 C1060 300 1112 289 1146 294 C1202 295 1251 313 1283 344 '
      'Q1323 385 1338 444 C1350 490 1354 565 1362 631 Q1354 625 1346 615 L1349 631 '
      'Q1331 625 1316 617 L1301 609 Q1303 587 1301 568 Q1297 591 1283 602 '
      'Q1284 581 1290 555 Q1292 538 1290 529 Q1299 516 1297 495 L1292 474 '
      'C1292 487 1285 512 1277 524 L1275 524 Q1278 495 1276 466 '
      'Q1273 497 1268 507 Q1264 513 1262 518 L1247 517 Q1248 493 1247 464 '
      'Q1242 493 1235 513 Q1220 511 1202 512 L1201 463 '
      'Q1197 496 1192 510 Q1189 503 1188 471 Q1185 491 1178 503 '
      'Q1169 490 1167 466 Q1165 453 1164 442 Q1157 465 1151 491 Q1148 505 1147 506 '
      'Q1141 499 1140 478 Q1139 465 1139 450 Q1126 481 1118 512 '
      'L1117 520 Q1116 538 1117 563 Q1117 589 1119 602 Q1110 595 1104 566 '
      'L1104 596 Q1090 594 1074 583 L1066 582 Q1061 573 1058 547 '
      'L1055.6 575.8 Q1049.3 565.7 1049.6 550.0 Q1049.7 533.7 1050.4 526.4 '
      'Q1047 524.8 1043.2 525.0 Q1042.1 528.7 1044.9 534.6 Q1042.2 533.2 1038.8 527.0 '
      'Q1028.2 509.3 1021.7 511.3')
# The closing edge is buried in the chignon, so only the visible edge receives ink.
hair=hair_front+' Q1019.0 498.3 1022 482 Q1014 390 1034 326Z'
def definitions():
    put('<defs>')
    grad('sky',[(0,'#8faec7'),(.32,'#bbd6e2'),(.72,'#f3e9da'),(1,'#d9c5ae')],(0,0,.5,1))
    grad('snow',[(0,'#fff9ed'),(.32,'#fff9f4'),(.65,'#deebf0'),(1,'#a3bbce')],(.12,0,.35,1))
    grad('snowCool',[(0,'#dae8f1'),(.44,'#d2e1e8'),(1,'#93a7bc')],(.1,0,.35,1))
    grad('wall',[(0,'#3c3b47'),(.27,'#494955'),(.65,'#73615f'),(1,'#8b716b')],(0,0,0,1))
    grad('roof',[(0,'#aebcc7'),(.28,'#788597'),(.84,'#475366'),(1,'#586070')],(.23,0,.49,1))
    grad('beam',[(0,'#ca7f5e'),(.17,'#b96147'),(.47,'#a64c38'),(.88,'#974334'),(1,'#783a34')],(0,0,.06,1))
    grad('pillar',[(0,'#87423d'),(.19,'#ad503a'),(.48,'#c06947'),(.66,'#c36a47'),(.85,'#ac543d'),(1,'#81413d')],(0,.2,1,.32))
    grad('shide',[(0,'#fffaec'),(.42,'#e6e6df'),(.73,'#dddfe1'),(1,'#b9c4c9')],(.25,0,.74,1))
    grad('rope',[(0,'#e0b797'),(.31,'#ae8a71'),(.64,'#927460'),(1,'#6e5c52')],(.13,0,.36,1))
    radial('lamp',[(0,'#fff1b6'),(.54,'#ffe3a0'),(.86,'#ebc87d'),(1,'#ab8d63')],.43,.41,.67)
    radial('lamplight',[(0,'#ffc875',.33),(.48,'#ffcd83',.13),(1,'#ffd19e',0)])
    radial('daylight',[(0,'#fff6da',.48),(.6,'#ffe2bb',.11),(1,'#ffd6a5',0)])
    grad('skin',[(0,'#e1a780'),(.21,'#ffdfbd'),(.39,'#fff7e5'),(.69,'#fffdf1'),(.92,'#fff9ed'),(1,'#f4d5be')],(.04,.61,.99,.4))
    grad('neck',[(0,'#b27b65'),(.32,'#d8a681'),(.62,'#dfad86'),(.85,'#edc6b6'),(1,'#ab6371')],(.22,.1,.94,.87))
    grad('jawCast',[(0,'#986d66',.20),(.4,'#94676a',.51),(.76,'#93626b',.78),(1,'#a66b73',.74)],(.04,.16,.90,.81))
    radial('cheek',[(0,'#f49f9e',.55),(.33,'#f8aaa7',.40),(.68,'#f8b1ad',.17),(1,'#f9bab1',0)])
    radial('cheekLight',[(0,'#ffaa9e',.36),(.5,'#f4b0a2',.15),(1,'#efb7a4',0)])
    radial('capSheen',[(0,'#f4d3b5',.30),(.48,'#e7bda1',.16),(1,'#dbb59e',0)],.54,.45,.52)
    grad('sclera',[(0,'#fbfaf7',.98),(.46,'#fdfcfc',.96),(.70,'#fdfbfa',.86),(1,'#fffaf1',0)],(.48,0,.54,1))
    radial('scleraWash',[(0,'#fcfbfe',.97),(.56,'#fcfbfd',.85),(.82,'#fffcf6',.43),(1,'#fff9ee',0)])
    grad('petalLustre',[(0,'#ffe9ac',.07),(.35,'#fff0be',.54),(.79,'#fff0c4',.73),(1,'#fff2cf',.12)],(.12,.8,.9,.18))
    grad('petalFold',[(0,'#ba7e34',.6),(.41,'#edb34f',.17),(1,'#ffdd83',0)],(.1,.86,.85,.14))
    grad('ear',[(0,'#d7a17f'),(.45,'#dfab85'),(.78,'#e1ad89'),(1,'#e4af90')],(0,.2,1,.55))
    grad('earInside',[(0,'#bc896b'),(.56,'#b98367'),(1,'#c48d6e')],(.2,0,.85,.78))
    grad('hair',[(0,'#8c6b59'),(.18,'#9c7c67'),(.42,'#a4846f'),(.72,'#a3836e'),(.90,'#9b7b66'),(1,'#8d6f5c')],(.12,1,.77,-.04))
    grad('hairSide',[(0,'#59463f'),(.25,'#755c50'),(.55,'#947562'),(.87,'#aa8873'),(1,'#b59780')],(0,.85,1,.1))
    grad('hairShade',[(0,'#716052'),(.42,'#483f3a'),(1,'#302e31')],(.24,0,.69,1))
    grad('bun',[(0,'#725a50'),(.24,'#574a43'),(.6,'#493e3a'),(1,'#382f32')],(.16,0,.9,1))
    grad('hairGlow',[(0,'#d1aa91',.14),(.27,'#eccab0',.77),(.64,'#f5d8bd',.9),(1,'#c9a188',.18)],(0,.75,1,.17))
    grad('iris',[(0,'#423936'),(.36,'#544c49'),(.65,'#635e5a'),(.84,'#878581'),(1,'#999a93')],(.46,0,.53,1))
    grad('lip',[(0,'#a34c50'),(.34,'#df7778'),(.72,'#f19190'),(1,'#f5aaa3')],(0,0,.05,1))
    grad('robe',[(0,'#a84747'),(.22,'#bf5750'),(.48,'#ea7d63'),(.76,'#f8a17b'),(1,'#ffb88c')],(.12,.71,.91,.36))
    grad('sleeve',[(0,'#f7a17b'),(.47,'#ffb087'),(.85,'#ffb48c'),(1,'#ffb68c')],(.05,.83,.9,.16))
    grad('collar',[(0,'#b76350'),(.34,'#d98468'),(.53,'#ffa981'),(.76,'#ffb38b'),(1,'#ffba91')],(.04,.69,.90,.29))
    grad('ivoryFlower',[(0,'#fffaf0'),(.48,'#f9eddf'),(.78,'#e2dce2'),(1,'#c6c4d1')],(.82,.10,.17,.94))
    grad('blushFlower',[(0,'#ffd5bd'),(.45,'#f8ae9e'),(1,'#d87d7c')],(.83,0,.12,.95))
    grad('redFlower',[(0,'#b85560'),(.45,'#b24851'),(1,'#8c3e4f')],(.85,0,.06,.9))
    grad('orangeFlower',[(0,'#ffd09c'),(.47,'#f8a067'),(1,'#df7651')],(1,0,.1,1))
    grad('obi',[(0,'#897144'),(.2,'#b99c61'),(.53,'#cfad6e'),(.82,'#dfbd82'),(1,'#eed9ae')],(.01,.73,.99,.12))
    grad('bow',[(0,'#a78050'),(.17,'#bb9561'),(.48,'#c9a371'),(.76,'#d6b27d'),(1,'#e3c38d')],(.10,.74,.92,.19))
    grad('bowShade',[(0,'#936a42'),(.48,'#b88a55'),(1,'#dfbb83')],(.19,.15,.85,.95))
    grad('teal',[(0,'#3d5759'),(.35,'#506b68'),(.68,'#679084'),(1,'#83ab95')],(.15,.75,.79,.2))
    grad('gold',[(0,'#ba8550'),(.29,'#e1b66a'),(.53,'#fff0b4'),(.74,'#e5ba78'),(1,'#ba8650')],(0,0,1,.25))
    grad('camGold',[(0,'#e5a04c'),(.36,'#f2b84e'),(.72,'#ffd570'),(1,'#ffe6a0')],(.06,.9,.85,.09))
    grad('camRed',[(0,'#9c4646'),(.37,'#bf564d'),(.79,'#de7861'),(1,'#ed9871')],(.04,.93,.84,.08))
    grad('chryOrange',[(0,'#c76b42'),(.48,'#e9894c'),(1,'#ffd18a')],(.04,.9,.9,.09))
    grad('velvet',[(0,'#6e3d69'),(.5,'#a05085'),(1,'#d47da5')],(0,.9,.8,.15))
    radial('berry',[(0,'#ffd9bc'),(.28,'#e9897c'),(.58,'#c4545b'),(1,'#8e404d')],.30,.24,.83)
    for i,d in [('faceCut',face),('neckCut',neck),('hairCut',hair),('robeCut',robe),('sleeveCut',sleeve),('collarCut',collar),('obiCut',obi),('tailCut',obi_tail),('bowLowCut',bow_low),('bowLeftCut',bow_left),('bowRightCut',bow_right)]:
        clip(i,d)
    for i,s in [('farBlur',3.2),('midBlur',1.85),('gateBlur',1.18),('nearBlur',4),('sparkBlur',1.6),('feather',1.65),('gouache',.68)]:
        filter_blur(i,s)
    # Fine woven silk. Slightly different warp and weft spacing avoids a square mesh.
    put('<pattern id="silk" width="5.3" height="4.4" patternUnits="userSpaceOnUse" patternTransform="rotate(-9)">')
    line('M0 .6 H5.3','#fff3d0',.42,.53); line('M1.1 0 V4.4','#692f35',.38,.42)
    put('</pattern>')
    # A continuous hemp-leaf lattice. Every hexagon is split into six diamonds.
    r=11.5
    half=r*sqrt(3)/2
    put(f'<pattern id="brocade" width="{2*half:.5f}" height="{3*r:.5f}" patternUnits="userSpaceOnUse" patternTransform="rotate(-12)">')
    for row in range(-1,4):
        yy=row*r*1.5
        for col in range(-1,3):
            xx=col*2*half+(row%2)*half
            pts=[(xx+r*cos(-pi/2+i*pi/3),yy+r*sin(-pi/2+i*pi/3)) for i in range(6)]
            line('M'+' L'.join(xy(q) for q in pts)+'Z','#fae0a1',.39,.76)
            for i,q in enumerate(pts):
                n=pts[(i+1)%6]
                centre=((xx+q[0]+n[0])/3,(yy+q[1]+n[1])/3)
                line('M'+xy((xx,yy))+' L'+xy(q),'#ffebba',.42,.88)
                line('M'+xy(q)+' L'+xy(centre)+' L'+xy(n)+' M'+xy(centre)+' L'+xy((xx,yy)),'#fff1c2',.35,.86)
    put('</pattern>')
    put('</defs>')

def winter_branch(x,y,size,angle,depth,rng,color,ice):
    endx=x+size*cos(angle); endy=y+size*sin(angle)
    bend=rng.uniform(-.13,.13)*size
    cx=(x+endx)/2+sin(angle)*bend
    cy=(y+endy)/2-cos(angle)*bend
    w=size*(.047 if depth<3 else .062)
    line(f'M{x:.2f} {y:.2f} Q{cx:.2f} {cy:.2f} {endx:.2f} {endy:.2f}',color,max(.58,w))
    if depth>0 and rng.random()<.69:
        line(f'M{x+size*.048:.2f} {y-1:.2f} Q{cx:.2f} {cy-w*.57:.2f} {endx:.2f} {endy-w*.35:.2f}',ice,max(.65,w*.48),.82)
    if depth:
        for side in [-1,1]:
            winter_branch(endx,endy,size*rng.uniform(.56,.75),angle+side*rng.uniform(.17,.64),depth-1,rng,color,ice)
        if depth>2:
            winter_branch(cx,cy,size*rng.uniform(.38,.56),angle+rng.choice([-1,1])*.8,depth-2,rng,color,ice)
    elif rng.random()<.19:
        ellipse(endx,endy,2.2,1.6,ice,opacity=.74)

def background():
    r=Random(117)
    with layer('winter-distance','01 · 冬空 / winter garden'):
        rect(0,0,1024,1280,url('sky'))
        ellipse(856,142,460,260,url('daylight'))
        with group(filter=url('farBlur')):
            for i in range(14):
                x=r.uniform(-160,1050); y=r.uniform(-25,310)
                shape(f'M{x:.1f} {y:.1f} q49 -22 99 -15 t95 1 q-37 7 -97 9z','#fff8f2',opacity=r.uniform(.12,.33))
            for x,y,size,angle in [(-70,375,156,-1.34),(189,247,145,-1.45),(764,304,155,-1.74),(1100,320,176,-2.13),(960,263,137,-1.78),(94,275,128,-1.41)]:
                winter_branch(x,y,size,angle,4,r,'#9aa8ac','#e7eef0')
            shape('M-80 658 Q122 492 298 579 T621 571 Q835 485 1110 495 L1110 1300 H-80Z','#c2ced3')
            shape('M-80 734 Q146 544 351 641 T669 595 Q892 510 1090 541 L1120 1300 H-80Z','#a6b7bf')
        with group(filter=url('midBlur'),opacity=.78):
            winter_branch(-87,292,148,-.91,4,r,'#777e81','#f7f4ee')
            winter_branch(1086,216,141,-2.48,4,r,'#817c7a','#fff6e9')
    with layer('haiden','02 · 拝殿 / shrine in the snow',filter=url('midBlur')):
        # Rear timber pavilion has a shallow curve along its eaves.
        shape('M-77 537 Q378 470 1018 451 L1094 1246 L-65 1255Z',url('wall'))
        for i in range(104):
            x=-72+i*11.4
            shape(f'M{x:.1f} 501 l{r.uniform(2,5):.1f} -1 8 738 -5 0z',r.choice(['#4e464b','#93807a','#9d8373','#3c444e']),opacity=r.uniform(.10,.22))
        shape('M-64 500 Q475 507 1073 448 L1072 515 Q510 575 -64 562Z','#353945')
        # Pairs of timber doors and slender kumiko screens.
        for x,y,w in [(-72,589,151),(92,590,110),(218,580,164),(408,575,156),(588,558,144),(747,536,150),(915,527,125)]:
            with group(transform=f'translate({x} {y}) skewY(-2)'):
                rect(0,0,w,468,'#6c5958')
                rect(5,6,w-10,449,'#4f4a4d')
                rect(10,12,w-20,222,'#403e40')
                for j in range(1,10):
                    rect(10,j*21,w-20,3.3,'#524a48')
                    rect(10,j*21+2.6,w-20,1,'#6b5d59')
                for j in range(1,5):
                    rect(j*(w-12)/5+4,9,3.3,224,'#5b504e')
                rect(2,234,w-3,13,'#795f56')
                rect(4,249,w-8,191,'#615454')
                for j in range(1,5):
                    rect(j*(w-8)/5,253,2.1,183,'#504d51')
                rect(w-7,2,7,461,'#8c7366')
        shape('M-45 746 Q440 760 1081 699 L1084 717 Q405 781 -46 767Z','#52494a')
        shape('M-79 1040 Q431 1067 1092 1001 L1094 1040 Q483 1117 -79 1080Z','#655757')
        shape('M-65 1082 Q451 1110 1089 1044 L1094 1061 Q454 1132 -64 1097Z','#9e8b80')
        # Snow traces along the veranda, with cool undersides.
        shape('M-70 1071 Q12 1065 61 1077 Q92 1085 151 1082 L193 1084 Q169 1094 101 1096 Q41 1097 -70 1088Z',url('snowCool'))
        shape('M845 1072 Q884 1057 936 1055 Q984 1047 1036 1047 L1051 1056 Q955 1060 898 1074Z',url('snow'))
        shape('M-70 1228 Q227 1152 487 1192 T1070 1157 L1096 1307 H-70Z',url('snowCool'))
        shape('M-52 1248 Q184 1187 363 1215 T710 1231 Q902 1225 1056 1180 L1075 1320 H-52Z','#dce3e3')
        # Deep shadow immediately beneath the eaves.
        shape('M-86 356 Q405 393 1057 318 L1093 395 Q654 503 -76 473Z','#3c424d')
        for i in range(56):
            x=-96+22*i
            y=410-60*((x-370)/720)**2
            shape(f'M{x:.1f} {y:.1f} l11 1 3 32 -9 3Z','#514d51')
            ellipse(x+9,y+28,5.8,3.6,'#846e65',opacity=.57)
        roof='M-110 275 Q160 350 450 331 Q783 323 1070 234 L1106 344 Q767 438 429 443 Q139 448 -90 400 Z'
        shape(roof,url('roof'))
        put('<defs>');clip('roofCut',roof);put('</defs>')
        with group(clip_path=url('roofCut')):
            for i in range(79):
                x=-135+i*17
                line(f'M{x:.1f} 238 q-4 87 -38 225','#b8c8ce',2.2,.44)
                line(f'M{x+2:.1f} 238 q-3 87 -38 225','#344759',1.27,.33)
        shape('M-100 265 C154 325 346 324 532 315 Q828 297 1070 227 L1100 273 Q853 355 534 369 Q209 387 -99 317Z',url('snow'))
        shape('M-91 306 C114 350 279 367 426 357 C709 361 929 304 1091 260 L1094 271 Q810 359 540 370 Q187 389 -92 319Z','#bad1dc',opacity=.82)
        shape('M-100 265 Q101 309 270 312 Q476 321 642 300 Q479 332 248 323 Q49 318 -93 278Z','#fffbef',opacity=.79)
        shape('M-89 391 Q116 437 421 431 Q800 423 1093 329 L1095 346 Q780 451 419 450 Q124 454 -88 411Z','#635e62')
        line('M-67 393 Q169 439 427 427 Q799 416 1071 331','#c0cbd0',3.5,.84)
        # A second gate further down the approach.
        for x,lean in [(107,-23),(858,21)]:
            with group(transform=f'translate({x} 0)'):
                shape(f'M-28 174 L28 172 {30+lean} 1302 {lean-36} 1302Z','#a05e50')
                shape(f'M-17 204 L10 200 {lean+8} 1291 {lean-18} 1291Z','#b7755d')
                line(f'M14 263 L{lean+18} 1290','#d69470',2,.42)
        shape('M-38 195 Q440 264 1029 185 L1035 235 Q523 313 -41 250Z','#985649')
        shape('M-41 190 Q390 248 1029 179 L1035 197 Q475 265 -40 206Z','#e9e6db')
        shape('M47 275 Q491 310 953 241 L951 265 Q504 336 47 302Z','#87524a')
        shape('M66 269 Q471 306 929 243 L928 253 Q499 317 63 282Z','#d8e1e3')
        # Snow-capped stone lanterns sit further back on the approach.
        for x,y,s in [(151,900,.84),(879,901,.62)]:
            with group(transform=f'translate({x} {y}) scale({s})'):
                shape('M-9 1 Q-15 -14 -2 -22 Q4 -24 8 -13 L10 -1Z','#8f887a')
                shape('M-13 -9 Q-11 -25 -2 -25 Q8 -27 13 -9Z',url('snow'))
                shape('M-12 1 Q-4 -5 12 0 L13 10 H-12Z','#b8a57a')
                shape('M-30 32 Q-16 20 -11 9 L12 9 Q20 24 33 31 L36 39 H-36Z','#969a95')
                shape('M-37 32 Q-17 19 -11 7 Q-2 2 11 7 Q21 23 34 28 Q47 35 32 39 Q18 36 3 37 Q-18 42 -36 40Z',url('snow'))
                shape('M-22 42 H23 L19 87 H-21Z','#797b79')
                rect(-13,48,24,23,'#a99b86');rect(-2,47,3,27,'#666d70')
                shape('M-27 84 Q-5 79 24 82 Q32 87 30 92 L21 98 Q8 103 8 116 Q7 130 12 143 L13 186 Q11 205 17 216 L25 225 L26 234 L-30 236 L-29 228 Q-15 213 -13 198 L-13 150 Q-9 133 -11 117 Q-11 105 -21 99 L-29 94Z','#898b86')
                shape('M-19 99 Q-8 105 -8 117 Q-7 141 -10 152 L-9 194 Q-12 216 -19 224 L-12 223 Q-6 206 -5 187 L-6 142 Q-2 109 -10 101Z','#b3b4a8',opacity=.82)
                shape('M-30 229 Q-2 225 29 225 L31 238 Q39 240 39 245 L-39 250 Q-42 243 -32 240Z','#747b78')
                shape('M-40 240 Q-30 234 -24 235 Q-15 231 -3 233 Q13 229 24 231 Q38 231 40 238 Q23 239 15 241 Q-9 239 -20 244 Q-31 245 -40 244Z',url('snowCool'))
                shape('M-40 248 Q-12 246 39 242 L46 254 L-46 259Z','#888b84')
                line('M-13 103 Q-8 111 -9 121 M-16 214 Q-14 218 -22 224','#d3d5c8',1.8,.58)

def paper_lantern(x,y,s,tilt):
    with group(transform=f'translate({x} {y}) rotate({tilt}) scale({s})'):
        line('M0 -78 V-44 M-7 -38 Q0 -57 7 -38','#787064',2.6)
        ellipse(0,5,83,89,url('lamplight'))
        shape('M-31 -26 Q-28 -36 -14 -39 Q0 -42 17 -38 Q32 -34 34 -23 Q40 1 33 27 Q30 38 17 41 Q-1 45 -18 40 Q-30 39 -33 28 Q-39 1 -31 -26Z',url('lamp'),'#9d855f',1.3)
        for h in [-26,-17,-8,2,12,22,30]:
            breadth=33-(abs(h)/29)**2*3
            line(f'M{-breadth} {h} Q0 {h+6} {breadth} {h-1}','#bd9c66',.9,.60)
        for xx in [-23,-11,12,23]:
            line(f'M{xx*.62} -35 Q{xx*1.45} 2 {xx*.67} 39','#fff0ba',.75,.46)
        shape('M-17 -39 Q1 -43 18 -38 L18 -34 Q1 -38 -17 -35Z','#877863')
        shape('M-17 38 Q-2 42 17 37 L15 42 Q0 47 -16 43Z','#8a7765')
        line('M-8 -29 Q-14 0 -9 25','#fff5c7',3,.51)

def beam_wood(d,ident,orientation,area,seed,amount=60,start_fill=None):
    shape(d,start_fill or url('pillar' if orientation=='vertical' else 'beam'))
    put('<defs>');clip(ident,d);put('</defs>')
    x0,y0,w,h=area; rr=Random(seed)
    with group(clip_path=url(ident)):
        for i in range(amount):
            x=x0+rr.random()*w; y=y0+rr.random()*h
            col=rr.choice(['#612f35','#844339','#f7b37f','#ffd3a1'])
            if orientation=='vertical':
                length=rr.uniform(26,360)
                dd=f'M{x:.1f} {y:.1f} q-1.2 {length*.31:.1f} 1.7 {length*.62:.1f} t.4 {length*.38:.1f}'
            else:
                length=rr.uniform(40,300)
                dd=f'M{x:.1f} {y:.1f} q{length*.42:.1f} 3.2 {length*.68:.1f} 2.6 t{length*.32:.1f} -1.7'
            line(dd,col,rr.uniform(.55,1.6),rr.uniform(.075,.21))


def smooth_points(points, initial='M'):
    """Open Catmull-Rom interpolation, returned as cubic Béziers."""
    if len(points)<2:
        return initial+xy(points[0])
    result=initial+xy(points[0])
    for i,(b,c) in enumerate(zip(points,points[1:])):
        a=points[max(i-1,0)]
        d=points[min(i+2,len(points)-1)]
        c1=(b[0]+(c[0]-a[0])/6,b[1]+(c[1]-a[1])/6)
        c2=(c[0]-(d[0]-b[0])/6,c[1]-(d[1]-b[1])/6)
        result+=' C'+xy(c1)+' '+xy(c2)+' '+xy(c)
    return result

def snow_mantle():
    r=Random(19)
    upper=[];edge=[];shadow=[];mid=[]
    for i in range(125):
        x=-85+i*10
        base=91.6-.000181*(x-337)**2
        wind=1.15*sin(x*.026)+1.3*sin(x*.053)+r.uniform(-1.25,1.25)
        ridge=9.3*sin(x*.011)+4.0*sin(x*.034)+1.4*sin(x*.082)
        upper.append((x,base-46+ridge))
        edge.append((x,base+wind))
        shadow.append((x,base+4.5+1.7*sin(x*.071)+wind))
        mid.append((x,base-9+3.5*sin(x*.015)+wind*.75))
    shape(smooth_points(upper)+smooth_points(shadow[::-1],' L')+'Z','#a4bac8')
    shape(smooth_points(upper)+smooth_points(edge[::-1],' L')+'Z',url('snow'))
    shape(smooth_points(mid)+smooth_points(edge[::-1],' L')+'Z','#c7d9e0',opacity=.47)
    for start,end in [(4,13),(19,26),(32,38),(49,60),(68,76),(94,105),(112,120)]:
        upper2=[(x,y+1.7+r.uniform(-.5,.5)) for x,y in upper[start:end]]
        line(smooth_points(upper2),'#fffdf5',r.uniform(2.1,3.6),.83)
    for i in [15,22,47,60,73,95,106]:
        x,y=edge[i];w=r.uniform(5,12);h=r.uniform(3,7)
        shape(f'M{x-w:.2f} {y-1:.2f} q{w*.5:.2f} -2 {w:.2f} 0 l{w*.8:.2f} -.2 q{-w*.22:.2f} 3.1 {-w*.46:.2f} 3.1 q-.8 {h*.5:.2f} -2 {h*.42:.2f} q-1.4 -.3 -1.9 -2.4 q-3.1 1.3 -4.8 -1.6Z','#dae5e8')
    for j in range(53):
        i=r.randint(4,113);x,y=upper[i];length=r.uniform(3,22)
        yy=y+r.uniform(6,24)
        line(f'M{x:.2f} {yy:.2f} q{length*.4:.2f} -.9 {length:.2f} -1.1','#f5f4ed' if j%3 else '#aebfc9',r.uniform(.5,1.25),r.uniform(.16,.52))

def garden_and_ema():
    r=Random(674)
    with layer('winter-garden','冬庭と絵馬 / shrine garden details',filter=url('midBlur')):
        # Slender stand of wooden votive plaques in the shade of the side aisle.
        with group(opacity=.72):
            shape('M750 650 L753 647 L760 649 L761 913 L752 917Z','#665752')
            shape('M905 638 L910 635 L914 638 L917 898 L910 898Z','#6d5b56')
            shape('M742 652 Q822 649 925 632 L924 641 Q868 652 742 659Z','#8d7160')
            shape('M742 650 Q776 645 802 646 Q842 642 860 638 Q883 637 907 633 Q916 630 925 630 L925 635 Q837 653 742 655Z','#c6c9c2')
            for i in range(3):
                line(f'M748 {672+i*48} Q831 {671+i*48} 914 {654+i*48}','#927969',1.8)
            for row in range(2):
                for j in range(8):
                    x=754+j*21+r.uniform(-4,4)+(row%2)*9
                    y=678+row*48-.10*(x-750)+r.uniform(-4,8)
                    with group(transform=f'translate({x:.2f} {y:.2f}) rotate({r.uniform(-11,11):.2f}) scale({r.uniform(.64,.92):.2f})'):
                        col=r.choice(['#b28f74','#ba987c','#a98b78','#c0a085','#9f8070','#ba957b'])
                        line('M-5 2 Q-1 -23 1 -20 Q4 -18 .6 3','#b29a80',1.0)
                        shape('M-11 5 L-.5 -1.8 L12 4.8 L12 22 L-11 22Z','#715e56')
                        shape('M-12 4 L-.5 -2.8 L11 3.8 L11 20 L-12 20Z',col)
                        line('M-10 5 l9.7 -5.4 L9 4','#d7b99b',.95)
                        dot(-.4,2,1,'#806c5d')
                        if j%3:
                            line('M-7 15 Q-1 11 3 7 M-3 12 l5 .2 M-2 11 l-.6 -3.7','#87695c',.85,.88)
                            for a,b in [(4,7),(1,10),(-4,8.8),(-6.7,14.2)]:
                                dot(a,b,1.15,'#aa7c72')
        # Winter bed: bluish shadows in the bank around a nandina, weighted with snow.
        shape('M-47 1287 Q42 1242 117 1245 Q166 1236 209 1242 Q254 1244 310 1235 L366 1287Z','#bdccd1')
        shape('M-30 1292 Q23 1258 93 1261 Q132 1249 176 1254 Q204 1244 239 1248 L292 1289Z','#e8e9e3')
        for d,c,w in [
            ('M-6 1276 Q49 1215 69 1167 Q98 1113 127 1096','#766f68',3),('M6 1280 Q55 1220 81 1200 Q123 1169 161 1157','#83776c',2.6),
            ('M45 1222 Q47 1182 35 1159 Q22 1132 25 1100','#746e65',2.1),('M72 1166 Q81 1140 76 1101 Q72 1079 78 1056','#716c63',2.1),
            ('M99 1124 Q124 1106 150 1102 Q165 1099 177 1091','#81766a',1.8),('M114 1178 Q135 1154 135 1124','#82756a',1.6),
            ('M90 1195 Q115 1195 143 1182','#7c7168',1.7),('M64 1181 Q45 1158 44 1137','#83776b',1.45),
            ('M134 1168 Q166 1168 183 1161','#7d7064',1.28),('M70 1107 Q59 1082 51 1075','#807367',1.45)]:
            line(d,c,w)
        line('M4 1275 Q45 1228 64 1180 M93 1138 Q112 1112 132 1106 M113 1180 Q138 1161 153 1161','#d4cabc',1.35,.86)
        for x,y,s,a in [(33,1148,.62,-139),(36,1162,.72,-178),(53,1177,.59,-153),(45,1142,.64,-111),(77,1112,.60,-42),(77,1097,.7,-143),(73,1077,.55,-132),(76,1062,.47,-64),(99,1124,.63,-106),(107,1116,.63,-34),(124,1106,.47,-84),(138,1103,.62,-23),(153,1101,.49,20),(159,1098,.66,-24),(169,1093,.49,-62),(145,1181,.59,-5),(134,1186,.72,30),(135,1150,.49,-62),(134,1137,.59,-134),(136,1126,.46,-45),(151,1169,.57,20),(166,1165,.54,-10),(115,1177,.50,37),(56,1080,.47,-134),(29,1130,.47,-162)]:
            with group(transform=f'translate({x} {y}) rotate({a}) scale({s})'):
                shape('M-1 0 Q9 -10 18 -11 Q30 -14 40 -17 Q31 -7 23 -3 Q12 2 -1 0Z',r.choice(['#79867d','#707f77','#818c80','#8c8e7e','#927f72']))
                line('M0 -.4 Q16 -5 35 -14','#a4a694',.95,.82)
                if r.random()<.30:
                    shape('M2 -3 Q12 -14 21 -13 Q25 -14 30 -12 Q23 -8 17 -7 Q9 -6 2 -3Z','#dce3df')
        for x,y,n in [(122,1105,8),(144,1157,10),(54,1158,7),(87,1119,6),(164,1162,5)]:
            for i in range(n):
                bx=x+r.gauss(0,4.7);by=y+r.gauss(0,4.2);rr=r.uniform(2.1,3.2)
                line(f'M{x-2:.2f} {y-6:.2f} L{bx:.2f} {by:.2f}','#797363',.9)
                dot(bx,by,rr,r.choice(['#a86462','#ab6a61','#975e5c','#b9776a']))
                ellipse(bx-.6,by-rr*.45,rr*.58,rr*.33,'#dcc2a8',opacity=.8)
        # A low ridge of powder veils the stems at their base.
        shape('M-19 1282 Q19 1253 33 1259 Q62 1243 86 1248 Q110 1246 129 1254 Q169 1252 214 1265 Q155 1261 107 1266 Q47 1281 32 1289Z',url('snow'))

def torii():
    with layer('vermilion-gate','03 · 雪と朱の鳥居 / vermilion gate',filter=url('gateBlur')):
        pillar_l='M26 85 L101 95 Q88 511 58 898 L30 1325 L-65 1325 Q-22 870 1 523Z'
        pillar_r='M917 87 L1000 63 Q995 353 1023 670 L1069 1326 L974 1326 Q959 920 941 667Z'
        beam_wood(pillar_l,'gateLeft','vertical',(-49,-50,151,1390),67,165)
        beam_wood(pillar_r,'gateRight','vertical',(910,-65,143,1385),24,175)
        shape('M30 148 L43 156 Q17 685 -35 1290 L-52 1290 Q-4 724 30 148Z','#e9a178',opacity=.34)
        shape('M952 169 L971 157 Q971 643 1027 1281 L1002 1284 Q957 660 952 169Z','#eaa276',opacity=.33)
        shape('M-32 1284 L-20 1172 Q17 1181 37 1178 L31 1284Z','#65565b')
        shape('M970 1139 Q1016 1140 1052 1121 L1069 1284 L976 1292Z','#705f61')
        shape('M969 1136 Q995 1138 1018 1131 Q1040 1126 1056 1121 L1059 1130 Q1017 1146 970 1146Z',url('snowCool'))
        beam2='M-38 147 C247 185 665 181 1062 110 L1060 150 Q560 226 -37 187Z'
        beam_wood(beam2,'middleBeam','horizontal',(-70,104,1170,119),71,115)
        shape('M-30 147 Q530 201 1051 112 L1056 118 Q550 208 -32 154Z','#f6bb91',opacity=.87)
        shape('M-32 181 Q493 233 1057 145 L1059 154 Q560 231 -36 191Z','#813e3b')
        shape('M452 62 Q490 65 515 61 L511 190 Q476 195 447 188Z','#9e5548')
        shape('M458 66 L464 68 L460 184 L455 185Z','#d58b6b')
        shape('M-53 76 C240 114 648 144 1097 24 L1090 98 Q649 207 -56 135Z','#925045')
        mainbeam='M-60 32 C212 98 634 109 1090 -18 L1097 62 Q690 199 -61 103Z'
        beam_wood(mainbeam,'frontBeam','horizontal',(-118,-8,1280,170),9,261)
        line('M-50 106 Q602 198 1094 61','#7a403c',4,.70)
        snow_mantle()
        # Straw garland fastened beneath the upper beam.
        line('M-16 86 C254 205 675 219 1048 64','#765849',6,.73)
        line('M-16 83 C254 202 675 216 1048 61','#c8a579',4)
        line('M-16 81 C254 200 675 214 1048 59','#f1d2a3',1.3,.85)
        rng=Random(145)
        for i in range(39):
            t=(i+.7)/39;x=-16*(1-t)**3+3*254*(1-t)**2*t+3*675*(1-t)*t*t+1048*t**3
            y=83*(1-t)**3+3*202*(1-t)**2*t+3*216*(1-t)*t*t+61*t**3
            for k in range(rng.choice([1,1,2,3])):
                delta=rng.uniform(-6,7); lng=rng.uniform(23,100)
                line(f'M{x+delta:.1f} {y:.1f} q-1.7 {lng*.5:.1f} {-6+8*t:.1f} {lng:.1f}',rng.choice(['#ba966c','#d4ad7e','#bd946b']),rng.uniform(1.1,2.5),.77)
    with layer('lanterns','04 · 灯籠 / votive lanterns',filter=url('midBlur')):
        paper_lantern(158,494,.87,3);paper_lantern(851,444,.83,-3)

def strand_pos(t, offset=0):
    # Cubic centreline and unit normal of the long shimenawa.
    a=(49,223); b=(280,443); c=(717,530); d=(977,207)
    u=1-t
    x=u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c[0]+t**3*d[0]
    y=u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c[1]+t**3*d[1]
    dx=3*u*u*(b[0]-a[0])+6*u*t*(c[0]-b[0])+3*t*t*(d[0]-c[0])
    dy=3*u*u*(b[1]-a[1])+6*u*t*(c[1]-b[1])+3*t*t*(d[1]-c[1])
    mag=hypot(dx,dy)
    return (x-offset*dy/mag,y+offset*dx/mag)

def xy(point):
    return f'{point[0]:.2f} {point[1]:.2f}'

def cord_radius(t):
    return 7.3+10*sin(pi*t)**.8

def shide(x,y,s,rot):
    with group(transform=f'translate({x:.2f} {y:.2f}) rotate({rot}) scale({s})'):
        line('M0 -3 l-1 12','#ae997e',2.0)
        d='M0 2 L17 11 L4 30 L16 39 L2 60 L13 69 L-4 96 L-25 84 L-9 63 L-20 54 L-5 33 L-16 24Z'
        shape(d,url('shide'),'#b69f8d',.55)
        shape('M-16 24 L0 2 L3 15 L-6 28 L-5 33Z','#fff9ea')
        shape('M4 30 L16 39 L2 60 L-7 54Z','#bcc8ce',opacity=.51)
        shape('M-9 63 L2 60 L13 69 L-4 96 L-9 87 L1 71Z','#eef0e9')
        line('M-19 54 L2 60 M-15 24 L4 30 M-9 63 L12 69','#b9b9b2',.74,.75)

def tassel(x,y,s,rot,r):
    with group(transform=f'translate({x:.2f} {y:.2f}) rotate({rot}) scale({s})'):
        line('M0 -2 Q1 10 -1 18','#8f7865',4)
        shape('M-5 13 Q0 8 5 14 L6 22 Q2 26 6 30 C15 45 22 67 20 83 Q12 82 9 85 L3 80 L-1 87 L-8 83 L-14 87 L-19 83 Q-17 58 -8 34 Q-4 26 -6 23Z',url('rope'))
        for i in range(18):
            xx=-19+i*2.15; end=80+r.uniform(-3,6)
            line(f'M{xx*.14:.1f} 26 Q{xx*.82:.1f} 55 {xx:.1f} {end:.1f}',r.choice(['#d4b898','#7e6d62','#ab9177','#e1c4a3']),r.uniform(.5,1.1),.81)
        for yy in (15,18,21,24):
            line(f'M-5.3 {yy} q5 2 11 -.6','#c6a788',1.4)

def rope_and_snow():
    rng=Random(232)
    with layer('shimenawa','05 · しめ縄と紙垂 / sacred rope',filter=url('midBlur')):
        for t,typ,sc,ang in [(.12,'paper',.94,-12),(.22,'tassel',.82,4),(.288,'paper',.97,-8),(.395,'tassel',.97,-5),(.596,'tassel',1,4),(.695,'paper',.97,3),(.802,'tassel',.85,5),(.857,'paper',.86,8)]:
            x,y=strand_pos(t,8)
            if typ=='paper':
                shide(x,y,sc,ang)
            else:
                tassel(x,y,sc,ang,rng)
        ts=[i/140 for i in range(141)]
        top=[strand_pos(t,-cord_radius(t)) for t in ts]
        bottom=[strand_pos(t,cord_radius(t)) for t in reversed(ts)]
        base='M'+' L'.join(xy(p) for p in top+bottom)+'Z'
        shape(base,url('rope'),'#857365',1)
        put('<defs>');clip('cordCut',base);put('</defs>')
        with group(clip_path=url('cordCut')):
            for k in range(83):
                t=.004+k*.0122
                if t>.995: break
                q=cord_radius(t)
                def p(dt,w):
                    return xy(strand_pos(max(0,min(1,t+dt)),q*w))
                shape('M'+p(.002,-1.15)+' Q'+p(.004,-.55)+' '+p(-.005,.10)+' Q'+p(-.012,.67)+' '+p(-.01,1.13)+' L'+p(-.005,1.13)+' Q'+p(-.008,.59)+' '+p(0,.02)+' Q'+p(.009,-.67)+' '+p(.007,-1.16)+'Z',rng.choice(['#876d5f','#927769','#8e7463','#9c816a']))
                line('M'+p(.0015,-.96)+' Q'+p(.001,-.41)+' '+p(-.005,.13)+' T'+p(-.011,.78),'#e2c29d',1.1,.84)
                line('M'+p(.006,-.99)+' Q'+p(.01,-.58)+' '+p(-.001,.22),'#674f49',.65,.55)
            for start,end in [(0,.15),(.163,.32),(.334,.68),(.70,.855),(.873,1)]:
                n=round((end-start)*90)
                pp=[strand_pos(start+(end-start)*i/n,-cord_radius(start+(end-start)*i/n)+4+1.2*sin(i*2.61)) for i in range(n+1)]
                line('M'+' L'.join(xy(v) for v in pp),'#e9e8dd',6.1,.96)
                pp=[(x,y-1.6) for x,y in pp]
                line('M'+' L'.join(xy(v) for v in pp),'#fff4e7',2,.92)
        for t in [.08,.085,.21,.219,.418,.62,.629,.80,.809,.95]:
            q=cord_radius(t)
            line('M'+xy(strand_pos(t,-q))+' Q'+xy(strand_pos(t-.014,1))+' '+xy(strand_pos(t-.009,q)),'#887262',1.8)

def snow_speck(x,y,rad,color,op,r):
    if rad<1.6:
        ellipse(x,y,rad,rad*r.uniform(.62,1),color,opacity=op)
    else:
        d=f'M{x-rad:.2f} {y+rad*.1:.2f} q{rad*.12:.2f} {-rad*.63:.2f} {rad*.87:.2f} {-rad*.94:.2f} q{rad*.68:.2f} {-rad*.19:.2f} {rad*1.01:.2f} {rad*.78:.2f} q{rad*.06:.2f} {rad*.75:.2f} {-rad*.88:.2f} {rad*1.05:.2f} q{-rad*.86:.2f} {rad*.1:.2f} {-rad:.2f} {-rad*.89:.2f}z'
        shape(d,color,opacity=op)

def atmosphere():
    r=Random(1104)
    with layer('air','06 · 雪の空気 / winter air'):
        rect(0,0,1024,1280,'#e3c9bb',opacity=.028)
        ellipse(1010,251,431,504,url('daylight'),opacity=.53)
        with group(filter=url('sparkBlur')):
            for i in range(144):
                x=r.uniform(-5,1030);y=r.uniform(0,1279)
                snow_speck(x,y,r.uniform(.55,3.5),r.choice(['#fff5e5','#f4f2ec','#e7f2f2']),r.uniform(.20,.70),r)
        with group(filter=url('nearBlur')):
            for x,y,rx,ry,op in [(34,430,5,4,.54),(135,666,5,4,.53),(840,204,4,4,.57),(915,622,7,5,.29),(829,1030,8,6,.33),(242,44,3,4,.39),(93,1091,6,6,.43)]:
                ellipse(x,y,rx,ry,'#fff6e8',opacity=op)

def flower_defs():
    """Silk prints are drawn once per colour, then mapped to individual cloth panels."""
    put('<defs>')
    palettes={
        'ivory':('ivoryFlower','#bcb6c3','#fffaf2','#d3bcc0','#eed9c5'),
        'blush':('blushFlower','#c4797c','#ffe1c2','#bb7476','#f4bc8a'),
        'red':('redFlower','#863d4c','#d77876','#854555','#d69877'),
        'apricot':('orangeFlower','#ce7e5e','#ffcf9e','#bc725b','#eec68f')}
    for ii,(name,(gr,vein,light,centre,stamen)) in enumerate(palettes.items()):
        rng=Random(111+ii)
        with group(id='chrys-'+name):
            # Slightly hooked tips and offset whorls give the kiku a textile silhouette.
            for n,base,tip,width,off in [(17,23,98,14,0),(15,17,76,12,9),(12,11,53,11,3),(9,5,34,8,16)]:
                for j in range(n):
                    a=j*360/n+off+rng.uniform(-2.5,2.5); length=tip*rng.uniform(.88,1.04); bend=rng.uniform(-6.3,8.8)
                    with group(transform=f'rotate({a:.2f})'):
                        d=f'M{-width*.38:.2f} {-base:.2f} C{-width*.91:.2f} {-length*.6:.2f} {-width+bend:.2f} {-length*.87:.2f} {-width*.38+bend:.2f} {-length*.976:.2f} Q{bend:.2f} {-length*1.026:.2f} {width*.44+bend:.2f} {-length*.992:.2f} C{width*1.06+bend:.2f} {-length*.92:.2f} {width*.81:.2f} {-length*.5:.2f} {width*.17:.2f} {-base:.2f}Z'
                        shape(d,url(gr),vein,.71)
                        line(f'M.1 {-base-3:.2f} Q{bend+width*.48:.2f} {-length*.73:.2f} {bend:.2f} {-length*.89:.2f}',light,1.1,.70)
                        if j%2==0:
                            line(f'M-1 {-base-3:.2f} Q{bend-width*.34:.2f} {-length*.68:.2f} {bend-width*.36:.2f} {-length*.81:.2f}',vein,.55,.74)
            ellipse(0,0,11,9,centre)
            for j in range(11):
                a=j*2.4; rr=2.1*sqrt(j)
                ellipse(rr*cos(a),rr*sin(a),1.4,1.15,stamen)
        with group(id='ume-'+name):
            for j in range(5):
                with group(transform=f'rotate({j*72+[3,-4,0,5,-2][j]})'):
                    shape('M-3 1 C-11 -3 -22 -12 -20 -22 C-19 -32 -10 -37 -1 -32 Q9 -36 15 -29 C25 -18 13 -6 4 -1Z',url(gr),vein,.52)
                    line('M-.3 -3 Q-4 -13 -8 -19 M2 -5 Q5 -12 8 -18',light,.75,.82)
            dot(0,0,4.6,centre)
            for j in range(10):
                a=j*2*pi/10+.27; length=7.3+(j%3)*1.4
                line(f'M0 0 Q{length*.52*cos(a-.2):.2f} {length*.52*sin(a-.2):.2f} {length*cos(a):.2f} {length*sin(a):.2f}',stamen,.8)
                dot(length*cos(a),length*sin(a),1.05,stamen)
        with group(id='wheel-'+name):
            # A stylized Japanese snow-wheel crest with paired scallops, an ume at its centre.
            n=8
            def polar(ang,rad):
                return (rad*cos(ang),rad*sin(ang))
            d='M'+xy(polar(-pi/2,98))
            for j in range(n):
                a=-pi/2+j*2*pi/n
                for k,rad1,rad2,rad3 in [(0,100,98,98),(.35,100,86,89),(.52,90,98,98)]:
                    start=k; end={0:.35,.35:.52,.52:1}[k]
                    aa=a+start*2*pi/n; bb=a+end*2*pi/n
                    d+=' C'+xy(polar(aa+(bb-aa)*.40,rad1))+' '+xy(polar(aa+(bb-aa)*.75,rad2))+' '+xy(polar(bb,rad3))
            shape(d+'Z',url(gr),vein,.6)
            with group(transform='scale(.946 .946)'):
                line(d+'Z',light,.73,.64,stroke_dasharray='29 3 10 5')
            with group(transform='scale(.922 .922)'):
                line(d+'Z',vein,.47,.32,stroke_dasharray='12 6 3 8')
            for j in range(8):
                with group(transform=f'rotate({j*45+6})'):
                    line('M-2 -89 Q-18 -61 -14 -46 M2 -81 Q14 -66 25 -65',light,1,.60)
            use('ume-'+('blush' if name=='ivory' else 'ivory'),0,0,.48,18,opacity=.72)
        with group(id='leaf-'+name):
            shape('M0 0 C9 -11 25 -17 37 -12 Q29 -7 27 -3 Q16 2 0 0Z',url(gr),vein,.5)
            line('M2 -.7 Q17 -8 32 -11',light,.7,.86)
    put('</defs>')

def motif(id,x,y,sx,sy,theta=0,op=1):
    with group(transform=f'translate({x} {y}) rotate({theta}) scale({sx} {sy})',opacity=op):
        use(id)

def silk_sprig(x,y,scale,angle,color,ink):
    with group(transform=f'translate({x} {y}) rotate({angle}) scale({scale})'):
        line('M0 0 C20 -21 27 -57 26 -93 M16 -30 Q-1 -43 -12 -67 M23 -55 Q52 -66 61 -84',ink,1.8,.83)
        line('M.5 0 Q25 -33 26 -84','#f8d69e',.7,.82)
        for px,py,ang,sz in [(9,-13,-121,.51),(16,-34,-49,.53),(22,-45,-137,.49),(26,-66,-54,.47),(24,-74,-138,.38),(-7,-55,-161,.4),(49,-73,-65,.44),(39,-67,14,.34)]:
            use('leaf-'+color,px,py,sz,ang,opacity=.91)
        for px,py,sz,ang in [(-12,-65,.25,21),(27,-94,.30,-6),(63,-84,.20,23)]:
            use('ume-'+color,px,py,sz,ang)

def ground_kimono():
    with layer('far-silk','07 · 振袖の身頃 / far garment',transform='translate(-625 -170)'):
        shape(robe,url('robe'),'#71443f',2)
        with group(clip_path=url('robeCut')):
            shape('M912 731 Q1010 776 1060 879 Q1094 944 1084 1030 L1041 1459 H910Z','#9e4648',opacity=.68)
            for ent in [('wheel-ivory',1021,879,.56,.46,-12),('wheel-ivory',1044,974,.53,.30,-3),('wheel-blush',969,935,.60,.66,-14),('chrys-red',993,1056,.69,.65,17),('ume-apricot',973,1238,.58,.71,-12),('wheel-ivory',1050,1416,.76,.81,33),('chrys-blush',979,1474,.71,.76,18),('chrys-red',1260,921,.86,.80,-6)]:
                motif(*ent)
            rect(905,741,510,744,url('silk'),opacity=.16)
        shape(obi,url('obi'),'#664e42',1.7)
        with group(clip_path=url('obiCut')):
            rect(959,949,395,295,url('brocade'),opacity=.41)
            shape('M961 967 Q1096 1022 1287 969 L1317 1039 Q1158 1099 958 1048Z',url('teal'),'#43595a',1.8)
            shape('M980 1035 Q1121 1083 1310 1030 L1316 1041 Q1143 1097 975 1048Z','#e8c479')
            line('M969 985 Q1074 1026 1211 1008','#d4bd91',1.25,.75)
            for y in [1105,1142,1178]:
                line(f'M973 {y} Q1073 {y+26} 1155 {y+15} T1323 {y-16}','#8c795d',1.1,.46)
            for e in [('ume-ivory',1013,1105,.95,.93,2),('ume-blush',1069,1117,.61,.66,-15),('ume-red',1046,1176,.37,.36,8)]:
                motif(*e)
        shape('M972 1174 Q1080 1200 1199 1186 T1316 1172 L1319 1194 Q1140 1242 974 1201Z','#843e43','#61383b',1.6)
        line('M980 1179 Q1150 1218 1314 1178','#d58c71',2.4,.85)
        shape(obi_tail,url('obi'),'#795640',2.1)
        with group(clip_path=url('tailCut')):
            rect(933,1115,190,354,url('brocade'),opacity=.52)
            shape('M969 1154 Q988 1218 965 1326 L946 1451 L930 1450Z','#9c784d',opacity=.54)
            shape('M997 1173 Q1016 1238 984 1353 L970 1444 L1009 1446 Q1004 1398 1020 1330 Q1040 1230 1036 1180Z','#f7dda0',opacity=.51)
            for e in [('wheel-ivory',974,1319,.45,.57,-1),('ume-ivory',1076,1270,.63,.61,1),('ume-red',1089,1389,.98,.78,10)]:
                motif(*e)
            mini_plum(1050,1301,15,'#587e88',13)
            shape('M1000 1317 Q1046 1327 1094 1321 L1089 1355 Q1048 1357 1001 1347Z','#c16b54')
            line('M1005 1321 Q1043 1330 1095 1324','#b27e55',2)
            shape('M966 1180 Q1008 1205 1031 1180 C1035 1216 1026 1284 1021 1320 Q1011 1376 1006 1449 L944 1449 Q946 1368 957 1310Z',url('obi'))
            brocade_field_path='M966 1180 Q1008 1205 1031 1180 C1035 1216 1026 1284 1021 1320 Q1011 1376 1006 1449 L944 1449 Q946 1368 957 1310Z'
            shape(brocade_field_path,url('brocade'),opacity=.32)
            motif('wheel-ivory',977,1317,.45,.53,-10,.81)
            mini_plum(980,1404,8,'#d79869',-13)
            line('M1031 1183 C1035 1227 1022 1312 1017 1348 Q1010 1407 1006 1440','#92724d',1.6)
            line('M1029 1196 Q1030 1237 1021 1280','#f8d79c',1.3)
            shape('M1014 1394 Q1058 1400 1088 1389 L1088 1398 Q1057 1408 1014 1401Z','#9c774e',opacity=.75)
            line('M1016 1396 Q1057 1401 1082 1393','#fbe0ac',1.15)
            line('M947 1421 Q978 1425 1008 1417','#eed09a',1.24)
        # A glimpse of the crimson reverse and the tied green strip beyond the sleeve.
        shape('M1281 994 Q1308 980 1334 979 Q1343 980 1343 998 C1342 1019 1339 1054 1336 1081 L1333 1115 Q1324 1120 1318 1120 L1305 1064Z','#8b3f3c','#774139',1.35)
        shape('M1317 1046 Q1320 1069 1320 1107 Q1315 1102 1307 1081 L1293 1047Z','#c9a174')

        shape('M1258 993 Q1285 982 1305 976.7 Q1310 975.5 1313 983.9 Q1327.6 1012.3 1318.4 1053.1 Q1309 1056 1291 1054.3Z',url('teal'),'#536052',2.0)
        line('M1291 983.9 Q1299.4 979.4 1304.2 979.1','#9bb69c',1.23,.72)

def mini_plum(x,y,s,fill,angle=0,centre='#e4bf80'):
    with group(transform=f'translate({x} {y}) rotate({angle}) scale({s/12:.3f})'):
        for j in range(5):
            ellipse(0,-5.7,5.3,6.2,fill,transform=f'rotate({j*72})')
        dot(0,0,1.9,centre,opacity=.85)

def braid_and_neck():
    with layer('nape','08 · 襟足 / nape and pinned braid',transform='translate(-625 -170)'):
        shape('M966 526 C945 539 930 559 929 578 C925 595 932 611 947 620 Q929 637 938 662 C931 678 944 690 963 693 Q975 698 968 709 C968 723 975 742 994 750 L1028 753 Q1046 738 1042 713 Q1044 693 1021 688 Q1007 686 1009 679 Q1023 650 1011 627 Q1033 617 1048 610 L1057 573Z',url('bun'),'#513e38',2.2)
        shape('M930 561 C914 585 938 609 955 619 Q945 624 939 632 Q942 622 930 616 C914 603 914 584 930 561Z','#8e6856')
        shape('M945 625 C931 648 934 673 949 685 Q960 694 984 692 Q951 687 948 672 C943 658 945 639 957 621Z','#6e5548')
        shape('M982 692 Q1011 681 1030 696 Q1048 709 1037 735 L1025 743 Q1032 719 1021 710 Q1011 701 985 701Z','#665045')
        line('M949 618 C919 635 914 672 932 687 Q945 698 965 699','#513e39',1.9)
        line('M950 619 C924 637 923 674 942 687','#bb8772',.94,.92)
        line('M1016 684 Q1044 673 1050 700 M943 678 Q955 693 979 693','#947365',1.06,.74)
        for x,y,s in [(949,631,.42),(963,638,.58),(966,641,.32),(973,674,.47),(977,718,.46),(991,728,.38),(1011,712,.50)]:
            with group(transform=f'translate({x} {y}) scale({s})'):
                shape('M-7 -7 Q-4 -13 2 -12 L8 -8 L11 0 Q9 7 3 8 L-6 6 Q-10 1 -7 -7Z','#9d4951')
                line('M-4 -5 Q-2 -8 1 -7','#d27871',1.4)
        shape(neck,url('neck'),'#835943',2)
        with group(clip_path=url('neckCut')):
            # The chin casts a narrow band across the turned neck, with a cool
            # reflection from the snowy shrine near the white lining.
            shape('M1044 595 C1056 636 1100 659 1134 680 L1178 695 Q1160 706 1148 710 Q1137 696 1120 682 Q1090 661 1069 642 Q1050 622 1044 606Z','#a57463',opacity=.78)
            shape('M1112 666 Q1131 680 1150 687 L1165 693 L1153 710 L1144 724 Q1139 710 1134 700 Q1127 686 1112 673Z','#9a5267')
            shape('M1077 722 Q1090 696 1113 680 Q1121 678 1129 689 Q1146 712 1146 739 L1138 754 L1091 743Z','#ecc2b1',opacity=.85)
        shape('M1046 666 Q1050 709 1038 737 L1044 742 Q1057 718 1055 698Z','#f1c692',opacity=.62)
        line('M1045 724 Q1054 718 1062 720','#f6cb9e',1.1,.78)

def dyed_flower_defs():
    """Two softly scalloped silhouettes used as stencil dyes, independently of the light."""
    put('<defs>')
    for name,n,scallop,seed in [('dyed-cloud',14,.16,46),('dyed-wheel',16,.125,19)]:
        rng=Random(seed)
        angles=[-pi/2+j*2*pi/n+rng.uniform(-.032,.032) for j in range(n)]
        radii=[1-scallop+rng.uniform(-.038,.032) for _ in range(n)]
        def point(angle,radius):
            return xy((cos(angle)*radius*100,sin(angle)*radius*100))
        d='M'+point(angles[0],radii[0])
        for j,angle in enumerate(angles):
            end=angles[(j+1)%n]+(2*pi if j==n-1 else 0)
            delta=end-angle
            peak=rng.uniform(.997,1.05)
            d+=(' C'+point(angle+.12*delta,peak)+' '+point(angle+.59*delta,peak+.053)
                +' '+point(angle+.76*delta,peak-.006)
                +' Q'+point(angle+.94*delta,peak-.026)+' '+point(end,radii[(j+1)%n]))
        with group(id=name):
            shape(d+'Z','currentColor')
    put('</defs>')

# A large crest follows the cylindrical fall of the cloth. Its upper and lower
# lobes are irregular on the original silk and its right side turns out of view.
snow_crest=('M1051 1062 Q1061 1058 1071 1063 Q1067 1041 1082 1044 '
            'Q1080 1026 1095 1029 Q1097 1014 1110 1022 Q1117 1008 1127 1020 '
            'Q1135 1004 1145 1020 Q1156 1007 1164 1022 Q1172 1016 1181 1031 '
            'Q1192 1020 1191 1040 Q1206 1032 1205 1051 Q1211 1051 1213 1062 '
            'C1219 1090 1219 1119 1223 1146 Q1226 1174 1228 1218 '
            'Q1215 1217 1206 1215 Q1207 1202 1195 1198 Q1192 1181 1181 1187 '
            'Q1173 1204 1159 1194 Q1162 1212 1148 1211 Q1141 1212 1135 1207 '
            'Q1133 1224 1122 1220 Q1113 1216 1111 1207 Q1109 1223 1098 1221 '
            'Q1088 1238 1079 1224 L1052 1172Z')
dyed_colours={
    'ivory':('#faf8fc','#c7c5d3'), 'pink':('#f88c83','#cb6874'),
    'apricot':('#f59a61','#d88a55'), 'blossom':('#f4ccc7','#d5acb3'),
    'wine':('#bb535d','#99414c'), 'peach':('#ffb087','#ba5c4b')}
upper_print=[
    ('wheel',1020,879,52,46,-12,'ivory'),('wheel',1043,978,42,29,-8,'ivory'),
    ('cloud',1098,941,48,43,5,'wine'),('wheel',1143,971,42,44,-17,'ivory'),
    ('wheel',1090,1004,34,38,-20,'apricot'),('cloud',1140,1045,53,40,-3,'wine'),
    ('cloud',1207,1044,43,48,9,'pink'),('cloud',1250,1125,69,58,-18,'blossom'),
    ('cloud',1236,1180,46,46,8,'blossom'),('wheel',1155,1249,78,56,16,'wine')]

def stencil(kind,x,y,rx,ry,angle,colour):
    with group(transform=f'translate({x} {y}) rotate({angle}) scale({rx/100:.4f} {ry/100:.4f})',color=colour):
        use('dyed-'+kind)

def upper_silk(shade):
    tone=1 if shade else 0
    rect(930,758,526,740,dyed_colours['peach'][1] if shade else url('sleeve'))
    for kind,x,y,rx,ry,angle,colour in upper_print:
        stencil(kind,x,y,rx,ry,angle,dyed_colours[colour][tone])
    shape(snow_crest,dyed_colours['ivory'][tone])
    # The enlarged snow crest carries a tiny five-petal plum in its centre.
    mini_plum(1128,1118,17,'#cbb6c0' if shade else '#e9c6ca',10,'#d3bfc4' if shade else '#efdad4')
    mini_plum(1249,1091,9,'#d9c0c5' if shade else '#fff5e9',-7)
    mini_plum(1027,878,7,'#d8bcc2' if shade else '#f2d2d0',18)
    for x,y,rx,ry in [(1118,854,2.1,2.6),(1129,855,1.3,1.8),(1153,875,3.2,3.8),(1130,853,1.2,1.7),
                        (1236,1079,2.9,3.7),(1250,1086,4.5,6.0),(1269,1086,2.1,3.1),
                        (1224,1073,1.9,2.7),(1282,1105,1.9,2.5),(1177,899,1.3,2.0)]:
        ellipse(x,y,rx,ry,'#dca995' if shade else '#ffdfd0',opacity=.89)

def near_kimono():
    with layer('shoulder','09 · 襟 / layers of the collar',transform='translate(-625 -170)'):
        # Continuous white nagajuban beneath the coloured folded collar.
        shape('M910.1 772.1 Q965.6 744.5 1042.3 723.5 C1070.2 716.2 1091.6 715.9 1111.6 721.2 '
              'Q1131.8 727.1 1150.2 742.3 L1144.1 752.5 Q1107.7 729.3 1084.7 730.8 '
              'Q1027.1 735.8 958.6 769.8 L914.4 786.9 Q910.7 781.8 910.1 772.1Z','#f3eee3','#62594e',1.9)
        shape('M911.2 772.8 Q972 741.8 1045.1 724.1 Q1075.7 716.6 1096.7 720.8 '
              'Q1074.0 718.4 1046.0 727.0 Q971.4 747.1 912.0 777.0Z','#a9b3ad')
        line('M914.1 772.7 Q967.5 746.8 1042.5 725.4 Q1071.9 717.6 1095.5 719.6','#fbfbef',1.12)
        shape(collar,url('collar'),'#81513e',1.9)
        with group(clip_path=url('collarCut')):
            shape('M903 784 Q976 757 1039.5 733 Q1082 751 1110 782.8 Q1074.6 786 1040.8 800.1 '
                  'Q975 807 912 789Z','#b15749')
            shape('M910 789.4 Q970.5 801.5 1038.8 800.7 Q990.4 819.5 950.3 843.8Z','#bd7565')
            shape('M1044.6 732.3 Q1085 717.4 1125.4 732.2 Q1166.9 745.4 1193.2 787.2 '
                  'Q1143.6 751.9 1105 753.2Z','#ffbd92',opacity=.56)
            rect(905,712,407,300,url('silk'),opacity=.075)
        line('M915.1 779.1 Q965.5 755.9 1044.6 733.0 Q1075.0 723.8 1094.0 724.0','#f4c197',1.20,.68)
        # A narrow pocket of shade marks where the outer fold lifts off the shoulder.
        shape('M1209.5 841.3 Q1223.3 863.0 1237.5 885.8 C1246.1 898.8 1243.5 918.6 1249.8 944.6 '
              'C1236.7 913.0 1225.0 876.3 1209.5 841.3Z','#46352c')
    with layer('furisode','10 · 振袖 / flowers and folds in silk',transform='translate(-625 -170)'):
        dyed_flower_defs()
        # Light and shadow are painted with the *same* print coordinates. Thus a
        # pink or white motif bends with a fold without an accidental break.
        shadow_paths=[
            'M928 778 L1044 762 C1082 791 1107 839 1117 887 Q1123 910 1127 932 Q1091 961 1062 990 L928 1011Z',
            'M1058 994 Q1093 954 1126.3 936.9 Q1137.4 977.5 1144.6 1015.2 C1154.8 1080.8 1165.9 1131.4 1168.8 1154.3 Q1178.9 1131.3 1173.1 1044.9 L1170 1019.4 C1190.4 1038.3 1203.1 1073.8 1210 1113.3 Q1213.5 1130.3 1219.5 1140.8 Q1217.0 1123.3 1215.6 1110.2 C1224.4 1151.9 1225.7 1197 1225 1234 Q1147 1283 1067 1235Z',
            'M1202.3 1015.2 C1212.0 1049.1 1213.8 1087.4 1222.8 1123.2 Q1237 1189.4 1256.1 1229.8 Q1241.7 1208.0 1234 1187.1 C1218.2 1128.5 1213.6 1067.4 1202.3 1015.2Z',
            'M1287.4 1124.4 Q1295 1117.8 1307.3 1122.9 Q1324.1 1138.6 1334.6 1160.0 Q1305.5 1156.5 1283.0 1143.1 Q1296.8 1144.0 1287.4 1124.4Z']
        return_panel=('M1083 1188 Q1130 1223 1197 1232 Q1245 1241 1260 1229.2 '
                      'Q1284 1221.9 1301.9 1207.5 Q1329.0 1188.7 1357 1196.7 '
                      'C1402 1226 1432 1273 1451 1326 L1465 1506 L1080 1506Z')
        back_panel=('M950.8 842.2 C977.3 832 1013 806.1 1059.4 794.5 Q1098.0 781.4 1133.3 785.4 '
                    'L1143 988 Q1091.5 1004 1062.3 998.1 Q1031.0 994.5 1007.2 990.2 '
                    'Q974.3 984.6 951.1 977.1 Q945.9 903.0 950.8 842.2Z')
        hanging_elbow=('M1076 1164 L1218.9 1164.0 Q1224.6 1198.8 1225.1 1220.4 '
                       'Q1239.2 1225.7 1258.3 1227.6 C1270.3 1239.6 1299.7 1258.3 1322.0 1271.1 '
                       'Q1318.2 1276.2 1308.2 1275.3 C1238.7 1266.2 1169.8 1243.6 1113.2 1209.5 '
                       'Q1111.9 1216.1 1103.8 1219.8 Q1094.1 1227.4 1088.0 1225.8Z')
        put('<defs><clipPath id="dyeShadow">')
        for d in shadow_paths: shape(d,'#000')
        put('</clipPath>')
        clip('sleeveReturn',return_panel)
        clip('shoulderBack',back_panel)
        clip('hangingElbow',hanging_elbow)
        ridge_near=('M1064.6 1045.1 C1067.4 1104.9 1077.4 1160.4 1086.4 1208.0 L1089.1 1224.2 '
                    'Q1094.3 1222.9 1097.2 1219.9 C1085.6 1171.5 1073.8 1108.4 1068.4 1050.1Z')
        ridge_far=('M1190.0 1035.7 Q1195.0 1040.8 1197.5 1053.4 L1199.3 1066.4 Q1199.1 1079.4 1204.0 1098.6 '
                   'Q1207.8 1112.8 1214.7 1139.2 Q1211.2 1144.3 1208.1 1132.7 C1198.4 1101.0 1193.0 1066.2 1190.0 1035.7Z')
        put('<clipPath id="silkRidges">')
        shape(ridge_near,'#000');shape(ridge_far,'#000')
        put('</clipPath>')
        put('</defs>')
        # The tucked fabric under the sleeve is a real panel, continuous from
        # the back collar to the top of the obi. Its dyestuff matches the sleeve.
        shape(back_panel,dyed_colours['peach'][1],'#81503f',1.6)
        with group(clip_path=url('shoulderBack')):
            upper_silk(True)
            rect(939,788,209,224,url('silk'),opacity=.075)
        line('M1007.2 990.2 Q1032.3 994.6 1062.3 998.1','#725246',1.45)
        shape(sleeve,url('sleeve'))
        with group(clip_path=url('sleeveCut')):
            upper_silk(False)
            with group(clip_path=url('dyeShadow')):
                upper_silk(True)
            with group(clip_path=url('silkRidges')):
                upper_silk(False)
            # Quiet woven detail catches light at close range.
            rect(944,778,502,725,url('silk'),opacity=.075)
            # The underside of the elbow. Its lining and the raised fold meet in
            # one continuous edge which leads into the diagonal across the forearm.
            shape('M1240.1 1223 Q1250 1214 1253 1199.4 Q1258 1195.9 1263.8 1195.8 '
                  'Q1269.2 1187.1 1278.0 1189.4 Q1287.3 1180.4 1297.0 1183.4 Q1304 1174.4 1318.6 1179.0 '
                  'Q1327.9 1175.1 1342.4 1174.7 Q1342 1188.1 1325.3 1200.3 L1297.0 1225.7 '
                  'Q1283 1236.6 1261.9 1237.6Z','#99434c')
            shape('M1256.7 1223.1 Q1263.6 1217.4 1270.5 1208.2 Q1278.2 1197.2 1287.5 1200.4 '
                  'Q1295.9 1201.7 1302.2 1208.1 Q1311.7 1201.2 1321.9 1198.6 Q1305.5 1210.1 1298.3 1220.7 '
                  'Q1274.9 1233 1263.0 1234.5Z','#f48689')
            with group(clip_path=url('sleeveReturn')):
                rect(1068,1176,396,329,'#f8a279')
                stencil('cloud',1191,1284,106,75,15,'#9b444b')
                stencil('cloud',1164,1361,78,68,16,'#d69363')
                stencil('cloud',1188,1395,67,56,-13,'#ac5555')
                stencil('wheel',1347,1243,55,49,26,'#fff9f5')
                stencil('cloud',1396,1280,42,34,25,'#f28e85')
                stencil('wheel',1318,1381,124,119,-24,'#fff9f9')
                stencil('cloud',1127,1416,73,110,-19,'#c4c2d1')
                stencil('cloud',1112,1458,58,74,11,'#a14b53')
                stencil('cloud',1395,1444,100,100,-22,'#f4a578')
                mini_plum(1352,1260,9,'#f2dad5',26)
                mini_plum(1290,1382,17,'#e9c8cb',14)
                mini_plum(1165,1362,10,'#dfa383',22)
                shape('M1094 1216 C1107 1255 1136 1290 1175 1313 Q1197 1336 1213 1357 '
                      'Q1158 1321 1124 1305 L1086 1272Z','#763e4e',opacity=.22)
                shape('M1168 1307 Q1223 1328 1279 1326 Q1326 1318 1357 1329 Q1405 1343 1441 1372 '
                      'L1443 1458 Q1381 1406 1334 1379 Q1253 1334 1171 1326Z','#878999',opacity=.33)
                # A quiet textile rhythm continues into the part below the ED crop.
                for j in range(3):
                    line(f'M1227 {1434+j*4} Q1299 {1396+j*4} 1347 {1416+j*3} T1444 {1395+j*4}','#c6a48d',.9,.48)
                for x,y,w in [(1318,1225,2.2),(1380,1261,2.6),(1414,1297,1.9),(1209,1322,1.7),(1371,1384,2.3)]:
                    ellipse(x,y,w,w*1.24,'#fff4df',opacity=.9)
                shape('M1083.4 1205.3 Q1101.4 1219.1 1112.0 1209.2 Q1107.6 1222.8 1119.7 1234.9 Q1112.8 1243.2 1121.7 1263.0 C1101.4 1249.7 1093.0 1233.5 1086.1 1229.9Z','#ac6255',opacity=.83)
                rect(1068,1190,395,310,url('silk'),opacity=.075)
            # A single turned-over lip. The big ivory crest continues down to
            # this physical edge and meets the same crease on the upper arm.
            shape('M1112.8 1208.9 C1165.9 1239.9 1234.3 1264.5 1311.4 1275.5 '
                  'Q1300.4 1278.9 1284.1 1277.0 C1206.6 1268.3 1146.8 1244.7 1112.8 1208.9Z','#f28b86')
            with group(clip_path=url('hangingElbow')):
                shape(hanging_elbow,'#99454e')
                stencil('cloud',1293.8,1239.8,56.5,36.2,11,'#d89158')
                stencil('cloud',1248.1,1201.4,27,26,-11,'#e5a47a')
                shape(snow_crest,dyed_colours['ivory'][0])
                with group(clip_path=url('dyeShadow')):
                    shape(snow_crest,dyed_colours['ivory'][1])
                with group(clip_path=url('silkRidges')):
                    shape(snow_crest,dyed_colours['ivory'][0])
                rect(1076,1164,255,120,url('silk'),opacity=.075)
        # Ink is selective. The back and near sleeve meet under the same collar.
        line(shoulder_seam,'#86513e',2.05)
        line('M950.8 842.2 Q976.9 831.8 1004.6 816.2','#704333',1.35)
        shape('M1057.8 846.6 C1064.2 876.3 1064.2 918.8 1063.4 947.0 '
              'Q1062.6 971.4 1063.6 990.3 L1061.0 994.3 C1060.8 960.7 1063.1 913.5 1061.0 879.6Z','#7e4a3e')
        line('M1062.4 990.3 C1063.0 1047.4 1066.5 1095.1 1074.1 1140.2 Q1089.7 1222.8 1092.3 1260.2 '
             'Q1095.5 1301.6 1093.8 1330.2 C1091.7 1385.3 1093.2 1431.0 1100 1488','#80564e',1.95)
        line('M1249.4 948.3 C1270.3 1004.8 1292.4 1068.5 1319 1123.4 C1327.5 1140.9 1338.8 1154.2 1340.3 1168 '
             'Q1342.5 1182.3 1331.4 1191.7 Q1326.5 1196.2 1316.3 1203.4','#8a5143',2.0)
        line('M1316.3 1203.4 Q1343.4 1191.4 1356.5 1200.6 C1377.8 1212.6 1387.4 1250.3 1411 1277 '
             'Q1432 1302 1434 1321 C1440 1374 1426 1434 1427 1488','#986250',1.8)
        shape('M1062.1 990.5 C1085 965.5 1110.7 937.5 1141.5 922.1 Q1148.7 918.6 1156.8 916.2 '
              'C1125.5 930.3 1092.5 964.1 1063.0 993Z','#874938')
        shape('M1182.1 945.8 C1194.1 1009.7 1207.8 1107.0 1237.8 1196.8 Q1245.9 1218.4 1257.0 1228.5 '
              'Q1249.7 1226.3 1244.6 1217.7 C1216.7 1165.9 1190.6 1017.2 1181.1 946.1Z','#b16b61')
        shape('M1242.1 1108.6 C1260.5 1132.1 1292.8 1149.1 1331.2 1160.2 '
              'Q1310.5 1158.6 1288.5 1146.4 Q1259.9 1134.2 1241.2 1110.1Z','#9e625a')
        shape('M1093.7 1140.2 Q1108.9 1183.1 1137.9 1212.8 Q1128.4 1208.2 1120.1 1195.3 '
              'Q1103.7 1173.3 1093.7 1140.2Z','#817481')
        line('M1126.6 1217.3 C1184.3 1248.5 1258.5 1269.9 1310.0 1275.0 Q1318.5 1276.1 1322.1 1271.6','#854f47',1.35)
        line('M1257.9 1227.6 C1274.0 1242.0 1301.8 1257.7 1321.9 1271.1 Q1373.7 1300.0 1428.4 1324.4','#925648',1.8)
        line('M1324.7 1273.2 Q1381 1304.8 1425.1 1323.3','#ffe6cc',1.14)
        line('M1103 1300 Q1113 1351 1137 1384','#8b7785',1.56)
        line('M1115 1301 Q1142 1339 1176 1365','#e1bbad',1.11)

def brocade_field(x,y,w,h,opacity=.48):
    rect(x,y,w,h,url('brocade'),opacity=opacity*.45)
    rect(x,y,w,h,url('silk'),opacity=.10)

def obi_bow():
    with layer('obi-musubi','11 · 金の帯結び / brocade bow',transform='translate(-625 -170)'):
        shape('M885.4 1008.8 Q915.8 965.8 958.5 956.4 Q981.8 951.6 1008.2 966.4 L1005 1034.4 Q952.0 1043 910.6 1030.4 L887.9 1023.2Z','#ac8455','#866644',1.55)
        shape(bow_low,url('bow'),'#76573e',2)
        with group(clip_path=url('bowLowCut')):
            brocade_field(856,955,205,330,.38)
            shape('M882 996 Q885 1060 910 1114 Q926 1163 947 1188 Q913 1172 896 1127 L866 1070Z','#9a7547',opacity=.79)
            shape('M894 1018 Q905 1088 932 1134 L964 1197 Q950 1187 938 1175 Q918 1154 900 1109Z','#ebca8d')
            shape('M890 1050 Q882 1102 916 1179 Q936 1228 939 1253 L929 1253 Q921 1221 900 1190 C870 1121 870 1078 878 1045Z','#fff0ba',opacity=.80)
            shape('M973 1086 Q980 1144 1008 1187 L1006 1222 Q992 1207 973 1180Z','#9b7549')
            for e in [('ume-apricot',900,1166,.54,.42,-12),('ume-ivory',1002,1205,.25,.18,11),('ume-ivory',957,1244,.27,.19,15)]:
                motif(*e)
            line('M884 1042 Q874 1107 912 1175 Q928 1211 934 1240','#fbdfa2',1.3)
        shape('M933 1246 Q954 1257 1008 1241 L1026 1234 Q1014 1246 986 1252 Q950 1260 935 1251Z','#896b4a')
        line('M944 1248 Q968 1253 1003 1243','#f7d99e',1.4)
        shape(bow_left,url('bow'),'#88603f',1.8)
        with group(clip_path=url('bowLeftCut')):
            brocade_field(806,798,152,366,.47)
            shape('M883 813 Q898 831 905 850 Q904 882 889 916 Q877 948 894 983 Q866 960 865 931 Q857 900 868 862Z','#b48856')
            shape('M889 832 Q901 846 903 859 Q900 880 885 911 L877 939 Q874 918 880 891Z','#f0d69b')
            shape('M901 858 Q910 853 920 866 Q931 895 917 938 L900 968 Q888 933 903 903Z','#c39e67')
            shape('M831 939 Q831 968 840 988 Q831 1022 846 1063 Q830 1047 825 1012Z','#f7dfa4')
            shape('M850 913 C854 942 872 958 891 975 Q862 960 844 932Z','#ae8855')
            shape('M826 993 Q855 974 889 991 L886 1002 Q863 991 834 1005Z','#af8b5a')
            shape('M887 1018 Q867 1043 857 1074 Q858 1051 876 1028Z','#9e794f')
            mini_plum(881,830,11,'#b77c56',3);mini_plum(881,858,8,'#55747b',9)
            motif('ume-ivory',866,880,.32,.41,9)
            for x,y,z in [(831,962,2.2),(849,922,2.3),(853,915,1.6),(872,1110,1.9),(882,843,1.7)]:
                dot(x,y,z,'#fff0bf',opacity=.92)
        line('M880.6 815.8 Q866.2 832.3 858.7 853.4 C840.8 896.1 822.4 946.0 820.9 974.3','#eed098',1.8)
        line('M872 855 Q867 886 877 918 M844 925 Q851 950 889 979 M833 1006 Q848 982 886 995 M850 1061 Q852 1046 884 1016','#866445',1.55)
        line('M844 939 Q854 957 876 969 M835 1003 Q851 986 869 988','#f2d299',1.15)
        shape('M970.6 1137.7 Q985.1 1125.0 997.4 1110.8 Q998.7 1155.6 1009.1 1189.5 '
              'Q994.0 1171.3 982.3 1152.4 Q974.2 1143.7 970.6 1137.7Z','#503e37')
        shape(bow_right,url('bow'),'#85613f',1.95)
        with group(clip_path=url('bowRightCut')):
            brocade_field(879,796,169,376,.43)
            shape('M901 978 Q922 908 981 831 Q1000 819 1007 828 Q957 862 938 907 Q919 947 905 977Z','#f4da9e',opacity=.92)
            shape('M906 980 Q927 948 947 924 Q965 899 978 861 Q969 917 948 945 Q931 966 906 980Z','#ae8653')
            shape('M993 812 Q1002 806 1005 819 Q1010 845 1013 866 Q1000 848 987 860 Q977 874 968 889 Q972 848 993 812Z','#bb925b')
            shape('M1012 979 Q1022 1035 1021 1069 Q995 1103 966 1134 Q949 1122 936 1102 Q947 1132 964 1152 Q997 1124 1026 1083 L1035 1053Z','#edcd94',opacity=.75)
            shape('M897 1012 Q923 1019 951 1049 Q948 1081 938 1104 L947 1061 Q927 1034 899 1020Z','#aa8050')
            shape('M906 1037 Q924 1067 942 1078 Q922 1054 915 1039Z','#a88455')
            # Sparse brocaded plums and a small fan of gold stitching.
            motif('wheel-ivory',980,873,.27,.43,5,.89)
            motif('ume-blush',974,869,.2,.32,17,.62)
            mini_plum(994,831,9,'#b87d52',13);mini_plum(943,920,6,'#c68d57',-6)
            for x,y,z in [(1003,1032,3.6),(993,1040,2.45),(988,1042,1.04),(1005,1048,1.03),(922,944,1.5)]:
                ellipse(x,y,z,z*1.16,'#f2dba0',opacity=.95)
            for k in range(2):
                line(f'M946 {1126+k*2.8} Q980 {1108+k*2.8} 1016 {1062+k*2.8}','#f3d59b',.8,.46)
        line('M901 979 C931 943 962 895 988 837','#9a794d',1.25)
        line('M904 983 Q939 969 956 933 M900 1013 Q929 1025 954 1052 Q952 1080 941 1108 M967 1083 Q971 1049 969 1016 Q966 962 971 910','#8c6845',1.7)
        line('M905 984 Q939 971 957 938 M953 1056 Q952 1080 945 1097','#f6d698',1.15)
        line('M994 814 Q1002 806 1005 817','#ffdfa0',1.7)
        # A small dark teal tied centre, with slanting silk threads.
        shape('M896 981 Q902 979 903 984 Q902 993 897 1004 Q894 1016 897 1025 Q890 1025 887 1019 Q886 1010 891 993Z',url('teal'),'#6d624a',1.1)
        for k in range(5):
            line(f'M{891+k*.1} {997+k*4} l6 -6','#adc0a6',.7,.75)
        line('M895 983 Q889 997 889 1015','#efd598',1.2)

def pinned_hair():
    with layer('back-hair','12 · 結い髪 / pinned hair',transform='translate(-625 -170)'):
        back=('M1100 305 C1064 309 1037 316 1013 340 Q985 364 978 406 C966 438 937 463 938 498 '
              'Q918 515 914 541 C902 571 916 601 941 618 Q957 634 988 629 L1007 636 Q1033 636 1049 616 '
              'L1054 620 L1050 601 Q1071 614 1084 595 Q1109 563 1107 507 Q1147 466 1151 400Z')
        shape(back,url('bun'),'#50413b',2.1)
        put('<defs>');clip('chignonCut',back);put('</defs>')
        with group(clip_path=url('chignonCut')):
            shape('M1044 323 Q991 378 993 448 Q991 493 968 531 Q966 480 984 433 Q996 382 1001 351Z','#796051',opacity=.71)
            shape('M1047 339 C1043 398 1002 452 988 499 Q979 531 987 561 Q968 540 972 503 C978 451 1018 414 1029 367Z','#8a6b58',opacity=.44)
            shape('M1051 354 Q1013 448 1006 480 Q994 510 999 542 Q986 528 990 503 Q999 460 1024 409Z','#473d39')
            shape('M937 488 Q923 538 925 570 Q929 596 957 618 Q936 611 915 592 L907 553Z','#896858',opacity=.55)
            shape('M943 520 Q939 581 974 619 Q943 606 930 573Z','#705648',opacity=.78)
            shape('M962 526 Q954 578 988 615 Q964 605 951 583Z','#5e4d43')
            shape('M1027 492 Q1017 553 1044 595 Q1045 614 1028 630 L1003 633 Q997 618 980 612 Q1008 595 998 557Z','#3c3634')
            for d,c,w,op in [
                ('M1042 340 C1026 391 997 417 987 468 Q979 498 978 522','#9a7863',1.25,.73),
                ('M1035 354 Q1019 398 995 431','#ad856b',.78,.61),
                ('M1017 365 Q988 393 978 436','#9f7d65',1.12,.66),
                ('M1034 381 C1013 429 982 471 981 513','#473b36',1.45,.87),
                ('M1050 389 Q1030 439 1007 473','#a27d65',.78,.63),
                ('M981 424 Q957 454 947 482','#a17c64',1.05,.58),
                ('M961 462 Q938 489 929 516','#ba8d71',.91,.56),
                ('M926 531 C917 565 935 598 952 608','#bc9174',.87,.6),
                ('M939 545 Q938 581 962 603','#a48068',.82,.59),
                ('M949 548 Q953 590 973 602','#443a35',1.22,.80),
                ('M957 569 Q965 601 988 610','#8b6d57',.84,.65),
                ('M1001 596 Q1010 613 1027 619','#896857',.93,.67)]:
                line(d,c,w,op*.49)
        line('M938 497 C921 513 906 539 911 566 Q912 583 925 596','#805b4d',1.25)
        line('M936 506 Q908 541 919 567','#c89878',.84,.74)
        # Woven scarlet accents following the pinned braid.
        for x,y,s,a in [(1027,466,.63,12),(1038,490,.79,-20),(1023,499,.26,-12),(941,524,.63,19),(935,540,.33,14),(931,554,.27,-18)]:
            with group(transform=f'translate({x} {y}) rotate({a}) scale({s})'):
                shape('M-7 -7 Q-4 -12 2 -11 L8 -8 Q10 -1 8 5 Q5 10 -3 8 Q-9 7 -9 2Z','#99505a')
                shape('M-6 -7 Q-1 -11 3 -8 L3 -5 Q-1 -6 -5 -3Z','#c16b69')
        # Right cheek wisp turns back at its end.
        shape('M1296 544 Q1295 570 1295 596 C1299 646 1295 689 1281 719 Q1271 739 1252 745 Q1243 746 1242 736 Q1243 730 1248 727 Q1246 735 1256 734 Q1270 732 1278 718 C1289 687 1291 653 1288 607 Q1286 574 1284 560Z',url('hairSide'),'#785c4f',1.15)
        shape('M1291 569 Q1296 639 1287 690 Q1281 723 1267 733 Q1284 721 1290 697 Q1301 645 1294 591Z','#dfc5a8',opacity=.82)
        line('M1295 592 C1299 639 1296 681 1287 703','#ffdfb5',1.35)
        shape('M1243.1 733.5 Q1246.3 740.9 1257.8 737.1 Q1264.2 736.5 1271.8 730.3 Q1261.8 743.3 1252.8 744.4 Q1242.8 745.2 1243.1 733.5Z','#8c7462')
        line('M1281 720 Q1267 741.9 1250 740.1','#dfbfa2',1.20)

def complexion():
    with layer('portrait','13 · 表情 / face and gaze',transform='translate(-625 -170)'):
        shape(face,url('skin'),'#845e50',1.8)
        with group(clip_path=url('faceCut')):
            # One plane of warm reflected colour runs from the ear to the jaw.
            shape('M982 489 Q1066 491 1104 522 Q1094 554 1105 589 C1110 614 1124 656 1140 683 Q1148 697 1165 707 L1003 694Z','#dfa986')
            shape('M1101 547 C1096 574 1104 602 1112 626 Q1124 661 1142 684 L1135 682 C1113 647 1100 608 1098 580Z','#ffbc9b',filter=url('feather'))
            shape('M1117 457 Q1168 481 1198 456 L1300 450 L1300 510 Q1295 525 1288 530 Q1266 516 1250 523 L1244 515 L1237 517 Q1224 514 1202 515 L1198 507 L1194 512 L1190 505 L1185 509 Q1177 503 1173 495 L1157 505 Q1149 498 1145 494Z','#e9ccaf',opacity=.54)
            ellipse(1127.2,581.0,59.0,43,url('cheek'),transform='rotate(14 1127.2 581)',opacity=.85)
            shape('M1103 568 C1103 588 1109.3 606.8 1113.0 623.3 C1114.3 630.6 1122 652.2 1128.3 662.3 Q1107.2 625.7 1103.2 604.9 Q1098.3 581.5 1103 568Z','#ffa691',opacity=.63,filter=url('feather'))
            ellipse(1263,593,38,29,url('cheek'),transform='rotate(-9 1263 593)',opacity=.75)
            ellipse(1233,607,12,16,url('cheekLight'),opacity=.3)
            # Edge colour blooms into the warm cheek without a vertical seam.
            shape('M988 499 L1056 496 L1060 540 Q1057 578 1068 612 L1052 624 L989 615Z',url('ear'))
        # Lower helix, shallow concha and the short hooked fold seen between the locks.
        shape('M1020.9 535.7 C1025.9 535.8 1034.1 544.8 1038.7 550.2 Q1039.9 552.3 1037.5 554.5 '
              'Q1034.0 557.7 1033.7 559.4 Q1036.1 558.1 1038.6 558.8 Q1039.6 559.4 1037.5 560.9 '
              'C1031.0 565.5 1033.6 569.2 1038.9 573.1 Q1041.0 574.6 1043.7 576.6 '
              'Q1034.2 579.1 1025.5 575.2 C1016.4 571.5 1011.3 562.1 1011.6 552.5 '
              'Q1011.8 542.2 1020.9 535.7Z',url('earInside'),filter=url('gouache'))
        shape('M1006.7 520.8 C1015.1 521.9 1022.9 530.3 1029.5 538.2 Q1036 545.1 1039.6 550.7 '
              'Q1039.9 552.1 1038.3 553.2 Q1034.0 545.8 1027.3 539.4 Q1018.8 529.0 1007.3 523Z','#a77859',filter=url('gouache'))
        shape('M1020.8 536.1 Q1011.4 544.2 1013.7 557.8 C1016.0 569.9 1029.4 576.7 1042.3 575.9 '
              'L1044 577.0 Q1035.1 579.6 1025.2 575.3 C1010.2 568.4 1008.1 552.8 1014.6 542.0 '
              'Q1017.2 538.1 1020.8 536.1Z','#aa7a5c',filter=url('gouache'))
        line('M1039.2 559.3 Q1032.1 564.1 1034.9 568.6 Q1036.6 571.8 1042.4 575.5','#aa785d',1.45,.87,filter=url('gouache'))
        line('M1001 561 Q1003.6 579 1017.8 594.1','#edb995',1.15,.73)
        line('M1021.8 599.1 Q1026.4 604.5 1032.2 600.5','#e9b99f',.86,.69)
        # Darker ink at the nape thins as the jaw enters the light.
        shape('M1044.2 594.2 Q1046.3 593.3 1047.5 597.8 Q1049.6 615.4 1062.2 630.3 '
              'Q1083 652.4 1126.3 676.3 Q1091 657.7 1071.9 641.1 Q1050.6 624.1 1045.7 601.0Z','#865d49')
        line('M1146.8 688.8 Q1160.1 697.2 1174.5 699.8 Q1181.3 701 1189.7 697.5','#ffe4c9',.85,.85)
        line('M1229.9 675.1 C1244 667.9 1257.6 660.1 1263.8 648.2','#af8071',.94,.72)
        # The short brows almost disappear under the blunt fringe.
        shape('M1119.1 474.5 C1133.1 469.2 1148.9 468.7 1164.5 469.3 Q1183.2 469.5 1199 476.0 '
              'Q1180.5 472.7 1164.2 472.6 Q1140.1 472.1 1119.4 476.2Z','#6a523f')
        shape('M1258.6 491.8 Q1276.7 486.5 1291.5 496 Q1277.9 490.2 1264.7 493Z','#705344')
        near_white=('M1101.4 532.7 Q1123.3 519.3 1151.7 516.5 Q1173.7 512.0 1184.9 527.5 '
                    'Q1179.2 546.9 1161.4 555.6 Q1144.7 563.2 1123.8 557.0 Q1114.4 552.0 1101.4 532.7Z')
        far_white=('M1243.7 545.0 Q1253.4 530.7 1267.1 533.0 C1277.9 533.0 1285.6 545.7 1289.1 554.7 '
                   'Q1285.4 571.2 1273.6 578.0 Q1256.8 582.3 1247.0 576.7 Q1243.5 564.7 1243.7 545Z')
        iris1=('M1123.1 520.5 C1121.7 531.0 1121.0 544.2 1124.3 552.4 C1126.2 557.9 1133.5 558.7 1140.0 558.8 '
               'Q1148.5 558.7 1152.7 556.0 C1158.3 549.4 1160.3 529.4 1160.3 515.8 Q1140.3 513.7 1123.1 520.5Z')
        iris2=('M1251.4 536.2 C1248.9 547.2 1247.1 561.7 1247.3 574.3 Q1247.1 578.8 1252.4 579.3 '
               'Q1258.8 580 1261.3 576.0 C1267.2 562.4 1269.6 544.4 1271.2 535.6 Q1261 530.9 1251.4 536.2Z')
        put('<defs>')
        for name,d in [('eyeNear',near_white),('eyeFar',far_white),('irisNear',iris1),('irisFar',iris2)]:
            clip(name,d)
        put('</defs>')
        # A feathered edge at the bottom lets the eye white meet the skin as in the cel.
        ellipse(1156,540,48,24,url('scleraWash'))
        ellipse(1265,557,26,24,url('scleraWash'))
        shape(near_white,url('sclera'));shape(far_white,url('sclera'))
        with group(clip_path=url('eyeNear')):
            shape('M1099 529 Q1126 514 1153 513 Q1174 508 1187 527 L1183 531 Q1172 521.8 1156 523.4 Q1128 524.2 1104 537.7Z','#dbd5d3')
            eye_iris(iris1,'irisNear',1140.7,537.3,1,1)
        with group(clip_path=url('eyeFar')):
            shape('M1241 541 Q1257 525 1271 530 Q1284 533 1293 551 L1289 558 Q1279 540.7 1268 540 Q1255 538.7 1242 548Z','#d7cfcc')
            eye_iris(iris2,'irisFar',1256.9,556.4,.67,1.04)
        # The lids have considerable weight at the crown and a soft taper by the nose.
        shape('M1100.0 535.0 C1100.6 530.1 1107.7 524.4 1116.9 522.2 '
              'C1130 518.4 1148.7 514 1161.2 513.0 C1171.2 511.9 1177.7 514.0 1183.9 521.9 '
              'Q1187.2 525.8 1190.4 523.7 Q1193.2 522.1 1195.8 520.9 Q1192.5 524.5 1188.6 526.5 '
              'L1183.4 529.5 Q1180.3 531.4 1177.3 528.8 Q1171.2 521.2 1160.7 522.1 '
              'C1144.4 522.4 1129.3 525.9 1117.8 529.3 Q1107.7 532.2 1101.5 537.4Z','#342d29')
        shape('M1112 524.8 Q1128.5 518.5 1151.4 515.1 Q1166.3 512.7 1172.8 514.1 '
              'Q1167.1 513.7 1154.4 516.1 Q1131.8 519.4 1112 527.3Z','#69513e',opacity=.7)
        shape('M1243.4 545.5 Q1246.0 537.2 1251.3 534.6 C1258 531.1 1265.6 530.0 1271.5 531.5 '
              'C1278.1 532.5 1284.5 542.1 1287.5 547.6 Q1288.5 550.0 1291.5 546.6 '
              'L1294.0 545.4 Q1292.2 550.0 1288.5 553.2 L1286.4 558.3 '
              'C1282.2 552.4 1276.5 543.4 1270.1 541.9 Q1259.4 539.4 1249.5 546.8 '
              'Q1245.7 548.6 1243.4 545.5Z','#382f27')
        shape('M1248.4 537.5 Q1258 530.9 1267.4 531.5 Q1276.1 531.6 1280.3 537.8 Q1270.5 528.6 1248.4 539.1Z','#66513e',opacity=.73)
        line('M1117.5 516.4 C1132 511.2 1154.9 505.3 1168.8 506.3 Q1177.8 506.9 1184 511.1','#b98271',1.85,.89)
        line('M1121.1 514.6 Q1131.1 511.1 1143.1 508.9','#e6ac83',.87,.88)
        line('M1250.8 527.4 Q1262.2 520.4 1271.8 522.6 Q1281.1 525.4 1287.9 537.4','#bd897b',1.6,.90)
        # Only a hint of lower-lid ink beneath the pale grey iris.
        line('M1128.2 558.6 Q1136.2 560.3 1142.3 559.4','#c3a99a',.80,.6)
        line('M1249.6 579.8 Q1254.0 580.8 1258.4 579.0','#c1a49a',.77,.62)
        for x,y,w,h,angle in [(1126.5,564.1,1.25,2.25,1),(1135.4,565.7,1.35,3.05,-4),
                              (1144.1,567,1.45,2.70,2),(1157.9,565.2,1.06,2.40,-29),
                              (1250.9,587.7,1.05,2.25,-9),(1260.4,588.7,1.32,2.65,-9),(1268.7,589.9,1.32,3.12,-24)]:
            with group(transform=f'translate({x} {y}) rotate({angle})'):
                ellipse(0,0,w*1.55,h*1.09,'#ed9a8c',opacity=.46,filter=url('gouache'))
                ellipse(.14,0,w,h,'#bf7b6c',opacity=.88)
        shape('M1236.7 601.0 Q1238.5 600.7 1238.1 603.0 Q1236.4 608.8 1233.3 616.0 '
              'Q1231.8 617.9 1231.0 615.7 Q1232.3 608.9 1236.7 601Z','#cd8e78')
        line('M1237.4 602.6 L1232.9 614.8','#c57f68',1.03)
        # A small, slightly open, level mouth, just after she hears the camera.
        shape('M1195.8 655.6 C1200.2 654.7 1211.0 654.7 1216 655.5 '
              'C1216.5 659.7 1214.7 663.5 1212.2 664.2 Q1206.8 665.2 1200.2 663.6 '
              'Q1196.2 662.8 1195.8 655.6Z',url('lip'))
        shape('M1195.2 655.5 Q1202.7 654.1 1211.3 654.7 Q1214.6 654.8 1216.7 655.7 '
              'L1215.6 657.8 Q1207.2 657.0 1197.4 657.8 Q1195.3 657.6 1195.2 655.5Z','#734741')
        line('M1201.5 663.3 Q1206.9 664.9 1211.9 663.6','#f5aaa0',.79)

def eye_iris(contour,clip_id,cx,cy,sx,sy):
    """Paint the irregular silver reflection and a single tall catchlight in a clipped iris."""
    shape(contour,url('iris'),'#4b4540',1.04)
    with group(clip_path=url(clip_id)):
        with group(transform=f'translate({cx} {cy}) scale({sx} {sy})'):
            shape('M-16.7 -12 Q-13.8 -19 -4 -20 Q10.6 -22 16.1 -12 Q13 -1 8.0 5.9 Q1.9 11.0 -5.4 9.8 Q-14.6 8.6 -16.1 1.2Z','#57524d')
            shape('M-13.8 8.4 Q-10.7 4.9 -7.7 7.1 Q-2.8 13.5 2.4 8.0 Q6.3 6.5 7.8 1.2 Q12.6 .3 13.0 8.2 Q12.0 14.7 7.5 17.9 Q-1 21.4 -11.8 17.8 Q-15.8 15.3 -13.8 8.4Z','#9b9a94')
            shape('M-12.5 12.7 Q-10.7 9.8 -7.1 11.1 Q-3 14.8 1.2 11.9 Q6.6 6.5 8.2 10.7 Q10.7 13.5 6.8 16.7 Q-0.6 19.7 -9.6 17.0 Q-12.8 16.3 -12.5 12.7Z','#bcbbb6',filter=url('gouache'))
            shape('M-7.2 -22.2 Q1.2 -24.6 7.0 -20.3 Q8.3 -12.7 5.2 -.5 Q3.1 7.4 -2.5 9.4 Q-8.6 9.2 -9.0 2.9 Q-10 -5.8 -7.2 -22.2Z','#3e3a36')
            shape('M-4 -13.3 Q-1.0 -15.1 2.9 -15.6 Q5.1 -15.1 4.7 -12.2 Q4.2 -3.1 1.1 2.4 Q-.8 6.2 -4.2 6.5 Q-6.5 6.9 -6.6 3.1 Q-7.1 -5.5 -4 -13.3Z','#fffefa')
            line('M-9.7 17.5 Q-5.8 19.0 -2.2 18.2','#c9c9c2',.62,.65)
            shape('M-10.9 13.1 Q-9.9 10.7 -8.0 11.4 L-7.1 13.1 Q-9.1 14.7 -10.9 13.1Z','#c7c9c1',opacity=.67)
            shape('M2.8 15.8 Q4.6 14.9 5.3 12.6 Q6.6 13.4 6 15.5 Q4.9 16.8 2.8 15.8Z','#aaa9a3',opacity=.68)

def fringe_and_light():
    with layer('fringe','14 · 前髪 / cut fringe and stray hair',transform='translate(-625 -170)'):
        # Narrow near-side lock crosses the cheek/neck boundary and curls across the collar.
        shape('M1063 545 Q1078 557 1078 582 Q1081 602 1078 634 C1077.3 670.7 1077.2 700.4 1087.0 714.8 Q1090.0 719.8 1093.2 721.3 Q1083.7 720.5 1078.6 710.3 Q1073.0 697.6 1074.8 669 Q1077 637 1073 613 L1069 583 Q1063 566 1063 545Z',url('hairShade'),'#624a40',1.05)
        shape('M1070 565 Q1077 575 1077 609 L1076 649 Q1074 609 1070 595Z','#b18d70',opacity=.67)
        line('M1076 651 Q1073 687 1080 703','#bd977a',.74,.8)
        shape(hair,url('hair'))
        line(hair_front,'#644d40',2.35)
        with group(clip_path=url('hairCut')):
            # The updo turns away from the light to the left of the parting.
            shape('M1017 305 L1055 305 Q1052 344 1056 365 Q1051 392 1059 423 Q1047 450 1048 483 Q1044 523 1055 555 L1062 584 L1042 575 L1013 495Z',url('hairShade'))
            shape('M1039 513 Q1041 453 1068 410 Q1060 436 1065 459 Q1064 516 1076 581 Q1059 584 1044 548Z','#665347')
            shape('M1058 479 Q1068 528 1082 577 Q1091 590 1104 596 L1083 593 L1064 581Z','#705b4b')
            shape('M1105 535 Q1104 573 1118 602 Q1109 597 1104 585Z','#77624e')
            shape('M1134 465 Q1140 439 1151 419 Q1148 440 1151 462 Q1152 482 1155 501 Q1150 496 1148 483Z','#81664f',opacity=.61)
            shape('M1173 421 Q1178 402 1185 386 Q1177 439 1181 476 L1180 496 Q1173 488 1171 475Z','#80624d',opacity=.56)
            shape('M1194 403 Q1198 384 1204 368 Q1197 429 1201 474 L1197 495 L1192 496 Q1192 455 1194 403Z','#8d705b',opacity=.62)
            shape('M1235 514 Q1241 478 1246 445 Q1246 464 1245 486Z','#775b4b',opacity=.72)
            shape('M1261 517 Q1273 468 1272 444 Q1277 459 1275 480 L1269 514Z','#80614d',opacity=.72)
            shape('M1286 422 Q1301 461 1303 496 Q1304 514 1290 530 Q1297 510 1293 474Z','#836650',opacity=.56)
            shape('M1286 602 Q1298 569 1303 550 Q1307 593 1305 607 L1296 616Z','#655043')
            shape('M1307 583 Q1320 609 1335 620 L1348 629 L1315 626 L1303 611Z','#917461')
            shape('M1328 542 Q1331 585 1338 605 L1347 619 Q1347 597 1343 581 Q1350 615 1360 629 L1347 638 L1330 631 Q1332 593 1328 565Z','#735b4b')
            shape('M1341 467 Q1350 503 1353 540 L1364 628 Q1354 615 1352 594Z','#c9a387',opacity=.83)
            ellipse(1202,364,157,72,url('capSheen'),transform='rotate(8 1202 364)',opacity=.53)
            # An uneven arc of skylight across the round crown.
            shape('M1104 344 Q1115 326 1135 319 Q1143 315 1151 315 Q1137 319 1129 328 Q1115 340 1104 344Z',url('hairGlow'),opacity=.63)
            shape('M1126 354 Q1130 344 1141 336 Q1148 330 1154 330 Q1157 331 1154 337 Q1147 346 1138 350 L1132 355 Q1126 359 1126 354Z',url('hairGlow'),opacity=.73)
            shape('M1138 362 C1144 350 1152 343 1161 338 Q1167 336 1169 340 Q1174 336 1176 340 Q1170 351 1160 358 Q1155 361 1151 359 Q1141 365 1138 362Z','#e5bfa3')
            shape('M1151 349 Q1154 343 1160 344 Q1165 341 1169 346 Q1172 350 1168 354 Q1164 359 1159 360 Q1154 359 1152 356 Q1149 354 1151 349Z','#fbe3c5',filter=url('gouache'))
            shape('M1166 365 Q1174 350 1182 347 Q1185 346 1184 350 Q1180 358 1172 366 Q1167 369 1166 365Z','#dfb99e')
            shape('M1181 370 Q1185 357 1191 352 Q1194 349 1195 353 Q1193 363 1186 369Z','#d0a98e',opacity=.79)
            shape('M1199 389 Q1199 379 1205 365 Q1211 353 1215 358 Q1217 360 1213 370 Q1208 385 1204 390Z','#d9b397')
            shape('M1211 390 Q1214 376 1220 364 Q1222 359 1225 361 Q1228 363 1227 367 Q1230 362 1234 366 Q1239 368 1243 365 Q1247 364 1254 368 Q1259 368 1261 373 Q1268 376 1270 382 Q1271 387 1266 390 Q1265 396 1260 395 Q1251 390 1245 392 Q1231 392 1223 389 Q1214 397 1211 390Z','#dfb99f',filter=url('gouache'))
            shape('M1228 377 Q1232 370 1240 372 Q1246 369 1254 373 Q1259 375 1261 381 Q1262 385 1256 386 Q1250 389 1244 386 Q1234 388 1228 384 Q1226 381 1228 377Z','#fae2c5',filter=url('gouache'))
            shape('M1271 362 Q1274 357 1280 363 Q1289 369 1294 380 L1298 389 Q1295 391 1291 386 Q1286 385 1284 379 Q1277 374 1271 362Z',url('hairGlow'))
            shape('M1285 359 Q1295 362 1299 372 Q1303 376 1299 377 Q1293 375 1285 365Z','#e9c8a9',opacity=.80)
            # A few long subdued ribbons turn the cap; the short blunt tips stay legible.
            for d,c,w,op in [
                ('M1066 325 Q1093 310 1132 306','#c7a48a',1.0,.76),
                ('M1077 338 Q1100 319 1124 314','#d1ab8d',.7,.72),
                ('M1070 396 Q1086 365 1109 345','#c4a28a',1.15,.72),
                ('M1070 415 Q1090 369 1124 343 Q1140 331 1148 326','#846453',.96,.75),
                ('M1062 475 Q1065 430 1081 399','#bf9a7c',1.25,.60),
                ('M1066 511 Q1064 479 1072 444','#b7947c',.86,.69),
                ('M1077 546 Q1071 516 1074 488','#c49e80',.73,.72),
                ('M1090 570 Q1085 538 1093 504','#d0ab8e',.82,.64),
                ('M1112 502 Q1116 465 1131 428','#be9980',1.12,.62),
                ('M1129 466 Q1137 434 1151 413','#d3af91',.72,.57),
                ('M1150 469 Q1151 435 1167 395','#b38c72',.85,.70),
                ('M1162 458 Q1171 410 1184 380','#d1ad91',.86,.55),
                ('M1186 454 Q1186 422 1194 395','#b28b73',.79,.67),
                ('M1207 465 Q1205 425 1210 403','#b79177',.81,.68),
                ('M1223 475 Q1226 446 1226 420','#c49d81',.82,.60),
                ('M1256 472 Q1262 432 1255 405','#bb9479',.92,.62),
                ('M1276 328 Q1307 365 1320 413','#d9b79a',.95,.75),
                ('M1298 382 Q1315 422 1320 470','#cba78c',1.23,.65),
                ('M1311 409 Q1328 460 1334 517','#cfaa8a',.8,.64),
                ('M1308 475 Q1314 502 1311 542','#b38d73',.92,.75),
                ('M1321 536 Q1320 574 1326 596','#d7b394',.86,.69),
                ('M1341 518 Q1341 559 1348 591','#bd987d',1.12,.78)]:
                line(d,c,w,op*.42)
        # Variable-width ink on the principal hair separations.
        for d,c in [
            ('M1063 445 C1072 389 1115 332 1165 312 Q1134 320 1107 348 Q1071 386 1063 430Z','#735744'),
            ('M1105 536 Q1109 484 1136 414 Q1145 392 1152 381 Q1120 450 1109 515Z','#745b48'),
            ('M1148 475 Q1147 453 1157 420 Q1150 454 1150 482Z','#725745'),
            ('M1175 462 Q1179 402 1191 374 Q1182 412 1177 464Z','#775b48'),
            ('M1188 479 Q1189 424 1201 375 Q1192 419 1191 478Z','#705642'),
            ('M1202 487 Q1201 455 1204 438 Q1204 463 1205 489Z','#795d49'),
            ('M1247 477 Q1248 451 1249 437 Q1252 460 1248 486Z','#725846'),
            ('M1273 469 Q1277 447 1275 432 Q1280 451 1275 476Z','#785b46'),
            ('M1246 337 Q1277 362 1290 408 Q1300 452 1301 496 Q1299 458 1287 409 Q1275 369 1246 338Z','#755744'),
            ('M1298 537 Q1306 500 1304 470 Q1306 450 1306 438 Q1310 472 1308 495 Q1306 522 1298 537Z','#795e4b'),
            ('M1300 577 Q1308 553 1312 537 Q1310 560 1300 585Z','#6d5547'),
            ('M1064 509 Q1062 548 1072 581 Q1064 574 1061 554Z','#56483c')]:
            shape(d,c)
        # Fine rim of sun along the silhouette and tiny tips at the fringe.
        line('M1038 325 C1065 301 1108 291 1146 294 Q1204 297 1245 320 Q1290 344 1315 393','#f9ddba',2.5)
        line('M1314 392 Q1336 428 1344 474 C1352 520 1353 582 1362 630','#ebc9a6',1.8)
        line('M1206 510 Q1223 509 1234 512 M1248 514 L1259 514 M1303 608 Q1326 623 1336 625','#caa185',.82,.72)
        line('M1098 564 Q1102 590 1103 594 M1116 593 L1118 599','#c8a184',.76)
        # Three flyaways only. The ends taper to zero instead of capping in a circle.
        shape('M1351 515 C1357 546 1354 580 1368 609 C1355 584 1356 556 1351 522Z','#a58a74')
        shape('M1293 369 Q1309 385 1316 406 Q1305 383 1293 371Z','#d4b89b')
        shape('M1055 322 Q1079 295 1121 292 Q1084 298 1057 321Z','#d8b799',opacity=.88)
        # The original cel lets a short, fine arc of each brow show through the fringe.
        shape('M1119.7 475.2 C1133.4 469.3 1151.4 468.5 1164.9 469.4 Q1185.3 469.7 1200.1 475.8 '
              'Q1181.6 471.9 1164.7 471.8 Q1141.6 470.8 1120.0 476.4Z','#5d493a',opacity=.88)
        shape('M1258.2 490.9 Q1270.0 487.8 1279.5 490.3 Q1289.2 492.4 1297.0 498.4 '
              'Q1286.6 493.2 1278.7 492.3 Q1267.0 490.4 1259.4 492.5Z','#604936',opacity=.89)
        # A short outer continuation crosses the very edge of the nearer lock.
        # The arch itself sits below the fringe. Both ends taper with the lash line.
        shape('M1100.2 536.7 Q1100.8 531.8 1104.9 528.0 Q1111.0 524.1 1118.8 521.9 '
              'L1118.5 529.0 Q1107.8 531.8 1101.7 537.0 Q1100.7 538.3 1100.2 536.7Z','#493a2e')
        shape('M1115.3 524.0 Q1116.2 522.1 1117.1 521.1 Q1117.6 522.8 1118.4 523.1Z','#654b37')

def camellia(warm=True):
    gradid='camGold' if warm else 'camRed'
    if warm:
        shade,deep,base,mid,edge,light,shine,inner=('#d79d43','#b98038','#f5c257','#ffd16a','#c28c3a','#ffe299','#fff0b3','#f7c457')
    else:
        shade,deep,base,mid,edge,light,shine,inner=('#ac4b49','#904444','#cb6152','#e18267','#a54e47','#e99776','#ffc397','#be584e')
    silhouette=('M-51 8 C-58 0 -53 -12 -49 -19 Q-50 -32 -39 -39 Q-33 -47 -22 -48 '
                'Q-13 -55 -4 -51 Q7 -58 17 -51 Q26 -51 33 -42 Q47 -36 47 -24 '
                'Q57 -15 55 -2 Q61 7 53 17 Q57 29 44 36 Q39 46 25 47 '
                'Q18 53 8 51 Q-3 59 -14 53 Q-27 56 -33 45 Q-48 44 -48 32 Q-58 24 -51 8Z')
    shape(silhouette,shade,deep,1.65)
    petals=[
        ('M-48 -16 Q-52 -29 -40 -37 Q-33 -46 -21 -45 Q-14 -53 -4 -49 Q3 -45 6 -39 Q-8 -35 -23 -19 L-41 2 Q-50 -6 -48 -16Z',base),
        ('M-12 -41 Q-7 -54 3 -52 Q10 -57 18 -49 Q28 -51 33 -41 Q42 -39 43 -29 Q47 -20 39 -12 L18 9 Q9 -13 -12 -41Z',mid),
        ('M31 -33 Q45 -34 47 -21 Q57 -14 53 -3 Q58 9 50 16 Q48 32 33 33 Q20 39 8 26 Q29 8 30 -9Z',url(gradid)),
        ('M4 27 Q18 29 34 22 Q50 20 52 11 Q57 26 44 34 Q40 45 27 45 Q15 54 8 48 Q-4 55 -12 48 L-23 36Z',shade),
        ('M-42 7 Q-41 24 -26 27 Q-13 34 2 28 Q13 24 23 16 Q29 27 21 36 Q17 46 3 47 Q-6 55 -16 51 Q-24 53 -31 44 Q-45 45 -46 32 Q-56 24 -50 15Z',url(gradid)),
        ('M-44 -19 Q-32 -34 -17 -33 Q-7 -38 3 -28 Q13 -26 16 -15 Q18 -2 6 10 Q-6 19 -21 20 Q-31 24 -40 16 Q-52 17 -53 6 Q-56 -1 -50 -10Z',base),
        ('M-26 -16 Q-18 -31 -5 -33 Q6 -40 16 -32 Q23 -31 26 -22 Q34 -15 27 -4 Q22 4 11 10 Q2 12 -4 19 L-18 8Z',url(gradid)),
        ('M15 -15 Q25 -21 28 -12 Q34 -7 29 3 Q27 13 14 20 Q1 31 -15 30 Q-29 31 -37 23 Q-43 20 -42 13 Q-32 17 -23 15 Q-11 12 -4 7Z',mid),
        ('M-38 -5 Q-32 -15 -22 -17 Q-17 -22 -10 -16 Q-2 -13 2 -5 Q7 2 0 7 Q-8 13 -19 14 Q-27 18 -33 12 Q-42 8 -38 -5Z',inner)]
    for d,col in petals: shape(d,col,edge,.93)
    # Broken rims are soft reflected gold, with hairline veins following each cup.
    for d,w,op in [
        ('M-45 -22 Q-43 -32 -32 -36 Q-28 -41 -21 -42',1.6,.92),
        ('M-17 -46 Q-9 -50 -3 -47 M5 -48 Q12 -52 16 -47',1.3,.96),
        ('M30 -39 Q39 -36 41 -28 M47 -17 Q53 -13 50 -6',1.55,.86),
        ('M-47 18 Q-50 26 -44 30 M-39 37 Q-36 42 -30 41',1.3,.83),
        ('M-26 46 Q-21 52 -14 48 M-5 46 Q12 46 18 38',1.4,.78),
        ('M-34 18 Q-29 24 -20 24 Q-4 26 9 16',1.35,.89),
        ('M-19 -25 Q-11 -32 -4 -30 Q3 -34 9 -29',1.16,.92),
        ('M16 -28 Q23 -28 23 -21 M-35 -4 Q-30 -13 -22 -14',1.15,.90)]:
        line(d,light,w,op*.68)
    for d in ['M-47 3 Q-43 -6 -36 -10','M34 -24 Q36 -13 29 -4','M31 27 Q40 28 45 23','M-29 35 Q-17 41 -6 37','M8 -30 Q15 -23 15 -13','M-29 -31 Q-25 -31 -22 -29','M-29 9 Q-25 4 -21 3','M17 29 Q9 33 3 34']:
        line(d,edge,.63,.43)
    if warm:
        # Translucent folds of the silk petals, warm in the cup and pale along a turned edge.
        shape('M-39 -12 Q-33 -28 -20 -30 Q-12 -32 -4 -24 Q-17 -27 -29 -16 Q-37 -11 -40 -1Z',url('petalLustre'))
        shape('M-21 29 Q-3 33 12 21 Q24 15 29 4 Q26 17 17 25 Q-4 41 -21 35Z',url('petalFold'),opacity=.8)
        shape('M-17 42 Q-5 48 10 40 Q21 35 26 28 Q22 38 8 46 Q-6 54 -17 49Z',url('petalLustre'),opacity=.85)
        shape('M27 -36 Q40 -35 40 -24 Q42 -13 32 -3 Q38 -15 35 -26Z',url('petalLustre'),opacity=.8)
        line('M-30 19 Q-17 24 -3 17 M26 -18 Q29 -6 16 3','#fff0b2',.9,.8)
        # Slender red-gold stamens give the yellow camellia its original asymmetry.
        for i,(x,y,angle,h) in enumerate([(-14,5,-34,13),(-10,4,-17,15),(-7,4,8,19),(-4,5,26,17),(-3,8,42,16),(-9,8,50,12),(-13,9,59,9)]):
            with group(transform=f'translate({x} {y}) rotate({angle})'):
                shape(f'M-1.1 3 Q-2 -4 -.3 {-h+3} L1.3 {-h+3} Q.6 -4 1.2 1Z','#c56d42')
                ellipse(0,-h+3,2.8,4.25,'#d47a3e',stroke='#ac5f39',stroke_width=.88)
                ellipse(-.65,-h+2.35,.94,1.47,'#efb663')
        shape('M-17 9 Q-10 7 -7 -1 Q-5 -5 -3 -4 Q-2 1 -9 8 Q-13 12 -17 11Z','#c4773b')
        dot(-15,9,2.2,'#e79e4e')
    else:
        for d in ['M-17 4 Q-16 -8 -6 -11 Q0 -10 -2 -3 Q-6 4 -17 7','M-22 12 Q-6 14 6 1 Q11 -4 13 -12','M-27 21 Q-12 25 2 18']:
            line(d,light,1.3,.79)
    for x,y in [(-34,-37),(37,-29),(-29,42),(-20,-16)]:
        ellipse(x,y,1.3,.7,shine,opacity=.9)

def ume_pin(x,y,sz,rot,cream=True):
    with group(transform=f'translate({x} {y}) rotate({rot}) scale({sz})'):
        shade='#c9ae99' if cream else '#673b64'
        for j in range(5):
            with group(transform=f'rotate({j*72+[1,-7,0,5,2][j]})'):
                shape('M-2 1 Q-7 -2 -11 -10 Q-14 -20 -9 -24 Q-5 -28 -1 -25 Q8 -29 11 -21 Q15 -12 7 -4 L2 1Z','#f6ebd5' if cream else url('velvet'),shade,.88)
                shape('M-1 0 Q-7 -10 -6 -18 Q-5 -9 -1 -6 Q1 -10 5 -15 Q3 -8 2 -3Z','#d7bd9f' if cream else '#995180',opacity=.77)
                line('M-9 -20 Q-6 -24 -2 -22','#fff8e5' if cream else '#e5a0bb',1.0,.9)
        for k in range(7):
            a=k*2.399;rad=2*sqrt(k)
            dot(rad*cos(a),rad*sin(a),1.7,'#ac7952' if cream else '#ddb66f')
            dot(rad*cos(a)-.4,rad*sin(a)-.6,.60,'#ffe4a5')

def orange_pin(x,y,sz):
    rng=Random(993)
    with group(transform=f'translate({x} {y}) rotate(-22) scale({sz})'):
        for n,rr,off in [(13,32,7),(11,25,16),(9,17,6),(7,10,15)]:
            for j in range(n):
                with group(transform=f'rotate({j*360/n+off+rng.uniform(-4,4):.2f})'):
                    val=rr*rng.uniform(.91,1.06)
                    shape(f'M-3 -2 Q-10 {-val*.6:.1f} -6 {-val*.9:.1f} Q-3 {-val-1.5:.1f} -.8 {-val+1:.1f} Q2 {-val-3:.1f} 5 {-val+1:.1f} Q10 {-val*.8:.1f} 3 -3Z',url('chryOrange'),'#b36c45',.88)
                    line(f'M0 -6 Q2 {-val*.67:.1f} .5 {-val*.85:.1f}','#ffd28a',.84,.82)
        for j in range(9):
            a=j*2.4;rr=sqrt(j)*1.8
            dot(rr*cos(a),rr*sin(a),1.8,'#c87842')

def ornament():
    with layer('kanzashi','15 · 花簪 / silk camellias and buds',transform='translate(-625 -170)'):
        for x,y,sc,angle in [(1027,466,.86,16),(1038,491,.83,-13),(1022,498,.33,6)]:
            with group(transform=f'translate({x} {y}) rotate({angle}) scale({sc})'):
                shape('M-8 -4 Q-8 -11 -1 -11 Q5 -12 8 -9 L10 -1 Q10 5 6 9 Q0 11 -7 7Z','#964851')
                shape('M-5 -6 Q-2 -10 4 -8 Q7 -5 6 0 Q3 5 -3 3Z','#ba6060',opacity=.79)
        # Subdued shadow cast by the floral mount onto the pinned hair.
        shape('M1061 347 Q1070 350 1078 363 Q1087 386 1066 406 Q1063 421 1041 433 Q1014 452 988 446 Q974 469 967 482 Q953 489 943 485 L944 466 Q972 421 973 389Z','#4c3b36',opacity=.26)
        # A couple of folded leaves are almost hidden inside the mount.
        for x,y,s,ang in [(945,436,.48,-47),(1028,345,.67,29),(958,490,.41,-105)]:
            with group(transform=f'translate({x} {y}) rotate({ang}) scale({s})'):
                shape('M0 0 Q-9 -16 -3 -34 Q4 -49 7 -52 Q15 -27 6 -13Z','#76715d','#6b5c48',1.16)
                line('M1 -3 Q0 -23 6 -44','#c8af78',1.1)
        # A short strand of fine gold wire sits just under the red flower.
        line('M938 481 C926 500 926 521 916 538 Q909 548 912 552','#a67b54',1.46)
        line('M939 480 Q927 506 920 525','#f0c785',.85)
        for x,y,s in [(926,504,3.0),(922,516,2.55),(918,528,2.2)]:
            dot(x,y,s,'#b88d59');dot(x-.5,y-.7,s*.42,'#f4d49d')
        with group(transform='translate(944 477) rotate(21) skewX(-8) scale(.60 1.02)'):
            camellia(False)
        ume_pin(965,454,.45,13,False)
        ume_pin(962,467,.37,54,False)
        ume_pin(977,446,.32,-24,False)
        ume_pin(1023,341,.64,9)
        # This orange flower is mostly hidden in the frontal frame.
        orange_pin(968,361,.79)
        ume_pin(1058,375,.78,-19)
        ume_pin(1062,389,.48,18)
        with group(transform='translate(994 384) rotate(-22) skewX(-4) scale(1.04 .99)'):
            camellia(True)
        # Very small vermilion beads show where the ornament joins the dark hair.
        for x,y,rx in [(962,411,2.0),(1038,414,2.3),(1042,410,1.7)]:
            dot(x,y,rx,url('berry'))
        line('M939 382 Q940 367 949 357','#fff0b0',.9,.88)

def foreground():
    with layer('first-snow','16 · 風花 / snow in sunlight'):
        # The ED's translucent, turquoise-edged flecks echo at the margins.
        # Their scale and opacity keep the gaze uninterrupted.
        for x,y,s,a,op in [(903,173,.74,24,.53),(103,566,.67,21,.53),(918,938,.46,27,.38),(18,881,.26,31,.37),(1023,723,.79,28,.40)]:
            with group(transform=f'translate({x} {y}) rotate({a}) scale({s})',opacity=op,filter=url('sparkBlur')):
                shape('M-9 23 C-17 10 -9 -23 0 -39 Q9 -57 17 -53 Q26 -42 22 -17 Q19 11 7 25 Q-3 37 -9 23Z','#a8d7d7',opacity=.52)
                shape('M-8 16 Q-5 34 10 15 Q20 -2 22 -25 Q24 -7 17 11 Q11 31 -1 34 Q-10 36 -10 24Z','#69c6d0',opacity=.79)
                shape('M-4 -13 Q1 -33 9 -43 Q14 -47 14 -39 Q9 -20 2 -12Z','#f7f3df',opacity=.59)
        r=Random(311)
        for x,y,z,op in [(237,302,1.5,.76),(308,171,1.0,.6),(795,364,1.7,.66),(756,529,2.1,.77),(293,650,1.7,.59),(751,737,1.8,.82),(864,808,1.9,.71),(838,1142,2.8,.71),(173,1149,1.8,.7),(136,769,2,.66),(913,325,1.6,.72),(340,109,2.1,.72),(482,97,1.3,.62),(395,250,1,.68),(727,446,1.2,.67),(186,930,1.1,.72),(256,1133,1.6,.65),(793,926,.8,.70),(914,956,1.2,.63)]:
            snow_speck(x,y,z,'#fff8e9',op,r)

def draw():
    out.clear()
    put('<?xml version="1.0" encoding="UTF-8"?>')
    put('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="3072" height="3840" viewBox="0 0 1024 1280" role="img" aria-labelledby="title desc" stroke-linecap="round" stroke-linejoin="round">')
    put('<title id="title">雪中回眸 · 真栖</title>')
    put('<desc id="desc">《脑洞学生会》ED 同人插画。真栖披着珊瑚色振袖，在积雪的鸟居前回望。人物参照三张原片截图，构图、衣袖下缘及冬庭按竖幅补绘。依睁眼原帧重绘眉眼、耳部与下颌，并以连续衣片修整领肩、袖褶和带结。图形由贝塞尔路径、渐变和程序化织纹组成。</desc>')
    definitions();flower_defs()
    background();garden_and_ema();torii();rope_and_snow();atmosphere()
    ground_kimono();braid_and_neck();near_kimono();obi_bow()
    pinned_hair();complexion();fringe_and_light();ornament();foreground();signature()
    put('</svg>')

# ---- Artist's mark and the timed drawing edition ----------------------------
# Coordinates stay in the same space as the original illustration.
SIGN_DATE = '2026.12.02'
AUTOGRAPH = ('M34 5 C27 -1 9 8 3 24 C-2 37 5 41 16 36 C26 32 35 19 35 14 '
              'C35 10 24 18 18 26 C24 23 32 21 41 20 C35 27 28 44 16 48 '
              'C8 51 5 47 10 42 C18 36 33 33 42 27 Q47 24 50 18 '
              'C52 14 50 12 48 15 Q45 21 52 19 Q61 16 57 21 '
              'C53 26 49 36 57 31 Q62 28 67 22 C72 15 80 16 79 20 '
              'C75 15 64 21 63 28 Q62 35 69 31 Q74 28 80 20 '
              'C78 25 74 33 80 32 Q87 31 92 24 C96 18 102 16 103 19 '
              'Q104 21 101 22 Q102 16 97 20 C90 24 86 32 92 34 '
              'Q100 37 109 27 C114 24 120 20 119 18 C117 15 110 20 106 27 '
              'C101 36 109 38 118 34 C127 30 133 25 142 23')
NUMBER_STROKES = {
    '0':'M3.1 .6 C.55 .7 .05 4.1 .55 6.65 C1.02 9.25 4.1 9 5.05 6.8 C6.2 4.45 6.3 .25 3.1 .6',
    '1':'M.85 2.5 L3.2 .7 L3.05 8.15 M.95 8.2 L5.05 8.15',
    '2':'M.55 2.25 Q1.45 .12 3.7 .7 C6.45 1.55 5.15 3.7 3.2 5.35 L.5 8.25 L5.45 8.05',
    '6':'M5.05 1.1 Q2.4 -.1 1.05 3.3 Q-.35 7.65 2.8 8.4 Q5.2 8.8 5.55 6.15 Q5.55 3.65 3.45 3.7 Q1.7 3.65 .72 5.05',
    '.':'M2.1 7.78 l.08 .24'}
def signature():
    with layer('grace-sign','17 · Grace / 2026.12.02'):
        with group(transform='translate(830 1180)',stroke_linecap='round',stroke_linejoin='round'):
            # Parallel inks keep a narrow pen readable on the snow and the gatepost.
            for col,width,op in [('#ffeed0',5.15,.80),('#594047',2.85,1)]:
                line(AUTOGRAPH,col,width,op,**{'data-sign':'name'})
            for index,character in enumerate(SIGN_DATE):
                x=29+index*8.1
                with group(transform=f'translate({fmt(x)} 55) scale(1.14)'):
                    for col,width,op in [('#ffeed0',2.42,.84),('#58434b',1.08,1)]:
                        line(NUMBER_STROKES[character],col,width,op,**{'data-digit':index})

# The light drawing is a selection of the finished contours. It lives only in
# the replay and lifts away as the actual paint for each area reaches the page.
def pencil_paths():
    main='translate(-625 -170)'
    strokes=[]
    def add(t,dt,d,w=1.75,off=40,transform=main,tone='#816b60'):
        strokes.append((t,dt,d,w,off,transform,tone))
    # These segments follow the face in the reverse direction of its closed fill.
    add(0.12,2.18,'M1046 598.6 C1047.5 604.3 1049.2 611.5 1053 618 C1058.3 628.7 1068 637.3 1080 646.3 C1096 657.9 1111 667.7 1130 679.1 C1143 687.8 1156 694.5 1168 698.1 C1176.3 701 1182 700.6 1189 697.8 C1196 695 1208 688 1221 681 C1232 675 1246 668 1254 661 C1260 656 1263 651 1266 643 C1272 632 1276 614 1279 599',2.35)
    add(2.32,.88,'M1046 598.6 Q1045.2 594.4 1042.9 594.4 C1037.8 595.2 1033 603.9 1026.8 603.5 C1018 603 1008.4 586.5 1003.1 574.6 C997.1 561 996 548.5 999 537 C1001.8 526.1 1012.9 514.2 1020.8 511.5 Q1028.1 509.6 1036.8 519.7',1.58)
    add(3.22,.42,'M1020.8 536.1 Q1011.4 544.2 1013.7 557.8 C1016 569.9 1029.4 576.7 1042.3 575.9',1.2)
    add(3.66,1.36,'M1034 326 C1060 300 1112 289 1146 294 C1202 295 1251 313 1283 344 Q1323 385 1338 444 C1350 490 1354 565 1362 631',2.02,44)
    add(5.04,2.17,'M1362 631 '+hair_front.split('1362 631 ',1)[1],1.69,44)
    add(7.23,.55,'M1063 445 C1072 389 1115 332 1165 312',1.24,44)
    add(7.83,.52,'M1246 337 Q1277 362 1290 408 Q1300 452 1301 496',1.18,44)
    add(8.38,.80,'M1100 535 C1100.6 530.1 1107.7 524.4 1116.9 522.2 C1130 518.4 1148.7 514 1161.2 513 C1171.2 511.9 1177.7 514 1183.9 521.9 Q1187.2 525.8 1190.4 523.7',2.5,40.2,tone='#625254')
    add(9.18,.52,'M1123.1 520.5 C1121.7 531 1121 544.2 1124.3 552.4 C1126.2 557.9 1133.5 558.7 1140 558.8 Q1148.5 558.7 1152.7 556 C1158.3 549.4 1160.3 529.4 1160.3 515.8',1.46,40.2)
    add(9.76,.53,'M1243.4 545.5 Q1246 537.2 1251.3 534.6 C1258 531.1 1265.6 530 1271.5 531.5 C1278.1 532.5 1284.5 542.1 1287.5 547.6',2.38,40.2,tone='#625254')
    add(10.32,.42,'M1251.4 536.2 C1248.9 547.2 1247.1 561.7 1247.3 574.3 Q1247.1 578.8 1252.4 579.3 Q1258.8 580 1261.3 576 C1267.2 562.4 1269.6 544.4 1271.2 535.6',1.3,40.2)
    add(10.78,.22,'M1237.4 602.6 L1232.9 614.8',1.46)
    add(11.06,.32,'M1195.2 655.5 Q1202.7 654.1 1211.3 654.7 Q1214.6 654.8 1216.7 655.7',1.7)
    add(11.45,.48,'M1295 592 C1299 639 1296 681 1287 703 Q1278 738 1251 742',1.43,38)
    add(11.97,.66,'M938 498 Q918 515 914 541 C902 571 916 601 941 618 Q957 634 988 629 L1007 636 Q1033 636 1049 616',1.68,38)
    cam='translate(-625 -170) translate(994 384) rotate(-22) skewX(-4) scale(1.04 .99)'
    red='translate(-625 -170) translate(944 477) rotate(21) skewX(-8) scale(.60 1.02)'
    petal='M-51 8 C-58 0 -53 -12 -49 -19 Q-50 -32 -39 -39 Q-33 -47 -22 -48 Q-13 -55 -4 -51 Q7 -58 17 -51 Q26 -51 33 -42 Q47 -36 47 -24 Q57 -15 55 -2 Q61 7 53 17 Q57 29 44 36 Q39 46 25 47 Q18 53 8 51 Q-3 59 -14 53 Q-27 56 -33 45 Q-48 44 -48 32 Q-58 24 -51 8Z'
    add(12.66,.75,petal,1.62,48.2,cam)
    add(13.43,.44,'M-44 -19 Q-32 -34 -17 -33 Q-7 -38 3 -28 Q13 -26 16 -15 Q18 -2 6 10 Q-6 19 -21 20 Q-31 24 -40 16 Q-52 17 -53 6',1.05,48.2,cam)
    add(13.91,.58,petal,1.46,48.2,red)
    add(14.51,.49,'M1046 626 Q1048 675 1042 722 M1149 701 L1139 731',1.4,25)
    add(15.05,.82,collar,1.85,28.5)
    add(15.91,.59,shoulder_seam,1.42,34)
    add(16.54,.9,'M1249.4 948.3 '+'C1270.3'+sleeve.split('C1270.3',1)[1].split('L1100 1488')[0],1.95,34)
    add(17.47,.62,'M1062.4 990.3 C1063 1047.4 1066.5 1095.1 1074.1 1140.2 Q1089.7 1222.8 1092.3 1260.2 Q1095.5 1301.6 1093.8 1330.2 C1091.7 1385.3 1093.2 1431 1100 1488',1.50,34)
    add(18.10,.67,bow_left,1.7,36.4)
    add(18.81,.84,bow_right,1.85,36.4)
    add(19.68,.54,bow_low,1.40,36.4)
    add(20.26,.38,'M901 979 C931 943 962 895 988 837 M904 983 Q939 969 956 933',1.09,36.4)
    add(20.66,.48,'M1126.6 1217.3 C1184.3 1248.5 1258.5 1269.9 1310 1275 Q1318.5 1276.1 1322.1 1271.6',1.30,34)
    add(21.17,.54,'M1257.9 1227.6 C1274 1242 1301.8 1257.7 1321.9 1271.1 Q1373.7 1300 1428.4 1324.4',1.32,34)
    add(21.75,.71,snow_crest,1.2,34,tone='#ac8e7a')
    return strokes

# Each brush is either a wash following a surface, an outline from the real path,
# or a small pigment mark. All masks are transient; the settled SVG is the print.
def painting_schedules():
    return {'far-silk':(21.9,26.1),'nape':(22.7,26.3),'shoulder':(24.3,28.0),
            'furisode':(26.0,34.15),'obi-musubi':(29.7,36.95),'back-hair':(34.0,38.6),
            'portrait':(35.7,41.6),'fringe':(38.35,44.5),'kanzashi':(42.0,49.45)}
def paper_washes():
    # Brushes follow the slope of a roof, grain of a post and sag of sacred straw.
    return {
      'winter-distance':(47.3,51.7,230,[
        'M-50 120 Q350 30 1110 110','M1095 260 Q600 147 -70 260',
        'M-45 434 Q449 300 1070 410','M1060 560 Q548 468 -50 585',
        'M-80 745 Q530 624 1100 755','M1070 901 Q565 806 -60 930',
        'M-65 1070 Q470 996 1090 1086','M1060 1250 Q600 1160 -55 1302']),
      'haiden':(49.0,54.5,169,[
        'M-70 524 Q420 445 1110 479','M1100 587 Q460 530 -65 650',
        'M-50 773 Q405 612 1090 726','M1080 851 Q430 770 -50 924',
        'M-55 1061 Q479 938 1090 985','M1095 1125 Q562 1062 -70 1186',
        'M-50 1315 Q530 1200 1080 1275']),
      'winter-garden':(52.0,56.4,160,[
        'M-60 1233 Q177 1116 407 1133','M972 1003 Q944 1140 830 1222',
        'M1110 1268 Q733 1228 498 1231','M-40 1055 Q184 979 353 1062',
        'M1068 879 Q922 854 776 1007','M-75 941 Q127 847 215 868']),
      'vermilion-gate':(53.25,59.15,135,[
        'M62 -38 Q28 601 -20 1333','M965 -38 Q985 568 1033 1318',
        'M-70 154 Q484 264 1091 149','M1110 89 Q574 197 -67 81',
        'M-44 12 Q487 97 1091 17','M1120 211 Q540 351 -57 223']),
      'lanterns':(56.3,59.1,142,['M146 477 Q163 550 155 629','M844 420 Q854 500 864 548']),
      'shimenawa':(56.8,61.45,135,['M32 180 Q234 317 507 331 Q821 345 1000 132',
                                  'M74 280 Q428 491 829 352','M931 237 Q740 465 298 451']),
      'air':(60.5,62.9,430,['M-100 834 Q463 464 1111 72','M1145 490 Q534 772 -65 1233',
                                 'M-60 583 Q435 235 1117 -77','M-80 1431 Q560 1030 1120 764'])}

_REPLAY_NS='http://www.w3.org/2000/svg'
def replay_svg():
    import xml.etree.ElementTree as ET
    n=lambda tag:'{'+_REPLAY_NS+'}'+tag
    ET.register_namespace('',_REPLAY_NS)
    ET.register_namespace('xlink','http://www.w3.org/1999/xlink')
    ET.register_namespace('inkscape','http://www.inkscape.org/namespaces/inkscape')
    root=ET.fromstring('\n'.join(out))
    root.set('id','picture');root.set('width','1024');root.set('height','1280')
    root.set('data-length','84.3')
    defs=ET.Element(n('defs'));root.insert(2,defs)
    def node(parent,tag,**a):
        return ET.SubElement(parent,n(tag),{k.replace('_','-'):str(v) for k,v in a.items()})
    def animate(parent,attr,start,dt,a,b):
        return node(parent,'animate',attributeName=attr,begin=f'{start:.4f}s',dur=f'{max(.03,dt):.4f}s',
                    **{'from':a,'to':b,'fill':'freeze'})
    def show(e,start):
        e.set('visibility','hidden')
        node(e,'set',attributeName='visibility',to='visible',begin=f'{start:.4f}s',fill='freeze')
    def ink(e,start,dt):
        e.set('pathLength','1');e.set('stroke-dasharray','1.002 1.02');e.set('stroke-dashoffset','1.012')
        show(e,start);animate(e,'stroke-dashoffset',start,dt,'1.012','0')
    def grow(e,start,dt):
        opacity=e.get('opacity','1');e.set('opacity','0')
        animate(e,'opacity',start,dt,0,opacity)
    def make_mask(ident,x,y,width,height,stroke_width,paths,start,finish):
        m=node(defs,'mask',id=ident,maskUnits='userSpaceOnUse',maskContentUnits='userSpaceOnUse',
               x=x,y=y,width=width,height=height)
        span=finish-start
        for j,d in enumerate(paths):
            p=node(m,'path',d=d,fill='none',stroke='white',stroke_width=stroke_width,stroke_linecap='round')
            step=span/(len(paths)+.22)
            ink(p,start+j*step,step*1.20)
        # Also restores the faint antialias fringe after the last wash.
        end=node(m,'rect',x=x,y=y,width=width,height=height,fill='white')
        grow(end,finish-.18,.18)
        return 'url(#'+ident+')'
    for ident,(a,b,w,paths) in paper_washes().items():
        g=root.find(f"{n('g')}[@id='{ident}']")
        g.set('mask',make_mask('paint-'+ident,-45,-40,1114,1360,w,paths,a,b))
    def shapes(g):
        if g.tag in [n(t) for t in ('defs','clipPath','pattern','filter')]:return
        if g.tag in [n(t) for t in ('path','rect','ellipse','circle','use')]:
            yield g;return
        for c in list(g):yield from shapes(c)
    # Broad ground pigments get a brush pass before creases, dyes and small glints.
    areas={'skin':(985,360,338,355),'hair':(1014,284,358,355),'bun':(895,300,264,343),
           'sleeve':(939,780,518,729),'robe':(928,706,449,796),'obi':(954,944,381,309),
           'collar':(899,699,411,309),'bowPaper':(808,786,241,497)}
    base=0
    for ident,(a,b) in painting_schedules().items():
        g=root.find(f"{n('g')}[@id='{ident}']")
        leaves=list(shapes(g));weights=[]
        for e in leaves:
            f=e.get('fill','');key=f[5:-1] if f.startswith('url(#') else ''
            w=21 if key in areas else 2.4 if e.tag==n('use') else 1.8 if e.tag==n('path') and len(e.get('d',''))>140 else 1
            weights.append(w)
        clock=a; tick=(b-a)/sum(weights)
        for e,w in zip(leaves,weights):
            t=clock;port=w*tick;clock+=port
            f=e.get('fill','');key=f[5:-1] if f.startswith('url(#') else ''
            if e.get('d','').startswith('M-4 -13.3'):  # the two catchlights are the last marks on the face
                grow(e,63.46 if base==0 else 64.24,.48);base+=1;continue
            if key in areas and not e.get('transform') and e.tag==n('path'):
                x,y,ww,hh=areas[key];sw=ww*.285;paths=[]
                for j in range(6):
                    xx=x+ww*(j+.08)/5.38
                    if j%2==0: paths.append(f'M{fmt(xx-ww*.11)} {y} Q{fmt(xx+ww*.14)} {fmt(y+hh*.50)} {fmt(xx+ww*.04)} {y+hh}')
                    else: paths.append(f'M{fmt(xx+ww*.04)} {y+hh} Q{fmt(xx+ww*.14)} {fmt(y+hh*.50)} {fmt(xx-ww*.11)} {y}')
                uid='wash-'+ident+'-'+str(leaves.index(e))
                e.set('mask',make_mask(uid,x-18,y-18,ww+36,hh+36,sw,paths,t,t+max(.8,port*1.65)))
            elif f=='none' and e.tag==n('path') and e.get('stroke'):
                ink(e,t,min(.76,max(.20,port*3.2)))
            else:
                grow(e,t,min(.68,max(.21,port*2.3)))
    # A few flakes have their original geometry and opacity; each settles separately.
    sn=root.find(f"{n('g')}[@id='first-snow']")
    for j,e in enumerate(list(sn)):
        grow(e,60.8+3.6*j/max(1,len(sn)-1),.45)
    pencil=node(root,'g',id='pencil',fill='none',stroke_linecap='round',stroke_linejoin='round')
    for start,dt,d,sw,end,tr,col in pencil_paths():
        g=node(pencil,'g',transform=tr)
        p=node(g,'path',d=d,stroke=col,stroke_width=sw)
        ink(p,start,dt);animate(g,'opacity',end-.36,.55,1,0)
    sign=root.find(f"{n('g')}[@id='grace-sign']")
    for p in sign.iter(n('path')):
        if p.get('data-sign'):ink(p,72.25,2.16)
        else:ink(p,74.57+int(p.get('data-digit'))*.155,.19)
    # A paper ground belongs to the replay only. The closed original viewBox
    # also trims off-canvas construction when a film camera pulls back.
    page_clip=node(defs,'clipPath',id='sheet-edge');node(page_clip,'rect',x=0,y=0,width=1024,height=1280)
    scene=ET.Element(n('g'),{'id':'drawing','clip-path':'url(#sheet-edge)'})
    node(scene,'rect',x=0,y=0,width=1024,height=1280,fill='#f6f1e8')
    for child in list(root):
        if child.tag==n('g'):root.remove(child);scene.append(child)
    root.append(scene)
    return ET.tostring(root,encoding='unicode')

def replay_page(svg):
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>雪中回眸 · 逐笔回放</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f1e8;color:#503e38;font:16px system-ui,sans-serif;display:grid;justify-items:center}
main{width:min(100%,78vh);padding:10px 18px 0}svg{display:block;width:100%;height:auto;max-height:85vh}footer{width:min(490px,90%);display:flex;gap:14px;align-items:center;margin:15px 0}
button{background:#604a42;color:#fff7e6;font:inherit;border:0;border-radius:6px;padding:6px 14px}input{flex:1;min-width:30px;accent-color:#985b48}output{font-variant-numeric:tabular-nums;font-size:.85em}
</style><main>"""+svg+"""</main><footer><button id="toggle">暂停</button><input id="seek" type="range" min="0" max="84.3" step=".04" value="0" aria-label="绘制进度"><output id="now">0:00</output></footer>
<script>
const art=document.getElementById("picture"), seek=document.getElementById("seek"), toggle=document.getElementById("toggle"), now=document.getElementById("now");
const end=Number(art.dataset.length);function timeText(t){return Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0")}
function update(){let t=Math.min(end,art.getCurrentTime());if(t>=end&&!art.animationsPaused())art.pauseAnimations();seek.value=t;now.value=timeText(t);toggle.textContent=t>=end?"重播":art.animationsPaused()?"播放":"暂停";requestAnimationFrame(update)}
toggle.onclick=()=>{if(art.getCurrentTime()>=end){art.setCurrentTime(0);art.unpauseAnimations()}else if(art.animationsPaused()){art.unpauseAnimations()}else{art.pauseAnimations()}};
seek.oninput=()=>{art.setCurrentTime(Number(seek.value))};update();
</script></html>"""

def main():
    import argparse
    parser=argparse.ArgumentParser(description='绘制《雪中回眸》，或生成可离线播放的逐笔回放。')
    parser.add_argument('output',nargs='?',type=Path,help='静态 SVG，或 --replay 模式的 HTML / SVG')
    parser.add_argument('--replay',action='store_true',help='按真实曲线和色层生成逐笔回放')
    args=parser.parse_args()
    target=args.output or (Path(__file__).with_name('雪中回眸-逐笔回放.html') if args.replay else Path(__file__).with_suffix('.svg'))
    draw()
    if args.replay:
        animation=replay_svg()
        if target.suffix.lower()=='.html':content=replay_page(animation)
        elif target.suffix.lower()=='.svg':content=animation
        else:parser.error('回放请使用 .html 或 .svg 扩展名')
    else:content='\n'.join(out)
    target.write_text(content+'\n',encoding='utf-8')

if __name__=='__main__':
    main()
