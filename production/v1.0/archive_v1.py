"""冻结已获用户确认的阶段样片、素材及制作证据，不重新生成视频。"""
import hashlib,html,json,shutil,zipfile
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
BASE=Path('C:/Users/chaow/Desktop/数字人小青')
OUT=BASE/'小青_书房口播_V1.0_定稿归档_20261201'
if OUT.exists():raise SystemExit('归档目录已存在，禁止覆盖')
OUT.mkdir()
for folder in ['01_定稿视频','02_原照与四张表情参考','03_实际横屏输入','04_配音','05_提示词与参数','06_评估记录','07_脚本快照']:(OUT/folder).mkdir()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
plan=read(ROOT/'run-plan.json');settings=read(ROOT/'task-settings.json');result=read(ROOT/'result.json')
title='小青·书房口播 V1.0'
video=OUT/'01_定稿视频/小青_书房口播_V1.0_横屏_Serena_9p76秒.mp4'
shutil.copy2(result['video'],video)
if hashlib.sha256(video.read_bytes()).hexdigest()!=result['video_sha256']:raise RuntimeError('定稿副本与用户确认的样片不一致')
for ref in plan['prepared_images']:
    src=Path(ref['source'])
    if hashlib.sha256(src.read_bytes()).hexdigest()!=ref['source_sha256']:raise RuntimeError('参考照片变化')
    shutil.copy2(src,OUT/'02_原照与四张表情参考'/src.name)
    prep=Path(ref['prepared']);shutil.copy2(prep,OUT/'03_实际横屏输入'/prep.name)
for p in (ROOT/'audio').glob('*.wav'):shutil.copy2(p,OUT/'04_配音'/p.name)
for name in ['task-settings.json','run-plan.json','voice-plan.json','reference-consumption.json','generation-report.json','sync-calibration.json']:
    shutil.copy2(ROOT/name,OUT/'05_提示词与参数'/name)
expression=Path('D:/数字人AI/定妆照标准/小青表情标准_初稿_20261130')
for name in ['提示词与使用说明.txt','generation-manifest.json','逐张核对.json']:
    if (expression/name).exists():shutil.copy2(expression/name,OUT/'05_提示词与参数'/('表情图_'+name))
for name in ['自评报告.txt','manual-review.json','sync-final-evaluation.json']:
    shutil.copy2(ROOT/name,OUT/'06_评估记录'/name)
for name in ['evaluation.json','frame-evaluation.csv','evaluation-chart.png','scene-contact.jpg','reference-frame-comparison.jpg']:
    shutil.copy2(ROOT/'final-evaluation'/name,OUT/'06_评估记录'/name)
shutil.copytree(ROOT/'final-evaluation/evaluation-pages',OUT/'06_评估记录/全部244帧对比')
for name in ['prepare.py','run_multi.py','calibrate_sync.py','evaluate.py','evaluate_sync.py']:
    shutil.copy2(ROOT/name,OUT/'07_脚本快照'/name)
skill=Path('D:/数字人AI/skill-review/acheng-video-studio/scripts')
for name in ['voice.py','perform.py']:shutil.copy2(skill/name,OUT/'07_脚本快照'/('原skill_'+name))
voice_standard='自然亲切的中文口播，语速自然，吐字清楚，按语意停顿，情绪平稳。'
prompts=f'''小青·书房口播 V1.0｜提示词定稿

一、视频正向提示词（本版实际输入原文）
{settings['prompt']}

中文含义：同一位女性在温馨居家书房自然讲解；保留原有偏纤细的脸颊、自然下颌和下巴、眼睛大小及嘴宽；口型与下巴动作适度，眉眼脸颊轻微联动；短暂自然眨眼后睁开；小幅头肩运动和少量放松手势；到腰部的中景，头部和双手完整，固定镜头，稳定柔光，连续动作，不切镜。
中文仅用于理解，历史实际提交的是上面的英文。

二、视频负向提示词（本版实际输入原文）
{settings['negative_prompt']}

中文含义：避免换人、身份漂移、脸变圆、眼嘴放大、夸张表情、长时间闭眼、突然脸部变形、推拉镜头、移动镜头、切镜、突变与皮肤闪烁。

三、配音正文（本版实际使用）
{read(ROOT/'voice-plan.json')[0]['text']}

四、配音固定标准
模型：已有Qwen3-TTS-12Hz-1.7B-CustomVoice；speaker=Serena；language=Chinese；seed=7。
后续配音统一使用的风格指令：{voice_standard}
记录边界：本次配音的历史完整命令及--instruct逐字文本未单独留存。上述指令是根据已记录风格方向在本次归档中固定的后续标准，不冒充已核实的历史原文。已生成的Serena WAV原样保存，重用它即可保留本版声音，无需重新合成。
Qwen-TTS只负责文字转配音，不接收视频的负向提示词。

五、四张表情图的原始制作提示词
完整原文另见同目录“表情图_提示词与使用说明.txt”。四张图此前均分别由原照编辑生成，没有图生图逐张串联。
这一步已经完成，后续复用这四张归档照片，不必每条视频重新生成表情图。

六、使用边界
提示词提供方向，不能保证逐帧原貌锁定。参考照片、模型、实际脸部分辨率、动作幅度、参数与评估缺一不可。
新文案只替换配音正文，先保持人像、四图顺序、Serena及视频参数不变。文案变长时须重新核验窗口与参考分配，不能把四图无限轮播或盲目套用。
'''
(OUT/'05_提示词与参数/完整提示词定稿.txt').write_text(prompts,encoding='utf-8-sig')
params={
 '版本':title,'确认依据':'2026-12-01 用户确认“这一版样片还可以，先把这一版定稿”',
 '阶段状态':'用户确认的阶段制作基线；保留已知细节偏差；不等于逐帧原貌完全一致认证',
 '视频':{'时长秒':9.76,'帧数':244,'帧率':25,'分辨率':'1280x720','横纵比':'16:9','编码':'H.264 / yuv420p / AAC','角色':'小青','音色':'Serena'},
 '视频实际设置':settings,
 '声音设置':{'模型':'Qwen3-TTS-12Hz-1.7B-CustomVoice','speaker':'Serena','language':'Chinese','seed':7,'历史完整风格指令':'未单独留存，不能核实逐字原文','后续固定风格指令':voice_standard,'原始音频秒':9.68,'采样率':24000},
 '运行环境':{'WanGP提交':'f1fcb1e169d86abfcefe6aeb72cd670c25090456','视频Python':plan['python'],'配音及评估Python':'D:/Hermes Project/数字人AI视频工作流/.venv/Scripts/python.exe','attention':'sage2','profile':5,'本轮新增模型下载':0,'模型权重':'保留在原本地目录，归档包不复制大模型'},
 '参考顺序':plan['reference_labels'],'参考模式':plan['reference_usage'],
 '生成时长区别':'任务请求9.84秒用于时长余量；按完整9.68秒配音整理为242帧，再为同步加入开头2帧和末尾80ms静音，最终9.76秒244帧。',
 '模型组成':['Wan图生视频主模型','InfiniteTalk单人音频驱动权重','Wan VAE','UMT5文本编码器','CLIP视觉编码器','Wav2Vec音频编码器','Lightx2v 4步LoRA','Qwen3-TTS CustomVoice','评估：InsightFace、S3FD及SyncNet'],
 '原始工程目录':str(ROOT),'原始视频SHA256':result['video_sha256']}
(OUT/'05_提示词与参数/版本锁定.json').write_text(json.dumps(params,ensure_ascii=False,indent=2),encoding='utf-8')
sop=f'''小青数字人口播 V1.0：阶段定稿与制作流程
定稿名称：{title}
日期：2026-12-01
归档编号：XQ-STUDY-V1.0-20261201

1. 本次定稿范围
用户已确认本版可作为阶段基线。冻结的是同一份9.76秒横屏视频及其素材、声音、提示词、参数和评估记录，归档过程没有重新生成、修脸或改配音。
后续默认沿用小青长相、书房场景、到腰部中景、16:9、Serena音色及克制自然动作。新版本另起V1.1/V1.2，保留V1.0，不覆盖。
已知偏差同时归档：皮肤偏平滑，部分张嘴幅度较大，嘴角、眼神和脸颊细节仍会变化。用户阶段确认不等于技术上达成每帧完全一致。

2. 生成流程（实际执行顺序）
① 原照与表情标准：以原始定妆照为最高长相基准，准备自然闭口、小幅张口、闭口微笑、自然闭眼四张照片。现有四图直接复用。
② 横屏准备：原图裁取0,0至1122,1240范围，等比缩放到623×688，顶部留32像素，居中放入1280×720。人物蒙版仅用于输入图轮廓合成；沿用现有书房横屏背景并清除背景旧人物，避免背景台灯和书本重复。五官没有单独重画、拉伸或局部贴片。
③ Serena配音：Qwen3-TTS读取中文文案并合成Serena音频，本版完整音频9.68秒，24kHz单声道PCM16。配音文字见提示词定稿文件；复用归档WAV即可保留本版音色与语气。
④ 视频生成：直接通过脚本调用WanGP/InfiniteTalk API，输入完整音频和四张横屏图。无需启动ComfyUI。原skill的perform.py固定单图，因此本版使用四图包装脚本run_multi.py，原perform.py未改。
⑤ 四图参考：按自然闭口→小幅张口→闭口微笑→自然闭眼顺序，分别在滑动窗口使用；KI保留上下文并平滑衔接。实际取图通过日志及像素哈希核实。它不是四图联合训练，也不是每个音节按照片切换。
⑥ 参数：原生1280×720，25fps；81帧窗口，9帧重叠，末尾丢弃0帧；4步Lightx2v LoRA、权重1；guidance/audio guidance均1；seed=2026；attention=sage2，profile=5。英文正负向提示词与JSON均完整保留。
⑦ 整理与同步：从生成结果整理242帧与完整配音。SyncNet估计偏移-2帧后，只在视频起始加入2个相同起始帧，在音频末尾增加80ms静音；未改变动作速度、音高或声音正文，最终244帧9.76秒。复测估计偏移0帧。80ms是本条视频的测量结果，后续不得机械套用。
⑧ 评估：检查编码、时长、完整解码、输入哈希；检测并比较全部244帧的人脸、比例、肤色纹理及邻帧变化；人工查看全部11页人脸对比与全景接触表；用SyncNet检查同步。评估数值不是“相似百分比”。此前未进行独立人工全速视听播放验收，此项保留为限制。
⑨ 定稿：用户确认后复制固定成片，保存照片、WAV、完整提示词、参数、脚本快照、逐帧报告与校验清单；不改变已确认的视频内容。

3. 最小输入清单
固定资产：原始定妆照、四张表情图、五张已准备的横屏图（含仅用于评估的原照横屏版）、本地已有模型及独立Python环境。
每条新视频：一段经确认的口播文案。可沿用Serena及视频提示词，重新生成配音后以音频真实长度确定视频长度，并重新做同步和身份评估。
本包保存了可直接复用的实际横屏输入，后续无需重复抠图、生成表情照片或下载模型。

4. 哪些提示词需要保存
A. 视频正向：人物身份比例、自然表情和动作、固定中景构图、稳定光线。
B. 视频负向：换脸、脸变圆、眼嘴放大、夸张表情、突变与闪烁。
C. 配音正文：真正说出的文字。
D. 配音风格标准：Serena自然亲切中文口播。本次归档已明确历史原文缺失处与后续固定文本，避免伪造历史。
E. 四张表情图的制作提示词：已完整附存，今后更换表情标准时才需要重新调用图像编辑。
完整内容见05_提示词与参数/完整提示词定稿.txt，不依赖对话记忆。

5. 复用操作说明
最稳妥的原样复用：直接复制01中的定稿MP4，不重新生成；同一个seed也不能保证跨设备、库版本和算子逐像素重现。
新文案制作：复制到新的工程目录→复用03中的四张参考→制作新Serena配音→更新任务的音频及输出路径→运行四图生成→检查同步→逐帧评估→人工确认→另立版本。
07中的脚本是历史代码快照，不是一键安装包。它们仍引用原工程绝对路径、run-plan.json和已有模型；run_multi.py禁止覆盖已有目标，prepare.py会写准备文件，不要直接在定稿目录执行。新工程需先更新路径，脚本快照并不构成独立可搬迁运行环境。
原始工程保留：{ROOT}
WanGP目录：{plan['repo']}
视频环境：{plan['python']}
配音环境：D:/Hermes Project/数字人AI视频工作流/.venv/Scripts/python.exe
Qwen模型：D:/Hermes Project/数字人AI视频工作流/models/Qwen3-TTS-12Hz-1.7B-CustomVoice
本轮没有重新安装或下载模型；大模型不放进归档包，现有环境不可随意删除或升级。

6. 本次交付目录
01 定稿视频；02 原照和四张表情参考；03 实际横屏输入；04 原始及补静音WAV；05 全套提示词、参数与取图证据；06 逐帧评估与对比图；07 脚本快照。
校验清单记录每个文件的相对路径、大小与SHA256，供以后确认素材是否被改动。

7. 后续版本规则
V1.0：本次已确认的10秒书房口播基线。
V1.1：在同一人物、场景、音色、模型路线下，修复明确问题，独立保存并与V1.0比较。
V2.0：更换人物标准、场景、音色或主要驱动路线时另立大版本。
每轮尽量只改一个关键因素，保留旧版；不得把“文件生成成功”写成“长相完全一致”，不得为追求静态相似再叠加失真的嘴眼局部贴片。
'''
(OUT/'00_阶段定稿与制作流程.txt').write_text(sop,encoding='utf-8-sig')
sections=sop.split('\n\n')
body=''.join('<p>'+html.escape(s).replace('\n','<br>')+'</p>' for s in sections)
page='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+title+'｜阶段定稿档案</title><style>body{max-width:960px;margin:42px auto;padding:0 24px;font:16px/1.85 "Microsoft YaHei",sans-serif;color:#252932;background:#f6f4ef}article{padding:36px;background:white;border-radius:12px}h1{font-size:28px}p{margin:22px 0}video{width:100%;background:#111}a{color:#275d8d}@media print{body{margin:0;background:white}article{padding:0}video{display:none}}</style><article><h1>'+title+' · 阶段定稿档案</h1><video controls src="01_定稿视频/'+video.name+'"></video><p><a href="05_提示词与参数/完整提示词定稿.txt">完整提示词</a> · <a href="06_评估记录/自评报告.txt">一致性自评报告</a></p>'+body+'</article></html>'
(OUT/'00_打开阅读_阶段定稿档案.html').write_text(page,encoding='utf-8')
manifest={'title':title,'archive_id':'XQ-STUDY-V1.0-20261201','status':'用户确认的阶段基线','video_sha256':result['video_sha256'],'files':[]}
for p in sorted(OUT.rglob('*')):
    if p.is_file():manifest['files'].append({'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(OUT/'文件校验清单_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
archive=OUT.with_name(OUT.name+'.zip')
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():z.write(p,OUT.name+'/'+p.relative_to(OUT).as_posix())
with zipfile.ZipFile(archive) as z:
    bad=z.testzip()
    if bad:raise RuntimeError('压缩包完整性错误：'+bad)
    for f in manifest['files']:
        data=z.read(OUT.name+'/'+f['path'])
        if hashlib.sha256(data).hexdigest()!=f['sha256']:raise RuntimeError('压缩包文件哈希不匹配')
receipt={'archive_directory':str(OUT),'zip':str(archive),'files':len(manifest['files'])+1,'zip_bytes':archive.stat().st_size,'video':str(video),'byte_identical_to_approved_video':True,'zip_integrity':'PASSED','manifest_hashes':'PASSED'}
(ROOT/'archive-v1-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False))
