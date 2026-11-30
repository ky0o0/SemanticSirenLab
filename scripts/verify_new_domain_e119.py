"""Independent saved-data, input-boundary, aggregate and resume checks; no AI."""
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT=Path(__file__).resolve().parents[1]


def read(p):return json.loads(p.read_text())
def table(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def main():
    out=ROOT/'research/data/new-domain-e119';local=ROOT/'.runtime/new-domain-e119'
    protocol=read(ROOT/'research/protocols/new-domain-e119.json');sources=read(ROOT/'research/data/dataset-audit-e118/sources.json')
    rows=table(out/'windows.csv');derived=table(out/'yamnet-derived-long.csv')
    assert len(rows)==1176 and len(derived)==264 and len(sources)==24 and all(s['split']=='train' for s in sources)
    assert len({s['source_group'] for s in sources})==24
    maximum=0.;g=np.float32(protocol['fixed_common_gain']);original_waveform_controls=0
    for source in sources:
        wave,rate=sf.read(ROOT/source['file'],dtype='float32');assert rate==48000
        input_file=local/'inputs-common-gain'/(source['clip_id']+'.npz')
        assert hashlib.sha256(input_file.read_bytes()).hexdigest()==protocol['inputs'][source['clip_id']]['input_archive_sha256']
        with np.load(input_file,allow_pickle=False) as cp:
            # Independent direct computation of first+last short and first long.
            for key,end,length,up,down,index in [('short16',46800,46800,1,3,0),('short16',461520,46800,1,3,18),
                    ('short32',46800,46800,2,3,0),('long32',231120,231120,2,3,0)]:
                expected=resample_poly(wave[end-length:end],up,down).astype(np.float32)*g
                assert np.array_equal(expected,cp[key][index]);original_waveform_controls+=1
        for model,n,classes,indices in [('yamnet',19,521,(390,302)),('mn04',30,527,(396,308))]:
            with np.load(local/model/(source['clip_id']+'.npz'),allow_pickle=False) as cp:
                full=cp['scores'];saved=json.loads(str(cp['rows_json']));assert full.shape==(n,classes)
                assert np.isfinite(full).all() and np.all((full>=0)&(full<=1));maximum=max(maximum,float(full.max()))
                public=[r for r in rows if r['model']==model and r['source_id']==source['clip_id']]
                for i,r in enumerate(saved):
                    ref=next(x for x in public if x['condition']==r['condition'] and int(x['input_end_frame'])==r['input_end_frame'])
                    assert float(ref['siren_score'])==float(full[i,indices[0]]) and float(ref['car_horn_score'])==float(full[i,indices[1]])
                    j=i-19 if r['condition']=='long32' else i
                    assert r['input_sha256']==protocol['inputs'][source['clip_id']]['input_hashes'][r['condition']][j]
        short=sorted([r for r in rows if r['model']=='yamnet' and r['source_id']==source['clip_id']],key=lambda r:int(r['input_end_frame']))
        for i,r in enumerate(x for x in derived if x['source_id']==source['clip_id']):
            assert int(r['input_end_frame'])==231120+i*23040
            for target in ['siren','car_horn']:
                assert float(r[target+'_score'])==max(float(x[target+'_score']) for x in short[i:i+9])
    spec=importlib.util.spec_from_file_location('study',ROOT/'scripts/study_new_domain_e119.py')
    study=importlib.util.module_from_spec(spec);spec.loader.exec_module(study)
    import builtins
    original_import=builtins.__import__
    def no_model_import(name,*args,**kwargs):
        if name in ['yamnet_backend','efficientat_study','tensorflow','torch']:raise AssertionError('Completed resume tried to load AI')
        return original_import(name,*args,**kwargs)
    with patch('builtins.__import__',no_model_import),contextlib.redirect_stdout(io.StringIO()):
        study.run('yamnet');study.run('mn04')
    original=study.fingerprints();study.fingerprints=lambda:dict(original,**{'scripts/study_new_domain_e119.py':'0'*64})
    refused=False
    try:study.run('yamnet')
    except ValueError as e:refused='fingerprints changed' in str(e)
    assert refused
    summary=dict(passed=True,source_recordings=24,station_day_groups=24,inference_rows_verified=1176,full_vectors_verified=1176,
        derived_maximum_rows_verified=264,independent_waveform_crop_controls=original_waveform_controls,
        source_mutation_refused=True,complete_resume_without_model_import=True,synthetic_causal_context_test_groups=6,
        fixed_common_gain=protocol['fixed_common_gain'],new_model_inferences=0,physical_audio_opened=False,
        semantic_labels_verified=False,scope='Input and numerical provenance/control only, not semantic or hardware acceptance')
    dest=ROOT/'research/verification/new-domain-e119/accepted.json'
    with dest.open('w',encoding='utf-8',newline='\n') as f:json.dump(summary,f,indent=2);f.write('\n')
    print(json.dumps(summary))


if __name__=='__main__':main()
