import time
from vision import face,decode,np
def evaluate(op,e,images,db,t):
 start=time.perf_counter()
 if not isinstance(images,list) or len(images) not in {'search':[1],'compare':[2],'analysis':[1,2]}[op]:raise ValueError('请按要求提供图片')
 out=dict(details=[],status='分析完成',reason='',threshold=t)
 vectors=[]
 for i,s in enumerate(images):
  if not isinstance(s,str):raise ValueError('无效图片')
  info={}
  try:
   im=decode(s)
   info['shape']=list(im.shape[:2])
   z,crop,_=face(im,info=info)
  except ValueError as err:raise ValueError('图片 '+str(i+1)+' · '+str(err))
  vectors.append(z)
  info['crop']=crop
  out['details'].append(info)
 if any(x is None for x in vectors):
  out.update(status='请重拍',reason='；'.join('图%d '%(i+1)+'、'.join(v['notes']) for i,v in enumerate(out['details']) if v['notes']))
 elif len(vectors)==2:
  value=float(vectors[0]@vectors[1])
  out.update(score=round(value,5),status='匹配' if value>=t else '需复核' if value>=t-.12 else '不匹配',reason='两图特征相似度，仅作参考')
 elif op=='search':
  if not db.execute('select 1 from exams where id=?',(e,)).fetchone():raise ValueError('请选择有效场次')
  cutoff=max(.50,t)
  hits=[];v=vectors[0]
  for code,name,z in db.execute('select code,name,z from people where e=? and z is not null',(e,)):
   if len(z)!=v.nbytes:continue
   value=float(np.frombuffer(z,np.float32)@v)
   if np.isfinite(value):hits.append((value,code,name))
  out.update(count=len(hits),threshold=cutoff)
  if not hits:out.update(status='无可搜索人脸',reason='请先在本场考生管理中录入登记照')
  else:
   hits.sort(reverse=True)
   top,code,name=hits[0]
   gap=top-hits[1][0] if len(hits)>1 else None
   out.update(score=round(top,5),gap=None if gap is None else round(gap,5))
   if top<cutoff:out.update(status='未匹配',reason='最高相似度不足，请核对场次或重新拍摄')
   elif gap is not None and gap<.06:out.update(status='需复核',reason='前两名分差不足 0.06，无法唯一确定')
   else:
    out.update(status='找到候选人',name=name,code=code,reason='仅为本场候选，请人工核对',portrait=db.execute('select photo from people where e=? and code=?',(e,code)).fetchone()[0])
 out['ms']=round((time.perf_counter()-start)*1000)
 return out
