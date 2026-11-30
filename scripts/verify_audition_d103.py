"""Read-only verification of already prepared local comparisons, no AI/DSP/audio output."""
import argparse
import csv
import hashlib
import json
import re
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--require-unfilled', action='store_true')
    args = parser.parse_args()
    folder = ROOT / '.runtime/audition-d103'
    complete, key = read(folder/'complete.json'), read(folder/'organizer-key.json')
    assert complete['complete'] and complete['pairs'] == 6 and complete['WAV_files'] == 12
    assert complete['new_AI_calls'] == 0 and complete['human_ratings'] == 0
    assert not complete['physical_audio_opened'] and not complete['microphone_opened']
    assert hashlib.sha256((ROOT/'research/protocols/audition-export-d103.json').read_bytes()).hexdigest() == key['protocol_sha256']
    audit = read(ROOT/'.runtime/audition-d103-audit.json')['distinct_verified_conditions']
    with (folder/'listener/index.csv').open(encoding='utf-8', newline='') as stream:
        index = list(csv.DictReader(stream))
    assert len(index) == 6 and {p['pair_id'] for p in index} == {p['pair_id'] for p in key['assignments']}
    nonzero, prewarning_equal, verified_waves, reused = 0, 0, 0, 0
    for row in index:
        pair = row['pair_id']
        assert re.fullmatch(r'P0[1-6]', pair)
        private = read(folder/(pair+'-verification.json'))
        plan = next(p for p in key['assignments'] if p['pair_id'] == pair)
        assert private['source_id'] == plan['source_id'] and private['margin_db'] == plan['margin_db']
        assert private['rebuilt_production_PCM_bit_equal'] and private['original_residual_SPL_bins_equal']
        assert not private['independent_normalization'] and private['actual_policy_ends_before_EOF'] == 0
        original = audit[f'{plan["source_id"]}-m{plan["margin_db"]}-w250-a150']
        mask = np.fromfile(ROOT/original['directory']/'warning-active.u8', dtype='u1')
        pcm = []
        for alias in ['A', 'B']:
            assert row['file_'+alias] == pair+'/'+alias+'.wav'
            file = folder/'listener'/pair/(alias+'.wav')
            assert file.resolve().is_relative_to((folder/'listener').resolve())
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            assert digest == private['files'][alias]['sha256']
            assert plan[alias] == private['files'][alias]['controller']
            if plan[alias] == 'production':
                assert digest == original['wav_sha256']
                reused += 1
            with wave.open(str(file), 'rb') as stream:
                assert stream.getnchannels() == 2 and stream.getsampwidth() == 2 and stream.getframerate() == 44100
                assert stream.getnframes() == private['frames'] == int(row['frames']) == len(mask)
                data = np.frombuffer(stream.readframes(stream.getnframes()), dtype='<i2').reshape(-1, 2)
            assert np.abs(data.astype(np.int32)).max() <= 29524
            pcm.append(data)
            verified_waves += 1
        if np.count_nonzero(pcm[0] != pcm[1]) > 0:
            nonzero += 1
        first = np.flatnonzero(mask)[0]
        if np.array_equal(pcm[0][:first], pcm[1][:first]):
            prewarning_equal += 1
    assert verified_waves == 12 and reused == nonzero == prewarning_equal == 6
    assert len(list((folder/'listener').glob('P??/*.wav'))) == 12
    with (folder/'listener/ratings-UNFILLED.csv').open(encoding='utf-8', newline='') as stream:
        ratings = list(csv.DictReader(stream))
    assert len(ratings) == 6 and {r['pair_id'] for r in ratings} == {r['pair_id'] for r in index}
    observed = sum(bool(v.strip()) for r in ratings for k, v in r.items() if k != 'pair_id')
    if args.require_unfilled:
        assert observed == 0, 'Human questionnaire is no longer unfilled; preserve actual entries'
    result = dict(passed=True, independently_verified_WAV_files=verified_waves, byte_identical_reused_baselines=reused,
        numerically_nonidentical_pairs=nonzero, prewarning_PCM_identical_pairs=prewarning_equal,
        original_source_recordings=3, dependent_pairs=6, current_nonempty_questionnaire_cells=observed,
        new_AI_calls=0, new_DSP_exports=0, playback_opened=False, microphone_opened=False,
        scope='Stored file SHA, standard wave-header/PCM, original baseline and private assignment consistency; numerical difference is not perceptual audibility or completed listening')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
