"""Audit official new-dataset metadata only. No audio download, labels invented or training."""
import collections
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    file=ROOT/'.runtime/datasets/urtsed/meta.csv'
    if hashlib.md5(file.read_bytes()).hexdigest()!='fdd6a5bac65c88aac7bfec0aa57cea52':
        raise ValueError('Official metadata MD5 mismatch')
    with file.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==9310 and len({r['clip_id'] for r in rows})==9310
    groups=collections.defaultdict(set)
    for r in rows:
        groups[r['station_id']+'/'+r['date']].add(r['split'])
        assert r['split'] in ('train','val','test','holdout') and math.isfinite(float(r['LAeq_10s']))
    overlaps={k:sorted(v) for k,v in groups.items() if len(v)>1}
    count=collections.Counter((r['split'],r['class_code']) for r in rows)
    expected={'train':6400,'val':800,'test':800,'holdout':1310}
    observed=dict(collections.Counter(r['split'] for r in rows))
    assert expected==observed
    summary=dict(complete=True,metadata_url='https://zenodo.org/records/23993609/files/meta.csv?download=1',
        source='Li et al.2026, URTSEDv1.0, DOI10.5281/zenodo.23993609',
        source_page='https://zenodo.org/records/23993609',
        license='CC BY-NC4.0 per official README/record; noncommercial research/education with attribution',
        metadata_md5=hashlib.md5(file.read_bytes()).hexdigest(),metadata_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
        recordings_in_metadata=len(rows),downloaded_audio_recordings=0,new_model_inferences=0,
        split_counts=observed,station_date_groups=len(groups),station_date_split_conflicts=overlaps,
        station_ids_by_split={s:sorted({r['station_id'] for r in rows if r['split']==s}) for s in expected},
        class_counts_by_split={s:{c:count[s,c] for c in sorted({r['class_code'] for r in rows})} for s in expected},
        important_label_limits=[
          'HN means horn AND warning signal, not verified CarHorn-only annotation.',
          'AL means alarm-like sounds, not verified Siren annotation.',
          'Single dominant10-second clip category; other sounds can overlap. No event onsets/offsets or verified target-free negatives.',
          'Chinese roadside recordings, not Japanese ambulance recordings.',
          'Published station LAeq is source measurement, not headphones/this computer calibration. No use to raise physical volume.'],
        candidate_use='New-domain descriptive evaluation/review candidates after audio provenance verification. Preserve official split/station-day groups; do not fit on holdout or map HN/AL automatically to two target labels.',
        physical_audio_opened=False,audio_downloaded=False)
    out=ROOT/'research/data/dataset-audit-e117';out.mkdir(exist_ok=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
