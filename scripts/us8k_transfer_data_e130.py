"""Source-grouped, original-fold data for a NEW published ten-class task.

Labels remain original dominant classes, never recast as verified target absence.
Test audio cannot be acquired by this script. No model calls/training/device IO.
"""
import argparse,csv,hashlib,json,time,urllib.request,urllib.error
from urllib.parse import urlencode
from us8k_audio_probe_e128 import ROOT,read,write,sha,checked_row,asset_url
from lineage_guard_e125 import audit
from research_http_pacing import Pacer,DeferredUntil

PROTOCOL=ROOT/'research/protocols/us8k-transfer-data-e130.json'
AMENDMENT=ROOT/'research/protocols/us8k-transfer-data-e130-r1.json'
SIZE_AMENDMENT=ROOT/'research/protocols/us8k-transfer-data-e130-r2.json'
OUT=ROOT/'research/data/us8k-transfer-data-e130'
LOCAL=ROOT/'.runtime/us8k-e130'
ROLES={'train':range(1,7),'validation':range(7,9),'test':range(9,11)}


class BoundedResponseError(ValueError):
    def __init__(self,size,limit):
        self.size=size;self.limit=limit;super().__init__('Bounded response size')


def select(rows,exposed):
    selected=[];counts=[];used=set()
    for role,folds in ROLES.items():
        for category in sorted({r['class'] for r in rows}):
            requested=(30 if role=='train' else 6) if category in ('car_horn','siren') else (15 if role=='train' else 3)
            bysource={}
            for row in rows:
                if row['class']==category and int(row['fold']) in folds and 'freesound:'+row['fsID'] not in exposed:
                    bysource.setdefault(row['fsID'],[]).append(row)
            ids=sorted(bysource,key=lambda sid:hashlib.sha256(('E130-v1\0'+sid).encode()).hexdigest())
            group=[]
            for sid in ids:
                if sid in used:continue
                candidate=min(bysource[sid],key=lambda r:hashlib.sha256(r['slice_file_name'].encode()).hexdigest())
                group.append(dict(candidate,role=role));used.add(sid)
                if len(group)==requested:break
            selected.extend(group);counts.append(dict(role=role,published_class=category,requested=requested,available_source_ids=len(bysource),selected=len(group)))
    return selected,counts


def fingerprints():
    names=['scripts/us8k_transfer_data_e130.py','scripts/us8k_audio_probe_e128.py','scripts/lineage_guard_e125.py',
           'research/data/lineage-guard-e125/known-edges.json','research/data/us8k-view-e127/summary.json',
           'research/data/us8k-phase-e129/summary.json','scripts/research_http_pacing.py']
    return {n:sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve source and role assignment')
    view=ROOT/'.runtime/us8k-e127/retained-metadata.csv'
    assert sha(view)==read(ROOT/'research/data/us8k-view-e127/summary.json')['local_view_sha256']
    with view.open(encoding='utf-8',newline='') as f:rows=list(csv.DictReader(f))
    exposed={'freesound:'+r['fsID'] for r in read(ROOT/'research/protocols/us8k-audio-probe-e128.json')['selection_rows']}
    selected,counts=select(rows,exposed);index=read(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json')
    edges=read(ROOT/'research/data/lineage-guard-e125/known-edges.json')
    assignments=[dict(study='E130-ten-class-transfer',item='freesound:'+r['fsID'],role=r['role']) for r in selected]
    checked=audit(assignments,edges);assert checked['passed']
    for row in selected:row['expected_original_md5']=index['clips'][row['slice_file_name'][:-4]]['audio'][1]
    write(PROTOCOL,dict(purpose='Prepare a NEW source-filtered published ten-class clip classification study for YAMNet embedding transfer. No fitting or scoring in E130.',
        label_task='Retain all10 original dominant class IDs/labels; never collapse other8 into verified target-absent. Future ten-class label agreement/AUC is conditional on published labels, not field/event FPR/FNR or actual traffic safety. This is a task definition for weak/exclusive clip labels, not independent human annotation.',
        split='Originalfold1-6 train,7-8 validation,9-10 test. One clip perfsID, global distinct source IDs; remove all16 explored E129fsIDs plus prior whole-source E127 exclusions. Preserve original fold/classes; no random window split. Known E125 relations audited; unknown author/alias/pretraining overlap not proven.',
        selection='Per class within role, SHA256(E130-v1+NUL+fsID) order, choose one SHA256(filename)-minimum clip per source. Target classes train30,val6,test6 each; other8 train15,val3,test3 each. Shortages retained, no score/loudness/length selection or replacement after scoring.',
        future='E131 must freeze actual embedding-vs-posterior head training/hyperparameters, validation selection, baseline and held-out test metrics before new model extraction/fitting. These are new clip-label experiments, not E115 reruns. Preserve original official models/default App. No test audio before model/threshold selection lock; this E130 tool only accepts train/validation.',
        transport='Reuse documented HF/rows at exact originalCSVoffset with8-field identity; provided HTTPS HF audio asset only, <=2MiB each, exact originalindexMD5 before acceptance, local raw signed responses, no re-encode or repair. Retain first failure and stop invocation, no in-run retry. Existing verified local assets skipped on resume.',
        bounds='At most216 train+validation assets (540MiB responses worstcase),2requests per not-yet-verified file,512KiB metadata+2MiB asset,15s/request,600sec pre-request budget per invocation; no wholearchive/install/modeldownload. Test max36 selected rows reserved only.',
        licensing='Original dataset noncommercial conditions retained from E126; public only methods, source locators and own derived metadata. No audio/raw signed URLs/model/checkpoints/credentials/private data uploaded.',
        counts=counts,selection_rows=selected,exposed_source_ids_excluded=sorted(exposed),known_lineage_check=checked,
        view_sha256=sha(view),csv_sha256=sha(ROOT/'.runtime/us8k-e126/UrbanSound8K.csv'),index_sha256=sha(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json'),hashes=fingerprints(),
        models_run=0,physical_audio_opened=False,training_performed=False))
    OUT.mkdir(parents=True,exist_ok=True);write(OUT/'split-counts.json',counts)
    print('Frozen source groups='+str(len(selected))+'; no audio/model requested')


def amend():
    if AMENDMENT.exists():raise FileExistsError('Preserve the rate-limit amendment')
    original=read(PROTOCOL)
    snapshot=ROOT/'research/source-snapshots/us8k-transfer-data-e130/scripts__us8k_transfer_data_e130.py'
    assert sha(snapshot)==original['hashes']['scripts/us8k_transfer_data_e130.py']
    attempts=sorted(OUT.glob('train-attempt-*.json'));assert len(attempts)==1
    failed=read(attempts[0]);assert failed['observed'][-1]['http_status']==429
    epoch=int(attempts[0].stem.rsplit('-',1)[1])/1e9
    state=LOCAL/'http-state.json'
    if state.exists():raise FileExistsError('Never reset pacing history')
    write(state,dict(request_epochs=[],server_not_before_epoch=epoch+3600,initial_failure_attempt=attempts[0].name))
    updated=dict(original);updated['hashes']=fingerprints()
    updated['amendment']=dict(original_protocol_sha256=sha(PROTOCOL),failure_attempt_sha256=sha(attempts[0]),
        reason='First acquisition stopped at actual HTTP429 after27 verified training originals. No validation/test requested and no immediate endpoint/identity/auth workaround.',
        pacing='Mandatory shared persistent40 requests/rollinghour and>=4seconds between requests, all roles combined. Existing27 original assets reused. Initial unknown-header429 backs off>=1hour from recorded attempt; future429 honors longer Retry-After/RateLimit t values. No in-run retry or long blocking wait; return deferred status to same hourly scheduler.',
        frozen_sources_and_roles_unchanged=True,initial_not_before_epoch=epoch+3600,
        docs='https://huggingface.co/docs/hub/rate-limits')
    write(AMENDMENT,updated);print('Recorded mandatory pacing amendment; no network requests')


def amend_size():
    if SIZE_AMENDMENT.exists():raise FileExistsError('Preserve explicit native-file-size amendment')
    original=read(AMENDMENT);proof_path=ROOT/'research/verification/us8k-transfer-data-e130/asset-size-failure.json';proof=read(proof_path)
    old_script=ROOT/'research/source-snapshots/us8k-transfer-data-e130-r2/producer-before.py'
    assert sha(old_script)==original['hashes']['scripts/us8k_transfer_data_e130.py']
    assert proof['last_asset_response_bytes']==proof['old_asset_cap']+1==2*1024*1024+1 and not proof['rejected_md5_file_exists']
    state=LOCAL/'http-state.json';state_before=sha(state)
    updated=dict(original);updated['hashes']=fingerprints();updated['asset_byte_limit']=8*1024*1024
    updated['size_amendment']=dict(parent_r1_sha256=sha(AMENDMENT),failure_proof_sha256=sha(proof_path),
        reason='52 original training files accepted; selected133494-2-0-18.wav response read exactly old2MiBcap+1 and stopped before MD5 acceptance. Not an HTTP429, metadata/class failure or model-score decision.',
        change='Raise only the full native original-WAV response ceiling2MiB->8MiB; no resampling/re-encoding/header repair or source replacement. Actual failed-file native format not yet known.8MiB accommodates e.g4seconds192kHz stereo32bit nativePCM plus headers; exceeding it stops again, no unbounded growth.',
        unchanged='All252 source rows/order/originalfold roles/exposures/license/supervision/full originalMD5 remain identical to r1. Metadata512KiB,15sec/request,600sec invocation and mandatory shared40requests/hour>=4sec pacing/429 waits unchanged; test audio still unavailable. E131 task/hyperparameters/model/weights untouched.',
        request_accounting='Retain initial failed request/chunk and5 new accepted originals. Re-fetch same selected row/actual provided WAV only after this explicit amendment; count ALL requests in existing persistent state, never reset it or change identity/endpoint.',
        pacing_state_sha256_before=state_before)
    updated['bounds']='At most216 training+validation assets,512KiB metadata plus8MiB native asset response each (1836MiB worst-case full selected-cohort response bound),15s/request,600sec pre-request invocation budget. Shared40requests/rollinghour and>=4sec gap/longer server waiting mandatory. No source addition, bulkarchive, install, originaltest audio or model calls.'
    write(SIZE_AMENDMENT,updated);assert sha(state)==state_before
    print('Native-file-size amendment frozen; pacing state unchanged, no network requests')


def acquire(role):
    if role not in ('train','validation'):raise ValueError('Held-out test audio prohibited before E131 selection lock')
    if not AMENDMENT.exists():raise ValueError('E130429 requires explicit pacing amendment before further requests')
    method=SIZE_AMENDMENT if SIZE_AMENDMENT.exists() else AMENDMENT;p=read(method)
    if method==SIZE_AMENDMENT:
        parent=read(AMENDMENT)
        assert sha(AMENDMENT)==p['size_amendment']['parent_r1_sha256']
        for key in ('selection_rows','counts','exposed_source_ids_excluded','known_lineage_check','view_sha256','csv_sha256','index_sha256'):
            assert p[key]==parent[key]
    if p['hashes']!=fingerprints():raise ValueError('Frozen data preparation changed')
    assert sha(ROOT/'.runtime/us8k-e126/UrbanSound8K.csv')==p['csv_sha256']
    assert sha(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json')==p['index_sha256']
    with (ROOT/'.runtime/us8k-e126/UrbanSound8K.csv').open(encoding='utf-8-sig',newline='') as f:
        offsets={r['slice_file_name']:i for i,r in enumerate(csv.DictReader(f))}
    selected=[r for r in p['selection_rows'] if r['role']==role]
    folder=LOCAL/role;folder.mkdir(parents=True,exist_ok=True);responses=folder/'responses';responses.mkdir(exist_ok=True)
    observations=[];requests=0;bytecount=0;started=time.monotonic();complete=True
    pacer=Pacer(LOCAL/'http-state.json')
    def get(url,cap):
        nonlocal requests,bytecount
        if time.monotonic()-started>600:raise TimeoutError('Data retrieval time bound')
        pacer.reserve()
        requests+=1
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab noncommercial indoor research'}),timeout=15) as response:raw=response.read(cap+1)
        except urllib.error.HTTPError as e:
            if e.code==429:pacer.honor_429(e.headers)
            raise
        bytecount+=len(raw)
        if not raw or len(raw)>cap:raise BoundedResponseError(len(raw),cap)
        return raw
    for expected in selected:
        name=expected['slice_file_name'];path=folder/name;entry=dict(filename=name,source_id='freesound:'+expected['fsID'],role=role)
        try:
            existed=path.exists()
            if existed:raw=path.read_bytes()
            else:
                query='https://datasets-server.huggingface.co/rows?'+urlencode(dict(dataset='danavery/urbansound8K',config='default',split='train',offset=offsets[name],length=1))
                metadata=get(query,512*1024);(responses/(name+'.json')).write_bytes(metadata)
                row=checked_row(json.loads(metadata),expected);url,mime=asset_url(row['audio'])
                raw=get(url,p.get('asset_byte_limit',2*1024*1024));entry['declared_asset_type']=mime
            if hashlib.md5(raw).hexdigest()!=expected['expected_original_md5']:
                if not existed:(folder/(name+'.REJECTED')).write_bytes(raw)
                raise ValueError('Full originalMD5 mismatch; no use or repair')
            import soundfile as sf
            if not existed:path.write_bytes(raw)
            info=sf.info(path)
            entry.update(status='verified_existing' if existed else 'acquired_exact_original',md5=hashlib.md5(raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
                sample_rate=info.samplerate,channels=info.channels,frames=info.frames,seconds=info.duration)
            observations.append(entry)
            if len(observations)%20==0:print(role+': verified '+str(len(observations))+'/'+str(len(selected)),flush=True)
        except Exception as e:
            entry.update(status='deferred' if isinstance(e,DeferredUntil) else 'failure_retained',failure_type=type(e).__name__,http_status=getattr(e,'code',None))
            if isinstance(e,DeferredUntil):entry['not_before_epoch']=e.epoch
            if isinstance(e,BoundedResponseError):entry.update(response_bytes_read=e.size,response_byte_limit=e.limit)
            observations.append(entry);complete=False;break
        finally:
            write(folder/'progress.json',dict(observations=observations,network_requests=requests,response_bytes=bytecount))
    result=dict(complete=complete,role=role,protocol_sha256=sha(method),selected=len(selected),observed=observations,
        invocation_requests=requests,invocation_response_bytes=bytecount,models_run=0,training_performed=False,physical_audio_opened=False,test_audio_requested=False)
    stamp=time.time_ns();write(OUT/(role+'-attempt-'+str(stamp)+'.json'),result)
    if complete:write(OUT/(role+'-assets.json'),observations)
    print(role+': complete='+str(complete)+'; requests='+str(requests))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','amend','amend-size','acquire']);p.add_argument('--role',choices=['train','validation']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='amend':amend()
    elif a.action=='amend-size':amend_size()
    elif a.role:acquire(a.role)
    else:p.error('--role required; test deliberately unavailable')
