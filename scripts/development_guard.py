"""Cooperative development lease. OS-locked transactions; no persistent helper or global settings."""
import argparse,contextlib,json,os,secrets,time
from pathlib import Path
import psutil

ROOT=Path(__file__).resolve().parents[1]

def related_native(root,executable):
    if not executable:return False
    root=root.resolve();exe=Path(executable).resolve()
    if exe.name.casefold()!='semanticsirenlab.exe':return False
    if exe.is_relative_to(root):return True
    # jpackage keeps the executable next to the app source root. Source-project
    # releases also live in explicitly named sibling portable image folders.
    if root.name.casefold()=='app' and exe.parent==root.parent:return True
    try:relative=exe.relative_to(root.parent)
    except ValueError:return False
    return len(relative.parts)==3 and relative.parts[0].casefold().startswith('semanticsirenlab-portable-') and relative.parts[1].casefold()=='semanticsirenlab'

def active_jobs(root):
    marker=str(root.resolve()).replace('/','\\').casefold();found=[];ignore={os.getpid()}
    # Windows venv launcher is an additional python.exe with the same arguments.
    current=psutil.Process();parent=current.parent()
    if parent and parent.name().lower()=='python.exe' and parent.cmdline()[1:]==current.cmdline()[1:]:ignore.add(parent.pid)
    for process in psutil.process_iter(['pid','name','cmdline','exe']):
        try:
            name=(process.info['name'] or '').casefold()
            if process.pid in ignore or name not in ('python.exe','pythonw.exe','java.exe','javaw.exe','semanticsirenlab.exe'):continue
            if name=='semanticsirenlab.exe':
                executable=process.info.get('exe') or next(iter(process.info['cmdline'] or []),'')
                if related_native(root,executable):found.append(dict(pid=process.pid,name=process.info['name']))
                continue
            command=' '.join(process.info['cmdline'] or []).replace('/','\\').casefold()
            # Coordination inspectors are not audio/development workloads. The transaction
            # lock arbitrates their simultaneous claims; counting each other can deny both.
            if any(Path(arg).name.casefold()=='development_guard.py' for arg in (process.info['cmdline'] or [])):continue
            if marker in command:found.append(dict(pid=process.pid,name=process.info['name']))
        except (psutil.NoSuchProcess,psutil.AccessDenied):continue
    return found

@contextlib.contextmanager
def transaction(root):
    folder=root/'.runtime/development';folder.mkdir(parents=True,exist_ok=True)
    with (folder/'transaction.lock').open('a+b') as stream:
        if stream.seek(0,2)==0:stream.write(b'0');stream.flush()
        stream.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:yield folder/'lease.json'
        finally:
            stream.seek(0)
            if os.name=='nt':msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(stream,fcntl.LOCK_UN)

def operate(root,action,owner='',token='',ttl=900):
    now=time.time()
    with transaction(root) as file:
        lease=json.loads(file.read_text(encoding='utf-8')) if file.exists() else None
        valid=bool(lease and lease['expires_epoch']>now)
        if action=='status':return dict(held=valid,owner=lease.get('owner') if lease else None,expires_epoch=lease.get('expires_epoch') if lease else None,jobs=active_jobs(root))
        if action=='acquire':
            if valid:return dict(ok=False,reason='another_valid_development_lease',owner=lease['owner'])
            jobs=active_jobs(root)
            if jobs:return dict(ok=False,reason='project_audio_or_experiment_process_running',jobs=jobs)
            if not owner:raise ValueError('Unique owner name is required')
            lease=dict(owner=owner,token=secrets.token_hex(16),acquired_epoch=now,expires_epoch=now+ttl)
        else:
            if not valid or not token or lease['token']!=token:return dict(ok=False,reason='lease_not_owned_or_expired')
            if action=='release':file.unlink();return dict(ok=True,released=True)
            if action=='assert':return dict(ok=True,owner=lease['owner'],expires_epoch=lease['expires_epoch'])
            lease['expires_epoch']=now+ttl
        temporary=file.with_suffix('.new');temporary.write_text(json.dumps(lease,indent=2),encoding='utf-8');os.replace(temporary,file)
        return dict(ok=True,**lease)

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['status','acquire','renew','assert','release']);p.add_argument('--owner',default='');p.add_argument('--token',default='');p.add_argument('--ttl',type=int,default=900);p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    if not 60<=args.ttl<=1800:raise ValueError('TTL must be 60..1800 seconds; renew at least every five minutes')
    try:result=operate(args.root.resolve(),args.action,args.owner,args.token,args.ttl)
    except (BlockingIOError,PermissionError):result=dict(ok=False,reason='another_guard_transaction_running')
    print(json.dumps(result));raise SystemExit(0 if result.get('ok',args.action=='status') else 2)
if __name__=='__main__':main()
