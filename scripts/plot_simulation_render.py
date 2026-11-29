"""Plot existing measured scores and PCM projections. No inference, microphone or playback."""
import argparse,csv,json
from pathlib import Path
import numpy as np,soundfile as sf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args();root=Path(__file__).resolve().parents[1];folder=a.directory
    meta=json.loads((folder/'render.json').read_text());rows=list(csv.DictReader((folder/'scores.csv').open()));x,rate=sf.read(folder/'prepared-music.wav',always_2d=True);y,_=sf.read(folder/'processed-result.wav',always_2d=True);gains=[]
    for start in range(0,min(len(y),44100*22),8820):
        end=min(start+8820,len(y));xx=x[start:end];yy=y[start:end];cue=any(start<s+10584 and end>s for s in meta['cue_frames']);den=np.sum(xx*xx);g=np.sum(xx*yy)/den/meta['master_attenuation'] if den>1e-10 and not cue else float('nan');gains.append(((start+end)/2/rate,g,cue))
    data=root/'research/data/simulation-v060';data.mkdir(parents=True,exist_ok=True)
    with (data/'observed-music-gain.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['center_seconds','observed_relative_projection','cue_overlap_excluded']);w.writerows(gains)
    t=np.array([int(r['decision_frame'])/rate for r in rows]);fig,ax=plt.subplots(3,1,figsize=(10,8),layout='constrained')
    ax[0].plot(t,[float(r['siren_score']) for r in rows],label='Siren 390');ax[0].plot(t,[float(r['horn_score']) for r in rows],label='Car Horn 302');ax[0].axhline(.35,ls='--',color='gray',label='Threshold .35');ax[0].set(ylabel='Raw sigmoid score',title='Actual YAMNet / Japanese Kyoto preview / no verified event labels');ax[0].legend()
    ax[1].plot([r[0] for r in gains],[r[1] for r in gains],marker='.',label='Observed PCM projection / constant attenuation');ax[1].axhline(.5,ls='--',color='gray');ax[1].set(ylabel='Relative music gain',ylim=(.45,1.05));ax[1].legend()
    for panel in ax[:2]:
        for frame in meta['cue_frames']:panel.axvspan(frame/rate,(frame+10584)/rate,color='orange',alpha=.2)
        panel.set(xlabel='Synthetic output timeline (s)',xlim=(0,22));panel.grid(alpha=.2)
    ax[2].plot(t,[float(r['model_ms']) for r in rows],marker='.');ax[2].set(xlabel='Decision timeline (s)',ylabel='Model inference (ms)',title='32 offline calls; excludes startup, GUI, device and acoustics');ax[2].grid(alpha=.2)
    figures=root/'research/figures';figures.mkdir(exist_ok=True);fig.savefig(figures/'simulation-v060-actual.png',dpi=150);plt.close(fig);print('Saved actual-score / observed PCM / model timing figure; zero new inference')
if __name__=='__main__':main()
