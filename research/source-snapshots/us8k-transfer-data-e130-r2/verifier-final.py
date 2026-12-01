"""Independent incremental original-byte/PCM audit, no network or inference.

Chain the previous fixed verification and producer attempt, recheck unchanged
old entries by digest/format metadata, fully decode only newly acquired files.
Original E130 source/role/order/licensing and request limits are not changed.
"""
import argparse,csv,hashlib,json,math
from collections import Counter
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
GOOD={'verified_existing','acquired_exact_original'}
FIELDS=('filename','source_id','role','md5','sha256','bytes','sample_rate','channels','frames','seconds')


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def accepted(attempt):
    selected=[r for r in attempt['observed'] if r['status'] in GOOD]
    if len({r['filename'] for r in selected})!=len(selected):raise ValueError('Duplicate verified filename')
    return selected


def method_for(digest):
    parent_path=ROOT/'research/protocols/us8k-transfer-data-e130-r1.json';parent=read(parent_path)
    if digest==sha(parent_path):return parent_path,parent
    child_path=ROOT/'research/protocols/us8k-transfer-data-e130-r2.json'
    if child_path.exists() and digest==sha(child_path):
        child=read(child_path)
        if child['size_amendment']['parent_r1_sha256']!=sha(parent_path):raise ValueError('Size amendment parent changed')
        for key in ('selection_rows','counts','exposed_source_ids_excluded','known_lineage_check','view_sha256','csv_sha256','index_sha256'):
            if child[key]!=parent[key]:raise ValueError('Transport amendment changed frozen cohort/roles')
        return child_path,child
    raise ValueError('Unknown/unverified transport method')


def verify(current,previous,proof,output):
    if output.exists():raise FileExistsError('Retain all historical verification')
    if (previous is None)!=(proof is None):raise ValueError('Previous attempt and verification must be supplied together')
    attempt=read(current);protocol_path,protocol=method_for(attempt['protocol_sha256'])
    role=attempt['role']
    if role not in ('train','validation') or attempt.get('test_audio_requested') is not False:raise ValueError('Held-out test not allowed')
    selected=[r for r in protocol['selection_rows'] if r['role']==role];observed=accepted(attempt)
    if [r['filename'] for r in observed]!=[r['slice_file_name'] for r in selected[:len(observed)]]:raise ValueError('Original source order changed/dropped')
    original_csv=ROOT/'.runtime/us8k-e126/UrbanSound8K.csv'
    if sha(original_csv)!=protocol['csv_sha256']:raise ValueError('Original metadata bytes changed')
    original={r['slice_file_name']:r for r in rows(original_csv)}
    old=[];prior={};prior_bytes=0;prior_seconds=0.;counts=Counter()
    if previous:
        prior_attempt=read(previous);prior=read(proof);old=accepted(prior_attempt)
        _,prior_method=method_for(prior_attempt['protocol_sha256'])
        if prior_attempt['role']!=role or prior_method['selection_rows']!=protocol['selection_rows'] or not prior['passed']:raise ValueError('Prior provenance/role failed')
        n=prior.get('current_verified_total',prior.get('original_files_fully_decoded'))
        if n!=len(old):raise ValueError('Prior verified cohort does not match its attempt')
        if len(old)>len(observed):raise ValueError('Lost a previously acquired source')
        for before,after in zip(old,observed):
            if any(before[k]!=after[k] for k in FIELDS):raise ValueError('Previously verified source/format/digest changed')
        prior_bytes=prior['bytes'];prior_seconds=prior['source_seconds'];counts.update(prior['published_class_counts'])
        if prior_bytes!=sum(r['bytes'] for r in old) or abs(prior_seconds-sum(r['seconds'] for r in old))>1e-8:raise ValueError('Prior totals are not producer-consistent')
        if 'current_attempt_sha256' in prior and prior['current_attempt_sha256']!=sha(previous):raise ValueError('Prior attempt changed after verification')
    source_ids=set();new=[]
    for i,(entry,source) in enumerate(zip(observed,selected)):
        name=entry['filename'];sid='freesound:'+source['fsID']
        if sid!=entry['source_id'] or sid in source_ids or entry['role']!=role:raise ValueError('Source grouping/role changed')
        source_ids.add(sid)
        if {k:v for k,v in source.items() if k not in ('role','expected_original_md5')}!=original[name]:raise ValueError('Original class/time/fold metadata changed')
        if int(source['fold']) not in (range(1,7) if role=='train' else range(7,9)):raise ValueError('Original holdout boundary crossed')
        if entry['md5']!=source['expected_original_md5']:raise ValueError('Original-index identity mismatch')
        if i<len(old):continue
        path=ROOT/'.runtime/us8k-e130'/role/name;raw=path.read_bytes()
        if hashlib.md5(raw).hexdigest()!=source['expected_original_md5'] or sha(path)!=entry['sha256'] or len(raw)!=entry['bytes']:raise ValueError('New original file digest/size mismatch')
        wave,rate=sf.read(path,dtype='float32',always_2d=True)
        if not len(wave) or not np.isfinite(wave).all():raise ValueError('Invalid complete native PCM')
        if (rate,wave.shape[1],len(wave))!=(entry['sample_rate'],entry['channels'],entry['frames']):raise ValueError('Actual native format differs')
        seconds=len(wave)/rate
        if not math.isclose(seconds,entry['seconds'],rel_tol=0.,abs_tol=1e-12):raise ValueError('Actual file duration differs')
        counts[source['class']]+=1
        new.append(dict(filename=name,source_id=sid,published_class=source['class'],original_fold=int(source['fold']),
            md5=entry['md5'],sha256=entry['sha256'],bytes=len(raw),sample_rate=rate,channels=wave.shape[1],frames=len(wave),seconds=seconds))
    if list((ROOT/'.runtime/us8k-e130/test').glob('*.wav')):raise ValueError('Unexpected test audio before selection lock')
    final=attempt['observed'][-1] if attempt['observed'] else {}
    result=dict(passed=True,role=role,previous_verified_total=len(old),new_originals_fully_decoded=len(new),current_verified_total=len(observed),source_ids=len(source_ids),
        bytes=prior_bytes+sum(r['bytes'] for r in new),source_seconds=prior_seconds+sum(r['seconds'] for r in new),published_class_counts=dict(sorted(counts.items())),
        previous_originals_not_redecoded=True,current_attempt=current.relative_to(ROOT).as_posix(),current_attempt_sha256=sha(current),
        previous_attempt_sha256=sha(previous) if previous else None,previous_verification_sha256=sha(proof) if proof else None,
        protocol_sha256=sha(protocol_path),verifier_sha256=sha(Path(__file__)),new_files=new,
        invocation_network_requests=attempt['invocation_requests'],invocation_complete=attempt['complete'],last_status=final.get('status'),
        last_http_status=final.get('http_status'),next_request_not_before_epoch=final.get('not_before_epoch'),
        models_run=0,training_performed=False,test_audio_accessed=False,physical_audio_opened=False,
        scope='Original source IDs/bytes/published clip labels only; no new independent physical-recording or true target-absence claim')
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='new_files'}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--current',type=Path,required=True);p.add_argument('--previous',type=Path);p.add_argument('--proof',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    verify(a.current.resolve(),a.previous.resolve() if a.previous else None,a.proof.resolve() if a.proof else None,a.output.resolve())
