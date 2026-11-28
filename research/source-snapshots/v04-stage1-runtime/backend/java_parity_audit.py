"""Actual Java PCM decoder and binary IPC vs direct official forward on identical samples."""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,json,subprocess,time
from pathlib import Path
import numpy as np,soundfile as sf,torch
from model import ROOT,Extractor
from quality_audit import official_forward,save,write_csv,digest
def run(source,out,java):
    if out.exists():raise FileExistsError('Preserve prior Java parity result')
    out.mkdir(parents=True);torch.set_num_interop_threads(1);models={t:Extractor(t,1,416) for t in ('siren','car_horn')};rows=[]
    hashes={p:digest(ROOT/p) for p in ('backend/model.py','backend/worker.py','java/src/lab/Backend.java','java/src/lab/AudioEngine.java','java/src/lab/FileParity.java','build/SemanticSirenLab.jar')}
    cases=[('japan_kyoto','siren'),('car_horn1','car_horn'),('horn_short_534926','car_horn')]
    for ident,target in cases:
        original=source/ident/'original_reference.wav'
        for frames in (416,832,1664):
            folder=out/f'{ident}-{frames}';started=time.perf_counter()
            cmd=[str(java),'-Xmx256m','-Dlab.root='+str(ROOT),'-jar',str(ROOT/'build/SemanticSirenLab.jar'),'--file-parity',str(original.resolve()),str(folder.resolve()),str(frames),target]
            completed=subprocess.run(cmd,cwd=ROOT,capture_output=True,timeout=90)
            (out/f'{ident}-{frames}.log').write_bytes(completed.stdout+completed.stderr)
            if completed.returncode:raise RuntimeError('Java parity probe failed: '+ident)
            decoded=sf.read(folder/'java-decoded.wav',dtype='float32',always_2d=True)[0];java_y=sf.read(folder/'java-output.wav',dtype='float32',always_2d=True)[0]
            original_x=sf.read(original,dtype='float32',always_2d=True)[0];base=models[target].fork(target,frames);adapted=base.audio(decoded)
            padded=np.pad(decoded,((0,(-len(decoded))%frames),(0,0)));official=official_forward(base,padded)[:len(decoded)]
            delta=np.abs(java_y-official);difference=np.abs(java_y-adapted)
            sf.write(folder/'official-matched-endpoint.wav',official,44100,subtype='FLOAT')
            rows.append(dict(source=ident,target=target,block_frames=frames,frames=len(decoded),java_vs_adapter_max_abs_error=float(difference.max()),java_vs_official_matched_endpoint_max_abs_error=float(delta.max()),
                             pcm_decode_max_abs_error=float(np.abs(decoded-original_x).max()),pcm_dtype='signed PCM16 converted by Java AudioSystem; decoded values retained',
                             passed=bool(delta.max()<1e-4 and difference.max()<1e-4),elapsed_seconds=time.perf_counter()-started,physical_audio_opened=False))
            print('Java PCM/IPC:',ident,frames,rows[-1]['passed'],flush=True);write_csv(out/'java-parity.csv',rows)
    save(out/'summary.json',dict(complete=True,all_passed=all(r['passed'] for r in rows),cases=len(rows),max_java_adapter_error=max(r['java_vs_adapter_max_abs_error'] for r in rows),max_java_official_error=max(r['java_vs_official_matched_endpoint_max_abs_error'] for r in rows),source_sha256=hashes,source_unchanged=all(digest(ROOT/p)==v for p,v in hashes.items()),physical_audio_opened=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--java',type=Path,required=True);a=p.parse_args();run(a.source,a.output,a.java)
