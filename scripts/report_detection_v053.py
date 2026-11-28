"""Publish completed, known-source v053 core runs from their own measured artifacts."""
import argparse,csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    if b.exists():
        if sha(a)!=sha(b):raise RuntimeError('Immutable earlier export differs: '+b.name)
    else:shutil.copyfile(a,b)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);a=parser.parse_args();run=a.run.resolve()
    if not run.is_relative_to((ROOT/'experiments').resolve()) or not run.name.startswith('detection-pipeline-v053-'):raise ValueError('Expected own v053 run')
    status=read(run/'status.json');s=read(run/'summary.json');p=read(run/'provenance.json')
    if not status['complete'] or read(run/'research-policy.json')['public_export_allowed'] is not True or s['physical_microphone_opened'] or s['physical_output_opened']:raise RuntimeError('Incomplete/unapproved/physical run')
    known=read(ROOT/'samples/dataset/manifest.json')['clips'];matched=[r for r in known if r['sha256']==s['input_sha256']]
    if not matched or not any(sha(ROOT/r['file'])==s['input_sha256'] for r in matched):raise RuntimeError('Known source bytes changed')
    if sha(run/'measured.jar')!=p['build/SemanticSirenLab.jar']:raise RuntimeError('Measured JAR changed')
    for name,digest in p.items():
        if name.startswith('build/'):continue
        if sha(run/'source-snapshot'/name)!=digest:raise RuntimeError('Measured source snapshot changed')
    dest=ROOT/'research/data'/run.name
    for name in ('summary.json','provenance.json','model-runtime.json','input-clock.csv','windows.csv','system-cpu.csv','gc-events.csv','concurrent-work.jsonl','complete-java-source-proof.json'):
        if (run/name).is_file():copy(run/name,dest/name)
    snapshot=ROOT/'research/source-snapshots'/('v053-pipeline-'+p['build/SemanticSirenLab.jar'][:12])
    for source in (run/'source-snapshot').rglob('*'):
        if source.is_file():copy(source,snapshot/source.relative_to(run/'source-snapshot'))
    import numpy as np
    clock=np.genfromtxt(run/'input-clock.csv',delimiter=',',names=True);windows=np.genfromtxt(run/'windows.csv',delimiter=',',names=True)
    if len(clock)!=s['input_ticks'] or len(windows)!=s['observed_result_rows']:raise RuntimeError('Raw row counts differ')
    with (run/'gc-events.csv').open() as f:events=list(csv.DictReader(f))
    origin=s['input_origin_jvm_uptime_ms'];late=[]
    for i in np.flatnonzero(clock['late_ms']>20):
        row=clock[i];coincident=[]
        for e in events:
            begin=float(e['start_jvm_uptime_ms'])-origin;end=float(e['end_jvm_uptime_ms'])-origin
            if begin<=float(row['actual_elapsed_ms'])+1 and end>=float(row['planned_elapsed_ms'])-1:coincident.append(e)
        late.append({'input_end_frame':int(row['input_end_frame']),'planned_elapsed_ms':float(row['planned_elapsed_ms']),'late_ms':float(row['late_ms']),'previous_post_handler_maintenance_ms':float(row['previous_post_handler_maintenance_ms']),'prior_input_handler_ms':float(clock[i-1]['input_handler_ms']) if i else None,'overlapping_gc_events_plus_minus_1ms':coincident})
    analysis={'late_over_20ms_ticks':late,'maximum_previous_maintenance_ms':float(np.max(clock['previous_post_handler_maintenance_ms'])),'maximum_offer_ms':float(np.max(clock['backend_offer_ms'])),'maximum_input_handler_ms':float(np.max(clock['input_handler_ms'])),'gc_scope':'JMX event timestamps have millisecond resolution; +/-1ms overlap is coincidence, not proof of scheduling/GC causation. Raw aggregate GC and event counts cover different registration boundaries.','inference_integrity_passed':s['passed'],'all_input_20ms_deadlines_met':s['input_clock_deadlines_all_met'],'acoustic_latency_measured':False,'runtime_and_model_scope':read(run/'model-runtime.json')}
    write=dest/'clock-analysis.json';write.parent.mkdir(parents=True,exist_ok=True);write.write_text(json.dumps(analysis,indent=2),encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained');axes[0].hist(windows['model_ms'],bins=60,label='Model',alpha=.65);axes[0].hist(windows['software_window_ms'],bins=60,label='Queued window to result',alpha=.55);axes[0].set(xlabel='ms',ylabel='Actual windows',title=f"{s['duration_seconds']}s · Java{s['java_runtime']} · CPU");axes[0].legend()
    axes[1].plot(clock['planned_elapsed_ms']/1000,clock['late_ms'],lw=.4);axes[1].axhline(20,color='red',ls='--');axes[1].set(xlabel='Planned input seconds',ylabel='Delivery lateness (ms)',title='Includes development background load; no acoustic measurement');fig.savefig(ROOT/'research/figures'/ (run.name+'.png'),dpi=160);plt.close(fig)
    print(json.dumps({'exported':run.name,'windows':len(windows),'input_ticks':len(clock),'late_over_20ms':len(late),'integrity_passed':s['passed'],'all_input_deadlines_met':s['input_clock_deadlines_all_met'],'model_or_audio_redistributed':False}))
if __name__=='__main__':main()
