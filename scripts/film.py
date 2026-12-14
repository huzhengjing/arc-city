"""Arc City compositor. Coordinates follow the project canvas."""
import setup
import sys,json,argparse,subprocess as sp,datetime,shutil
from pathlib import Path
try:
    import numpy as np
    import PIL.Image
except ImportError:
    setup.check()
    raise SystemExit(1)
from PIL import Image,ImageDraw,ImageFont,ImageOps
import sound

def layout(vertical=False):
    global W,H,X,Y,ARC
    W,H=(1080,1920) if vertical else (1920,1080)
    X=np.arange(W,dtype='f')
    Y=np.arange(H,dtype='f')[:,None]
    ARC=H/2+(1230-np.sqrt(1230**2-((X-W/2)*836/1920)**2))*1080/470
    if vertical:ARC=960+168*((X-540)/540)**2
layout()
def curve(v):
    a=np.asarray(Image.fromarray(v).convert('L'))
    r=np.arange(-140,141)[:,None]
    s=a[np.rint(ARC).astype(int)+r,np.arange(W)].astype('f')
    score=abs(s[6:]-s[:-6])
    score[1:-1]=(score[:-2]+2*score[1:-1]+score[2:])/4
    bins=np.linspace(0,W,49,dtype=int)
    score=np.add.reduceat(score,bins[:-1],axis=1)/np.diff(bins)
    score*=np.exp(-.5*(np.arange(-137,138)[:,None]/64)**2)
    return score.argmax(0)-137,score.max(0)
def warp(v,shot):
    dy,conf=curve(v)
    points=shot.get('arc_y')
    if points is not None:
        if len(points)<3 or min(points)<160 or max(points)>H-140:raise ValueError('arc_y 至少三个等距高度 距底部大于140px')
        err=np.interp(X,np.linspace(0,W-1,len(points)),points)-ARC
    else:
        lim=shot.get('search_px',90)
        keep=(conf>7)&(abs(dy)<=lim)
        if keep.sum()<12: return None
        xx=(np.arange(48)-23.5)/24
        for _ in range(3):
            fit=np.polyfit(xx[keep],dy[keep],min(3,keep.sum()-1))
            good=keep&(abs(dy-np.polyval(fit,xx))<21)
            if good.sum()<10:break
            keep=good
        err=np.polyval(fit,(X-W/2)/(W/2))
        err+=np.interp(X,(np.arange(48)[keep]+.5)*W/48-.5,np.clip((dy-np.polyval(fit,xx))[keep],-10,10))
    if np.max(abs(err))>145:raise ValueError('弧线偏差过大，请重构图')
    # Piecewise vertical mapping pins the top and bottom, with no horizontal shift.
    mesh=[]
    for l in range(0,W,24):
        r=min(l+24,W)
        mid=int(ARC[(l+r)//2])
        a,b=mid+float(err[l]),mid+float(err[r-1])
        mesh.extend([((l,0,r,mid),(l,0,l,a,r,b,r,0)),((l,mid,r,H),(l,a,l,H,r,H,r,b))])
    return mesh
def remap(v,maps):
    return np.array(Image.fromarray(v).transform((W,H),Image.Transform.MESH,maps,Image.Resampling.BILINEAR))
def asset(p,i):
    for ext in ('mp4','mov','m4v','webm','png','jpg','jpeg','webp'):
        path=p/'media'/f'{i:02}.{ext}'
        if path.is_file():return path
def read(path,n):
    if path.suffix in ('.png','.jpg','.jpeg','.webp'):
        with Image.open(path) as f:
            yield np.array(ImageOps.fit(ImageOps.exif_transpose(f).convert('RGB'),(W,H),Image.Resampling.LANCZOS))
        return
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_format','-of','json',str(path)]))
    dur=float(meta['streams'][0].get('duration') or meta['format']['duration'])
    if dur<=0: raise ValueError('请先转为有时长的 MP4')
    vf=f'fps={n/dur}:round=near,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},tpad=stop_mode=clone:stop=2'
    cmd=['ffmpeg','-v','error','-i',str(path),'-vf',vf,'-frames:v',str(n),'-f','rawvideo','-pix_fmt','rgb24','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        try:
            for _ in range(n):
                raw=proc.stdout.read(W*H*3)
                if len(raw)!=W*H*3:raise ValueError('视频帧不足 '+str(path))
                yield np.frombuffer(raw,np.uint8).reshape(H,W,3)
        finally:
            if proc.poll() is None:
                try:proc.terminate()
                except ProcessLookupError:pass
def label(city,i,s):
    im=Image.new('RGBA',(W,810 if H>W else 460))
    d=ImageDraw.Draw(im)
    ink=s.get('ink','#211d19')
    def text(word,y,size,kind,spacing=0,width=1490):
        width=min(width,W-180)
        for z in range(size,7,-1):
            f=ImageFont.truetype(setup.font(kind),z)
            if f.getlength(word)+spacing*(len(word)-1)<=width:break
        if spacing:
            step=z+spacing
            for j,ch in enumerate(word):d.text((W//2+(j-(len(word)-1)/2)*step,y),ch,font=f,anchor='mm',fill=ink)
        else:d.text((W//2,y),word,font=f,anchor='mm',fill=ink)
    if i==1:
        size=min(257,int(650/len(city))-20)
        text(city,500 if H>W else 242,max(size,11),'title',20,660)
        x=W//2+min(335,len(city)*(size+20)//2+24)
        top=396 if H>W else 138
        d.ellipse((x-25,top,x+25,top+50),fill='#ba3925')
    else:
        end=i==30
        h=s.get('title_y',(396 if end else 590) if H>W else (182 if end else 318))
        text(s['en'],h,56 if end else 40,'en')
        text(s['zh'],h+(66 if end else 48),28 if end else 22,'body',6)
    box=im.getbbox()
    return box,np.array(im.crop(box))
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def compose(p,conf,out,enc=None):
    tw,th=(180,320) if H>W else (320,180)
    sheet=Image.new('RGB',(tw*5,th*6))
    report=[]
    for i,s in enumerate(conf['shots'],1):
        path=asset(p,i)
        n=sound.FRAMES[i]-sound.FRAMES[i-1]
        stream=read(path,n)
        first=next(stream)
        movie=path.suffix in ('.mp4','.mov','.webm','.m4v')
        maps=warp(first,s)
        if 'ink' not in s and first[H//10:H*2//5,W//4:3*W//4].mean()<116:
            s=dict(s,ink='#fff4de')
        box,lab=label(conf['city'],i,s)
        l,t,r,b=box
        errs=[]
        for j in (range(n) if enc else [0]):
            f=next(stream) if j and movie else first
            v=remap(f,maps) if maps else f.copy()
            if not movie:
                # Subtle moving light, no camera movement.
                u=j/max(n-1,1)
                gain=1+(.043*np.exp(-((X/W-1.6*u+.3)/.22)**2)-.012)
                if i==30 and s.get('sun',True):
                    sun=(.19+.1*u)*W
                    h=np.interp(sun,X,ARC)+78-215*smooth(u*1.15)
                    dist=np.hypot(X-sun,Y-h)
                    glow=np.exp(-dist/133)*smooth(u*3)*(Y<ARC)
                    v=np.minimum(255,v+glow[:,:,None]*np.array([109,60,15],dtype='f')).astype('uint8')
                    mask=(dist<56)&(Y<ARC)
                    v[mask]=[255,246,213]
                v=np.minimum(v*gain[None,:,None],255).astype('uint8')
            if j in (0,n-1,n//2):
                dy,q=curve(v)
                valid=(q>7)&(abs(np.arange(48)-23.5)>2)
                errs.append([int(valid.sum()),float(np.median(abs(dy[valid]))) if valid.any() else None])
            fade=(.45+.55*smooth(j/7) if i==1 else smooth((j/30-.22)/.46) if i==30 else 1)
            if not enc:fade=1.0
            a=lab[:,:,3:4].astype('f')*(fade/255)
            v[t:b,l:r]=v[t:b,l:r]*(1-a)+lab[:,:,:3]*a
            if j==(n//2 if enc else 0):
                tile=Image.fromarray(v).resize((tw,th),Image.Resampling.LANCZOS)
                if not enc:
                    ImageDraw.Draw(tile).line([(k,ARC[k*6]/6) for k in range(tw)],'#ff3150',1)
                sheet.paste(tile,((i-1)%5*tw,(i-1)//5*th))
            if i==1 and j==21:
                for w,h,name in ([(1080,810,'4x3'),(1080,1440,'3x4')] if H>W else [(1440,1080,'4x3'),(810,1080,'3x4')]):
                    x=(W-w)//2
                    y=310 if H>W and h==810 else (H-h)//2
                    Image.fromarray(v[y:y+h,x:x+w]).save(out/f'cover-{name}.png')
            if enc:enc.stdin.write(v.tobytes())
        stream.close()
        report.append(dict(shot=i,source=path.name,aligned=maps is not None,samples=errs,review=maps is None or any(c<28 or m is None or m>3 for c,m in errs)))
    sheet.save(out/'board.jpg',quality=94)
    (out/'arcs.json').write_text(json.dumps(report,indent=1))
    print('弧线需人工复核', [r['shot'] for r in report if r['review']])
def verify(file):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))
    v,a=data['streams']
    if (v['width'],v['height'],v['avg_frame_rate'],v['nb_frames'],a['sample_rate'],a['channels'])!=(W,H,'30/1','600','48000',2) or abs(float(a['duration'])-20)>.025:raise ValueError('时长或格式不符')
    sp.run(['ffmpeg','-v','error','-xerror','-i',str(file),'-f','null','-'],check=True)
    pcm=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(file),'-vn','-ac','1','-f','f32le','-']),'<f4')
    hits=[]
    for t in sound.CUTS:
        lo=max(0,t-2880)
        z=pcm[lo:t+2880]
        w=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(z,480)[::48]*np.hanning(480)))
        flux=np.maximum(0,np.diff(np.log1p(w*4),axis=0)).sum(1)
        hits.append(int(flux.argmax())+5+(lo-t)//48)
    (file.parent/'timing.json').write_text(json.dumps(dict(nearest_window_peak_ms=hits,review=[i+1 for i,d in enumerate(hits) if abs(d)>33])))
    print('切点附近最强瞬态偏差 ms',hits)
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['status','preview','render','guide'])
    cli.add_argument('project',type=Path)
    cli.add_argument('--demo-score',action='store_true',help='无音乐时明确启用合成示范曲')
    a=cli.parse_args()
    p=a.project.resolve()
    conf=json.loads((p/'project.json').read_text(encoding='utf-8-sig'))
    layout(conf.get('width')==1080 and conf.get('height')==1920)
    if len(conf['shots'])!=30:raise ValueError('需要30镜')
    if a.mode=='guide':
        g=Image.new('RGB',(W,H),'#dce5ee')
        ImageDraw.Draw(g).polygon([(k,int(v)) for k,v in enumerate(ARC)]+[(W-1,H-1),(0,H-1)],fill='#324561')
        g.save(p/'arc-guide.png')
        return
    missing=[i for i in range(1,31) if not asset(p,i)]
    print('缺镜',missing,'静帧',sum(bool(asset(p,i)) and asset(p,i).suffix in ('.png','.jpg','.jpeg','.webp') for i in range(1,31)))
    if a.mode=='status':return
    if missing: raise SystemExit('请补齐 media/ 中的对应编号文件')
    if a.mode=='render' and not a.demo_score and not any((p/('music.'+e)).is_file() for e in sound.FORMATS):
        raise SystemExit('请提供 music.wav 或 music.mp3，生成方法见 music.txt。仅需合成示范可加 --demo-score。')
    out=p/(a.mode+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    out.mkdir()
    print(out,flush=True)
    if a.mode=='preview':compose(p,conf,out);return
    wav=sound.build(p,out/'score.wav')
    draft=out/'pending.mp4'
    cmd=f'ffmpeg -v error -f rawvideo -s {W}x{H} -pix_fmt rgb24 -r 30 -i pipe:0 -i'.split()+[str(wav)]+'-c:v libx264 -threads 5 -preset fast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k -movflags +faststart'.split()+[str(draft)]
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        compose(p,conf,out,enc)
    if enc.returncode:raise RuntimeError('编码失败')
    verify(draft)
    draft.rename(out/'film.mp4')
if __name__=='__main__':main()
