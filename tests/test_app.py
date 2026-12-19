import app as api,pytest,json,io,zipfile
from audit import *
from openpyxl import load_workbook
root=Path('sample_dataset')
def test_deck():
 cases=json.loads((root/'manifest.json').read_text())
 good=0
 for row in cases:
  r=scan((root/row['name']).read_bytes(),online=False)
  assert r['engine'].startswith('Apple' if engine()=='vision' else 'RapidOCR')
  assert r['meta']['mark']==row['implicit']
  if not row['explicit']:assert not r['hits']
  good+=bool(r['hits'])==row['explicit']
 print('explicit',good,'/20')
 assert good>=19 and len(cases)==20
@pytest.mark.parametrize('num',[1,2,3,7,9,10,11,12,13,15,16])
@pytest.mark.parametrize('side',['','left','right'])
def test_write(num,side):
 b=next(root.glob('%02d *'%num)).read_bytes();src_im=openim(b);fmt=src_im.format
 a=fields({'ContentProducer':'墨以 & 武汉','Label':'2'})
 out=write(b,a,side)
 assert openim(out).size==src_im.size
 assert a in metadata(out)['AIGC']
 for k,d,t in chunks(b,fmt):
  if ancillary(k,fmt):assert t in out
 if not side:assert src_im.tobytes()==openim(out).tobytes()
 assert all(a in metadata(out)['AIGC'] for a in metadata(b)['AIGC'])
@pytest.mark.parametrize('word','MAIN WAIT PAINT DAILY EMAIL DETAIL'.split())
def test_negative(word):assert not match(word)
@pytest.mark.parametrize('word',['AI生成','AI-Generated','MADE WITH AI','Artificial AI 合成','AIGC','即梦AI','DALL-E','Midjourney'])
def test_words(word):assert match(word)
def test_ledger(tmp_path,monkeypatch):
 monkeypatch.setattr(api,'DB',str(tmp_path/'test.db'));api.init()
 c=api.app.test_client();d=dict(id='m',title='登记',notes='=1+1')
 assert c.post('/registry',json=d).status_code==200
 assert c.post('/registry',json=dict(d,title='修订',edit=True)).status_code==200
 assert c.get('/registry').json[0]['title']=='修订'
 csv=c.get('/export/csv').data
 assert csv.startswith(b'\xef\xbb\xbf') and "'=1+1" in csv.decode()
 s=load_workbook(io.BytesIO(c.get('/export/xlsx').data)).active
 assert s['B2'].value=='修订' and s['E2'].data_type=='s'
 c.delete('/registry',json=d);assert len(c.get('/registry').json)==6
def test_guard():
 c=api.app.test_client()
 assert c.post('/write',headers={'Origin':'https://invalid.example'}).status_code==403
 assert {r.rule for r in api.app.url_map.iter_rules() if 'POST' in r.methods}=={'/scan','/write','/registry'}
 assert c.post('/write',data={'file':(io.BytesIO(b'bad'),'a.jpg')}).status_code==400
 for p in ['erase','strip','remove','clean','clear-exif']:assert c.post('/'+p).status_code==404
@pytest.mark.parametrize('num',[1,2,3])
def test_download(num):
 p=next(root.glob('%02d *'%num))
 r=api.app.test_client().post('/write',data={'file':(io.BytesIO(p.read_bytes()),p.name),'side':'left'}).json
 import base64
 assert r['expected']==r['actual'] and r['actual'] in metadata(base64.b64decode(r['file']))['AIGC']
@pytest.mark.parametrize('num',[1,2,3])
def test_jumb_roundtrip(num):
 p=next(root.glob('%02d *'%num));b=p.read_bytes()
 claim=b'jumb c2pa c2pa.actions trainedAlgorithmicMedia Truepic OpenAI'
 if num==1:b=b[:2]+jpg(235,claim)+b[2:]
 if num==2:b=b[:33]+png(b'caBX',claim)+b[33:]
 if num==3:
  payload=b[8:]+riff(b'C2PA',claim);b=b'RIFF'+struct.pack('<I',len(payload))+payload
 for side in ('','right'):
  out=write(b,fields({}),side)
  assert claim in out and 'OpenAI' in metadata(out)['C2PA']['claims']
def test_camera():
 for num in (15,16):
  m=metadata(next(root.glob('%02d *'%num)).read_bytes())
  assert m['camera']['ISO']=='200' and not m['mark']
def test_new_badge():
 for i,side in enumerate(['right','left','right'],1):
  im=Image.new('RGB',(900,600),['#f3f1ea','#12161f','#789abc'][i-1])
  a=fields({'Label':'1'})
  out=write(encode(im,['JPEG','PNG','WEBP'][i-1]),a,side,6,blind=True)
  assert openim(out).size==im.size
  hits,_=ocr(out)
  assert hits and hits[0]['edge'] and hits[0]['pct']>=5.0,hits
  if engine()=='rapidocr':assert hits[0]['ok'],hits
  assert a in metadata(out)['AIGC']
  buf=io.BytesIO()
  openim(out).convert('RGB').save(buf,'JPEG',quality=75)
  assert pixel.transform(openim(buf.getvalue()))=='MY25:'+pixel.payload(a['ProduceID'])[5:].hex()

def test_badge_long_text_and_small_image():
 im=Image.new('RGB',(512,512),'#e8ece6')
 a=fields({'Label':'1'})
 out=write(encode(im,'PNG'),a,'right',5,badge_text='AI 生成 · 江岸区墨以文化创意设计工作室出品')
 assert openim(out).size==(512,512)
 hits,_=ocr(out)
 assert hits,hits
