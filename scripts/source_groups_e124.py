"""Bounded provenance/parent-group audit, no sound downloads or AI scoring."""
import argparse
import csv
from collections import Counter
import hashlib
import html
import io
import json
from pathlib import Path, PureWindowsPath
import re
from urllib.parse import urljoin, urlparse
from collect_japan_e123 import get

ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'.runtime/source-groups-e124'
PROTOCOL=ROOT/'research/protocols/source-groups-e124.json'
OUT=ROOT/'research/data/source-groups-e124'
PACKS={'679336':('takecha','37936'),'34952':('eyecandyuk','2209')}


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8',newline='\n') as f:json.dump(d,f,ensure_ascii=False,indent=2);f.write('\n')


def pack_links(raw,author):
    text=html.unescape(raw.decode('utf-8')).replace('\\/','/')
    paths=re.findall(r'href=["\']([^"\']+)["\']',text)
    result=set()
    for path in paths:
        parsed=urlparse(urljoin('https://freesound.org',path))
        if parsed.hostname=='freesound.org' and re.fullmatch('/people/'+re.escape(author)+r'/packs/\d+/',parsed.path):
            result.add('https://freesound.org'+parsed.path)
    return sorted(result)


def pack_summary(raw,author,selected):
    text=html.unescape(raw.decode('utf-8'))
    match=re.search(r'<title[^>]*>(.*?)</title>',text,re.S|re.I)
    title=re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',match.group(1))).strip() if match else None
    ids=sorted(set(re.findall(r'/people/'+re.escape(author)+r'/sounds/(\d+)/',text)),key=int)
    return dict(page_title=title,observed_same_author_member_ids=ids,selected_id_observed=selected in ids,
                complete_membership_asserted=False,
                limit='One pack page only; pagination, reuploads and actual recording-session identity not inferred')


def csv_summary(raw):
    # Keep physical column positions: upstream actually repeats a feature header.
    # DictReader would silently replace one duplicate column's numeric value.
    table=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    first=next(table,None)
    if not first:raise ValueError('Empty CSV')
    rest=list(table)
    headerless=bool(re.fullmatch(r'road\d+\.wav',first[0]))
    headers=[] if headerless else first
    rows=[first]+rest if headerless else rest
    if not rows or len(rows)>10000 or any(len(row)!=len(first) for row in rows):raise ValueError('Malformed or oversized feature CSV')
    if headerless and not all(re.fullmatch(r'road\d+\.wav',row[0]) for row in rows):
        raise ValueError('Headerless positional filename inference not consistent across all rows')
    choices=[i for i,h in enumerate(headers) if h.strip().casefold() in ('filename','file_name','file name','file','audio_file')]
    if len(choices)>1:raise ValueError('Ambiguous duplicate filename columns')
    index=0 if headerless else (choices[0] if choices else None)
    column=headers[index] if index is not None and headers else None
    filenames=[PureWindowsPath(row[index].replace('/','\\')).name for row in rows] if index is not None else []
    missing=sum(not n for n in filenames)
    parent=[h for h in headers if any(k in h.casefold() for k in ('session','recording_id','parent_id','source_id','location','station','url'))]
    patterns={}
    for name in filenames:
        pattern=re.sub(r'\d+','[number]',name);patterns[pattern]=patterns.get(pattern,0)+1
    return dict(rows=len(rows),physical_records=len(rows)+(not headerless),header_present=not headerless,
                headers=headers,duplicate_header_names={h:n for h,n in Counter(headers).items() if n>1},
                explicit_filename_column=column,filename_column_index=index,
                filename_column_origin='inferred first position: all records match road[number].wav, no feature-column names inferred' if headerless else 'declared header',
                unique_filenames=len(set(filenames)),
                missing_filenames=missing,filename_patterns=patterns,explicit_parent_group_columns=parent,
                session_mapping_established=False,limits='No waveform/feature similarity or source identity inferred from unique numbered filenames')


def fingerprints():
    return {name:sha(ROOT/name) for name in ['scripts/source_groups_e124.py','scripts/collect_japan_e123.py',
        'research/data/japan-candidates-e123/sources.json','research/data/review-e121/figshare-candidate-metadata.json']}


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve audit declaration')
    write(PROTOCOL,dict(purpose='Resolve what public metadata can and cannot establish about recording groups before any new model use',
        timing='After initial web discovery of paper and pack links, before structured group audit/CSV fetch. No model/label experiment.',
        questions=['Do cached Japanese item pages link to an author pack, and what parent scope is actually observable?',
                   'Do the two official LSSiren feature CSV headers expose original source/session/location/URL mapping?',
                   'Does the paper describe mixed source acquisition, segmentation and group-isolated evaluation?'],
        japanese_packs=PACKS,source_pages='Reuse exact E123 local HTML and verify original recorded SHA; no item pages or audio re-downloaded',
        allowed_network='Two discovered pack HTML pages<=1MiB each and two official Figshare feature CSV files<=512KiB each, <=25s/request, no retries. Paper via available primary web index; no CAPTCHA/login interaction.',
        forbidden='No audio/ZIP/weights, model/embedding inference, feature-value modeling, listening, geotag lookup, private author contact or split assignment',
        csv_scope='Verify expected byte length and Figshare publishedMD5, extract headers/filename identities/counts only; raw numeric features stay ignored local',
        decision='A pack is a conservative grouping hint, not proof of identical session. No group mapping means no confirmed source-isolated split; it does not prove actual leakage. Existing2 Japanese sources remain unscored reserved candidates.',
        privacy='Public report contains pack names/IDs, headers/counts and own analysis only; no raw HTML/feature CSV, private paths or audio.',hashes=fingerprints()))
    print('Declared bounded provenance audit; no new audio or model')


def run():
    protocol=read(PROTOCOL)
    if protocol['hashes']!=fingerprints():raise ValueError('Frozen metadata audit inputs changed')
    target=OUT/'audit.json'
    if target.exists():print('Complete audit retained; no requests');return
    LOCAL.mkdir(parents=True,exist_ok=True);packs=[];tables=[]
    clips=read(ROOT/'research/data/japan-candidates-e123/sources.json')['clips']
    for sid,(author,packid) in PACKS.items():
        clip=next(c for c in clips if c['source_id']=='freesound:'+sid)
        source=ROOT/'.runtime/japan-e123'/(sid+'-source.html')
        assert sha(source)==clip['source_page_sha256']
        url='https://freesound.org/people/'+author+'/packs/'+packid+'/'
        assert url in pack_links(source.read_bytes(),author)
        page=LOCAL/('pack-'+packid+'.html')
        if not page.exists():page.write_bytes(get(url,1024*1024))
        summary=pack_summary(page.read_bytes(),author,sid)
        if not summary['page_title'] or 'freesound' not in summary['page_title'].casefold():
            raise ValueError('Unexpected pack response; retain for inspection')
        packs.append(dict(source_id='freesound:'+sid,pack_id=packid,author=author,url=url,
                          page_sha256=sha(page),retained_group=clip['source_group'],**summary))
    meta=read(ROOT/'research/data/review-e121/figshare-candidate-metadata.json')
    for name in ('Ambulance_final.csv','Road_final.csv'):
        entry=next(f for f in meta['files'] if f['name']==name)
        assert entry['size']<=512*1024
        file=LOCAL/name
        if not file.exists():file.write_bytes(get(entry['download_url'],512*1024))
        raw=file.read_bytes()
        assert len(raw)==entry['size'] and hashlib.md5(raw).hexdigest()==entry['computed_md5']
        tables.append(dict(filename=name,bytes=len(raw),sha256=sha(file),published_md5_verified=True,
                           source_url=entry['download_url'],**csv_summary(raw)))
    write(target,dict(complete=True,protocol_sha256=sha(PROTOCOL),japanese_pack_observations=packs,
        official_csv_observations=tables,network_file_download_limit=4,raw_files_publicly_exported=False,
        audio_downloaded=False,models_run=0,human_reviews=0,source_isolation_proven=False,actual_leakage_proven=False))
    print('Saved2 pack pages/2 official CSV metadata audits; no source-isolated split claimed')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
