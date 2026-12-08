"""Consistent directional light, depth-derived ambient occlusion and receiver masks.
Single-view depth is incomplete: AO and visibility are approximate, not ray tracing
of a complete set. Work in +x right,+y down,+z forward coordinates.
"""
from dataclasses import dataclass
import numpy as np
import cv2

@dataclass(frozen=True)
class Light:
    direction: tuple[float,float,float]=(.56,1.,.48) # rays travel toward ground
    ambient: tuple[float,float,float]=(.82,.85,.93)
    direct: tuple[float,float,float]=(.26,.20,.10)
    shadow_strength: float=.28
    def __post_init__(self):
        d=np.array(self.direction,float)
        if not np.isfinite([*d,*self.ambient,*self.direct,self.shadow_strength]).all() or np.linalg.norm(d)<1e-8 or not 0<=self.shadow_strength<=1 or min(*self.ambient,*self.direct)<0:raise ValueError('invalid light')
    def project(self,points,normal=(0,1,0),offset=1.05):
        p=np.asarray(points,float);n=np.asarray(normal,float);d=np.asarray(self.direction,float);den=n@d
        if abs(den)<1e-9:raise ValueError('light parallel to receiver')
        t=(offset-p@n)/den
        if np.any(t<-1e-7):raise ValueError('receiver behind light ray')
        return p+t[...,None]*d


def ambient_occlusion(inv,*,radius=11,strength=.20):
    """Estimate occlusion from nearer neighboring depth samples, not dark pixels.
    A uniform plane at fixed depth yields 1. A planar slope also yields very little
    because the positive and negative differences cancel in opposite pairs.
    """
    a=np.asarray(inv,np.float32);h,w=a.shape;ys,xs=np.meshgrid(np.arange(h,dtype=np.float32),np.arange(w,dtype=np.float32),indexing='ij');acc=np.zeros_like(a)
    for dx,dy in [(1,0),(0,1),(1,1),(1,-1)]:
        dx*=radius;dy*=radius
        b=cv2.remap(a,xs+dx,ys+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);c=cv2.remap(a,xs-dx,ys-dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        acc+=np.clip((b+c-2*a)/np.maximum(a,.025)*.7,0,1)
    return np.clip(1-strength*acc/4,1-strength,1).astype(np.float32)

class EnvironmentLight:
    def __init__(self,scene,light=Light(),*,ao_strength=.16):
        self.scene=scene;self.light=light; self.ao=ambient_occlusion(scene.raw_inv,radius=max(4,round(scene.rgb.shape[1]*.009)),strength=ao_strength)
    def visibility(self,points,*,length=1.6,steps=10):
        """Conservative single-view shadow visibility estimate on world samples.
        Only a nearer surface with sufficient depth margin votes as occluding.
        Samples outside source coverage do not vote.
        """
        p=np.asarray(points,float);shape=p.shape[:-1];p=p.reshape(-1,3);direction=np.array(self.light.direction,float);direction/=np.linalg.norm(direction);v=np.ones(len(p),np.float32);h,w=self.scene.raw_inv.shape
        for s in np.linspace(.14,length,steps):
            q=p-direction*s;uv=self.scene.project_source(q);x=uv[:,0];y=uv[:,1];inside=(q[:,2]>.1)&(x>=0)&(x<w-1)&(y>=0)&(y<h-1)
            xi=np.clip(np.rint(x).astype(int),0,w-1);yi=np.clip(np.rint(y).astype(int),0,h-1);depth=1/self.scene.raw_inv[yi,xi]
            # Require proximity, to avoid classifying unrelated foreground artwork
            # with no recovered thickness as a true occluding surface.
            gap=q[:,2]-depth;hit=inside&(gap>.11)&(gap<.8);v=np.minimum(v,np.where(hit,.38,1))
        return v.reshape(shape)
    def shade(self,texture,quad,*,ambient_scale=1.,exposure=1.):
        """Premultiplied texture, bilinearly sampled visibility in world space.
        Preserve alpha, apply color in approximate linear RGB and avoid fringe.
        """
        a=np.asarray(texture,np.uint8);h,w=a.shape[:2];quad=np.asarray(quad,float);xx,yy=np.meshgrid(np.linspace(0,1,12),np.linspace(0,1,16));u=xx[...,None];v=yy[...,None];p=(1-v)*((1-u)*quad[0]+u*quad[1])+v*((1-u)*quad[3]+u*quad[2]);vis=self.visibility(p)
        # Artist directional side-light on flat cutout, modulated by actual scene visibility.
        side=(1-.42*xx)*vis;gain=np.asarray(self.light.ambient)[None,None,:]*ambient_scale+side[...,None]*np.asarray(self.light.direct)[None,None,:];gain=cv2.resize(gain.astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR)
        out=a.copy();alpha=a[...,3:4].astype(np.float32);straight=a[...,:3].astype(np.float32)/np.maximum(alpha,1);linear=straight**2.2;rgb=np.clip(linear*gain*exposure,0,1)**(1/2.2)*alpha
        out[...,:3]=np.minimum(alpha,np.rint(rgb)).astype(np.uint8);return out
    def shadow_texture(self,tex,*,strength=None):
        a=np.asarray(tex,np.uint8);alpha=np.rint(a[...,3]*(self.light.shadow_strength if strength is None else strength)).astype(np.uint8);out=np.zeros_like(a);out[...,3]=alpha;out[...,:3]=np.rint(alpha[...,None]*np.array([.10,.075,.11])).astype(np.uint8);return out


def receiver_mask(labels,receiver_id,size):
    """Masks a projected shadow to actual visible receiver, preserving occluders."""
    m=(np.asarray(labels)==receiver_id).astype(np.float32);return cv2.resize(m,size,interpolation=cv2.INTER_LINEAR)
