"""Explicit CC0 public-preview candidates, no login and no private audio.

Author-described isolated event is a candidate, not certified clean ground truth.
Existing bytes are checked/reused; dataset-v0.3 manifest remains untouched.
"""
import hashlib,json,re,sys,urllib.request
from datetime import datetime,timezone
from pathlib import Path
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1]
SOURCES=[('horn_short_534926','car_horn','spurioustransients','534926','author explicitly describes own car recording; isolated sound effect; 0.281 s event'),
         ('siren_yelp_156868','siren','MultiMax2121','156868','edited siren effect; provenance of physical recording not established')]
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab indoor research'}),timeout=40) as f:return f.read()
def main():
    folder=ROOT/'samples/quality-v04';folder.mkdir(exist_ok=True);rows=[]
    for ident,target,author,sid,note in SOURCES:
        source=f'https://freesound.org/people/{author}/sounds/{sid}/';html=folder/(ident+'-source.html')
        if not html.exists():html.write_bytes(get(source))
        text=html.read_text(encoding='utf-8');license_url='https://creativecommons.org/publicdomain/zero/1.0/'
        if not any(link in text for link in (license_url,license_url.replace('https:','http:'))):raise ValueError('Explicit CC0 license missing: '+ident)
        urls=re.findall(r'https://cdn\.freesound\.org/previews/[^"\s<>]+-hq\.mp3',text)
        if not urls:raise ValueError('Official public HQ preview unavailable: '+ident)
        path=folder/(ident+'.mp3')
        if not path.exists():path.write_bytes(get(urls[0]))
        info=sf.info(path)
        rows.append(dict(id=ident,target=target,author=author,source_group='freesound:'+sid,source_url=source,download_url=urls[0],license='CC0 1.0',license_url=license_url,
                         file=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),sample_rate=info.samplerate,channels=info.channels,seconds=info.duration,
                         reference_scope='candidate isolated recording/effect; no independent clean-source audit',clean_isolated_reference=False,human_audited=False,note=note))
    result=dict(retrieved_utc=datetime.now(timezone.utc).isoformat(),clips=rows,notes=['Public compressed preview, not original WAV master.','No listening or target-presence verification performed.','The 49-source historical dataset is unchanged.'])
    (folder/'manifest.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('Fetched/reused',len(rows),'explicit-CC0 candidates')
if __name__=='__main__':main()
