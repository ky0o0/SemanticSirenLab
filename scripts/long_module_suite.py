"""Selective paced tests with bounded duration, resource and virtual-backlog guards."""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1]
SOURCES=['backend/preprocessing.py','backend/model.py','backend/worker.py','backend/yamnet_backend.py','backend/yamnet_live_worker.py','java/src/lab/PipelineBenchmark.java','java/src/lab/BellBackend.java','java/src/lab/Backend.java']
def snapshots():return {f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in SOURCES}
def stop(child):
    if child.poll() is None:
        subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);child.wait(timeout=10)
def load_worker(seconds):
    finish=time.monotonic()+seconds;x=1.0
    while time.monotonic()<finish:
        busy=time.monotonic()+.05
        while time.monotonic()<busy:x=(x*1.0000001+.000001)%2
        time.sleep(.05)
def run(out):
    if out.exists():raise FileExistsError('Existing long suite preserved')
    out.mkdir(parents=True);jar=out/'frozen-benchmark.jar';jar.write_bytes((ROOT/'build/SemanticSirenLab.jar').read_bytes());frozen=snapshots();java=next((ROOT/'.runtime/jdk25').glob('*/bin/java.exe'))
    cases=[('horn-1min',60,'car_horn',False,False,832,2,0),('bell-5min',300,'',False,True,832,2,0),('three-joint-15min',900,'siren,car_horn',False,True,832,2,0),('three-independent-30min',1800,'siren,car_horn',True,True,1664,1,0),('joint-background-load-1min',60,'siren,car_horn',False,True,832,2,2)]
    state=dict(complete=False,source_sha256=frozen,jar_sha256=hashlib.sha256(jar.read_bytes()).hexdigest(),cases=[],physical_audio_opened=False,watchdog_backlog_ms=2000,watchdog_rss_bytes=2*1024**3,host_background_activity='ordinary desktop development may vary; measured host CPU saved, no exclusive environment')
    status=out/'suite-status.json'
    def save():temp=out/'suite-status.partial';temp.write_text(json.dumps(state,indent=2));temp.replace(status)
    save()
    for name,seconds,targets,independent,bell,frames,threads,workers in cases:
        if snapshots()!=frozen:raise RuntimeError('Inference source changed; preserved partial suite')
        folder=out/name;config=out/(name+'.json');cfg=dict(seconds=seconds,targets=targets,independent=independent,bell=bell,frames=frames,threads=threads,profile='low_power' if frames==1664 else 'balanced',source='.runtime/test-fixtures/three-warning-mix.wav',output=folder.relative_to(ROOT).as_posix(),public_export_allowed=True)
        config.write_text(json.dumps(cfg),encoding='utf-8');entry=dict(case=name,seconds=seconds,complete=False,background_load_workers=workers,load_worker_duty_cycle=.5 if workers else None);state['cases'].append(entry);save();load=[];started=time.monotonic();reason=None
        with (out/(name+'.log')).open('w',encoding='utf-8') as log:
            child=subprocess.Popen([str(java),'-Xmx256m','-Dlab.root='+str(ROOT),'-jar',str(jar),'--pipeline-benchmark',str(config)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            try:
                while child.poll() is None:
                    elapsed=time.monotonic()-started
                    if elapsed>seconds+180:raise TimeoutError('Total duration bound')
                    process=psutil.Process(child.pid);owned=[process]+process.children(recursive=True);rss=sum(p.memory_info().rss for p in owned if p.is_running())
                    if rss>2*1024**3:raise MemoryError('Own process-tree RSS exceeds 2 GiB')
                    if psutil.virtual_memory().available<1024**3:raise MemoryError('Less than 1 GiB host RAM available; own test aborted')
                    progress=folder/'progress.json'
                    if progress.exists():
                        try:data=json.loads(progress.read_text())
                        except ValueError:data=None
                        if data:
                            backlog=max(0,data['elapsed_seconds']-data['completed_blocks']*frames/44100)*1000
                            if backlog>2000:raise TimeoutError('Virtual backlog exceeds 2 seconds')
                            if workers and not load:
                                load=[subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--load-worker',str(seconds+10)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for _ in range(workers)];entry['load_started_after_first_audio_progress']=True;save()
                    time.sleep(1)
                if child.returncode:raise RuntimeError('Benchmark exited '+str(child.returncode))
                result=json.loads((folder/'summary.json').read_text());entry.update(complete=True,completed_blocks=result['completed_blocks'],simulated_queue_overflow_events=result['simulated_queue_overflow_events'],deadline_misses=result['deadline_misses'],rtf=result['rtf'])
            except Exception as exc:reason=str(exc);stop(child);entry.update(complete=False,watchdog_or_process_error=reason)
            finally:
                for worker in load:stop(worker)
                entry['elapsed_wall_seconds']=time.monotonic()-started;save()
        print(json.dumps(entry),flush=True)
    state.update(complete=all(c['complete'] for c in state['cases']),source_unchanged_during_run=snapshots()==frozen);save()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);p.add_argument('--load-worker',type=float);a=p.parse_args()
    if a.load_worker is not None:
        if not 0<a.load_worker<=2000:raise ValueError('Bounded load worker required')
        load_worker(a.load_worker)
    elif a.output:run(a.output.resolve())
    else:p.error('Provide --output')
