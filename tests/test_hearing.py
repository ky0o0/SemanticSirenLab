"""Independent numerical and actual-output checks; no device access or AI repetition."""
import argparse, importlib.util, json, math
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('hearing',ROOT/'backend/hearing_simulation.py')
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)

def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--environment',type=Path,default=ROOT/'.runtime/n80-fixture/environment.wav');a=p.parse_args();checks=[]
    t=np.arange(88200)/44100.;s=np.sin(2*np.pi*1000*t);other=np.sin(2*np.pi*2000*t)
    measure=lambda x:20*np.log10(h.rms(x))
    assert abs(measure(2*s)-measure(s)-6.020599913)<1e-8
    assert abs(measure(s+other)-measure(s)-3.0102999566)<1e-8
    assert abs(measure(s*.5)-measure(s)+6.020599913)<1e-8
    checks.append('coherent +6.0206dB, orthogonal +3.0103dB, half linear gain -6.0206dB')
    assert h.db(np.array([0]))[0]==-np.inf and h.finite(np.array([-np.inf]))==[None]
    try:h.pressure(np.zeros((100,2)),75);raise AssertionError('Silent calibration accepted')
    except ValueError:pass
    checks.append('silence remains -infinity; a silent file cannot receive invented RMS pressure')
    freq=np.linspace(0,22050,32769);af=h.firwin2(h.TAPS,freq,h.a_gain(freq),fs=44100,window=('kaiser',8)).astype(np.float32)
    tone=np.repeat(s[:,None],2,axis=1).astype(np.float32);weighted=h.apply(tone,af)
    assert abs(measure(weighted[22050:66150])-measure(tone[22050:66150]))<.02
    checks.append('1kHz A-weighting agrees with unweighted reference within0.02dB, excluding FIR edges')
    folder=a.directory;meta=json.loads((folder/'hearing.json').read_text());base=json.loads((folder/'render.json').read_text());timeline=json.loads((folder/'hearing-timeline.json').read_text());n=meta['frames'];common=meta['common_pcm_per_pa']
    assert meta['complete'] and meta['actual_AI_windows']==base['windows'] and meta['actual_AI_cues']==base['cues']
    assert not meta['physical_output_opened'] and not meta['physical_microphone_opened']
    modes=[]
    for file in meta['files']:
        x,rate=sf.read(folder/file,dtype='float64',always_2d=True)
        assert rate==44100 and x.shape==(n,2) and np.max(np.abs(x))<=.90004
        assert h.sha(folder/file)==next(row['sha256'] for row in meta['summary'] if row['mode']==file.split('-',1)[1].removesuffix('.wav'))
        modes.append(x)
    checks.append('five real WAVs have identical frame count/rate/channels, verified SHA and common peak bound')
    assert h.sha(a.environment)==base['environment_sha256']
    raw,rate=sf.read(a.environment,always_2d=True)
    active=modes[0][:len(raw)]/common
    assert abs(20*np.log10(h.rms(active)/20e-6)-75)<.02
    checks.append('actual exported open-mode active input RMS equals assumed75dB SPL, not a measured ear level')
    offset=20*np.log10(1/(common*20e-6))
    for data,x in zip(timeline['modes'],modes):
        for i in range(0,len(x),11025):
            index=i//11025;pp=np.mean(x[i:i+11025]**2);digital=-np.inf if pp==0 else 10*np.log10(pp);reported=data['final']['dbfs'][index]
            if reported is None:assert pp==0
            else:
                assert abs(reported-digital)<2e-4
                assert abs(data['final']['spl'][index]-reported-offset)<2e-4
    checks.append('every final plotted dBFS bin matches its WAV; all five modes share the same SPL/FS offset')
    gain=np.fromfile(folder/'gain.f32be',dtype='>f4').astype(float);assert len(gain)==n and np.min(gain)==.5 and np.max(gain)==1
    allowed=np.ones(n,dtype=bool)
    cue,rate=sf.read(folder/'selected-cue.wav',always_2d=True)
    for frame in base['cue_frames']:allowed[frame:min(n,frame+len(cue)+2)]=False
    stable=np.flatnonzero(allowed&(gain==.5));assert len(stable)>100
    # Recover the unchanged music from independently rendered ANC+music and ANC files.
    error=np.max(np.abs((modes[4][stable]-modes[2][stable])-.5*(modes[3][stable]-modes[2][stable])))
    assert error<=2/32768
    restored=np.flatnonzero(allowed&(gain==1))
    assert len(restored)>100 and np.max(np.abs(modes[4][restored]-modes[3][restored]))<=1/32768
    checks.append('PCM difference proves50% music during real warnings; in-range restored music equals non-AI music mode')
    if base.get('duration_policy')=='environment-exact-v1':
        assert n==len(raw)==base['environment_frames']
        assert all(0<=frame<n for frame in base['cue_frames'])
        checks.append('all five modes and exact gain envelope end at true environment EOF, no extra music/cue/restore tail')
        music_only=(modes[3]-modes[2])/common
        assert abs(20*np.log10(h.rms(music_only)/20e-6)-meta['levels']['music'])<.02
        checks.append('music reference RMS uses the actual in-range music, not the unused remainder of the source file')
    checks.append('actual Java envelope, cue markers and score evidence used; no new inference or fabricated detections')
    result=dict(passed=True,checks=checks,actual_AI_windows=base['windows'],actual_AI_cues=base['cues'],
        duck_component_max_error_lsb=float(error*32768),SPL_FS_common_offset_db=offset,
        physical_audio_opened=False,new_inference_calls=0,human_listening_performed=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))

if __name__=='__main__':main()
