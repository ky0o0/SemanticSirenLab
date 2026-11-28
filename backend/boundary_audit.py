"""Follow-up to failed raw whole-clip parity. Preserve primary failures unchanged.

Controls equal input endpoint conventions explicitly; do not change main quality scores.
"""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,csv,json,time
from pathlib import Path
import numpy as np,soundfile as sf,torch
from model import ROOT,Extractor
from quality_audit import official_forward,save,write_csv,digest
def run(source,out):
    if out.exists():raise FileExistsError('Preserve old boundary audit')
    out.mkdir(parents=True);torch.set_num_interop_threads(1);models={t:Extractor(t,1,416) for t in ('siren','car_horn')};rows=[]
    entries=json.loads((source/'sources.json').read_text(encoding='utf-8'))
    for row in entries:
        ident,target=row['id'],row['target'];folder=source/ident
        if not (folder/'app_stream.wav').exists():continue
        x=sf.read(folder/'original_reference.wav',dtype='float32',always_2d=True)[0];direct=sf.read(folder/'official_forward.wav',dtype='float32',always_2d=True)[0];old=sf.read(folder/'app_stream.wav',dtype='float32',always_2d=True)[0]
        delta=np.max(np.abs(direct-old),axis=1);bad=np.flatnonzero(delta>1e-4)
        for frames in (416,832,1664):
            base=models[target].fork(target,frames);y=base.audio(x)
            # This is a NEW comparison with explicit identical endpoint input, not the original forward.
            padded=np.pad(x,((0,(-len(x))%frames),(0,0)))
            explicit=official_forward(base,padded)[:len(x)];error=np.abs(y-explicit)
            rows.append(dict(source=ident,target=target,block_frames=frames,original_frames=len(x),explicit_end_padding_frames=len(padded)-len(x),
                             original_max_abs_error=float(delta.max()),original_bad_frames=len(bad),original_first_bad_frame=int(bad[0]) if len(bad) else None,original_last_bad_frame=int(bad[-1]) if len(bad) else None,
                             original_interior_excluding_last32_max_abs_error=float(delta[:-32].max()) if len(x)>32 else None,
                             matched_endpoint_max_abs_error=float(error.max()),matched_endpoint_rms_error=float(np.sqrt(np.mean(error.astype(np.float64)**2))),matched_endpoint_passed=bool(error.max()<1e-4),
                             primary_failure_unchanged=True,description='Explicit extra zero tail supplied equally to official forward and streaming; no crop/change of original reported scores'))
        print('Boundary controlled:',ident,flush=True)
    write_csv(out/'boundary.csv',rows);save(out/'summary.json',dict(complete=True,cases=len(rows),all_matched_endpoint_passed=all(x['matched_endpoint_passed'] for x in rows),max_matched_error=max(x['matched_endpoint_max_abs_error'] for x in rows),max_interior_error=max(x['original_interior_excluding_last32_max_abs_error'] or 0 for x in rows),primary_raw_failures_preserved=True,physical_audio_opened=False,official_weights_modified=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
