"""Source-isolated TWO-target review manifest gate, not an accuracy evaluator.

An author class, model score, or filled form cannot prove an actual human review.
This checks declared consistency; it never plays audio or invents event labels.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

TARGETS = {'siren', 'car_horn'}
ROLES = {'exploratory_only', 'train', 'validation', 'confirmatory_test'}


def audit(sources, rows):
    ids, groups, hashes = {}, {}, {}
    for s in sources:
        clip, group, digest, role = (s[k] for k in ('clip_id', 'source_group', 'sha256', 'role'))
        if not clip or clip in ids or not group or role not in ROLES:
            raise ValueError('Missing/duplicate clip, missing group, or unsupported role')
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('Expected exact lowercase SHA256')
        duration = float(s['seconds'])
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError('Expected finite positive duration')
        if not s.get('license') or not s.get('source_url'):
            raise ValueError('Missing declared license/provenance')
        if role == 'confirmatory_test' and s.get('project_exposure') != 'unseen':
            raise ValueError('Previously explored/unknown source cannot be pristine confirmation')
        if group in groups and groups[group] != role:
            raise ValueError('Source group appears in different roles')
        if digest in hashes and hashes[digest] != (group, role):
            raise ValueError('Identical source bytes relabeled as another independent group/role')
        groups[group], hashes[digest], ids[clip] = role, (group, role), s
    seen, verified, pending, uncertain = set(), 0, 0, 0
    for row in rows:
        clip, target = row['clip_id'], row['target']
        if clip not in ids or target not in TARGETS or (clip, target) in seen:
            raise ValueError('Unknown clip, unsupported target or duplicate clip-target review')
        seen.add((clip, target))
        source = ids[clip]
        if row['source_sha256'] != source['sha256'] or row['source_group'] != source['source_group']:
            raise ValueError('Review source identity does not match manifest')
        state = row['status']
        if state == 'pending':
            if any(row.get(k) for k in ('present', 'reviewer', 'reviewed_utc')):
                raise ValueError('Pending rows must not carry purported verified judgments')
            pending += 1
        elif state in ('verified', 'uncertain'):
            if not all(row.get(k) for k in ('reviewer', 'reviewed_utc', 'protocol')):
                raise ValueError('Reviewed declaration requires reviewer/time/protocol')
            if state == 'verified':
                if row.get('present') not in ('0', '1') or row.get('coverage') != 'full_clip':
                    raise ValueError('Verified binary absence/presence requires full-clip review')
                verified += 1
            else:
                if row.get('present'):
                    raise ValueError('Uncertain review must remain without a binary truth')
                uncertain += 1
        else:
            raise ValueError('Unsupported review state')
    if seen != {(c, t) for c in ids for t in TARGETS}:
        raise ValueError('Each source requires both target review rows')
    return dict(passed=True, clips=len(ids), source_groups=len(groups), review_rows=len(rows),
                pending_rows=pending, verified_declarations=verified, uncertain_rows=uncertain,
                confirmatory_sources=sum(s['role'] == 'confirmatory_test' for s in sources),
                accuracy=None, false_positive_rate=None, false_negative_rate=None,
                scope='Declared clip review/source consistency only; no event timing or proof of human listening')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--sources', type=Path, required=True)
    p.add_argument('--reviews', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve prior audit; use a new output filename')
    sources = json.loads(a.sources.read_text(encoding='utf-8'))
    with a.reviews.open(encoding='utf-8-sig', newline='') as f:
        result = audit(sources, list(csv.DictReader(f)))
    result['input_sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in (a.sources, a.reviews)}
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
