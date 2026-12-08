"""Unit tests: stand-alone optional papercraft modules, no external models/network."""
import numpy as np
import pytest
cv2 = pytest.importorskip("cv2")
from agentcut.papercraft_rig import Rig, Bone, Pose, Expression, premultiply, blink_envelope
from agentcut.papercraft_scene import DepthScene, Plane, rectangular_room, suggest_vanishing_point
from agentcut.papercraft_lighting import Light, EnvironmentLight, ambient_occlusion, receiver_mask

def image(w=160,h=90):
    y,x=np.mgrid[:h,:w];return np.stack([x%256,y%256,(x+y)%256],axis=-1).astype(np.uint8)
def rig():return Rig([Bone('head',(.5,.2),(.5,.25),(.4,.3)),Bone('hair',(.5,.2),(.7,.4),(.3,.3),'head')],holds=[(.5,.9,.12)],grid=81)
def texture():
    a=np.zeros((120,80,4),np.uint8);a[20:100,18:62]=[230,160,130,200];return premultiply(a)

def test_identity():
    a=texture();assert np.array_equal(rig().render(a,{}),a)
def test_pose_changes_texture():
    a=texture();out=rig().render(a,{'head':Pose(5,.035,0)});assert not np.array_equal(out,a);assert out.shape==a.shape

def test_skinning_parent():
    a=rig();v=a.field(80,120,{'head':Pose(dx=.025)});assert v[32,35,0]>.001

def test_held_foot():
    r=Rig([Bone('all',(.5,.5),(.5,.5),(2,2))],holds=[(.5,.9,.12)],grid=101);f=r.field(100,100,{'all':Pose(dx=.1)});assert np.linalg.norm(f[90,50])<1e-6

def test_alpha_premul_preserved():
    a=rig().render(texture(),{'head':Pose(4,.015,.01),'hair':Pose(-3)});assert np.all(a[...,:3]<=a[...,3:4]);assert not np.any(a[...,:3][a[...,3]==0])
def test_reject_parent_order():
    with pytest.raises(ValueError):Rig([Bone('b',(.5,.5),(.5,.5),(1,1),'a')])
def test_reject_big_pose():
    with pytest.raises(ValueError):rig().field(80,120,{'head':Pose(90)})
def test_expression_endpoints():
    a=texture();b=a.copy();b[40:50,30:40,:3]=0;m=np.zeros(a.shape[:2],np.float32);m[40:50,30:40]=1;e=Expression(b,m);assert np.array_equal(e.apply(a,0),a);assert np.array_equal(e.apply(a,1),b)
def test_blink_envelope():assert blink_envelope(1,[(1,.1,1)])==1 and blink_envelope(2,[(1,.1,1)])==0

def scene():return DepthScene(image(),[Plane('floor',((0,.6),(1,.6),(1,1),(0,1)),(0,1,0),1.)],vp=(.5,.5),near=.5,far=20,limit=60,seam=0,infer_vp=False)
def test_plane_depth_ground():
    s=scene();p=s.ground_point((.7,.85),1);uv=s.project_source(p);assert np.allclose(uv,[112,76.5]);assert abs(p[1]-1)<1e-9

def test_depth_monotone():
    s=scene();assert s.raw_inv[-1,80]>s.raw_inv[60,80]>s.raw_inv[20,80]
def test_anchor_depth():
    s=DepthScene(image(),[Plane('card',((0,0),(1,0),(1,1),(0,1)),(0,0,1),anchor=(.5,.5,5))],infer_vp=False,seam=0);assert np.allclose(s.raw_inv,.2)
def test_room_generation():
    r=rectangular_room();s=DepthScene(image(),r,infer_vp=False,seam=0,near=.5);assert len(r)==5;assert len(np.unique(s.labels))>=4;assert np.isfinite(s.inv_depth).all()
def test_empty_vp():
    r=suggest_vanishing_point(np.zeros((90,160,3),np.uint8),(.5,.5));assert not r['accepted']
def test_vp_synthetic():
    a=np.zeros((360,640,3),np.uint8);vp=(320,180)
    for u,v in [(0,0),(0,80),(0,300),(0,359),(639,0),(639,85),(639,270),(639,359),(140,0),(490,359),(130,359),(520,0)]:cv2.line(a,(u,v),vp,(255,255,255),2)
    r=suggest_vanishing_point(a,(.51,.49));assert r['accepted'];assert np.linalg.norm(np.array(r['point'])-[.5,.5])<.035

def test_reprojection_identity():
    s=scene();w,h=160,90;K=np.array([[s.focal,0,s.vp[0]],[0,s.focal,s.vp[1]],[0,0,1]]);r,z,l,v=s.reproject([0,0,0],K,w,h);assert np.array_equal(r,s.rgb);assert v.mean()>.97

def test_projection_onto_ground():
    p=np.array([[1,-.5,3],[2,.8,4]]);l=Light();s=l.project(p,offset=1.05);assert np.allclose(s[:,1],1.05);assert np.allclose((s-p)[:,0],(s-p)[:,1]*.56)
def test_flat_ao():assert np.allclose(ambient_occlusion(np.ones((90,160),np.float32)*.1),1.)
def test_ao_boundary():
    a=np.full((90,160),.05,np.float32);a[:,:80]=.3;b=ambient_occlusion(a,radius=6);assert b[45,82]<.99;assert b[45,10]==1

def test_receivers():
    a=np.zeros((10,10),np.uint8);a[5:]=3;b=receiver_mask(a,3,(20,20));assert b[0,0]==0 and b[-1,0]==1

def test_lighting_alpha():
    t=texture();l=EnvironmentLight(scene());a=l.shade(t,np.array([[-.5,-.5,4],[.5,-.5,4],[.5,1,4],[-.5,1,4]]));assert np.array_equal(t[...,3],a[...,3]);assert np.all(a[...,:3]<=a[...,3:4]);assert np.any(a!=t)
def test_shadow_tracks_alpha():
    t=texture();o=EnvironmentLight(scene()).shadow_texture(t);assert np.all(o[...,3][t[...,3]==0]==0);assert o[...,3].max()>0


def test_default_vp_is_locked_even_for_accepted_suggestion(monkeypatch):
    import agentcut.papercraft_scene as module
    monkeypatch.setattr(module, 'suggest_vanishing_point', lambda *a, **k: {'accepted':True,'point':[.6,.55],'support':.9})
    s=DepthScene(image(),[],vp=(.5,.5));assert not s.used_suggestion;assert np.allclose(s.vp,[80,45])
    s=DepthScene(image(),[],vp=(.5,.5),lock_vp=False);assert s.used_suggestion;assert np.allclose(s.vp,[96,49.5])
