import io, json, struct, zlib, html, re, uuid, os, glob, math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import piexif,sys,pixel,subprocess,functools
@functools.lru_cache(1)
def reader_python():
 for exe in (sys.executable,'.venv/reader/bin/python'):
  try:
   subprocess.run([exe,'-c','import c2pa;assert c2pa.Reader and c2pa.Context'],capture_output=True,timeout=8,check=True)
   return exe
  except Exception:pass

Image.MAX_IMAGE_PIXELS=24000000
LANCZOS=getattr(getattr(Image,'Resampling',Image),'LANCZOS',Image.BICUBIC)

@functools.lru_cache(1)
def _resolve_font():
 env_font=os.getenv('CJK_FONT','').strip()
 candidates=[]
 if env_font:candidates.append((env_font,('SC','Medium')))
 candidates.append(('/System/Library/Fonts/PingFang.ttc',('PingFang SC','Medium')))
 for p in sorted(glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc'),reverse=True):
  candidates.append((p,('PingFang SC','Medium')))
 candidates+=[
  ('/System/Library/Fonts/Hiragino Sans GB.ttc',('Hiragino Sans GB','W6')),
  ('/System/Library/Fonts/STHeiti Medium.ttc',('Heiti SC','Medium')),
  ('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc',('SC','Medium')),
  ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',('SC','Regular')),
  ('/usr/share/fonts/noto-cjk/NotoSansCJK-Medium.ttc',('SC','Medium')),
  ('/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc',('SC','Regular')),
  ('/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',('SC','Regular')),
  ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',None),
  ('/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc',None),
 ]
 for path,pref in candidates:
  if not path or not os.path.exists(path):continue
  best=0
  if pref:
   fam_hint,style_hint=pref
   for idx in range(20):
    try:
     fam,style=ImageFont.truetype(path,24,index=idx).getname()
    except Exception:
     break
    if fam_hint in fam and style_hint in style:
     return path,idx
    if fam_hint in fam and best==0:
     best=idx
  return path,best
 return '',0

FONT,_FONT_INDEX=_resolve_font()
if not FONT:FONT=os.getenv('CJK_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')

def _load_font(px):
 path,idx=_resolve_font()
 if path:
  try:return ImageFont.truetype(path,px,index=idx)
  except Exception:pass
 return ImageFont.load_default()

def _split_badge_lines(msg):
 if ' · ' in msg:
  a,b=msg.split(' · ',1)
  if a.strip() and b.strip():return [a.strip(),b.strip()]
 if '·' in msg:
  a,b=msg.split('·',1)
  if a.strip() and b.strip():return [a.strip(),b.strip()]
 mid=len(msg)//2
 for delta in range(0,max(1,mid)):
  for pos in (mid+delta,mid-delta):
   if 0<pos<len(msg) and msg[pos]==' ':
    return [msg[:pos].strip(),msg[pos+1:].strip()]
 return [msg[:mid].strip(),msg[mid:].strip()]

def _star_points(cx,cy,r_outer,r_inner,steps=8):
 pts=[]
 for i in range(4):
  a0=i*math.pi/2-math.pi/2
  a1=a0+math.pi/2
  p0=(cx+r_outer*math.cos(a0),cy+r_outer*math.sin(a0))
  p2=(cx+r_outer*math.cos(a1),cy+r_outer*math.sin(a1))
  am=(a0+a1)/2
  p1=(cx+r_inner*math.cos(am),cy+r_inner*math.sin(am))
  for k in range(steps):
   t=k/steps
   u=1-t
   x=u*u*p0[0]+2*u*t*p1[0]+t*t*p2[0]
   y=u*u*p0[1]+2*u*t*p1[1]+t*t*p2[1]
   pts.append((x,y))
 return pts

def _draw_explicit_badge(im,a,side='right',size=5,badge_text=''):
 base=im.convert('RGBA')
 w,h=base.size
 short=min(w,h)
 custom=re.sub(r'[\x00-\x1f\r\n]+',' ',str(badge_text or '')).strip()[:60]
 if custom:
  msg=custom
 else:
  prefix={'1':'AI 生成','2':'可能 AI 生成','3':'疑似 AI 生成'}[a['Label']]
  producer=a['ContentProducer'].strip()
  brand='墨以文化' if (not producer or producer=='江岸区墨以文化') else producer
  msg=f'{prefix} · {brand}'
 margin=max(16,round(short*0.03))
 margin=min(margin,max(4,w//10),max(4,h//10))
 max_w=max(64,w-2*margin)
 max_h=max(32,h-2*margin)
 size_pct=max(5.0,min(10.0,float(size)))
 s=max(14,round(short*max(5.3,size_pct)/100))
 SS=2

 def measure(lines,fs):
  f_hi=_load_font(fs*SS)
  bboxes=[f_hi.getbbox(ln) for ln in lines]
  widths=[(bb[2]-bb[0])/SS for bb in bboxes]
  heights=[(bb[3]-bb[1])/SS for bb in bboxes]
  line_gap=max(3,round(fs*0.22)) if len(lines)>1 else 0
  text_w=max(widths) if widths else fs
  text_h=sum(heights)+line_gap*(len(lines)-1)
  icon_d=round(fs*(1.14 if len(lines)==1 else 1.38))
  pad_l=max(10,round(fs*0.46))
  pad_r=max(12,round(fs*0.58))
  gap_icon=max(7,round(fs*0.34))
  gap_div=max(8,round(fs*0.38))
  pad_y=max(6,round(fs*(0.34 if len(lines)==1 else 0.30)))
  pill_w=round(pad_l+icon_d+gap_icon+1+gap_div+text_w+pad_r)
  pill_h=max(round(text_h+pad_y*2),round(icon_d+pad_y*1.35))
  return dict(lines=lines,fs=fs,f_hi=f_hi,bboxes=bboxes,widths=widths,heights=heights,
              line_gap=line_gap,text_w=text_w,text_h=text_h,icon_d=icon_d,
              pad_l=pad_l,pad_r=pad_r,gap_icon=gap_icon,gap_div=gap_div,pad_y=pad_y,
              pill_w=pill_w,pill_h=pill_h)

 lay=measure([msg],s)
 if lay['pill_w']>max_w:
  two=_split_badge_lines(msg)
  lay2=measure(two,s)
  if lay2['pill_w']<lay['pill_w']:lay=lay2
 while (lay['pill_w']>max_w or lay['pill_h']>max_h) and s>11:
  scale=min(max_w/max(1,lay['pill_w']),max_h/max(1,lay['pill_h']),0.92)
  ns=max(11,int(s*scale))
  if ns==s:ns=s-1
  s=ns
  lay=measure(lay['lines'],s)

 pill_w,pill_h=min(lay['pill_w'],w-2*margin),min(lay['pill_h'],h-2*margin)
 x0=margin if side=='left' else w-margin-pill_w
 y0=h-margin-pill_h
 radius=pill_h//2 if len(lay['lines'])==1 else max(12,round(s*0.55))

 # Sample local average luminance behind the capsule for adaptive contrast
 sample_rgb=base.crop((x0,y0,x0+pill_w,y0+pill_h)).convert('RGB').resize((16,8),Image.BILINEAR)
 px_data=list(sample_rgb.getdata())
 lum=sum(0.299*r+0.587*g+0.114*b for r,g,b in px_data)/max(1,len(px_data))
 dark_bg=lum<78

 sp=max(10,round(s*0.48))
 rx0,ry0=max(0,x0-sp),max(0,y0-sp)
 rx1,ry1=min(w,x0+pill_w+sp),min(h,y0+pill_h+sp)
 rw,rh=rx1-rx0,ry1-ry0
 bx,by=x0-rx0,y0-ry0

 # Layer 1: Soft outer drop shadow at 1x
 sh_off=max(2,round(s*0.10))
 sh_blur=max(4.0,s*0.28)
 shadow=Image.new('RGBA',(rw,rh),(0,0,0,0))
 sd=ImageDraw.Draw(shadow)
 sh_alpha=115 if dark_bg else 86
 sd.rounded_rectangle((bx,by+sh_off,bx+pill_w-1,by+pill_h-1+sh_off),radius=radius,fill=(5,9,16,sh_alpha))
 shadow=shadow.filter(ImageFilter.GaussianBlur(radius=sh_blur))

 # Layer 2: Real frosted glass Gaussian blur clipped to 2x-antialiased capsule mask
 bg_crop=base.crop((rx0,ry0,rx1,ry1))
 bg_blur=bg_crop.filter(ImageFilter.GaussianBlur(radius=max(5.0,short*0.013)))
 mask_hi=Image.new('L',(rw*SS,rh*SS),0)
 md=ImageDraw.Draw(mask_hi)
 md.rounded_rectangle((bx*SS,by*SS,(bx+pill_w)*SS-1,(by+pill_h)*SS-1),radius=radius*SS,fill=255)
 mask=mask_hi.resize((rw,rh),LANCZOS)
 frost=Image.new('RGBA',(rw,rh),(0,0,0,0))
 frost.paste(bg_blur,(0,0),mask)

 # Layer 3: 2x supersampled crisp badge overlay (proper Porter-Duff alpha_composite)
 ov_hi=Image.new('RGBA',(rw*SS,rh*SS),(0,0,0,0))
 gd_bg=ImageDraw.Draw(ov_hi)
 x0h,y0h,x1h,y1h=bx*SS,by*SS,(bx+pill_w)*SS-1,(by+pill_h)*SS-1
 rad_h=radius*SS

 # Frosted obsidian / lifted slate glass fill
 fill_col=(24,30,42,208) if dark_bg else (16,21,29,192)
 gd_bg.rounded_rectangle((x0h,y0h,x1h,y1h),radius=rad_h,fill=fill_col)

 # Foreground vector & text layer composited over capsule tint (prevents alpha holes)
 fg_hi=Image.new('RGBA',(rw*SS,rh*SS),(0,0,0,0))
 gd=ImageDraw.Draw(fg_hi)

 # Subtle inner top highlight for glass depth
 hi_col=(255,255,255,72) if dark_bg else (255,255,255,54)
 gd.line((x0h+rad_h,y0h+SS,x1h-rad_h,y0h+SS),fill=hi_col,width=SS)

 # Crisp 1px outer glass rim
 rim_col=(244,232,204,128) if dark_bg else (255,255,255,92)
 gd.rounded_rectangle((x0h,y0h,x1h,y1h),radius=rad_h,outline=rim_col,width=SS)

 # Left vector AI emblem: delicate thin ring + concave 4-point star + micro-sparkle
 ic_cx=(bx+lay['pad_l']+lay['icon_d']/2)*SS
 ic_cy=(by+pill_h/2)*SS
 ic_r=(lay['icon_d']/2)*SS
 ring_fill=(134,227,201,44) if not dark_bg else (238,224,188,44)
 ring_stroke=(182,236,222,225) if not dark_bg else (244,230,196,235)
 gd.ellipse((ic_cx-ic_r,ic_cy-ic_r,ic_cx+ic_r,ic_cy+ic_r),fill=ring_fill,outline=ring_stroke,width=max(2,round(SS*1.15)))

 star_pts=_star_points(ic_cx-ic_r*0.04,ic_cy+ic_r*0.03,ic_r*0.64,ic_r*0.14,steps=8)
 star_col=(236,252,248,255) if not dark_bg else (254,248,236,255)
 gd.polygon(star_pts,fill=star_col)

 # Micro-sparkle accent at top-right inside ring
 ms_cx,ms_cy=ic_cx+ic_r*0.42,ic_cy-ic_r*0.40
 ms_r=max(1.8,ic_r*0.16)
 gd.polygon(_star_points(ms_cx,ms_cy,ms_r,ms_r*0.22,steps=4),fill=ring_stroke)

 # Vertical hairline divider
 div_x=round((bx+lay['pad_l']+lay['icon_d']+lay['gap_icon'])*SS)
 div_pad=round(pill_h*0.24*SS)
 gd.line((div_x,y0h+div_pad,div_x,y1h-div_pad),fill=(255,255,255,82),width=SS)

 # Crisp CJK typography
 tx_left=(bx+lay['pad_l']+lay['icon_d']+lay['gap_icon']+1+lay['gap_div'])*SS
 cur_y=(by+(pill_h-lay['text_h'])/2)*SS
 txt_col=(252,253,255,255)
 for ln,bb,lh in zip(lay['lines'],lay['bboxes'],lay['heights']):
  draw_x=tx_left-bb[0]
  draw_y=cur_y-bb[1]
  gd.text((draw_x,draw_y),ln,font=lay['f_hi'],fill=txt_col)
  cur_y+=(lh+lay['line_gap'])*SS

 ov_hi=Image.alpha_composite(ov_hi,fg_hi)
 ov=ov_hi.resize((rw,rh),LANCZOS)

 # Composite onto local region then back into base image (preserving exact original dimensions)
 patch=bg_crop.copy()
 patch=Image.alpha_composite(patch,shadow)
 patch=Image.alpha_composite(patch,frost)
 patch=Image.alpha_composite(patch,ov)
 base.paste(patch,(rx0,ry0))
 return base
FIELDS='Label ContentProducer ProduceID ReservedCode1 ContentPropagator PropagateID ReservedCode2'.split()
def fields(d):
 a={k:str(d.get(k,'')).strip() for k in FIELDS}
 a['Label']=a['Label'] or '1'
 a['ContentProducer']=a['ContentProducer'] or '江岸区墨以文化'
 a['ProduceID']=a['ProduceID'] or uuid.uuid4().hex
 a['ContentPropagator']=a['ContentPropagator'] or a['ContentProducer']
 a['PropagateID']=a['PropagateID'] or a['ProduceID']
 if a['Label'] not in ('1','2','3') or any(len(v)>180 or re.search(r'[\x00-\x1f]',v) for v in a.values()):raise ValueError('字段无效')
 return a
def openim(b):
 im=Image.open(io.BytesIO(b),formats=['JPEG','PNG','WEBP'])
 if im.width*im.height>24000000 or max(im.size)>14000 or getattr(im,'is_animated',False):raise ValueError('仅限 2400 万像素内静态图片')
 im.load()
 return im
def encode(im,fmt,**kw):
 f=io.BytesIO(); im.save(f,fmt,quality=95,**kw);return f.getvalue()
def png(k,d):
 return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
def riff(k,d):
 return k+struct.pack('<I',len(d))+d+b'\0'*(len(d)%2)
def jpg(k,d):
 return b'\xff'+bytes([k])+struct.pack('>H',len(d)+2)+d
def chunks(b,fmt):
 p={'JPEG':2,'PNG':8,'WEBP':12}[fmt]
 while p<len(b):
  if fmt=='JPEG':
   if b[p:p+1]!=b'\xff':raise ValueError('JPEG 段异常')
   k=b[p+1]
   if k==255:p+=1;continue
   if k in (218,217):break
   n=int.from_bytes(b[p+2:p+4],'big')
   if n<2:raise ValueError('JPEG 长度异常')
   e=p+n+2;d=b[p+4:e]
  elif fmt=='PNG':
   n=int.from_bytes(b[p:p+4],'big');k=b[p+4:p+8];d=b[p+8:p+8+n];e=p+12+n
  else:
   k=b[p:p+4];n=int.from_bytes(b[p+4:p+8],'little');d=b[p+8:p+8+n];e=p+8+n+n%2
  if e>len(b):raise ValueError('数据截断')
  yield k,d,b[p:e]
  p=e
def ancillary(k,fmt):
 if fmt=='JPEG':return 225<=k<=239 or k==254
 if fmt=='PNG':return k[:1].islower() and k not in (b'tRNS',b'bKGD',b'hIST')
 return k not in (b'VP8X',b'VP8 ',b'VP8L',b'ALPH')
def write(b,a,side='',size=5,blind=False,badge_text=''):
 im=openim(b);fmt=im.format;w,h=im.size
 old=list(chunks(b,fmt))
 if (blind or side) and pixel.transform(im):raise ValueError('已存在像素标识，仅允许追加元数据')
 if side:
  if im.getexif().get(274,1)!=1:raise ValueError('方向标记特殊，仅支持追加隐式字段')
  im=_draw_explicit_badge(im,a,side=side,size=size,badge_text=badge_text)
 if blind:im=pixel.transform(im,a['ProduceID'])
 if side or blind:
  b=encode(im.convert('RGB') if fmt=='JPEG' else im,fmt,**({'lossless':True} if blind and fmt=='WEBP' else {}))
  if blind and pixel.transform(openim(b))!='MY25:'+pixel.payload(a['ProduceID'])[5:].hex():raise ValueError('盲水印读回失败')
 raw=json.dumps({'AIGC':a},ensure_ascii=False,separators=(',',':')).encode()
 xmp=('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description rdf:about="" xmlns:aigc="http://www.tc260.org.cn/ns/AIGC/1.0/"><aigc:AIGC>'+html.escape(raw.decode(),quote=False)+'</aigc:AIGC></rdf:Description></rdf:RDF></x:xmpmeta>').encode()
 keep=b''.join(t for k,d,t in old if ancillary(k,fmt)) if side or blind else b''
 if fmt=='JPEG':
  add=jpg(225,b'http://ns.adobe.com/xap/1.0/\0'+xmp)+jpg(254,raw)
  if not any(d.startswith(b'Exif') for k,d,t in old):
   add+=jpg(225,piexif.dump({'Exif':{37510:b'UNICODE\0'+raw.decode().encode('utf-16-be')}}))
  return b[:2]+keep+add+b[2:]
 if fmt=='PNG':
  add=png(b'iTXt',b'AIGC'+bytes(5)+raw)+png(b'iTXt',b'XML:com.adobe.xmp'+bytes(5)+xmp)
  return b[:33]+keep+add+b[33:]
 main=b'';flags=4 | (16 if 'A' in im.getbands() else 0)
 for k,d,t in chunks(b,fmt):
  if k==b'VP8X':flags|=d[0]
  else:main+=t
 if any(k==b'EXIF' for k,d,t in old):flags|=8
 if any(k==b'ICCP' for k,d,t in old):flags|=32
 head=bytes([flags,0,0,0])+(im.width-1).to_bytes(3,'little')+(im.height-1).to_bytes(3,'little')
 body=b'WEBP'+riff(b'VP8X',head)+main+keep+riff(b'XMP ',xmp)
 return b'RIFF'+struct.pack('<I',len(body))+body
def metadata(b):
 import subprocess
 im=openim(b);parts=[];records=[];layers=[];proof=[];jumb=False
 for k,d,t in chunks(b,im.format):
  if not ancillary(k,im.format):continue
  layers.append(('APP'+str(k-224) if k!=254 else 'COM') if isinstance(k,int) else k.decode('ascii','replace'))
  if k in (b'caBX',b'C2PA') or b'jumb' in d or (k==235 and b'c2pa' in d):jumb=True
  parts.append(d.decode('utf8','ignore'))
  if b'UNICODE\0' in d:parts.append(d.split(b'UNICODE\0',1)[1].decode('utf-16-be','ignore'))
 for k,v in im.info.items():
  if isinstance(v,str):parts.append(k+' '+v)
 if 'exif' in im.info:
  try:
   comment=piexif.load(im.info['exif'])['Exif'].get(37510,b'')
   if comment.startswith(b'UNICODE\0'):
    for enc in ('utf-16-be','utf-16-le'):parts.append(comment[8:].decode(enc,'ignore'))
  except Exception:pass
 ex=im.getexif();tags=dict(ex);tags.update(ex.get_ifd(34665) if 34665 in ex else {})
 camera={key:str(tags[n])[:80] for n,key in [(271,'Make'),(272,'Model'),(33434,'Exposure'),(33437,'F'),(34855,'ISO'),(37386,'Lens mm')] if n in tags}
 if 34853 in ex:camera['GPS']='存在，坐标不展示'
 credential=None
 if jumb and reader_python():
  try:
   out=subprocess.run([reader_python(),'credentials.py','image/'+im.format.lower()],input=b,capture_output=True,timeout=4)
   credential=json.loads(out.stdout);parts.append(json.dumps([credential['issuer'],credential['subject'],credential['claim_generator'],credential['actions']],ensure_ascii=False))
  except Exception:pass
 text=html.unescape('\n'.join(parts))
 for m in re.finditer(r'\{\s*"(?:AIGC|Label|ContentProducer)"',text):
  try:
   data,end=json.JSONDecoder().raw_decode(text[m.start():m.start()+32768])
   a=data.get('AIGC',data)
   if isinstance(a,dict) and 'Label' in a and a not in records:records.append(a)
  except Exception:pass
 if records:proof.append('GB 45438 · AIGC')
 if re.search('Steps:.*(?:Sampler:|CFG scale:|Seed:)',text,re.I):proof.append('Stable Diffusion · parameters')
 if re.search(r'(?:prompt|workflow).{0,2048}(?:class_type|KSampler|"nodes")',text,re.S):proof.append('ComfyUI · workflow / prompt')
 pattern=r'compositeWithTrainedAlgorithmicMedia|trainedAlgorithmicMedia|GPT[- ]?Image[- ]?\d*|OpenAI|ChatGPT|\bDALL[-· ]?E\b|Firefly|Imagen\b|Gemini|Midjourney|NovelAI|Stable Diffusion|ComfyUI|AI Generated|AI生成|人工智能生成'
 proof+=list(dict.fromkeys(re.findall(pattern,text,re.I)))[:15]
 clues=list(dict.fromkeys(re.findall('Truepic|Adobe|Google|c2pa.actions|c2pa.created|OpenAI|c2pa.signature',text,re.I))) if jumb else []
 return dict(mark=bool(proof),proof=proof,AIGC=records,channels=layers[:35],camera=camera,C2PA={'status':'C2PA 密码学验签通过 · 未评估证书信任链' if credential and credential['verified'] else '检测到 C2PA 声明/测试块 · 未通过或无法验签','claims':clues,'manifest':credential,'demo':'SAMPLE unsigned' in text} if jumb else None)
