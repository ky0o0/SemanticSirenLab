"""Predeclared right-boundary uncertainty study. No inference or audio devices."""
import argparse
import csv
import hashlib
import importlib.util
import json
import time
from pathlib import Path
import numpy as np
from scipy.signal import fftconvolve
from research_adaptive_controller_r100 import adaptive_music_gain

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, data):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write('\n')


def table(p, rows):
    with p.open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def extend_future(x, length, mode):
    if mode == 'reflect_excluding_endpoint':
        return x[-length-1:-1][::-1].copy()
    if mode == 'hold_endpoint':
        return np.repeat(x[-1:], length, axis=0)
    raise ValueError('Unrecognized artificial future: ' + mode)


def correction(original, x, kernel, mode):
    if mode == 'zero_original':
        return original.copy()
    length = (len(kernel) - 1) // 2
    tail = extend_future(x, length, mode)
    contribution = fftconvolve(tail.astype(np.float64), kernel.astype(np.float64)[:, None], mode='full', axes=0)[:length]
    result = original.copy()
    result[-length:] = (result[-length:].astype(np.float64) + contribution).astype(np.float32)
    return result


def self_test():
    rng = np.random.default_rng(101)
    x = rng.normal(size=(64, 2)).astype(np.float32) * .1
    k = np.array([.01, .03, .06, .2, .4, .2, .06, .03, .01], dtype=np.float32)
    original = np.column_stack([np.convolve(x[:, c].astype(float), k.astype(float), 'same') for c in range(2)]).astype(np.float32)
    checks = []
    for mode in ['zero_original', 'reflect_excluding_endpoint', 'hold_endpoint']:
        result = correction(original, x, k, mode)
        assert np.array_equal(result[:-4], original[:-4])
        checks.append(mode + ': unaffected prefix bit equal')
        extended = x if mode == 'zero_original' else np.concatenate([x, extend_future(x, 4, mode)])
        direct = np.column_stack([np.convolve(extended[:, c].astype(float), k.astype(float), 'same')[:len(x)] for c in range(2)])
        assert np.max(np.abs(result-direct)) <= 1e-7
        checks.append(mode + ': agrees with direct small-kernel convolution within1e-7Pa')
    try:
        extend_future(x, 4, 'unknown')
        raise AssertionError('Invalid mode accepted')
    except ValueError:
        checks.append('unknown future rejected')
    assert np.array_equal(extend_future(x, 4, 'reflect_excluding_endpoint'), x[-5:-1][::-1])
    checks.append('reflection excludes duplicated endpoint')
    return dict(passed=True, checks=checks, fixture='Seeded synthetic hypothetical pressure, not recording, AI, or hearing experiment', new_AI_calls=0, physical_audio_opened=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', type=Path)
    args = parser.parse_args()
    if args.self_test:
        write(args.self_test, self_test())
        print('PASS8 synthetic boundary invariants, no recording or AI')
        return
    protocol_path = ROOT / 'research/protocols/boundary-sensitivity-r101.json'
    protocol = read(protocol_path)
    execution = read(ROOT / 'research/protocols/boundary-r101-execution.json')
    assert sha(protocol_path) == execution['protocol_sha256']
    pinned = {**protocol['production_fingerprints'], **execution['execution_fingerprints'], 'scripts/research_adaptive_controller_r100.py': protocol['research_controller_sha256']}
    assert all(sha(ROOT / name) == value for name, value in pinned.items())
    target = ROOT / 'research/data/boundary-r101'
    if target.exists():
        raise FileExistsError('Preserve prior experiment including partial output; inspect state before continuing')
    target.mkdir(parents=True)
    write(target / 'started.json', dict(protocol_sha256=sha(protocol_path), started_epoch=time.time(), new_AI_calls=0))
    spec = importlib.util.spec_from_file_location('hearing', ROOT / 'backend/hearing_simulation.py')
    h = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    source = protocol['source']
    base = ROOT / source['baseline_directory']
    for path, expected in [(ROOT / source['environment_file'], source['environment_sha256']), (ROOT / protocol['music_file'], protocol['music_sha256']), (base / 'scores.csv', source['score_csv_sha256']), (base / 'warning-active.u8', source['warning_mask_sha256'])]:
        assert sha(path) == expected
    n = source['frames']
    x = h.pressure(h.stereo(ROOT / source['environment_file']), 75)
    assert len(x) == n
    raw = h.stereo(ROOT / protocol['music_file'])
    music = h.pressure(raw[np.arange(n) % len(raw)], 65)
    mask = np.fromfile(base / 'warning-active.u8', dtype='u1')
    assert len(mask) == n
    timeline = read(base / 'hearing-timeline.json')
    intervals = h.warning_intervals(mask)
    assert intervals == timeline['warning_intervals']
    eligible = [i for i in range((n+h.STEP-1)//h.STEP) if (i+1)*h.STEP <= n and any(i*h.STEP >= s+17640 and (i+1)*h.STEP <= e for s, e in intervals)]
    assert len(eligible) == 34
    kernel, _ = h.filter_design(read(ROOT / 'config/xm6-isolation.json'), 'anc_on_gain_db')
    length = protocol['half_span_frames']
    assert len(kernel) == length*2+1
    original = h.apply(x, kernel)
    assert h.finite(h.db(h.powers(original), h.P0**2)) == timeline['modes'][4]['residual']['spl']
    prior = read(ROOT / 'research/data/causal-r100/publication.json')['results']
    with (ROOT / 'research/data/causal-r100/all-bins.csv').open(newline='', encoding='utf-8') as f:
        old_bins = list(csv.DictReader(f))
    rows, all_bins, gate_rows = [], [], []
    deadline = time.monotonic()+protocol['limits']['max_wall_seconds']
    for mode in protocol['boundary_modes']:
        residual = correction(original, x, kernel, mode)
        assert np.array_equal(residual[:-length], original[:-length])
        if mode == 'zero_original':
            error = 0.
            assert np.array_equal(residual, original)
        else:
            full = h.apply(np.concatenate([x, extend_future(x, length, mode)]), kernel)[:n]
            error = float(np.max(np.abs(full.astype(float)-residual)))
            assert error <= 5e-7
        gate_rows.append(dict(boundary=mode, unaffected_prefix_bit_equal=True, complete_extended_convolution_max_error_Pa=error))
        residual_spl = h.finite(h.db(h.powers(residual), h.P0**2))
        for margin in protocol['margin_db']:
            for control in protocol['controls']:
                if time.monotonic() > deadline:
                    raise TimeoutError('Five-minute R101 limit; partial outputs retained')
                gain = adaptive_music_gain(residual, music, mask, .5, 2, margin, 20, .005, reference_window_ms=control['reference_window_ms'], attack_ms=control['attack_ms'])[0]
                assert len(gain) == n and np.isfinite(gain).all() and 0 <= gain.min() <= gain.max() <= 1 and np.all(gain[:intervals[0][0]] == 1)
                digest = hashlib.sha256(gain.tobytes()).hexdigest()
                music_spl = h.finite(h.db(h.powers(music*gain[:, None]), h.P0**2))
                gaps = np.array(music_spl)-np.array(residual_spl)
                selected = gaps[eligible]
                if mode == 'zero_original':
                    variant = 'w250-a150' if control['id'] == 'production' else 'w100-a50'
                    anchor = next(r for r in prior if r['source_id'] == source['id'] and r['margin_db'] == margin and r['variant'] == variant)
                    assert digest == anchor['gain_sha256']
                    previous = [b for b in old_bins if b['source_id'] == source['id'] and int(b['margin_db']) == margin and b['variant'] == variant and b['eligible'] == 'True']
                    assert np.array_equal(selected, np.array([float(b['gap_db']) for b in previous]))
                record = dict(boundary=mode, controller=control['id'], margin_db=margin, eligible_bins=len(eligible), median_gap_db=float(np.median(selected)), P95_gap_db=float(np.percentile(selected, 95)), max_gap_db=float(selected.max()), bins_at_or_below_residual=int((selected<=0).sum()), late_9875_gap_db=float(gaps[39]), late_9875_residual_simulated_SPL=residual_spl[39], late_residual_change_from_previous_bin_db=residual_spl[39]-residual_spl[38], gain_sha256=digest, largest_sample_gain_change=float(np.max(np.abs(np.diff(gain)))))
                rows.append(record)
                write(target / f'{mode}-{control["id"]}-m{margin}.json', record)
                for i, gap in enumerate(gaps):
                    start, end = i*h.STEP, min(n, (i+1)*h.STEP)
                    all_bins.append(dict(boundary=mode, controller=control['id'], margin_db=margin, time_s=timeline['time_seconds'][i], eligible=i in eligible, music_simulated_SPL=music_spl[i], residual_simulated_SPL=residual_spl[i], gap_db=float(gap), mean_gain=float(gain[start:end].mean()), hypothetical_right_boundary_overlap_frames=max(0, end-max(start, n-length))))
    assert all(sha(ROOT/name) == value for name, value in pinned.items())
    failures = [b for b in all_bins if b['eligible'] and b['gap_db'] > 0]
    table(target / 'summary.csv', rows)
    table(target / 'all-bins.csv', all_bins)
    table(target / 'retained-positive-bins.csv', failures)
    write(target / 'boundary-gates.json', dict(passed=True, baseline_cases_exact=4, same_eligible_bins=34, calibration_and_mask_unchanged=True, correction_gates=gate_rows))
    write(target / 'publication.json', dict(complete=True, conditions=len(rows), original_recordings=1, artificial_boundary_assumptions=2, original_file_frames=n, appended_export_frames=0, production_changed=False, new_AI_calls=0, physical_audio_opened=False, human_listening=False, protocol_sha256=sha(protocol_path), limitations=protocol['limitations'], results=rows))
    print(json.dumps(dict(complete=True, conditions=len(rows), retained_positive_bins=len(failures), new_AI_calls=0, production_changed=False)))


if __name__ == '__main__':
    main()
