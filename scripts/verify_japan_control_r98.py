"""Verify saved scores, all30 local WAVs and computed charts without inference/devices."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    checked_wavs = 0
    audio_windows = 0
    cases = []
    for source in ['japan_chiba', 'japan_kyoto2']:
        publication = ROOT / 'research/data/japan-r98' / source
        summary = read(publication / 'source-summary.json')
        baseline = ROOT / '.runtime/japan-r98-render' / source
        n = summary['source']['prepared_frames']
        with (publication / 'saved-scores.csv').open(encoding='utf-8', newline='') as stream:
            scores = list(csv.DictReader(stream))
        assert len(scores) == summary['new_AI_audio_windows']
        for i, row in enumerate(scores):
            context = int(row['context_end_frame'])
            decision = int(row['decision_frame'])
            assert context == 42998 + i * 21168 and decision >= context
            # Saved milliseconds have6 decimals; do not invent finer precision.
            assert abs(decision - context - round(float(row['software_window_ms']) * 44.1)) <= 1
            assert 0 <= float(row['siren_score']) <= 1 and 0 <= float(row['horn_score']) <= 1
            assert int(row['skipped_windows']) == 0
        audio_windows += len(scores)
        commons, mask_sha, score_sha = [], [], []
        for condition in ['fixed', 'adaptive', 'adaptive-margin6']:
            folder = baseline / condition
            report = read(folder / 'hearing.json')
            timeline = read(folder / 'hearing-timeline.json')
            assert report['complete'] and report['frames'] == timeline['frames'] == n
            commons.append(report['common_pcm_per_pa'])
            gain = np.fromfile(folder / 'music-gain-applied.f32le', dtype='<f4')
            active = np.fromfile(folder / 'warning-active.u8', dtype='u1')
            assert len(gain) == len(active) == n and np.isfinite(gain).all() and gain.min() >= 0 and gain.max() <= 1 and np.isin(active, [0, 1]).all()
            first = np.flatnonzero(active)
            assert len(first) and np.all(gain[:first[0]] == 1)
            mask_sha.append(sha(folder / 'warning-active.u8'))
            score_sha.append(sha(folder / 'scores.csv'))
            for i, name in enumerate(report['files']):
                file = folder / name
                assert sha(file) == report['summary'][i]['sha256']
                x, rate = sf.read(file, always_2d=True)
                assert rate == 44100 and x.shape == (n, 2) and np.isfinite(x).all() and np.abs(x).max() <= .901
                for j, start in enumerate(range(0, n, 11025)):
                    power = np.mean(x[start:start + 11025] ** 2)
                    value = timeline['modes'][i]['final']['dbfs'][j]
                    assert value is None and power == 0 or power > 0 and abs(10 * np.log10(power) - value) < 2e-4
                checked_wavs += 1
            cases.append(dict(source=source, condition=condition, frames=n, all5_WAV_SHA_and_chart_bins_verified=True))
        assert len(set(commons)) == len(set(mask_sha)) == len(set(score_sha)) == 1
    assert checked_wavs == 30 and audio_windows == 65
    target = ROOT / 'research/verification/japan-r98/full-local-DSP-verification.json'
    if target.exists():
        raise FileExistsError('Preserve prior verification')
    target.write_text(json.dumps(dict(passed=True, local_WAV_files_verified=checked_wavs, saved_real_audio_windows_verified=audio_windows, cases=cases, scope='Original score context/decision frames, finite bounded gain and no prewarning attenuation, all5mode WAV hashes/frame counts/peak limits/every final dBFS chart bin; same PCM reference/mask/scores across fixed/3dB/6dB', new_inference_calls=0, physical_audio_opened=False, microphone_opened=False), indent=2) + '\n', encoding='utf-8')
    print('PASS all30 local WAVs/every final dBFS chart bin and65saved real windows; no new AI or devices')


if __name__ == '__main__':
    main()
