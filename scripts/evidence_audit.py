"""Read-only post hoc checks. No inference, audio access or threshold search."""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'research'
DATA = ROOT / 'data'
REGISTRY = DATA / 'remediation' / 'prior.csv'
TARGETS = ('car_horn', 'siren')
PRIOR = (
    # First two files at traffic-sound-guardian-v1 e1b54b099a431a25bfba7e8a6d9c588a75af53d2
    ('large', 'research/yamnet/large/RESULTS.json', 'b6cb97451f63dde04dea521bd5ab2346cbe62c6eff17ad95d92d53ca132cc364'),
    ('scale', 'research/yamnet/scale/RESULTS.json', '6638b7131c20235a77729eecfb74641e340e9639c3942cc8587d1a93455953d6'),
    # Bicycle manifest at 1145968e166c595689ed98d10496819534639177
    ('bell', 'research/bicycle-bell/results/20261102-v1/manifest.json', '5183a22d6f4cf5229c452ad2ed1d4d5bf74df16b2b8e8b4ad16a755dd357a075'),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        result = list(reader)
        require(result and len(reader.fieldnames) == len(set(reader.fieldnames)), 'empty or duplicate header')
        require(all(None not in r and None not in r.values() for r in result), 'malformed row')
        return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def score(value):
    x = float(value)
    require(math.isfinite(x) and 0 <= x <= 1, 'invalid score')
    return x


def digest(s):
    require(re.fullmatch('[0-9a-f]{64}', s or ''), 'missing or invalid SHA-256')
    return s


def index(items, key):
    result = {}
    for item in items:
        k = key(item)
        require(k not in result, 'duplicate key ' + str(k))
        result[k] = item
    return result


def project_prior(folder):
    """Only preserve source keys and hashes. No uploader, title, URL or audio."""
    lines = ['study,source_group,sha256,bell_test_positive']
    for study, path, sha in PRIOR:
        raw = (folder / path).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == sha, 'V1 manifest mismatch ' + study)
        doc = json.loads(raw)
        for item in doc['records' if study == 'bell' else 'sourceRows']:
            key = 'freesound:' + item['id'] if study == 'bell' else item['sourceGroup']
            if not key.startswith('freesound:'):
                key = 'other:' + hashlib.sha256(key.encode()).hexdigest()
            flag = int(study == 'bell' and item['split'] == 'test' and item['target'] == 1)
            lines.append(','.join((study, key, digest(item['sha256']), str(flag))))
    return '\n'.join(lines) + '\n'


def exposure():
    require(hashlib.sha256(REGISTRY.read_bytes().replace(b'\r\n', b'\n')).hexdigest() ==
            '21c0b2fada3b8502a38564e9668c4b36ea15a6da45b610819d88fdaf3a03eaea', 'changed V1 ledger')
    prior = rows(REGISTRY)
    require(len(prior) == 1570, 'incomplete V1 ledger')
    index(prior, lambda r: (r['study'], digest(r['sha256'])))
    keys = {r['source_group'] for r in prior}
    hashes = {r['sha256'] for r in prior}
    scale = {r['sha256'] for r in prior if r['study'] == 'scale'}
    bell = {r['sha256'] for r in prior if r['bell_test_positive'] == '1'}
    protocol = read(ROOT / 'protocols/us8k-transfer-data-e130-r2.json')
    split = index(protocol['selection_rows'], lambda r: 'freesound:' + r['fsID'])
    audit = read(ROOT / 'verification/heldout-wav-acquisition-e132-r1/sealed-byte-audit.json')
    sealed = index(audit['files'], lambda r: 'freesound:' + r['fsID'])
    require(len(split) == 252 and len(sealed) == 36 and
            set(sealed) == {k for k, r in split.items() if r['role'] == 'test'}, 'wrong release')
    require(all(sealed[k]['filename'] == split[k]['slice_file_name'] for k in sealed), 'wrong slice')
    overlap = {}
    for role in ('train', 'validation', 'test', 'test_targets'):
        selected = {k for k, r in split.items() if r['role'] == role or
                    (role == 'test_targets' and r['role'] == 'test' and r['class'] in TARGETS)}
        overlap[role] = dict(groups=len(selected), prior_source_ids=sorted(selected & keys))
    overlap['test_exact_sha_ids'] = sorted(k for k, r in sealed.items() if digest(r['sha256']) in hashes)
    overlap['bell_test_positive'] = dict(n=len(bell), same_sha_in_scale=len(bell & scale))
    keys.update(split)
    keys.update(protocol['exposed_source_ids_excluded'])
    keys.update(s['source_id'] for s in read(DATA / 'masking-e135/inputs.json')['sources'])
    keys.update(['freesound:479562', 'freesound:845919'])
    hashes.update(r['sha256'] for r in sealed.values())
    for r in rows(DATA / 'background-exposure-e140/background-files.csv'):
        keys.add(r['source_group'])
        hashes.add(digest(r['sha256']))
    for r in rows(DATA / 'review-comparison-dec11/per-recording.csv'):
        hashes.add(digest(r['source_sha256']))
        if r['clip_id'].startswith('japan_fs_'):
            keys.add('freesound:' + r['clip_id'].split('_')[-1])
    return overlap, keys, hashes


def screen(candidates, keys, hashes):
    """One *new* source per row, reject duplicate groups even within one role."""
    require(candidates, 'empty roster')
    groups, seen = set(keys), set(hashes)
    for i, r in enumerate(candidates, 2):
        group = r['source_group']
        require(re.fullmatch(r'(?:freesound:[1-9][0-9]*|urtsed:S[1-9][0-9]*:[0-9]{4}-[0-9]{2}-[0-9]{2})', group),
                f'row {i}: unsupported source namespace or noncanonical ID')
        sha = digest(r['sha256'])
        require(r['role'] in ('train', 'validation', 'test'), f'row {i}: unknown role')
        require(group not in groups and sha not in seen, f'row {i}: prior or repeated group/bytes')
        groups.add(group)
        seen.add(sha)


def confusion(pairs, threshold):
    counts = dict(TP=0, FP=0, FN=0, TN=0)
    for actual, peak in pairs:
        pred = peak >= threshold
        counts[('T' if pred == actual else 'F') + ('P' if pred else 'N')] += 1
    return counts


def reviewed():
    grouped = defaultdict(dict)
    for r in rows(DATA / 'review-comparison-dec11/per-recording.csv'):
        clip = grouped[digest(r['source_sha256'])]
        label = r['target']
        require(label in TARGETS and label not in clip and r['human'] in ('0','1','uncertain'), 'review')
        clip[label] = (r['human'], score(r['peak']))
    require(len(grouped) == 29 and all(set(v) == set(TARGETS) for v in grouped.values()), 'missing pair')
    valid = {k: v for k, v in grouped.items() if all(t != 'uncertain' for t, _ in v.values())}
    pairs = {label: [(v[label][0] == '1', v[label][1]) for v in valid.values()] for label in TARGETS}
    pairs['either'] = [(any(t == '1' for t, _ in v.values()), max(x for _, x in v.values()))
                       for v in valid.values()]
    bg = index(rows(DATA / 'background-exposure-e140/background-files.csv'), lambda r: r['sha256'])
    negative = {k for k, v in valid.items() if all(t == '0' for t, _ in v.values())}
    shared = negative & bg.keys()
    wrong_only = sum(any(h == '1' for h, _ in v.values()) and
                     any(x >= .20 for _, x in v.values()) and
                     not any(h == '1' and x >= .20 for h, x in v.values()) for v in valid.values())
    return dict(either_hits_wrong_class_only_at_020=wrong_only, included=len(valid), excluded_uncertain=len(grouped)-len(valid),
                verified_negative_files_in_e140=len(shared),
                verified_negative_seconds_in_e140=sum(float(bg[k]['seconds']) for k in shared),
                thresholds={str(th): {k: confusion(p, th) for k, p in pairs.items()} for th in (.1, .2)})


def compare(ref, candidate, threshold):
    require(len(ref) == len(candidate) and len(ref), 'empty or missing windows')
    changed = lost = gained = 0
    for a, b in zip(ref, candidate):
        require(len(a) == len(b) == 2, 'expected two channels')
        x, y = [tuple(score(v) >= threshold for v in pair) for pair in (a, b)]
        changed += x != y
        lost += any(x) and not any(y)
        gained += not any(x) and any(y)
    return dict(windows=len(ref), class_decision_changed=changed, either_changed=lost+gained,
                either_lost=lost, either_gained=gained)


def parity():
    def load(folder):
        return index(rows(DATA / folder / 'windows.csv'),
                     lambda r: (r['source_id'], int(r['input_end_frame'])))
    mobile, original = load('mobile-yamnet-v052'), load('original-graph-control-v053')
    require(len(mobile) == 732 and mobile.keys() == {k for k in original if not k[0].startswith('synthetic:')},
            'unpaired recorded inputs')
    ref, lite, control = [], [], []
    for key, m in mobile.items():
        r = original[key]
        require(digest(m['input_pcm_sha256']) == r['input_pcm_sha256'], 'different PCM')
        for col in ('keras_siren', 'keras_horn'):
            require(score(m[col]) == score(r[col]), 'reference drift')
        ref.append((m['keras_siren'], m['keras_horn']))
        lite.append((m['lite_siren'], m['lite_horn']))
        control.append((r['original_graph_lite_siren'], r['original_graph_lite_horn']))
    return {str(t): dict(v1_asset=compare(ref, lite, t), original_float=compare(ref, control, t))
            for t in (.1, .2, .35)}


def timing():
    sources = index(read(DATA / 'masking-e135/inputs.json')['sources'], lambda r: r['source_id'])
    require(len(sources) == 16, 'incomplete input roster')
    coarse, results, firsts = {}, {}, {}
    shared = 0
    for hop, folder in [(480, 'masking-e135'), (160, 'masking-stride-e136')]:
        cells = defaultdict(dict)
        ends = set(range(15600, 123121, hop * 16))  # matched E136 endpoints
        for r in rows(DATA / folder / 'windows.csv'):
            if r.get('model', 'yamnet') != 'yamnet' or r['kind'] != 'mix':
                continue
            sid, frame = r['source_id'], int(r['read_frame'])
            src = sources[sid]
            target = src['target']
            cell = (sid, r['background'], int(r['ratio_db']))
            require(cell[1] in ('city','crowd') and cell[2] in (-5,5,15), 'unexpected condition')
            require(frame not in cells[cell] and frame in ends, 'duplicate or off-grid frame')
            overlap = frame > 32000 and frame-15600 < src['stop']
            require(str(overlap) == r.get('overlaps', r.get('overlapping')), 'overlap disagreement')
            key = (*cell, frame)
            pair = (digest(r['input_sha256']), score(r['siren']), score(r['car_horn']))
            if hop == 480 and target == 'car_horn':
                coarse[key] = pair
            if hop == 160:
                require(target == 'car_horn' and str(key in coarse) == r['in_480_grid'], 'wrong grid')
                if key in coarse:
                    require(coarse[key] == pair, 'shared PCM or scores differ')
                    shared += 1
            cells[cell][frame] = overlap and score(r[target]) >= .20
        require(len(cells) == (96 if hop == 480 else 48), 'incomplete conditions')
        groups = defaultdict(list)
        for cell, windows in cells.items():
            require(windows.keys() == ends, 'incomplete time grid')
            src = sources[cell[0]]
            first = min((end for end, hit in windows.items() if hit), default=None)
            remaining = None if first is None else (src['stop'] - first)/16
            firsts[hop, cell] = remaining
            for subset in ['all', 'short' if src['short'] else 'long']:
                groups[src['target'] + '_' + str(hop) + '_' + subset].append((cell[0], remaining))
        for name, group in groups.items():
            margins = [v for _, v in group if v is not None]
            results[name] = dict(sources=len({k for k, _ in group}), conditions=len(group),
                                 crossing=len(margins), before_clip_end=sum(v > 0 for v in margins),
                                 at_least_150ms_left=sum(v >= 150 for v in margins))
    require(shared == len(coarse) == 720, 'unpaired hop grids')
    changed = defaultdict(int)
    for (hop, cell), after in firsts.items():
        if hop != 160:
            continue
        before = firsts[480, cell]
        if (after is not None and after >= 150) != (before is not None and before >= 150):
            changed[cell[0]] += 1 if after is not None and after >= 150 else -1
    return dict(shared_horn_windows=shared, counts=results, paired_150ms_net_change_by_changed_source=dict(changed))


def audit():
    prior, _, _ = exposure()
    return dict(scope='post hoc, correlated mixtures and recorded windows, no device or listener measurement',
                exposure=prior, recordings=reviewed(), timing=timing(), parity=parity())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--screen', type=Path, help='preflight CSV with role,source_group,sha256')
    mode.add_argument('--verify-prior', type=Path, help='V1 root containing the three pinned files')
    mode.add_argument('--check', action='store_true', help='compare with saved results')
    args = parser.parse_args()
    if args.verify_prior:
        require(project_prior(args.verify_prior) == REGISTRY.read_text(encoding='utf-8'), 'ledger differs')
        print('Three pinned manifests match the projected ledger.')
    elif args.screen:
        _, keys, hashes = exposure()
        screen(rows(args.screen), keys, hashes)
        print('No known collision. Review source aliases, session IDs and prior model exposure manually.')
    else:
        result = audit()
        if args.check:
            require(read(REGISTRY.with_name('results.json')) == result, 'tracked result mismatch')
            print('Saved post hoc results reproduced.')
        else:
            print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
