"""Two preselected licensed Japanese public previews; no scoring or playback.

Original authenticated WAV downloads are not requested. Audio/HTML stay ignored.
Only provenance and actual file-format observations enter the public manifest.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import urllib.request
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
LOCAL=ROOT/'.runtime/japan-e123'
PROTOCOL=ROOT/'research/protocols/japan-candidates-e123.json'
OUTPUT=ROOT/'research/data/japan-candidates-e123/sources.json'
SOURCES=[
    dict(id='679336',author='takecha',title='2023.03.19.03:55 Shinjuku',original_seconds=25.719,
         license='CC0 1.0',license_url='https://creativecommons.org/publicdomain/zero/1.0/',
         purpose='Author-described Japanese siren with air-conditioner background; vehicle subtype unknown'),
    dict(id='34952',author='eyecandyuk',title='Police_Siren_Tokyo.WAV',original_seconds=20.610,
         license='CC BY-NC4.0',license_url='https://creativecommons.org/licenses/by-nc/4.0/',
         purpose='Author-described distant Japanese siren; police/firetruck subtype disputed on page, keep unknown')]


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')


def preview_url(raw,source):
    text=html.unescape(raw.decode('utf-8')).replace('\\/','/')
    license_url=source['license_url']
    if license_url not in text.replace('http://creativecommons.org/','https://creativecommons.org/'):
        raise ValueError('Expected explicit source-page license missing')
    urls=set(re.findall(r'https://cdn\.freesound\.org/previews/\d+/'+re.escape(source['id'])+r'_\d+-hq\.mp3',text))
    if len(urls)!=1:raise ValueError('Expected one official public HQ preview for the selected exact sound ID')
    return next(iter(urls))


def get(url,limit):
    request=urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab noncommercial indoor audio research'})
    with urllib.request.urlopen(request,timeout=25) as response:
        data=response.read(limit+1)
    if not data or len(data)>limit:raise ValueError('Empty or oversized response')
    return data


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve source selection protocol')
    write(PROTOCOL,dict(purpose='Reserve previously unscored Japanese field-recording candidates, NOT verified event truth',
        timing='After source-page description/license discovery, before public-preview collection, model scoring or listening',
        selection=SOURCES,selection_method='Two explicit primary-page Japanese siren scenes from different authors; no AI-score filtering. Not asserted ambulance or clean source.',
        role='reserved_unscored_candidate only. No train/validation/confirmatory-test assignment yet; human event review and upstream alias grouping needed first.',
        group='Conservatively group future takes by Freesound author, not just clip ID. Compare existing item IDs and exact audio hashes; unknown aliases/pretraining overlap remain.',
        bounds='2 official pages<=1MiB each +2 advertised public previews<=2MiB each;25s/request; no retries/login/originalWAV/range bypass/bulk crawling. Complete files reused, originals never normalized.',
        licensing='Explicit source-page link checked on fetched page: CC0 or CC BY-NC4.0. Noncommercial educational research, attribution saved; no audio/HTML redistributed on Git.',
        measurements='Encoded preview SHA/bytes, decoded sample rate/channels/frames/duration only, no peaks/AI scores/subjective review used to select. All candidates retained or failure stated.',
        labels='Author siren hint only, neither verified presence/absence nor exact vehicle subtype. Stereo is not proven binaural, compressed preview is not original PCM master.',
        physical_audio_opened=False,model_scoring_allowed_in_this_stage=False,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    print('Prepared2 candidates before audio download; no model/audio device')


def collect():
    p=json.loads(PROTOCOL.read_text(encoding='utf-8'))
    assert p['script_sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest() and p['selection']==SOURCES
    if OUTPUT.exists():print('Complete candidates retained; no network or scoring');return
    import soundfile as sf
    existing=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']
    previous=json.loads((ROOT/'research/data/new-source-float-v053/sources.json').read_text(encoding='utf-8'))
    known_ids={s['source_group'] for s in existing+previous}
    known_hashes={s['sha256'] for s in existing+previous}
    LOCAL.mkdir(parents=True,exist_ok=True);rows=[];failures=[]
    for source in SOURCES:
        try:
            assert 'freesound:'+source['id'] not in known_ids
            page='https://freesound.org/people/'+source['author']+'/sounds/'+source['id']+'/'
            saved=LOCAL/(source['id']+'-source.html')
            if not saved.exists():saved.write_bytes(get(page,1024*1024))
            raw=saved.read_bytes();url=preview_url(raw,source)
            audio=LOCAL/(source['id']+'-hq.mp3')
            if not audio.exists():
                content=get(url,2*1024*1024)
                pending=audio.with_suffix('.mp3.partial');pending.write_bytes(content)
                info=sf.info(pending)
                if abs(info.duration-source['original_seconds'])>.2 or info.channels!=2:
                    raise ValueError('Preview duration/channels inconsistent with selected source metadata')
                pending.replace(audio)
            info=sf.info(audio);digest=hashlib.sha256(audio.read_bytes()).hexdigest()
            if digest in known_hashes:raise ValueError('Exact preview bytes already used; not a new source')
            known_hashes.add(digest)
            rows.append(dict(clip_id='japan_fs_'+source['id'],source_id='freesound:'+source['id'],
                source_group='freesound-author:'+source['author'],author=source['author'],title=source['title'],
                source_url=page,license=source['license'],license_url=source['license_url'],download_url=url,
                file=audio.relative_to(ROOT).as_posix(),sha256=digest,bytes=audio.stat().st_size,
                source_page_sha256=hashlib.sha256(raw).hexdigest(),sample_rate=info.samplerate,channels=info.channels,
                frames=info.frames,seconds=info.duration,recording='Lossy public preview of author-described real Japanese field recording',
                country_from_author='Japan',vehicle_subtype='unverified',author_description_purpose=source['purpose'],
                clean_isolated_reference=False,verified_target_presence=None,verified_target_absence=None,
                role='reserved_unscored_candidate',project_AI_scoring_performed=False,human_listening_performed=False,
                unknown_pretraining_or_source_alias_overlap=True,physical_audio_opened=False))
        except Exception as e:
            failures.append(dict(source_id=source['id'],reason=type(e).__name__+': '+str(e)))
        write(LOCAL/'progress.json',dict(completed_ids=[r['source_id'] for r in rows],failures=failures))
    if failures:
        print('Bounded collection incomplete; preserved completed files and failure, no automatic retries')
        raise RuntimeError('Inspect ignored local progress; no incomplete public manifest accepted')
    assert len(rows)==2
    write(OUTPUT,dict(complete=True,protocol_sha256=hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        retrieved_utc=datetime.now(timezone.utc).isoformat(),clips=rows,models_run=0,human_reviews=0,
        physical_audio_opened=False,audio_uploaded=False))
    print('Collected2 actual previews; formats/hashes saved,0 model calls/0 listening')


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['prepare','collect']);args=a.parse_args()
    prepare() if args.action=='prepare' else collect()
