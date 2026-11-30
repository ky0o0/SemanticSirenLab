"""Publish an immutable paired comparison of cached actual AI controls; no inference/audio devices."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
import soundfile as sf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    p=argparse.ArgumentParser();p.add_argument('fixed',type=Path);p.add_argument('adaptive',type=Path);p.add_argument('output',type=Path);p.add_argument('--source-caption',default='Same 45-second artificial mixture timeline (s)');p.add_argument('--source-kind',choices=['artificial mixture','field preview'],default='artificial mixture');a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve previously published evidence; choose a new output directory')
    reports={};timelines={};rows=[];metrics={};checks=[]
    for mode,folder in [('fixed',a.fixed),('adaptive',a.adaptive)]:
        r=read(folder/'hearing.json');t=read(folder/'hearing-timeline.json');m=read(folder/'render.json');n=r['frames'];common=r['common_pcm_per_pa'];reports[mode]=r;timelines[mode]=t
        assert r['complete'] and r['music_control']['mode']==mode and n==m['environment_frames']
        assert sha(folder/'music-gain-applied.f32le')==r['applied_music_gain_sha256']
        assert sha(folder/'hearing-timeline.json')==r['timeline_sha256']
        gain=np.fromfile(folder/'music-gain-applied.f32le',dtype='<f4');mask=np.fromfile(folder/'warning-active.u8',dtype='u1')
        assert len(gain)==len(mask)==n and np.isfinite(gain).all() and gain.min()>=0 and gain.max()<=1
        for i,name in enumerate(r['files']):
            x,rate=sf.read(folder/name,always_2d=True);assert rate==44100 and x.shape==(n,2) and np.max(np.abs(x))<=.901
            assert sha(folder/name)==r['summary'][i]['sha256']
            for start in range(0,n,11025):
                index=start//11025;power=np.mean(x[start:start+11025]**2);reported=t['modes'][i]['final']['dbfs'][index]
                assert (reported is None and power==0) or (power>0 and abs(10*np.log10(power)-reported)<2e-4)
        gaps=[];eligible=[]
        for i,time in enumerate(t['time_seconds']):
            start=i*11025;end=min(n,start+11025)
            selected=any(start>=s+17640 and end<=e for s,e in t['warning_intervals']) and end-start==11025
            music=t['modes'][4]['music']['spl'][i];residual=t['modes'][4]['residual']['spl'][i];gap=None if music is None or residual is None else music-residual
            rows.append([mode,time,music,residual,gap,selected,t['gain_mean'][i]])
            if selected and gap is not None:gaps.append(gap);eligible.append(i)
        metrics[mode]=dict(eligible_bins=len(gaps),music_minus_residual_median_db=float(np.median(gaps)),music_minus_residual_P95_db=float(np.percentile(gaps,95)),music_minus_residual_max_db=float(max(gaps)),bins_music_not_above_residual=sum(v<=0 for v in gaps),bins_at_least_3db_below=sum(v<=-3 for v in gaps),minimum_gain=float(gain.min()),maximum_gain=float(gain.max()))
        checks.append(mode+': all five actual WAVs match saved hashes, frame counts, peak bounds and every final dBFS chart bin; finite bounded applied gain')
    for key in ['environment_sha256','music_sha256','frames','profile_sha256']:
        assert reports['fixed'][key]==reports['adaptive'][key]
    assert sha(a.fixed/'scores.csv')==sha(a.adaptive/'scores.csv')
    assert (a.fixed/'warning-active.u8').read_bytes()==(a.adaptive/'warning-active.u8').read_bytes()
    assert reports['adaptive']['common_pcm_per_pa']<=reports['fixed']['common_pcm_per_pa']+1e-12
    checks.append('paired source/music/profile/scores/active-state identity; adaptive never raises common master reference')
    a.output.mkdir(parents=True)
    with (a.output/'comparison.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['mode','time_s','music_simulated_db_SPL','residual_simulated_db_SPL','music_minus_residual_db','eligible_full_warning_bin_after_400ms','mean_gain']);w.writerows(rows)
    fig,axes=plt.subplots(2,1,figsize=(11,6),sharex=True)
    for mode,color in [('fixed','#d98e04'),('adaptive','#087f87')]:
        t=timelines[mode];axes[0].plot(t['time_seconds'],np.array(t['modes'][4]['music']['spl'])-np.array(t['modes'][4]['residual']['spl']),label=mode,color=color);axes[1].plot(t['time_seconds'],t['gain_mean'],label=mode,color=color)
    for axis in axes:
        for s,e in timelines['adaptive']['warning_intervals']:axis.axvspan(s/44100,e/44100,color='#b64040',alpha=.12)
        axis.grid(alpha=.2);axis.legend(loc='upper right')
    axes[0].axhline(0,color='gray',ls='--');axes[0].axhline(-3,color='gray',ls=':');axes[0].set_ylabel('Music - ANC residual (simulated dB)');axes[1].set_ylabel('Applied mean linear gain');axes[1].set_xlabel(a.source_caption);fig.suptitle('Same saved real AI decisions; digital controller comparison, not detection accuracy')
    fig.tight_layout();fig.savefig(a.output/'comparison.png',dpi=160);plt.close(fig)
    result=dict(passed=True,checks=checks,new_inference_calls=0,actual_saved_windows=reports['adaptive']['actual_AI_windows'],metrics=metrics,eligibility='Complete 250ms bins fully within actual warning intervals, at least400ms after onset; fixed before comparison, not a detection metric',source_csv_sha256=sha(a.adaptive/'scores.csv'),fixed_report_sha256=sha(a.fixed/'hearing.json'),adaptive_report_sha256=sha(a.adaptive/'hearing.json'),scope=f'Uncalibrated simulated pressure components; one {a.source_kind}, conditions are not independent recordings; no reviewed labels or listening tests')
    (a.output/'publication.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
if __name__=='__main__':main()
