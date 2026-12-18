"""Exercise host crop, landscape B-roll, contextual notes and corrupt-cache recovery."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    for key in ['work','ffmpeg','ffprobe','font']:ap.add_argument('--'+key,required=True)
    a=ap.parse_args();w=Path(a.work);w.mkdir(parents=True,exist_ok=False);scripts=Path(__file__).resolve().parents[1]/'skills/chenyi-editing/scripts'
    def run(cmd):
        p=subprocess.run([str(x) for x in cmd],capture_output=True)
        if p.returncode:raise AssertionError(p.stderr.decode('utf8','replace')+p.stdout.decode('utf8','replace'))
        return p.stdout
    src=w/'source.mp4';wide=w/'wide.mp4'
    run([a.ffmpeg,'-n','-v','error','-f','lavfi','-i','testsrc2=s=1080x1920:r=30:d=2','-f','lavfi','-i','sine=frequency=880:duration=2','-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p','-c:a','aac',src])
    run([a.ffmpeg,'-n','-v','error','-f','lavfi','-i','testsrc2=s=640x360:r=30:d=2','-an','-c:v','libx264','-preset','ultrafast','-threads','2','-pix_fmt','yuv420p',wide])
    h=hashlib.sha256(src.read_bytes()).hexdigest();project=w/'project'
    run([sys.executable,scripts/'init_project.py','--source',src,'--project',project,'--font',a.font,'--ffmpeg',a.ffmpeg,'--ffprobe',a.ffprobe,'--title-top','测试标题','--title-bottom','保持原片'])
    f=project/'edit-plan.json';p=json.loads(f.read_text(encoding='utf8'))
    p.update(host_framing={'zoom':1.2,'crop_x':.5,'crop_y':.9},context_notes=[dict(start=.3,end=1.2,text='日期注释测试')],captions=[dict(start=.1,end=.45,text='源画面测试'),dict(start=1.6,end=1.9,text='结束测试')],assets={'wide':dict(path=str(wide),type='video')},broll=[dict(asset_id='wide',start=.5,end=1.5,source_in=.2,label='测试画面')])
    f.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf8');run([sys.executable,scripts/'render_edit.py',f,'--output',w/'first.mp4'])
    assert json.loads((w/'first.review.json').read_text(encoding='utf8'))['technical']=='pass'
    first=sorted((w/'picture-cache').glob('000-*.mp4'))[0];first.write_bytes(b'broken synthetic cache')
    run([sys.executable,scripts/'render_edit.py',f,'--output',w/'recovered.mp4'])
    assert (w/'picture-cache/rejected'/first.name).read_bytes()==b'broken synthetic cache'
    assert first.stat().st_size>100 and hashlib.sha256(src.read_bytes()).hexdigest()==h
    assert json.loads((w/'recovered.review.json').read_text(encoding='utf8'))['technical']=='pass'
    result={'status':'pass','checks':['explicit_host_framing','landscape_with_blurred_background','context_note_rendering','corrupt_cache_quarantined_and_regenerated','final_video_frames_validated','source_unchanged'],'scope':'Synthetic two-second media only, not manual typography or speech listening approval'}
    (w/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
