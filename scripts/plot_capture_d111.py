"""Plot saved generated-marker counts; no AI/audio or physical echo claim."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

folder = Path(__file__).resolve().parents[1] / 'research/data/capture-d111'
with (folder / 'marker-counts.csv').open(encoding='utf-8', newline='') as stream:
    rows = [r for r in csv.DictReader(stream) if r['stage'] == 'baseline-capture']
fig, ax = plt.subplots(figsize=(9, 4.3), layout='constrained')
labels = [r['scenario'].replace('mono', '').replace('stereo', 'stereo ') for r in rows]
ax.bar(range(len(rows)), [int(r['marker_samples']) for r in rows],
       color=['#3576ad'] * 4 + ['#a66a25'] * 2)
ax.set_xticks(range(len(rows)), labels, rotation=20, ha='right')
ax.set_ylabel('Marker samples\n(42998-frame window)')
ax.set_title('D111 virtual capture: first published window\nGenerated markers, not acoustic echo')
ax.grid(axis='y', alpha=.25)
for suffix in ('.svg', '.png'):
    fig.savefig(folder / ('virtual-marker-counts' + suffix), dpi=150)
