"""准备本轮试样文案、素材索引及独立工程。"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
intro=['大家好，我是小青。','第一次用 Codex，不知道从哪里开始？','这期我们从基础配置讲到实际任务，带你走完一次完整流程。','看完之后，你会知道基础配置该检查什么、任务需求怎么说清楚，以及它完成之后该怎么检查结果。','我们还会用一个小任务，把这些步骤实际串起来，让你看完就能跟着动手。','现在，我们先从基础配置开始。']
outro=['先完成一个小任务，再逐步增加难度。','把目标说清楚，把结果检查好，你就迈出了使用 Codex 的第一步。','下期你们想看我讲解什么内容呢？评论区留言。','我是小青，我们下期见。']
plan=[{'name':f'{label}-{i:02d}','section':label,'text':s} for label,lines in [('intro',intro),('outro',outro)] for i,s in enumerate(lines,1)]
(ROOT/'voice-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'样品制作记录.json').write_text(json.dumps({'version':'M3','user_authorization':'先按上面建议的，更新一版样品demo看看','scope':'只制作中景开场、暖米白格纸正文节选、中景结尾样品，不替换D2整片，不发布','intro':''.join(intro),'outro':''.join(outro),'voice':'Serena','body_source':'D1已确认R2第三章首两句，D2同步后头肩视频','background':{'base':'#F5F1E8','grid':'#E5DFD3','spacing':48,'text':'#29302E','accent':'#B65932'},'models_downloaded':0,'G3':'pending_demo_review','G4':'pending'},ensure_ascii=False,indent=2),encoding='utf-8')
print(ROOT)
