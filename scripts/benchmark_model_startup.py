"""Bounded fresh-process old/new lifecycle experiment. File input and muted software cues only."""
import argparse,subprocess,threading,queue,time,json,os,hashlib,csv
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=a.root.resolve();out=a.output.resolve()
 if out.exists():raise FileExistsError('Choose a new benchmark directory; do not overwrite history')
 protocol=json.loads((root/'research/protocols/startup-d112.json').read_text(encoding='utf8'))
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 for name,expected in protocol['frozen_files_sha256'].items():
  if sha(root/name)!=expected:raise ValueError('Frozen input/source changed: '+name)
 out.mkdir(parents=True);java=root/'.runtime/jre17/jdk-17.0.21.1+2-jre/bin/java.exe';rows=[];trials=[]
 try:
  for number,case in enumerate(protocol['trial_order']):
   stage,backend=case['stage'],case['backend'];jar=root/(protocol['baseline_jar'] if stage=='before' else 'build/SemanticSirenLab.jar');folder=out/f'{number:02d}-{stage}-{backend}';folder.mkdir()
   metrics=root/'.runtime/startup-d112-metrics'/out.name/f'{number:02d}';metrics.mkdir(parents=True,exist_ok=True);env=os.environ.copy();env['LAB_STARTUP_METRICS_DIR']=str(metrics)
   cp=str(root/'.runtime/startup-d112-bench-classes')+';'+str(jar)+';'+str(root/'build/lib/flatlaf-3.8.jar')
   command=[str(java),'-Dfile.encoding=UTF-8','-Dsun.java2d.d3d=false','-Dlab.detectorBackend='+backend,'-cp',cp,'lab.ModelStartupBenchmark',str(root),str(root/protocol['input_file']),str(folder)]
   events=queue.Queue();start=time.perf_counter();ui=None
   with (folder/'stderr.txt').open('w',encoding='utf8') as errors:
    child=subprocess.Popen(command,cwd=root,env=env,stdout=subprocess.PIPE,stderr=errors,text=True,encoding='utf8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    def read_stdout(stream):
     for line in stream:events.put((time.perf_counter(),line))
    reader=threading.Thread(target=read_stdout,args=(child.stdout,),daemon=True);reader.start();deadline=start+110
    try:
     while time.perf_counter()<deadline:
      try:
       received,line=events.get(timeout=.1)
       try:event=json.loads(line)
       except ValueError:continue
       if event.get('phase')=='ui_ready':ui=(received-start)*1000
       if event.get('phase')=='done':break
      except queue.Empty:
       if child.poll() is not None:break
     else:raise TimeoutError('One benchmark trial exceeded110s')
     child.wait(timeout=30)
     if child.returncode or not (folder/'result.json').is_file() or ui is None:raise RuntimeError('Trial incomplete; see saved stderr')
    except BaseException:
     import psutil
     if child.poll() is None:
      parent=psutil.Process(child.pid)
      for owned in parent.children(recursive=True):
       try:owned.kill()
       except psutil.Error:pass
      child.kill();child.wait(timeout=10)
     raise
   result=json.loads((folder/'result.json').read_text(encoding='utf8'));result.update(stage=stage,trial=case['trial'],backend_key=backend,process_to_ui_signal_ms=ui);trials.append(result)
   (folder/'observed-result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
   measured=[json.loads(f.read_text(encoding='utf8')) for f in metrics.glob('*.json')]
   def measurement_for(pid):
    candidates=[m for m in measured if m['pid']==pid or m.get('parent_pid')==pid or pid in m.get('ancestor_pids',[])]
    if len(candidates)!=1:raise ValueError('Ambiguous worker metrics association for launcherPID'+str(pid))
    return candidates[0]
   previous=None
   for run in result['runs']:
    pid=run['model_pid'];new=pid!=previous;measurement=measurement_for(pid);previous=pid
    row=dict(stage=stage,backend=backend,trial=case['trial'],run=run['run'],process_to_ui_signal_ms=ui,internal_ui_ready_ms=result['internal_ui_ready_ms'],**{k:v for k,v in run.items() if k!='run'})
    row.update(model_initialized_this_run=new,worker_import_ms=measurement['worker_import_ms'] if new else None,model_init_including_first_inference_ms=measurement['model']['model_init_including_first_inference_ms'] if new else None,model_constructor_first_inference_ms=measurement['model']['first_inference_ms'] if new else None,rss_after_model_init_bytes=measurement['rss_after_model_init_bytes']);rows.append(row)
   (folder/'worker-metrics.json').write_text(json.dumps({str(run['model_pid']):measurement_for(run['model_pid']) for run in result['runs']},indent=2)+'\n',encoding='utf8')
   (out/'progress.json').write_text(json.dumps({'completed_trials':number+1,'total_trials':len(protocol['trial_order']),'state':'in_progress'},indent=2)+'\n',encoding='utf8');print(f'{number+1}/{len(protocol["trial_order"])} {stage} {backend}: ready / restart measured',flush=True)
  with (out/'timings.csv').open('w',encoding='utf8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  (out/'trials.json').write_text(json.dumps(trials,indent=2)+'\n',encoding='utf8');(out/'progress.json').write_text(json.dumps({'completed_trials':len(trials),'total_trials':len(trials),'state':'complete','physical_microphone_opened':False,'physical_audio_opened':False},indent=2)+'\n',encoding='utf8')
 except BaseException as error:
  (out/'failure.json').write_text(json.dumps({'complete':False,'error':str(error),'completed_trials':len(trials)},indent=2)+'\n',encoding='utf8');raise

if __name__=='__main__':main()
