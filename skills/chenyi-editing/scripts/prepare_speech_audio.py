"""Two-pass loudness preparation for an already edited, clean speech track.

No source edits, ASR, BGM separation or listening verdict. Final mixed AAC must
be measured again. Requires FFmpeg; all paths and targets are explicit.
"""
import argparse,json,math,re,subprocess,wave
from pathlib import Path
import numpy as np

def run(cmd):
    p=subprocess.run([str(x) for x in cmd],capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr.decode('utf8','replace')[-3500:])
    return p

def loudness_json(log):
    rows=re.findall(r'\{\s*"input_i".*?\}',log,re.S)
    if not rows:raise ValueError('No FFmpeg loudnorm measurement; check the input speech track')
    data=json.loads(rows[-1])
    for k in ['input_i','input_tp','input_lra','input_thresh','target_offset']:
        if not math.isfinite(float(data[k])):raise ValueError('Silence or non-finite measurement: '+k)
    return data

def prepare(source,output,report,ffmpeg='ffmpeg',target_i=-11.0,true_peak=-1.5,lra=7.0):
    source=Path(source).resolve();output=Path(output).resolve();report=Path(report).resolve()
    if not source.is_file():raise FileNotFoundError(source)
    if len({source,output,report})!=3 or output.exists() or report.exists():raise ValueError('Use new, distinct output and report paths')
    if output.suffix.lower()!='.wav':raise ValueError('Clean speech output must be PCM WAV')
    if not (-24<=target_i<=-9 and -6<=true_peak<=-1 and 1<=lra<=20):raise ValueError('Targets outside supported speech preparation range')
    base=f'loudnorm=I={target_i}:TP={true_peak}:LRA={lra}'
    a=run([ffmpeg,'-hide_banner','-i',source,'-vn','-af',base+':print_format=json','-f','null','-'])
    measured=loudness_json(a.stderr.decode('utf8','replace'))
    filt=base+':'+':'.join(f'{k}={measured[t]}' for k,t in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')])+':linear=true:print_format=json'
    output.parent.mkdir(parents=True,exist_ok=True);report.parent.mkdir(parents=True,exist_ok=True)
    b=run([ffmpeg,'-hide_banner','-n','-i',source,'-vn','-af',filt,'-ar','48000','-ac','1','-c:a','pcm_s16le',output])
    processed=loudness_json(b.stderr.decode('utf8','replace'))
    with wave.open(str(output),'rb') as w:
        sr=w.getframerate();frames=w.getnframes();x=np.frombuffer(w.readframes(frames),'<i2').astype(np.float32)/32768
    n=sr//100;z=x[:len(x)//n*n].reshape(-1,n)
    if not len(z):raise ValueError('Speech track too short for 10ms checks')
    db=20*np.log10(np.sqrt(np.mean(z*z,axis=1))+1e-10);active=np.where(db>-43)[0]
    edges=np.diff(np.r_[False,db<-39,False].astype(int));aa=np.where(edges==1)[0];zz=np.where(edges==-1)[0]
    verification=run([ffmpeg,'-hide_banner','-i',output,'-af','ebur128=peak=true','-f','null','-']).stderr.decode('utf8','replace')
    i=re.findall(r'I:\s+([-\d.]+) LUFS',verification);tp=re.findall(r'Peak:\s+([-\d.]+) dBFS',verification)
    if not i or not tp:raise ValueError('Cannot independently measure prepared speech')
    result=dict(source=str(source),output=str(output),sample_rate=sr,channels=1,duration=frames/sr,
        targets=dict(integrated_lufs=target_i,true_peak_dbfs=true_peak,lra=lra),before=measured,processing=processed,
        actual=dict(integrated_lufs=float(i[-1]),true_peak_dbfs=float(tp[-1]),first_effective_sound_seconds=float(active[0])*.01 if len(active) else None,
                    residual_low_energy_over_02=[dict(start=int(a)*.01,end=int(b)*.01) for a,b in zip(aa,zz) if b-a>20]),
        analysis_thresholds=dict(frame_ms=10,head_active_dbfs=-43,pause_dbfs=-39),
        scope='Already edited clean speech only. Thresholds require per-recording judgement; not all audible breaths are detected.',
        listening='not_performed',final_mixed_aac_check='required_after_mixing')
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--output',required=True);p.add_argument('--report',required=True);p.add_argument('--ffmpeg',default='ffmpeg');p.add_argument('--input-is-clean-speech',action='store_true',required=True);p.add_argument('--target-i',type=float,default=-11);p.add_argument('--true-peak',type=float,default=-1.5);p.add_argument('--lra',type=float,default=7);a=p.parse_args()
    print(json.dumps(prepare(a.input,a.output,a.report,a.ffmpeg,a.target_i,a.true_peak,a.lra),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
