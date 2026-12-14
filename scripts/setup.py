"""Non-destructive preflight. Opt-in local dependencies and installation."""
import os,sys,subprocess as sp,shutil,argparse,importlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.deps'))
def font(kind='title'):
    names=['STXINGKA.TTF','simkai.ttf','STKAITI.TTF','Kaiti.ttc','STKaiti.ttf'] if kind=='title' else []
    names+=['STSONG.TTF','simsun.ttc','msyh.ttc','Songti.ttc','PingFang.ttc','NotoSerifCJK-Regular.ttc','NotoSansCJK-Regular.ttc','wqy-zenhei.ttc']
    dirs=[Path(os.getenv('WINDIR','C:/Windows'))/'Fonts',Path('/System/Library/Fonts'),Path('/System/Library/Fonts/Supplemental'),Path('/Library/Fonts'),Path('/usr/share/fonts/opentype/noto'),Path('/usr/share/fonts/truetype/wqy'),ROOT/'fonts']
    if kind=='en':
        names=['BASKVILL.TTF','times.ttf','Times New Roman.ttf','DejaVuSerif.ttf']+names
        dirs.append(Path('/usr/share/fonts/truetype/dejavu'))
    override=os.getenv('ARC_'+kind.upper()+'_FONT') or (os.getenv('ARC_FONT') if kind!='en' else None)
    for p in ([Path(override)] if override else [d/n for n in names for d in dirs]):
        if p.is_file(): return str(p)
    if kind=='en': return font('body')
    raise RuntimeError('中文字体缺失。安装 Noto Serif CJK 或设置 ARC_FONT 为中文字体完整路径。')
def check():
    errors=[]
    print('Python',sys.version.split()[0],sys.executable)
    if sys.version_info<(3,10):errors.append('需要 Python 3.10+，推荐 3.12')
    for mod in ('numpy','PIL.Image'):
        try:
            pkg=importlib.import_module(mod)
            print(mod,'OK',getattr(pkg,'__version__',''))
            if mod=='PIL.Image' and not hasattr(pkg,'Resampling'): raise ImportError('需要更新 Pillow')
        except Exception as e:errors.append(f'{mod}: {e} 在解压目录运行 python -X utf8 scripts/setup.py --deps 或双击 install-windows.cmd')
    try:
        from PIL import ImageFont
        for k in ('title','body','en'):
            f=ImageFont.truetype(font(k),36)
            if k!='en' and len({bytes(f.getmask(c)) for c in '杭州青岛北京'})<6:raise ValueError('缺中文字形 '+font(k))
            print(k,font(k))
    except ImportError:pass
    except Exception as e:errors.append(str(e))
    for name in ['ffmpeg','ffprobe']:
        try:print(sp.check_output([name,'-version']).decode(errors='replace').splitlines()[0][:95])
        except Exception:errors.append(f'缺少 {name}，安装 FFmpeg 并加入 PATH，重新打开终端')
    if shutil.which('ffmpeg'):
        try:sp.run('ffmpeg -v error -f lavfi -i color=size=64x64:rate=30 -f lavfi -i anullsrc=r=48000:cl=stereo -t 0.2 -af atempo=1.1 -c:a aac -c:v libx264 -pix_fmt yuv420p -f mp4 -movflags frag_keyframe+empty_moov pipe:1'.split(),stdout=sp.DEVNULL,check=True)
        except Exception:errors.append('需要支持 libx264、AAC、lavfi、atempo 的完整 FFmpeg')
    print('可用空间 %.1f GiB'%(shutil.disk_usage(Path.cwd()).free/2**30))
    if errors:raise SystemExit('\n'.join(errors))
    print('PASS 本地合成可用。生成模型与素材权限由当前助手另行确认。')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--deps',action='store_true',help='通过 pip 安装到技能私有 .deps')
    p.add_argument('--install',choices=['codex','claude','agents'])
    p.add_argument('--target',type=Path,help='自定义技能父目录')
    a=p.parse_args()
    if a.deps:
        needs=[]
        for mod,dep in [('numpy','numpy>=1.26,<3'),('PIL.Image','Pillow>=10,<14')]:
            try:
                pkg=importlib.import_module(mod)
                if mod=='PIL.Image' and not hasattr(pkg,'Resampling'):needs.append(dep)
            except Exception:needs.append(dep)
        if needs:
            print('将安装到技能私有目录',needs,flush=True)
            cmd=[sys.executable,'-m','pip','install','--only-binary=:all:','--upgrade','--target',str(ROOT/'.deps'),*needs]
            if sp.run(cmd).returncode:raise SystemExit('安装未完成。检查网络、pip 或使用 64 位 Python 3.12，详见 references/install.md')
            raise SystemExit(sp.call([sys.executable,'-X','utf8',__file__,*[i for i in sys.argv[1:] if i!='--deps']]))
    check()
    if a.install or a.target:
        parent=a.target or (Path(os.environ.get('CODEX_HOME',Path.home()/'.codex')) if a.install=='codex' else Path.home()/('.'+a.install))/'skills'
        dest=(parent/'arc-city').resolve()
        if dest==ROOT: print('已在安装位置');sys.exit()
        if dest.exists() or ROOT in dest.parents:raise SystemExit('目标已存在或嵌套，未覆盖 '+str(dest))
        dest.mkdir(parents=True)
        for f in ['SKILL.md','README.md','LICENSE','VERSION','CHANGELOG.md']:shutil.copy2(ROOT/f,dest)
        if (ROOT/'install-windows.cmd').exists():shutil.copy2(ROOT/'install-windows.cmd',dest)
        for d in ['agents','references','scripts','.deps','fonts','examples']:
            if (ROOT/d).is_dir():shutil.copytree(ROOT/d,dest/d,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        print('已安装',dest,'请重启宿主或新建对话。')
