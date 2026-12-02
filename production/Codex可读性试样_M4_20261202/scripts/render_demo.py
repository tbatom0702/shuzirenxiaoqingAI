"""中景、暖米白格纸和单人像缩放转场；所有图层保留本机源码。"""
import json,math,subprocess,importlib.util,sys,re
from pathlib import Path
import numpy as np,soundfile as sf,cv2
from PIL import Image,ImageDraw,ImageFilter
ROOT=Path(__file__).resolve().parents[1]
D1=ROOT.parent/'Codex入门_D1_20261201';D2=ROOT.parent/'Codex入门_D2_20261202'
spec=importlib.util.spec_from_file_location('narrative',ROOT/'scripts/narrative.py');n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
c=n.c;W,H,FPS=1920,1080,25
INK='#29302E';ACCENT='#B65932';BASE='#F5F1E8';GRID='#E5DFD3'
n.INK=INK;n.AMBER=ACCENT;n.PALE=ACCENT
TRANSITION=.8
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def ease(t):return c.ease(t)
def mix(a,b,q):return a+(b-a)*q
def grid():
    rng=np.random.default_rng(7);a=np.array([245,241,232],dtype=float)[None,None,:]+rng.normal(0,.3,(H,W,1))
    im=Image.fromarray(np.clip(a,0,255).astype('uint8')).convert('RGBA');d=ImageDraw.Draw(im)
    for x in range(0,W,48):d.line((x,0,x,H),fill=GRID,width=1)
    for y in range(0,H,48):d.line((0,y,W,y),fill=GRID,width=1)
    return im
PAPER=grid()
ref=Image.open('D:/数字人AI/数字人测试/xiaoqing-fourref-20261201/inputs-v2/neutral_closed-1280x720.png').convert('RGB')
ROOM=ref.crop((850,0,1280,720)).resize((W,H),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(36)).convert('RGBA')
def small_brand(im,body=False):
    n.txt(im,'小青的 AI 实用课',(82,64),28,True,INK)
    n.txt(im,'人物为 AI 生成',(1600,68),22,False,'#596158')
def body_scene(t,opacity=1):
    layer=Image.new('RGBA',(W,H));d=ImageDraw.Draw(layer)
    n.txt(layer,'CODEX / 正文节选',(470,112),25,False,'#72766C')
    n.txt(layer,'第一步，选对项目文件夹',(470,188),60,True,INK)
    n.txt(layer,'先确认位置，再开始操作',(476,274),34,False,'#51594F')
    # 先展开文件夹，接着让实际目录画面占据同一位置。
    if t<2.1:
        folder_layer=Image.new('RGBA',(W,H))
        q=ease(t/1.5);x=650;y=405
        n.mount(folder_layer,n.folder_back(),(x,y),570,angle=-3)
        sheet=n.paper(470,230,'#FFFCF5',30).copy();n.txt(sheet,'Codex 练习',(32,48),42,True,INK);n.txt(sheet,'把项目放在这里',(32,126),26,False,'#74776B')
        n.mount(folder_layer,sheet,(x+48,y+72-105*q),470,angle=-3)
        n.mount(folder_layer,n.folder_front(),(x,y+170),570,angle=-3)
        n.mount(folder_layer,n.paper_tag('专用项目目录','先选对，再动手',310),(1370,430),310,angle=2,opacity=ease((t-.5)/.6))
        fade=1-ease((t-1.7)/.4)
        if fade<1:folder_layer.putalpha(folder_layer.getchannel('A').point(lambda v:round(v*fade)))
        layer.alpha_composite(folder_layer)
    if t>=1.7:
        # 直接放大既有截图中的有效区域，路径与文件名分别展示，不重绘成假操作界面。
        window=focus_window(t);u=ease((t-1.7)/.4)
        n.mount(layer,window,(470,350+20*(1-u)),1320,opacity=u)
    if opacity<1:layer.putalpha(layer.getchannel('A').point(lambda v:round(v*opacity)))
    return layer
def focus_window(t):
    is_files=t>=6.2
    title='02  核对文件 · 实际画面' if is_files else '01  核对路径 · 实际画面'
    panel=n.window_frame('',1320,540);d=ImageDraw.Draw(panel)
    n.txt(panel,title,(105,10),34,True,INK)
    src=n.files_image()
    def content(files):
        p=Image.new('RGBA',(1320,470))
        if files:
            crop=src.crop((175,145,480,246));crop=crop.resize((1067,353),Image.Resampling.LANCZOS)
            p.paste(crop,(110,20));n.txt(p,'确认这些文件属于当前项目',(110,395),40,True,INK)
        else:
            crop=src.crop((550,34,950,78));crop=crop.resize((1140,125),Image.Resampling.LANCZOS)
            p.paste(crop,(90,120));n.txt(p,'先确认这里是你的项目文件夹',(90,325),40,True,INK)
            pd=ImageDraw.Draw(p);pd.rounded_rectangle((84,112,1236,252),radius=14,outline=ACCENT,width=4)
        return p
    if 6<=t<6.4:
        q=ease((t-6)/.4);a=content(False);b=content(True);a=Image.blend(a,b,q);panel.alpha_composite(a,(0,65))
    else:panel.alpha_composite(content(is_files),(0,65))
    return panel
def avatar(im,source,q):
    # q=0是原始完整中景，q=1是左下角圆窗。裁切和显示尺寸使用同一缩放，避免拉伸五官。
    source=source.convert('RGB');sw,sh=source.size
    if (sw,sh)!=(1280,720):source=source.resize((1280,720),Image.Resampling.LANCZOS)
    box=[mix(a,b,q) for a,b in zip((0,0,1280,720),(470,12,820,362))]
    scale=mix(1.5,300/350,q);bw=max(2,round((box[2]-box[0])*scale));bh=max(2,round((box[3]-box[1])*scale))
    patch=source.crop(tuple(round(z) for z in box)).resize((bw,bh),Image.Resampling.LANCZOS).convert('RGBA')
    # 高质量圆角遮罩在过渡中逐渐收拢，画面里始终只有这一层人物。
    mask=Image.new('L',(bw*2,bh*2));ImageDraw.Draw(mask).rounded_rectangle((0,0,bw*2-1,bh*2-1),radius=min(bw,bh)*q,fill=255)
    patch.putalpha(mask.resize((bw,bh),Image.Resampling.LANCZOS))
    x=round(70*q);y=round(690*q)
    if q>.98:ImageDraw.Draw(im).ellipse((63,683,377,997),fill='#FFFFFF',outline='#D8CBB5',width=2)
    im.alpha_composite(patch,(x,y))
    if q>.96:n.txt(im,'小青',(220,1014),30,True,INK,opacity=(q-.96)/.04,center=True)
def circle(im,source):
    p=source.convert('RGB').resize((300,300),Image.Resampling.LANCZOS).convert('RGBA')
    mask=Image.new('L',(900,900));ImageDraw.Draw(mask).ellipse((0,0,899,899),fill=255);p.putalpha(mask.resize((300,300),Image.Resampling.LANCZOS))
    ImageDraw.Draw(im).ellipse((63,683,377,997),fill='#FFFFFF',outline='#D8CBB5',width=2);im.alpha_composite(p,(70,690));n.txt(im,'小青',(220,1014),30,True,INK,center=True)
def medium_title(im,t,label,opacity=1):
    if opacity<=0:return
    layer=Image.new('RGBA',(W,H))
    # 只在左侧铺柔和明度渐变，人物和书房主体保留。
    strip=Image.new('RGBA',(700,H));ar=np.zeros((H,700,4),np.uint8);ar[:,:,:3]=[245,241,232];ar[:,:,3]=np.linspace(215,0,700)[None,:];strip=Image.fromarray(ar);layer.alpha_composite(strip)
    if label=='intro':
        n.txt(layer,'CODEX',(110,205),80,True,INK);n.txt(layer,'新手上手',(110,305),64,True,INK)
        lines=[('01','检查配置'),('02','说清需求'),('03','验收结果')]
        active=0 if t<10 else 1 if t<12 else 2
        for j,(num,text) in enumerate(lines):
            u=ease((t-.8-j*.35)/.5);on=(active==j and t>=5.92)
            n.txt(layer,num,(116,458+j*90),30,True,ACCENT,opacity=u);n.txt(layer,text,(180,450+j*90),44,True,ACCENT if on else INK,opacity=u)
            if on:ImageDraw.Draw(layer).line((183,511+j*90,355,511+j*90),fill=ACCENT,width=4)
    else:
        n.txt(layer,'先跑通',(110,232),65,True,INK);n.txt(layer,'一个小任务',(110,326),65,True,INK)
        n.txt(layer,'说清目标  ·  检查结果',(116,464),36,False,'#4D574D')
        u=ease((t-9.44)/.5);n.txt(layer,'下期想看什么？',(116,620),42,True,ACCENT,opacity=u);n.txt(layer,'做网页 / 改现有项目',(116,684),36,True,INK,opacity=u)
    if opacity<1:layer.putalpha(layer.getchannel('A').point(lambda v:round(v*opacity)))
    im.alpha_composite(layer)
def subtitle(im,text,body=False):
    # 每屏按语义切成短句，居中位置给圆形小窗留出空间。
    parts=re.findall(r'[^，、：；。！？]+[，、：；。！？]?',text);chunks=[];acc=''
    for part in parts:
        if acc and len(acc+part)>24 and len(acc)>=8:chunks.append(acc);acc=''
        acc+=part
    if acc:chunks.append(acc)
    return chunks
def caption(im,text,body):
    cx=1135 if body else 960;size=48
    lines=[];line=''
    for ch in text:
        if c.font(size,True).getlength(line+ch)>1240 and line:lines.append(line);line=''
        line+=ch
    if line:lines.append(line)
    assert len(lines)<=2,'字幕超过两行，需要重新断句'
    width=max(c.font(size,True).getlength(s) for s in lines)+64;hh=62*len(lines)+18;y=min(992-hh/2,1058-hh)
    d=ImageDraw.Draw(im);d.rounded_rectangle((cx-width/2,y,cx+width/2,y+hh),radius=16,fill=(255,252,244,242) if body else (33,39,36,211),outline=(220,211,195,255) if body else None,width=1)
    for j,s in enumerate(lines):n.txt(im,s,(cx,y+12+j*62),size,True,INK if body else '#FFFDF8',center=True)
def caption_for(t,segments):
    s=next((x for x in segments if x['start']<=t<x['end']),None)
    if not s:return ''
    chunks=subtitle(None,s['text']);weights=[max(1,len(x)) for x in chunks];f=(t-s['start'])/max(.01,s['speech_end']-s['start']);pos=f*sum(weights);v=0
    for part,w in zip(chunks,weights):
        v+=w
        if pos<v:return part
    return chunks[-1]
def context():
    jobs=read(ROOT/'audio/jobs.json');intro=jobs[0]['seconds'];outro=jobs[1]['seconds'];body=9.6
    d1=read(D1/'timeline.json');selected=[s for s in d1['segments'] if s['chapter']==3][:2];base=selected[0]['start']
    bsegs=[{**s,'start':s['start']-base,'speech_end':s['speech_end']-base,'end':s['end']-base} for s in selected]
    voice=read(ROOT/'audio/segments.json')
    segments=[]
    for section,offset,items in [('intro',0,[s for s in voice if s['section']=='intro']),('body',intro,bsegs),('outro',intro+body,[s for s in voice if s['section']=='outro'])]:
        segments.extend([{**s,'section':section,**{k:round(s[k]+offset,3) for k in ['start','speech_end','end']}} for s in items])
    dump(ROOT/'timeline.json',{'intro':intro,'body':body,'outro':outro,'duration':round(intro+body+outro,2),'transition_seconds':TRANSITION,'segments':segments})
    return intro,body,outro,segments
def frame(source,t,section,local,intro,body,outro,segments):
    if section=='intro':
        q=ease((local-(intro-TRANSITION))/TRANSITION);im=Image.blend(ROOM,PAPER,q)
        if q>0:im.alpha_composite(body_scene(0,ease((q-.65)/.35)))
        avatar(im,source,q);medium_title(im,local,'intro',1-ease(q/.16));small_brand(im,q>.5)
    elif section=='body':
        im=PAPER.copy();im.alpha_composite(body_scene(local));circle(im,source);small_brand(im,True)
    else:
        q=1-ease(local/TRANSITION);im=Image.blend(ROOM,PAPER,q)
        if q>0:im.alpha_composite(body_scene(body,q))
        avatar(im,source,q);medium_title(im,local,'outro',1-ease(q/.16));small_brand(im,q>.5)
    text=caption_for(t,segments)
    if text:caption(im,text,section=='body' or (section=='intro' and local>intro-TRANSITION/2) or (section=='outro' and local<TRANSITION/2))
    return im.convert('RGB')
def main():
    intro,body,outro,segments=context()
    if '--preview' in sys.argv:
        for section,local,src in [('intro',14,ref),('body',6,ref.crop((470,12,820,362))),('outro',11,ref)]:
            t=local if section=='intro' else intro+local if section=='body' else intro+body+local
            frame(src,t,section,local,intro,body,outro,segments).save(ROOT/'qa'/f'layout-{section}.jpg',quality=95)
        return
    # 配音母带：新增开头、原速正文节选、新增结尾，均为原始PCM，不给人声加速。
    waves=[];measurements=[]
    sources=[(ROOT/'audio/intro.wav',intro),(D1/'audio/chapter-03.wav',body),(ROOT/'audio/outro.wav',outro)]
    for file,seconds in sources:
        measured=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-t',str(seconds),'-i',str(file),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,check=True).stderr
        summary=measured.rsplit('Summary:',1)[-1];lufs=float(re.search(r'I:\s*([\-\d.]+) LUFS',summary).group(1));peak=float(re.search(r'Peak:\s*([\-\d.]+) dBFS',summary).group(1))
        measurements.append({'source':str(file),'LUFS':lufs,'true_peak_dBFS':peak})
    target=measurements[1]['LUFS']
    for (file,seconds),record in zip(sources,measurements):
        gain=min(target-record['LUFS'],-1-record['true_peak_dBFS']);record['gain_dB']=gain
        w,r=sf.read(file,dtype='float32');assert r==24000;waves.append(w[:round(seconds*r)]*10**(gain/20))
    dump(ROOT/'qa/audio-levels.json',{'method':'整段固定增益对齐既有正文响度，保留语速、音高、句内轻重；真峰值预留至少1dB','target_LUFS':target,'measurements':measurements})
    sf.write(ROOT/'audio/master.wav',np.concatenate(waves),24000,subtype='PCM_16')
    video=ROOT/'renders/demo-silent.mp4';err=(ROOT/'renders/render.err.log').open('w')
    cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','25','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','2',str(video)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
    specs=[('intro',ROOT/'people/intro-synced.mp4',intro,0),('body',D2/'people/chapter-03-synced.mp4',body,intro),('outro',ROOT/'people/outro-synced.mp4',outro,intro+body)]
    for label,path,seconds,start in specs:
        cap=cv2.VideoCapture(str(path));assert cap.isOpened(),path
        for i in range(round(seconds*25)):
            ok,a=cap.read();assert ok,(label,i);src=Image.fromarray(cv2.cvtColor(a,cv2.COLOR_BGR2RGB))
            im=frame(src,start+i/25,label,i/25,intro,body,outro,segments)
            if i in {0,15,30,round(seconds*25)//2,round(seconds*25)-31,round(seconds*25)-16,round(seconds*25)-1}:im.save(ROOT/'qa'/f'final-{label}-{i:04d}.jpg',quality=94)
            proc.stdin.write(im.tobytes())
        cap.release();print('RENDER_COMPLETE '+label,flush=True)
    proc.stdin.close();assert proc.wait()==0;err.close()
    output=ROOT/'小青_Codex_M4_可读性优化_demo.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(video),'-i',str(ROOT/'audio/master.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(intro+body+outro),'-movflags','+faststart',str(output)],check=True)
    def stamp(t):
        ms=round(t*1000);return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}'
    (ROOT/'中文字幕.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(s["start"])} --> {stamp(s["speech_end"])}\n{s["text"]}' for i,s in enumerate(segments)),encoding='utf-8-sig')
    dump(ROOT/'render-receipt.json',{'output':str(output),'duration':intro+body+outro,'frames':round((intro+body+outro)*25),'native_medium_resolution':[1280,720],'canvas':[1920,1080],'body_source_seconds':[0,9.6],'avatar_layers_per_transition':1,'voice':'Serena','audio_speed':1,'models_downloaded':0})
    print(str(output),flush=True)
if __name__=='__main__':main()
