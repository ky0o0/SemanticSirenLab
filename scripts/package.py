"""迁移源码包：排除venv/运行时，保留元数据、图表和公开样本；上游资产按哈希重建。"""
import argparse,hashlib,json,os,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT.parent/'SemanticSirenLab-migration.zip');p.add_argument('--data',action='store_true');args=p.parse_args()
    roots=['backend','java','scripts','tests','docs','research','samples','vendor/licenses','vendor/speechbrain']
    files=[f for f in ROOT.iterdir() if f.is_file() and f.suffix in ('.md','.cmd','.txt','.json')]
    files += [ROOT/'.gitignore',ROOT/'.gitattributes',ROOT/'vendor/manifest.json']
    for folder in roots:
        for current,dirs,names in os.walk(ROOT/folder):
            dirs[:]=[d for d in dirs if d not in ('__pycache__','.git')]
            for name in names:
                path=Path(current)/name
                if path.suffix not in ('.pyc','.html','.wav','.mp3','.flac','.ogg','.dpapi','.log') and name!='test-log.txt' and not name.startswith('.'):files.append(path)
    if args.data:
        files=[f for f in (ROOT/'experiments').rglob('*') if f.is_file() and f.suffix not in ('.jar','.log')]
    with zipfile.ZipFile(args.output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for path in sorted(set(files)):
            z.write(path,'SemanticSirenLab/'+path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(args.output) as z:
        if z.testzip() is not None:raise RuntimeError('ZIP CRC failed')
        if any('/.venv/' in n or '/.runtime/' in n for n in z.namelist()):raise RuntimeError('Nonportable environment included')
    print(json.dumps(dict(file=str(args.output),bytes=args.output.stat().st_size,sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))
if __name__=='__main__':main()
