"""用本地既有模型为新增开场和结尾生成720p中景表演。"""
import os,sys,json,time,subprocess,inspect,functools,hashlib
from pathlib import Path
import soundfile as sf
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201')
for k,v in {'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_DATASETS_OFFLINE':'1','GRADIO_ANALYTICS_ENABLED':'False','PYTHONUTF8':'1','PYTHONUNBUFFERED':'1'}.items():os.environ[k]=v
def dump(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def duration(p):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))
def main():
    plan=json.loads((ROOT/'voice-plan.json').read_text(encoding='utf-8'))
    deadline=time.time()+3600
    while any(not (ROOT/'audio/takes'/(x['name']+'.wav')).exists() for x in plan):
        if time.time()>deadline:raise TimeoutError('等待配音超时，不下载替代模型')
        time.sleep(5)
    time.sleep(8)
    jobs=[];segments=[]
    for label in ['intro','outro']:
        waves=[];t=0
        for s in [x for x in plan if x['section']==label]:
            w,r=sf.read(ROOT/'audio/takes'/(s['name']+'.wav'),dtype='float32');assert r==24000 and w.ndim==1
            # 对齐25fps，仅补句末静音，不变速、不剪字。
            count=round((len(w)/r+.12)*25);n=count*960;assert n>=len(w)
            waves.append(np.pad(w,(0,n-len(w))))
            segments.append({**s,'start':round(t,2),'speech_end':round(t+len(w)/r,3),'end':round(t+count/25,2)})
            t+=count/25
        w=np.concatenate(waves);audio=ROOT/'audio'/f'{label}.wav';sf.write(audio,w,24000,subtype='PCM_16')
        jobs.append({'label':label,'audio':str(audio),'seconds':round(t,2),'frames':round(t*25)})
    dump('audio/segments.json',segments);dump('audio/jobs.json',jobs)
    cfg=json.loads((BASE/'run-plan.json').read_text(encoding='utf-8'))
    refs=cfg['references'][:3]+[cfg['references'][0]]
    # 长段后续窗口固定睁眼中性照，避免把闭眼参考延续成整段闭眼。
    dump('inputs/reference-plan.json',{'references':refs,'selection':'顺序窗口：闭口、说话、微笑、闭口；第四窗口后沿用睁眼闭口图','reason':'不以闭眼照作为长段最后参考，仍使用原V1.0现有资产','joint_training':False})
    repo=Path(cfg['repo']);sys.path.insert(0,str(repo));os.chdir(repo)
    from models.wan.any2video import WanAny2V
    original=WanAny2V.generate;sig=inspect.signature(original);trace=[];active={}
    @functools.wraps(original)
    def log(self,*args,**kwargs):
        b=sig.bind_partial(self,*args,**kwargs).arguments
        if b.get('model_type')=='infinitetalk':
            no=int(b.get('window_no',1));idx=min(no,4)-1;images=b['input_ref_images']
            trace.append({'section':active['label'],'window':no,'index':idx,'reference':refs[idx],'sha256':hashlib.sha256(images[idx].tobytes()).hexdigest()})
            dump('people/reference-consumption.json',trace)
        return original(self,*args,**kwargs)
    WanAny2V.generate=log
    from shared.api import init
    session=init(root=repo,output_dir=ROOT/'people/raw',cli_args=['--attention','sage2','--profile','5'],console_output=True,console_isatty=False)
    settings0=json.loads((BASE/'task-settings.json').read_text(encoding='utf-8'));reports=[]
    for job in jobs:
        label=job['label'];active['label']=label;target=ROOT/'people'/f'{label}.mp4'
        dump('pipeline-status.json',{'phase':'native_720p_midshot','section':label,'status':'running'})
        settings={**settings0,'image_refs':refs,'image_start':refs[0],'audio_guide':job['audio'],'video_length':f"{job['seconds']+.16:.2f}s"}
        dump(f'people/{label}-settings.json',settings)
        if not target.exists():
            result=session.submit_task(settings).result()
            if not result.success:raise RuntimeError(str(result.errors))
            videos=[Path(p) for p in result.generated_files if Path(p).suffix.lower()=='.mp4'];take=max(videos,key=duration)
            assert duration(take)+.04>=job['seconds']
            subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(take),'-i',job['audio'],'-map','0:v','-map','1:a','-frames:v',str(job['frames']),'-t',str(job['seconds']),'-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',str(target)],check=True)
        reports.append({**job,'video':str(target),'resolution':[1280,720]});dump('people/generation-report.json',reports)
        print('SECTION_COMPLETE '+label,flush=True)
    dump('people/generation-complete.json',{'status':'complete','jobs':reports})
if __name__=='__main__':main()
