"""Plots from frozen real inference output only; no inference."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/data/efficientat-e113'


def main():
    summary=json.loads((OUT/'summary.json').read_text())
    clips=list(csv.DictReader((OUT/'clips.csv').open()))
    fig,axes=plt.subplots(1,3,figsize=(15,4.5),layout='constrained')
    names=['MN04','MN10']
    models=['mn04_as','mn10_as']
    mean=[summary['timings'][m]['native32']['mean_ms'] for m in models]
    p99=[summary['timings'][m]['native32']['p99_ms'] for m in models]
    axes[0].bar([-.17,.83],mean,width=.34,label='Mean')
    axes[0].bar([.17,1.17],p99,width=.34,label='P99')
    axes[0].set(xticks=[0,1],xticklabels=names,ylabel='Milliseconds',title='975ms context: frontend + network\n675 windows per model, one CPU thread')
    axes[0].legend()
    x=[0,1]; colors=['#3166a0','#b76428','#308069']
    # This is threshold behavior on category metadata, not measured recall.
    conditions=['native32','band16','whole5s']
    for i,cond in enumerate(conditions):
        values=[]
        for m in models:
            selected=[r for r in clips if r['model']==m and r['condition']==cond and r['category_metadata']=='car_horn']
            values.append(sum(float(r['car_horn_max'])>=.2 for r in selected))
        axes[1].bar([v+(i-1)*.25 for v in x],values,width=.25,color=colors[i],label=cond)
    axes[1].axhline(24,color='black',linestyle=':',label='YAMNet saved:24/32')
    axes[1].set(xticks=x,xticklabels=names,ylim=(0,35),ylabel='Clips with max horn score >=0.20',title='32 horn-metadata clips\nBehavior only; thresholds uncalibrated')
    axes[1].legend(fontsize=8)
    for m,color,label in zip(models,['#3166a0','#b76428'],names):
        probe=json.loads((ROOT/'research/data/efficientat-duration-e114'/(m+'.json')).read_text())
        for cat,style in [('car_horn','-o'),('engine','--s')]:
            r=[r for r in probe['results'] if r['category_metadata']==cat and r['condition'].startswith('original_prefix_')]
            axes[2].plot([r['input_seconds'] for r in r],[r['all527_ge020'] for r in r],style,color=color,label=label+' '+cat)
    axes[2].set(xlabel='Original prefix duration (seconds)',ylabel='Classes with score >=0.20 (of527)',ylim=(-10,550),title='Official loader reproduces short-context anomaly\n2 source recordings, not independent events')
    axes[2].legend(fontsize=8)
    fig.suptitle('E113 / E114 exploratory CPU results — no physical audio, no model replacement',fontsize=12)
    dest=OUT/'figures';dest.mkdir(exist_ok=True)
    for suffix in ['png','svg']:fig.savefig(dest/('comparison.'+suffix),dpi=160)
    plt.close(fig)
    print('Saved comparison.png/svg from2850 model contexts and32 duration controls')


if __name__=='__main__':main()
