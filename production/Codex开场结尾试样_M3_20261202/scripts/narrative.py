"""围绕项目、任务与验收对象编排镜头，不使用卡片队列。"""
import importlib.util,json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('render_base',ROOT/'scripts/render_base.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
INK='#263d40';PAPER='#fff6df';AMBER='#bf8849';TEAL='#497b79';PALE='#e9d6a9';WHITE='#fffdf9'
ASSETS=c.BASE/'assets'

def p(t,a,b):return c.ease((t-a)/(b-a))
def lerp(a,b,q):return a+(b-a)*q
def txt(im,text,xy,size=36,bold=False,color=INK,opacity=1,center=False):c.label(im,text,xy,size,bold,color,opacity=opacity,center=center)

@lru_cache(80)
def paper(w,h,color=PAPER,seed=2):
    # 固定噪声随物件移动，表现纸纤维而非视频闪烁。
    color=tuple(int(color[i:i+2],16) for i in (1,3,5))
    noise=np.random.default_rng(seed).normal(0,.9,(h,w,1))
    light=np.linspace(3,-3,w)[None,:,None]
    a=np.clip(np.array(color)[None,None,:]+noise+light,0,255).astype('uint8')
    im=Image.fromarray(a).convert('RGBA');mask=Image.new('L',(w,h));ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1),radius=18,fill=255);im.putalpha(mask)
    return im

def mount(im,asset,xy,width=None,angle=0,opacity=1,shadow=True):
    if opacity<=0:return
    if width is not None:
        h=round(asset.height*width/asset.width);asset=asset.resize((max(1,round(width)),max(1,h)),Image.Resampling.BICUBIC)
    if angle:asset=asset.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    x,y=map(round,xy)
    if shadow:
        shade=Image.new('RGBA',(asset.width+70,asset.height+70));alpha=Image.new('L',shade.size);alpha.paste(asset.getchannel('A'),(35,43));alpha=alpha.filter(ImageFilter.GaussianBlur(12)).point(lambda v:round(v*.26*opacity));shade.putalpha(alpha);im.alpha_composite(shade,(x-35,y-27))
    if opacity<.999:asset=asset.copy();asset.putalpha(asset.getchannel('A').point(lambda v:round(v*opacity)))
    im.alpha_composite(asset,(x,y))

@lru_cache(20)
def folder_back():
    im=Image.new('RGBA',(620,420));d=ImageDraw.Draw(im)
    d.rounded_rectangle((18,10,270,120),radius=24,fill='#b79561')
    d.rounded_rectangle((8,70,610,409),radius=25,fill='#aa824d')
    d.line((25,85,590,85),fill='#d7bc8c',width=3)
    return im

@lru_cache(20)
def folder_front():
    im=Image.new('RGBA',(620,290));sheet=paper(602,266,'#c4a16d',7);im.alpha_composite(sheet,(8,12));d=ImageDraw.Draw(im)
    d.line((25,22,591,22),fill='#e6d4ad',width=3)
    d.rounded_rectangle((46,74,390,183),radius=8,fill='#f4e8c9')
    txt(im,'Codex 练习',(65,97),44,True)
    txt(im,'PROJECT / 第一次任务',(49,211),19,False,'#594d3d')
    d.ellipse((555,217,575,237),fill='#bd8c50',outline='#f0d9ad',width=2)
    return im

@lru_cache(20)
def note(title='任务说明',body='做一个待办清单网页',width=440):
    im=paper(width,350,'#f4deb0',6).copy();d=ImageDraw.Draw(im)
    d.polygon([(width-53,0),(width,0),(width,53)],fill='#ddbf86');d.line((width-53,0,width-53,52,width,53),fill='#c6a56d',width=2)
    d.rectangle((width//2-58,1,width//2+58,28),fill=(235,220,178,190))
    txt(im,title,(32,44),30,True)
    for y in range(125,325,55):d.line((30,y,width-30,y),fill='#d8c397',width=1)
    txt(im,body,(32,106),28,True)
    txt(im,'添加 / 完成 / 删除',(32,162),25)
    txt(im,'刷新后仍保留',(32,217),25)
    txt(im,'不使用外部服务',(32,272),25)
    return im

@lru_cache(20)
def clipboard_base():
    im=Image.new('RGBA',(470,490));d=ImageDraw.Draw(im)
    d.rounded_rectangle((5,14,462,480),radius=24,fill='#896441');d.rounded_rectangle((10,12,456,472),radius=23,fill='#bb9365')
    im.alpha_composite(paper(422,425,'#fff8e8',9),(23,39))
    d.rounded_rectangle((139,0,329,70),radius=15,fill='#817f75',outline='#c9c6b8',width=3)
    d.rounded_rectangle((172,9,296,31),radius=10,fill='#b5b4a8');d.ellipse((226,14,241,29),fill='#777b73')
    txt(im,'验收清单',(53,89),34,True)
    for j,text in enumerate(['可以添加任务','可以勾选完成','删除后不恢复','刷新后仍保留']):
        y=174+j*65;d.rounded_rectangle((53,y,80,y+27),radius=5,outline='#9aab9d',width=2);txt(im,text,(98,y-1),26)
        d.line((52,y+48,411,y+48),fill='#e1ddcd',width=1)
    return im

def checklist(progress):
    im=clipboard_base().copy();d=ImageDraw.Draw(im)
    for j in range(4):
        q=c.clamp(progress-j)
        if q:
            y=174+j*65;d.rounded_rectangle((53,y,80,y+27),radius=5,fill=TEAL)
            points=[(58,y+13),(65,y+20),(77,y+5)];distance=q*2
            if distance<=1:pts=[points[0],(lerp(58,65,distance),lerp(y+13,y+20,distance))]
            else:pts=[points[0],points[1],(lerp(65,77,distance-1),lerp(y+20,y+5,distance-1))]
            d.line(pts,fill=WHITE,width=4,joint='curve')
    return im

def window_frame(title,w=1000,h=520):
    im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,w-1,h-1),radius=22,fill=WHITE,outline='#d5d7ce',width=2)
    d.rounded_rectangle((0,0,w-1,57),radius=22,fill='#edf0eb');d.rectangle((1,31,w-2,57),fill='#edf0eb')
    for x,col in [(25,'#d7917e'),(46,'#dbc57b'),(67,'#8bb09d')]:d.ellipse((x,21,x+11,32),fill=col)
    txt(im,title,(105,15),23,True)
    return im

@lru_cache(1)
def files_image():return Image.open(ASSETS/'project-folder.png').convert('RGB')

def file_window(zoom=0):
    im=window_frame('项目文件夹 · 实际画面',1000,510)
    src=files_image()
    box=tuple(round(lerp(a,b,zoom)) for a,b in zip((165,102,1430,330),(170,107,1010,315)))
    patch=ImageOps.fit(src.crop(box),(952,356),Image.Resampling.LANCZOS,centering=(0,.35))
    im.paste(patch,(24,80));d=ImageDraw.Draw(im)
    if zoom>.5:
        q=c.ease((zoom-.5)/.5)
        # 框选随图片内部缩放坐标移动，避免横线穿过文件名。
        scale=max(952/(box[2]-box[0]),356/(box[3]-box[1]));crop_y=((box[3]-box[1])*scale-356)*.35
        row_top=80+(181-box[1])*scale-crop_y;row_bottom=80+(215-box[1])*scale-crop_y
        d.rounded_rectangle((30,row_top,535,row_bottom),radius=9,outline=(191,136,73,round(255*q)),width=4)
    txt(im,'先核对工作目录，再检查模型、权限和环境',(32,461),23,False,'#5c706c')
    return im

def task_window(progress=1):
    im=window_frame('任务输入示意',980,445);d=ImageDraw.Draw(im)
    d.rounded_rectangle((28,84,952,355),radius=17,fill='#f0f4ee',outline='#c2d1c6',width=2)
    lines=['在当前文件夹做一个待办清单网页。','支持添加、完成、删除，刷新后仍保留。','不使用外部服务。先列方案，确认后开始。']
    for j,text in enumerate(lines):
        count=round(len(text)*c.clamp(progress*3-j));txt(im,text[:count],(53,118+j*68),30)
    if progress<1 and int(progress*40)%2==0:
        j=min(2,int(progress*3));text=lines[j][:round(len(lines[j])*c.clamp(progress*3-j))];x=58+c.font(30).getlength(text);d.line((x,116+j*68,x,150+j*68),fill=TEAL,width=3)
    d.rounded_rectangle((761,377,946,426),radius=24,fill=TEAL);txt(im,'说清楚再开始',(779,391),22,True,WHITE)
    txt(im,'目标 · 限制 · 验收标准',(35,388),22,False,'#61726b')
    return im

@lru_cache(10)
def demo_window(name='demo-checked.png'):
    im=window_frame('待办清单 · 实际页面',1020,600)
    shot=Image.open(ASSETS/name).convert('RGB');shot=shot.crop((0,55,min(1000,shot.width),min(560,shot.height)))
    im.paste(ImageOps.fit(shot,(972,505),Image.Resampling.LANCZOS,centering=(.5,0)),(24,72))
    return im

def paper_tag(text,sub=None,width=330):
    im=paper(width,145 if sub else 88,'#fbedd1',17).copy();d=ImageDraw.Draw(im)
    d.rectangle((13,17,19,im.height-17),fill=AMBER);txt(im,text,(35,20),29,True)
    if sub:txt(im,sub,(35,76),22,False,'#64726a')
    return im

def heading(im,title,kicker='从配置到验收'):
    txt(im,title,(456,205),57,True,WHITE)
    txt(im,kicker,(460,285),25,False,'#eee0be')

def overview(im,t):
    heading(im,'装好以后，把第一次任务跑通','一个项目，三件关键的事')
    # 文件夹前盖下翻、内页升起，物件本身承载信息。
    q=p(t,.25,2.0);fx,fy=1110,410
    mount(im,folder_back(),(fx,fy),590,angle=-3)
    for j,(title,color) in enumerate([('配置','#dce8dd'),('任务','#f3deb3'),('验收','#e7e4cf')]):
        sheet=paper(410,250,color,20+j).copy();txt(sheet,title,(30,30),46,True);txt(sheet,['选对项目','说清要求','检查结果'][j],(30,108),28)
        mount(im,sheet,(fx+80+(j-1)*36*q,fy+75-110*q-j*23*q),410,angle=(j-1)*5*q,shadow=False)
    front=folder_front().resize((590,round(lerp(290,226,q))),Image.Resampling.BICUBIC)
    mount(im,front,(fx,fy+165),angle=-3,shadow=False)
    txt(im,'配置',(500,415),44,True,WHITE,opacity=p(t,.8,1.4));txt(im,'任务',(500,500),44,True,WHITE,opacity=p(t,1.6,2.2));txt(im,'验收',(500,585),44,True,WHITE,opacity=p(t,2.4,3.0))
    d=ImageDraw.Draw(im)
    for y,start in [(479,1.2),(564,2.0),(649,2.8)]:d.line((507,y,507+180*p(t,start,start+.55),y),fill=PALE,width=3)

def preview(im,t):
    heading(im,'把要求，变成看得见的结果','总览 → 任务输入 → 验收清单')
    # 左右成对物件，随着讲解从项目窗口切换到任务便签和清单。
    q=p(t,0,1.15)
    if t<2.55:
        win=file_window(p(t,.6,2.0));mount(im,win,(lerp(550,475,q),lerp(370,350,q)),lerp(830,1010,q))
        tag=paper_tag('选对项目','配置从已有环境开始',290);mount(im,tag,(1480,397),angle=-4,opacity=p(t,.55,1.05))
    elif t<5.25:
        u=p(t,2.55,3.1);mount(im,task_window(p(t,2.85,4.4)),(lerp(570,470,u),lerp(385,352,u)),lerp(880,1010,u))
        mount(im,note(),(1485,400),280,angle=-4,opacity=p(t,2.9,3.4))
    else:
        u=p(t,5.25,5.8);mount(im,demo_window('demo-added.png'),(470,365),780)
        mount(im,checklist(p(t,5.55,6.5)*2),(1335,345),380,angle=-2)
        if t>6.25:mount(im,paper_tag('出错时','给出报错与复现步骤',290),(855,715),angle=3,opacity=p(t,6.25,6.7))

def comparison(im,t):
    heading(im,'边看边做，逐项核对','左边是要求，右边是实际页面')
    mount(im,note(),(500,367),345,angle=lerp(-3,0,p(t,0,.6)))
    mount(im,demo_window('demo-added.png'),(920,360),800)
    q=p(t,.2,1.0);d=ImageDraw.Draw(im);d.line((857,560,857+49*q,560),fill=PALE,width=4)

def configuration(im,t):
    heading(im,'先确认项目，再检查设置','界面特写 · 项目目录为实际画面')
    z=p(t,.5,2.25)
    mount(im,file_window(z),(465,355),1035)
    for j,(a,b) in enumerate([('模型','默认设置起步'),('权限','先看访问范围'),('环境','按项目准备')]):
        mount(im,paper_tag(a,b,255),(1535,355+j*158),angle=(1-j)*2,opacity=p(t,1.5+j*.42,2.0+j*.42))
    txt(im,'设置提示为图解',(1545,851),19,False,'#eee0be',opacity=p(t,2.9,3.3))

def input_scene(im,t):
    heading(im,'把任务一次说清楚','展开目标、限制和验收标准')
    u=p(t,0,.7)
    mount(im,task_window(p(t,.25,1.35)),(lerp(550,475,u),lerp(425,355,u)),lerp(820,1030,u))
    mount(im,note(),(1530,405),250,angle=-5,opacity=p(t,.45,1.0))

def acceptance(im,t):
    heading(im,'让验收，落在实际操作上','添加 / 完成 / 删除 / 刷新保留')
    mount(im,demo_window('demo-added.png' if t<.65 else 'demo-checked.png'),(470,365),785)
    mount(im,checklist(p(t,.12,1.7)*4),(1330,337),390,angle=-2)
    if t>1.5:mount(im,paper_tag('逐项检查通过',width=350),(750,753),300,angle=2,opacity=p(t,1.5,1.9))

def result_scene(im,t):
    heading(im,'先跑通，再换成你的项目','要求与结果，并排对照')
    u=p(t,0,.75)
    mount(im,note('你的要求'),(490,380),350,angle=lerp(-4,-2,u))
    # 前后页面在同一个窗口中擦除揭示，突出“添加前→完成后”的状态变化。
    empty=demo_window('demo-empty.png').copy();done=demo_window('demo-checked.png');q=p(t,.65,2.5)
    split=round(done.width*q)
    if split:empty.paste(done.crop((0,0,split,done.height)),(0,0))
    if 0<split<done.width:
        ImageDraw.Draw(empty).line((split,58,split,empty.height-3),fill=AMBER,width=4)
    mount(im,empty,(925,360),820)
    if t>2.2:
        tag=paper_tag('换成你的项目','沿用同一套检查方法',400);mount(im,tag,(490,728),350,angle=1,opacity=p(t,2.2,2.8))

def scene(im,t):
    phases=[(0,5,overview),(5,12.08,preview),(12.08,13.64,comparison),(13.64,18.54,configuration),(18.54,20.14,input_scene),(20.14,22.16,acceptance),(22.16,26.76,result_scene)]
    # 短叠化连接不同阅读构图，物件内部的展开、放大和状态变化是主要动作。
    for j,(a,b,fn) in enumerate(phases):
        if not a<=t<b:continue
        layer=Image.new('RGBA',(1920,1080));fn(layer,t-a)
        alpha=p(t,a,a+.18) if j else 1
        if j<len(phases)-1:alpha*=1-p(t,b-.18,b)
        if alpha<.999:layer.putalpha(layer.getchannel('A').point(lambda v:round(v*alpha)))
        im.alpha_composite(layer)

def main():
    c.scene=scene;c.main()
    # 基础合成器保留M1外观参数，仅替换叙事画面。
    old=ROOT/'小青_Codex动效试段_M1_26秒.mp4';new=ROOT/'小青_Codex动效试段_M2_26秒.mp4'
    old.replace(new)
    path=ROOT/'制作记录.json';record=json.loads(path.read_text(encoding='utf-8'));record.update({'version':'M2','video':str(new),'narrative':'文件夹展开、实际目录放大、任务输入展开、验收逐项勾选、要求与结果擦除对照','visual_settings_preserved_from':'M1','background_crop_native':[840,0,1280,720],'background_blur_radius_canvas':36,'background_overlay_rgba':[28,30,45,137],'material_assets':'本机代码绘制带固定纹理的文件夹/便签/清单，及D1实际页面截图；设置提示明确为图解。'})
    path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'M2':str(new)},ensure_ascii=True))

if __name__=='__main__':main()
