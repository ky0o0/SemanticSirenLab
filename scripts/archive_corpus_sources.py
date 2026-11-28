"""Preserve the exact adapters recorded by the completed corpus run, without changing data."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    expected=json.loads((ROOT/'experiments/corpus-baseline-v1/suite-status.json').read_text())['source_sha256'];dest=ROOT/'research/source-snapshots/corpus-v1';dest.mkdir(parents=True,exist_ok=True)
    for name,digest in expected.items():
        raw=(ROOT/'backend'/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            if name=='classifier_client.py':
                text=(ROOT/'backend'/name).read_text(encoding='utf-8').replace('\nfrom preprocessing import classifier_range','').replace('        mono,scale=classifier_range(mono)','        peak=float(np.max(np.abs(mono)));scale=min(1,.999/peak) if peak>1 else 1.0\n        if scale<1:mono=mono*scale')
                candidates=[text.encode('utf-8'),text.replace('\n','\r\n').encode('utf-8')]
                raw=next((b for b in candidates if hashlib.sha256(b).hexdigest()==digest),candidates[0])
            elif name=='yamnet_backend.py':raw=subprocess.run(['git','show','0b2b3d3b5dd2eae02a6fbe1cf2ba31577c548b0f:backend/'+name],cwd=ROOT,capture_output=True,check=True).stdout
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Could not recover exact completed corpus source: '+name)
        (dest/name).write_bytes(raw)
    (dest/'manifest.json').write_text(json.dumps(dict(source_sha256=expected,purpose='Exact corpus-v1 adapters. Restore under backend in an isolated checkout, never execute these nested copies as a separate project. Dependencies, assets and source media remain as recorded.',reused_first_eight_successful_sources=True),indent=2))
    print('Preserved',len(expected),'exact completed-corpus source hashes')
if __name__=='__main__':main()
