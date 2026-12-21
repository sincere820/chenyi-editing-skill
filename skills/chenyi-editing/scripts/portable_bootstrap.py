"""Private Windows-x64 bundle: verify, render registered styles, optionally install.

The bundle supplies its own Python/Pillow and font files. No downloads, system
font installation, cache extraction, registry changes or credential transfer.
"""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys,time
from pathlib import Path
sys.dont_write_bytecode=True

def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as stream:
  for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
 return h.hexdigest()

def verify(root):
 meta=json.loads((root/'bundle.json').read_text(encoding='utf8'))
 if sys.platform!='win32' or platform.machine().lower() not in ['amd64','x86_64']:raise RuntimeError('This bundle supports Windows x64 only')
 if list(sys.version_info[:3])!=meta['runtime']['python_version']:raise RuntimeError('Launch with the bundled Python runtime')
 for name,expected in meta['files'].items():
  file=(root/name).resolve()
  if root.resolve() not in file.parents or not file.is_file() or digest(file)!=expected:raise RuntimeError('Bundle integrity failed: '+name)
 import PIL
 if PIL.__version__!=meta['runtime']['pillow_version']:raise RuntimeError('Wrong Pillow version')
 return meta

def check(root,meta,out,skill=None,installed=False):
 from PIL import Image
 skill=skill or root/'skill';sys.path.insert(0,str(skill/'scripts'))
 from style_registry import load_style
 from native_style_renderer import resolve_fonts,render_preview
 if not installed:
  os.environ['CHENYI_FONTS_DIR']=str(root/'fonts');os.environ['CHENYI_PORTABLE_STRICT']='1'
 else:
  os.environ.pop('CHENYI_FONTS_DIR',None);os.environ.pop('CHENYI_PORTABLE_STRICT',None)
 out.mkdir(parents=True,exist_ok=False);report=dict(status='pass',bundle_id=meta['bundle_id'],bundle_manifest_sha256=digest(root/'bundle.json'),python=sys.executable,pillow=meta['runtime']['pillow_version'],fonts=[],styles=[],scope='Eight static styles, exact font bytes, pinned runtime, tool launch. Not Jianying GUI or ASR/full-video/listening verification.')
 for sid in meta['primary_styles']:
  row,p=load_style(sid);fonts=resolve_fonts(p)
  for name,file in fonts.items():
   if not Path(file).resolve().is_relative_to((root/'fonts').resolve()):raise RuntimeError('Font escaped portable bundle: '+file)
   item=dict(name=name,path=file,sha256=digest(file))
   if item not in report['fonts']:report['fonts'].append(item)
  target=out/(sid+'.png');render_preview(p,skill/'styles'/row['profile'],target)
  pixels=Image.open(target).convert('RGBA').tobytes();actual=hashlib.sha256(pixels).hexdigest();expected=meta['reference_pixels'][sid]
  if actual!=expected:raise RuntimeError('Style pixels differ from frozen reference: '+row['name'])
  report['styles'].append(dict(name=row['name'],id=sid,pixel_sha256=actual,reference_match=True,image=str(target)))
 for name in ['ffmpeg','ffprobe']:
  file=root/'runtime/tools'/(name+'.exe');p=subprocess.run([str(file),'-version'],capture_output=True)
  if p.returncode:raise RuntimeError(name+' failed to launch: '+p.stderr.decode('utf8','replace')[-1000:])
  report[name]=p.stdout.decode('utf8','replace').splitlines()[0]
 (out/'验收报告.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 return report

def install(root,meta,home):
 managed=home/'.chenyi-editing/bundles'/meta['bundle_id'];targets=[home/'.codex/skills/chenyi-editing',home/'.agents/skills/chenyi-editing']
 # Preflight everything before writing either skill installation.
 for target in targets:
  if target.exists():
   raise FileExistsError('Existing skill preserved: '+str(target)+' . Run --check-only, then merge with the existing local configuration; this installer never overwrites it.')
 if managed.exists():raise FileExistsError('Existing managed bundle preserved: '+str(managed))
 managed.parent.mkdir(parents=True,exist_ok=True)
 managed.mkdir()
 for top in ['runtime','fonts','skill','references','native-effects']:
  source=root/top
  if source.exists():shutil.copytree(source,managed/top,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for file in root.iterdir():
  if file.is_file():shutil.copy2(file,managed/file.name)
 config=dict(schema_version=1,bundle_id=meta['bundle_id'],strict_fonts=True,font_dirs=[str(managed/'fonts')],enforce_renderer_versions=True,python_version=meta['runtime']['python_version'],pillow_version=meta['runtime']['pillow_version'],runtime_python=str(managed/'runtime/python/python.exe'),tools={k:str(managed/'runtime/tools'/(k+'.exe')) for k in ['ffmpeg','ffprobe']},native_effects=str(managed/'native-effects'),scope='Local eight-style renderer; original footage/B-roll/music/ASR/Jianying client are separate.')
 for target in targets:
  target.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(managed/'skill',target)
  (target/'local-config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf8')
 return managed,targets

def main():
 if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf8')
 if hasattr(sys.stderr,'reconfigure'):sys.stderr.reconfigure(encoding='utf8')
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check-only',action='store_true');ap.add_argument('--output');ap.add_argument('--home',help='Test override; default is the current user home');a=ap.parse_args()
 root=Path(__file__).resolve().parent;meta=verify(root)
 out=Path(a.output).resolve() if a.output else root/('验收结果-'+time.strftime('%Y%m%d-%H%M%S'))
 report=check(root,meta,out)
 if a.check_only:
  print(json.dumps(dict(status='pass',report=str(out/'验收报告.json'),styles=report['styles']),ensure_ascii=False,indent=2));return
 managed,targets=install(root,meta,Path(a.home).resolve() if a.home else Path.home())
 final=dict(status='installed',managed_bundle=str(managed),skills=[str(x) for x in targets],report=str(out/'验收报告.json'),next='Use local-config.json runtime_python and tools. The managed bundle keeps all fonts/runtime after the original unpacked folder is removed.')
 (out/'安装结果.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(final,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
