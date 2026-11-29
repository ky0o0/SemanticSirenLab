"""Official AudioSet taxonomy + existing score caches; no new inference or App change."""
import csv,hashlib,json,sys,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def download(url):
    request=urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab-research'})
    with urllib.request.urlopen(request,timeout=25) as response:return response.read()
def official():
    manifest=ROOT/'config/ontology-source.json';cache=ROOT/'.runtime/research/audioset-ontology';cache.mkdir(parents=True,exist_ok=True)
    if manifest.exists():
        meta=read(manifest)
        for name,digest in meta['cache_sha256'].items():assert sha(cache/name)==digest,'Cached official metadata changed'
        return meta,read(cache/'ontology.json')
    commit=json.loads(download('https://api.github.com/repos/audioset/ontology/commits/master'))['sha']
    if len(commit)!=40 or any(c not in '0123456789abcdef' for c in commit):raise ValueError('Invalid official commit')
    prefix=f'https://raw.githubusercontent.com/audioset/ontology/{commit}/'
    blobs={name:download(prefix+name) for name in ('README.md','ontology.json')}
    if 'CC BY-SA 4.0' not in blobs['README.md'].decode('utf-8'):raise ValueError('Official metadata license not confirmed; no publication')
    ontology=json.loads(blobs['ontology.json'])
    if not isinstance(ontology,list) or not all('id' in row and 'child_ids' in row for row in ontology):raise ValueError('Unexpected official ontology')
    for name,blob in blobs.items():(cache/name).write_bytes(blob)
    meta=dict(retrieved_utc=datetime.now(timezone.utc).isoformat(),repository='https://github.com/audioset/ontology',commit=commit,
        source_url=f'https://github.com/audioset/ontology/blob/{commit}/ontology.json',readme_url=f'https://github.com/audioset/ontology/blob/{commit}/README.md',
        license='CC BY-SA4.0',license_url='https://creativecommons.org/licenses/by-sa/4.0/',attribution='Google Inc., AudioSet Ontology',
        license_scope='Selected ontology metadata derivatives, not App code, source audio or model weights',cache_sha256={n:hashlib.sha256(b).hexdigest() for n,b in blobs.items()},full_ontology_redistributed=False)
    write(manifest,meta);return meta,ontology

def main():
    import numpy as np
    meta,ontology=official();nodes={r['id']:r for r in ontology};labels=list(csv.DictReader((ROOT/'vendor/yamnet/yamnet_class_map.csv').open(encoding='utf-8')));indices={r['mid']:int(r['index']) for r in labels}
    def descendants(mid):
        result=set();pending=list(nodes[mid]['child_ids'])
        while pending:
            child=pending.pop()
            if child in result:continue
            result.add(child);pending.extend(nodes[child]['child_ids'])
        return sorted(indices[mid] for mid in result if mid in indices)
    selected={str(i):dict(index=i,mid=labels[i]['mid'],name=labels[i]['display_name'],yamnet_supported_descendant_indices=descendants(labels[i]['mid'])) for i in (302,303,390)}
    assert 303 in selected['302']['yamnet_supported_descendant_indices']
    destination=ROOT/'research/data/target-taxonomy-v054';destination.mkdir(parents=True,exist_ok=True)
    write(destination/'official-edges.json',dict(source=meta,selected_classes=selected,metadata_derivative_license='CC BY-SA4.0; attribution Google Inc., modifications: selected classes and mapped YAMNet indices',model_classmap_sha256=sha(ROOT/'vendor/yamnet/yamnet_class_map.csv')))
    plan=destination/'candidate-plan.json'
    if not plan.exists():write(plan,dict(created_utc=datetime.now(timezone.utc).isoformat(),kind='Post-hoc taxonomy analysis after short-hop candidate examples; not original pre-registration',frozen_before_aggregate_comparison=True,
        candidate_horn='max(score302,score303); not probability addition or a learned model',siren_unchanged=390,fixed_threshold=.35,
        input_caches=['75-source full521 v053, nonpadded contexts only','183-condition short-hop full521 v054, all full observed contexts'],
        labels_unreviewed=True,normal_app_classes_unchanged=[390,302],no_new_model_inference=True,question='Does the documented child class cross the same threshold when its parent does not? Counts are score-coverage descriptors, not accuracy or false-positive rates'))
    assert read(plan)['fixed_threshold']==.35
    records=[];full=ROOT/'experiments/new-source-float-v053';sources=read(full/'sources.json');expected_protocol=sha(full/'protocol.json')
    for source in sources:
        cache=full/'checkpoints'/(source['id']+'.npz')
        with np.load(cache,allow_pickle=False) as data:
            assert str(data['source_sha256'])==source['sha256'] and str(data['protocol_sha256'])==expected_protocol
            metadata=json.loads(str(data['rows_json']))
            for i,row in enumerate(metadata):
                if row['artificial_zero_frames']:continue
                score=data['litert'][i];records.append(dict(source_id=source['id'],source_group=source['source_group'],category_metadata=source['category'],input_end_frame=row['input_end_frame'],horn302=float(score[302]),toot303=float(score[303]),candidate_max302303=float(max(score[302],score[303]))))
    assert len(records)==675
    with (destination/'existing-source-coverage.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    coverage=[]
    for category in sorted({r['category_metadata'] for r in records}):
        rows=[r for r in records if r['category_metadata']==category]
        coverage.append(dict(category_metadata=category,source_groups=len({r['source_group'] for r in rows}),observed_contexts=len(rows),parent302_above035=sum(r['horn302']>=.35 for r in rows),candidate_above035=sum(r['candidate_max302303']>=.35 for r in rows),additional_child_only_contexts=sum(r['horn302']<.35<=r['toot303'] for r in rows),child_score_greater_than_parent=sum(r['toot303']>r['horn302'] for r in rows)))
    short=ROOT/'experiments/short-hop-v054';cases=read(short/'cases.json');protocol_sha=sha(short/'protocol.json');short_rows=[]
    for case in cases:
        with np.load(short/'checkpoints'/(case['case_id']+'.npz'),allow_pickle=False) as data:
            assert str(data['protocol_sha256'])==protocol_sha
            for i,end in enumerate(data['frames']):
                score=data['scores'][i];short_rows.append(dict(case_id=case['case_id'],window_index=i,input_end_frame=int(end),siren390=float(score[390]),horn302=float(score[302]),toot303=float(score[303]),candidate_max302303=float(max(score[302],score[303]))))
    assert len(short_rows)==7686
    with (destination/'short-hop-candidate-components.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(short_rows[0]));writer.writeheader();writer.writerows(short_rows)
    summary=dict(complete=True,official_car_horn_has_toot_child=True,old_source_nonpadded_contexts=675,source_groups=65,short_artificial_contexts=7686,short_source_groups=8,coverage=coverage,
        short_additional_child_only_contexts=sum(r['horn302']<.35<=r['toot303'] for r in short_rows),short_background_additional_child_only_contexts=sum(r['horn302']<.35<=r['toot303'] for r in short_rows if r['case_id'].startswith('bg')),
        new_model_calls=0,normal_app_classes_unchanged=True,physical_audio_opened=False,accuracy_measured=False,scope='Post-hoc score coverage descriptors on cached model outputs; source class metadata is not reviewed event ground truth or negative labels')
    write(destination/'summary.json',summary);write(destination/'analysis-source.json',dict(script_sha256=sha(Path(__file__)),yamnet_code_commit=read(ROOT/'vendor/yamnet-manifest.json')['source_commit'],production_params_sha256=sha(ROOT/'vendor/yamnet/params.py'),production_yamnet_code_sha256=sha(ROOT/'vendor/yamnet/yamnet.py'),notes='params.py classifier_activation sigmoid; yamnet.py Dense logits then per-class activation, no parent-child constraint introduced by this project'))
    print(json.dumps(dict(official_commit=meta['commit'],selected_classes=selected,coverage=coverage,short_additional_contexts=summary['short_additional_child_only_contexts'],new_model_calls=0),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
