from pathlib import Path
import hashlib, urllib.request, zipfile, tempfile, shutil, time
URL='https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_sc.zip'
def setup():
    checks={Path(p):h for h,p in (line.split() for line in Path('模型校验.txt').read_text(encoding='utf8').splitlines() if line.strip())}
    def valid(p):return p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==checks[p]
    if all(map(valid,checks)):return
    Path('models').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir='models') as tmp:
        archive=Path(tmp)/'models.zip'
        for attempt in range(3):
            try:
                with urllib.request.urlopen(URL,timeout=60) as source,archive.open('wb') as dest:
                    shutil.copyfileobj(source,dest)
                break
            except OSError:
                if attempt==2:raise
                time.sleep(2)
        with zipfile.ZipFile(archive) as z:
            for p,h in checks.items():
                data=z.read(next(n for n in z.namelist() if n.split('/')[-1]==p.name))
                if hashlib.sha256(data).hexdigest()!=h:raise ValueError('模型校验失败')
                temp=Path(tmp)/p.name
                temp.write_bytes(data)
                temp.replace(p)
if __name__=='__main__':setup()
