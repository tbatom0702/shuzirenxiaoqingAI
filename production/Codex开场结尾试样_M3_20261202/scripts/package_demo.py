"""将已复核的M3样品及说明交付桌面，不修改D2整片。"""
import json,shutil,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex_M3_中景与格纸样品_20261202')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    qa=read(ROOT/'qa/final-check.json');manual=read(ROOT/'qa/manual-review.json');record=read(ROOT/'样品制作记录.json');sync=read(ROOT/'qa/sync-summary.json')
    assert qa['technical_status']=='PASSED' and manual['review_completed']
    assert len(sync)==2 and all(x['after']['automatic_sync_gate_pass'] for x in sync)
    src=Path(qa['video']);digest=hashlib.sha256(src.read_bytes()).hexdigest();assert digest==qa['sha256']
    DEST.mkdir(exist_ok=True,parents=True);target=DEST/src.name
    if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==digest,'拒绝覆盖不同样品'
    shutil.copy2(src,target);assert hashlib.sha256(target.read_bytes()).hexdigest()==digest
    for filename in ['中文字幕.srt','样品制作记录.json','timeline.json','voice-plan.json']:shutil.copy2(ROOT/filename,DEST/filename)
    qadir=DEST/'自检记录';qadir.mkdir(exist_ok=True)
    for pattern in ['final-*.json','final-*.jpg','final-*.csv','sync-summary.json','audio-levels.json','manual-review.json']:
        for p in (ROOT/'qa').glob(pattern):shutil.copy2(p,qadir/p.name)
    notes=['小青 Codex M3：中景开场 / 暖米白格纸正文 / 中景结尾','状态：样品待用户验收；不代表整片确认或定稿。','日期：2026-12-02','',
        f'实际时长：{qa["duration"]:.2f}秒；1920×1080，25fps。',
        '00:00—00:28：V1.0书房中景构图，新开场与三项学习收获。',
        '00:28—00:29.20：同一个人物画面裁切、缩小并移到左下角，暖米白格纸和物件淡入。',
        '00:29.20—00:38.80：正文仅取“选择项目目录”的9.6秒节选，展示文件夹展开、实际目录画面放大及标注。不是完整课程。',
        '00:38.80—00:40：人物圆窗逐渐扩回中景，正文退场，恢复清晰书房。',
        '00:40—00:54.16：新结尾与评论区提问。','',
        '开场：'+record['intro'],'结尾：'+record['outro'],'',
        '人物与配音：开场、结尾按新增Serena音轨重新生成原生1280×720中景表演，合成画布为1080p；不是把原有圆窗放大。正文口型及原音轨来自D2/D1现有素材。',
        '长段参考顺序：闭口、说话、微笑、闭口，后续窗口沿用睁眼闭口图，避免长期停在闭眼参考；复用V1.0照片，没有新生成定妆照。',
        '图形：底色#F5F1E8、48像素格线#E5DFD3、文字#29302E、重点#B65932；左下角圆形直径300像素。',
        '声音：原速Serena，句末只补静音；开场与结尾整段固定增益匹配原正文响度，未变速变调，不加背景音乐。',
        '环境：复用本地Qwen3-TTS、WanGP/InfiniteTalk、Lightx2v、SyncNet、InsightFace；未安装新包、未下载模型。','',
        '自动检查：'+str(qa['frames'])+'帧完整解码，无全黑帧；人脸检测'+str(qa['face_detected'])+'/'+str(qa['frames'])+'，漏检帧'+str(qa['face_missing'])+'。',
        '人工复核：']+manual['findings']+['',
        '限制：原生中景720p放到1080p画布不等于新增原生人脸细节；模型生成仍可能改变皮肤纹理、嘴角和脸颊。特征余弦不是相似百分比，不能承诺每帧与照片完全一致。',
        '字幕句内采用标点及字数近似分配，没有强制逐字对齐；未完成独立全文音频转写或逐字人工试听。',
        '当前等待确认：开场信息量、中景构图、格纸色彩、缩小和恢复的速度、结尾互动。只确认本样品后再决定是否扩展整片。',
        '工程目录：'+str(ROOT)]
    (DEST/'M3样品说明与自评.txt').write_text('\n'.join(notes),encoding='utf-8-sig')
    with zipfile.ZipFile(DEST/'M3样品源码与参数_本机复跑.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in (ROOT/'scripts').glob('*.py'):z.write(p,'scripts/'+p.name)
        for p in (ROOT/'people').glob('*settings.json'):z.write(p,'people/'+p.name)
        for p in (ROOT/'inputs').glob('*.json'):z.write(p,'inputs/'+p.name)
        z.write(ROOT/'people/reference-consumption.json','people/reference-consumption.json')
        z.writestr('复跑说明.txt','依赖本机已有环境、模型及D1/D2/V1.0素材，不是独立安装包；不包含模型或凭证。')
    out={'version':'M3-demo','video':str(target),'sha256':digest,'status':'pending_demo_review','G4':'pending','publishing_authorized':False}
    for p in [ROOT,DEST]:(p/'交付记录.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'pipeline-status.json').write_text(json.dumps({'phase':'delivered_demo','status':'pending_user_review','delivery':str(DEST)},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(out,ensure_ascii=True))
if __name__=='__main__':main()
