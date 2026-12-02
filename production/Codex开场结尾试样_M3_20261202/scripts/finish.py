"""生成结束后按顺序完成同步校准、响度核对及样品渲染。"""
import json,subprocess,time,re,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PY='D:/Hermes Project/数字人AI视频工作流/.venv/Scripts/python.exe'
EVAL='D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/evaluate_sync.py'
def dump(name,v):(ROOT/name).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def ff(args):return subprocess.run(['ffmpeg','-nostdin','-v','error']+args,check=True)
def main():
    deadline=time.time()+10800
    while not (ROOT/'people/generation-complete.json').exists():
        if time.time()>deadline:raise TimeoutError('人物生成等待超时，保留现场')
        time.sleep(10)
    time.sleep(15)
    reports=[]
    for label in ['intro','outro']:
        dump('pipeline-status.json',{'phase':'sync_calibration','section':label,'status':'running'})
        source=ROOT/'people'/f'{label}.mp4';before=ROOT/'qa'/f'{label}-sync-before.json';after=ROOT/'qa'/f'{label}-sync-after.json';out=ROOT/'people'/f'{label}-synced.mp4'
        if not before.exists():subprocess.run([PY,'-I',EVAL,'--input',str(source),'--report',str(before)],check=True)
        b=json.loads(before.read_text(encoding='utf-8'));shift=round(b['mean_offset_frames']) if b['mean_confidence']>=5 and abs(b['mean_offset_frames'])<=7 else 0
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-select_streams','v:0','-of','json',str(source)]));count=int(meta['streams'][0]['nb_frames'])
        vf=f'tpad=start={-shift}:start_mode=clone,trim=end_frame={count},setpts=PTS-STARTPTS' if shift<0 else f'trim=start_frame={shift},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={shift/25}' if shift>0 else 'setpts=PTS-STARTPTS'
        if not out.exists():ff(['-y','-i',str(source),'-vf',vf,'-frames:v',str(count),'-r','25','-map','0:v','-map','0:a','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','copy',str(out)])
        if not after.exists():subprocess.run([PY,'-I',EVAL,'--input',str(out),'--report',str(after)],check=True)
        a=json.loads(after.read_text(encoding='utf-8'));reports.append({'section':label,'before':b,'video_delay_frames':-shift,'after':a});dump('qa/sync-summary.json',reports)
    # 记录经验线结果；不把通过线解释成身份或视觉完美。失败时停下供代理复核。
    assert all(x['after']['automatic_sync_gate_pass'] for x in reports),'同步未通过，需要复核，不直接交付'
    dump('pipeline-status.json',{'phase':'render_demo','status':'running'})
    subprocess.run([PY,str(ROOT/'scripts/render_demo.py')],check=True)
    dump('pipeline-status.json',{'phase':'visual_review','status':'awaiting_agent_review'})
if __name__=='__main__':
    try:main()
    except Exception:(ROOT/'pipeline-failure.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
