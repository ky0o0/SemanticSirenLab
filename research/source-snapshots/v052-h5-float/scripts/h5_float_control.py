"""Same-HDF5 official-compatible float export control. No training or default-model change."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1'
os.environ.setdefault('TF_NUM_INTRAOP_THREADS','1');os.environ.setdefault('TF_NUM_INTEROP_THREADS','1');os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
import argparse,csv,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np,soundfile as sf,psutil
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from preprocessing import classifier_range
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding='utf-8')
def stats(x):return dict(count=len(x),mean=float(np.mean(x)),p50=float(np.percentile(x,50)),p95=float(np.percentile(x,95)),p99=float(np.percentile(x,99)),max=float(np.max(x)))
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--prior',type=Path,default=ROOT/'experiments/mobile-yamnet-v052');args=p.parse_args();out=args.out
    if out.exists():raise FileExistsError('Fresh experiment directory required')
    if psutil.virtual_memory().available<2*1024**3:raise RuntimeError('At least 2 GiB available RAM required for isolated conversion study')
    prior=args.prior;metadata=json.loads((prior/'provenance.json').read_text());assert json.loads((prior/'status.json').read_text())['complete']
    sources=json.loads((prior/'sources.json').read_text());known={c['id']:c for c in json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']}
    for c in sources:
        if c['id'] not in known or c['sha256']!=known[c['id']]['sha256'] or sha(ROOT/c['file'])!=c['sha256']:raise RuntimeError('Source provenance changed')
    with (prior/'windows.csv').open(encoding='utf-8') as f:prior_rows=list(csv.DictReader(f))
    out.mkdir(parents=True);write(out/'status.json',{'complete':False,'phase':'same-HDF5 float conversion','physical_microphone_opened':False,'physical_output_opened':False})
    tolerance=1e-4
    write(out/'protocol.json',{'purpose':'Separate official artifact differences from frontend and runtime conversion effects using exactly the current official HDF5','tolerance_predeclared':tolerance,'models':['current original Keras','same HDF5 official tflite_compatible Keras','same HDF5 local unquantized Lite export'],'official_export_reference':'https://github.com/tensorflow/models/blob/c14bf9ad91962cf189f9f58db2132c06247fcd53/research/audioset/yamnet/export.py#L125','deviation_from_official_helper':'Use existing tf.saved_model / Lite converter APIs directly to avoid installing tensorflowjs and tensorflow_hub; fixed15600 signature, same three outputs; no optimization/quantization','input_scope':'Reuse every prior registered recording/window; shared waveform SHA must match prior exactly','timing':'alternating three-model wrapper invocation order, five zero-context warmups, one CPU thread; not acoustic response','accuracy':'not measured; no independent reviewed labels','default_backend_changed':False,'original_weights_written':False})
    from yamnet_backend import Yamnet
    baseline=Yamnet();tf=baseline.tf
    sys.path.insert(0,str(ROOT/'vendor/yamnet'));import params,yamnet
    weights=ROOT/'vendor/yamnet/yamnet.h5';original_hash=sha(weights)
    class ExportModule(tf.Module):
        def __init__(self):
            super().__init__();self.core=yamnet.yamnet_frames_model(params.Params(tflite_compatible=True));self.core.load_weights(str(weights));self.core.trainable=False
        @tf.function(input_signature=[tf.TensorSpec([15600],tf.float32,name='waveform')])
        def __call__(self,waveform):
            scores,embeddings,mel=self.core(waveform,training=False)
            return {'predictions':scores,'embeddings':embeddings,'log_mel_spectrogram':mel}
    compatible=ExportModule();predict_compatible=tf.function(lambda x:compatible.core(x,training=False)[0],input_signature=[tf.TensorSpec([15600],tf.float32)])
    export=ROOT/'.runtime/research-models'/('same-h5-float-v052-'+str(int(time.time()*1000)));export.mkdir(parents=True)
    before=time.perf_counter();tf.saved_model.save(compatible,str(export/'saved_model'),signatures={'serving_default':compatible.__call__.get_concrete_function()})
    converter=tf.lite.TFLiteConverter.from_saved_model(str(export/'saved_model'),signature_keys=['serving_default']);converter.optimizations=[];converter.target_spec.supported_ops=[tf.lite.OpsSet.TFLITE_BUILTINS];converter.inference_input_type=tf.float32;converter.inference_output_type=tf.float32
    blob=converter.convert();model_file=export/'yamnet-float.tflite';model_file.write_bytes(blob);conversion_seconds=time.perf_counter()-before
    if sha(weights)!=original_hash:raise RuntimeError('Original HDF5 changed during conversion')
    lite=tf.lite.Interpreter(model_path=str(model_file),num_threads=1);lite.allocate_tensors();inputs=lite.get_input_details();outputs=[d for d in lite.get_output_details() if len(d['shape']) and int(d['shape'][-1])==521]
    if len(inputs)!=1 or np.prod(inputs[0]['shape'])!=15600 or inputs[0]['dtype']!=np.float32 or len(outputs)!=1:raise RuntimeError('Unexpected exported I/O')
    i,o=inputs[0],outputs[0]
    def original(x):return baseline.scores(x)
    def compat(x):return predict_compatible(x).numpy()[0]
    def exported(x):lite.set_tensor(i['index'],x.reshape(i['shape']));lite.invoke();return lite.get_tensor(o['index']).reshape(521)
    functions={'original':original,'compatible':compat,'exported':exported}
    for _ in range(5):
        for fn in functions.values():fn(np.zeros(15600,np.float32))
    provenance={'script_sha256':sha(Path(__file__)),'original_h5_sha256':original_hash,'official_manifest_sha256':sha(ROOT/'vendor/yamnet-manifest.json'),'prior_windows_csv_sha256':sha(prior/'windows.csv'),'exported_model_sha256':sha(model_file),'exported_model_relative_path':model_file.relative_to(ROOT).as_posix(),'exported_model_bytes':len(blob),'export_seconds':conversion_seconds,'tensorflow':tf.__version__,'keras_and_lite_threads':1,'quantization_requested':False,'input_shape':i['shape'].tolist(),'source_count':len(sources),'source_groups':len(set(c['source_group'] for c in sources))}
    write(out/'provenance.json',provenance);write(out/'sources.json',sources);write(out/'research-policy.json',{'public_export_allowed':True,'reason':'Exact registered source hashes, raw numerical comparisons only; locally exported model not redistributed'})
    timings={k:[] for k in functions};errors={k:[] for k in ('original_vs_compatible','compatible_vs_exported','original_vs_exported')};changes={k:0 for k in errors};last_source=None;audio=None
    fields=['source_id','input_end_frame','input_pcm_sha256','original_vs_compatible','compatible_vs_exported','original_vs_exported']+[f'{name}_{suffix}' for name in functions for suffix in ('siren','horn','ms')]
    with (out/'windows.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for index,r in enumerate(prior_rows):
            identifier=r['source_id'];finish=int(r['input_end_frame'])
            if identifier!=last_source:
                audio,sr=sf.read(ROOT/known[identifier]['file'],dtype='float32',always_2d=True);audio=audio.mean(axis=1);g=math.gcd(sr,44100);audio=resample_poly(audio,44100//g,sr//g).astype(np.float32);last_source=identifier
            start=finish-42998;real=max(0,min(finish,len(audio))-start);block=np.zeros(42998,np.float32);block[:real]=audio[start:start+real];wave=resample_poly(block,160,441).astype(np.float32)[:15600];wave,_=classifier_range(wave)
            digest=hashlib.sha256(wave.tobytes()).hexdigest()
            if digest!=r['input_pcm_sha256']:raise RuntimeError('Shared input differs from prior study')
            names=list(functions);names=names[index%3:]+names[:index%3];values={};row={'source_id':identifier,'input_end_frame':finish,'input_pcm_sha256':digest}
            for name in names:
                before=time.perf_counter();v=functions[name](wave);ms=(time.perf_counter()-before)*1000
                if v.shape!=(521,) or not np.isfinite(v).all() or np.any((v<0)|(v>1)):raise RuntimeError('Invalid finite sigmoid scores')
                values[name]=v;timings[name].append(ms);row[name+'_siren']=float(v[390]);row[name+'_horn']=float(v[302]);row[name+'_ms']=ms
            for label,a,b in [('original_vs_compatible','original','compatible'),('compatible_vs_exported','compatible','exported'),('original_vs_exported','original','exported')]:
                e=float(np.max(np.abs(values[a]-values[b])));errors[label].append(e);row[label]=e;changes[label]+=bool(np.any((values[a][[390,302]]>=.35)!=(values[b][[390,302]]>=.35)))
            writer.writerow(row)
            if index%50==0:f.flush();write(out/'status.json',{'complete':False,'phase':'three-way numerical comparison','completed_windows':index+1,'total_windows':len(prior_rows),'physical_microphone_opened':False,'physical_output_opened':False})
    if sha(weights)!=original_hash:raise RuntimeError('Original HDF5 changed')
    summary={'complete':True,'windows':len(prior_rows),'source_recordings':len(sources),'source_groups':len(set(c['source_group'] for c in sources)),'tolerance':tolerance,'all_521_max_abs_error':{k:max(v) for k,v in errors.items()},'numerical_tolerance_passed':{k:max(v)<=tolerance for k,v in errors.items()},'warning_threshold_035_window_changes':changes,'wrapper_ms':{k:stats(v) for k,v in timings.items()},'original_h5_unchanged':True,'default_backend_changed':False,'physical_microphone_opened':False,'physical_output_opened':False,'accuracy':'not measured'}
    write(out/'summary.json',summary);write(out/'status.json',{'complete':True,'windows':len(prior_rows)});print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
