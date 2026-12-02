import json,hashlib,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROD=Path('D:/数字人AI/V2.0制作/Codex入门_D1_20261201')
PROD.mkdir(parents=True,exist_ok=True)
for folder in ['audio','people','assets','demo','renders','qa','scripts','evidence']:(PROD/folder).mkdir(exist_ok=True)
data=json.loads((ROOT/'G1_已确认_R2/04_文案与来源_R2.json').read_text(encoding='utf-8'))
voice=[];segments=[]
for chapter,record in enumerate(data['script'],1):
    # 保留已确认的完整文字，仅按语义标点切成短配音单元。
    sentences=re.findall(r'[^。！？；]+[。！？；]?|[。！？；]',record['spoken'])
    for sentence in sentences:
        if not sentence.strip():continue
        name=f'c{chapter:02d}-s{len(segments)+1:03d}'
        voice.append({'name':name,'text':sentence})
        segments.append({'name':name,'chapter':chapter,'chapter_title':record['section'],'text':sentence})
    assert ''.join(v['text'] for v in voice if v['name'].startswith(f'c{chapter:02d}-'))==record['spoken']
(PROD/'voice-plan.json').write_text(json.dumps(voice,ensure_ascii=False,indent=2),encoding='utf-8')
(PROD/'segments.json').write_text(json.dumps(segments,ensure_ascii=False,indent=2),encoding='utf-8')
for name in ['06_制作分镜与执行范围_P1.json','03_完整口播文案_R2.txt']:shutil.copy2(ROOT/name,PROD/name)
approval={'gate':'G2','status':'confirmed','user_statement':'确认按 P1 开始制作','date':'2026-12-01','scope':'按P1制作至V2.0-D1初稿，含示例项目、录制、配音、人物片段、字幕图解及检查','G3':'pending','G4':'pending','publishing_authorized':False}
(PROD/'开工确认记录.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8')
statuspath=ROOT.parent/'参考视频拆解_20261201/02_确认节点与当前状态.json'
status=json.loads(statuspath.read_text(encoding='utf-8-sig'));status.update(status='production_D1_in_progress',generation_authorized=True,production_directory=str(PROD))
for gate in status['gates']:
    if gate['id']=='G2':gate.update(status='confirmed',version='P1',user_statement=approval['user_statement'])
statuspath.write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding='utf-8-sig')
print(json.dumps({'directory':str(PROD),'voice_units':len(voice)},ensure_ascii=True))
