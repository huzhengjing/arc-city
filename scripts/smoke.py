"""Fast local contract checks without external media or a full render."""
import setup
if __name__=="__main__":setup.check()
import tempfile,json
from pathlib import Path
import numpy as np
from PIL import Image
import plan,film,sound,pulse
def main():
    assert plan.CUTS==sound.FRAMES and len(sound.CUTS)==30
    assert sound.CUTS[-1]==476*1600 and sound.LENGTH==960000
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        source=root/'input.json'
        source.write_text(json.dumps([[f'弧{i}',f'Arc {i}','木质桥面'] for i in range(30)]),'utf8')
        story=plan.load_story('测试城',source)
        p=root/'test'
        plan.create_project('测试城',p,story)
        data=json.loads((p/'project.json').read_text('utf8'))
        assert len(data['shots'])==30 and data['shots'][-1]['start_frame']==476
        try:plan.create_project('测试城',p,story)
        except ValueError:pass
        else:raise AssertionError('overwrite')
        jpg=p/'media/01.png'
        y,x=np.indices((180,320))
        Image.fromarray(np.where((y>film.ARC[x*6]/6+4)[:,:,None],[36,64,97],[236,238,246]).astype('uint8')).save(jpg)
        frame=next(film.read(jpg,1))
        maps=film.warp(frame,{})
        z=film.remap(frame,maps)
        assert np.median(abs(film.curve(z)[0]))<3
        for i in [1,2,30]:
            box,lab=film.label('测试城',i,data['shots'][i-1])
            assert lab[:,:,3].max()>0
        film.layout(True)
        assert (film.W,film.H)==(1080,1920)
        vertical=np.repeat(np.where(film.Y>film.ARC+23,35,230).astype('uint8')[:,:,None],3,axis=2)
        aligned=film.remap(vertical,film.warp(vertical,{}))
        assert np.max(abs(film.curve(aligned)[0]))<=3
        plan.create_project('测试城',root/'vertical',story,True)
        assert '9:16' in (root/'vertical/prompts/30-video.txt').read_text('utf8')
        for i in [1,2,30]:
            l,top,r,b=film.label('测试城',i,data['shots'][i-1])[0]
            assert 0<=l<r<=1080 and 0<=top<b<960
        film.layout()
        t=np.zeros(12000*10)
        t[1200::5000]=1
        result=pulse.estimate(t)
        assert abs(result['bpm']-144)<2,result
    print('PASS plan / no overwrite / timeline / arc / labels / tempo')
if __name__=='__main__':main()
