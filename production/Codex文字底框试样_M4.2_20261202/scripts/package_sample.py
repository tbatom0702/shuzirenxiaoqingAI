"""打包独立文字底框试样、结尾静帧及参数，保留旧版。"""
import json,shutil,hashlib,zipfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];PREVIOUS=ROOT.parent/'Codex局部优化试样_M4.1_20261202'
DEST=Path('C:/Users/chaow/Desktop/数字人小青/Codex_M4.2_文字独立底框样品_20261202')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    rec=read(ROOT/'制作记录.json');check=read(ROOT/'qa/technical-check.json');assert check['status']=='PASSED'
    src=Path(rec['output']);assert hashlib.sha256(src.read_bytes()).hexdigest()==check['sha256']
    DEST.mkdir(parents=True,exist_ok=True);target=DEST/src.name
    if target.exists():assert hashlib.sha256(target.read_bytes()).hexdigest()==check['sha256'],'不覆盖不同交付文件'
    shutil.copy2(src,target);assert hashlib.sha256(target.read_bytes()).hexdigest()==check['sha256']
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',28)
    for section,label in [('intro','开场文字前后对照'),('outro','结尾文字前后对照')]:
        old=Image.open(PREVIOUS/'qa'/f'comparison-{section}.jpg').crop((620,50,1240,870))
        new=Image.open(ROOT/'qa'/f'comparison-{section}.jpg').crop((620,50,1240,870))
        board=Image.new('RGB',(1240,870),'#F5F1E8');board.paste(old,(0,50));board.paste(new,(620,50));d=ImageDraw.Draw(board)
        d.text((20,10),'M4.1：整片米白底',font=font,fill='#29302E');d.text((640,10),'M4.2：独立文字底框',font=font,fill='#29302E');board.save(DEST/(label+'.jpg'),quality=96)
    shutil.copy2(ROOT/'qa/after-outro-640.jpg',DEST/'结尾整体效果.jpg')
    shutil.copy2(ROOT/'制作记录.json',DEST/'制作记录.json')
    checks=DEST/'自检记录';checks.mkdir(exist_ok=True)
    for name in ['technical-check.json','avatar-preservation.json']:shutil.copy2(ROOT/'qa'/name,checks/name)
    text='''小青 Codex M4.2｜文字独立底框试样
日期：2026-12-02；状态：待用户验收。

时长16.6秒，1920×1080，25fps；取M4原片5.92—22.52秒。
已撤掉左侧整片米白遮罩及原渐变底，让书房自然显示。
三项收获分别使用贴合文字宽度的米白圆角框，轻微阴影；当前重点为深陶土橙及短线。
主标题为深炭色字，配两像素浅色描边和轻影；没有给主标题铺大面积底板。
结尾说明、提问与选项也使用局部底框。本段视频未包含结尾，结尾以效果图交付，不代表已更新整片。
字体、文字锚点、人物尺寸、口型、Serena声音和0.8秒转场沿用。

样式参数：底框RGBA(255,248,233,248)，圆角12像素；阴影RGBA(22,30,27,34)、模糊5像素；重点色#964525、说明色#354039。
图形和文字随原有时序一起淡入淡出；不对人脸做美化、变形或重生成。

自检：415帧完整解码，无黑帧；395个非转场帧与同源原渲染在编码前脸部像素完全相同。
音频截自M4并重编码AAC，没有重新配音、变速或调整音量。与同段原音轨波形相关系数约0.999923。
没有下载模型或安装依赖；M4源文件未改变。
人工复核了640×360布局图和开场、结尾前后对照；不宣称已完整实时观看或逐字试听。
原有嘴形细节、皮肤柔化等沿用M4，未在本轮修复；脸部像素保留不代表与定妆照完全一致。

当前只交付样品，等待确认独立底框、标题描边与颜色。未替换整片、未定稿、未发布。
'''
    (DEST/'M4.2样品说明.txt').write_text(text,encoding='utf-8-sig')
    with zipfile.ZipFile(DEST/'M4.2源码与参数_本机复跑.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in (ROOT/'scripts').glob('*.py'):z.write(p,'scripts/'+p.name)
        z.write(ROOT/'制作记录.json','制作记录.json');z.writestr('复跑说明.txt','依赖本机既有M4工程、D1/D2素材及Python环境；不是独立安装包，不含模型。')
    receipt={'version':'M4.2-demo','video':str(target),'sha256':check['sha256'],'duration':16.6,'status':'pending_user_review','mouth_modified':False,'publishing_authorized':False}
    for folder in [ROOT,DEST]:(folder/'交付记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
