from vision import *
import time,sqlite3,os,json,threading
from pathlib import Path
from openpyxl import Workbook,load_workbook
os.umask(0o077)
lock=threading.Lock()
db=sqlite3.connect(os.getenv('EXAM_DB','exam.sqlite'),check_same_thread=False)
db.row_factory=sqlite3.Row
db.executescript("""
pragma journal_mode=WAL;
pragma secure_delete=ON;
create table if not exists exams(id integer primary key autoincrement,title,room,start,finish,closed default 0);
create table if not exists people(e,code,name,photo,z,primary key(e,code));
create index if not exists names on people(e,name);
create table if not exists logs(id integer primary key autoincrement,e,stamp default(datetime('now','localtime')),code,name,status,reason,scores,ms,review default '',threshold);
create index if not exists timeline on logs(e,id);
create table if not exists config(id integer primary key,threshold);
insert or ignore into config values(1,0.42);
""")
if 'mobile' not in [r[1] for r in db.execute('pragma table_info(logs)')]:
 db.execute('alter table logs add column mobile integer default 0')
db.execute('create index if not exists mobile_timeline on logs(e,mobile,id)')
def rows(sql,*args):return [dict(r) for r in db.execute(sql,args)]
def need(ok,msg):
 if not ok:raise ValueError(msg)
def register(e,code,name,s):
 need(re.fullmatch('[a-zA-Z0-9_-]{1,30}',code) and re.fullmatch('[一-龥·]{2,16}',name),'请核对考号与中文姓名')
 z,p,_=face(decode(s))
 if not db.execute('update people set photo=?,z=? where e=? and code=? and name=? and z is null',(p,z.tobytes(),e,code,name)).rowcount:
  db.execute('insert into people values(?,?,?,?,?)',(e,code,name,p,z.tobytes()))
def demo(i):
 a=cv.imread(i+'.jpg');h,w=a.shape[:2]
 return jpg(a),jpg(cv.convertScaleAbs(a[:int(.83*h),int(.6*w):],alpha=.84))
samples=[demo(i) for i in 'AB'] if all(Path(i+'.jpg').is_file() for i in 'AB') else []
if not rows('select id from exams'):
 with db:
  db.execute("insert into exams(id,title,room,start,finish) values(1,'教学演示场','机房 01','','')")
  for i,n in enumerate(['韦小宝','奥巴马'] if samples else []):register(1,'DEMO0'+str(i+1),n,samples[i][0])
# Display scale only. Knots use the local 400-person evaluation distribution.
def rating(v):
 return round(float(np.interp(v,[0,.118,.343,.415,.604,.774,1],[0,12,35,55,90,98,100])),1)
def rating_list(raw):
 try:return [rating(v) for v in json.loads(raw)]
 except (ValueError,TypeError):return []
def display_reason(text):return text.replace('三组相似度均达到阈值','三组人脸比对均一致')
def threshold():return db.execute('select threshold from config').fetchone()[0]
def lookup(e,im):
 name=readname(im)
 hits=rows('select * from people where e=? and name=?',e,name)
 return name,hits
def preview(e,card):
 name,hits=lookup(e,decode(card))
 if not hits:return dict(message=name+' · 本场名单无此姓名')
 if len(hits)>1:return dict(message=name+' · 同名考生，请人工核对考号')
 a=hits[0]
 return dict(message=name+' · '+a['code']+(' · 已找到登记照' if a['z'] is not None else ' · 尚未录入登记照'))
def verify(e,card,frames):
 start=time.perf_counter();t=threshold()
 out=dict(code='',name='',status='需复核',reason='',scores=[],pics=[],threshold=t)
 try:
  im=decode(card);name,hits=lookup(e,im);out['name']=name
  if not hits:out.update(status='异常',reason='本场名单无此姓名')
  else:
   need(len(hits)==1,'同名考生，请人工核对考号')
   a=hits[0];out['code']=a['code'];need(a['z'] is not None,'该考生尚未录入登记照');x=np.frombuffer(a['z'],np.float32)
   out['pics']=[a['photo']]
   need(1<=len(frames)<=5,'请补充现场照')
   good=[];err=''
   for f in frames:
    try:good.append(face(decode(f)))
    except ValueError as ex:err=str(ex)
   need(len(good)>len(frames)//2,'现场照：'+err)
   good.sort(key=lambda r:r[2],reverse=True)
   need(all(g[0]@good[0][0]>=t for g in good),'连续帧不一致，请重拍')
   y=unit(np.mean([g[0] for g in good],axis=0))
   main=float(x@y)
   out.update(primary='匹配' if main>=t else '需复核' if main>=t-.12 else '相似度不足',scores=[round(main,4)],pics=[a['photo'],good[0][1]])
   try:z,p,_=face(im)
   except ValueError as ex:raise ValueError('证件头像未完成比对，请重拍证件或人工复核。'+str(ex))
   vals=[main,float(x@z),float(y@z)]
   bad=[k for k,v in zip(['登记与现场','登记与证件','现场与证件'],vals) if v<t]
   out.update(pics=[a['photo'],good[0][1],p],scores=[round(v,4) for v in vals],status='一致' if not bad else '异常' if min(vals)<t-.12 else '需复核',reason='、'.join(bad)+' 相似度不足' if bad else '三组人脸比对均一致')
 except ValueError as ex:out['reason']=str(ex)
 out['ratings']=[rating(v) for v in out['scores']]
 out['advice']={'一致':'请监考员确认本人及证件原件','异常':'请核对名单、现场人员及证件原件，人工处理','需复核':'请按提示补充材料、重拍或人工复核'}[out['status']]
 out['ms']=round((time.perf_counter()-start)*1000)
 out['id']=db.execute('insert into logs(e,code,name,status,reason,scores,ms,threshold) values(?,?,?,?,?,?,?,?)',(e,out['code'],out['name'],out['status'],out['reason'],json.dumps(out['scores']),out['ms'],t)).lastrowid
 return out
def action(d):
 op=d['op'];e=int(d.get('e',1))
 exams=rows('select * from exams order by id desc')
 if op in ('search','compare','analysis'):
  from lab import evaluate
  r=evaluate(op,e,d.get('images'),db,threshold())
  if 'score' in r:r['rating']=rating(r['score'])
  return r
 if op=='state':
  if not any(x['id']==e for x in exams):e=1
  return dict(demo=bool(samples),e=e,exams=exams,people=rows("select code,name,photo is not null ready from people where e=? order by code",e),logs=[dict(r,ratings=rating_list(r['scores']),reason=display_reason(r['reason'])) for r in rows('select * from logs where e=? order by id desc',e)],threshold=threshold())
 if op=='sample':return samples
 exam=rows('select * from exams where id=?',e)
 need(exam,'场次不存在')
 if op=='exam':
  from datetime import datetime
  title,room,start,end=[d[k].strip() for k in ('title','room','start','finish')]
  need(title and room and datetime.fromisoformat(start)<datetime.fromisoformat(end),'请填写场次、考场及有效时间')
  return dict(e=db.execute('insert into exams(title,room,start,finish) values(?,?,?,?)',(title,room,start,end)).lastrowid)
 if op=='close':db.execute('update exams set closed=1-closed where id=?',(e,))
 elif op=='settings':
  t=float(d['threshold']);need(.3<=t<=.85,'阈值范围 0.30 至 0.85');db.execute('update config set threshold=?',(t,))
 elif op=='clear':db.execute('delete from logs where e=?',(e,))
 elif op=='backup':
  b=sqlite3.connect('backup.sqlite');db.backup(b);b.close()
 elif op=='review':
  need(d['value'] in ['人工确认','未通过'],'无效决定')
  need(db.execute("update logs set review=? where e=? and id=? and status!='一致' and review=''",(d['value'],e,d['id'])).rowcount,'记录已处理或不存在')
 elif op=='sheet':
  from zipfile import ZipFile
  f=io.BytesIO(base64.b64decode(d['file'].split(',')[-1]))
  with ZipFile(f) as z:need(sum(i.file_size for i in z.infolist())<8000000,'表格过大')
  book=load_workbook(f,read_only=True);it=book.active.iter_rows(values_only=True,max_col=2,max_row=1002)
  need(next(it,None)==('考号','姓名'),'前两列应为考号、姓名')
  pairs=[[str(x or '').strip(),str(y or '').strip()] for x,y in it if x or y];book.close()
  need(0<len(pairs)<=1000,'每批 1 至 1000 人');return dict(pairs=pairs)
 elif op=='export':
  w=Workbook();s=w.active;s.append(['时间','考号','姓名','结论','原因','匹配评分（登记与现场 / 登记与证件 / 现场与证件，满分100）','耗时ms','人工决定'])
  for row in db.execute('select stamp,code,name,status,reason,scores,ms,review from logs where e=? order by id',(e,)):s.append([display_reason(v) if i==4 else ' / '.join(f'{n:.1f}' for n in rating_list(v)) if i==5 else v for i,v in enumerate(row)])
  f=io.BytesIO();w.save(f);return dict(file=base64.b64encode(f.getvalue()).decode())
 else:
  need(not exam[0]['closed'],'场次已结束，请先重新开放')
  if op=='lookup':return preview(e,d['card'])
  if op=='verify':
   r=verify(e,d['card'],d['frames'])
   if d.get('mobile'):db.execute('update logs set mobile=1 where id=?',(r['id'],))
   return r
  if op=='add':register(e,d['code'].strip(),d['name'].strip(),d['photo'])
  elif op=='delete':
   need(not samples or e!=1 or d['code'] not in ('DEMO01','DEMO02'),'保留内置演示样本')
   db.execute('delete from people where e=? and code=?',(e,d['code']))
  else:raise ValueError('未知操作')
 return {}
