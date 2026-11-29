"""Bound only known CPU file studies; preserve checkpoints and cooperative lease ownership."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import psutil
from development_guard import operate
ROOT=Path(__file__).resolve().parents[1]
STUDIES={'japan-input-v055':'japan_input_study_v055.py','short-hop-v054':'short_hop_study_v054.py'}
def stop_owned(child):
    if child.poll() is not None:return
    try:
        parent=psutil.Process(child.pid)
        if parent.ppid()!=os.getpid():raise RuntimeError('Study process ownership changed; refuse termination')
        for process in parent.children(recursive=True)+[parent]:
            try:process.kill()
            except psutil.NoSuchProcess:pass
    except psutil.NoSuchProcess:pass
    child.wait(timeout=10)
def main():
    p=argparse.ArgumentParser();p.add_argument('--study',choices=STUDIES,required=True);p.add_argument('--action',choices=['prepare','run','auto'],default='auto');p.add_argument('--seconds',type=int,default=360);p.add_argument('--lease-owner',default='');p.add_argument('--lease-token',default='');args=p.parse_args()
    if not 60<=args.seconds<=900:raise ValueError('Bounded research limit must be60..900s')
    if bool(args.lease_owner)!=bool(args.lease_token):raise ValueError('Provide both existing owner/token or neither')
    owner=args.lease_owner or f'bounded-{args.study}-{os.getpid()}';token=args.lease_token;acquired=False;child=None;deadline=time.monotonic()+args.seconds
    if not token:
        result=operate(ROOT,'acquire',owner)
        if not result.get('ok'):raise RuntimeError('Existing lease/workload; bounded study will not run concurrently')
        token=result['token'];acquired=True
    def lease(action):
        if not operate(ROOT,action,owner,token).get('ok'):raise RuntimeError('Lease lost; stop only this own study')
    try:
        lease('assert');actions=[args.action]
        if args.action=='auto':actions=(['prepare'] if not (ROOT/'experiments'/args.study/'protocol.json').exists() else [])+['run']
        for action in actions:
            lease('renew');command=[sys.executable,'-X','utf8',str(ROOT/'scripts'/STUDIES[args.study]),action,'--lease-owner',owner,'--lease-token',token]
            child=subprocess.Popen(command,cwd=ROOT);last_renew=time.monotonic()
            while child.poll() is None:
                remaining=deadline-time.monotonic()
                if remaining<=0:
                    stop_owned(child);raise TimeoutError('Bounded CPU study stopped; completed source checkpoints retained')
                try:child.wait(timeout=min(10,remaining))
                except subprocess.TimeoutExpired:pass
                if time.monotonic()-last_renew>=60:lease('renew');last_renew=time.monotonic()
            if child.returncode:raise RuntimeError(f'CPU study {action} failed with exit{child.returncode}; preserve partial evidence')
        print('Bounded CPU study finished; no physical audio was requested')
    finally:
        if child is not None:stop_owned(child)
        if acquired:operate(ROOT,'release',owner,token)
if __name__=='__main__':main()
