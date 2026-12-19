import io, json, struct, zlib, html, re, uuid, os
from PIL import Image,ImageDraw,ImageFont
import piexif,sys,pixel,subprocess,functools
@functools.lru_cache(1)
def reader_python():
 for exe in (sys.executable,'.venv/reader/bin/python'):
  try:
   subprocess.run([exe,'-c','import c2pa;assert c2pa.Reader and c2pa.Context'],capture_output=True,timeout=8,check=True)
   return exe
  except Exception:pass

Image.MAX_IMAGE_PIXELS=24000000
FONT='/System/Library/Fonts/STHeiti Medium.ttc'
if not os.path.exists(FONT):FONT=os.getenv('CJK_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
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
def write(b,a,side='',size=5,blind=False):
 im=openim(b);fmt=im.format;w,h=im.size
 old=list(chunks(b,fmt))
 if (blind or side) and pixel.transform(im):raise ValueError('已存在像素标识，仅允许追加元数据')
 if side:
  if im.getexif().get(274,1)!=1:raise ValueError('方向标记特殊，仅支持追加隐式字段')
  s=max(12,round(min(w,h)*max(5,min(10,float(size)))/100))
  font=ImageFont.truetype(FONT,s)
  msg={'1':'AI生成','2':'可能AI生成','3':'疑似AI生成'}[a['Label']]+' · 墨以文化'
  width=int(font.getlength(msg))+s
  if width>w:raise ValueError('图片宽度不足，请调低字号或仅加隐式字段')
  # Extend the lower margin so no existing badge can be covered.
  out=Image.new('RGBA',(w,h+2*s),'#efece2');out.paste(im,(0,0))
  x=0 if side=='left' else w-width
  g=ImageDraw.Draw(out);g.rectangle((x,h,x+width,h+2*s),fill=(8,37,34,238))
  g.text((x+s//2,h+s),msg,font=font,anchor='lm',fill='white')
  im=out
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
