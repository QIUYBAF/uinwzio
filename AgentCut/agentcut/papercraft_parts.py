"""Asset-first local cutout animation. Each motion affects only its own RGBA
part, never the complete illustration. Pixels and pivots use reference canvas
coordinates. Parts are premultiplied. Parent transform is rigid and hierarchical.
A pose bends only an isolated flexible part with a fixed root (optional).
"""
from dataclasses import dataclass
import math
import cv2
import numpy as np
from .papercraft_stage import premul

@dataclass(frozen=True)
class Pose:
    angle: float=0.
    dx: float=0.
    dy: float=0.
    bend: float=0.

@dataclass
class Part:
    name: str
    texture: object
    origin: tuple[float,float]=(0,0)
    pivot: tuple[float,float]=(0,0)
    parent: str|None=None
    flexible: bool=False
    hold_side: str|None=None # preserve inner seam when bending a hair part
    def __post_init__(self):
        self.texture=np.ascontiguousarray(self.texture,dtype=np.uint8)
        if self.hold_side not in (None,'left','right'):raise ValueError('invalid seam hold')
        if self.texture.ndim!=3 or self.texture.shape[2]!=4 or min(self.texture.shape[:2])<2 or np.any(self.texture[...,:3]>self.texture[...,3,None]) or not np.isfinite([*self.origin,*self.pivot]).all():raise ValueError('invalid premultiplied part')


def split_alpha(texture,mask):
    """Binary/manual cutout; reconstructs the original exactly at rest.
    Use binary masks with a clean boundary or manually paint overlap/underlay.
    Returns two full-size premultiplied images (part, remainder).
    """
    a=np.asarray(texture,np.uint8);m=np.asarray(mask,bool)
    if a.shape[:2]!=m.shape:raise ValueError('mask shape mismatch')
    p=a.copy();b=a.copy();p[~m]=0;b[m]=0;return p,b


def over(dst,src):
    return np.minimum(255,src.astype(np.uint16)+(dst.astype(np.uint16)*(255-src[...,3,None].astype(np.uint16))+127)//255).astype(np.uint8)

class PartRig:
    def __init__(self,size,parts):
        self.size=tuple(map(int,size));self.parts=list(parts);seen=set()
        if min(self.size)<2:raise ValueError('invalid canvas')
        for p in self.parts:
            if p.name in seen or p.parent is not None and p.parent not in seen:raise ValueError('parts need unique names and preceding parents')
            seen.add(p.name)
    def transforms(self,poses):
        if set(poses)-{p.name for p in self.parts}:raise ValueError('unknown part')
        out={}
        for p in self.parts:
            q=poses.get(p.name,Pose())
            if not np.isfinite([q.angle,q.dx,q.dy,q.bend]).all() or abs(q.angle)>180 or (q.bend and not p.flexible):raise ValueError('invalid pose')
            th=math.radians(q.angle);c,s=math.cos(th),math.sin(th);R=np.array([[c,-s],[s,c]],np.float64);o=np.asarray(p.pivot);T=o-R@o+np.array([q.dx,q.dy]);M=np.eye(3);M[:2,:2]=R;M[:2,2]=T
            if p.parent:M=out[p.parent]@M
            out[p.name]=M
        return out
    def render(self,poses=None,*,textures=None,scale=1.):
        poses=poses or {};textures=textures or {};W,H=self.size;w,h=max(2,round(W*scale)),max(2,round(H*scale));dst=np.zeros((h,w,4),np.uint8);matrices=self.transforms(poses)
        if set(textures)-{p.name for p in self.parts}:raise ValueError('unknown texture override')
        for p in self.parts:
            a=np.asarray(textures.get(p.name,p.texture),np.uint8);ph,pw=a.shape[:2];q=poses.get(p.name,Pose());M=matrices[p.name].copy()
            # Flexible hair tip motion. Root along top edge remains fixed; only
            # isolated part pixels are resampled. Keep displacement within supplied padding.
            if q.bend:
                y,x=np.meshgrid(np.arange(ph,dtype=np.float32),np.arange(pw,dtype=np.float32),indexing='ij');v=np.clip(y/max(1,ph-1),0,1);weight=v*v*(3-2*v)
                if p.hold_side:
                    edge=x if p.hold_side=='left' else pw-1-x
                    d=np.clip(edge/max(1,pw*.33),0,1);weight*=d*d*(3-2*d)
                x=x-np.float32(q.bend)*weight;a=cv2.remap(a,x,y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            M[:2,2]+=M[:2,:2]@np.asarray(p.origin);M[:2]*=scale
            # Tight ROI avoids resampling the whole actor for each part.
            corners=np.array([[0,0,1],[pw,0,1],[pw,ph,1],[0,ph,1]])@M.T;lo=np.floor(corners[:,:2].min(0)).astype(int)-2;hi=np.ceil(corners[:,:2].max(0)).astype(int)+2;x0,y0=np.maximum(lo,[0,0]);x1,y1=np.minimum(hi,[w,h]);
            if x1<=x0 or y1<=y0:continue
            M[:2,2]-=[x0,y0];src=cv2.warpAffine(a,M[:2],(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT);dst[y0:y1,x0:x1]=over(dst[y0:y1,x0:x1],src)
        return dst


def state_index(closure):
    """Three authored states: open / half / closed; no line overlay or iris warp."""
    if not np.isfinite(closure):raise ValueError('invalid expression state')
    return 0 if closure<.28 else 1 if closure<.78 else 2
