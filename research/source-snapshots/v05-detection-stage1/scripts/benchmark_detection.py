"""Two-class real YAMNet score/SNR survey; no invented detection accuracy.
Run with .venv-yamnet Python. Existing licensed catalogue clips only, no audio devices.
Mixture SNR is between entire source recordings, not clean semantic target/noise.
"""
from pathlib import Path
import csv,hashlib,json,sys,time,math
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from yamnet_backend import Yamnet
from preprocessing import classifier_range
import numpy as np,soundfile as sf,psutil
from scipy.signal import resample_poly

def load(path):
    x,rate=sf.read(ROOT/path,dtype='float32',always_2d=True)
    if not np.isfinite(x).all() or x.shape[1] not in (1,2):raise ValueError('Invalid recording')
    g=math.gcd(rate,44100);return resample_poly(x.mean(axis=1),44100//g,rate//g).astype(np.float32)
def main():
    out=ROOT/'experiments/detection-v05-snr'
    if out.exists():raise FileExistsError('Existing results preserved; choose a new version before rerunning')
    clips=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips'];byid={x['id']:x for x in clips}
    targets=['japan_kyoto','esc_siren','car_horn1'];backgrounds=['rain','crowd'];ids=targets+backgrounds
    inputs={key:load(byid[key]['file']) for key in ids};sources=[]
    for key in ids:
        c=byid[key];p=ROOT/c['file'];digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if digest!=c['sha256']:raise RuntimeError('Dataset bytes changed')
        sources.append({k:c.get(k) for k in ('id','file','source_group','source_url','license','license_url','sha256','manually_audited_target_presence')})
    out.mkdir(parents=True);(out/'sources.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
    before=time.perf_counter();model=Yamnet();load_seconds=time.perf_counter()-before
    process=psutil.Process();rss0=process.memory_info().rss;cases=[];windows=[]
    conditions=[(t,b,s)for t in targets for b in backgrounds for s in (-10,-5,0,5,10,20)]+[(t,'none',None)for t in targets]+[(b,'background_only',None)for b in backgrounds]
    for case,(target,bg,snr) in enumerate(conditions):
        x=inputs[target][:44100*8].copy()
        if snr is not None:
            n=np.resize(inputs[bg],len(x));a=float(np.sqrt(np.mean(x.astype(np.float64)**2)));b=float(np.sqrt(np.mean(n.astype(np.float64)**2)))
            if min(a,b)<=0:raise ValueError('Zero energy source')
            x=x+n*(a/b*10**(-snr/20))
        peak=float(np.max(np.abs(x)));common=min(1,.98/max(peak,1e-12));x*=common
        rows=[];cpu0=time.process_time();wall=time.perf_counter()
        # Same source window and hop as Java; no file-end zero padding.
        for start in range(0,max(0,len(x)-42998+1),21168):
            pre=time.perf_counter();window=resample_poly(x[start:start+42998],160,441).astype(np.float32)[:15600];window,scale=classifier_range(window);pre_ms=(time.perf_counter()-pre)*1000
            t=time.perf_counter();scores=model.scores(window);ms=(time.perf_counter()-t)*1000
            row=dict(case=case,target_source=target,background_source=bg,source_snr_db=snr,start_seconds=start/44100,model_ms=ms,resample_ms=pre_ms,siren_score=float(scores[390]),car_horn_score=float(scores[302]),common_gain=common,resample_gain=scale)
            rows.append(row);windows.append(row)
        elapsed=time.perf_counter()-wall;kind='car_horn' if 'horn' in target else 'siren'
        case_record=dict(case=case,target_source=target,background_source=bg,source_snr_db=snr,windows=len(rows),cpu_one_core_pct=(time.process_time()-cpu0)/elapsed*100,wall_seconds=elapsed,rtf_unpaced=elapsed/(len(x)/44100),rss_bytes=process.memory_info().rss,siren_above_035=sum(r['siren_score']>=.35 for r in rows),horn_above_035=sum(r['car_horn_score']>=.35 for r in rows),target_score_max=max(r[kind+'_score'] for r in rows))
        cases.append(case_record)
    for name,rows in [('windows',windows),('cases',cases)]:
        with (out/(name+'.csv')).open('w',newline='',encoding='utf-8-sig')as f:w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
    times=np.array([r['model_ms']for r in windows]);summary=dict(cases=len(cases),independent_source_recordings=len(ids),artificial_mixture_conditions=36,windows=len(windows),model_load_warmup_seconds=load_seconds,model_ms={k:float(v)for k,v in zip(('mean','p50','p95','p99','max'),(times.mean(),*np.percentile(times,[50,95,99]),times.max()))},model_deadline_exceeded_480ms=int(sum(times>480)),rss_start=rss0,rss_end=process.memory_info().rss,threshold=.35,score_semantics='raw sigmoid; not calibrated probabilities',accuracy_metrics=None,reason='Source catalogue descriptions are not independently audited event labels. Counts above threshold are NOT detection rates or false-positive rates.',snr_scope='whole target-source recording versus separate background recording, including any source-inherent background',latency_scope='model/preprocessing only; unpaced CPU survey, not acoustic response or realtime pipeline',microphone_opened=False,physical_output_opened=False)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary))
if __name__=='__main__':main()
