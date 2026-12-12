"""Check an edited clip against exact stream, frame and audio counts and an optional reference mix.
Dependencies: Python 3.10+, PyAV, numpy and scipy. No network, media rewriting or path logging.
Assumes SDR 8-bit YUV and a CFR edit. Visual alerts are candidates for human inspection.
"""
import argparse, hashlib, json, time
from fractions import Fraction
from pathlib import Path
import av
import numpy as np
from scipy import signal

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as src:
        for block in iter(lambda:src.read(4<<20),b''):h.update(block)
    return h.hexdigest()

def runs(points,minimum):
    ans=[]
    for p in points:
        if ans and p==ans[-1][1]:ans[-1][1]+=1
        else:ans.append([p,p+1])
    return [pair for pair in ans if pair[1]-pair[0]>=minimum]

def check_video(path,fps,frames,size=None,thumb=None):
    # Downsample the decoded Y plane by pixel-center indexing rather than converting a 4K frame to RGB.
    with av.open(str(path)) as f:
        st=f.streams.video[0]
        if size and size!=(st.width,st.height):raise ValueError(f'Received {st.width}x{st.height}, expected {size}')
        if st.width<320 or st.height<180:raise ValueError('Below 320x180')
        st.thread_type='FRAME';st.thread_count=6
        y=((np.arange(90)+.5)*st.height/90).astype(int)
        x=((np.arange(160)+.5)*st.width/160).astype(int)
        n=0;black=[];flat=[];motion=[];prev=None
        if thumb is not None:thumbs=np.lib.format.open_memmap(str(thumb),mode='w+',dtype='uint8',shape=(frames,90,160))
        for frame in f.decode(st):
            if frame.is_corrupt or frame.pts is None or frame.pts*frame.time_base!=Fraction(n,fps):raise RuntimeError(f'Timebase or decode failure at frame {n}: {frame.pts} {frame.time_base}')
            if (frame.width,frame.height)!=(st.width,st.height) or n>=frames:raise ValueError('Frame count exceeded or dimensions changed')
            if frame.format.name not in ('yuv420p','yuvj420p','yuv422p','yuv444p','nv12'):raise ValueError('For 8-bit SDR video only')
            p=frame.planes[0]
            small=np.ndarray((frame.height,p.line_size),dtype=np.uint8,buffer=p)[y[:,None],x]
            if small.max()<=23:black.append(n)
            if prev is not None:
                mae=float(np.mean(abs(small.astype(np.int16)-prev)))
                if mae<.08:flat.append(n)
                motion.append(mae)
            prev=small
            if thumb is not None:thumbs[n]=small
            n+=1
        if n!=frames:raise RuntimeError(f'Expected {frames} frames, got {n}')
        if thumb is not None:thumbs.flush()
        return dict(codec=st.codec_context.name,width=st.width,height=st.height,frames=n,rate=fps,ptsExact=True,blackAtLeastHalfSecond=runs(black,max(1,fps//2)),lowMotionAtLeastTwoSeconds=runs(flat,fps*2),motionMedian=round(float(np.median(motion)),4) if motion else 0)

def decode_audio(path):
    waves=[];count=0
    with av.open(str(path)) as f:
        st=f.streams.audio[0];sr=st.codec_context.sample_rate
        if sr!=48000 or st.channels!=2:raise ValueError('Expected stereo 48 kHz')
        for a in f.decode(st):
            if a.is_corrupt or a.pts is None or a.pts*a.time_base!=Fraction(count,sr):raise ValueError(f'Audio gap or packet damage at {count}')
            count+=a.samples
            w=a.to_ndarray();w=w if a.format.is_planar else w.reshape(-1,2).T
            if w.dtype.kind=='i':w=w.astype(np.float32)/float(2**(8*w.itemsize-1))
            waves.append(w.astype(np.float32,copy=False))
    return np.concatenate(waves,axis=1)
def check_audio(path,seconds,reference=None,checkpoints=None):
    samples=round(seconds*48000);a=decode_audio(path)
    if not 0<=a.shape[1]-samples<1024:raise ValueError('Unexpected audio sample count')
    size=a.shape[1];a=a[:,:samples]
    if not np.isfinite(a).all():raise ValueError('Invalid sample')
    p=abs(a).max()
    info={'samplesPerChannel':samples,'tailCodecPadding':size-samples,'peakDbFS':round(float(20*np.log10(max(p,1e-10))),3),'clipSamples':int((abs(a)>=1).sum())}
    if reference:
        ref=decode_audio(reference)
        if ref.shape[1]!=samples:raise ValueError('Reference mix length differs')
        rows=[];w=min(1.,seconds/4);sr=48000;tolerance=min(4800,int(w*sr/4))
        for t in checkpoints or np.arange(1.,seconds-1,10):
            center=round(t*sr);s=center-round(w*sr/2);e=center+round(w*sr/2)
            if s<tolerance or e+tolerance>samples:continue
            x=ref[:,s:e].mean(axis=0).astype('float64');y=a[:,s-tolerance:e+tolerance].mean(axis=0).astype('float64')
            if np.var(x)<1e-8:continue
            # Lag by normalized correlation. A raw dot product favours the louder edge of a fading tone.
            x-=x.mean()
            sums=np.r_[0.,y.cumsum()]
            sq=np.r_[0.,np.cumsum(y*y)]
            d=len(x)
            energy=(sq[d:]-sq[:-d])-(sums[d:]-sums[:-d])**2/d
            ncc=signal.correlate(y,x,mode='valid',method='fft')/np.sqrt(np.maximum(energy,1.e-18)*np.sum(x*x))
            index=int(ncc.argmax())
            corr=float(ncc[index])
            rows.append([round(float(t),4),index-tolerance,round(corr,5)])
        if not rows:raise ValueError('No audible reference windows')
        info['windows_sec_lagSamples_correlation']=rows
        info['maxAbsLagSamples']=max(abs(r[1]) for r in rows)
        info['minCorrelation']=min(r[2] for r in rows)
    return info

def main():
    p=argparse.ArgumentParser()
    p.add_argument('file',type=Path);p.add_argument('--frames',type=int,required=True);p.add_argument('--fps',type=int,default=30)
    p.add_argument('--size',help='e.g. 3840x2160')
    p.add_argument('--mix',type=Path);p.add_argument('--output',type=Path);p.add_argument('--thumbs',type=Path)
    p.add_argument('--no-audio',action='store_true',help='Only use for silent reels')
    a=p.parse_args();now=time.time()
    if a.frames<1 or a.fps<=0:raise ValueError('Positive frames and fps required')
    if a.mix and a.no_audio:p.error('Remove --no-audio to check the mix')
    if a.thumbs and a.thumbs.suffix.lower()!='.npy':p.error('Use a .npy grid file')
    if a.output and a.output.suffix.lower()!='.json':p.error('Use a .json report file')
    paths=[x for x in (a.file,a.mix,a.output,a.thumbs) if x]
    for i,x in enumerate(paths):
        for y in paths[i+1:]:
            if x.resolve()==y.resolve() or (x.exists() and y.exists() and x.samefile(y)):
                p.error('Inputs and outputs must be different files')
    v=check_video(a.file,a.fps,a.frames,tuple(map(int,a.size.lower().split('x'))) if a.size else None,a.thumbs)
    print('Video',v,flush=True)
    result=dict(file=a.file.name,sha256=digest(a.file),bytes=a.file.stat().st_size,video=v)
    if not a.no_audio:
        b=check_audio(a.file,a.frames/a.fps,a.mix)
        result['audio']=b;print('Audio',{k:t for k,t in b.items() if not isinstance(t,list)},flush=True)
    if a.output:a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    if a.mix and not a.no_audio and (b['maxAbsLagSamples']>480 or b['minCorrelation']<.9):raise RuntimeError('Review sync windows')
    print('Decode complete in',round(time.time()-now,1),'s',flush=True)
if __name__=='__main__':main()
