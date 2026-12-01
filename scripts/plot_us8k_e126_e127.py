"""Plot saved annotation/source counts, never classifier performance."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]


def main():
    original=json.loads((ROOT/'research/data/us8k-metadata-e126/summary.json').read_text(encoding='utf-8'))
    retained=json.loads((ROOT/'research/data/us8k-view-e127/summary.json').read_text(encoding='utf-8'))
    targets=['car_horn','siren'];before=[next(r for r in original['category_summary'] if r['category']==c) for c in targets]
    after=[next(r for r in retained['target_metadata_summary'] if r['category']==c) for c in targets]
    fig,axes=plt.subplots(1,3,figsize=(12.5,4.1),layout='constrained');x=np.arange(2)
    for axis,key,title in [(axes[0],'slices','Annotation slices'),(axes[1],'source_ids','Distinct declared Freesound IDs')]:
        axis.bar(x-.18,[r[key] for r in before],width=.36,color='#4477aa',label='Original metadata')
        axis.bar(x+.18,[r[key] for r in after],width=.36,color='#66a68a',label='Custom source-filtered view')
        axis.set_xticks(x,['Car Horn','Siren']);axis.set_title(title);axis.set_ylabel('Count');axis.legend(fontsize=7)
        axis.grid(axis='y',alpha=.2)
    axes[2].bar(x-.18,[r['shorter_than975ms'] for r in before],width=.36,color='#4477aa',label='Original metadata')
    axes[2].bar(x+.18,[r['shorter_than975ms'] for r in after],width=.36,color='#66a68a',label='Custom source-filtered view')
    axes[2].set_xticks(x,['Car Horn','Siren']);axes[2].set_title('Slice duration below975ms');axes[2].set_ylabel('Annotation slices')
    axes[2].legend(fontsize=7);axes[2].grid(axis='y',alpha=.2)
    fig.suptitle('E126/E127 metadata only: NOT model accuracy or proven independent recordings',fontsize=11)
    out=ROOT/'research/data/us8k-view-e127/figures';out.mkdir(exist_ok=True)
    for extension in ('png','svg'):fig.savefig(out/('metadata-counts.'+extension),dpi=150)
    plt.close(fig)


if __name__=='__main__':main()
