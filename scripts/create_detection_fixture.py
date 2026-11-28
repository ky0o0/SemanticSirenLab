"""Local GUI fixture: explicitly artificial sequence of licensed recording + silence."""
from pathlib import Path
import json,hashlib
import numpy as np,soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
def main():
    source=ROOT/'samples/esc50-siren.wav'
    manifest=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))
    known=next(c for c in manifest['clips'] if c['id']=='esc_siren')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=known['sha256']:raise ValueError('Registered source changed; refusing to assign its license')
    x,rate=sf.read(source,dtype='float32',always_2d=True)
    if rate!=44100:raise ValueError('Expected known 44.1kHz licensed fixture')
    if x.shape[1]==1:x=np.repeat(x,2,axis=1)
    y=np.zeros((rate*24,2),np.float32);y[rate*3:rate*13]=np.tile(x,(2,1))[:rate*10]
    folder=ROOT/'samples/detection-v05';folder.mkdir(exist_ok=True)
    out=folder/'artificial-siren-then-silence.wav';sf.write(out,y,rate,subtype='PCM_16')
    record=dict(kind='artificial timing fixture; NOT independent real recording',file=out.relative_to(ROOT).as_posix(),source=source.relative_to(ROOT).as_posix(),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),license='ESC-50 CC BY-NC 3.0; source CC0',source_url='https://github.com/karolpiczak/ESC-50',source_group='freesound:150409',source_segments_seconds=[[3,8],[8,13]],duration_seconds=24,semantic_event_boundaries_verified=False,physical_audio_played=False)
    (folder/'manifest.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');print(out.name)
if __name__=='__main__':main()
