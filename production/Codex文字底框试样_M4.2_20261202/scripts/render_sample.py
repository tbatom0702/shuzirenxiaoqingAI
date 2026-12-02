"""只调整左侧文字底色与色值，复用M4原表演和原声，输出16.6秒节选。"""
import json,subprocess,importlib.util,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[1];M4=ROOT.parent/'Codex可读性试样_M4_20261202';M3=ROOT.parent/'Codex开场结尾试样_M3_20261202'
spec=importlib.util.spec_from_file_location('m4_engine',M4/'scripts/render_demo.py');e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
n=e.n;INK=e.INK;ACCENT='#964525';EXPLANATION='#354039';W,H,FPS=1920,1080,25
START,END=5.92,22.52
def dump(name,data):(ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def chip(im,box,opacity=1):
    x0,y0,x1,y1=box;pad=20;w=x1-x0;h=y1-y0
    patch=Image.new('RGBA',(w+2*pad,h+2*pad));shadow=Image.new('RGBA',patch.size)
    ImageDraw.Draw(shadow).rounded_rectangle((pad+1,pad+4,pad+w+1,pad+h+4),radius=12,fill=(22,30,27,34))
    patch.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    ImageDraw.Draw(patch).rounded_rectangle((pad,pad,pad+w,pad+h),radius=12,fill=(255,248,233,248))
    if opacity<1:patch.putalpha(patch.getchannel('A').point(lambda v:round(v*opacity)))
    im.alpha_composite(patch,(x0-pad,y0-pad))
def title(im,text,xy,size):
    # 只为字形加两像素浅描边与轻影，不遮盖整片书房。
    glyph=e.c.text_layer(text,size,True,INK);a=glyph.getchannel('A');outline=a.filter(ImageFilter.MaxFilter(5))
    patch=Image.new('RGBA',(glyph.width+12,glyph.height+12));edge=Image.new('RGBA',glyph.size,'#FFF9EC');edge.putalpha(outline)
    shadow=Image.new('RGBA',glyph.size,(20,27,23,0));shadow.putalpha(outline.filter(ImageFilter.GaussianBlur(2)).point(lambda v:round(v*.25)))
    patch.alpha_composite(shadow,(5,6));patch.alpha_composite(edge,(3,3));patch.alpha_composite(glyph,(3,3));im.alpha_composite(patch,(xy[0]-3,xy[1]-3))
def medium_title(im,t,label,opacity=1):
    if opacity<=0:return
    layer=Image.new('RGBA',(W,H))
    # 书房不加整片遮罩，只给具体文字设置贴合宽度的底框。
    if label=='intro':
        title(layer,'CODEX',(110,205),80);title(layer,'新手上手',(110,305),64)
        active=0 if t<10 else 1 if t<12 else 2
        for j,(num,text) in enumerate([('01','检查配置'),('02','说清需求'),('03','验收结果')]):
            u=e.ease((t-.8-j*.35)/.5);on=(active==j and t>=5.92)
            chip(layer,(100,436+j*90,384,520+j*90),u)
            n.txt(layer,num,(116,458+j*90),30,True,ACCENT,opacity=u);n.txt(layer,text,(180,450+j*90),44,True,ACCENT if on else INK,opacity=u)
            if on:ImageDraw.Draw(layer).line((183,511+j*90,355,511+j*90),fill=ACCENT,width=4)
    else:
        title(layer,'先跑通',(110,232),65);title(layer,'一个小任务',(110,326),65)
        width=round(e.c.font(36).getlength('说清目标  ·  检查结果'))+42
        chip(layer,(100,449,100+width,516))
        n.txt(layer,'说清目标  ·  检查结果',(116,464),36,False,EXPLANATION)
        u=e.ease((t-9.44)/.5)
        chip(layer,(100,606,100+round(e.c.font(42,True).getlength('下期想看什么？'))+42,675),u)
        chip(layer,(100,674,100+round(e.c.font(36,True).getlength('做网页 / 改现有项目'))+42,741),u)
        n.txt(layer,'下期想看什么？',(116,620),42,True,ACCENT,opacity=u);n.txt(layer,'做网页 / 改现有项目',(116,684),36,True,INK,opacity=u)
    if opacity<1:layer.putalpha(layer.getchannel('A').point(lambda v:round(v*opacity)))
    im.alpha_composite(layer)
def source_at(t,readers):
    if t<18.72:part='intro';path=M4/'people/intro-synced.mp4';local=t
    elif t<28.32:part='body';path=e.D2/'people/chapter-03-synced.mp4';local=t-18.72
    else:part='outro';path=M4/'people/outro-synced.mp4';local=t-28.32
    if part not in readers:readers[part]=cv2.VideoCapture(str(path));assert readers[part].isOpened()
    cap=readers[part];wanted=round(local*25)
    if round(cap.get(cv2.CAP_PROP_POS_FRAMES))!=wanted:cap.set(cv2.CAP_PROP_POS_FRAMES,wanted)
    ok,bgr=cap.read();assert ok,(part,wanted)
    return Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)),part,local
def main():
    tl=json.loads((M4/'timeline.json').read_text(encoding='utf-8'));readers={};silent=ROOT/'renders/sample-silent.mp4'
    original_title=e.medium_title;e.medium_title=medium_title
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','25','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','2',str(silent)]
    with (ROOT/'renders/render.err.log').open('w') as err:
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
        samples={round(x*25) for x in [5.92,6.12,9.56,10.32,12.4,14.76,16.8,17.92,18.12,18.32,18.52,18.72,20,22.48]};face_diff=[]
        for frame in range(round(START*25),round(END*25)):
            t=frame/25;src,part,local=source_at(t,readers)
            e.medium_title=original_title;before=e.frame(src,t,part,local,tl['intro'],tl['body'],tl['outro'],tl['segments'])
            e.medium_title=medium_title;after=e.frame(src,t,part,local,tl['intro'],tl['body'],tl['outro'],tl['segments'])
            if t<17.92:box=(705,18,1230,543)
            elif t>=18.72:box=(70,690,370,990)
            else:box=None
            if box:face_diff.append({'source_seconds':t,'max_channel_difference':int(np.abs(np.asarray(before.crop(box),dtype=np.int16)-np.asarray(after.crop(box),dtype=np.int16)).max())})
            if frame in samples:after.save(ROOT/'qa'/f'new-{frame:04d}.jpg',quality=95)
            if abs(t-9.56)<.001:
                before.resize((640,360)).save(ROOT/'qa/before-intro-640.jpg',quality=95);after.resize((640,360)).save(ROOT/'qa/after-intro-640.jpg',quality=95)
                comparison(before,after,'intro')
            proc.stdin.write(after.tobytes())
        proc.stdin.close();assert proc.wait()==0
    # 结尾只输出对照静帧，供检查灰色说明及橙色提问，不拼进16.6秒样品打断口播。
    src,part,local=source_at(39.52,readers)
    e.medium_title=original_title;before=e.frame(src,39.52,part,local,tl['intro'],tl['body'],tl['outro'],tl['segments'])
    e.medium_title=medium_title;after=e.frame(src,39.52,part,local,tl['intro'],tl['body'],tl['outro'],tl['segments'])
    comparison(before,after,'outro');after.resize((640,360)).save(ROOT/'qa/after-outro-640.jpg',quality=95)
    for cap in readers.values():cap.release()
    # 从M4截取同一段配音，准确剪辑后重编码AAC；不重新配音，不改变音量或语速。
    output=ROOT/'小青_Codex_M4.2_文字独立底框_16秒样品.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(silent),'-ss',str(START),'-i',str(M4/'小青_Codex_M4_可读性优化_demo.mp4'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(END-START),'-movflags','+faststart',str(output)],check=True)
    assert all(x['max_channel_difference']==0 for x in face_diff),'绘制文字时意外改变了非转场人物区域'
    dump('qa/avatar-preservation.json',{'method':'M4原渲染与新渲染的相同帧、相同源素材在编码前比较；排除缩放过渡','frames_compared':len(face_diff),'max_channel_difference':max(x['max_channel_difference'] for x in face_diff),'details':face_diff,'limit':'证明本轮文字图层没有重画人物；不证明原人物与定妆照完全一致。'})
    dump('制作记录.json',{'version':'M4.2-demo','authorization':'按建议的执行处理','source_video':str(M4/'小青_Codex_M4_可读性优化_demo.mp4'),'source_range':[START,END],'duration':round(END-START,2),'frames':round((END-START)*25),'size':[1920,1080],'fps':25,'changes':['移除左侧整片遮罩，恢复自然书房背景','三项收获和结尾说明各有贴合文字的米白圆角框、轻影','主标题深炭色配浅描边；当前重点深陶土橙','字号、位置、人物表演、口型和原声保持'],'models_generated':0,'models_downloaded':0,'mouth_repair_performed':False,'output':str(output),'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'status':'pending_review'})
    print(str(output),flush=True)
def comparison(before,after,label):
    board=Image.new('RGB',(1240,870),'#F5F1E8');d=ImageDraw.Draw(board)
    for j,(pic,labeltext) in enumerate([(before,'M4：原渐变底'),(after,'M4.2：独立文字底框')]):
        board.paste(pic.crop((50,150,670,970)),(j*620,50));d.text((j*620+25,10),labeltext,font=e.c.font(28,True),fill='#29302E')
    board.save(ROOT/'qa'/f'comparison-{label}.jpg',quality=96)
if __name__=='__main__':main()
