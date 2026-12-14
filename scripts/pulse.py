"""Suggest tempo and a beat phase, not a verified downbeat."""
import setup
import sys,subprocess as sp
from pathlib import Path
import numpy as np
def estimate(x):
    if len(x)<12000*6 or x.std()<1e-5:raise ValueError('需要至少六秒有节奏的音频')
    a=np.lib.stride_tricks.sliding_window_view(x,512)[::120]
    spectrum=np.log1p(5*np.abs(np.fft.rfft(a*np.hanning(512))))
    flux=np.maximum(0,np.diff(spectrum,axis=0)).sum(1)
    o=flux-flux.mean()
    corr=np.fft.irfft(abs(np.fft.rfft(o,n=2*len(o)))**2)
    tempos=np.arange(75,180,.1)
    step=6000/tempos
    vals=sum(np.interp(step*i,np.arange(len(o)),corr[:len(o)])/np.sqrt(i) for i in range(1,7))
    k=vals.argmax()
    grid=np.arange(0,len(o)-step[k],step[k])
    phase=max(range(round(step[k])),key=lambda j:flux[np.rint(grid+j).astype(int)].sum())
    return dict(bpm=round(float(tempos[k]),1),offset=round(phase/100+.021,3))
if __name__=='__main__':
    data=sp.check_output(['ffmpeg','-v','error','-i',str(Path(sys.argv[1]).resolve()),'-t','60','-ac','1','-ar','12000','-f','f32le','-'])
    print('估算值，请试听核对首拍和倍速',estimate(np.frombuffer(data,'<f4')))
