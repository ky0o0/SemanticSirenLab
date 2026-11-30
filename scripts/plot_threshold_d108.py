"""Plot saved policy analysis, not detection accuracy. No inference or audio."""
import argparse,csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():raise FileExistsError('Choose a new figure directory')
d=json.loads((a.root/'research/data/threshold-d108/independent-report/report.json').read_text(encoding='utf8'))
fig,axes=plt.subplots(1,2,figsize=(10,4.7));fig.suptitle('Car-horn threshold comparison: saved actual Keras scores',fontsize=13)
for ax,key,title in zip(axes,['horn_windows_at_threshold','policy_activations'],['Horn score crossings (830 natural windows)','Combined Siren/Horn policy activations']):
 vals=[d['totals'][t][key] for t in ['0.10','0.20']];bars=ax.bar(['Horn0.10','Horn0.20'],vals,color=['#387cb8','#dc8b36'],width=.55);ax.bar_label(bars,padding=4);ax.set_title(title,fontsize=10);ax.set_ylim(0,max(vals)*1.23);ax.set_ylabel('Count');ax.spines[['top','right']].set_visible(False)
fig.text(.5,.035,'78 source entries (correlated takes + an artificial mixture), not78 independent scenes.\nNo reviewed event labels: these counts are NOT accuracy / false-alarm / miss rates.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.12,1,.93));a.output.mkdir(parents=True);fig.savefig(a.output/'threshold-policy.png',dpi=170);fig.savefig(a.output/'threshold-policy.svg');plt.close(fig)
print('Saved two actual-count figures; no accuracy claim')
