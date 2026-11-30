"""Verify all saved output arithmetic; optional independent frontend reconstruction.

Never loads classifier weights or opens audio devices. Reconstruction reads only
the same licensed local2 source files; generated feature arrays stay local.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from periodic_context_e122 import ROOT, OUT, PROTOCOL, CONDITIONS, periodic
from efficientat_study import read, write, prepared_wave, BASE


def declared_protocol(require_current=False):
    snapshot=ROOT/'research/source-snapshots/periodic-context-e122'
    raw=(snapshot/'protocol.json').read_bytes()
    protocol=json.loads(raw)
    assert read(PROTOCOL)==protocol
    for name,expected in protocol['hashes'].items():
        frozen=(snapshot/name).read_bytes()
        assert hashlib.sha256(frozen).hexdigest()==expected
        if require_current:
            # Only the post-hoc frontend checker permits Git LF/CRLF serialization;
            # the actual inference runner continues enforcing original byte hashes.
            assert (ROOT/name).read_bytes().replace(b'\r\n',b'\n')==frozen.replace(b'\r\n',b'\n')
    return protocol,hashlib.sha256(raw).hexdigest()


def verify():
    protocol,protocol_sha=declared_protocol()
    all_rows=[];extent=[];phase=[]
    for name in protocol['models']:
        saved=read(OUT/(name+'.json'))
        assert saved['complete'] and saved['protocol_sha256']==protocol_sha
        assert saved['state_sha256_before']==saved['state_sha256_after']
        assert not any(saved[k] for k in ('weights_changed','network_changed','physical_audio_opened'))
        assert len(saved['results'])==12
        for sid in protocol['source_ids']:
            rows=[r for r in saved['results'] if r['source_id']==sid]
            assert {(r['repeats'],r['phase_frames']) for r in rows}==set(CONDITIONS)
            for r in rows:
                logits=np.array(r['logits'],dtype=np.float64);scores=np.array(r['scores'],dtype=np.float64)
                assert logits.shape==scores.shape==(527,) and np.isfinite(logits).all()
                assert np.isfinite(scores).all() and np.all((scores>=0)&(scores<=1))
                assert np.max(np.abs(np.exp(-np.logaddexp(0,-logits))-scores))<1e-7
                assert abs(float(logits.mean())-r['mean_logit'])<1e-10
                assert int((scores>=.2).sum())==r['all527_ge020']
                assert r['siren_score']==scores[396] and r['car_horn_score']==scores[308]
                assert r['per_frequency_multiset_verified'] and r['maximum_frequency_mean_drift']<1e-10
                assert r['input_frames']==96*r['repeats']
                assert r['last_feature_shape'][-1]==3*r['repeats']
                assert len(r['feature_time_abs_means'])==len(r['feature_time_signed_means'])==3*r['repeats']
                assert r['model_state_sha256']==saved['state_sha256_before']
                all_rows.append(r)
            short=next(r for r in rows if (r['repeats'],r['phase_frames'])==(1,0))
            long=next(r for r in rows if (r['repeats'],r['phase_frames'])==(5,0))
            extent.append(dict(model=name,source_id=sid,category_metadata=short['category_metadata'],
                               short_mean_logit=short['mean_logit'],long_mean_logit=long['mean_logit'],
                               short_minus_long_logit=short['mean_logit']-long['mean_logit'],
                               short_all527_ge020=short['all527_ge020'],long_all527_ge020=long['all527_ge020'],
                               pool_abs_mean_short_over_long=short['pool_abs_mean']/long['pool_abs_mean']))
            fixed=[r for r in rows if r['repeats']==5]
            phase.append(dict(model=name,source_id=sid,mean_logit_phase_range=max(r['mean_logit'] for r in fixed)-min(r['mean_logit'] for r in fixed),
                              horn_score_phase_range=max(r['car_horn_score'] for r in fixed)-min(r['car_horn_score'] for r in fixed),
                              siren_score_phase_range=max(r['siren_score'] for r in fixed)-min(r['siren_score'] for r in fixed)))
    for sid in protocol['source_ids']:
        rows=[r for r in all_rows if r['source_id']==sid]
        assert len({r['base_tile_sha256'] for r in rows})==1
        assert len({r['original975ms_wave_sha256'] for r in rows})==1
        for repeats,offset in CONDITIONS:
            assert len({r['input_sha256'] for r in rows if (r['repeats'],r['phase_frames'])==(repeats,offset)})==1
    return dict(passed=True,network_conditions=len(all_rows),source_recordings=2,
                all527_logits_sigmoids_and_summaries_verified=True,weights_state_unchanged=True,
                extent_comparisons=extent,phase_comparisons=phase,models_loaded_by_verifier=False,
                scope='Saved arithmetic and identical-control identities; not real-event or acoustic metrics')


def reconstruct():
    # No Efficient/get_model call. Only source preparation and the official mel frontend.
    declared_protocol(require_current=True)
    import torch
    from scipy.signal import resample_poly
    config=read(ROOT/'config/efficientat-research.json')
    sys.path.insert(0,str(ROOT/'.runtime/efficientat'/('EfficientAT-'+config['commit'])))
    from models.preprocess import AugmentMelSTFT
    sys.path.insert(0,str(ROOT/'backend'))
    from preprocessing import classifier_range
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    mel=AugmentMelSTFT(n_mels=128,sr=32000,win_length=800,hopsize=320);mel.eval()
    checked=0
    for source in [s for s in read(BASE/'sources.json') if s['id'] in read(PROTOCOL)['source_ids']]:
        mono,_=prepared_wave(source);wave=resample_poly(mono,320,441).astype(np.float32)[:31200]
        wave,_=classifier_range(wave)
        with torch.no_grad():tile=mel(torch.from_numpy(wave[None,:])).unsqueeze(0)[...,1:97].contiguous().numpy()
        for model in ('mn04_as','mn10_as'):
            rows=[r for r in read(OUT/(model+'.json'))['results'] if r['source_id']==source['id']]
            for row in rows:
                assert hashlib.sha256(tile.tobytes()).hexdigest()==row['base_tile_sha256']
                tensor,drift=periodic(tile,row['repeats'],row['phase_frames'])
                assert hashlib.sha256(tensor.tobytes()).hexdigest()==row['input_sha256']
                assert drift==row['maximum_frequency_mean_drift']
                checked+=1
    return dict(passed=True,independently_rebuilt_input_tensors=checked,official_frontend_calls=2,
                classifier_models_loaded=False,classifier_forward_calls=0,physical_audio_opened=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reconstruct',action='store_true');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve prior verification')
    result=reconstruct() if a.reconstruct else verify()
    write(a.output,result);print(json.dumps(result))
