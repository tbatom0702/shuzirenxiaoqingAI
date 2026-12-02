import os,json,csv,hashlib
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1';os.environ['ORT_DISABLE_TELEMETRY']='1'
import cv2,numpy as np,onnxruntime as ort
from PIL import Image,ImageDraw,ImageFont
from insightface.app import FaceAnalysis
ROOT=Path(__file__).resolve().parents[1]
AUX=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_code/checkpoints/auxiliary')
def main():
    for p in ['det_10g.onnx','w600k_r50.onnx','1k3d68.onnx']:assert (AUX/'models/buffalo_l'/p).exists()
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    app=FaceAnalysis(name='buffalo_l',root=str(AUX),allowed_modules=['detection','recognition','landmark_3d_68'],providers=['CPUExecutionProvider'],sess_options=opts)
    app.prepare(ctx_id=-1,det_size=(640,640));cv2.setNumThreads(2)
    def face(im):
        faces=app.get(im);return max(faces,key=lambda x:np.prod(x.bbox[2:]-x.bbox[:2])) if faces else None
    target=np.array([[192.98138,239.94708],[318.90277,240.1936],[256.63416,314.01935],[201.26117,371.41043],[313.08905,371.15118]],np.float32)/2
    def aligned(im,f):
        m=cv2.estimateAffinePartial2D(f.kps.astype(np.float32),target,method=cv2.LMEDS)[0]
        return cv2.warpAffine(im,m,(256,256),flags=cv2.INTER_CUBIC)
    def ratios(f):
        p=f.landmark_3d_68[:,:2];d=np.linalg.norm(f.kps[1]-f.kps[0])
        def ear(q):return float((np.linalg.norm(q[1]-q[5])+np.linalg.norm(q[2]-q[4]))/(2*max(np.linalg.norm(q[0]-q[3]),1)))
        return {'jaw_width':float(np.linalg.norm(p[15]-p[1])/d),'eye_width':float((np.linalg.norm(p[39]-p[36])+np.linalg.norm(p[45]-p[42]))/(2*d)),'mouth_width':float(np.linalg.norm(p[54]-p[48])/d),'ear':(ear(p[36:42])+ear(p[42:48]))/2}
    base=json.loads(Path('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/run-plan.json').read_text(encoding='utf-8'))
    refs=[]
    for item in base['prepared_images']:
        img=cv2.cvtColor(np.array(Image.open(item['source']).convert('RGB')),cv2.COLOR_RGB2BGR);f=face(img);assert f is not None
        assert hashlib.sha256(Path(item['source']).read_bytes()).hexdigest()==item['source_sha256']
        refs.append({'label':item['label'],'face':f,'patch':aligned(img,f),'ratios':ratios(f)})
    consumed=json.loads((ROOT/'people/reference-consumption.json').read_text(encoding='utf-8'))
    for r in consumed:
        assert hashlib.sha256(Image.open(r['reference']).convert('RGB').tobytes()).hexdigest()==r['sha256']
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',13);allreports=[]
    for label in ['opening','closing']:
        source=ROOT/'people'/(label+'-synced.mp4');assert source.exists()
        folder=ROOT/'qa'/label;folder.mkdir(exist_ok=True)
        cap=cv2.VideoCapture(str(source));n=int(cap.get(cv2.CAP_PROP_FRAME_COUNT));rows=[];patches=[];last=None;missing=[]
        for i in range(n):
            ok,im=cap.read();assert ok;f=face(im)
            if f is None:missing.append(i);continue
            patch=aligned(im,f);patches.append((i,patch));emb=f.normed_embedding
            scores=[float(emb@r['face'].normed_embedding) for r in refs]
            rows.append({'frame':i,'seconds':i/25,'original_cosine':scores[0],'best_fourref_cosine':max(scores[1:]),'neighbor_cosine':float(last@emb) if last is not None else 1.,'face_width_native_pixels':float(f.bbox[2]-f.bbox[0]),**ratios(f)})
            last=emb
        cap.release()
        for start in range(0,len(patches),24):
            page=Image.new('RGB',(1160,770),'#233333');d=ImageDraw.Draw(page)
            for j,r in enumerate(refs):
                d.text((5,150*j+2),['原始定妆照','闭口参考','张口参考','微笑参考','闭眼参考'][j],font=font,fill='white')
                page.paste(Image.fromarray(cv2.cvtColor(r['patch'],cv2.COLOR_BGR2RGB)).resize((128,128)),(30,j*150+20))
            for j,(i,patch) in enumerate(patches[start:start+24]):
                x=200+j%6*160;y=22+j//6*180;d.text((x,y-18),f'{i:03d} {i/25:.2f}s',font=font,fill='white')
                page.paste(Image.fromarray(cv2.cvtColor(patch,cv2.COLOR_BGR2RGB)).resize((160,160)),(x,y))
            page.save(folder/f'page-{start//24+1:02d}.jpg',quality=95)
        with (folder/'frames.csv').open('w',encoding='utf-8-sig',newline='') as out:
            w=csv.DictWriter(out,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
        summary={k:{'mean':float(np.mean([r[k] for r in rows])),'min':float(min(r[k] for r in rows)),'max':float(max(r[k] for r in rows))} for k in rows[0] if k not in ['frame','seconds']}
        threshold=(refs[4]['ratios']['ear']+float(np.median([r['ratios']['ear'] for r in refs[:4]])))/2
        runs=[];run_start=None
        for j,row in enumerate(rows+[{'ear':1,'frame':n}]):
            if row['ear']<threshold and run_start is None:run_start=row['frame']
            elif row['ear']>=threshold and run_start is not None:runs.append({'start':run_start/25,'duration':(row['frame']-run_start)/25});run_start=None
        report={'clip':label,'source':str(source),'frames':n,'detected':len(rows),'missing_frames':missing,'statistics':summary,'original_ratios':refs[0]['ratios'],'four_refs_used':sorted(set(r['selected_index'] for r in consumed if r['job']==label)),'manual_review_pages':(len(patches)+23)//24,'eye_closure_candidates':runs,'long_closure_candidates':[r for r in runs if r['duration']>.6],'identity_acceptance':'等待逐页查看；不保证逐帧完全一致。'}
        (folder/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');allreports.append(report)
        print(json.dumps(report,ensure_ascii=True),flush=True)
    (ROOT/'qa/people-evaluation.json').write_text(json.dumps(allreports,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
