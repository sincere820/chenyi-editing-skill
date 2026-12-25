"""Render registered multi-font text and real frame assets; never substitute fonts.

This is a local renderer, not the Jianying engine. UI shadow values are stored
verbatim; Pillow blur is a separate preview parameter, not a percent conversion.
"""
import argparse, copy, hashlib, json, math, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

def local_settings():
    file=Path(__file__).resolve().parents[1]/'local-config.json'
    return json.loads(file.read_text(encoding='utf8')) if file.is_file() else {}

def resolve_fonts(profile):
    found={}
    config=local_settings()
    if config.get('enforce_renderer_versions'):
        import PIL
        if list(sys.version_info[:3])!=config['python_version'] or PIL.__version__!=config['pillow_version']:
            raise RuntimeError('Use the pinned renderer runtime: '+config['runtime_python'])
    roots=[Path(x) for x in config.get('font_dirs',[])]
    roots.extend(Path(x) for x in os.environ.get('CHENYI_FONTS_DIR','').split(os.pathsep) if x)
    strict=config.get('strict_fonts',False) or os.environ.get('CHENYI_PORTABLE_STRICT')=='1'
    if strict and not roots:raise ValueError('Strict portable mode requires a configured font directory')
    if not strict:roots.append(Path('E:/DYuchengMediaLibrary/assets_fonts'))
    cache=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'JianyingPro/User Data/Cache/effect'
    for key,spec in profile['font_resources'].items():
        candidates=[]
        for root in roots:
            if root.is_dir():candidates.extend(root.rglob(spec['filename']))
        folder=cache/spec['effect_id']
        if not strict and folder.is_dir():candidates.extend(folder.rglob(spec['filename']))
        selected=None
        for p in sorted(set(candidates)):
            if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==spec['sha256']:
                ImageFont.truetype(str(p),40);selected=p;break
        if selected is None:raise FileNotFoundError(f"Missing exact font: {key}; cache ID {spec['effect_id']}. No fallback permitted.")
        found[key]=str(selected)
    return found

def background(profile,profile_path):
    im=Image.new('RGBA',(1080,1920),'black');frame=profile['frame']
    if frame['kind']!='none':
        p=(Path(profile_path).parent/frame['asset']).resolve()
        if not p.is_file():raise FileNotFoundError(p)
        art=Image.open(p).convert('RGBA').resize((1080,1920),Image.Resampling.LANCZOS)
        if frame.get('composition_mode')=='overlay_full_frame':
            im.alpha_composite(art);return im
        if frame['kind']=='gold_geometry':im.alpha_composite(art)
        else:im=art
    x0,y0,x1,y1=profile['viewport'];ImageDraw.Draw(im).rectangle((x0,y0,x1-1,y1-1),fill='black')
    return im

def decoration_overlay(profile,profile_path):
    layer=Image.new('RGBA',(1080,1920))
    for row in profile.get('decorations',[]):
        p=(Path(profile_path).parent/row['asset']).resolve()
        layer.alpha_composite(Image.open(p).convert('RGBA'))
    return layer

def text_layers(profile,fonts,title=None,caption=None,roles=None,bindings=None):
    canvas=Image.new('RGBA',(1080,1920));details=[];bindings=bindings or {}
    for original in profile['text_layers']:
        row=copy.deepcopy(original);role=row['role']
        if roles is not None and role not in roles:continue
        txt=bindings.get(row['binding'],row['text'])
        if role=='title' and title is not None:txt='\n'.join(title) if isinstance(title,list) else title
        if role=='caption' and caption is not None:txt=caption
        if not txt:continue
        size=row['size_px'];lines=txt.split('\n');limit=row.get('max_width_px',980)
        while max(ImageFont.truetype(fonts[row['font_key']],max(1,round(size))).getlength(s) for s in lines)>limit:size-=.5
        font=ImageFont.truetype(fonts[row['font_key']],max(1,round(size)));cx,cy=row['center'];step=size*(1+row.get('line_spacing',.02))
        for i,line in enumerate(lines):
            mask=Image.new('L',canvas.size);draw=ImageDraw.Draw(mask);bb=font.getbbox(line)
            yy=cy+(i-(len(lines)-1)/2)*step
            draw.text((cx-(bb[0]+bb[2])/2,yy-(bb[1]+bb[3])/2),line,font=font,fill=255,stroke_width=1 if row.get('bold') else 0)
            if row.get('italic'):mask=mask.transform(mask.size,Image.Transform.AFFINE,(1,.2,-.2*yy,0,1,0),Image.Resampling.BICUBIC)
            opacity=row.get('opacity',1)
            if opacity!=1:mask=mask.point(lambda value:round(value*opacity))
            sh=row.get('shadow',{})
            if sh.get('enabled'):
                alpha=sh['ui']['opacity_percent']/100
                blur=mask.filter(ImageFilter.GaussianBlur(max(1,size*sh['local_renderer']['blur_font_ratio'])))
                blur=blur.point(lambda v:round(v*alpha));layer=Image.new('RGBA',canvas.size,(0,0,0,255));layer.putalpha(blur)
                angle=math.radians(sh['ui']['angle_degrees']);dist=sh['ui']['distance']
                canvas.alpha_composite(layer,(round(dist*math.cos(angle)),round(-dist*math.sin(angle))))
            col=row['line_colors'][min(i,len(row['line_colors'])-1)]
            glyph=Image.new('RGBA',canvas.size,col);glyph.putalpha(mask);canvas.alpha_composite(glyph)
        details.append(dict(role=role,binding=row['binding'],text=txt,font=row['font_key'],font_file=fonts[row['font_key']],size_px=size,center=row['center'],shadow=row.get('shadow')))
    return canvas,details

def render_preview(profile,profile_path,output,photo=None,title=None,caption=None):
    fonts=resolve_fonts(profile);bg=background(profile,profile_path)
    if photo:
        x0,y0,x1,y1=profile['viewport'];src=Image.open(photo).convert('RGB')
        fitted=ImageOps.fit(src,(x1-x0,y1-y0),method=Image.Resampling.LANCZOS,centering=(.5,.5))
        if profile['frame'].get('composition_mode')=='overlay_full_frame':
            bg=Image.new('RGBA',(1080,1920));bg.paste(fitted,(x0,y0));bg.alpha_composite(Image.open((Path(profile_path).parent/profile['frame']['asset']).resolve()).convert('RGBA'))
        else:bg.paste(fitted,(x0,y0))
    letters,details=text_layers(profile,fonts,title,caption);bg.alpha_composite(letters)
    bg.alpha_composite(decoration_overlay(profile,profile_path))
    out=Path(output);out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError('Choose a new preview filename')
    bg.convert('RGB').save(out)
    out.with_suffix('.render.json').write_text(json.dumps(dict(style_id=profile['style_id'],style_name=profile['name'],engine='local PIL real-font renderer',photo=photo,details=details,jianying_gui_verified=False),ensure_ascii=False,indent=2),encoding='utf8')
    return bg

def composite_video(plan,profile,profile_path,visual,master,out,folder,duration,total,ffmpeg):
    """Called only after the shared picture timeline is prepared. Audio stays intact."""
    folder=Path(folder);layers=folder/'registered-style-layers';layers.mkdir(exist_ok=True)
    fonts=resolve_fonts(profile);title=[x['text'] for x in plan['style']['title_lines']]
    bindings=plan['style'].get('text_bindings',{})
    bg=layers/'background.png';overlaid=profile['frame'].get('composition_mode')=='overlay_full_frame'
    if overlaid:Image.open((Path(profile_path).parent/profile['frame']['asset']).resolve()).convert('RGBA').save(bg)
    else:background(profile,profile_path).save(bg)
    static,_=text_layers(profile,fonts,title=title,roles={'title','identity','footer','vertical'},bindings=bindings);static.alpha_composite(decoration_overlay(profile,profile_path));static.save(layers/'static.png')
    blank=layers/'blank.png';Image.new('RGBA',(1080,1920)).save(blank);entries=[];fps=plan['fps']
    captions=plan['captions'];broll=plan.get('broll',[]);notes=plan.get('context_notes',[])
    boundaries={0,total}
    for row in captions+broll+notes:
        boundaries.update(max(0,min(total,round(row[k]*fps))) for k in ['start','end'])
    bounds=sorted(boundaries);cache={}
    def annotate(canvas,txt,x,y,size):
        small=copy.deepcopy(next(r for r in profile['text_layers'] if r['role']=='caption'))
        small.update(role='annotation',binding='annotation',text=txt,center=[x,y],size_px=size,line_colors=['#FFFFFF'],max_width_px=980)
        mini=dict(profile,text_layers=[small]);layer,_=text_layers(mini,fonts);canvas.alpha_composite(layer)
    for a,b in zip(bounds,bounds[1:]):
        if b<=a:continue
        mid=(a+b)/2/fps
        c=next((x for x in captions if x['start']<=mid<x['end']),None)
        br=next((x for x in broll if x['start']<=mid<x['end']),None)
        active=[x for x in notes if x['start']<=mid<x['end']]
        signature=json.dumps([c['text'] if c else '',br.get('label') if br else '',active],ensure_ascii=False,sort_keys=True)
        if signature not in cache:
            canvas=Image.new('RGBA',(1080,1920))
            if c:
                layer,_=text_layers(profile,fonts,caption=c['text'],roles={'caption'},bindings=bindings);canvas.alpha_composite(layer)
            if br and br.get('show_label',False) and br.get('label'):annotate(canvas,br['label'],850,profile['viewport'][3]-42,28)
            for note in active:annotate(canvas,note['text'],note.get('x',540),note.get('y',1400),note.get('size',30))
            png=layers/f'cue-{len(cache):04}.png';canvas.save(png);cache[signature]=png
        entries.append((cache[signature],b-a))
    listing=layers/'captions.ffconcat';listing.write_text('ffconcat version 1.0\n'+''.join("file '"+p.as_posix().replace("'","'\\''")+"'\noption framerate 30\nduration "+f'{count/fps:.9f}'+'\n' for p,count in entries)+"file '"+entries[-1][0].as_posix()+"'\noption framerate 30\n",encoding='utf8')
    track=layers/'captions.mov'
    def run(cmd):
        r=subprocess.run([str(x) for x in cmd],capture_output=True)
        if r.returncode:raise RuntimeError(r.stderr.decode('utf8','replace')[-4000:])
    run([ffmpeg,'-nostdin','-v','error','-filter_threads','2','-threads','2','-y','-f','concat','-safe','0','-i',listing,'-r',fps,'-frames:v',total,'-c:v','qtrle','-pix_fmt','argb',track])
    x0,y0,x1,y1=profile['viewport'];width=x1-x0;height=y1-y0
    frame_graph='[front][2:v]overlay=0:0' if overlaid else f'[2:v][front]overlay={x0}:{y0}'
    graph=f'[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}[front];{frame_graph}[framed];[framed][3:v]overlay=0:0[fixed];[fixed][4:v]overlay=0:0[v]'
    run([ffmpeg,'-nostdin','-v','error','-filter_complex_threads','2','-threads','2','-n','-i',visual,'-i',master,'-framerate','30','-loop','1','-i',bg,'-framerate','30','-loop','1','-i',layers/'static.png','-i',track,'-filter_complex',graph,'-map','[v]','-map','1:a:0','-t',duration,'-r',fps,'-frames:v',total,'-c:v','libx264','-preset','veryfast','-crf','18','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out])

def main():
    from style_registry import load_style
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--style',required=True);ap.add_argument('--allow-draft',action='store_true');ap.add_argument('--output',required=True);ap.add_argument('--photo');ap.add_argument('--title-top');ap.add_argument('--title-bottom');ap.add_argument('--caption');a=ap.parse_args()
    row,profile=load_style(a.style,allow_draft=a.allow_draft);profile_path=Path(__file__).resolve().parents[1]/'styles'/row['profile']
    title=[a.title_top,a.title_bottom] if a.title_top and a.title_bottom else None
    render_preview(profile,profile_path,a.output,a.photo,title,a.caption);print(a.output)

if __name__=='__main__':main()
