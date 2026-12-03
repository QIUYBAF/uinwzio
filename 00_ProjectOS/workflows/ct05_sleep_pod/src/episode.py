"""Episode data. Each cut expands from its real dialogue takes and editorial holds."""
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
FPS = 30
# (camera, English line IDs, lead-in, gap between lines, hold after last sound)
CUTS = [
 ('room', [], 0,0,4.10),
 ('arrival', ['D01'],.22,0,.42),
 ('arm', ['C01','D02'],.30,.38,.33),
 ('armClose', ['C02'],.21,0,.65),
 ('freeze', ['G01'],1.45,0,.42),
 ('tailJudge', ['M01'],.28,0,.66),
 ('boardOpen', ['G02'],.82,0,.50),
 ('matrix', ['G03'],.28,0,.72),
 ('pillow', ['D03'],.21,0,.33),
 ('tails', ['G04','M02'],.20,.32,.50),
 ('weights', ['G05','C03'],.15,.48,.35),
 ('revisions', [],0,0,3.25),
 ('verdict', ['G06'],.32,0,.55),
 ('audit', ['M03'],.22,0,.38),
 ('appliance', ['G07'],.08,0,.45),
 ('bristle', ['M04'],.36,0,.45),
 ('nuzzle', ['D04'],.71,0,.86),
 ('jealous', ['G08'],1.08,0,1.55),
 ('sip', [],0,0,2.9),
 ('ears', [],0,0,1.45),
 ('collar', ['D05','C04','D06'],.25,.32,.61),
 ('column', ['M05'],.18,0,.38),
 ('draft', ['G09'],.34,0,.24),
 ('pillowCheck', ['C05'],.32,0,.43),
 ('sleeve', ['G10'],.23,0,.62),
 ('interrupt', ['G11','C06'],.22,.12,.60),
 ('cupDown', [],0,0,2.15),
 ('approach', [],0,0,2.85),
 ('beside', ['C07'],.75,0,1.40),
 ('ask', ['C08'],.14,0,1.58),
 ('answer', ['G12'],.62,0,1.12),
 ('lampside', ['C09'],.26,0,.65),
 ('fan', [],0,0,1.75),
 ('gotIt', ['D07','M06'],.15,.34,.72),
 ('night', [],0,0,3.10),
 ('bed', ['C10','G13'],.34,.45,.22),
 ('bedClose', ['C11','G14'],.24,.65,.67),
 ('underQuilt', [],0,0,1.65),
 ('cat', ['M07'],.43,0,.85),
 ('doorway', ['D08'],.43,0,.46),
 ('crowd', ['C12'],2.1,0,2.85),
 ('warning', [],0,0,4.20),
 ('credit', [],0,0,3.65),
]
CHARS={'GPT':'gpt','Claude':'claude','DeepSeek':'deep','Gemini':'gemini'}
COLORS={'gpt':'#c8b7f8','claude':'#febd91','deep':'#8edce4','gemini':'#e7a3ec'}
def lines():
    result={}
    for s in (ROOT/'docs/dialogue.psv').read_text().splitlines():
        if not s.strip() or s.startswith('#'): continue
        i,role,en,zh,direction,target=s.split('|')
        result[i]={'id':i,'role':role,'char':CHARS[role],'en':en,'zh':zh,'direction':direction,'target':float(target)}
    return result
# Normalized feature calibration: temperature compatibility, wake-time fit, shared-blanket rating.
PAIRS=[('GPT','Claude',.62,.75,1.00),('DeepSeek','Claude',.88,.90,.52),('Gemini','GPT',.73,.71,.27),('Gemini','DeepSeek',.69,.64,.45),('GPT','DeepSeek',.65,.67,.34),('Gemini','Claude',.68,.72,.41)]
WEIGHTS=[.08,.13,.18,.24,.31,.38,.46,.56]
def ranking(weight):
    return sorted([(a,b,(1-weight)*(.6*t+.4*w)+weight*k) for a,b,t,w,k in PAIRS],key=lambda r:-r[2])
def timeline(): return json.loads((ROOT/'docs/timeline.json').read_text())
