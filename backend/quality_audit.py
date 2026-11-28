"""v0.4 targeted official-code/adapter parity and reference-bias experiment.

No output gain correction, model edits, alignment search in primary scores or listening.
Official Net.forward is used directly, not a reimplementation or the full dataset eval CLI.
"""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,csv,hashlib,json,time
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import psutil,soundfile as sf,torch
from scipy.signal import resample_poly
from model import ROOT,RATE,Extractor
from experiment import canonical
from validate import read_audio
from quality_metrics import compare,diagnostic_lag,si_sdr

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def rms(x):return float(np.sqrt(np.mean(x.astype(np.float64)**2)))
def write_csv(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
@torch.inference_mode()
def official_forward(model,audio):
    x=torch.from_numpy(np.ascontiguousarray(audio.T)).unsqueeze(0)
    return model.model({'mixture':x,'label_vector':model.label})['x'][0].T.contiguous().numpy()
def procedural(kind,seconds=2):
    t=np.arange(round(seconds*RATE))/RATE
    frequency=np.where((t%.8)<.4,770.,960.) if kind=='siren' else np.full(len(t),420.)
    phase=2*np.pi*np.cumsum(frequency)/RATE
    x=np.sin(phase)+.32*np.sin(2*phase)+.12*np.sin(3*phase)
    x*=np.minimum(1,t/.03)*np.minimum(1,(seconds-t)/.03)*.08
    return np.repeat(x.astype(np.float32)[:,None],2,axis=1)
def run(out,limit):
    if out.exists():raise FileExistsError('Preserve prior experiment; choose new output')
    out.mkdir(parents=True);torch.set_num_interop_threads(1)
    start=time.monotonic();proc=psutil.Process();sources=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']
    candidates=ROOT/'samples/quality-v04/manifest.json'
    extra=json.loads(candidates.read_text(encoding='utf-8'))['clips'] if candidates.exists() else []
    selected=[r for r in sources if r['id'] in ('japan_kyoto','japan_kyoto2','esc_siren') or r['category']=='car_horn'][:9]+extra
    # Categories vary between historical versions; explicit target labels cover other horn sources.
    selected += [r for r in sources if r not in selected and 'car_horn' in r.get('traffic_target_types_from_source',[])][:2]
    noise,_=read_audio(ROOT/'samples/esc50-rain.wav');noise=canonical(noise)
    models={target:Extractor(target,1,416) for target in ('siren','car_horn')};rows=[];parity=[];done=[]
    sw={str(p.relative_to(ROOT)).replace('\\','/'):digest(p) for p in [Path(__file__),ROOT/'backend/model.py',ROOT/'backend/quality_metrics.py',ROOT/'backend/validate.py']}
    save(out/'research-policy.json',dict(public_export_allowed=True,reason='Only matched licensed manifest inputs and generated controls; audio stays local, Git ignores media'))
    status=dict(complete=False,completed_sources=[],rows=0,started_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sw,checkpoint_sha256=json.loads((ROOT/'vendor/manifest.json').read_text(encoding='utf-8-sig'))['checkpoint_sha256'])
    inputs=[]
    for r in selected:
        path=ROOT/r['file']
        if digest(path)!=r['sha256']:raise ValueError('Source digest mismatch: '+r['id'])
        x,sr=read_audio(path);x=canonical(x);target=r.get('target','car_horn' if 'horn' in r['id'] else 'siren')
        # Choose the fixed leading interval, no selection by model quality.
        inputs.append((r['id'],target,x[:RATE*3],dict(source_group=r['source_group'],license=r['license'],source_url=r['source_url'],sha256=r['sha256'],source_sample_rate=sr,source_channels=sf.info(path).channels,reference_scope=r.get('reference_scope','field recording component; not clean isolated target'),clean_reference=False)))
    for target in models:inputs.append(('procedural_'+target,target,procedural('siren' if target=='siren' else 'horn'),dict(source_group='procedural:'+target,license='project-generated mathematical control',source_url=None,sha256=None,source_sample_rate=RATE,source_channels=1,reference_scope='exact generated waveform control; not a real vehicle recording',clean_reference=True)))
    save(out/'sources.json',[dict(id=a,target=b,**d) for a,b,c,d in inputs])
    for ident,target,reference,metadata in inputs:
        if time.monotonic()-start>limit:raise TimeoutError('Quality audit wall-time bound')
        base=models[target];folder=out/ident;folder.mkdir();sf.write(folder/'original_reference.wav',reference,RATE,subtype='FLOAT')
        # Dedicated independent implementation path: official complete Net.forward vs streaming adapter.
        direct=official_forward(base,reference)
        for frames in (416,832,1664):
            adapted=base.fork(target,frames);t=time.perf_counter();y=adapted.audio(reference);elapsed=time.perf_counter()-t
            error=np.abs(y-direct);parity.append(dict(source=ident,target=target,frames=frames,max_abs_error=float(error.max()),rms_error=rms(y-direct),passed=bool(error.max()<1e-4),adapter_seconds=elapsed,comparison='official Net.forward vs App streaming predict adapter, identical raw float input',diagnostic_peak_lag_frames=diagnostic_lag(y,direct)))
        sf.write(folder/'official_forward.wav',direct,RATE,subtype='FLOAT');sf.write(folder/'app_stream.wav',y,RATE,subtype='FLOAT')
        for mode in ('original','mono'):
            clean=canonical(reference,mode);n=canonical(noise,mode);n=np.tile(n,(int(np.ceil(len(clean)/len(n))),1))[:len(clean)]
            # Nonzero SNR components only; same common scale for mixture and all references.
            for snr_db in (-10,-5,0,5,10,20):
                bg=n*(rms(clean)/max(rms(n),1e-12))*10**(-snr_db/20);mixture=clean+bg
                scale=min(1,.8/max(float(np.abs(mixture).max()),1e-12));r=(clean*scale).astype(np.float32);bg=(bg*scale).astype(np.float32);mixture=(mixture*scale).astype(np.float32)
                wall=time.perf_counter();cpu=time.process_time();rss0=proc.memory_info().rss
                output=base.audio(mixture);wall=time.perf_counter()-wall;cpu=time.process_time()-cpu
                row=dict(source=ident,target=target,mode=mode,snr_db=snr_db,seconds=len(r)/RATE,common_scale=scale,reference_scope=metadata['reference_scope'],clean_reference=metadata['clean_reference'],**compare(output,mixture,r,bg),
                         output_energy_ratio=float(np.sum(output.astype(np.float64)**2)/max(np.sum(r.astype(np.float64)**2),1e-20)),diagnostic_peak_lag_frames=diagnostic_lag(output,r),compute_rtf=wall/(len(r)/RATE),cpu_one_core_pct=cpu/wall*100,rss_start=rss0,rss_end=proc.memory_info().rss,acoustic_e2e_ms=None)
                rows.append(row)
                # All representative SNR endpoints and 0dB are retained for later human listening.
                if mode=='original' and snr_db in (-10,0,20):
                    case=folder/f'snr{snr_db:+03d}';case.mkdir()
                    for name,audio in [('reference',r),('added_background',bg),('mixture',mixture),('output',output)]:sf.write(case/(name+'.wav'),audio,RATE,subtype='FLOAT')
                    save(case/'metrics.json',row)
        done.append(ident);status.update(completed_sources=done,rows=len(rows));save(out/'status.json',status);write_csv(out/'metrics.csv',rows);write_csv(out/'parity.csv',parity)
        print('Completed',ident,'rows',len(rows),flush=True)
    # Evaluate one fixed waveform against deliberately polluted references. Model output unchanged.
    r=procedural('siren');n=noise[:len(r)]
    if len(n)<len(r):n=np.tile(n,(int(np.ceil(len(r)/len(n))),1))[:len(r)]
    n=n*rms(r)/rms(n);mix=(r+n*.1).astype(np.float32);y=models['siren'].audio(mix);bias=[]
    for contamination_db in (-40,-20,-10,0):
        contaminated=(r+n*10**(contamination_db/20)).astype(np.float32);a=si_sdr(mix,contaminated);b=si_sdr(y,contaminated)
        bias.append(dict(reference_contamination_db=contamination_db,si_sdr_input_db=a,si_sdr_output_db=b,si_sdri_db=b-a if a is not None and b is not None else None,reference='deliberately contaminated procedural control; same mixture and output in every row'))
    write_csv(out/'reference-bias.csv',bias)
    status.update(complete=True,all_official_adapter_parity_passed=all(x['passed'] for x in parity),finished_utc=datetime.now(timezone.utc).isoformat(),elapsed_seconds=time.monotonic()-start,source_unchanged=all(digest(ROOT/p)==v for p,v in sw.items()),physical_audio_opened=False,human_listening_performed=False)
    save(out/'status.json',status);print(json.dumps(status),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--max-seconds',type=int,default=1800);a=p.parse_args();run(a.output,a.max_seconds)
