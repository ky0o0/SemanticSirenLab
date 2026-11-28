"""Preregistered prefix/level controls: no AGC optimization or listening claims.

A fixed event interval and whole-scene energy are reported separately. Prefixes are
digital silence, not new real recordings or measured microphone warmup.
"""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,json,time
from pathlib import Path
import numpy as np,soundfile as sf,torch
from model import ROOT,RATE,Extractor
from quality_audit import save,write_csv,digest,rms
from quality_metrics import si_sdr,snr
def run(source,out,max_seconds):
    if out.exists():raise FileExistsError('Preserve old context experiment')
    out.mkdir(parents=True);torch.set_num_interop_threads(1)
    definitions=[('japan_kyoto','siren'),('japan_kyoto2','siren'),('car_horn1','car_horn'),('esc_car_horn_f2_2','car_horn'),('horn_short_534926','car_horn'),('procedural_car_horn','car_horn')]
    prefixes=[0,.25,1,2];gains=[.25,1,2];models={t:Extractor(t,1,832) for t in ('siren','car_horn')};rows=[];start=time.monotonic()
    frozen={p:digest(ROOT/p) for p in ('backend/model.py','backend/context_audit.py','backend/quality_metrics.py')}
    save(out/'design.json',dict(sources=definitions,prefix_seconds=prefixes,input_gain=gains,post_silence_seconds=1,event_interval='fixed entire source reference, evaluated separately from padding',source_sha256=frozen,physical_audio_opened=False))
    save(out/'research-policy.json',dict(public_export_allowed=True,reason='Verified public samples and explicit generated controls; no private audio'))
    for ident,target in definitions:
        reference=sf.read(source/ident/'original_reference.wav',dtype='float32',always_2d=True)[0]
        for prefix in prefixes:
            for requested_gain in gains:
                if time.monotonic()-start>max_seconds:raise TimeoutError('Context audit processing bound')
                actual_gain=min(requested_gain,.8/max(float(np.abs(reference).max()),1e-12));event=(reference*actual_gain).astype(np.float32);before=round(prefix*RATE)
                scene=np.pad(event,((before,RATE),(0,0)))
                tick=time.perf_counter();y=models[target].audio(scene);elapsed=time.perf_counter()-tick;event_out=y[before:before+len(event)]
                e=event.astype(np.float64).reshape(-1);o=event_out.astype(np.float64).reshape(-1);projection=float(o@e/max(e@e,1e-20))
                row=dict(source=ident,target=target,synthetic_control=ident.startswith('procedural'),reference_scope='known waveform' if ident.startswith('procedural') else 'recording component; not certified clean target',
                         prefix_seconds=prefix,requested_gain=requested_gain,actual_gain=actual_gain,event_seconds=len(event)/RATE,whole_scene_seconds=len(scene)/RATE,
                         event_si_sdr_db=si_sdr(event_out,event),event_snr_db=snr(event_out,event),event_projection_gain_db=float(20*np.log10(abs(projection))) if abs(projection)>1e-20 else None,
                         event_output_rms_gain_db=float(20*np.log10(rms(event_out)/rms(event))) if rms(event_out)>1e-20 else None,
                         outside_event_output_energy=float(np.sum(y[:before].astype(np.float64)**2)+np.sum(y[before+len(event):].astype(np.float64)**2)),compute_rtf=elapsed/(len(scene)/RATE),elapsed_seconds=elapsed)
                rows.append(row);write_csv(out/'context.csv',rows)
                if requested_gain==1 and prefix in (0,2):
                    folder=out/(ident+f'-prefix{prefix:g}');folder.mkdir();sf.write(folder/'input.wav',scene,RATE,subtype='FLOAT');sf.write(folder/'output.wav',y,RATE,subtype='FLOAT');save(folder/'metrics.json',row)
        save(out/'status.json',dict(complete=False,completed_rows=len(rows),last_source=ident,physical_audio_opened=False));print('Context controls:',ident,len(rows),flush=True)
    save(out/'summary.json',dict(complete=True,rows=len(rows),source_sha256=frozen,source_unchanged=all(digest(ROOT/p)==v for p,v in frozen.items()),elapsed_seconds=time.monotonic()-start,physical_audio_opened=False,human_listening_performed=False))
    save(out/'status.json',dict(complete=True,completed_rows=len(rows)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--max-seconds',type=int,default=1200);a=p.parse_args();run(a.source,a.output,a.max_seconds)
