"""Synthetic release checks; never reads user footage or uploads fixtures."""
import argparse,hashlib,io,json,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--work',required=True);ap.add_argument('--ffmpeg',required=True);ap.add_argument('--ffprobe',required=True);ap.add_argument('--font',required=True);a=ap.parse_args()
    w=Path(a.work);w.mkdir(parents=True,exist_ok=False);scripts=Path(__file__).resolve().parents[1]/'skills/chenyi-editing/scripts';checks=[]
    def run(cmd,success=True):
        p=subprocess.run([str(x) for x in cmd],capture_output=True)
        if (p.returncode==0)!=success:raise AssertionError(p.stderr.decode('utf8','replace')+p.stdout.decode('utf8','replace'))
        return p.stdout
    def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    master=w/'master.mp4';music=w/'music.wav';base=w/'base.jpg';cover=w/'cover.jpg'
    run([a.ffmpeg,'-n','-v','error','-f','lavfi','-i','testsrc2=s=1080x1920:r=30:d=3','-f','lavfi','-i','sine=frequency=880:sample_rate=48000:duration=3','-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p','-c:a','aac',master])
    run([a.ffmpeg,'-n','-v','error','-f','lavfi','-i','sine=frequency=220:sample_rate=48000:duration=4','-c:a','pcm_s16le',music])
    Image.new('RGB',(1080,1920),'#581321').save(base);bh=digest(base);mh=digest(master)
    covercmd=[sys.executable,scripts/'make_cover.py','--base',base,'--font',a.font,'--up','封面参数验证','--down','保留自然口播','--out',cover]
    run(covercmd);assert digest(base)==bh and Image.open(cover).size==(1080,1920);checks.append('cover_generation_and_base_unchanged')
    pix=np.array(Image.open(cover));assert ((pix[:,:,0]>180)&(pix[:,:,1]>120)&(pix[:,:,2]<90)).sum()>1000;checks.append('cover_white_yellow_title_present')
    run(covercmd,False);checks.append('existing_cover_not_overwritten')
    out=w/'final.mp4';backup=w/'backup.mp4';cmd=[sys.executable,scripts/'finalize_delivery.py','--master',master,'--cover',cover,'--music',music,'--output',out,'--backup',backup,'--ffmpeg',a.ffmpeg,'--ffprobe',a.ffprobe]
    run(cmd);report=json.loads(out.with_suffix('.delivery.json').read_text(encoding='utf8'));assert report['frames']==90 and abs(report['duration']-3)<1e-8 and report['decode']=='pass'
    assert digest(master)==mh==digest(backup);checks+=['delivery_decode_frames_duration','backup_reuses_unchanged_master']
    expected=10**((report['voice_mean_dbfs']-report['music_mean_dbfs']-14)/20);assert abs(expected-report['music_gain'])<1e-8;checks.append('measured_music_gain_uses_actual_levels')
    def frame(path,n):
        raw=run([a.ffmpeg,'-v','error','-i',path,'-vf',f"select=eq(n\\,{n}),scale=270:480",'-frames:v','1','-f','image2pipe','-vcodec','png','-']);return np.array(Image.open(io.BytesIO(raw))).astype(float)
    coverpix=np.array(Image.open(cover).resize((270,480))).astype(float)
    first=float(np.abs(frame(out,0)-coverpix).mean());second=float(np.abs(frame(out,1)-frame(master,1)).mean());assert first<8 and second<8;checks+=['only_frame0_replaced_with_cover','frame1_restores_original_picture']
    before=digest(out);run(cmd,False);assert digest(out)==before and digest(master)==mh;checks.append('existing_delivery_not_overwritten')
    original=w/'original-mode.mp4';cmd2=[sys.executable,scripts/'finalize_delivery.py','--master',master,'--music',music,'--music-mode','original','--output',original,'--backup',w/'backup-original.mp4','--ffmpeg',a.ffmpeg,'--ffprobe',a.ffprobe];run(cmd2)
    origreport=json.loads(original.with_suffix('.delivery.json').read_text(encoding='utf8'));assert origreport['music_gain']==1
    def video_hash(path):return run([a.ffmpeg,'-v','error','-i',path,'-map','0:v:0','-c','copy','-f','hash','-'])
    assert video_hash(master)==video_hash(original);checks+=['original_music_mode_unit_gain','no_cover_video_stream_copy']
    for name in ['V1','V2']:
        (w/(name+'.json')).write_text(json.dumps({'assets':{'a':{'path':str(master)}},'broll':[{'asset_id':'a','start':.3,'end':1.3,'source_in':.5,'scene_group_id':'same_sentence'}]}),encoding='utf8')
    audit=w/'audit.json';run([sys.executable,scripts/'audit_broll_variants.py','--plan',f'V1={w/"V1.json"}','--plan',f'V2={w/"V2.json"}','--output',audit]);ar=json.loads(audit.read_text(encoding='utf8'))
    assert ar['version_pair_count']==1 and any(c['same_file'] and c['same_time_position'] and c['same_scene_group'] for c in ar['candidates']);checks.append('dedup_detects_same_file_same_time_same_sentence')
    result={'status':'pass','checks':checks,'first_frame_mae':first,'second_frame_mae':second,'cv2_available':ar['cv2_available'],'scope':'Generated fixtures only; no real speech listening; current machine execution only'}
    (w/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
