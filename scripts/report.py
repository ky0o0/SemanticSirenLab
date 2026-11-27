"""从已保存的实测文件生成出版用SVG/PNG与CSV，不填补未测数据。"""
import csv,json,shutil
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'research';FIG=OUT/'figures';TABLE=OUT/'tables'
FIG.mkdir(parents=True,exist_ok=True);TABLE.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':180})
def read(path):return list(csv.DictReader(path.open(encoding='utf-8-sig')))
def save(fig,name):
    fig.tight_layout();fig.savefig(FIG/(name+'.svg'));fig.savefig(FIG/(name+'.png'));plt.close(fig)
def main():
    tuning=json.loads((ROOT/'experiments/tuning-v2/comparison.json').read_text())
    selected=[r for r in tuning if r['threads']==2 and r['mkldnn'] and (r['legacy_copy'] or r['block_frames'] in (416,832,1664))]
    fig,axes=plt.subplots(1,2,figsize=(10,4));labels=[('Legacy' if r['legacy_copy'] else 'Reuse')+'\n'+str(r['block_frames'])+' frames' for r in selected]
    axes[0].bar(labels,[r['rtf'] for r in selected],color=['#8194a5','#4287d7','#12a186','#e7ad42']);axes[0].axhline(1,color='r',ls='--');axes[0].set_ylabel('Model processing RTF (lower is faster)')
    axes[1].bar(labels,[r['p99_ms'] for r in selected],color='#4287d7');axes[1].scatter(range(len(selected)),[r['deadline_ms'] for r in selected],color='#c43c3c',label='Block duration');axes[1].set_ylabel('P99 model step time (ms)');axes[1].legend();fig.suptitle('Official 39.pt CPU configuration study (400 measured blocks/config)');save(fig,'cpu-configurations')
    shutil.copyfile(ROOT/'experiments/tuning-v2/comparison.csv',TABLE/'cpu-configurations.csv')
    wait_files=sorted((ROOT/'experiments/wait-policy-v3').glob('*/summary.json'))
    if wait_files:
        wait_data=[dict(configuration=p.parent.name,**json.loads(p.read_text()))for p in wait_files]
        with (TABLE/'cpu-wait-policy.csv').open('w',newline='',encoding='utf-8-sig')as f:
            keys=list(dict.fromkeys(k for row in wait_data for k in row));w=csv.DictWriter(f,keys);w.writeheader();w.writerows(wait_data)
        fig,axes=plt.subplots(1,2,figsize=(11,4.5));labels=[r['configuration'].replace('-t','\nt').replace('-b',' b')for r in wait_data]
        axes[0].bar(labels,[r['backend_cpu_mean_one_core_pct']for r in wait_data],color='#12a186');axes[0].set_ylabel('Backend mean CPU (%; one core = 100%)')
        axes[1].bar(labels,[r['p99_ms']for r in wait_data],color='#4287d7');axes[1].scatter(range(len(wait_data)),[r['deadline_ms']for r in wait_data],color='#c43c3c',label='Block duration');axes[1].set_ylabel('IPC P99 (ms)');axes[1].legend();fig.suptitle('One-minute wait-policy trade-off (sequential, host load not identical)');save(fig,'cpu-wait-policy')
    snr=read(ROOT/'experiments/study-v2/snr.csv');levels=[-10,-5,0,5,10,20]
    fig,ax=plt.subplots(figsize=(8,4.8))
    for target in sorted(set(r['clip_id'] for r in snr)):
        means=[np.mean([float(r['component_reference_si_sdr_improvement_db']) for r in snr if r['clip_id']==target and int(r['snr_db'])==level]) for level in levels]
        ax.plot(levels,means,'o-',label=target)
    ax.axhline(0,color='gray',ls='--');ax.set(xlabel='Known source-component SNR (dB)',ylabel='Source-recording SI-SDR improvement (dB)',title='Artificial mixtures: means over five backgrounds per source\nReference includes original field ambience; NOT clean isolated siren');ax.legend();save(fig,'source-component-snr')
    shutil.copyfile(ROOT/'experiments/study-v2/snr.csv',TABLE/'source-component-snr.csv')
    negative=read(ROOT/'experiments/study-v2/negatives.csv');fig,ax=plt.subplots(figsize=(9,4.8));ax.bar([r['clip_id'] for r in negative],[float(r['output_to_input_rms_db']) for r in negative],color='#4287d7');ax.set(ylabel='Output / input RMS (dB)',title='Source-labelled negative recordings: output energy\nEnergy is not a siren detection decision');ax.tick_params(axis='x',rotation=35);save(fig,'negative-output-energy');shutil.copyfile(ROOT/'experiments/study-v2/negatives.csv',TABLE/'negative-output-energy.csv')
    compatibility=read(ROOT/'experiments/study-v2/compatibility.csv');fig,ax=plt.subplots(figsize=(8,4.5))
    for mode in ['original','mono','left']:
        subset=sorted([r for r in compatibility if r['input_mode']==mode],key=lambda r:int(r['source_sample_rate']))
        ax.plot([int(r['source_sample_rate'])/1000 for r in subset],[float(r['output_difference_rms_vs_original_input']) for r in subset],'o-',label=mode)
    ax.set(xlabel='Simulated source-file sample rate (kHz)',ylabel='Output difference RMS vs original-input output',title='All inputs correctly resampled to model rate 44.1 kHz\nNumeric sensitivity, not a clean-reference quality score');ax.legend();save(fig,'input-compatibility');shutil.copyfile(ROOT/'experiments/study-v2/compatibility.csv',TABLE/'input-compatibility.csv')
    status=ROOT/'experiments/stability-v2/suite-status.json'
    if status.exists():
        suite=json.loads(status.read_text());finished=[r for r in suite['runs'] if r['status']=='passed' and 'summary'in r]
        if finished:
            data=[dict(minutes=r['minutes'],**r['summary']) for r in finished]
            with (TABLE/'stability.csv').open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,list(data[0]));w.writeheader();w.writerows(data)
            fig,axes=plt.subplots(1,2,figsize=(10,4.5));x=[r['minutes'] for r in data]
            for key,label in [('p50_ms','P50'),('p95_ms','P95'),('p99_ms','P99'),('max_ms','Max')]:axes[0].plot(x,[r[key] for r in data],'o-',label=label)
            axes[0].axhline(832/44100*1000,color='red',ls='--',label='18.866 ms block');axes[0].set(xlabel='Completed test duration (min)',ylabel='IPC round-trip time (ms)');axes[0].legend()
            axes[1].plot(x,[r['backend_rss_start']/1048576 for r in data],'o-',label='Start RSS');axes[1].plot(x,[r['backend_rss_end']/1048576 for r in data],'o-',label='End RSS');axes[1].set(xlabel='Completed test duration (min)',ylabel='Backend RSS (MiB)');axes[1].legend();fig.suptitle('Muted recorded-audio Java/Python IPC stability; physical devices not tested');save(fig,'stability-summary')
    passive=ROOT/'experiments/stability-passive-v3/60min/summary.json'
    if passive.exists():
        old=json.loads((ROOT/'experiments/stability-v2/60min/summary.json').read_text());new=json.loads(passive.read_text());data=[dict(configuration='old wait policy; higher host load',**old),dict(configuration='blocktime 0; later measured host load',**new)]
        with (TABLE/'one-hour-comparison.csv').open('w',newline='',encoding='utf-8-sig')as f:
            keys=list(dict.fromkeys(k for row in data for k in row));w=csv.DictWriter(f,keys);w.writeheader();w.writerows(data)
        fig,axes=plt.subplots(1,3,figsize=(12,4));names=['Old','Blocktime 0']
        for ax,key,label in zip(axes,['p99_ms','backend_cpu_mean_one_core_pct','simulated_queue_overflow_events'],['IPC P99 (ms)','Backend CPU (%; 1 core = 100%)','Virtual queue overflow events']):ax.bar(names,[row[key]for row in data],color=['#8194a5','#12a186']);ax.set_ylabel(label)
        fig.suptitle('One-hour runs: different host loads; not a controlled causal comparison');save(fig,'one-hour-comparison')
    shutil.copyfile(ROOT/'samples/dataset/manifest.csv',TABLE/'dataset.csv')
    print('Generated actual-data SVG/PNG and CSV in',OUT)
if __name__=='__main__':main()
