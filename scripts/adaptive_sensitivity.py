"""R94 predeclared within-source controller sensitivity, no inference or audio devices."""
import argparse,importlib.util,itertools,json,time,hashlib,csv
from pathlib import Path
import numpy as np
import psutil

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('hearing',ROOT/'backend/hearing_simulation.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,allow_nan=False,indent=2)+'\n',encoding='utf-8')
def main():
    p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('environment',type=Path);p.add_argument('music',type=Path);p.add_argument('output',type=Path);p.add_argument('--protocol',type=Path,default=ROOT/'research/protocols/adaptive-r94.json');a=p.parse_args();protocol=read(a.protocol);identity=protocol['primary_source'];base=a.baseline
    if a.output.exists():raise FileExistsError('Preserve existing experiment; choose a new output')
    for path,key in [(a.environment,'environment_sha256'),(a.music,'music_sha256'),(base/'scores.csv','score_csv_sha256')]:
        if h.sha(path)!=identity[key]:raise ValueError('Protocol source identity mismatch: '+key)
    meta=read(base/'render.json');report=read(base/'hearing.json');timeline=read(base/'hearing-timeline.json');profile=ROOT/'config/xm6-isolation.json'
    if h.sha(profile)!=report['profile_sha256']:raise ValueError('ANC profile identity mismatch')
    mask=np.fromfile(base/'warning-active.u8',dtype='u1');n=identity['frames'];assert len(mask)==n==meta['environment_frames']==meta['output_frames'] and h.sha(base/'warning-active.u8')==meta['warning_active_sha256']
    intervals=h.warning_intervals(mask);assert intervals==timeline['warning_intervals'];env=h.pressure(h.stereo(a.environment),75);raw_music=h.stereo(a.music);music=h.pressure(raw_music[np.arange(n)%len(raw_music)],65);kernel,_=h.filter_design(read(profile),'anc_on_gain_db');residual=h.apply(env,kernel)
    proc=psutil.Process();cpu0=sum(proc.cpu_times()[:2]);started=time.perf_counter();anchor,control=h.adaptive_music_gain(residual,music,mask,.5,2,3,20,.005);anchor_elapsed=time.perf_counter()-started;anchor_cpu=sum(proc.cpu_times()[:2])-cpu0
    saved=np.fromfile(base/'music-gain-applied.f32le',dtype='<f4');assert np.array_equal(anchor,saved),'Default gain fails exact baseline reproduction gate'
    residual_spl=h.finite(h.db(h.powers(residual),h.P0**2));anchor_music=h.finite(h.db(h.powers(music*anchor[:,None]),h.P0**2));assert anchor_music==timeline['modes'][4]['music']['spl'] and residual_spl==timeline['modes'][4]['residual']['spl'],'Default component bins differ from D92'
    eligible=[i for i in range(len(residual_spl)) if any(i*h.STEP>=s+17640 and (i+1)*h.STEP<=e for s,e in intervals) and (i+1)*h.STEP<=n]
    if protocol['id']=='adaptive-r94' and len(eligible)!=37:raise ValueError('Frozen R94 eligibility changed')
    if not eligible:raise ValueError('No eligible warning bins; do not invent controller metrics')
    a.output.mkdir(parents=True);write(a.output/'protocol.json',protocol);write(a.output/'baseline-gate.json',dict(passed=True,applied_gain_bit_identical=True,all_component_SPL_bins_identical=True,eligible_bins=len(eligible),controller_wall_seconds=anchor_elapsed,controller_process_cpu_seconds=anchor_cpu,new_inference_calls=0))
    warning=mask.astype(bool);music_power=np.mean(np.square(music,dtype=np.float64),axis=1);original_warning_energy=float(music_power[warning].sum());rows=[];details=[];grid=protocol['grid'];deadline=time.monotonic()+300;first=intervals[0][0]
    for margin,ceiling,restore in itertools.product(grid['margin_db'],grid['maximum_warning_target_gain'],grid['restore_seconds']):
        if time.monotonic()>deadline:raise TimeoutError('R94 five-minute budget reached; partial cases preserved')
        case=f'm{margin}-g{ceiling:g}-r{restore}';is_anchor=(margin,ceiling,restore)==(3,.5,2)
        t0=time.perf_counter();c0=sum(proc.cpu_times()[:2]);gain=anchor if is_anchor else h.adaptive_music_gain(residual,music,mask,ceiling,restore,margin,20,.005)[0];elapsed=time.perf_counter()-t0;cpu=sum(proc.cpu_times()[:2])-c0
        assert len(gain)==n and np.isfinite(gain).all() and gain.min()>=0 and gain.max()<=1 and np.all(gain[:first]==1)
        music_spl=h.finite(h.db(h.powers(music*gain[:,None]),h.P0**2));gap=np.array([x-y for x,y in zip(music_spl,residual_spl)]);selected=gap[eligible];delta=np.diff(gain)
        row=dict(case=case,margin_db=margin,ceiling=ceiling,restore_seconds=restore,eligible_bins=len(eligible),median_gap_db=float(np.median(selected)),P95_gap_db=float(np.percentile(selected,95)),max_gap_db=float(selected.max()),bins_at_or_below_residual=int(np.sum(selected<=0)),bins_at_least_3db_below=int(np.sum(selected<=-3)),warning_music_energy_ratio=float(np.sum(music_power[warning]*np.square(gain[warning],dtype=np.float64))/original_warning_energy),gain_total_variation=float(np.abs(delta).sum(dtype=np.float64)),largest_sample_gain_change=float(np.abs(delta).max()),gain_min=float(gain.min()),gain_max=float(gain.max()),gain_sha256=hashlib.sha256(gain.tobytes()).hexdigest(),controller_wall_seconds=anchor_elapsed if is_anchor else elapsed,controller_process_cpu_seconds=anchor_cpu if is_anchor else cpu,baseline_controller_reused=is_anchor,process_rss_after_case=proc.memory_info().rss)
        write(a.output/(case+'.json'),row);rows.append(row)
        for i,g in enumerate(gap):details.append([case,timeline['time_seconds'][i],music_spl[i],residual_spl[i],float(g),i in eligible,float(np.mean(gain[i*h.STEP:(i+1)*h.STEP]))])
        write(a.output/'progress.json',dict(completed_conditions=len(rows),total_conditions=12,new_inference_calls=0))
    with (a.output/'summary.csv').open('w',encoding='utf-8',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (a.output/'all-bins.csv').open('w',encoding='utf-8',newline='') as f:w=csv.writer(f);w.writerow(['case','time_s','music_simulated_db_SPL','residual_simulated_db_SPL','music_minus_residual_db','eligible_D92_bin','mean_gain']);w.writerows(details)
    result=dict(complete=True,conditions=len(rows),source_description=protocol.get('source_description','one artificial mixture'),source_recordings=protocol.get('source_recordings',0),artificial_environment_mixtures=protocol.get('artificial_environment_mixtures',1),new_inference_calls=0,baseline_gate='Exact gain and all component SPL bins match the identity-gated saved reference',eligibility=f'Same{len(eligible)}complete250ms warning bins >=400ms after onset; full timeline retained separately',physical_microphone_opened=False,physical_audio_opened=False,human_listening=False,scope='Exploratory digital controller sensitivity, not accuracy or measured ear acoustics; CPU scope controller only, offline static FIR residual preprocessing excluded',results=rows)
    write(a.output/'summary.json',result);print(json.dumps(dict(complete=True,conditions=len(rows),baseline_bit_identical=True,new_inference_calls=0)))
if __name__=='__main__':main()
