import json,math,re,subprocess,hashlib
from pathlib import Path
import numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parents[1]
INK='#263a3b';PAPER='#f7f4ea';ACCENT='#ad562f';MUTED='#67736c'
FONTPATH='C:/Windows/Fonts/msyh.ttc';BOLD='C:/Windows/Fonts/msyhbd.ttc'
def font(size,bold=False):return ImageFont.truetype(BOLD if bold else FONTPATH,size)
def wrap(text,f,maxwidth):
    result=[];line=''
    for char in text:
        if char=='\n':result.append(line);line='';continue
        if line and f.getlength(line+char)>maxwidth:result.append(line);line=char
        else:line+=char
    if line:result.append(line)
    return result
def lines(draw,text,xy,size=36,width=1500,fill=INK,bold=False,gap=16):
    f=font(size,bold);x,y=xy
    for line in wrap(text,f,width):draw.text((x,y),line,font=f,fill=fill);y+=size+gap
    return y
def panel(draw,box,fill='white',outline='#dedfd3',radius=22):draw.rounded_rectangle(box,radius=radius,fill=fill,outline=outline,width=2)
def ass_time(t):
    cs=round(t*100);return f'{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}'
def make_card(seg,idx,n):
    ch=seg['chapter'];im=Image.new('RGB',(1920,1080),PAPER);d=ImageDraw.Draw(im)
    for x in range(0,1920,48):d.line((x,0,x,1080),fill='#eae8dd')
    for y in range(0,1080,48):d.line((0,y,1920,y),fill='#eae8dd')
    panel(d,(76,40,408,93),fill=INK,outline=INK,radius=9);d.text((94,47),'小青的 AI 实用课',font=font(29,True),fill='white')
    d.text((440,48),seg['chapter_title'][3:],font=font(28),fill=INK)
    d.text((1540,52),'人物为 AI 生成',font=font(23),fill=MUTED)
    titles={1:'Codex 入门',2:'先确认入口与登录方式',3:'文件夹、模型、权限',4:'按项目需要准备环境',5:'把任务说清楚',6:'把有效要求保存下来',7:'打开结果，逐项验收',8:'遇到问题，先分清类型',9:'从一个小任务开始'}
    d.text((90,130),titles[ch],font=font(62,True),fill=INK)
    text=seg['text'];variant=seg['local_index']
    if ch==2:
        if 'API' in text or '账号' in text or '登录' in text:
            cards=[('ChatGPT 账号','按账号方案与实际用量查看'),('API Key','按 API 规则计费')]
            for j,(title,desc) in enumerate(cards):
                x=100+j*870;panel(d,(x,285,x+820,710));d.text((x+45,350),title,font=font(48,True),fill=INK);lines(d,desc,(x+45,470),36,720,ACCENT)
        else:
            for j,(a,b) in enumerate([('桌面端','本片主线'),('CLI 终端','命令行入口'),('IDE 扩展','在编辑器里使用')]):
                x=100+j*580;panel(d,(x,300,x+540,710));d.text((x+32,370),a,font=font(45,True),fill=INK);lines(d,b,(x+32,490),32,475,ACCENT)
        d.text((105,800),'图解 · 根据官方入门与登录说明整理',font=font(26),fill=MUTED)
    elif ch==3:
        items=[('工作目录','先看文件在哪里'),('模型与思考','从可用默认设置起步'),('访问与审批','能做什么 / 何时询问')]
        active=0 if variant<2 else (1 if variant<5 else 2)
        for j,(a,b) in enumerate(items):
            x=100+j*580;panel(d,(x,300,x+540,700),fill=INK if j==active else 'white',outline=INK if j==active else '#dedfd3')
            d.text((x+32,350),a,font=font(43,True),fill='white' if j==active else INK);lines(d,b,(x+32,480),31,475,'#f5dfbc' if j==active else MUTED)
        d.text((105,795),'示意说明 · 权限以实际客户端和工作区设置为准',font=font(26),fill=MUTED)
        if variant<2 and (ROOT/'assets/project-folder.png').exists():
            d.rectangle((80,250,1840,900),fill=PAPER)
            folder=Image.open(ROOT/'assets/project-folder.png').convert('RGB').crop((165,0,1400,330))
            folder=ImageOps.contain(folder,(1700,520));panel(d,(95,270,1815,780));im.paste(folder,(105,285))
            d.text((105,820),'真实演示文件夹 · 先核对工作位置与文件',font=font(31,True),fill=INK)
    elif ch==4:
        for j,(a,b) in enumerate([('Git','记录改动与回退'),('Node.js','按网页项目需要'),('Python','按脚本项目需要'),('WSL2','可选工作环境')]):
            x=100+(j%2)*865;y=270+(j//2)*245;panel(d,(x,y,x+815,y+205));d.text((x+32,y+30),a,font=font(46,True),fill=INK);d.text((x+32,y+115),b,font=font(34),fill=ACCENT)
        d.text((105,805),'检查已有工具 → 列出缺口 → 按需补齐',font=font(32,True),fill=INK)
    elif ch==5:
        panel(d,(100,260,1310,840),fill='#233536',outline='#233536');d.text((145,294),'任务输入示例',font=font(28),fill='#e3c398')
        prompt='在当前文件夹做一个待办清单网页。\n支持添加、完成、删除，刷新后保留。\n使用 HTML / CSS / JavaScript，\n不使用外部服务。\n先列方案和文件，确认后再开始。'
        lines(d,prompt,(145,365),37,1100,'white',gap=22)
        for j,word in enumerate(['目标','资料','限制','验收']):
            y=280+j*142;panel(d,(1390,y,1810,y+110));d.text((1430,y+24),word,font=font(40,True),fill=ACCENT if j==variant%4 else INK)
    elif ch==6:
        panel(d,(100,270,1030,840),fill='#233536',outline='#233536');d.text((145,305),'AGENTS.md · 项目工作说明',font=font(34,True),fill='white')
        lines(d,'使用中文沟通\n只修改当前演示项目\n说明运行与检查方法\n报告已验证和未验证项',(145,395),36,820,'#f7e5bf',gap=25)
        panel(d,(1110,270,1810,840));lines(d,'config.toml\n\n工具设置\n模型 · 权限 · 连接',(1155,320),40,610,INK,gap=20)
        d.text((105,875),'文件内容示例 · 工作规则不等于技术访问限制',font=font(25),fill=MUTED)
    elif ch==7:
        files=['demo-empty.png','demo-added.png','demo-checked.png','demo-reloaded.png','demo-deleted.png'];which=min(variant,len(files)-1)
        picture=Image.open(ROOT/'assets'/files[which]).convert('RGB');picture=ImageOps.contain(picture,(1100,650))
        panel(d,(95,245,1235,905));im.paste(picture,(115+(1100-picture.width)//2,260))
        for j,label in enumerate(['添加任务','勾选完成','删除任务','刷新后保留']):
            y=345+j*120
            d.line([(1310,y),(1321,y+12),(1342,y-15)],fill=ACCENT,width=6)
            d.text((1360,y-20),label,font=font(38,True),fill=ACCENT if j==variant%4 else INK)
        d.text((1320,840),'真实示例操作截图',font=font(27),fill=MUTED)
    elif ch==8:
        content=[('登录异常','账号 / 网络 / 原始报错'),('文件不见','目录 / 访问权限'),('命令缺失','项目运行环境'),('额度不足','账号用量页面')]
        if variant>=4:content=[('AGENTS.md','保存项目规则'),('config.toml','保存工具设置'),('Skills','复用重复流程'),('MCP','连接外部工具')]
        for j,(a,b) in enumerate(content):
            x=100+(j%2)*865;y=270+(j//2)*260;panel(d,(x,y,x+815,y+215));d.text((x+30,y+28),a,font=font(44,True),fill=INK);lines(d,b,(x+30,y+115),32,735,ACCENT)
        d.text((105,855),'故障分类与能力说明 · 非实际报错截图',font=font(26),fill=MUTED)
    elif ch in [1,9]:
        lines(d,'从首次配置\n到做成一个小任务',(100,310),74,1550,INK,True,28)
    d.rectangle((0,1070,round(1920*(idx+1)/n),1079),fill=ACCENT)
    out=ROOT/'renders'/f'card-{idx:03d}.png';im.save(out);return out
def main():
    segments=json.loads((ROOT/'segments.json').read_text(encoding='utf-8'));timeline=[];waves=[];cursor=0.;rate=24000
    for chapter in range(1,10):
        group=[s for s in segments if s['chapter']==chapter];chapter_start=cursor;local=0;chapter_audio=[]
        for j,s in enumerate(group):
            a,r=sf.read(ROOT/'audio'/(s['name']+'.wav'),dtype='float32');assert r==rate
            silence=np.zeros(round(.12*rate),np.float32);chapter_audio.extend([a,silence]);seconds=(len(a)+len(silence))/rate
            item={**s,'local_index':j,'start':cursor,'speech_end':cursor+len(a)/rate,'end':cursor+seconds,'audio_seconds':len(a)/rate}
            timeline.append(item);cursor+=seconds
        chapterwave=np.concatenate(chapter_audio);count=round(len(chapterwave)/rate*25);target=round(count/25*rate)
        chapterwave=np.pad(chapterwave,(0,max(0,target-len(chapterwave))))[:target]
        sf.write(ROOT/'audio'/f'chapter-{chapter:02d}.wav',chapterwave,rate,subtype='PCM_16');waves.append(chapterwave)
        cursor=chapter_start+count/25;timeline[-1]['end']=cursor
    full=np.concatenate(waves);sf.write(ROOT/'audio/narration-full.wav',full,rate,subtype='PCM_16')
    (ROOT/'timeline.json').write_text(json.dumps({'duration':len(full)/rate,'segments':timeline,'fps':25,'sample_rate':rate,'text_unchanged':True},ensure_ascii=False,indent=2),encoding='utf-8')
    # 字幕按实际合成单元确定边界；单元内按字宽分段，是初稿近似对齐。
    header='[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,Microsoft YaHei,42,&H00FFFFFF,&H00FFFFFF,&H003B3A26,&H003B3A26,1,0,0,0,100,100,0,0,1,0,0,2,100,100,70,1\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    ass=[];srt=[];subtitle_idx=0
    for idx,s in enumerate(timeline):
        card=make_card(s,idx,len(timeline));s['card']=str(card)
        chunks=wrap(s['text'],font(42),1580);total=sum(len(x) for x in chunks);pos=s['start']
        for j,line in enumerate(chunks):
            end=s['speech_end'] if j==len(chunks)-1 else pos+(s['speech_end']-s['start'])*len(line)/total
            clean=line.replace('{','').replace('}','').replace('\\',' ')
            # 独立矢量圆角底板，避免方形字幕背景或遮住步骤内容。
            w=round(font(42,True).getlength(clean))+60;l=(1920-w)//2;r=l+w;t=953;b=1030;k=14
            shape=f'm {l+k} {t} l {r-k} {t} b {r} {t} {r} {t} {r} {t+k} l {r} {b-k} b {r} {b} {r} {b} {r-k} {b} l {l+k} {b} b {l} {b} {l} {b} {l} {b-k} l {l} {t+k} b {l} {t} {l} {t} {l+k} {t}'
            ass.append(f'Dialogue: 0,{ass_time(pos)},{ass_time(end)},Default,,0,0,0,,{{\\an7\\pos(0,0)\\p1\\bord0\\shad0\\1c&H3B3A26&}}{shape}{{\\p0}}')
            ass.append(f'Dialogue: 1,{ass_time(pos)},{ass_time(end)},Default,,0,0,0,,{clean}')
            subtitle_idx+=1
            def stamp(t):
                ms=round(t*1000);return f'{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}'
            srt.append(f'{subtitle_idx}\n{stamp(pos)} --> {stamp(end)}\n{line}\n');pos=end
    (ROOT/'subtitles.ass').write_text(header+'\n'.join(ass),encoding='utf-8-sig')
    (ROOT/'subtitles.srt').write_text('\n'.join(srt),encoding='utf-8-sig')
    (ROOT/'timeline.json').write_text(json.dumps({'duration':len(full)/rate,'segments':timeline,'fps':25,'sample_rate':rate,'text_unchanged':True},ensure_ascii=False,indent=2),encoding='utf-8')
    files=[]
    for idx,s in enumerate(timeline):
        if s['chapter'] in [1,9]:continue
        target=ROOT/'renders'/f'unit-{idx:03d}.mp4';count=round(s['end']*25)-round(s['start']*25)
        digest=hashlib.sha256(Path(s['card']).read_bytes()).hexdigest();hashfile=target.with_suffix('.sha256')
        if not target.exists() or not hashfile.exists() or hashfile.read_text()!=digest:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-loop','1','-i',s['card'],'-frames:v',str(count),'-r','25','-c:v','libx264','-preset','veryfast','-crf','19','-tune','stillimage','-pix_fmt','yuv420p','-an',str(target)],check=True)
            hashfile.write_text(digest)
        files.append({'index':idx,'file':str(target),'frames':count})
        if idx%5==0:print(f'CARD_RENDER {idx}/{len(timeline)}',flush=True)
    (ROOT/'renders/card-clips.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
    contact=Image.new('RGB',(1280,math.ceil(len(timeline)/4)*195),'#202d2c');d=ImageDraw.Draw(contact)
    for i,s in enumerate(timeline):
        x=i%4*320;y=i//4*195;pic=Image.open(s['card']).resize((320,180));contact.paste(pic,(x,y));d.text((x+5,y+176),f'{i:02d} {s["start"]:.1f}s',font=font(13),fill='white')
    contact.save(ROOT/'qa/all-cards.jpg',quality=93)
    print(json.dumps({'duration':len(full)/rate,'units':len(timeline),'subtitle_lines':subtitle_idx,'peak':float(np.abs(full).max())}),flush=True)
if __name__=='__main__':main()
