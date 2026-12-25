"""Batch composition using the existing exact-font helpers.

Combines registered static art and cue text before one final overlay. The public
function signature matches native_style_renderer.composite_video. It does not
choose cuts, generate captions, select media or invoke Jianying native effects.
"""
import copy,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from native_style_renderer import resolve_fonts,text_layers,background,decoration_overlay

def composite_video(plan,profile,profile_path,visual,master,out,folder,duration,total,ffmpeg):
    """Called only after the shared picture timeline is prepared. Audio stays intact."""
    folder=Path(folder);layers=folder/'registered-style-layers';layers.mkdir(exist_ok=True)
    fonts=resolve_fonts(profile);title=[x['text'] for x in plan['style']['title_lines']]
    bindings=plan['style'].get('text_bindings',{})
    bg=layers/'background.png';overlaid=profile['frame'].get('composition_mode')=='overlay_full_frame'
    if overlaid:Image.open((Path(profile_path).parent/profile['frame']['asset']).resolve()).convert('RGBA').save(bg)
    else:background(profile,profile_path).save(bg)
    static,_=text_layers(profile,fonts,title=title,roles={'title','identity','footer','vertical'},bindings=bindings);static.alpha_composite(decoration_overlay(profile,profile_path));static.save(layers/'static.png')
    if overlaid: frame_static=Image.open(bg).convert('RGBA')
    else:
        frame_static=background(profile,profile_path)
        ImageDraw.Draw(frame_static).rectangle((profile['viewport'][0],profile['viewport'][1],profile['viewport'][2]-1,profile['viewport'][3]-1),fill=(0,0,0,0))
    frame_static.alpha_composite(static)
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
        signature=json.dumps([c['text'] if c else '',[br.get('label'),br.get('show_label',False)] if br else None,active],ensure_ascii=False,sort_keys=True)
        if signature not in cache:
            canvas=frame_static.copy()
            if c:
                layer,_=text_layers(profile,fonts,caption=c['text'],roles={'caption'},bindings=bindings);canvas.alpha_composite(layer)
            if br and br.get('show_label',False) and br.get('label'):annotate(canvas,br['label'],850,profile['viewport'][3]-42,28)
            for note in active:annotate(canvas,note['text'],note.get('x',540),note.get('y',1400),note.get('size',30))
            png=layers/f'cue-{len(cache):04}.png';canvas.save(png,compress_level=1);cache[signature]=png
        entries.append((cache[signature],b-a))
    listing=layers/'captions.ffconcat';listing.write_text('ffconcat version 1.0\n'+''.join("file '"+p.as_posix().replace("'","'\\''")+f"'\noption framerate {fps}\nduration "+f'{count/fps:.9f}'+'\n' for p,count in entries)+"file '"+entries[-1][0].as_posix()+f"'\noption framerate {fps}\n",encoding='utf8')
    track=layers/'captions.mov'
    def run(cmd):
        r=subprocess.run([str(x) for x in cmd],capture_output=True)
        if r.returncode:raise RuntimeError(r.stderr.decode('utf8','replace')[-4000:])
    run([ffmpeg,'-nostdin','-v','error','-filter_threads','2','-threads','2','-y','-f','concat','-safe','0','-i',listing,'-r',fps,'-frames:v',total,'-c:v','qtrle','-pix_fmt','argb',track])
    x0,y0,x1,y1=profile['viewport'];width=x1-x0;height=y1-y0
    frame_graph='[front][2:v]overlay=0:0' if overlaid else f'[2:v][front]overlay={x0}:{y0}'
    graph=f'[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},pad=1080:1920:{x0}:{y0}[front];[front][2:v]overlay=0:0[v]'
    run([ffmpeg,'-nostdin','-v','error','-filter_complex_threads','4','-threads','2','-n','-i',visual,'-i',master,'-i',track,'-filter_complex',graph,'-map','[v]','-map','1:a:0','-t',duration,'-r',fps,'-frames:v',total,'-c:v','libx264','-preset','veryfast','-crf','18','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',out])
