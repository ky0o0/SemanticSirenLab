"""Create blank review sheets or evaluate explicitly reviewed original clips. Never plays audio."""
import argparse,csv,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIELDS=['source_id','sha256','source_group','split','review_method','audited_seconds','siren_present','car_horn_present','reviewer_code','notes']
METHOD='independent_full_clip_listening'
def manifest():return json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']
def template(path,clips):
    # Never prefill truth from source descriptions or overwrite someone's listening notes.
    with path.open('x',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader()
        for c in clips:
            if c['category']=='bicycle_bell':continue
            w.writerow({'source_id':c['id'],'sha256':c['sha256'],'source_group':c['source_group'],'split':'unassigned'})
def audited_reviews(rows,clips):
    known={c['id']:c for c in clips};seen=set();accepted={};group_splits={};excluded=0
    for r in rows:
        identifier=r['source_id']
        if identifier in seen or identifier not in known:raise ValueError('Duplicate/unknown source')
        seen.add(identifier);c=known[identifier]
        if r['sha256']!=c['sha256'] or r['source_group']!=c['source_group']:raise ValueError('Review provenance mismatch')
        split=r['split']
        if split not in ('unassigned','calibration','test','development'):raise ValueError('Invalid split')
        if split!='unassigned':
            if c['source_group'] in group_splits and group_splits[c['source_group']]!=split:raise ValueError('Source group crosses development/calibration/test split')
            group_splits[c['source_group']]=split
        if split!='test':excluded+=1;continue
        if r['review_method']!=METHOD or not r['reviewer_code'].strip():raise ValueError('Test labels require explicit full-clip independent review and reviewer code')
        if not r['audited_seconds'].strip():raise ValueError('Test label coverage missing')
        coverage=float(r['audited_seconds'])
        if not math.isfinite(coverage) or abs(coverage-float(c['seconds']))>.025:raise ValueError('Review must cover the complete original recording (within 25 ms rounding)')
        if any(r[k] not in ('0','1') for k in ('siren_present','car_horn_present')):raise ValueError('Unknown presence is not a negative label')
        accepted[identifier]=r
    return accepted,excluded
def evaluate(reviews,score_rows,clips,threshold,confirm):
    if not .01<=threshold<=.99 or not 1<=confirm<=5:raise ValueError('Invalid prespecified detector rule')
    labels,excluded=audited_reviews(reviews,clips)
    if not labels:raise ValueError('No independently reviewed test clips; accuracy cannot be computed')
    by_source={}
    for row in score_rows:
        if row['source_id'] not in labels:continue
        seq=by_source.setdefault(row['source_id'],[])
        end=int(row['input_end_frame'])
        if (not seq and end!=42998) or (seq and end!=seq[-1][0]+21168):raise ValueError('Missing, unsorted or duplicate exact-grid window endpoints')
        scores=[float(row['siren_score']),float(row['horn_score'])]
        if any(not math.isfinite(x) or not 0<=x<=1 for x in scores):raise ValueError('Invalid measured scores')
        seq.append((end,*scores))
    if set(by_source)!=set(labels):raise ValueError('Missing measured windows for reviewed test clip')
    result={};clip_predictions=[]
    for target,index in [('siren',1),('car_horn',2)]:
        counts={'tp':0,'fp':0,'tn':0,'fn':0}
        for identifier,review in labels.items():
            consecutive=0;predicted=False
            for row in by_source[identifier]:
                consecutive=consecutive+1 if row[index]>=threshold else 0
                predicted|=consecutive>=confirm
            truth=review[target+'_present']=='1';key=('tp' if predicted else 'fn') if truth else ('fp' if predicted else 'tn');counts[key]+=1
            clip_predictions.append({'source_id':identifier,'target':target,'reviewed_presence':truth,'predicted_presence':predicted})
        tp,fp,tn,fn=(counts[k] for k in ('tp','fp','tn','fn'))
        result[target]={**counts,'recall':tp/(tp+fn) if tp+fn else None,'false_negative_fraction':fn/(tp+fn) if tp+fn else None,'false_positive_fraction':fp/(fp+tn) if fp+tn else None,'precision':tp/(tp+fp) if tp+fp else None}
    return {'scope':'original-clip presence against explicit independent full-clip reviews; not event rate, acoustic latency or population accuracy','threshold':threshold,'consecutive_windows':confirm,'test_clips':len(labels),'test_source_groups':len(set(r['source_group'] for r in labels.values())),'excluded_review_rows':excluded,'metrics':result,'predictions':clip_predictions,'event_latency':'not applicable without independently audited event boundaries and causal timestamp protocol','confidence_intervals':'not estimated; recordings within one source group and overlapping windows are dependent','training_overlap':'unknown; cannot establish model-unseen test recordings'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--template',type=Path);p.add_argument('--reviews',type=Path);p.add_argument('--study',type=Path);p.add_argument('--runtime',choices=['keras','lite'],default='keras');p.add_argument('--out',type=Path);p.add_argument('--threshold',type=float,default=.35);p.add_argument('--confirm',type=int,default=2);a=p.parse_args();clips=manifest()
    if a.template:template(a.template,clips);print('Blank review sheet created; no labels or metrics invented');return
    if not(a.reviews and a.study and a.out):p.error('Use --template, or provide --reviews --study --out')
    if a.out.exists():raise FileExistsError('Use a new result path')
    def read(p):return json.loads(p.read_text(encoding='utf-8'))
    if not read(a.study/'status.json').get('complete'):raise ValueError('Incomplete runtime study')
    known={c['id']:c for c in clips};declared=read(a.study/'sources.json')
    for c in declared:
        if c['id'] not in known or c['sha256']!=known[c['id']]['sha256'] or hashlib.sha256((ROOT/known[c['id']]['file']).read_bytes()).hexdigest()!=c['sha256']:raise ValueError('Measured original recording provenance mismatch')
    scores=a.study/'windows.csv'
    with a.reviews.open(encoding='utf-8-sig',newline='') as f:reviews=list(csv.DictReader(f))
    with scores.open(encoding='utf-8-sig',newline='') as f:raw=list(csv.DictReader(f))
    if set(r['source_id'] for r in raw)!=set(c['id'] for c in declared):raise ValueError('Measured source table mismatch')
    rows=[dict(source_id=r['source_id'],input_end_frame=r['input_end_frame'],siren_score=r[a.runtime+'_siren'],horn_score=r[a.runtime+'_horn']) for r in raw]
    result=evaluate(reviews,rows,clips,a.threshold,a.confirm)
    result['runtime']=a.runtime;result['review_file_sha256']=hashlib.sha256(a.reviews.read_bytes()).hexdigest();result['score_file_sha256']=hashlib.sha256(scores.read_bytes()).hexdigest()
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print('Evaluation written for explicitly reviewed test clips only')
if __name__=='__main__':main()
