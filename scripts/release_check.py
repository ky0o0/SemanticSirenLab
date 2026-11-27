"""只检查当前项目的Git候选文件和交付ZIP；不读取被忽略的凭证目录。"""
import argparse,hashlib,json,re,subprocess,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DENIED={'.wav','.mp3','.flac','.ogg','.m4a','.pt','.pth','.onnx','.dpapi','.pem','.key'}
SECRETS=re.compile(rb'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{24,}')
PRIVATE=re.compile(rb'(?i)[a-z]:[\\/]+users[\\/]+kyojo')

def inspect(name,data):
    issues=[];path=Path(name)
    if path.suffix.lower() in DENIED or any(p in ('.runtime','.git') or p.startswith('.venv') for p in path.parts):issues.append('restricted asset')
    if len(data)>50*1024*1024:issues.append('unexpected large file')
    if SECRETS.search(data):issues.append('credential-like content')
    if path.suffix.lower() not in ('.png','.svg') and PRIVATE.search(data):issues.append('absolute private user path')
    return [dict(file=name,issue=i) for i in issues]

def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',type=Path,action='append',default=[]);p.add_argument('--output',type=Path);args=p.parse_args()
    run=subprocess.run(['git','-C',str(ROOT),'ls-files','--cached','--others','--exclude-standard','-z'],check=True,capture_output=True)
    names=set(n.decode('utf-8') for n in run.stdout.split(b'\0') if n);issues=[];count=0
    for name in sorted(names):
        file=ROOT/name
        if file.is_file():issues+=inspect(name,file.read_bytes());count+=1
    archives=[]
    for file in args.zip:
        with zipfile.ZipFile(file) as z:
            crc=z.testzip()
            if crc:issues.append(dict(file=crc,issue='ZIP CRC failure'))
            for entry in z.infolist():
                if not entry.is_dir():issues+=inspect(entry.filename,z.read(entry))
            archives.append(dict(file=file.name,entries=len(z.infolist()),bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    result=dict(passed=not issues,git_candidate_files=count,archives=archives,issues=issues,
                scope='Current project Git candidate files and explicitly named ZIPs only; ignored runtime credentials are not read.')
    if args.output:args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if not issues else 1)
if __name__=='__main__':main()
