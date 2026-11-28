"""Continue only incomplete case IDs into a new directory; retain every prior artifact/version."""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def remaining(config,folder):
    pending=[];completed=[]
    for case in config['cases']:
        summary=folder/'cases'/case['case_id']/'summary.json';saved=folder/'cases'/case['case_id']/'configuration.json'
        try:
            row=json.loads(summary.read_text());actual=json.loads(saved.read_text())
            valid=row.get('case_id')==case['case_id'] and actual==case and isinstance(row.get('classifier_max_scores'),dict) and 'software_source_hashes'in row
        except (OSError,ValueError):valid=False
        (completed if valid else pending).append(case)
    return pending,completed
def main():
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--max-seconds',type=int,default=1800);p.add_argument('--plan-only',action='store_true');a=p.parse_args()
    if not 30<=a.max_seconds<=2700:raise ValueError('Bounded processing time required')
    folder=a.previous.resolve()
    if not folder.is_relative_to((ROOT/'experiments').resolve()):raise ValueError('Select a project experiments directory')
    config=json.loads((folder/'configuration.json').read_text(encoding='utf-8-sig'));pending,completed=remaining(config,folder)
    if not pending:print('All',len(completed),'cases are complete; no model restarted.');return
    plan=dict(previous_completed=len(completed),pending_case_ids=[c['case_id'] for c in pending],original_outputs_preserved=True,code_version_policy='New pending cases record current source hashes. Do not present mixed source versions as one frozen suite.')
    print(json.dumps(plan),flush=True)
    if a.plan_only:return
    output=folder/('resume-'+time.strftime('%Y%m%d-%H%M%S'));cfg=folder/('resume-plan-'+time.strftime('%Y%m%d-%H%M%S')+'.json')
    if output.exists() or cfg.exists():raise FileExistsError('Resume destination collision')
    cfg.write_text(json.dumps(config|dict(cases=pending,resume_provenance=plan),indent=2),encoding='utf-8')
    child=subprocess.Popen([sys.executable,'-X','utf8','-u',str(ROOT/'backend/research_batch.py'),'--config',str(cfg),'--output',str(output),'--max-seconds',str(a.max_seconds)],cwd=ROOT)
    try:code=child.wait(timeout=a.max_seconds+180)
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);raise TimeoutError('Bounded resume stopped; partial records preserved')
    if code:raise RuntimeError('Resume process exit '+str(code)+'; prior results remain intact')
if __name__=='__main__':main()
