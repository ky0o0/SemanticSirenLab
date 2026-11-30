"""Plot measured file-software timings; no inference or audio."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():raise FileExistsError('Choose a new figure directory')
data=json.loads((a.root/'research/data/startup-d112-r1/verified/summary.json').read_text(encoding='utf8'));groups={(r['backend'],r['stage'],r['run']):r for r in data['groups']};fig,axes=plt.subplots(1,2,figsize=(10,4.8))
for ax,metric,title,log in zip(axes,['start_to_backend_ready_observed_ms','first_warning_request_observed_ms'],['Restart to model available','Restart to software warning request'],[True,False]):
 x=np.arange(2)
 for i,stage in enumerate(['before','after']):
  values=[groups[b,stage,1][metric]['median']/1000 for b in ['tensorflow','litert-float']];bars=ax.bar(x+(i-.5)*.34,values,width=.34,label=stage);ax.bar_label(bars,labels=[f'{v:.4f}' if v<.01 else f'{v:.3f}' for v in values],padding=4,fontsize=8)
 if log:ax.set_yscale('log');ax.set_ylim(.001,50)
 else:ax.set_ylim(0,20)
 ax.set_xticks(x,['Keras','Float LiteRT']);ax.set_ylabel('Seconds');ax.set_title(title,fontsize=11);ax.legend()
fig.suptitle('Retained model lifecycle: measured restart behavior',fontsize=13);fig.text(.5,.025,'Median of3 desktop CPU trials per condition. Actual file input, muted cues; NOT acoustic end-to-end latency.\nFirst immediate start still waits for model preparation; input context remains about975ms.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.13,1,.92));a.output.mkdir(parents=True);fig.savefig(a.output/'restart-timings.png',dpi=170);fig.savefig(a.output/'restart-timings.svg');plt.close(fig);print('Saved actual startup/restart figure')
