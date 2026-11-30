"""Compile/run only the generated-PCM virtual Java Sound study, never AI/devices."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'research/protocols/capture-d111.json'
LOCAL=ROOT/'.runtime/capture-d111'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8',newline='\n') as f:json.dump(d,f,indent=2);f.write('\n')


def fingerprints():
    names=['java/src/lab/DetectionEngine.java','java/src/lab/WarningWindowBuffer.java','java/src/lab/WarningBackend.java',
           'java/src/lab/WarningRuntime.java','java/src/lab/DetectorService.java','java/src/lab/InputLevel.java',
           'tests/java/CaptureEngineStudyD111.java','tests/java/CaptureMarkerWorkerD111.java','tests/java/VirtualCaptureProviderD111.java',
           'scripts/run_capture_study_d111.py']
    return {n:sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve existing D111 protocol')
    write(PROTOCOL,dict(purpose='Actual unchanged capture engine/Java Sound conversion under virtual source timing, no hardware echo claim',
        input='Test-classpath MixerProvider supports ONLY generated TargetDataLine PCM; selected exact fake Mixer.Info. No real capture or output line requested. No system provider/driver/preferences installed.',
        model='Actual WarningBackend/WarningRuntime/DetectorService with a YD01 marker-count Java child, NOT YAMNet. Siren field explicitly encodes marker_fraction, never semantic confidence.',
        markers='Native source frame timestamp=prepared_origin+frame_index/rate. PCM0.5 before ACTUAL cueEnded+350ms field, zero after. Cue lasts240ms; event callback uses real System.nanoTime, not ideal frame clock.',
        cases=['44.1k mono phase30ms','44.1k stereo phase35ms','44.1k mono partial7ms reads','44.1k mono fixed80ms queued lag',
               '48k mono actual stock conversion to44.1k','48k mono fixed80ms lag with conversion','44.1k mono95ms backlog safety stop',
               '44.1k zero native read failure','stop during cue then new engine on retained worker','stop in-flight delayed200ms fixture then new engine on retained worker'],
        virtual_timing='Generated source waits until virtual native end+fixed lag in real wall clock. Actual scheduling jitter retained in per-read logs. No acoustic playback or real driver clock.',
        expectations='44.1k first published window marker count must equal ceil((actual_tail_deadline-source_origin)*44100/1e9) clipped to window indices.48k only observed marker counts; converter filter history not inferred by44.1k equation. Backlog/zero reads must terminate, all virtual lines close, restart gets fresh timeline and same worker PID.',
        measurements=['actual native read frame intervals and completion clocks','production input-level suppressed flags','first published canonical-window marker count and wall times','resource close/status','loaded production class identity'],
        limits=['No AI classification','No true siren/horn or false alarm metrics','No physical echo/AEC effectiveness','No device acoustic latency','Fixed simulated lag not measured device buffer','No production policy or350ms default change'],
        bounds='Each session<=6.5s observed wait; whole basic-loop90s; outer JVM timeout100s; no infinite retries. Each failure retains scenario attempt and child trace.',
        physical_microphone_opened=False,physical_output_opened=False,production_code_changed=False,
        hashes=fingerprints()))
    print('Prepared10 virtual capture groups before execution; no AI or device opened')


def run():
    protocol=read(PROTOCOL)
    if protocol['hashes']!=fingerprints():raise ValueError('Preregistered capture/source fixture changed')
    output=LOCAL/'evidence'
    if output.exists():raise FileExistsError('Preserve previous complete/failed study; choose an explicit amended run')
    compiler=next((ROOT/'.runtime/jdk25').glob('*/bin/javac.exe'))
    java=next((ROOT/'.runtime/jre17').glob('*/bin/java.exe'))
    version=subprocess.run([str(java),'-version'],capture_output=True,text=True,timeout=5)
    if version.returncode or 'version "17.' not in version.stderr+version.stdout:raise RuntimeError('Actual Java17 runtime required')
    classes=LOCAL/'classes';classes.mkdir(parents=True,exist_ok=True)
    sources=sorted((ROOT/'java/src/lab').glob('*.java'))+[ROOT/'tests/java'/n for n in ['CaptureEngineStudyD111.java','CaptureMarkerWorkerD111.java','VirtualCaptureProviderD111.java']]
    subprocess.run([str(compiler),'--release','17','-encoding','UTF-8','-d',str(classes),*[str(p) for p in sources]],check=True,timeout=45,cwd=ROOT)
    provider=classes/'META-INF/services/javax.sound.sampled.spi.MixerProvider';provider.parent.mkdir(parents=True,exist_ok=True);provider.write_bytes(b'lab.VirtualCaptureProviderD111\n')
    for name in ['DetectionEngine','WarningBackend','WarningRuntime','DetectorService','WarningWindowBuffer']:
        if int.from_bytes((classes/'lab'/(name+'.class')).read_bytes()[6:8],'big')!=61:raise ValueError('Not Java17 bytecode')
    isolated=LOCAL/'isolated-root';isolated.mkdir(exist_ok=True);output.mkdir()
    cp=str(classes)+';'+str(ROOT/'build/lib/flatlaf-3.8.jar')
    command=[str(java),'-Dfile.encoding=UTF-8','-Djava.awt.headless=true','-cp',cp,'lab.CaptureEngineStudyD111',str(isolated),str(output)]
    start=time.perf_counter()
    with (LOCAL/'stdout.log').open('w',encoding='utf-8') as stdout,(LOCAL/'stderr.log').open('w',encoding='utf-8') as stderr:
        try:
            done=subprocess.run(command,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=100)
        except subprocess.TimeoutExpired:
            write(LOCAL/'failure.json',dict(failed=True,reason='Outer100s timeout; scenario attempts and traces retained',physical_microphone_opened=False,physical_output_opened=False))
            raise
    write(LOCAL/'run.json',dict(exit_code=done.returncode,wall_seconds=time.perf_counter()-start,protocol_sha256=sha(PROTOCOL),
        source_fingerprints=protocol['hashes'],physical_microphone_opened=False,physical_output_opened=False,model_loaded=False))
    if done.returncode:
        print((LOCAL/'stderr.log').read_text(encoding='utf-8')[-4500:]);raise SystemExit(done.returncode)
    print((LOCAL/'stdout.log').read_text(encoding='utf-8').strip())


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
