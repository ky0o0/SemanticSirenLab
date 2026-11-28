"""Read-only detector environment/assets check. Never creates audio streams."""
from pathlib import Path
import hashlib,importlib.metadata as metadata,json
ROOT=Path(__file__).resolve().parents[1]
def main():
    count=0
    for line in (ROOT/'requirements-yamnet-lock.txt').read_text().splitlines():
        if not line.strip() or line.startswith('#'):continue
        name,expected=line.split('==');actual=metadata.version(name)
        if actual!=expected:raise RuntimeError(name+' version mismatch; run DetectionSetup.cmd')
        count+=1
    manifest=json.loads((ROOT/'vendor/yamnet-manifest.json').read_text())
    for item in manifest['files']:
        path=ROOT/'vendor/yamnet'/item['file']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:raise RuntimeError('Official asset missing or changed: '+item['file'])
    print(json.dumps(dict(passed=True,pinned_dependencies=count,verified_assets=len(manifest['files']),source_commit=manifest['source_commit'],microphone_opened=False,output_opened=False)))
if __name__=='__main__':main()
