"""Independent official-model oracle and a bounded phase/short-event survey.
Uses licensed existing recordings only. No accuracy/semantic response claims.
"""
from pathlib import Path
import argparse,csv,hashlib,json,math,sys,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'backend'))
from yamnet_backend import Yamnet
from preprocessing import classifier_range
import numpy as np,soundfile as sf
from scipy.signal import resample_poly
def read(path):
    x,rate=sf.read(ROOT/path,dtype='float32',always_2d=True);g=math.gcd(rate,44100)
    return resample_poly(x.mean(axis=1),44100//g,rate//g).astype(np.float32)
def score(model,x):
    window=resample_poly(x,160,441).astype(np.float32)[:15600];window,gain=classifier_range(window)
    return model.scores(window),gain
def write(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig')as f:w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input-dir',type=Path,default=ROOT/'experiments/window-phase-v051');args=parser.parse_args()
    out=args.input_dir.resolve()
    if not out.is_relative_to((ROOT/'experiments').resolve()):raise ValueError('Keep research output inside this project experiments directory')
    report=out/'summary.json'
    if report.exists():raise FileExistsError('Completed phase study preserved; do not repeat it')
    sources=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))['clips']+json.loads((ROOT/'samples/quality-v04/manifest.json').read_text(encoding='utf-8'))['clips'];byid={x['id']:x for x in sources}
    selected=['esc_siren','car_horn1','japan_kyoto','horn_short_534926']
    provenance=[]
    for key in selected:
        c=byid[key];digest=hashlib.sha256((ROOT/c['file']).read_bytes()).hexdigest()
        if digest!=c['sha256']:raise RuntimeError('Known recording changed')
        provenance.append({k:c.get(k)for k in ('id','file','sha256','source_group','source_url','license','license_url')})
    model=Yamnet();oracle=[];tolerance=1e-6
    for label,key in [('siren','esc_siren'),('horn','car_horn1')]:
        x=read(byid[key]['file'])
        for version in ('stage1','current'):
            rows=list(csv.DictReader((out/f'{version}-{label}.csv').open(encoding='utf-8-sig')))
            for index,row in enumerate(rows):
                end=int(row['input_end_frame']);actual,gain=score(model,x[end-42998:end]);delta=max(abs(float(row['siren_score'])-float(actual[390])),abs(float(row['horn_score'])-float(actual[302])))
                if delta>tolerance:raise AssertionError('Java / official oracle differs: '+str(delta))
                expected=42998+index*21168+(220 if version=='stage1' else 0)
                if end!=expected:raise AssertionError('Unexpected actual endpoint')
                oracle.append(dict(source=key,version=version,window=index,end_frame=end,official_siren=float(actual[390]),java_siren=float(row['siren_score']),official_horn=float(actual[302]),java_horn=float(row['horn_score']),max_abs_error=delta,resample_gain=gain))
    cases=[];all_windows=[]
    for key in ('japan_kyoto','car_horn1','horn_short_534926'):
        original=read(byid[key]['file'])[:5*44100];target_index=390 if key=='japan_kyoto' else 302
        for position_ms in (0,40,80,160,240,400):
            insertion=2*44100+round(position_ms*44.1);x=np.zeros(insertion+len(original)+2*44100,np.float32);x[insertion:insertion+len(original)]=original;peak=float(np.abs(x).max());common=min(1,.98/max(peak,1e-12));x*=common
            for version,shift in [('current',0),('stage1',220)]:
                values=[];first1=None;first2=None;hits=0;case=len(cases)
                for start in range(shift,len(x)-42998+1,21168):
                    scores,gain=score(model,x[start:start+42998]);value=float(scores[target_index]);end=start+42998;values.append(value);hits=hits+1 if value>=.35 else 0
                    if hits>=1 and first1 is None:first1=(end-insertion)/44100
                    if hits>=2 and first2 is None:first2=(end-insertion)/44100
                    all_windows.append(dict(case=case,source=key,version=version,source_insert_frame=insertion,end_frame=end,siren_score=float(scores[390]),horn_score=float(scores[302]),target_score=value,common_gain=common,resample_gain=gain))
                cases.append(dict(case=case,source=key,source_position_offset_ms=position_ms,version=version,grid_shift_frames=shift,windows=len(values),target_max_score=max(values),above_035_windows=sum(v>=.35 for v in values),first_1_consecutive_crossing_since_source_insert_s=first1,first_2_consecutive_crossing_since_source_insert_s=first2))
    write(out/'official-oracle.csv',oracle);write(out/'phase-cases.csv',cases);write(out/'phase-windows.csv',all_windows)
    (out/'sources.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    snapshot=ROOT/'research/source-snapshots/v05-detection-stage1/java/src/lab/WarningBackend.java'
    result=dict(passed=True,oracle_pairs=len(oracle),oracle_max_abs_error=max(r['max_abs_error']for r in oracle),predeclared_tolerance=tolerance,old_first_end_frame=43218,new_first_end_frame=42998,nominal_grid_phase_difference_ms=220/44.1,phase_cases=len(cases),phase_windows=len(all_windows),independent_source_recordings=len(selected),artificial_sequence_sources=3,threshold_unchanged=.35,confirmation_defaults_unchanged=2,semantic_accuracy=None,response_latency=None,limitation='Source insertion is constructed timing, not human-verified semantic onset. Counts/crossings are NOT accuracy, miss rates or acoustic response.',stage1_backend_source_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),current_backend_source_sha256=hashlib.sha256((ROOT/'java/src/lab/WarningBackend.java').read_bytes()).hexdigest(),window_buffer_sha256=hashlib.sha256((ROOT/'java/src/lab/WarningWindowBuffer.java').read_bytes()).hexdigest(),model_worker_sha256=hashlib.sha256((ROOT/'backend/detection_worker.py').read_bytes()).hexdigest(),physical_mic_opened=False,physical_output_opened=False)
    report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
if __name__=='__main__':main()
