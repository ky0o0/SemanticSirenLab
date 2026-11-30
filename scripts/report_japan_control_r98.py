"""Describe three source recordings, not independent grid trials. Never runs AI/audio."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from restore_saved_score_bytes import restore

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    data = path.read_bytes()
    evidence = None
    manifest = path.parent / 'portable-provenance.json'
    if manifest.exists():
        evidence = read(manifest)['files'].get(path.name)
    protocol_proof = ROOT / 'research/data/japan-r98/protocol-byte-provenance.json'
    if evidence is None and protocol_proof.exists():
        evidence = read(protocol_proof)['files'].get(path.relative_to(ROOT).as_posix())
    raw = hashlib.sha256(data).hexdigest()
    if evidence is None:
        return raw
    if raw != evidence['original_bytes_sha256'] and hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest() != evidence['canonical_LF_sha256']:
        raise ValueError('Published numeric/protocol content changed: ' + path.name)
    return evidence['original_bytes_sha256']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, help='New private .runtime directory for cache-only reproduction')
    parser.add_argument('--numeric-only', action='store_true', help='No plotting dependency; saved numeric evidence only')
    args = parser.parse_args()
    published = ROOT / 'research/data/japan-r98'
    target = args.output.resolve() if args.output else published
    if args.output and not target.is_relative_to(ROOT / '.runtime'):
        raise ValueError('Reproduced evidence must use a new project .runtime folder')
    if (target / 'publication.json').exists():
        raise FileExistsError('Retain original comparison; no result overwrite')
    target.mkdir(parents=True, exist_ok=True)
    gates = {r['id']: r for r in read(ROOT / 'research/data/japan-r95/source-gates.json')['recordings']}
    sources = [('japan_kyoto', ROOT / 'research/data/japan-r95', 'Kyoto168621 (prior R95)'),
               ('japan_chiba', published / 'japan_chiba', 'Chiba613280 (new)'),
               ('japan_kyoto2', published / 'japan_kyoto2', 'Kyoto70052 (new)')]
    rows, failures, timing, integrity = [], [], [], []
    fields = ['source_id', 'source_group', 'seconds', 'controller', 'margin_db', 'ceiling', 'restore_seconds', 'eligible_bins', 'bins_at_or_below_residual', 'bins_at_least_3db_below', 'median_gap_db', 'P95_gap_db', 'max_gap_db', 'warning_music_energy_ratio']
    for source, folder, caption in sources:
        grid = read(folder / 'sensitivity/summary.json')
        comparison = read(folder / 'comparison/publication.json')
        assert grid['complete'] and grid['baseline_gate'].startswith('Exact gain') and grid['conditions'] == 12
        gate = read(folder / 'sensitivity/baseline-gate.json')
        assert gate['passed'] and gate['applied_gain_bit_identical'] and gate['all_component_SPL_bins_identical']
        metric = comparison['metrics']['fixed']
        rows.append(dict(source_id=source, source_group=gates[source]['source_group'], seconds=gates[source]['prepared_seconds'], controller='fixed', margin_db=None, ceiling=.5, restore_seconds=2, eligible_bins=metric['eligible_bins'], bins_at_or_below_residual=metric['bins_music_not_above_residual'], bins_at_least_3db_below=metric['bins_at_least_3db_below'], median_gap_db=metric['music_minus_residual_median_db'], P95_gap_db=metric['music_minus_residual_P95_db'], max_gap_db=metric['music_minus_residual_max_db'], warning_music_energy_ratio=None))
        for case in grid['results']:
            assert case['eligible_bins'] == metric['eligible_bins']
            rows.append({**{k: case[k] for k in fields if k in case}, 'source_id': source, 'source_group': gates[source]['source_group'], 'seconds': gates[source]['prepared_seconds'], 'controller': 'adaptive'})
        with (folder / 'sensitivity/all-bins.csv').open(encoding='utf-8', newline='') as stream:
            bins = list(csv.DictReader(stream))
        for i, item in enumerate(bins):
            if item['case'] not in ['m3-g0.5-r2', 'm6-g0.5-r2'] or item['eligible_D92_bin'] != 'True' or float(item['music_minus_residual_db']) <= 0:
                continue
            previous = bins[i - 1] if i and bins[i - 1]['case'] == item['case'] else None
            failures.append(dict(source_id=source, **item, residual_change_from_previous_bin_db=None if previous is None else float(item['residual_simulated_db_SPL']) - float(previous['residual_simulated_db_SPL'])))
        score_file = folder / 'saved-scores.csv'
        original_score_bytes = restore(score_file.read_bytes(), read(folder / 'saved-score-provenance.json'))
        with score_file.open(encoding='utf-8', newline='') as stream:
            scores = list(csv.DictReader(stream))
        model = np.array([float(s['model_ms']) for s in scores])
        software = np.array([float(s['software_window_ms']) for s in scores])
        cpu = np.array([float(s['cpu_one_core_pct']) for s in scores])
        timing.append(dict(source_id=source, measured_audio_windows=len(scores), model_ms_mean=float(model.mean()), model_ms_P50=float(np.percentile(model, 50)), model_ms_P95=float(np.percentile(model, 95)), model_ms_P99=float(np.percentile(model, 99)), model_ms_max=float(model.max()), software_window_ms_mean=float(software.mean()), software_window_ms_P99=float(np.percentile(software, 99)), model_compute_RTF=float(model.sum() / (1000 * gates[source]['prepared_seconds'])), cpu_recorded_window_samples_mean_one_core_percent=float(cpu.mean()), cpu_recorded_window_samples_peak_one_core_percent=float(cpu.max()), rss_peak_bytes=max(int(float(s['rss_bytes'])) for s in scores), skipped_windows=sum(int(s['skipped_windows']) for s in scores), timing_scope='Original unpaced recorded-file model windows including last padded context; compute-only RTF excludes startup, resampling, IPC and DSP; CPU samples are not whole-run CPU mean; no acoustic latency', score_csv_sha256=hashlib.sha256(original_score_bytes).hexdigest()))
        integrity.append(dict(source_id=source, baseline_gain_and_all_SPL_bins_exact=True, conditional_bins=metric['eligible_bins'], publication_sha256=sha(folder / 'comparison/publication.json'), grid_sha256=sha(folder / 'sensitivity/summary.json')))
    def table(path, records, columns):
        with path.open('x', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(records)
    table(target / 'cross-source.csv', rows, fields)
    table(target / 'retained-exceedance-bins.csv', failures, list(failures[0]))
    table(target / 'inference-resources.csv', timing, list(timing[0]))
    if not args.numeric_only:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
        for (source, _, caption), color in zip(sources, ['#5c589d', '#137f91', '#ba651a']):
            selected = [r for r in rows if r['source_id'] == source and r['controller'] == 'adaptive' and r['ceiling'] == .5 and r['restore_seconds'] == 2]
            selected.sort(key=lambda r: r['margin_db'])
            x = [r['margin_db'] for r in selected]
            label = caption + f"; {selected[0]['eligible_bins']} eligible bins"
            axes[0].plot(x, [r['P95_gap_db'] for r in selected], 'o-', color=color, label=label)
            axes[1].plot(x, [r['max_gap_db'] for r in selected], 's-', color=color, label=caption)
            axes[2].plot(x, [100 * r['warning_music_energy_ratio'] for r in selected], 'o-', color=color, label=caption)
        for axis in axes:
            axis.grid(alpha=.25)
        for axis in axes[:2]:
            axis.axhline(0, ls='--', color='gray')
        axes[0].set_ylabel('P95 music - residual (simulated dB)')
        axes[1].set_ylabel('Maximum music - residual (simulated dB)')
        axes[2].set_ylabel('Warning music energy retained (%)')
        axes[2].set_xlabel('Target margin (dB), warning ceiling0.5 / recovery2s unchanged')
        axes[2].set_xticks([0, 3, 6])
        axes[0].legend(loc='upper right', fontsize=8)
        fig.suptitle('Three author-described Japanese field previews, not36 independent recordings\nSame frozen within-source criteria; no event labels, hearing tests or measured ear SPL')
        fig.tight_layout()
        fig.savefig(target / 'cross-source.png', dpi=170)
        plt.close(fig)
    selected_rows = [r for r in rows if r['controller'] == 'fixed' or r['ceiling'] == .5 and r['restore_seconds'] == 2]
    publication = dict(complete=True, source_recordings=3, new_source_recordings=2, prior_R95_recordings_reused=1, controller_conditions_per_source=12, controller_conditions_total=36, new_AI_audio_windows=65, prior_R95_saved_windows=32, new_model_processes=2, standard_unscored_model_warmup_not_counted_as_audio_windows=True, human_event_audit=False, clean_reference=False, human_listening=False, physical_audio_opened=False, microphone_opened=False, new_audio_downloads=0, default_controller_changed=False, user_saved_pointers_preserved=True, integrity=integrity, selected_results=selected_rows, timing=timing, retained_positive_exceedance_rows=len(failures), interpretation='Descriptive three-source analysis only, parameter conditions are dependent, bin counts are conditional controller behavior, not detector accuracy. Warning energy ratio for fixed is absent rather than invented. Unknown recording/training correlation; no general optimum or ear-calibrated acoustic claim.', parent_protocol_sha256=sha(ROOT / 'research/protocols/japan-adaptive-r98.json'))
    (target / 'publication.json').write_text(json.dumps(publication, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'sources': 3, 'new_sources_in_original_study': 2, 'original_study_new_audio_windows': 65, 'new_inference_calls_this_execution': 0, 'grid_conditions': 36, 'retained_exceedance_rows': len(failures)}))


if __name__ == '__main__':
    main()
