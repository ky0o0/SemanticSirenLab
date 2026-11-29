"""Five aligned, uncalibrated digital hearing simulations. No model, device or playback APIs.

Actual AI scores and the exact Java WarningState sample envelope are mandatory inputs.
All virtual pressures use one common Pa-to-PCM scale; nothing controls device volume.
"""
import argparse, csv, hashlib, json, math, time
from pathlib import Path
import numpy as np
import psutil
import soundfile as sf
from scipy.signal import firwin2, freqz, oaconvolve

RATE=44100
P0=20e-6
TAPS=16385
STEP=11025  # 250ms rectangular RMS, NOT IEC Fast time weighting.
MODES=['open','passive','anc','anc_music','anc_music_ai']

def adaptive_music_gain(residual,music,active,maximum,restore_seconds,margin_db=3.,floor_db_spl=20.,minimum=.005):
    """Causal trailing-RMS controller for hypothetical pressure signals, never device volume.

    Each 20ms decision uses samples strictly before that decision. Mask edges also
    create decision points, so attenuation cannot precede the actual AI warning.
    A finite linear ramp follows each changed target; recovery uses the saved time.
    """
    if residual.shape!=music.shape or residual.ndim!=2 or len(active)!=len(music):raise ValueError('Adaptive inputs must share exact frames/channels')
    if not (np.isfinite(residual).all() and np.isfinite(music).all() and np.isin(active,[0,1]).all()):raise ValueError('Nonfinite adaptive input/mask')
    if not all(math.isfinite(v) for v in [maximum,restore_seconds,margin_db,floor_db_spl,minimum]):raise ValueError('Invalid adaptive setting')
    if not (0<=maximum<=1 and .1<=restore_seconds<=15 and 0<=margin_db<=12 and 0<=floor_db_spl<=60 and 0<=minimum<=.1):raise ValueError('Adaptive setting outside supported domain')
    n=len(music);minimum=min(minimum,maximum)
    def cumulative(x):return np.concatenate(([0.],np.cumsum(np.mean(np.square(x,dtype=np.float64),axis=1))))
    rp,mp=cumulative(residual),cumulative(music)
    hop=882;window=11025;edges=np.flatnonzero(active[1:]!=active[:-1])+1
    boundaries=np.unique(np.concatenate((np.arange(0,n+1,hop),edges,[n])))
    gains=np.empty(n,dtype=np.float32);offsets=np.arange(hop,dtype=np.float64)
    target=start_value=1.;ramp_start=0;ramp_frames=1;floor_power=(P0*10**(floor_db_spl/20))**2;floor_steps=0;silent_music_steps=0
    for start,end in zip(boundaries[:-1],boundaries[1:]):
        current=start_value+(target-start_value)*min(1.,(start-ramp_start)/ramp_frames)
        desired=1.
        if active[start]:
            left=max(0,start-window);count=start-left
            residual_power=max(0.,(rp[start]-rp[left])/count) if count else 0.
            music_power=max(0.,(mp[start]-mp[left])/count) if count else 0.
            if residual_power<=floor_power:
                desired=minimum;floor_steps+=1
            elif music_power<=1e-24:
                desired=minimum;silent_music_steps+=1
            else:desired=max(minimum,min(maximum,math.sqrt(residual_power/music_power)*10**(-margin_db/20)))
        changed=abs(desired-target)>max(1e-6,abs(target)*.005)
        if changed:
            start_value=current;ramp_start=int(start);ramp_frames=max(1,round((.150 if desired<current else restore_seconds)*RATE));target=desired
        phase=np.clip((start+offsets[:end-start]-ramp_start)/ramp_frames,0,1)
        gains[start:end]=start_value+(target-start_value)*phase
    np.clip(gains,0,1,out=gains)
    if not np.isfinite(gains).all():raise ValueError('Adaptive gain must remain finite')
    return gains,dict(mode='adaptive',margin_db=margin_db,residual_floor_simulated_db_spl=floor_db_spl,
        minimum_gain=minimum,maximum_warning_target_gain=maximum,reference_window_frames=window,control_hop_frames=hop,
        reference='Trailing per-channel mean-square pressure, strictly before current decision; not measured ear SPL',
        attack_seconds=.150,restore_seconds=restore_seconds,floor_control_steps=floor_steps,silent_music_control_steps=silent_music_steps,
        limitation='Ramps and rapidly changing residuals can temporarily exceed the target. Near silence the bounded minimum may exceed residual; never divide by silence or amplify.')

def warning_intervals(mask):
    edges=np.flatnonzero(np.diff(np.r_[0,mask,0].astype(np.int16)))
    return [[int(a),int(b)] for a,b in zip(edges[::2],edges[1::2])]

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(65536),b''):h.update(b)
    return h.hexdigest()

def rms(x):return float(np.sqrt(np.mean(np.square(x,dtype=np.float64))))

def pressure(x,level):
    if not math.isfinite(level) or not 20<=level<=110:raise ValueError('Simulated reference must be20..110dB SPL; never a hardware volume')
    value=rms(x)
    if value<=1e-12:raise ValueError('A silent source cannot be assigned a nonzero RMS SPL reference')
    return np.asarray(x*(P0*10**(level/20)/value),dtype=np.float32)

def a_gain(f):
    f=np.asarray(f,dtype=float);s=f*f
    def raw(v):
        q=v*v
        return (12194.**2*q*q)/((q+20.6**2)*np.sqrt((q+107.7**2)*(q+737.9**2))*(q+12194.**2))
    return raw(f)/raw(1000.)

def filter_design(profile,key):
    frequencies=np.linspace(0,RATE/2,32769)
    anchors=np.array([p['hz'] for p in profile['points']]);db=np.array([p[key] for p in profile['points']])
    target=np.interp(np.log10(np.maximum(frequencies,anchors[0])),np.log10(anchors),db)
    h=firwin2(TAPS,frequencies,10**(target/20),fs=RATE,window=('kaiser',8))
    _,response=freqz(h,worN=anchors,fs=RATE)
    error=20*np.log10(np.maximum(np.abs(response),1e-15))-db
    return h.astype(np.float32),dict(maximum_anchor_magnitude_error_db=float(np.abs(error).max()),anchor_errors_db=error.tolist())

def apply(x,h):
    # A measured magnitude plot has no phase. Same-length symmetric convolution
    # explicitly removes FIR delay OFFLINE; this is not an implementable live ANC.
    return oaconvolve(x,h[:,None],mode='same',axes=0).astype(np.float32)

def powers(x):
    return np.array([np.mean(np.square(x[i:i+STEP],dtype=np.float64)) for i in range(0,len(x),STEP)])

def db(power,reference=1):
    a=np.asarray(power,dtype=float)
    result=np.full_like(a,-np.inf);np.log10(a/reference,out=result,where=a>0);result[a>0]*=10
    return result

def finite(values):return [None if not np.isfinite(v) else round(float(v),5) for v in values]

def stereo(path):
    x,rate=sf.read(path,dtype='float32',always_2d=True)
    if rate!=RATE or x.shape[1]!=2 or not np.isfinite(x).all():raise ValueError('Prepared 44100Hz stereo finite WAV required')
    return x

def render(directory,environment,music,profile_path,levels,duck_mode='fixed',adaptive_margin_db=3.,adaptive_floor_db_spl=20.,adaptive_minimum=.005):
    started=time.perf_counter();proc=psutil.Process();cpu0=sum(proc.cpu_times()[:2])
    if duck_mode not in ['fixed','adaptive']:raise ValueError('Unknown music ducking mode')
    expected=[f'{i+1:02d}-{name}.wav' for i,name in enumerate(MODES)]+['hearing.json','hearing-timeline.json','hearing-levels.csv','music-gain-applied.f32le']
    if any((directory/name).exists() for name in expected):raise FileExistsError('Preserve previous hearing output; choose a new result directory')
    meta=json.loads((directory/'render.json').read_text(encoding='utf-8'))
    if meta.get('microphone_opened') or meta.get('playback_opened'):raise ValueError('Expected silent recorded-file inference evidence')
    if sha(environment)!=meta['environment_sha256'] or sha(music)!=meta['music_sha256']:raise ValueError('Actual AI input/reference digest mismatch')
    records=list(csv.DictReader((directory/'scores.csv').open(encoding='utf-8')))
    if len(records)!=meta['windows'] or any(int(r['skipped_windows']) for r in records):raise ValueError('Incomplete actual AI score evidence')
    n=meta['output_frames'];gain=np.fromfile(directory/'gain.f32be',dtype='>f4').astype(np.float32)
    if len(gain)!=n or not np.isfinite(gain).all() or np.min(gain)<0 or np.max(gain)>1:raise ValueError('Invalid exact Java music gain envelope')
    profile=json.loads(profile_path.read_text(encoding='utf-8'))
    raw=stereo(environment);track=stereo(music);cue=stereo(directory/'selected-cue.wav')
    if meta.get('duration_policy')=='environment-exact-v1' and (n!=len(raw) or n!=meta['environment_frames']):
        raise ValueError('Environment-exact timeline mismatch')
    if n<len(raw):raise ValueError('Output shorter than actual environment')
    env=np.zeros((n,2),dtype=np.float32);env[:len(raw)]=pressure(raw,levels['environment'])
    track=track[np.arange(n)%len(track)]
    track=pressure(track,levels['music'])
    cue_source=pressure(cue,levels['cue']);cue_signal=np.zeros_like(env)
    # Java's exact cue frames; later cues interrupt an earlier one, as in the mixer.
    for index,at in enumerate(meta['cue_frames']):
        end=min(n,at+len(cue_source),meta['cue_frames'][index+1] if index+1<len(meta['cue_frames']) else n)
        cue_signal[at:end]=cue_source[:end-at]
    hp,ep=filter_design(profile,'passive_gain_db');ha,ea=filter_design(profile,'anc_on_gain_db')
    passive=apply(env,hp);anc=apply(env,ha);fixed_gain=gain;intervals=None
    mask_file=directory/'warning-active.u8';mask=None
    if mask_file.exists():
        mask=np.fromfile(mask_file,dtype=np.uint8)
        if len(mask)!=n or not np.isin(mask,[0,1]).all() or sha(mask_file)!=meta.get('warning_active_sha256'):raise ValueError('Actual Java active-state evidence mismatch')
        intervals=warning_intervals(mask)
        if intervals!=meta.get('warning_intervals'):raise ValueError('Warning interval metadata mismatch')
    control=dict(mode='fixed',ratio=meta['settings']['duck'],restore_seconds=meta['settings']['restore'])
    if duck_mode=='adaptive':
        if mask is None:raise ValueError('Adaptive mode needs actual Java warning-state mask; regenerate controls with current version')
        gain,control=adaptive_music_gain(anc,track,mask,meta['settings']['duck'],meta['settings']['restore'],adaptive_margin_db,adaptive_floor_db_spl,adaptive_minimum)
    gain.astype('<f4').tofile(directory/'music-gain-applied.f32le')
    ducked=track*gain[:,None]
    components=dict(environment=env,passive=passive,anc=anc,music=track,ducked_music=ducked,cue=cue_signal)
    # Include individual components in the common bound, too. No independent normalization.
    peak=max(float(np.max(np.abs(x))) for x in components.values())
    for name in MODES:
        x={'open':lambda:env,'passive':lambda:passive,'anc':lambda:anc,'anc_music':lambda:anc+track,'anc_music_ai':lambda:anc+ducked+cue_signal}[name]()
        peak=max(peak,float(np.max(np.abs(x))))
    # Adaptive attenuation must never cause an automatic master-level increase
    # relative to the fixed reference. Extra headroom is only taken if needed.
    if duck_mode=='adaptive':
        fixed_peak=max(float(np.max(np.abs(x))) for x in (env,passive,anc,track,cue_signal,anc+track,anc+track*fixed_gain[:,None]+cue_signal))
        peak=max(peak,fixed_peak)
        control['fixed_reference_pcm_per_pa']=.90/max(fixed_peak,1e-12)
    common=.90/max(peak,1e-12)
    af=np.linspace(0,RATE/2,32769);ah=firwin2(TAPS,af,a_gain(af),fs=RATE,window=('kaiser',8)).astype(np.float32)
    curves={}
    def series(x):
        pp=powers(x);aa=powers(apply(x,ah))
        return dict(spl=finite(db(pp,P0**2)),dba=finite(db(aa,P0**2)),dbfs=finite(db(pp*common**2)))
    for key,x in components.items():curves[key]=series(x)
    summaries=[];outputs=[];mode_curves=[]
    for index,name in enumerate(MODES):
        x={'open':lambda:env,'passive':lambda:passive,'anc':lambda:anc,'anc_music':lambda:anc+track,'anc_music_ai':lambda:anc+ducked+cue_signal}[name]()
        path=directory/(f'{index+1:02d}-{name}.wav')
        if path.exists():raise FileExistsError('Preserve previous five-mode output')
        sf.write(path,x*common,RATE,subtype='PCM_16')
        actual=stereo(path);assert np.max(np.abs(actual))<.901
        final=series(actual/common) # Final plotted signal comes from the actual exported PCM.
        curves_for_mode=dict(environment=curves['environment'],residual=curves['environment' if index==0 else 'passive' if index==1 else 'anc'],
            music=curves['ducked_music' if index==4 else 'music'] if index>=3 else None,cue=curves['cue'] if index==4 else None,final=final)
        mode_curves.append(curves_for_mode);outputs.append(path.name)
        reconstructed=actual/common
        summaries.append(dict(mode=name,leq_simulated_spl=float(db(np.array([np.mean(np.square(reconstructed,dtype=np.float64))]),P0**2)[0]),
            rms_dbfs=float(db(np.array([np.mean(np.square(actual,dtype=np.float64))]))[0]),peak_dbfs=float(20*np.log10(np.max(np.abs(actual)))) ,sha256=sha(path)))
    count=len(curves['environment']['spl']);times=[min(n,(i*STEP+min(STEP,n-i*STEP)/2))/RATE for i in range(count)]
    timeline=dict(sample_rate=RATE,frames=n,step_frames=STEP,time_seconds=times,modes=mode_curves,
        gain_mean=[float(np.mean(gain[i:i+STEP])) for i in range(0,n,STEP)],cue_frames=meta['cue_frames'],
        fixed_gain_mean=[float(np.mean(fixed_gain[i:i+STEP])) for i in range(0,n,STEP)],warning_intervals=intervals,music_control=control,
        scores=[dict(frame=int(r['decision_frame']),siren=float(r['siren_score']),horn=float(r['horn_score'])) for r in records])
    (directory/'hearing-timeline.json').write_text(json.dumps(timeline,allow_nan=False,separators=(',',':'))+'\n',encoding='utf-8')
    with (directory/'hearing-levels.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['mode','time_s','component','simulated_dB_SPL','simulated_dBA','digital_dBFS'])
        for name,data in zip(MODES,mode_curves):
            for component,values in data.items():
                if values:
                    for i,t in enumerate(times):w.writerow([name,t,component,*[values[k][i] if values[k][i] is not None else '-inf' for k in ['spl','dba','dbfs']]])
    elapsed=time.perf_counter()-started
    report=dict(complete=True,kind='Uncalibrated assumed-pressure digital simulation; not measured ear SPL or adaptive ANC',
        rate=RATE,frames=n,seconds=n/RATE,files=outputs,levels=levels,common_pcm_per_pa=common,common_peak_target=.9,
        duration_policy=meta.get('duration_policy','legacy-whole-music-and-restore-tail'),
        music_control=control,applied_music_gain_sha256=sha(directory/'music-gain-applied.f32le'),
        calibration='Each source full active file RMS assigned assumed SPL; cue single source RMS, not whole-timeline silence. Both channels mean-square. No hardware calibration.',
        sum_method='Synchronous per-channel waveform sum, including cross terms; dB values never directly added',
        chart_method='250ms rectangular block RMS; A-weight static FIR; final values measured from exported PCM, components before final quantization. Not IEC-certified meter or Fast weighting.',
        phase='Unknown measured phase. Static symmetric FIR16385; offline delay compensation, zero extended boundaries; unmeasured endpoints held constant.',
        profile_id=profile['id'],profile_sha256=sha(profile_path),passive_fir_error=ep,anc_fir_error=ea,
        assumed_curve_pixel_error_db=profile['approximate_pixel_read_error_db'],ear_fit_uncertainty='Unknown; pixel/FIR errors are not total physical uncertainty',
        environment_sha256=meta['environment_sha256'],music_sha256=meta['music_sha256'],AI_external_input='Exact prepared pre-ANC environment from Java inference',
        actual_AI_windows=meta['windows'],actual_AI_cues=meta['cues'],timeline_sha256=sha(directory/'hearing-timeline.json'),
        summary=summaries,dsp_process_elapsed_s=elapsed,dsp_process_cpu_one_core_mean_percent=(sum(proc.cpu_times()[:2])-cpu0)/elapsed*100,
        dsp_process_rss_at_completion=proc.memory_info().rss,resource_scope='This DSP process only; AI model timings/CPU in original scores.csv',
        physical_microphone_opened=False,physical_output_opened=False,human_listening_performed=False)
    (directory/'hearing.json').write_text(json.dumps(report,allow_nan=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(complete=True,modes=5,seconds=n/RATE,AI_windows=meta['windows'],AI_cues=meta['cues'],elapsed_s=elapsed)),flush=True)
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('environment',type=Path);p.add_argument('music',type=Path);p.add_argument('profile',type=Path)
    for name,default in [('environment',75),('music',65),('cue',65)]:p.add_argument('--'+name+'-spl',type=float,default=default)
    p.add_argument('--duck-mode',choices=['fixed','adaptive'],default='fixed');p.add_argument('--adaptive-margin-db',type=float,default=3.);p.add_argument('--adaptive-floor-db-spl',type=float,default=20.);p.add_argument('--adaptive-minimum',type=float,default=.005)
    a=p.parse_args();render(a.directory,a.environment,a.music,a.profile,dict(environment=a.environment_spl,music=a.music_spl,cue=a.cue_spl),a.duck_mode,a.adaptive_margin_db,a.adaptive_floor_db_spl,a.adaptive_minimum)

if __name__=='__main__':main()
