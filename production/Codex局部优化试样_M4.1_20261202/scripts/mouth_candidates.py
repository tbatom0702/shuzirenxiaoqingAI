"""输出五处候选前后的连续画面，只评测，不修改口型。"""
import json
from pathlib import Path
import cv2
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];M4=ROOT.parent/'Codex可读性试样_M4_20261202'
def main():
    tl=json.loads((M4/'timeline.json').read_text(encoding='utf-8'))
    cap=cv2.VideoCapture(str(M4/'小青_Codex_M4_可读性优化_demo.mp4'));font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18);records=[]
    candidates=[(6.12,'眨眼伴张口，接近句间剪辑'),(10.32,'圆唇和收嘴'),(14.76,'两句话之间的剪辑接点'),(30.60,'结尾较大张口'),(41.40,'结尾收嘴与新句开始')]
    for center,note in candidates:
        board=Image.new('RGB',(1000,530),'#25332F');d=ImageDraw.Draw(board);d.text((12,6),f'M4 {center:.2f}s · {note}',font=font,fill='white');times=[]
        for j,offset in enumerate([-.4,-.32,-.24,-.16,-.08,0,.08,.16,.24,.32]):
            i=round((center+offset)*25);t=i/25;cap.set(cv2.CAP_PROP_POS_FRAMES,i);ok,bgr=cap.read();assert ok
            pic=Image.fromarray(cv2.cvtColor(bgr[18:543,705:1230],cv2.COLOR_BGR2RGB)).resize((190,190));x=j%5*200;y=42+j//5*242;board.paste(pic,(x,y));d.text((x+5,y+196),f'{t:.2f}s',font=font,fill='white');times.append(t)
        target=ROOT/'qa'/f'mouth-candidate-{center:.2f}s.jpg';board.save(target,quality=95)
        unit=next(s for s in tl['segments'] if s['start']<=center<s['end'])
        records.append({'source_seconds':center,'sample_seconds':round(center-5.92,2) if 5.92<=center<22.52 else None,'reason':note,'spoken_unit':unit['text'],'sampled_seconds':times,'contact':str(target),'mouth_modified':False})
    cap.release();(ROOT/'qa/mouth-candidates.json').write_text(json.dumps({'candidates':records,'method':'每处前后约0.8秒、每0.08秒抽样；只对照画面与口播单元，不代表逐音素试听。','source_modified':False},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
