"""Predeclared positive-slice streaming-phase study, not field event accuracy.

16 exact-original clips, three digital placement phases, paired975ms contexts.
No device IO, fitting, threshold search or default backend replacement.
"""
import argparse,csv,hashlib,json,math,os,sys,time
from pathlib import Path
from us8k_metadata_e126 import ROOT,read,write,sha

PROTOCOL=ROOT/'research/protocols/us8k-phase-e129.json'
OUT=ROOT/'research/data/us8k-phase-e129'
LOCAL=ROOT/'.runtime/us8k-e129'
ENDS=tuple(15600+7680*i for i in range(15))
PHASES=(0,2560,5120)


def fingerprints():
    names=['scripts/study_us8k_phase_e129.py','scripts/efficientat_study.py','backend/yamnet_backend.py',
           'research/verification/us8k-audio-e128/assets.csv','research/data/us8k-audio-probe-e128/r1-attempt.json']
    result={n:sha(ROOT/n) for n in names}
    for name in ['config/efficientat-research.json','vendor/yamnet-manifest.json']:
        result[name+'#canonical-json']=hashlib.sha256(json.dumps(read(ROOT/name),sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result


def placed_contexts(mono,phase):
    import numpy as np
    if mono.ndim!=1 or mono.dtype!=np.float32 or not len(mono) or not np.isfinite(mono).all():raise ValueError('Finite canonical mono16 required')
    if phase not in PHASES:raise ValueError('Predeclared phase required')
    start=32000+phase;end=start+len(mono)
    if end>128000:raise ValueError('Source exceeds fixed eight-second timeline')
    stream=np.zeros(128000,np.float32);stream[start:end]=mono
    return np.stack([stream[end-15600:end] for end in ENDS]),start,end


def source_mono(row):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    path=ROOT/'.runtime/us8k-e128-r1/audio'/row['filename']
    if sha(path)!=row['sha256']:raise ValueError('Original WAV changed')
    wave,rate=sf.read(path,dtype='float32',always_2d=True)
    if not np.isfinite(wave).all() or rate!=int(row['sample_rate']) or wave.shape[0]!=int(row['frames']):raise ValueError('Original PCM identity/format')
    mono=wave.mean(axis=1,dtype=np.float32);divisor=math.gcd(rate,16000)
    # Original file resampling is offline. Afterwards all placed silence is
    # explicitly zero; this is a digital probe, not an acoustic onset measurement.
    return resample_poly(mono,16000//divisor,rate//divisor).astype(np.float32)


def table(path):
    with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def csv_write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve phase preregistration')
    import numpy as np
    from scipy.signal import resample_poly
    sources=table(ROOT/'research/verification/us8k-audio-e128/assets.csv')
    assert len(sources)==len({r['source_id'] for r in sources})==16 and all(1<=int(r['original_fold'])<=8 for r in sources)
    signal_by_source={};peak=0.
    for source in sources:
        parts=[];positions=[]
        mono=source_mono(source)
        for phase in PHASES:
            blocks,start,end=placed_contexts(mono,phase);parts.append(blocks);positions.append(dict(phase_frames=phase,clip_start_frame=start,clip_end_frame=end))
        short16=np.concatenate(parts);short32=resample_poly(short16,2,1,axis=1).astype(np.float32)
        peak=max(peak,float(np.abs(short16).max()),float(np.abs(short32).max()))
        signal_by_source[source['filename']]=(short16,short32,positions)
    gain=min(1.,.999/max(peak,1e-12));inputs={}
    for filename,(a,b,positions) in signal_by_source.items():
        arrays=dict(short16=a*np.float32(gain),short32=b*np.float32(gain))
        if max(float(np.abs(v).max()) for v in arrays.values())>1.00001:raise ValueError('Shared range gain failed')
        path=LOCAL/'inputs'/(filename+'.npz');path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():raise FileExistsError('Preserve partial preparation')
        with path.open('wb') as f:np.savez_compressed(f,**arrays)
        inputs[filename]=dict(archive_sha256=sha(path),positions=positions,
            pcm_hashes={k:[hashlib.sha256(x.tobytes()).hexdigest() for x in v] for k,v in arrays.items()})
    write(PROTOCOL,dict(purpose='Exploratory published-positive-slice response and phase sensitivity; no event accuracy, new holdout or default change',
        cohort='Exactly E12816 originalfsID candidates,4 per category x metadata duration stratum; originalfold1-8, no score-based selection/replacement. Source IDs distinct, unknown alias/author/pretraining overlap remains. After scoring these become explored; never an untouched confirmation set.',
        labels='Original published dominant slice class only. No human exhaustive target-absence/internal event onsets. Clip placement bounds are not siren/horn event boundaries. Pure exterior zeros are known synthetic digital silence only, not real negative environment.',
        placement='Native decoded channels arithmetic mean -> whole original file polyphase16k, then zero eight-second timeline at2.000/2.160/2.320s. Entire original slice kept, no looping/stretching.15 windows975ms with480ms hop. Each32k context is polyphase2x of exact shared16k context, without future context access; shared bandwidth<=8kHz by design.',
        conditions='16 original clips x3 placements x15 windows x2 models=1440 referenced scores; phases/windows are derived, not48 recordings or1440 independent events. Identical PCM hashes cached per model to avoid repeated forward passes.',
        models=['original_yamnet_keras','official_mn04_as'],
        mn10_not_repeated='Official MN10 short-context saturation already reproduced E113/E114/E120/E122; preserve failures, do not spend repeated short forward passes here. No general EfficientAT family superiority/inferiority conclusion.',
        range='One fixed common scalar chosen on waveform-only preflight across these16 exploratory sources before models. Same all sources/phases/rates, no clipping/per-source normalization/model-guided gain.',
        fixed_common_gain=gain,unity_preflight_peak=peak,
        score_summaries='Published-tag score crossing.10/.20 by source/phase/stratum; both target scores, first input-read endpoint relative to clip placement (not target onset), all synthetic-silence crossings retained. No threshold fitting, FPR/FNR/recall, acoustic latency, real street accuracy or SPL claims.',
        timing='CPU one thread; isolated sequential runtimes,3 extra zero warmups. Unique forward frontend+network durations only, plus source checkpoint wall/CPU work/RSS. Cache references not counted as new timing samples; not cold-start benchmark or realtime queue test.',
        resume='Atomic source checkpoints + per-model PCM-hash caches, completed run returns before model construction. Check frozen input/script/config and source SHA; changed sources rejected. No model download/install/training.',
        source_licensing='E128 originals under recorded noncommercial dataset conditions, no audio/derived PCM/model weights publicly exported.',
        sources=sources,context_end_frames=list(ENDS),phase_frames=list(PHASES),inputs=inputs,hashes=fingerprints(),
        physical_audio_opened=False,training_performed=False,default_backend_changed=False))
    print('Frozen16 originals,48 placements,1440 referenced scores; no model loaded')


def run(backend):
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints():raise ValueError('Preregistered fingerprints changed')
    dest=LOCAL/backend;dest.mkdir(parents=True,exist_ok=True)
    pending=[s for s in p['sources'] if not (dest/(s['filename']+'.npz')).exists()]
    if not pending:print('All '+backend+' source checkpoints retained; no model construction');return
    os.environ.update(CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',TF_NUM_INTRAOP_THREADS='1',TF_NUM_INTEROP_THREADS='1')
    import numpy as np
    import psutil
    process=psutil.Process();began=time.perf_counter();deadline=time.monotonic()+180
    if backend=='yamnet':
        sys.path.insert(0,str(ROOT/'backend'));from yamnet_backend import Yamnet
        model=Yamnet();classes=521;indices=(390,302);key='short16'
        def predict(x):
            tick=time.perf_counter();v=model.scores(x);return v,(time.perf_counter()-tick)*1000
    else:
        from efficientat_study import Efficient
        model=Efficient('mn04_as');classes=527;indices=(396,308);key='short32';predict=model.scores
    init_ms=(time.perf_counter()-began)*1000
    for _ in range(3):predict(np.zeros(15600 if backend=='yamnet' else 31200,np.float32))
    session=time.time_ns();write(dest/('session-'+str(session)+'.json'),dict(init_ms=init_ms,rss_postwarm=process.memory_info().rss,protocol_sha256=sha(PROTOCOL)))
    cache_dir=dest/'cache';cache_dir.mkdir(exist_ok=True)
    for source in pending:
        if time.monotonic()>deadline:raise TimeoutError('180sec boundary; completed source/caches retained')
        filename=source['filename'];prepared=p['inputs'][filename];path=LOCAL/'inputs'/(filename+'.npz')
        if sha(path)!=prepared['archive_sha256'] or sha(ROOT/'.runtime/us8k-e128-r1/audio'/filename)!=source['sha256']:raise ValueError('Frozen waveform changed')
        with np.load(path,allow_pickle=False) as archive:signals=archive[key]
        rows=[];full=[];wall=time.perf_counter();cpu=time.process_time()
        for j,signal in enumerate(signals):
            digest=hashlib.sha256(signal.tobytes()).hexdigest()
            if digest!=prepared['pcm_hashes'][key][j]:raise ValueError('Canonical PCM hash changed')
            cached=cache_dir/(digest+'.npz');reused=cached.exists()
            if reused:
                with np.load(cached,allow_pickle=False) as saved:
                    if str(saved['protocol_sha256'])!=sha(PROTOCOL):raise ValueError('Cache protocol differs')
                    values=saved['scores'].copy();ms=float(saved['model_frontend_ms'])
            else:
                values,ms=predict(signal)
                if values.shape!=(classes,) or not np.isfinite(values).all() or np.any((values<0)|(values>1)):raise ValueError('Invalid scores')
                tmp=cached.with_suffix('.partial')
                with tmp.open('wb') as f:np.savez_compressed(f,scores=values,model_frontend_ms=ms,protocol_sha256=sha(PROTOCOL))
                tmp.replace(cached)
            position=prepared['positions'][j//15];end=ENDS[j%15]
            exterior=end<=position['clip_start_frame'] or end-15600>=position['clip_end_frame']
            if exterior and np.any(signal):raise ValueError('Synthetic silence identity failed')
            rows.append(dict(filename=filename,source_id=source['source_id'],published_slice_class=source['published_slice_class'],
                original_fold=int(source['original_fold']),model=backend,phase_seconds=position['phase_frames']/16000,
                window_index=j%15,input_end_seconds=end/16000,clip_start_seconds=position['clip_start_frame']/16000,
                clip_end_seconds=position['clip_end_frame']/16000,entire_context_synthetic_silence=exterior,
                input_sha256=digest,siren_score=float(values[indices[0]]),car_horn_score=float(values[indices[1]]),
                model_frontend_ms=ms,inference_reused=reused,rss_bytes=process.memory_info().rss,session=session))
            full.append(values)
        checkpoint=dest/(filename+'.npz');tmp=checkpoint.with_suffix('.partial')
        with tmp.open('wb') as f:np.savez_compressed(f,scores=np.stack(full),rows_json=json.dumps(rows),protocol_sha256=sha(PROTOCOL),
            source_sha256=source['sha256'],wall_seconds=time.perf_counter()-wall,cpu_seconds=time.process_time()-cpu)
        tmp.replace(checkpoint)
    print('Completed '+backend+'16 source checkpoints; distinct input hashes cached')


def summarize():
    import numpy as np
    p=read(PROTOCOL);rows=[];work=[]
    for backend in ('yamnet','mn04'):
        for source in p['sources']:
            with np.load(LOCAL/backend/(source['filename']+'.npz'),allow_pickle=False) as cp:
                assert str(cp['protocol_sha256'])==sha(PROTOCOL)
                rows.extend(json.loads(str(cp['rows_json'])))
                work.append(dict(model=backend,filename=source['filename'],cpu_seconds=float(cp['cpu_seconds']),wall_seconds=float(cp['wall_seconds'])))
    assert len(rows)==1440
    OUT.mkdir(parents=True,exist_ok=True);csv_write(OUT/'windows.csv',rows);csv_write(OUT/'cpu-work.csv',work)
    behavior=[];timing={}
    for backend in ('yamnet','mn04'):
        group=[r for r in rows if r['model']==backend];unique={r['input_sha256']:r for r in group}
        ms=np.array([r['model_frontend_ms'] for r in unique.values()]);timing[backend]=dict(unique_inputs=len(unique),referenced_windows=len(group),
            mean_ms=float(ms.mean()),p50_ms=float(np.median(ms)),p95_ms=float(np.percentile(ms,95)),p99_ms=float(np.percentile(ms,99)),max_ms=float(ms.max()),
            max_observed_rss=max(r['rss_bytes'] for r in group),mean_rtf_975ms=float(ms.mean()/975),over480ms_calls=int((ms>480).sum()))
        for source in p['sources']:
            for phase in PHASES:
                part=[r for r in group if r['filename']==source['filename'] and r['phase_seconds']==phase/16000]
                for target in ('siren','car_horn'):
                    for threshold in (.10,.20):
                        overlapping=[r for r in part if not r['entire_context_synthetic_silence']];silence=[r for r in part if r['entire_context_synthetic_silence']]
                        crossing=[r for r in overlapping if r[target+'_score']>=threshold]
                        behavior.append(dict(model=backend,filename=source['filename'],source_id=source['source_id'],published_slice_class=source['published_slice_class'],
                            phase_seconds=phase/16000,target=target,threshold=threshold,clip_overlap_windows=len(overlapping),
                            clip_overlap_windows_ge_threshold=len(crossing),clip_maximum_score=max(r[target+'_score'] for r in overlapping),
                            first_overlap_crossing_clip_relative_seconds=(min(r['input_end_seconds'] for r in crossing)-part[0]['clip_start_seconds']) if crossing else None,
                            synthetic_silence_windows=len(silence),synthetic_silence_windows_ge_threshold=sum(r[target+'_score']>=threshold for r in silence)))
    csv_write(OUT/'behavior.csv',behavior)
    write(OUT/'summary.json',dict(complete=True,original_source_ids=16,derived_placements=48,referenced_windows=1440,
        total_unique_model_inputs=sum(v['unique_inputs'] for v in timing.values()),timing=timing,source_seconds=sum(float(s['actual_file_seconds']) for s in p['sources']),
        protocol_sha256=sha(PROTOCOL),field_accuracy=None,event_fpr=None,event_fnr=None,acoustic_latency=None,
        physical_audio_opened=False,training_performed=False,default_backend_changed=False,
        scope='Published-positive-slice response under digital silence placements; no independently annotated actual event boundaries or real negative environment. Explored originalfold1-8 only; originalfold9/10 untouched.'))
    print('Saved1440 referenced windows and384 source/phase/target/threshold summaries')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','summarize']);p.add_argument('--backend',choices=['yamnet','mn04']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='summarize':summarize()
    elif a.backend:run(a.backend)
    else:p.error('--backend required')
