"""CPU-thread numerical-equivalence gate before changing recommended UI profiles."""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,time
from pathlib import Path
import numpy as np,soundfile as sf,torch
from model import ROOT,ExtractionBank
from quality_audit import save,write_csv,digest
def run(source,out):
    if out.exists():raise FileExistsError('Preserve prior thread-quality comparison')
    out.mkdir(parents=True);torch.set_num_interop_threads(1);base=ExtractionBank('siren',threads=1,block_frames=416).base;cases=[]
    for ident,target in [('japan_kyoto','siren'),('japan_kyoto2','siren'),('car_horn1','car_horn'),('esc_car_horn_f2_2','car_horn'),('horn_short_534926','car_horn')]:
        x=sf.read(source/ident/'original_reference.wav',dtype='float32',always_2d=True)[0];cases.append((ident,target,'joint',x))
    a=cases[0][-1];b=cases[2][-1][:len(a)];mix=a+b;mix=(mix*min(1,.8/max(float(np.abs(mix).max()),1e-12))).astype(np.float32)
    cases.extend([('known_japan_horn_mix','siren,car_horn',strategy,mix) for strategy in ('joint','independent')]);rows=[]
    files={p:digest(ROOT/p) for p in ('backend/model.py','backend/thread_quality_v04.py')}
    for ident,targets,strategy,x in cases:
        for frames in (416,832,1664):
            bank=ExtractionBank(targets,strategy,1,frames,base=base);outputs={}
            for threads in (2,1):
                torch.set_num_threads(threads);start=time.perf_counter();outputs[threads]=bank.base.audio(x) if strategy=='joint' else bank_audio(bank,x)
            error=np.abs(outputs[1]-outputs[2]);rows.append(dict(source=ident,targets=targets,strategy=strategy,block_frames=frames,frames=len(x),input_sha256=__import__('hashlib').sha256(x.tobytes()).hexdigest(),
                        max_abs_error=float(error.max()),rms_error=float(np.sqrt(np.mean(error.astype(np.float64)**2))),passed=bool(error.max()<1e-4),tolerance=1e-4,comparison='One CPU thread vs two; same input, block, targets, state resets and weights'))
        write_csv(out/'thread-quality.csv',rows);print('Thread quality:',ident,strategy,flush=True)
    save(out/'summary.json',dict(complete=True,all_passed=all(r['passed'] for r in rows),cases=len(rows),max_abs_error=max(r['max_abs_error'] for r in rows),source_sha256=files,source_unchanged=all(digest(ROOT/p)==v for p,v in files.items()),physical_audio_opened=False,weights_modified=False))
def bank_audio(bank,x):
    frames=bank.block_frames;n=len(x);padded=np.pad(x,((32,(-n)%frames+32),(0,0)));bank.reset();y=np.empty_like(x)
    for s in range(0,n,frames):out=bank.step(padded[s:s+frames+64]);valid=min(frames,n-s);y[s:s+valid]=out[:valid]
    return y
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
