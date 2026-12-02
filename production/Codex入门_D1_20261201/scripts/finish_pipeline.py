"""等待本轮人物生成结束后继续检查与合成，不跨越G3确认。"""
import json,time,subprocess,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PYTHON='D:/Hermes Project/数字人AI视频工作流/.venv/Scripts/python.exe'
def run(name):
    (ROOT/'pipeline-status.json').write_text(json.dumps({'phase':name,'status':'running','G3':'pending'},ensure_ascii=False,indent=2),encoding='utf-8')
    with (ROOT/(name+'.log')).open('w',encoding='utf-8') as out,(ROOT/(name+'.err.log')).open('w',encoding='utf-8') as err:
        subprocess.run([PYTHON,'-I',str(ROOT/'scripts'/(name+'.py'))],stdout=out,stderr=err,check=True)
def main():
    deadline=time.time()+5400
    while True:
        p=ROOT/'people/generation-report.json'
        if p.exists():
            report=json.loads(p.read_text(encoding='utf-8'))
            if len(report)==2 and all(Path(r['output']).exists() for r in report):break
        if time.time()>deadline:raise TimeoutError('人物生成等待超时，保留已完成内容')
        time.sleep(5)
    time.sleep(15)
    run('calibrate_people')
    # 两项均为已有素材的CPU工作，可顺序执行以减小内存占用。
    run('evaluate_people')
    run('compose_final')
    run('qa_final')
    (ROOT/'pipeline-status.json').write_text(json.dumps({'phase':'manual_review','status':'awaiting_agent_visual_review','G3':'pending','G4':'pending','publishing_authorized':False},ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    try:main()
    except Exception:
        (ROOT/'pipeline-failure.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
