"""Exact linear-margin accounting on saved E115 test results; no fit or AI inference."""
import csv
import hashlib
import io
import json
from pathlib import Path
import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[1]


def read(p):return json.loads(p.read_text())
def table(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def main():
    source=ROOT/'research/data/traffic-head-e115'
    predictions=table(source/'predictions.csv');splits=table(source/'split.csv')
    classes=['other_metadata','car_horn','siren']
    cp=ROOT/'.runtime/traffic-head-e115/training-safe.pt'
    state=torch.load(cp,map_location='cpu',weights_only=True)
    w=state['best']['weight'].numpy().astype(np.float64);b=state['best']['bias'].numpy().astype(np.float64)
    with np.load(ROOT/'.runtime/traffic-head-e115/features.npz',allow_pickle=False) as z:x=z['features'].copy()
    # Reproduce original float32 training normalization, then account in float64.
    norm=((x-state['means'].numpy())/state['std'].numpy()).astype(np.float64)
    labels=table(ROOT/'vendor/yamnet/yamnet_class_map.csv')
    assert len(labels)==521
    rows=[];cases=[]
    for prediction in predictions:
        if prediction['partition']!='test':continue
        i=next(i for i,r in enumerate(splits) if r['source_id']==prediction['source_id'])
        logits=w@norm[i]+b;winner=int(logits.argmax());truth=classes.index(prediction['training_category'])
        assert classes[winner]==prediction['prediction']
        alternative=truth if winner!=truth else max((j for j in range(3) if j!=winner),key=lambda j:logits[j])
        terms=(w[winner]-w[alternative])*norm[i];bias=float(b[winner]-b[alternative])
        margin=float(logits[winner]-logits[alternative]);reconstructed=float(terms.sum()+bias)
        assert abs(margin-reconstructed)<1e-10
        ex=np.exp(logits-logits.max());p=ex/ex.sum()
        error=max(abs(float(prediction[c+'_score'])-p[j]) for j,c in enumerate(classes))
        assert error<1e-5
        order=np.argsort(-np.abs(terms))[:10]
        for rank,index in enumerate(order,1):
            label=labels[int(index)%521]
            rows.append(dict(source_id=prediction['source_id'],category_metadata=prediction['category_metadata'],
                winner=classes[winner],compared_to=classes[alternative],rank=rank,
                pooling='mean' if index<521 else 'max',yamnet_index=int(index)%521,
                yamnet_display_name=label['display_name'],standardized_feature=float(norm[i,index]),
                coefficient_difference=float(w[winner,index]-w[alternative,index]),logit_margin_contribution=float(terms[index])))
        cases.append(dict(source_id=prediction['source_id'],category_metadata=prediction['category_metadata'],
            label=prediction['training_category'],prediction=classes[winner],compared_to=classes[alternative],
            bias_contribution=bias,logit_margin=margin,reconstructed_margin=reconstructed,
            saved_softmax_max_error=float(error),correct_metadata_category=winner==truth))
    out=ROOT/'research/data/head-explanation-e116';out.mkdir(exist_ok=True)
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)
    (out/'top-contributions.csv').write_text(stream.getvalue(),encoding='utf-8')
    result=dict(complete=True,test_recordings=len(cases),test_source_groups=10,checkpoint_sha256=hashlib.sha256(cp.read_bytes()).hexdigest(),
        new_training_steps=0,new_ai_inferences=0,physical_audio_opened=False,
        explanation='Exact additive accounting for this linear head on clip posterior features. Correlation/proxy evidence only, not a causal acoustic explanation or verified false alarm.',
        cases=cases)
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    bad=[c for c in cases if not c['correct_metadata_category']]
    print(json.dumps(dict(cases=len(cases),incorrect_metadata_cases=bad,top_incorrect_contributions=[r for r in rows if r['source_id'] in {c['source_id'] for c in bad}]),indent=2))


if __name__=='__main__':main()
