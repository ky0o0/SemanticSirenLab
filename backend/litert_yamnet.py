"""Optional CPU float runtime for the locally validated, unchanged-HDF5 YAMNet export."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='-1'
os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1')
import csv,hashlib,json,time
from importlib.metadata import version
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
class FloatYamnet:
    def __init__(self):
        started=time.perf_counter()
        from ai_edge_litert.interpreter import Interpreter
        framework_done=time.perf_counter()
        if version('ai-edge-litert')!='2.4.1':raise RuntimeError('Validated LiteRT2.4.1 runtime required; do not silently upgrade')
        manifest_path=ROOT/'.runtime/models/yamnet-h5-float.json'
        if not manifest_path.is_file():raise RuntimeError('Run the optional float-model setup first; no candidate or default substitution')
        m=json.loads(manifest_path.read_text(encoding='utf-8'));model=(ROOT/m['model_file']).resolve()
        if not model.is_relative_to((ROOT/'.runtime/models').resolve()):raise RuntimeError('Float model must stay in the project model directory')
        if hashlib.sha256(model.read_bytes()).hexdigest()!=m['model_sha256']:raise RuntimeError('Float model SHA mismatch')
        original=json.loads((ROOT/'vendor/yamnet-manifest.json').read_text(encoding='utf-8'));assets={f['file']:f['sha256'] for f in original['files']}
        if m['source_h5_sha256']!=assets['yamnet.h5'] or m.get('quantization_requested') is not False or m.get('numerical_control_passed') is not True or m.get('frontend_implementation')!='original_official_graph' or m.get('cross_runtime_validation_passed') is not True:raise RuntimeError('Validated original-graph float provenance required; downloaded quantized or superseded compatibility artifacts are not accepted')
        labels=ROOT/'vendor/yamnet/yamnet_class_map.csv'
        if hashlib.sha256(labels.read_bytes()).hexdigest()!=assets['yamnet_class_map.csv']:raise RuntimeError('Official class map SHA mismatch')
        with labels.open(encoding='utf-8',newline='') as f:rows=list(csv.DictReader(f))
        self.names=[r['display_name'] for r in rows]
        if len(rows)!=521 or [int(r['index']) for r in rows]!=list(range(521)) or self.names[390]!='Siren' or self.names[302]!='Vehicle horn, car horn, honking':raise RuntimeError('Unexpected warning class map')
        self.interpreter=Interpreter(model_path=str(model),num_threads=1);self.interpreter.allocate_tensors()
        inputs=self.interpreter.get_input_details();outputs=[d for d in self.interpreter.get_output_details() if tuple(d['shape'])==(1,521)]
        if len(inputs)!=1 or tuple(inputs[0]['shape'])!=(15600,) or inputs[0]['dtype']!=np.float32 or len(outputs)!=1 or outputs[0]['dtype']!=np.float32:raise RuntimeError('Unexpected float-model I/O')
        for detail in self.interpreter.get_tensor_details():
            if detail['dtype'] in (np.int8,np.uint8,np.int16) or len(detail['quantization_parameters']['scales']):raise RuntimeError('Quantized tensor found in the float-only runtime')
        self.input_index=inputs[0]['index'];self.output_index=outputs[0]['index'];self.provenance=m
        ready=time.perf_counter()
        self.scores(np.zeros(15600,np.float32))
        done=time.perf_counter()
        self.startup_timings={'model_init_including_first_inference_ms':(done-started)*1000,'framework_import_ms':(framework_done-started)*1000,'assets_interpreter_ms':(ready-framework_done)*1000,'first_inference_ms':(done-ready)*1000}
    def scores(self,audio):
        if audio.shape!=(15600,) or audio.dtype!=np.float32 or not np.isfinite(audio).all() or np.max(np.abs(audio))>1.00001:raise ValueError('Expected finite float32 mono15600 in [-1,1]')
        self.interpreter.set_tensor(self.input_index,audio);self.interpreter.invoke();result=self.interpreter.get_tensor(self.output_index)[0]
        if result.shape!=(521,) or not np.isfinite(result).all() or np.any((result<0)|(result>1)):raise RuntimeError('Invalid actual sigmoid output')
        return result
