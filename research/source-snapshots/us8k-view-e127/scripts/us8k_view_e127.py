"""Source-filtered metadata VIEW only: preserve original folds/labels, no AI/audio.

This custom subset is not the official UrbanSound8K benchmark or proof of unknown
source independence. Full row metadata stays local; only derived counts/reasons
are published. Do not erase short clips to make a975ms classifier look better.
"""
import argparse,csv,hashlib,io,json
from collections import defaultdict
from pathlib import Path
from us8k_metadata_e126 import ROOT,parse,read,write,sha

PROTOCOL=ROOT/'research/protocols/us8k-view-e127.json'
OUT=ROOT/'research/data/us8k-view-e127'
LOCAL=ROOT/'.runtime/us8k-e127'


def expand_known(known,edges):
    graph=defaultdict(set)
    for e in edges:
        graph[e['child']].add(e['parent']);graph[e['parent']].add(e['child'])
    reached=set(known);pending=list(known)
    while pending:
        node=pending.pop()
        for parent in graph[node]-reached:
            reached.add(parent);pending.append(parent)
    return {n for n in reached if n.startswith('freesound:')}


def select(rows,known,edges,conflict_ids):
    expanded=expand_known(known,edges);kept=[];excluded=defaultdict(list);reasons={}
    for row in rows:
        sid=row['source_id'];why=[]
        if sid in known:why.append('known_registry_source_id')
        elif sid in expanded:why.append('known_conservative_lineage_relation')
        if sid in conflict_ids:why.append('same_fsID_in_multiple_original_folds')
        if why:excluded[sid].append(row);reasons[sid]=why
        else:kept.append(row)
    return kept,excluded,reasons


def fingerprints():
    names=['scripts/us8k_view_e127.py','scripts/us8k_metadata_e126.py',
        'research/data/us8k-metadata-e126/summary.json','research/data/lineage-guard-e125/known-edges.json',
        'research/data/new-source-float-v053/sources.json','samples/dataset/manifest.json',
        'research/data/japan-candidates-e123/sources.json']
    return {n:sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve view declaration')
    audit=read(ROOT/'research/data/us8k-metadata-e126/summary.json')
    write(PROTOCOL,dict(purpose='Freeze a custom source-filtered metadata view after E126 found5 same-ID fold conflicts and42 known source IDs',
        timing='After metadata inspection, before computing retained-view counts or cross-fold interval intersections; no audio/model data inspected',
        exclusion='Exclude entire Freesound ID if present in any of3 prior registries, connected via known E125 conservative lineage to them, or listed in E126 same-ID cross-fold conflicts. Apply to every class and every original fold, no score filtering.',
        preserve='Keep every remaining original class label/fold/start/end/salience string. No random resplit or removal of short slices. Do not assign train/val/test, collapse other labels to target-absent, or call this official10fold benchmark.',
        counterexample_followup='For all5 discovered same-ID conflicts, count cross-fold source-time interval intersections. Metadata intervals are source extraction bounds, not proof of identical waveform bytes or within-slice target onset.',
        quality_limits='Known IDs/lineage only; unknown author/pack aliases and upstream pretraining overlap remain. Two new Japanese candidates remain unscored. Published single class is not exhaustive negative ground truth.',
        export='Full filtered original rows only ignored.runtime/us8k-e127. Public derived per-fold counts, whole-source exclusion reasons and conflict observations, no audio/HTML/full original CSV.',
        raw_metadata_sha256=audit['csv_sha256'],hashes=fingerprints(),model_calls=0,physical_audio_opened=False))
    print('Declared whole-source view criteria before retained counts; no train/test or model')


def run():
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints():raise ValueError('Frozen view inputs changed')
    target=OUT/'summary.json'
    if target.exists():
        done=read(target)
        if done['protocol_sha256']!=sha(PROTOCOL) or sha(LOCAL/'retained-metadata.csv')!=done['local_view_sha256']:
            raise ValueError('Saved view missing or changed; preserve existing evidence')
        print('Completed view retained; no reanalysis/model/network');return
    raw=(ROOT/'.runtime/us8k-e126/UrbanSound8K.csv').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==p['raw_metadata_sha256']
    rows=parse(raw);known=set()
    for name in ['research/data/new-source-float-v053/sources.json','samples/dataset/manifest.json','research/data/japan-candidates-e123/sources.json']:
        data=read(ROOT/name);clips=data if isinstance(data,list) else data['clips']
        for clip in clips:
            sid=clip.get('source_id',clip.get('source_group',''))
            if sid.startswith('freesound:'):known.add(sid)
    audit=read(ROOT/'research/data/us8k-metadata-e126/summary.json')
    conflicts=set(audit['source_id_fold_conflicts'])
    kept,excluded,reasons=select(rows,known,read(ROOT/'research/data/lineage-guard-e125/known-edges.json'),conflicts)
    groups=defaultdict(set)
    for r in kept:groups[r['source_id']].add(r['fold'])
    assert all(len(folds)==1 for folds in groups.values())
    byname={r['filename'] for r in kept};physical=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    original_rows=[r for r in physical if r['slice_file_name'] in byname]
    LOCAL.mkdir(parents=True,exist_ok=True);view=LOCAL/'retained-metadata.csv'
    with view.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,physical.fieldnames);writer.writeheader();writer.writerows(original_rows)
    OUT.mkdir(parents=True,exist_ok=True)
    excluded_rows=[dict(source_id=sid,slices=len(part),original_folds=','.join(map(str,sorted({r['fold'] for r in part}))),
        original_classes=','.join(sorted({r['category'] for r in part})),reasons=';'.join(reasons[sid])) for sid,part in sorted(excluded.items())]
    with (OUT/'excluded-sources.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(excluded_rows[0]));w.writeheader();w.writerows(excluded_rows)
    fold_counts=[]
    for fold in range(1,11):
        for category in sorted({r['category'] for r in rows}):
            part=[r for r in kept if r['fold']==fold and r['category']==category]
            fold_counts.append(dict(fold=fold,category=category,retained_slices=len(part),
                retained_source_ids=len({r['source_id'] for r in part}),shorter_than975ms=sum(r['seconds']<.975 for r in part)))
    with (OUT/'fold-class-counts.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(fold_counts[0]));w.writeheader();w.writerows(fold_counts)
    cross=[]
    for sid in sorted(conflicts):
        part=[r for r in rows if r['source_id']==sid];pairs=[]
        for i,a in enumerate(part):
            for b in part[i+1:]:
                if a['fold']!=b['fold']:
                    overlap=max(0,min(a['end'],b['end'])-max(a['start'],b['start']))
                    pairs.append(overlap)
        cross.append(dict(source_id=sid,slices=len(part),classes=sorted({r['category'] for r in part}),
            folds=sorted({r['fold'] for r in part}),cross_fold_pairs=len(pairs),source_time_intersecting_pairs=sum(x>0 for x in pairs),
            maximum_source_time_intersection_seconds=max(pairs,default=0),waveform_identity_verified=False))
    write(OUT/'cross-fold-source-time.json',cross)
    short=[]
    for category in ('car_horn','siren'):
        part=[r for r in kept if r['category']==category]
        short.append(dict(category=category,slices=len(part),source_ids=len({r['source_id'] for r in part}),
            shorter_than975ms=sum(r['seconds']<.975 for r in part),shorter_than480ms=sum(r['seconds']<.480 for r in part)))
    write(target,dict(complete=True,protocol_sha256=sha(PROTOCOL),original_metadata_rows=len(rows),
        retained_rows=len(kept),retained_source_ids=len(groups),excluded_rows=len(rows)-len(kept),excluded_source_ids=len(excluded),
        target_metadata_summary=short,local_view_sha256=sha(view),original_fold_values_retained=True,original_labels_retained=True,
        retained_same_id_fold_conflicts=0,actual_split_or_training=False,official_full_dataset_benchmark=False,
        unknown_alias_or_pretraining_independence_proven=False,negative_labels_exhaustive=False,
        source_audio_downloaded=False,model_calls=0,physical_audio_opened=False))
    print('Saved source-filtered metadata view and5 conflict interval observations; no audio/model')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
