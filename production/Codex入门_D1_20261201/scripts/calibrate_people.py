import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PYTHON='D:/Hermes Project/数字人AI视频工作流/.venv/Scripts/python.exe'
EVALUATOR='D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/evaluate_sync.py'
def evaluate(video,report):
    subprocess.run([PYTHON,'-I',EVALUATOR,'--input',str(video),'--report',str(report)],check=True)
    return json.loads(report.read_text(encoding='utf-8'))
def main():
    allreports=[]
    for name in ['opening','closing']:
        source=ROOT/'people'/(name+'.mp4');assert source.exists()
        beforepath=ROOT/'qa'/(name+'-sync-before.json')
        before=json.loads(beforepath.read_text(encoding='utf-8')) if beforepath.exists() else evaluate(source,beforepath)
        offset=int(round(before['mean_offset_frames']));confidence=before['mean_confidence']
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','json',str(source)]));n=int(info['streams'][0]['nb_frames'])
        # 只处理可信的小偏移，保持全片总长和完整旁白不变。
        shift=offset if confidence>=5 and abs(offset)<=5 else 0
        if shift<0:vf=f'tpad=start={-shift}:start_mode=clone,trim=end_frame={n},setpts=PTS-STARTPTS'
        elif shift>0:vf=f'trim=start_frame={shift},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={shift/25:.2f}'
        else:vf='setpts=PTS-STARTPTS'
        target=ROOT/'people'/(name+'-synced.mp4')
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(source),'-vf',vf,'-frames:v',str(n),'-r','25','-map','0:v','-map','0:a','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','copy',str(target)],check=True)
        afterpath=ROOT/'qa'/(name+'-sync-after.json')
        after=evaluate(target,afterpath)
        allreports.append({'clip':name,'before_offset':offset,'applied_video_offset_frames':-shift,'duration_frames_preserved':n,'audio_complete':True,'after':after,'note':'仅作小幅时间校准，无几何变形、换脸或配音变速；同步通过不代表人物原貌完全一致。'})
        (ROOT/'qa/people-sync-summary.json').write_text(json.dumps(allreports,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(allreports,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
