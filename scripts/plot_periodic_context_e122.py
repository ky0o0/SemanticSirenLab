"""Publish saved model-output figures and tables; no new inference or audio IO."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from verify_periodic_context_e122 import ROOT, OUT, verify
from efficientat_study import read, write


def table(name,rows):
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]));writer.writeheader();writer.writerows(rows)


def main():
    checked=verify()
    rows=[]
    fig,axes=plt.subplots(1,2,figsize=(12,4.4),layout='constrained')
    for model,color in [('mn04_as','#31679d'),('mn10_as','#bd712c')]:
        saved=read(OUT/(model+'.json'))
        for sid in sorted({r['source_id'] for r in saved['results']}):
            full=[r for r in saved['results'] if r['source_id']==sid]
            part=sorted((r for r in full if r['phase_frames']==0),key=lambda r:r['repeats'])
            category=part[0]['category_metadata'];style='-o' if category=='car_horn' else '--s'
            label=model+' / '+category+' metadata'
            axes[0].plot([r['repeats'] for r in part],[r['mean_logit'] for r in part],style,color=color,label=label)
            axes[1].plot([r['repeats'] for r in part],[r['all527_ge020'] for r in part],style,color=color,label=label)
            for r in full:
                keys=['model','source_id','source_group','category_metadata','repeats','phase_frames','input_frames','mean_logit',
                      'all527_ge020','siren_score','car_horn_score','feature_abs_mean','pool_abs_mean','hidden_abs_mean',
                      'maximum_frequency_mean_drift','base_tile_sha256','input_sha256']
                rows.append({k:r[k] for k in keys})
    for axis in axes:
        axis.set_xticks([1,3,5,9]);axis.set_xlabel('Repetitions of the SAME96-frame mel tile')
        axis.grid(alpha=.2);axis.legend(fontsize=7)
    axes[0].set_ylabel('Mean pre-sigmoid logit across527 classes')
    axes[0].set_title('Temporal extent changes with unchanged normalized content')
    axes[1].set_ylabel('Number of527 sigmoid outputs >=0.20')
    axes[1].set_ylim(-12,550);axes[1].set_title('Descriptive crossings, NOT correct detections')
    fig.suptitle('E122 synthetic feature controls:2 explored recordings, original weights/network',fontsize=11)
    figures=OUT/'figures';figures.mkdir(exist_ok=True)
    for suffix in ('png','svg'):fig.savefig(figures/('periodic-extent.'+suffix),dpi=150)
    plt.close(fig)
    table('conditions.csv',rows);table('extent-comparisons.csv',checked['extent_comparisons']);table('phase-comparisons.csv',checked['phase_comparisons'])
    # Main depthwise convolution path from pinned model.py configurations.
    # Channel-SE pools time globally: this is NOT the full network receptive field.
    layers=[(3,2),(3,1),(3,2),(3,1),(5,2),(5,1),(5,1),(3,2),(3,1),(3,1),(3,1),(3,1),(3,1),(5,2),(5,1),(5,1)]
    receptive=jump=1;geometry=[]
    for index,(kernel,stride) in enumerate(layers):
        receptive+=(kernel-1)*jump;jump*=stride
        geometry.append(dict(convolution_stage=index,kernel=kernel,stride=stride,main_path_receptive_frames=receptive,time_jump=jump))
    assert receptive==595 and jump==32
    table('main-convolution-geometry.csv',geometry)
    support=[]
    for repeat in (1,3,5,9):
        length=96*repeat;centers=list(range(0,length,32));interior=sum(c-297>=0 and c+297<length for c in centers)
        support.append(dict(input_frames=length,last_feature_time_bins=len(centers),conv_main_path_fully_supported_bins=interior))
    write(OUT/'geometry-scope.json',dict(main_convolution_path_frames=595,stride=32,conditions=support,
        full_network_finite_receptive_field_claimed=False,reason='Channel-SE computes global frequency/time means; final classifier pooling also global. Main-path counting alone does not isolate a causal layer.',
        source='Pinned a425fdc models/mn/model.py configuration lines251-267 and models/mn/block_types.py'))
    print('Saved24-row output table,4 extent/4 phase comparisons and original-data figure')


if __name__=='__main__':main()
