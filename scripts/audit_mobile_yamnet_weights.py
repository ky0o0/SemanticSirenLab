"""Structural and final-kernel audit; no inference or weight modification/export."""
import argparse,collections,hashlib,importlib.metadata,importlib.util,json
from pathlib import Path
import h5py,numpy as np
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():raise FileExistsError('Preserve audit')
    schema=Path(importlib.metadata.distribution('tensorflow-cpu').locate_file('tensorflow/lite/python/schema_py_generated.py'))
    spec=importlib.util.spec_from_file_location('lab_schema',schema);s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
    asset=json.loads((ROOT/'config/mobile-yamnet.json').read_text());blob=(ROOT/asset['destination']).read_bytes()
    if hashlib.sha256(blob).hexdigest()!=asset['sha256']:raise ValueError('Candidate hash')
    original=ROOT/'vendor/yamnet/yamnet.h5';original_hash=hashlib.sha256(original.read_bytes()).hexdigest();official=json.loads((ROOT/'vendor/yamnet-manifest.json').read_text());known=next(f['sha256'] for f in official['files'] if f['file']=='yamnet.h5')
    if original_hash!=known:raise ValueError('Original weight hash')
    model=s.Model.GetRootAsModel(blob,0);graph=model.Subgraphs(0);op_names={v:k for k,v in vars(s.BuiltinOperator).items() if isinstance(v,int)};ops=[]
    for i in range(graph.OperatorsLength()):
        op=graph.Operators(i);code=model.OperatorCodes(op.OpcodeIndex());ops.append(op_names.get(code.BuiltinCode(),str(code.BuiltinCode())))
    comparisons=[]
    with h5py.File(original,'r') as f:
        reference=f['logits/logits/kernel:0'][...].T
        for i in range(graph.TensorsLength()):
            t=graph.Tensors(i);shape=tuple(t.Shape(j) for j in range(t.ShapeLength()));b=model.Buffers(t.Buffer())
            if shape!=(521,1024) or not b.DataLength():continue
            if t.Type()!=s.TensorType.INT8:continue
            q=t.Quantization();scales=np.array([q.Scale(j) for j in range(q.ScaleLength())]);zeros=np.array([q.ZeroPoint(j) for j in range(q.ZeroPointLength())]);data=np.frombuffer(b.DataAsNumpy().tobytes(),dtype=np.int8).reshape(shape).astype(np.float64)
            reshape=[1]*len(shape);reshape[q.QuantizedDimension()]=len(scales);decoded=(data-zeros.reshape(reshape))*scales.reshape(reshape);diff=decoded-reference
            comparisons.append({'tensor_name':t.Name().decode(),'shape':list(shape),'quantization_axis':q.QuantizedDimension(),'scale_count':len(scales),'mean_abs_difference':float(np.mean(np.abs(diff))),'max_abs_difference':float(np.max(np.abs(diff))),'relative_l2_error':float(np.linalg.norm(diff)/np.linalg.norm(reference)),'cosine_similarity':float(np.vdot(decoded,reference)/np.linalg.norm(decoded)/np.linalg.norm(reference))})
    result={'candidate_sha256':asset['sha256'],'original_h5_sha256':original_hash,'operator_counts':dict(collections.Counter(ops)),'first_12_operators':ops[:12],'last_12_operators':ops[-12:],'final_classifier_kernel_comparisons':comparisons,'inference_run':False,'weights_modified_or_exported':False,'interpretation':'Only the final 521x1024 kernel is dequantized in local RAM for comparison. This cannot establish equality of every weight, frontend or entire function; structural facts alone do not assign the cause of score differences.'}
    a.out.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
