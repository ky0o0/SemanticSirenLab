"""Bounded unattended Siren/Horn-only stability suite. Never opens audio devices.

Launch after a valid regression and while holding the development lease. A later
heartbeat must skip while this project Python/Java job exists. Only own children
are stopped on timeout/resource/source-change. Results remain in a new directory.
"""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1]
FILES=['backend/model.py','backend/worker.py','backend/preprocessing.py','java/src/lab/Backend.java','java/src/lab/PipelineBenchmark.java','java/src/lab/AudioEngine.java']
CASES=[('siren-1min','siren',False,832,2,60,False),('horn-5min','car_horn',False,832,2,300,False),('two-joint-15min','siren,car_horn',False,832,2,900,False),('two-independent-30min','siren,car_horn',True,1664,1,1800,False),('controlled-cpu-2min','siren,car_horn',True,1664,1,120,True)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes():return {p:sha(ROOT/p) for p in FILES}
def stop(child):
    if child.poll() is None:
        subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15)
        child.wait(timeout=15)
def run(out):
    if out.exists():raise FileExistsError('Existing long suite preserved')
    if not out.resolve().is_relative_to((ROOT/'experiments').resolve()):raise ValueError('Long results must stay inside project experiments')
    out.mkdir(parents=True);frozen=hashes();jar=out/'frozen-app.jar';jar.write_bytes((ROOT/'build/SemanticSirenLab.jar').read_bytes())
    for relative in FILES:
        dest=out/'source-snapshot'/relative;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/relative).read_bytes())
    audio=ROOT/'.runtime/test-fixtures/three-warning-mix.wav';audio_sha=sha(audio);java=next((ROOT/'.runtime/jdk25').glob('*/bin/java.exe'))
    checkpoint=ROOT/'vendor/SemanticHearing/experiments/dc_waveformer/39.pt';official=json.loads((ROOT/'vendor/manifest.json').read_text(encoding='utf-8-sig'))
    if sha(checkpoint)!=official['checkpoint_sha256']:raise ValueError('Official checkpoint mismatch')
    state=dict(complete=False,started_epoch=time.time(),cases=[c[0] for c in CASES],completed=[],failures=[],source_sha256=frozen,jar_sha256=sha(jar),input_sha256=audio_sha,checkpoint_sha256=official['checkpoint_sha256'],physical_audio_opened=False,human_listening_performed=False,wall_bound_seconds=4500,
               note='Recorded-file loops, artificial mixed fixture; control load is CPU duty-cycle, not real music/audio compatibility')
    def save():
        temp=out/'suite-status.partial';temp.write_text(json.dumps(state,indent=2),encoding='utf-8');temp.replace(out/'suite-status.json')
    save();begin=time.monotonic()
    for name,targets,separate,frames,threads,seconds,load in CASES:
        if time.monotonic()-begin>4500:raise TimeoutError('Total suite bound')
        if hashes()!=frozen or sha(audio)!=audio_sha:raise RuntimeError('Frozen sources/input changed; no new case started')
        folder=out/name;config=out/(name+'.json');config.write_text(json.dumps(dict(source=audio.relative_to(ROOT).as_posix(),output=folder.relative_to(ROOT).as_posix(),seconds=seconds,targets=targets,independent=separate,frames=frames,threads=threads,profile='long_scope_v04',public_export_allowed=True),indent=2),encoding='utf-8')
        state.update(current=name,current_started_epoch=time.time());save();loaders=[];child=None
        try:
            with (out/(name+'.log')).open('wb') as log:
                child=subprocess.Popen([str(java),'-Xmx256m','-Dlab.root='+str(ROOT),'-jar',str(jar),'--pipeline-benchmark',str(config)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                if load:
                    code='import time\nend=time.monotonic()+'+str(seconds+20)+'\nwhile time.monotonic()<end:\n t=time.monotonic()+.01\n while time.monotonic()<t:pass\n time.sleep(.01)\n'
                    for _ in range(2):loaders.append(subprocess.Popen([sys.executable,'-c',code],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)))
                wall=time.monotonic();last_hash=wall
                while child.poll() is None:
                    if time.monotonic()-wall>seconds+100:raise TimeoutError('Case exceeded bounded runtime')
                    if time.monotonic()-begin>4500:raise TimeoutError('Total suite bound')
                    if psutil.virtual_memory().available<1024**3:raise MemoryError('Host available RAM below 1 GiB')
                    try:
                        parent=psutil.Process(child.pid);rss=parent.memory_info().rss+sum(p.memory_info().rss for p in parent.children(recursive=True) if p.is_running())
                        if rss>2*1024**3:raise MemoryError('Own Java/backend RSS above 2 GiB')
                    except psutil.NoSuchProcess:pass
                    if time.monotonic()-last_hash>15:
                        if hashes()!=frozen:raise RuntimeError('Frozen inference source changed during run')
                        last_hash=time.monotonic()
                    time.sleep(2)
                if child.returncode:raise RuntimeError('Java exit '+str(child.returncode))
            summary=json.loads((folder/'summary.json').read_text(encoding='utf-8'));state['completed'].append(dict(case=name,completed_blocks=summary['completed_blocks'],rtf=summary['rtf'],deadline_misses=summary['deadline_misses'],dropped_blocks=summary['dropped_blocks'],queue_overflows=summary['simulated_queue_overflow_events']))
        except Exception as error:
            state['failures'].append(dict(case=name,error_type=type(error).__name__,error=str(error)));save()
            if isinstance(error,(MemoryError,TimeoutError)) or hashes()!=frozen:raise
        finally:
            if child is not None:stop(child)
            for loader in loaders:
                if loader.poll() is None:loader.terminate()
                loader.wait(timeout=10)
            save()
        print('Finished',name,flush=True)
    state.update(complete=not state['failures'],source_unchanged_during_run=hashes()==frozen,input_unchanged=sha(audio)==audio_sha,finished_epoch=time.time(),elapsed_seconds=time.monotonic()-begin,current=None);save()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path);p.add_argument('--plan-only',action='store_true');a=p.parse_args()
    if a.plan_only:print(json.dumps(dict(cases=CASES,planned_audio_seconds=sum(c[5] for c in CASES),physical_audio_opened=False)));raise SystemExit(0)
    if a.output is None:p.error('--output NEW_PROJECT_EXPERIMENTS_DIRECTORY required')
    try:run(a.output.resolve())
    except BaseException as error:
        status=a.output/'suite-status.json'
        if status.exists():
            value=json.loads(status.read_text(encoding='utf-8'));value.update(complete=False,driver_error_type=type(error).__name__,driver_error=str(error));status.write_text(json.dumps(value,indent=2),encoding='utf-8')
        raise
