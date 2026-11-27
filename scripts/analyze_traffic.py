"""Aggregate frozen measurements; no inference and no invented semantic labels."""
import csv,json,collections,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'experiments/traffic-matrix-v1';OUT=ROOT/'research';TABLE=OUT/'tables';FIG=OUT/'figures'
def save_csv(name,rows):
    with (TABLE/name).open('w',newline='',encoding='utf-8-sig') as f:
        fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
def metric(rows,key):
    v=[r[key] for r in rows if isinstance(r.get(key),(int,float)) and np.isfinite(r[key])]
    return float(np.mean(v)) if v else None
def figure(fig,name):
    fig.tight_layout();fig.savefig(FIG/(name+'.png'),dpi=180);fig.savefig(FIG/(name+'.svg'));plt.close(fig)
def main():
    TABLE.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True)
    status=json.loads((BASE/'suite-status.json').read_text());assert status['complete'] and status['source_unchanged_during_run']
    records=[json.loads(p.read_text()) for p in sorted((BASE/'cases').glob('*/summary.json'))];assert len(records)==726
    configs={r['case_id']:json.loads((BASE/'cases'/r['case_id']/'configuration.json').read_text()) for r in records}
    groups={};partitions=collections.Counter()
    for r in records:
        partitions[r['source_partition']]+=1
        for source in r['source_provenance']:
            if source['source_group'].startswith('synthetic:'):continue
            g=source['source_group'];p=source['source_partition'];assert g not in groups or groups[g]==p;groups[g]=p
    # Frozen input identity includes target/strategy, whereas input sample hash does not.
    summary=dict(runs=len(records),unique_input_target_strategy_conditions=len({r['inference_input_identity'] for r in records}),
                 distinct_input_sample_hashes=len({r['input_samples_sha256'] for r in records}),families=dict(collections.Counter(r['family'] for r in records)),
                 source_groups_used=len(groups),source_partitions=dict(partitions),source_group_partition_overlap=0,
                 numerical_silent_outputs=sum(r.get('output_numerically_silent',False) for r in records),
                 verified_semantic_precision=None,verified_semantic_recall=None,verified_semantic_f1=None,verified_semantic_fpr=None,verified_semantic_fnr=None,
                 original_source_commit='705bc054122da5b5640f833315364573d4d02ea3',raw_preexisting_git_commit_is_base=True,
                 quality_scope='whole field-recording source component; not clean siren truth; synthetic probes separate')
    rows=[]
    for name in ('siren','car_horn','bicycle_bell'):
        for snr in (-10,-5,0,5,10,20):
            subset=[r for r in records if r['family']=='snr' and r['requested_target_types']==[name] and r['snr_db']==snr]
            row=dict(target=name,snr_db=snr,conditions=len(subset),source_recording_count=len({configs[r['case_id']]['components'][0]['clip_id'] for r in subset}),
                     reference_si_sdri_mean_db=metric(subset,'component_reference_si_sdr_improvement_db'),projected_source_gain_mean_db=metric(subset,'projected_target_gain_db'),
                     added_background_suppression_mean_db=metric(subset,'projected_added_background_suppression_db'),
                     classifier_max_score_mean=float(np.mean([r['classifier_max_scores'][name] for r in subset])),verified_detection_rate=None)
            rows.append(row)
    save_csv('traffic-snr-summary.csv',rows)
    fig,axes=plt.subplots(1,3,figsize=(13,4))
    for name in ('siren','car_horn'):
        s=[r for r in rows if r['target']==name];x=[r['snr_db'] for r in s]
        axes[0].plot(x,[r['reference_si_sdri_mean_db'] for r in s],'o-',label=name)
        axes[1].plot(x,[r['projected_source_gain_mean_db'] for r in s],'o-',label=name)
    s=[r for r in rows if r['target']=='bicycle_bell'];axes[2].plot([r['snr_db'] for r in s],[r['classifier_max_score_mean'] for r in s],'o-')
    axes[0].axhline(0,color='gray',ls='--');axes[0].set_ylabel('Recording-component SI-SDRi (dB)');axes[1].set_ylabel('Projected recording gain (dB)');axes[2].set_ylabel('Bell: mean window-maximum raw score');axes[2].set_ylim(0,1)
    for a in axes:a.set_xlabel('Component SNR (dB)');a.grid(alpha=.2)
    axes[0].legend();axes[1].legend();fig.suptitle('432 artificial mixtures; field references contain ambience; scores are not accuracy');figure(fig,'traffic-snr-726')
    paired=collections.defaultdict(dict)
    for r in records:
        if r['family']=='multi_target':paired[r['input_samples_sha256']][r['extraction_strategy']]=r
    pairs=[]
    for digest,values in paired.items():
        assert set(values)=={'joint','independent'}
        a,b=values['joint'],values['independent'];pairs.append(dict(input_hash=digest,joint_case=a['case_id'],independent_case=b['case_id'],
            requested_types=','.join(a['requested_target_types']),joint_reference_si_sdri_db=a.get('component_reference_si_sdr_improvement_db'),independent_reference_si_sdri_db=b.get('component_reference_si_sdr_improvement_db'),
            independent_minus_joint_si_sdri_db=b['component_reference_si_sdr_improvement_db']-a['component_reference_si_sdr_improvement_db'] if all(isinstance(r.get('component_reference_si_sdr_improvement_db'),(int,float)) for r in (a,b)) else None,
            joint_mean_ms=a['mean_ms'],independent_mean_ms=b['mean_ms'],joint_projected_gain_db=a['projected_target_gain_db'],independent_projected_gain_db=b['projected_target_gain_db']))
    assert len(pairs)==36;save_csv('traffic-matched-strategies.csv',pairs);summary['matched_strategy_pairs']=len(pairs);summary['independent_minus_joint_si_sdri_mean_db']=metric(pairs,'independent_minus_joint_si_sdri_db')
    fig,axes=plt.subplots(1,2,figsize=(10,4));axes[0].scatter([r['joint_mean_ms'] for r in pairs],[r['independent_mean_ms'] for r in pairs]);axes[0].set(xlabel='Joint model step (ms)',ylabel='Independent model step (ms)');axes[1].hist([r['independent_minus_joint_si_sdri_db'] for r in pairs if r['independent_minus_joint_si_sdri_db'] is not None],bins=12);axes[1].axvline(0,color='gray');axes[1].set(xlabel='Independent minus joint component SI-SDRi (dB)',ylabel='Matched mixture conditions');fig.suptitle('36 identical-input strategy pairs; not 72 independent recordings');figure(fig,'traffic-strategies')
    failures=[]
    for r in sorted([r for r in records if isinstance(r.get('projected_target_gain_db'),(int,float))],key=lambda r:r['projected_target_gain_db']):
        failures.append({k:r.get(k) for k in ('case_id','family','snr_db','projected_target_gain_db','output_to_reference_rms_db','output_numerically_silent','component_reference_si_sdr_improvement_db')})
    save_csv('traffic-attenuation-diagnostics.csv',failures)
    backgrounds=[]
    for target in ('siren','car_horn'):
        for bg in sorted({b for c in configs.values() for b in c['backgrounds']}):
            subset=[r for r in records if r['family']=='snr' and r['requested_target_types']==[target] and configs[r['case_id']]['backgrounds']==[bg]]
            if subset:backgrounds.append(dict(target=target,background=bg,conditions=len(subset),reference_si_sdri_mean_db=metric(subset,'component_reference_si_sdr_improvement_db'),projected_source_gain_mean_db=metric(subset,'projected_target_gain_db')))
    save_csv('traffic-backgrounds.csv',backgrounds)
    sources=[]
    manifest={c['id']:c for c in json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']}
    for ident in sorted({c['components'][0].get('clip_id') for c in configs.values() if c['family']=='snr'}):
        subset=[r for r in records if r['family']=='snr' and configs[r['case_id']]['components'][0].get('clip_id')==ident]
        sources.append(dict(clip_id=ident,country=manifest[ident].get('country_from_source'),conditions=len(subset),reference_si_sdri_mean_db=metric(subset,'component_reference_si_sdr_improvement_db'),
                            projected_source_gain_mean_db=metric(subset,'projected_target_gain_db'),inference_note='single source example; not a country population estimate'))
    save_csv('traffic-source-examples.csv',sources)
    short=[r for r in records if r['family']=='short_event'];save_csv('traffic-short-energy-proxies.csv',[dict(case_id=r['case_id'],**{k:v for k,v in configs[r['case_id']].items() if k in ('event_seconds','event_onset_seconds')},**{k:v for k,v in r.items() if k.startswith('energy_proxy_')}) for r in short])
    compatibility=[r for r in records if r['family']=='input_compatibility'];save_csv('traffic-input-compatibility.csv',[{k:r.get(k) for k in ('case_id','source_sample_rate','input_mode','mean_ms','component_reference_si_sdr_improvement_db','projected_target_gain_db')} for r in compatibility])
    (OUT/'traffic-matrix-analysis.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
