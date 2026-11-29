"""Publish only allowlisted numeric recorded-file evidence and reproducible figures.

No inference, microphone, playback, raw audio, copied web images or user paths.
"""
import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
plt.rcParams.update({'svg.hashsalt': 'SemanticSirenLab-hearing', 'font.size': 10})


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def publish(source, destination):
    source, destination = source.resolve(), destination.resolve()
    if not destination.is_relative_to(ROOT / 'research'):
        raise ValueError('Publish inside this project research directory')
    report = json.loads((source / 'hearing.json').read_text(encoding='utf-8'))
    render = json.loads((source / 'render.json').read_text(encoding='utf-8'))
    timeline = json.loads((source / 'hearing-timeline.json').read_text(encoding='utf-8'))
    if not report.get('complete') or report.get('physical_output_opened') or report.get('physical_microphone_opened'):
        raise ValueError('Complete silent recorded-file evidence required')
    if sha(source / 'hearing-timeline.json') != report['timeline_sha256']:
        raise ValueError('Timeline hash mismatch')
    with (source / 'scores.csv').open(encoding='utf-8') as stream:
        scores = list(csv.DictReader(stream))
    if len(scores) != report['actual_AI_windows'] or any(int(row['skipped_windows']) for row in scores):
        raise ValueError('Incomplete saved AI scores')
    if render['cue_frames'] != timeline['cue_frames'] or render['output_frames'] != report['frames']:
        raise ValueError('Control evidence mismatch')
    destination.mkdir(parents=True, exist_ok=True)
    members = ['hearing.json', 'hearing-timeline.json', 'hearing-levels.csv', 'scores.csv', 'render.json']
    # Only these documented formats from our own application may be published.
    for name in members:
        content = (source / name).read_bytes()
        if b'C:\\Users\\' in content or b'C:/Users/' in content:
            raise ValueError('Private absolute path in numeric evidence')
        target = destination / name
        if target.exists() and target.read_bytes() != content:
            raise FileExistsError('Preserve prior evidence; choose a new destination')
        shutil.copyfile(source / name, target)
    model = np.array([float(row['model_ms']) for row in scores])
    software = np.array([float(row['software_window_ms']) for row in scores])
    summary = dict(kind='One artificial-source software validation, not a detection-accuracy study',
                   independent_conditions=1, actual_AI_windows=len(scores),
                   actual_warning_requests=render['cues'], human_listening_performed=False,
                   ground_truth_reviewed=False, new_inference_calls_by_publisher=0,
                   model_ms={key: float(value) for key, value in zip(
                       ['mean', 'p50', 'p95', 'p99', 'max'],
                       [model.mean(), *np.percentile(model, [50, 95, 99]), model.max()])},
                   software_window_mean_ms=float(software.mean()),
                   model_RTF_mean=float(model.mean() / 480),
                   timing_scope='Saved model/window values, not precomputation startup, GUI playback or acoustic latency',
                   files={name: sha(source / name) for name in members})
    (destination / 'publication.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    t = np.array(timeline['time_seconds'])
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True,
                             gridspec_kw={'height_ratios': [2, 1.4, .8]}, constrained_layout=True)
    data = timeline['modes'][4]
    colors = ['#788494', '#1596b1', '#c78a16', '#a24bc0', '#168746']
    for key, label, color in zip(['environment', 'residual', 'music', 'cue', 'final'],
                                ['External environment', 'ANC residual', 'Ducked music', 'AI cue', 'Final waveform'], colors):
        values = data[key]['spl']
        axes[0].plot(t, [np.nan if v is None else v for v in values], label=label, color=color, lw=1.2,
                     marker='o' if key == 'cue' else None, markersize=3,
                     zorder=5 if key == 'cue' else 2)
    axes[0].set_ylabel('Assumed dB SPL\n250 ms block RMS')
    axes[0].set_title('Uncalibrated static XM6 approximation: common reference, actual AI controls')
    axes[0].legend(ncol=3, fontsize=8, loc='upper right')
    extent = render['environment_frames']
    valid = [row for row in scores if int(row['context_end_frame']) <= extent and int(row['decision_frame']) <= extent]
    for key, label, color, setting in [('siren_score', 'Siren', '#168ec4', 'siren'), ('horn_score', 'Car Horn', '#d38b19', 'horn')]:
        axes[1].plot([int(row['decision_frame']) / 44100 for row in valid], [float(row[key]) for row in valid], label=label, color=color)
        axes[1].hlines(render['settings'][setting], 0, extent / 44100, colors=color, linestyles='--', lw=.9)
    axes[1].set(ylim=(0, 1), ylabel='Saved YAMNet score\n(not probability)')
    axes[1].legend(loc='upper right')
    axes[2].plot(t, timeline['gain_mean'], color='#c78a16', lw=1.2)
    axes[2].set(ylabel='Music linear gain', xlabel='Shared recorded-file time (s)', ylim=(0, 1.08))
    for ax in axes:
        for frame in timeline['cue_frames']:
            ax.axvline(frame / 44100, color='#bd5252', lw=.8, alpha=.8)
        ax.set_xlim(0, report['seconds'])
        ax.grid(alpha=.22)
    for ext in ['png', 'svg']:
        fig.savefig(destination / ('aligned-timeline.' + ext), dpi=160,
                    metadata={'Date': None} if ext == 'svg' else {'Software': 'SemanticSirenLab'})
    plt.close(fig)
    profile = json.loads((ROOT / 'config/xm6-isolation.json').read_text(encoding='utf-8'))
    fig, ax = plt.subplots(figsize=(10, 4.5), constrained_layout=True)
    for key, label, color in [('passive_gain_db', 'Passive / ANC OFF', '#1986ba'), ('anc_on_gain_db', 'Total ANC ON', '#c74545')]:
        ax.semilogx([p['hz'] for p in profile['points']], [p[key] for p in profile['points']], '.-', label=label, color=color)
    ax.set(xlim=(20, 20000), xlabel='Frequency (Hz)', ylabel='Signed gain relative to open reference (dB)',
           title='31 digitized LTT Labs XM6 anchors; right cup, mean of 5 reseats\nMagnitude approximation only; not our headphone measurement')
    ax.legend(); ax.grid(which='both', alpha=.25)
    for ext in ['png', 'svg']:
        fig.savefig(destination / ('xm6-digitized-anchors.' + ext), dpi=160,
                    metadata={'Date': None} if ext == 'svg' else {'Software': 'SemanticSirenLab'})
    plt.close(fig)
    print(json.dumps(dict(published=destination.relative_to(ROOT).as_posix(), windows=len(scores), new_inference_calls=0)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    publish(args.source, args.destination)
