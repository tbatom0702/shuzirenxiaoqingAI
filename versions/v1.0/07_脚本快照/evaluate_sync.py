import os,sys,json,shutil,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CODE=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_code')
WEIGHTS=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_models/auxiliary/syncnet_v2.model')
os.environ['HF_HUB_OFFLINE']='1';os.environ['ORT_DISABLE_TELEMETRY']='1'
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input');parser.add_argument('--report',default='sync-evaluation.json');args=parser.parse_args()
    for p in [WEIGHTS,CODE/'checkpoints/auxiliary/sfd_face.pth']:assert p.is_file(),'缺少已有同步评估权重，停止，不下载'
    # 上游内部ffmpeg命令使用shell，输入统一为受控ASCII路径。
    base=Path('D:/xq_sync_20261201');work=base;index=0
    while work.exists():index+=1;work=Path(str(base)+f'_{index}')
    work.mkdir();source=work/'input.mp4';shutil.copyfile(Path(args.input) if args.input else ROOT/'xiaoqing-four-reference-demo.mp4',source)
    os.chdir(CODE);sys.path.insert(0,str(CODE))
    import torch
    import latentsync.utils.util as util
    def local_only(path,*args,**kwargs):
        if not Path(path).is_file():raise FileNotFoundError('评估缺少已有本地权重，不允许自动下载：'+str(path))
    util.check_model_and_download=local_only
    from eval.syncnet import SyncNetEval
    from eval.syncnet_detect import SyncNetDetector
    import eval.syncnet.syncnet_eval as evaluator_module
    import eval.syncnet_detect as detector_module
    def guarded_rmtree(path,*args,**kwargs):
        target=Path(path).resolve();boundary=work.resolve()
        assert target!=boundary and boundary in target.parents,'拒绝删除评估工作目录以外路径'
        return shutil.rmtree(target,*args,**kwargs)
    evaluator_module.rmtree=guarded_rmtree;detector_module.rmtree=guarded_rmtree
    device='cuda' if torch.cuda.is_available() else 'cpu'
    detector=SyncNetDetector(device=device,detect_results_dir=str(work/'detect'))
    model=SyncNetEval(device=device);model.loadParameters(str(WEIGHTS))
    detector(video_path=str(source),min_track=50)
    clips=sorted((work/'detect/crop').glob('*.mp4'));assert clips,'未找到连续可评估人脸轨迹'
    results=[]
    with torch.inference_mode():
        for i,p in enumerate(clips):
            offset,distance,confidence=model.evaluate(video_path=str(p),temp_dir=str(work/f'eval_{i}'),batch_size=10)
            results.append({'track':p.name,'offset_frames':int(offset),'offset_ms':int(offset)*40,'distance':float(distance),'confidence':float(confidence)})
    report={'method':'已有SyncNet评估器、S3FD检测器和本地权重；只做评估，不修片','device':device,'tracks':results,'mean_confidence':sum(r['confidence'] for r in results)/len(results),'mean_offset_frames':sum(r['offset_frames'] for r in results)/len(results),'project_experience_gate':'confidence>=5且|offset|<=1帧；此经验线不是人物身份或视觉自然度认证','automatic_sync_gate_pass':all(r['confidence']>=5 and abs(r['offset_frames'])<=1 for r in results),'models_downloaded':0,'work_directory':str(work),'limits':'分数受分辨率、发音与裁切影响；通过同步线不能证明脸部像原照或表情自然。'}
    (ROOT/args.report).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
