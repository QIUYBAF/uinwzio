"""Numerical and raster regression tests for the independent camera25d module."""
import json, math, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from agentcut.camera25d import (Camera, Scene, billboard_from_reference, ground_quad,
    parse_path, preset_path, projection_matrix, render_frame, render_video, sample_path, vec)

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'examples'/'camera25d'))
from make_demo import create

@pytest.fixture(scope='module')
def demo(tmp_path_factory):
    root=tmp_path_factory.mktemp('camera25d'); create(root); return root

def camera(z=0,x=0): return Camera(np.array([x,1.35,z]),640,360,48,.40)

def test_projection_homography_agrees():
    c=camera(.3,.2); o=np.array([-1.,.1,5.]); u=np.array([2.,.3,.5]); v=np.array([.1,-.3,-1.])
    m=projection_matrix(c,o,u,v)
    for a,b in [(0,0),(.3,.7),(1,1)]:
        h=m@np.array([a,b,1]); assert np.allclose(h[:2]/h[2],c.project(o+a*u+b*v),atol=1e-10)

def test_reference_layout_exact():
    c=camera(); o,u,v=map(np.array,billboard_from_reference([100,80,240,160],6,c))
    assert np.allclose(c.project([o,o+u,o+u+v,o+v]),[[100,80],[340,80],[340,240],[100,240]],atol=1e-10)

@pytest.mark.parametrize('z',[0,.24,.48])
def test_ground_roundtrip_and_decal_rigid(z):
    c=camera(z); o,u,v=map(np.array,ground_quad(.3,4,.2,.37,17)); points=np.array([o,o+u,o+u+v,o+v]); projected=c.project(points)
    assert np.all(points[:,1]==0)
    recovered=np.array([c.unproject_ground(x,y) for x,y in projected])
    assert np.max(np.abs(recovered-points))<1e-10
    assert np.linalg.norm(u)==pytest.approx(.2); assert np.linalg.norm(v)==pytest.approx(.37)

def test_dolly_near_and_far_gain():
    c0,c1=camera(),camera(.48)
    def width(c,z):
        a,b=c.project([[0,1,z],[1,1,z]]); return b[0]-a[0]
    gains=[width(c1,z)/width(c0,z) for z in (3.1,6.1,24)]
    assert gains[0]>gains[1]>gains[2]>1
    assert gains==pytest.approx([z/(z-.48) for z in (3.1,6.1,24)])

def test_truck_parallax():
    a,b=camera(),camera(x=.55)
    displacements=[abs(b.project([0,1,z])[0]-a.project([0,1,z])[0]) for z in (3.1,6.1,24)]
    assert displacements[0]>displacements[1]>displacements[2]
    assert displacements==pytest.approx([a.focal*.55/z for z in (3.1,6.1,24)])

def test_static_and_reverse_raster(demo):
    static,push,pull=[Scene.load(demo/f'{name}.json') for name in ('static','push','pull')]
    for t in (0,.2,.5,1):
        a=render_frame(push,t,320,180); b=render_frame(pull,1-t,320,180)
        assert np.array_equal(a,b)
        assert np.array_equal(render_frame(static,t,320,180),render_frame(static,0,320,180))
    assert np.array_equal(render_frame(static,0,320,180),render_frame(push,0,320,180))
    assert not np.array_equal(render_frame(push,0,320,180),render_frame(push,1,320,180))

def test_book_hinge_rigidity_and_cover(demo):
    s=Scene.load(demo/'book.json'); by_id={p.id:p for p in s.surfaces}; page=by_id['page_turn']
    p0=page.corners(0); cover=by_id['cover_l'].corners(0)
    for t in np.linspace(0,1,101):
        p=page.corners(t); assert np.allclose(p[[0,3]],p0[[0,3]],atol=1e-12)
        assert np.linalg.norm(p[1]-p[0])==pytest.approx(1.06,abs=1e-12)
        assert np.linalg.norm(p[2]-p[1])==pytest.approx(1.42,abs=1e-12)
        assert np.array_equal(cover,by_id['cover_l'].corners(t))
    assert page.corners(.5)[1,1]==pytest.approx(.94+1.06)
    assert page.corners(1)[1,0]==pytest.approx(-1.06)
    assert not np.array_equal(render_frame(s,0,320,180),render_frame(s,.5,320,180))

def make_scene(root,surfaces,cam=None):
    for name,color in [('red',(255,0,0,255)),('blue',(0,0,255,255)),('green',(0,255,0,128))]:
        Image.new('RGBA',(8,8),color).save(root/f'{name}.png')
    return Scene({'version':1,'background':[0,0,0],'camera':cam or {'position':[0,0,0],'horizon':.5,'vfov':60},'surfaces':surfaces},root)

def surf(id,tex,o,u,v,order=0): return dict(id=id,texture=tex+'.png',origin=o,u=u,v=v,order=order)

def test_actual_depth_not_authored_order(tmp_path):
    # Two opaque crossing quads. Red is nearer left; blue is nearer right.
    s=make_scene(tmp_path,[surf('r','red',[-2,1,3],[4,0,4],[0,-2,0],9),surf('b','blue',[-2,1,7],[4,0,-4],[0,-2,0],-9)])
    im=np.array(render_frame(s,0,200,120))
    assert tuple(im[60,83])==(255,0,0); assert tuple(im[60,117])==(0,0,255)

def test_transparency_and_coplanar_decals(tmp_path):
    a=surf('base','blue',[-2,2,4],[4,0,0],[0,-4,0],0)
    b=surf('decal','green',[-1,1,4],[2,0,0],[0,-2,0],1)
    im=np.array(render_frame(make_scene(tmp_path,[b,a]),0,100,100))
    assert tuple(im[50,50])==(0,128,127)

@pytest.mark.parametrize('path',[[{'t':0,'position':[0,0,0]},{'t':0,'position':[0,0,1]}],[{'t':1.1,'position':[0,0,0]}],[{'t':0,'position':[0,0,0]}]*25])
def test_bad_keys_rejected(path):
    with pytest.raises(ValueError): parse_path(path,'position',lambda p:vec(p,'pos'))

def test_path_easing_and_hard_cut():
    p=parse_path(preset_path('slow_push',[0,0,0],1),'position',lambda p:vec(p,'pos'))
    assert sample_path(p,.25)[2]==pytest.approx((1-math.cos(math.pi/4))/2)
    c=parse_path([{'t':0,'degrees':0},{'t':.7,'degrees':90,'cut':True}],'degrees',float)
    assert sample_path(c,.699)==0; assert sample_path(c,.7)==90

def test_near_plane_preflight(tmp_path):
    s=make_scene(tmp_path,[surf('r','red',[-1,1,.2],[2,0,0],[0,-2,0])],{'position':[0,0,0],'preset':'slow_push','distance':.3})
    with pytest.raises(ValueError,match='frame.*r.*near plane'): s.preflight(5,100,100)

def test_billboard_spec(tmp_path):
    Image.new('RGBA',(16,8),'red').save(tmp_path/'b.png')
    s=Scene({'version':1,'camera':{'position':[0,0,0]},'reference':{'width':100,'height':100,'position':[0,0,0]},'surfaces':[{'id':'b','texture':'b.png','billboard':{'rect':[10,20,40,20],'depth':5}}]},tmp_path)
    assert np.allclose(s.camera(0,100,100).project(s.surfaces[0].corners(0)),[[10,20],[50,20],[50,40],[10,40]])

@pytest.mark.skipif(not shutil.which('ffmpeg') or not shutil.which('ffprobe'),reason='FFmpeg tools unavailable')
def test_video_and_no_overwrite(demo,tmp_path):
    s=Scene.load(demo/'push.json'); p=tmp_path/'proxy.mp4'
    receipt=render_video(s,p,160,90,12,.25); assert receipt['frames']==3
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=width,height,nb_read_frames,pix_fmt','-of','json',str(p)]))['streams'][0]
    assert (data['width'],data['height'],data['nb_read_frames'],data['pix_fmt'])==(160,90,'3','yuv420p')
    with pytest.raises(FileExistsError): render_video(s,p,160,90,12,.25)

# Optics 1.1: optical math plus actual raster/encoder checks.
from agentcut.camera25d import aperture_disk
from copy import deepcopy


def spec_at(demo,name='static'):
    return json.loads((demo/f'{name}.json').read_text())


def dolly_spec(demo,direction='push'):
    s=spec_at(demo)
    s['camera'].update(preset='dolly_zoom',direction=direction,position=[0,1.35,-2.4],distance=2.4,
                       size_lock={'target':{'surface':'traveller','uv':[.5,.5]},'reference_t':1 if direction=='push' else 0})
    return s


def test_dolly_size_lock_and_reverse(demo):
    push=Scene(dolly_spec(demo),demo); pull=Scene(dolly_spec(demo,'pull'),demo)
    subject=push.by_id['traveller']; reference=push.camera(1,640,360).project(subject.corners(1))
    for t in np.linspace(0,1,21):
        c=push.camera(t,640,360); d=pull.camera(1-t,640,360)
        assert np.allclose(c.project(subject.corners(t)),reference,atol=1e-9)
        assert c.vfov==pytest.approx(d.vfov); assert np.allclose(c.position,d.position)
        assert push.focus_distance(t)==pytest.approx(6.1-c.position[2])
    assert push.camera(0,640,360).vfov < push.camera(1,640,360).vfov
    for t in (0,.5,1):
        assert np.array_equal(render_frame(push,t,320,180),render_frame(pull,1-t,320,180))
    def span(sid,t):
        c=push.camera(t,640,360); points=c.project(push.by_id[sid].corners(t)); return points[1,0]-points[0,0]
    assert span('foreground_tree',1)>span('foreground_tree',0)
    assert span('mountains',1)<span('mountains',0)


def test_fov_path_and_reference(demo):
    s=spec_at(demo); s['camera']['fov_path']=[{'t':0,'vfov':40},{'t':1,'vfov':80,'easing':'linear'}]
    sc=Scene(s,demo)
    assert sc.camera(.25,640,360).vfov==50
    c=sc.camera(0,640,360); assert c.hfov==pytest.approx(math.degrees(2*math.atan(640/(2*c.focal))))
    assert sc.camera(0,640,360).focal>sc.camera(1,640,360).focal


def test_follow_hinged_anchor(demo):
    s=spec_at(demo,'book'); s['camera']['focus']={'target':{'surface':'page_turn','uv':[.8,.2]}}
    next(x for x in s['surfaces'] if x['id']=='page_turn')['hinge']['axis']=[0,1,0]
    sc=Scene(s,demo)
    axial=[sc.focus_distance(t)+sc.camera(t,640,360).position[2] for t in (0,.5,1)]
    assert abs(axial[1]-axial[0])>.5
    for t in np.linspace(0,1,11):
        o,u,v=sc.by_id['page_turn'].geometry(t)
        assert sc.focus_distance(t)==pytest.approx((o+.8*u+.2*v)[2]-sc.camera(t,640,360).position[2])


def test_focus_pull_and_lens_projection(demo):
    s=spec_at(demo); s['camera']['focus']={'distance_path':[{'t':0,'distance':3.1},{'t':1,'distance':6.1,'easing':'linear'}]}
    sc=Scene(s,demo); assert sc.focus_distance(.5)==pytest.approx(4.6)
    c=sc.camera(0,640,360); focus=sc.focus_distance(.5)
    points=np.array([[1.,0.,focus],[-.4,2.,focus],[0,1.,focus]])
    for x,y in aperture_disk(33):
        a=c.lens_sample(x*.4,y*.4,focus)
        assert np.allclose(a.project(points),c.project(points),atol=1e-10)
        p=np.array([.2,.5,2.]); disp=np.linalg.norm(a.project(p)-c.project(p))
        assert disp==pytest.approx(c.coc_radius(2.,focus,.4)*math.hypot(x,y),abs=1e-10)
        ground=np.array([.5,0.,3.]); assert np.allclose(a.unproject_ground(*a.project(ground)),ground)


def test_focus_plane_raster_exact(tmp_path):
    checker=np.indices((32,32)).sum(0)%2*255
    Image.fromarray(checker.astype('uint8')).convert('RGBA').save(tmp_path/'check.png')
    spec={'version':1,'camera':{'position':[0,0,0],'horizon':.5,'vfov':60},'surfaces':[surf('check','check',[-2,2,4],[4,0,0],[0,-4,0])]}
    a=render_frame(Scene(spec,tmp_path),0,160,120)
    spec['camera'].update(focus={'distance':4},dof={'aperture_radius':.4,'samples':17})
    b=render_frame(Scene(spec,tmp_path),0,160,120)
    assert np.array_equal(a,b)
    spec['camera']['focus']['distance']=8
    blurred=np.array(render_frame(Scene(spec,tmp_path),0,160,120))
    assert np.mean(np.abs(np.diff(blurred.astype(float),axis=1)))<.6*np.mean(np.abs(np.diff(np.array(a).astype(float),axis=1)))


def test_occlusion_aware_foreground_blur(tmp_path):
    front=surf('front','red',[-1,2,2],[1,0,0],[0,-4,0]); rear=surf('rear','blue',[-10,10,6],[20,0,0],[0,-20,0]);
    cam={'position':[0,0,0],'horizon':.5,'vfov':60}
    sharp=np.array(render_frame(make_scene(tmp_path,[front,rear],cam),0,160,120))
    cam.update(focus={'distance':6},dof={'aperture_radius':.4,'samples':33})
    blur=np.array(render_frame(make_scene(tmp_path,[front,rear],cam),0,160,120))
    assert tuple(sharp[60,78])==(255,0,0) and tuple(sharp[60,81])==(0,0,255)
    # A foreground edge actually reveals previously occluded blue background.
    assert 0<blur[60,78,2]<255 and 0<blur[60,81,0]<255
    assert tuple(blur[60,105])==(0,0,255)


def test_zero_aperture_is_legacy(demo):
    s=spec_at(demo); a=Scene(s,demo)
    s['camera'].update(focus={'target':{'surface':'traveller'}},dof={'aperture_radius':0,'samples':65})
    assert np.array_equal(render_frame(a,.5,320,180),render_frame(Scene(s,demo),.5,320,180))


@pytest.mark.parametrize('extra',[
    {'fov_path':[{'t':0,'vfov':121}]},
    {'focus':{'distance':0}},
    {'focus':{'target':{'surface':'absent'}}},
    {'focus':{'target':{'surface':'traveller','uv':[1.1,.5]}}},
    {'dof':{'aperture_radius':.2}},
    {'dof':{'aperture_radius':-.1}},
    {'dof':{'samples':8}},
    {'size_lock':{'target':{'surface':'traveller'}},'fov_path':[{'t':0,'vfov':48}]},
])
def test_invalid_optics(demo,extra):
    s=spec_at(demo); s['camera'].update(extra)
    with pytest.raises(ValueError): Scene(s,demo)


def test_locked_fov_preflight(demo):
    s=spec_at(demo); s['camera']={'path':[{'t':0,'position':[0,1.35,0]},{'t':1,'position':[0,1.35,-20]}],
        'vfov':20,'size_lock':{'target':{'point':[0,0,1]}}}
    sc=Scene(s,demo)
    with pytest.raises(ValueError,match='frame.*optics.*vfov'): sc.preflight(10,640,360)


@pytest.mark.skipif(not shutil.which('ffmpeg'),reason='FFmpeg unavailable')
def test_optics_encode(demo,tmp_path):
    s=dolly_spec(demo); s['camera']['dof']={'aperture_radius':.2,'samples':9}
    p=tmp_path/'optics.mp4'; r=render_video(Scene(s,demo),p,160,90,8,.375)
    assert r['frames']==3 and r['version']=='1.1.0' and r['optics_start']['vfov']<r['optics_end']['vfov']
