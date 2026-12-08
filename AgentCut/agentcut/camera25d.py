"""Opt-in, deterministic planar cinema renderer for AgentCut 1.0.1.

World +X right, +Y up, +Z forward; units are arbitrary but consistent.
Camera translates without changing orientation. Each surface is a textured rigid quad.
No dependency beyond AgentCut's NumPy/Pillow and FFmpeg for video.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image

VERSION = "1.1.0"
NEAR = 0.08
EASINGS = {"linear", "smooth", "ease", "ease_in_out", "ease_in", "ease_out"}


def scalar(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name}: finite number required")
    return float(value)


def vec(value, name):
    if not isinstance(value, (tuple, list, np.ndarray)) or len(value) != 3:
        raise ValueError(f"{name}: expected 3 coordinates")
    return np.array([scalar(float(v) if isinstance(v, np.number) else v, name) for v in value], dtype=float)


def ease(t, name="smooth"):
    t = min(1., max(0., float(t)))
    if name in {"smooth", "ease", "ease_in_out"}: return .5 - .5 * math.cos(math.pi*t)
    if name == "ease_in": return t*t
    if name == "ease_out": return 1-(1-t)**2
    if name == "linear": return t
    raise ValueError(f"unknown easing {name}")


def parse_path(rows, key, convert):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24:
        raise ValueError(f"{key} path: 1–24 keys required")
    out = []
    for r in rows:
        if not isinstance(r, dict) or key not in r or "t" not in r:
            raise ValueError(f"{key} path: each key needs t and {key}")
        t = scalar(r["t"], "t")
        e = r.get("easing", "smooth")
        cut = r.get("cut", False)
        if not 0 <= t <= 1 or (out and t <= out[-1][0]) or e not in EASINGS or type(cut) is not bool:
            raise ValueError("keys need strictly increasing t in [0,1], known easing, boolean cut")
        out.append((t, convert(r[key]), e, cut))
    return out


def sample_path(path, t):
    if t <= path[0][0]: return path[0][1]
    for (a, va, _, _), (b, vb, easing, cut) in zip(path, path[1:]):
        if t < b:
            return va if cut else va + (vb-va)*ease((t-a)/(b-a), easing)
    return path[-1][1]


def preset_path(kind, position, distance=.45, easing="smooth"):
    """Physical dolly/truck, not crop zoom; pull reverses push endpoints."""
    p = vec(position, "position"); d = scalar(distance, "distance")
    if d < 0 or easing not in EASINGS: raise ValueError("distance must be nonnegative and easing known")
    offsets = {"static": (0,0,0), "slow_push": (0,0,d), "slow_pull": (0,0,d),
               "truck_left": (-d,0,0), "truck_right": (d,0,0)}
    if kind not in offsets: raise ValueError(f"unknown preset {kind}")
    q = p + offsets[kind]
    if kind == "slow_pull": p, q = q, p
    return [{"t":0,"position":p.tolist()}, {"t":1,"position":q.tolist(),"easing":easing}]


@dataclass(frozen=True)
class Camera:
    position: np.ndarray
    width: int
    height: int
    vfov: float = 48.
    horizon: float = .42
    shift_x: float = 0.
    shift_y: float = 0.

    @property
    def focal(self): return self.height / (2*math.tan(math.radians(self.vfov)/2))

    @property
    def hfov(self): return math.degrees(2*math.atan(self.width/(2*self.focal)))

    @property
    def cx(self): return self.width/2+self.shift_x

    @property
    def cy(self): return self.height*self.horizon+self.shift_y

    def lens_sample(self, dx, dy, focus):
        """Off-axis aperture ray; every point on Z=focus+camera Z stays fixed."""
        if focus < NEAR: raise ValueError("focus behind near plane")
        return Camera(self.position+np.array([dx,dy,0.]), self.width,self.height,self.vfov,self.horizon,
                      self.shift_x+self.focal*dx/focus,self.shift_y-self.focal*dy/focus)

    def coc_radius(self, depth, focus, aperture_radius):
        """Projected defocus radius in pixels; depth and focus are axial distances."""
        if depth < NEAR or focus < NEAR: raise ValueError("invalid depth/focus")
        return self.focal*aperture_radius*abs(1/depth-1/focus)

    def project(self, points):
        p = np.asarray(points, dtype=float) - self.position
        z = p[...,2]
        if np.any(z < NEAR): raise ValueError("geometry crosses near plane; shorten move or reposition surface")
        return np.stack((self.cx+self.focal*p[...,0]/z,
                         self.cy-self.focal*p[...,1]/z), axis=-1)

    def unproject_ground(self, x, y, height=0.):
        denom = (y-self.cy)/self.focal
        if abs(denom) < 1e-10: raise ValueError("ray parallel to ground")
        depth = (self.position[1]-height)/denom
        if depth < NEAR: raise ValueError("ground intersection behind camera or near plane")
        return self.position + np.array([(x-self.cx)/self.focal*depth, height-self.position[1], depth])


def billboard_from_reference(rect, depth, reference):
    """Lift a reference image rectangle (left,top,width,height in pixels) to a plane.

    depth is camera-space Z from the explicit reference pose. The rectangle is
    exactly preserved at that pose. Preserve source aspect before calling.
    Use one common reference camera across static/push/pull takes.
    """
    if len(rect) != 4: raise ValueError("rect: left, top, width, height")
    x,y,w,h=(scalar(v,"rect") for v in rect)
    depth=scalar(depth,"depth")
    if depth < NEAR or min(w,h)<=0: raise ValueError("positive rect and valid depth required")
    k=depth/reference.focal
    o=reference.position+np.array([(x-reference.cx)*k,(reference.cy-y)*k,depth])
    return o.tolist(), [w*k,0.,0.], [0.,-h*k,0.]


def rotate(v, axis, degrees):
    a = math.radians(degrees)
    return v*math.cos(a) + np.cross(axis,v)*math.sin(a) + axis*np.dot(axis,v)*(1-math.cos(a))


def ground_quad(x, z, width, length, degrees=0., height=0.):
    """Ground decal centered at (x,z). UV top points away at zero yaw."""
    if width <= 0 or length <= 0: raise ValueError("positive ground dimensions required")
    axis = np.array([0.,1.,0.]); u = rotate(np.array([width,0.,0.]),axis,degrees)
    v = rotate(np.array([0.,0.,-length]),axis,degrees)
    o = np.array([x,height,z])-u/2-v/2
    return o.tolist(), u.tolist(), v.tolist()


def premult_texture(path):
    with Image.open(path) as image:
        a = np.asarray(image.convert("RGBA"), dtype=np.float32)/255.
    a[...,:3] *= a[...,3:4]
    return a


def asset_path(root, relative):
    if not isinstance(relative,str) or not relative: raise ValueError("texture path required")
    p = (root/relative).resolve()
    if Path(relative).is_absolute() or not p.is_relative_to(root.resolve()) or not p.is_file():
        raise ValueError(f"texture must exist inside scene directory: {relative}")
    return p


@dataclass
class Surface:
    id: str
    origin: np.ndarray
    u: np.ndarray
    v: np.ndarray
    texture: np.ndarray
    back: np.ndarray | None
    opacity: float
    order: int
    hinge_axis: np.ndarray | None = None
    hinge_path: list | None = None

    def geometry(self, t):
        u, v = self.u, self.v
        if self.hinge_path is not None:
            angle = sample_path(self.hinge_path,t)
            u, v = rotate(u,self.hinge_axis,angle), rotate(v,self.hinge_axis,angle)
        return self.origin, u, v

    def corners(self, t):
        o,u,v = self.geometry(t)
        return np.array([o,o+u,o+u+v,o+v])


class Scene:
    def __init__(self, spec, root):
        if type(spec.get("version")) is not int or spec.get("version") != 1: raise ValueError("camera25d scene version must be 1")
        self.root = Path(root).resolve()
        cam = spec["camera"]
        self.vfov = scalar(cam.get("vfov",48),"vfov")
        self.horizon = scalar(cam.get("horizon",.42),"horizon")
        if not 10 <= self.vfov <= 120 or not 0 <= self.horizon <= 1:
            raise ValueError("vfov 10–120°, horizon [0,1]")
        rows = cam.get("path")
        preset = cam.get("preset","static")
        if "direction" in cam and preset != "dolly_zoom": raise ValueError("direction only for dolly_zoom preset")
        if preset == "dolly_zoom":
            direction=cam.get("direction","push")
            if direction not in ("push","pull") or "size_lock" not in cam:
                raise ValueError("dolly_zoom requires direction push/pull and size_lock")
            preset = "slow_"+direction
        if rows is None:
            rows = preset_path(preset,cam.get("position",[0,1.6,0]),cam.get("distance",.45),cam.get("easing","smooth"))
        elif any(k in cam for k in ("preset","position","distance","easing","direction")):
            raise ValueError("choose camera.path OR preset/position/distance/easing")
        self.path = parse_path(rows,"position",lambda p:vec(p,"position"))
        self.background = tuple(spec.get("background",[20,27,40]))
        if len(self.background)!=3 or any(type(x) is not int or not 0<=x<=255 for x in self.background):
            raise ValueError("background: RGB byte triple")
        self.surfaces = []
        reference = spec.get("reference")
        if reference is not None:
            rw=reference["width"]; rh=reference["height"]
            if type(rw) is not int or type(rh) is not int or min(rw,rh)<=0: raise ValueError("reference dimensions must be positive integers")
            # Reference composition is fixed, never recalculated from an animated lens.
            rv=valid_fov(reference.get("vfov",self.vfov))
            reference=Camera(vec(reference["position"],"reference.position"),rw,rh,rv,self.horizon)
        ids = set(); cache = {}
        def tex(path):
            p = asset_path(self.root,path)
            if p not in cache: cache[p] = premult_texture(p)
            return cache[p]
        layers = spec["surfaces"]
        if not isinstance(layers,list) or not 1 <= len(layers) <= 48:
            raise ValueError("scene needs 1–48 surfaces")
        for row in layers:
            sid = row["id"]
            if not isinstance(sid,str) or not sid or sid in ids: raise ValueError("unique nonempty surface id required")
            ids.add(sid)
            if "ground" in row:
                if any(k in row for k in ("origin","u","v","hinge","billboard")): raise ValueError("ground geometry is exclusive")
                g=row["ground"]
                o,u,v=ground_quad(*(scalar(g[k],k) for k in ("x","z","width","length")), degrees=scalar(g.get("degrees",0),"degrees"))
            elif "billboard" in row:
                if reference is None or any(k in row for k in ("origin","u","v","hinge")):
                    raise ValueError("billboard needs explicit scene.reference and no other geometry")
                b=row["billboard"]
                o,u,v=billboard_from_reference(b["rect"],b["depth"],reference)
            else: o,u,v=(row[k] for k in ("origin","u","v"))
            o,u,v=vec(o,"origin"),vec(u,"u"),vec(v,"v")
            if np.linalg.norm(np.cross(u,v)) < 1e-8: raise ValueError(f"{sid}: degenerate plane")
            op=scalar(row.get("opacity",1),"opacity"); order=row.get("order",0)
            if not 0<=op<=1 or type(order) is not int: raise ValueError("opacity [0,1], integer order")
            hinge=row.get("hinge"); axis=path=None
            if hinge is not None:
                axis=vec(hinge["axis"],"axis"); norm=np.linalg.norm(axis)
                if norm < 1e-9: raise ValueError("hinge axis must be nonzero")
                axis=axis/norm
                path=parse_path(hinge["path"],"degrees",lambda x:scalar(x,"degrees"))
            self.surfaces.append(Surface(sid,o,u,v,tex(row["texture"]),tex(row["back_texture"]) if "back_texture" in row else None,op,order,axis,path))
        self.surfaces.sort(key=lambda s:s.order)
        self.by_id={s.id:s for s in self.surfaces}
        self.fov_path = parse_path(cam["fov_path"],"vfov",valid_fov) if "fov_path" in cam else None
        self.size_lock = cam.get("size_lock")
        self.lock_reference_t = 0.
        if "size_lock" in cam:
            if not isinstance(self.size_lock,dict) or set(self.size_lock)-{"target","reference_t"} or "target" not in self.size_lock:
                raise ValueError("size_lock requires target and optional reference_t")
            if self.fov_path is not None: raise ValueError("fov_path and size_lock are mutually exclusive")
            self.lock_reference_t=scalar(self.size_lock.get("reference_t",0.),"size_lock.reference_t")
            if not 0<=self.lock_reference_t<=1: raise ValueError("reference_t must be in [0,1]")
            self.lock_target=self.parse_target(self.size_lock["target"])
            self.lock_depth=self.target_depth(self.lock_target,self.lock_reference_t)
        self.focus=cam.get("focus")
        self.focus_target=self.focus_path=self.focus_fixed=None
        if "focus" in cam:
            if not isinstance(self.focus,dict) or len(self.focus)!=1: raise ValueError("focus requires exactly one of distance, distance_path, target")
            if "target" in self.focus: self.focus_target=self.parse_target(self.focus["target"])
            elif "distance" in self.focus: self.focus_fixed=valid_depth(self.focus["distance"])
            elif "distance_path" in self.focus: self.focus_path=parse_path(self.focus["distance_path"],"distance",valid_depth)
            else: raise ValueError("unknown focus mode")
        elif self.size_lock is not None:
            self.focus_target=self.lock_target
        dof=cam.get("dof",{})
        if not isinstance(dof,dict) or set(dof)-{"aperture_radius","samples"}: raise ValueError("dof accepts aperture_radius and samples")
        self.aperture_radius=scalar(dof.get("aperture_radius",0.),"dof.aperture_radius")
        self.aperture_samples=dof.get("samples",17)
        if self.aperture_radius<0 or type(self.aperture_samples) is not int or self.aperture_samples not in (9,17,33,65):
            raise ValueError("nonnegative aperture_radius; samples must be 9,17,33,65")
        if self.aperture_radius>0 and self.focus_target is None and self.focus_fixed is None and self.focus_path is None:
            raise ValueError("nonzero aperture requires focus or size_lock")

    def parse_target(self,target):
        if not isinstance(target,dict): raise ValueError("target must be an object")
        if set(target)=={"point"}: return ("point",vec(target["point"],"target.point"))
        if "surface" in target and not set(target)-{"surface","uv"}:
            sid=target["surface"]
            if not isinstance(sid,str) or sid not in self.by_id: raise ValueError("target surface not found")
            uv=target.get("uv",[.5,.5])
            if not isinstance(uv,(list,tuple)) or len(uv)!=2: raise ValueError("target.uv requires two coordinates")
            uv=tuple(scalar(v,"target.uv") for v in uv)
            if any(not 0<=v<=1 for v in uv): raise ValueError("target.uv must be within [0,1]")
            return ("surface",sid,uv)
        raise ValueError("target requires point OR surface with optional uv")

    def target_depth(self,target,t):
        if target[0]=="point": point=target[1]
        else:
            o,u,v=self.by_id[target[1]].geometry(t)
            a,b=target[2]; point=o+a*u+b*v
        return valid_depth(float(point[2]-sample_path(self.path,t)[2]))

    def focus_distance(self,t):
        if self.focus_target is not None: return self.target_depth(self.focus_target,t)
        if self.focus_path is not None: return valid_depth(sample_path(self.focus_path,t))
        return self.focus_fixed

    @classmethod
    def load(cls, path):
        path=Path(path); return cls(json.loads(path.read_text(encoding="utf-8")),path.parent)

    def camera(self,t,width,height):
        vfov=self.vfov if self.fov_path is None else sample_path(self.fov_path,t)
        if self.size_lock is not None:
            depth=self.target_depth(self.lock_target,t)
            # f(t)/d(t) = f_ref/d_ref; no crop zoom approximation.
            vfov=math.degrees(2*math.atan(math.tan(math.radians(self.vfov)/2)*self.lock_depth/depth))
        return Camera(sample_path(self.path,t),width,height,valid_fov(vfov),self.horizon)

    def optics(self,t,width,height):
        c=self.camera(t,width,height)
        return {"t":float(t),"position":c.position.tolist(),"vfov":c.vfov,"hfov":c.hfov,
                "focal_px":c.focal,"focus_distance":self.focus_distance(t),
                "aperture_radius":self.aperture_radius,"aperture_samples":self.aperture_samples if self.aperture_radius>0 else 1}


    def preflight(self,frames,width,height):
        """Check all actual render sample times before opening encoder."""
        for i in range(frames):
            t=i/max(1,frames-1)
            try:
                camera=self.camera(t,width,height)
                self.focus_distance(t)
            except ValueError as e: raise ValueError(f"frame {i}, optics: {e}") from e
            for s in self.surfaces:
                try: camera.project(s.corners(t))
                except ValueError as e: raise ValueError(f"frame {i}, {s.id}: {e}") from e


def valid_fov(x):
    x=scalar(x,"vfov")
    if not 10<=x<=120: raise ValueError("vfov must be in [10,120] degrees")
    return x


def valid_depth(x):
    x=scalar(x,"focus/target depth")
    if x<NEAR: raise ValueError("focus/target depth crosses near plane")
    return x


def aperture_disk(samples):
    """Deterministic, centro-symmetric equal-area disk quadrature (one centre, pairs)."""
    pairs=(samples-1)//2
    yield 0.,0.
    for i in range(pairs):
        r=math.sqrt((2*i+2)/samples); a=i*math.pi*(3-math.sqrt(5))
        x,y=r*math.cos(a),r*math.sin(a)
        yield x,y; yield -x,-y


def projection_matrix(camera, o, u, v):
    """Homography mapping normalized texture UV to homogeneous screen coords."""
    M=np.array([[camera.focal,0,camera.cx], [0,-camera.focal,camera.cy], [0,0,1.]])
    return M @ np.column_stack((u,v,o-camera.position))


def bilinear(tex,u,v):
    h,w=tex.shape[:2]
    x=np.clip(u*w-.5,0,w-1); y=np.clip(v*h-.5,0,h-1)
    x0=x.astype(np.intp); y0=y.astype(np.intp); x1=np.minimum(x0+1,w-1); y1=np.minimum(y0+1,h-1)
    a=(x-x0).astype(np.float32)[...,None]; b=(y-y0).astype(np.float32)[...,None]
    return (tex[y0,x0]*(1-a)+tex[y0,x1]*a)*(1-b)+(tex[y1,x0]*(1-a)+tex[y1,x1]*a)*b


def render_frame(scene,t,width,height,*,tile=96,ss=1):
    """Tile-bounded per-pixel perspective depth/alpha composition; no painter-only sorting."""
    if min(width,height)<1 or not 0<=t<=1 or not 1<=tile<=512 or ss not in (1,2): raise ValueError("invalid render sampling")
    W,H=width*ss,height*ss; camera=scene.camera(t,W,H)
    focus=scene.focus_distance(t)
    if scene.aperture_radius==0:
        image=Image.fromarray(_render_pinhole(scene,t,camera,tile))
    else:
        # Integrate lens rays *after* depth/alpha composition per ray. This allows
        # defocused foreground edges to reveal the correctly occluded background.
        # No post-composite Gaussian blur, no depth-mask foreground halo.
        total=np.zeros((H,W,3),dtype=np.float32)
        levels=np.arange(256,dtype=np.float32)/255
        lut=np.where(levels<=.04045,levels/12.92,((levels+.055)/1.055)**2.4)
        for x,y in aperture_disk(scene.aperture_samples):
            c=camera.lens_sample(x*scene.aperture_radius,y*scene.aperture_radius,focus)
            total+=lut[_render_pinhole(scene,t,c,tile)]
        total/=scene.aperture_samples
        rgb=np.where(total<=.0031308,12.92*total,1.055*np.maximum(total,0)**(1/2.4)-.055)
        image=Image.fromarray(np.clip(rgb*255+.5,0,255).astype(np.uint8))
    return image.resize((width,height),Image.Resampling.LANCZOS) if ss==2 else image


def _render_pinhole(scene,t,camera,tile):
    W,H=camera.width,camera.height
    prepared=[]
    for s in scene.surfaces:
        if s.opacity==0: continue
        o,u,v=s.geometry(t); corners=camera.project(s.corners(t)); mat=projection_matrix(camera,o,u,v)
        # Exact edge-on surfaces have zero projected area and should disappear, not stretch.
        if abs(np.linalg.det(mat)) < 1e-8: continue
        normal=np.cross(u,v); front=np.dot(normal,camera.position-o)>0
        tex=s.texture if front or s.back is None else s.back[:,::-1]
        x0,y0=np.floor(corners.min(axis=0)).astype(int); x1,y1=np.ceil(corners.max(axis=0)).astype(int)
        if x1<=0 or y1<=0 or x0>=W or y0>=H: continue
        prepared.append((np.linalg.inv(mat),tex,s.opacity,(x0,y0,x1,y1)))
    output=np.empty((H,W,3),dtype=np.uint8); bg=np.array(scene.background,dtype=np.float32)/255
    for y0 in range(0,H,tile):
        for x0 in range(0,W,tile):
            y1=min(y0+tile,H); x1=min(x0+tile,W)
            yy,xx=np.mgrid[y0:y1,x0:x1].astype(float)+.5
            rgba=[]; depths=[]
            for inv,tex,op,(bx0,by0,bx1,by1) in prepared:
                if x0>=bx1 or x1<=bx0 or y0>=by1 or y1<=by0: continue
                den=inv[2,0]*xx+inv[2,1]*yy+inv[2,2]
                safe=np.where(abs(den)>1e-12,den,1.)
                u=(inv[0,0]*xx+inv[0,1]*yy+inv[0,2])/safe
                v=(inv[1,0]*xx+inv[1,1]*yy+inv[1,2])/safe
                valid=(den>0)&(u>=0)&(u<=1)&(v>=0)&(v<=1)
                if not np.any(valid): continue
                pix=np.zeros((*xx.shape,4),np.float32)
                pix[valid]=bilinear(tex,u[valid],v[valid])*op
                d=np.full(xx.shape,-np.inf)
                d[valid]=np.round(1/den[valid],6)  # coplanar ties: explicit order, then authored order
                rgba.append(pix); depths.append(d)
            rgb=np.broadcast_to(bg,(*xx.shape,3)).copy()
            if rgba:
                pixels=np.stack(rgba); order=np.argsort(-np.stack(depths),axis=0,kind="stable")
                for idx in order:
                    p=np.take_along_axis(pixels,idx[None,...,None],axis=0)[0]
                    rgb=p[...,:3]+rgb*(1-p[...,3:4])
            output[y0:y1,x0:x1]=np.clip(rgb*255+.5,0,255).astype(np.uint8)
    return output


def render_video(scene,output,width=640,height=360,fps=12,duration=3.,*,ss=1,force=False):
    output=Path(output).resolve()
    if output.suffix.lower()!=".mp4": raise ValueError("video output must be .mp4")
    if output.exists() and not force: raise FileExistsError(f"refusing overwrite: {output}")
    if width%2 or height%2 or min(width,height)<2 or max(width,height)>4096 or not 1<=fps<=60 or not 0<duration<=60:
        raise ValueError("even dimensions <=4096, 1–60 fps, duration 0–60s")
    frames=max(1,round(duration*fps)); scene.preflight(frames,width,height)
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("FFmpeg executable required")
    output.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix=".camera25d-",suffix=".mp4",dir=output.parent); os.close(fd)
    try:
        with tempfile.TemporaryFile() as log:
            proc=subprocess.Popen([ffmpeg,"-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{width}x{height}","-framerate",str(fps),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",temp],stdin=subprocess.PIPE,stderr=log)
            try:
                for i in range(frames):
                    proc.stdin.write(render_frame(scene,i/max(1,frames-1),width,height,ss=ss).tobytes())
                proc.stdin.close()
                if proc.wait()!=0: raise RuntimeError("FFmpeg encoding failed")
            except BaseException:
                proc.kill(); proc.wait(); log.seek(0)
                err=log.read().decode(errors="replace")[-2000:]
                if err: print(err)
                raise
        if os.path.getsize(temp)==0: raise RuntimeError("empty encode")
        if output.exists() and not force: raise FileExistsError(output)
        os.replace(temp,output)
    finally:
        Path(temp).unlink(missing_ok=True)
    return {"output":str(output),"frames":frames,"duration":frames/fps,"width":width,"height":height,"fps":fps,"backend":"camera25d-cpu","version":VERSION,"optics_start":scene.optics(0,width,height),"optics_end":scene.optics(1 if frames>1 else 0,width,height)}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene",type=Path); parser.add_argument("--output",type=Path)
    parser.add_argument("--width",type=int,default=640); parser.add_argument("--height",type=int,default=360)
    parser.add_argument("--fps",type=int,default=12); parser.add_argument("--duration",type=float,default=3)
    parser.add_argument("--ss",type=int,choices=(1,2),default=1); parser.add_argument("--validate",action="store_true")
    parser.add_argument("--force",action="store_true")
    parser.add_argument("--optics",type=float,help="inspect camera and focus at normalized time [0,1]")
    args=parser.parse_args(argv)
    scene=Scene.load(args.scene)
    if not 2<=min(args.width,args.height) or max(args.width,args.height)>4096 or not 1<=args.fps<=60 or not 0<args.duration<=60:
        parser.error("invalid render dimensions, fps, or duration")
    if args.optics is not None:
        if not 0<=args.optics<=1: parser.error("--optics must be in [0,1]")
        print(json.dumps(scene.optics(args.optics,args.width,args.height))); return 0
    if args.validate:
        n=max(1,round(args.fps*args.duration)); scene.preflight(n,args.width,args.height)
        print(json.dumps({"valid":True,"sampled_frames":n,"surfaces":len(scene.surfaces)})); return 0
    if not args.output: parser.error("--output is required unless --validate")
    print(json.dumps(render_video(scene,args.output,args.width,args.height,args.fps,args.duration,ss=args.ss,force=args.force)))
    return 0


if __name__=="__main__": raise SystemExit(main())
