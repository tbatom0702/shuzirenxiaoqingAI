import os,json,sys,subprocess,inspect,functools,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
for k,v in {'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_DATASETS_OFFLINE':'1','GRADIO_ANALYTICS_ENABLED':'False','PYTHONUTF8':'1','PYTHONUNBUFFERED':'1'}.items():os.environ[k]=v

def duration(p,video=False):
    args=['ffprobe','-v','error']
    args+=['-select_streams','v:0','-show_entries','stream=duration'] if video else ['-show_entries','format=duration']
    return float(subprocess.check_output(args+['-of','csv=p=0',str(p)]))

def main():
    plan=json.loads((ROOT/'run-plan.json').read_text(encoding='utf-8'))
    repo=Path(plan['repo']).resolve(strict=True);audio=Path(plan['audio']).resolve(strict=True)
    references=[Path(p).resolve(strict=True) for p in plan['references']];assert len(references)==4
    target=Path(plan['output']);assert not target.exists()
    seconds=duration(audio);fps=25;frames=round(seconds*fps)
    assert 9<=seconds<=11,'本轮配音应为约10秒，不自动裁掉句子或变速'
    settings={'model_type':'infinitetalk','image_start':str(references[0]),'image_refs':[str(p) for p in references],
        'image_prompt_type':'S','video_prompt_type':'KI','audio_guide':str(audio),'audio_prompt_type':'A',
        'resolution':plan['resolution'],'video_length':f'{seconds+.16:.2f}s','sliding_window_size':81,'sliding_window_overlap':9,'sliding_window_discard_last_frames':0,
        'activated_loras':['Wan21_I2V_14B_lightx2v_cfg_step_distill_lora_rank64.safetensors'],'loras_multipliers':'1','num_inference_steps':4,
        'guidance_phases':1,'guidance_scale':1,'alt_guidance_scale':1,'audio_guidance_scale':1,'seed':2026,
        'prompt':'The same female presenter in a warm home study speaks naturally to the viewer. Preserve the facial identity and proportions of the reference woman, with her original slender cheeks, natural jaw and chin, original eye size and mouth width. Gentle coordinated facial expressions, restrained lip and jaw motion, subtle eyebrow and cheek motion, brief natural blinks followed by open eyes. Small natural head and shoulder movements and minimal relaxed hand gestures. Medium waist-up shot, full head and hands visible, fixed camera, stable soft lighting, continuous movement with no scene cuts.',
        'negative_prompt':'different person, changing facial identity, rounder face, enlarged eyes, enlarged mouth, exaggerated facial expression, prolonged closed eyes, sudden face deformation, camera zoom, camera movement, scene cuts, abrupt transitions, flickering skin'}
    (ROOT/'task-settings.json').write_text(json.dumps(settings,ensure_ascii=False,indent=2),encoding='utf-8')
    sys.path.insert(0,str(repo));os.chdir(repo)
    from models.wan.any2video import WanAny2V
    original=WanAny2V.generate;signature=inspect.signature(original);trace=[]
    @functools.wraps(original)
    def logged_generate(self,*args,**kwargs):
        bound=signature.bind_partial(self,*args,**kwargs).arguments
        if bound.get('model_type')=='infinitetalk':
            refs=bound.get('input_ref_images')
            assert refs is not None and len(refs)==4,'四张参考图未完整传入模型，停止生成，不能降级后声称用了四图'
            assert bound.get('input_frames') is None,'模型将优先使用视频帧而忽略四图，停止并核实任务'
            number=int(bound.get('window_no',1));index=min(number,len(refs))-1
            selected=refs[index]
            if hasattr(selected,'detach'):array=selected.detach().cpu().numpy();data=array.tobytes();shape=list(array.shape)
            elif hasattr(selected,'tobytes'):data=selected.tobytes();shape=list(getattr(selected,'size',[])) if not callable(getattr(selected,'size',None)) else []
            else:raise TypeError('无法记录实际参考图类型')
            entry={'window':number,'reference_count_received':len(refs),'selected_index':index,'selected_label':plan['reference_labels'][index],'selected_prepared_file':str(references[index]),'processed_reference_sha256':hashlib.sha256(data).hexdigest(),'processed_reference_shape':shape,'frame_num':int(bound.get('frame_num',0)),'overlap_size':int(bound.get('overlap_size',0)),'mode':bound.get('video_prompt_type')}
            trace.append(entry);(ROOT/'reference-consumption.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding='utf-8')
            print('REFERENCE_USED '+json.dumps(entry,ensure_ascii=True),flush=True)
        return original(self,*args,**kwargs)
    WanAny2V.generate=logged_generate
    from shared.api import init
    work=ROOT/'raw-output';work.mkdir(exist_ok=True)
    session=init(root=repo,output_dir=work,cli_args=['--attention','sage2','--profile','5'],console_output=True,console_isatty=False)
    result=session.submit_task(settings).result()
    if not result.success:raise RuntimeError(str(result.errors))
    assert {r['selected_index'] for r in trace}=={0,1,2,3},'没有实际使用全部四张图，不能作为四图样片交付'
    videos=[Path(p) for p in result.generated_files if Path(p).suffix.lower()=='.mp4'];assert videos
    take=max(videos,key=lambda p:duration(p,True));assert duration(take,True)+.04>=seconds
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-i',str(take),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-vf','setpts=PTS-STARTPTS','-frames:v',str(frames),'-t',str(seconds),'-c:v','libx264','-crf','16','-preset','slow','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',str(target)],check=True)
    report={'output':str(target),'audio_duration':seconds,'expected_frames':frames,'raw_take':str(take),'references_actually_consumed':trace,'joint_multi_reference_identity_training':False,'note':'原skill的perform.py固定单图，本任务复用同一WanGP API提交原生四图顺序参考任务；未修改原skill、模型或运行库。原生生成后只整理帧数与音轨，未贴脸、换脸、GFPGAN或二维扭动。'}
    (ROOT/'generation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(str(target),flush=True)

if __name__=='__main__':main()
