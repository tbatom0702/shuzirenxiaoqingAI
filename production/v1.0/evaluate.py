import os
os.environ['ORT_DISABLE_TELEMETRY']='1'
os.environ['HF_HUB_OFFLINE']='1'
import json,csv,hashlib,subprocess,argparse
from pathlib import Path
import cv2,numpy as np,onnxruntime as ort
from PIL import Image,ImageDraw,ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from insightface.app import FaceAnalysis
ROOT=Path(__file__).resolve().parent
BASE=ROOT
parser=argparse.ArgumentParser()
parser.add_argument('--video')
parser.add_argument('--added-start-frames',type=int,default=0)
parser.add_argument('--output-subdir')
args=parser.parse_args()
if args.output_subdir:
    ROOT=BASE/args.output_subdir
    ROOT.mkdir(exist_ok=True)
AUX=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_code/checkpoints/auxiliary')
TEMPLATE=np.array([[192.98138,239.94708],[318.90277,240.1936],[256.63416,314.01935],[201.26117,371.41043],[313.08905,371.15118]],np.float32)/2

def stats(values):
    a=np.array(values,float);return {'mean':float(a.mean()),'min':float(a.min()),'max':float(a.max()),'p05':float(np.percentile(a,5)),'p95':float(np.percentile(a,95))}
def ear(p):return float((np.linalg.norm(p[1]-p[5])+np.linalg.norm(p[2]-p[4]))/(2*max(np.linalg.norm(p[0]-p[3]),1)))
def main():
    cv2.setNumThreads(2)
    plan=json.loads((BASE/'run-plan.json').read_text(encoding='utf-8'));gen=json.loads((BASE/'generation-report.json').read_text(encoding='utf-8'))
    video=Path(args.video or plan['output']);audio=Path(plan['audio']);n=int(gen['expected_frames'])+args.added_start_frames
    expected_duration=gen['audio_duration']+args.added_start_frames/25
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(video)]))
    v=next(s for s in meta['streams'] if s['codec_type']=='video');a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1280,720,'25/1',n)
    assert abs(float(v['duration'])-expected_duration)<=.04 and abs(float(a['duration'])-expected_duration)<=.04
    assert float(v['start_time'])==float(a['start_time'])==0
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-f','null','-'],check=True)
    trace=gen['references_actually_consumed'];assert {r['selected_index'] for r in trace}=={0,1,2,3}
    input_checks=[]
    for entry in trace:
        im=Image.open(entry['selected_prepared_file']).convert('RGB')
        same=hashlib.sha256(im.tobytes()).hexdigest()==entry['processed_reference_sha256']
        assert same,'实际模型参考图与准备的参考图不一致'
        input_checks.append({'window':entry['window'],'label':entry['selected_label'],'pixel_hash_matches_prepared':same})
    options=ort.SessionOptions();options.intra_op_num_threads=2;options.inter_op_num_threads=1
    for name in ['det_10g.onnx','w600k_r50.onnx','1k3d68.onnx']:assert (AUX/'models/buffalo_l'/name).is_file()
    app=FaceAnalysis(name='buffalo_l',root=str(AUX),allowed_modules=['detection','recognition','landmark_3d_68'],providers=['CPUExecutionProvider'],sess_options=options)
    app.prepare(ctx_id=-1,det_size=(640,640))
    def detect(im):
        fs=app.get(im)
        if not fs:return None
        return max(fs,key=lambda f:np.prod(f.bbox[2:]-f.bbox[:2]))
    def align(im,f):
        matrix=cv2.estimateAffinePartial2D(f.kps.astype(np.float32),TEMPLATE,method=cv2.LMEDS)[0]
        points=np.asarray(f.landmark_3d_68)[:,:2]
        return cv2.warpAffine(im,matrix,(256,256),flags=cv2.INTER_CUBIC),points@matrix[:,:2].T+matrix[:,2]
    def ratios(f):
        p=np.asarray(f.landmark_3d_68)[:,:2];d=float(np.linalg.norm(f.kps[1]-f.kps[0]))
        return {'eye_width_ratio':float((np.linalg.norm(p[39]-p[36])+np.linalg.norm(p[45]-p[42]))/(2*d)),
            'mouth_width_ratio':float(np.linalg.norm(p[54]-p[48])/d),'jaw_width_ratio':float(np.linalg.norm(p[15]-p[1])/d),
            'eye_aspect_ratio':(ear(p[36:42])+ear(p[42:48]))/2,'mouth_open_ratio':float(np.linalg.norm(p[66]-p[62])/d)}
    refs=[]
    for i,r in enumerate(plan['prepared_images']):
        # 对原始完整照片比较，不把横屏预处理图取代原始身份标准。
        rgb=np.array(Image.open(r['source']).convert('RGB'));im=cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR);f=detect(im);assert f is not None
        patch,points=align(im,f);refs.append({'label':r['label'],'source':r['source'],'face':f,'patch':patch,'ratios':ratios(f)})
    closed_ear=refs[4]['ratios']['eye_aspect_ratio'];open_ear=float(np.median([refs[i]['ratios']['eye_aspect_ratio'] for i in [0,1,2,3]]))
    closed_threshold=(closed_ear+open_ear)/2
    skin=np.zeros((256,256),np.uint8)
    for center in [(100,157),(155,157)]:cv2.ellipse(skin,center,(10,12),0,0,360,1,-1)
    skin=skin.astype(bool)
    def skin_stats(patch):
        gray=cv2.cvtColor(patch,cv2.COLOR_BGR2GRAY).astype(np.float32)
        lab=cv2.cvtColor(patch,cv2.COLOR_BGR2LAB).astype(float)
        return float(cv2.Laplacian(gray,cv2.CV_32F)[skin].std()),lab[skin].mean(0)
    reference_texture,reference_lab=skin_stats(refs[0]['patch'])
    (ROOT/'evaluation-pages').mkdir(exist_ok=True);(ROOT/'aligned-frames').mkdir(exist_ok=True)
    cap=cv2.VideoCapture(str(video));rows=[];patches=[];scenes=[];embeddings=[];aligned_points=[];boxes=[];missed=[];previous_patch=None
    boundaries=[];total=args.added_start_frames
    for j,r in enumerate(trace):
        if j>0:boundaries.append(total)
        total+=int(r['frame_num'])-(int(r['overlap_size']) if j>0 else 0)
    for i in range(n):
        ok,im=cap.read();assert ok
        f=detect(im)
        if f is None:missed.append(i);raise RuntimeError(f'第{i}帧人脸未检出，必须人工复查')
        patch,points=align(im,f);patches.append(patch);aligned_points.append(points);embeddings.append(f.normed_embedding);boxes.append(f.bbox)
        values=[float(r['face'].normed_embedding@f.normed_embedding) for r in refs]
        nearest=int(np.argmax(values[1:]))+1;texture,lab=skin_stats(patch)
        row={'frame':i,'seconds':i/25,'window':int(np.searchsorted(boundaries,i,side='right'))+1,'identity_to_original':values[0],
             'identity_to_neutral_closed':values[1],'identity_to_small_speaking':values[2],'identity_to_closed_smile':values[3],'identity_to_soft_blink':values[4],
             'best_expression_reference':refs[nearest]['label'],'best_expression_identity':values[nearest],
             'neighbor_identity':float(embeddings[-2]@embeddings[-1]) if i else 1.,'face_width_pixels':float(f.bbox[2]-f.bbox[0]),
             **ratios(f),'skin_texture_std':texture,'skin_lab_mean_distance_to_original':float(np.linalg.norm(lab-reference_lab)),
             'skin_mae_to_original_aligned':float(np.abs(patch.astype(float)-refs[0]['patch'].astype(float))[skin].mean()),
             'aligned_skin_frame_difference':float(np.abs(patch.astype(float)-previous_patch.astype(float))[skin].mean()) if i else 0.,
             'eye_x':float(f.kps[:2,0].mean()),'eye_y':float(f.kps[:2,1].mean())}
        rows.append(row);previous_patch=patch
        Image.fromarray(cv2.cvtColor(patch,cv2.COLOR_BGR2RGB)).save(ROOT/'aligned-frames'/f'frame-{i:03d}.png')
        if i in set(np.linspace(0,n-1,12).round().astype(int).tolist()):scenes.append((i,im.copy()))
        if i%50==0:print(f'EVALUATE {i+1}/{n}',flush=True)
    cap.release()
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14);smallfont=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',12)
    for start in range(0,n,24):
        page=Image.new('RGB',(1160,770),'#242424');draw=ImageDraw.Draw(page)
        for j,r in enumerate(refs):
            y=j*150;label=['原始定妆照','自然闭口参考','小幅张口参考','闭口微笑参考','自然闭眼参考'][j]
            draw.text((4,y+2),label,font=smallfont,fill='white');page.paste(Image.fromarray(cv2.cvtColor(r['patch'],cv2.COLOR_BGR2RGB)).resize((128,128)),(30,y+20))
        for off,i in enumerate(range(start,min(start+24,n))):
            x=200+(off%6)*160;y=22+(off//6)*180
            draw.text((x+3,y-18),f'{i:03d} {i/25:.2f}s W{rows[i]["window"]}',font=smallfont,fill='white')
            page.paste(Image.fromarray(cv2.cvtColor(patches[i],cv2.COLOR_BGR2RGB)).resize((160,160)),(x,y))
        page.save(ROOT/'evaluation-pages'/f'page-{start//24+1:02d}.jpg',quality=95)
    scene=Image.new('RGB',(1280,720),'#242424');draw=ImageDraw.Draw(scene)
    for j,(i,im) in enumerate(scenes):
        x=(j%4)*320;y=(j//4)*240
        tile=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).resize((320,180))
        scene.paste(tile,(x,y+24));draw.text((x+5,y+3),f'{i/25:.2f}s',font=font,fill='white')
    scene.save(ROOT/'scene-contact.jpg',quality=95)
    # 原照、该帧最接近的表情参考和生成帧并排展示；不把最接近等同于身份通过。
    candidates=set(np.linspace(0,n-1,6).round().astype(int).tolist())
    for b in boundaries:candidates.update(i for i in [b-1,b,b+1] if 0<=i<n)
    candidates.update(r['frame'] for r in sorted(rows,key=lambda r:r['identity_to_original'])[:2])
    summary=Image.new('RGB',(768,280*len(candidates)),'#242424')
    for j,i in enumerate(sorted(candidates)):
        row=rows[i];ref=next(r for r in refs if r['label']==row['best_expression_reference']);y=j*280;draw=ImageDraw.Draw(summary)
        for x,label,patch in [(0,'原始定妆照',refs[0]['patch']),(256,'相近表情参考',ref['patch']),(512,f'视频 {i/25:.2f}s 帧{i}',patches[i])]:
            draw.text((x+4,y+2),label,font=font,fill='white');summary.paste(Image.fromarray(cv2.cvtColor(patch,cv2.COLOR_BGR2RGB)),(x,y+24))
    summary.save(ROOT/'reference-frame-comparison.jpg',quality=95)
    def runs(flags):
        result=[];start=None
        for i,flag in enumerate(list(flags)+[False]):
            if flag and start is None:start=i
            elif not flag and start is not None:result.append({'start_frame':start,'end_frame':i-1,'start_seconds':start/25,'duration_seconds':(i-start)/25});start=None
        return result
    closed_runs=runs([r['eye_aspect_ratio']<closed_threshold for r in rows])
    summary_stats={key:stats([r[key] for r in rows]) for key in ['identity_to_original','best_expression_identity','neighbor_identity','face_width_pixels','eye_width_ratio','mouth_width_ratio','jaw_width_ratio','eye_aspect_ratio','skin_texture_std','skin_lab_mean_distance_to_original','aligned_skin_frame_difference']}
    points=np.array(aligned_points);regional={}
    for name,ids in [('eyebrows',range(17,27)),('cheeks_jaw',range(0,17)),('mouth',range(48,68)),('eyes',range(36,48))]:
        move=np.linalg.norm(np.diff(points[:,list(ids)],axis=0),axis=2);regional[name]={'median_pixels_per_frame':float(np.median(move)),'max_pixels_per_frame':float(move.max())}
    eye=np.array([[r['eye_x'],r['eye_y']] for r in rows]);eye_step=np.linalg.norm(np.diff(eye,axis=0),axis=1)
    with (ROOT/'frame-evaluation.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    np.savez(ROOT/'evaluation-tracks.npz',landmarks=points,boxes=np.array(boxes),embeddings=np.array(embeddings))
    plt.rcParams['font.sans-serif']=['Microsoft YaHei'];plt.rcParams['axes.unicode_minus']=False
    fig,axes=plt.subplots(3,1,figsize=(12,9),sharex=True);t=np.arange(n)/25
    axes[0].plot(t,[r['identity_to_original'] for r in rows],label='对原始定妆照的特征余弦')
    axes[0].plot(t,[r['best_expression_identity'] for r in rows],label='对四张表情图的最大特征余弦',alpha=.7);axes[0].set_ylabel('非相似百分比');axes[0].legend()
    axes[1].plot(t,[r['neighbor_identity'] for r in rows],label='相邻帧特征余弦');axes[1].legend()
    axes[2].plot(t,[r['eye_aspect_ratio'] for r in rows],label='眼睑开合指标');axes[2].axhline(closed_threshold,linestyle=':',color='gray',label='参考图估算的闭眼候选线');axes[2].legend();axes[2].set_xlabel('秒')
    for ax in axes:
        ax.grid(alpha=.2)
        for b in boundaries:ax.axvline(b/25,color='orange',linestyle='--',alpha=.4)
    fig.suptitle('四图顺序参考样片逐帧评估；橙线为生成窗口边界，指标不代替视觉验收')
    fig.tight_layout();fig.savefig(ROOT/'evaluation-chart.png',dpi=150);plt.close(fig)
    neighborhoods=[]
    for b in boundaries:
        rr=[r for r in rows if max(0,b-3)<=r['frame']<=min(n-1,b+3)]
        neighborhoods.append({'boundary_frame':b,'seconds':b/25,'min_neighbor_identity':min(r['neighbor_identity'] for r in rr),'max_aligned_skin_change':max(r['aligned_skin_frame_difference'] for r in rr)})
    report={'technical_checks':'PASSED','frames_evaluated':n,'duration':float(v['duration']),'native_resolution':[1280,720],'all_four_references_actually_used':True,'reference_pixel_checks':input_checks,
        'reference_mode':'连续滑动窗口顺序参考；不是联合身份训练','face_detection_failures':missed,'statistics':summary_stats,
        'reference_ratios':{r['label']:r['ratios'] for r in refs},'regional_landmark_motion':regional,
        'eye_closure_candidate_threshold':closed_threshold,'eye_closed_reference_ear':closed_ear,'eyes_open_reference_ear':open_ear,'eye_closure_candidate_runs':closed_runs,
        'window_boundaries':neighborhoods,'max_eye_center_step_pixels':float(eye_step.max()),'max_eye_center_step_frame':int(eye_step.argmax()+1),
        'original_reference_skin_texture_std':reference_texture,'manual_review_pages':(n+23)//24,'manual_visual_acceptance':'待审阅全部逐帧图与场景图，未宣称原貌一致性通过',
        'limits':['特征余弦不是相似百分比，也未设未经验证的身份合格线。','五点对齐后的像素和比例指标仍受姿态、表情、检测误差和分辨率影响。','闭眼时长指标是复查候选，不能单独判断自然度。','不保证每帧人脸与原照完全一致，也不能用文件完整性替代外观验收。']}
    (ROOT/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'technical_checks':'PASSED','frames':n,'statistics':summary_stats,'closure_runs':closed_runs,'boundaries':neighborhoods,'manual_visual_acceptance':'待审阅'},ensure_ascii=True),flush=True)

if __name__=='__main__':main()
