"""只交付已完成自检的D1；G3、G4始终留给用户确认。"""
import json, shutil, hashlib, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = Path('C:/Users/chaow/Desktop/数字人小青/Codex入门_V2.0-D1_初稿_20261201')
STATE = Path('D:/数字人AI/V2.0规划/参考视频拆解_20261201/02_确认节点与当前状态.json')

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    qa = read(ROOT/'qa/final-technical.json')
    manual = read(ROOT/'qa/manual-review.json')
    assert qa['technical_checks'] == 'PASSED'
    assert manual['review_completed'] is True
    assert manual['final_contact_pages_reviewed'] == 6
    people = read(ROOT/'qa/people-evaluation.json')
    sync = read(ROOT/'qa/people-sync-summary.json')
    timeline = read(ROOT/'timeline.json')
    assert sum(p['manual_review_pages'] for p in people) == manual['face_pages_reviewed']
    original = Path('C:/Users/chaow/Desktop/数字人小青/小青_书房口播_V1.0_定稿归档_20261201/01_定稿视频/小青_书房口播_V1.0_横屏_Serena_9p76秒.mp4')
    assert hashlib.sha256(original.read_bytes()).hexdigest() == 'cc2b4e52727cf2b684a172b1f81aa37e3a7218cdbf9e22672f23dbb62f0ec158'
    video = Path(qa['video'])
    assert hashlib.sha256(video.read_bytes()).hexdigest() == qa['sha256']
    DEST.mkdir(parents=True, exist_ok=True)
    settings=read(ROOT/'people/opening-settings.json')
    recipe=['小青 Codex入门 V2.0-D1｜本轮提示词与制作参数','日期：2026-12-01；D1初稿，等待G3确认。','',
        '1. 配音：Qwen3-TTS-12Hz-1.7B-CustomVoice，本地已有模型，Serena，seed=7。',
        '配音指令：自然亲切的中文口播，语速自然，吐字清楚，按语意停顿，情绪平稳。',
        '正文：已确认R2，51个分句单元；单元后补0.12秒停顿，章节按25fps取整。','',
        '2. 视频：WanGP / InfiniteTalk，四张参考图按窗口依次使用；后续窗口复用第四图。',
        '参考顺序：闭口自然 → 小幅张口 → 闭口微笑 → 轻眨眼。',
        '正向提示词：',settings['prompt'],'','反向提示词：',settings['negative_prompt'],'',
        '关键参数：1280×720、25fps；seed=2026；4步；guidance=1；audio_guidance=1。',
        '滑动窗口81帧，重叠9帧，末尾丢弃0帧；video_prompt_type=KI。',
        'Lightx2v LoRA：'+str(settings['activated_loras'])+'，强度='+str(settings['loras_multipliers'])+'。',
        'attention=sage2，profile=5。按实际章节音频生成，随后截取为固定帧数。','',
        '3. 后期：SyncNet只评估时间同步；可信小偏移才平移视频时间，不修改人脸几何。',
        '原生720p放大到1920×1080合成；ASS中文字幕；H.264 yuv420p，AAC 48kHz 192kbps。',
        '全片旁白响度目标-16LUFS、真峰值目标-1.5dBTP；实测见自检记录/final-loudness.json。',
        '没有背景音乐，没有局部眼嘴贴片、换脸、脸型几何修饰。',
        '本机复跑工程：'+str(ROOT),'参数是可复现依据，但同seed仍不承诺逐像素一致，身份约束也不保证每帧完全像原照。']
    (DEST/'提示词与参数_D1.txt').write_text('\n'.join(recipe),encoding='utf-8-sig')
    for source, name in [(video,video.name),(ROOT/'subtitles.srt','中文字幕.srt'),(ROOT/'03_完整口播文案_R2.txt','已确认口播_R2_正文不变.txt')]:
        target = DEST/name
        if target.exists() and hashlib.sha256(target.read_bytes()).digest() != hashlib.sha256(source.read_bytes()).digest():
            raise FileExistsError('已有不同版本，不覆盖：'+str(target))
        shutil.copy2(source,target)
    with zipfile.ZipFile(DEST/'待办清单_示例源码.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted((ROOT/'demo').iterdir()):
            if p.is_file():z.write(p,'待办清单/'+p.name)
    with zipfile.ZipFile(DEST/'制作参数与脚本_本机复跑.zip','w',zipfile.ZIP_DEFLATED) as z:
        for folder in ['scripts']:
            for p in sorted((ROOT/folder).glob('*.py')):z.write(p,folder+'/'+p.name)
        for name in ['voice-plan.json','segments.json','timeline.json','subtitles.ass','06_制作分镜与执行范围_P1.json','开工确认记录.json']:
            z.write(ROOT/name,name)
        for name in ['opening-settings.json','closing-settings.json','reference-consumption.json','generation-report.json']:
            z.write(ROOT/'people'/name,'people/'+name)
        sources=Path('D:/数字人AI/V2.0规划/Codex入门_20261201/G1_已确认_R2')
        for name in ['04_文案与来源_R2.json','02_官方调研与配置清单_R2.txt','确认记录.json']:
            z.write(sources/name,'G1_已确认_R2/'+name)
        z.writestr('复跑说明.txt','这是本机工程的参数与脚本快照，包含绝对路径，依赖已有本地环境、模型、图片和中间素材；不是可在其他电脑直接运行的独立安装包。不含模型、凭证、私人桌面截图。')
    evidence = DEST/'自检记录'; evidence.mkdir(exist_ok=True)
    for name in ['final-technical.json','audio-and-cards.json','demo-e2e.json','people-sync-summary.json','people-evaluation.json','manual-review.json','final-loudness.json']:
        p = ROOT/'qa'/name
        if p.exists():shutil.copy2(p,evidence/name)
    for p in sorted((ROOT/'qa').glob('final-page-*.jpg')):shutil.copy2(p,evidence/p.name)
    for name in ['opening','closing']:
        folder=evidence/name;folder.mkdir(exist_ok=True)
        for p in (ROOT/'qa'/name).iterdir():
            if p.suffix in ['.jpg','.csv','.json']:shutil.copy2(p,folder/p.name)
    lines = [
        '小青的AI实用课｜Codex入门｜V2.0-D1 初稿自评',
        '归档日期：2026-12-01。状态：等待G3初稿确认，尚非定稿。',
        '',
        '一、交付结果',
        f'视频：{video.name}；总长246.28秒（4分06.28秒），1920×1080，25fps，H.264/AAC。',
        'Serena中文配音，无背景音乐。R2正文未改写，按51个配音单元制作；配音未为凑时长变速。',
        '开场13.64秒与收尾13.12秒为小青新生成书房口播，中间为图解、实际项目目录画面和待办操作录屏。',
        '人物原生1280×720，再合成1080p；不是原生1080p人物生成。',
        '',
        '二、已经验证',
        f'完整解码{qa["frames_decoded"]}帧；分辨率、帧率、时长及起始时间符合要求，无全黑帧。',
        '待办页面已实际验证添加、完成、删除与刷新保存，详见demo-e2e.json。',
        '51个配音输入与已确认正文一致；波形未见空音频或削波。输入核验不能证明每个字都读对。',
        '逐帧人脸指标、对齐缩略图与原照对照记录，见自检记录/opening、closing；不是只检查几个关键帧。',
    ]
    for p in people:
        s=p['statistics']
        lines.append(f'{p["clip"]}：检测到{p["detected"]}/{p["frames"]}帧人脸，原生脸宽均值{s["face_width_native_pixels"]["mean"]:.1f}像素，原照特征余弦范围{s["original_cosine"]["min"]:.3f}—{s["original_cosine"]["max"]:.3f}。')
    lines += ['特征余弦是模型比较值，不是“相似百分比”，也不能证明皮肤纹理、脸型每帧完全一致。']
    for s in sync:
        a=s['after']
        lines.append(f'{s["clip"]}口型：校准前偏移{s["before_offset"]}帧，视频时间调整{s["applied_video_offset_frames"]}帧，校准后均值偏移{a["mean_offset_frames"]:.2f}帧、置信度{a["mean_confidence"]:.2f}，经验检查通过={a["automatic_sync_gate_pass"]}。')
    lines += ['', '三、人工视觉复核结论'] + manual['findings']
    lines += [
        '', '四、与P1素材计划的差额及验收限制',
        '官方下载页在内置浏览器与Chrome均返回403。入口、账号、模型与权限主要使用有标注的官方资料图解；没有完成P1计划的完整客户端控件连续操作录屏。这是初稿素材缺口，不能视为完全完成P1素材计划。',
        '演示网页与操作录屏是真实制作和操作；任务提示词卡是输入示例，不是伪造的聊天回放。',
        '录屏有裁切、截取与末帧停留，配合讲解展示，不是逐句一一同步的连续教学录屏。',
        '字幕按真实配音单元及字宽近似分配时间，尚未做逐字强制对齐。',
        '未完成独立人工全片逐字试听；Codex、API、AGENTS.md、Skills、MCP等读音和句内字幕时序，需在G3重点试听。',
        '生成模型仍会改变皮肤细节、嘴角和脸颊；无法保证每帧都与定妆照完全一致。',
        '参考抖音仅完成可访问画面与主要章节结构分析，未取得完整本地参考片，不能宣称逐镜头、逐秒复刻。',
        '', '五、可复用流程',
        'G1素材/正文确认 → G2开工确认 → Serena分句配音 → 按实际音长排分镜 → 四图轮换生成开场/收尾 → 真实示例操作与图解 → 口型检查及小幅时间校准 → 合成字幕与响度处理 → 技术与人物复核 → G3初稿确认 → 修改 → G4定稿确认。',
        '本轮复用现有Qwen3-TTS、WanGP/InfiniteTalk、SyncNet、InsightFace及本地模型；未新增安装或下载模型。',
        '四图按生成滑动窗口依次使用，并非四图同时联合训练身份模型。没有采用局部眼嘴贴片、换脸或脸部几何瘦脸。',
        '本轮是这条课程的可复跑制作脚本；尚不是对任意素材自动选题、拆片、制作、验收的通用生产系统。',
        f'制作工程：{ROOT}',
        '提示词、参数与执行脚本保存在工程/scripts/generate_people.py、voice-plan.json及06_制作分镜与执行范围_P1.json；批准状态以开工确认记录和确认节点状态文件为准。',
        '文案文件头、P1计划内的待确认字段是原始候选快照，已由G1/G2确认记录覆盖，不代表仍未开工。',
        '', '六、下一确认节点',
        '请G3验收内容准确性、Serena语速与英文名词发音、小青脸型/表情、录屏可学性及是否接受图解替代素材。当前G3/G4均未确认，不发布。',
    ]
    (DEST/'初稿自评与验收说明.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
    (DEST/'制作时间线.json').write_text(json.dumps(timeline,ensure_ascii=False,indent=2),encoding='utf-8')
    receipt={'version':'V2.0-D1','date':'2026-12-01','video':str(DEST/video.name),'sha256':qa['sha256'],'production':str(ROOT),'G1':'confirmed_R2','G2':'confirmed_P1','G3':'pending','G4':'pending','publishing_authorized':False,'known_material_gap':True}
    (DEST/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    state=read(STATE);state['status']='awaiting_G3_D1';state['draft_delivery']=receipt
    STATE.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'delivery-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))

if __name__=='__main__':main()
