"""Separate post-hoc Siren child coverage, using existing full521 model caches only."""
import csv,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'research/data/target-taxonomy-v054'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    import numpy as np
    edges=read(DEST/'official-edges.json')['selected_classes']['390']['yamnet_supported_descendant_indices'];assert edges==[317,318,319,391]
    plan=DEST/'siren-candidate-plan.json'
    if not plan.exists():write(plan,dict(created_utc=datetime.now(timezone.utc).isoformat(),kind='Post-hoc question from official taxonomy, fixed before family coverage results',baseline=[390],road_candidate=[390,317,318,319],all_descendants_candidate=[390,317,318,319,391],threshold=.35,aggregation='max per-class sigmoid; no calibrated probability',no_new_inference=True,normal_app_unchanged=True,reviewed_events=False))
    root=ROOT/'experiments/new-source-float-v053';sources=read(root/'sources.json');rows=[]
    for source in sources:
        with np.load(root/'checkpoints'/(source['id']+'.npz'),allow_pickle=False) as saved:
            assert str(saved['source_sha256'])==source['sha256'] and str(saved['protocol_sha256'])==sha(root/'protocol.json')
            for i,metadata in enumerate(json.loads(str(saved['rows_json']))):
                if metadata['artificial_zero_frames']:continue
                s=saved['litert'][i];rows.append(dict(source_id=source['id'],source_group=source['source_group'],category_metadata=source['category'],input_end_frame=metadata['input_end_frame'],siren390=float(s[390]),police317=float(s[317]),ambulance318=float(s[318]),fire319=float(s[319]),civil391=float(s[391]),candidate_road_max=float(s[[390,317,318,319]].max()),candidate_all_max=float(s[[390,317,318,319,391]].max())))
    with (DEST/'siren-family-components.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary=[]
    for category in sorted({r['category_metadata'] for r in rows}):
        chosen=[r for r in rows if r['category_metadata']==category];summary.append(dict(category_metadata=category,contexts=len(chosen),source_groups=len({r['source_group'] for r in chosen}),siren390_above035=sum(r['siren390']>=.35 for r in chosen),road_candidate_above035=sum(r['candidate_road_max']>=.35 for r in chosen),all_candidate_above035=sum(r['candidate_all_max']>=.35 for r in chosen),additional_road_contexts=sum(r['siren390']<.35<=r['candidate_road_max'] for r in chosen)))
    write(DEST/'siren-family-summary.json',dict(coverage=summary,contexts=len(rows),new_model_calls=0,labels_reviewed=False,normal_app_unchanged=True,source_script_sha256=sha(Path(__file__)),scope='Score threshold coverage, not detection accuracy or guaranteed emergency-vehicle labels'))
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
