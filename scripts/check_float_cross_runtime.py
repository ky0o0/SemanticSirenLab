"""Seven mathematical full521 comparisons before optional runtime promotion; no audio devices."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['TF_NUM_INTRAOP_THREADS']='1';os.environ['TF_NUM_INTEROP_THREADS']='1';os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vectors():
    import numpy as np
    rng=np.random.default_rng(20261129);t=np.arange(15600,dtype=np.float32)/16000
    return {'digital_zero':np.zeros(15600,np.float32),'sine_440_low':(.001*np.sin(2*np.pi*440*t)).astype(np.float32),'sine_440':(.1*np.sin(2*np.pi*440*t)).astype(np.float32),'sine_1200':(.3*np.sin(2*np.pi*1200*t)).astype(np.float32),'two_tones':(.2*np.sin(2*np.pi*700*t)+.2*np.sin(2*np.pi*1100*t)).astype(np.float32),'seeded_noise':(rng.standard_normal(15600)*.02).astype(np.float32),'step':np.where(t<.4,0,.1).astype(np.float32)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['run','reference','compare'],default='run');p.add_argument('--out',type=Path,required=True);p.add_argument('--provenance',type=Path,required=True);a=p.parse_args();out=a.out
    if a.phase=='run':
        if out.exists():raise FileExistsError('Preserve earlier checks')
        out.mkdir(parents=True)
        phases=[('reference','.venv-yamnet'),('compare','.venv-litert')];existing=a.provenance.parent/'reference.json'
        if existing.is_file():
            meta=json.loads(a.provenance.read_text());saved=json.loads(existing.read_text());expected=meta.get('original_graph_model_sha256') or meta['exported_model_sha256']
            if saved['model_sha256']!=expected or saved['original_h5_sha256']!=sha(ROOT/'vendor/yamnet/yamnet.h5'):raise RuntimeError('Existing numerical reference provenance mismatch')
            shutil.copyfile(existing,out/'reference.json');phases=phases[1:]
        for phase,env in phases:
            result=subprocess.run([str(ROOT/env/'Scripts/python.exe'),'-X','utf8',str(Path(__file__).resolve()),'--phase',phase,'--out',str(out.resolve()),'--provenance',str(a.provenance.resolve())],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=120)
            (ROOT/'.runtime/development'/('cross-runtime-'+phase+'.log')).write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
            if result.returncode:raise RuntimeError('Cross-runtime '+phase+' failed; logs and data retained')
        print((out/'summary.json').read_text(encoding='utf-8'));return
    import numpy as np
    v=json.loads(a.provenance.read_text(encoding='utf-8'));file=ROOT/(v.get('original_graph_model_relative_path') or v['exported_model_relative_path']);expected=v.get('original_graph_model_sha256') or v['exported_model_sha256']
    if sha(file)!=expected:raise RuntimeError('Controlled float model changed')
    if a.phase=='reference':
        sys.path.insert(0,str(ROOT/'backend'));from yamnet_backend import Yamnet
        model=Yamnet();rows=[]
        for name,x in vectors().items():rows.append({'name':name,'input_pcm_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'scores':model.scores(x).astype(float).tolist()})
        (out/'reference.json').write_text(json.dumps({'scope':'Mathematical setup vectors only, not accuracy','model_sha256':expected,'original_h5_sha256':sha(ROOT/'vendor/yamnet/yamnet.h5'),'rows':rows}),encoding='utf-8');return
    from ai_edge_litert.interpreter import Interpreter
    runtime=Interpreter(model_path=str(file),num_threads=1);runtime.allocate_tensors();i=runtime.get_input_details()[0];o=next(t for t in runtime.get_output_details() if tuple(t['shape'])==(1,521));reference=json.loads((out/'reference.json').read_text());rows=[];maximum=0;changes=0
    for r in reference['rows']:
        x=vectors()[r['name']]
        if hashlib.sha256(x.tobytes()).hexdigest()!=r['input_pcm_sha256']:raise RuntimeError('Synthetic inputs differ across environments')
        runtime.set_tensor(i['index'],x);runtime.invoke();scores=runtime.get_tensor(o['index'])[0];old=np.array(r['scores'])
        if scores.shape!=(521,) or old.shape!=(521,) or not np.isfinite(scores).all() or not np.isfinite(old).all():raise RuntimeError('Nonfinite/malformed full521 comparison')
        error=float(np.max(np.abs(scores-old)));changed=bool(np.any((scores[[390,302]].astype(np.float64)>=.35)!=(old[[390,302]]>=.35)));maximum=max(maximum,error);changes+=changed;rows.append({'name':r['name'],'max_error_all521':error,'target_threshold_changed':changed})
    result={'passed':maximum<=1e-4 and changes==0,'scope':'7 mathematical vectors, Keras full521 vs isolated LiteRT2.4.1; not detection accuracy','model_sha256':expected,'source_h5_sha256':reference['original_h5_sha256'],'tolerance':1e-4,'maximum_all521_error':maximum,'threshold_035_changes':changes,'rows':rows,'tensorflow_imported_in_comparison':'tensorflow' in sys.modules,'physical_audio_opened':False,'script_sha256':sha(Path(__file__))}
    (out/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    if not result['passed']:raise RuntimeError('Fixed full521 tolerance failed; optional model not promoted')
if __name__=='__main__':main()
