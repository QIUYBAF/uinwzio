"""Optional registered local expression replacement for straight RGBA art.

A patch stores already-painted replacement RGB, with binary alpha as the
artist-approved support (not opacity). Feathering belongs in the artwork RGB.
The original character alpha, geometry and all pixels outside support are
unchanged. This is not segmentation, automatic facial registration or a rig.
"""
import numpy as np

def apply_registered_rgb(base, patch, xy):
    """Copy base and replace RGB inside a binary, registered patch support."""
    base,patch=np.asarray(base),np.asarray(patch)
    if any(a.ndim!=3 or a.shape[2]!=4 or a.dtype!=np.uint8 for a in (base,patch)):
        raise ValueError('expected uint8 straight RGBA arrays')
    x,y=xy
    if not isinstance(x,(int,np.integer)) or not isinstance(y,(int,np.integer)):
        raise ValueError('registration must be integer pixel coordinates')
    h,w=patch.shape[:2]
    if h<1 or w<1 or x<0 or y<0 or x+w>base.shape[1] or y+h>base.shape[0]:
        raise ValueError('patch outside base canvas')
    if np.any((patch[...,3]!=0)&(patch[...,3]!=255)):
        raise ValueError('support must be binary; bake feathered RGB into patch')
    out=base.copy();roi=out[y:y+h,x:x+w];m=patch[...,3]==255
    if np.any(m&(roi[...,3]==0)):
        raise ValueError('patch attempts to paint outside character alpha')
    roi[m,:3]=patch[m,:3]
    return out
