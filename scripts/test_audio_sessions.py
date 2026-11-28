"""Actual Windows Core Audio tests. No recording/playback; only inactive session probes.
Checks baseline-relative duck, fade, repeated duck and heartbeat recovery against COM.
Existing audible sessions are not changed. Results do not establish Spotify compatibility.
"""
from pathlib import Path
import json,os,queue,subprocess,threading,time
ROOT=Path(__file__).resolve().parents[1]
class Bridge:
    def __init__(self):
        self.p=subprocess.Popen(['powershell.exe','-NoProfile','-Mta','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts/audio_sessions.ps1'),'-ParentId',str(os.getpid()),'-Journal',str(ROOT/'.runtime/session-test-volume-journal.json')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8');self.q=queue.Queue();self.seq=0
        def read():
            for line in self.p.stdout:self.q.put(line)
        threading.Thread(target=read,daemon=True).start();hello=json.loads(self.q.get(timeout=10))
        if not hello.get('ready'):raise RuntimeError(str(hello))
    def ask(self,cmd,**kw):
        self.seq+=1;self.p.stdin.write(json.dumps(dict(cmd=cmd,seq=self.seq,**kw))+'\n');self.p.stdin.flush();r=json.loads(self.q.get(timeout=10))
        if not r.get('ok'):raise RuntimeError(str(r))
        return r['result']
    def close(self):
        if self.p.poll() is None:
            self.seq+=1;self.p.stdin.write(json.dumps(dict(cmd='shutdown',seq=self.seq))+'\n');self.p.stdin.flush();self.p.wait(timeout=5)
def main():
    b=Bridge();report=dict(protocol='AS01',microphone_opened=False,playback_opened=False,system_master_volume_api_used=False,spotify_browser_playback_verified=False);checks=[]
    def check(pass_,name):
        if not pass_:raise AssertionError(name)
        checks.append(name)
    try:
        sessions=b.ask('list')['sessions'];safe=next((s for s in sessions if s['state']==0 and s['volume']>.01),None)
        report['sessions_enumerated']=len(sessions)
        if safe is None:report['inactive_volume_checks']='SKIP: no inactive positive-volume session; audible sessions unchanged'
        else:
            key=safe['id'];base=safe['volume']
            def volume():
                rows=b.ask('list')['sessions'];return next(s['volume']for s in rows if s['id']==key)
            probe=b.ask('probe',id=key);check(probe['passed'] and probe['ratio_tested'] and abs(probe['restored']-base)<.005,'inactive 50% probe restores original')
            b.ask('duck',ids=[key],ratio=.5,armed=True);time.sleep(.3);check(abs(volume()-base*.5)<.005,'baseline-relative 50% duck')
            b.ask('duck',ids=[key],ratio=.5,armed=True);time.sleep(.3);check(abs(volume()-base*.5)<.005,'repeated duck never multiplies twice')
            b.ask('restore',seconds=1);fade=[]
            for _ in range(6):time.sleep(.2);fade.append(volume())
            check(all(a<=c+.005 for a,c in zip(fade,fade[1:])) and abs(fade[-1]-base)<.005 and any(base*.52<x<base*.98 for x in fade),'actual smooth monotonic restore')
            report['restore_samples_relative_to_baseline']=[x/base for x in fade]
            b.ask('duck',ids=[key],ratio=.5,armed=True);time.sleep(6.2);check(abs(volume()-base)<.005,'lost heartbeat restores volume while stdin remains open')
        b.close();check(b.p.poll()==0,'graceful helper exit')
        b=Bridge();t=time.monotonic();b.p.wait(timeout=18);check(b.p.returncode==0 and 14<time.monotonic()-t<18,'idle watchdog exits without input');report['idle_watchdog_seconds']=time.monotonic()-t
        report.update(passed=True,checks=checks)
    finally:
        if b.p.poll() is None:
            try:b.ask('restore',seconds=0);b.close()
            except Exception:b.p.stdin.close();b.p.wait(timeout=18)
    (ROOT/'research/detection-v05-session-test.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))
if __name__=='__main__':main()
