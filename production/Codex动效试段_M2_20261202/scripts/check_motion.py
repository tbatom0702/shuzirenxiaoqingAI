"""核验成片规格、完整解码、人物逐帧来源及动效变化。"""
import json,hashlib,subprocess
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]

def main():
    record=json.loads((ROOT/'制作记录.json').read_text(encoding='utf-8'))
    previous=ROOT.parent/'Codex动效试段_M1_20261202'
    old=json.loads((previous/'制作记录.json').read_text(encoding='utf-8'))
    assert record['portrait_circle_pixels']==old['portrait_circle_pixels']==300
    assert record['portrait_crop_native']==old['portrait_crop_native']
    preserved={}
    for name in ['qa/模糊书房背景.png','Serena_试段原音.wav']:
        preserved[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==hashlib.sha256((previous/name).read_bytes()).hexdigest()
        assert preserved[name],'背景或配音发生了未预期变化：'+name
    file=Path(record['video'])
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)]))
    v=next(x for x in meta['streams'] if x['codec_type']=='video');a=next(x for x in meta['streams'] if x['codec_type']=='audio')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'25/1',669)
    assert abs(float(v['duration'])-26.76)<.02 and abs(float(a['duration'])-26.76)<.05
    assert float(v.get('start_time',0))==float(a.get('start_time',0))==0
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(file),'-f','null','-'],check=True)
    cap=cv2.VideoCapture(str(file));errors=[];changes=[];count=0;last=None;black=[]
    yy,xx=np.ogrid[:300,:300];mask=(xx-150)**2+(yy-150)**2<125**2
    for source in record['source_clips']:
        p=Path(source);assert hashlib.sha256(p.read_bytes()).hexdigest()==record['source_clip_sha256'][p.stem.replace('-synced','')]
        src=cv2.VideoCapture(str(p));n=int(src.get(cv2.CAP_PROP_FRAME_COUNT))
        for j in range(n):
            ok,im=cap.read();ok2,bgr=src.read();assert ok and ok2
            if im.mean()<3:black.append(count)
            # 逐帧核对人物是否来自同序号口播源，排除冻结、循环或错段。
            expected=np.array(Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).crop(tuple(record['portrait_crop_native'])).resize((300,300),Image.Resampling.LANCZOS))
            actual=cv2.cvtColor(im[690:990,70:370],cv2.COLOR_BGR2RGB)
            errors.append(float(np.abs(actual.astype(np.float32)-expected.astype(np.float32))[mask].mean()))
            content=cv2.resize(im[200:850,430:1800],(685,325))
            if last is not None:changes.append(float(np.abs(content.astype(np.float32)-last.astype(np.float32)).mean()))
            last=content;count+=1
        src.release()
    assert not cap.read()[0];cap.release()
    assert count==669 and not black
    assert max(errors)<5,'圆形人物与对应源帧差异异常'
    ratio=sum(x>.08 for x in changes)/len(changes)
    assert ratio>.25,'内容区域变化不足，需检查动效是否实际导出'
    pictures=sorted((ROOT/'qa').glob('frame-*.jpg'));font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    for start in range(0,len(pictures),9):
        board=Image.new('RGB',(1920,1152),'#283043');d=ImageDraw.Draw(board)
        for off,p in enumerate(pictures[start:start+9]):
            x=off%3*640;y=off//3*384;board.paste(Image.open(p).resize((640,360)),(x,y))
            d.text((x+6,y+359),f'{int(p.stem.split("-")[1])/25:.2f} 秒',font=font,fill='white')
        board.save(ROOT/'qa'/f'contact-{start//9+1:02d}.jpg',quality=96)
    report={'status':'PASSED','duration':26.76,'frames_decoded':count,'resolution':[1920,1080],'fps':25,'black_frames':black,'avatar_source_comparison':{'frames_checked':count,'mean_absolute_error_rgb8_mean':float(np.mean(errors)),'mean_absolute_error_rgb8_max':max(errors),'meaning':'与已有对应口播源逐帧对照，误差仅针对合成保真；不证明源视频与定妆照完全一致。'},'content_frames_with_visible_change_ratio':ratio,'animation_measurement_roi':[430,200,1800,850],'audio_alignment':'对应源视频保持原顺序、原帧率、原长度；两段声音同顺序拼接，无循环或变速。','sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'limits':['人物口型沿用D1校准结果，未新增人脸生成。','未完成独立逐字试听，原有专有名词发音仍待人工确认。','动态变化比率用于确认动效有实际渲染，不代表审美验收。','字幕保留原配音单元时间，句内未做逐字对齐。']}
    report['preserved_from_M1']=preserved
    report['avatar_circle_pixels']=300
    (ROOT/'qa/检查结果.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
