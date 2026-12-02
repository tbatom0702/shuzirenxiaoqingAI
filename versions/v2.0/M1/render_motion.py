"""用既有口播生成逐帧动效，人物只做固定裁切和圆形合成。"""
import math,json,subprocess,hashlib
from pathlib import Path
from functools import lru_cache
import cv2,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageOps

ROOT=Path(__file__).resolve().parents[1]
BASE=Path('D:/数字人AI/V2.0制作/Codex入门_D1_20261201')
W,H,FPS=1920,1080,25
WHITE='#fffdf9';INK='#283043';ACCENT='#bdacfa';SOFT='#dfd4fc';MUTED='#ddd9df'

@lru_cache(None)
def font(size,bold=False):return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc' if bold else 'C:/Windows/Fonts/msyh.ttc',size)
def clamp(x):return max(0.,min(1.,x))
def ease(x):
    x=clamp(x);return x*x*(3-2*x)
def settle(x):
    x=clamp(x)
    # 单次轻微过冲，收停后保持稳定。
    return 1+(2.1*(x-1)**3+1.1*(x-1)**2) if x<1 else 1
def mix(a,b,p):return a+(b-a)*p

@lru_cache(400)
def text_layer(text,size,bold,color):
    f=font(size,bold);box=f.getbbox(text);im=Image.new('RGBA',(math.ceil(f.getlength(text))+12,size+30))
    ImageDraw.Draw(im).text((5,-box[1]+4),text,font=f,fill=color)
    return im

def label(im,text,xy,size=44,bold=False,color=WHITE,opacity=1,scale=1,center=False):
    if opacity<=0 or scale<=0:return
    patch=text_layer(text,size,bold,color)
    if abs(scale-1)>.002:patch=patch.resize((max(1,round(patch.width*scale)),max(1,round(patch.height*scale))),Image.Resampling.LANCZOS)
    if opacity<.999:
        patch=patch.copy();patch.putalpha(patch.getchannel('A').point(lambda v:round(v*clamp(opacity))))
    x,y=xy
    if center:x-=patch.width/2
    im.alpha_composite(patch,(round(x),round(y)))

def appear(im,text,xy,t,start,size=44,bold=False,color=WHITE,center=False):
    p=clamp((t-start)/.65);s=settle(p)
    label(im,text,(xy[0],xy[1]+(1-s)*34),size,bold,color,ease(p),.96+.04*s,center)

def glyphs(im,text,xy,t,start,size=76):
    x,y=xy
    for j,c in enumerate(text):
        p=clamp((t-start-j*.075)/.58)
        label(im,c,(x,y+30*(1-settle(p))),size,True,WHITE,ease(p))
        x+=font(size,True).getlength(c)

def line_path(draw,points,p,color,width=5):
    count=round((len(points)-1)*clamp(p))+1
    if count>1:draw.line(points[:count],fill=color,width=width,joint='curve')

def curve(a,b,bend=0):
    pts=[]
    for i in range(81):
        t=i/80
        pts.append((mix(a[0],b[0],t),mix(a[1],b[1],t)+math.sin(math.pi*t)*bend))
    return pts

def icon(d,kind,cx,cy,color,scale=1):
    s=scale
    def pts(values):return [(cx+x*s,cy+y*s) for x,y in values]
    if kind=='folder':
        d.line(pts([(-25,-11),(-25,-23),(-5,-23),(3,-13),(26,-13),(26,24),(-25,24),(-25,-11)]),fill=color,width=4,joint='curve')
    elif kind=='check':d.line(pts([(-24,0),(-7,18),(27,-19)]),fill=color,width=5,joint='curve')
    elif kind=='speech':
        d.rounded_rectangle((cx-29*s,cy-25*s,cx+29*s,cy+17*s),radius=11*s,outline=color,width=4)
        d.line(pts([(-14,17),(-15,29),(-1,18)]),fill=color,width=4)
        for x in [-14,0,14]:d.ellipse((cx+x*s-2,cy-5,cx+x*s+2,cy-1),fill=color)
    elif kind=='login':
        d.arc((cx-12*s,cy-29*s,cx+29*s,cy+29*s),-90,90,fill=color,width=4)
        d.line(pts([(-27,0),(12,0),(2,-10),(12,0),(2,10)]),fill=color,width=4,joint='curve')
    elif kind=='settings':
        for off in [-16,0,16]:d.line(pts([(-27,off),(27,off)]),fill=color,width=3)
        for off,x in [(-16,-8),(0,14),(16,-13)]:d.ellipse((cx+(x-5)*s,cy+(off-5)*s,cx+(x+5)*s,cy+(off+5)*s),fill=color)
    elif kind=='play':d.polygon(pts([(-15,-26),(28,0),(-15,26)]),outline=color,width=4)

def rounded_node(im,xy,title,kind,t,start,active=False,subtitle=None,width=285):
    p=clamp((t-start)/.65)
    if p<=0:return
    s=settle(p);x,y=xy;y+=(1-s)*35
    layer=Image.new('RGBA',(width+28,192));d=ImageDraw.Draw(layer)
    d.rounded_rectangle((9,9,width+19,179),radius=34,fill=(20,24,36,40))
    d.rounded_rectangle((4,0,width+4,164),radius=32,fill=WHITE if active else (247,242,251,230),outline=SOFT if active else (255,255,255,100),width=3)
    icon(d,kind,53,55,INK)
    label(layer,title,(94,35),34,True,INK)
    if subtitle:label(layer,subtitle,(25,111),22,False,'#686575')
    else:
        d.rounded_rectangle((27,115,width-23,121),radius=3,fill='#dbd4e8')
        if active:d.rounded_rectangle((27,115,width-23,121),radius=3,fill='#9c87d5')
    layer.putalpha(layer.getchannel('A').point(lambda v:round(v*ease(p))))
    im.alpha_composite(layer,(round(x-14),round(y)))

def phase_intro(im,t):
    glyphs(im,'Codex 装好了',(460,310),t,.2,83)
    appear(im,'接下来，怎么做？',(470,447),t,1.9,66,True,SOFT)
    d=ImageDraw.Draw(im)
    line_path(d,curve((475,558),(1450,558),-18),ease((t-2.7)/1.2),SOFT,5)
    for j,title in enumerate(['配置什么','如何提问','怎样验收']):
        appear(im,title,(510+j*380,625),t,2.9+j*.45,35,False,WHITE)

def phase_overview(im,t):
    appear(im,'一个待办清单，串起第一次实践',(460,240),t,0,57,True)
    nodes=[('首次配置','settings'),('说清任务','speech'),('验收结果','check'),('定位问题','folder')]
    starts=[1.45,2.9,4.2,5.6]
    d=ImageDraw.Draw(im)
    for j in range(3):
        a=(728+j*315,520);b=(785+j*315,520)
        line_path(d,curve(a,b,-16),ease((t-starts[j+1]+.25)/.65),SOFT,5)
    for j,(title,kind) in enumerate(nodes):
        rounded_node(im,(460+j*315,435),title,kind,t,starts[j],t>=starts[j] and (j==3 or t<starts[j+1]),width=265)
    appear(im,'从配置，到真正做出结果',(470,704),t,5.7,36,False,SOFT)

def phase_follow(im,t):
    appear(im,'边看',(755,360),t,0,90,True)
    appear(im,'边做',(1180,360),t,.15,90,True,SOFT)
    d=ImageDraw.Draw(im)
    line_path(d,curve((985,415),(1150,415),-30),ease(t/.6),SOFT,6)
    appear(im,'跟着步骤，跑通一次',(1060,560),t,.3,38,False,WHITE,True)

def phase_workflow(im,t):
    appear(im,'第一次任务，按这个顺序',(460,215),t,0,58,True)
    layout=[(460,370),(905,370),(1350,370),(1350,655),(905,655)]
    titles=['登录','选文件夹','检查设置','说清任务','验收结果']
    kinds=['login','folder','settings','speech','check']
    starts=[.55,1.25,2.05,4.9,6.5]
    d=ImageDraw.Draw(im)
    routes=[curve((745,451),(905,451),-25),curve((1190,451),(1350,451),-25),curve((1492,540),(1492,655),35),curve((1350,737),(1190,737),25)]
    for j,points in enumerate(routes):line_path(d,points,ease((t-starts[j+1]+.25)/.65),SOFT,5)
    for j,(xy,title,kind) in enumerate(zip(layout,titles,kinds)):
        active=t>=starts[j] and (j==4 or t<starts[j+1])
        rounded_node(im,xy,title,kind,t,starts[j],active,'模型 · 权限 · 环境' if j==2 else None)
    appear(im,'先跑通，再扩展',(590,700),t,7.15,34,False,SOFT)

def phase_end(im,t):
    appear(im,'先做一个小任务',(460,265),t,0,68,True)
    d=ImageDraw.Draw(im)
    centers=[(675,560),(1095,560),(1515,560)]
    for j in range(2):line_path(d,curve((centers[j][0]+116,560),(centers[j+1][0]-116,560),-24),ease((t-.75-j*.75)/.7),SOFT,5)
    for j,(xy,title,kind) in enumerate(zip(centers,['待办清单','跑通一次','你的项目'],['folder','check','play'])):
        p=clamp((t-.25-j*.72)/.65);s=settle(p)
        if p<=0:continue
        cx,cy=xy;cy+=35*(1-s);r=91*(.9+.1*s)
        node=Image.new('RGBA',(260,300));nd=ImageDraw.Draw(node)
        nd.ellipse((130-r,100-r,130+r,100+r),fill=WHITE)
        icon(nd,kind,130,100,INK,1.3)
        label(node,title,(130,215),34,True,WHITE,center=True)
        node.putalpha(node.getchannel('A').point(lambda v:round(v*ease(p))))
        im.alpha_composite(node,(round(cx-130),round(cy-100)))

def scene(im,t):
    # 场景以短溶解连接；内部元素始终按口播时间逐项展开。
    states=[(0,5.0,phase_intro),(5.,12.08,phase_overview),(12.08,13.64,phase_follow),(13.64,22.16,phase_workflow),(22.16,26.76,phase_end)]
    for j,(start,end,fn) in enumerate(states):
        if t<start-.3 or t>end:continue
        layer=Image.new('RGBA',(W,H));fn(layer,max(0,t-start))
        alpha=1 if j==0 else ease((t-start+.3)/.3)
        if j<len(states)-1:alpha*=1-ease((t-(end-.3))/.3)
        if alpha<.999:layer.putalpha(layer.getchannel('A').point(lambda v:round(v*alpha)))
        im.alpha_composite(layer)

def subtitles(im,t,segments):
    s=next((s for s in segments if s['start']<=t<s['end']),None)
    if not s:return
    text=s['text'];f=font(35);lines=[text]
    if f.getlength(text)>1250:
        # 按语义均衡断行，避免标点独占一行。
        candidates=[j+1 for j,c in enumerate(text[:-1]) if c in '，；：']
        if not candidates:candidates=list(range(1,len(text)))
        split=min(candidates,key=lambda j:abs(f.getlength(text[:j])-f.getlength(text[j:])))
        lines=[text[:split],text[split:]]
    y=955 if len(lines)==1 else 915
    d=ImageDraw.Draw(im);width=max(f.getlength(v) for v in lines)+54;x=1110-width/2
    d.rounded_rectangle((x,y-15,x+width,y+len(lines)*49+2),radius=20,fill=(25,29,43,210))
    for j,line in enumerate(lines):label(im,line,(1110,y+j*49),35,False,WHITE,center=True)

def main():
    durations=[13.64,13.12];n=669
    plan=json.loads((BASE/'timeline.json').read_text(encoding='utf-8'))
    segments=[]
    for s in plan['segments']:
        if s['chapter'] not in [1,9]:continue
        offset=0 if s['chapter']==1 else 233.16-13.64
        segments.append({**s,'start':round(s['start']-offset,4),'end':round(s['end']-offset,4)})
    waves=[]
    for name in ['opening','closing']:
        a,sr=sf.read(BASE/'people'/(name+'.wav'));assert sr==24000;waves.append(a)
    audio=np.concatenate(waves);assert len(audio)==round(26.76*24000)
    sf.write(ROOT/'Serena_试段原音.wav',audio,24000,subtype='PCM_16')
    first=cv2.VideoCapture(str(BASE/'people/opening-synced.mp4'));ok,bgr=first.read();first.release();assert ok
    # 使用同一书房右侧空景，保持背景氛围，避免主体身后出现放大人影。
    room=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).crop((840,0,1280,720))
    background=ImageOps.fit(room,(W,H),Image.Resampling.LANCZOS,centering=(.5,.42)).filter(ImageFilter.GaussianBlur(36)).convert('RGBA')
    background=Image.alpha_composite(background,Image.new('RGBA',(W,H),(28,30,45,137)))
    background.save(ROOT/'qa/模糊书房背景.png')
    size=300;mask=Image.new('L',(size*4,size*4));ImageDraw.Draw(mask).ellipse((0,0,size*4-1,size*4-1),fill=255);mask=mask.resize((size,size),Image.Resampling.LANCZOS)
    shadow=Image.new('RGBA',(360,360));ImageDraw.Draw(shadow).ellipse((24,24,336,336),fill=(10,12,23,100));shadow=shadow.filter(ImageFilter.GaussianBlur(12))
    output=ROOT/'小青_Codex动效试段_M1_26秒.mp4'
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','25','-i','pipe:0','-i',str(ROOT/'Serena_试段原音.wav'),'-map','0:v','-map','1:a','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-af','loudnorm=I=-16:TP=-2:LRA=11','-ar','48000','-t','26.76','-movflags','+faststart',str(output)]
    snapshots={0,25,70,110,135,170,210,265,312,345,380,415,455,490,525,555,580,615,650,668}
    frame_no=0
    with (ROOT/'render.err.log').open('w') as err:
        process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
        for name in ['opening','closing']:
            cap=cv2.VideoCapture(str(BASE/'people'/(name+'-synced.mp4')))
            count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            for local in range(count):
                ok,bgr=cap.read();assert ok;t=frame_no/FPS;im=background.copy()
                label(im,'小青的 AI 实用课',(76,67),28,True)
                label(im,'CODEX  /  从配置到验收',(460,112),24,False,MUTED)
                label(im,'动效试段 · 人物为 AI 生成',(1480,74),23,False,MUTED)
                scene(im,t)
                portrait=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).crop((470,12,820,362)).resize((size,size),Image.Resampling.LANCZOS).convert('RGBA')
                portrait.putalpha(mask);im.alpha_composite(shadow,(40,660))
                d=ImageDraw.Draw(im);d.ellipse((63,683,377,997),fill=WHITE);im.alpha_composite(portrait,(70,690))
                label(im,'小青 · Serena',(220,1014),24,True,WHITE,center=True)
                subtitles(im,t,segments)
                # 用细线标记试段进度，不增加装饰性运动。
                d=ImageDraw.Draw(im);d.rounded_rectangle((460,1041,1760,1045),radius=2,fill=(255,255,255,45));d.rounded_rectangle((460,1041,460+1300*(frame_no+1)/n,1045),radius=2,fill=SOFT)
                if frame_no in snapshots:im.convert('RGB').save(ROOT/'qa'/f'frame-{frame_no:03d}.jpg',quality=96)
                process.stdin.write(im.convert('RGB').tobytes());frame_no+=1
                if frame_no%100==0:print(json.dumps({'rendered':frame_no,'total':n}),flush=True)
            cap.release()
        process.stdin.close();assert process.wait()==0
    assert frame_no==n
    receipt={'version':'M1','duration':26.76,'frames':n,'resolution':[W,H],'fps':FPS,'video':str(output),'voice':'Serena','models_installed':0,'models_downloaded':0,'new_face_generation':False,'source_clips':[str(BASE/'people'/f'{x}-synced.mp4') for x in ['opening','closing']],'source_clip_sha256':{x:hashlib.sha256((BASE/'people'/f'{x}-synced.mp4').read_bytes()).hexdigest() for x in ['opening','closing']},'portrait_crop_native':[470,12,820,362],'portrait_circle_pixels':300,'caption_timing':'原有分句时间，长句按两行显示；非逐字强制对齐','limits':'复用真实对应配音的开场和收尾口播，未循环人物视频；用于动效风格验收，不是完整教程。','segments':segments}
    (ROOT/'制作记录.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'completed':str(output),'frames':frame_no},ensure_ascii=True),flush=True)

if __name__=='__main__':main()
