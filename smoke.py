import os, subprocess,sys,time,urllib.request,json,re
from pathlib import Path
os.environ['EXAM_DB']=':memory:'
from server import handle,pairing,url
from vision import np,run,rec,jpg
assert run(rec,np.zeros((112,112,3),np.uint8),127.5)[0].size==512
assert not handle(dict(op='state'))['people']
pairing.localip=lambda:'127.0.0.1'
assert handle(dict(op='pair',e=1))['qr']
handle(dict(op='disconnect'))
img=jpg(np.zeros((256,256,3),np.uint8))
assert handle(dict(op='verify',card=img,frames=[img]))['status']=='需复核'
assert handle(dict(op='export'))['file']
for f in ('index.html','phone.html','lab.js'):
    src=Path(f).read_text(encoding='utf8')
    for js in [src] if f.endswith('.js') else re.findall('<script>(.*?)</script>',src,re.S):
        subprocess.run(['node','--check'],input=js.encode(),check=True)
proc=subprocess.Popen([sys.executable,'server.py','--quiet'])
try:
    for i in range(60):
        if proc.poll() is not None:raise RuntimeError('startup failed')
        try:
            assert b'exam2' in urllib.request.urlopen(url+'/health',timeout=2).read()
            break
        except OSError:time.sleep(.5)
    else:raise TimeoutError()
    req=urllib.request.Request(url+'/api',b'{"op":"state"}',headers={'Origin':url,'Content-Type':'application/json'})
    assert json.load(urllib.request.urlopen(req))['e']==1
finally:
    proc.terminate()
    proc.wait(timeout=10)
print('PASS')
