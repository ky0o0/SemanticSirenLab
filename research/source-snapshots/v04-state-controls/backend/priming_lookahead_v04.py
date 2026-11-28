"""Preserve failed zero-only primer equivalence; test the missing future 32 samples.

Official convolution consumes 32-sample lookahead in the final prefix block. A zero-only
primer does not contain those event samples, so it is a different history at the boundary.
"""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,json,time
from pathlib import Path
import numpy as np,soundfile as sf,torch
from model import ROOT,RATE,Extractor
from quality_audit import save,write_csv,digest,rms
from priming_audit import score,continued
from validate import read_audio
from experiment import canonical

def aware(model,x,blocks):
    model.reset();frames=model.block_frames;z=np.zeros((frames+64,2),np.float32)
    for index in range(blocks):
        if index==blocks-1:z[-32:]=np.pad(x[:32],((0,max(0,32-len(x))),(0,0)))
        model.step(z)
    p=np.pad(x,((32,(-len(x))%frames+32),(0,0)));result=np.empty_like(x)
    for start in range(0,len(x),frames):y=model.step(p[start:start+frames+64]);valid=min(frames,len(x)-start);result[start:start+valid]=y[:valid]
    return result
def run(prior,source,out):
    if out.exists():raise FileExistsError('Prior lookahead control preserved')
    design=json.loads((prior/'design.json').read_text(encoding='utf-8'));out.mkdir(parents=True);torch.set_num_interop_threads(1)
    blocks=design['prefix_frames']//design['block_frames'];models={t:Extractor(t,1,design['block_frames']) for t in ('siren','car_horn')};rows=[];start=time.monotonic()
    hashes={p:digest(ROOT/p) for p in ('backend/model.py','backend/priming_audit.py','backend/priming_lookahead_v04.py')}
    save(out/'research-policy.json',dict(public_export_allowed=True,reason='Verified public samples and explicitly generated controls only'))
    save(out/'design.json',dict(prefix_frames=design['prefix_frames'],change='Last prefix window includes the actual first 32 future event samples; no weight/network changes',primary_original_zero_primer_failures_preserved=True,source_sha256=hashes))
    for ident,target in design['sources']:
        if time.monotonic()-start>900:raise TimeoutError('Lookahead control processing bound')
        x=sf.read(source/ident/'original_reference.wav',dtype='float32',always_2d=True)[0];expected=sf.read(prior/ident/'official_forward_same_history.wav',dtype='float32',always_2d=True)[0]
        y=aware(models[target],x,blocks);error=float(np.abs(y-expected).max());folder=out/ident;folder.mkdir();sf.write(folder/'lookahead-aware.wav',y,RATE,subtype='FLOAT')
        rows.append(dict(source=ident,target=target,max_abs_error_vs_official_same_history=error,passed=error<1e-4,**score(y,x)));write_csv(out/'lookahead.csv',rows);print('Lookahead-aware:',ident,error,flush=True)
    rng=np.random.default_rng(20261128);white=rng.normal(0,.05,(RATE*3,2)).astype(np.float32)
    rain,_=read_audio(ROOT/'samples/esc50-rain.wav');rain=canonical(rain)[:RATE*3];negatives=[]
    for ident,x,scope in [('gaussian_control',white,'generated non-vehicle waveform; no target source inserted; not a field negative'),('rain_catalogue',rain,'source catalogue rain; absence of distant siren/horn not independently human verified')]:
        for target,model in models.items():
            for mode,y in [('cold',model.audio(x)),('lookahead_aware_primed',aware(model,x,blocks))]:
                negatives.append(dict(source=ident,target=target,mode=mode,scope=scope,input_rms=rms(x),output_rms=rms(y),output_input_rms_db=float(20*np.log10(rms(y)/rms(x))) if rms(y)>0 else None,output_peak=float(np.abs(y).max()),semantic_false_positive_rate=None,human_target_audibility_verified=False))
    write_csv(out/'background-energy.csv',negatives)
    save(out/'summary.json',dict(complete=True,cases=len(rows),all_passed=all(x['passed'] for x in rows),max_abs_error=max(x['max_abs_error_vs_official_same_history'] for x in rows),background_cases=len(negatives),source_sha256=hashes,source_unchanged=all(digest(ROOT/p)==v for p,v in hashes.items()),elapsed_seconds=time.monotonic()-start,physical_audio_opened=False,default_changed=False,original_primer_failures_preserved=True))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--previous',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.previous,a.source,a.output)
