"""Scientific figures of explicitly synthetic software study, never real detection accuracy."""
import argparse,csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():raise FileExistsError('Choose a new figure directory')
base=a.root/'research/data/cooldown-d109'
with (base/'policies.csv').open() as f:rows=list(csv.DictReader(f))
scenarios=list(dict.fromkeys(r['scenario'] for r in rows));policies=list(dict.fromkeys(r['policy'] for r in rows));fig,ax=plt.subplots(figsize=(11,5.4));x=np.arange(len(scenarios))
for i,policy in enumerate(policies):ax.bar(x+(i-1)*.24,[int(next(r['notification_commands'] for r in rows if r['scenario']==s and r['policy']==policy)) for s in scenarios],width=.24,label=['Production shared8s','Research per-class8s / spacing0','Research per-class8s / spacing1.5s'][i])
ax.set_xticks(x,['Continuous','Cross-class\nafter release','Both at once','Horn during\nsiren','Nearby short\nsecond class','Nearby sustained\nsecond class','Same class\ninside8s','Same class\noutside8s','Missing\ncontexts'],fontsize=8);ax.set_yticks([0,1,2]);ax.set_ylabel('Notification commands');ax.set_ylim(0,2.8);ax.legend(fontsize=8,ncol=1);ax.set_title('Synthetic score-control scenarios: notification behavior, not detection accuracy');fig.text(.5,.025,'Fully observed scripted scores; acoustic cue-gating is NOT coupled here. Production policy and App unchanged.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.065,1,1));a.output.mkdir(parents=True);fig.savefig(a.output/'synthetic-notifications.png',dpi=170);fig.savefig(a.output/'synthetic-notifications.svg');plt.close(fig)
print('Saved explicitly synthetic research figures')
