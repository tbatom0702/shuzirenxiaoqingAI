"""M2物件叙事扩展至九章；先渲染画面，人物另行同步合成。"""
import importlib.util,json,math,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('narrative',ROOT/'scripts/narrative.py');n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
c=n.c;D1=ROOT.parent/'Codex入门_D1_20261201';M1=ROOT.parent/'Codex动效试段_M1_20261202'
timeline=json.loads((D1/'timeline.json').read_text(encoding='utf-8'));segments=timeline['segments']

def win(title,lines,w=1080,h=470,highlight=None):
    im=n.window_frame(title,w,h);d=ImageDraw.Draw(im)
    for j,(a,b) in enumerate(lines):
        y=94+j*88
        if j==highlight:d.rounded_rectangle((25,y-10,w-25,y+70),radius=13,fill='#edf3e9',outline=n.AMBER,width=3)
        n.txt(im,a,(48,y),30,True)
        n.txt(im,b,(48,y+43),22,False,'#60746e')
    return im

def notebook(title,lines,active=-1,w=430):
    im=n.paper(w,440,'#fff4dc',31).copy();d=ImageDraw.Draw(im)
    for x in range(35,w-15,48):d.arc((x-8,-8,x+10,30),0,340,fill='#827c67',width=4)
    n.txt(im,title,(35,53),33,True)
    for j,text in enumerate(lines):
        y=135+j*71
        if j==active:d.rounded_rectangle((20,y-12,w-20,y+46),radius=10,fill='#e6dfc0')
        n.txt(im,text,(35,y),26)
        d.line((35,y+47,w-35,y+47),fill='#d6ceb4',width=1)
    return im

def marker(im,text,xy,t,start,w=290):n.mount(im,n.paper_tag(text,width=w),(xy[0],min(xy[1],800)),w,angle=1,opacity=n.p(t,start,start+.45))

def account(im,t,s):
    n.heading(im,'先选入口，再核对登录方式','桌面端 / 终端 / 编辑器扩展')
    if s['local_index']<2:
        panel=win('使用入口 · 图解',[('桌面端','本片以Windows桌面端为主'),('CLI 终端','用命令行处理项目'),('IDE 扩展','在编辑器内使用')],1000,445,0)
        q=1 if s['local_index'] else n.p(t,0,1.0);n.mount(im,panel,(n.lerp(510,470,q),n.lerp(390,355,q)),n.lerp(910,1050,q))
        n.mount(im,n.note('先从一个入口开始','本片：Windows桌面端'),(1555,420),240,angle=-4,opacity=1 if s['local_index'] else n.p(t,.3,.8))
    else:
        a=notebook('ChatGPT 账号',['按账号方案使用','核对当前可用功能','查看账号用量'],0,520)
        b=notebook('API Key',['按API规则计费','核对API余额','核对API使用方式'],0,520)
        n.mount(im,a,(500,365),500,angle=-2);n.mount(im,b,(1130,365),500,angle=2)
        if '混' in s['text'] or s['local_index']>=4:
            marker(im,'分别核对两种用量',(850,825),t,.2,410)
        else:marker(im,'两种登录方式',(850,825),t,.2,410)
    n.txt(im,'官方资料图解 · 非实际登录操作录屏',(472,875),20,False,'#eadfc6')

def configuration(im,t,s):
    j=s['local_index'];n.heading(im,'文件夹、模型和权限，逐项确认','实际目录画面 + 设置提示图解')
    n.mount(im,n.file_window(1 if j else n.p(t,.5,2.8)),(465,355),1000)
    for k,(a,b) in enumerate([('工作目录','确认选对项目'),('模型与思考','先用可用默认设置'),('访问与审批','范围与询问分别检查')]):
        tag=n.paper_tag(a,b,280);n.mount(im,tag,(1510,355+k*160),280,angle=(k-1)*1.2,opacity=1 if j else n.p(t,.15+k*.2,.6+k*.2))
        if k==(0 if j<2 else 1 if j<4 else 2):
            d=ImageDraw.Draw(im);d.line((1510,493+k*160,1782,493+k*160),fill=n.PALE,width=3)

def environment(im,t,s):
    n.heading(im,'按项目需要，打开工具箱','先检查已有工具，缺什么再补什么')
    j=s['local_index'];tools=[('Git','记录改动与回退'),('Node.js','网页项目按需使用'),('Python','脚本项目按需使用'),('WSL2','可选工作环境')]
    active=1 if j<2 else 0 if j==2 else 3 if j==5 else 2
    n.mount(im,n.folder_back(),(485,470),430,angle=-4)
    front=n.folder_front().copy();ImageDraw.Draw(front).rounded_rectangle((46,74,390,183),radius=8,fill='#f4e8c9');n.txt(front,'项目工具箱',(65,110),36,True)
    n.mount(im,front,(485,580),430,angle=-4)
    for k,(a,b) in enumerate(tools):
        x=1030+(k%2)*390;y=355+(k//2)*230
        tag=n.paper_tag(a,b,340);q=1 if j else n.p(t,k*.17,.5+k*.17)
        n.mount(im,tag,(x,y+25*(1-q)),340,angle=(-1 if k%2 else 1)*2,opacity=q)
        if k==active:
            d=ImageDraw.Draw(im);d.rounded_rectangle((x-8,y-8,x+348,y+151),radius=19,outline=n.PALE,width=3)
    marker(im,'本示例：HTML / CSS / JavaScript',(1000,823),t,.7,650)

def task(im,t,s):
    n.heading(im,'把任务一次说清楚','目标、资料、限制、完成标准')
    n.mount(im,n.task_window(1 if s['local_index'] else n.p(t,.15,min(2.2,max(.8,s['end']-s['start']-.3)))),(470,355),1020)
    lines=['做什么','相关文件或报错','不使用外部服务','添加/完成/删除/保存']
    k=min(3,max(0,s['local_index']-1));n.mount(im,notebook('任务四要素',lines,k,285),(1530,360),280,angle=-3)

def rules(im,t,s):
    n.heading(im,'工作说明与工具设置，分开保存','AGENTS.md 提供指导，访问边界由权限控制')
    j=s['local_index']
    a=notebook('AGENTS.md',['使用中文沟通','项目运行与检查方法','说明尚未验证的部分'],min(2,j//2),490)
    b=notebook('config.toml',['模型及思考设置','访问与审批设置','按需配置工具连接'],0 if j<4 else 1,490)
    n.mount(im,a,(490,360),490,angle=-2);n.mount(im,b,(1120,360),490,angle=2)
    if j>=3:marker(im,'项目说明 ≠ 权限隔离',(810,824),t,.25,600)
    n.txt(im,'文件用途示意 · 未修改全局配置',(482,875),20,False,'#eadfc6')

def validation(im,t,s):
    n.heading(im,'打开真实结果，逐项验收','添加 → 勾选 → 删除 → 刷新后核对')
    # 将已有实际操作片段作为主画面，清单是讲解标注。
    screenshot='demo-empty.png' if t<4 else 'demo-added.png' if t<12 else 'demo-checked.png' if t<18 else 'demo-deleted.png'
    n.mount(im,n.demo_window(screenshot),(470,355),800)
    n.mount(im,n.checklist(min(4,max(0,(t-5)/4))),(1340,340),390,angle=-2)
    if t>21:marker(im,'先备份，再修改',(1340,770),t,21,390)

def troubleshooting(im,t,s):
    n.heading(im,'遇到问题，先定位再处理','先看原始报错，不急着重装')
    j=s['local_index']
    if j<5:
        cases=[('登录异常','账号 / 网络 / 原始报错'),('文件不见','工作目录 / 访问权限'),('命令缺失','项目运行环境'),('额度不足','账号用量页面')]
        k=min(j,3);a,b=cases[k]
        panel=win('排查路径 · 图解',[(a,b),('把问题说具体','提供复现步骤和实际结果'),('检查已有环境','按原因处理，避免重复安装')],1000,445,0)
        n.mount(im,panel,(470,355),1015)
        n.mount(im,n.note('排查记录',a),(1530,410),255,angle=-4)
    else:
        n.mount(im,notebook('Skills',['保存重复工作流程','按任务需要添加','第一个项目无需全配'],0,500),(500,365),500,angle=-2)
        n.mount(im,notebook('MCP',['连接外部工具','按需要连接与授权','第一个项目无需全配'],0,500),(1130,365),500,angle=2)
    n.txt(im,'说明图解 · 未伪造账号报错或客户端操作',(476,875),20,False,'#eadfc6')

def opening(im,t,s):
    if t<5:n.overview(im,t)
    elif t<12.08:n.preview(im,t-5)
    else:n.comparison(im,t-12.08)
def closing(im,t,s):
    if t<4.9:n.configuration(im,t)
    elif t<6.5:n.input_scene(im,t-4.9)
    elif t<8.52:n.acceptance(im,t-6.5)
    else:n.result_scene(im,t-8.52)

def main():
    background=Image.open(M1/'qa/模糊书房背景.png').convert('RGBA')
    mask=Image.new('L',(1200,1200));ImageDraw.Draw(mask).ellipse((0,0,1199,1199),fill=255);mask.resize((300,300),Image.Resampling.LANCZOS).save(ROOT/'renders/circle-mask.png')
    # 人物边框与阴影尺寸、位置完全沿用M2，圆内稍后叠加对应章节人物。
    shade=Image.new('RGBA',(360,360));ImageDraw.Draw(shade).ellipse((24,24,336,336),fill=(10,12,23,100));shade=shade.filter(n.ImageFilter.GaussianBlur(12))
    fn={1:opening,2:account,3:configuration,4:environment,5:task,6:rules,7:validation,8:troubleshooting,9:closing}
    manifests=[]
    for chapter in range(1,10):
        items=[s for s in segments if s['chapter']==chapter];start=items[0]['start'];end=items[-1]['end'];frames=round((end-start)*25)
        target=ROOT/'renders'/f'chapter-{chapter:02d}-graphics.mp4'
        if target.exists():continue
        cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','25','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','2',str(target)]
        with (ROOT/'renders'/f'chapter-{chapter:02d}-graphics.err.log').open('w') as err:
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
            samples={round((s['start']+s['end'])/2*25)-round(start*25) for s in items}
            for i in range(frames):
                absolute=start+i/25;s=next((x for x in items if x['start']<=absolute<x['end']),items[-1]);im=background.copy()
                n.txt(im,'小青的 AI 实用课',(76,67),28,True,c.WHITE);n.txt(im,'CODEX / '+s['chapter_title'][3:],(460,112),24,False,c.MUTED)
                n.txt(im,'人物为 AI 生成',(1580,74),23,False,c.MUTED)
                local=i/25
                # 非章节连续演示的镜头只在配音单元边界重排，在内部留出阅读停顿。
                motion_t=local if chapter in [1,7,9] else absolute-s['start']
                fn[chapter](im,motion_t,s)
                im.alpha_composite(shade,(40,660));ImageDraw.Draw(im).ellipse((63,683,377,997),fill=c.WHITE)
                n.txt(im,'小青 · Serena',(220,1014),24,True,c.WHITE,center=True)
                c.subtitles(im,absolute,items)
                d=ImageDraw.Draw(im);d.rounded_rectangle((460,1041,1760,1045),radius=2,fill=(255,255,255,45));d.rounded_rectangle((460,1041,460+1300*absolute/timeline['duration'],1045),radius=2,fill=c.SOFT)
                if i in samples:im.convert('RGB').save(ROOT/'qa'/f'chapter-{chapter:02d}-sample-{i:04d}.jpg',quality=95)
                proc.stdin.write(im.convert('RGB').tobytes())
            proc.stdin.close();assert proc.wait()==0
        manifests.append({'chapter':chapter,'graphics':str(target),'frames':frames});print(json.dumps(manifests[-1],ensure_ascii=True),flush=True)
    (ROOT/'renders/graphics-complete.json').write_text(json.dumps({'chapters':9},indent=2),encoding='utf-8')
if __name__=='__main__':main()
