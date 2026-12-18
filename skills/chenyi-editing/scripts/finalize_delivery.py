"""Preserve a clean master backup, add one cover frame and optional measured BGM."""
import argparse,json,math,re,shutil,subprocess
from fractions import Fraction
from pathlib import Path
from PIL import Image

def run(*args):
    p=subprocess.run([str(x) for x in args],capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace')[-4000:])
    return p.stdout

def probe(fp,path):return json.loads(run(fp,'-v','error','-show_streams','-show_format','-of','json',path))

def mean(ff,path,duration):
    p=subprocess.run([str(ff),'-hide_banner','-i',str(path),'-t',str(duration),'-vn','-af','volumedetect','-f','null','-'],capture_output=True)
    match=re.search(r'mean_volume:\s+([-\d.]+)',p.stderr.decode('utf8','replace'))
    if p.returncode or not match:raise ValueError('Cannot measure audio; provide a usable audio track')
    return float(match[1])

def finalize(args):
    master=Path(args.master).resolve();out=Path(args.output).resolve();backup=Path(args.backup).resolve();report=out.with_suffix('.delivery.json')
    if len({master,out,backup,report})!=4 or out.exists() or backup.exists() or report.exists():raise ValueError('Use new, distinct output and backup paths')
    md=probe(args.ffprobe,master);v=next(s for s in md['streams'] if s['codec_type']=='video')
    if not any(s['codec_type']=='audio' for s in md['streams']):raise ValueError('Master has no speech/audio stream')
    fps=Fraction(v.get('avg_frame_rate',v['r_frame_rate']));frames=int(v['nb_frames']);duration=float(frames/fps)
    if abs(float(v.get('duration',md['format']['duration']))-duration)>.08:raise ValueError('A CFR master with reliable frame count is required')
    cover=Path(args.cover).resolve() if args.cover else None
    if cover and Image.open(cover).size!=(int(v['width']),int(v['height'])):raise ValueError('Cover and master dimensions must match')
    music=Path(args.music).resolve() if args.music else None
    if music and float(probe(args.ffprobe,music)['format']['duration'])+.01<duration:raise ValueError('Music is too short; prepare and review a deliberate loop/crossfade first')
    gain=None;voice_db=None;music_db=None
    if music:
        voice_db=mean(args.ffmpeg,master,duration);music_db=mean(args.ffmpeg,music,duration)
        gain=1 if args.music_mode=='original' else 10**((voice_db-music_db-args.music_below_db)/20)
        if not math.isfinite(gain):raise ValueError('Invalid audio gain')
    out.parent.mkdir(parents=True,exist_ok=True);backup.parent.mkdir(parents=True,exist_ok=True)
    try:backup.hardlink_to(master)
    except OSError:shutil.copyfile(master,backup)
    cmd=[args.ffmpeg,'-n','-v','error','-i',master];filters=[];video='0:v:0';audio='0:a:0'
    if cover:
        cmd+=['-i',cover];filters.append("[0:v][1:v]overlay=enable='eq(n,0)'[v]");video='[v]'
    if music:
        idx=2 if cover else 1;cmd+=['-i',music]
        processing=f'volume={gain:.9f}'
        if args.music_mode!='original':processing+=f',afade=t=in:d={min(.25,duration/4)},afade=t=out:st={max(0,duration-.6)}:d={min(.6,duration)}'
        filters.append(f'[{idx}:a]{processing}[music]')
        limiter='' if args.music_mode=='original' else ',alimiter=limit=0.89:level=false:latency=true'
        filters.append(f'[0:a][music]amix=inputs=2:duration=first:normalize=0{limiter}[a]');audio='[a]'
    if filters:cmd+=['-filter_complex',';'.join(filters)]
    cmd+=['-map',video,'-map',audio,'-t',duration]
    if cover:cmd+=['-c:v','libx264','-preset','veryfast','-crf','18','-threads','2','-pix_fmt','yuv420p']
    else:cmd+=['-c:v','copy']
    if music:cmd+=['-c:a','aac','-ar','48000','-b:a','256k']
    else:cmd+=['-c:a','copy']
    cmd+=['-movflags','+faststart',out];run(*cmd)
    result=probe(args.ffprobe,out);rv=next(s for s in result['streams'] if s['codec_type']=='video')
    if int(rv['nb_frames'])!=frames or abs(float(result['format']['duration'])-duration)>.1:raise RuntimeError('Output frame count/duration differs from master')
    run(args.ffmpeg,'-v','error','-i',out,'-f','null','-')
    data={'master':str(master),'output':str(out),'backup':str(backup),'frames':frames,'fps':str(fps),'duration':duration,'cover_frame':0 if cover else None,'music':str(music) if music else None,'music_mode':args.music_mode,'music_gain':gain,'voice_mean_dbfs':voice_db,'music_mean_dbfs':music_db,'music_below_db':args.music_below_db if music and args.music_mode=='measured' else None,'decode':'pass','listening':'not_performed','frame_review':'not_performed','note':'Review actual frame 0/1, speech clarity and final peak separately; source/backup master is not modified.'}
    report.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8');return data

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['master','output','backup']:ap.add_argument('--'+key,required=True)
    ap.add_argument('--cover');ap.add_argument('--music');ap.add_argument('--music-mode',choices=['measured','original'],default='measured')
    ap.add_argument('--music-below-db',type=float,default=14);ap.add_argument('--ffmpeg',default='ffmpeg');ap.add_argument('--ffprobe',default='ffprobe')
    args=ap.parse_args()
    if not 0<=args.music_below_db<=40:ap.error('--music-below-db must be between 0 and 40')
    print(json.dumps(finalize(args),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
