import json,hashlib,shutil,zipfile,csv
from pathlib import Path
import numpy as np
import soundfile as sf
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parent
E=ROOT/'final-evaluation'
plan=json.loads((ROOT/'run-plan.json').read_text(encoding='utf-8'))
report=json.loads((E/'evaluation.json').read_text(encoding='utf-8'))
sync=json.loads((ROOT/'sync-final-evaluation.json').read_text(encoding='utf-8'))
source_checks=[]
for ref in plan['prepared_images']:
    digest=hashlib.sha256(Path(ref['source']).read_bytes()).hexdigest()
    if digest!=ref['source_sha256']:raise RuntimeError('参考照片发生变化')
    source_checks.append({'source':ref['source'],'unchanged':True,'sha256':digest})
original,rate=sf.read(ROOT/'audio/serena-demo.wav',dtype='int16')
padded,rate2=sf.read(ROOT/'audio/serena-demo-padded.wav',dtype='int16')
if not(rate==rate2==24000 and np.array_equal(original,padded[:len(original)]) and np.all(padded[len(original):]==0)):
    raise RuntimeError('配音样本保留检查失败')
manual={
 'reviewed_final_frame_pages':list(range(1,12)),
 'reviewed_final_frames':244,
 'method':'逐页查看全部244帧对齐脸部与原照、四张表情参考的并排图，结合全景接触表、逐帧指标及SyncNet复测；不是逐像素相同认证。',
 'identity_acceptance':'未达到每帧原貌完全一致；作为对比样片交付，不作最终人物模板验收。',
 'observations':[
 '未见此前嘴眼独立贴片的双影、下巴黑缝或明显单帧崩脸。',
 '说话时嘴唇、脸颊和下巴有联动，眉眼有小幅变化；身体和手势也有运动。',
 '部分帧张嘴幅度较大，嘴角形状、眼神与脸颊饱满度仍偏离原照。',
 '皮肤仍偏平滑，原照细微纹理没有逐帧完整保留。',
 '三个参考窗口边界附近未观察到明显换脸式跳切；静态帧审阅不能排除播放时的细微抖动。',
 '闭眼候选为0.16至0.28秒，未发现长时间闭眼；不把这一项单独等同于表情自然。'
 ],
 'limits':'参考图本身为原照生成的表情变体，存在细微身份漂移；四图顺序参考不等于四图联合身份约束。'}
report['manual_visual_acceptance']=manual
(E/'evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'manual-review.json').write_text(json.dumps(manual,ensure_ascii=False,indent=2),encoding='utf-8')
dest=Path('C:/Users/chaow/Desktop/数字人小青/四图横屏样片_20261201')
if dest.exists():
    index=2
    while dest.with_name(dest.name+f'_{index}').exists():index+=1
    dest=dest.with_name(dest.name+f'_{index}')
dest.mkdir(parents=True)
video=dest/'01_四图参考横屏样片_9p76秒.mp4'
shutil.copy2(ROOT/'xiaoqing-four-reference-demo-synced.mp4',video)
stats=report['statistics'];ref=report['reference_ratios']['original_reference']
text=f'''四图参考横屏样片：生成与一致性自评

结论
样片已生成，可用于观看比较。没有达到“每一帧脸部细节、表情、长相都与原照完全一致”的严格要求，不能作为已通过原貌保真的成片交付。
全片仍有嘴角、眼神、脸颊细节变化与皮肤平滑；正常发音、眨眼也会改变静态外观，需要区分动作变化和身份漂移。

视频参数与实际路线
9.76秒，244帧，25fps，横屏1280×720，Serena中文配音。
WanGP/InfiniteTalk原生1280×720生成，实际人脸宽约{stats['face_width_pixels']['mean']:.1f}像素；不是将低分辨率成片放大充数。中景人脸像素仍有限，不能保留原照全部微小皮肤纹理。
实际使用自然闭口、小幅张口、闭口微笑、自然闭眼四张参考图；日志和模型预处理像素哈希核对一致。
四张图按滑动窗口依次参考，并保留前一窗口上下文；不是同时联合约束，更不是经过四图身份训练的模型。
采用与原skill相同的WanGP API，增加四图输入包装脚本；原perform.py保持不变。没有把单图脚本描述成原生四图脚本。
使用已有环境、已有模型，未安装依赖或下载模型。视频没有再次局部粘贴嘴眼、使用换脸修复器或人为二维身体变形。

逐帧评估范围
最终导出244帧全部解码、检出人脸并计算指标；全部11页面部接触表已查看。另查看全景接触表，比较构图、背景、头部、手势与画面边缘。
原生生成242帧；时间校准在开头增加2个相同起始帧，原有动作帧均保留。原始配音PCM样本完整保留，末尾补80毫秒静音；最终MP4音频为AAC编码。
所有输入照片哈希检查均未变化。原始定妆照始终为最高比较基准，没有用表情变体取代原照。

观察结果
1. 长相：没有看到明显单帧崩脸、嘴眼贴片双影或下巴黑缝。仍存在嘴角、眼神与脸颊饱满度偏差；部分张嘴帧口型幅度偏大。
2. 脸型：眼间距归一化后的下颌宽均值{stats['jaw_width_ratio']['mean']:.3f}，原照{ref['jaw_width_ratio']:.3f}。此代理指标不支持“全片系统性更胖”，但不排除部分帧脸颊观感偏圆；姿态和关键点误差也会影响数值。
3. 眼睛：归一化眼宽均值{stats['eye_width_ratio']['mean']:.3f}，原照{ref['eye_width_ratio']:.3f}，没有检测到整体眼睛被大幅放大的趋势；个别表情仍有外观变化。
4. 皮肤：细节仍偏平滑，不能宣称原照皮肤纹理逐帧保留。局部肤色变化同时受姿态、生成和编码影响，不能仅凭单项差值定位原因。
5. 表情：嘴唇、脸颊、下巴联动，眉眼有小幅动作，手势也有变化。闭眼候选约0.16—0.28秒；与闭眼图接近不代表整个表情已自然。
6. 连贯性：参考切换约在3.32、6.20、9.08秒，附近逐帧图未见明显换脸式跳切。没有进行独立人工全速视听播放验收，不能排除播放时的细微抖动、齿形闪烁或发音不匹配。
7. 音画同步：SyncNet估计偏移由-2帧校准至{sync['mean_offset_frames']:.0f}帧，置信分{sync['mean_confidence']:.3f}。这是自动同步评估，不代替逐音节人工听看，也不是身份质量认证。
8. 场景：横屏到腰部构图，保留书房背景，镜头固定，人物和手势完整；生成模型仍可能改动手指与衣物细节。

数值记录及限制
对原始定妆照的特征余弦均值{stats['identity_to_original']['mean']:.4f}，范围{stats['identity_to_original']['min']:.4f}—{stats['identity_to_original']['max']:.4f}。
对四张表情图取最大值的均值{stats['best_expression_identity']['mean']:.4f}；相邻帧特征余弦均值{stats['neighbor_identity']['mean']:.4f}。
这些数值不是“相似百分比”，没有经过本人物数据集校准的合格阈值。不能把分数较高、同步通过或文件完整等同于外观一致性通过。
五点对齐图只做位置、旋转和等比尺度对齐，不做瘦脸；对齐显示的256像素是比较视图，不是原生脸部分辨率。
本次同时调整了原生分辨率、输入准备和配音文字，因此不能把变化全部归功于四张照片。

后续建议
先以这版评估结果确定是否值得继续这条路线，不再叠加局部嘴眼贴片或逐帧强制瘦脸。若严格要求固定人物原貌，当前四图顺序参考机制仍不足，应先核验并小规模比较真正支持身份约束或人物专用训练的方案，再决定是否投入新环境。

随附文件
01：样片；02：评估报告；03：原照与代表帧对比；04：逐帧指标；05：评估曲线；06：全部11页逐帧对比和原始评估记录压缩包。
工程原始数据目录：{ROOT}
'''
(ROOT/'自评报告.txt').write_text(text,encoding='utf-8-sig')
(dest/'02_一致性自评报告.txt').write_text(text,encoding='utf-8-sig')
# 从最终评估对比图取六行，覆盖起始、过渡及末尾，不修饰脸部。
full=Image.open(E/'reference-frame-comparison.jpg')
count=full.height//280
indices=sorted(set([0,1,count//3,count//2,count-2,count-1]))
board=Image.new('RGB',(768,60+280*len(indices)),'#242424')
draw=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
draw.text((12,15),'原照 / 相近表情参考 / 最终视频帧：仅对齐位置与尺度',font=font,fill='white')
for j,i in enumerate(indices):board.paste(full.crop((0,i*280,768,(i+1)*280)),(0,60+j*280))
board.save(dest/'03_原照与代表帧对比.jpg',quality=96)
shutil.copy2(E/'frame-evaluation.csv',dest/'04_全部244帧指标.csv')
shutil.copy2(E/'evaluation-chart.png',dest/'05_评估曲线.png')
with zipfile.ZipFile(dest/'06_全部逐帧对比及评估记录.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for file in sorted((E/'evaluation-pages').glob('*.jpg')):archive.write(file,'逐帧对比/'+file.name)
    for name in ['evaluation.json','frame-evaluation.csv','scene-contact.jpg','reference-frame-comparison.jpg','evaluation-chart.png']:
        archive.write(E/name,name)
    for name in ['manual-review.json','sync-final-evaluation.json','sync-calibration.json','reference-consumption.json']:
        archive.write(ROOT/name,name)
    archive.writestr('参考照片未改动.json',json.dumps(source_checks,ensure_ascii=False,indent=2))
result={'delivery_directory':str(dest),'video':str(video),'report':str(dest/'02_一致性自评报告.txt'),'comparison':str(dest/'03_原照与代表帧对比.jpg'),
 'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'source_photos_unchanged':True,'original_audio_samples_preserved':True,
 'technical_checks':'PASSED','strict_identity_acceptance':'未通过逐帧完全一致要求','frames':244,'duration':9.76}
(ROOT/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=True))
