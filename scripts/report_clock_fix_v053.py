"""Fixed known-fixture timing controls; preserve failures and exclude raw private JFR."""
import csv,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIXTURE='0bb6782b0bc6719614ade99313508a0135905351cdde35e3d27649ef106f87db'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    if b.exists():
        if sha(a)!=sha(b):raise RuntimeError('Immutable earlier export differs')
    else:shutil.copyfile(a,b)
def main():
    if sha(ROOT/'samples/detection-v05/artificial-siren-then-silence.wav')!=FIXTURE:raise RuntimeError('Known fixture changed')
    dest=ROOT/'research/data/file-clock-v053';dest.mkdir(parents=True,exist_ok=True)
    controls=[('sleep_file','2026-11-28T19-13-24.916442Z','file-flow-v053.json'),('sleep_file_jfr','2026-11-28T19-15-14.827921700Z','file-flow-jfr-v053.json'),('park_file','2026-11-28T19-19-45.024933700Z','file-flow-park-v053.json')]
    summary={};clock_rows={}
    for label,folder,proof in controls:
        evidence=read(ROOT/'.runtime/development'/proof)
        if evidence['input_sha256']!=FIXTURE or evidence['physical_audio_opened'] is not False:raise RuntimeError('Unexpected input/audio proof')
        run=ROOT/'experiments/detection'/folder;delivery=read(run/'delivery.json');s=read(run/'summary.json')
        if s['input_frames']!=24*44100 or evidence['observed_result_rows']!=delivery['results_delivered']:raise RuntimeError('Fixture/counter mismatch')
        for name in ('summary.json','delivery.json','runtime.json','scores.csv','input-clock.csv'):copy(run/name,dest/label/name)
        copy(ROOT/'.runtime/development'/proof,dest/label/'execution-proof.json')
        summary[label]={'source_sha256':FIXTURE,**delivery,'skipped':s['windows_skipped'],'default_config_cues':evidence['default_config_cue_events'],'jfr_enabled':label.endswith('jfr')}
        with (run/'input-clock.csv').open() as f:clock_rows[label]=list(csv.DictReader(f))
    gui=ROOT/'experiments/detection/2026-11-28T19-22-48.062468100Z'
    if read(gui/'runtime.json')['source_file_sha256']!=FIXTURE:raise RuntimeError('GUI imported bytes differ')
    for name in ('summary.json','delivery.json','runtime.json','scores.csv','input-clock.csv'):copy(gui/name,dest/'park_gui'/name)
    summary['park_gui']={'source_sha256':FIXTURE,**read(gui/'delivery.json'),'observed_cue_requests':1,'observed_played':0,'observed_music_factor': [1,.5,1],'observation_scope':'Actual GUI screenshots; not acoustic playback or semantic accuracy','jar_sha256':'1306dcb78fd254c6a8da60342daf6b0b1e3ca692ace13c53633365fe0b79f870'}
    for version in ('17','25'):copy(ROOT/'.runtime/development'/f'clock{version}-sleep-park-v053.json',dest/f'clock{version}-sleep-park.json')
    events=read(ROOT/'.runtime/development/file-flow-jfr-events-v053.json')['recording']['events'];sleep=[];pauses={}
    for event in events:
        v=event['values'];duration=float(v.get('duration','PT0S')[2:-1])*1000
        if event['type']=='jdk.ThreadSleep' and v['eventThread']['javaName']=='warning-input' and duration>80:sleep.append({'start_time':v['startTime'],'actual_ms':duration,'requested_ms':float(v['time'][2:-1])*1000})
        if event['type'] in ('jdk.GarbageCollection','jdk.SafepointBegin','jdk.ExecuteVMOperation'):pauses[event['type']]=max(duration,pauses.get(event['type'],0))
    summary['jfr_diagnostic']={'long_input_sleeps':sleep,'maximum_recorded_event_ms':pauses,'scope':'Only sanitized event timing. JFR sampling changes workload; absence of a long recorded GC does not identify Windows kernel root cause. Raw JFR stays local.'}
    (dest/'interpretation.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    source=ROOT/'tests/java/PacedClockProbe.java';copy(source,ROOT/'research/source-snapshots/v053-clock-probe/tests/java/PacedClockProbe.java')
    (dest/'probe-provenance.json').write_text(json.dumps({'source_sha256':sha(source),'java17_runtime':'17.0.21.1+2','java25_runtime':'25.0.5.1+2-LTS','design':'Sequential runtimes; 10s segments sleep/park/park/sleep; filesystem cache and uncontrolled Windows load not controlled; no model/audio'},indent=2),encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for name in ('sleep_file','park_file'):
        rows=clock_rows[name];axes[0].plot([float(r['planned_start_elapsed_ms'])/1000 for r in rows],[float(r['late_ms']) for r in rows],lw=.7,label=name)
    axes[0].set(yscale='symlog',xlabel='Planned file start (s)',ylabel='Software input late (ms)',title='Same artificial24s input; no acoustic measurement');axes[0].legend()
    labels=[];values=[]
    for version in ('17','25'):
        for i,run in enumerate(read(dest/f'clock{version}-sleep-park.json')['runs']):labels.append(f"{version}:{run['mode']}:{i+1}");values.append(run['max_late_ms'])
    axes[1].bar(range(8),values);axes[1].set_xticks(range(8),labels,rotation=55,ha='right');axes[1].set(yscale='log',ylabel='Maximum late (ms)',title='No-model 10s segments, sequential runtimes')
    fig.savefig(ROOT/'research/figures/file-clock-v053.png',dpi=160);plt.close(fig)
    print(json.dumps({'exported_known_fixture_runs':4,'raw_jfr_exported':False,'physical_audio':False}))
if __name__=='__main__':main()
