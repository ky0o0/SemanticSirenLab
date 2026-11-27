"""从完成的逐块CSV复核连续性和尾延迟；相关性不作为外部进程归因。"""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]

def write_csv(path,rows):
    if not rows:return
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]));writer.writeheader();writer.writerows(rows)

def main():
    folder=ROOT/'research/tail-analysis';folder.mkdir(parents=True,exist_ok=True)
    audits=[];minutes=[];outliers=[]
    for suite in ('stability-v2','stability-passive-v3'):
        for summary in sorted((ROOT/'experiments'/suite).glob('*/summary.json')):
            s=json.loads(summary.read_text());path=summary.parent/'blocks.csv'
            if not path.exists():continue
            with path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
            if not rows:continue
            def column(key):return np.array([float(r[key]) for r in rows])
            block=column('block');start=column('input_start_frame');ipc=column('ipc_ms');model=column('model_ms')
            host=column('host_cpu_fraction');rss=column('backend_rss_bytes');elapsed=column('elapsed_ms');budget=s['deadline_ms']
            overhead=ipc-model;miss=ipc>budget;label=f'{suite}/{summary.parent.name}'
            contiguous=bool(np.array_equal(block,np.arange(len(rows))) and np.array_equal(start,np.arange(len(rows))*s['block_frames']))
            finite=bool(all(np.isfinite(column(k)).all() for k in ('model_ms','ipc_ms','backend_rss_bytes','output_checksum')))
            audits.append(dict(run=label,rows=len(rows),matches_summary_count=len(rows)==s['completed_blocks'],
                block_and_input_frame_sequence_contiguous=contiguous,numeric_output_checksums_finite=finite,
                deadline_misses=int(miss.sum()),summary_deadline_misses=s['deadline_misses'],
                model_alone_exceeded_budget=int((model>budget).sum()),
                model_time_share_of_missed_ipc_mean=float(np.mean(model[miss]/ipc[miss])) if miss.any() else None,
                ipc_minus_model_mean_ms=float(overhead.mean()),ipc_minus_model_p99_ms=float(np.percentile(overhead,99)),
                model_host_cpu_pearson_r=float(np.corrcoef(model,host)[0,1]) if np.std(host)>0 and np.std(model)>0 else None))
            bins=((elapsed/1000)//60).astype(int)
            for minute in np.unique(bins):
                mask=bins==minute
                minutes.append(dict(run=label,minute=int(minute),blocks=int(mask.sum()),ipc_mean_ms=float(ipc[mask].mean()),
                    ipc_p99_ms=float(np.percentile(ipc[mask],99)),ipc_max_ms=float(ipc[mask].max()),
                    model_mean_ms=float(model[mask].mean()),host_cpu_mean_pct=float(host[mask].mean()*100),
                    rss_mean_mib=float(rss[mask].mean()/1048576),deadline_misses=int(miss[mask].sum())))
            for at in np.argsort(ipc)[-10:][::-1]:
                outliers.append(dict(run=label,**{key:rows[at][key] for key in ('block','model_ms','ipc_ms','arrival_lateness_ms','backlog_frames','host_cpu_fraction','backend_rss_bytes')}))
    write_csv(folder/'continuity-and-cost.csv',audits);write_csv(folder/'minute-windows.csv',minutes);write_csv(folder/'largest-ipc-blocks.csv',outliers)
    passed=bool(audits) and all(r['matches_summary_count'] and r['block_and_input_frame_sequence_contiguous'] and r['numeric_output_checksums_finite'] and r['deadline_misses']==r['summary_deadline_misses'] for r in audits)
    result=dict(csv_integrity_passed=passed,runs=audits,
        note='CSV sequence and finite checksums verify software records only, not physical audio continuity. IPC includes model step. Repeated 0.5-second CPU samples and temporal autocorrelation make Pearson r descriptive only; no causal process attribution or significance claim. Rounded CSV times may affect boundary comparisons.')
    (folder/'audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    hour=[r for r in minutes if r['run'].endswith('/60min') and r['blocks']>100]
    if hour:
        fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True)
        for name in sorted({r['run'] for r in hour}):
            values=[r for r in hour if r['run']==name]
            for ax,key in zip(axes,('ipc_p99_ms','host_cpu_mean_pct','rss_mean_mib')):ax.plot([r['minute'] for r in values],[r[key] for r in values],label=name)
        axes[0].axhline(832/44100*1000,color='red',linestyle='--',label='18.866 ms block budget')
        for ax,label in zip(axes,('IPC P99 per minute (ms)','Host CPU per minute (%)','Backend working set (MiB)')):ax.set_ylabel(label);ax.legend(fontsize=8)
        axes[-1].set_xlabel('Elapsed minute (completed runs only)');fig.suptitle('Recorded-audio IPC tail analysis; host loads differ, no causal comparison')
        fig.tight_layout();fig.savefig(folder/'one-hour-minute-windows.png',dpi=180);fig.savefig(folder/'one-hour-minute-windows.svg');plt.close(fig)
    print(json.dumps(dict(csv_integrity_passed=passed,runs_checked=len(audits),output='research/tail-analysis')))
    if not passed:raise SystemExit(1)
if __name__=='__main__':main()
