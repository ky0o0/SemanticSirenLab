"""Recreate optional official assets from pinned HTTPS URLs and digests; no model upload."""
import hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    manifest=json.loads((ROOT/'vendor/yamnet-manifest.json').read_text(encoding='utf-8'));folder=ROOT/'vendor/yamnet';folder.mkdir(parents=True,exist_ok=True)
    for item in manifest['files']:
        name=item['file']
        if Path(name).name!=name:raise ValueError('Asset name outside designated directory')
        file=folder/name
        if not file.exists():
            temporary=file.with_suffix(file.suffix+'.download')
            with urllib.request.urlopen(item['url'],timeout=60) as response,temporary.open('wb') as output:
                total=0
                while True:
                    part=response.read(1024*1024)
                    if not part:break
                    total+=len(part)
                    if total>64*1024*1024:raise ValueError('Unexpected auxiliary asset size')
                    output.write(part)
            if hashlib.sha256(temporary.read_bytes()).hexdigest()!=item['sha256']:raise RuntimeError('Official asset download digest mismatch: '+name)
            temporary.replace(file)
        if hashlib.sha256(file.read_bytes()).hexdigest()!=item['sha256']:raise RuntimeError('Local auxiliary asset changed; refusing to load: '+name)
    print('Official YAMNet source and original weights verified; classification only, no audio output')
if __name__=='__main__':main()
