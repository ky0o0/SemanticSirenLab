"""Japanese-source input audit. Known files only, actual import, resumable full521 CPU cache."""
import argparse,csv,hashlib,json,math,os,struct,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+'.partial');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');temp.replace(path)
def fingerprints():
    names=['scripts/japan_input_study_v055.py','scripts/litert_fullscore_worker_v053.py','backend/detect_prepare.py','backend/litert_yamnet.py','backend/preprocessing.py','vendor/yamnet-manifest.json','vendor/litert-runtime-manifest.json','samples/dataset/manifest.json','.runtime/models/yamnet-h5-float.json']
    return {name:sha(ROOT/name) for name in names}
def exact(stream,length):
    result=bytearray()
    while len(result)<length:
        chunk=stream.read(length-len(result))
        if not chunk:raise EOFError('Isolated classifier ended')
        result.extend(chunk)
    return bytes(result)

def prepare(out,lease):
    import numpy as np,soundfile as sf,scipy
    from scipy.signal import resample_poly
    sys.path.insert(0,str(ROOT/'backend'));from preprocessing import classifier_range
    if 'tensorflow' in sys.modules:raise RuntimeError('Preparation must not load TensorFlow')
    if out.exists():raise FileExistsError('Preserve previous prepared study; resume run instead')
    known={r['id']:r for r in read(ROOT/'samples/dataset/manifest.json')['clips']};sources=[known[key] for key in ('japan_kyoto','japan_chiba','japan_kyoto2')]
    for row in sources:
        if sha(ROOT/row['file'])!=row['sha256']:raise RuntimeError('Registered source recording changed')
    reference=list(csv.DictReader((ROOT/'experiments/original-graph-control-v053/windows.csv').open(encoding='utf-8')))
    old={(r['source_id'],int(r['input_end_frame'])):r for r in reference if r['source_id'] in {s['id'] for s in sources}}
    if len(old)!=97:raise RuntimeError('Unexpected existing Japanese reference set')
    out.mkdir(parents=True);(out/'prepared').mkdir();(out/'vectors').mkdir();(out/'checkpoints').mkdir()
    conditions=[];channel_info=[]
    for source in sources:
        lease('renew');identifier=source['id'];canonical=out/'prepared'/(identifier+'.wav')
        result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'backend/detect_prepare.py'),str(ROOT/source['file']),str(canonical)],capture_output=True,text=True,encoding='utf-8',timeout=45,check=True)
        imported=json.loads(result.stdout);pcm,rate=sf.read(canonical,dtype='float32',always_2d=True)
        if rate!=44100 or pcm.shape[1]!=2:raise RuntimeError('Production importer format differs')
        left,right=pcm[:,0],pcm[:,1];mean=left*.5+right*.5
        duplicated=np.column_stack((mean,mean));duplicate_mean=duplicated[:,0]*.5+duplicated[:,1]*.5
        if not np.array_equal(mean,duplicate_mean):raise RuntimeError('Float mono duplication equivalence failed')
        rms=lambda a:float(np.sqrt(np.mean(a.astype(np.float64)**2)))
        channel_info.append(dict(source_id=identifier,native_rate=source['sample_rate'],native_channels=source['channels'],prepared_frames=len(pcm),production_import=imported,production_wav_sha256=sha(canonical),left_rms=rms(left),right_rms=rms(right),mean_rms=rms(mean),channel_correlation=float(np.corrcoef(left,right)[0,1]),left_right_samples_identical=bool(np.array_equal(left,right)),mono_duplicate_float_equivalence=True,notes='Container stereo is not certified binaural; duplicate float mean is a mathematical control, not another recording or hardware test'))
        native,sr=sf.read(ROOT/source['file'],dtype='float32',always_2d=True);g=math.gcd(sr,44100);raw=resample_poly(native.mean(axis=1),44100//g,sr//g).astype(np.float32)
        for mode,audio in [('legacy_reference',raw),('app_stereo_mean',mean),('app_left_only',left),('app_right_only',right)]:
            case_id=identifier+'__'+mode;n=len(audio);final=42998 if n<=42998 else 42998+((n-42998+21167)//21168)*21168;ends=np.arange(42998,final+1,21168,dtype=np.int64)
            vectors=np.empty((len(ends),15600),np.float32);window_sha=[];vector_sha=[];padding=[];pre_ms=[];scales=[];block=np.zeros(42998,np.float32)
            for i,end in enumerate(ends):
                begin=int(end)-42998;valid=max(0,min(int(end),n)-begin);block.fill(0);block[:valid]=audio[begin:begin+valid];window_sha.append(hashlib.sha256(block.astype('<f4',copy=False).tobytes()).hexdigest())
                before=time.perf_counter();wave=resample_poly(block,160,441).astype(np.float32)[:15600];wave,scale=classifier_range(wave);pre_ms.append((time.perf_counter()-before)*1000);vectors[i]=wave;scales.append(scale);padding.append(42998-valid);digest=hashlib.sha256(wave.tobytes()).hexdigest();vector_sha.append(digest)
                if mode=='legacy_reference' and old[identifier,int(end)]['input_pcm_sha256']!=digest:raise RuntimeError('Legacy Japanese input vector does not match frozen reference; do not rerun prior controls')
            with (out/'vectors'/(case_id+'.npz')).open('wb') as f:np.savez_compressed(f,vectors=vectors,frames=ends,source_frames=np.array(n),padding=np.array(padding),window_mono44100_sha256=np.array(window_sha),input_vector_sha256=np.array(vector_sha),preparation_resample_ms=np.array(pre_ms),range_scale=np.array(scales))
            conditions.append(dict(case_id=case_id,source_id=identifier,mode=mode,frames=n,windows=len(ends),padded_contexts=sum(v>0 for v in padding),vector_archive_sha256=sha(out/'vectors'/(case_id+'.npz'))))
    write(out/'sources.json',sources);write(out/'conditions.json',conditions);write(out/'channels.json',channel_info)
    write(out/'protocol.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),purpose='Japanese field-preview sources: parent/subclass scores, actual App import vs legacy raw and controlled left/right; no semantic accuracy',source_recordings=3,source_groups=3,conditions=12,expected_context_observations=sum(c['windows'] for c in conditions),
        source_scope='Three existing licensed public lossy MP3 previews, not clean references/original masters; author-described Japan location/subtype, no human event review; no new audio download',
        modes=['legacy_reference: exact input vectors from original graph control, no production .98 gain/PCM16','app_stereo_mean: actual detect_prepare WAV, Java-equivalent left*.5+right*.5','app_left_only and app_right_only: same imported PCM and shared gain; controlled channel selection, no independent renormalization'],
        channel_scope='Original files have stereo containers, not verified binaural; duplicating the same float mono is proven equivalent and not reinferred',sample_rate_scope='Native44.1/48k decoded by actual production importer to44.1; different recording sources are not a controlled sample-rate effect. Synthetic rate roundtrips remain a separate future study',
        input='42998frame/44100 contexts,21168 hop; explicit last zero-padded context flagged. resample_poly160/441 to15600 + unchanged classifier_range',
        runtime='One isolated Float LiteRT2.4.1 CPU1 child, full521 outputs; identical vector SHA reused because feedforward classifier has no streaming state',
        numerical_control='All97 legacy vectors match frozen input SHA before inference; compare only saved390/302 against original_graph_lite fixed1e-4, no new all521 baseline claim',
        metrics_excluded=['accuracy','miss_rate','false_positive_rate','SI-SDR','true_binaural_quality','physical_device_latency','acoustic_response'],labels_reviewed=False,physical_audio_opened=False,default_app_changed=False,
        preparation_environment=dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,soundfile=sf.__version__,tensorflow_imported=False),hashes=fingerprints()))
    write(out/'research-policy.json',dict(public_export_allowed=True,reason='Only registered licensed-source metadata, computed score/shape diagnostics; WAV/vector/checkpoint audio arrays stay local'))
    write(out/'status.json',dict(complete=False,prepared_only=True,completed_conditions=0));print('Prepared3 Japanese sources /12 conditions /388 context observations;97 legacy vector SHA exact, no model loaded')

def run(out,lease):
    import numpy as np
    protocol=read(out/'protocol.json');conditions=read(out/'conditions.json');digest=sha(out/'protocol.json')
    if (out/'summary.json').exists() and read(out/'summary.json').get('complete'):
        print('Existing frozen Japanese study retained; measured source snapshot records its version; no new model inference');return
    if protocol['hashes']!=fingerprints():raise RuntimeError('Prepared code/dependency provenance changed; preserve old study')
    for source in read(out/'sources.json'):
        if sha(ROOT/source['file'])!=source['sha256']:raise RuntimeError('Source changed')
    cache={};completed=[];pending=[]
    for case in conditions:
        path=out/'checkpoints'/(case['case_id']+'.npz')
        if path.exists():
            with np.load(path,allow_pickle=False) as saved:
                if str(saved['protocol_sha256'])!=digest:raise RuntimeError('Checkpoint protocol mismatch')
                for i,key in enumerate(saved['input_vector_sha256']):cache[str(key)]=(saved['scores'][i].copy(),float(saved['model_ms'][i]),int(saved['rss_bytes'][i]))
            completed.append(case)
        else:pending.append(case)
    child=None;sequence=0;new_calls=0;start=time.monotonic()
    try:
        if pending:
            child=subprocess.Popen([str(ROOT/'.venv-litert/Scripts/python.exe'),'-X','utf8','-u',str(ROOT/'scripts/litert_fullscore_worker_v053.py')],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=(out/'child-stderr.log').open('ab'))
            model_sha=read(ROOT/'.runtime/models/yamnet-h5-float.json')['model_sha256']
            if exact(child.stdout,4)!=b'FS53' or exact(child.stdout,32).hex()!=model_sha:raise RuntimeError('Unexpected isolated full-score model')
        for case in pending:
            lease('renew')
            if time.monotonic()-start>300:raise TimeoutError('Bounded300s Japanese study; complete checkpoints retained')
            vector_file=out/'vectors'/(case['case_id']+'.npz')
            if sha(vector_file)!=case['vector_archive_sha256']:raise RuntimeError('Prepared vector archive changed')
            with np.load(vector_file,allow_pickle=False) as prepared:
                scores=[];times=[];rss=[];reused=[]
                for key,vector in zip(prepared['input_vector_sha256'],prepared['vectors']):
                    key=str(key);hit=key in cache
                    if not hit:
                        if hashlib.sha256(vector.tobytes()).hexdigest()!=key:raise RuntimeError('Input tensor digest mismatch')
                        child.stdin.write(struct.pack('>iq',1,sequence)+vector.astype('<f4',copy=False).tobytes());child.stdin.flush();seq,ms,memory=struct.unpack('>qdq',exact(child.stdout,24));value=np.frombuffer(exact(child.stdout,521*4),dtype='<f4').copy()
                        if seq!=sequence or not np.isfinite(value).all() or np.any((value<0)|(value>1)):raise RuntimeError('Invalid actual model output')
                        cache[key]=(value,ms,memory);sequence+=1;new_calls+=1
                    value,ms,memory=cache[key];scores.append(value);times.append(ms);rss.append(memory);reused.append(hit)
                target=out/'checkpoints'/(case['case_id']+'.npz');partial=target.with_suffix('.npz.partial')
                with partial.open('wb') as f:np.savez_compressed(f,protocol_sha256=np.array(digest),input_vector_sha256=prepared['input_vector_sha256'],scores=np.stack(scores),model_ms=np.array(times),rss_bytes=np.array(rss),score_cache_reused=np.array(reused))
                partial.replace(target)
            completed.append(case);write(out/'status.json',dict(complete=False,completed_conditions=len(completed),new_calls_this_session=new_calls))
    finally:
        if child is not None:
            try:child.stdin.write(struct.pack('>i',3));child.stdin.flush();child.wait(timeout=5)
            except Exception:child.kill();child.wait(timeout=5)
    reference={(r['source_id'],int(r['input_end_frame'])):r for r in csv.DictReader((ROOT/'experiments/original-graph-control-v053/windows.csv').open(encoding='utf-8'))};errors=[];observed=0
    fields=['source_id','mode','input_end_frame','real_input_end_frame','artificial_padding_frames','input_vector_sha256','siren390','horn302','toot303','police317','ambulance318','fire319','civil391','model_ms','model_timing_reused_from_same_vector','rss_bytes']
    with (out/'windows.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f);writer.writerow(fields)
        for case in conditions:
            with np.load(out/'vectors'/(case['case_id']+'.npz'),allow_pickle=False) as prepared,np.load(out/'checkpoints'/(case['case_id']+'.npz'),allow_pickle=False) as saved:
                for i,end in enumerate(prepared['frames']):
                    score=saved['scores'][i];writer.writerow([case['source_id'],case['mode'],int(end),min(int(end),case['frames']),int(prepared['padding'][i]),str(prepared['input_vector_sha256'][i]),*[float(score[k]) for k in (390,302,303,317,318,319,391)],float(saved['model_ms'][i]),bool(saved['score_cache_reused'][i]),int(saved['rss_bytes'][i])]);observed+=1
                    if case['mode']=='legacy_reference':
                        old=reference[case['source_id'],int(end)];errors.extend([abs(float(score[390])-float(old['original_graph_lite_siren'])),abs(float(score[302])-float(old['original_graph_lite_horn']))])
    unique_ms=np.array([item[1] for item in cache.values()]);summary=dict(complete=True,source_recordings=3,source_groups=3,conditions=12,context_observations=observed,unique_inferred_vectors=len(cache),new_calls_this_session=new_calls,maximum_legacy_two_target_difference=max(errors),legacy_fixed_tolerance=1e-4,legacy_two_target_tolerance_passed=max(errors)<=1e-4,
        unique_model_ms=dict(mean=float(unique_ms.mean()),p50=float(np.percentile(unique_ms,50)),p95=float(np.percentile(unique_ms,95)),p99=float(np.percentile(unique_ms,99)),max=float(unique_ms.max())),physical_audio_opened=False,default_app_changed=False,accuracy_measured=False,notes='Timing distribution uses unique actual calls only, cached identical tensor observations are not additional measured inference calls; source event labels unreviewed')
    if observed!=protocol['expected_context_observations']:raise RuntimeError('Incomplete prepared contexts')
    write(out/'summary.json',summary);write(out/'status.json',dict(complete=True,completed_conditions=len(conditions)));print(json.dumps(summary,indent=2))

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);p.add_argument('--out',type=Path,default=ROOT/'experiments/japan-input-v055');p.add_argument('--lease-owner',default='');p.add_argument('--lease-token',default='');args=p.parse_args()
    from development_guard import operate
    owner=args.lease_owner or f'japan-input-v055-{os.getpid()}';token=args.lease_token;acquired=False
    if not token:
        reply=operate(ROOT,'acquire',owner)
        if not reply.get('ok'):raise RuntimeError('Existing project lease/workload; no concurrent experiment')
        token=reply['token'];acquired=True
    def lease(action):
        if not operate(ROOT,action,owner,token).get('ok'):raise RuntimeError('Development lease lost; stopped')
    try:
        lease('assert')
        if args.action=='prepare':prepare(args.out,lease)
        else:run(args.out,lease)
    finally:
        if acquired:operate(ROOT,'release',owner,token)
if __name__=='__main__':main()
