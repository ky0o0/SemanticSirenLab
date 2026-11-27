"""Restore only registered public recordings; never regenerate/overwrite the manifest."""
import hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def restore():
    clips=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']
    known=json.loads((ROOT/'samples/source-downloads.json').read_text(encoding='utf-8')) if (ROOT/'samples/source-downloads.json').exists() else {}
    missing=[]
    for clip in clips:
        path=(ROOT/clip['file']).resolve()
        if not path.is_relative_to((ROOT/'samples').resolve()):raise ValueError('Manifest path outside samples')
        expected=clip['sha256']
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ValueError('Existing clip digest mismatch: '+clip['id'])
            continue
        url=clip.get('download_url') or known.get(clip['id'])
        if not url:missing.append(clip['id']);continue
        if not url.startswith(('https://cdn.freesound.org/','https://raw.githubusercontent.com/karolpiczak/ESC-50/')):raise ValueError('Unrecognized public media host')
        request=urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab research restore'})
        with urllib.request.urlopen(request,timeout=60) as response:data=response.read(20*1024*1024+1)
        if len(data)>20*1024*1024 or hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Download changed; refusing clip: '+clip['id'])
        path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+'.partial');temp.write_bytes(data);temp.replace(path)
        print('Restored',clip['id'],flush=True)
    if missing:raise ValueError('Missing registered download URLs: '+','.join(missing))
    print('Verified',len(clips),'registered recordings; manifest unchanged')
if __name__=='__main__':restore()
