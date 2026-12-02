import json,hashlib,re
from pathlib import Path
import numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
def main():
    timeline=json.loads((ROOT/'timeline.json').read_text(encoding='utf-8'));segments=timeline['segments']
    source=json.loads((Path('D:/数字人AI/V2.0规划/Codex入门_20261201/G1_已确认_R2/04_文案与来源_R2.json')).read_text(encoding='utf-8'))
    for ch in range(1,10):
        assert ''.join(s['text'] for s in segments if s['chapter']==ch)==source['script'][ch-1]['spoken']
    rows=[]
    for s in segments:
        wave,rate=sf.read(ROOT/'audio'/(s['name']+'.wav'));assert rate==24000 and len(wave)>0 and np.isfinite(wave).all()
        peak=float(np.abs(wave).max());rms=float(np.sqrt(np.mean(wave**2)));assert peak<.999 and rms>.005
        rows.append({'name':s['name'],'seconds':len(wave)/rate,'peak':peak,'rms':rms})
        assert Image.open(s['card']).size==(1920,1080)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for start in range(0,len(segments),9):
        board=Image.new('RGB',(1440,870),'#213333');draw=ImageDraw.Draw(board)
        for n,s in enumerate(segments[start:start+9]):
            x=n%3*480;y=n//3*290;pic=Image.open(s['card']).resize((480,270));board.paste(pic,(x,y));draw.text((x+5,y+269),f'{start+n:02d} · {s["start"]:.2f}s',font=font,fill='white')
        board.save(ROOT/'qa'/f'cards-page-{start//9+1:02d}.jpg',quality=96)
    report={'script_and_voice_inputs_match_approved_R2':True,'units':len(rows),'sample_rate':24000,'total_duration':timeline['duration'],'waveform_checks':'PASSED','cards_dimensions':'PASSED','segments':rows,
        'limits':'声波和输入文字核验不能证明TTS实际逐字发音正确；没有现有转写模型，不下载安装，专有名词需人工试听确认。字幕配音单元内为字宽近似对齐。'}
    (ROOT/'qa/audio-and-cards.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='segments'},ensure_ascii=True))
if __name__=='__main__':main()
