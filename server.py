import pairing
from core import *
import uvicorn,webbrowser
from fastapi import FastAPI,Request
from fastapi.responses import FileResponse,JSONResponse
from starlette.concurrency import run_in_threadpool
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
url='http://127.0.0.1:18764'
@app.get('/health')
def health():return 'exam2'
@app.get('/lab.js')
def lab_script():return FileResponse('lab.js',media_type='application/javascript',headers={'Cache-Control':'no-store'})
@app.get('/')
def index():return FileResponse('index.html',headers={'Cache-Control':'no-store','X-Frame-Options':'DENY'})
def handle(d):
 with lock,db:
  if d.get("op")=="disconnect":pairing.stop();return {}
  if d.get("op")=="pair":
   exams=rows("select * from exams where id=? and closed=0",int(d["e"]))
   need(exams,"请先开放场次")
   exams[0]['since']=db.execute('select coalesce(max(id),0) from logs').fetchone()[0]
   return pairing.start(exams[0],handle)
  if d.get('op')=='phone_status':
   srv=pairing.active
   if not srv or srv.exam_id!=int(d['e']):return dict(active=False)
   last=db.execute('select coalesce(max(id),0) from logs where e=? and mobile=1 and id>?',(srv.exam_id,srv.since)).fetchone()[0]
   return dict(active=True,last=last)
  return action(d)
@app.post('/api')
async def api(request:Request):
 if request.headers.get('origin')!=url or request.headers.get('host')!='127.0.0.1:18764':return JSONResponse({},403)
 if not 0<int(request.headers.get('content-length','0'))<18000000:return JSONResponse({'error':'图片过大，请压缩'})
 try:return await run_in_threadpool(handle,await request.json())
 except sqlite3.IntegrityError:return {'error':'该场次已存在此考号'}
 except ValueError as ex:return {'error':str(ex)}
 except Exception:return {'error':'处理失败，请检查输入或文件格式'}
if __name__=='__main__':
 import sys
 if '--quiet' not in sys.argv:threading.Timer(1,lambda:webbrowser.open(url)).start()
 uvicorn.run(app,host='127.0.0.1',port=18764,access_log=False,limit_concurrency=6)
