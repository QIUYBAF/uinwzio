import numpy as np
import pytest
from agentcut.papercraft_expression import apply_registered_rgb

def sample():
    b=np.arange(9*8*4,dtype=np.uint8).reshape(9,8,4);b[...,3]=255
    p=np.zeros((3,4,4),np.uint8);p[1,1:3]=[7,13,91,255]
    return b,p

def test_rgb_only_and_immutable_outside():
    b,p=sample();old=b.copy();a=apply_registered_rgb(b,p,(2,3));mask=np.zeros(b.shape[:2],bool);mask[4,3:5]=True
    assert np.array_equal(a[~mask],b[~mask]);assert np.array_equal(a[...,3],b[...,3]);assert np.array_equal(b,old);assert np.all(a[4,3:5,:3]==[7,13,91])

def test_empty_support_is_noop():
    b,p=sample();p[...,3]=0;assert np.array_equal(apply_registered_rgb(b,p,(0,0)),b)

@pytest.mark.parametrize('xy',[(-1,0),(7,0),(1,8),(1.2,2)])
def test_invalid_registration(xy):
    b,p=sample()
    with pytest.raises(ValueError):apply_registered_rgb(b,p,xy)

def test_partial_support_rejected():
    b,p=sample();p[0,0,3]=128
    with pytest.raises(ValueError):apply_registered_rgb(b,p,(0,0))

def test_cannot_paint_transparent_character():
    b,p=sample();b[1,1,3]=0
    with pytest.raises(ValueError):apply_registered_rgb(b,p,(0,0))
