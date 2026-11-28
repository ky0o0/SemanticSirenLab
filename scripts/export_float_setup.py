"""Optional fresh-machine export with synthetic numerical checks. Never trains or plays audio."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['TF_NUM_INTRAOP_THREADS']='1';os.environ['TF_NUM_INTEROP_THREADS']='1';os.environ['TF_CPP_MIN_LOG_LEVEL']='2'
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np,psutil
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--original-graph',action='store_true');a=p.parse_args();out=a.out
    if out.exists():raise FileExistsError('Keep earlier setup checks')
    if psutil.virtual_memory().available<2*1024**3:raise RuntimeError('At least2GiB available RAM needed for optional local conversion')
    from yamnet_backend import Yamnet
    baseline=Yamnet();tf=baseline.tf;sys.path.insert(0,str(ROOT/'vendor/yamnet'));import params,yamnet
    weights=ROOT/'vendor/yamnet/yamnet.h5';original=sha(weights);out.mkdir(parents=True)
    export=ROOT/'.runtime/research-models'/('setup-h5-float-'+str(int(time.time()*1000)));export.mkdir(parents=True)
    class ExportModule(tf.Module):
        def __init__(self):
            super().__init__();self.core=yamnet.yamnet_frames_model(params.Params(tflite_compatible=not a.original_graph));self.core.load_weights(str(weights));self.core.trainable=False
        @tf.function(input_signature=[tf.TensorSpec([15600],tf.float32,name='waveform')])
        def __call__(self,waveform):
            scores,embeddings,mel=self.core(waveform,training=False);return {'predictions':scores,'embeddings':embeddings,'log_mel_spectrogram':mel}
    module=ExportModule();tf.saved_model.save(module,str(export/'saved_model'),signatures={'serving_default':module.__call__.get_concrete_function()})
    converter=tf.lite.TFLiteConverter.from_saved_model(str(export/'saved_model'),signature_keys=['serving_default']);converter.optimizations=[];converter.target_spec.supported_ops=[tf.lite.OpsSet.TFLITE_BUILTINS];converter.inference_input_type=tf.float32;converter.inference_output_type=tf.float32
    target=export/'yamnet-float.tflite';target.write_bytes(converter.convert());lite=tf.lite.Interpreter(model_path=str(target),num_threads=1);lite.allocate_tensors();i=lite.get_input_details()[0];outputs=[d for d in lite.get_output_details() if tuple(d['shape'])==(1,521)]
    if tuple(i['shape'])!=(15600,) or i['dtype']!=np.float32 or len(outputs)!=1:raise RuntimeError('Unexpected float conversion I/O')
    rng=np.random.default_rng(20261129);t=np.arange(15600,dtype=np.float32)/16000
    vectors={'digital_zero':np.zeros(15600,np.float32),'sine_440_low':(.001*np.sin(2*np.pi*440*t)).astype(np.float32),'sine_440':(.1*np.sin(2*np.pi*440*t)).astype(np.float32),'sine_1200':(.3*np.sin(2*np.pi*1200*t)).astype(np.float32),'two_tones':(.2*np.sin(2*np.pi*700*t)+.2*np.sin(2*np.pi*1100*t)).astype(np.float32),'seeded_noise':(rng.standard_normal(15600)*.02).astype(np.float32),'step':np.where(t<.4,0,.1).astype(np.float32)}
    errors=[];changes=0;rows=[];reference_rows=[]
    for name,x in vectors.items():
        reference=baseline.scores(x);lite.set_tensor(i['index'],x);lite.invoke();actual=lite.get_tensor(outputs[0]['index'])[0];error=float(np.max(np.abs(reference-actual)));changed=bool(np.any((reference[[390,302]].astype(np.float64)>=.35)!=(actual[[390,302]].astype(np.float64)>=.35)));errors.append(error);changes+=changed;rows.append({'name':name,'input_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'max_abs_error_all521':error,'threshold_035_changed':changed});reference_rows.append({'name':name,'input_pcm_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'scores':reference.astype(float).tolist()})
    unchanged=sha(weights)==original;passed=max(errors)<=1e-4 and unchanged and changes==0
    write(out/'provenance.json',{'script_sha256':sha(Path(__file__)),'exported_model_relative_path':target.relative_to(ROOT).as_posix(),'exported_model_sha256':sha(target),'original_h5_sha256':original,'tensorflow':tf.__version__,'quantization_requested':False,'tflite_compatible_frontend':not a.original_graph})
    write(out/'reference.json',{'scope':'Mathematical setup vectors only, not accuracy','model_sha256':sha(target),'original_h5_sha256':original,'rows':reference_rows})
    write(out/'summary.json',{'complete':True,'scope':'7 purely mathematical setup vectors; numerical conversion sanity only, no recordings/accuracy','windows':len(vectors),'tolerance':1e-4,'numerical_tolerance_passed':{'original_vs_exported':passed},'warning_threshold_035_window_changes':{'original_vs_exported':changes},'all_521_max_abs_error':{'original_vs_exported':max(errors)},'original_h5_unchanged':unchanged,'vectors':rows,'physical_microphone_opened':False,'physical_output_opened':False})
    print(json.dumps({'setup_numeric_checks_passed':passed,'vectors':len(vectors),'maximum_all521_error':max(errors),'original_h5_unchanged':unchanged}))
    if not passed:raise RuntimeError('Optional conversion failed fixed tolerance; no model activated')
if __name__=='__main__':main()
