function matchPoints(v){return Number.isFinite(v)?v.toFixed(1)+' 分':'—'}
function matchRing(v,status){
 const color=['匹配','找到候选人'].includes(status)?'#087b68':status==='需复核'?'#ae640b':'#526182'
 return '<span style="display:inline-grid;place-items:center;vertical-align:middle;margin:8px 14px 8px 0;width:94px;height:94px;border-radius:50%;background:conic-gradient('+color+' '+v+'%,#dfe6f3 0)"><span style="display:grid;place-items:center;border-radius:50%;background:#f8fbff;width:81px;height:81px;font-weight:700;font-size:18px;color:'+color+'">'+matchPoints(v)+'</span></span>'
}
const Lab=(()=>{
 const host=document.querySelector('#labHost'), mobile=!!host
 const names={verify:'人证核验',search:'人脸搜索',compare:'双人脸比对',analysis:'特征分析'}
 let mode='verify',photos=[],answer,error='',waiting=false
 const style=document.createElement('style')
 style.textContent=`
 .labTabs,.labActions{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
 .labTabs{padding:6px;background:#ffffff70;border-radius:24px;box-shadow:var(--edge)}
 .labTabs button,.labActions button{flex:1 1 auto;min-height:44px;width:auto;margin:0;padding:9px 14px;border-radius:20px;background:#ffffff87;color:#183962;font-size:14px;font-weight:600}
 .labTabs button[aria-pressed=true],.labActions button.labPrimary{background:linear-gradient(118deg,#1b50bd,#483dbb);color:white}
 .labGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,310px),1fr));gap:16px}
 .labPanel{padding:20px;border-radius:24px;box-shadow:var(--edge);background:linear-gradient(120deg,#ffffffdb,#ffffff80);margin:12px 0;line-height:1.75;overflow-wrap:anywhere;color:#173255}
 .labPanel b{display:block;font-size:18px}.labPanel small{font-size:14px;color:#415475}
 .labPic{position:relative;display:grid;place-items:center;background:#ccdafa55;border-radius:16px;overflow:hidden;margin:14px 0;min-height:160px}
 .labPic img{display:block;width:100%;height:clamp(190px,32vh,360px);object-fit:contain;margin:0;border:0;border-radius:0;max-height:none}
 .labPic svg{position:absolute;inset:0;width:100%;height:100%;fill:none;stroke:none}
 .labPanel img.labCrop{display:block;width:74px;height:74px;border-radius:16px;margin:0 14px 6px 0;float:left;object-fit:cover}
 .labResult{display:flow-root;border-left:5px solid #4263da}
 @media(max-width:580px){.labTabs{display:grid;grid-template-columns:1fr 1fr}.labPanel{padding:15px}.labTabs button{padding:7px}.labGrid{gap:0}}
 `
 document.head.append(style)
 const safe=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
 function clear(){photos=[];answer=null;error=''}
 function paint(){
  if(!mobile)return render()
  document.querySelector('#oldPhone').hidden=mode!=='verify'
  host.innerHTML=html()
 }
 function change(m){if(waiting||(mobile?busy:locked))return;clear();mode=m;paint()}
 function set(i,url){photos[i]=url;answer=null;error='';paint()}
 function pick(i,shoot){
  if(!mobile&&shoot)return camera(i+3)
  const f=document.createElement('input');f.type='file';f.accept='image/*'
  if(shoot)f.setAttribute('capture','environment')
  f.onchange=async()=>{
   if(!f.files.length)return
   waiting=true;paint();if(!mobile)busy(true)
   try{
    const im=await createImageBitmap(f.files[0]),k=Math.min(1,1280/Math.max(im.width,im.height)),c=document.createElement('canvas')
    c.width=im.width*k;c.height=im.height*k;c.getContext('2d').drawImage(im,0,0,c.width,c.height);im.close()
    photos[i]=c.toDataURL('image/jpeg',.94);answer=null;error=''
   }catch{photos[i]=null;answer=null;error='无法读取照片，请使用 JPG 或 PNG'}
   finally{waiting=false;if(!mobile)busy(false);paint()}
  };f.click()
 }
 async function run(){
  if(waiting)return
  error='';answer=null
  if(mobile&&!ready){error='请先确认手机连接成功，失效时重新扫码';return paint()}
  waiting=true;paint()
  if(!mobile)busy(true)
  try{
   const images=photos.filter(Boolean)
   const r=mobile?await send({op:mode,images}):await api(mode,{images})
   if(r.error)error=r.error;else answer=r
  }catch(err){error=mobile?'连接失败，请重新扫码':err.message}
  finally{waiting=false;if(!mobile)busy(false);paint();document.querySelector('#labResult')?.scrollIntoView({block:'nearest'})}
 }
 function panel(i){
  const d=answer?.details[i],src=photos[i],off=waiting?'disabled':''
  let svg='',stats=''
  if(d){
   const [h,w]=d.shape,[x,y,a,b]=d.box
   svg=`<svg viewBox="0 0 ${w} ${h}" aria-label="人脸框、双眼、鼻尖和嘴角"><rect x="${x}" y="${y}" width="${a}" height="${b}" stroke="#25f6cb" vector-effect="non-scaling-stroke" stroke-width="2"/>${d.points.map(([u,v])=>`<circle cx="${u}" cy="${v}" r="${Math.max(w,h)*.011}" fill="#ffdf55" stroke="#162647" vector-effect="non-scaling-stroke"/>`).join('')}</svg>`
   stats=`<img class="labCrop" alt="对齐人脸" src="${d.crop}"><b>质量 ${d.quality} / 100</b><small>脸宽 ${d.width} px · 亮度 ${d.light}<br>清晰度 ${d.sharp} · 偏转比 ${d.yaw}</small><div style="clear:both">${d.notes.join(' · ')}</div>`
  }
  return `<div class="labPanel"><b>${i?'图片 B'+(mode==='analysis'?' · 可选参照':''):mode==='search'?'待搜索人脸':'图片 A'}</b><div class="labPic">${src?'<img alt="待测图" src="'+src+'">'+svg:'<small>单人正脸 · 光线均匀</small>'}</div>${stats}<div class="labActions"><button ${off} onclick="Lab.pick(${i},true)">拍照</button><button ${off} onclick="Lab.pick(${i},false)">${src?'更换':'上传照片'}</button>${src?'<button '+off+' onclick="Lab.set('+i+',null)">移除</button>':''}</div></div>`
 }
 function summary(){
  const r=answer
  if(error)return '<b>'+safe(error)+'</b>'
  if(!r)return ''
  let parts=[]
  if(r.count!=null)parts.push('本场已登记 '+r.count+' 人')
  const meter=r.rating==null?'':matchRing(r.rating,r.status)+'匹配评分 · 满分 100，非身份概率<br>'
  parts.push(r.ms+' ms')
  return `${r.portrait?'<img class="labCrop" alt="登记照" src="'+r.portrait+'">':''}<b>${safe(r.status)}　${safe(r.name)} ${safe(r.code)}</b>${meter}${parts.join(' · ')}<br><small>${safe(r.reason)}</small>`
 }
 function html(){
  const tabs='<div class="labTabs">'+Object.entries(names).map(([m,n])=>`<button ${waiting?'disabled':''} aria-pressed="${mode===m}" onclick="Lab.change('${m}')">${n}</button>`).join('')+'</div>'
  if(mode==='verify')return tabs
  const tip={search:'仅检索当前场次有登记照的考生。候选需人工确认。',compare:'无需登记，分别上传两张照片。相似度不是身份概率。',analysis:'黄点标记双眼、鼻尖和嘴角。质量分综合清晰度、亮度、脸宽与偏转，添加参照图可查看相似度。'}[mode]
  return tabs+`<div class="labPanel"><b>${names[mode]}</b>${tip}<br><small>仅供测试，不写入核验记录。请仅使用获授权的照片。</small></div><div class="labGrid">${panel(0)}${mode==='search'?'':panel(1)}</div><div class="labActions"><button ${waiting?'disabled':''} onclick="Lab.change('${mode}')">清空</button><button class="labPrimary" ${waiting||!photos[0]||(mode==='compare'&&!photos[1])?'disabled':''} onclick="Lab.run()">${waiting?'处理中…':'开始'+names[mode]}</button></div><div id="labResult" role="status" class="${answer||error?'labPanel labResult':''}">${summary()}</div>`
 }
 return {pick,set,run,change,html,paint,clear,get mode(){return mode}}
})()
