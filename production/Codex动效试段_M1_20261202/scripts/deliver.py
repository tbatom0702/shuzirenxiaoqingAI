import json,shutil,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex动效试段_M1_20261202')
record=json.loads((ROOT/'制作记录.json').read_text(encoding='utf-8'))
qa=json.loads((ROOT/'qa/检查结果.json').read_text(encoding='utf-8'))
assert qa['status']=='PASSED'
DEST.mkdir(parents=True,exist_ok=True)
video=Path(record['video']);target=DEST/video.name
if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==qa['sha256'],'不覆盖不同版本'
shutil.copy2(video,target)
assert hashlib.sha256(target.read_bytes()).hexdigest()==qa['sha256']
for name in ['制作记录.json','qa/检查结果.json','scripts/render_motion.py','scripts/check_motion.py']:
    src=ROOT/name;shutil.copy2(src,DEST/src.name)
for p in (ROOT/'qa').glob('contact-*.jpg'):shutil.copy2(p,DEST/p.name)
text='''小青 Codex入门｜动效试段 M1
日期：2026-12-02
时长：26.76秒；1920×1080；25fps；H.264 / AAC。

本轮要验收什么
1. 文字逐字/逐项出现，位移、淡入及轻微弹性收停。
2. 逻辑节点按旁白顺序展开，曲线逐段绘出，当前步骤高亮。
3. 中央偏右内容区域保留空白，不采用整屏不透明底板。
4. 同一书房的右侧空景裁切后模糊、压暗，避免背景出现放大人影。
5. 小青为左下角300像素圆形动态口播，字幕避开人物。

素材说明
采用D1现有开场13.64秒和收尾13.12秒，人物与各自对应的Serena声音同序拼接。
没有循环播放头像、没有为节省时间重复口型、没有新增人脸生成。
没有安装环境、没有下载模型、没有付费调用。
这一试段是“开场概览＋收尾步骤”的动效示范，并不是完整教程连续截取。
原有D1成片不覆盖。

自检
669帧全部可解码，无全黑帧；669帧圆形人物均与对应源帧做像素对照。
像素对照只证明圆形合成沿用原人物视频，不能证明原人物与定妆照完全一致。
主内容区域约49%的相邻帧存在明显变化，排除了仅将静态图解重新导出的情况；该数字不代表动效审美评分。
查看了20个设计检查画面，修复长句标点单独成行和模糊背景放大人影问题。
原有小青片段的皮肤柔化、嘴角与原照差异仍保留，本轮未做美颜、换脸或脸部修饰。
字幕使用配音单元时间，不是逐字强制对齐；未完成独立逐字试听。

下一步
等待你确认动效节奏、文字形式、模糊程度和圆形小窗大小，再扩展到整片。
本试段不代表G3整片初稿通过，也不代表G4定稿通过；不发布。

本机工程：D:/数字人AI/V2.0制作/Codex动效试段_M1_20261202
配套脚本依赖本机已有素材和Python环境，不是独立安装包。
'''
(DEST/'试段说明与验收.txt').write_text(text,encoding='utf-8-sig')
receipt={'version':'M1','date':'2026-12-02','delivery_video':str(target),'sha256':qa['sha256'],'status':'awaiting_motion_style_review','G3':'pending','G4':'pending','publishing_authorized':False}
(ROOT/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
(DEST/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
statepath=Path('D:/数字人AI/V2.0规划/参考视频拆解_20261201/02_确认节点与当前状态.json')
state=json.loads(statepath.read_text(encoding='utf-8-sig'));state['motion_trial']=receipt
statepath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=True))
