"""Bounded official-training-split audio collection via standard HTTP byte ranges.

Never downloads the entire3.84GB archive, opens devices, performs AI inference,
or equates dominant HN/AL metadata with verified CarHorn/Siren event labels.
"""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import time
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'.runtime/datasets/urtsed'
OUT=ROOT/'research/data/dataset-audit-e118'
PROTOCOL=ROOT/'research/protocols/urtsed-collection-e118.json'
URL='https://zenodo.org/records/23993609/files/audio.zip?download=1'
SIZE=3837610530


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.partial')
    tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    for attempt in range(5):
        try:tmp.replace(p);return
        except PermissionError:
            if attempt==4:raise
            time.sleep(.05)
def table(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve existing source selection')
    meta=LOCAL/'meta.csv'
    if hashlib.md5(meta.read_bytes()).hexdigest()!='fdd6a5bac65c88aac7bfec0aa57cea52':raise ValueError('Official metadata changed')
    sources=table(meta);selected=[];groups=set()
    for category in ['HN','AL','NB','CN','SL','LV']:
        pool=sorted((r for r in sources if r['split']=='train' and r['class_code']==category),
                    key=lambda r:hashlib.sha256(('E118-20261201:'+r['clip_id']).encode()).hexdigest())
        count=0
        for row in pool:
            group=row['station_id']+'/'+row['date']
            if group in groups:continue
            selected.append(row);groups.add(group);count+=1
            if count==4:break
        if count!=4:raise ValueError('Cannot form requested pre-score source selection')
    write(PROTOCOL,dict(purpose='New-domain traffic/background review candidates after small-head failure; label/provenance preparation, not model evaluation',
        source_page='https://zenodo.org/records/23993609',license='CC BY-NC4.0, Li et al.2026 URTSEDv1.0, DOI10.5281/zenodo.23993609',
        selected_before_any_model_scores=True,selection='4 train clips each HN/AL/NB/CN/SL/LV, deterministic SHA order; unique station/day across selection',
        sources=selected,source_metadata_sha256=sha(meta),script_sha256=sha(Path(__file__)),
        audio_url=URL,archive_bytes=SIZE,published_archive_md5='8db16376767495da4d030c2cd7ed9015',
        retrieval='Read-only HTTPS Range206, exact Content-Range and total size; ZIP central directory, per-entry CRC, record local SHA; max32MiB fetched/2MiB per read/2MiB uncompressed per clip/300seconds per invocation',
        integrity_limit='Full archive MD5 cannot be verified without entire archive; never claim it was. Per-entry ZIP CRC and local SHA identify extracted files, not an upstream signed per-file digest.',
        label_limits='HN broad horn/warning and AL alarm-like; no exact two-class event truth or independently verified negatives. Original10s dominant labels remain unchanged.',
        exclusions=['validation/test/holdout downloads','new model scores','training','physical microphone/output','audio publication']))
    print('Frozen24 new train-only review candidates,24 station/day groups; no audio downloaded')


def validate_response(status,content_range,start,end):
    expected=f'bytes {start}-{end}/{SIZE}'
    if status!=206 or content_range!=expected:raise ValueError('HTTP range was ignored or archive identity/size changed')


class Ranges(io.RawIOBase):
    def __init__(self):self.position=0;self.fetched=0;self.requests=0;self.deadline=time.monotonic()+300
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.position
    def seek(self,offset,whence=0):
        position=offset if whence==0 else self.position+offset if whence==1 else SIZE+offset if whence==2 else -1
        if not 0<=position<=SIZE:raise ValueError('Invalid ZIP byte position')
        self.position=position;return position
    def read(self,n=-1):
        if n<0:n=SIZE-self.position
        n=min(n,SIZE-self.position)
        if n==0:return b''
        if n>2*1024*1024 or self.fetched+n>32*1024*1024 or time.monotonic()>self.deadline:
            raise RuntimeError('Bounded range collection limit reached; existing clips retained')
        start=self.position;end=start+n-1
        buffer=bytearray()
        for attempt in range(3):
            remaining=n-len(buffer);at=start+len(buffer)
            if self.fetched+remaining>32*1024*1024 or time.monotonic()>self.deadline:raise RuntimeError('Retry budget/time reached')
            req=urllib.request.Request(URL,headers={'Range':f'bytes={at}-{end}','User-Agent':'SemanticSirenLab noncommercial research'})
            self.requests+=1
            with urllib.request.urlopen(req,timeout=30) as response:
                validate_response(response.status,response.headers.get('Content-Range'),at,end)
                received=bytearray()
                while len(received)<=remaining:
                    part=response.read(min(65536,remaining+1-len(received)))
                    if not part:break
                    received.extend(part)
                headers={k:response.headers.get(k) for k in ['Content-Range','Content-Length','Content-Encoding','Transfer-Encoding']}
            self.fetched+=len(received)
            if len(received)>remaining:raise ValueError('Oversized HTTP body refused')
            buffer.extend(received)
            if len(buffer)==n:break
            failure=dict(kind='Truncated HTTP range; continue only at exact next byte',start=at,end=end,
                expected_bytes=remaining,received_bytes=len(received),headers=headers,attempt=attempt+1,completed_sources_retained=True)
            LOCAL.mkdir(parents=True,exist_ok=True)
            with (LOCAL/'range-failures.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(failure)+'\n')
            if attempt==2:raise ValueError('Incomplete/oversized HTTP range after3 bounded attempts; sources retained')
        self.position+=n
        return bytes(buffer)


def run():
    protocol=read(PROTOCOL)
    if sha(Path(__file__))!=protocol['script_sha256'] or sha(LOCAL/'meta.csv')!=protocol['source_metadata_sha256']:
        raise ValueError('Frozen collection code/metadata changed')
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'summary.json').exists() and read(OUT/'summary.json').get('complete'):
        print('Completed24 sources retained; no repeated download');return
    records=[]
    if (OUT/'sources.json').exists():records=read(OUT/'sources.json')
    import soundfile as sf
    remote=Ranges()
    try:
        with zipfile.ZipFile(remote) as z:
            for source in protocol['sources']:
                clip=source['clip_id']
                if not re.fullmatch(r'URTSED_\d{6}',clip):raise ValueError('Unexpected clip identifier')
                existing=next((r for r in records if r['clip_id']==clip),None)
                destination=LOCAL/'audio'/(clip+'.flac')
                if existing:
                    if sha(destination)!=existing['sha256']:raise ValueError('Preserve changed existing source')
                    continue
                names=[n for n in z.namelist() if n=='audio/'+clip+'.flac' or n==clip+'.flac']
                if len(names)!=1:raise ValueError('Expected one exact audio entry: '+clip)
                info=z.getinfo(names[0])
                if info.file_size>2*1024*1024 or info.compress_size>2*1024*1024:raise ValueError('Unexpectedly large audio entry')
                payload=z.read(info)  # ZIP verifies complete entry CRC.
                if len(payload)!=info.file_size:raise ValueError('ZIP entry length mismatch')
                description=sf.info(io.BytesIO(payload))
                if description.samplerate!=48000 or description.channels!=1 or description.frames!=480000 or description.subtype!='PCM_16':
                    raise ValueError('Audio format differs from official dataset specification')
                destination.parent.mkdir(parents=True,exist_ok=True)
                if destination.exists():raise FileExistsError('Untracked previous file preserved: '+clip)
                partial=destination.with_suffix('.partial');partial.write_bytes(payload);partial.replace(destination)
                records.append(dict(**source,source_group='urtsed:'+source['station_id']+':'+source['date'],
                    file=destination.relative_to(ROOT).as_posix(),sha256=sha(destination),zip_crc32=f'{info.CRC:08x}',
                    bytes=len(payload),sample_rate=48000,channels=1,frames=480000,seconds=10.,
                    license='CC BY-NC4.0',source_doi='10.5281/zenodo.23993609',
                    target_event_annotation='unverified; keep original dominant class_code',physical_audio_opened=False))
                write(OUT/'sources.json',records)
                write(OUT/'progress.json',dict(completed=len(records),selected=24,physical_audio_opened=False))
    finally:
        write(OUT/'retrieval-last.json',dict(bytes_fetched_this_invocation=remote.fetched,http_requests=remote.requests,
            entire_archive_downloaded=False,full_archive_md5_verified=False,physical_audio_opened=False))
    assert len(records)==24 and len({r['source_group'] for r in records})==24
    write(OUT/'summary.json',dict(complete=True,real_recorded_clips=24,station_day_groups=24,total_seconds=240.,
        categories=dict(collections.Counter(r['class_code'] for r in records)),split='Official train only; validation/test/holdout untouched',
        local_audio_bytes=sum(r['bytes'] for r in records),new_model_inferences=0,training_performed=False,
        audio_published=False,physical_audio_opened=False,all_entry_crc_passed=True,local_sha256_recorded=True,
        full_archive_md5_verified=False,notes=protocol['label_limits'],protocol_sha256=sha(PROTOCOL)))
    print('Collected24 real10-second sources via bounded ranges; zero AI/playback; no event labels invented')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','self-test']);a=p.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='run':run()
    else:
        validate_response(206,f'bytes 1-2/{SIZE}',1,2)
        for status,value in [(200,None),(206,'bytes 0-1/10'),(206,f'bytes 1-3/{SIZE}')]:
            refused=False
            try:validate_response(status,value,1,2)
            except ValueError:refused=True
            assert refused
        r=Ranges()
        try:r.read(3*1024*1024)
        except RuntimeError:pass
        else:raise AssertionError('Unbounded read was allowed')
        print('4 range/refusal guards passed without network/audio')
