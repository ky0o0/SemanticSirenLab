"""E114 follows the preserved MN10 short-context failure; no training/threshold fit."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import time

from efficientat_study import ROOT, CONFIG, Efficient, prepared_wave, read, sha, write, BASE

PROTOCOL=ROOT/'research/protocols/efficientat-duration-e114.json'
OUT=ROOT/'research/data/efficientat-duration-e114'


def prepare():
    if PROTOCOL.exists(): raise FileExistsError('Preserve existing protocol')
    sources=read(BASE/'sources.json')
    selected=[next(s for s in sources if s['category']==c) for c in ('car_horn','engine')]
    write(PROTOCOL,dict(purpose='Investigate E113 all-class short-window saturation before interpreting model quality',
        source_ids=[s['id'] for s in selected],selection='First listed horn and first listed engine, not score-selected success cases',
        models=['mn04_as','mn10_as'],source_durations=[.975,1.5,2.,3.,5.],
        synthetic_context_controls=['First975ms right-zero-pad to5s','Five seconds right-zero-pad to10s','Five seconds tile twice to10s'],
        synthetic_controls_are_not_independent_recordings=True,
        reference='Official get_model(pretrained_name=...) loader using identical locally cached official weight; unmodified official mel/forward/sigmoid. Verify entire527 vector, CPU no autocast, same input.',
        measures=['all527 score min/max/mean and count>=0.2','target scores','logit and mel range','full-vector max difference adapter vs official-load path','forward time'],
        exclusions=['semantic accuracy','causal event latency','new model selection','threshold fit','physical mic/output'],
        hashes={'config':sha(CONFIG),'adapter':sha(ROOT/'scripts/efficientat_study.py'),'probe':sha(Path(__file__))}))
    print('E114 frozen before duration-control inference')


def run(name):
    protocol=read(PROTOCOL)
    if protocol['hashes'] != {'config':sha(CONFIG),'adapter':sha(ROOT/'scripts/efficientat_study.py'),'probe':sha(Path(__file__))}:
        raise ValueError('Probe fingerprints changed')
    output=OUT/(name+'.json')
    if output.exists(): print('Completed probe retained; no repeated inference');return
    adapter=Efficient(name)
    torch,np=adapter.torch,adapter.np
    from scipy.signal import resample_poly
    from models.mn import model as official
    # The official constructor finds the identical asset already cached. Any
    # attempted network download is rejected, so this cannot fetch another model.
    import torch.hub
    def no_download(*args,**kwargs): raise RuntimeError('Unexpected official model download')
    torch.hub.download_url_to_file=no_download
    official.model_dir=str(ROOT/'.runtime/efficientat/weights')
    with contextlib.redirect_stdout(io.StringIO()) as captured:
        reference=official.get_model(width_mult=read(CONFIG)['models'][name]['width'],pretrained_name=name)
    log=captured.getvalue()
    if 'non-strict' in log or 'Dropping last layer' in log: raise RuntimeError('Official constructor did not load identical strict weights')
    reference.eval()
    if any(not torch.equal(v,reference.state_dict()[k]) for k,v in adapter.model.state_dict().items()):
        raise ValueError('Strict adapter and official constructor weights differ')
    selected=[s for s in read(BASE/'sources.json') if s['id'] in protocol['source_ids']]
    results=[]
    sys.path.insert(0,str(ROOT/'backend'))
    from preprocessing import classifier_range
    for source in selected:
        mono,_=prepared_wave(source)
        full=resample_poly(mono,320,441).astype(np.float32,copy=False)[:160000]
        signals=[('original_prefix_'+str(d),full[:int(d*32000)],False) for d in protocol['source_durations']]
        signals += [('975ms_plus_zeros_to5s',np.pad(full[:31200],(0,160000-31200)),True),
                    ('5s_plus_zeros_to10s',np.pad(full,(0,160000)),True),('5s_tiled_to10s',np.tile(full,2),True)]
        for condition,signal,synthetic in signals:
            signal,scale=classifier_range(signal)
            candidate,ms=adapter.scores(signal)
            with torch.no_grad():
                spec=adapter.mel(torch.from_numpy(signal[None,:]))
                logits,_=reference(spec.unsqueeze(0))
                values=torch.sigmoid(logits.float()).squeeze().cpu().numpy()
            error=float(np.max(np.abs(values.astype(np.float64)-candidate)))
            if error>1e-6: raise ValueError('Adapter differs from official load/inference path')
            results.append(dict(source_id=source['id'],source_group=source['source_group'],category_metadata=source['category'],
                condition=condition,synthetic_control=synthetic,input_seconds=len(signal)/32000,
                input_sha256=__import__('hashlib').sha256(signal.tobytes()).hexdigest(),range_scale=scale,
                siren_score=float(values[396]),car_horn_score=float(values[308]),
                all527_min=float(values.min()),all527_max=float(values.max()),all527_mean=float(values.mean()),
                all527_ge020=int((values>=.2).sum()),mel_min=float(spec.min()),mel_max=float(spec.max()),
                logit_min=float(logits.min()),logit_max=float(logits.max()),
                official_full527_max_difference=error,adapter_frontend_network_ms=ms))
    write(output,dict(model=name,complete=True,protocol_sha256=sha(PROTOCOL),official_weights_identical=True,
        unchanged_official_source=True,physical_audio_opened=False,results=results))
    print(name+':16 duration controls complete; official527 equality verified')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--model',choices=['mn04_as','mn10_as']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif not a.model:p.error('--model required')
    else:run(a.model)
