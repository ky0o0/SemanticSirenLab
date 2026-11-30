"""Check the exact two local public previews; no AI/network/audio output."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from collect_japan_e123 import ROOT, OUTPUT, SOURCES, preview_url


def verify():
    manifest=json.loads(OUTPUT.read_text(encoding='utf-8'))
    assert manifest['complete'] and manifest['models_run']==manifest['human_reviews']==0
    assert not manifest['physical_audio_opened'] and not manifest['audio_uploaded']
    clips=manifest['clips'];assert len(clips)==2
    assert {r['source_id'] for r in clips}=={'freesound:679336','freesound:34952'}
    hashes=[];bytes_total=0;frames=[]
    for clip in clips:
        source=next(s for s in SOURCES if 'freesound:'+s['id']==clip['source_id'])
        assert clip['role']=='reserved_unscored_candidate'
        assert clip['verified_target_presence'] is clip['verified_target_absence'] is None
        assert not any(clip[k] for k in ('project_AI_scoring_performed','human_listening_performed','physical_audio_opened','clean_isolated_reference'))
        path=(ROOT/clip['file']).resolve();assert path.is_relative_to((ROOT/'.runtime/japan-e123').resolve())
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest==clip['sha256'] and path.stat().st_size==clip['bytes']
        page=ROOT/'.runtime/japan-e123'/(source['id']+'-source.html')
        assert hashlib.sha256(page.read_bytes()).hexdigest()==clip['source_page_sha256']
        assert preview_url(page.read_bytes(),source)==clip['download_url']
        assert clip['license_url']==source['license_url']
        audio,rate=sf.read(path,dtype='float32',always_2d=True)
        assert rate==clip['sample_rate'] and audio.shape==(clip['frames'],clip['channels'])
        assert np.isfinite(audio).all() and abs(len(audio)/rate-clip['seconds'])<1e-10
        hashes.append(digest);bytes_total+=clip['bytes'];frames.append(dict(source_id=clip['source_id'],decoded_frames=len(audio),sample_rate=rate,channels=audio.shape[1]))
    assert len(set(hashes))==2
    return dict(passed=True,real_previews=2,declared_author_groups=2,files_sha256_verified=2,
                independently_decoded=frames,total_encoded_audio_bytes=bytes_total,
                human_verified_labels=0,AI_scores_generated=0,network_requests_by_verifier=0,
                physical_audio_opened=False,source_alias_independence_proven=False,
                scope='Local preview identity/format/source-page license only; no event truth, vehicle subtype, acoustic calibration or confirmed pristine test set')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve prior verification')
    result=verify();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
