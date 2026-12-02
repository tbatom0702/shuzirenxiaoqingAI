"""只读取V1与M4，按相近开口程度和头位对照，保存独立评测材料。"""
import os,json,csv,math
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1';os.environ['ORT_DISABLE_TELEMETRY']='1'
import cv2,numpy as np,onnxruntime as ort
from PIL import Image,ImageDraw,ImageFont
from insightface.app import FaceAnalysis
ROOT=Path(__file__).resolve().parent
V1=Path('D:/数字人AI/小青·书房口播 V1.0/01_四图参考横屏样片_9p76秒.mp4')
M4=Path('D:/数字人AI/V2.0制作/Codex可读性试样_M4_20261202/小青_Codex_M4_可读性优化_demo.mp4')
def main():
    aux=Path('D:/Hermes Project/数字人AI视频工作流/tools/latentsync_code/checkpoints/auxiliary')
    for f in ['det_10g.onnx','1k3d68.onnx']:assert (aux/'models/buffalo_l'/f).is_file()
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
    app=FaceAnalysis(name='buffalo_l',root=str(aux),allowed_modules=['detection','landmark_3d_68'],providers=['CPUExecutionProvider'],sess_options=opts);app.prepare(ctx_id=-1,det_size=(320,320));cv2.setNumThreads(2)
    rows=[];patches={};missing=[]
    for name,video,stride in [('V1',V1,1),('M4',M4,3)]:
        cap=cv2.VideoCapture(str(video));count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for i in range(count):
            ok,bgr=cap.read();assert ok
            if i%stride:continue
            t=i/25
            if name=='V1':part='V1';crop=bgr[12:362,470:820]
            elif t<17.92:part='M4开场';crop=bgr[18:543,705:1230]
            elif 18.72<=t<28.32:part='M4正文';crop=bgr[690:990,70:370]
            elif t>=29.12:part='M4结尾';crop=bgr[18:543,705:1230]
            else:continue
            crop=cv2.resize(crop,(512,512));faces=app.get(crop)
            if not faces:missing.append([part,i]);continue
            f=max(faces,key=lambda x:np.prod(x.bbox[2:]-x.bbox[:2]));p=f.landmark_3d_68[:,:2];eye=np.linalg.norm(f.kps[1]-f.kps[0])
            row={'part':part,'frame':i,'seconds':t,'mouth_width_eye_ratio':float(np.linalg.norm(p[54]-p[48])/eye),'mouth_open_eye_ratio':float(np.linalg.norm(p[66]-p[62])/eye),'pitch':float(f.pose[0]),'yaw':float(f.pose[1]),'roll':float(f.pose[2])};rows.append(row)
            # 仅依眼睛对齐，嘴巴不参与缩放拟合，防止掩盖嘴宽差异。
            e=f.kps[:2];dx,dy=e[1]-e[0];scale=64/eye;angle=math.atan2(dy,dx);co=math.cos(angle)*scale;si=math.sin(angle)*scale
            m=np.array([[co,si,0],[-si,co,0]],np.float32);m[:,2]=np.array([96,100])-m[:,:2]@e[0]
            patches[(part,i)]=cv2.warpAffine(crop,m,(256,256))
        cap.release();print(name,'完成',flush=True)
    with (ROOT/'mouth-samples.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.DictWriter(out,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    groups={name:[r for r in rows if r['part']==name] for name in ['V1','M4开场','M4正文','M4结尾']}
    stats={name:{'samples':len(g),**{key:{'p10':float(np.percentile([r[key] for r in g],10)),'median':float(np.median([r[key] for r in g])),'p90':float(np.percentile([r[key] for r in g],90)),'max':float(max(r[key] for r in g))} for key in ['mouth_width_eye_ratio','mouth_open_eye_ratio']}} for name,g in groups.items()}
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17);bold=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',21)
    board=Image.new('RGB',(1040,1210),'#25332F');d=ImageDraw.Draw(board);matches=[]
    targets=np.percentile([r['mouth_open_eye_ratio'] for r in groups['V1']],[10,35,65,90])
    for j,target in enumerate(targets):
        baseline=min(groups['V1'],key=lambda r:abs(r['mouth_open_eye_ratio']-target))
        for k,(part,g) in enumerate(groups.items()):
            r=baseline if k==0 else min(g,key=lambda r:abs(r['mouth_open_eye_ratio']-baseline['mouth_open_eye_ratio'])*6+abs(r['yaw']-baseline['yaw'])*.003+abs(r['pitch']-baseline['pitch'])*.003)
            x=j*260;y=55+k*285;patch=Image.fromarray(cv2.cvtColor(patches[(part,r['frame'])],cv2.COLOR_BGR2RGB));board.paste(patch.resize((250,250)),(x,y+25));d.text((x+5,y),f'{part} {r["seconds"]:.2f}s',font=font,fill='white');matches.append({'level':j,'target_open':float(target),**r})
        d.text((j*260+8,15),['接近闭口','小幅张口','中幅张口','较大张口'][j],font=bold,fill='white')
    board.save(ROOT/'mouth-matched-comparison.jpg',quality=96)
    extremes=Image.new('RGB',(1040,610),'#25332F');ed=ImageDraw.Draw(extremes)
    for j,(part,g) in enumerate(groups.items()):
        top=sorted(g,key=lambda r:r['mouth_open_eye_ratio'],reverse=True)[:2]
        for k,r in enumerate(top):
            x=j*260;y=k*300;pic=Image.fromarray(cv2.cvtColor(patches[(part,r['frame'])],cv2.COLOR_BGR2RGB));extremes.paste(pic.resize((250,250)),(x,y+30));ed.text((x+4,y+4),f'{part} {r["seconds"]:.2f}s',font=font,fill='white')
    extremes.save(ROOT/'mouth-large-open-examples.jpg',quality=96)
    report={'stats':stats,'matched_samples':matches,'missing':missing,'sampling':'V1全部帧；M4每3帧一帧，排除缩放过渡；仅眼睛等比对齐。','limits':'视频台词与发音不同。相近开口并非相同音素；关键点为模型估计，不能将不同分布直接归因为嘴形变形，也不是逐帧身份一致性认证。','videos_modified':False}
    (ROOT/'mouth-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(stats,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
