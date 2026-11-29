"""Controller mathematics only; no model, microphone, playback or accuracy claims."""
import argparse
import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('hearing',ROOT/'backend/hearing_simulation.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();checks=[]
    rate=h.RATE;n=6*rate;t=np.arange(n)/rate
    def tone(hz,level):return np.repeat((np.sin(2*np.pi*hz*t)*np.sqrt(2)*h.P0*10**(level/20))[:,None],2,axis=1).astype(np.float32)
    music=tone(1000,65);residual=tone(2000,45);active=np.zeros(n,dtype=np.uint8);active[rate:3*rate]=1
    gain,report=h.adaptive_music_gain(residual,music,active,.5,2)
    assert np.isfinite(gain).all() and gain.min()>=0 and gain.max()<=1 and np.all(gain[:rate]==1)
    checks.append('bounded finite gains; no attenuation before actual warning')
    section=slice(2*rate,3*rate);difference=20*np.log10(h.rms(music[section]*gain[section,None])/h.rms(residual[section]))
    assert -3.08<difference<-2.92
    checks.append('settled constant reference: music is3dB below residual within0.08dB')
    assert gain[3*rate]<.08 and abs(float(gain[5*rate])-1)<1e-6 and np.max(np.abs(np.diff(gain)))<1/(.15*rate)+1e-6
    checks.append('warning end restores smoothly over saved2seconds; no gain jump')
    quiet,_=h.adaptive_music_gain(np.zeros_like(residual),music,active,.5,2)
    assert np.isfinite(quiet).all() and abs(float(quiet[2*rate])-.005)<1e-7
    silent_music,_=h.adaptive_music_gain(residual,np.zeros_like(music),active,.5,2)
    assert np.isfinite(silent_music).all() and abs(float(silent_music[2*rate])-.005)<1e-7
    checks.append('silent residual and silent music use bounded minimum; no zero division or amplification')
    no_warning,_=h.adaptive_music_gain(residual,music,np.zeros_like(active),.5,2)
    assert np.all(no_warning==1)
    checks.append('no warning leaves all music gain exactly1')
    zero,_=h.adaptive_music_gain(residual,music,active,0,2)
    assert zero[2*rate]==0 and np.isfinite(zero).all()
    checks.append('zero maximum duck ratio is supported without invalid minimum or NaN')
    future=residual.copy();future[2*rate:]*=100
    causal,_=h.adaptive_music_gain(future,music,active,.5,2)
    assert np.array_equal(causal[:2*rate],gain[:2*rate])
    checks.append('future residual changes cannot affect earlier gain decisions')
    loud,_=h.adaptive_music_gain(residual*100,music,active,.5,2)
    assert abs(float(loud[2*rate])-.5)<1e-7
    checks.append('loud residual cannot exceed configured warning gain ceiling')
    assert h.warning_intervals(active)==[[rate,3*rate]]
    assert h.warning_intervals(np.ones(5,dtype=np.uint8))==[[0,5]]
    assert h.warning_intervals(np.zeros(5,dtype=np.uint8))==[]
    checks.append('actual active-mask edges, including EOF, are preserved exactly')
    for setting in [dict(margin_db=float('nan')),dict(minimum=-1),dict(floor_db_spl=90),dict(restore_seconds=0)]:
        args=dict(maximum=.5,restore_seconds=2);args.update(setting)
        try:h.adaptive_music_gain(residual,music,active,**args);raise AssertionError('Invalid setting accepted')
        except ValueError:pass
    checks.append('invalid adaptive settings rejected')
    result=dict(passed=True,checks=checks,settled_music_minus_residual_db=float(difference),controller=report,new_inference_calls=0,physical_audio_opened=False,physical_microphone_opened=False,scope='Synthetic pressure/controller mathematics, not detection accuracy or measured ear acoustics')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,groups=len(checks),settled_music_minus_residual_db=float(difference))))

if __name__=='__main__':main()
