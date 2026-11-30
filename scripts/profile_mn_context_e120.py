"""Read-only official model activation probe following E114, no model changes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from efficientat_study import ROOT,CONFIG,Efficient,prepared_wave,read,sha,write,BASE,csv_write

PROTOCOL=ROOT/'research/protocols/mn-layer-e120.json'
OUT=ROOT/'research/data/mn-layer-e120'


def fingerprints():
    return {n:sha(ROOT/n) for n in ['scripts/profile_mn_context_e120.py','scripts/efficientat_study.py','config/efficientat-research.json']}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve probe preregistration')
    p=read(ROOT/'research/protocols/efficientat-duration-e114.json')
    write(PROTOCOL,dict(purpose='Follow-up localization of MN10 short-context all-class saturation; descriptive, not a unique causal explanation',
        source_ids=p['source_ids'],source_selection='Same first listed horn and engine as E114; no new score-based selection',
        conditions=['original_prefix_0.975','original_prefix_3.0','original_prefix_5.0','975ms_plus_zeros_to5s'],
        models=['mn04_as','mn10_as'],model_changes='NONE. Read-only forward hooks on unchanged official features/classifier; eval/no_grad CPU float32.',
        input='Exact E114 prepared5s32k waveform and prefix/right-zero conditions. This follows E114 offline resampling, not new causal deployment inputs or latency evidence.',
        saved_replay_check='Target/min/max/mean scores match saved E114 within1e-6; otherwise preserve failure and stop',
        profile='Per feature block and classifier stage shape, signed/absolute mean/std/max, time-edge versus interior absolute mean. Not inference timing; hooks add work.',
        decomposition='Mean all527 logit delta(975ms minus5s) equals mean final-layer W rows dot hidden delta. Bias cancels. Tolerance1e-3; report top hidden-unit terms, not acoustic semantic attribution.',
        limits='Different temporal occupancy and padding/support change together. Block statistics/decomposition locate effects, not proof of one faulty layer, actual false alarms, or improved short-event detection.',
        expected_forward_calls=16,physical_audio_opened=False,training=False,default_changed=False,hashes=fingerprints()))
    print('Prepared16 read-only activation profiles; no model loaded')


def run(name):
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints():raise ValueError('Probe source/config changed')
    output=OUT/(name+'.json')
    if output.exists():print('Completed activation probe retained; no repeat');return
    adapter=Efficient(name);torch,np=adapter.torch,adapter.np
    from scipy.signal import resample_poly
    sys.path.insert(0,str(ROOT/'backend'));from preprocessing import classifier_range
    if any(m.training for m in adapter.model.modules()) or adapter.mel.training:raise ValueError('Model must be eval')
    handles=[];state={'rows':[],'hidden':None,'logits':None}
    def hook(label):
        def observe(module,args,value):
            x=value.detach();row=dict(layer=label,module_type=type(module).__name__,shape=list(x.shape),
                signed_mean=float(x.mean()),absolute_mean=float(x.abs().mean()),max_absolute=float(x.abs().max()),
                standard_deviation=float(x.std(unbiased=False)))
            if x.ndim==4:
                row['time_bins']=int(x.shape[-1]);row['edge_absolute_mean']=float(torch.cat([x[...,:1],x[...,-1:]],dim=-1).abs().mean())
                row['interior_absolute_mean']=float(x[...,1:-1].abs().mean()) if x.shape[-1]>2 else None
            if label=='classifier.4':state['hidden']=x.clone().reshape(-1).cpu().numpy()
            if label=='classifier.5':state['logits']=x.clone().reshape(-1).cpu().numpy()
            state['rows'].append(row)
        return observe
    for group in ['features','classifier']:
        for i,module in enumerate(getattr(adapter.model,group)):
            handles.append(module.register_forward_hook(hook(group+'.'+str(i))))
    selected=[s for s in read(BASE/'sources.json') if s['id'] in p['source_ids']]
    existing=read(ROOT/'research/data/efficientat-duration-e114'/(name+'.json'))['results']
    profiles=[];decompositions=[];all_layers=[]
    try:
        for source in selected:
            mono,_=prepared_wave(source);full=resample_poly(mono,320,441).astype(np.float32)[:160000]
            inputs=[('original_prefix_0.975',full[:31200]),('original_prefix_3.0',full[:96000]),('original_prefix_5.0',full),
                    ('975ms_plus_zeros_to5s',np.pad(full[:31200],(0,160000-31200)))]
            observed={}
            for condition,wave in inputs:
                state.update(rows=[],hidden=None,logits=None)
                wave,scale=classifier_range(wave);scores,_ms=adapter.scores(wave)
                previous=next(r for r in existing if r['source_id']==source['id'] and r['condition']==condition)
                error=max(abs(float(scores[396])-previous['siren_score']),abs(float(scores[308])-previous['car_horn_score']),
                    abs(float(scores.min())-previous['all527_min']),abs(float(scores.max())-previous['all527_max']),
                    abs(float(scores.mean())-previous['all527_mean']))
                if error>1e-6:raise ValueError('Profile output differs from original saved E114')
                profile=dict(source_id=source['id'],source_group=source['source_group'],category_metadata=source['category'],condition=condition,
                    input_seconds=len(wave)/32000,input_sha256=hashlib.sha256(wave.tobytes()).hexdigest(),range_scale=scale,
                    siren_score=float(scores[396]),car_horn_score=float(scores[308]),all527_ge020=int((scores>=.2).sum()),
                    minimum_logit=float(state['logits'].min()),maximum_logit=float(state['logits'].max()),mean_logit=float(state['logits'].mean()),
                    saved_E114_replay_max_error=error,layers=state['rows'])
                profiles.append(profile);observed[condition]=(state['hidden'].copy(),state['logits'].copy())
                for row in state['rows']:all_layers.append(dict(model=name,source_id=source['id'],condition=condition,**row))
            short_h,short_l=observed['original_prefix_0.975'];long_h,long_l=observed['original_prefix_5.0']
            W=adapter.model.classifier[5].weight.detach().cpu().numpy().astype(np.float64)
            terms=W.mean(axis=0)*(short_h.astype(np.float64)-long_h.astype(np.float64))
            actual=float((short_l.astype(np.float64)-long_l.astype(np.float64)).mean());reconstructed=float(terms.sum())
            error=abs(actual-reconstructed)
            if error>1e-3:raise ValueError('Read-only final-layer logit decomposition failed')
            indices=np.argsort(-np.abs(terms))[:10]
            decompositions.append(dict(source_id=source['id'],category_metadata=source['category'],mean527_logit_delta=actual,
                reconstruction=reconstructed,absolute_error=error,classes_with_positive_logit_delta=int((short_l>long_l).sum()),
                short_hidden_abs_mean=float(np.abs(short_h).mean()),long_hidden_abs_mean=float(np.abs(long_h).mean()),
                top_hidden_unit_contributions=[dict(hidden_unit=int(i),contribution=float(terms[i])) for i in indices]))
    finally:
        for handle in handles:handle.remove()
    OUT.mkdir(parents=True,exist_ok=True)
    # Keep simple CSV columns with explicit blanks for stages without a time axis.
    keys=list(dict.fromkeys(k for r in all_layers for k in r))
    csv_write(OUT/(name+'-layers.csv'),[{k:(json.dumps(r[k]) if isinstance(r.get(k),list) else r.get(k,'')) for k in keys} for r in all_layers])
    write(output,dict(complete=True,model=name,forward_calls=8,protocol_sha256=sha(PROTOCOL),profiles=profiles,decompositions=decompositions,
        physical_audio_opened=False,model_weights_changed=False,network_changed=False,timing_interpretable=False,
        source_scope='Same2 real sources;16 model-condition profiles total, no semantic acceptance'))
    print(name+':8 read-only profiles saved; previous E114 replay/decomposition passed')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);parser.add_argument('--model',choices=['mn04_as','mn10_as']);a=parser.parse_args()
    if a.action=='prepare':prepare()
    elif not a.model:parser.error('--model required')
    else:run(a.model)
