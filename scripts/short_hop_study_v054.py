"""Frozen, resumable offline hop study. No audio device APIs, labels or accuracy claims."""
import argparse, csv, hashlib, io, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
os.environ['CUDA_VISIBLE_DEVICES']='-1'
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):
    temp=path.with_suffix(path.suffix+'.partial');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');temp.replace(path)
def hashes():
    names=['scripts/short_hop_study_v054.py','backend/litert_yamnet.py','backend/preprocessing.py','backend/litert_detection_worker.py','samples/esc-targets-v053/manifest.json','vendor/yamnet-manifest.json','vendor/litert-runtime-manifest.json','requirements-litert-lock.txt','.runtime/models/yamnet-h5-float.json']
    return {name:sha(ROOT/name) for name in names}
def select(clips,category,count):
    selected=[];groups=set()
    for row in sorted((r for r in clips if r['category']==category and not r['previously_used_source_group']),key=lambda r:r['sha256']):
        if row['source_group'] in groups:continue
        if not row['available'] or row['sample_rate']!=44100 or row['channels']!=1 or sha(ROOT/row['file'])!=row['sha256']:raise ValueError('Unexpected source bytes or format')
        selected.append(row);groups.add(row['source_group'])
        if len(selected)==count:return selected
    raise ValueError('Not enough independent source-ID groups')
def prepare(out):
    if out.exists():raise FileExistsError('Preserve existing study; run/resume instead')
    clips=read(ROOT/'samples/esc-targets-v053/manifest.json')['clips']
    targets=select(clips,'car_horn',5);backgrounds=[select(clips,c,1)[0] for c in ('engine','wind','rain')]
    cases=[dict(case_id=f'bg{j}',target_index=None,background_index=j,excerpt_ms=None,component_snr_db=None) for j in range(3)]
    for i in range(5):
        for j in range(3):
            for ms in (120,240,480,960):
                for db in (-5,5,15):cases.append(dict(case_id=f'h{i}-b{j}-d{ms}-s{db}',target_index=i,background_index=j,excerpt_ms=ms,component_snr_db=db))
    out.mkdir(parents=True);(out/'checkpoints').mkdir()
    write(out/'sources.json',dict(targets=targets,backgrounds=backgrounds));write(out/'cases.json',cases)
    write(out/'protocol.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),purpose='Short car-horn recording excerpts: context update/confirmation/budget tradeoff; no classification accuracy',
        cases=len(cases),source_groups=8,source_selection='5 horn groups and one each engine/wind/rain, previously unused at v053 corpus expansion; smallest SHA256 per distinct group, before this study scores',
        excerpt_selection='Centered on highest240ms RMS region, selected without AI;5ms sin-squared fades. Artificial excerpt duration, not human-verified horn event duration',
        mixture='6s artificial mono recording mixture; background5s repeated, excerpt inserted at3s; component RMS SNR computed over insertion region after fades; target recording may contain noise',
        component_snr_db=[-5,5,15],excerpt_ms=[120,240,480,960],input_rate=44100,input_frames=264600,scheduled_insertion_frame=132300,
        preprocessing='Production-compatible common min(1,0.98/peak), duplicate mono to stereo (not binaural), soundfile WAV PCM16 roundtrip, stereo mean,42998 context; per-window resample_poly160/441 to15600 then classifier_range',
        score_cache='Infer120ms5292frame grid once, retain full521 local checkpoints;240/480ms are exact index subsets2/4 with same975ms context; only full observed windows, no tail padding',
        replay='Actual Java WarningState; thresholds0.35,confirm1/2,hold1.5s,cooldown8s,ratio0.5,restore2s. Default App config is unchanged',
        timing='Offline model/preprocess measured calls; subset sums/6s are nominal budget estimates, not paced full-App RTF or acoustic latency; before-insertion activation and no activation retained without correctness labels',
        metrics_excluded=['accuracy','false_positive_rate','miss_rate','semantic_SNR','SI-SDR','human_listening','acoustic_response'],physical_audio_opened=False,
        expected_contexts=42*len(cases),hashes=hashes()))
    write(out/'research-policy.json',dict(public_export_allowed=True,reason='Explicit source hashes/licenses and artificial file-only construction; no private microphone input'))
    write(out/'status.json',dict(complete=False,prepared_only=True,completed_cases=0));print('Prepared183 cases /8 source groups /7686 cached contexts; no model loaded')

def waveform(case,sources,np,sf):
    def load(row):
        samples,rate=sf.read(ROOT/row['file'],dtype='float32');assert rate==44100 and samples.ndim==1
        return samples
    bg=load(sources['backgrounds'][case['background_index']]);mix=np.resize(bg,264600).astype(np.float32);detail={}
    if case['target_index'] is not None:
        target=load(sources['targets'][case['target_index']]);width=10584
        energy=np.concatenate(([0.],np.cumsum(target.astype(np.float64)**2)));center=int(np.argmax(energy[width:]-energy[:-width]))+width//2
        length=case['excerpt_ms']*44100//1000;start=max(0,min(len(target)-length,center-length//2));excerpt=target[start:start+length].copy()
        fade=min(220,length//2);edge=np.sin(np.linspace(0,np.pi/2,fade))**2;excerpt[:fade]*=edge;excerpt[-fade:]*=edge[::-1]
        rms=lambda x:float(np.sqrt(np.mean(x.astype(np.float64)**2)))
        a,b=rms(excerpt),rms(mix[132300:132300+length])
        if min(a,b)<1e-8:raise ValueError('Zero-energy component; do not invent an SNR')
        gain=b*10**(case['component_snr_db']/20)/a;added=excerpt*gain;mix[132300:132300+length]+=added
        detail=dict(target_excerpt_start_frame=start,excerpt_frames=length,excerpt_gain=gain,measured_prequantization_component_snr_db=20*float(np.log10(rms(added)/b)))
    common=min(1.,.98/max(float(np.max(np.abs(mix))),1e-12));mix*=common
    buffer=io.BytesIO();sf.write(buffer,np.column_stack((mix,mix)),44100,format='WAV',subtype='PCM_16');wav=buffer.getvalue();buffer.seek(0);pcm,rate=sf.read(buffer,dtype='float32',always_2d=True)
    assert pcm.shape==(264600,2) and rate==44100 and np.array_equal(pcm[:,0],pcm[:,1])
    return pcm.mean(axis=1,dtype=np.float32),dict(**detail,common_gain=common,wav_sha256=hashlib.sha256(wav).hexdigest())

def run(out,lease,limit):
    protocol=read(out/'protocol.json')
    if protocol['hashes']!=hashes():raise RuntimeError('Frozen source/dependency changed; preserve study and prepare a new version')
    cases=read(out/'cases.json');sources=read(out/'sources.json');protocol_sha=sha(out/'protocol.json')
    for row in sources['targets']+sources['backgrounds']:
        if sha(ROOT/row['file'])!=row['sha256']:raise RuntimeError('Source recording changed')
    if (out/'summary.json').exists() and read(out/'summary.json').get('complete'):print('Existing complete study retained; no repeated inference');return
    import numpy as np,soundfile as sf,psutil
    from scipy.signal import resample_poly
    sys.path.insert(0,str(ROOT/'backend'));from preprocessing import classifier_range
    completed=[];pending=[]
    for case in cases:
        checkpoint=out/'checkpoints'/(case['case_id']+'.npz')
        if checkpoint.exists():
            with np.load(checkpoint,allow_pickle=False) as saved:
                if str(saved['protocol_sha256'])!=protocol_sha:raise RuntimeError('Checkpoint protocol mismatch')
            completed.append(case)
        else:pending.append(case)
    model=None;process=psutil.Process();start=time.monotonic();new=0
    if pending:
        from litert_yamnet import FloatYamnet
        model=FloatYamnet()
        if 'tensorflow' in sys.modules:raise RuntimeError('Unexpected TensorFlow in isolated runtime')
        for _ in range(5):model.scores(np.zeros(15600,np.float32))
    for case in pending:
        lease('renew')
        if time.monotonic()-start>600 or limit is not None and new>=limit:break
        cpu=process.cpu_times();cpu_before=cpu.user+cpu.system;wall=time.perf_counter();mono,detail=waveform(case,sources,np,sf)
        frames=np.arange(42998,264601,5292,dtype=np.int64);scores=np.empty((len(frames),521),np.float32);inference=np.empty(len(frames));pre=np.empty(len(frames));input_sha=[];scales=[]
        for i,end in enumerate(frames):
            before=time.perf_counter();vector=resample_poly(mono[end-42998:end],160,441).astype(np.float32,copy=False)[:15600];vector,scale=classifier_range(vector);pre[i]=(time.perf_counter()-before)*1000
            input_sha.append(hashlib.sha256(vector.tobytes()).hexdigest());scales.append(scale);before=time.perf_counter();scores[i]=model.scores(vector);inference[i]=(time.perf_counter()-before)*1000
        elapsed=time.perf_counter()-wall;cpu=process.cpu_times();cpu_seconds=cpu.user+cpu.system-cpu_before
        detail.update(case_wall_seconds=elapsed,cpu_seconds=cpu_seconds,cpu_one_core_pct=cpu_seconds/elapsed*100,rss_bytes=process.memory_info().rss)
        checkpoint=out/'checkpoints'/(case['case_id']+'.npz');partial=checkpoint.with_suffix('.npz.partial')
        lease('assert')
        with partial.open('wb') as f:np.savez_compressed(f,protocol_sha256=np.array(protocol_sha),frames=frames,scores=scores,model_ms=inference,resample_ms=pre,input_sha256=np.array(input_sha),range_scale=np.array(scales),metadata_json=np.array(json.dumps(detail)))
        partial.replace(checkpoint);completed.append(case);new+=1;write(out/'status.json',dict(complete=False,completed_cases=len(completed),total_cases=len(cases),physical_audio_opened=False))
    if len(completed)!=len(cases):print(f'Checkpointed {len(completed)}/{len(cases)}; resume only missing cases');return
    lease('assert');models=[];preprocessing=[];resources=[]
    with (out/'windows.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f);writer.writerow(['case_id','window_index','input_end_frame','siren_score','horn_score','model_ms','resample_ms','input_vector_sha256'])
        for case in cases:
            with np.load(out/'checkpoints'/(case['case_id']+'.npz'),allow_pickle=False) as saved:
                resources.append(dict(case_id=case['case_id'],**json.loads(str(saved['metadata_json']))));models.extend(saved['model_ms']);preprocessing.extend(saved['resample_ms'])
                for i,end in enumerate(saved['frames']):writer.writerow([case['case_id'],i,int(end),float(saved['scores'][i,390]),float(saved['scores'][i,302]),float(saved['model_ms'][i]),float(saved['resample_ms'][i]),str(saved['input_sha256'][i])])
    def stats(values):
        values=np.asarray(values,np.float64);return dict(zip(('mean','p50','p95','p99','max'),map(float,[values.mean(),*np.percentile(values,[50,95,99]),values.max()])))
    write(out/'case-resources.json',resources);write(out/'summary.json',dict(complete=True,cases=len(cases),source_groups=8,contexts=len(models),model_ms=stats(models),resample_ms=stats(preprocessing),physical_audio_opened=False,labels_reviewed=False,accuracy_measured=False,default_config_changed=False,scope='Cached original Float LiteRT scores; hop/confirmation evaluation must use real Java WarningState, not labels'))
    write(out/'status.json',dict(complete=True,completed_cases=len(cases),physical_audio_opened=False));print(f'Completed {len(cases)} artificial cases /{len(models)} cached contexts; no accuracy labels')

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--out',type=Path,default=ROOT/'experiments/short-hop-v054');p.add_argument('--lease-owner',default='');p.add_argument('--lease-token',default='');p.add_argument('--limit',type=int);args=p.parse_args()
    from development_guard import operate
    owner=args.lease_owner or f'short-hop-v054-{os.getpid()}';token=args.lease_token;acquired=False
    if not token:
        result=operate(ROOT,'acquire',owner)
        if not result.get('ok'):raise RuntimeError('Another developer or project workload holds the lease; no concurrent work')
        token=result['token'];acquired=True
    def lease(action):
        if not operate(ROOT,action,owner,token).get('ok'):raise RuntimeError('Development lease lost; experiment stopped')
    try:
        lease('assert')
        if args.action=='prepare':prepare(args.out)
        else:run(args.out,lease,args.limit)
    finally:
        if acquired:operate(ROOT,'release',owner,token)
if __name__=='__main__':main()
