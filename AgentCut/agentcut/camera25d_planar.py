"""Fast planar preview/production path for Camera25D 1.1.
Supports fixed front-parallel planes only; no hinge/intersections. Uses exact
Camera25D pinhole pose/FOV/size-lock; optional per-plane Gaussian CoC is an
approximation (NOT the finite-aperture integrator). Requires opencv-python.
"""
from __future__ import annotations
import cv2
import numpy as np

class PlanarRenderer:
    def __init__(self, scene):
        self.scene=scene
        self.layers=[]
        for s in scene.surfaces:
            if s.hinge_path is not None or s.back is not None or not (s.u[0]>0 and s.v[1]<0 and np.allclose(s.u[1:],0) and np.allclose(s.v[[0,2]],0)):
                raise ValueError(f"{s.id}: planar fast path requires fixed, axis-aligned front-facing billboard")
            a=np.clip(s.texture*s.opacity*255+.5,0,255).astype(np.uint8)
            self.layers.append((s,a,bool(np.all(a[...,3]==255))))
        self.layers.sort(key=lambda p:(-float(p[0].origin[2]),p[0].order))
    def render(self,t,width,height,*,approx_dof=False):
        cam=self.scene.camera(t,width,height); focus=self.scene.focus_distance(t)
        if self.scene.aperture_radius and not approx_dof:
            raise ValueError("finite aperture requires the reference renderer; pass approx_dof=True only if allowed")
        out=np.empty((height,width,3),np.uint8);out[:]=self.scene.background
        for s,a,opaque in self.layers:
            corners=cam.project(s.corners(t)); x,y=corners[0]; right,bottom=corners[2]
            if not np.all(np.isfinite(corners)): raise ValueError("nonfinite projection")
            depth=s.origin[2]-cam.position[2]
            sigma=0.0
            if self.scene.aperture_radius and focus is not None:
                sigma=0.5*cam.coc_radius(depth,focus,self.scene.aperture_radius)
            pad=int(np.ceil(3*sigma))+2 if sigma>.25 else 1
            # For blur, render outside canvas by the kernel radius to avoid
            # dark/transparent seams at a cropped viewport boundary.
            x0=max(-pad,int(np.floor(x))-pad);y0=max(-pad,int(np.floor(y))-pad)
            x1=min(width+pad,int(np.ceil(right))+pad);y1=min(height+pad,int(np.ceil(bottom))+pad)
            if x1<=x0 or y1<=y0:continue
            th,tw=a.shape[:2];sx=(right-x)/tw;sy=(bottom-y)/th
            # Source texel center 0 maps to x+sx/2, output texel centers are i+0.5.
            mat=np.array([[sx,0,x-x0+(sx-1)/2],[0,sy,y-y0+(sy-1)/2]],np.float32)
            if opaque and sigma<=.25 and x<=0 and y<=0 and right>=width and bottom>=height:
                out=cv2.warpAffine(a[...,:3],np.array([[sx,0,x+(sx-1)/2],[0,sy,y+(sy-1)/2]],np.float32),(width,height),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                continue
            patch=cv2.warpAffine(a,mat,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            if sigma>.25:patch=cv2.GaussianBlur(patch,(0,0),sigmaX=sigma,sigmaY=sigma,borderType=cv2.BORDER_CONSTANT)
            l=max(0,x0);r=min(width,x1);u=max(0,y0);b=min(height,y1)
            if l>=r or u>=b:continue
            patch=patch[u-y0:b-y0,l-x0:r-x0]
            dst=out[u:b,l:r]
            inv=255-patch[...,3:4].astype(np.uint16)
            dst[:]=np.minimum(255,patch[...,:3].astype(np.uint16)+(dst.astype(np.uint16)*inv+127)//255).astype(np.uint8)
        return out
