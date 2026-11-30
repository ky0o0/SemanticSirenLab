"""Read-only temporal-extent controls on official EfficientAT feature inputs.

Repeated mel frames are synthetic feature tensors, NOT longer real recordings.
No training, model surgery, audio devices, or event-accuracy interpretation.
"""
import argparse
import hashlib
from pathlib import Path
import sys

from efficientat_study import ROOT, BASE, CONFIG, Efficient, prepared_wave, read, sha, write

PROTOCOL = ROOT / 'research/protocols/periodic-context-e122.json'
OUT = ROOT / 'research/data/periodic-context-e122'
LOCAL = ROOT / '.runtime/periodic-context-e122'
CONDITIONS = [(1, 0), (3, 0), (5, 0), (9, 0), (5, 32), (5, 64)]


def periodic(tile, repeats, phase):
    import numpy as np
    if tile.shape != (1, 1, 128, 96) or tile.dtype != np.float32 or not np.isfinite(tile).all():
        raise ValueError('Expected finite float32 single96-frame mel tile')
    if (repeats, phase) not in CONDITIONS:
        raise ValueError('Undeclared repetition/phase')
    rotated = np.roll(tile, -phase, axis=-1)
    result = np.tile(rotated, (1, 1, 1, repeats)).copy()
    assert all(np.array_equal(result[..., i*96:(i+1)*96], rotated) for i in range(repeats))
    # Each frequency has exactly the same normalized multiset of values.
    assert np.array_equal(np.sort(rotated, axis=-1), np.sort(tile, axis=-1))
    drift = float(np.abs(result.astype('float64').mean(axis=-1) - tile.astype('float64').mean(axis=-1)).max())
    if drift > 1e-10:
        raise ValueError('Per-frequency normalized mean changed')
    return result, drift


def fingerprints():
    names = ['scripts/periodic_context_e122.py', 'scripts/efficientat_study.py',
             'config/efficientat-research.json', 'research/data/new-source-float-v053/sources.json']
    return {n: sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():
        raise FileExistsError('Preserve original preregistration')
    ids = read(ROOT/'research/protocols/mn-layer-e120.json')['source_ids']
    sources = [s for s in read(BASE/'sources.json') if s['id'] in ids]
    assert len(sources) == 2
    for source in sources:
        assert sha(ROOT/source['file']) == source['sha256']
    write(PROTOCOL, dict(purpose='Separate temporal extent/boundary support from added acoustic content and foreground dilution',
        source_ids=ids, source_selection='Same fixed first horn/engine as E114/E120; exploratory only, not new independent examples',
        models=['mn04_as', 'mn10_as'], conditions=[dict(repeats=r, phase_frames=p) for r,p in CONDITIONS],
        feature_input='Use sameE114 offline5s32k preparation, crop first31200 samples, original official eval mel frontend; take frames1:97, exactly96. Then repeat tensor, never re-run frontend on a longer waveform.',
        controls='96 is divisible by network total time stride32. Repeat1/3/5/9 keep normalized per-frequency multiset and periodic order;5 repeats with32/64-frame cyclic shift change phase at outer borders with identical value multiset and aligned stride. No added zeros, no added sound content, no duty dilution.',
        hypotheses='If only temporal extent/period-boundary exposure changes all527 saturation with exact repeated-content distribution, extra acoustic events or foreground dilution are not necessary for that observation. Same-length cyclic phase sensitivity would support boundary dependence; absence would not prove its absence for all sources.',
        cautions='Synthetic mel tiles are off-manifold feature interventions, not9x longer recordings, a valid causal real-time frontend, model accuracy, or a deployment fix. Seams repeat a spectral discontinuity. Global SE and pooling couple all positions; no unique faulty layer claim.',
        architecture='Original eval/no_grad CPU model only; no edits/hooks that change values, padding implementation, weights, BatchNorm running state or production backend. State tensor hash before/after must match.',
        saved=['all527 logits and sigmoid scores', 'pooled/hidden arrays locally for future exact analysis, not public audio/features', 'per-time last-feature mean/abs mean', 'input tensor hashes/per-frequency-multiset assertions and mean drift', 'last-feature/pooled/hidden statistics'],
        timing='Read-only hooks/statistics; no speed/cold-start ranking.24 forward calls total, no warmup or old batch replay.',
        recovery='Atomic per-condition local checkpoints; verify input and protocol hashes, skip complete checkpoints. Finished public per-model result prevents model import on resume. CLI run externally bounded180s/model.',
        expected_forward_calls=24, physical_audio_opened=False, training=False, default_changed=False,
        hashes=fingerprints(), source_hashes={s['id']:s['sha256'] for s in sources}))
    print('Prepared24 synthetic-feature controls; no model loaded')


def run(name):
    protocol = read(PROTOCOL)
    if protocol['hashes'] != fingerprints():
        raise ValueError('Frozen probe inputs changed')
    output = OUT/(name+'.json')
    if output.exists():
        done=read(output)
        if not done['complete'] or done['protocol_sha256'] != sha(PROTOCOL):
            raise ValueError('Existing result identity mismatch')
        print('Complete result retained; no model import or inference');return
    adapter = Efficient(name)
    torch,np = adapter.torch,adapter.np
    from scipy.signal import resample_poly
    sys.path.insert(0,str(ROOT/'backend'))
    from preprocessing import classifier_range
    def state_hash():
        h=hashlib.sha256()
        for key,value in sorted(adapter.model.state_dict().items()):
            h.update(key.encode());h.update(value.detach().cpu().numpy().tobytes())
        return h.hexdigest()
    before=state_hash();results=[];state={}
    def capture(key):
        def hook(_module,_args,value):state[key]=value.detach().clone()
        return hook
    handles=[adapter.model.features[-1].register_forward_hook(capture('feature')),
             adapter.model.classifier[0].register_forward_hook(capture('pool')),
             adapter.model.classifier[4].register_forward_hook(capture('hidden'))]
    try:
        for source in [s for s in read(BASE/'sources.json') if s['id'] in protocol['source_ids']]:
            mono,_=prepared_wave(source)
            wave=resample_poly(mono,320,441).astype(np.float32)[:160000][:31200]
            wave,scale=classifier_range(wave)
            with torch.no_grad():tile=adapter.mel(torch.from_numpy(wave[None,:])).unsqueeze(0)[...,1:97].contiguous().numpy()
            assert tile.shape==(1,1,128,96)
            base_sha=hashlib.sha256(tile.tobytes()).hexdigest()
            for repeats,phase in CONDITIONS:
                tensor,drift=periodic(tile,repeats,phase);input_sha=hashlib.sha256(tensor.tobytes()).hexdigest()
                checkpoint=LOCAL/name/source['id']/('r%d-p%d.json'%(repeats,phase))
                if checkpoint.exists():
                    row=read(checkpoint)
                    assert row['input_sha256']==input_sha and row['protocol_sha256']==sha(PROTOCOL)
                    assert row['model_state_sha256']==before
                else:
                    state.clear()
                    with torch.no_grad():logits,_=adapter.model(torch.from_numpy(tensor))
                    assert hashlib.sha256(tensor.tobytes()).hexdigest()==input_sha
                    logits=logits.reshape(-1).cpu().numpy();scores=torch.sigmoid(torch.from_numpy(logits)).numpy()
                    assert logits.shape==(527,) and np.isfinite(logits).all() and np.isfinite(scores).all()
                    feature=state['feature'].cpu().numpy();pool=state['pool'].reshape(-1).cpu().numpy();hidden=state['hidden'].reshape(-1).cpu().numpy()
                    row=dict(source_id=source['id'],source_group=source['source_group'],category_metadata=source['category'],
                        model=name,repeats=repeats,phase_frames=phase,input_frames=tensor.shape[-1],input_sha256=input_sha,
                        base_tile_sha256=base_sha,original975ms_wave_sha256=hashlib.sha256(wave.tobytes()).hexdigest(),range_scale=scale,
                        per_frequency_multiset_verified=True,maximum_frequency_mean_drift=drift,
                        logits=logits.tolist(),scores=scores.tolist(),siren_score=float(scores[396]),car_horn_score=float(scores[308]),
                        all527_ge020=int((scores>=.2).sum()),mean_logit=float(logits.astype(np.float64).mean()),
                        last_feature_shape=list(feature.shape),feature_abs_mean=float(np.abs(feature).mean()),
                        feature_time_abs_means=np.abs(feature).mean(axis=(0,1,2)).tolist(),
                        feature_time_signed_means=feature.mean(axis=(0,1,2)).tolist(),
                        pool_abs_mean=float(np.abs(pool).mean()),hidden_abs_mean=float(np.abs(hidden).mean()),
                        pool_local=pool.tolist(),hidden_local=hidden.tolist(),model_state_sha256=before,protocol_sha256=sha(PROTOCOL))
                    write(checkpoint,row)
                results.append({k:v for k,v in row.items() if k not in ('pool_local','hidden_local')})
    finally:
        for handle in handles:handle.remove()
    after=state_hash()
    assert before==after and not any(m.training for m in adapter.model.modules()) and not adapter.mel.training
    assert len(results)==12
    OUT.mkdir(parents=True,exist_ok=True)
    write(output,dict(complete=True,model=name,protocol_sha256=sha(PROTOCOL),results=results,
        state_sha256_before=before,state_sha256_after=after,forward_conditions=12,
        weights_changed=False,network_changed=False,physical_audio_opened=False,
        scope='Synthetic repeated mel feature tensors from2 already-explored sources; not new recordings or event truth'))
    print(name+':12 feature controls complete, original model state unchanged')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--model',choices=['mn04_as','mn10_as']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.model:run(a.model)
    else:p.error('--model required')
