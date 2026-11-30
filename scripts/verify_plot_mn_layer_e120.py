"""Validate stored activation/replay data and plot it, without model inference."""
import hashlib
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]


def read(p):return json.loads(p.read_text())


def main():
    base=ROOT/'research/data/mn-layer-e120';protocol=ROOT/'research/protocols/mn-layer-e120.json'
    figures=base/'figures';figures.mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(12.4,4.5),layout='constrained')
    conditions=['original_prefix_0.975','original_prefix_3.0','original_prefix_5.0','975ms_plus_zeros_to5s']
    max_old_error=0.;max_decomposition_error=0.;cases=0
    for model,color in [('mn04_as','#31679d'),('mn10_as','#bd712c')]:
        current=read(base/(model+'.json'));old=read(ROOT/'research/data/efficientat-duration-e114'/(model+'.json'))
        assert current['protocol_sha256']==hashlib.sha256(protocol.read_bytes()).hexdigest()
        assert len(current['profiles'])==8 and current['model_weights_changed'] is False and current['network_changed'] is False
        for source in sorted({r['source_id'] for r in current['profiles']}):
            part=[next(r for r in current['profiles'] if r['source_id']==source and r['condition']==c) for c in conditions]
            category=part[0]['category_metadata'];style='-' if category=='car_horn' else '--'
            axes[0].plot(range(4),[r['mean_logit'] for r in part],style+'o',color=color,label=model+' / '+category)
            short=part[0];long=part[2]
            stages=['features.'+str(i) for i in range(17)]+['classifier.0']
            short_layers={r['layer']:r for r in short['layers']};long_layers={r['layer']:r for r in long['layers']}
            ratios=[short_layers[s]['absolute_mean']/max(long_layers[s]['absolute_mean'],1e-12) for s in stages]
            axes[1].plot(range(len(stages)),ratios,style,color=color,label=model+' / '+category)
            for profile in part:
                previous=next(r for r in old['results'] if r['source_id']==source and r['condition']==profile['condition'])
                assert profile['input_sha256']==previous['input_sha256']
                assert profile['all527_ge020']==previous['all527_ge020']
                error=max(abs(profile['siren_score']-previous['siren_score']),abs(profile['car_horn_score']-previous['car_horn_score']))
                assert error<1e-6;max_old_error=max(max_old_error,error)
                final=profile['layers'][-1]
                assert final['shape'][-1]==527 and abs(final['signed_mean']-profile['mean_logit'])<1e-4
                cases+=1
            decomposition=next(d for d in current['decompositions'] if d['source_id']==source)
            assert abs((short['mean_logit']-long['mean_logit'])-decomposition['mean527_logit_delta'])<1e-4
            assert decomposition['absolute_error']<1e-3
            max_decomposition_error=max(max_decomposition_error,decomposition['absolute_error'])
    axes[0].set(xticks=range(4),xticklabels=['0.975s','3s','5s','0.975s + zero\nto5s'],ylabel='Mean pre-sigmoid logit across527 classes',title='MN10 short input shifts all-class outputs upward\nSame2 source recordings, not event truth')
    axes[0].axhline(0,color='gray',lw=.7);axes[0].legend(fontsize=7)
    axes[1].set(xticks=[0,4,8,12,16,17],xticklabels=['F0','F4','F8','F12','F16','P'],ylabel='Absolute-mean ratio:0.975s /5s',yscale='log',title='Large late feature/pooling difference\nObservation does not prove a unique faulty layer',xlabel='F0-F16: feature blocks; P: spatial global average pool')
    axes[1].axhline(1,color='gray',lw=.7);axes[1].legend(fontsize=7)
    fig.suptitle('E120 read-only hooks on original official models — no weights/network/default changes',fontsize=11)
    for extension in ['png','svg']:fig.savefig(figures/('layer-context.'+extension),dpi=160)
    plt.close(fig)
    # Preserve original protocol bytes against Git text normalization.
    frozen=ROOT/'research/source-snapshots/mn-layer-e120/protocol.json';frozen.parent.mkdir(parents=True,exist_ok=True)
    if frozen.exists() and frozen.read_bytes()!=protocol.read_bytes():raise ValueError('Preserve original protocol snapshot')
    frozen.write_bytes(protocol.read_bytes())
    result=dict(passed=True,profile_conditions=cases,source_recordings=2,recorded_layers_per_profile=23,
        saved_E114_input_and_score_replay_passed=True,target_replay_max_error=max_old_error,
        recorded_final_layer_mean_matches_profile=True,probe_arithmetic_max_error=max_decomposition_error,
        decomposition_scope='Final-weight/hidden-vector arithmetic was checked during the read-only probe; complete hidden vectors not persisted for an independent post-hoc reconstruction. This checker verifies recorded logit means/deltas and prior input/score replay.',
        original_protocol_snapshot_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),
        new_model_inferences=0,physical_audio_opened=False,unique_causal_layer_established=False)
    target=ROOT/'research/verification/mn-layer-e120/accepted.json';target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('w',encoding='utf-8',newline='\n') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(result))


if __name__=='__main__':main()
