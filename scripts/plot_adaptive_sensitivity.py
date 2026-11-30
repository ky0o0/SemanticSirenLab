"""Plot saved R94 numeric results only; no inference or audio."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();target=a.directory/'sensitivity.png'
    if target.exists():raise FileExistsError('Preserve previously published figure')
    data=json.loads((a.directory/'summary.json').read_text());rows=data['results'];x=np.arange(len(rows));fig,axes=plt.subplots(2,1,figsize=(12,7),sharex=True)
    axes[0].plot(x,[r['P95_gap_db'] for r in rows],'o-',label='P95 music minus residual');axes[0].plot(x,[r['max_gap_db'] for r in rows],'s-',label='Maximum music minus residual');axes[0].axhline(0,color='gray',ls='--');axes[0].set_ylabel('Simulated level difference (dB)');axes[0].legend();axes[0].grid(alpha=.2)
    axes[1].bar(x,[100*r['warning_music_energy_ratio'] for r in rows],color=[{0:'#bb7b18',3:'#167fa8',6:'#298855'}[r['margin_db']] for r in rows]);axes[1].set_ylabel('Warning music energy retained (%)');axes[1].set_xticks(x,[r['case'] for r in rows],rotation=40,ha='right');axes[1].grid(axis='y',alpha=.2)
    axes[1].set_xlabel('m = target margin dB; g = warning gain ceiling; r = restoration seconds')
    source=data.get('source_description','one artificial mixture');bins=rows[0]['eligible_bins']
    fig.suptitle(f'{len(rows)} controller settings, {source}, same saved AI decisions\nSame{bins} eligible bins; conditions are not independent recordings or detection accuracy')
    fig.tight_layout();fig.savefig(target,dpi=160);plt.close(fig)
if __name__=='__main__':main()
