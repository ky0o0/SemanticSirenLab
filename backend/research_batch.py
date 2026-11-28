"""Reproducible, bounded multi-target research. No recording, playback, training or fake labels."""
import os
os.environ.setdefault('KMP_BLOCKTIME','0');os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','2')
import argparse,csv,hashlib,json,math,platform,re,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import psutil
import soundfile as sf
import torch
from scipy.signal import fftconvolve,resample_poly
from model import ROOT,RATE,Extractor,ExtractionBank
from experiment import canonical,process_audio
from validate import read_audio
from study import sisdr,snr,fit_component_metrics
from classifier_client import ClassifierClient

def rms(x):return float(np.sqrt(np.mean(np.asarray(x,dtype=np.float64)**2)))
def digest(x):return hashlib.sha256(np.asarray(x,dtype='<f4').tobytes()).hexdigest()
def save_csv(path,rows):
    if not rows:return
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        keys=list(dict.fromkeys(k for row in rows for k in row));writer=csv.DictWriter(f,keys);writer.writeheader();writer.writerows(rows)

def plan():
    sirens=['japan_kyoto','japan_kyoto2','siren_uk_british','siren_us_manhattan']
    horns=['car_horn1','car_horn2','esc_car_horn_f2_1','esc_car_horn_f5_1']
    bells=['bicycle_bell','bell_inspector','bell_nikiforov','bell_panos']
    backgrounds=['rain','wind1','engine1','crowd','city','music_guitar'];cases=[]
    def add(family,components,bg,snr_db,**kwargs):
        cases.append(dict(family=family,components=[dict(clip_id=ident,type=typ) for ident,typ in components],backgrounds=bg,snr_db=snr_db,seconds=2.5,strategy='joint',channel_mode='original',simulated_source_rate=44100,input_gain=1,transform='none',**kwargs))
    for typ,sources in [('siren',sirens),('car_horn',horns),('bicycle_bell',bells)]:
        for ident in sources:
            for bg in backgrounds:
                for level in (-10,-5,0,5,10,20):add('snr',[(ident,typ)],[bg],level)
    for siren in sirens[:3]:
        for horn in (horns[0],horns[-1]):
            for bg in ('rain','music_guitar'):
                for level in (-5,5,20):
                    components=[(siren,'siren'),(horn,'car_horn')]
                    if level==5:components.append((bells[0],'bicycle_bell'))
                    for strategy in ('joint','independent'):
                        add('multi_target',components,[bg,'wind1'] if level==-5 else [bg],level)
                        cases[-1]['strategy']=strategy
    transform_sources=[(sirens[0],'siren'),(sirens[2],'siren'),(horns[0],'car_horn'),(horns[-1],'car_horn'),(bells[0],'bicycle_bell'),(bells[1],'bicycle_bell')]
    for source in transform_sources:
        for transform in ('time_warp','reverb_0.2','reverb_0.6','attenuation_0.25'):
            for level in (-5,5,20):
                add('simulated_acoustics',[source],['music_guitar'],level);cases[-1]['transform']=transform
    for ident,typ in [(s,'siren') for s in sirens[:3]]+[(h,'car_horn') for h in horns[:2]]+[(b,'bicycle_bell') for b in bells[:3]]:
        for duration in (.1,.3,1.0):
            for onset in (.2,.7):add('short_event',[(ident,typ)],['rain'],5,event_seconds=duration,event_onset_seconds=onset)
    for source in ((sirens[0],'siren'),(horns[0],'car_horn'),(bells[1],'bicycle_bell')):
        for rate in (16000,22050,44100,48000,96000):
            for mode in ('original','mono','left'):
                add('input_compatibility',[source],['engine1'],0);cases[-1].update(simulated_source_rate=rate,channel_mode=mode)
        for gain in (.125,.25,.5,2):
            for level in (-5,5,20):add('input_level',[source],['wind1'],level);cases[-1]['input_gain']=gain
    for typ in ('siren','car_horn','bicycle_bell'):
        for bg in ('rain','music_guitar'):
            for level in (-10,0,10,20):add('synthetic_probe',[('synthetic:'+typ,typ)],[bg],level)
    signatures=set();unique=[]
    for case in cases:
        raw=json.dumps({k:v for k,v in case.items() if k!='family'},sort_keys=True,separators=(',',':'));signature=hashlib.sha256(raw.encode()).hexdigest()
        if signature in signatures:continue
        signatures.add(signature);case['case_id']=f'C{len(unique)+1:04d}-{signature[:10]}';case['seed']=20261128+len(unique);unique.append(case)
    return dict(schema_version=1,name='Traffic warning research matrix',seed=20261128,cases=unique,
                note='Conditions are not independent recordings. Author/ESC primary classes are not clean-target certification; classifier rates require verified labels.')

class Sources:
    def __init__(self):
        self.manifest=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))
        self.clips={r['id']:r for r in self.manifest['clips']};self.cache={}
        self.groups={}
        for row in self.clips.values():
            group=row.get('source_group',row['id'])
            if group not in self.groups:self.groups[group]='parameter_selection' if int(hashlib.sha256(group.encode()).hexdigest()[:8],16)%2==0 else 'held_out'
    def get(self,ident):
        if ident.startswith('synthetic:'):return self.synthetic(ident.split(':')[1])
        if ident not in self.cache:
            row=self.clips[ident];file=ROOT/row['file']
            if hashlib.sha256(file.read_bytes()).hexdigest()!=row['sha256']:raise RuntimeError('Source hash mismatch: '+ident)
            audio,_=read_audio(file);self.cache[ident]=canonical(audio)
        return self.cache[ident]
    def synthetic(self,typ):
        t=np.arange(RATE*3,dtype=np.float64)/RATE
        if typ=='siren':phase=2*np.pi*np.cumsum(np.where((t%.8)<.4,770,960))/RATE;x=np.sin(phase)*.1
        elif typ=='car_horn':x=(np.sin(2*np.pi*400*t)+.6*np.sin(2*np.pi*500*t)+.2*np.sin(2*np.pi*800*t))*.07
        else:
            x=np.zeros_like(t)
            for onset in (.05,1.1):
                age=t-onset;active=age>=0;x+=active*np.exp(-np.maximum(age,0)*5)*(np.sin(2*np.pi*2100*age)+.35*np.sin(2*np.pi*3540*age))*.1
        return np.stack([x,x],axis=1).astype(np.float32)
    def crop(self,ident,frames):
        x=self.get(ident)
        if len(x)<=frames:return np.pad(x,((0,max(0,frames-len(x))),(0,0))).astype(np.float32),0
        # Source-energy selection is independent of model output, but still biases selection.
        starts=list(range(0,len(x)-frames+1,max(1,RATE//4)));start=max(starts,key=lambda s:float(np.mean(x[s:s+frames]**2)))
        return x[start:start+frames].copy(),start/RATE
    def provenance(self,ids):
        rows=[];partitions=set()
        for ident in ids:
            if ident.startswith('synthetic:'):
                rows.append(dict(id=ident,kind='procedural synthetic probe; not real vehicle/bell recording',source_group=ident));continue
            row=self.clips[ident];group=row.get('source_group',ident);split=self.groups[group];partitions.add(split)
            rows.append({k:row.get(k) for k in ('id','file','sha256','source_url','license','license_url','source_group','country_from_source','recording_type','training_overlap')}|dict(source_partition=split))
        return rows,next(iter(partitions)) if len(partitions)==1 else 'cross_partition_exploratory'

def construct(case,sources):
    n=int(round(case['seconds']*RATE));rng=np.random.default_rng(case['seed']);components=[];wanted=[];offsets={}
    for component in case['components']:
        ident=component['clip_id'];duration=case.get('event_seconds',case['seconds']);raw,start=sources.crop(ident,max(1,int(round(duration*RATE))));offsets[ident]=start
        raw=raw/max(rms(raw),1e-12)*.055
        fade=min(len(raw)//2,int(.005*RATE))
        if 'event_seconds'in case and fade:raw[:fade]*=np.linspace(0,1,fade)[:,None];raw[-fade:]*=np.linspace(1,0,fade)[:,None]
        signal=np.zeros((n,2),np.float32);onset=int(round(case.get('event_onset_seconds',0)*RATE));valid=min(len(raw),n-onset);signal[onset:onset+valid]=raw[:valid]
        transform=case['transform']
        if transform=='time_warp':
            positions=np.cumsum(np.linspace(.94,1.06,n))-1;signal=np.stack([np.interp(positions,np.arange(n),signal[:,ch],left=0,right=0) for ch in range(2)],axis=1).astype(np.float32)
        elif transform.startswith('reverb_'):
            decay=float(transform.split('_')[1]);t=np.arange(max(1,int(decay*RATE)))/RATE;impulse=rng.normal(0,1,len(t))*np.exp(-6.907755*t/decay);impulse[0]+=10;impulse/=np.sqrt(np.sum(impulse**2))
            signal=np.stack([fftconvolve(signal[:,ch],impulse)[:n] for ch in range(2)],axis=1).astype(np.float32)
        elif transform=='attenuation_0.25':signal*=.25
        components.append(signal)
        if component['type'] in ('siren','car_horn'):wanted.append(signal)
    foreground=np.sum(components,axis=0);reference=np.sum(wanted,axis=0) if wanted else None
    noises=[]
    for ident in case['backgrounds']:
        raw,_=sources.crop(ident,n);noises.append(raw/max(rms(raw),1e-12))
    noise=np.sum(noises,axis=0)
    active=np.any(np.abs(foreground)>1e-8,axis=1);reference_rms=rms(foreground[active]) if 'event_seconds'in case and active.any() else rms(foreground)
    if case['transform']=='attenuation_0.25':reference_rms*=4
    noise=noise/max(rms(noise),1e-12)*reference_rms*10**(-case['snr_db']/20)
    gain=case['input_gain'];mixture=(foreground+noise)*gain;scale=min(1,.95/max(float(np.max(np.abs(mixture))),1e-12))
    mixture=(mixture*scale).astype(np.float32);noise=(noise*gain*scale).astype(np.float32)
    if reference is not None:reference=(reference*gain*scale).astype(np.float32)
    foreground=(foreground*gain*scale).astype(np.float32)
    # Source format experiments explicitly resample the mixture and its aligned reference.
    mode=case['channel_mode'];rate=case['simulated_source_rate']
    def convert(value):
        if value is None:return None
        value=canonical(value,mode)
        if rate!=RATE:
            g=math.gcd(rate,RATE);value=resample_poly(resample_poly(value,rate//g,RATE//g),RATE//g,rate//g).astype(np.float32)
        return value[:n]
    mixture,reference,noise,foreground=map(convert,(mixture,reference,noise,foreground))
    scope='pre-attenuation foreground' if case['transform']=='attenuation_0.25' else ('active interval' if 'event_seconds'in case else 'whole scene')
    return mixture,reference,noise,dict(source_crop_start_seconds=offsets,safety_scale=scale,input_gain_effective=gain*scale,snr_scope=scope,actual_scene_component_snr_db=20*np.log10(max(rms(foreground),1e-12)/max(rms(noise),1e-12)),simulated_acoustics=case['transform']!='none',not_true_binaural=True)

def validate_cases(cases,sources):
    identifiers=set()
    for case in cases:
        ident=case.get('case_id','')
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',ident) or ident in identifiers:raise ValueError('Invalid or repeated case_id')
        identifiers.add(ident)
        if not .05<=case['seconds']<=10 or not -20<=case['snr_db']<=30 or not .01<=case['input_gain']<=4:raise ValueError('Case duration/SNR/gain outside resource bounds')
        if case['channel_mode'] not in ('original','mono','left') or case['simulated_source_rate'] not in (16000,22050,44100,48000,96000):raise ValueError('Unsupported input representation')
        if case['strategy'] not in ('joint','independent') or case['transform'] not in ('none','time_warp','reverb_0.2','reverb_0.6','attenuation_0.25'):raise ValueError('Unsupported strategy or simulation')
        if not 1<=len(case['components'])<=3 or not 1<=len(case['backgrounds'])<=3:raise ValueError('Select 1..3 target/background sources')
        for component in case['components']:
            if component['type'] not in ('siren','car_horn','bicycle_bell'):raise ValueError('Unsupported traffic target')
        for source in [c['clip_id'] for c in case['components']]+case['backgrounds']:
            if source not in sources.clips and source not in ('synthetic:siren','synthetic:car_horn','synthetic:bicycle_bell'):raise ValueError('Source not in licensed manifest: '+source)
        if 'event_seconds'in case and not (0<case['event_seconds']<=case['seconds'] and 0<=case['event_onset_seconds']<=case['seconds']-case['event_seconds']):raise ValueError('Event interval outside scene')
        if not isinstance(case['seed'],int) or not 0<=case['seed']<2**32:raise ValueError('Invalid deterministic seed')

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path);p.add_argument('--output',type=Path);p.add_argument('--write-plan',type=Path);p.add_argument('--smoke',action='store_true');p.add_argument('--limit',type=int);p.add_argument('--max-seconds',type=int,default=3600);args=p.parse_args()
    config=json.loads(args.config.read_text(encoding='utf-8')) if args.config else plan()
    if config.get('schema_version')!=1 or not isinstance(config.get('cases'),list):raise ValueError('Unsupported experiment configuration')
    if args.write_plan:args.write_plan.write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8');print('Planned unique conditions:',len(config['cases']));return
    if not args.output:p.error('--output NEW_DIRECTORY is required')
    out=args.output
    if out.exists() and any(out.iterdir()):raise FileExistsError('Refusing to overwrite existing experiments')
    cases=config['cases']
    if args.smoke:
        selected={}
        for case in cases:selected.setdefault(case['family'],case)
        cases=list(selected.values())+[next(c for c in cases if c['strategy']=='independent'),next(c for c in cases if c['components'][0]['type']=='bicycle_bell')]
    if args.limit:cases=cases[:args.limit]
    if not 1<=len(cases)<=1500 or not 30<=args.max_seconds<=7200:raise ValueError('Batch resource/time limit exceeded')
    sources=Sources();validate_cases(cases,sources)
    out.mkdir(parents=True);(out/'configuration.json').write_text(json.dumps(config|dict(executed_case_ids=[c['case_id'] for c in cases],partition_policy='Fixed sha256(source_group) parity across all targets/backgrounds; cross-partition mixtures are exploratory only'),indent=2),encoding='utf-8')
    torch.set_num_interop_threads(1);base=Extractor(threads=2,block_frames=832);banks={};rows=[];all_classifier=[];started=time.perf_counter();identities={}
    code_files=[ROOT/'backend'/name for name in ('model.py','experiment.py','study.py','classifier_client.py','yamnet_backend.py','research_batch.py','preprocessing.py')]
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in code_files}
    git=subprocess.run(['git','-C',str(ROOT),'rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip()
    status=dict(kind='bounded offline multi-target research; no physical audio',started_utc=datetime.now(timezone.utc).isoformat(),planned=len(cases),completed=0,git_commit=git,source_hashes=hashes,checkpoint_sha256=json.loads((ROOT/'vendor/manifest.json').read_text())['checkpoint_sha256'],host=platform.platform(),cpu=platform.processor(),physical_audio_opened=False)
    def progress():
        temporary=out/'suite-status.new';temporary.write_text(json.dumps(status,indent=2),encoding='utf-8');temporary.replace(out/'suite-status.json')
    progress()
    try:
        with ClassifierClient() as classifier:
            for index,case in enumerate(cases):
                if time.perf_counter()-started>args.max_seconds:raise TimeoutError('Configured total experiment budget reached')
                if not .05<=case['seconds']<=10 or not -20<=case['snr_db']<=30:raise ValueError('Invalid case duration/SNR')
                audio,reference,noise,construction=construct(case,sources);folder=out/'cases'/case['case_id'];folder.mkdir(parents=True)
                ids=[c['clip_id'] for c in case['components']]+case['backgrounds'];provenance,split=sources.provenance(ids)
                targets=tuple(sorted({c['type'] for c in case['components'] if c['type'] in ('siren','car_horn')}));keep_audio=index%32==0
                identity=hashlib.sha256(json.dumps([digest(audio),digest(reference) if reference is not None else None,targets,case['strategy']]).encode()).hexdigest()
                same_input=identities.get(identity);identities.setdefault(identity,case['case_id'])
                details=dict(case_id=case['case_id'],family=case['family'],snr_db=case['snr_db'],targets=list(targets),requested_target_types=sorted({c['type'] for c in case['components']}),extraction_strategy=case['strategy'],source_partition=split,
                             input_mode=case['channel_mode'],source_sample_rate=case['simulated_source_rate'],artificial_additive_mixture=True,synthetic_probe=case['family']=='synthetic_probe',reference_scope='known source recording component including original ambience; synthetic probes separately identified',clean_siren_si_sdr=None,
                             input_samples_sha256=digest(audio),inference_input_identity=identity,same_input_invariance_control_of=same_input,source_provenance=provenance,software_source_hashes=hashes,git_commit=git,random_seed=case['seed'],audio_files_saved=keep_audio,**construction)
                output=None
                if targets:
                    key=(targets,case['strategy'])
                    if key not in banks:banks[key]=ExtractionBank(targets,case['strategy'],block_frames=832,base=base)
                    output,stats=process_audio(banks[key],audio,folder,save_audio=keep_audio,details=details)
                    valid=rms(output)>1e-10 and rms(reference)>1e-10
                    before=sisdr(audio,reference);after=sisdr(output,reference) if valid else None
                    stats.update(component_reference_si_sdr_input_db=before,component_reference_si_sdr_output_db=after,component_reference_si_sdr_improvement_db=after-before if after is not None else None,
                                 component_reference_snr_improvement_db=snr(output,reference)-snr(audio,reference),**fit_component_metrics(output,reference,audio-reference))
                    stats['component_reference_si_sdr_improvement_db']=after-before if after is not None else None
                    stats.update(output_numerically_silent=not valid,si_sdr_undefined_reason=None if valid else 'Zero or numerically negligible prediction/reference; SI-SDR not assigned a fake zero',output_to_reference_rms_db=20*math.log10((rms(output)+1e-12)/(rms(reference)+1e-12)))
                    if case['family']=='synthetic_probe':stats.update(clean_synthetic_probe_si_sdr_db=after,clean_synthetic_probe_si_sdr_improvement_db=after-before if after is not None else None)
                    if keep_audio:sf.write(folder/'source_component.wav',reference,RATE,subtype='FLOAT');sf.write(folder/'added_background.wav',audio-reference,RATE,subtype='FLOAT')
                else:
                    stats=dict(kind='bicycle bell classification only; no separated audio',has_extraction_output=False,mean_ms=None,p50_ms=None,p95_ms=None,p99_ms=None,max_ms=None,rtf=None,deadline_misses=None,**details)
                    if keep_audio:sf.write(folder/'input.wav',audio,RATE,subtype='FLOAT')
                predictions=classifier.audio(audio);times=[r['model_ms'] for r in predictions]
                for row in predictions:all_classifier.append(dict(case_id=case['case_id'],**row))
                save_csv(folder/'predictions.csv',predictions)
                stats.update(classifier_mean_ms=float(np.mean(times)),classifier_max_ms=max(times),classifier_context_seconds=.975,classifier_hop_seconds=.48,classifier_peak_rss=max(r['rss_bytes'] for r in predictions),
                             classifier_max_scores={name:max(r[name+'_score'] for r in predictions) for name in ('siren','car_horn','bicycle_bell')},
                             classifier_precision=None,classifier_recall=None,classifier_f1=None,classifier_false_positive_rate=None,score_note='Uncalibrated classifier scores, not probabilities; verified semantic labels and held-out threshold not supplied',acoustic_e2e_ms=None)
                if output is not None and 'event_seconds'in case:
                    # Energy proxy only: residual background can satisfy it; no classifier claim.
                    hop=441;energy=np.array([rms(output[s:s+hop]) for s in range(0,len(output),hop)]);threshold=max(rms(reference)*.1,1e-5);active=np.flatnonzero(energy>=threshold)
                    onset=case['event_onset_seconds'];offset=onset+case['event_seconds'];after=np.flatnonzero((np.arange(len(energy))*.01>=onset)&(energy>=threshold))
                    stats.update(energy_proxy_threshold=threshold,energy_proxy_first_after_onset_ms=float((after[0]*.01-onset)*1000) if len(after) else None,
                                 energy_proxy_tail_after_offset_ms=float(max(0,(active[-1]+1)*.01-offset)*1000) if len(active) else None,energy_proxy_is_verified_target_response=False)
                (folder/'summary.json').write_text(json.dumps(stats,indent=2),encoding='utf-8');(folder/'configuration.json').write_text(json.dumps(case,indent=2),encoding='utf-8')
                row={k:v for k,v in stats.items() if not isinstance(v,(dict,list))};row['targets']=','.join(targets);row['requested_target_types']=','.join(details['requested_target_types'])
                for name,value in stats['classifier_max_scores'].items():row[name+'_max_score']=value
                rows.append(row);status.update(completed=len(rows),unique_actual_input_conditions=len(identities),last_case=case['case_id'],elapsed_seconds=time.perf_counter()-started);progress()
                if index%10==0:save_csv(out/'results.csv',rows);print(json.dumps(dict(completed=len(rows),total=len(cases),last_case=case['case_id'])),flush=True)
        changed=[f.name for f in code_files if hashlib.sha256(f.read_bytes()).hexdigest()!=hashes[f.name]]
        status.update(complete=not changed,source_unchanged_during_run=not changed,changed_sources=changed,finished_utc=datetime.now(timezone.utc).isoformat())
        save_csv(out/'results.csv',rows);save_csv(out/'classifier-windows.csv',all_classifier);progress()
        if changed:raise RuntimeError('Inference source changed during batch; results retained but not frozen-version evidence')
        print(json.dumps(dict(completed=len(rows),unique_conditions=len({r['case_id'] for r in rows}),families=sorted({r['family'] for r in rows}),output=str(out))),flush=True)
    except Exception as error:
        status.update(complete=False,error=str(error),failed_utc=datetime.now(timezone.utc).isoformat());progress();save_csv(out/'results.csv',rows);raise
if __name__=='__main__':main()
