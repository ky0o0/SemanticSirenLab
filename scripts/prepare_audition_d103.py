"""Prepare existing R100 conditions for later manual comparison. Never plays audio.

This is export work, not a new AI experiment or a completed listening study.
Anonymous names conceal settings only; historical baseline hashes can unblind.
"""
import csv
import hashlib
import importlib.util
import io
import json
import secrets
import time
from pathlib import Path
import numpy as np
import soundfile as sf
from research_adaptive_controller_r100 import adaptive_music_gain

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def csv_write(path, rows):
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def encode_pcm(signal):
    buffer = io.BytesIO()
    sf.write(buffer, signal, 44100, format='WAV', subtype='PCM_16')
    return buffer.getvalue()


def main():
    protocol_path = ROOT / 'research/protocols/audition-export-d103.json'
    protocol = read(protocol_path)
    for name, expected in protocol['frozen_fingerprints'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Frozen export dependency changed: ' + name)
    target = ROOT / '.runtime/audition-d103'
    if target.exists():
        raise FileExistsError('Keep previous preparation, including incomplete evidence; never overwrite or silently rerun')
    audit = read(ROOT / '.runtime/audition-d103-audit.json')
    assert audit['metadata_headers_checked'] == protocol['audited_metadata_headers']
    sources = protocol['sources']
    anchors = read(ROOT / 'research/data/causal-r100/publication.json')['results']
    plans = [dict(source_id=s['id'], margin_db=m) for s in sources for m in [3, 6]]
    secrets.SystemRandom().shuffle(plans)
    for i, plan in enumerate(plans, 1):
        plan.update(pair_id=f'P{i:02d}', A='production' if secrets.randbelow(2) == 0 else 'joint')
        plan['B'] = 'joint' if plan['A'] == 'production' else 'production'
    target.mkdir()
    listener = target / 'listener'
    listener.mkdir()
    write(target / 'organizer-key.json', dict(protocol_sha256=sha(protocol_path), assignments=plans,
        blinding_limit='Setting names hidden only; prior baseline hashes/comparing waveforms may reveal assignment; not a verified blind or double-blind study',
        listening_performed=False))
    write(target / 'started.json', dict(started_epoch=time.time(), protocol_sha256=sha(protocol_path), new_AI_calls=0))
    spec = importlib.util.spec_from_file_location('hearing', ROOT / 'backend/hearing_simulation.py')
    h = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    raw_music = h.stereo(ROOT / protocol['music_file'])
    kernel, _ = h.filter_design(read(ROOT / 'config/xm6-isolation.json'), 'anc_on_gain_db')
    deadline = time.monotonic() + 180
    private_pairs, listener_index = [], []
    for source in sources:
        environment = ROOT / source['environment_file']
        if sha(environment) != source['environment_sha256']:
            raise ValueError('Original prepared source changed')
        n = source['frames']
        env = h.pressure(h.stereo(environment), 75)
        residual = h.apply(env, kernel)
        music = h.pressure(raw_music[np.arange(n) % len(raw_music)], 65)
        for margin in [3, 6]:
            if time.monotonic() > deadline:
                raise TimeoutError('D103 three-minute export budget reached; partial material is not complete')
            baseline_key = f'{source["id"]}-m{margin}-w250-a150'
            original_directory = ROOT / audit['distinct_verified_conditions'][baseline_key]['directory']
            meta, hearing = read(original_directory / 'render.json'), read(original_directory / 'hearing.json')
            assert hearing['levels'] == dict(environment=75., music=65., cue=65.)
            assert hearing['frames'] == meta['output_frames'] == n
            assert hearing['environment_sha256'] == source['environment_sha256'] and hearing['music_sha256'] == protocol['music_sha256']
            assert sha(original_directory / 'scores.csv') == source['score_csv_sha256']
            assert sha(original_directory / 'warning-active.u8') == source['warning_mask_sha256']
            mask = np.fromfile(original_directory / 'warning-active.u8', dtype='u1')
            production = np.fromfile(original_directory / 'music-gain-applied.f32le', dtype='<f4')
            assert len(mask) == len(production) == n
            joint = adaptive_music_gain(residual, music, mask, .5, 2, margin, 20, .005, reference_window_ms=100, attack_ms=50)[0]
            for variant, gain in [('w250-a150', production), ('w100-a50', joint)]:
                anchor = next(r for r in anchors if r['source_id'] == source['id'] and r['margin_db'] == margin and r['variant'] == variant)
                assert hashlib.sha256(gain.tobytes()).hexdigest() == anchor['gain_sha256']
                assert np.isfinite(gain).all() and 0 <= gain.min() <= gain.max() <= 1
                assert np.all(gain[:np.flatnonzero(mask)[0]] == 1)
            cue = h.pressure(h.stereo(original_directory / 'selected-cue.wav'), 65)
            cue_signal = np.zeros((n, 2), dtype=np.float32)
            for i, at in enumerate(meta['cue_frames']):
                stop = min(n, at+len(cue), meta['cue_frames'][i+1] if i+1<len(meta['cue_frames']) else n)
                cue_signal[at:stop] = cue[:stop-at]
            common = hearing['common_pcm_per_pa']
            production_signal = (residual+music*production[:, None]+cue_signal)*common
            joint_signal = (residual+music*joint[:, None]+cue_signal)*common
            assert np.isfinite(production_signal).all() and np.isfinite(joint_signal).all()
            assert max(float(np.abs(production_signal).max()), float(np.abs(joint_signal).max())) <= .9001, 'Same-reference peak gate failed; no per-file normalization allowed'
            original_wav = original_directory / '05-anc_music_ai.wav'
            original_bytes = original_wav.read_bytes()
            assert hashlib.sha256(original_bytes).hexdigest() == audit['distinct_verified_conditions'][baseline_key]['wav_sha256']
            assert sha(original_wav) == next(r['sha256'] for r in hearing['summary'] if r['mode'] == 'anc_music_ai')
            rebuilt = encode_pcm(production_signal)
            rebuilt_pcm, rebuilt_rate = sf.read(io.BytesIO(rebuilt), dtype='int16', always_2d=True)
            original_pcm, original_rate = sf.read(original_wav, dtype='int16', always_2d=True)
            assert rebuilt_rate == original_rate == 44100 and np.array_equal(rebuilt_pcm, original_pcm), 'Original reference PCM not reproduced'
            joint_bytes = encode_pcm(joint_signal)
            plan = next(p for p in plans if p['source_id'] == source['id'] and p['margin_db'] == margin)
            folder = listener / plan['pair_id']
            folder.mkdir()
            file_records = {}
            for alias in ['A', 'B']:
                payload = original_bytes if plan[alias] == 'production' else joint_bytes
                wave = folder / (alias+'.wav')
                with wave.open('xb') as stream:
                    stream.write(payload)
                x, rate = sf.read(wave, dtype='float32', always_2d=True)
                assert rate == 44100 and x.shape == (n, 2) and np.isfinite(x).all() and np.abs(x).max() <= .901
                expected = original_pcm if plan[alias] == 'production' else sf.read(io.BytesIO(joint_bytes), dtype='int16', always_2d=True)[0]
                assert np.array_equal(sf.read(wave, dtype='int16', always_2d=True)[0], expected)
                file_records[alias] = dict(controller=plan[alias], sha256=sha(wave), peak_dBFS=float(20*np.log10(np.abs(x).max())))
            original_residual_spl = h.finite(h.db(h.powers(residual), h.P0**2))
            assert original_residual_spl == read(original_directory / 'hearing-timeline.json')['modes'][4]['residual']['spl']
            intervals = h.warning_intervals(mask)
            assert intervals == meta['warning_intervals']
            record = dict(pair_id=plan['pair_id'], source_id=source['id'], margin_db=margin, frames=n, common_pcm_per_pa=common,
                gain_hashes_match_frozen_R100=True, rebuilt_production_PCM_bit_equal=True, rebuilt_production_WAV_bytes_equal=rebuilt == original_bytes,
                reused_production_WAV_byte_equal=True, original_residual_SPL_bins_equal=True, original_mask_and_scores_SHA_equal=True,
                same_reference_and_cue_frames=True, independent_normalization=False, files=file_records,
                actual_policy_ends_before_EOF=sum(e<n for _, e in intervals))
            private_pairs.append(record)
            write(target / (plan['pair_id']+'-verification.json'), record)
            listener_index.append(dict(pair_id=plan['pair_id'], file_A=plan['pair_id']+'/A.wav', file_B=plan['pair_id']+'/B.wav',
                seconds=n/44100, frames=n, rate=44100, channels=2, same_reference=True, natural_warning_end_observed=False))
    assert len(private_pairs) == 6
    for name, expected in protocol['frozen_fingerprints'].items():
        assert sha(ROOT/name) == expected
    csv_write(listener / 'index.csv', sorted(listener_index, key=lambda x:x['pair_id']))
    questions = [dict(pair_id=p['pair_id'], first_listened='', music_transition_preference_A_B_same_uncertain='',
        cue_clarity_preference_A_B_same_uncertain='', music_environment_balance_preference_A_B_same_uncertain='',
        clicks_or_pumping_A_B_both_none_uncertain='', comment='', voluntarily_stopped='') for p in sorted(plans, key=lambda p:p['pair_id'])]
    csv_write(listener / 'ratings-UNFILLED.csv', questions)
    for name in ['AUDITION_D103_ZH.md', 'AUDITION_D103_JA.md']:
        with (listener / name).open('xb') as stream:
            stream.write((ROOT/'docs'/name).read_bytes())
    write(target / 'complete.json', dict(complete=True, pairs=6, WAV_files=12, original_WAV_reused=6,
        newly_exported_joint_WAV=6, new_AI_calls=0, human_ratings=0, physical_audio_opened=False, microphone_opened=False,
        settings_mapping_and_per_file_hashes_kept_local=True, independent_recordings=3, no_postwarning_recovery_intervals=True))
    # Aggregate only: no alias/source/controller mapping or WAV digests in Git.
    public = dict(passed=True, prepared_comparison_pairs=6, listener_WAV_files=12, original_source_recordings=3,
        original_production_WAV_reused=6, newly_exported_joint_WAV=6,
        original_reference_PCM_exact_pairs=sum(r['rebuilt_production_PCM_bit_equal'] for r in private_pairs),
        original_reference_WAV_bytes_exact_pairs=sum(r['rebuilt_production_WAV_bytes_equal'] for r in private_pairs),
        frozen_gain_hash_checks=12, same_time_reference_cue_and_mask=True, per_file_normalization=False,
        ratings_filled=0, listening_performed=False, new_AI_calls=0, physical_audio_opened=False, microphone_opened=False,
        original_policy_ends_before_EOF=sum(r['actual_policy_ends_before_EOF'] for r in private_pairs),
        production_model_defaults_changed=False, source_audio_music_or_alias_mapping_uploaded=False,
        scope='Anonymous filenames for future indoor comparison only; not an executed or validated blind study; repeated source/margin conditions are dependent')
    write(ROOT / 'research/verification/audition-d103/preparation.json', public)
    print(json.dumps(public))


if __name__ == '__main__':
    main()
