"""Local matte / curved seam finishing. Opt-in, no semantic segmentation.
Inputs use straight RGBA for clean_matte; all movement uses premultiplied RGBA.
Explicit artist-approved stationary mask; protects true cut boundary rather than
assuming the inner edge of a rectangular sprite is the cut seam.
"""
import cv2
import numpy as np


def clean_matte(rgba, *, min_area=24, threshold=16, padding=2):
    a=np.asarray(rgba)
    if a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=4 or min_area<1 or not 1<=threshold<=254 or padding<0:
        raise ValueError('expected uint8 RGBA and valid matte settings')
    # Avoid eroding the character silhouette and intentional strand holes.
    # Only remove unsupported tiny components. Explicit opt-in per asset.
    n,labels,stats,_=cv2.connectedComponentsWithStats((a[...,3]>=threshold).astype(np.uint8),8)
    keep=np.flatnonzero(stats[1:,cv2.CC_STAT_AREA]>=min_area)+1
    support=np.isin(labels,keep).astype(np.uint8)
    if padding:
        support=cv2.dilate(support,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*padding+1,2*padding+1)))
    out=a.copy();out[(support==0)|(a[...,3]==0)]=0
    return out


def seam_weight(stationary_alpha, *, hold=6., transition=24., root_hold=0., root_transition=0.):
    """Zero along artist-confirmed stationary geometry and a surrounding guard band.
    Distance is measured in actual texture pixels; root_hold/root_transition use y.
    For motion extent > guard width choose a wider hold or paint overlapping underlay.
    """
    a=np.asarray(stationary_alpha)
    if a.ndim!=2 or hold<0 or transition<=0 or root_hold<0 or root_transition<0 or not np.isfinite([hold,transition,root_hold,root_transition]).all():
        raise ValueError('invalid seam mask/settings')
    d=cv2.distanceTransform((a<8).astype(np.uint8),cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
    t=np.clip((d-hold)/transition,0,1);weight=t*t*(3-2*t)
    if root_transition>0:
        y=np.clip((np.arange(a.shape[0],dtype=np.float32)-root_hold)/root_transition,0,1);weight*=((y*y*(3-2*y))[:,None])
    return weight.astype(np.float32)


def bend_guarded(part,weight,dx,dy=0.):
    """Inverse texture warp confined to the explicitly flexible part. No full-body warp."""
    a=np.asarray(part);w=np.asarray(weight,dtype=np.float32)
    if a.dtype!=np.uint8 or a.ndim!=3 or a.shape[2]!=4 or a.shape[:2]!=w.shape or np.any(a[...,:3]>a[...,3,None]) or not np.isfinite(w).all() or w.min()<0 or w.max()>1 or not np.isfinite([dx,dy]).all():
        raise ValueError('invalid part, weight or motion')
    if dx==0 and dy==0:return a.copy()
    y,x=np.indices(w.shape,dtype=np.float32)
    return cv2.remap(a,x-w*np.float32(dx),y-w*np.float32(dy),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)


def blend_expression(states,closure):
    """Linear interpolation between artist-authored, aligned premultiplied states.
    No extrapolation, no global face warp. Blend only after inspection for ghosting.
    """
    if len(states)<2 or not np.isfinite(closure):raise ValueError('invalid expression')
    q=np.clip(closure,0,1)*(len(states)-1);i=int(np.floor(q));j=min(i+1,len(states)-1);t=q-i
    a,b=np.asarray(states[i]),np.asarray(states[j]);
    if a.shape!=b.shape:raise ValueError('unaligned states')
    return np.rint(a.astype(np.float32)*(1-t)+b.astype(np.float32)*t).astype(np.uint8)
