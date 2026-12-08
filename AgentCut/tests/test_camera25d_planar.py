import numpy as np
from PIL import Image
import pytest
pytest.importorskip("cv2")
from agentcut.camera25d import Scene,render_frame
from agentcut.camera25d_planar import PlanarRenderer

def scene(tmp_path,dof=False):
    rng=np.random.default_rng(4)
    a=np.zeros((64,96,4),np.uint8);a[...,:3]=rng.integers(50,180,(64,96,3),dtype=np.uint8);a[...,3]=255
    Image.fromarray(a).save(tmp_path/'bg.png')
    a=np.zeros((32,32,4),np.uint8);a[4:-4,4:-4,:3]=[220,50,110];a[4:-4,4:-4,3]=160;Image.fromarray(a).save(tmp_path/'fg.png')
    spec={'version':1,'reference':{'width':96,'height':64,'position':[0,0,0]},'camera':{'position':[0,0,0],'preset':'slow_push','distance':.2},'surfaces':[{'id':'fg','texture':'fg.png','billboard':{'depth':3,'rect':[30,12,32,32]}},{'id':'bg','texture':'bg.png','billboard':{'depth':10,'rect':[-10,-10,116,84]}}]}
    if dof:spec['camera'].update({'focus':{'distance':3},'dof':{'aperture_radius':.12,'samples':9}})
    return spec

def test_pinhole(tmp_path):
    sc=Scene(scene(tmp_path),tmp_path); rr=PlanarRenderer(sc)
    for t in (0,.5,1):
        a=np.asarray(render_frame(sc,t,96,64),dtype=np.int16);b=rr.render(t,96,64).astype(np.int16)
        assert np.mean(np.abs(a-b))<2.0

def test_aperture_is_explicit(tmp_path):
    sc=Scene(scene(tmp_path,True),tmp_path); rr=PlanarRenderer(sc)
    with pytest.raises(ValueError):rr.render(0,96,64)
    assert rr.render(0,96,64,approx_dof=True).shape==(64,96,3)

def test_nonplanar_rejected(tmp_path):
    sp=scene(tmp_path);sp['surfaces'][0].pop('billboard');sp['surfaces'][0].update({'origin':[0,0,3],'u':[1,0,.2],'v':[0,-1,0]})
    with pytest.raises(ValueError):PlanarRenderer(Scene(sp,tmp_path))

def test_locked_projection(tmp_path):
    sp=scene(tmp_path);sp['camera']['size_lock']={'target':{'surface':'fg'}};sc=Scene(sp,tmp_path);rr=PlanarRenderer(sc)
    for t in [0,.5,1]:
        c=sc.camera(t,96,64);assert np.allclose(c.project(sc.by_id['fg'].corners(t)),c.project(sc.by_id['fg'].corners(0)))
    assert np.mean(np.abs(rr.render(0,96,64).astype(float)-rr.render(1,96,64).astype(float)))>1
