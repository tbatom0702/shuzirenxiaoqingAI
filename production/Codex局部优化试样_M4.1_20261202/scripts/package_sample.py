"""交付局部样品与候选评测，不替换整片、不标记用户已验收。"""
import json,shutil,hashlib,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex_M4.1_左侧文字优化样品_20261202')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    rec=read(ROOT/'制作记录.json');check=read(ROOT/'qa/technical-check.json');assert check['status']=='PASSED'
    DEST.mkdir(exist_ok=True,parents=True);source=Path(rec['output']);target=DEST/source.name
    if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==check['sha256'],'不覆盖不同交付样品'
    shutil.copy2(source,target);assert hashlib.sha256(target.read_bytes()).hexdigest()==check['sha256']
    for name in ['intro','outro']:shutil.copy2(ROOT/'qa'/f'comparison-{name}.jpg',DEST/('开场文字前后对照.jpg' if name=='intro' else '结尾文字前后对照.jpg'))
    qadir=DEST/'自检与嘴形复核';qadir.mkdir(exist_ok=True)
    for pattern in ['*.json','mouth-candidate-*.jpg','final-*.jpg']:
        for p in (ROOT/'qa').glob(pattern):shutil.copy2(p,qadir/p.name)
    shutil.copy2(ROOT/'制作记录.json',DEST/'制作记录.json')
    lines=['小青 Codex M4.1 局部优化样品与嘴形复核','日期：2026-12-02；状态：待用户验收。','',
      '一、本次交付','16.6秒，1920×1080，25fps。取M4原片5.92—22.52秒：三项收获、中景缩入左下角、正文第一句。',
      '左侧改成较稳定的米白底：0—560像素为235/255透明度，560—700像素柔和淡出。重点色#964525，说明色#354039。字号、文字位置及人物窗口大小沿用M4。',
      '结尾没有拼进本段，以独立静帧对照交付，用于检查说明和提问可读性。不是已经更新了整片。','',
      '二、实际视觉复核','查看了实际导出640×360画面、缩放转场密集抽样、开场与结尾同帧前后对照，以及五处嘴形候选各10帧。',
      '原书架横线与绿植对文字的干扰减弱，深橙重点词、灰色说明比M4更容易辨认；书房右侧和小青仍可见。抽样未见文字盖脸、人物拉伸或重复人像。',
      '左侧视觉会比M4更平、更浅，是以减少背景干扰换取可读性；是否保留这种强度仍待用户播放确认。','',
      '三、嘴形定位（以下为M4原片时间；括号为本样品时间）',
      '6.12秒（0.20秒）：眨眼伴张口，接近5.92秒的句间剪辑。画面中有头位变化，不能据此单独判定嘴部变形。',
      '10.32秒（4.40秒）：圆唇、收嘴连续，存在噘嘴观感。连续抽样未见突发轮廓塌陷；是否与具体发音匹配仍需逐音素试听，作为优先复核点，未认定必须重生成。',
      '14.76秒（8.84秒）：明确对应M4开场两段之间的剪辑点，头位和表情切换会让嘴部变化更明显。优先检查剪辑接法，不应直接把它当成嘴巴变形。',
      '30.60秒（不在样品内）：短时较大张口后收回，前后抽样呈连续变化。V1.0也存在较大张口，不凭大小单独认定异常。',
      '41.40秒（不在样品内）：结尾换句时的眨眼、圆唇及收嘴。未见冻结的嘴形；具体音画对应尚未逐音素核验。',
      '本轮没有修改口型，没有换脸或重画嘴唇，没有重新调用人物生成模型。候选抽样不等同于完整实时观看或音素级同步验证。','',
      '四、技术核验',
      '415帧完整解码，无黑帧，时长及画幅正确。',
      '395个非转场帧的脸部区域与M4同源渲染在编码前逐像素相同；证明文字图层未改变这些脸部像素，不代表原人物与照片完全相同。',
      f'样品配音与M4同段解码波形相关系数{check["audio_correlation_to_M4_cut"]:.6f}，响度差约{check["audio_gain_difference_dB"]:.3f}dB，属于AAC重新编码后的差异。未重新配音、变速或调整音量。',
      'M4源视频哈希未变化；未安装依赖或下载模型。','',
      '五、下一确认项','先确认左侧遮罩强度、深橙颜色及文字清楚程度。嘴形保留原版，优先针对4.40秒处试听，再决定是否处理局部；样品8.84秒的跳接属于剪辑问题。',
      '当前仅交付局部样品，未替换M4或D2整片，未定稿、未发布。',
      '工程目录：'+str(ROOT)]
    (DEST/'M4.1说明与嘴形定位反馈.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
    with zipfile.ZipFile(DEST/'M4.1源码与参数_本机复跑.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in (ROOT/'scripts').glob('*.py'):z.write(p,'scripts/'+p.name)
        z.write(ROOT/'制作记录.json','制作记录.json')
        z.writestr('复跑说明.txt','依赖本机M4原工程及其脚本、D1/D2/M3既有素材、Python环境。M4_开头文件为原脚本快照。不是独立安装包，不含模型或凭证。')
    receipt={'version':'M4.1-demo','video':str(target),'duration':16.6,'sha256':check['sha256'],'status':'pending_user_review','mouth_modified':False,'G4':'pending','publishing_authorized':False}
    for directory in [ROOT,DEST]:(directory/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
