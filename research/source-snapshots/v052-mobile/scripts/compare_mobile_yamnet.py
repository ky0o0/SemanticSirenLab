"""Paired CPU runtime study. No accuracy claims, audio output or model replacement."""
import argparse,csv,hashlib,json,math,sys,time,zipfile
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from preprocessing import classifier_range
WINDOW,HOP,RATE=42998,21168,44100
TOLERANCE=1e-4  # Predeclared all-521-score absolute tolerance, before candidate inference.
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def stats(x):return {'count':len(x),'mean':float(np.mean(x)),'p50':float(np.percentile(x,50)),'p95':float(np.percentile(x,95)),'p99':float(np.percentile(x,99)),'max':float(np.max(x))} if x else {'count':0}
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args();out=args.out
    if out.exists():raise FileExistsError('Use a fresh output directory; previous results are immutable')
    spec=json.loads((ROOT/'config/mobile-yamnet.json').read_text(encoding='utf-8'));candidate=ROOT/spec['destination']
    if sha(candidate)!=spec['sha256']:raise RuntimeError('Candidate model checksum mismatch')
    manifest=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))
    # Fixed source scope: every registered recording except the discontinued bicycle-bell branch.
    sources=[c for c in manifest['clips'] if c['category']!='bicycle_bell']
    for source in sources:
        if sha(ROOT/source['file'])!=source['sha256']:raise RuntimeError('Source hash mismatch: '+source['id'])
    out.mkdir(parents=True);write(out/'protocol.json',{'score_abs_tolerance':TOLERANCE,'source_scope':'all registered clips except bicycle_bell','waveform':'soundfile decode, mono arithmetic mean, full-file resample to 44100, then exact 42998-sample windows/hop21168; both models share the same 15600-float32 resampled waveform','eof':'zero pad only last context; real and padded frame counts recorded','amplitude':'only peak overflow reduction, shared across both runtimes','timing':'whole local predict wrapper including tensor input/output copies; not acoustic or device response','accuracy':'not measured; source-level author labels not independently audited','order':'alternating Keras-first and Lite-first by global window index','warmup':5,'model_changed':False,'tolerance_is_not_semantic_acceptance':True})
    write(out/'research-policy.json',{'public_export_allowed':True,'reason':'all source bytes matched registered manifest; numerical results only, no audio copied'})
    from yamnet_backend import Yamnet
    model=Yamnet();tf=model.tf
    with zipfile.ZipFile(candidate) as z:labels=z.read('yamnet_label_list.txt').decode('utf-8-sig').splitlines()
    if labels!=list(model.names):raise RuntimeError('Candidate and original class orders differ')
    lite=tf.lite.Interpreter(model_path=str(candidate),num_threads=1);lite.allocate_tensors()
    inputs=lite.get_input_details();outputs=[d for d in lite.get_output_details() if int(d['shape'][-1])==521]
    if len(inputs)!=1 or np.prod(inputs[0]['shape'])!=15600 or inputs[0]['dtype']!=np.float32 or len(outputs)!=1:raise RuntimeError('Unexpected candidate I/O; no automatic tensor guessing')
    i,o=inputs[0],outputs[0]
    def predict_lite(x):
        lite.set_tensor(i['index'],x.reshape(i['shape']));lite.invoke();y=lite.get_tensor(o['index']).reshape(-1)
        if y.shape!=(521,) or not np.isfinite(y).all():raise RuntimeError('Invalid Lite scores')
        return y
    for _ in range(5):model.scores(np.zeros(15600,np.float32));predict_lite(np.zeros(15600,np.float32))
    write(out/'provenance.json',{'candidate_sha256':sha(candidate),'candidate_revision':spec['revision'],'original_manifest_sha256':sha(ROOT/'vendor/yamnet-manifest.json'),'dataset_manifest_sha256':sha(ROOT/'samples/dataset/manifest.json'),'script_sha256':sha(Path(__file__)),'tensorflow':tf.__version__,'tf_intra_threads':1,'tf_inter_threads':1,'lite_threads':1,'lite_default_delegates':'TensorFlow Lite default enabled; consult stderr (XNNPACK may be used)','input_shape':i['shape'].tolist(),'output_shape':o['shape'].tolist(),'label_count':len(labels),'source_count':len(sources),'source_groups':len(set(s['source_group'] for s in sources))})
    write(out/'sources.json',[{k:c.get(k) for k in ('id','source_group','category','file','sha256','source_url','license','license_url','manually_audited_target_presence')} for c in sources])
    errors=[];threshold_changes=0;keras_times=[];lite_times=[];per_source=[];count=0
    with (out/'windows.csv').open('w',newline='',encoding='utf-8') as f:
        fields=['source_id','input_end_frame','real_frames_in_context','padded_frames','input_pcm_sha256','scale','all_521_max_abs_error','keras_ms','lite_ms','keras_siren','lite_siren','keras_horn','lite_horn','threshold_035_changed']
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for source in sources:
            x,sr=sf.read(ROOT/source['file'],dtype='float32',always_2d=True)
            if not 0<len(x)<=sr*600 or x.shape[1] not in (1,2) or not np.isfinite(x).all():raise RuntimeError('Invalid bounded source')
            x=x.mean(axis=1);g=math.gcd(sr,RATE);x=resample_poly(x,RATE//g,sr//g).astype(np.float32)
            end=WINDOW+max(0,math.ceil((len(x)-WINDOW)/HOP))*HOP;local=[]
            for finish in range(WINDOW,end+1,HOP):
                start=finish-WINDOW;real=max(0,min(finish,len(x))-start);block=np.zeros(WINDOW,np.float32);block[:real]=x[start:start+real]
                wave=resample_poly(block,160,441).astype(np.float32)[:15600];wave,scale=classifier_range(wave)
                results={};durations={}
                for name,fn in ([('keras',model.scores),('lite',predict_lite)] if count%2==0 else [('lite',predict_lite),('keras',model.scores)]):
                    before=time.perf_counter();results[name]=fn(wave);durations[name]=(time.perf_counter()-before)*1000
                a,b=results['keras'],results['lite'];error=float(np.max(np.abs(a-b)));changed=bool(np.any((a[[390,302]]>=.35)!=(b[[390,302]]>=.35)))
                errors.append(error);local.append(error);keras_times.append(durations['keras']);lite_times.append(durations['lite']);threshold_changes+=changed;count+=1
                writer.writerow(dict(zip(fields,[source['id'],finish,real,WINDOW-real,hashlib.sha256(wave.tobytes()).hexdigest(),scale,error,durations['keras'],durations['lite'],float(a[390]),float(b[390]),float(a[302]),float(b[302]),changed])))
            f.flush();per_source.append({'id':source['id'],'windows':len(local),'max_abs_error':max(local)});write(out/'status.json',{'complete':False,'completed_sources':len(per_source),'windows':count,'microphone_opened':False,'output_opened':False})
    summary={'complete':True,'numerical_tolerance_passed':max(errors)<=TOLERANCE,'tolerance':TOLERANCE,'max_abs_error':max(errors),'windows':count,'source_recordings':len(sources),'independent_source_groups':len(set(s['source_group'] for s in sources)),'threshold_035_window_decision_changes':threshold_changes,'keras_wrapper_ms':stats(keras_times),'lite_wrapper_ms':stats(lite_times),'per_source':per_source,'accuracy_or_recall':'not measured','microphone_opened':False,'physical_output_opened':False,'desktop_baseline_changed':False}
    write(out/'summary.json',summary);write(out/'status.json',{'complete':True,'numerical_tolerance_passed':summary['numerical_tolerance_passed'],'windows':count});print(json.dumps({k:v for k,v in summary.items() if k!='per_source'},indent=2))
if __name__=='__main__':main()
