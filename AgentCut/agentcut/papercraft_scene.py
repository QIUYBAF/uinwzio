"""Assisted single-view scene construction: line-based VP suggestion, constrained
plane depth rasterization, exterior aperture segmentation and bounded reprojection.
Not learned semantic/depth inference. Unknown hidden surfaces stay unknown.
Camera coordinates +x right,+y down,+z forward; normalized layout coordinates.
"""
from dataclasses import dataclass
import numpy as np
import cv2

@dataclass(frozen=True)
class Plane:
    name: str
    polygon: tuple
    normal: tuple[float,float,float]
    # offset = n dot world_point, or derive it from one pixel+depth anchor.
    offset: float|None=None
    anchor: tuple[float,float,float]|None=None


def suggest_vanishing_point(rgb, prior, *, radius=.12, seed=8):
    """Robust consensus over detected non-axis-parallel lines, near artist prior.
    Returns a suggestion and support; caller decides whether to trust it.
    """
    h,w=rgb.shape[:2];s=min(1,960/w);g=cv2.cvtColor(cv2.resize(rgb,(round(w*s),round(h*s))),cv2.COLOR_RGB2GRAY); hh,ww=g.shape
    e=cv2.Canny(g,60,150); lines=cv2.HoughLinesP(e,1,np.pi/180,40,minLineLength=max(20,round(ww*.055)),maxLineGap=10)
    prior=np.asarray(prior,np.float64)*[ww,hh];limit=ww*radius
    fallback={'point':(prior/[ww,hh]).tolist(),'support':0.,'line_count':0,'accepted':False,'residual_px':None}
    if lines is None:return fallback
    a=lines.reshape(-1,4).astype(float);p=a[:,:2];d=a[:,2:]-p;l=np.linalg.norm(d,axis=1);ang=np.arctan2(abs(d[:,1]),abs(d[:,0]));valid=(l>ww*.055)&(ang>.10)&(ang<1.35);p=p[valid];d=d[valid];l=l[valid]
    if len(l)<6:return fallback
    n=np.c_[-d[:,1],d[:,0]]/l[:,None];c=np.sum(n*p,axis=1);m=abs(n@prior-c)<limit;n,c,l=n[m],c[m],l[m]
    if len(l)<6:return fallback
    # Deterministic RANSAC. Long lines vote more; reject near-parallel pairs.
    rng=np.random.default_rng(seed);best=prior;score=-1.;tol=max(3,ww*.009)
    for i,j in rng.integers(0,len(l),(min(1200,len(l)*20),2)):
        A=n[[i,j]]
        if abs(np.linalg.det(A))<.13:continue
        q=np.linalg.solve(A,c[[i,j]])
        if np.linalg.norm(q-prior)>limit:continue
        r=abs(n@q-c);val=float(np.sum(l*np.maximum(0,1-r/tol)))
        if val>score:score=val;best=q
    mask=abs(n@best-c)<tol
    if mask.sum()<4:return fallback
    A=n[mask];weight=np.sqrt(l[mask]);q=np.linalg.lstsq(A*weight[:,None],c[mask]*weight,rcond=None)[0]
    if np.linalg.norm(q-prior)>limit:q=best
    r=abs(n@q-c);m=r<tol;support=float(l[m].sum()/l.sum()); med=float(np.median(r[m])) if m.any() else None
    # Require sufficiently diverse perspective lines on either side (matrix well conditioned).
    cond=np.linalg.cond(n[m]) if m.sum()>=4 else float('inf')
    accepted=bool(m.sum()>=8 and support>=.22 and cond<12)
    return {'point':(q/[ww,hh]).tolist(),'support':support,'line_count':int(m.sum()),'accepted':accepted,'residual_px':med}


def mask_polygon(poly,shape):
    h,w=shape; a=np.asarray(poly,np.float64)
    if a.ndim!=2 or a.shape[1]!=2 or len(a)<3 or not np.isfinite(a).all():raise ValueError('invalid polygon')
    p=np.rint(a*[w,h]).astype(np.int32);m=np.zeros(shape,np.uint8);cv2.fillPoly(m,[p],255);return m>0

class DepthScene:
    """Rasterize declared plane constraints once, preserve hard ownership labels;
    soften inverse depth only for conservative single-view reprojection.
    """
    def __init__(self,rgb,planes,*,vp=(.5,.5),focal=.75,far=22.,near=2.4,limit=60.,exterior=(),seam=7.,infer_vp=True,lock_vp=True):
        self.rgb=np.asarray(rgb,np.uint8);h,w=self.rgb.shape[:2];self.planes=list(planes)
        if not (0<near<far<=limit and focal>0):raise ValueError('invalid depth range')
        self.suggestion=suggest_vanishing_point(self.rgb,vp) if infer_vp else {'accepted':False,'point':list(vp),'support':0.}
        # Default: suggestion only. Unlock explicitly after visual inspection; never
        # treat detector acceptance as evidence of correct scene geometry.
        use=self.suggestion['accepted'] and not lock_vp;self.vp=np.array(self.suggestion['point'] if use else vp,np.float64)*[w,h];self.focal=focal*w;self.used_suggestion=bool(use)
        self.labels=np.zeros((h,w),np.uint8);self.raw_inv=np.full((h,w),1/far,np.float32)
        x=(np.arange(w,dtype=np.float32)[None,:]-self.vp[0])/self.focal;y=(np.arange(h,dtype=np.float32)[:,None]-self.vp[1])/self.focal
        self.offsets={};self.names=['rear']
        for i,p in enumerate(self.planes,1):
            if i>=254 or p.name in self.names:raise ValueError('duplicate/too many planes')
            n=np.asarray(p.normal,float);d=p.offset
            if d is None:
                if p.anchor is None:raise ValueError('plane anchor/offset required')
                u,v,z=p.anchor;d=z*np.dot(n,[(u*w-self.vp[0])/self.focal,(v*h-self.vp[1])/self.focal,1])
            if not np.isfinite([*n,d]).all() or abs(d)<1e-9:raise ValueError('degenerate plane')
            inv=np.clip((n[0]*x+n[1]*y+n[2])/d,1/limit,1/near);m=mask_polygon(p.polygon,(h,w));self.raw_inv[m]=inv[m];self.labels[m]=i;self.offsets[p.name]=float(d);self.names.append(p.name)
        if exterior:
            m=np.logical_or.reduce([mask_polygon(p,(h,w)) for p in exterior]);rgb16=self.rgb.astype(np.uint16);bright=(rgb16.sum(axis=2)>470)&(rgb16[...,0]>115)
            m=m&bright&(self.labels==0);m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))>0
            self.labels[m]=len(self.names);self.names.append('exterior');self.raw_inv[m]=1/limit
        self.inv_depth=cv2.GaussianBlur(self.raw_inv,(0,0),seam).astype(np.float32) if seam>0 else self.raw_inv.copy()
    def project_source(self,p):
        p=np.asarray(p,float);return p[...,:2]/p[...,2:3]*self.focal+self.vp
    def ground_point(self,uv,ground_height):
        u,v=np.asarray(uv)*[self.rgb.shape[1],self.rgb.shape[0]];z=self.focal*ground_height/(v-self.vp[1]);
        if z<=0 or not np.isfinite(z):raise ValueError('contact at/above horizon')
        return np.array([(u-self.vp[0])*z/self.focal,ground_height,z])
    def reproject(self,C,K,w,h,*,image=None,scale=.5,iterations=4):
        """Return RGB, low-resolution camera-depth, projected label map and validity.
        Inverse solve is bounded; no invented geometry beyond reference image.
        """
        C=np.asarray(C,np.float32);K=np.asarray(K,np.float32);bh,bw=self.rgb.shape[:2];mh,mw=max(1,round(h*scale)),max(1,round(w*scale));F=np.float32(self.focal);vx,vy=self.vp.astype(np.float32)
        x=(np.arange(mw,dtype=np.float32)[None,:]+.5)*w/mw-.5;y=(np.arange(mh,dtype=np.float32)[:,None]+.5)*h/mh-.5
        rx=(x-K[0,2])/K[0,0];ry=(y-K[1,2])/K[1,1];bx=np.broadcast_to(vx+F*rx,(mh,mw)).copy();by=np.broadcast_to(vy+F*ry,(mh,mw)).copy();dx=F*(C[0]-C[2]*rx);dy=F*(C[1]-C[2]*ry);mx=bx.copy();my=by.copy()
        for _ in range(iterations):
            z=cv2.remap(self.inv_depth,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE);mx=bx+dx*z;my=by+dy*z
        xx=np.arange(w,dtype=np.float32)[None,:];yy=np.arange(h,dtype=np.float32)[:,None];mapx=cv2.resize(mx-bx,(w,h))+vx+F*(xx-K[0,2])/K[0,0];mapy=cv2.resize(my-by,(w,h))+vy+F*(yy-K[1,2])/K[1,1]
        valid=(mapx>=0)&(mapx<bw-1)&(mapy>=0)&(mapy<bh-1)
        out=cv2.remap(self.rgb if image is None else image,mapx,mapy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
        z=1/np.maximum(cv2.remap(self.inv_depth,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),1e-6)-C[2]
        labels=cv2.remap(self.labels,mx,my,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE)
        return out,z,labels,valid

def rectangular_room(*,aspect=16/9,vp=(.5,.5),focal=.75,half_width=2.4,camera_height=1.5,ceiling_height=1.8,near=1.8,far=12.):
    """Automatically construct the five visible planes of a calibrated room.
    Use for matching one-point interiors or as a layout draft; painterly/non-Manhattan
    source art needs region overrides. Coordinates normalized to image width/height.
    """
    if min(aspect,focal,half_width,camera_height,ceiling_height,near)<=0 or far<=near:raise ValueError('invalid room')
    l,r=-half_width,half_width;t,b=-ceiling_height,camera_height;n,f=near,far
    def p(vertices):
        a=np.asarray(vertices,float);xy=a[:,:2]/a[:,2:3]*[focal,focal*aspect]+vp
        return tuple(map(tuple,xy))
    return [Plane('rear_wall',p([(l,t,f),(r,t,f),(r,b,f),(l,b,f)]),(0,0,1),f),Plane('ceiling',p([(l,t,n),(r,t,n),(r,t,f),(l,t,f)]),(0,-1,0),ceiling_height),Plane('left_wall',p([(l,t,n),(l,t,f),(l,b,f),(l,b,n)]),(-1,0,0),half_width),Plane('right_wall',p([(r,t,f),(r,t,n),(r,b,n),(r,b,f)]),(1,0,0),half_width),Plane('floor',p([(l,b,n),(l,b,f),(r,b,f),(r,b,n)]),(0,1,0),camera_height)]
