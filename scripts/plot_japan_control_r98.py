"""Publication layout from immutable R98 CSV; original numeric records unchanged."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT / 'research/data/japan-r98'
    target = folder / 'cross-source-final.png'
    if target.exists():
        raise FileExistsError('Preserve reviewed publication figure')
    with (folder / 'cross-source.csv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    sources = [('japan_kyoto', 'Kyoto168621 (R95)', '#5c589d'),
               ('japan_chiba', 'Chiba613280 (new)', '#137f91'),
               ('japan_kyoto2', 'Kyoto70052 (new)', '#ba651a')]
    for source, name, color in sources:
        selected = sorted([r for r in rows if r['source_id'] == source and r['controller'] == 'adaptive' and float(r['ceiling']) == .5 and float(r['restore_seconds']) == 2], key=lambda r: float(r['margin_db']))
        if len(selected) != 3:
            raise ValueError('Exactly three declared margin points required')
        x = [float(r['margin_db']) for r in selected]
        for axis, key, factor, marker in zip(axes, ['P95_gap_db', 'max_gap_db', 'warning_music_energy_ratio'], [1, 1, 100], ['o', 's', 'o']):
            axis.plot(x, [factor * float(r[key]) for r in selected], marker=marker, color=color, label=f"{name}; {selected[0]['eligible_bins']} bins")
    for axis in axes:
        axis.grid(alpha=.25)
    for axis in axes[:2]:
        axis.axhline(0, ls='--', color='gray')
    axes[0].set_ylabel('P95 gap (simulated dB)')
    axes[1].set_ylabel('Maximum gap (simulated dB)')
    axes[2].set_ylabel('Warning music energy (%)')
    axes[2].set_xlabel('Margin (dB); ceiling = 0.5; upward ramp = 2 s. All warnings reach file EOF.')
    axes[2].set_xticks([0, 3, 6])
    axes[0].legend(loc='upper right', fontsize=8)
    fig.suptitle('Three author-described Japanese field previews; 36 settings are dependent\nGap = music - ANC residual. Same within-source bins; no event-label or ear-SPL claim', fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, .94), h_pad=2)
    fig.savefig(target, dpi=170)
    plt.close(fig)


if __name__ == '__main__':
    main()
