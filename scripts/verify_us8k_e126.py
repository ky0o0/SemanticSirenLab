"""Independent physical CSV/source/fold audit; no audio or model access."""
import argparse,csv,hashlib,json
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def verify():
    local=ROOT/'.runtime/us8k-e126'
    raw=(local/'UrbanSound8K.csv').read_bytes()
    assert hashlib.md5(raw).hexdigest()=='5015c37ce7d54c0bb8cd40a0b5ee2074'
    index_raw=(local/'urbansound8k_index_1.0.json').read_bytes()
    assert hashlib.md5(index_raw).hexdigest()=='1c4940e08c1305c49b592f3d9c103e6f'
    index=json.loads(index_raw)
    with (local/'UrbanSound8K.csv').open(encoding='utf-8-sig',newline='') as f:
        physical=list(csv.reader(f))
    assert physical[0]==['slice_file_name','fsID','start','end','salience','fold','classID','class']
    rows=physical[1:];assert len(rows)==len(index['clips'])==8732
    by_id=defaultdict(list)
    for r in rows:
        assert len(r)==8 and r[0].split('-')[0]==r[1]
        assert index['clips'][r[0][:-4]]['audio'][0]=='audio/fold'+r[5]+'/'+r[0]
        by_id['freesound:'+r[1]].append(r)
    conflicts={sid:sorted({int(r[5]) for r in part}) for sid,part in by_id.items() if len({r[5] for r in part})>1}
    stored=json.loads((ROOT/'research/data/us8k-metadata-e126/summary.json').read_text(encoding='utf-8'))
    assert conflicts==stored['source_id_fold_conflicts'] and len(by_id)==stored['source_ids']
    categories=[]
    for summary in stored['category_summary']:
        part=[r for r in rows if r[7]==summary['category']]
        assert len(part)==summary['slices']
        assert len({r[1] for r in part})==summary['source_ids']
        assert sum(float(r[3])-float(r[2])<.975 for r in part)==summary['shorter_than975ms']
        categories.append(dict(category=summary['category'],slices=len(part),source_ids=len({r[1] for r in part})))
    known=set()
    for relative in ['research/data/new-source-float-v053/sources.json','samples/dataset/manifest.json','research/data/japan-candidates-e123/sources.json']:
        d=json.loads((ROOT/relative).read_text(encoding='utf-8'));clips=d if isinstance(d,list) else d['clips']
        for clip in clips:
            source=clip.get('source_id',clip.get('source_group',''))
            if source.startswith('freesound:'):known.add(source)
    overlaps={sid for sid in by_id if sid in known}
    assert overlaps=={r['source_id'] for r in stored['known_source_overlap']}
    for row in stored['known_source_overlap']:
        assert len(by_id[row['source_id']])==row['US8K_slices']
    return dict(passed=True,independently_counted_metadata_rows=len(rows),source_ids=len(by_id),
        same_fsID_cross_fold_groups=conflicts,known_registry_overlap_ids=len(overlaps),
        categories=categories,metadata_index_paths_checked=8732,audio_files_downloaded_or_verified=0,
        actual_waveform_overlap_proven=False,models_run=0,physical_audio_opened=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve previous verification')
    result=verify();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
