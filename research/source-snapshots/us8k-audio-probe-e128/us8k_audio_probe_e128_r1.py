"""E128 amendment: documented /rows route after recorded /filter HTTP503.

Original selection/failure remain immutable. No inference, playback or fitting.
"""
import argparse,csv,hashlib,json,time,urllib.request
from urllib.parse import urlencode,urlparse
from us8k_audio_probe_e128 import ROOT,read,write,sha,checked_row,asset_url

PROTOCOL=ROOT/'research/protocols/us8k-audio-probe-e128-r1.json'
OUT=ROOT/'research/data/us8k-audio-probe-e128/r1-attempt.json'
LOCAL=ROOT/'.runtime/us8k-e128-r1'


def fingerprints():
    names=['scripts/us8k_audio_probe_e128_r1.py','scripts/us8k_audio_probe_e128.py',
           'research/protocols/us8k-audio-probe-e128.json','research/data/us8k-audio-probe-e128/attempt.json']
    return {n:sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve explicit amendment')
    original=read(ROOT/'research/protocols/us8k-audio-probe-e128.json')
    failed=read(ROOT/'research/data/us8k-audio-probe-e128/attempt.json')
    assert failed['network_requests']==1 and failed['observed'][0]['http_status']==503
    write(PROTOCOL,dict(reason='One actual /filter request returned503 before metadata/audio. Preserve original; bounded alternative documented /rows, not a retry loop.',
        method='Same16 preselected sources, order, labels, folds1-8, full originalMD5 acceptance, no model/quality selection. Direct /rows at originalCSVoffset, strict8 metadata fields. If row order differs or first assetMD5 differs, stop this route. No filename/path guessing or re-encoding.',
        supervision_and_licensing='All original E128 restrictions remain: no fitting or accuracy/FPR/FNR claims; no audio/raw signed responses uploaded; NC noncommercial research. Original folds9/10 untouched.',
        bounds='At most16 metadata512KiB +16 assets2MiB,25sec/request,180sec cumulative request-start budget,external220sec timeout; no request retries; stop on first failure/mismatch.',
        docs='https://huggingface.co/docs/dataset-viewer/en/rows',selection_rows=original['selection_rows'],
        csv_sha256=original['csv_sha256'],index_sha256=original['index_sha256'],hashes=fingerprints()))
    print('Explicit r1 amendment reserved; no new network requests')


def run():
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints():raise ValueError('Pinned amendment changed')
    if OUT.exists():print('Completed r1 retained; no requests');return
    assert sha(ROOT/'.runtime/us8k-e126/UrbanSound8K.csv')==p['csv_sha256']
    assert sha(ROOT/'.runtime/us8k-e126/urbansound8k_index_1.0.json')==p['index_sha256']
    with (ROOT/'.runtime/us8k-e126/UrbanSound8K.csv').open(encoding='utf-8-sig',newline='') as f:
        offsets={r['slice_file_name']:i for i,r in enumerate(csv.DictReader(f))}
    LOCAL.mkdir(parents=True,exist_ok=True)
    observations=[];requests=0;response_bytes=0;start=time.monotonic();stop='all fixed candidates examined'
    def get(url,cap):
        nonlocal requests,response_bytes
        if time.monotonic()-start>180:raise TimeoutError('Bounded probe deadline')
        requests+=1
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab noncommercial indoor research'}),timeout=25) as response:
            data=response.read(cap+1)
        response_bytes+=len(data)
        if not data or len(data)>cap:raise ValueError('Response byte bound')
        return data
    for expected in p['selection_rows']:
        filename=expected['slice_file_name'];entry=dict(filename=filename,source_id='freesound:'+expected['fsID'],
            original_fold=int(expected['fold']),author_slice_class=expected['class'],expected_original_md5=expected['expected_original_md5'])
        try:
            query='https://datasets-server.huggingface.co/rows?'+urlencode(dict(dataset='danavery/urbansound8K',config='default',split='train',offset=offsets[filename],length=1))
            raw=get(query,512*1024);(LOCAL/(filename+'.rows.json')).write_bytes(raw)
            row=checked_row(json.loads(raw),expected);entry['metadata_all_fields_matched']=True
            url,mime=asset_url(row['audio']);entry.update(asset_host=urlparse(url).hostname,declared_asset_type=mime)
            raw=get(url,2*1024*1024);md5=hashlib.md5(raw).hexdigest()
            entry.update(actual_asset_md5=md5,asset_sha256=hashlib.sha256(raw).hexdigest(),downloaded_asset_bytes=len(raw),format_header_hex=raw[:12].hex())
            if md5!=expected['expected_original_md5']:
                (LOCAL/(filename+'.REJECTED-transport')).write_bytes(raw)
                entry['status']='rejected_not_original_bytes';observations.append(entry)
                stop='First viewer assetMD5 mismatch; no original-byte acceptance or further assets';break
            import soundfile as sf
            audio=LOCAL/'audio'/filename;audio.parent.mkdir(exist_ok=True);audio.write_bytes(raw);info=sf.info(audio)
            entry.update(status='accepted_exact_original_bytes',sample_rate=info.samplerate,channels=info.channels,frames=info.frames,seconds=info.duration)
            observations.append(entry)
        except Exception as e:
            entry.update(status='bounded_route_failure',failure_type=type(e).__name__,http_status=getattr(e,'code',None))
            observations.append(entry);stop='First failure retained; no retries or different source substitution';break
        finally:
            write(LOCAL/'progress.json',dict(observations=observations,requests=requests,response_bytes=response_bytes,stop=stop))
    write(OUT,dict(complete=True,protocol_sha256=sha(PROTOCOL),observed=observations,selected_candidates=len(p['selection_rows']),
        unattempted_candidates=len(p['selection_rows'])-len(observations),network_requests=requests,bounded_response_bytes=response_bytes,
        exact_original_assets_accepted=sum(r['status']=='accepted_exact_original_bytes' for r in observations),stop_reason=stop,
        models_run=0,human_reviews=0,physical_audio_opened=False,raw_asset_or_signed_response_exported=False))
    print('Bounded r1 result saved; exact originals='+str(sum(r['status']=='accepted_exact_original_bytes' for r in observations)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
