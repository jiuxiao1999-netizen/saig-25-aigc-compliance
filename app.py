from flask import Flask,request,jsonify,send_file,abort
from audit import *
import sqlite3,csv,datetime,hashlib,base64,threading
from openpyxl import Workbook
from openpyxl.styles import PatternFill,Font
from openpyxl.utils import get_column_letter
app=Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=20*1024*1024,TRUSTED_HOSTS=['127.0.0.1','localhost','159.75.230.199','aigc.wcy0926lzy.com'],MAX_FORM_PARTS=20)
DB='data/registry.db'
ROOT=Path('sample_dataset')
keys='id title source model notes license explicit implicit status owner date sha'.split()
headers='作品编号 作品名称 来源类型 模型平台 创作说明 授权凭证 显式 隐式 自查结论 登记人 登记时间 SHA-256'.split()
def init():
 Path('data').mkdir(exist_ok=True)
 with sqlite3.connect(DB) as db:
  fresh=not db.execute("select 1 from sqlite_master where name='registry'").fetchone()
  db.execute('create table if not exists registry(id text primary key, record text)')
  if fresh:
   for i,title in enumerate('巴公房子·窗影 黎黄陂路·漫步 江汉关·钟楼 老街文创·帆影 江岸·明信片 长江·夜色'.split()):
    b=next(ROOT.glob('%02d *'%[12,10,16,8,4,11][i])).read_bytes()
    vals=[f'MY-025-0{i+1}',title,['AI生成','AI辅助合成','自有拍摄','授权商用','公有领域','AI生成'][i],['本地插画','ComfyUI','相机','设计素材','馆藏','本地插画'][i],'演示数据 · 江岸城市系列',f'SAMPLE-{i+1}','有' if i in (0,4,5) else '无','有' if i in (0,1,3,5) else '无','待复核' if i in (1,3,4) else '已登记','墨以编辑部','2026-12-18 09:00',hashlib.sha256(b).hexdigest()]
    db.execute('insert into registry values (?,?)',(vals[0],json.dumps(dict(zip(keys,vals)))))
@app.before_request
def guard():
 if request.method!='GET' and request.headers.get('Origin') not in (None,'http://127.0.0.1:8765','http://localhost:8765','http://159.75.230.199:8765','https://aigc.wcy0926lzy.com'):abort(403)
 if request.method=='POST' and request.path in ('/scan','/write'):
  if not review.reserve(request.remote_addr):return jsonify(error='每分钟最多 30 次，请稍后再试'),429
def upload():
 if len(list(request.files.items(multi=True)))!=1:abort(400)
 b=request.files['file'].read(18*1024*1024+1)
 if len(b)>18*1024*1024:abort(413)
 return b
@app.after_request
def security(r):
 r.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'"
 r.headers['X-Content-Type-Options']='nosniff'
 return r
@app.errorhandler(Exception)
def error(e):
 return jsonify(error='操作失败，请检查图片、方向、尺寸或登记字段'),getattr(e,'code',400)
@app.get('/')
def index():return app.send_static_file('index.html')
@app.get('/health')
def health():return dict(ok=True,ocr=engine(),rapidocr=engine()=='rapidocr',c2pa=bool(reader_python()),detector=detector.ready(),vlm=review.config())
@app.get('/samples/<name>')
def sample(name):
 if name!='manifest.json' and name not in [i['name'] for i in json.loads((ROOT/'manifest.json').read_text())]:abort(404)
 return send_file(ROOT/name)
gate=threading.Semaphore(3)
@app.post('/scan')
def detect():
 with gate:
  b=upload()
  return dict(scan(b,request.form.get('manual')=='1',{'1':True,'0':False}.get(request.form.get('online')),request.remote_addr,request.form.get('deep')=='1'),sha=hashlib.sha256(b).hexdigest())
@app.post('/write')
def stamp():
 with gate:return stamp_impl()
def stamp_impl():
 d=request.form;b=upload();a=fields(d)
 out=write(b,a,d.get('side'),d.get('size',5),d.get('blind')=='1',d.get('badge_text',''))
 recovered=None
 if d.get('blind')=='1':
  # Return only evidence, never the recompressed image.
  stream=io.BytesIO()
  Image.fromarray(np.asarray(openim(out).convert('RGB'))).save(stream,'JPEG',quality=75)
  recovered=pixel.transform(openim(stream.getvalue()))
 meta=metadata(out)
 raw=json.dumps({'AIGC':a},ensure_ascii=False,separators=(',',':')).encode()
 offset=out.find(raw)
 if offset<0:offset=out.find(html.escape(raw.decode(),quote=False).encode())
 if a not in meta['AIGC'] or offset<0:abort(422)
 out_im=openim(out);fmt=out_im.format.lower()
 return dict(pixel=pixel.transform(out_im),jpeg75=recovered,expected=a,actual=next(v for v in meta['AIGC'] if v==a),before=metadata(b)['AIGC'],offset=offset,hex=out[offset:offset+32].hex(' '),channels=meta['channels'],fmt=fmt,dimensions='%s × %s'%out_im.size,file=base64.b64encode(out).decode(),signed=bool(meta['C2PA']))
@app.route('/registry',methods=['GET','POST','DELETE'])
def registry():
 with sqlite3.connect(DB) as db:
  if request.method=='GET':
   return jsonify([json.loads(v[0]) for v in db.execute('select record from registry order by rowid desc')])
  d=request.get_json();a={k:str(d.get(k,'')).strip()[:500] for k in keys}
  if not a['id']:abort(400)
  if request.method=='DELETE':
   db.execute('delete from registry where id=?',(a['id'],));return dict(ok=True)
  if not a['title']:abort(400)
  a['date']=datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
  if not d.get('edit') and db.execute('select 1 from registry where id=?',(a['id'],)).fetchone():abort(409)
  db.execute('insert or replace into registry values(?,?)',(a['id'],json.dumps(a)))
  return a
@app.get('/export/<fmt>')
def export(fmt):
 rows=[headers]+[[("'"+r[k]) if r[k].startswith(('=','+','-','@')) else r[k] for k in keys] for r in registry().get_json()]
 if fmt=='csv':
  f=io.StringIO();csv.writer(f).writerows(rows);buf=io.BytesIO(f.getvalue().encode('utf-8-sig'))
 elif fmt=='xlsx':
  buf=io.BytesIO();wb=Workbook();s=wb.active;s.title='墨以版权台账';s.freeze_panes='B2'
  for row in rows:s.append(row)
  for j,col in enumerate(s.columns,1):
   s.column_dimensions[get_column_letter(j)].width=min(68,max(len(c.value.encode()) for c in col)+5)
   col[0].fill=PatternFill('solid',fgColor='165953');col[0].font=Font(color='FFFFFF',bold=True)
  for c in s['I'][1:]:c.fill=PatternFill('solid',fgColor='FCE0CC' if c.value=='待复核' else 'C9EADC')
  s.auto_filter.ref=s.dimensions;wb.save(buf);buf.seek(0)
 else:abort(404)
 return send_file(buf,as_attachment=True,download_name='Moyi-Registry.'+fmt)
if __name__=='__main__':
 init()
 host=os.getenv('HOST','127.0.0.1');port=int(os.getenv('PORT','8765'))
 if host=='127.0.0.1':app.run(host,port,load_dotenv=False)
 else:
  from waitress import serve
  serve(app,host=host,port=port,threads=5,connection_limit=16,max_request_body_size=20*1024**2)
