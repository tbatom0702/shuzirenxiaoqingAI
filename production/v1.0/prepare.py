import json,hashlib,shutil
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageOps
ROOT=Path(__file__).resolve().parent
SOURCE=Path('D:/数字人AI/定妆照标准/小青表情标准_初稿_20261130')
BACKGROUND=Path('D:/数字人AI/数字人测试/xiaoqing-midshot-20261129/xiaoqing-midshot-reference.png')
PHOTO=Path('C:/Users/chaow/Desktop/数字人小青/温馨居家书房里的讲解时刻.png')
inputs=ROOT/'inputs-v2';inputs.mkdir(exist_ok=True)
W,H,TOP=1280,720,32
files=[('01_自然闭口.png','neutral_closed'),('04_说话小幅张口.png','small_speaking'),('02_闭口微笑.png','closed_smile'),('05_自然闭眼.png','soft_blink')]
background=np.array(ImageOps.fit(Image.open(BACKGROUND).convert('RGB'),(W,H),method=Image.Resampling.LANCZOS))
# 清除背景来源图原有的人物，只使用其书房环境。
oldmask=Image.open('D:/数字人AI/数字人测试/xiaoqing-lightmotion-20261129/person-mask.png').convert('L').resize((W,H),Image.Resampling.NEAREST)
oldmask=cv2.dilate(np.array(oldmask),np.ones((17,17),np.uint8))
background=cv2.cvtColor(cv2.inpaint(cv2.cvtColor(background,cv2.COLOR_RGB2BGR),oldmask,5,cv2.INPAINT_TELEA),cv2.COLOR_BGR2RGB)
# 原始定妆照的人物蒙版只用于输入合成，不处理脸部形状或纹理。
reference=np.array(Image.open(PHOTO).convert('RGB'))[:1240]
poly=np.array([[560,28],[470,35],[430,65],[405,110],[393,190],[394,285],[403,390],[410,480],[400,530],[333,538],[275,562],[246,600],[236,660],[239,742],[239,827],[236,901],[234,980],[249,1035],[287,1066],[333,1085],[345,1120],[335,1180],[323,1239],[810,1239],[794,1183],[841,1147],[864,1097],[895,1054],[899,996],[892,921],[896,833],[900,742],[898,658],[880,595],[840,560],[802,544],[778,529],[790,480],[792,410],[786,330],[775,242],[752,154],[715,78],[652,42]],np.int32)
rough=np.zeros((1240,1122),np.uint8);cv2.fillPoly(rough,[poly],255)
small=cv2.resize(cv2.cvtColor(reference,cv2.COLOR_RGB2BGR),(561,620),interpolation=cv2.INTER_AREA)
rough=cv2.resize(rough,(561,620),interpolation=cv2.INTER_NEAREST)
mask=np.full(rough.shape,cv2.GC_BGD,np.uint8)
mask[cv2.dilate(rough,np.ones((21,21),np.uint8))>0]=cv2.GC_PR_BGD
mask[rough>0]=cv2.GC_PR_FGD
core=cv2.erode(rough,np.ones((45,45),np.uint8));cv2.ellipse(core,(282,155),(45,95),0,0,360,255,-1)
mask[core>0]=cv2.GC_FGD
bg=np.zeros((1,65),np.float64);fg=np.zeros((1,65),np.float64)
cv2.setRNGSeed(2026);cv2.grabCut(small,mask,None,bg,fg,4,cv2.GC_INIT_WITH_MASK)
person=np.isin(mask,[cv2.GC_FGD,cv2.GC_PR_FGD]).astype(np.uint8)*255
person=cv2.resize(person,(1122,1240),interpolation=cv2.INTER_NEAREST)
person=cv2.morphologyEx(person,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
Image.fromarray(person).save(ROOT/'portrait-person-mask.png')
records=[]
for filename,label in [('00_原始定妆照_最高基准.png','original_reference')]+files:
    p=SOURCE/filename;image=Image.open(p).convert('RGB');assert image.size==(1122,1402)
    # 原图裁到腰下，完整保留头顶、手与腰线；只等比缩放，不重画人物。
    cropped=image.crop((0,0,1122,1240))
    ph=H-TOP;pw=round(cropped.width*ph/cropped.height)
    resized=np.array(cropped.resize((pw,ph),Image.Resampling.LANCZOS))
    # 只合成人物，避免把原竖图里的台灯、书本再叠一份到横屏背景上。
    panel=np.pad(resized,((TOP,0),(0,0),(0,0)),mode='edge')
    left=(W-pw)//2
    matte=cv2.resize(person.astype(np.float32)/255,(pw,ph),interpolation=cv2.INTER_LINEAR)
    matte=cv2.GaussianBlur(matte,(0,0),.7)
    # 深入轮廓内部的区域保持1，包含完整五官和脸颊。
    eroded=cv2.erode((matte>.5).astype(np.uint8),np.ones((5,5),np.uint8))>0;matte[eroded]=1
    matte[matte<.005]=0
    alpha=np.pad(matte,((TOP,0),(0,0)))
    out=background.copy();roi=out[:,left:left+pw]
    roi[:]=np.rint(panel.astype(np.float32)*alpha[:,:,None]+roi.astype(np.float32)*(1-alpha[:,:,None])).astype(np.uint8)
    assert np.array_equal(roi[alpha==1],panel[alpha==1]),'人物内部不得混入其他图像'
    target=inputs/f'{label}-1280x720.png';assert not target.exists()
    Image.fromarray(out).save(target)
    records.append({'label':label,'source':str(p),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'prepared':str(target),'prepared_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'crop':[0,0,1122,1240],'scaled_size':[pw,ph],'top_padding':TOP,'source_person_region':'人物内部为该张原图的等比重采样结果，人物轮廓处软边合成；背景人物已移除，不重绘五官'})
plan={'repo':'D:/数字人AI/runtime/WanGP-f1fcb1e169d86abfcefe6aeb72cd670c25090456','python':'D:/数字人AI/runtime/wangp-env/Scripts/python.exe','original_photo':str(PHOTO),'highest_reference':records[0]['prepared'],'references':[r['prepared'] for r in records[1:]],'reference_labels':[r['label'] for r in records[1:]],'reference_usage':'每个滑动窗口顺序使用一张；不是四张同时联合身份约束；KI平滑过渡，保留上一窗口上下文','resolution':'1280x720','audio':str(ROOT/'audio/serena-demo.wav'),'output':str(ROOT/'xiaoqing-four-reference-demo.mp4'),'seed':2026,'prepared_images':records}
(ROOT/'run-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
text='大家好，我是小青。这是一段自然口播测试。请看看说话、微笑和眨眼时，我的脸型、五官和照片是否保持一致。'
(ROOT/'voice-plan.json').write_text(json.dumps([{'name':'serena-demo','text':text}],ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'references':plan['references'],'resolution':plan['resolution'],'narration':text},ensure_ascii=True))
