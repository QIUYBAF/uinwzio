"""Reproducible optics demos; creates only a fresh test directory."""
import argparse, json, sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from agentcut.camera25d import Scene,render_frame,render_video
from make_demo import create


def create_optics(root):
    old=create(root)
    base=old['static']
    def clone(): return deepcopy(base)
    def dolly(direction):
        s=clone(); s['camera'].update(preset='dolly_zoom',direction=direction,position=[0,1.35,-2.4],distance=2.4,
              size_lock={'target':{'surface':'traveller','uv':[.5,.5]},'reference_t':1 if direction=='push' else 0})
        return s
    push=dolly('push'); pull=dolly('pull')
    rack=clone(); rack['camera'].update(focus={'distance_path':[{'t':0,'distance':3.1},{'t':.15,'distance':3.1},{'t':.85,'distance':6.1},{'t':1,'distance':6.1}]},dof={'aperture_radius':.16,'samples':33})
    follow=dolly('push'); follow['camera']['dof']={'aperture_radius':.16,'samples':33}
    zoom=clone(); zoom['camera']['fov_path']=[{'t':0,'vfov':58},{'t':1,'vfov':42}]
    specs={'dolly_push':push,'dolly_pull':pull,'rack_focus':rack,'dolly_follow_dof':follow,'optical_zoom':zoom}
    for name,s in specs.items(): (root/f'{name}.json').write_text(json.dumps(s,indent=2),encoding='utf-8')
    return specs


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',type=Path,required=True)
    p.add_argument('--render',action='store_true'); p.add_argument('--stills',action='store_true'); args=p.parse_args(); root=args.out.resolve()
    if root.exists() and any(root.iterdir()): p.error('use a new or empty test directory')
    specs=create_optics(root)
    timings={'dolly_push':2.,'dolly_pull':2.,'rack_focus':1.5,'dolly_follow_dof':1.5,'optical_zoom':1.5}
    for name in specs:
        s=Scene.load(root/f'{name}.json'); s.preflight(21,480,270)
        print(name, json.dumps([s.optics(t,480,270) for t in (0,.5,1)]),flush=True)
        if args.stills:
            quality=deepcopy(specs[name])
            if s.aperture_radius: quality['camera']['dof']['samples']=65
            still=Scene(quality,root)
            for t,lab in [(0,'start'),(.5,'mid'),(1,'end')]:
                render_frame(still,t,480,270).save(root/f'{name}_{lab}.png')
        if args.render:
            preview=deepcopy(specs[name])
            if s.aperture_radius: preview['camera']['dof']['samples']=17
            print(render_video(Scene(preview,root),root/f'{name}.mp4',320,180,8,timings[name]),flush=True)
if __name__=='__main__': main()
