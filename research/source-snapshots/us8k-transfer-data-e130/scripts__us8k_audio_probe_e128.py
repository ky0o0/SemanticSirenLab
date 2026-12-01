"""Bounded original-byte audio acquisition probe, NEVER inference/playback.

Viewer assets can be transcoded. They are accepted only if their full file MD5
equals the author-recommended index. A mismatch is retained and stops this route,
not converted or substituted until it looks like an original file.
"""
import argparse,csv,hashlib,json,math,time,urllib.request
from pathlib import Path
from urllib.parse import urlencode,urlparse
from us8k_metadata_e126 import ROOT,read,write,sha

PROTOCOL=ROOT/'research/protocols/us8k-audio-probe-e128.json'
OUT=ROOT/'research/data/us8k-audio-probe-e128'
LOCAL=ROOT/'.runtime/us8k-e128'


def choose(rows,per_stratum=4):
    selected=[];used=set();availability=[]
    for category in ('car_horn','siren'):
        for short in (True,False):
            candidates=[r for r in rows if r['class']==category and 1<=int(r['fold'])<=8
                        and (float(r['end'])-float(r['start'])<.975)==short]
            candidates.sort(key=lambda r:hashlib.sha256((r['fsID']+'\0'+r['slice_file_name']).encode()).hexdigest())
            part=[]
            for row in candidates:
                if row['fsID'] in used:continue
                part.append(row.copy());used.add(row['fsID'])
                if len(part)==per_stratum:break
            selected.extend(part)
            availability.append(dict(category=category,shorter_than975ms=short,requested=per_stratum,selected=len(part)))
    return selected,availability


def asset_url(value):
    sources=value if isinstance(value,list) else [value]
    valid=[]
    for source in sources:
        if not isinstance(source,dict) or not isinstance(source.get('src'),str):continue
        parsed=urlparse(source['src']);host=parsed.hostname or ''
        if parsed.scheme!='https' or parsed.username or parsed.password or not (host=='huggingface.co' or host.endswith('.huggingface.co') or host=='hf.co' or host.endswith('.hf.co')):
            raise ValueError('Unexpected asset host/scheme; no request made')
        valid.append(source)
    if not valid:raise ValueError('No documented audio asset in selected row')
    # Prefer an explicitly supplied WAV alternative; do not invent URL variants.
    valid.sort(key=lambda r:0 if 'wav' in r.get('type','').lower() else 1)
    return valid[0]['src'],valid[0].get('type','unknown')


def checked_row(data,expected):
    rows=data.get('rows',[])
    if len(rows)!=1:raise ValueError('Exact selected metadata row unavailable/ambiguous')
    row=rows[0]['row']
    for key in ('slice_file_name','class'):
        if row.get(key)!=expected[key]:raise ValueError('Mirror row identity/class mismatch')
    for key in ('fsID','fold','classID','salience'):
        if int(row[key])!=int(expected[key]):raise ValueError('Mirror source/fold metadata mismatch')
    for key in ('start','end'):
        value=float(row[key]);reference=float(expected[key])
        if not math.isfinite(value) or not math.isfinite(reference) or abs(value-reference)>1e-7:
            raise ValueError('Mirror source-time metadata mismatch')
    return row


def fingerprints():
    names=['scripts/us8k_audio_probe_e128.py','research/data/us8k-view-e127/summary.json',
        'research/data/us8k-metadata-e126/license-source.json']
    return {n:sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve original probe selection')
    view=ROOT/'.runtime/us8k-e127/retained-metadata.csv'
    assert sha(view)==read(ROOT/'research/data/us8k-view-e127/summary.json')['local_view_sha256']
    with view.open(encoding='utf-8',newline='') as f:rows=list(csv.DictReader(f))
    selected,strata=choose(rows);index=read(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json')
    for row in selected:row['expected_original_md5']=index['clips'][row['slice_file_name'][:-4]]['audio'][1]
    write(PROTOCOL,dict(purpose='Feasibility of checksum-exact small original-audio retrieval, no model/quality selection',
        supervision_scope='Possible future published-slice-label classification/positive-score study only. Original single label is not exhaustive target absence or internal onset; no FPR/FNR/field safety interpretation. No fitting in this stage.',
        selection='4 per Horn/Siren x duration<975ms/or>=975ms, original folds1-8 only; SHA256 sourceID+NUL+filename order; one selected slice per originalfsID, short stratum first. Shortages retained, no score-driven replacements.',
        holdout='Original folds9/10 audio not retrieved/scored. This does not create a final new train/validation/test split or claim the official full10fold benchmark; unknown aliases/pretraining overlap remain.',
        licensing='Original recordCC BY-NC4.0 vs loader conditions3.0 discrepancy retained. Both constrain current noncommercial research/attribution. Mirror card does not relicense source. No audio/raw responses/signed URLs in public Git.',
        transport='Official documented HF /filter exact filename, fallback /rows only at original CSV offset if no exact row. Check all8 row fields before audio. Partial filter coverage is recorded, never treated as missing original sound or reason to choose another source.',
        acceptance='Full downloaded bytesMD5 must equal exact author-recommended Soundata index entry. No resampling/re-encoding/header repair to match. First mismatch stops viewer-asset route; rejected bytes stay local and cannot be used as original.',
        bounds='At most16 selected assets,2MiB per asset,512KiB per metadata response; max2 metadata requests/selection plus1 asset; <=48MiB bounded response bytes,25s/request,180s probe budget, external220s timeout. No retries/login/whole6GB archive/software install.',
        sources=dict(viewer_api_docs='https://huggingface.co/docs/dataset-viewer/en/filter',dataset='danavery/urbansound8K',config='default',split_name='train',original_folds_restricted_to='1-8 despite mirror split called train'),
        selection_rows=selected,strata=strata,view_sha256=sha(view),index_sha256=sha(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json'),
        csv_sha256=sha(ROOT/'.runtime/us8k-e126/UrbanSound8K.csv'),hashes=fingerprints(),models_run=0,physical_audio_opened=False))
    print('Reserved'+str(len(selected))+' preselected training-domain retrieval candidates; no audio/model requested')


def run():
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints():raise ValueError('Pinned probe inputs changed')
    output=OUT/'attempt.json'
    if output.exists():print('Completed feasibility attempt retained; no requests');return
    LOCAL.mkdir(parents=True,exist_ok=True);index=read(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json')
    assert sha(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json')==p['index_sha256']
    assert sha(ROOT/'.runtime/us8k-e126/UrbanSound8K.csv')==p['csv_sha256']
    with (ROOT/'.runtime/us8k-e126/UrbanSound8K.csv').open(encoding='utf-8-sig',newline='') as f:
        offsets={r['slice_file_name']:i for i,r in enumerate(csv.DictReader(f))}
    start=time.monotonic();observed=[];requests=0;downloaded_bytes=0;stop='all selected candidates examined'
    def get(url,limit):
        nonlocal requests,downloaded_bytes
        if time.monotonic()-start>180:raise TimeoutError('Probe time budget reached')
        requests+=1
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab noncommercial indoor research'}),timeout=25) as response:
            data=response.read(limit+1)
        downloaded_bytes+=len(data)
        if not data or len(data)>limit:raise ValueError('Empty/oversized bounded response')
        return data
    for expected in p['selection_rows']:
        filename=expected['slice_file_name'];entry=dict(filename=filename,source_id='freesound:'+expected['fsID'],
            original_fold=int(expected['fold']),author_slice_class=expected['class'],expected_original_md5=expected['expected_original_md5'])
        try:
            assert int(expected['fold'])<=8
            common=dict(dataset='danavery/urbansound8K',config='default',split='train',length=1)
            query='https://datasets-server.huggingface.co/filter?'+urlencode(common|dict(where='"slice_file_name"=\''+filename+'\''))
            data=get(query,512*1024);(LOCAL/(filename+'.filter.json')).write_bytes(data);payload=json.loads(data)
            try:row=checked_row(payload,expected)
            except (ValueError,KeyError,TypeError):
                query='https://datasets-server.huggingface.co/rows?'+urlencode(common|dict(offset=offsets[filename]))
                data=get(query,512*1024);(LOCAL/(filename+'.rows.json')).write_bytes(data);payload=json.loads(data)
                row=checked_row(payload,expected)
            entry['metadata_all_fields_matched']=True;entry['filter_or_rows_partial_flag']=payload.get('partial')
            url,mime=asset_url(row['audio']);entry['asset_host']=urlparse(url).hostname;entry['declared_asset_type']=mime
            raw=get(url,2*1024*1024);digest=hashlib.md5(raw).hexdigest()
            entry.update(downloaded_asset_bytes=len(raw),actual_asset_md5=digest,asset_sha256=hashlib.sha256(raw).hexdigest(),format_header_hex=raw[:12].hex())
            if digest!=expected['expected_original_md5']:
                (LOCAL/(filename+'.REJECTED-transport')).write_bytes(raw)
                entry['status']='rejected_not_original_bytes';stop='First viewer asset checksum mismatch; remaining fixed candidates not attempted on this route'
                observed.append(entry);break
            import soundfile as sf
            audio=LOCAL/'audio'/filename;audio.parent.mkdir(exist_ok=True);audio.write_bytes(raw)
            info=sf.info(audio);entry.update(status='accepted_exact_original_bytes',local_file=audio.relative_to(ROOT).as_posix(),
                sample_rate=info.samplerate,channels=info.channels,frames=info.frames,seconds=info.duration)
            observed.append(entry)
        except Exception as e:
            # Never publish an exception message that may contain a signed URL.
            entry.update(status='bounded_transport_failure',failure_type=type(e).__name__,http_status=getattr(e,'code',None))
            observed.append(entry);stop='Transport failure retained; no retries or replacement candidates';break
        finally:
            write(LOCAL/'progress.json',dict(observations=observed,requests=requests,response_bytes=downloaded_bytes,stop=stop))
    write(output,dict(complete=True,stage='Transport feasibility, not recognition experiment',protocol_sha256=sha(PROTOCOL),
        selected_candidates=len(p['selection_rows']),observed=observed,unattempted_candidates=len(p['selection_rows'])-len(observed),
        exact_original_assets_accepted=sum(r['status']=='accepted_exact_original_bytes' for r in observed),
        stop_reason=stop,network_requests=requests,bounded_response_bytes=downloaded_bytes,
        raw_asset_or_signed_response_exported=False,models_run=0,human_reviews=0,physical_audio_opened=False))
    print('Feasibility result saved; accepted originals='+str(sum(r['status']=='accepted_exact_original_bytes' for r in observed)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
