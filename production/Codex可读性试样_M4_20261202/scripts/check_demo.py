"""检查实际导出视频、全帧人脸及转场候选，保留人工复核范围。"""
import os,json,csv,hashlib,subprocess,math
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1';os.environ['ORT_DISABLE_TELEMETRY']='1'
import cv2,numpy as np,onnxruntime as ort
from PIL import Image,ImageDraw,ImageFont
from insightface.app import FaceAnalysis
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(n,v):(ROOT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def main():
    receipt=read(ROOT/'render-receipt.json');path=Path(receipt['output']);timeline=read(ROOT/'timeline.json');n=receipt['frames'];intro=timeline['intro'];body=timeline['body'];transition=timeline['transition_seconds']
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]));v=next(s for s in meta['streams'] if s['codec_type']=='video');a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'25/1',n)
    assert abs(float(v['duration'])-timeline['duration'])<.04 and abs(float(a['duration'])-timeline['duration'])<.05
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)
    aux=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_code/checkpoints/auxiliary')
    for f in ['det_10g.onnx','w600k_r50.onnx','1k3d68.onnx']:assert (aux/'models/buffalo_l'/f).is_file(),'只用已有本地权重'
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    app=FaceAnalysis(name='buffalo_l',root=str(aux),allowed_modules=['detection','recognition','landmark_3d_68'],providers=['CPUExecutionProvider'],sess_options=opts);app.prepare(ctx_id=-1,det_size=(320,320));cv2.setNumThreads(2)
    def largest(bgr):
        fs=app.get(bgr);return max(fs,key=lambda x:np.prod(x.bbox[2:]-x.bbox[:2])) if fs else None
    base=Path('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/inputs-v2/original_reference-1280x720.png')
    reference=cv2.resize(cv2.cvtColor(np.array(Image.open(base).convert('RGB')),cv2.COLOR_RGB2BGR)[12:362,470:820],(512,512));rf=largest(reference);assert rf is not None
    def ear(face):
        p=face.landmark_3d_68[:,:2]
        def one(q):return (np.linalg.norm(q[1]-q[5])+np.linalg.norm(q[2]-q[4]))/max(2*np.linalg.norm(q[0]-q[3]),1)
        return float((one(p[36:42])+one(p[42:48]))/2)
    closed=Image.open('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/inputs-v2/soft_blink-1280x720.png').convert('RGB').crop((470,12,820,362)).resize((512,512))
    cf=largest(cv2.cvtColor(np.array(closed),cv2.COLOR_RGB2BGR));threshold=(ear(rf)+ear(cf))/2
    samples=set(round(t*25) for t in np.arange(0,timeline['duration'],4))
    transitions=[]
    for start in [intro-transition,intro+body]:transitions.append([round((start+x)*25) for x in np.linspace(0,transition,9)])
    for nums in transitions:samples.update(nums)
    cap=cv2.VideoCapture(str(path));black=[];rows=[];missing=[];patches={};screens={};prev=None;matrix_target=np.array([[96.5,120],[159.5,120],[128.3,157],[100.6,185.7],[156.5,185.6]],np.float32)
    for i in range(n):
        ok,bgr=cap.read();assert ok,i;t=i/25
        if float(bgr.mean())<3:black.append(i)
        if t<intro:q=ease((t-intro+transition)/transition);section='intro'
        elif t<intro+body:q=1;section='body'
        else:q=1-ease((t-intro-body)/transition);section='outro'
        scale=1.5+(300/350-1.5)*q
        x=round(70*q+(470-470*q)*scale);y=round(690*q+(12-12*q)*scale);size=round(350*scale)
        crop=cv2.resize(bgr[max(0,y):min(1080,y+size),max(0,x):min(1920,x+size)],(512,512));f=largest(crop)
        if f is None:missing.append(i)
        else:
            row={'frame':i,'seconds':t,'section':section,'reference_cosine':float(f.normed_embedding@rf.normed_embedding),'neighbor_cosine':float(prev@f.normed_embedding) if prev is not None else 1,'ear':ear(f)};rows.append(row);prev=f.normed_embedding
            m=cv2.estimateAffinePartial2D(f.kps.astype('float32'),matrix_target,method=cv2.LMEDS)[0];patches[i]=cv2.warpAffine(crop,m,(256,256))
        if i in samples:screens[i]=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).resize((480,270))
    cap.release();assert not black
    with (ROOT/'qa/final-face-frames.csv').open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    def board(indices,name):
        out=Image.new('RGB',(1440,math.ceil(len(indices)/3)*300),'#2B332F');d=ImageDraw.Draw(out)
        for j,i in enumerate(indices):
            if i not in screens:continue
            x=j%3*480;y=j//3*300;out.paste(screens[i],(x,y));d.text((x+8,y+273),f'{i/25:.2f}s',font=font,fill='white')
        out.save(ROOT/'qa'/name,quality=95)
    board(sorted(i for i in samples if i not in set(sum(transitions,[]))),'final-overview.jpg')
    for j,nums in enumerate(transitions,1):board(nums,f'final-transition-{j}.jpg')
    closures=[];start=None
    for row in rows+[{'frame':n,'ear':1}]:
        if row['ear']<threshold and start is None:start=row['frame']
        elif row['ear']>=threshold and start is not None:
            if (row['frame']-start)/25>.6:closures.append({'start':start/25,'duration':(row['frame']-start)/25})
            start=None
    chosen=sorted(set(round(x) for x in np.linspace(0,n-1,14))|{r['frame'] for r in sorted(rows,key=lambda r:r['reference_cosine'])[:4]}|{r['frame'] for r in sorted(rows,key=lambda r:r['neighbor_cosine'])[:3]}|{round((r['start']+r['duration']/2)*25) for r in sorted(closures,key=lambda r:r['duration'],reverse=True)[:3]})
    out=Image.new('RGB',(1000,math.ceil((len(chosen)+1)/5)*220),'#2B332F');d=ImageDraw.Draw(out)
    m=cv2.estimateAffinePartial2D(rf.kps.astype('float32'),matrix_target,method=cv2.LMEDS)[0];rp=cv2.warpAffine(reference,m,(256,256))
    images=[(-1,rp)]+[(i,patches[i]) for i in chosen if i in patches]
    for j,(i,pic) in enumerate(images):
        x=j%5*200;y=j//5*220;out.paste(Image.fromarray(cv2.cvtColor(pic,cv2.COLOR_BGR2RGB)).resize((190,190)),(x,y+24));d.text((x+4,y),'原照基准' if i<0 else f'{i/25:.2f}s',font=font,fill='white')
    out.save(ROOT/'qa/final-face-review.jpg',quality=96)
    report={'technical_status':'PASSED','video':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'frames':n,'duration':timeline['duration'],'size':[1920,1080],'fps':25,'black_frames':black,'face_detected':len(rows),'face_missing':missing,'reference_cosine':{'mean':float(np.mean([r['reference_cosine'] for r in rows])),'min':float(min(r['reference_cosine'] for r in rows))},'long_eye_closure_candidates':closures,'models_downloaded':0,'manual_review':'pending','limits':'自动检查覆盖全部导出帧；人脸特征余弦不是相似百分比，不能证明逐帧皮肤细节与原照完全一致。低眼睑开合候选可能是眯眼或低头，需人工判读。动态转场仍需人工复核。'}
    dump('qa/final-check.json',report);print(json.dumps(report,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
