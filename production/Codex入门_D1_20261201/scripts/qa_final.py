import json,subprocess,hashlib,math
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
def main():
    file=ROOT/'小青_Codex入门_V2.0-D1.mp4';timeline=json.loads((ROOT/'timeline.json').read_text(encoding='utf-8'))
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(file)]))
    v=next(s for s in meta['streams'] if s['codec_type']=='video');a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    n=round(timeline['duration']*25)
    assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'25/1',n)
    assert abs(float(v['duration'])-timeline['duration'])<.04 and abs(float(a['duration'])-timeline['duration'])<.05
    assert float(v.get('start_time',0))==float(a.get('start_time',0))==0
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(file),'-f','null','-'],check=True)
    # 检查所有帧是否可解码和是否出现全黑画面；图解静止是预期行为。
    cap=cv2.VideoCapture(str(file));black=[];decoded=0
    samples={min(n-1,max(0,round((s['start']+s['end'])/2*25))):i for i,s in enumerate(timeline['segments'])};pictures={}
    for i in range(n):
        ok,im=cap.read();assert ok;decoded+=1
        if float(im.mean())<3:black.append(i)
        if i in samples:pictures[samples[i]]=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
    cap.release();assert not black,'存在黑帧，需要检查'
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    for start in range(0,len(timeline['segments']),9):
        board=Image.new('RGB',(1440,870),'#213333');d=ImageDraw.Draw(board)
        for off in range(min(9,len(timeline['segments'])-start)):
            i=start+off;x=off%3*480;y=off//3*290;board.paste(pictures[i].resize((480,270)),(x,y));d.text((x+5,y+269),f'{i:02d} {(timeline["segments"][i]["start"]+timeline["segments"][i]["end"])/2:.2f}s',font=font,fill='white')
        board.save(ROOT/'qa'/f'final-page-{start//9+1:02d}.jpg',quality=96)
    cuts=[]
    for s in timeline['segments']:
        if s['local_index']==0:cuts.append({'chapter':s['chapter'],'seconds':s['start']})
    report={'technical_checks':'PASSED','video':str(file),'duration':timeline['duration'],'frames':n,'frames_decoded':decoded,'resolution':[1920,1080],'fps':25,'black_frames':black,'audio_codec':a['codec_name'],'audio_rate':a['sample_rate'],'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'chapters':cuts,'manual_final_pages':6,
      'limits':['完整解码和无黑帧不能替代内容与自然度验收。','字幕按配音单元及字宽近似对齐，未使用逐字强制对齐。','音频未完成独立人工逐字试听，专有名词发音需重点确认。','只在开头和收尾有小青新口播，其余以图解和真实示例操作为主。','官方下载页403，客户端入口及设置未形成完整连续点击录屏。']}
    (ROOT/'qa/final-technical.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=True),flush=True)
if __name__=='__main__':main()
