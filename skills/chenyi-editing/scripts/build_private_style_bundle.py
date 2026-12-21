"""Freeze a private Windows-x64 style bundle from this verified local runtime.

Contains locally licensed font binaries; keep this export out of public GitHub.
No source footage, credentials, music, B-roll library or ASR model is included.
"""
import argparse,copy,hashlib,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()

def main():
 import PIL
 from PIL import Image
 from native_style_renderer import resolve_fonts,render_preview
 from style_registry import load_style
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',required=True);ap.add_argument('--ffmpeg',required=True);ap.add_argument('--ffprobe',required=True);a=ap.parse_args()
 if sys.platform!='win32' or sys.maxsize<2**32:raise RuntimeError('Build with the validated Windows x64 Python')
 out=Path(a.output).resolve()
 if out.exists():raise FileExistsError('Use a new private export folder')
 out.mkdir(parents=True);skill=Path(__file__).resolve().parents[1]
 shutil.copytree(skill,out/'skill',ignore=shutil.ignore_patterns('__pycache__','*.pyc','local-config.json'))
 shutil.copy2(skill/'scripts/portable_bootstrap.py',out/'migrate.py')
 runtime=out/'runtime/python';runtime.mkdir(parents=True);base=Path(sys.base_prefix)
 for p in base.iterdir():
  if p.is_file() and (p.suffix.lower() in ['.exe','.dll'] or p.name=='LICENSE.txt'):shutil.copy2(p,runtime/p.name)
 shutil.copytree(base/'DLLs',runtime/'DLLs',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 if (base/'python311.zip').is_file():shutil.copy2(base/'python311.zip',runtime/'python311.zip')
 else:
  with zipfile.ZipFile(runtime/'python311.zip','w',compression=zipfile.ZIP_STORED) as z:
   for p in (base/'Lib').rglob('*'):
    if not p.is_file():continue
    rel=p.relative_to(base/'Lib')
    if any(x in rel.parts for x in ['site-packages','__pycache__','test','tests','idlelib','turtledemo','ensurepip']):continue
    if p.suffix=='.pyc':continue
    z.write(p,rel.as_posix())
 site=runtime/'Lib/site-packages';site.mkdir(parents=True);pilroot=Path(PIL.__file__).parent
 shutil.copytree(pilroot,site/'PIL',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for p in pilroot.parent.glob('pillow-*.dist-info'):shutil.copytree(p,site/p.name)
 for p in pilroot.parent.glob('pillow.libs'):
  if p.is_dir():shutil.copytree(p,site/p.name)
 (runtime/'python311._pth').write_text('python311.zip\nDLLs\nLib/site-packages\n.\nimport site\n',encoding='ascii')
 tools=out/'runtime/tools';tools.mkdir();shutil.copy2(a.ffmpeg,tools/'ffmpeg.exe');probe=Path(a.ffprobe);shutil.copy2(probe,tools/'ffprobe.exe')
 for p in probe.parent.glob('*.dll'):shutil.copy2(p,tools/p.name)
 lic=subprocess.run([a.ffmpeg,'-L'],capture_output=True);(tools/'ffmpeg-license.txt').write_bytes(lic.stdout+lic.stderr)
 idx=json.loads((skill/'styles/index.json').read_text(encoding='utf8'));ids=idx['primary_style_ids'];fonts_manifest={};native_cache=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'JianyingPro/User Data/Cache/effect'
 for sid in ids:
  _,p=load_style(sid)
  for key,file in resolve_fonts(p).items():
   spec=p['font_resources'][key];dest=out/'fonts'/spec['effect_id']/spec['filename'];dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():shutil.copy2(file,dest)
   fonts_manifest[key]=dict(spec,path=dest.relative_to(out).as_posix())
 # Optional raw animation caches are backups, not a claim of Jianying compatibility.
 effect_ids=set()
 for sid in ids:
  row,_=load_style(sid);j=json.loads((skill/'styles'/row['folder']/'native-template.json').read_text(encoding='utf8'))
  for m in j.get('materials',{}).get('material_animations',[]):
   effect_ids.update(x['id'] for x in m.get('animations',[]) if x.get('id'))
 effects={}
 for ident in sorted(effect_ids):
  src=native_cache/ident
  if src.is_dir():shutil.copytree(src,out/'native-effects'/ident);effects[ident]='included_unverified_native_cache'
  else:effects[ident]='not_found_not_required_for_local_static_renderer'
 os.environ['CHENYI_FONTS_DIR']=str(out/'fonts');os.environ['CHENYI_PORTABLE_STRICT']='1'
 reference=out/'references';reference.mkdir();pixels={}
 for sid in ids:
  row,p=load_style(sid);f=reference/(sid+'.png');render_preview(p,skill/'styles'/row['profile'],f)
  pixels[sid]=hashlib.sha256(Image.open(f).convert('RGBA').tobytes()).hexdigest();f.with_suffix('.render.json').unlink()
 (out/'fonts-manifest.json').write_text(json.dumps(fonts_manifest,ensure_ascii=False,indent=2),encoding='utf8')
 instructions='''八套风格私有迁移包（Windows x64）
双击“一键迁移并验证.cmd”。不必安装Python、不必重新缓存剪映字体、不联网下载。
程序会先校验包内文件，使用自带Python/Pillow从包内字体渲染八张图，与冻结参考逐像素比较，检查FFmpeg/ffprobe能启动，然后安装到当前用户的.codex/skills及.agents/skills。
字体与运行环境复制进当前用户的.chenyi-editing/bundles，安装成功后可移走原解压目录。若已有同名技能，安装会停止并保留旧文件，请先用--check-only检查，再合并本地改动；不会强行覆盖。
在终端只检查：一键迁移并验证.cmd --check-only
八套名称：V1风格、V1升级版、V2风格、V2升级版风格、V3风格、V3升级版风格、V4风格、V5风格。
本包只覆盖八套风格及本地合成环境；原片、B-roll、BGM、封面底图、ASR模型、剪映客户端及账号不在包内。完整剪辑仍需迁移这些素材或重新配置转写服务。
原生剪映动画缓存仅作备份；剪映原生导出、客户端版本与授权需在新电脑另验证。本包检验的是冻结本地渲染器，不能替代原生剪映验收。
包含个人使用的字体备份，请保存在自己的电脑/私有存储，不上传公共GitHub。系统范围为Windows x64；不是macOS或ARM安装包。
'''
 (out/'README-迁移说明.txt').write_text(instructions,encoding='utf8')
 (out/'一键迁移并验证.cmd').write_text('@echo off\nchcp 65001 >nul\nsetlocal\n"%~dp0runtime\\python\\python.exe" -I "%~dp0migrate.py" %*\nset "CHENYI_EXIT=%errorlevel%"\necho.\nif "%CHENYI_EXIT%"=="0" (echo [OK] Migration or validation finished.) else (echo [FAILED] Existing files were preserved. Read the error above.)\nif "%~1"=="" pause\nexit /b %CHENYI_EXIT%\n',encoding='utf8',newline='\r\n')
 meta=dict(schema_version=1,bundle_id='chenyi-eight-styles-2.3.0-win64',skill_version='2.3.0',scope='Eight confirmed styles and local rendering environment, not the full footage/model library',primary_styles=ids,runtime=dict(python_version=list(sys.version_info[:3]),python_full=sys.version,pillow_version=PIL.__version__,platform='Windows-x64'),fonts=fonts_manifest,native_effects=effects,reference_pixels=pixels,files={})
 for p in sorted(out.rglob('*')):
  if p.is_file():meta['files'][p.relative_to(out).as_posix()]=digest(p)
 (out/'bundle.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps(dict(bundle=str(out),files=len(meta['files']),fonts=len(fonts_manifest),runtime=meta['runtime']),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
