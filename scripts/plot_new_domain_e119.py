"""Plot all24 real-source score trajectories; no success-case selection or AI."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]


def main():
    out=ROOT/'research/data/new-domain-e119'
    with (out/'windows.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    identifiers=list(dict.fromkeys(r['source_id'] for r in rows))
    for target in ['siren','car_horn']:
        fig,axes=plt.subplots(6,4,figsize=(14,15),sharex=True,sharey=True,layout='constrained')
        for ax,source in zip(axes.flat,identifiers):
            part=[r for r in rows if r['source_id']==source]
            for model,condition,color,style,label in [('yamnet','short16','#3469a1','-','YAMNet975ms'),
                    ('mn04','short32','#bd6f27','-','MN04 975ms'),('mn04','long32','#378269','--','MN04 4.815s')]:
                selected=[r for r in part if r['model']==model and r['condition']==condition]
                ax.plot([float(r['input_end_seconds']) for r in selected],[float(r[target+'_score']) for r in selected],style,color=color,lw=1.1,label=label)
            ax.axhline(.2,color='#a24c4c',ls=':',lw=.8)
            ax.set(title=source+' / dominant '+part[0]['dominant_class_code'],xlim=(0,10),ylim=(0,1))
            ax.tick_params(labelsize=8);ax.title.set_fontsize(9)
        handles,labels=axes[0,0].get_legend_handles_labels()
        axes[0,0].legend(handles,labels,loc='upper left',fontsize=7,frameon=False)
        fig.supxlabel('Context end on ORIGINAL file timeline (seconds); long input unavailable before4.815s')
        fig.supylabel(target+' independent model score (uncalibrated)')
        fig.suptitle('E119: all24 training-source recordings, shared gain0.880225; broad dominant tags are NOT target truth',fontsize=11)
        destination=out/'figures';destination.mkdir(exist_ok=True)
        for extension in ['png','svg']:fig.savefig(destination/(target+'-all-sources.'+extension),dpi=140)
        plt.close(fig)
    print('Saved Siren/Horn all24-source figures from real saved model output only')


if __name__=='__main__':main()
