"""等待人物生成完成，再顺序检查同步、合成和成片规格。"""
import json,time,subprocess,traceback,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D1=ROOT.parent/'Codex入门_D1_20261201'
PYTHON='D:/Hermes Project/数字人AI视频工作流/.venv/Scripts/python.exe'
EVAL='D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/evaluate_sync.py'
def dump(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def ff(args):subprocess.run(['ffmpeg','-nostdin','-v','error']+args,check=True)
def sync():
    reports=[]
    for ch in range(2,9):
        src=ROOT/'people'/f'chapter-{ch:02d}.mp4';out=ROOT/'people'/f'chapter-{ch:02d}-synced.mp4'
        beforepath=ROOT/'qa'/f'chapter-{ch:02d}-sync-before.json';afterpath=ROOT/'qa'/f'chapter-{ch:02d}-sync-after.json'
        if not beforepath.exists():subprocess.run([PYTHON,'-I',EVAL,'--input',str(src),'--report',str(beforepath)],check=True)
        before=json.loads(beforepath.read_text(encoding='utf-8'));shift=round(before['mean_offset_frames']) if before['mean_confidence']>=5 and abs(before['mean_offset_frames'])<=7 else 0
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','json',str(src)]));frames=int(meta['streams'][0]['nb_frames'])
        vf=f'tpad=start={-shift}:start_mode=clone,trim=end_frame={frames},setpts=PTS-STARTPTS' if shift<0 else f'trim=start_frame={shift},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={shift/25}' if shift>0 else 'setpts=PTS-STARTPTS'
        if not out.exists():ff(['-y','-i',str(src),'-vf',vf,'-frames:v',str(frames),'-r','25','-map','0:v','-map','0:a','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','copy',str(out)])
        if not afterpath.exists():subprocess.run([PYTHON,'-I',EVAL,'--input',str(out),'--report',str(afterpath)],check=True)
        after=json.loads(afterpath.read_text(encoding='utf-8'));reports.append({'chapter':ch,'source':str(src),'synced':str(out),'before':before,'video_shift_frames':-shift,'after':after})
        dump('qa/sync-summary.json',reports)
    assert all(r['after']['automatic_sync_gate_pass'] for r in reports),'有章节未达到口型同步经验线，需人工处理，不直接交付'

def compose():
    timeline=json.loads((D1/'timeline.json').read_text(encoding='utf-8'));outputs=[]
    for chapter in range(1,10):
        items=[s for s in timeline['segments'] if s['chapter']==chapter];frames=round((items[-1]['end']-items[0]['start'])*25)
        src=D1/'people'/('opening-synced.mp4' if chapter==1 else 'closing-synced.mp4') if chapter in [1,9] else ROOT/'people'/f'chapter-{chapter:02d}-synced.mp4'
        base=ROOT/'renders'/f'chapter-{chapter:02d}-graphics.mp4';out=ROOT/'renders'/f'chapter-{chapter:02d}-composite.mp4'
        crop='crop=350:350:470:12,' if chapter in [1,9] else ''
        args=['-y','-i',str(base),'-i',str(src),'-loop','1','-i',str(ROOT/'renders/circle-mask.png')]
        filters=f'[1:v]{crop}scale=300:300:flags=lanczos,format=rgb24[face];[face][2:v]alphamerge[bubble];[0:v][bubble]overlay=70:690[v]'
        if chapter==7:
            # 原演示录屏裁切到实际页面区域，置入同一圆角窗口内部。
            args+=['-ss','12','-i',str(D1/'assets/demo-live.mp4')]
            filters='[3:v]crop=1000:520:0:55,scale=762:396,fps=25,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=40[live];[0:v][live]overlay=489:411[screen];'+f'[1:v]{crop}scale=300:300:flags=lanczos,format=rgb24[face];[face][2:v]alphamerge[bubble];[screen][bubble]overlay=70:690[v]'
        if not out.exists():ff(args+['-filter_complex',filters,'-map','[v]','-an','-frames:v',str(frames),'-r','25','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-threads','3',str(out)])
        outputs.append(out)
    concat=ROOT/'renders/concat.txt';concat.write_text(''.join("file '"+p.as_posix()+"'\n" for p in outputs),encoding='utf-8')
    target=ROOT/'小青_Codex入门_V2.0-D2_动画完整版.mp4'
    ff(['-y','-f','concat','-safe','0','-i',str(concat),'-i',str(D1/'小青_Codex入门_V2.0-D1.mp4'),'-map','0:v','-map','1:a','-c','copy','-t','246.28','-movflags','+faststart',str(target)])
    dump('compose-receipt.json',{'video':str(target),'duration':246.28,'voice_reused_from_D1':True,'voice_processing':'直接复制D1最终AAC音轨，无再次配音或变速','M2_style_approved':True,'G3':'pending','G4':'pending','sha256':hashlib.sha256(target.read_bytes()).hexdigest()})

def main():
    deadline=time.time()+14400
    while not ((ROOT/'people/generation-complete.json').exists() and (ROOT/'renders/graphics-complete.json').exists()):
        if time.time()>deadline:raise TimeoutError('等待生成超时，保留已完成内容')
        time.sleep(10)
    time.sleep(15)
    for phase,action in [('sync',sync),('compose',compose)]:
        dump('pipeline-status.json',{'phase':phase,'status':'running'});action()
    dump('pipeline-status.json',{'phase':'technical_and_visual_QA','status':'awaiting_agent_review','G3':'pending','G4':'pending'})
if __name__=='__main__':
    try:main()
    except Exception:(ROOT/'pipeline-failure.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
