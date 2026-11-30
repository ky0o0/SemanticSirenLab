"""Saved-data figures: metadata task only, no additional fitting."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]


def main():
    base=ROOT/'research/data/traffic-head-e115'
    with (base/'learning.csv').open(newline='') as f:learning=list(csv.DictReader(f))
    summary=json.loads((base/'summary.json').read_text())
    fig,axes=plt.subplots(1,3,figsize=(13.8,4.3),layout='constrained')
    axes[0].plot([int(r['step']) for r in learning],[float(r['train_objective']) for r in learning],label='Weighted train CE + L2')
    axes[0].plot([int(r['step']) for r in learning],[float(r['validation_cross_entropy']) for r in learning],label='Validation CE')
    axes[0].axvline(summary['best_step'],color='#b33c3c',ls=':',label='Selected step110')
    axes[0].set(xlabel='Training step',ylabel='Objective value',title='Frozen521-posterior linear head\nTrain43 clips / validation19 clips')
    axes[0].legend(fontsize=8)
    for ax,key,title in [(axes[1],'original_rule_metadata_confusion','Original rule:13/13 agreement'),(axes[2],'head_metadata_confusion','Experimental head:12/13 agreement')]:
        values=summary['metrics']['test'][key]
        ax.imshow(values,cmap='Blues',vmin=0,vmax=6)
        for i in range(3):
            for j in range(3):ax.text(j,i,str(values[i][j]),ha='center',va='center',color='white' if values[i][j]>3 else 'black')
        labels=['Other metadata','Horn','Siren']
        ax.set(xticks=range(3),xticklabels=labels,yticks=range(3),yticklabels=labels,xlabel='Predicted clip category',ylabel='Dataset clip category',title=title+'\nSame13 clips /10 source groups')
        ax.tick_params(axis='x',labelrotation=20)
    fig.suptitle('E115: small exploratory metadata task — no event accuracy or hardware acceptance',fontsize=12)
    out=base/'figures';out.mkdir(exist_ok=True)
    for suffix in ['png','svg']:fig.savefig(out/('learning-test.'+suffix),dpi=160)
    plt.close(fig)
    print('Saved learning/test figure from existing data; no refit')


if __name__=='__main__':main()
