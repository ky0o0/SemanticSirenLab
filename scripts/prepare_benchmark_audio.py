"""Regenerate a known three-warning artificial mixture; never opens an audio device."""
import hashlib,json
from pathlib import Path
import soundfile as sf
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from research_batch import Sources,construct
def main():
    config=json.loads((ROOT/'research/traffic-matrix-v1.json').read_text(encoding='utf-8'))
    case=next(c for c in config['cases'] if c['family']=='multi_target' and len(c['components'])==3 and c['strategy']=='joint')
    audio,_,_,metadata=construct(case,Sources());folder=ROOT/'.runtime/test-fixtures';folder.mkdir(parents=True,exist_ok=True)
    file=folder/'three-warning-mix.wav';sf.write(file,audio,44100,subtype='PCM_16')
    provenance=dict(kind='artificial mixture regenerated from licensed independent recordings; not real three-vehicle scene',configuration=case,construction=metadata,
                    file=file.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),format='PCM16 stereo 44100 Hz',physical_audio_opened=False)
    (ROOT/'research/benchmark-input.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8');print(json.dumps(provenance))
if __name__=='__main__':main()
