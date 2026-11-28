"""Prepare first, then run after other model jobs end. Resumable per-source full521 controls."""
import argparse,csv,datetime,hashlib,io,json,os,struct,subprocess,sys,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['TF_CPP_MIN_LOG_LEVEL']='2';os.environ['TF_NUM_INTRAOP_THREADS']='1';os.environ['TF_NUM_INTEROP_THREADS']='1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,value):
    temp=p.with_suffix(p.suffix+'.partial');temp.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8');temp.replace(p)
def fingerprints():
    names=['scripts/new_source_float_study_v053.py','scripts/litert_fullscore_worker_v053.py','backend/litert_yamnet.py','backend/litert_detection_worker.py','backend/yamnet_backend.py','backend/preprocessing.py','backend/detect_prepare.py','vendor/yamnet-manifest.json','vendor/litert-runtime-manifest.json','requirements-litert-lock.txt','samples/dataset/manifest.json','samples/esc-targets-v053/manifest.json','.runtime/models/yamnet-h5-float.json']
    return {n:sha(ROOT/n) for n in names}
def prepare(out):
    if out.exists():raise FileExistsError('Preserve existing prepared experiment')
    manifest=read(ROOT/'samples/esc-targets-v053/manifest.json');sources=[r for r in manifest['clips'] if not r['previously_used_source_group']]
    if len(sources)!=75 or len({r['source_group'] for r in sources})!=65 or not all(r['available'] for r in sources):raise RuntimeError('Unexpected frozen source selection')
    for r in sources:
        if sha(ROOT/r['file'])!=r['sha256']:raise RuntimeError('Source hash changed')
    out.mkdir(parents=True);(out/'checkpoints').mkdir()
    write(out/'sources.json',sources);write(out/'protocol.json',{'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'purpose':'New-source-only all521 numerical control, official default Keras vs original-graph isolated LiteRT2.4.1; not semantic accuracy','source_recordings':75,'source_groups':65,'previous_source_groups_excluded':True,'source_kind':'Real5s ESC mono fragments; correlated takes share source group, country/subtype unverified','preprocessing':'Reproduce production detect_prepare in memory: duplicate mono (not binaural), global min(1,0.98/peak), soundfile PCM16 write/read; Java-grid42998 context/21168 hop at44100, stereo mean, per-window resample_poly160/441 and classifier_range; explicit EOF zero context','expected_windows':750,'fixed_absolute_tolerance_all521':1e-4,'threshold_descriptors':[.35],'threshold_comparison':'float32 values converted to float64 before >=0.35, matching Java double','call_order':'Alternate original then Lite / Lite then original;5 extra zero warmups each, no parallel inference','metrics_excluded':['accuracy','false_positive_rate','miss_rate','SI-SDR','acoustic_end_to_end_latency'],'clean_reference_available':False,'events_reviewed':False,'default_backend_changed':False,'physical_audio_opened':False,'hashes':fingerprints()})
    write(out/'status.json',{'complete':False,'prepared_only':True,'completed_recordings':0,'physical_audio_opened':False});print('Prepared75 new-source recordings /65 groups /750 contexts. No model loaded.')
def exact(stream,n):
    chunks=bytearray()
    while len(chunks)<n:
        value=stream.read(n-len(chunks))
        if not value:raise EOFError('Isolated float child ended')
        chunks.extend(value)
    return bytes(chunks)
def stats(np,values):
    x=np.asarray(values,np.float64)
    return {k:float(v) for k,v in zip(('mean','p50','p95','p99','max'),[x.mean(),*np.percentile(x,[50,95,99]),x.max()])}
def run(out):
    protocol=read(out/'protocol.json')
    if protocol['hashes']!=fingerprints():raise RuntimeError('Prepared code/dependency/input provenance changed; preserve this protocol and prepare a new study')
    if (out/'summary.json').exists() and read(out/'summary.json').get('complete'):print('Existing completed study retained; no repeated inference');return
    import numpy as np,soundfile as sf,psutil
    from scipy.signal import resample_poly
    sys.path.insert(0,str(ROOT/'backend'));from preprocessing import classifier_range
    sources=read(out/'sources.json');pending=[r for r in sources if not (out/'checkpoints'/ (r['id']+'.npz')).is_file()];child=None;timer=None
    if pending:
        def expired():
            write(out/'timeout.json',{'complete':False,'failure':'Bounded300s model-study timeout; complete source checkpoints retained','physical_audio_opened':False})
            if child is not None:stop_child(child,psutil)
            os._exit(124)
        timer=threading.Timer(300,expired);timer.daemon=True;timer.start()
        from yamnet_backend import Yamnet
        model=Yamnet();meta=read(ROOT/'.runtime/models/yamnet-h5-float.json');stderr=(out/'child-stderr.log').open('ab');write(out/'environment.json',{'python':sys.version,'tensorflow':model.tf.__version__,'numpy':np.__version__,'soundfile':sf.__version__,'litert_version_enforced_by_loader':'2.4.1','cpu_threads_each_model':1,'physical_audio_opened':False})
        try:
            child=subprocess.Popen([str(ROOT/'.venv-litert/Scripts/python.exe'),'-X','utf8','-u',str(ROOT/'scripts/litert_fullscore_worker_v053.py')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr)
            if exact(child.stdout,4)!=b'FS53' or exact(child.stdout,32).hex()!=meta['model_sha256']:raise RuntimeError('Study child model/format mismatch')
            sequence=0
            def lite(wave):
                nonlocal sequence
                seq=sequence;sequence+=1;before=time.perf_counter();child.stdin.write(struct.pack('>iq',1,seq)+wave.astype('<f4',copy=False).tobytes());child.stdin.flush();returned,ms,rss=struct.unpack('>qdq',exact(child.stdout,24));values=np.frombuffer(exact(child.stdout,521*4),dtype='<f4').copy();ipc=(time.perf_counter()-before)*1000
                if returned!=seq or not np.isfinite(values).all() or np.any((values<0)|(values>1)) or not np.isfinite(ms) or ms<0 or rss<=0:raise RuntimeError('Invalid full-score child response')
                return values,ms,ipc,rss
            for _ in range(5):model.scores(np.zeros(15600,np.float32));lite(np.zeros(15600,np.float32))
            completed=len(sources)-len(pending);session=datetime.datetime.now(datetime.timezone.utc).isoformat()
            for source in pending:
                file=ROOT/source['file']
                if sha(file)!=source['sha256']:raise RuntimeError('Source changed since preparation')
                audio,sr=sf.read(file,dtype='float32',always_2d=True)
                if audio.shape!=(220500,1) or sr!=44100:raise RuntimeError('Unexpected new-source PCM')
                prepared=np.repeat(audio,2,axis=1);import_scale=min(1,.98/max(float(np.abs(prepared).max()),1e-12));prepared*=import_scale;memory=io.BytesIO();sf.write(memory,prepared,44100,format='WAV',subtype='PCM_16');prepared_sha=hashlib.sha256(memory.getvalue()).hexdigest();memory.seek(0);decoded,_=sf.read(memory,dtype='float32',always_2d=True);mono=decoded[:,0]*.5+decoded[:,1]*.5;final=42998+int(np.ceil((len(mono)-42998)/21168))*21168;rows=[];original=[];candidate=[]
                for index,end in enumerate(range(42998,final+1,21168)):
                    start=end-42998;valid=min(len(mono)-start,42998);block=np.zeros(42998,np.float32);block[:valid]=mono[start:start+valid];wave=resample_poly(block,160,441).astype(np.float32,copy=False)[:15600];wave,scale=classifier_range(wave)
                    def keras():
                        before=time.perf_counter();values=model.scores(wave);return values,(time.perf_counter()-before)*1000
                    if index%2:k,kms=keras();l,lms,ipc,rss=lite(wave)
                    else:l,lms,ipc,rss=lite(wave);k,kms=keras()
                    if not np.isfinite(k).all() or np.any((k<0)|(k>1)):raise RuntimeError('Invalid original sigmoid output')
                    delta=np.abs(k.astype(np.float64)-l.astype(np.float64));maximum=int(np.argmax(delta));changed=(k[[390,302]].astype(np.float64)>=.35)!=(l[[390,302]].astype(np.float64)>=.35)
                    rows.append({'source_id':source['id'],'source_group':source['source_group'],'category_metadata':source['category'],'input_end_frame':end,'real_end_frame':min(end,len(mono)),'artificial_zero_frames':42998-valid,'input_pcm_sha256':hashlib.sha256(wave.tobytes()).hexdigest(),'import_common_scale':import_scale,'prepared_wav_sha256':prepared_sha,'resample_common_scale':scale,'keras_siren_score':float(k[390]),'keras_horn_score':float(k[302]),'litert_siren_score':float(l[390]),'litert_horn_score':float(l[302]),'all521_max_abs_error':float(delta[maximum]),'maximum_error_class_index':maximum,'siren_abs_error':float(delta[390]),'horn_abs_error':float(delta[302]),'siren_threshold_changed':bool(changed[0]),'horn_threshold_changed':bool(changed[1]),'keras_ms':kms,'litert_model_ms':lms,'litert_roundtrip_ms':ipc,'litert_rss_bytes':rss,'session_utc':session});original.append(k);candidate.append(l)
                checkpoint=out/'checkpoints'/ (source['id']+'.npz');partial=checkpoint.with_suffix('.partial')
                with partial.open('wb') as f:np.savez_compressed(f,keras=np.stack(original),litert=np.stack(candidate),rows_json=json.dumps(rows),source_sha256=source['sha256'],protocol_sha256=sha(out/'protocol.json'))
                partial.replace(checkpoint);completed+=1;write(out/'status.json',{'complete':False,'completed_recordings':completed,'source_recordings':len(sources),'physical_audio_opened':False})
        finally:
            if child is not None:
                try:child.stdin.write(struct.pack('>i',3));child.stdin.flush();child.wait(timeout=3)
                except Exception:stop_child(child,psutil);child.wait(timeout=3)
                child.stdin.close();child.stdout.close()
            stderr.close()
            if timer is not None:timer.cancel()
    rows=[];sessions=set()
    for source in sources:
        with np.load(out/'checkpoints'/ (source['id']+'.npz'),allow_pickle=False) as cp:
            if str(cp['source_sha256'])!=source['sha256'] or str(cp['protocol_sha256'])!=sha(out/'protocol.json'):raise RuntimeError('Checkpoint provenance differs')
            a,b=cp['keras'],cp['litert'];part=json.loads(str(cp['rows_json']))
            if a.shape!=(10,521) or b.shape!=a.shape or not np.isfinite(a).all() or not np.isfinite(b).all() or len(part)!=10:raise RuntimeError('Invalid complete-source checkpoint')
            for i,row in enumerate(part):
                if abs(float(np.abs(a[i].astype(np.float64)-b[i].astype(np.float64)).max())-row['all521_max_abs_error'])>1e-12:raise RuntimeError('Stored full521 scores disagree with diagnostic CSV')
                sessions.add(row['session_utc'])
            rows.extend(part)
    with (out/'windows.csv').open('w',newline='',encoding='utf-8') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    errors=[r['all521_max_abs_error'] for r in rows];summary={'complete':True,'source_recordings':75,'source_groups':65,'windows':len(rows),'artificial_padded_windows':sum(r['artificial_zero_frames']>0 for r in rows),'fixed_all521_tolerance':1e-4,'maximum_all521_error':max(errors),'numerical_tolerance_passed':max(errors)<=1e-4,'windows_over_tolerance':sum(e>1e-4 for e in errors),'target_threshold_035_changes':sum(r['siren_threshold_changed'] or r['horn_threshold_changed'] for r in rows),'maximum_siren_error':max(r['siren_abs_error'] for r in rows),'maximum_horn_error':max(r['horn_abs_error'] for r in rows),'timing_ms':{key:stats(np,[r[key] for r in rows]) for key in ('keras_ms','litert_model_ms','litert_roundtrip_ms')},'model_sessions':len(sessions),'timing_scope':'Alternating calls across separate processes, batch not paced; no acoustic response. If resumed, timing spans multiple process sessions.','semantic_metrics':'Not measured: metadata categories are not independently reviewed interval labels; backgrounds are not verified target-free.','physical_audio_opened':False,'default_backend_changed':False}
    write(out/'summary.json',summary);write(out/'research-policy.json',{'public_export_allowed':True,'reason':'Only pinned known-license new source-group measurements; no private audio/recording. Full-score checkpoint arrays remain local; public CSV has scalar diagnostics and source hashes.'});write(out/'status.json',{'complete':True,'numerical_tolerance_passed':summary['numerical_tolerance_passed'],'windows':len(rows),'physical_audio_opened':False});print(json.dumps(summary,indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'experiments/new-source-float-v053');p.add_argument('--run',action='store_true');args=p.parse_args()
    if args.run:run(args.out)
    else:prepare(args.out)
def stop_child(child,psutil):
    try:
        process=psutil.Process(child.pid)
        for descendant in process.children(recursive=True):
            try:descendant.kill()
            except psutil.NoSuchProcess:pass
        process.kill()
    except psutil.NoSuchProcess:pass
if __name__=='__main__':main()
