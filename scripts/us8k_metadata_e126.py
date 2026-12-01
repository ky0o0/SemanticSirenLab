"""Metadata-only UrbanSound8K provenance/context audit, no audio/AI requests.

Soundata is linked by the dataset authors as a supported access method. A small
CSV mirror is transport only and must match the metadata MD5 in that official
recommended index. No mirror license statement overrides original provenance.
"""
import argparse,csv,hashlib,io,json,math,re
from collections import Counter,defaultdict
from pathlib import Path
from collect_japan_e123 import get

ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'.runtime/us8k-e126'
OUT=ROOT/'research/data/us8k-metadata-e126'
PROTOCOL=ROOT/'research/protocols/us8k-metadata-e126.json'
INDEX_URL='https://zenodo.org/records/11176928/files/urbansound8k_index_1.0.json?download=1'
INDEX_MD5='1c4940e08c1305c49b592f3d9c103e6f'
CSV_URL='https://huggingface.co/datasets/danavery/urbansound8K/resolve/main/UrbanSound8K.csv'
CLASSES=['air_conditioner','car_horn','children_playing','dog_bark','drilling','engine_idling','gun_shot','jackhammer','siren','street_music']


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8',newline='\n') as f:json.dump(d,f,ensure_ascii=False,indent=2);f.write('\n')


def verified_csv(raw,expected_md5):
    candidates=[('unchanged',raw),('LF-only',raw.replace(b'\r\n',b'\n')),
                ('CRLF-only',raw.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))]
    for mode,data in candidates:
        if hashlib.md5(data).hexdigest()==expected_md5:return data,mode
    raise ValueError('CSV transport does not match checksum in author-recommended Soundata index; no data accepted')


def parse(raw):
    table=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    expected=['slice_file_name','fsID','start','end','salience','fold','classID','class']
    if table.fieldnames!=expected:raise ValueError('Unexpected original metadata columns')
    result=[];seen=set()
    for row in table:
        if None in row or any(v is None for v in row.values()):raise ValueError('Ragged metadata row')
        match=re.fullmatch(r'(\d+)-(\d+)-(\d+)-(\d+)\.wav',row['slice_file_name'])
        if not match or row['slice_file_name'] in seen:raise ValueError('Invalid/duplicate slice identity')
        fsid,cid,occurrence,slice_id=map(int,match.groups())
        if fsid!=int(row['fsID']) or cid!=int(row['classID']) or not 0<=cid<10 or CLASSES[cid]!=row['class']:
            raise ValueError('Filename/class/source columns disagree')
        start,end=float(row['start']),float(row['end']);fold=int(row['fold']);salience=int(row['salience'])
        if not math.isfinite(start+end) or start<0 or end<=start or fold not in range(1,11) or salience not in (1,2):
            raise ValueError('Invalid metadata interval/fold/salience')
        seen.add(row['slice_file_name'])
        result.append(dict(filename=row['slice_file_name'],source_id='freesound:'+str(fsid),class_id=cid,
                           category=row['class'],occurrence_id=occurrence,slice_id=slice_id,
                           start=start,end=end,seconds=end-start,fold=fold,salience=salience))
    return result


def summarize(rows,known):
    by_source=defaultdict(list)
    for row in rows:by_source[row['source_id']].append(row)
    conflicts={sid:sorted({r['fold'] for r in part}) for sid,part in by_source.items() if len({r['fold'] for r in part})>1}
    categories=[]
    for category in CLASSES:
        part=[r for r in rows if r['category']==category];durations=sorted(r['seconds'] for r in part)
        categories.append(dict(category=category,slices=len(part),source_ids=len({r['source_id'] for r in part}),
            foreground=sum(r['salience']==1 for r in part),background=sum(r['salience']==2 for r in part),
            shorter_than975ms=sum(r['seconds']<.975 for r in part),shorter_than480ms=sum(r['seconds']<.480 for r in part),
            minimum_seconds=min(durations,default=None),maximum_seconds=max(durations,default=None),sum_slice_seconds=sum(durations),
            known_source_overlap_slices=sum(r['source_id'] in known for r in part),
            known_source_overlap_ids=len({r['source_id'] for r in part if r['source_id'] in known})))
    overlap=[dict(source_id=sid,US8K_slices=len(part),classes=sorted({r['category'] for r in part}),
                  folds=sorted({r['fold'] for r in part}),known_registry_entries=sorted(set(known[sid])))
             for sid,part in sorted(by_source.items()) if sid in known]
    return dict(metadata_slices=len(rows),source_ids=len(by_source),source_id_fold_conflicts=conflicts,
                category_summary=categories,known_source_overlap=overlap,
                overlap_scope='Known Freesound IDs in exactly3 pinned local registries only; source aliases/authors/pretraining overlap not exhaustively known',
                precision_recall_false_alarm_rate_computed=False,audio_downloaded=False,models_run=0,human_reviews_in_this_project=0,
                label_scope='Published single target-class slice labels; not exhaustive two-target presence/absence or internal acoustic onset labels')


def fingerprints():
    names=['scripts/us8k_metadata_e126.py','scripts/collect_japan_e123.py',
           'research/data/new-source-float-v053/sources.json','samples/dataset/manifest.json',
           'research/data/japan-candidates-e123/sources.json']
    return {n:sha(ROOT/n) for n in names}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve metadata preregistration')
    write(PROTOCOL,dict(purpose='Official-fold/source-ID and label-granularity audit before new dataset/model use',
        timing='After author-site/paper and Soundata index identity lookup; before CSV retrieval or slice/source counts',
        sources=dict(author_site='https://urbansounddataset.weebly.com/urbansound8k.html',
            paper='https://www.justinsalamon.com/uploads/4/3/9/4/4394963/salamon_urbansound_acmmm14.pdf',
            soundata_index=INDEX_URL,index_published_md5=INDEX_MD5,csv_transport=CSV_URL),
        limits='Reuse already fetched1.2MB index and small Zenodo record; one CSV<=1MiB,25s timeout,no retries. No6GB archive/audio/weights or model. Metadata mirror accepted only if exact index checksum matches, allowing LF/CRLF-only bytes only when expectedMD5 proves them.',
        questions=['Check every filename/fsID/class/fold and all8732 index paths without reading audio',
                   'Count class/source/fold/salience and slice durations, including short warnings',
                   'Compare known original Freesound IDs across3 pinned prior registries; keep all overlaps visible',
                   'Separate slice extraction boundaries from exhaustive within-slice target onsets/negative labels'],
        caution='Keep original10fold metadata unchanged; no random resplit or one-fold score presented as benchmark. Slice-duration sums double-count overlaps. No unseen confirmation or target-free background asserted.',
        licensing='Zenodo original record currently reportsCC BY-NC4.0; Soundata conditions text cites3.0 while LICENSE_INFO cites4.0. Record discrepancy, retain noncommercial attribution conditions, do not redistribute audio or silently adopt mirror license.',
        hashes=fingerprints()))
    print('Declared metadata audit before CSV retrieval; no model/audio')


def run():
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints():raise ValueError('Pinned code/known-source registry changed')
    output=OUT/'summary.json'
    if output.exists():print('Complete metadata audit retained; no requests/model');return
    LOCAL.mkdir(parents=True,exist_ok=True)
    index_file=LOCAL/'urbansound8k_index_1.0.json'
    if not index_file.exists():index_file.write_bytes(get(INDEX_URL,2*1024*1024))
    index_raw=index_file.read_bytes();assert hashlib.md5(index_raw).hexdigest()==INDEX_MD5
    index=json.loads(index_raw);expected_md5=index['metadata']['UrbanSound8K.csv'][1]
    transport=LOCAL/'UrbanSound8K-transport.csv'
    if not transport.exists():transport.write_bytes(get(CSV_URL,1024*1024))
    original,serialization=verified_csv(transport.read_bytes(),expected_md5)
    local=LOCAL/'UrbanSound8K.csv'
    if local.exists():assert local.read_bytes()==original
    else:local.write_bytes(original)
    rows=parse(original);assert len(rows)==len(index['clips'])==8732
    for row in rows:
        clip_id=row['filename'][:-4]
        assert index['clips'][clip_id]['audio'][0]=='audio/fold'+str(row['fold'])+'/'+row['filename']
    known=defaultdict(list)
    for name in ['research/data/new-source-float-v053/sources.json','samples/dataset/manifest.json','research/data/japan-candidates-e123/sources.json']:
        data=read(ROOT/name);clips=data.get('clips',[]) if isinstance(data,dict) else data
        for clip in clips:
            sid=clip.get('source_id',clip.get('source_group',''))
            if sid.startswith('freesound:'):known[sid].append(clip.get('id',clip.get('clip_id','unknown')))
    result=summarize(rows,known)
    result.update(complete=True,protocol_sha256=sha(PROTOCOL),index_md5_verified=True,index_sha256=sha(index_file),
                  csv_md5_verified_against_index=expected_md5,csv_sha256=sha(local),csv_transport_sha256=sha(transport),
                  transport_line_ending_recovery=serialization,index_clip_paths_verified=8732,
                  audio_checksums_or_formats_verified=False,physical_audio_opened=False)
    write(output,result)
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/'categories.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(result['category_summary'][0]));w.writeheader();w.writerows(result['category_summary'])
    write(OUT/'known-overlaps.json',result['known_source_overlap'])
    print('Checked8732 metadata/index identities; no audio, model, split or accuracy')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
