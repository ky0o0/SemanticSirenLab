"""Inspect pinned FlatBuffer without importing TensorFlow or executing the graph."""
import argparse,collections,hashlib,importlib.metadata,importlib.util,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--provenance',type=Path);a=p.parse_args()
    if a.out.exists():raise FileExistsError('Preserve previous inspection')
    if a.provenance:
        provenance=json.loads(a.provenance.read_text(encoding='utf-8'));asset={'destination':provenance['exported_model_relative_path'],'sha256':provenance['exported_model_sha256']}
    else:asset=json.loads((ROOT/'config/mobile-yamnet.json').read_text(encoding='utf-8'))
    path=ROOT/asset['destination'];blob=path.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=asset['sha256']:raise RuntimeError('Pinned model hash mismatch')
    schema=None
    for package in ('tensorflow-cpu','tensorflow-intel','tensorflow'):
        try:
            candidate=Path(importlib.metadata.distribution(package).locate_file('tensorflow/lite/python/schema_py_generated.py'))
            if candidate.is_file():schema=candidate;break
        except importlib.metadata.PackageNotFoundError:pass
    if schema is None:raise RuntimeError('Use the existing isolated YAMNet environment with TensorFlow FlatBuffer schema')
    spec=importlib.util.spec_from_file_location('lab_tflite_schema',schema);s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
    model=s.Model.GetRootAsModel(blob,0);names={v:k for k,v in vars(s.TensorType).items() if isinstance(v,int)};counts=collections.Counter();stored=collections.Counter();seen=set();inputs=[];outputs=[];quantized=0
    for graph_index in range(model.SubgraphsLength()):
        graph=model.Subgraphs(graph_index)
        for index in range(graph.TensorsLength()):
            tensor=graph.Tensors(index);kind=names.get(tensor.Type(),str(tensor.Type()));counts[kind]+=1;buffer_id=tensor.Buffer();buffer=model.Buffers(buffer_id)
            if buffer.DataLength() and buffer_id not in seen:stored[kind]+=buffer.DataLength();seen.add(buffer_id)
            q=tensor.Quantization()
            if q is not None and q.ScaleLength():quantized+=1
        def desc(index):
            t=graph.Tensors(index);return {'dtype':names.get(t.Type(),str(t.Type())),'shape':[t.Shape(i) for i in range(t.ShapeLength())]}
        inputs.extend(desc(graph.Inputs(i)) for i in range(graph.InputsLength()));outputs.extend(desc(graph.Outputs(i)) for i in range(graph.OutputsLength()))
    result={'sha256':asset['sha256'],'model_bytes':len(blob),'subgraphs':model.SubgraphsLength(),'tensor_counts_by_dtype':dict(counts),'unique_constant_buffer_bytes_by_tensor_dtype':dict(stored),'tensors_with_quantization_scales':quantized,'inputs':inputs,'outputs':outputs,'tensorflow_imported':False,'inference_run':False,'interpretation':'Float32 I/O does not imply every stored weight is float32. Integer constants also include shape/index data; quantization scales and stored dtypes must be interpreted together. No graph or model weights were changed.'}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
