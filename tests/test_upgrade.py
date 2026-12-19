import io,json
from pathlib import Path
import app,audit,review,pixel,pytest
from media import fields,openim,write,metadata,Image
samples=sorted(Path('sample_dataset').glob('[0-9]*'))

def test_pixels():
 for p in samples:
  b=p.read_bytes()
  assert not pixel.transform(openim(b))
  a=fields({})
  out=write(b,a,blind=True)
  assert a in metadata(out)['AIGC']
  result=io.BytesIO()
  im=openim(out).convert('RGB')
  im.info.clear()
  im.save(result,format='JPEG',quality=75)
  jpeg=openim(result.getvalue())
  assert not set(jpeg.info)&{'exif','xmp','AIGC'} and not metadata(result.getvalue())['mark']
  assert pixel.transform(jpeg)=='MY25:'+pixel.payload(a['ProduceID'])[5:].hex(),p.name
  with pytest.raises(ValueError):write(out,fields({}),blind=True)
 print('JPEG75 CRC 20/20')

def test_review(monkeypatch):
 monkeypatch.setenv('DASHSCOPE_API_KEY','mock')
 calls=[]
 class Response:
  def raise_for_status(self):pass
  def json(self):return {'choices':[{'message':{'content':json.dumps(dict(watermark='未见',ai=True,confidence=83,reason='反光'))}}]}
 def post(url,**kw):
  calls.append((url,kw))
  return Response()
 monkeypatch.setattr(review.requests,'post',post)
 monkeypatch.setattr(audit,'ocr',lambda b:([],'RapidOCR'))
 b=samples[-1].read_bytes()
 assert '83%' in audit.scan(b)['risk']['review']
 url,kw=calls[0]
 assert url=='https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions'
 assert kw['json']['model']=='qwen4-max' and kw['timeout']==18
 assert kw['json']['messages'][0]['content'][1]['image_url']['url'].startswith('data:image/jpeg;base64,')
 audit.scan(samples[6].read_bytes())
 audit.scan(samples[7].read_bytes())
 buf=io.BytesIO()
 pixel.transform(openim(b),'test').save(buf,'PNG')
 audit.scan(buf.getvalue())
 audit.scan(b,online=False)
 monkeypatch.setattr(audit,'ocr',lambda b:([{}],'RapidOCR'))
 audit.scan(b)
 assert len(calls)==1
 monkeypatch.setenv('VLM_DAILY_LIMIT','1')
 assert '上限' in review.review(openim(b),'other')
 assert len(calls)==1

def test_limits(monkeypatch):
 assert all(review.reserve('one',True) for _ in range(15))
 assert not review.reserve('one',True) and review.reserve('two',True)
 c=app.app.test_client()
 for _ in range(30):assert c.post('/scan').status_code==400
 assert c.post('/scan').status_code==429

def test_body():
 c=app.app.test_client()
 assert c.post('/scan',data={'file':(io.BytesIO(b'0'*(18*1024**2+1)),'x')}).status_code==413
 assert c.post('/scan',data={'file':[(io.BytesIO(b'x'),'x')]*1+[(io.BytesIO(b'x'),'x') for i in range(20)]}).status_code==413

def test_api_scan():
 r=app.app.test_client().post('/scan',data={'file':(io.BytesIO(samples[0].read_bytes()),'a.jpg')})
 assert r.status_code==200 and r.json['hits']

def test_offline_fallback(monkeypatch):
 monkeypatch.setenv('VLM_API_KEY','mock')
 monkeypatch.setenv('VLM_AUTO_ON_UNMARKED','0')
 monkeypatch.setattr(audit,'ocr',lambda b:([],'RapidOCR'))
 calls=[]
 def fail(*a,**kw):
  calls.append(1)
  raise TimeoutError
 monkeypatch.setattr(review.requests,'post',fail)
 b=samples[-1].read_bytes()
 assert 'review' not in audit.scan(b)['risk'] and not calls
 assert '回退' in audit.scan(b,online=True)['risk']['review'] and len(calls)==1

def test_backend(monkeypatch):
 monkeypatch.setenv('OCR_BACKEND','rapidocr')
 assert audit.engine()=='rapidocr'
 assert app.app.test_client().get('/health').json['rapidocr']

def test_declared_block():
 m=metadata(samples[6].read_bytes())['C2PA']
 assert m['demo'] and '密码学验签通过' not in m['status']
