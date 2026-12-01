"""Independent offline reconstruction and full saved-score verification; no AI."""
import csv,hashlib,importlib.util,json,math,sys,types
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parents[1]


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def table(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    destination=ROOT/'research/verification/us8k-phase-e129/accepted.json'
    if destination.exists():raise FileExistsError('Retain independent verification')
    local=ROOT/'.runtime/us8k-e129';out=ROOT/'research/data/us8k-phase-e129';p=read(ROOT/'research/protocols/us8k-phase-e129.json')
    rows=table(out/'windows.csv');behavior=table(out/'behavior.csv');summary=read(out/'summary.json')
    assert len(rows)==1440 and len(behavior)==384 and len(p['sources'])==16
    end_frames=[15600+i*7680 for i in range(15)];g=np.float32(p['fixed_common_gain']);checked=0;calls={}
    originals={s['filename']:s for s in p['sources']}
    assert len({s['source_id'] for s in originals.values()})==16 and all(1<=int(s['original_fold'])<=8 for s in originals.values())
    for name,source in originals.items():
        wav=ROOT/'.runtime/us8k-e128-r1/audio'/name;assert sha(wav)==source['sha256']
        native,rate=sf.read(wav,dtype='float32',always_2d=True);d=math.gcd(rate,16000)
        base=resample_poly(native.mean(axis=1,dtype=np.float32),16000//d,rate//d).astype(np.float32)
        blocks=[]
        for phase in (0,2560,5120):
            stream=np.zeros(128000,np.float32);start=32000+phase;stream[start:start+len(base)]=base
            blocks.extend(stream[e-15600:e].copy() for e in end_frames)
        unity16=np.stack(blocks);expected={'short16':unity16*g,'short32':resample_poly(unity16,2,1,axis=1).astype(np.float32)*g}
        input_file=local/'inputs'/(name+'.npz');assert sha(input_file)==p['inputs'][name]['archive_sha256']
        with np.load(input_file,allow_pickle=False) as archive:
            for key,array in expected.items():
                assert np.array_equal(array,archive[key])
                assert [hashlib.sha256(v.tobytes()).hexdigest() for v in array]==p['inputs'][name]['pcm_hashes'][key]
                checked+=len(array)
        for model,key,classes,indices in [('yamnet','short16',521,(390,302)),('mn04','short32',527,(396,308))]:
            with np.load(local/model/(name+'.npz'),allow_pickle=False) as cp:
                assert str(cp['protocol_sha256'])==summary['protocol_sha256'] and str(cp['source_sha256'])==source['sha256']
                full=cp['scores'];saved=json.loads(str(cp['rows_json']))
            assert full.shape==(45,classes) and np.isfinite(full).all() and np.all((full>=0)&(full<=1))
            public=[r for r in rows if r['filename']==name and r['model']==model]
            assert len(public)==45
            for i,r in enumerate(saved):
                ref=public[i];signal=expected[key][i];digest=hashlib.sha256(signal.tobytes()).hexdigest()
                assert digest==ref['input_sha256']==r['input_sha256']
                assert float(ref['siren_score'])==float(full[i,indices[0]])==r['siren_score']
                assert float(ref['car_horn_score'])==float(full[i,indices[1]])==r['car_horn_score']
                start=(32000+(0,2560,5120)[i//15])/16000;end=start+len(base)/16000;last=end_frames[i%15]/16000
                silent=last<=start or last-.975>=end
                assert r['entire_context_synthetic_silence']==silent==(ref['entire_context_synthetic_silence']=='True')
                if silent:assert not np.any(signal)
                with np.load(local/model/'cache'/(digest+'.npz'),allow_pickle=False) as cache:
                    assert np.array_equal(cache['scores'],full[i])
    for r in behavior:
        part=[x for x in rows if x['model']==r['model'] and x['filename']==r['filename'] and x['phase_seconds']==r['phase_seconds']]
        overlapping=[x for x in part if x['entire_context_synthetic_silence']=='False'];silent=[x for x in part if x['entire_context_synthetic_silence']=='True']
        crossing=[x for x in overlapping if float(x[r['target']+'_score'])>=float(r['threshold'])]
        assert len(crossing)==int(r['clip_overlap_windows_ge_threshold'])
        assert sum(float(x[r['target']+'_score'])>=float(r['threshold']) for x in silent)==int(r['synthetic_silence_windows_ge_threshold'])
        assert max(float(x[r['target']+'_score']) for x in overlapping)==float(r['clip_maximum_score'])
        first=min(float(x['input_end_seconds'])-float(x['clip_start_seconds']) for x in crossing) if crossing else None
        assert (r['first_overlap_crossing_clip_relative_seconds']=='')==(first is None)
        if first is not None:assert abs(float(r['first_overlap_crossing_clip_relative_seconds'])-first)<1e-12
    for model in ('yamnet','mn04'):
        unique={r['input_sha256']:r for r in rows if r['model']==model};ms=np.array([float(r['model_frontend_ms']) for r in unique.values()])
        assert len(unique)==summary['timing'][model]['unique_inputs']
        for field,value in [('mean_ms',ms.mean()),('p50_ms',np.median(ms)),('p95_ms',np.percentile(ms,95)),('p99_ms',np.percentile(ms,99)),('max_ms',ms.max())]:
            assert abs(float(value)-summary['timing'][model][field])<1e-12
        calls[model]=len(unique)
    # Completed-source recovery must not import/construct either neural model.
    sys.path.insert(0,str(ROOT/'scripts'))
    spec=importlib.util.spec_from_file_location('phase_e129',ROOT/'scripts/study_us8k_phase_e129.py');study=importlib.util.module_from_spec(spec);spec.loader.exec_module(study)
    def forbidden(*args,**kwargs):raise AssertionError('Completed experiment constructed model')
    with patch.dict(sys.modules,{'yamnet_backend':types.SimpleNamespace(Yamnet=forbidden),'efficientat_study':types.SimpleNamespace(Efficient=forbidden)}):
        study.run('yamnet');study.run('mn04')
    actual=study.fingerprints()
    with patch.object(study,'fingerprints',return_value=dict(actual,tampered='rejected')):
        try:study.run('yamnet')
        except ValueError:pass
        else:raise AssertionError('Changed provenance accepted')
    destination.parent.mkdir(parents=True,exist_ok=True)
    result=dict(passed=True,exact_native_sources_checked=16,canonical_context_arrays_reconstructed=checked,
        full_score_vectors_checked=1440,behavior_rows_independently_recomputed=384,unique_model_inputs=calls,
        forbidden_constructor_resume_passed=True,changed_fingerprint_rejected=True,
        models_run=0,physical_audio_opened=False,independent_actual_event_annotation=False)
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
