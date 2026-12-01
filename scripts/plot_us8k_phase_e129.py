"""Saved-score analysis and publication figures, no model/audio loading."""
import csv,json
from pathlib import Path
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]


def table(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def main():
    out=ROOT/'research/data/us8k-phase-e129';p=json.loads((ROOT/'research/protocols/us8k-phase-e129.json').read_text(encoding='utf-8'))
    behavior=table(out/'behavior.csv');windows=table(out/'windows.csv');sources={s['filename']:s for s in p['sources']}
    summaries=[]
    for model in ('yamnet','mn04'):
        for category in ('car_horn','siren'):
            for short in (True,False):
                selected={name for name,s in sources.items() if s['published_slice_class']==category and (float(s['metadata_slice_seconds'])<.975)==short}
                assert len(selected)==4
                for threshold in (.10,.20):
                    part=[r for r in behavior if r['model']==model and r['filename'] in selected and r['target']==category and float(r['threshold'])==threshold]
                    bysource=defaultdict(list)
                    for r in part:bysource[r['filename']].append(int(r['clip_overlap_windows_ge_threshold'])>0)
                    summaries.append(dict(model=model,published_slice_class=category,metadata_shorter_than975ms=short,threshold=threshold,
                        original_source_ids=len(selected),derived_placements=len(part),placements_with_tag_score_ge_threshold=sum(anys for flags in bysource.values() for anys in flags),
                        sources_any_placement_ge_threshold=sum(any(flags) for flags in bysource.values()),
                        sources_every_placement_ge_threshold=sum(all(flags) for flags in bysource.values()),
                        sources_phase_sensitive_crossing=sum(any(flags) and not all(flags) for flags in bysource.values()),
                        maximum_tag_score=max(float(r['clip_maximum_score']) for r in part)))
    with (out/'group-response.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summaries[0]));w.writeheader();w.writerows(summaries)
    silence=[]
    for model in ('yamnet','mn04'):
        group=[r for r in windows if r['model']==model and r['entire_context_synthetic_silence']=='True']
        for target in ('siren','car_horn'):
            silence.append(dict(model=model,target=target,referenced_silent_windows=len(group),
                unique_silent_pcm_hashes=len({r['input_sha256'] for r in group}),maximum_score=max(float(r[target+'_score']) for r in group),
                references_ge_10=sum(float(r[target+'_score'])>=.10 for r in group),references_ge_20=sum(float(r[target+'_score'])>=.20 for r in group)))
    (out/'synthetic-silence.json').write_text(json.dumps(silence,indent=2)+'\n',encoding='utf-8')
    figures=out/'figures';figures.mkdir(exist_ok=True)
    fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
    for ax,category in zip(axes[0],('car_horn','siren')):
        x=np.arange(2);width=.34
        for j,model in enumerate(('yamnet','mn04')):
            values=[next(r['placements_with_tag_score_ge_threshold'] for r in summaries if r['model']==model and r['published_slice_class']==category and r['metadata_shorter_than975ms']==short and r['threshold']==.20) for short in (True,False)]
            bars=ax.bar(x+(j-.5)*width,values,width,label=model)
            ax.bar_label(bars,padding=2)
        ax.set(xticks=x,xticklabels=['<975ms source slice','>=975ms source slice'],ylim=(0,14),ylabel='Derived placements crossing0.20 /12',title=category+' (4 source IDs per stratum)');ax.legend()
    name='87275-1-3-0.wav';source=sources[name]
    ax=axes[1,0]
    for model in ('yamnet','mn04'):
        part=[r for r in windows if r['filename']==name and r['model']==model and float(r['phase_seconds'])==0]
        ax.plot([float(r['input_end_seconds']) for r in part],[float(r['car_horn_score']) for r in part],'.-',label=model)
    ax.axhline(.20,color='red',ls='--',lw=1,label='threshold0.20');ax.axvspan(2,2+float(source['actual_file_seconds']),color='gray',alpha=.3,label='60ms source slice')
    ax.set(xlabel='Synthetic input read endpoint (s)',ylabel='Saved Car Horn score',title='60ms published horn slice; no event onset annotation',ylim=(-.02,1.02));ax.legend(fontsize=8)
    ax=axes[1,1]
    for model in ('yamnet','mn04'):
        unique={r['input_sha256']:float(r['model_frontend_ms']) for r in windows if r['model']==model}
        ms=np.sort(list(unique.values()));ax.plot(ms,np.arange(1,len(ms)+1)/len(ms),label=model)
    ax.set(xlabel='Unique frontend+model call time (ms)',ylabel='Empirical CDF',title='Single CPU thread;305 unique inputs per model');ax.legend()
    fig.suptitle('E129 descriptive positive-slice probe; not field accuracy or acoustic latency',fontsize=12)
    fig.savefig(figures/'phase-response.png',dpi=170);fig.savefig(figures/'phase-response.svg');plt.close(fig)
    print(json.dumps(dict(group_summary=summaries,synthetic_silence=silence)))


if __name__=='__main__':main()
