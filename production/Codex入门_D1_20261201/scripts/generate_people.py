import os,json,time,sys,subprocess,inspect,functools,hashlib
from pathlib import Path
import numpy as np,soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201')
for key,value in {'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_DATASETS_OFFLINE':'1','GRADIO_ANALYTICS_ENABLED':'False','PYTHONUTF8':'1','PYTHONUNBUFFERED':'1'}.items():os.environ[key]=value
def duration(path):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(path)]))
def main():
    segments=json.loads((ROOT/'segments.json').read_text(encoding='utf-8'))
    # 等待已启动的配音进程完成原子交付，不并行占用两套GPU模型。
    deadline=time.time()+3600
    while any(not (ROOT/'audio'/(s['name']+'.wav')).is_file() for s in segments):
        if time.time()>deadline:raise TimeoutError('配音未完成；停止等待，不下载或重装模型')
        time.sleep(5)
    jobs=[]
    for chapter,label in [(1,'opening'),(9,'closing')]:
        waves=[];rate=None
        for s in segments:
            if s['chapter']!=chapter:continue
            a,r=sf.read(ROOT/'audio'/(s['name']+'.wav'),dtype='float32');rate=r
            waves.extend([a,np.zeros(round(.12*r),np.float32)])
        a=np.concatenate(waves);path=ROOT/'people'/(label+'.wav');sf.write(path,a,rate,subtype='PCM_16');jobs.append((label,path,len(a)/rate))
    plan=json.loads((BASE/'run-plan.json').read_text(encoding='utf-8'))
    repo=Path(plan['repo']);refs=plan['references']
    settings0=json.loads((BASE/'task-settings.json').read_text(encoding='utf-8'))
    sys.path.insert(0,str(repo));os.chdir(repo)
    from models.wan.any2video import WanAny2V
    original=WanAny2V.generate;signature=inspect.signature(original);trace=[];active={}
    @functools.wraps(original)
    def log(self,*args,**kwargs):
        b=signature.bind_partial(self,*args,**kwargs).arguments
        if b.get('model_type')=='infinitetalk':
            images=b.get('input_ref_images');assert images is not None and len(images)==4
            assert b.get('input_frames') is None
            window=int(b.get('window_no',1));idx=min(window,4)-1;img=images[idx]
            raw=img.detach().cpu().numpy().tobytes() if hasattr(img,'detach') else img.tobytes()
            trace.append({'job':active['job'],'window':window,'selected_index':idx,'reference':refs[idx],'sha256':hashlib.sha256(raw).hexdigest()})
            (ROOT/'people/reference-consumption.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding='utf-8')
        return original(self,*args,**kwargs)
    WanAny2V.generate=log
    from shared.api import init
    session=init(root=repo,output_dir=ROOT/'people/raw',cli_args=['--attention','sage2','--profile','5'],console_output=True,console_isatty=False)
    outputs=[]
    for label,audio,seconds in jobs:
        target=ROOT/'people'/(label+'.mp4')
        if target.exists():outputs.append({'job':label,'output':str(target),'seconds':duration(target),'reused':True});continue
        active['job']=label
        settings={**settings0,'audio_guide':str(audio),'image_start':refs[0],'image_refs':refs,'video_length':f'{seconds+.16:.2f}s','seed':2026}
        (ROOT/'people'/(label+'-settings.json')).write_text(json.dumps(settings,ensure_ascii=False,indent=2),encoding='utf-8')
        result=session.submit_task(settings).result()
        if not result.success:raise RuntimeError(str(result.errors))
        videos=[Path(p) for p in result.generated_files if Path(p).suffix.lower()=='.mp4'];assert videos
        take=max(videos,key=duration);assert duration(take)+.04>=seconds
        count=round(seconds*25)
        subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(take),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-vf','setpts=PTS-STARTPTS','-frames:v',str(count),'-t',f'{count/25:.2f}','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',str(target)],check=True)
        outputs.append({'job':label,'output':str(target),'seconds':count/25,'audio_seconds':seconds,'raw_take':str(take),'all_four_refs_used':{r['selected_index'] for r in trace if r['job']==label}=={0,1,2,3}})
        (ROOT/'people/generation-report.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(outputs,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
