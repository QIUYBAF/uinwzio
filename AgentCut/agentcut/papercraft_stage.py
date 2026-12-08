"""Independent textured planar set renderer (opt-in; no whole-image depth warp).
World +X right, +Y down, +Z forward. Fixed-axis camera with explicit 3x3 K.
Opaque planes use pixel-depth test; transparent cutouts/blends render far-to-near
against that buffer. Intersecting translucent surfaces need a full 3D renderer.
Textures are premultiplied RGBA, uint8; input RGB is accepted as opaque.
"""
from dataclasses import dataclass
import numpy as np
import cv2


def premul(image):
    a=np.asarray(image,dtype=np.uint8)
    if a.ndim!=3 or a.shape[2] not in (3,4):raise ValueError('expected RGB/RGBA')
    if a.shape[2]==3:return np.dstack((a,np.full(a.shape[:2],255,np.uint8)))
    a=a.copy();a[...,:3]=((a[...,:3].astype(np.uint16)*a[...,3:4]+127)//255).astype(np.uint8);return a


@dataclass(frozen=True)
class Camera:
    position: object
    K: object
    near: float=.08
    def __post_init__(self):
        c=np.asarray(self.position,dtype=np.float64);k=np.asarray(self.K,dtype=np.float64)
        if c.shape!=(3,) or k.shape!=(3,3) or not np.isfinite(c).all() or not np.isfinite(k).all() or k[0,0]<=0 or k[1,1]<=0 or not np.allclose(k[2],[0,0,1]) or abs(k[0,1])+abs(k[1,0])>1e-8 or self.near<=0:raise ValueError('invalid fixed-axis camera')
        object.__setattr__(self,'position',c);object.__setattr__(self,'K',k)
    def project(self,points):
        p=np.asarray(points,dtype=np.float64)-self.position
        if np.any(p[...,2]<=self.near):raise ValueError('surface crosses near plane')
        q=p@self.K.T;return q[...,:2]/q[...,2,None]
    def ray(self,xy):
        x=np.asarray(xy,dtype=np.float64);return np.concatenate(((x-self.K[:2,2])/np.diag(self.K)[:2],np.ones(x.shape[:-1]+(1,))),axis=-1)


@dataclass
class Surface:
    name: str
    texture: object
    corners: object # TL TR BR BL, in texture order
    mode: str='opaque' # opaque / cutout / blend
    def __post_init__(self):
        self.texture=np.ascontiguousarray(self.texture,dtype=np.uint8);self.corners=np.asarray(self.corners,dtype=np.float64)
        if self.texture.ndim!=3 or self.texture.shape[2]!=4 or min(self.texture.shape[:2])<2 or self.corners.shape!=(4,3) or not np.isfinite(self.corners).all() or self.mode not in ('opaque','cutout','blend'):raise ValueError('invalid surface')
        if np.any(self.texture[...,:3]>self.texture[...,3,None]):raise ValueError('premultiplied alpha required')
        if self.mode=='opaque' and not np.all(self.texture[...,3]==255):raise ValueError('opaque surface has alpha')
        n=np.cross(self.corners[1]-self.corners[0],self.corners[3]-self.corners[0]);l=np.linalg.norm(n)
        if l<1e-8:raise ValueError('degenerate quad')
        self.normal=n/l
        if abs((self.corners[2]-self.corners[0])@self.normal)>1e-6:raise ValueError('nonplanar quad')
        # Convex quad in its own plane.
        a=np.roll(self.corners,-1,axis=0)-self.corners
        cross=np.cross(a,np.roll(a,-1,axis=0))@self.normal
        if not (np.all(cross>1e-9) or np.all(cross<-1e-9)):raise ValueError('nonconvex quad')
    @property
    def center_depth(self):return float(self.corners[:,2].mean())


def plane_from_reference(camera, rect, normal, offset):
    """Back-project a reference image rectangle to a plane n·world=offset."""
    x0,y0,x1,y1=rect
    ray=camera.ray([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
    n=np.asarray(normal,dtype=np.float64);den=ray@n
    if np.any(abs(den)<1e-9):raise ValueError('ray parallel to plane')
    z=(offset-camera.position@n)/den
    if np.any(z<=camera.near):raise ValueError('plane behind reference camera')
    return camera.position+ray*z[:,None]


def warp_surface(surface,camera,width,height):
    q=camera.project(surface.corners);lo=np.floor(q.min(0)).astype(int)-1;hi=np.ceil(q.max(0)).astype(int)+2
    x0,y0=np.maximum(lo,[0,0]);x1,y1=np.minimum(hi,[width,height]);
    if x1<=x0 or y1<=y0:return None
    tex=surface.texture;th,tw=tex.shape[:2]
    # Prefilter only when both projected dimensions are small; large oblique
    # panels retain source texture so the nearest edge stays sharp.
    pw=max(np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[3]));ph=max(np.linalg.norm(q[3]-q[0]),np.linalg.norm(q[2]-q[1]))
    nw=min(tw,max(2,int(pw*1.7)));nh=min(th,max(2,int(ph*1.7)))
    if nw<tw*.8 or nh<th*.8:tex=cv2.resize(tex,(nw,nh),interpolation=cv2.INTER_AREA);th,tw=tex.shape[:2]
    src=np.float32([[0,0],[tw-1,0],[tw-1,th-1],[0,th-1]])
    H=cv2.getPerspectiveTransform(src,np.float32(q-[x0,y0]));rgba=cv2.warpPerspective(tex,H,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    n=surface.normal;K=camera.K
    rx=(np.arange(x0,x1,dtype=np.float32)-K[0,2])/K[0,0];ry=(np.arange(y0,y1,dtype=np.float32)-K[1,2])/K[1,1]
    den=n[0]*rx[None,:]+n[1]*ry[:,None]+n[2];numer=float(n@(surface.corners[0]-camera.position));depth=np.divide(numer,den,out=np.full(den.shape,np.inf,np.float32),where=np.abs(den)>1e-8)
    return slice(y0,y1),slice(x0,x1),rgba,depth


class Stage:
    def __init__(self,surfaces):
        self.surfaces=list(surfaces)
        if len({s.name for s in self.surfaces})!=len(self.surfaces):raise ValueError('duplicate surface names')
    def render(self,camera,width,height,*,extras=(),background=(32,24,35)):
        if width<2 or height<2:raise ValueError('invalid resolution')
        color=np.empty((height,width,3),np.uint8);color[:]=background
        depth=np.full((height,width),np.inf,np.float32);labels=np.zeros((height,width),np.int16)
        surfaces=self.surfaces+list(extras)
        # Opaque surfaces render first with depth testing. For translucent
        # pieces (nonintersecting) use far-to-near order and opaque depth.
        order=sorted(enumerate(surfaces,1),key=lambda a:(a[1].mode!='opaque',-a[1].center_depth))
        for i,s in order:
            part=warp_surface(s,camera,width,height)
            if part is None:continue
            sy,sx,rgba,z=part;old=depth[sy,sx];dest=color[sy,sx];lab=labels[sy,sx]
            valid=(rgba[...,3]>0)&(z>camera.near)&(z<=old+1e-5)&np.isfinite(z)
            if not valid.any():continue
            solid=valid&(rgba[...,3]==255)
            if solid.any():
                np.copyto(dest,rgba[...,:3],where=solid[...,None])
            edge=valid&~solid
            if edge.any():
                alpha=rgba[...,3][edge].astype(np.uint16);rgb=rgba[...,:3][edge].astype(np.uint16)
                dest[edge]=np.minimum(255,rgb+(dest[edge].astype(np.uint16)*(255-alpha[:,None])+127)//255).astype(np.uint8)
            if s.mode!='blend':
                write=valid&(rgba[...,3]>=250);np.copyto(old,z,where=write);lab[write]=i
        return color,depth,labels


def depth_dof(color,depth,focal,focus,aperture,max_blur=2.):
    """Small depth-dependent blur; screen-space approximation, not optical tracing."""
    if focus<=0 or aperture<0 or max_blur<=0:raise ValueError('invalid optical parameters')
    inv=np.divide(1.,depth,out=np.zeros_like(depth),where=np.isfinite(depth)&(depth>0));sigma=np.minimum(max_blur,np.abs(inv-1/focus)*focal*aperture*.5).astype(np.float32)
    if sigma.max()<.25:return color.copy()
    mid=max_blur*.5;lo=cv2.GaussianBlur(color,(0,0),mid);hi=cv2.GaussianBlur(color,(0,0),max_blur)
    a=np.minimum(1,sigma/mid)[...,None];b=np.clip((sigma-mid)/mid,0,1)[...,None]
    return np.clip(color.astype(np.float32)+(lo.astype(np.float32)-color)*a+(hi.astype(np.float32)-lo)*b,0,255).astype(np.uint8)
