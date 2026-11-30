"""Independent R100 research copy of production adaptive_music_gain.

Only trailing-window and attack-time are parameterized. Production DSP, defaults
and models are not modified; exact baseline reproduction is a mandatory gate.
This controls hypothetical pressure arrays, never an audio device or session.
"""
import math
import numpy as np
RATE=44100
P0=20e-6

def adaptive_music_gain(residual,music,active,maximum,restore_seconds,margin_db=3.,floor_db_spl=20.,minimum=.005,*,reference_window_ms=250,attack_ms=150):
    """Causal trailing-RMS controller for hypothetical pressure signals, never device volume.

    Each 20ms decision uses samples strictly before that decision. Mask edges also
    create decision points, so attenuation cannot precede the actual AI warning.
    A finite linear ramp follows each changed target; recovery uses the saved time.
    """
    if residual.shape!=music.shape or residual.ndim!=2 or len(active)!=len(music):raise ValueError('Adaptive inputs must share exact frames/channels')
    if not (np.isfinite(residual).all() and np.isfinite(music).all() and np.isin(active,[0,1]).all()):raise ValueError('Nonfinite adaptive input/mask')
    if not all(math.isfinite(v) for v in [maximum,restore_seconds,margin_db,floor_db_spl,minimum]):raise ValueError('Invalid adaptive setting')
    if not (0<=maximum<=1 and .1<=restore_seconds<=15 and 0<=margin_db<=12 and 0<=floor_db_spl<=60 and 0<=minimum<=.1):raise ValueError('Adaptive setting outside supported domain')
    if not (math.isfinite(reference_window_ms) and math.isfinite(attack_ms) and 20<=reference_window_ms<=1000 and 1<=attack_ms<=500):raise ValueError('Invalid research-only window/attack')
    n=len(music);minimum=min(minimum,maximum)
    def cumulative(x):return np.concatenate(([0.],np.cumsum(np.mean(np.square(x,dtype=np.float64),axis=1))))
    rp,mp=cumulative(residual),cumulative(music)
    hop=882;window=round(RATE*reference_window_ms/1000);edges=np.flatnonzero(active[1:]!=active[:-1])+1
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
            start_value=current;ramp_start=int(start);ramp_frames=max(1,round((attack_ms/1000 if desired<current else restore_seconds)*RATE));target=desired
        phase=np.clip((start+offsets[:end-start]-ramp_start)/ramp_frames,0,1)
        gains[start:end]=start_value+(target-start_value)*phase
    np.clip(gains,0,1,out=gains)
    if not np.isfinite(gains).all():raise ValueError('Adaptive gain must remain finite')
    return gains,dict(mode='adaptive',margin_db=margin_db,residual_floor_simulated_db_spl=floor_db_spl,
        minimum_gain=minimum,maximum_warning_target_gain=maximum,reference_window_frames=window,control_hop_frames=hop,
        reference='Trailing per-channel mean-square pressure, strictly before current decision; not measured ear SPL',
        attack_seconds=attack_ms/1000,restore_seconds=restore_seconds,floor_control_steps=floor_steps,silent_music_control_steps=silent_music_steps,
        limitation='Ramps and rapidly changing residuals can temporarily exceed the target. Near silence the bounded minimum may exceed residual; never divide by silence or amplify.')
