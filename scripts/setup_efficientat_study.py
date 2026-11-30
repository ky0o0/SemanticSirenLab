"""Project-local CPU research setup. No devices, login, training or app changes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def download(url, target, expected):
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            raise ValueError('Preserve unexpected existing file; checksum differs: '+target.name)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix+'.partial')
    with urllib.request.urlopen(url, timeout=60) as response, partial.open('wb') as output:
        while chunk := response.read(1024*1024):
            output.write(chunk)
    if hashlib.sha256(partial.read_bytes()).hexdigest() != expected:
        raise ValueError('Download checksum differs; partial preserved')
    partial.replace(target)


def main():
    cfg=json.loads((ROOT/'config/efficientat-research.json').read_text(encoding='utf-8'))
    base=ROOT/'.venv/Scripts/python.exe'
    if not base.is_file(): raise FileNotFoundError('Set up existing project CPU Python first')
    env=ROOT/'.venv-efficientat'
    python=env/'Scripts/python.exe'
    if not python.is_file(): subprocess.run([str(base),'-m','venv',str(env)],check=True)
    # A separate venv does not inherit its parent venv's site-packages. This is
    # read-only reuse of the existing CPU torch; dependencies installed below
    # remain in the research environment. Never change the application's venv.
    (env/'Lib/site-packages/project-base-readonly.pth').write_text(str(ROOT/'.venv/Lib/site-packages')+'\n',encoding='utf-8')
    subprocess.run([str(python),'-m','pip','install','--no-deps','--index-url','https://download.pytorch.org/whl/cpu',
                    'torchvision==0.14.1+cpu','torchaudio==0.13.1+cpu'],check=True)
    subprocess.run([str(python),'-m','pip','install','requests==2.32.5'],check=True)
    work=ROOT/'.runtime/efficientat'
    archive=work/'source-a425fdc.zip'
    download(cfg['source_url'],archive,cfg['source_sha256'])
    source=work/('EfficientAT-'+cfg['commit'])
    if not source.exists():
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                (work/entry.filename).resolve().relative_to(work.resolve())
            z.extractall(work)
    for model in cfg['models'].values():
        download(cfg['weight_url_prefix']+model['filename'],work/'weights'/model['filename'],model['sha256'])
    print('Official pinned CPU research environment ready; application defaults and devices unchanged.')


if __name__=='__main__': main()
