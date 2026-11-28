"""Publication plots/tables from completed module benchmarks only; no inference."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];TABLE=ROOT/'research/tables';FIG=ROOT/'research/figures'
def read(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def savefig(fig,name):fig.tight_layout();fig.savefig(FIG/(name+'.png'),dpi=180);fig.savefig(FIG/(name+'.svg'));plt.close(fig)
def write(name,rows):
    if not rows:return
    with (TABLE/name).open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def main():
    TABLE.mkdir(parents=True,exist_ok=True);FIG.mkdir(parents=True,exist_ok=True);plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
    base=ROOT/'experiments/pipeline-profiles-v1';status=json.loads((base/'suite-status.json').read_text());assert status['complete'] and status['source_unchanged_during_run']
    rows=[dict(configuration=name,**json.loads((base/name/'summary.json').read_text())) for name in status['completed']];write('module-profiles.csv',rows)
    scenarios=['siren','horn','two_joint','two_independent','bell','three_joint','three_independent'];profiles=['low_latency','balanced','low_power'];labels=['Siren','Horn','2 joint','2 independent','Bell only','3 joint','3 independent'];colors=['#4287d7','#12a186','#e7ad42']
    fig,axes=plt.subplots(2,2,figsize=(14,8));x=np.arange(len(scenarios));width=.25
    for i,profile in enumerate(profiles):
        selected=[next(r for r in rows if r['configuration']==profile+'_'+s) for s in scenarios];pos=x+(i-1)*width
        axes[0,0].bar(pos,[r['rtf'] if r['rtf'] is not None else np.nan for r in selected],width,label=profile,color=colors[i])
        axes[0,1].bar(pos,[r['deadline_miss_fraction']*100 for r in selected],width,color=colors[i]);axes[1,0].bar(pos,[(r['backend_cpu_mean_one_core_pct'] or 0)+(r['classifier_cpu_mean_one_core_pct'] or 0) for r in selected],width,color=colors[i])
        axes[1,1].bar(pos,[((r['backend_rss_peak'] or 0)+(r['classifier_rss_peak'] or 0))/1048576 for r in selected],width,color=colors[i])
    for ax in axes.flat:ax.set_xticks(x,labels,rotation=20);ax.grid(axis='y',alpha=.2)
    axes[0,0].axhline(1,color='#bb3434',ls='--');axes[0,0].set_ylabel('Extraction IPC RTF; bell-only N/A');axes[0,0].legend();axes[0,1].set_ylabel('Loop budget overruns (%)');axes[1,0].set_ylabel('Sum of module mean CPU (%; one core=100%)');axes[1,1].set_ylabel('Sum of module RSS peaks (MiB; not total peak)');fig.suptitle('21 file-paced CPU runs, 30 s input each; no physical audio; sequential host load varies\nLow power is a resource profile name, not measured watts or battery savings');savefig(fig,'module-profiles')
    chosen=['balanced_siren','balanced_three_independent','low_power_three_independent'];fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    for name,color in zip(chosen,colors):
        values=np.array([float(r['ipc_ms']) for r in read(base/name/'blocks.csv')]);values.sort();axes[0].plot(values,np.linspace(0,1,len(values)),label=name,color=color);axes[1].hist(values,bins=45,alpha=.5,label=name,color=color,density=True)
    axes[0].set(xlabel='IPC round trip (ms)',ylabel='Empirical cumulative fraction');axes[1].set(xlabel='IPC round trip (ms)',ylabel='Density');axes[0].legend(fontsize=8);axes[1].legend(fontsize=8);fig.suptitle('Real per-block latency distributions; not acoustic end-to-end delay');savefig(fig,'module-latency-distributions')
    long=ROOT/'experiments/module-stability-v1'
    if long.exists():
        completed=[]
        for summary in sorted(long.glob('*/summary.json')):completed.append(dict(configuration=summary.parent.name,**json.loads(summary.read_text())))
        write('module-stability.csv',completed)
        for r in completed:
            if not r['bell_recognition']:continue
            samples=read(long/r['configuration']/'blocks.csv');step=max(1,len(samples)//2000);samples=samples[::step];t=np.array([float(s['input_start_frame'])/44100 for s in samples]);fig,axes=plt.subplots(2,1,figsize=(10,5),sharex=True)
            def numbers(key):return np.array([float(s[key]) if s.get(key) not in ('',None) else np.nan for s in samples])
            axes[0].plot(t,numbers('backend_cpu_one_core_pct'),label='extraction',lw=.7);axes[0].plot(t,numbers('classifier_cpu_one_core_pct'),label='classification',lw=.7);axes[0].set_ylabel('CPU % (one core=100%)');axes[0].legend()
            axes[1].plot(t,numbers('backend_rss_bytes')/1048576,label='extraction');axes[1].plot(t,numbers('classifier_rss_bytes')/1048576,label='classification');axes[1].set(xlabel='Input timeline (s)',ylabel='Steady-state RSS (MiB)');axes[1].legend();fig.suptitle(r['configuration']+'; downsampled actual logs, gaps remain unmeasured');savefig(fig,'stability-'+r['configuration'])
    print('Generated',len(rows),'profile rows and available completed long-test plots')
if __name__=='__main__':main()
