import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];manifest=json.loads((root/'vendor/manifest.json').read_text(encoding='utf-8-sig'))
for name,expected in manifest['source_sha256'].items():
    path=root/'vendor/SemanticHearing'/name
    if hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=expected:raise SystemExit('Official source hash mismatch: '+name)
checkpoint=root/'vendor/SemanticHearing/experiments/dc_waveformer/39.pt'
if hashlib.sha256(checkpoint.read_bytes()).hexdigest()!=manifest['checkpoint_sha256']:raise SystemExit('Checkpoint hash mismatch')
print('Official source and checkpoint hashes: PASS')
