"""Verify saved generated-PCM evidence; never load models, recordings or devices."""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'research/data/capture-d111'
PROOF = ROOT / 'research/verification/capture-d111b'


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def verify():
    rows = []
    for stage in ('baseline-capture', 'fixed-capture'):
        folder = DATA / stage
        summary = read(folder / 'summary.json')
        assert summary['passed'] and summary['scenario_runs'] == 12
        assert len(summary['checks']) == 10
        for name in summary['checks']:
            d = read(folder / (name + '.json'))
            if name.startswith('stop-'):
                assert d['same_worker_pid']
                sessions = (d['first'], d['second'])
                assert not sessions[0]['published_marker_measurements']
                assert sessions[1]['published_marker_measurements']
            else:
                sessions = (d,)
            for s in sessions:
                assert not any(s[k] for k in ('AI_model_loaded', 'physical_microphone_opened', 'physical_output_opened'))
                assert s['virtual_open_calls'] == s['virtual_close_calls'] == 1
            if name.startswith('stop-'):
                continue
            if 'backlog' in name or 'zero-read' in name:
                assert not d['published_marker_measurements']
                assert ('backlog' if 'backlog' in name else 'zero bytes') in d['finished']
                continue
            # Only native44.1k: no claim that the stock48k filter obeys this count equation.
            for score in d['published_marker_measurements']:
                observed = score['marker_samples']
                expected = None
                if d['native_rate'] == 44100:
                    boundary = math.ceil(d['gate_until_elapsed_ms'] * 44.1)
                    end = score['input_end_frame']
                    expected = max(0, min(end, boundary) - (end - 42998))
                    assert observed == expected == score['independent_predicted_marker_samples']
                rows.append(dict(stage=stage, scenario=name, native_rate=d['native_rate'],
                                 fixed_lag_ms=d['fixed_capture_lag_ms'], gate_tail_ms=d['gate_until_elapsed_ms'],
                                 input_end_frame=score['input_end_frame'], marker_samples=observed,
                                 independently_expected=expected))
    for mode, count, enabled in [('baseline', 0, False), ('postfix', 3, True)]:
        d = read(DATA / 'gate-recovery' / mode / 'accepted.json')
        s = read(DATA / 'gate-recovery' / mode / 'scenario.json')
        assert d['passed'] and d['published_marker_measurements'] == count
        assert d['backend_before_stop']['enabled'] is enabled
        assert d['first_read_elapsed_ms'] > d['actual_gate_tail_elapsed_ms']
        assert all(not p['suppressed'] for p in s['input_levels'])
        assert s['input_levels'][-1]['end_frame'] > 44100 * 1.8
    scores = read(PROOF / 'actual-file.json')
    assert scores['passed'] and scores['natural_contexts'] == 3
    assert scores['maximum_target_score_difference_from_saved_D112'] == 0
    assert scores['input_level_blocks'] == 101
    # Original preregistered source bytes remain reproducible after the production fix.
    for name, snapshot in [('capture-d111', 'capture-d111'),
                           ('capture-recovery-d111b', 'capture-recovery-d111b')]:
        protocol = read(ROOT / 'research/protocols' / (name + '.json'))
        for relative, expected in protocol['hashes'].items():
            data = (ROOT / 'research/source-snapshots' / snapshot / relative).read_bytes()
            assert hashlib.sha256(data).hexdigest() == expected, relative
    return rows


if __name__ == '__main__':
    rows = verify()
    print(json.dumps(dict(passed=True, marker_window_rows=len(rows),
                         actual_file_natural_scores=3, physical_devices_opened=False,
                         scope='Saved virtual timing/count arithmetic and source bytes; not acoustic echo acceptance')))
