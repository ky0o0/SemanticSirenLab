import csv,json,collections
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
def main():
    base=ROOT/'experiments/corpus-baseline-v1';status=json.loads((base/'suite-status.json').read_text());assert status['complete'] and status['completed']==49
    with (base/'results.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    other=[r for r in rows if not r['source_labelled_warning_types']]
    report=dict(recordings=len(rows),source_groups=len({r['source_group'] for r in rows}),source_catalogue_unlabelled_warning_count=len(other),manually_verified_negative_count=0,
                reused_successful_sources=status['reused_completed_sources'],classifier_precision=None,classifier_recall=None,classifier_false_positive_rate=None,
                note='First up to 5 seconds per source. Author classes are not verified event absence. MP3/resampling overshoot uses recorded linear gain, no sample clipping. First eight successful sources reused, not re-inferred.')
    for target in ('siren','car_horn','bicycle_bell'):
        values=[float(r[target+'_max_raw_score']) for r in other];report[target+'_other_source_max_raw_score']=max(values);report[target+'_other_source_mean_max_raw_score']=float(np.mean(values))
    (ROOT/'research/corpus-analysis.json').write_text(json.dumps(report,indent=2))
    table=ROOT/'research/tables/corpus-baseline.csv';table.write_bytes((base/'results.csv').read_bytes())
    fig,axes=plt.subplots(1,2,figsize=(13,5));ordered=sorted(other,key=lambda r:float(r['bicycle_bell_max_raw_score']),reverse=True)[:12]
    axes[0].barh([r['clip_id'] for r in ordered][::-1],[float(r['bicycle_bell_max_raw_score']) for r in ordered][::-1],color='#4287d7');axes[0].set(xlim=(0,1),xlabel='Maximum raw bicycle-bell score')
    for name,color in [('siren','#4287d7'),('car_horn','#12a186')]:
        values=[float(r[name+'_output_to_input_rms_db']) for r in other];axes[1].hist(values,bins=12,alpha=.55,label=name,color=color)
    axes[1].set(xlabel='Separate extraction output / input RMS (dB)',ylabel='Source-labelled examples');axes[1].legend();fig.suptitle('Recordings without a warning label in catalogue: NOT verified negatives\nClass scores and residual energy are diagnostics, not false-positive rates');fig.tight_layout();fig.savefig(ROOT/'research/figures/corpus-other-source-diagnostics.png',dpi=180);fig.savefig(ROOT/'research/figures/corpus-other-source-diagnostics.svg');plt.close(fig);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
