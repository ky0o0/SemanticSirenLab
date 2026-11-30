"""只检查当前项目的Git候选文件和交付ZIP；不读取被忽略的凭证目录。"""
import argparse,hashlib,json,re,subprocess,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DENIED={'.wav','.mp3','.flac','.ogg','.m4a','.pt','.pth','.onnx','.h5','.tflite','.ckpt','.pb','.dpapi','.pem','.key','.safetensors','.keras','.weights','.pkl','.pickle','.bin','.npz','.npy','.torchscript'}
SECRETS=re.compile(rb'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{24,}|hf_[A-Za-z0-9]{24,}')
PRIVATE=re.compile(rb'(?i)[a-z]:[\\/]+users[\\/]+kyojo')

def inspect(name,data):
    issues=[];path=Path(name)
    if path.suffix.lower() in DENIED or any(p in ('.runtime','.git') or p.startswith('.venv') for p in path.parts):issues.append('restricted asset')
    if len(data)>50*1024*1024:issues.append('unexpected large file')
    if SECRETS.search(data):issues.append('credential-like content')
    if path.suffix.lower() not in ('.png','.svg') and PRIVATE.search(data):issues.append('absolute private user path')
    return [dict(file=name,issue=i) for i in issues]

def publication_issues(policy,names):
    issues=[]
    if not isinstance(policy,dict) or policy.get('repository')!='ky0o0/SemanticSirenLab' or policy.get('expected_visibility')!='public' or policy.get('public_upload_authorized') is not True:
        return [dict(file='config/publication-policy.json',issue='public upload policy missing or unexpected destination')]
    if any(policy.get(k) is not False for k in ['distribute_audio','distribute_model_weights','distribute_private_information']):issues.append(dict(file='config/publication-policy.json',issue='public exclusion policy weakened'))
    minimum={'vendor/licenses/SemanticHearing-LICENSE.txt','vendor/licenses/TensorFlow-YAMNet-LICENSE.txt','vendor/licenses/FlatLaf-LICENSE.txt','vendor/speechbrain/LICENSE'}
    if not minimum.issubset(set(policy.get('required_license_files',[]))):issues.append(dict(file='config/publication-policy.json',issue='required license list weakened'))
    for name in ['PUBLICATION.md',*policy.get('required_license_files',[])]:
        if name not in names:issues.append(dict(file=name,issue='required public review/license missing'))
    for name in names:
        if Path(name).suffix.lower() in {'.zip','.7z','.tar','.gz','.rar'}:issues.append(dict(file=name,issue='opaque archive not allowed in public source snapshot'))
    return issues

def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',type=Path,action='append',default=[]);p.add_argument('--output',type=Path)
    p.add_argument('--ref',help='Audit committed tree bytes, e.g. HEAD; no ignored runtime files are read');p.add_argument('--public',action='store_true',help='Require authorized public policy, source license review and no opaque archives');args=p.parse_args()
    issues=[];count=0;commit=None;policy=None
    if args.ref:
        if args.ref.startswith('-') or not re.fullmatch(r'[A-Za-z0-9_./-]+',args.ref):raise ValueError('Invalid Git ref')
        commit=subprocess.run(['git','-C',str(ROOT),'rev-parse','--verify',args.ref+'^{commit}'],check=True,capture_output=True,text=True).stdout.strip()
        run=subprocess.run(['git','-C',str(ROOT),'ls-tree','-r','--name-only','-z',commit],check=True,capture_output=True)
        names=[n.decode('utf-8') for n in run.stdout.split(b'\0') if n]
        requests=''.join(commit+':'+name+'\n' for name in names).encode('utf-8')
        objects=subprocess.run(['git','-C',str(ROOT),'cat-file','--batch'],input=requests,check=True,capture_output=True).stdout
        at=0
        for name in names:
            end=objects.index(b'\n',at);header=objects[at:end].split();length=int(header[-1]);at=end+1
            if header[-2]!=b'blob':raise ValueError('Expected Git blob')
            blob=objects[at:at+length];issues+=inspect(name,blob);count+=1;at+=length+1
            if name=='config/publication-policy.json':policy=json.loads(blob)
        if at!=len(objects):raise ValueError('Git object boundary mismatch')
    else:
        run=subprocess.run(['git','-C',str(ROOT),'ls-files','--cached','--others','--exclude-standard','-z'],check=True,capture_output=True)
        names=set(n.decode('utf-8') for n in run.stdout.split(b'\0') if n)
        for name in sorted(names):
            file=ROOT/name
            if file.is_file():
                issues+=inspect(name,file.read_bytes());count+=1
                if name=='config/publication-policy.json':policy=json.loads(file.read_text(encoding='utf-8'))
    if args.public:issues+=publication_issues(policy,names)
    archives=[]
    for file in args.zip:
        with zipfile.ZipFile(file) as z:
            crc=z.testzip()
            if crc:issues.append(dict(file=crc,issue='ZIP CRC failure'))
            for entry in z.infolist():
                if not entry.is_dir():issues+=inspect(entry.filename,z.read(entry))
            archives.append(dict(file=file.name,entries=len(z.infolist()),bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
    result=dict(passed=not issues,git_candidate_files=count,committed_tree=commit,public_upload_review=args.public,archives=archives,issues=issues,
                scope='Current project Git candidate files and explicitly named ZIPs only; ignored runtime credentials are not read.')
    if args.output:args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if not issues else 1)
if __name__=='__main__':main()
