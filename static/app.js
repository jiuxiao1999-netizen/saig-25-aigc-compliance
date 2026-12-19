const $=id=>document.getElementById(id),esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'),json=x=>esc(JSON.stringify(x,null,2))
const themeButton=$('theme-toggle'),themeKey='saig25_theme'
function applyTheme(theme){
 document.documentElement.dataset.theme=theme
 const dark=theme==='dark'
 themeButton.textContent=dark?'☀️ 浅色':'🌙 深色'
 themeButton.setAttribute('aria-label',dark?'切换到浅色主题':'切换到深色主题')
}
let initialTheme='light'
try{if(localStorage.getItem(themeKey)==='dark')initialTheme='dark'}catch{}
applyTheme(initialTheme)
themeButton.addEventListener('click',()=>{
 const theme=document.documentElement.dataset.theme==='dark'?'light':'dark'
 applyTheme(theme)
 try{localStorage.setItem(themeKey,theme)}catch{}
})

const tabs=[...document.querySelectorAll('nav button')],sections=[...document.querySelectorAll('section')]
function tab(n){tabs.forEach((b,i)=>{b.classList.toggle('active',n==i);sections[i].hidden=n!=i});if(n==2)loadLedger();scrollTo(0,0)}
tabs.forEach((b,i)=>b.onclick=()=>tab(i));tab(0)
async function api(url,body,method){let r=await fetch(url,{method:method||(body?'POST':'GET'),body,headers:typeof body=='string'?{'Content-Type':'application/json'}:{}});let data=await r.json();if(!r.ok)throw Error(data.error);return data}
api('/health').then(h=>{
 $('health').textContent=(h.ocr==='vision'?'●　Vision 本机就绪':h.rapidocr?'●　RapidOCR '+(['localhost','127.0.0.1'].includes(location.hostname)?'本机':'云端')+'就绪':'OCR 不可用')+(h.detector?' · Smaug 像素取证':'')
 $('provider').textContent=h.vlm.provider+' '+h.vlm.model+' 视觉复核'
 $('online').disabled=!h.vlm.ready
 $('online').checked=h.vlm.ready&&h.vlm.auto
 $('note').textContent=h.vlm.ready?'已就绪 · 开启后发送无标缩略图':'未配置密钥'
})
let items=[],filter=-1,time=0,busy=false,current,ledger=[],outUrl,deepMode=false
;[...$('scanMode').children].forEach(b=>b.onclick=()=>{deepMode=b.dataset.deep==='1';[...$('scanMode').children].forEach(x=>x.classList.toggle('active',x===b))})
const labels=['显式已标','仅隐式','疑似漏标','无标素材'],names=['合规已标','仅有隐式标识 · 缺显式标','无标识 · 疑似漏标 AI','无标识 · 实拍 / 原创待核']
const badge=(i,text=labels[i])=>`<span class="tag g${i}">${esc(text)}</span>`
function draw(){
 let incomplete=items.some(a=>a.engine.includes('不可用'));let count=i=>items.filter(a=>a.group===i).length,combined=$('mode').selectedIndex
 let values=combined?[['作品总数',items.length],['含隐式线索',items.filter(a=>a.meta.mark).length],['显隐双标',items.filter(a=>a.meta.mark&&a.hits.length).length],['任一标识',count(0)+count(1)],['含高风险',items.length-count(3)]]:[['作品总数',items.length],...['显式已标','仅隐式 · 缺显式','无标 · 疑似 AI','无标 · 原创待核'].map((l,i)=>[l,count(i)])]
 if(incomplete)values=[['作品总数',items.length],['显式待复核',items.filter(a=>a.engine.includes('不可用')).length],['含隐式线索',items.filter(a=>a.meta.mark).length],['显式已确认',count(0)],['自动结论','暂停']]
 $('metrics').innerHTML=[...values,['批次耗时',time+' s']].map(([t,v])=>`<div>${t}<b>${v}</b></div>`).join('')
 $('chips').innerHTML=['全部作品',...labels].map((t,i)=>`<button class="${filter==i-1?'active':''}">${t}</button>`).join('')
 ;[...$('chips').children].forEach((b,i)=>b.onclick=()=>{filter=i-1;draw()})
 $('grid').replaceChildren()
 items.forEach(a=>{if(filter>=0&&filter!==a.group)return
 let v=a.verdict||{kind:'human',short:labels[a.group],summary:''}
 let b=document.createElement('button');b.className='card';b.innerHTML=`<div class="thumb"><img src="${a.url}"><span class="pill ${esc(v.kind)}">${esc(a.engine.includes('不可用')?'需人工核验':v.short)}</span></div><div class="meta-row"><strong>${esc(a.file.name.replace(/\.[^.]+$/,''))}</strong>${badge(a.group,a.engine.includes('不可用')?'人工核验':labels[a.group])}</div><p class="brief">${esc(v.summary)}</p>`;b.onclick=()=>show(a);$('grid').append(b)})
}
draw();$('mode').onchange=draw
async function scan(file,manual=false,forceDeep=null){let fd=new FormData;fd.set('file',file);fd.set('manual',+manual);fd.set('online',+$('online').checked);fd.set('deep',+(forceDeep===null?deepMode:forceDeep));return api('/scan',fd)}
async function batch(list,replace=false){
 if(busy)return
 if(!list.length||list.length>20||list.some(x=>x.size>18*1024*1024))return alert('单次最多 20 张，单张不超过 18 MB')
 if(!replace&&items.length+list.length>60)return alert('列表最多保留 60 张，请先点「清空列表」')
 busy=true;$('pick').disabled=$('demo').disabled=$('clear').disabled=true
 if(replace){items.forEach(a=>URL.revokeObjectURL(a.url));items=[];filter=-1}
 let start=performance.now(),next=0,errors=[],added=[],baseIdx=items.length
 $('progress').textContent='正在扫描全图、四角与上下通栏…';draw()
 async function worker(){while(next<list.length){
 let i=next++,file=list[i]
 try{let a=await scan(file);let rec={...a,file,i:baseIdx+i,url:URL.createObjectURL(file)};items.push(rec);added.push(rec);items.sort((x,y)=>x.i-y.i)}catch(e){errors.push(file.name+" "+e.message)}
 time=((performance.now()-start)/1000).toFixed(1);$('progress').textContent='本次进度　'+(added.length+errors.length)+' / '+list.length+'（累计 '+items.length+' 张）';draw()
 }}
 await Promise.all([worker(),worker(),worker()])
 $('progress').textContent='累计已核验 '+items.length+' 张（本次 '+added.length+' 张）　·　'+(errors.length?'失败 '+errors.join('、'):items.some(a=>a.engine.includes('不可用'))?'显式核验不可用，统计不适用':'点击作品查看四关证据')
 busy=false;$('pick').disabled=$('demo').disabled=$('clear').disabled=false
 if(list.length===1&&added.length===1&&!errors.length)show(added[0])
}
$('clear').onclick=()=>{if(busy)return;items.forEach(a=>URL.revokeObjectURL(a.url));items=[];filter=-1;time=0;$('progress').textContent='已清空列表，等待添加作品';draw()}
$('demo').onclick=async()=>{let manifest=await api('/samples/manifest.json');batch(await Promise.all(manifest.map(async m=>new File([await (await fetch('/samples/'+encodeURIComponent(m.name))).blob()],m.name))),true)}
$('pick').onclick=$('zone').onclick=()=>$('files').click()
$('files').onchange=e=>{batch([...e.target.files]);e.target.value=''}
document.ondragover=e=>e.preventDefault();document.ondrop=e=>{e.preventDefault();if(!sections[0].hidden)batch([...e.dataTransfer.files])}
function show(a){
 let d=$('drawer'),hit=a.hits[0],m=a.meta,r=a.risk,v=a.verdict||{kind:'human',headline:names[a.group],summary:''}
 let title=a.engine.includes('不可用')?'需人工核验':hit&&!hit.ok?'有标识 · 建议复核':names[a.group]
 d.innerHTML=`<div class="bar"><h2>${esc(a.file.name)}</h2><button id="close">关闭　×</button></div>${badge(a.group,title)}　${a.dimensions}　${a.fmt}
 <div class="verdict-box ${esc(v.kind)}"><strong>${esc(a.engine.includes('不可用')?'OCR 不可用 · 请人工复核':v.headline)}</strong><p>${esc(v.summary)}</p></div>
 <div class="photo"><img src="${a.url}">${hit?'<i style="left:'+hit.box[0]*100+'%;top:'+hit.box[1]*100+'%;width:'+hit.box[2]*100+'%;height:'+hit.box[3]*100+'%"></i>':''}</div>
 <div class="bar"><button class="primary" id="stamp">补加标识　→</button><button id="save">登记入库　＋</button></div><br>
 <div class="layer"><b>01　显式核验　${hit?esc(hit.text):a.engine.includes('不可用')?'请人工查看':'未检测到显式标识'}</b>${a.engine}　${hit?(hit.edge?'角落':'非角落')+' · 字高 '+hit.pct+'% · 置信度 '+hit.confidence+(hit.ok?' · 清晰':' · 偏小或位置需复核'):''}</div>
 <div class="layer"><b>02　隐式证据　${m.C2PA?esc(m.C2PA.status):m.mark?'元数据命中':'未见生成标记'}</b>${esc(m.proof.join(' · '))}
 ${m.C2PA?.demo?'<br>模拟声明 · 未签名，仅演示解析':''}
 ${m.C2PA||m.AIGC.length||Object.keys(m.camera).length?'<pre>'+json(m.C2PA||m.AIGC[0]||m.camera)+'</pre>':''}<details><summary>全部解析字段</summary><pre>${json(m)}</pre></details></div>
 <div class="layer"><b>第 2.5 关 · 像素盲水印 / SynthID</b>本工具 DCT　${m.pixel?esc(m.pixel)+' · CRC 通过':'未读到有效载荷'}<p><a href="https://synthid.com" rel="noopener noreferrer" target="_blank">Google SynthID 官方网页复核 ↗</a>　Verify AI API 预留接口，尚未接入，未执行 SynthID 检测。</p></div>
 <div class="layer"><b>03　漏标风险　${r.level||'无需自动评估'}</b>${esc(r.detail||'已有标识线索，可按需复评。')} ${esc(r.review||'')}<p>当前模式：${a.scan_mode==='deep'?'增强模式（深度 3 区取证）':'普通模式（极速 1 区取证）'} · 统计结果仅供排查，不能证明版权或生成来源。</p><button id="again">用增强模式深度复评</button></div>`
 $('close').onclick=()=>d.close();$('stamp').onclick=()=>{d.close();select(a.file);tab(1)}
 $('save').onclick=()=>{d.close();edit({title:a.file.name,sha:a.sha,source:a.group<2?'AI生成':'自有拍摄',explicit:a.engine.includes('不可用')?'待复核':hit?'有':'无',implicit:m.mark?'有':'无',model:m.proof.join(' / ')})}
 $('again').onclick=async()=>{$('again').disabled=true;$('again').textContent='增强模式深度扫描中…';let fresh=await scan(a.file,true,true);a.risk=fresh.risk;a.group=fresh.group;a.verdict=fresh.verdict;a.hits=fresh.hits;a.engine=fresh.engine;a.scan_mode=fresh.scan_mode;draw();show(a)}
 if(!d.open)d.showModal();d.scrollTop=0
}
function select(f){current=f;$('chosen').textContent='▧　'+f.name;$('verify').textContent='等待读回'}
$('choose').onclick=()=>$('one').click();$('one').onchange=e=>{if(e.target.files.length)select(e.target.files[0])}
$('writer').onsubmit=async e=>{
 e.preventDefault();if(!current)return alert('请先选择图片')
 let fd=new FormData(e.target);fd.set('file',current)
 try{let r=await api('/write',fd)
 if(outUrl)URL.revokeObjectURL(outUrl)
 outUrl=URL.createObjectURL(new Blob([Uint8Array.from(atob(r.file),c=>c.charCodeAt(0))],{type:'image/'+r.fmt}))
 $('verify').innerHTML=`<div class="bar"><h2>字节级读回校验</h2>${badge(0,'✓ PASS　7 / 7')}</div><img src="${outUrl}"><p>成品尺寸：${esc(r.dimensions||'原图尺寸无损')} · ${esc(r.fmt.toUpperCase())}</p><div class="two"><div>写入目标<pre>${json(r.expected)}</pre></div><div>成品读回<pre>${json(r.actual)}</pre></div></div>
 ${r.pixel?'<p>DCT · '+esc(r.pixel)+' · CRC 通过</p><button id="sim" type="button">模拟压缩去元数据后像素读回验真</button>':''}
 <details><summary>原图 AIGC 记录　${r.before.length} 条</summary><pre>${json(r.before)}</pre></details><p>${esc(r.channels.join(' / '))}　·　偏移 +${r.offset} B</p><pre>${r.hex}</pre>${r.signed?'原 C2PA 数据已保留，签名需重验。':''}<a class="primary" href="${outUrl}" download="Moyi-AIGC.${r.fmt}">↓　下载带标成品</a>`
 if(r.pixel)$('sim').onclick=()=>{$('sim').textContent='JPEG 75 · 无元数据 · '+(r.jpeg75===r.pixel?'CRC 通过 '+r.jpeg75:'未通过')}
 }catch(err){$('verify').textContent=err.message}}
const sources=['自有拍摄','公有领域','授权商用','AI生成','AI辅助合成'],statuses=['待复核','已登记','凭证齐全']
const opts=(values,v)=>values.map(s=>`<option ${s===v?'selected':''}>${s}</option>`).join('')
$('source').innerHTML=opts(['全部来源',...sources]);$('status').innerHTML=opts(['全部状态',...statuses])
async function loadLedger(){ledger=await api('/registry');table()}
function table(){
 let rows=ledger.filter(a=>['source','status'].every(k=>!$(k).selectedIndex||a[k]===$(k).value)&&Object.values(a).join(' ').toLowerCase().includes($('search').value.toLowerCase()))
 $('count').textContent='共 '+rows.length+' 件作品'
 $('table').innerHTML='<table><tr>'+['作品编号','作品名称','素材来源','显式','隐式','凭证编号','自查结论','登记人','登记时间','操作'].map(t=>'<th>'+t+'</th>').join('')+'</tr>'+rows.map(a=>'<tr>'+['id','title','source','explicit','implicit','license','status','owner','date'].map(k=>'<td>'+(k=='status'?badge(a.status=='待复核'?1:0,a[k]):esc(a[k]))+'</td>').join('')+'<td><button>编辑</button></td></tr>').join('')+'</table>'
 document.querySelectorAll('td button').forEach((b,i)=>b.onclick=()=>edit(rows[i]))
}
for(let k of ['source','status','search'])$(k).oninput=table
$('new').onclick=()=>edit({});$('print').onclick=()=>print();$('cancel').onclick=()=>$('editor').close()
function edit(a){
 let keys='id title source model notes license explicit implicit status owner sha'.split(' '),titles='作品编号 作品名称 素材来源 模型平台 提示词或创作说明 授权凭证编号 显式标识 隐式标识 自查结论 登记人 SHA-256'.split(' ')
 let choices={source:sources,status:statuses,explicit:['无','有','待复核'],implicit:['无','有']}
 $('inputs').innerHTML=keys.map((k,i)=>`<label>${titles[i]}${choices[k]?'<select name="'+k+'">'+opts(choices[k],a[k])+'</select>':'<input name="'+k+'" value="'+esc(a[k]||(k=='id'?'MY-'+Date.now():''))+'" '+(k=='title'||k=='owner'?'required':'')+(k=='id'&&a.id?' readonly':'')+'>'}</label>`).join('')
 $('del').hidden=!a.id
 $('del').onclick=async()=>{if(confirm('确认删除这条台账记录？')){await api('/registry',JSON.stringify({id:a.id}),'DELETE');$('editor').close();loadLedger()}}
 $('entry').onsubmit=async e=>{e.preventDefault();try{await api('/registry',JSON.stringify({...Object.fromEntries(new FormData(e.target)),edit:!!a.id}));$('editor').close();tab(2)}catch(err){alert(err.message)}}
 $('editor').showModal()
}
