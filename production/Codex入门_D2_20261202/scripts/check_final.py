"""核验完整导出、音轨保持、人物逐帧合成来源并生成画面复核页。"""
import json,time,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D1=ROOT.parent/'Codex入门_D1_20261201'
def main():
    target=ROOT/'小青_Codex入门_V2.0-D2_动画完整版.mp4'
    while not (ROOT/'compose-receipt.json').exists():time.sleep(10)
    import cv2,numpy as np
    from PIL import Image,ImageDraw,ImageFont
    timeline=json.loads((D1/'timeline.json').read_text(encoding='utf-8'))
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)]));v=next(s for s in meta['streams'] if s['codec_type']=='video');a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'25/1',6157)
    assert abs(float(v['duration'])-246.28)<.04 and abs(float(a['duration'])-246.28)<.05
    assert float(v.get('start_time',0))==float(a.get('start_time',0))==0
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
    def audiohash(path):return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:a','-c:a','copy','-f','hash','-']).decode().strip()
    ah=audiohash(target);assert ah==audiohash(D1/'小青_Codex入门_V2.0-D1.mp4'),'最终音轨与D1不一致'
    cap=cv2.VideoCapture(str(target));count=0;black=[];errors=[];samples={round((s['start']+s['end'])/2*25):i for i,s in enumerate(timeline['segments'])};pictures={}
    yy,xx=np.ogrid[:300,:300];mask=(xx-150)**2+(yy-150)**2<125**2
    for chapter in range(1,10):
        src=D1/'people'/('opening-synced.mp4' if chapter==1 else 'closing-synced.mp4') if chapter in [1,9] else ROOT/'people'/f'chapter-{chapter:02d}-synced.mp4'
        native=cv2.VideoCapture(str(src));n=int(native.get(cv2.CAP_PROP_FRAME_COUNT))
        for i in range(n):
            ok,bgr=cap.read();ok2,person=native.read();assert ok and ok2
            if float(bgr.mean())<3:black.append(count)
            if chapter in [1,9]:person=person[12:362,470:820]
            expected=np.array(Image.fromarray(cv2.cvtColor(person,cv2.COLOR_BGR2RGB)).resize((300,300),Image.Resampling.LANCZOS));actual=cv2.cvtColor(bgr[690:990,70:370],cv2.COLOR_BGR2RGB)
            errors.append(float(np.abs(actual.astype('float32')-expected.astype('float32'))[mask].mean()))
            if count in samples:pictures[samples[count]]=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            count+=1
        native.release()
    assert count==6157 and not cap.read()[0] and not black;cap.release()
    assert max(errors)<6,'圆形人物来源出现异常差异'
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    for start in range(0,51,9):
        board=Image.new('RGB',(1920,1152),'#263d40');d=ImageDraw.Draw(board)
        for off in range(min(9,51-start)):
            j=start+off;x=off%3*640;y=off//3*384;board.paste(pictures[j].resize((640,360)),(x,y));d.text((x+4,y+359),f'{j:02d} / {(timeline["segments"][j]["start"]+timeline["segments"][j]["end"])/2:.2f}s',font=font,fill='white')
        board.save(ROOT/'qa'/f'final-page-{start//9+1:02d}.jpg',quality=96)
    report={'status':'PASSED','video':str(target),'duration':246.28,'frames':count,'resolution':[1920,1080],'fps':25,'black_frames':black,'audio_identical_to_D1':True,'audio_packet_hash':ah,'avatar_frames_compared':count,'avatar_source_error_rgb8_mean':float(np.mean(errors)),'avatar_source_error_rgb8_max':max(errors),'manual_scene_samples':51,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'limits':['合成来源逐帧核验不证明生成的人脸与定妆照完全一致。','未完成独立全片逐字试听，沿用D1发音限制。','字幕按分句时间近似对齐。','登录与设置有图解，未形成完整客户端实际操作录屏。']}
    (ROOT/'qa/final-technical.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
