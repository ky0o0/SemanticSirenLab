"""Pinned ESC target/controlled-background corpus. No AI, playback, uploads or legacy changes."""
import argparse,collections,csv,hashlib,io,json,re,time,urllib.request,uuid,wave
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REV='33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6'
BASE=f'https://raw.githubusercontent.com/karolpiczak/ESC-50/{REV}/'
ALLOWED={'CC0','CC-BY','CC-BY-NC'}
LEASE_TOKEN=None
def sha(data):return hashlib.sha256(data).hexdigest()
def blob(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def download(url,limit=2_000_000):
    request=urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab-noncommercial-research'})
    with urllib.request.urlopen(request,timeout=30) as response:data=response.read(limit+1)
    if len(data)>limit:raise ValueError('Download exceeds expected metadata/audio size')
    return data
def checked(url,expected,cache):
    if cache.is_file():
        data=cache.read_bytes()
        if blob(data)!=expected['sha']:raise RuntimeError('Existing pinned file changed: '+cache.name)
        return data
    data=download(url)
    if len(data)!=expected['size'] or blob(data)!=expected['sha']:raise RuntimeError('Pinned Git blob mismatch')
    cache.parent.mkdir(parents=True,exist_ok=True);partial=cache.with_suffix(cache.suffix+'.partial');partial.write_bytes(data);partial.replace(cache);return data
def fetch(a):
    folder=ROOT/'samples/esc-targets-v053';folder.mkdir(exist_ok=True)
    pins=ROOT/'config/esc-targets-v053.json'
    if pins.is_file():
        prior=read(pins)
        if prior['revision']!=REV:raise RuntimeError('Pinned corpus revision changed')
        tree=prior['git_blobs']
    else:
        data=json.loads(download(f'https://api.github.com/repos/karolpiczak/ESC-50/git/trees/{REV}?recursive=1'))
        if data.get('truncated'):raise RuntimeError('Git tree truncated')
        tree={r['path']:{'sha':r['sha'],'size':r['size']} for r in data['tree'] if r['type']=='blob' and (r['path'] in ('meta/esc50.csv','LICENSE') or r['path'].startswith('audio/') and r['path'].endswith('.wav'))}
        pins.write_text(json.dumps({'repository':'https://github.com/karolpiczak/ESC-50','revision':REV,'git_blobs':tree,'scope':'Pinned upstream blob fingerprints, not downloaded audio or model weights'},indent=2),encoding='utf-8')
    # Reuse existing verified metadata, otherwise keep a separate pinned copy.
    meta={}
    for name,local in [('meta/esc50.csv',ROOT/'samples/esc50.csv'),('LICENSE',ROOT/'samples/ESC50-LICENSE.txt')]:
        if local.is_file() and blob(local.read_bytes())==tree[name]['sha']:meta[name]=local.read_bytes()
        else:meta[name]=checked(BASE+name,tree[name],folder/('esc50.csv' if name.startswith('meta/') else 'LICENSE.txt'))
    text=meta['LICENSE'].decode('utf-8');pattern=re.compile(r'^- \[(.+?)\.ogg\]: clip derived from (.*?) \((https?://.*?)\) by (.*?) \[([^]]+)\]',re.M)
    attribution={m[1]:dict(title=m[2],original_url=m[3],author=m[4],source_license=m[5]) for m in pattern.finditer(text)}
    old=read(ROOT/'samples/dataset/manifest.json')['clips'];old_groups={r.get('source_group') for r in old};rows=list(csv.DictReader(io.StringIO(meta['meta/esc50.csv'].decode('utf-8'))))
    candidates=[];excluded=[]
    for row in rows:
        if row['category'] not in ('siren','car_horn','engine','wind','rain'):continue
        if not re.fullmatch(r'[1-5]-\d+-[A-Z]-\d+\.wav',row['filename']):raise ValueError('Unexpected audio path')
        key=row['filename'][:-4].rsplit('-',1)[0];license=attribution.get(key)
        if not license or license['source_license'] not in ALLOWED:
            excluded.append(dict(file=row['filename'],category=row['category'],reason='Unparsed or non-whitelisted source license',source_license=license['source_license'] if license else None));continue
        candidates.append({**row,**license,'source_group':'freesound:'+row['src_file']})
    target=[r for r in candidates if r['category'] in ('siren','car_horn')]
    # Five genuinely new source-ID groups per background, chosen without model scores.
    background=[]
    for category in ('engine','wind','rain'):
        possible=sorted([r for r in candidates if r['category']==category and r['source_group'] not in old_groups],key=lambda r:hashlib.sha256(r['source_group'].encode()).hexdigest())
        seen=set()
        for row in possible:
            if row['source_group'] in seen:continue
            background.append(row);seen.add(row['source_group'])
            if len(seen)==5:break
        if len(seen)!=5:raise RuntimeError('Not enough unseen background source groups')
    selected=target+background
    existing_paths=[ROOT/r['file'] for r in old if r.get('category') in ('siren','car_horn','other_emergency_siren')]
    existing_paths+=[ROOT/'samples/esc50-siren.wav']
    reuse={blob(p.read_bytes()):p for p in existing_paths if p.is_file()}
    result=[];failed=[];new_downloads=reused=0;start=time.monotonic();consecutive_errors=0
    for row in selected:
        if LEASE_TOKEN:
            from development_guard import operate
            if not operate(ROOT,'renew',token=LEASE_TOKEN)['ok']:raise RuntimeError('Audio-fetch development lease lost; stopped')
        record={**row,'id':'esc_v053_'+row['filename'][:-4].replace('-','_'),'source_url':f'https://github.com/karolpiczak/ESC-50/blob/{REV}/LICENSE','download_url':BASE+'audio/'+row['filename'],'dataset_license':'CC BY-NC3.0; noncommercial research only, per-source attribution retained','dataset_license_url':'https://creativecommons.org/licenses/by-nc/3.0/','previously_used_source_group':row['source_group'] in old_groups,'clean_isolated_reference':False,'event_boundaries_verified':False,'human_reviewed_in_this_project':False,'traffic_emergency_subtype_verified':False,'country_from_source':None,'training_overlap_with_yamnet':'unverified','recording_type':'real ESC source fragment; category metadata, not a clean reference','git_blob_sha1':tree['audio/'+row['filename']]['sha']}
        expected=tree['audio/'+row['filename']];dest=folder/row['filename'];source=reuse.get(expected['sha'])
        try:
            if source is not None:data=source.read_bytes();record['file']=source.relative_to(ROOT).as_posix();reused+=1
            elif dest.is_file():data=checked(record['download_url'],expected,dest);record['file']=dest.relative_to(ROOT).as_posix();reused+=1
            elif a.fetch and time.monotonic()-start<600 and consecutive_errors<3:data=checked(record['download_url'],expected,dest);record['file']=dest.relative_to(ROOT).as_posix();new_downloads+=1
            else:
                record['available']=False;record['planned_relative_file']=dest.relative_to(ROOT).as_posix();result.append(record);continue
            if blob(data)!=expected['sha'] or len(data)!=expected['size']:raise RuntimeError('Reused file no longer matches pinned source')
            with wave.open(io.BytesIO(data)) as audio:rate,channels,frames,width=audio.getframerate(),audio.getnchannels(),audio.getnframes(),audio.getsampwidth()
            if (rate,channels,frames,width)!=(44100,1,220500,2):raise RuntimeError('Unexpected ESC PCM format')
            record.update(available=True,sha256=sha(data),sample_rate=rate,channels=channels,frames=frames,seconds=frames/rate);result.append(record);consecutive_errors=0
        except Exception as error:failed.append(dict(file=row['filename'],reason=type(error).__name__));record['available']=False;result.append(record);consecutive_errors+=1
    manifest={'revision':REV,'scope':'Known-license real source fragments; no model inference or reviewed event truth. Full ESC license remains noncommercial even for CC0 source fragments. No audio redistributed in Git/packages.','selection_before_scores':'All parsable Siren/Car Horn with CC0/BY/BY-NC source attribution;5 new source groups each engine/wind/rain by stable group hash. Sampling+ and unknown license excluded.','metadata_sha256':{k:sha(v) for k,v in meta.items()},'source_count':len(result),'source_groups':len({r['source_group'] for r in result}),'new_source_groups':len({r['source_group'] for r in result if not r['previously_used_source_group']}),'available':sum(r['available'] for r in result),'new_downloads_this_run':new_downloads,'verified_existing_files_reused_this_run':reused,'category_counts':dict(collections.Counter(r['category'] for r in result)),'excluded':excluded,'failures':failed,'clips':result,'physical_audio_opened':False}
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:v for k,v in manifest.items() if k not in ('clips','excluded')},ensure_ascii=False))
def main():
    global LEASE_TOKEN
    parser=argparse.ArgumentParser();parser.add_argument('--fetch',action='store_true');parser.add_argument('--managed',action='store_true',help='Acquire independent idle-project lease for manual one-click use');a=parser.parse_args()
    if not a.managed:fetch(a);return
    from development_guard import operate
    lease=operate(ROOT,'acquire',owner='manual-audio-fetch-'+uuid.uuid4().hex)
    if not lease['ok']:raise SystemExit('Project development or experiment is active. Audio fetch skipped; no process was stopped.')
    LEASE_TOKEN=lease['token']
    try:fetch(a)
    finally:operate(ROOT,'release',token=LEASE_TOKEN);LEASE_TOKEN=None
if __name__=='__main__':main()
