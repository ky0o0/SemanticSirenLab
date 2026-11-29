"""Narrow fault-test helper: terminate a verified classifier owned by the named test JVM.

No process names are searched globally; other applications, projects and JVMs are refused.
READY is emitted after enumeration, and termination waits for explicit parent stdin.
"""
import argparse,json,sys,time
from pathlib import Path
import psutil

def main():
    p=argparse.ArgumentParser();p.add_argument('--classifier',type=int,required=True);p.add_argument('--test-jvm',type=int,required=True);p.add_argument('--root',type=Path,required=True);args=p.parse_args()
    root=args.root.resolve();parent=psutil.Process(args.test_jvm);classifier=psutil.Process(args.classifier)
    if 'lab.DetectorBackendFailureTest' not in parent.cmdline() or str(root) not in parent.cmdline():raise RuntimeError('Expected exact test JVM and project root argument')
    if classifier.ppid()!=parent.pid:raise RuntimeError('Classifier is not a direct child of the verified test JVM')
    allowed={str((root/'backend/detection_worker.py').resolve()).casefold(),str((root/'backend/litert_detection_worker.py').resolve()).casefold()}
    if not any(str(Path(arg).resolve()).casefold() in allowed for arg in classifier.cmdline()[1:] if not arg.startswith('-')):raise RuntimeError('Unrecognized classifier command; refuse termination')
    if parent.pid not in {r.pid for r in psutil.Process().parents()}:raise RuntimeError('Helper was not created by the test JVM')
    owned=classifier.children(recursive=True)+[classifier]
    if any(proc.pid in (parent.pid,psutil.Process().pid) for proc in owned):raise RuntimeError('Refuse to terminate test parent/helper')
    print('READY',flush=True)
    if sys.stdin.readline().strip()!='TERMINATE':raise RuntimeError('Parent did not request fault')
    started=time.perf_counter()
    for proc in owned:
        try:proc.kill()
        except psutil.NoSuchProcess:pass
    _,alive=psutil.wait_procs(owned,timeout=3)
    print(json.dumps(dict(owned_processes_released=not alive,owned_process_count=len(owned),helper_kill_wait_ms=(time.perf_counter()-started)*1000)),flush=True)
    if alive:raise RuntimeError('Owned classifier process did not terminate in3s')
if __name__=='__main__':main()
