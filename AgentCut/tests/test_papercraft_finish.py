import numpy as np
import pytest
cv2=pytest.importorskip('cv2')
from agentcut.papercraft_finish import clean_matte,seam_weight,bend_guarded,blend_expression
from agentcut.papercraft_parts import over

def test_clean_matte_removes_speck_not_strand():
 a=np.zeros((80,80,4),np.uint8);a[10:70,20:50]=[110,50,30,255];a[15:55,19]=[100,20,30,110];a[3,3]=[120,40,50,200];b=clean_matte(a);assert not b[3,3].any();np.testing.assert_array_equal(a[15:55,19],b[15:55,19]);np.testing.assert_array_equal(a[10:70,20:50],b[10:70,20:50])

def test_curved_seam():
 y,x=np.indices((100,100));seam=(45+8*np.sin(y/10)).astype(int);body=x>=seam;fixed=np.zeros((100,100,4),np.uint8);fixed[body]=[90,70,80,255];part=np.zeros_like(fixed);part[(~body)&(x>=6)]=[160,130,150,255];w=seam_weight(fixed[...,3],hold=10,transition=20);a=over(part,fixed)
 for dx in [-8,0,8]:
  b=over(bend_guarded(part,w,dx),fixed);seam_band=(x>=seam-9)&(x<seam+2);np.testing.assert_array_equal(a[seam_band],b[seam_band]);assert np.all(b[body]==fixed[body]);
  if dx:assert np.any(a[~seam_band]!=b[~seam_band])

def test_zero_pose_identity():
 a=np.zeros((20,20,4),np.uint8);a[2:9,2:10]=[50,50,50,80];w=np.ones((20,20),np.float32);np.testing.assert_array_equal(a,bend_guarded(a,w,0))

def test_root_held():
 w=seam_weight(np.zeros((30,30),np.uint8),hold=2,transition=5,root_hold=4,root_transition=10);assert np.all(w[:5]==0) and np.all(w[-1]==1)

def test_premul_invariant():
 a=np.zeros((20,20,4),np.uint8);a[2:15,3:8]=[50,70,80,100];b=bend_guarded(a,np.ones((20,20),np.float32),2.3);assert np.all(b[...,:3]<=b[...,3,None])

def test_states_endpoints():
 a=np.full((5,5,4),30,np.uint8);b=np.full((5,5,4),150,np.uint8);np.testing.assert_array_equal(blend_expression([a,b],0),a);np.testing.assert_array_equal(blend_expression([a,b],1),b);assert blend_expression([a,b],.5).max()==90

def test_bad_weight():
 with pytest.raises(ValueError):bend_guarded(np.zeros((5,5,4),np.uint8),np.full((5,5),2),1)
