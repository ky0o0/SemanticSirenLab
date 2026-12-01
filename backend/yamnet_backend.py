"""Optional official YAMNet classifier, isolated from the PyTorch environment. Never emits audio."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1'
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
os.environ.setdefault('TF_NUM_INTRAOP_THREADS','1')
os.environ.setdefault('TF_NUM_INTEROP_THREADS','1')
import argparse,csv,hashlib,json,math,struct,sys,time
from pathlib import Path
import numpy as np
import psutil
import soundfile as sf
from scipy.signal import resample_poly

ROOT=Path(__file__).resolve().parents[1]
RATE,WINDOW,HOP=16000,15600,7680
INDICES={'siren':390,'car_horn':302,'bicycle_bell':198}

class Yamnet:
    def __init__(self):
        started=time.perf_counter()
        manifest=json.loads((ROOT/'vendor/yamnet-manifest.json').read_text(encoding='utf-8'))
        folder=ROOT/'vendor/yamnet'
        for asset in manifest['files']:
            if hashlib.sha256((folder/asset['file']).read_bytes()).hexdigest()!=asset['sha256']:raise RuntimeError('Official YAMNet asset hash mismatch: '+asset['file'])
        assets_done=time.perf_counter()
        import tensorflow as tf
        framework_done=time.perf_counter()
        tf.config.set_visible_devices([],'GPU')
        tf.config.threading.set_intra_op_parallelism_threads(1);tf.config.threading.set_inter_op_parallelism_threads(1)
        sys.path.insert(0,str(folder));import params,yamnet
        self.tf=tf;self.model=yamnet.yamnet_frames_model(params.Params());self.model.load_weights(str(folder/'yamnet.h5'))
        self.names=yamnet.class_names(str(folder/'yamnet_class_map.csv'))
        if self.names[198]!='Bicycle bell' or self.names[390]!='Siren':raise RuntimeError('Unexpected official class order')
        self.predict=tf.function(lambda x:self.model(x,training=False)[0],input_signature=[tf.TensorSpec([WINDOW],tf.float32)])
        ready=time.perf_counter()
        self.scores(np.zeros(WINDOW,np.float32))
        done=time.perf_counter()
        self.startup_timings={'model_init_including_first_inference_ms':(done-started)*1000,'assets_ms':(assets_done-started)*1000,'framework_import_ms':(framework_done-assets_done)*1000,'graph_weights_ms':(ready-framework_done)*1000,'first_inference_ms':(done-ready)*1000}
    def scores(self,audio):
        if audio.shape!=(WINDOW,) or audio.dtype!=np.float32 or not np.isfinite(audio).all():raise ValueError('Expected finite float32 mono [15600]')
        if np.max(np.abs(audio))>1.00001:raise ValueError('Classifier input must be in [-1,1]; rescale explicitly and record it')
        result=self.predict(audio).numpy()
        if result.shape!=(1,521) or not np.isfinite(result).all():raise RuntimeError('Invalid classifier output')
        return result[0]

def read_exact(stream,n):
    data=bytearray(n);view=memoryview(data);offset=0
    while offset<n:
        count=stream.readinto(view[offset:])
        if not count:raise EOFError('Parent stream closed')
        offset+=count
    return data

def worker():
    model=Yamnet();source=sys.stdin.buffer;sink=sys.stdout.buffer;process=psutil.Process();process.cpu_percent()
    sink.write(b'YB01'+struct.pack('>iii',WINDOW,RATE,198));sink.flush()
    while True:
        command,=struct.unpack('>i',read_exact(source,4))
        if command==3:return
        if command!=1:raise ValueError('Invalid YAMNet command')
        sequence,=struct.unpack('>q',read_exact(source,8));audio=np.frombuffer(read_exact(source,WINDOW*4),dtype='<f4')
        t=time.perf_counter();scores=model.scores(audio);elapsed=(time.perf_counter()-t)*1000
        sink.write(struct.pack('>qdddddd',sequence,elapsed,process.cpu_percent(),process.memory_info().rss,*[float(scores[INDICES[n]]) for n in ('siren','car_horn','bicycle_bell')]));sink.flush()

def classify_file(path,out):
    if out.exists() and any(out.iterdir()):raise FileExistsError('Use a new classifier output directory')
    info=sf.info(path)
    if info.duration<=0 or info.duration>600 or info.channels not in (1,2):raise ValueError('Expected mono/stereo recording of 0..600 seconds')
    audio,rate=sf.read(path,dtype='float32',always_2d=True)
    if not np.isfinite(audio).all():raise ValueError('Nonfinite input')
    mono=audio.mean(axis=1);g=math.gcd(rate,RATE);mono=resample_poly(mono,RATE//g,rate//g).astype(np.float32)
    from preprocessing import classifier_range
    mono,common_scale=classifier_range(mono)
    model=Yamnet();rows=[];process=psutil.Process();cpu_start=time.process_time();start=time.perf_counter()
    count=max(1,int(math.ceil(max(0,len(mono)-WINDOW)/HOP))+1)
    for i in range(count):
        at=i*HOP;valid=min(WINDOW,len(mono)-at);window=np.zeros(WINDOW,np.float32);window[:valid]=mono[at:at+valid]
        t=time.perf_counter();scores=model.scores(window);ms=(time.perf_counter()-t)*1000
        rows.append(dict(window=i,input_start_seconds=at/RATE,input_end_seconds=min(at+WINDOW,len(mono))/RATE,decision_context_end_seconds=(at+WINDOW)/RATE,
                         zero_padded_samples=WINDOW-valid,resample_common_scale=common_scale,model_ms=ms,**{name+'_score':float(scores[index]) for name,index in INDICES.items()}))
    elapsed=time.perf_counter()-start;times=np.array([r['model_ms'] for r in rows]);out.mkdir(parents=True,exist_ok=True)
    with (out/'predictions.csv').open('w',newline='',encoding='utf-8-sig') as file:w=csv.DictWriter(file,list(rows[0]));w.writeheader();w.writerows(rows)
    summary=dict(kind='official YAMNet classification only; no audio separation or notification sound',input_file=str(path.resolve()),input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                 classifier_resample_common_scale=common_scale,frames=len(mono),sample_rate=RATE,context_seconds=.975,feature_patch_seconds=.96,hop_seconds=.48,windows=len(rows),mean_ms=float(times.mean()),p50_ms=float(np.percentile(times,50)),p95_ms=float(np.percentile(times,95)),p99_ms=float(np.percentile(times,99)),max_ms=float(times.max()),
                 cpu_mean_one_core_pct=(time.process_time()-cpu_start)/elapsed*100,rss_end=process.memory_info().rss,
                 score_semantics='independent sigmoid scores; not calibrated probabilities; no verified threshold',class_indices=INDICES,
                 mean_scores={name:float(np.mean([r[name+'_score'] for r in rows])) for name in INDICES},max_scores={name:max(r[name+'_score'] for r in rows) for name in INDICES},
                 precision=None,recall=None,f1=None,false_positive_rate=None,reason_metrics_unavailable='No independently verified semantic labels and held-out threshold supplied',has_extraction_output=False,acoustic_e2e_ms=None)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary))

def main():
    p=argparse.ArgumentParser();p.add_argument('--worker',action='store_true');p.add_argument('--input',type=Path);p.add_argument('--output',type=Path);args=p.parse_args()
    if args.worker:worker()
    elif args.input and args.output:classify_file(args.input,args.output)
    else:p.error('Use --worker or --input FILE --output NEW_DIRECTORY')
if __name__=='__main__':
    try:main()
    except EOFError:pass
