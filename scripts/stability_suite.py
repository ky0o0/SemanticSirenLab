"""顺序运行，不创建未来自动化；本进程等待全部测试完成。"""
import argparse, hashlib, json, subprocess, time
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--java',required=True);p.add_argument('--jar',type=Path,required=True)
    p.add_argument('--minutes',type=int,nargs='+',default=[1,5,15,30,60]);p.add_argument('--threads',type=int,default=2);p.add_argument('--block',type=int,default=832)
    p.add_argument('--out',type=Path,default=ROOT/'experiments/stability-v2');p.add_argument('--blocktime',default='0');args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    status={'started_utc':datetime.now(timezone.utc).isoformat(),'plan_minutes':args.minutes,'threads':args.threads,'block_frames':args.block,'kmp_blocktime':args.blocktime,'runs':[],'source_hashes':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [ROOT/'backend/model.py',ROOT/'backend/worker.py']},'jar_sha256':hashlib.sha256(args.jar.read_bytes()).hexdigest()}
    status_file=args.out/'suite-status.json'
    def save():status_file.write_text(json.dumps(status,indent=2),encoding='utf-8')
    for minutes in args.minutes:
        folder=args.out/f'{minutes:02d}min';folder.mkdir(exist_ok=False)
        run={'minutes':minutes,'started_utc':datetime.now(timezone.utc).isoformat(),'status':'running'};status['runs'].append(run);save();print('Starting',minutes,'minutes',flush=True)
        command=[args.java,'-Xms64m','-Xmx256m',f'-Dlab.root={ROOT}',f'-Dlab.kmpBlocktime={args.blocktime}','-cp',str(args.jar.resolve()),'lab.Main','--benchmark',str(minutes*60),str(args.threads),str(args.block),str(folder)]
        with (folder/'console.log').open('w',encoding='utf-8') as log:
            process=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT);run['pid']=process.pid;save()
            try:code=process.wait(timeout=minutes*60*1.5+120)
            except subprocess.TimeoutExpired:process.kill();process.wait();code=-999
        run.update(exit_code=code,finished_utc=datetime.now(timezone.utc).isoformat(),status='passed' if code==0 else 'failed')
        if (folder/'summary.json').exists():
            run['summary']=json.loads((folder/'summary.json').read_text())
            summary=run['summary']
            run['execution_completed']=code==0
            run['queue_capacity_criterion_met']=summary.get('simulated_queue_overflow_events',0)==0 and summary.get('dropped_blocks',0)==0
            if not run['queue_capacity_criterion_met']:run['status']='completed_with_queue_violations'
        save();print('Finished',minutes,'minutes; exit=',code,flush=True)
        if code!=0:raise SystemExit(code)
    status['finished_utc']=datetime.now(timezone.utc).isoformat();status['complete']=True;save()

if __name__=='__main__':main()
