"""独立交付M2，不覆盖M1，不跨越整片初稿及定稿确认。"""
import json,hashlib,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex动效试段_M2_20261202')
qa=json.loads((ROOT/'qa/检查结果.json').read_text(encoding='utf-8'))
record=json.loads((ROOT/'制作记录.json').read_text(encoding='utf-8'))
assert qa['status']=='PASSED'
old=ROOT.parent/'Codex动效试段_M1_20261202/小青_Codex动效试段_M1_26秒.mp4'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='5632552816b30be9f489444536476a56514b352f4b14654d002d8a5eb446296c'
DEST.mkdir(parents=True,exist_ok=True)
src=Path(record['video']);target=DEST/src.name
if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==qa['sha256'],'不覆盖不同交付版本'
shutil.copy2(src,target)
assert hashlib.sha256(target.read_bytes()).hexdigest()==qa['sha256']
for name in ['制作记录.json','qa/检查结果.json','scripts/render_base.py','scripts/narrative.py','scripts/check_motion.py']:
    p=ROOT/name;shutil.copy2(p,DEST/p.name)
for p in (ROOT/'qa').glob('contact-*.jpg'):shutil.copy2(p,DEST/p.name)
review='''小青 Codex入门｜M2 动画叙事试段
交付日期：2026-12-02
规格：26.76秒，1920×1080，25fps，H.264 / AAC。

本轮变化
1. 文件夹与内页展开，承载配置、任务、验收的总览。
2. 实际项目目录画面逐步放大，框选随图片内部缩放移动。
3. 输入区域扩大，任务正文逐行输入；侧边便签保留任务要点。
4. 实际待办页面与纸质检查清单并排，勾选逐项完成。
5. 结尾把要求与结果并排展示，在同一页面窗口内擦除揭示添加前后状态。
6. 使用固定纸纹、折角、文件夹夹层、金属夹与阴影表现材质，没有增加无意义的连续弹跳。

保持项
背景图片和Serena原音已与M1做SHA256核对，完全相同。
圆形小青仍为300像素，位置(70,690)，源裁切(470,12,820,362)。
人物源视频同序复用，无循环、变速、冻结或新增生成；没有下载模型或安装环境。
M1及D1旧版均保留。

自检与限制
全部669帧可解码，无全黑帧；逐帧人物合成来源检查通过。
查看20个设计检查画面，修复了框选不跟随缩放和结尾便签遮挡页面的问题。
逐帧合成核验只说明没有误换/误排人物源帧，不证明人物源视频每帧与定妆照完全一致。
原有皮肤柔化、发音与句内字幕时序限制仍在；未完成独立逐字试听或整片实时观看。
项目目录及待办页面来自实际素材；模型、权限、环境的侧边文字是设置提示图解，不是实际客户端控件录屏。
页面状态变化及清单勾选是为讲解编排的动画，不是新增一轮功能测试录屏；功能验证沿用D1实际检查记录。
试段沿用D1开场与收尾的对应配音，展示动画风格；不是完整教程连续截取，也不是整片已改完。

待验收
请重点看界面推进是否自然、输入和勾选是否清楚、物件材质和并排对照是否比M1丰富。
本次只交付M2试段，等待风格验收；G3整片初稿与G4定稿均未代你确认，不发布。

制作工程：D:/数字人AI/V2.0制作/Codex动效试段_M2_20261202
配套脚本依赖本机已有环境及D1素材，不是独立安装包。
'''
(DEST/'M2变更与自检说明.txt').write_text(review,encoding='utf-8-sig')
(ROOT/'M2变更与自检说明.txt').write_text(review,encoding='utf-8-sig')
receipt={'version':'M2','date':'2026-12-02','delivery_video':str(target),'sha256':qa['sha256'],'status':'awaiting_motion_style_review','G3':'pending','G4':'pending','publishing_authorized':False,'window_and_background':'preserved_from_M1'}
for folder in [ROOT,DEST]:(folder/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
statepath=Path('D:/数字人AI/V2.0规划/参考视频拆解_20261201/02_确认节点与当前状态.json')
state=json.loads(statepath.read_text(encoding='utf-8-sig'))
previous=state.get('motion_trial')
if previous and previous.get('version')!='M2':state.setdefault('motion_trial_history',[]).append(previous)
state['motion_trial']=receipt
statepath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=True))
