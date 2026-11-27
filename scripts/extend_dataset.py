"""Add licensed independent sources; preserve all original manifest entries and media."""
import csv,hashlib,json,re,urllib.request
from pathlib import Path
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/'samples/dataset'

def fetch(url,path):
    if not path.exists():
        request=urllib.request.Request(url,headers={'User-Agent':'SemanticSirenLab controlled research'})
        with urllib.request.urlopen(request,timeout=45) as response:
            data=response.read(20*1024*1024+1)
        if len(data)>20*1024*1024:raise ValueError('Unexpectedly large research clip')
        path.write_bytes(data)
    return path

def details(path):
    info=sf.info(path)
    return dict(file=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),sample_rate=info.samplerate,channels=info.channels,frames=info.frames,seconds=info.duration)

def main():
    path=DEST/'manifest.json';manifest=json.loads(path.read_text(encoding='utf-8'));clips=manifest['clips'];known={r['id'] for r in clips}
    additions=[('bell_inspector','bicycle_bell','InspectorJ','484344','https://creativecommons.org/licenses/by/4.0/'),
               ('bell_nikiforov','bicycle_bell','nikiforov5000','330956','https://creativecommons.org/publicdomain/zero/1.0/'),
               ('bell_panos','bicycle_bell','PanosA','546371','https://creativecommons.org/publicdomain/zero/1.0/'),
               ('music_guitar','music','deadrobotmusic','570837','https://creativecommons.org/publicdomain/zero/1.0/'),
               ('siren_uk_westmidlands','emergency_siren_uk','TicAshfield','824560','https://creativecommons.org/publicdomain/zero/1.0/'),
               ('siren_uk_british','emergency_siren_uk','SoundingSam','706294','https://creativecommons.org/publicdomain/zero/1.0/'),
               ('siren_us_manhattan','emergency_siren_us','stereobrother','445344','https://creativecommons.org/publicdomain/zero/1.0/')]
    for ident,category,author,soundid,license_url in additions:
        if ident in known:continue
        url=f'https://freesound.org/people/{author}/sounds/{soundid}/';html=fetch(url,DEST/(ident+'-source.html')).read_text(encoding='utf-8')
        if license_url not in html and license_url.replace('https:','http:') not in html:raise ValueError('Expected explicit license not found: '+ident)
        media=re.findall(r'https://cdn\.freesound\.org/previews/[^"\s<>]+-hq\.mp3',html)
        if not media:raise ValueError('No official public HQ preview: '+ident)
        audio=fetch(media[0],DEST/(ident+'.mp3'))
        clips.append(dict(id=ident,category=category,author=author,source_url=url,download_url=media[0],license=license_url,license_url=license_url,
                          target_label_from_source='siren' in category,target_type_from_source='bicycle_bell' if category=='bicycle_bell' else ('siren' if 'siren' in category else None),
                          source_group='freesound:'+soundid,clean_isolated_reference=False,manually_audited_target_presence=None,
                          reference_grade='author-described isolated event; no independent clean-source audit' if category=='bicycle_bell' else 'music performance recording',
                          recording_type='real recording; lossy public HQ preview; not original master',training_overlap='unknown',**details(audio)))
    metadata=list(csv.DictReader((ROOT/'samples/esc50.csv').open(encoding='utf-8')))
    full_license=(ROOT/'samples/ESC50-LICENSE.txt').read_text(encoding='utf-8')
    for category in ('car_horn','siren','church_bells','clock_alarm','squeaking','engine','wind','rain'):
        for fold in ('2','5'):
            selected=[];groups=set()
            for row in metadata:
                if row['category']==category and row['fold']==fold and row['src_file'] not in groups:selected.append(row);groups.add(row['src_file'])
                if len(selected)==2:break
            for i,row in enumerate(selected):
                ident=f'esc_{category}_f{fold}_{i+1}'
                if ident in known:continue
                filename=row['filename'];url='https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/'+filename;audio=fetch(url,DEST/filename)
                key=filename.rsplit('-',1)[0]+'.ogg';attribution=next((line for line in full_license.splitlines() if '['+key+']' in line),'see ESC50-LICENSE.txt')
                clips.append(dict(id=ident,category=category,author=attribution,source_url='https://github.com/karolpiczak/ESC-50',download_url=url,
                                  license='ESC-50 CC BY-NC 3.0 plus source per-clip terms',license_url='https://creativecommons.org/licenses/by-nc/3.0/',
                                  source_group='freesound:'+row['src_file'],esc_fold=int(fold),selection_split='parameter_selection' if fold=='2' else 'held_out',
                                  target_type_from_source=category if category in ('siren','car_horn') else None,target_label_from_source=category in ('siren','car_horn'),
                                  manually_audited_target_presence=None,clean_isolated_reference=False,reference_grade='ESC-50 primary class annotation; not clean isolated target',
                                  training_overlap='fold2 overlaps paper training; fold5 paper test; other overlap unknown',recording_type='real ESC-50 recording excerpt',**details(audio)))
    # Preserve the legacy siren-only Boolean; use explicit traffic class metadata now.
    original_groups=dict(japan_kyoto='168621',japan_kyoto2='70052',japan_chiba='613280',esc_siren='150409',rain='17367',bicycle_bell='789743',crowd='845919',city='479562',car_horn1='17124',car_horn2='19026',engine1='18527',engine2='18527',wind1='137296',wind2='29532')
    for row in clips:
        ident=row['id'];category=row['category']
        if ident in original_groups:row['source_group']='freesound:'+original_groups[ident]
        target=row.get('target_type_from_source')
        if ident in ('japan_kyoto','japan_kyoto2','japan_chiba','esc_siren') or 'siren' in category:target='siren'
        elif ident.startswith('car_horn') or category=='car_horn':target='car_horn'
        elif ident.startswith('bell_') or ident=='bicycle_bell':target='bicycle_bell'
        row['traffic_target_types_from_source']=[target] if target else []
        if target in ('bicycle_bell','car_horn'):row['target_label_from_source']=False
        if ident.startswith('japan_'):row['country_from_source']='Japan'
        elif ident.startswith('siren_uk'):row['country_from_source']='United Kingdom'
        elif ident.startswith('siren_us'):row['country_from_source']='United States'
        if ident=='siren_uk_westmidlands':row['recording_note']='Author-edited compilation of three phone/WhatsApp siren types; one composite source, not three independent recordings'
    # Unknown city content remains unknown; no automatic clean/negative certification.
    note='target_label_from_source is legacy siren-only. Current multi-target work uses traffic_target_types_from_source; author descriptions are not an independent clean-source audit.'
    if note not in manifest['notes']:manifest['notes'].append(note)
    manifest['expanded_date']='2026-11-28';manifest['clips']=clips
    path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    fields=list(dict.fromkeys(k for row in clips for k in row))
    with (DEST/'manifest.csv').open('w',newline='',encoding='utf-8-sig') as file:writer=csv.DictWriter(file,fields);writer.writeheader();writer.writerows(clips)
    print(json.dumps(dict(real_recordings=len(clips),source_groups=len({r.get('source_group',r['id']) for r in clips}),all_new_media_local_only=True)))
if __name__=='__main__':main()
