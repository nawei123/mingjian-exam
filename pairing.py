import socket,ipaddress,threading,os,time,base64,json,secrets
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from nacl.secret import SecretBox
import cv2 as cv
active=None
def localip():
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
  s.connect(('192.0.2.1',80));ip=s.getsockname()[0]
 if not any(ipaddress.ip_address(ip) in ipaddress.ip_network(n) for n in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')):raise ValueError('请先连接受信任的私人热点')
 return ip
def stop():
 global active
 if active:
  old=active;active=None;old.shutdown();old.server_close()
def start(exam,process):
 global active
 ip=localip();stop()
 from nacl.utils import random
 key=random(32);box=SecretBox(key)
 deadline=time.monotonic()+1200;seen=set();gate=threading.Lock()
 class Phone(BaseHTTPRequestHandler):
  timeout=10
  def log_message(self,*args):pass
  def send(self,b,mime):
   self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(b)
  def do_GET(self):
   if self.path!='/':return self.send_error(404)
   self.send(Path('phone.html').read_bytes().replace(b'/*LAB*/',Path('lab.js').read_bytes()).replace(b'/*NACL*/',Path('nacl-fast.min.js').read_bytes()),'text/html;charset=utf-8')
  def do_POST(self):
   if self.path!='/check' or self.headers.get('Origin')!=origin:return self.send_error(403)
   try:
    n=int(self.headers['Content-Length'])
    if not 40<n<5500000:return self.send_error(413)
    body=self.rfile.read(n);d=json.loads(box.decrypt(body))
    with gate:
     if self.server is not active or time.monotonic()>deadline or body[:24] in seen or len(seen)>5000:return self.send_error(403)
     seen.add(body[:24])
    if d.get('op')=='info':r=dict(title=exam['title'],room=exam['room'])
    elif d.get('op') in ('search','compare','analysis'):
     try:
      r=process(dict(op=d['op'],e=exam['id'],images=d.get('images')))
      r.pop('portrait',None)
     except ValueError as err:r={'error':str(err)}
    elif d.get('op')=='lookup' and isinstance(d.get('c'),str):
     try:r=process(dict(op='lookup',e=exam['id'],card=d['c']))
     except ValueError as err:r={'error':str(err)}
    elif d.get('op')=='verify' and isinstance(d['b'],str) and isinstance(d['c'],str):
     try:
      r=process(dict(op='verify',e=exam['id'],card=d['c'],frames=[d['b']],mobile=True))
      r.pop('pics',None)
     except ValueError as err:r={'error':str(err)}
    else:return self.send_error(403)
    self.send(bytes(box.encrypt(json.dumps(dict(answer=r,request=d['request'])).encode())),'application/octet-stream')
   except Exception:self.send_error(400)
 try:srv=ThreadingHTTPServer((ip,0),Phone)
 except OSError:raise ValueError('热点连接失败，检查网络后重试')
 origin=f'http://{ip}:{srv.server_port}'
 link=origin+'/#'+base64.urlsafe_b64encode(key).decode().rstrip('=')
 import qrcode,io
 buf=io.BytesIO()
 qrcode.make(link,box_size=8,border=5).save(buf,format='PNG')
 qr=base64.b64encode(buf.getvalue()).decode()
 srv.exam_id=exam["id"];srv.since=exam.get("since",0)
 active=srv
 threading.Thread(target=srv.serve_forever,args=(.1,),daemon=True).start()
 def expire():
  if active is srv:stop()
 t=threading.Timer(1200,expire);t.daemon=True;t.start()
 return dict(link=link,qr='data:image/png;base64,'+qr)
