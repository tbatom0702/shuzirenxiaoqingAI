"""打包可读性优化试样，保留M3和D2原件。"""
import json,shutil,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex_M4_可读性优化样品_20261202')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    check=read(ROOT/'qa/final-check.json');manual=read(ROOT/'qa/manual-review.json');timeline=read(ROOT/'timeline.json')
    assert check['technical_status']=='PASSED' and manual['review_completed']
    src=Path(check['video']);digest=hashlib.sha256(src.read_bytes()).hexdigest();assert digest==check['sha256']
    DEST.mkdir(exist_ok=True,parents=True);out=DEST/src.name
    if out.exists():assert hashlib.sha256(out.read_bytes()).hexdigest()==digest,'拒绝覆盖不同样品'
    shutil.copy2(src,out);assert hashlib.sha256(out.read_bytes()).hexdigest()==digest
    for name in ['中文字幕.srt','timeline.json','制作记录.json']:shutil.copy2(ROOT/name,DEST/name)
    checks=DEST/'自检记录';checks.mkdir(exist_ok=True)
    for pattern in ['final-*.json','final-*.jpg','final-*.csv','manual-review.json','audio-levels.json','audience-*.jpg']:
        for p in (ROOT/'qa').glob(pattern):shutil.copy2(p,checks/p.name)
    lines=['小青 Codex M4｜可读性优化样品','日期：2026-12-02；状态：待用户验收，不替换D2整片，不发布。',
        f'实际时长{check["duration"]:.2f}秒，1920×1080，25fps。','',
        '本次调整：',
        '1. 开场由29.20秒剪到18.72秒，删除重复说明流程的两句，保留问候、入门问题、三项收获及正文引导。音频和已同步人物按同一源时间范围裁切，不变速。',
        '2. 三项收获改成“检查配置／说清需求／验收结果”，字号30→44，当前重点使用陶土橙和下划线。',
        '3. 字幕36→48像素，合并短碎句，最多两行；人物下方仅显示“小青”。',
        '4. 正文分别放大实际目录截图中的路径和文件名，移除原先大片无效空白和重复侧边小便签。',
        '5. 人物转场1.20→0.80秒，正文物件延后展开，减少与移动人物争夺注意力。',
        '6. 保留暖米白细格纸、陶土橙重点色、Serena原声、左下300像素圆窗。副说明文字加深。结尾增加“做网页／改现有项目”两个画面选项，口播原句保持。','',
        '时间线：','0—17.92秒：中景开场；17.92—18.72秒：缩入左下角；18.72—28.32秒：正文节选；28.32—29.12秒：恢复中景；至43.68秒：结尾。','',
        '复用与检查：','复用M3已同步开场、结尾和D2正文人物，复用Serena原始WAV；没有调用生成模型、没有安装依赖或下载模型。',
        '开场剪辑源范围：0—5.92、10.36—19.20、25.24—29.20秒。剪辑位于完整句间，没有剪掉句内文字。',
        'M3人物源口型已检查，本轮未重新跑SyncNet，音视频按相同时间点剪辑。最终合成检查范围见下。',
        f'自动检查：{check["frames"]}帧完整解码，无黑帧；人脸检测{check["face_detected"]}/{check["frames"]}帧。',
        '人工复核：']+manual['findings']+['',
        '限制：人物皮肤柔化、嘴角与原照差异沿用M3；720p源画面合成为1080p，不增加原生人脸信息。特征分数不是相似百分比。',
        '字幕为标点及字数近似时序，没有逐字强制对齐；未完成独立全片逐字试听。',
        '本轮是样品，正文只有9.6秒节选；等待用户确认后，再决定是否按该标准扩整片。',
        '工程目录：'+str(ROOT)]
    (DEST/'M4样品说明与自评.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
    with zipfile.ZipFile(DEST/'M4源码与剪辑参数_本机复跑.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in (ROOT/'scripts').glob('*.py'):z.write(p,'scripts/'+p.name)
        z.write(ROOT/'制作记录.json','制作记录.json');z.write(ROOT/'audio/segments.json','audio/segments.json')
        z.writestr('复跑说明.txt','依赖本机既有M3、D1、D2素材及Python环境，不是独立安装包，不含模型或凭证。')
    receipt={'version':'M4-demo','video':str(out),'sha256':digest,'status':'pending_user_review','G4':'pending','publishing_authorized':False}
    for directory in [ROOT,DEST]:(directory/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
