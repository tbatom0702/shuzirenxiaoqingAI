from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
r=Path(__file__).resolve().parents[1]/'qa'
files=sorted(r.glob('chapter-*-sample-*.jpg'));f=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for start in range(0,len(files),9):
    b=Image.new('RGB',(1440,870),'#263d40');d=ImageDraw.Draw(b)
    for j,p in enumerate(files[start:start+9]):
        x=j%3*480;y=j//3*290;b.paste(Image.open(p).resize((480,270)),(x,y));d.text((x+3,y+270),p.stem,font=f,fill='white')
    b.save(r/f'graphics-review-{start//9+1:02d}.jpg',quality=95)
print(len(files))
