"""Independent desktop launcher. Run using Python 3.11."""
from pathlib import Path
import os, sys, subprocess, venv, hashlib, urllib.request, webbrowser

def main():
    os.chdir(Path(__file__).resolve().parent)
    url='http://127.0.0.1:18764'
    try:
        if urllib.request.urlopen(url+'/health',timeout=2).read()==b'"exam2"':
            print('明鉴已运行，正在打开已有实例。')
            webbrowser.open(url)
            return
    except OSError:
        pass
    if sys.version_info[:2]!=(3,11):
        raise SystemExit('Please use Python 3.11')
    env=Path('.venv')
    exe=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    marker=env/'installed.sha256'
    digest=hashlib.sha256(Path('requirements.txt').read_bytes()).hexdigest()
    if not exe.exists():
        venv.create(env,with_pip=True)
    def run(*args):
        subprocess.run([str(exe),*args],check=True)
    if not marker.exists() or marker.read_text()!=digest:
        run('-m','pip','install','-r','requirements.txt')
        marker.write_text(digest)
    run('models_setup.py')
    print(url,flush=True)
    run('server.py')
if __name__=='__main__':
    main()
