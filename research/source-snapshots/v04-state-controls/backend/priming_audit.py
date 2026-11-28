"""Hypothesis follow-up: model cold state vs exact official silence history.

No defaults changed. Predeclared 2 s aligned prefix, discovery and holdout sources
separated; reset-after-prefix is a causal state control. No human/FPR claims.
"""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,json,time
from pathlib import Path
import numpy as np,soundfile as sf,torch
from model import ROOT,RATE,Extractor
from quality_audit import official_forward,save,write_csv,digest,rms
from quality_metrics import si_sdr,snr

def continued(model,x,prime_blocks,reset_after=False):
    model.reset();frames=model.block_frames;z=np.zeros((frames+64,2),np.float32)
    for _ in range(prime_blocks):model.step(z)
    if reset_after:model.reset()
    padded=np.pad(x,((32,(-len(x))%frames+32),(0,0)));result=np.empty_like(x)
    for start in range(0,len(x),frames):
        y=model.step(padded[start:start+frames+64]);n=min(frames,len(x)-start);result[start:start+n]=y[:n]
    return result
def score(y,x):
    yy=y.astype(np.float64).reshape(-1);xx=x.astype(np.float64).reshape(-1);gain=float(yy@xx/max(xx@xx,1e-20))
    return dict(event_si_sdr_db=si_sdr(y,x),event_snr_db=snr(y,x),event_rms_gain_db=float(20*np.log10(rms(y)/rms(x))) if rms(y)>1e-20 and rms(x)>1e-20 else None,
                event_projection_gain_db=float(20*np.log10(abs(gain))) if abs(gain)>1e-20 else None,output_rms=rms(y),output_peak=float(np.max(np.abs(y))))
def run(source,out,max_seconds):
    if out.exists():raise FileExistsError('Existing priming experiment preserved')
    out.mkdir(parents=True);frames=832;prime_blocks=round(2*RATE/frames);prefix_frames=prime_blocks*frames;torch.set_num_interop_threads(1)
    discovery={'car_horn1','horn_short_534926'}
    sources=[('japan_kyoto','siren'),('japan_kyoto2','siren'),('car_horn1','car_horn'),('horn_short_534926','car_horn'),('car_horn2','car_horn'),('esc_car_horn_f2_1','car_horn'),('esc_car_horn_f2_2','car_horn'),('esc_car_horn_f5_1','car_horn'),('esc_car_horn_f5_2','car_horn')]
    hashes={p:digest(ROOT/p) for p in ('backend/model.py','backend/priming_audit.py','backend/quality_metrics.py')}
    save(out/'design.json',dict(sources=sources,discovery_sources=sorted(discovery),holdout_policy='Other horns were not used to choose 2 s prefix; source-group independence still requires checking',prefix_frames=prefix_frames,prefix_seconds=prefix_frames/RATE,block_frames=frames,threads=1,source_sha256=hashes,
                               modes=['cold','state_only_silence_history','official_forward_same_history','reset_after_history'],primary_metrics='Fixed complete event interval, no gain compensation or alignment',physical_audio_opened=False))
    save(out/'research-policy.json',dict(public_export_allowed=True,reason='Verified public reference files; mathematical silence control, no microphone or human notes'))
    models={t:Extractor(t,1,frames) for t in ('siren','car_horn')};rows=[];start=time.monotonic()
    for ident,target in sources:
        if time.monotonic()-start>max_seconds:raise TimeoutError('Priming experiment bound')
        x=sf.read(source/ident/'original_reference.wav',dtype='float32',always_2d=True)[0];model=models[target]
        cold=model.audio(x);tick=time.perf_counter();primed=continued(model,x,prime_blocks);warm_wall=time.perf_counter()-tick;reset=continued(model,x,prime_blocks,True)
        joined=np.pad(x,((prefix_frames,(-len(x))%frames),(0,0)));official=official_forward(model,joined)[prefix_frames:prefix_frames+len(x)]
        folder=out/ident;folder.mkdir()
        for mode,y in [('cold',cold),('state_only_silence_history',primed),('official_forward_same_history',official),('reset_after_history',reset)]:
            sf.write(folder/(mode+'.wav'),y,RATE,subtype='FLOAT')
            rows.append(dict(source=ident,target=target,partition='discovery' if ident in discovery else 'unselected_prefix_control',mode=mode,event_seconds=len(x)/RATE,prefix_frames=prefix_frames if mode!='cold' else 0,
                             reference_scope='known recording component, not certified clean natural target',**score(y,x),physical_audio_opened=False))
        sf.write(folder/'reference.wav',x,RATE,subtype='FLOAT')
        control=dict(source=ident,state_vs_official_same_history_max_abs_error=float(np.abs(primed-official).max()),reset_vs_cold_max_abs_error=float(np.abs(reset-cold).max()),
                     control_passed=bool(np.abs(primed-official).max()<1e-4 and np.abs(reset-cold).max()<1e-4),prefix_plus_event_compute_seconds=warm_wall)
        save(folder/'controls.json',control);write_csv(out/'priming.csv',rows);print('Priming control:',ident,control['control_passed'],flush=True)
        save(out/'status.json',dict(complete=False,rows=len(rows),last_source=ident))
    negatives=[]
    for target,model in models.items():
        x=np.zeros((RATE*3,2),np.float32)
        for mode,blocks in [('cold',0),('primed',prime_blocks)]:
            y=continued(model,x,blocks);negatives.append(dict(target=target,mode=mode,input='mathematically exact zero; target absent',output_rms=rms(y),output_peak=float(np.max(np.abs(y))),classification_false_positive_rate=None))
    write_csv(out/'exact-silence.csv',negatives)
    controls=[json.loads(p.read_text(encoding='utf-8')) for p in out.glob('*/controls.json')]
    save(out/'summary.json',dict(complete=True,rows=len(rows),sources=len(sources),all_state_controls_passed=all(x['control_passed'] for x in controls),controls=controls,source_sha256=hashes,source_unchanged=all(digest(ROOT/p)==v for p,v in hashes.items()),elapsed_seconds=time.monotonic()-start,
                               default_profile_changed=False,weights_or_network_changed=False,physical_audio_opened=False,human_listening_performed=False,scope='Model state initialization hypothesis, not verified traffic detection or listening quality'))
    save(out/'status.json',dict(complete=True,rows=len(rows)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--max-seconds',type=int,default=1200);a=p.parse_args();run(a.source,a.output,a.max_seconds)
