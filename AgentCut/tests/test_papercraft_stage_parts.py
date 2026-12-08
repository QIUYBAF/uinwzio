import numpy as np
import pytest
cv2 = pytest.importorskip('cv2')
from agentcut.papercraft_stage import Camera, Surface, Stage, premul, plane_from_reference, depth_dof
from agentcut.papercraft_parts import Part, PartRig, Pose, split_alpha, over, state_index


def camera(pos=(0,0,0)):
    return Camera(pos, [[100,0,50],[0,100,40],[0,0,1]])


def flat(color,z,extent=1,mode='opaque',name='quad'):
    rgba=np.empty((8,8,4),np.uint8);rgba[:]=color
    return Surface(name,premul(rgba),[[-extent,-extent,z],[extent,-extent,z],[extent,extent,z],[-extent,extent,z]],mode)


def test_reference_roundtrip():
    cam=camera();r=(10,12,90,65);q=plane_from_reference(cam,r,(0,0,1),3)
    np.testing.assert_allclose(cam.project(q),[[10,12],[90,12],[90,65],[10,65]],atol=1e-9)


def test_parallax_near_moves_more():
    c0=camera();c1=camera((.2,0,0));p=np.array([[0.,0,2],[0.,0,5]])
    delta=(c0.project(p)-c1.project(p))[:,0];assert delta[0]>delta[1]>0


def test_nonplanar_rejected():
    with pytest.raises(ValueError,match='nonplanar'):
        Surface('bad',premul(np.full((4,4,3),255,np.uint8)),[[-1,-1,3],[1,-1,3],[1,1,4],[-1,1,3]])


def test_near_plane_rejected():
    with pytest.raises(ValueError,match='near plane'):camera().project([[1,1,.01]])


def test_depth_order_independent():
    a=flat((220,40,20,255),3,name='back');b=flat((20,40,220,255),2,name='front')
    x,d,_=Stage([a,b]).render(camera(),100,80);y,e,_=Stage([b,a]).render(camera(),100,80)
    np.testing.assert_array_equal(x,y);np.testing.assert_array_equal(d,e);np.testing.assert_array_equal(x[40,50],[20,40,220]);assert d[40,50]==2


def test_cutout_window_shows_background():
    a=flat((200,170,50,255),4,name='outdoor');b=flat((40,50,80,255),2,mode='cutout',name='facade')
    b.texture[2:6,2:6]=0
    img,d,_=Stage([a,b]).render(camera(),100,80)
    np.testing.assert_array_equal(img[40,50],[200,170,50]);assert d[40,50]==4
    np.testing.assert_array_equal(img[40,12],[40,50,80])


def test_shadow_blend_preserves_depth():
    bg=flat((200,200,200,255),3,name='wall');sh=flat((0,0,0,128),2.9,mode='blend',name='shadow')
    img,d,_=Stage([bg,sh]).render(camera(),100,80);assert 98<=img[40,50,0]<=101;assert d[40,50]==3


def test_opaque_occludes_shadow():
    bg=flat((200,200,200,255),3,name='wall');sh=flat((0,0,0,128),4,mode='blend',name='shadow')
    img,_,_=Stage([bg,sh]).render(camera(),100,80);assert img[40,50,0]==200


def test_opaque_alpha_rejected():
    with pytest.raises(ValueError,match='opaque surface has alpha'):flat((200,100,50,128),2)


def test_dof_zero_is_identity():
    x=np.random.default_rng(3).integers(0,255,(16,16,3),dtype=np.uint8);d=np.full((16,16),3,np.float32)
    np.testing.assert_array_equal(depth_dof(x,d,100,3,0),x)


def test_split_exact_reconstruction():
    x=np.random.default_rng(4).integers(0,255,(13,17,4),dtype=np.uint8);x=premul(x);m=np.indices(x.shape[:2])[1]<7
    a,b=split_alpha(x,m);np.testing.assert_array_equal(over(b,a),x)


def test_rig_neutral_reconstruct():
    a=np.zeros((20,20,4),np.uint8);a[4:18,3:15]=[100,80,70,255];m=np.indices(a.shape[:2])[1]<7
    hair,body=split_alpha(a,m);rig=PartRig((20,20),[Part('hair',hair,flexible=True),Part('body',body)])
    np.testing.assert_array_equal(rig.render(),a)


def test_rigid_body_unchanged_when_hair_bends():
    hair=np.zeros((40,20,4),np.uint8);hair[2:36,2:8]=[120,100,130,255]
    body=np.zeros((40,20,4),np.uint8);body[9:39,12:18]=[80,120,40,255]
    rig=PartRig((20,40),[Part('hair',hair,flexible=True,hold_side='right'),Part('body',body)])
    a=rig.render();b=rig.render({'hair':Pose(bend=4)})
    assert np.any(a!=b);np.testing.assert_array_equal(a[9:39,12:18],b[9:39,12:18])


def test_held_root_and_seam_do_not_move():
    hair=np.zeros((20,20,4),np.uint8);hair[:,0:]=[110,100,50,255];hair[:2,4:7]=[200,0,0,255];hair[12:15,-1]=[10,150,30,255]
    rig=PartRig((20,20),[Part('hair',hair,flexible=True,hold_side='right')]);a=rig.render();b=rig.render({'hair':Pose(bend=5)})
    np.testing.assert_array_equal(a[0],b[0]);np.testing.assert_array_equal(a[:,-1],b[:,-1])


def test_parent_rigid_transform():
    a=premul(np.full((5,5,3),160,np.uint8));r=PartRig((30,30),[Part('p',a,pivot=(10,10)),Part('c',a,origin=(15,10),parent='p')]);M=r.transforms({'p':Pose(angle=90),'c':Pose(dx=2)})
    np.testing.assert_allclose(M['c']@np.array([15.,10,1]),[10,17,1],atol=1e-8)


def test_expression_override_and_states():
    a=premul(np.full((10,10,3),100,np.uint8));b=premul(np.full((10,10,3),200,np.uint8));r=PartRig((10,10),[Part('face',a)])
    np.testing.assert_array_equal(r.render(textures={'face':b}),b);assert [state_index(x) for x in [0,.5,1]]==[0,1,2]


def test_bend_on_rigid_part_rejected():
    a=premul(np.full((5,5,3),100,np.uint8));r=PartRig((10,10),[Part('body',a)])
    with pytest.raises(ValueError,match='invalid pose'):r.render({'body':Pose(bend=1)})
