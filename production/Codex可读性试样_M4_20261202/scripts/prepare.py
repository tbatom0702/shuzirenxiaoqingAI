"""按完整句裁去重复开场，同步裁切既有音视频，不重新生成模型素材。"""
import json,subprocess
from pathlib import Path
import numpy as np,soundfile as sf
ROOT=Path(__file__).resolve().parents[1];M3=ROOT.parent/'Codex开场结尾试样_M3_20261202'
def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    cuts=[(0,5.92),(10.36,19.2),(25.24,29.2)]
    original=json.loads((M3/'audio/segments.json').read_text(encoding='utf-8'));segments=[];offset=0
    wave,rate=sf.read(M3/'audio/intro.wav',dtype='int16');assert rate==24000
    pieces=[]
    for a,b in cuts:
        pieces.append(wave[round(a*rate):round(b*rate)])
        for s in original:
            if s['section']=='intro' and a<=s['start'] and s['end']<=b+.001:
                segments.append({**s,**{key:round(s[key]-a+offset,3) for key in ['start','speech_end','end']}})
        offset+=b-a
    sf.write(ROOT/'audio/intro.wav',np.concatenate(pieces),rate,subtype='PCM_16')
    segments.extend(s for s in original if s['section']=='outro');dump(ROOT/'audio/segments.json',segments)
    # 精确按帧切同一条已同步表演，切点落在完整句间停顿。
    filters=[]
    for i,(a,b) in enumerate(cuts):filters.append(f'[0:v]trim=start_frame={round(a*25)}:end_frame={round(b*25)},setpts=PTS-STARTPTS[v{i}]')
    filters.append(''.join(f'[v{i}]' for i in range(len(cuts)))+f'concat=n={len(cuts)}:v=1:a=0[v]')
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(M3/'people/intro-synced.mp4'),'-i',str(ROOT/'audio/intro.wav'),'-filter_complex',';'.join(filters),'-map','[v]','-map','1:a','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',str(ROOT/'people/intro-synced.mp4')],check=True)
    import shutil
    shutil.copy2(M3/'audio/outro.wav',ROOT/'audio/outro.wav');shutil.copy2(M3/'people/outro-synced.mp4',ROOT/'people/outro-synced.mp4')
    dump(ROOT/'audio/jobs.json',[{'label':'intro','seconds':round(offset,2),'frames':round(offset*25)},{'label':'outro','seconds':15.36,'frames':384}])
    dump(ROOT/'制作记录.json',{'version':'M4-demo','authorization':'先按照你建议下下一版来调整看看','source_version':'M3','intro_original_seconds':29.2,'intro_seconds':round(offset,2),'intro_source_ranges':cuts,'intro_edit':'删除两句重复铺垫，保留问候、问题、三项收获和进入正文；完整句间原速剪辑，同步裁切人物','models_downloaded':0,'models_generated':0,'voice':'Serena，复用原声','publishing_authorized':False,'status':'pending_demo_review'})
    print('开场已剪为',round(offset,2),'秒')
if __name__=='__main__':main()
