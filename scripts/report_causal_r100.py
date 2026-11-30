"""Validate and describe saved R100 interventions; never opens audio or loads AI.

--numeric-only needs NumPy, not matplotlib. An explicit new .runtime output
supports verification after Git newline normalization without overwriting evidence.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / 'research/data/causal-r100'
VARIANTS = ['w250-a150', 'w100-a150', 'w250-a50', 'w100-a50']
SOURCES = ['japan_kyoto', 'japan_chiba', 'japan_kyoto2', 'city_four_horns']
LABELS = ['Kyoto168621', 'Chiba613280', 'Kyoto70052', 'City artificial mixture']


def read(name):
    path = PUBLISHED / name
    data = path.read_bytes()
    proof = PUBLISHED / 'portable-provenance.json'
    if proof.exists():
        item = json.loads(proof.read_text(encoding='utf-8'))['files'].get(name)
        if item and hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest() != item['canonical_LF_sha256']:
            raise ValueError('Published evidence changed: ' + name)
    return path


def csv_rows(name):
    with read(name).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def write_json(path, data):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')


def write_csv(path, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    parser.add_argument('--numeric-only', action='store_true')
    args = parser.parse_args()
    target = args.output.resolve() if args.output else PUBLISHED
    if args.output and not target.is_relative_to(ROOT / '.runtime'):
        raise ValueError('Use a new project .runtime output directory')
    if target.exists() and (target / 'analysis.json').exists():
        raise FileExistsError('Retain prior analysis; choose a new output directory')
    target.mkdir(parents=True, exist_ok=True)
    publication = json.loads(read('publication.json').read_text(encoding='utf-8'))
    gates = json.loads(read('baseline-gates.json').read_text(encoding='utf-8'))
    rows, bins, recovery = csv_rows('summary.csv'), csv_rows('all-bins.csv'), csv_rows('recovery.csv')
    assert publication['complete'] and publication['conditions'] == len(rows) == 32
    assert publication['new_AI_calls'] == 0 and not publication['production_DSP_changed']
    assert gates['passed'] and len(gates['gates']) == 8
    assert all(x['production_copy_bit_equal'] and x['old_grid_gain_SHA_equal'] for x in gates['gates'])
    assert sum(x['default_saved_gain_and_SPL_equal'] for x in gates['gates']) == 4
    indexed = {(r['source_id'], int(r['margin_db']), r['variant']): r for r in rows}
    expected = {(s, m, v) for s in SOURCES for m in [3, 6] for v in VARIANTS}
    assert len(indexed) == len(rows) and set(indexed) == expected
    for key, row in indexed.items():
        source, margin, variant = key
        case = json.loads((PUBLISHED / f'cases/{source}-m{margin}-{variant}.json').read_text(encoding='utf-8'))
        assert case in publication['results'] and set(case) == set(row)
        assert all(str(case[k]) == row[k] for k in row)
        selected = [b for b in bins if (b['source_id'], int(b['margin_db']), b['variant']) == key and b['eligible'] == 'True']
        gap = np.array([float(b['gap_db']) for b in selected])
        assert len(gap) == int(row['eligible_bins'])
        assert int((gap <= 0).sum()) == int(row['bins_at_or_below_residual'])
        assert int((gap <= -3).sum()) == int(row['bins_at_least_3db_below'])
        assert np.allclose([np.median(gap), np.percentile(gap, 95), gap.max()], [float(row[k]) for k in ['median_gap_db', 'P95_gap_db', 'max_gap_db']], rtol=0, atol=1e-12)
    paired = []
    for source in SOURCES:
        for margin in [3, 6]:
            baseline = indexed[source, margin, VARIANTS[0]]
            for variant in VARIANTS[1:]:
                row = indexed[source, margin, variant]
                paired.append(dict(source_id=source, margin_db=margin, variant=variant,
                    max_gap_change_db=float(row['max_gap_db'])-float(baseline['max_gap_db']),
                    additional_bins_at_or_below_residual=int(row['bins_at_or_below_residual'])-int(baseline['bins_at_or_below_residual']),
                    warning_music_energy_ratio_change=float(row['warning_music_energy_ratio'])-float(baseline['warning_music_energy_ratio']),
                    gain_total_variation_change=float(row['gain_total_variation'])-float(baseline['gain_total_variation']),
                    largest_sample_gain_change_ratio=float(row['largest_sample_gain_change'])/float(baseline['largest_sample_gain_change'])))
    failures = [b for b in bins if b['eligible'] == 'True' and float(b['gap_db']) > 0]
    assert len(recovery) == 32 and all(r['source_id'] == 'city_four_horns' and r['right_censored'] == 'False' for r in recovery)
    # Four actual mask-off times, repeatedly evaluated across eight settings.
    ends = sorted({int(r['mask_off_frame']) for r in recovery})
    assert len(ends) == 4
    recovery_seconds = [float(r['seconds_to_stable_gain_099']) for r in recovery]
    late = [b for b in bins if b['source_id'] == 'japan_kyoto2' and float(b['time_s']) == 9.875]
    assert len(late) == 8 and all(int(b['offline_FIR_boundary_overlap_frames']) == 6822 for b in late)
    result = dict(passed=True, conditions_validated=len(rows), paired_comparisons=len(paired), retained_positive_bins=len(failures),
        recording_units=dict(author_described_field_previews=3, artificial_mixtures=1),
        recovery=dict(setting_interval_observations=32, unique_policy_off_intervals=4, independent_source_mixtures=1,
            min_seconds=min(recovery_seconds), max_seconds=max(recovery_seconds), right_censored=0,
            definition='first sample >=0.99 that remains >=0.99 until next actual warning or EOF; no appended tail'),
        kyoto70052_late_bin=late,
        limitations=['Within fixed numerical simulation only; not physical ANC or human hearing causation',
            'Maximum-gap contrasts can select different bins; not a same-time additive interaction',
            'All eligible bins retained, including offline FIR boundary overlap',
            'Faster gain ramps have larger sample steps; no listening or comfort validation',
            'No event truth labels, accuracy, SI-SDR, acoustic latency, or ThinkPad measurements',
            'Reused baseline controller cost is not fresh timing; no performance speedup claim'],
        new_AI_calls=0, audio_devices_opened=False, production_defaults_changed=False)
    write_csv(target / 'paired-contrasts.csv', paired)
    write_csv(target / 'retained-positive-bins.csv', failures)
    write_json(target / 'analysis.json', result)
    if not args.numeric_only:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 2, figsize=(10.4, 6.8), sharey=True)
        for ax, source, label in zip(axes.flat, SOURCES, LABELS):
            for offset, margin, color in [(-.16, 3, '#2271b2'), (.16, 6, '#d55e00')]:
                values = [float(indexed[source, margin, v]['max_gap_db']) for v in VARIANTS]
                bars = ax.bar(np.arange(4)+offset, values, width=.3, label=f'{margin} dB margin', color=color)
                for bar, value in zip(bars, values):
                    ax.annotate(f'{value:+.2f}', (bar.get_x()+bar.get_width()/2, value), ha='center', va='bottom' if value >= 0 else 'top', fontsize=8, xytext=(0, 2 if value >= 0 else -2), textcoords='offset points')
            ax.axhline(0, color='#a33', lw=1)
            ax.set_title(label, fontsize=11)
            ax.set_xticks(range(4), ['250/150\nbaseline', '100/150\nwindow only', '250/50\nattack only', '100/50\njoint'])
            ax.tick_params(labelsize=8)
            ax.set_ylim(-6.1, 6.4)
            ax.grid(axis='y', alpha=.2)
        axes[0, 0].legend(fontsize=8, loc='lower left')
        fig.suptitle('R100: maximum music minus residual level in unchanged eligible bins', fontsize=12)
        fig.text(.015, .52, 'Hypothetical simulated level difference (dB)', rotation=90, va='center', fontsize=10)
        fig.text(.5, .037, 'Labels: trailing window / downward ramp (ms). 3 field previews + 1 artificial mixture; 32 dependent conditions.', ha='center', fontsize=9)
        fig.text(.5, .012, 'Same saved AI masks; no new inference or listening. All boundary bins retained. Production defaults unchanged.', ha='center', fontsize=9)
        fig.tight_layout(rect=(.035, .075, 1, .95))
        fig.savefig(target / 'ablation.png', dpi=160)
        plt.close(fig)
    print(json.dumps({k: result[k] for k in ['passed', 'conditions_validated', 'paired_comparisons', 'retained_positive_bins', 'new_AI_calls']}))


if __name__ == '__main__':
    main()
