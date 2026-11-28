"""Promote validated original-graph float exports; retain superseded research artifacts."""
import argparse,hashlib,json,math,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    p=argparse.ArgumentParser();p.add_argument('--control',type=Path);p.add_argument('--original-graph-control',type=Path);p.add_argument('--cross-runtime',type=Path,required=True);p.add_argument('--replace-local-research-model',action='store_true');a=p.parse_args()
    if bool(a.control)==bool(a.original_graph_control):p.error('Choose exactly one setup control or original-graph corpus control')
    control=a.original_graph_control or a.control;v=read(control/'provenance.json');s=read(control/'summary.json')
    if a.original_graph_control:
        passed=s['complete'] and s['numerical_tolerance_passed']['original_graph_lite'] and s['threshold_035_window_changes']['original_graph_lite']==0
        maximum=s['maximum_all521_errors']['original_graph_lite'];model_name=v['original_graph_model_relative_path'];digest=v['original_graph_model_sha256'];h5=v['source_h5_sha256'];count=s['total_inputs'];scope='732 recording windows /45 recordings /44 source-ID groups plus7 mathematical vectors'
    else:
        passed=s['complete'] and all(s['numerical_tolerance_passed'].values()) and not any(s['warning_threshold_035_window_changes'].values()) and s['original_h5_unchanged'] and v.get('tflite_compatible_frontend') is False
        maximum=s['all_521_max_abs_error']['original_vs_exported'];model_name=v['exported_model_relative_path'];digest=v['exported_model_sha256'];h5=v['original_h5_sha256'];count=s['windows'];scope=s['scope']
    cross=read(a.cross_runtime)
    if not passed or s['tolerance']!=1e-4 or not math.isfinite(maximum) or maximum>1e-4:raise RuntimeError('Fixed all521 control failed; no promotion')
    if not cross['passed'] or cross['model_sha256']!=digest or cross['source_h5_sha256']!=h5 or cross['tolerance']!=1e-4 or not math.isfinite(cross['maximum_all521_error']) or cross['maximum_all521_error']>1e-4 or cross['threshold_035_changes'] or cross['tensorflow_imported_in_comparison']:raise RuntimeError('Independent-runtime numerical gate failed')
    source=(ROOT/model_name).resolve()
    if not source.is_relative_to((ROOT/'.runtime/research-models').resolve()) or sha(source)!=digest or sha(ROOT/'vendor/yamnet/yamnet.h5')!=h5:raise RuntimeError('Source model/checkpoint changed')
    folder=ROOT/'.runtime/models';folder.mkdir(parents=True,exist_ok=True);manifest=folder/'yamnet-h5-float.json'
    if manifest.exists():
        old=read(manifest)
        if old['model_sha256']!=digest:
            if not a.replace_local_research_model:raise RuntimeError('Another research artifact exists; explicit replacement flag required, with archive')
            archive=folder/'archive';archive.mkdir(exist_ok=True);prior=archive/(old['model_sha256']+'.json')
            if not prior.exists():shutil.copyfile(manifest,prior)
    target=folder/('yamnet-h5-float-'+digest+'.tflite')
    if target.exists():
        if sha(target)!=digest:raise RuntimeError('Existing hash-named artifact changed')
    else:shutil.copyfile(source,target)
    record={'model_file':target.relative_to(ROOT).as_posix(),'model_sha256':digest,'source_h5_sha256':h5,'frontend_implementation':'original_official_graph','quantization_requested':False,'numerical_control_passed':True,'control_windows':count,'control_scope':scope,'control_tolerance':1e-4,'control_original_vs_exported_max_abs_error':maximum,'cross_runtime_validation_passed':True,'cross_runtime_max_all521_error':cross['maximum_all521_error'],'cross_runtime_validation_sha256':sha(a.cross_runtime),'model_kind':'Locally compiled original official HDF5 graph; no training/quantization; not the downloaded mobile asset','runtime':'ai-edge-litert2.4.1 CPU one thread','default_backend_changed':False}
    temp=manifest.with_suffix('.json.partial');temp.write_text(json.dumps(record,indent=2),encoding='utf-8');os.replace(temp,manifest)
    print(json.dumps({'promoted_original_graph_research_model':True,'sha256':digest,'prior_model_retained':True,'default_backend_changed':False}))
if __name__=='__main__':main()
