"""Isolated LiteRT CPU target-score and resource study; no TensorFlow import or audio devices."""
import time
ENTRY=time.perf_counter()
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import argparse,csv,hashlib,json,math,sys
from importlib.metadata import version
from pathlib import Path
import numpy as np,soundfile as sf,psutil
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from litert_yamnet import FloatYamnet
from preprocessing import classifier_range
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def stats(x):return dict(count=len(x),mean=float(np.mean(x)),p50=float(np.percentile(x,50)),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)),max=float(np.max(x)))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--control',type=Path,default=ROOT/'experiments/h5-float-control-v052');a=p.parse_args();out=a.out
    if out.exists():raise FileExistsError('Use a new study directory')
    control=a.control;summary=json.loads((control/'summary.json').read_text());assert summary['complete'] and summary['numerical_tolerance_passed']['original_vs_exported']
    sources=json.loads((control/'sources.json').read_text());known={c['id']:c for c in json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']}
    for c in sources:
        if c['id'] not in known or c['sha256']!=known[c['id']]['sha256'] or sha(ROOT/c['file'])!=c['sha256']:raise RuntimeError('Known recording changed')
    with (control/'windows.csv').open(encoding='utf-8') as f:reference=list(csv.DictReader(f))
    out.mkdir(parents=True);model=FloatYamnet();ready=time.perf_counter()-ENTRY;process=psutil.Process();rss_ready=process.memory_info().rss;threads_ready=process.num_threads()
    for _ in range(5):model.scores(np.zeros(15600,np.float32))
    if 'tensorflow' in sys.modules:raise RuntimeError('Standalone study unexpectedly imported TensorFlow')
    write(out/'protocol.json',{'scope':'Isolated Windows LiteRT2.4.1 CPU Interpreter, exact locally exported same-HDF5 model; not default App or hardware test','reference':'Existing TF2.15 Lite exported_siren/horn columns; reuses all original input SHA. Full521 range/shape checked, only two warning scores compared numerically here. Earlier same-HDF5 study compared all521.','tolerance':1e-4,'warmup':'5 explicit zero predictions after loader, which performs1 internal zero sanity prediction','entry_ready_timing':'Python entrypoint before imports through source hash checks and model initialization; excludes OS/Python process launch, not cold boot','memory_scope':'Single complete study process, includes decoding/resampling and one source buffer; not Java or full App RSS','cpu_scope':'Unpaced batch active CPU/wall, single-core percent; cannot compare directly to paced long-test CPU','model_or_default_changed':False})
    write(out/'research-policy.json',{'public_export_allowed':True,'reason':'Registered source SHA verified; numeric results only'})
    write(out/'sources.json',sources);write(out/'provenance.json',{'script_sha256':sha(Path(__file__)),'loader_sha256':sha(ROOT/'backend/litert_yamnet.py'),'control_windows_csv_sha256':sha(control/'windows.csv'),'model_sha256':model.provenance['model_sha256'],'source_h5_sha256':model.provenance['source_h5_sha256'],'versions':{n:version(n) for n in ('ai-edge-litert','numpy','scipy','soundfile','psutil')},'tensorflow_imported':False,'cpu_threads':1})
    last=None;audio=None;rows=[];elapsed=[];errors=[];decision_changes=0;rss_peak=rss_ready;cpu_start=time.process_time();start=time.perf_counter()
    fields=['source_id','input_end_frame','input_pcm_sha256','model_ms','rss_bytes','siren','horn','tf215_lite_siren','tf215_lite_horn','max_target_abs_error','threshold_035_changed']
    with (out/'windows.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for index,r in enumerate(reference):
            identifier=r['source_id'];finish=int(r['input_end_frame'])
            if identifier!=last:
                audio,sr=sf.read(ROOT/known[identifier]['file'],dtype='float32',always_2d=True);audio=audio.mean(axis=1);g=math.gcd(sr,44100);audio=resample_poly(audio,44100//g,sr//g).astype(np.float32);last=identifier
            offset=finish-42998;real=max(0,min(finish,len(audio))-offset);block=np.zeros(42998,np.float32);block[:real]=audio[offset:offset+real];wave=resample_poly(block,160,441).astype(np.float32,copy=False)[:15600];wave,_=classifier_range(wave)
            digest=hashlib.sha256(wave.tobytes()).hexdigest()
            if digest!=r['input_pcm_sha256']:raise RuntimeError('Input waveform differs from control')
            before=time.perf_counter();v=model.scores(wave);ms=(time.perf_counter()-before)*1000;targets=v[[390,302]];old=np.array([float(r['exported_siren']),float(r['exported_horn'])]);error=float(np.max(np.abs(targets-old)));changed=bool(np.any((targets>=.35)!=(old>=.35)));rss=process.memory_info().rss;rss_peak=max(rss_peak,rss)
            elapsed.append(ms);errors.append(error);decision_changes+=changed;writer.writerow(dict(zip(fields,[identifier,finish,digest,ms,rss,float(targets[0]),float(targets[1]),old[0],old[1],error,changed])))
            if index%100==0:f.flush();write(out/'status.json',{'complete':False,'completed_windows':index+1,'total_windows':len(reference),'microphone_opened':False,'output_opened':False})
    wall=time.perf_counter()-start;cpu=time.process_time()-cpu_start
    result={'complete':True,'windows':len(reference),'source_recordings':len(sources),'source_groups':len(set(c['source_group'] for c in sources)),'target_score_tolerance':1e-4,'max_target_abs_error_vs_tf215_float_lite':max(errors),'target_score_tolerance_passed':max(errors)<=1e-4,'threshold_035_window_changes':decision_changes,'model_wrapper_ms':stats(elapsed),'python_entrypoint_to_ready_seconds':ready,'rss_ready_bytes':rss_ready,'rss_final_bytes':process.memory_info().rss,'rss_peak_observed_bytes':rss_peak,'process_threads_ready':threads_ready,'batch_wall_seconds':wall,'batch_cpu_seconds':cpu,'batch_cpu_mean_one_core_percent':cpu/wall*100,'tensorflow_imported':False,'default_backend_changed':False,'physical_microphone_opened':False,'physical_output_opened':False,'accuracy':'not measured; no reviewed labels'}
    write(out/'summary.json',result);write(out/'status.json',{'complete':True,'windows':len(reference),'target_score_tolerance_passed':result['target_score_tolerance_passed']});print(json.dumps(result,indent=2))
if __name__=='__main__':main()
