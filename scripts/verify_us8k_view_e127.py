"""Independent set/union-policy and source-time interval checks, no audio/AI."""
import argparse,csv,hashlib,json
from collections import defaultdict
from pathlib import Path
from lineage_guard_e125 import audit
ROOT=Path(__file__).resolve().parents[1]


def verify():
    original=ROOT/'.runtime/us8k-e126/UrbanSound8K.csv'
    assert hashlib.md5(original.read_bytes()).hexdigest()=='5015c37ce7d54c0bb8cd40a0b5ee2074'
    with original.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    byid=defaultdict(list)
    for row in rows:byid['freesound:'+row['fsID']].append(row)
    conflicts={sid for sid,part in byid.items() if len({r['fold'] for r in part})>1}
    known=set()
    for rel in ['research/data/new-source-float-v053/sources.json','samples/dataset/manifest.json','research/data/japan-candidates-e123/sources.json']:
        d=json.loads((ROOT/rel).read_text(encoding='utf-8'));clips=d if isinstance(d,list) else d['clips']
        for clip in clips:
            sid=clip.get('source_id',clip.get('source_group',''))
            if sid.startswith('freesound:'):known.add(sid)
    edges=json.loads((ROOT/'research/data/lineage-guard-e125/known-edges.json').read_text(encoding='utf-8'))
    # Independent E125 union-component implementation, rather than E127's BFS.
    assignments=[dict(study='INDEPENDENT-METADATA-CHECK-NO-TRAINING',item=sid,role='reserved') for sid in sorted(known|set(byid))]
    components=audit(assignments,edges)['assignment_components']
    identity={r['item']:r['component_sha256'] for r in components}
    used={identity[sid] for sid in known}
    blocked=conflicts|{sid for sid in byid if identity[sid] in used}
    expected=[r for r in rows if 'freesound:'+r['fsID'] not in blocked]
    local_view=ROOT/'.runtime/us8k-e127/retained-metadata.csv'
    with local_view.open(encoding='utf-8',newline='') as f:observed=list(csv.DictReader(f))
    assert observed==expected
    summary=json.loads((ROOT/'research/data/us8k-view-e127/summary.json').read_text(encoding='utf-8'))
    assert len(expected)==summary['retained_rows'] and len(blocked)==summary['excluded_source_ids']
    assert hashlib.sha256(local_view.read_bytes()).hexdigest()==summary['local_view_sha256']
    recorded=json.loads((ROOT/'research/data/us8k-view-e127/cross-fold-source-time.json').read_text(encoding='utf-8'))
    pair_count=intersections=0
    for saved in recorded:
        part=byid[saved['source_id']];folds=sorted({r['fold'] for r in part});count=positive=0;maximum=0
        for i,fold in enumerate(folds):
            for other in folds[i+1:]:
                for a in [r for r in part if r['fold']==fold]:
                    for b in [r for r in part if r['fold']==other]:
                        start=max(float(a['start']),float(b['start']));end=min(float(a['end']),float(b['end']))
                        overlap=end-start if end>start else 0
                        count+=1;positive+=overlap>0;maximum=max(maximum,overlap)
        assert count==saved['cross_fold_pairs'] and positive==saved['source_time_intersecting_pairs']
        assert abs(maximum-saved['maximum_source_time_intersection_seconds'])<1e-10
        pair_count+=count;intersections+=positive
    return dict(passed=True,retained_rows_exactly_equal_original_filtered_dicts=len(observed),excluded_original_source_ids=len(blocked),
        source_policy_independently_checked_with_union_components=True,cross_fold_source_time_pairs_checked=pair_count,
        metadata_time_intersections=intersections,waveform_identity_or_acoustic_overlap_verified=False,
        actual_model_or_training_calls=0,physical_audio_opened=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve previous verification')
    result=verify();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
