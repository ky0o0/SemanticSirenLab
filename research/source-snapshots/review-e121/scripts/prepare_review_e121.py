"""Create unlabelled two-target review forms from already-explored sources only."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/data/review-e121'


def main():
    protocol = json.loads((ROOT / 'research/protocols/review-e121.json').read_text(encoding='utf-8'))
    for name, expected in protocol['hashes'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    if OUT.exists():
        raise FileExistsError('Preserve existing review kit; no automatic relabelling/overwrite')
    old = json.loads((ROOT / 'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']
    new = json.loads((ROOT / 'research/data/dataset-audit-e118/sources.json').read_text(encoding='utf-8'))
    sources = []
    for s in new:
        sources.append(dict(clip_id=s['clip_id'], source_group=s['source_group'], sha256=s['sha256'],
                            seconds=s['seconds'], role='exploratory_only', project_exposure='E119-scored',
                            source_url='https://zenodo.org/records/23993609', license=s['license'],
                            original_metadata_class=s['class_code'], original_split=s['split'],
                            local_audio=s['file'], target_truth='unreviewed'))
    for s in old:
        if s['id'] in ('japan_kyoto', 'japan_chiba', 'japan_kyoto2'):
            sources.append(dict(clip_id=s['id'], source_group=s['source_group'], sha256=s['sha256'],
                                seconds=s['seconds'], role='exploratory_only', project_exposure='prior-project-experiments',
                                source_url=s['source_url'], license=s['license'], original_metadata_class=s['category'],
                                original_split='historically-explored', local_audio=s['file'], target_truth='unreviewed'))
    assert len(sources) == 27 and len({s['source_group'] for s in sources}) == 27
    sources.sort(key=lambda s: hashlib.sha256((s['source_group'] + '\0' + s['sha256']).encode()).hexdigest())
    rows = [dict(clip_id=s['clip_id'], source_group=s['source_group'], source_sha256=s['sha256'],
                 target=target, status='pending', present='', coverage='', reviewer='', reviewed_utc='',
                 protocol='e121-v1') for s in sources for target in ('siren', 'car_horn')]
    OUT.mkdir(parents=True)
    (OUT / 'sources.json').write_text(json.dumps(sources, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (OUT / 'reviews-PENDING.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print('Prepared27 already-explored sources/54PENDING reviews; no labels, playback or new AI')


if __name__ == '__main__': main()
