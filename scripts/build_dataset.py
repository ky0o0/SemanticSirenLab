"""仅下载明确许可的公开实录，保留网页快照、哈希、原媒体与解码信息。"""
import csv, hashlib, json, re, urllib.request
from pathlib import Path
import soundfile as sf

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'samples/dataset'; DEST.mkdir(parents=True,exist_ok=True)

def download(url,path):
    if not path.exists():
        request=urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab research dataset (local, no upload)'})
        with urllib.request.urlopen(request,timeout=60) as response:path.write_bytes(response.read())
    return path

def info(path):
    sound=sf.info(path)
    return dict(sample_rate=sound.samplerate,channels=sound.channels,frames=sound.frames,seconds=sound.duration,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),file=str(path.relative_to(ROOT)).replace('\\','/'))

def main():
    rows=[]
    existing=[('japan_kyoto','japanese_ambulance','MrAuralization','https://freesound.org/people/MrAuralization/sounds/168621/','CC BY 4.0','https://creativecommons.org/licenses/by/4.0/',ROOT/'samples/japanese-ambulance-preview.mp3',True),
              ('esc_siren','other_emergency_siren','radiopassiveboy / ESC-50','https://github.com/karolpiczak/ESC-50','ESC-50 CC BY-NC 3.0; source CC0','https://creativecommons.org/licenses/by-nc/3.0/',ROOT/'samples/esc50-siren.wav',True),
              ('rain','rain_negative','cognito perceptu / ESC-50','https://github.com/karolpiczak/ESC-50','ESC-10 CC BY 3.0; source CC0','https://creativecommons.org/licenses/by/3.0/',ROOT/'samples/esc50-rain.wav',False)]
    for ident,category,author,url,license,license_url,path,target in existing:
        rows.append(dict(id=ident,category=category,author=author,source_url=url,license=license,license_url=license_url,
                         target_label_from_source=target,clean_isolated_reference=False,recording_type='field recording; compressed preview' if path.suffix=='.mp3' else 'field recording; ESC-50 excerpt',training_overlap='possible / unknown',**info(path)))
    freesound=[('japan_chiba','japanese_siren_scene','RutgerMuller','613280',True),('japan_kyoto2','japanese_ambulance','Trinity101','70052',True),
               ('bicycle_bell','bicycle_bell','nolan.creative','789743',False),('crowd','crowd_conversation','nincamindza07','845919',False),
               ('city','urban_traffic','craigsmith','479562',None)]
    for ident,category,author,soundid,target in freesound:
        url=f'https://freesound.org/people/{author}/sounds/{soundid}/'
        html=download(url,DEST/(ident+'-source.html')).read_text(encoding='utf-8')
        licenses=re.findall(r'https?://creativecommons.org/(?:licenses/[^/]+/[0-9.]+/|publicdomain/zero/[0-9.]+/)',html)
        if not licenses:raise RuntimeError('No explicit CC license: '+url)
        license_url=licenses[-1].replace('http:','https:')
        media=re.findall(r'https://cdn\.freesound\.org/previews/[^"\s<>]+-hq\.mp3',html)
        if not media:raise RuntimeError('No public HQ preview: '+url)
        preview=media[0];path=download(preview,DEST/(ident+'.mp3'))
        rows.append(dict(id=ident,category=category,author=author,source_url=url,download_url=preview,license=license_url,license_url=license_url,
                         target_label_from_source=target,clean_isolated_reference=False,recording_type='real field/mechanical recording; lossy public preview, not original master',
                         training_overlap='post-2023 upload; recording provenance still requires independent verification' if soundid in ('789743','845919') else 'possible / unknown',**info(path)))
    metadata=list(csv.DictReader((ROOT/'samples/esc50.csv').open()))
    full_license=(ROOT/'samples/ESC50-LICENSE.txt').read_text()
    for category in ('car_horn','engine','wind'):
        chosen=[r for r in metadata if r['category']==category][:2]
        for i,row in enumerate(chosen):
            filename=row['filename']; path=download('https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/'+filename,DEST/filename)
            key=filename.rsplit('-',1)[0]+'.ogg'
            attribution=next((line for line in full_license.splitlines() if '['+key+']' in line),'see ESC50-LICENSE.txt')
            rows.append(dict(id=category+str(i+1),category=category,author=attribution,source_url='https://github.com/karolpiczak/ESC-50',download_url='https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/'+filename,
                             license='ESC-50 CC BY-NC 3.0 plus per-clip source license',license_url='https://creativecommons.org/licenses/by-nc/3.0/',target_label_from_source=False,
                             clean_isolated_reference=False,recording_type='real field recording excerpt',training_overlap='possible / unknown',**info(path)))
    for row in rows:row['manually_audited_target_presence']=None
    manifest={'created_date':'2026-11-27','purpose':'indoor research only','notes':['Class labels from source descriptions, not blind human verification.','No recording is certified clean isolated siren ground truth.','Stereo or MS microphone recordings are not ear-position binaural.','City traffic may contain distant sirens: not a confirmed negative.','Public preview encoding sample rate may differ from original master.'],'clips':rows}
    (DEST/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding='utf-8')
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (DEST/'manifest.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    print('Dataset ready:',len(rows),'real recordings; no generated audio')

if __name__=='__main__':main()
