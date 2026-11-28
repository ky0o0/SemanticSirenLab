"""Bounded multi-module profile comparison, frozen JAR and worker-source hashes."""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILES=['backend/preprocessing.py','backend/model.py','backend/worker.py','backend/yamnet_backend.py','backend/yamnet_live_worker.py','java/src/lab/PipelineBenchmark.java','java/src/lab/BellBackend.java','java/src/lab/Backend.java']
def hashes():return {f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in FILES}
def run(out,seconds):
    if out.exists():raise FileExistsError('Preserving existing suite')
    out.mkdir(parents=True);frozen=hashes();jar=out/'frozen-benchmark.jar';jar.write_bytes((ROOT/'build/SemanticSirenLab.jar').read_bytes())
    java=next((ROOT/'.runtime/jdk25').glob('*/bin/java.exe'))
    cases=[('siren','siren',False,False),('horn','car_horn',False,False),('two_joint','siren,car_horn',False,False),('two_independent','siren,car_horn',True,False),('bell','',False,True),('three_joint','siren,car_horn',False,True),('three_independent','siren,car_horn',True,True)]
    status=dict(complete=False,source_sha256=frozen,jar_sha256=hashlib.sha256(jar.read_bytes()).hexdigest(),completed=[],failures=[],physical_audio_opened=False,seconds_per_case=seconds)
    statusfile=out/'suite-status.json'
    def save():statusfile.write_text(json.dumps(status,indent=2),encoding='utf-8')
    save();began=time.time()
    for profile,threads,frames in [('low_latency',2,416),('balanced',2,832),('low_power',1,1664)]:
        for name,targets,independent,bell in cases:
            case=profile+'_'+name;folder=out/case
            cfg=dict(frames=frames,threads=threads,seconds=seconds,targets=targets,independent=independent,bell=bell,profile=profile,source='.runtime/test-fixtures/three-warning-mix.wav',output=folder.relative_to(ROOT).as_posix(),public_export_allowed=True)
            config=out/(case+'.json');config.write_text(json.dumps(cfg),encoding='utf-8')
            with (out/(case+'.log')).open('w',encoding='utf-8') as log:
                try:
                    child=subprocess.Popen([str(java),'-Xmx256m','-Dlab.root='+str(ROOT),'-jar',str(jar),'--pipeline-benchmark',str(config)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                    try:code=child.wait(timeout=seconds+100)
                    except subprocess.TimeoutExpired:
                        subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);child.wait(timeout=10);raise TimeoutError('Bounded benchmark exceeded limit')
                    if code:raise RuntimeError('Java exit '+str(code))
                    status['completed'].append(case)
                except Exception as exc:status['failures'].append(dict(case=case,error=str(exc)))
            save();print('Completed',case,flush=True)
            if hashes()!=frozen:raise RuntimeError('Frozen sources changed; stop suite')
    status.update(complete=not status['failures'],source_unchanged_during_run=hashes()==frozen,elapsed_seconds=time.time()-began);save()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--seconds',type=int,default=30);a=p.parse_args()
    if not 10<=a.seconds<=120:raise ValueError('Comparison duration must be 10..120 seconds')
    run(a.output.resolve(),a.seconds)
