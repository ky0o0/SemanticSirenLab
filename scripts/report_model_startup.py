"""Read-only verification and descriptive statistics of saved startup trials. No AI or audio."""
import argparse,csv,json,statistics,math
from pathlib import Path
from collections import defaultdict

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--data',default='research/data/startup-d112-r1');p.add_argument('--output',type=Path,required=True);a=p.parse_args();base=a.root/a.data
 if a.output.exists():raise FileExistsError('Choose a new summary directory')
 trials=json.loads((base/'trials.json').read_text(encoding='utf8'));assert len(trials)==12;observed={}
 for t in trials:
  key=t['backend_key'],t['trial'],t['stage'];assert key not in observed;observed[key]=t;assert not t['physical_audio_opened'] and not t['physical_microphone_opened']
  one,two=t['runs'];assert (one['model_pid']==two['model_pid'])==(t['stage']=='after');assert all(bool(r['pid_alive_after_stop_120ms'])==(t['stage']=='after') for r in t['runs'])
 max_error=0;compared=0
 for backend in ['tensorflow','litert-float']:
  for trial in range(3):
   before=observed[backend,trial,'before'];after=observed[backend,trial,'after'];b={(r['run'],r['end_frame']):r for r in before['natural_score_rows']};c={(r['run'],r['end_frame']):r for r in after['natural_score_rows']};assert set(b)==set(c),'Natural context sets differ'
   for key in b:
    for cls in ['siren','horn']:
     error=abs(b[key][cls]-c[key][cls]);assert error<=1e-4,'Numerical gate failed';assert (b[key][cls]>=.2)==(c[key][cls]>=.2),'Threshold decisions changed';max_error=max(max_error,error);compared+=1
 with (base/'timings.csv').open(encoding='utf8') as f:rows=list(csv.DictReader(f))
 assert len(rows)==24
 metrics=['process_to_ui_signal_ms','internal_ui_ready_ms','start_to_backend_ready_observed_ms','start_to_first_model_result_ms','first_warning_request_observed_ms','first_audio_score_model_ms','model_init_including_first_inference_ms','model_constructor_first_inference_ms','rss_after_model_init_bytes']
 groups=defaultdict(list)
 for r in rows:groups[r['backend'],r['stage'],r['run']].append(r)
 report=[]
 for (backend,stage,run),values in sorted(groups.items()):
  assert len(values)==3;d={'backend':backend,'stage':stage,'run':int(run),'trials':3}
  for metric in metrics:
   numbers=[float(r[metric]) for r in values if r[metric]!=''];assert all(math.isfinite(x) and x>=0 for x in numbers);d[metric]={'n':len(numbers),'median':statistics.median(numbers) if numbers else None,'min':min(numbers) if numbers else None,'max':max(numbers) if numbers else None}
  report.append(d)
 a.output.mkdir(parents=True);summary={'passed':True,'scope':'Fresh-process/isolated-GUI file software timing; not OS-cache cold boot, ThinkPad or acoustic latency','complete_trials':12,'timing_rows':24,'matched_target_score_comparisons':compared,'max_before_after_target_score_error':max_error,'same_worker_reused_after_stop_trials':6,'different_worker_before_trials':6,'groups':report,'physical_microphone_opened':False,'physical_audio_opened':False}
 (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
 with (a.output/'medians.csv').open('w',encoding='utf8',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['backend','stage','run','trials']+metrics)
  for r in report:w.writerow([r['backend'],r['stage'],r['run'],3]+[r[m]['median'] for m in metrics])
 print(json.dumps({'passed':True,'trials':12,'matched_scores':compared,'maximum_score_difference':max_error}));print((a.output/'medians.csv').read_text(encoding='utf8'))

if __name__=='__main__':main()
