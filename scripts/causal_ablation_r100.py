"""Predeclared controller ablation over exact existing pressure/mask evidence, no AI."""
import csv
import hashlib
import importlib.util
import json
import time
from pathlib import Path
import numpy as np
import psutil
from research_adaptive_controller_r100 import adaptive_music_gain

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('hearing', ROOT / 'backend/hearing_simulation.py')
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, allow_nan=False, indent=2)
        stream.write('\n')


def table(p, rows):
    with p.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def recovery(gain, intervals, n):
    result = []
    for i, (_, end) in enumerate(intervals):
        if end >= n:
            continue
        stop = intervals[i + 1][0] if i + 1 < len(intervals) else n
        segment = gain[end:stop]
        hits = np.flatnonzero(segment >= .99)
        stable = next((int(at) for at in hits if np.all(segment[at:] >= .99)), None)
        result.append(dict(mask_off_frame=end, available_frames=stop - end,
                           gain_at_mask_off=float(gain[end]),
                           seconds_to_stable_gain_099=None if stable is None else stable / h.RATE,
                           right_censored=stable is None))
    return result


def main():
    protocol_path = ROOT / 'research/protocols/causal-ablation-r100.json'
    protocol = read(protocol_path)
    execution = read(ROOT / 'research/protocols/causal-ablation-r100-execution.json')
    if sha(protocol_path) != execution['protocol_sha256']:
        raise ValueError('Frozen protocol changed')
    for name, expected in {**protocol['production_fingerprints'], **execution['execution_fingerprints']}.items():
        if sha(ROOT / name) != expected:
            raise ValueError('Pinned code/model changed: ' + name)
    target = ROOT / 'research/data/causal-r100'
    if (target / 'publication.json').exists():
        print('R100 already complete; no recomputation')
        return
    target.mkdir(parents=True, exist_ok=True)
    music_file = ROOT / protocol['music_file']
    if sha(music_file) != protocol['music_sha256']:
        raise ValueError('Music source changed')
    profile = ROOT / 'config/xm6-isolation.json'
    kernel, _ = h.filter_design(read(profile), 'anc_on_gain_db')
    raw_music = h.stereo(music_file)
    rows, all_bins, releases, gates = [], [], [], []
    proc = psutil.Process()
    deadline = time.monotonic() + 600
    for source in protocol['sources']:
        environment = ROOT / source['environment_file']
        base = ROOT / source['baseline_directory']
        for path, key in [(environment, 'environment_sha256'), (base / 'scores.csv', 'score_csv_sha256'), (base / 'warning-active.u8', 'warning_mask_sha256'), (base / 'music-gain-applied.f32le', 'default_gain_sha256')]:
            if sha(path) != source[key]:
                raise ValueError('Source or saved evidence changed: ' + source['id'])
        report, timeline = read(base / 'hearing.json'), read(base / 'hearing-timeline.json')
        if report['profile_sha256'] != sha(profile):
            raise ValueError('Profile changed')
        n = source['frames']
        mask = np.fromfile(base / 'warning-active.u8', dtype='u1')
        intervals = h.warning_intervals(mask)
        assert len(mask) == n == report['frames'] and intervals == timeline['warning_intervals']
        residual = h.apply(h.pressure(h.stereo(environment), 75), kernel)
        music = h.pressure(raw_music[np.arange(n) % len(raw_music)], 65)
        music_power = np.mean(np.square(music, dtype=np.float64), axis=1)
        warning = mask.astype(bool)
        residual_spl = h.finite(h.db(h.powers(residual), h.P0 ** 2))
        eligible = [i for i in range(len(residual_spl)) if (i + 1) * h.STEP <= n and any(i * h.STEP >= s + 17640 and (i + 1) * h.STEP <= e for s, e in intervals)]
        assert eligible
        previous = read(ROOT / source['previous_grid_summary'])['results']
        for margin in protocol['margin_db']:
            original, _ = h.adaptive_music_gain(residual, music, mask, .5, 2, margin, 20, .005)
            copied, _ = adaptive_music_gain(residual, music, mask, .5, 2, margin, 20, .005)
            anchor = next(r for r in previous if r['margin_db'] == margin and r['ceiling'] == .5 and r['restore_seconds'] == 2)
            assert np.array_equal(original, copied) and hashlib.sha256(copied.tobytes()).hexdigest() == anchor['gain_sha256'], 'Prior grid anchor changed'
            if margin == 3:
                assert np.array_equal(copied, np.fromfile(base / 'music-gain-applied.f32le', dtype='<f4'))
                assert residual_spl == timeline['modes'][4]['residual']['spl']
                assert h.finite(h.db(h.powers(music * copied[:, None]), h.P0 ** 2)) == timeline['modes'][4]['music']['spl']
            gates.append(dict(source_id=source['id'], margin_db=margin, production_copy_bit_equal=True, old_grid_gain_SHA_equal=True, default_saved_gain_and_SPL_equal=margin == 3, eligible_bins=len(eligible)))
            for variant in protocol['variants']:
                if time.monotonic() > deadline:
                    raise TimeoutError('R100 ten-minute budget reached; cases preserved')
                t0, c0 = time.perf_counter(), sum(proc.cpu_times()[:2])
                gain = copied if variant['role'] == 'unchanged production baseline' else adaptive_music_gain(residual, music, mask, .5, 2, margin, 20, .005, reference_window_ms=variant['reference_window_ms'], attack_ms=variant['attack_ms'])[0]
                wall, cpu = time.perf_counter() - t0, sum(proc.cpu_times()[:2]) - c0
                assert np.isfinite(gain).all() and len(gain) == n and 0 <= gain.min() <= gain.max() <= 1 and np.all(gain[:intervals[0][0]] == 1)
                music_spl = h.finite(h.db(h.powers(music * gain[:, None]), h.P0 ** 2))
                gap = np.array(music_spl) - np.array(residual_spl)
                selected = gap[eligible]
                delta = np.diff(gain)
                record = dict(source_id=source['id'], source_kind=source['kind'], variant=variant['id'], margin_db=margin, reference_window_ms=variant['reference_window_ms'], attack_ms=variant['attack_ms'], eligible_bins=len(eligible), median_gap_db=float(np.median(selected)), P95_gap_db=float(np.percentile(selected, 95)), max_gap_db=float(selected.max()), bins_at_or_below_residual=int(np.sum(selected <= 0)), bins_at_least_3db_below=int(np.sum(selected <= -3)), warning_music_energy_ratio=float(np.sum(music_power[warning] * np.square(gain[warning], dtype=np.float64)) / music_power[warning].sum()), gain_total_variation=float(np.abs(delta).sum(dtype=np.float64)), largest_sample_gain_change=float(np.abs(delta).max()), gain_sha256=hashlib.sha256(gain.tobytes()).hexdigest(), controller_wall_seconds=wall, controller_process_cpu_seconds=cpu, controller_reused_baseline=variant['role'] == 'unchanged production baseline', process_rss_after_case=proc.memory_info().rss)
                rows.append(record)
                save(target / 'cases' / f"{source['id']}-m{margin}-{variant['id']}.json", record)
                for i, value in enumerate(gap):
                    start, end = i * h.STEP, min(n, (i + 1) * h.STEP)
                    boundary_overlap = max(0, min(end, 8192) - start) + max(0, end - max(start, n - 8192))
                    all_bins.append(dict(source_id=source['id'], variant=variant['id'], margin_db=margin, time_s=timeline['time_seconds'][i], music_simulated_db_SPL=music_spl[i], residual_simulated_db_SPL=residual_spl[i], gap_db=float(value), eligible=i in eligible, mean_gain=float(gain[start:end].mean()), offline_FIR_boundary_overlap_frames=boundary_overlap))
                releases.extend(dict(source_id=source['id'], variant=variant['id'], margin_db=margin, **item) for item in recovery(gain, intervals, n))
        save(target / 'gates' / (source['id'] + '.json'), dict(passed=True, source_id=source['id'], eligible_bins=len(eligible), baseline_margin_conditions=2, full_timeline_frames=n, warning_intervals=intervals, actual_policy_ends_before_EOF=sum(e < n for _, e in intervals)))
    table(target / 'summary.csv', rows)
    table(target / 'all-bins.csv', all_bins)
    table(target / 'recovery.csv', releases)
    save(target / 'baseline-gates.json', dict(passed=True, gates=gates, new_AI_calls=0))
    save(target / 'publication.json', dict(complete=True, conditions=len(rows), field_recordings=3, artificial_mixtures=1, variants=protocol['variants'], margins_db=protocol['margin_db'], exact_baseline_gates=len(gates), new_AI_calls=0, physical_audio_opened=False, microphone_opened=False, human_listening=False, production_DSP_changed=False, default_settings_changed=False, independent_recordings_per_condition=False, recovery_observations=len(releases), recovery_scope='Only actual saved policy-off intervals; Japanese field previews end while warning active; recovery of hypothetical software gain, not measured physical audio', CPU_scope='Research controller process only; preprocessing and any real-time/acoustic latency excluded; reused baseline cost is not a fresh controller timing', boundary_scope='Original offline FIR boundary overlap flagged, never excluded from unchanged eligibility', protocol_sha256=sha(protocol_path), results=rows))
    for name, expected in protocol['production_fingerprints'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Production asset changed during research')
    print(json.dumps(dict(complete=True, conditions=len(rows), baseline_gates=len(gates), recovery_rows=len(releases), new_AI_calls=0, production_DSP_changed=False)))


if __name__ == '__main__':
    main()
