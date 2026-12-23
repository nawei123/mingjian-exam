import base64,io,re
from PIL import Image,ImageOps
import numpy as np,cv2 as cv,onnxruntime as ort
from rapidocr_onnxruntime import RapidOCR
cv.setNumThreads(1)
def session(f):
 o=ort.SessionOptions();o.intra_op_num_threads=2;o.inter_op_num_threads=1
 o.enable_cpu_mem_arena=False
 return ort.InferenceSession('models/'+f+'.onnx',o,providers=['CPUExecutionProvider'])
det=session('det_500m')
rec=session('w600k_mbf')
ocr=RapidOCR(det_limit_side_len=192,max_side_len=768,intra_op_num_threads=2,inter_op_num_threads=1)
def decode(s):
 try:
  im=Image.open(io.BytesIO(base64.b64decode(s.split(',')[-1])))
  if im.width*im.height>16000000 or min(im.size)<60:raise ValueError()
  im=ImageOps.exif_transpose(im);im.thumbnail((1280,1280))
  return cv.cvtColor(np.asarray(im.convert('RGB')),cv.COLOR_RGB2BGR)
 except Exception:raise ValueError('图片无法读取，请使用清晰的 JPG 或 PNG')
def jpg(im):
 return 'data:image/jpeg;base64,'+base64.b64encode(cv.imencode('.jpg',im,[1,95])[1]).decode()
def run(m,x,std):
 return m.run(None,{m.get_inputs()[0].name:cv.dnn.blobFromImage(x,1/std,mean=(127.5,)*3,swapRB=True)})
def unit(z):return z/max(1e-9,np.linalg.norm(z))
target=np.float32([[38.2946,51.6963],[73.5318,51.5014],[56.0252,71.7366],[41.5493,92.3655],[70.7299,92.2041]])
def face(im,retry=True,info=None):
 h,w=im.shape[:2];size=640;r=size/max(h,w)
 pad=np.zeros((size,size,3),np.uint8);x=cv.resize(im,(round(w*r),round(h*r)));pad[:x.shape[0],:x.shape[1]]=x
 y=run(det,pad,128);boxes=[];scores=[];points=[]
 for i,s in enumerate([8,16,32]):
  for j in np.flatnonzero(y[i].reshape(-1)>.57):
   a,b=(j//2)%(size//s),(j//2)//(size//s)
   l,t,u,v=y[i+3].reshape(-1,4)[j]
   boxes.append((np.array([a-l,b-t,l+u,t+v])*s/r).tolist())
   points.append((y[i+6].reshape(-1,5,2)[j]+[a,b])*s/r)
   scores.append(float(y[i].reshape(-1)[j]))
 ids=cv.dnn.NMSBoxes(boxes,scores,.57,.4)
 if len(ids)==0 and retry:
  k=max(h,w)//3
  result=face(cv.copyMakeBorder(im,k,k,k,k,cv.BORDER_CONSTANT,value=(110,110,110)),False,info)
  if info is not None:
   info['points']=(np.array(info['points'])-k).tolist()
   info['box'][:2]=[v-k for v in info['box'][:2]]
  return result
 if len(ids)!=1:raise ValueError('未检测到人脸，请靠近并正视镜头' if not len(ids) else '画面有多人，请单人入镜')
 j=int(np.ravel(ids)[0]);p=np.float32(points[j])
 if info is None and boxes[j][2]<55:raise ValueError('人脸太小，请靠近')
 if info is None and abs(p[2,0]-p[:2,0].mean())>np.linalg.norm(p[1]-p[0])*.38:raise ValueError('请正视镜头')
 M,_=cv.estimateAffinePartial2D(p,target,method=cv.LMEDS)
 if M is None:raise ValueError('人脸无法对齐')
 crop=cv.warpAffine(im,M,(112,112))
 gray=cv.cvtColor(crop,cv.COLOR_BGR2GRAY)
 sharp=cv.Laplacian(gray,cv.CV_32F).var()
 if info is not None:
  light=float(gray.mean());size=float(boxes[j][2])
  yaw=float(abs(p[2,0]-p[:2,0].mean())/max(np.linalg.norm(p[1]-p[0]),1))
  notes=[msg for flag,msg in [(size<55,'请靠近镜头'),(yaw>.38,'请正视镜头'),(not 45<light<226,'请调整光线'),(sharp<24,'画面模糊，请保持静止')] if flag]
  score=round(100*(.35*min(1,float(sharp)/120)+.25*max(0,1-abs(light-135)/130)+.2*min(1,size/120)+.2*max(0,1-yaw/.5)))
  info.update(points=p.tolist(),box=boxes[j],quality=score,light=round(light),sharp=round(float(sharp),1),width=round(size),yaw=round(yaw,3),notes=notes)
  if notes:return None,jpg(crop),float(sharp)
 if not 45<gray.mean()<226:raise ValueError('光线过暗或过亮，请调整光源')
 if sharp<24:raise ValueError('人脸模糊，请保持静止')
 return unit(run(rec,crop,127.5)[0].flatten()),jpg(crop),float(sharp)
def readname(im):
 h,w=im.shape[:2]
 for part in [im[:int(h*.49),:int(w*.64)],im]:
  rows,_=ocr(part.copy(),use_cls=True)
  names=[]
  for i,(box,text,conf) in enumerate(rows or []):
   s=re.sub(r'[\s:：]','',text)
   if s=='姓名' and i+1<len(rows):
    bb,t,v=rows[i+1]
    if bb[0][0]>box[0][0] and abs(bb[0][1]-box[0][1])<abs(box[2][1]-box[0][1]):
     s+=t;conf=min(v,conf)
   if re.fullmatch('姓名[一-龥·]{2,16}',s) and conf>=.90:names.append(s[2:])
  if len(names)==1:return names[0]
 raise ValueError('姓名不清晰，请将证件摆正，避免反光')
