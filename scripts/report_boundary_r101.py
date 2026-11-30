"""Saved-data-only R101 verification and presentation, no audio/model imports."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / 'research/data/boundary-r101'


def csv_read(name):
    path = PUBLISHED / name
    manifest = PUBLISHED / 'portable-provenance.json'
    if manifest.exists():
        expected = json.loads(manifest.read_text(encoding='utf-8'))['files'][name]['canonical_LF_sha256']
        assert hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest() == expected, 'Saved evidence changed'
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--numeric-only', action='store_true')
    args = parser.parse_args()
    target = args.output.resolve() if args.output else PUBLISHED
    if args.output and not target.is_relative_to(ROOT / '.runtime'):
        raise ValueError('Use a new project .runtime folder')
    target.mkdir(parents=True, exist_ok=True)
    if (target / 'analysis.json').exists():
        raise FileExistsError('Preserve saved analysis')
    rows, bins, failures = csv_read('summary.csv'), csv_read('all-bins.csv'), csv_read('retained-positive-bins.csv')
    assert len(rows) == 12 and len(failures) == 6
    index = {(r['boundary'], r['controller'], int(r['margin_db'])): r for r in rows}
    modes = ['zero_original', 'reflect_excluding_endpoint', 'hold_endpoint']
    assert len(index) == 12 and set(index) == {(m, c, d) for m in modes for c in ['production', 'research_joint'] for d in [3, 6]}
    contrasts = []
    for (mode, control, margin), row in index.items():
        case = json.loads((PUBLISHED / f'{mode}-{control}-m{margin}.json').read_text(encoding='utf-8'))
        assert all(str(case[k]) == row[k] for k in row)
        chosen = [b for b in bins if (b['boundary'], b['controller'], int(b['margin_db'])) == (mode, control, margin) and b['eligible'] == 'True']
        gap = np.array([float(b['gap_db']) for b in chosen])
        assert len(gap) == int(row['eligible_bins']) == 34
        assert np.allclose([np.median(gap), np.percentile(gap, 95), gap.max()], [float(row[k]) for k in ['median_gap_db', 'P95_gap_db', 'max_gap_db']], rtol=0, atol=1e-12)
        assert int((gap<=0).sum()) == int(row['bins_at_or_below_residual'])
        zero = index['zero_original', control, margin]
        contrasts.append(dict(boundary=mode, controller=control, margin_db=margin,
            late_residual_change_vs_zero_db=float(row['late_9875_residual_simulated_SPL'])-float(zero['late_9875_residual_simulated_SPL']),
            late_gap_change_vs_zero_db=float(row['late_9875_gap_db'])-float(zero['late_9875_gap_db']),
            max_gap_change_vs_zero_db=float(row['max_gap_db'])-float(zero['max_gap_db'])))
    computed = [b for b in bins if b['eligible'] == 'True' and float(b['gap_db']) > 0]
    assert failures == computed
    selected = {m: [b for b in bins if b['boundary'] == m and b['controller'] == 'production' and b['margin_db'] == '3'] for m in modes}
    assert all([b['time_s'] for b in selected[m]] == [b['time_s'] for b in selected[modes[0]]] for m in modes)
    partial = {m: float(selected[m][-1]['residual_simulated_SPL'])-float(selected['zero_original'][-1]['residual_simulated_SPL']) for m in modes}
    result = dict(passed=True, validated_conditions=12, original_recordings=1, artificial_future_assumptions=2,
        same_eligible_bins_per_condition=34, retained_positive_bins=6, source_AI_calls=0,
        late9875_max_absolute_residual_difference_db=max(abs(r['late_residual_change_vs_zero_db']) for r in contrasts),
        last_partial_bin_difference_vs_zero_db=partial,
        numerical_resolution='SPL bin values originally rounded to5decimal places; tiny differences are not physical measurement precision',
        interpretation='Two tested artificial future assumptions barely change the evaluated failing bin; they do not explain the roughly10.25dB fall. Other unobserved futures remain unknown.',
        production_changed=False, audio_devices_opened=False, human_listening=False,
        restrictions='No accuracy, SI-SDR, true missing-future recovery, physical ANC, ear SPL, or safety conclusions')
    with (target / 'analysis.json').open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    with (target / 'paired-contrasts.csv').open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(contrasts[0]))
        w.writeheader()
        w.writerows(contrasts)
    if not args.numeric_only:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True, gridspec_kw={'height_ratios':[1.4,1]})
        colors = ['#222222', '#0072b2', '#d55e00']
        for m, color, style in zip(modes, colors, ['-', '--', ':']):
            x = np.array([float(b['time_s']) for b in selected[m]])
            y = np.array([float(b['residual_simulated_SPL']) for b in selected[m]])
            baseline = np.array([float(b['residual_simulated_SPL']) for b in selected[modes[0]]])
            top.plot(x, y, style, color=color, label=m.replace('_', ' '), lw=1.8)
            bottom.plot(x, y-baseline, style, color=color, marker='o', markersize=3)
        top.set_ylabel('Hypothetical residual level\n(simulated dB SPL)')
        top.legend(loc='upper right', fontsize=9)
        bottom.set_ylabel('Difference versus zero\n(dB; not measured precision)')
        bottom.set_xlabel('Original time (seconds); original EOF = 10.0311 s')
        for ax in [top, bottom]:
            ax.set_xlim(8.5, 10.06)
            ax.axvline(9.875, color='#a33', lw=.9)
            ax.axvspan(10., 10.0310658, color='#888', alpha=.18)
            ax.grid(alpha=.2)
        top.annotate('9.875 s evaluated bin:\nmaximum boundary contrast 0.00003 dB', xy=(9.875, 26.55994), xytext=(8.55, 15), arrowprops={'arrowstyle':'->'}, fontsize=9)
        fig.suptitle('R101: tested boundary assumptions do not explain the late residual fall', fontsize=12)
        fig.text(.5, .025, 'One existing preview; 12 dependent conditions; no new AI or listening. Shaded final partial bin is ineligible.', ha='center', fontsize=9)
        fig.text(.5, .004, 'Reflection and endpoint hold are hypothetical futures, not recordings. Production rendering and defaults unchanged.', ha='center', fontsize=9)
        fig.tight_layout(rect=(0, .065, 1, .95))
        fig.savefig(target / 'boundary.png', dpi=160)
        plt.close(fig)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
