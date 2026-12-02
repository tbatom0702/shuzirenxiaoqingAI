"""复用WanGP/InfiniteTalk，为中段原配音生成头肩口播；不下载模型。"""
import os,sys,json,time,subprocess,inspect,functools,hashlib
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
D1=ROOT.parent/'Codex入门_D1_20261201'
BASE=Path('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201')
for k,v in {'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_DATASETS_OFFLINE':'1','GRADIO_ANALYTICS_ENABLED':'False','PYTHONUTF8':'1','PYTHONUNBUFFERED':'1'}.items():os.environ[k]=v
def duration(p):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)]))
def main():
    plan=json.loads((BASE/'run-plan.json').read_text(encoding='utf-8'))
    timeline=json.loads((D1/'timeline.json').read_text(encoding='utf-8'))
    refs=[];assets=[]
    for i,source in enumerate(plan['references']):
        target=ROOT/'inputs'/f'portrait-{i}.png'
        Image.open(source).convert('RGB').crop((470,12,820,362)).resize((512,512),Image.Resampling.LANCZOS).save(target)
        refs.append(str(target));assets.append({'source':source,'crop':[470,12,820,362],'output':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    (ROOT/'inputs/reference-preparation.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2),encoding='utf-8')
    repo=Path(plan['repo']);sys.path.insert(0,str(repo));os.chdir(repo)
    from models.wan.any2video import WanAny2V
    original=WanAny2V.generate;signature=inspect.signature(original);trace=json.loads((ROOT/'people/reference-consumption.json').read_text(encoding='utf-8')) if (ROOT/'people/reference-consumption.json').exists() else [];active={}
    @functools.wraps(original)
    def logged(self,*args,**kwargs):
        b=signature.bind_partial(self,*args,**kwargs).arguments
        if b.get('model_type')=='infinitetalk':
            window=int(b.get('window_no',1));idx=min(window,4)-1;images=b['input_ref_images']
            trace.append({'chapter':active['chapter'],'window':window,'reference_index':idx,'reference':refs[idx],'pixel_sha256':hashlib.sha256(images[idx].tobytes()).hexdigest(),'observed_at':time.time()})
            (ROOT/'people/reference-consumption.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding='utf-8')
        return original(self,*args,**kwargs)
    WanAny2V.generate=logged
    from shared.api import init
    profile=os.environ.get('XIAOQING_MEMORY_PROFILE','3.5')
    session=init(root=repo,output_dir=ROOT/'people/raw',cli_args=['--attention','sage2','--profile',profile],console_output=True,console_isatty=False)
    previous={r['chapter']:r for r in json.loads((ROOT/'people/generation-report.json').read_text(encoding='utf-8'))} if (ROOT/'people/generation-report.json').exists() else {}
    settings0=json.loads((BASE/'task-settings.json').read_text(encoding='utf-8'));reports=[]
    for chapter in range(2,9):
        items=[s for s in timeline['segments'] if s['chapter']==chapter];seconds=round(items[-1]['end']-items[0]['start'],2);n=round(seconds*25)
        target=ROOT/'people'/f'chapter-{chapter:02d}.mp4';audio=D1/'audio'/f'chapter-{chapter:02d}.wav'
        if target.exists():
            reports.append({**previous.get(chapter,{}),'chapter':chapter,'output':str(target),'frames':n,'reused':True})
        else:
            active['chapter']=chapter
            settings={**settings0,'resolution':'512x512','audio_guide':str(audio),'image_start':refs[0],'image_refs':refs,'video_length':f'{seconds+.16:.2f}s','seed':2026,
                'prompt':'The same female presenter speaks naturally to the viewer in a fixed head-and-shoulders portrait. Preserve the exact reference facial proportions, slender cheeks, natural jaw and chin, original eye size and mouth width, hairstyle and beige sweater. Gentle coordinated lip, jaw, cheek and eyebrow expression. Brief natural blinks followed by open eyes. Minimal head and shoulder movement, stable soft lighting and fixed camera. Keep the head centered with the original framing, no zoom or cuts.',
                'negative_prompt':settings0['negative_prompt']+', enlarged face, excessive head motion, face moving out of frame'}
            (ROOT/'people'/f'chapter-{chapter:02d}-settings.json').write_text(json.dumps(settings,ensure_ascii=False,indent=2),encoding='utf-8')
            result=session.submit_task(settings).result()
            if not result.success:raise RuntimeError(str(result.errors))
            videos=[Path(p) for p in result.generated_files if Path(p).suffix.lower()=='.mp4'];take=max(videos,key=duration)
            assert duration(take)+.04>=seconds
            subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(take),'-i',str(audio),'-map','0:v','-map','1:a','-vf','setpts=PTS-STARTPTS','-frames:v',str(n),'-t',str(seconds),'-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',str(target)],check=True)
            reports.append({'chapter':chapter,'output':str(target),'frames':n,'seconds':seconds,'native_resolution':[512,512],'raw_source':str(take),'audio_source':str(audio),'memory_profile':profile})
        (ROOT/'people/generation-report.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
        if chapter==2:
            # 先由本轮代理检查头肩构图，再继续批量生成，避免错误配置扩散。
            deadline=time.time()+3600
            while not (ROOT/'qa/chapter-02-visual-accepted.json').exists():
                if time.time()>deadline:raise TimeoutError('首章构图复核超时，保留已完成素材')
                time.sleep(5)
    (ROOT/'people/generation-complete.json').write_text(json.dumps({'chapters':7,'status':'complete'},indent=2),encoding='utf-8')
if __name__=='__main__':main()
