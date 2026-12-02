import json,subprocess,hashlib,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
def ff(args):subprocess.run(['ffmpeg','-nostdin','-v','error']+args,check=True)
def main():
    data=json.loads((ROOT/'timeline.json').read_text(encoding='utf-8'));segments=data['segments']
    clips=[]
    for chapter in range(1,10):
        items=[s for s in segments if s['chapter']==chapter];seconds=items[-1]['end']-items[0]['start'];frames=round(seconds*25)
        out=ROOT/'renders'/f'chapter-{chapter:02d}-final.mp4'
        if chapter in [1,9]:
            label='opening' if chapter==1 else 'closing'
            source=ROOT/'people'/(label+'-synced.mp4')
            if not source.exists():raise FileNotFoundError('尚未完成同步检查的人物片段：'+str(source))
            overlay=Image.new('RGBA',(1920,1080));d=ImageDraw.Draw(overlay)
            def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',n)
            d.rounded_rectangle((75,40,410,95),radius=10,fill='#263a3bed');d.text((94,48),'小青的 AI 实用课',font=font(29),fill='white')
            d.rounded_rectangle((78,210,600,430),radius=16,fill='#f7f4eae8')
            d.text((108,240),'Codex 入门' if chapter==1 else '从一个小任务开始',font=font(51 if chapter==1 else 36),fill='#263a3b')
            d.text((108,330),'配置 · 实践 · 验收' if chapter==1 else '说清楚，再检查结果',font=font(34),fill='#ad562f')
            d.text((1540,50),'人物为 AI 生成',font=font(23),fill='#263a3b')
            png=ROOT/'renders'/(label+'-overlay.png');overlay.save(png)
            ff(['-y','-i',str(source),'-loop','1','-i',str(png),'-filter_complex','[0:v]scale=1920:1080:flags=lanczos,fps=25,tpad=stop_mode=clone:stop_duration=1[v];[v][1:v]overlay=0:0[out]','-map','[out]','-frames:v',str(frames),'-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)])
            clips.append(out)
        elif chapter==7:
            # 真实屏幕录制裁切区域仅包含演示网页，嵌入教程版式。
            base=ROOT/'renders'/f'card-{segments.index(items[0]):03d}.png'
            canvas=Image.open(base).convert('RGB');draw=ImageDraw.Draw(canvas)
            draw.rectangle((1280,810,1830,910),fill='#f7f4ea')
            draw.text((1310,845),'真实录屏 · 操作片段',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',27),fill='#67736c')
            base=ROOT/'renders/live-demo-canvas.png';canvas.save(base)
            ff(['-y','-loop','1','-i',str(base),'-ss','12','-i',str(ROOT/'assets/demo-live.mp4'),'-filter_complex','[1:v]trim=duration=23,setpts=PTS-STARTPTS,scale=800:640,fps=25,tpad=stop_mode=clone:stop_duration=120[demo];[0:v][demo]overlay=265:260[out]','-map','[out]','-frames:v',str(frames),'-an','-r','25','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(out)])
            clips.append(out)
        else:
            clips.extend(ROOT/'renders'/f'unit-{segments.index(s):03d}.mp4' for s in items)
    concat=ROOT/'renders/final-concat.txt';concat.write_text(''.join("file '"+p.as_posix()+"'\n" for p in clips),encoding='utf-8')
    visual=ROOT/'renders/visual-base.mp4'
    ff(['-y','-f','concat','-safe','0','-i',str(concat),'-an','-c','copy',str(visual)])
    output=ROOT/'小青_Codex入门_V2.0-D1.mp4'
    measurement=(ROOT/'qa/loudness-measurement.log').read_text(encoding='utf-8',errors='replace')
    m=json.loads(re.search(r'\{[\s\S]*?\}',measurement).group())
    loudness=f'loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m["input_i"]}:measured_TP={m["input_tp"]}:measured_LRA={m["input_lra"]}:measured_thresh={m["input_thresh"]}:offset={m["target_offset"]}:linear=true'
    # 路径经cwd处理，避免Windows盘符冒号进入滤镜转义。
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(visual),'-i',str(ROOT/'audio/narration-full.wav'),'-vf','ass=subtitles.ass','-map','0:v','-map','1:a','-t',str(data['duration']),'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-af',loudness,'-ar','48000','-movflags','+faststart',str(output)],cwd=ROOT,check=True)
    receipt={'video':str(output),'duration':data['duration'],'canvas':[1920,1080],'fps':25,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'status':'D1待自检与G3确认','music':False,'actual_screen_recording':'assets/demo-live.mp4','known_material_gap':'官方下载页浏览器403，入口/模型/权限主要为官方资料图解，并非完整客户端点击录屏。'}
    (ROOT/'compose-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
