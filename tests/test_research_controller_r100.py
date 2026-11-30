"""Synthetic pressure invariants, not recordings, model outputs or hearing tests."""
import importlib.util
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from research_adaptive_controller_r100 import adaptive_music_gain as research
spec = importlib.util.spec_from_file_location('production', ROOT / 'backend/hearing_simulation.py')
production = importlib.util.module_from_spec(spec)
spec.loader.exec_module(production)


def main():
    checks = []
    n = 176400
    t = np.arange(n) / 44100
    music = np.repeat((.3 + .1 * np.sin(t * 5))[:, None], 2, axis=1).astype(np.float32)
    residual = np.repeat((.015 + .004 * np.cos(t * 7))[:, None], 2, axis=1).astype(np.float32)
    masks = [np.zeros(n, dtype='u1'), np.ones(n, dtype='u1'), ((t >= .5) & (t < 1.5)).astype('u1')]
    for i, mask in enumerate(masks):
        a, _ = production.adaptive_music_gain(residual, music, mask, .5, 2)
        b, _ = research(residual, music, mask, .5, 2)
        assert np.array_equal(a, b)
        checks.append('default bit-identical for synthetic mask ' + str(i))
    mask = masks[2]
    split = 44100
    for window, attack in [(250, 150), (100, 150), (250, 50), (100, 50)]:
        g, _ = research(residual, music, mask, .5, 2, reference_window_ms=window, attack_ms=attack)
        assert np.isfinite(g).all() and 0 <= g.min() <= g.max() <= 1 and np.all(g[:22050] == 1)
        changed_residual, changed_music = residual.copy(), music.copy()
        changed_residual[split:] *= .001
        changed_music[split:] *= 2
        changed, _ = research(changed_residual, changed_music, mask, .5, 2, reference_window_ms=window, attack_ms=attack)
        assert np.array_equal(g[:split + 1], changed[:split + 1])
        assert np.all(g[154350:] >= .99)
        checks.append(f'w{window}/a{attack}: finite bounds, no pre-warning gain, strict future independence and actual synthetic release')
    for r, m in [(np.zeros_like(residual), music), (residual, np.zeros_like(music))]:
        g, _ = research(r, m, mask, .5, 2)
        assert np.isfinite(g).all() and g.min() >= 0 and g.max() <= 1
        checks.append('silent residual/music finite bounded result')
    for window, attack in [(0, 150), (250, 0), (float('nan'), 50), (100, float('inf'))]:
        try:
            research(residual, music, mask, .5, 2, reference_window_ms=window, attack_ms=attack)
        except ValueError:
            checks.append('invalid research parameter refused')
        else:
            raise AssertionError('Invalid setting accepted')
    output = Path(sys.argv[1])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(dict(passed=True, checks=checks, synthetic_pressure_fixtures=True, real_recordings_or_AI=False, production_DSP_changed=False, new_inference_calls=0, physical_audio_opened=False, microphone_opened=False), stream, indent=2)
    print(f'{len(checks)} research-copy equivalence/causality/bounds checks passed')


if __name__ == '__main__':
    main()
