"""交付D2初稿及本机复跑快照，保留人工确认节点。"""
import json,hashlib,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D1=ROOT.parent/'Codex入门_D1_20261201'
DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex入门_V2.0-D2_动画完整版_20261202')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    qa=read(ROOT/'qa/final-technical.json');manual=read(ROOT/'qa/manual-review.json');faces=read(ROOT/'qa/face-evaluation.json');sync=read(ROOT/'qa/sync-summary.json')
    assert qa['status']=='PASSED' and manual['review_completed'] and len(faces)==9 and len(sync)==7
    assert all(x['after']['automatic_sync_gate_pass'] for x in sync)
    source=Path(qa['video']);assert hashlib.sha256(source.read_bytes()).hexdigest()==qa['sha256']
    DEST.mkdir(parents=True,exist_ok=True);target=DEST/source.name
    if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==qa['sha256'],'不覆盖不同交付文件'
    shutil.copy2(source,target);assert hashlib.sha256(target.read_bytes()).hexdigest()==qa['sha256']
    for file,name in [(D1/'subtitles.srt','中文字幕.srt'),(D1/'03_完整口播文案_R2.txt','已确认口播_R2.txt'),(D1/'timeline.json','制作时间线.json'),(ROOT/'制作授权记录.json','制作授权记录.json')]:shutil.copy2(file,DEST/name)
    checks=DEST/'自检记录';checks.mkdir(exist_ok=True)
    for name in ['final-technical.json','face-evaluation.json','sync-summary.json','manual-review.json']:
        shutil.copy2(ROOT/'qa'/name,checks/name)
    for p in (ROOT/'qa').glob('final-page-*.jpg'):shutil.copy2(p,checks/p.name)
    for chapter in range(1,10):
        sub=checks/f'faces-{chapter:02d}';sub.mkdir(exist_ok=True)
        for p in (ROOT/'qa'/f'faces-{chapter:02d}').iterdir():shutil.copy2(p,sub/p.name)
    with zipfile.ZipFile(DEST/'D2制作脚本与参数_本机复跑.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in (ROOT/'scripts').glob('*.py'):z.write(p,'scripts/'+p.name)
        for p in (ROOT/'people').glob('*-settings.json'):z.write(p,'people/'+p.name)
        for name in ['reference-consumption.json','generation-report.json']:z.write(ROOT/'people'/name,'people/'+name)
        z.write(ROOT/'制作授权记录.json','制作授权记录.json')
        z.write(D1/'voice-plan.json','D1_voice-plan.json')
        z.writestr('复跑说明.txt','脚本依赖本机已有模型、环境和D1素材及绝对路径，不是独立安装包。不含模型、凭证或私人桌面截图。')
    lines=['小青的AI实用课｜Codex入门｜V2.0-D2动画完整版 初稿','日期：2026-12-02；状态：等待G3整片初稿确认，G4定稿待确认。','',
        '一、交付','时长4分06.28秒，1920×1080，25fps，H.264/AAC。九个章节均使用M2动画风格。',
        'R2口播正文不变；最终AAC音轨与D1逐包哈希一致，未重新配音、变速或改响度。Serena，无背景音乐。',
        '全程左下角300像素圆形口播；同一模糊书房背景。开场和收尾复用已校准的D1人物，中段按每章原音频补生成口型。没有循环开场冒充中段。','',
        '二、动画方式','项目与配置：文件夹展开、实际目录局部放大及框选；任务：输入展开与要点笔记；规则：文档并排说明；验收：既有真实操作片段与逐项勾选；排错：问题提示和复现步骤；收尾：要求与结果的擦除对照。',
        '同一章内首次展开后保留画面，只切换重点，避免每句反复弹出。纸纹、夹层、折角、金属夹和阴影由本机代码绘制。','',
        '三、技术检查',f'完整解码{qa["frames"]}帧，无全黑帧；音视频时长、起点和规格符合要求。',
        f'最终圆形小窗全部{qa["avatar_frames_compared"]}帧对照对应校准后人物源；该检查证明合成来源正确，不证明人脸与定妆照完全一致。']
    for x in sync:lines.append(f'第{x["chapter"]}章口型：校准后偏移{x["after"]["mean_offset_frames"]:.2f}帧，置信度{x["after"]["mean_confidence"]:.2f}，项目同步经验线通过。')
    lines+=['','四、人物与画面复核']+manual['findings']
    for f in faces:lines.append(f'第{f["chapter"]}章源人物：检测{f["detected"]}/{f["frames"]}帧；原始基准特征余弦范围{f["statistics"]["original_cosine"]["min"]:.3f}—{f["statistics"]["original_cosine"]["max"]:.3f}。特征余弦不是相似百分比。')
    lines+=['','五、环境与参数','全部复用已有Qwen3-TTS、WanGP/InfiniteTalk、Lightx2v、SyncNet及InsightFace；没有新增安装或下载模型。',
        '中段为原生512×512头肩视频，采用现有四图的同位置裁切参考，4步、seed2026、窗口81/重叠9、sage2。首章profile5，后续profile3.5；完整设置见归档JSON。',
        '512×512是画面尺寸，不是人脸像素宽；参考图裁切放大不增加原始照片信息。开场与收尾为原有720p画面的头肩裁切。',
        '原始横版参考图按窗口依次使用四张表情，后续沿用第四张；不是四图联合训练身份。','',
        '六、仍需验收的限制','登录、模型、权限等部分仍有明确标注的图解，尚非完整客户端点击操作实录。项目目录与待办素材为实际画面。',
        '未完成独立全片逐字试听，Codex、API、Skills、MCP等读音和句内字幕时序仍需试听。字幕沿用分句时序，未做逐字强制对齐。',
        '生成的人物仍可能有皮肤柔化、脸颊和嘴角细节差异，不能承诺每帧与定妆照完全相同。',
        '口型同步经验线不等于身份或表情自然度认证。自动闭眼候选会受眯眼与检测误差影响，需结合复核图判断。',
        '本轮是这条课程的制作工程，不是对任意素材自动生产的通用系统。','',
        '七、下一节点','请验收全片节奏、圆形人物自然度、动画与讲解关系、素材跟做性、字幕和配音。当前仍是D2初稿；你确认后再进入后续修改或定稿确认，不发布。',f'制作工程：{ROOT}']
    (DEST/'D2自评与验收说明.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
    receipt={'version':'V2.0-D2','delivery_video':str(target),'sha256':qa['sha256'],'M2_style':'confirmed','G3':'pending_D2_review','G4':'pending','publishing_authorized':False}
    for folder in [ROOT,DEST]:(folder/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    statepath=Path('D:/数字人AI/V2.0规划/参考视频拆解_20261201/02_确认节点与当前状态.json');state=read(statepath);state['status']='awaiting_G3_D2';state['D2_delivery']=receipt;state['motion_trial']['status']='confirmed_for_full_extension';statepath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
