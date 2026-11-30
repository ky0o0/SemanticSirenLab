"""E119: descriptive causal-context study, not semantic/event accuracy.

Uses only24 E118 original training-split recordings. No device APIs, new audio
downloads, threshold fitting, training, or validation/test/holdout access.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/data/new-domain-e119'
LOCAL=ROOT/'.runtime/new-domain-e119'
PROTOCOL=ROOT/'research/protocols/new-domain-e119.json'
SOURCES=ROOT/'research/data/dataset-audit-e118/sources.json'
ENDS=tuple(46800+i*23040 for i in range(19))


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.partial')
    with tmp.open('w',encoding='utf-8',newline='\n') as f:json.dump(value,f,indent=2,ensure_ascii=False);f.write('\n')
    for attempt in range(5):
        try:tmp.replace(p);return
        except PermissionError:
            if attempt==4:raise
            time.sleep(.05)


def fingerprints():
    scripts=['scripts/study_new_domain_e119.py','scripts/efficientat_study.py','backend/yamnet_backend.py']
    result={n:sha(ROOT/n) for n in scripts}
    # JSON serialization may differ across Git/Windows; pin semantic contents
    # with this explicitly preregistered canonical JSON hash, not arbitrary text.
    for n in ['config/efficientat-research.json','vendor/yamnet-manifest.json','research/data/dataset-audit-e118/sources.json']:
        result[n+'#canonical-json']=hashlib.sha256(json.dumps(read(ROOT/n),sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
    return result


def contexts(audio,check_range=True):
    """Crop original48k samples FIRST; polyphase zero-boundary resampling after.

    No full-recording resampling/filtering that can leak future source samples
    across a selected input endpoint. No data-dependent normalization.
    """
    import numpy as np
    from scipy.signal import resample_poly
    if audio.dtype!=np.float32 or audio.shape!=(480000,) or not np.isfinite(audio).all():raise ValueError('Expected original10s mono float32 at48kHz')
    short16=[];short32=[];long32=[]
    for i,end in enumerate(ENDS):
        block=audio[end-46800:end]
        short16.append(resample_poly(block,1,3).astype(np.float32))
        short32.append(resample_poly(block,2,3).astype(np.float32))
        if i>=8:long32.append(resample_poly(audio[end-231120:end],2,3).astype(np.float32))
    result={'short16':np.stack(short16),'short32':np.stack(short32),'long32':np.stack(long32)}
    if result['short16'].shape!=(19,15600) or result['short32'].shape!=(19,31200) or result['long32'].shape!=(11,154080):raise ValueError('Context shape mismatch')
    if any(not np.isfinite(v).all() or (check_range and float(np.abs(v).max())>1.00001) for v in result.values()):
        raise ValueError('Out-of-range resampling requires a transparent new protocol; do not clip/drop/normalize by model')
    return result


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve preregistration')
    import numpy as np
    import scipy
    import soundfile as sf
    sources=read(SOURCES)
    assert len(sources)==24 and len({s['source_group'] for s in sources})==24 and all(s['split']=='train' for s in sources)
    inputs={};maxima={k:0. for k in ['short16','short32','long32']}
    # Pure waveform preflight, before model loading and before final preparation.
    # One experiment-wide fixed gain protects all models without clipping or
    # changing the gain by source/class/condition. No held-out data is consulted.
    for s in sources:
        source=ROOT/s['file']
        if sha(source)!=s['sha256']:raise ValueError('Original E118 recording changed')
        wave,rate=sf.read(source,dtype='float32')
        if rate!=48000:raise ValueError('Original rate changed')
        signals=contexts(wave,check_range=False)
        for k,v in signals.items():maxima[k]=max(maxima[k],float(np.abs(v).max()))
    common_gain=min(1.,.999/max(maxima.values()))
    for s in sources:
        source=ROOT/s['file']
        if sha(source)!=s['sha256']:raise ValueError('Original E118 recording changed')
        wave,rate=sf.read(source,dtype='float32')
        if rate!=48000:raise ValueError('Original rate changed')
        signals={k:v*np.float32(common_gain) for k,v in contexts(wave,check_range=False).items()}
        if any(float(np.abs(v).max())>1.00001 for v in signals.values()):raise ValueError('Fixed shared gain did not satisfy range')
        path=LOCAL/'inputs-common-gain'/(s['clip_id']+'.npz');path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():raise FileExistsError('Preserve partial preparation; inspect before new protocol')
        with path.open('wb') as f:np.savez_compressed(f,**signals)
        inputs[s['clip_id']]=dict(input_archive_sha256=sha(path),source_sha256=s['sha256'],
            input_hashes={k:[hashlib.sha256(row.tobytes()).hexdigest() for row in array] for k,array in signals.items()})
    write(PROTOCOL,dict(purpose='New-domain descriptive score behavior and causal context duration; not accuracy/model replacement',
        data='Exactly24 E118 real10s clips,24 station/day groups, original train only. HN/AL/NB/CN/SL/LV retained as dominant metadata; no direct Siren/CarHorn ground-truth mapping.',
        models=['original_yamnet_keras','official_mn04_as'],default_backend_changed=False,
        short_context=dict(original_rate=48000,original_frames=46800,seconds=.975,hop_frames=23040,hop_seconds=.48,ends=list(ENDS),windows_per_clip=19),
        long_context=dict(original_frames=231120,seconds=4.815,first_short_window_index=8,windows_per_clip=11,
            control='At the same endpoint, EfficientAT sees continuous4.815s; compare saved YAMNet max and mean of nine preceding975ms patches whose union is exactly4.815s. Aggregation algorithms differ; not equal confidence or matched neural receptive field.'),
        waveform='Original PCM16→float32, crop48k source before per-context resample_poly1/3 or2/3. No future waveform samples; zero-extension only for resampling boundary. One fixed experiment-wide range-protection gain from waveform-only preflight of all24 original train sources, chosen before any model load/score. Same scalar all sources/models/contexts; no source-specific normalization, clipping or dropped clips. Canonical arrays input SHA checked in both isolated runtimes.',
        fixed_common_gain=common_gain,range_gain_formula='min(1,0.999/max_unity_peak_across_all_sources_and_conditions)',
        gain_limitation='Offline experiment-wide input gain, not online causal gain adaptation. Score behavior is conditional on this fixed digital gain, not source LAeq or physical SPL. No model-driven tuning.',
        range_preflight_maxima=maxima,
        metrics='Target score trajectories, fixed .10/.20 threshold crossings as descriptive behavior (not calibrated equal thresholds), clip maxima, paired score changes, per-call time/RSS and source batch CPU work. No threshold selection.',
        forbidden_metrics=['event detection rate','false positive/negative rate','semantic accuracy','acoustic warning latency','independent-recording count from windows','LAeq as ear calibration'],
        timing='Single CPU thread, separate sequential model processes, three extra zero warmups; model/frontend call time excludes canonical input IO and resampling. Initialization metadata only, n1 not cold-start ranking. Offline throughput, no realtime queue loss claims.',
        expected_calls=dict(yamnet_short=456,mn04_short=456,mn04_long=264,total=1176),
        no_future_input_test='Synthetic source mutation strictly after an endpoint must not change its cropped/resampled inputs.',
        checkpoint='Atomic per-model per-source local full521/527 arrays; resume incomplete sources only. Changed fingerprints refused, finished study never re-inferred.',
        source_license='Li et al.2026 URTSEDv1.0 CC BY-NC4.0, DOI10.5281/zenodo.23993609; audio/arrays remain local',
        preparation_environment=dict(numpy=np.__version__,scipy=scipy.__version__,soundfile=sf.__version__),
        hashes=fingerprints(),inputs=inputs,physical_audio_opened=False,training_performed=False))
    print('Prepared24 recordings:456 short endpoints plus264 aligned long endpoints, no AI inference')


def run(backend):
    protocol=read(PROTOCOL)
    if protocol['hashes']!=fingerprints():raise ValueError('Preregistered code/config/source fingerprints changed')
    import numpy as np
    import psutil
    sources=read(SOURCES);destination=LOCAL/backend;destination.mkdir(parents=True,exist_ok=True)
    pending=[s for s in sources if not (destination/(s['clip_id']+'.npz')).is_file()]
    if not pending:print('All '+backend+' source checkpoints retained; no repeated inference');return
    os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['OMP_NUM_THREADS']='1'
    os.environ['TF_NUM_INTRAOP_THREADS']='1';os.environ['TF_NUM_INTEROP_THREADS']='1'
    deadline=time.monotonic()+180;started=time.perf_counter()
    if backend=='yamnet':
        sys.path.insert(0,str(ROOT/'backend'));from yamnet_backend import Yamnet
        model=Yamnet();classes=521;indices=(390,302)
        def predict(x):
            start=time.perf_counter();v=model.scores(x);return v,(time.perf_counter()-start)*1000
        warm=np.zeros(15600,np.float32)
    else:
        from efficientat_study import Efficient
        model=Efficient('mn04_as');classes=527;indices=(396,308);predict=model.scores;warm=np.zeros(31200,np.float32)
    init_ms=(time.perf_counter()-started)*1000
    for _ in range(3):predict(warm)
    process=psutil.Process();session=time.time_ns()
    write(destination/('session-'+str(session)+'.json'),dict(model=backend,init_ms=init_ms,rss_post_warm=process.memory_info().rss,
        numpy=np.__version__,protocol_sha256=sha(PROTOCOL),physical_audio_opened=False))
    for source in pending:
        if time.monotonic()>deadline:raise TimeoutError('180s study boundary reached; completed source checkpoints retained')
        path=LOCAL/'inputs-common-gain'/(source['clip_id']+'.npz');prepared=protocol['inputs'][source['clip_id']]
        if sha(path)!=prepared['input_archive_sha256'] or sha(ROOT/source['file'])!=source['sha256']:
            raise ValueError('Frozen input/source bytes changed')
        arrays={};rows=[];full=[];cpu_start=time.process_time();wall=time.perf_counter()
        with np.load(path,allow_pickle=False) as cp:
            arrays['short16' if backend=='yamnet' else 'short32']=cp['short16' if backend=='yamnet' else 'short32'].copy()
            if backend=='mn04':arrays['long32']=cp['long32'].copy()
        for condition,signals in arrays.items():
            for i,signal in enumerate(signals):
                digest=hashlib.sha256(signal.tobytes()).hexdigest()
                if digest!=prepared['input_hashes'][condition][i]:raise ValueError('Canonical tensor identity differs across environments')
                values,ms=predict(signal)
                if values.shape!=(classes,) or not np.isfinite(values).all():raise ValueError('Unexpected model result')
                endpoint_index=i+8 if condition=='long32' else i
                row=dict(source_id=source['clip_id'],source_group=source['source_group'],dominant_class_code=source['class_code'],
                    model=backend,condition=condition,input_end_frame=ENDS[endpoint_index],input_end_seconds=ENDS[endpoint_index]/48000,
                    context_seconds=4.815 if condition=='long32' else .975,source_sample_rate=48000,input_sha256=digest,
                    siren_score=float(values[indices[0]]),car_horn_score=float(values[indices[1]]),model_frontend_ms=ms,
                    rss_bytes=process.memory_info().rss,session=session)
                rows.append(row);full.append(values)
        elapsed=time.perf_counter()-wall
        checkpoint=destination/(source['clip_id']+'.npz');temporary=checkpoint.with_suffix('.partial')
        with temporary.open('wb') as f:np.savez_compressed(f,scores=np.stack(full),rows_json=json.dumps(rows),protocol_sha256=sha(PROTOCOL),
            source_sha256=source['sha256'],cpu_seconds=time.process_time()-cpu_start,wall_seconds=elapsed)
        temporary.replace(checkpoint)
        write(OUT/(backend+'-progress.json'),dict(completed_sources=len(list(destination.glob('URTSED_*.npz'))),total_sources=24,physical_audio_opened=False))
    print('Completed '+backend+' new-domain inference; all24 source checkpoints saved')


def csv_write(p,records):
    # Explicit LF records; avoid the historical Windows double-CR roundtrip.
    with p.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)


def report():
    import numpy as np
    protocol=read(PROTOCOL)
    if protocol['hashes']!=fingerprints():raise ValueError('Frozen code/source changed')
    records=[];cpu=[]
    for model,count,classes in [('yamnet',19,521),('mn04',30,527)]:
        for source in read(SOURCES):
            with np.load(LOCAL/model/(source['clip_id']+'.npz'),allow_pickle=False) as cp:
                part=json.loads(str(cp['rows_json']));scores=cp['scores']
                if str(cp['protocol_sha256'])!=sha(PROTOCOL) or str(cp['source_sha256'])!=source['sha256'] or scores.shape!=(count,classes):raise ValueError('Checkpoint identity/shape changed')
                for i,row in enumerate(part):
                    idx=(390,302) if model=='yamnet' else (396,308)
                    assert float(scores[i,idx[0]])==row['siren_score'] and float(scores[i,idx[1]])==row['car_horn_score']
                records.extend(part);cpu.append(dict(model=model,source_id=source['clip_id'],cpu_seconds=float(cp['cpu_seconds']),wall_seconds=float(cp['wall_seconds'])))
    assert len(records)==1176
    aggregate=[]
    for source in read(SOURCES):
        short=sorted([r for r in records if r['model']=='yamnet' and r['source_id']==source['clip_id']],key=lambda r:r['input_end_frame'])
        for i in range(8,19):
            context=short[i-8:i+1]
            aggregate.append(dict(source_id=source['clip_id'],source_group=source['source_group'],dominant_class_code=source['class_code'],
                model='yamnet_aggregate9',condition='derived4.815s',input_end_frame=ENDS[i],input_end_seconds=ENDS[i]/48000,context_seconds=4.815,
                siren_score=max(r['siren_score'] for r in context),car_horn_score=max(r['car_horn_score'] for r in context),
                siren_mean=float(np.mean([r['siren_score'] for r in context])),car_horn_mean=float(np.mean([r['car_horn_score'] for r in context]))))
    csv_write(OUT/'windows.csv',records);csv_write(OUT/'yamnet-derived-long.csv',aggregate);csv_write(OUT/'cpu-work.csv',cpu)
    conditions=[('yamnet','short16'),('mn04','short32'),('mn04','long32'),('yamnet_aggregate9','derived4.815s')]
    timings={};behavior=[]
    for model,condition in conditions:
        group=[r for r in records+aggregate if r['model']==model and r['condition']==condition]
        if model!='yamnet_aggregate9':
            values=np.array([r['model_frontend_ms'] for r in group]);ctx=group[0]['context_seconds']
            timings[model+'/'+condition]=dict(n=len(values),mean_ms=float(values.mean()),p50_ms=float(np.median(values)),p95_ms=float(np.percentile(values,95)),
                p99_ms=float(np.percentile(values,99)),max_ms=float(values.max()),mean_rtf=float(values.mean()/1000/ctx),
                mean_compute_per_480ms_hop=float(values.mean()/480),over_480ms_calls=int((values>480).sum()),max_observed_rss=max(r['rss_bytes'] for r in group))
        for code in ['HN','AL','NB','CN','SL','LV']:
            selected=[r for r in group if r['dominant_class_code']==code]
            for target in ['siren','car_horn']:
                for threshold in [.10,.20]:
                    ids={r['source_id'] for r in selected if r[target+'_score']>=threshold}
                    behavior.append(dict(model=model,condition=condition,dominant_class_code=code,target=target,threshold=threshold,
                        source_recordings=4,windows=len(selected),windows_ge_threshold=sum(r[target+'_score']>=threshold for r in selected),
                        clips_any_ge_threshold=len(ids),maximum_score=max(r[target+'_score'] for r in selected)))
    csv_write(OUT/'threshold-behavior.csv',behavior)
    summary=dict(complete=True,source_recordings=24,station_day_groups=24,inference_calls=1176,derived_long_aggregates=264,
        target_labels_verified=False,semantic_accuracy=None,event_false_positive_rate=None,event_miss_rate=None,acoustic_latency=None,
        timing=timings,physical_audio_opened=False,default_backend_changed=False,training_performed=False,
        source_split='original train only; no validation/test/holdout',protocol_sha256=sha(PROTOCOL),
        scope='Descriptive score/context behavior under uncalibrated thresholds and dominant labels, not model accuracy. No independent recordings inferred from window count.',
        clipping_used=False,source_specific_normalization_used=False,fixed_common_gain=protocol['fixed_common_gain'],tail_unscored_seconds=.385)
    write(OUT/'summary.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','report']);p.add_argument('--backend',choices=['yamnet','mn04']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='run':
        if not a.backend:p.error('--backend required')
        run(a.backend)
    else:report()
