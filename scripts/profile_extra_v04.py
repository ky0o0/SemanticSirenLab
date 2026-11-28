"""Additional CPU-thread controls, paced/muted, using the exact prior frozen benchmark JAR.

Run only after pipeline_suite and context_audit finish, so experiments do not compete.
"""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(prior,out,seconds):
    if out.exists():raise FileExistsError('Existing extra profiles preserved')
    old=json.loads((prior/'suite-status.json').read_text(encoding='utf-8'))
    if not old.get('complete') or not old.get('source_unchanged_during_run'):raise ValueError('Prior suite must be complete and frozen')
    out.mkdir(parents=True);jar=out/'frozen-benchmark.jar';jar.write_bytes((prior/'frozen-benchmark.jar').read_bytes())
    if sha(jar)!=old['jar_sha256']:raise ValueError('Frozen JAR mismatch')
    java=next((ROOT/'.runtime/jdk25').glob('*/bin/java.exe'));audio=ROOT/'.runtime/test-fixtures/three-warning-mix.wav'
    files={p:sha(ROOT/p) for p in old['source_sha256']};status=dict(complete=False,completed=[],failures=[],source_sha256=files,jar_sha256=sha(jar),input_sha256=sha(audio),seconds_per_case=seconds,physical_audio_opened=False)
    def save():(out/'suite-status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    save();began=time.monotonic()
    for frames,threads in ((416,1),(832,1),(1664,2)):
        for name,targets,separate in (('siren','siren',False),('two_independent','siren,car_horn',True)):
            ident=f'frames{frames}_threads{threads}_{name}';folder=out/ident
            config=dict(frames=frames,threads=threads,seconds=seconds,targets=targets,independent=separate,profile='extra_cpu_control',source=audio.relative_to(ROOT).as_posix(),output=folder.relative_to(ROOT).as_posix(),public_export_allowed=True)
            path=out/(ident+'.json');path.write_text(json.dumps(config),encoding='utf-8')
            with (out/(ident+'.log')).open('wb') as log:
                child=subprocess.Popen([str(java),'-Xmx256m','-Dlab.root='+str(ROOT),'-jar',str(jar),'--pipeline-benchmark',str(path)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
                try:code=child.wait(timeout=seconds+90)
                except subprocess.TimeoutExpired:
                    subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);raise
            if code:status['failures'].append(dict(case=ident,exit=code))
            else:status['completed'].append(ident)
            save();print('Completed',ident,flush=True)
            if any(sha(ROOT/p)!=v for p,v in files.items()):raise RuntimeError('Benchmark sources changed')
    status.update(complete=not status['failures'],elapsed_seconds=time.monotonic()-began,source_unchanged_during_run=True);save()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--seconds',type=int,default=30);a=p.parse_args()
    if not 10<=a.seconds<=120:raise ValueError('Duration must be 10..120 seconds')
    run(a.previous.resolve(),a.output.resolve(),a.seconds)
