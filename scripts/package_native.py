"""Package a tested native image without generated settings, credentials or audio.

The public Java runtime directory is named runtime (no leading dot). Application
.runtime is private and never included, even if smoke tests created UI settings.
"""
import argparse,hashlib,json,os,zipfile
from pathlib import Path
from release_check import inspect

def excluded(relative):
    parts=relative.parts
    return (any(p in ('.runtime','.git','__pycache__') or p.startswith('.venv') for p in parts)
            or parts[:2]==('app','experiments') or relative.suffix in ('.log','.pyc')
            or relative.name in ('local.json','BACKUP_STATUS.json','.env') or relative.name.startswith('.env.'))

def package(image,out):
    image=image.resolve();out=out.resolve()
    if out.exists():raise FileExistsError('Preserve existing native delivery; choose a new output file')
    if not image.is_dir() or out.is_relative_to(image):raise ValueError('Select an image directory and an external ZIP destination')
    files=[];issues=[]
    candidates=[]
    for current,dirs,names in os.walk(image,followlinks=False):
        for name in list(dirs):
            path=Path(current)/name
            if excluded(path.relative_to(image)):dirs.remove(name)
            elif path.is_symlink():raise ValueError('Native image directory symlink is not permitted')
        candidates.extend(Path(current)/name for name in names)
    for path in sorted(candidates):
        relative=path.relative_to(image)
        if excluded(relative):continue
        if path.is_symlink():raise ValueError('Native image symlink is not permitted: '+relative.as_posix())
        if not path.is_file():continue
        data=path.read_bytes();found=inspect(relative.as_posix(),data)
        # JImage is generated from the pinned project JDK, not a model checkpoint.
        if relative.as_posix()=='runtime/lib/modules' and data[:4]==bytes.fromhex('dadafeca'):
            found=[r for r in found if r['issue']!='unexpected large file']
        issues.extend(found);files.append((path,relative))
    if issues:raise ValueError('Native image privacy audit failed: '+json.dumps(issues))
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as archive:
        for path,relative in files:archive.write(path,'SemanticSirenLab-portable/'+relative.as_posix())
    with zipfile.ZipFile(out) as archive:
        if archive.testzip():raise RuntimeError('Native ZIP CRC failed')
    return dict(file=out.name,files=len(files),bytes=out.stat().st_size,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),generated_settings_excluded=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--image',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(package(a.image,a.output)))
