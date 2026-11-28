"""Metrics only for explicitly verified interval labels; threshold fit never sees held-out rows."""
import argparse,csv,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TARGETS=('siren','car_horn','bicycle_bell')
def confusion(labels,scores,threshold):
    tp=sum(y and s>=threshold for y,s in zip(labels,scores));fp=sum(not y and s>=threshold for y,s in zip(labels,scores));fn=sum(y and s<threshold for y,s in zip(labels,scores));tn=len(labels)-tp-fp-fn
    ratio=lambda a,b:a/b if b else None
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn),false_positive_rate=ratio(fp,fp+tn),false_negative_rate=ratio(fn,fn+tp))
def evaluate(rows):
    approved=[r for r in rows if str(r.get('human_verified','')).lower() in ('true','1')]
    if not approved:raise ValueError('No human-verified labels. Author class metadata is not enough for verified event metrics.')
    groups={};ids=set();by_target={name:[] for name in TARGETS}
    for r in approved:
        group=r['source_group'];split=r['split'];key=(r['interval_id'],r['target'])
        if split not in ('parameter_selection','held_out') or r['target'] not in TARGETS:raise ValueError('Invalid split/target')
        if group in groups and groups[group]!=split:raise ValueError('Source-group leakage across splits')
        groups[group]=split
        if key in ids:raise ValueError('Duplicate interval/target')
        ids.add(key)
        if str(r['present']) not in ('0','1'):raise ValueError('Verified present must be 0 or 1')
        score=float(r['score'])
        if not math.isfinite(score) or not 0<=score<=1:raise ValueError('Expected finite raw sigmoid score')
        if not r.get('annotator') or not r.get('label_protocol'):raise ValueError('Verified labels require annotator and protocol')
        by_target[r['target']].append(r|dict(y=int(r['present']),s=score))
    report={}
    for target,data in by_target.items():
        if not data:continue
        train=[r for r in data if r['split']=='parameter_selection'];test=[r for r in data if r['split']=='held_out']
        if any({r['y'] for r in subset}!={0,1} for subset in (train,test)):raise ValueError('Both classes required in selection and held-out data for '+target)
        thresholds=sorted({0.0,1.0000001,*[r['s'] for r in train]})
        # F1 tie: fewer false positives, then higher threshold. No held-out fitting.
        ranked=[]
        for t in thresholds:
            m=confusion([r['y'] for r in train],[r['s'] for r in train],t);ranked.append(((m['f1'] if m['f1'] is not None else -1,-m['fp'],t),t,m))
        _,threshold,selection=max(ranked,key=lambda a:a[0]);held=confusion([r['y'] for r in test],[r['s'] for r in test],threshold)
        report[target]=dict(threshold=threshold,selection=selection,held_out=held,selection_intervals=len(train),held_out_intervals=len(test),selection_groups=len({r['source_group'] for r in train}),held_out_groups=len({r['source_group'] for r in test}),
                            note='Interval/window-aggregate criterion, not object separation quality or traffic-safety probability. Correlated intervals require group-aware uncertainty analysis.')
    return dict(results=report,verified_rows=len(approved),unverified_rows_excluded=len(rows)-len(approved),source_group_overlap=0)
def template(out):
    clips=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips'];rows=[]
    for clip in clips:
        group=clip['source_group'];split='parameter_selection' if int(hashlib.sha256(group.encode()).hexdigest()[:8],16)%2==0 else 'held_out'
        for target in TARGETS:rows.append(dict(interval_id=clip['id']+'-first5s',clip_id=clip['id'],source_group=group,source_sha256=clip['sha256'],start_seconds=0,end_seconds=min(5,clip['seconds']),target=target,present='',human_verified=False,annotator='',label_protocol='',split=split,score='',author_label_hint=','.join(clip.get('traffic_target_types_from_source',[]))))
    with out.open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--labels',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--template',action='store_true');a=p.parse_args()
    if a.output.exists():raise FileExistsError('Existing annotation or evaluation preserved')
    if a.template:template(a.output)
    else:
        with a.labels.open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
        a.output.write_text(json.dumps(evaluate(rows),indent=2),encoding='utf-8')
