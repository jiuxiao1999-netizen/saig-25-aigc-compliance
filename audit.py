from media import *
from PIL import ImageOps
import subprocess, tempfile, numpy as np, unicodedata, functools
from pathlib import Path
PAT=re.compile(r'(?<![A-Z])(?:A[I1L!|](?:GENERATED|ART|IMAGE|CREATED|GC|生成|合成|作图|绘制|创作|制作|绘画|辅助)|(?:MADEWITH|GENERATEDBY|CREATEDWITH)A[I1L!|]|SYNTHETIC|MIDJOURNEY|DALLE)(?![A-Z])|(?:即梦|豆包|可灵|海螺|疑似|由)A[I1L!|]|人工智能(?:生成|合成)|豆包爱学|通义万相|文心一格|腾讯混元|可图|星流')
def match(t):
 t=unicodedata.normalize('NFKC',t).upper()
 if re.search(r'(?<![A-Z])A[I1L][ .·-]*(?:生成|合成|绘画|绘制|作图)',t):return True
 return PAT.search(re.sub(r'[^A-Z0-9一-鿿!|]','',unicodedata.normalize('NFKC',t).upper()))
from engines import engine,recognize
import pixel

def ocr(b,deep=False):
 im=ImageOps.exif_transpose(openim(b)).convert('RGB')
 w,h=im.size
 regions=[(0,0,1,1)]+[(x,y,.30,.18) for x in (0,.70) for y in (0,.82)]+[(0,y,1,.22) for y in (0,.78)]
 found=[]
 with tempfile.TemporaryDirectory(dir='.tmp') as tmp:
  paths=[];rows=[];backend=engine();scanned=0
  if backend=="unavailable":return [],"OCR 不可用"
  for i,(x,y,u,v) in enumerate(regions):
   crop=im.crop((int(x*w),int(y*h),round((x+u)*w),round((y+v)*h)))
   if not min(crop.size):return [],'图片过小 · OCR 不可用'
   if i:crop=ImageOps.autocontrast(crop.convert('L'),cutoff=1)
   scale=min((960 if backend=="rapidocr" else 1800)/max(crop.size),2 if i else 1)
   crop=crop.resize(tuple(max(1,round(n*scale)) for n in crop.size))
   if backend=='rapidocr':
    scanned+=1
    r_rows=recognize(crop,i)
    rows.extend(r_rows)
    if not deep:
     hit_ok=False
     for ri,t,c,l,r,a,d in r_rows:
      if not match(t):continue
      X=x+l*u;Y=y+r*v;H=d*v;W=a*u
      if round(100*H*h/min(w,h),1)>=5 and c>=.4 and (X<.25 or X+W>.75) and (Y<.25 or Y+H>.75):hit_ok=True;break
     if hit_ok:break
    continue
   path=f'{tmp}/{i}.jpg';crop.save(path,quality=96);paths.append(path)
  try:rows=rows if backend=="rapidocr" else json.loads(subprocess.check_output(['bin/vision_ocr']+paths,timeout=35,stderr=subprocess.DEVNULL))
  except Exception:return [],'Vision 不可用 · 仅元数据与统计，请人工核验'
  for i,t,c,l,r,a,d in rows:
   if not match(t):continue
   x,y,u,v=regions[i];X=x+l*u;Y=y+r*v;H=d*v;W=a*u
   ratio=round(100*H*h/min(w,h),1)
   edge=(X<.25 or X+W>.75) and (Y<.25 or Y+H>.75)
   found.append(dict(text=t,box=[X,Y,W,H],pct=ratio,edge=edge,confidence=round(c,2),ok=ratio>=5 and c>=.4 and edge))
  tag=f'{scanned} 区早停' if backend=='rapidocr' and not deep and scanned<len(regions) else '7 区'
  return sorted(found,key=lambda f:(f['ok'],f['confidence'],f['pct']),reverse=True),('Apple Vision' if backend=='vision' else 'RapidOCR')+' · '+tag
def risk(im,cam):
 a=np.asarray(im.convert('YCbCr').resize((384,384)),float)
 y=a[:,:,0];gy,gx=np.gradient(y);smooth=np.mean(np.hypot(gy,gx)<2)
 res=y[1:-1,1:-1]-(y[2:,1:-1]+y[:-2,1:-1]+y[1:-1,2:]+y[1:-1,:-2])/4
 sig=np.std(res);parity=np.std([res[i::2,j::2].std() for i in range(2) for j in range(2)])
 f=np.abs(np.fft.fftshift(np.fft.fft2(y-y.mean())))**2
 u,v=np.indices(y.shape)-192;high=f[u*u+v*v>140**2].sum()/(1+f.sum())
 chroma=np.abs(np.diff(a[:,:,1:],axis=0)).mean()
 score=sum([smooth>.64,high<.025,sig<4,chroma<2,parity<.08])
 level='低' if len(cam)>=3 or score<2 else '高' if score>=4 else '中'
 return dict(level=level,detail=f'FFT 高频 {high:.1%} · 平滑 {smooth:.1%} · 残差 σ {sig:.2f} · 奇偶相位差 {parity:.2f} · 色度梯度 {chroma:.2f} · 相机字段 {len(cam)}')
import review, detector
def scan(b,manual=False,online=None,ip='local',deep=False):
 try:hits,state=ocr(b,deep) if deep else ocr(b)
 except TypeError:hits,state=ocr(b)
 meta=metadata(b);im=openim(b)
 meta['pixel']=pixel.transform(im)
 if meta['pixel']:
  meta['mark']=True
  meta['proof'].append('像素 CRC · '+meta['pixel'])
 unmarked=not(hits or meta['mark'] or meta['C2PA'])
 stats=risk(im,meta['camera']) if manual or not(hits or meta['mark']) else {}
 det=detector.predict(im,deep=deep) if (manual or unmarked) else None
 if det:
  stats['detector']=det
  stats['detail']=f'Smaug 像素取证({det["crops"]}区) 峰值 {det["max_pct"]}% / 均值 {det["mean_pct"]}% · '+stats.get('detail','')
  if det['level']=='高':stats['level']='高'
  elif det['level']=='中' and stats.get('level')=='低':stats['level']='中'
 cfg=review.config()
 if unmarked and '不可用' not in state and cfg['ready'] and (cfg['auto'] if online is None else online):
  forensic=bool(det and det['level'] in ('高','中')) or deep
  vlm=review.review_detail(im,ip,forensic=forensic,detector_info=det,deep=deep) if hasattr(review,'review_detail') else dict(ok=False,text=review.review(im,ip))
  stats['review']=vlm['text']
  if vlm.get('ok'):
   stats['vlm']=dict(ai=vlm['ai'],confidence=vlm['confidence'],watermark=vlm['watermark'],reason=vlm['reason'])
   if vlm['ai'] and vlm['confidence']>=55:stats['level']='高'
 group=0 if hits else 1 if meta['mark'] else 2 if stats.get('level')=='高' else 3
 vlm=stats.get('vlm')
 if hits:
  verdict=dict(kind='ai_ok',short='确认 AI · 已加标',headline='确认为 AI 生成（已合规加显式标）',confidence=round(hits[0].get('confidence',.95)*100),summary=f'检出显式标识「{hits[0].get("text","AI标识")}」'+(f'，另含 {meta["proof"][0]}' if meta['proof'] else ''))
 elif meta['mark']:
  verdict=dict(kind='ai_miss',short='确认 AI · 缺显式标',headline='确认为 AI 生成（缺少显式标识，建议补标）',confidence=99,summary='隐式凭证命中：'+' · '.join(meta['proof'][:2]))
 elif (vlm and vlm['ai']) or (det and det['level']=='高'):
  conf=max(vlm['confidence'] if (vlm and vlm['ai']) else 0, round(det['score']) if (det and det['level']=='高') else 0)
  prefix=f'像素取证峰值 {det["max_pct"]}%；' if det and det['level'] in ('高','中') else ''
  reason=(vlm['reason'] if (vlm and vlm['ai']) else f'Smaug 专职模型检出强 AI 扩散指纹（峰值 {det["max_pct"]}%）')
  verdict=dict(kind='ai_suspect',short=f'疑似 AI · {conf}%',headline=f'疑似 AI 生成（综合置信度 {conf}% · 建议补标）',confidence=conf,summary=prefix+reason)
 elif group==2:
  verdict=dict(kind='ai_suspect',short='疑似 AI · 高风险',headline='疑似漏标 AI 图片（离线特征高风险 · 建议复核补标）',confidence=75,summary=stats.get('detail',''))
 elif vlm and not vlm['ai']:
  non_ai_pct=vlm['confidence'] if vlm['confidence']>=50 else 100-vlm['confidence']
  verdict=dict(kind='human',short=f'倾向非 AI · {non_ai_pct}%',headline=f'倾向非 AI / 人工原创（参考置信度 {non_ai_pct}%）',confidence=non_ai_pct,summary=vlm['reason'])
 else:
  verdict=dict(kind='human',short='未见 AI 标识',headline='未检测到 AI 标识（倾向实拍 / 原创素材）',confidence=None,summary=(f'检出 {len(meta["camera"])} 项相机拍摄信息' if meta['camera'] else '无显式与隐式 AI 标识，离线特征低风险'))
 return dict(hits=hits[:8],engine=state,meta=meta,risk=stats,group=group,verdict=verdict,scan_mode='deep' if deep else 'fast',dimensions='%s × %s'%im.size,fmt=im.format)
