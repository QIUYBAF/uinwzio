"""Opt-in limited-animation 2D skinning for illustration cutouts.
Normalized positions relative to texture dimensions; angles in degrees, translations
in normalized x/y. Authored influence ellipses are NOT automatic part segmentation.
Use premultiplied RGBA internally; no changes to the AgentCut core renderer.
"""
from dataclasses import dataclass
import math
import numpy as np
import cv2

@dataclass(frozen=True)
class Bone:
    name: str
    pivot: tuple[float,float]
    center: tuple[float,float]
    radius: tuple[float,float]
    parent: str|None=None
    strength: float=1.

@dataclass(frozen=True)
class Pose:
    angle: float=0.
    dx: float=0.
    dy: float=0.


def premultiply(rgba):
    a=np.asarray(rgba,np.uint8).copy()
    a[...,:3]=((a[...,:3].astype(np.uint16)*a[...,3:4]+127)//255).astype(np.uint8)
    return a


def blink_envelope(t, events):
    """events = [(center_seconds, half_duration_seconds, closure), ...]."""
    return max((float(np.clip(1-abs(t-c)/d,0,1))**.65 * v for c,d,v in events if d>0),default=0.)

class Rig:
    """Small-deformation hierarchical skinning with fixed-point inverse sampling.
    Influence masks are normalized; uncovered texture retains identity. Authored
    hold points (e.g. planted boots) taper all deformation locally. The inverse
    is intended for modest poses, not arbitrary 180-degree joints/full walk cycles.
    """
    def __init__(self, bones, *, holds=(), grid=64):
        self.bones=list(bones); self.holds=list(holds); self.grid=max(12,int(grid))
        seen=set()
        for b in self.bones:
            if b.name in seen or (b.parent is not None and b.parent not in seen): raise ValueError('duplicate or unordered parent')
            if min(b.radius)<=0 or b.strength<0 or not np.isfinite([*b.pivot,*b.center,*b.radius,b.strength]).all(): raise ValueError('invalid bone')
            seen.add(b.name)
        for x,y,r in self.holds:
            if r<=0:raise ValueError('invalid hold radius')
        self._cache={}

    def _weights(self,w,h):
        key=(w,h)
        if key in self._cache:return self._cache[key]
        gh=self.grid;gw=max(12,round(gh*w/h))
        x,y=np.meshgrid(np.linspace(0,1,gw,dtype=np.float32),np.linspace(0,1,gh,dtype=np.float32));p=np.stack((x,y),-1)
        # Coordinates are normalized but rotation is in pixel-isotropic space.
        aspect=np.array([w/h,1.],np.float32)
        xy=p*aspect
        weights=[]
        for b in self.bones:
            q=((p-np.array(b.center,np.float32))/np.array(b.radius,np.float32))
            r2=np.sum(q*q,axis=-1);weights.append((np.clip(1-r2,0,1)**2*b.strength).astype(np.float32))
        a=np.stack(weights) if weights else np.empty((0,gh,gw),np.float32)
        a/=np.maximum(1.,a.sum(axis=0,keepdims=True))
        keep=np.ones((gh,gw),np.float32)
        for hx,hy,r in self.holds:
            dist=np.hypot((p[...,0]-hx)*aspect[0],p[...,1]-hy);s=np.clip(dist/r,0,1);keep*=s*s*(3-2*s)
        self._cache[key]=(p,xy,aspect,a*keep)
        return self._cache[key]

    def field(self,w,h,pose):
        p,xy,aspect,weights=self._weights(w,h)
        if set(pose)-{b.name for b in self.bones}: raise ValueError('unknown bone')
        delta=np.zeros_like(xy); transforms={}
        for b,weight in zip(self.bones,weights):
            v=pose.get(b.name,Pose()); ang=math.radians(v.angle);c,s=math.cos(ang),math.sin(ang)
            if not np.isfinite([v.angle,v.dx,v.dy]).all() or abs(v.angle)>35 or max(abs(v.dx),abs(v.dy))>.15:raise ValueError('pose exceeds limited-animation bounds')
            R=np.array([[c,-s],[s,c]],np.float32);o=np.array(b.pivot,np.float32)*aspect
            T=o-R@o+np.array([v.dx,v.dy],np.float32)*aspect
            if b.parent:
                P,Q=transforms[b.parent];R,T=P@R,P@T+Q
            transforms[b.name]=(R,T)
            delta+=(xy@R.T+T-xy)*weight[...,None]
        return delta/aspect

    def render(self,texture,pose):
        tex=np.asarray(texture,np.uint8);h,w=tex.shape[:2]
        if not pose or all(v==Pose() for v in pose.values()):return tex.copy()
        f=self.field(w,h,pose);gh,gw=f.shape[:2]
        y,x=np.meshgrid(np.arange(h,dtype=np.float32)/(h-1),np.arange(w,dtype=np.float32)/(w-1),indexing='ij')
        u=x.copy();v=y.copy()
        for _ in range(3):
            mx=u*(gw-1);my=v*(gh-1)
            dx=cv2.remap(f[...,0],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            dy=cv2.remap(f[...,1],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            u=x-dx;v=y-dy
        return cv2.remap(tex,u*(w-1),v*(h-1),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)

class Expression:
    """Blend a separately authored expression patch using a feathered mask.
    Inputs are equally sized premultiplied RGBA textures. No hallucinated expression
    generation or automatic face segmentation is claimed.
    """
    def __init__(self,closed,mask):
        self.closed=np.asarray(closed,np.uint8);self.mask=np.asarray(mask,np.float32)
        if self.mask.ndim!=2 or self.closed.shape[:2]!=self.mask.shape or np.any((self.mask<0)|(self.mask>1)):raise ValueError('expression shape/mask')
        self.box=cv2.boundingRect((self.mask>0).astype(np.uint8))
    def apply(self,opened,amount):
        a=float(np.clip(amount,0,1))
        if a<1e-6:return opened
        out=opened.copy();x,y,w,h=self.box; sl=np.s_[y:y+h,x:x+w];m=self.mask[sl][...,None]*a
        out[sl]=np.rint(opened[sl]*(1-m)+self.closed[sl]*m).astype(np.uint8)
        return out
