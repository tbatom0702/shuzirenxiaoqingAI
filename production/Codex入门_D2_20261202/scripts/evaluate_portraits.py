"""检测每一帧人脸，导出指标和重点复核图，不将特征分数冒充相似百分比。"""
import os,json,time,csv
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1';os.environ['ORT_DISABLE_TELEMETRY']='1'
ROOT=Path(__file__).resolve().parents[1];D1=ROOT.parent/'Codex入门_D1_20261201'
def main():
    while not (ROOT/'people/generation-complete.json').exists():time.sleep(10)
    time.sleep(15)
    import cv2,numpy as np,onnxruntime as ort
    from PIL import Image,ImageDraw,ImageFont
    from insightface.app import FaceAnalysis
    aux=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_code/checkpoints/auxiliary')
    for file in ['det_10g.onnx','w600k_r50.onnx','1k3d68.onnx']:assert (aux/'models/buffalo_l'/file).is_file()
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    app=FaceAnalysis(name='buffalo_l',root=str(aux),allowed_modules=['detection','recognition','landmark_3d_68'],providers=['CPUExecutionProvider'],sess_options=opts);app.prepare(ctx_id=-1,det_size=(320,320));cv2.setNumThreads(2)
    def largest(im):
        fs=app.get(im);return max(fs,key=lambda f:np.prod(f.bbox[2:]-f.bbox[:2])) if fs else None
    def ratios(f):
        p=f.landmark_3d_68[:,:2];eye=np.linalg.norm(f.kps[1]-f.kps[0])
        def ear(q):return (np.linalg.norm(q[1]-q[5])+np.linalg.norm(q[2]-q[4]))/max(2*np.linalg.norm(q[0]-q[3]),1)
        return {'jaw_ratio':float(np.linalg.norm(p[15]-p[1])/eye),'mouth_ratio':float(np.linalg.norm(p[54]-p[48])/eye),'ear':float((ear(p[36:42])+ear(p[42:48]))/2)}
    baseline=Path('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/inputs-v2/original_reference-1280x720.png')
    refs=[np.array(Image.open(baseline).convert('RGB').crop((470,12,820,362)).resize((512,512)))]
    refs += [np.array(Image.open(ROOT/'inputs'/f'portrait-{i}.png').convert('RGB')) for i in range(4)]
    faces=[largest(cv2.cvtColor(im,cv2.COLOR_RGB2BGR)) for im in refs];assert all(f is not None for f in faces)
    threshold=(ratios(faces[4])['ear']+float(np.median([ratios(f)['ear'] for f in faces[:4]])))/2
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17);reports=[]
    for chapter in range(1,10):
        src=D1/'people'/('opening-synced.mp4' if chapter==1 else 'closing-synced.mp4') if chapter in [1,9] else ROOT/'people'/f'chapter-{chapter:02d}.mp4'
        cap=cv2.VideoCapture(str(src));frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));rows=[];missing=[];patches={};last=None
        target=np.array([[96.5,120],[159.5,120],[128.3,157],[100.6,185.7],[156.5,185.6]],np.float32)
        for i in range(frames):
            ok,bgr=cap.read();assert ok
            if chapter in [1,9]:bgr=cv2.resize(bgr[12:362,470:820],(512,512))
            f=largest(bgr)
            if f is None:missing.append(i);continue
            scores=[float(f.normed_embedding@r.normed_embedding) for r in faces]
            row={'frame':i,'seconds':i/25,'original_cosine':scores[0],'best_fourref_cosine':max(scores[1:]),'neighbor_cosine':float(last@f.normed_embedding) if last is not None else 1.,**ratios(f)};rows.append(row);last=f.normed_embedding
            m=cv2.estimateAffinePartial2D(f.kps.astype('float32'),target,method=cv2.LMEDS)[0];patches[i]=cv2.warpAffine(bgr,m,(256,256))
        cap.release();assert rows
        folder=ROOT/'qa'/f'faces-{chapter:02d}';folder.mkdir(exist_ok=True)
        with (folder/'frames.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
        closures=[];start=None
        for row in rows+[{'ear':1,'frame':frames}]:
            if row['ear']<threshold and start is None:start=row['frame']
            elif row['ear']>=threshold and start is not None:
                if (row['frame']-start)/25>.6:closures.append({'start':start/25,'duration':(row['frame']-start)/25})
                start=None
        selected=set(round(x) for x in np.linspace(0,frames-1,12));selected.update(r['frame'] for r in sorted(rows,key=lambda r:r['original_cosine'])[:4]);selected.update(r['frame'] for r in sorted(rows,key=lambda r:r['neighbor_cosine'])[:2]);selected.update(round((r['start']+r['duration']/2)*25) for r in sorted(closures,key=lambda r:r['duration'],reverse=True)[:2])
        chosen=sorted(i for i in selected if i in patches)[:20]
        board=Image.new('RGB',(1000,1100),'#263d40');d=ImageDraw.Draw(board)
        for j,(im,f) in enumerate(zip(refs,faces)):
            m=cv2.estimateAffinePartial2D(f.kps.astype('float32'),target,method=cv2.LMEDS)[0];patch=cv2.warpAffine(cv2.cvtColor(im,cv2.COLOR_RGB2BGR),m,(256,256));board.paste(Image.fromarray(cv2.cvtColor(patch,cv2.COLOR_BGR2RGB)).resize((190,190)),(j*200,24));d.text((j*200+5,2),['原始基准','闭口参考','张口参考','微笑参考','眨眼参考'][j],font=font,fill='white')
        for j,i in enumerate(chosen):
            x=j%5*200;y=220+j//5*220;board.paste(Image.fromarray(cv2.cvtColor(patches[i],cv2.COLOR_BGR2RGB)).resize((190,190)),(x,y+24));d.text((x+4,y),f'{i} / {i/25:.2f}s',font=font,fill='white')
        board.save(folder/'review.jpg',quality=96)
        report={'chapter':chapter,'frames':frames,'detected':len(rows),'missing_frames':missing,'statistics':{k:{'mean':float(np.mean([r[k] for r in rows])),'min':float(min(r[k] for r in rows)),'max':float(max(r[k] for r in rows))} for k in ['original_cosine','best_fourref_cosine','neighbor_cosine','jaw_ratio','mouth_ratio','ear']},'long_eye_closure_candidates':closures,'reviewed_frame_indices':chosen,'review_scope':'自动检测覆盖全部帧；人工需看复核页和异常候选，不代表所有帧逐像素与原照完全一致。'}
        reports.append(report);(ROOT/'qa/face-evaluation.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({'chapter':chapter,'detected':len(rows),'frames':frames,'candidates':closures}),flush=True)
if __name__=='__main__':main()
