"""Match original graph vs compatibility graph, same HDF5 and fixed tolerance, no training."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['TF_NUM_INTRAOP_THREADS']='1';os.environ['TF_NUM_INTEROP_THREADS']='1';os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
import argparse,csv,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np,soundfile as sf
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from preprocessing import classifier_range
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def stats(x):return dict(count=len(x),mean=float(np.mean(x)),p50=float(np.percentile(x,50)),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)),max=float(np.max(x)))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out
    if out.exists():raise FileExistsError('Preserve old controls')
    prior=ROOT/'experiments/h5-float-control-v052';sources=json.loads((prior/'sources.json').read_text());known={c['id']:c for c in json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']}
    for c in sources:
        if c['sha256']!=known[c['id']]['sha256'] or sha(ROOT/c['file'])!=c['sha256']:raise RuntimeError('Recording changed')
    original_export=ROOT/'experiments/float-original-graph-setup-v053';new_meta=json.loads((original_export/'provenance.json').read_text());old_meta=json.loads((prior/'provenance.json').read_text())
    if new_meta['tflite_compatible_frontend'] is not False:raise RuntimeError('Expected original unmodified frontend')
    with (prior/'windows.csv').open() as f:reference=list(csv.DictReader(f))
    out.mkdir(parents=True);write(out/'protocol.json',{'tolerance':1e-4,'recording_windows':len(reference),'additional_inputs':'same7 mathematical vectors as failed compatibility setup, not recordings','purpose':'Original official Keras graph with default Params(False) exported to modern built-in Lite operators, compared to previous compatibility-frontend export','weights_changed':False,'default_changed':False,'wrapper_order':'rotate all3 per input; 5 explicit warmups after model initialization','decision_rule':'Siren390/Horn302 float32 scores converted to float64 before >=0.35, matching Java double comparison'})
    from yamnet_backend import Yamnet
    model=Yamnet();tf=model.tf
    def load(meta):
        file=ROOT/meta['exported_model_relative_path']
        if sha(file)!=meta['exported_model_sha256']:raise RuntimeError('Export changed')
        interpreter=tf.lite.Interpreter(model_path=str(file),num_threads=1);interpreter.allocate_tensors();i=interpreter.get_input_details()[0];o=next(d for d in interpreter.get_output_details() if tuple(d['shape'])==(1,521))
        def fn(x):interpreter.set_tensor(i['index'],x);interpreter.invoke();return interpreter.get_tensor(o['index'])[0]
        return fn
    functions={'keras':model.scores,'compat_lite':load(old_meta),'original_graph_lite':load(new_meta)}
    for _ in range(5):
        for f in functions.values():f(np.zeros(15600,np.float32))
    rng=np.random.default_rng(20261129);t=np.arange(15600,dtype=np.float32)/16000
    vectors={'digital_zero':np.zeros(15600,np.float32),'sine_440_low':(.001*np.sin(2*np.pi*440*t)).astype(np.float32),'sine_440':(.1*np.sin(2*np.pi*440*t)).astype(np.float32),'sine_1200':(.3*np.sin(2*np.pi*1200*t)).astype(np.float32),'two_tones':(.2*np.sin(2*np.pi*700*t)+.2*np.sin(2*np.pi*1100*t)).astype(np.float32),'seeded_noise':(rng.standard_normal(15600)*.02).astype(np.float32),'step':np.where(t<.4,0,.1).astype(np.float32)}
    failed_setup=json.loads((ROOT/'experiments/float-setup-validation-v053/summary.json').read_text());expected={r['name']:r['input_sha256'] for r in failed_setup['vectors']}
    items=reference+[dict(source_id='synthetic:'+name,vector_name=name,input_end_frame=42998,input_pcm_sha256=expected[name]) for name in vectors]
    all_errors={k:[] for k in ('compat_lite','original_graph_lite')};target_changes={k:0 for k in all_errors};times={k:[] for k in functions};synthetics=[];last=None;audio=None
    fields=['source_id','input_end_frame','input_pcm_sha256']+[f'{k}_{v}' for k in functions for v in ('siren','horn','ms')]+[f'{k}_all521_max_abs_error' for k in all_errors]
    with (out/'windows.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for index,r in enumerate(items):
            identifier=r['source_id'];end=int(r['input_end_frame'])
            if identifier.startswith('synthetic:'):wave=vectors[r['vector_name']]
            else:
                if identifier!=last:
                    audio,sr=sf.read(ROOT/known[identifier]['file'],dtype='float32',always_2d=True);audio=audio.mean(axis=1);g=math.gcd(sr,44100);audio=resample_poly(audio,44100//g,sr//g).astype(np.float32);last=identifier
                begin=end-42998;count=max(0,min(end,len(audio))-begin);block=np.zeros(42998,np.float32);block[:count]=audio[begin:begin+count];wave=resample_poly(block,160,441).astype(np.float32)[:15600];wave,_=classifier_range(wave)
            digest=hashlib.sha256(wave.tobytes()).hexdigest()
            if digest!=r['input_pcm_sha256']:raise RuntimeError('Input differs from earlier studies')
            names=list(functions);names=names[index%3:]+names[:index%3];values={};row={'source_id':identifier,'input_end_frame':end,'input_pcm_sha256':digest}
            for name in names:
                before=time.perf_counter();v=functions[name](wave);ms=(time.perf_counter()-before)*1000;values[name]=v;times[name].append(ms);row[name+'_siren']=float(v[390]);row[name+'_horn']=float(v[302]);row[name+'_ms']=ms
            diagnostics={}
            for name in all_errors:
                delta=np.abs(values['keras']-values[name]);error=float(np.max(delta));all_errors[name].append(error);target_changes[name]+=bool(np.any((values['keras'][[390,302]].astype(np.float64)>=.35)!=(values[name][[390,302]].astype(np.float64)>=.35)));row[name+'_all521_max_abs_error']=error
                diagnostics[name]={'maximum_error':error,'maximum_error_class':str(model.names[int(np.argmax(delta))]),'siren_error':float(delta[390]),'horn_error':float(delta[302])}
            if identifier.startswith('synthetic:'):synthetics.append({'name':identifier,'input_pcm_sha256':digest,'diagnostics':diagnostics})
            writer.writerow(row)
            if index%100==0:f.flush();write(out/'status.json',{'complete':False,'completed_inputs':index+1,'total_inputs':len(items),'physical_audio_opened':False})
    summary={'complete':True,'recording_windows':len(reference),'synthetic_vectors':len(vectors),'total_inputs':len(items),'source_recordings':len(sources),'source_groups':len(set(c['source_group'] for c in sources)),'tolerance':1e-4,'maximum_all521_errors':{k:max(v) for k,v in all_errors.items()},'numerical_tolerance_passed':{k:max(v)<=1e-4 for k,v in all_errors.items()},'threshold_035_window_changes':target_changes,'wrapper_ms':{k:stats(v) for k,v in times.items()},'synthetic_diagnostics':synthetics,'physical_microphone_opened':False,'physical_output_opened':False,'accuracy':'not measured'}
    write(out/'summary.json',summary);write(out/'provenance.json',{'script_sha256':sha(Path(__file__)),'source_h5_sha256':new_meta['original_h5_sha256'],'compat_model_sha256':old_meta['exported_model_sha256'],'original_graph_model_sha256':new_meta['exported_model_sha256'],'original_graph_model_relative_path':new_meta['exported_model_relative_path'],'tensorflow':tf.__version__});write(out/'sources.json',sources);write(out/'research-policy.json',{'public_export_allowed':True,'reason':'Registered source hashes verified; additional7 are explicitly mathematical signals, not recordings'});write(out/'status.json',{'complete':True,'total_inputs':len(items)});print(json.dumps({k:v for k,v in summary.items() if k!='synthetic_diagnostics'},indent=2))
if __name__=='__main__':main()
