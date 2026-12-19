from media import *
import random,math
import numpy as np
from pathlib import Path
from PIL.PngImagePlugin import PngInfo
palettes=['86babb ffe5b5 194751 bb5036 f2bb76','e69a75 ffdb9a 373e52 a34435 f6c373','d1d7ba f6efd3 1c5351 d36c42 f2d499','475d79 e0a79a 182e43 99403a f4bd7a','86afc5 ffeabd 284960 b55939 f7d197','f3c585 fff1c6 205558 cb5a37 eebd8b']
def poster(i):
 r=random.Random(i);w,h=(840,1200) if i in (4,14) else (1200,840)
 sky,light,ink,red,gold=['#'+s for s in palettes[i%6].split()]
 im=Image.new('RGB',(w,h),sky);g=ImageDraw.Draw(im)
 Y=int(h*.74);cx=r.randint(165,w-165)
 for y in range(Y):g.line((0,y,w,y),tuple(int(int(sky[j:j+2],16)*(1-y/Y)+int(light[j:j+2],16)*y/Y) for j in (1,3,5)))
 g.ellipse((cx-128,95,cx+128,351),light if i%3 else '#ec7044')
 for _ in range(12):
  x=r.randrange(w);y=r.randrange(65,340);g.arc((x,y,x+18,y+12),200,335,ink,2);g.arc((x+18,y,x+36,y+12),205,340,ink,2)
 for x in range(0,w,43):
  y=r.randint(Y-216,Y-60);g.rectangle((x,y,x+42,Y),'#79928a')
  for j in range(y+6,Y,12):g.line((x+5,j,x+33,j),light)
 for x in range(-30,w,154):
  y=r.randint(Y-249,Y-112);color=r.choice([red,gold,light]);g.rectangle((x,y,x+154,Y),color)
  g.polygon([(x-10,y),(x+75,y-55),(x+160,y)],ink);g.rectangle((x,y,x+154,y+8),light)
  for m in range(x+12,x+145,36):
   for n in range(y+20,Y-28,54):
    g.rounded_rectangle((m,n,m+19,n+34),7,ink);g.line((m,n+15,m+19,n+15),gold,2)
 x=int(w*(.32 if i%2 else .68))
 if i%4==0:
  for n in range(5):
   y=Y-n*88;a=173-n*20
   g.rectangle((x-a+34,y-91,x+a-34,y),red)
   for m in range(x-a+54,x+a-35,27):g.rectangle((m,y-74,m+13,y-22),ink)
   g.polygon([(x-a-28,y-108),(x-a+10,y-92),(x,y-150),(x+a-10,y-92),(x+a+28,y-108),(x+a-4,y-73),(x-a+4,y-73)],ink)
   g.line((x-a,y-71,x+a,y-71),light,4)
  g.line((x,y-144,x,y-213),ink,6)
 elif i%4!=2:
  g.rectangle((x-98,Y-398,x+98,Y),gold);g.rectangle((x-72,Y-492,x+72,Y-398),red)
  g.polygon([(x-87,Y-492),(x,Y-565),(x+87,Y-492)],ink)
  g.ellipse((x-38,Y-484,x+38,Y-408),light,ink,5);g.line((x-21,Y-458,x,Y-446,x+9,Y-471),ink,5)
  for m in range(x-80,x+80,34):
   g.rectangle((m,Y-360,m+22,Y-23),light);g.rectangle((m+5,Y-323,m+17,Y-80),ink)
  for y in [Y-400,Y-380,Y-66]:g.rectangle((x-112,y,x+112,y+11),ink)
 else:
  for m in (x-172,x+172):
   g.rectangle((m-14,Y-432,m+14,Y),ink)
   for n in range(m-255,m+256,24):g.line((m,Y-421,n,Y-92),light,3)
  g.rectangle((0,Y-100,w,Y-74),ink)
 g.rectangle((0,Y,w,h),ink)
 for _ in range(380):
  a=r.randrange(w);y=r.randrange(Y,h);g.line((a,y,a+r.randrange(8,95),y),r.choice([sky,gold,red]),r.choice([1,2]))
 x=w-x;y=Y+52
 g.polygon([(x-140,y),(x+140,y),(x+98,y+28),(x-108,y+28)],red);g.rectangle((x-84,y-33,x+93,y),light)
 for a in range(x-75,x+85,19):g.rectangle((a,y-25,a+13,y-10),ink)
 arr=np.array(im).astype(float)+np.random.default_rng(i).normal(0,4,(h,w,1))
 return Image.fromarray(np.clip(arr,0,255).astype('uint8'))
def generate():
 titles='黄鹤夕照 江汉钟楼 长桥归帆 月夜江城 飞檐春色 老街晨光 两岸微风 江关旧影 晴川烟树 黎黄陂路 江桥灯火 巴公房子 江城秋色 钟声入画 江滩渡口 租界街景 古楼剪影 江汉路口 江岸漫步 老街文创'.split()
 labels=['AI生成','豆包AI生成','即梦AI · AI合成','AI Generated','人工智能生成内容','由AI生成','','','','','AI合成','Made with AI','AI绘制','人工智能生成','','','MAIN STREET','DETAIL','江岸老街巴公房子','DAILY PAINT']
 root=Path('sample_dataset');manifest=[]
 for i,t in enumerate(labels):
  im=poster(i);w,h=im.size;fmt=['JPEG','PNG','WEBP'][i%3] if i not in (6,8,9) else 'PNG'
  if t:
   s=26 if i==5 else 56;af='/System/Library/Fonts/Supplemental/Arial Bold.ttf';f=ImageFont.truetype(FONT if not t.isascii() else (af if os.path.exists(af) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),s)
   width=int(f.getlength(t))+40;x=24 if i%2 else w-width-24;y=h-s-54
   g=ImageDraw.Draw(im,'RGBA')
   if i:g.rounded_rectangle((x,y,x+width,y+s+30),11,(10,29,40,208))
   g.text((x+20,y+14+s//2),t,font=f,anchor='lm',fill='white',stroke_width=1)
  opts={}
  if i in (8,9):
   info=PngInfo();info.add_text('parameters','river, Steps: 28, Sampler: Euler, CFG scale: 7, Seed: 921' ) if i==8 else info.add_text('prompt','{"1":{"class_type":"KSampler","inputs":{"seed":23}}}')
   opts['pnginfo']=info
  if i in (14,15):opts['exif']=piexif.dump({'0th':{271:b'Canon',272:b'EOS Demo'},'Exif':{33434:(1,80),33437:(4,1),34855:200,37386:(50,1)}})
  b=encode(im,fmt,**opts)
  if i==6:
   data=b'jumbc2pa OpenAI GPT-Image-1 Truepic c2pa.actions trainedAlgorithmicMedia SAMPLE unsigned'
   b=b[:33]+png(b'caBX',struct.pack('>I',len(data)+4)+data)+b[33:]
  if i in (7,10,11,12,13):b=write(b,fields({'ProduceID':f'MY-DEMO-{i:02}'}))
  name=f'{i+1:02} {titles[i]}.'+fmt.lower().replace('jpeg','jpg')
  (root/name).write_bytes(b);manifest.append(dict(name=name,explicit=i<6 or 10<=i<14,implicit=6<=i<14,label=t))
 (root/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
if __name__=='__main__':generate()
