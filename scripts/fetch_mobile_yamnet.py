"""Explicit local candidate download, pinned revision and official-sample SHA. No inference/devices."""
import hashlib,json,os,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    spec=json.loads((ROOT/'config/mobile-yamnet.json').read_text(encoding='utf-8'))
    target=ROOT/spec['destination'];expected=spec['sha256']
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    if target.exists():
        if sha(target)!=expected:raise RuntimeError('Existing candidate does not match pinned checksum; preserved for inspection')
        print('Candidate already verified; no download');return
    target.parent.mkdir(parents=True,exist_ok=True);temporary=target.with_suffix('.download')
    try:
        req=urllib.request.Request(spec['url'],headers={'User-Agent':'SemanticSirenLab-local-research'})
        with urllib.request.urlopen(req,timeout=60) as response,temporary.open('wb') as output:
            length=0
            while data:=response.read(1024*1024):
                length+=len(data)
                if length>32*1024*1024:raise RuntimeError('Unexpected model size above 32 MiB')
                output.write(data)
        if sha(temporary)!=expected:raise RuntimeError('Candidate SHA mismatch; no model activated')
        os.replace(temporary,target)
        print(json.dumps({'downloaded':True,'sha256':expected,'bytes':length,'inference_run':False,'desktop_model_changed':False}))
    finally:temporary.unlink(missing_ok=True)
if __name__=='__main__':main()
