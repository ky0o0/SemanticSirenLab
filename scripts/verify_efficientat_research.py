"""Independent saved-data checks; no models or hardware are loaded."""
import collections
import csv
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def read(path): return json.loads(path.read_text(encoding='utf-8'))
def table(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))


def main():
    out=ROOT/'research/data/efficientat-e113'
    baseline={(r['source_id'],int(r['input_end_frame'])):r for r in table(ROOT/'research/data/new-source-float-v053/windows.csv') if int(r['artificial_zero_frames'])==0}
    public=table(out/'windows.csv')
    sources=read(ROOT/'research/data/new-source-float-v053/sources.json')
    assert len(public)==2850 and len(baseline)==675 and len(sources)==75
    assert len({s['source_group'] for s in sources})==65
    counts=collections.Counter((r['model'],r['condition']) for r in public)
    for model in ['mn04_as','mn10_as']:
        assert counts[model,'native32']==counts[model,'band16']==675 and counts[model,'whole5s']==75
    matched=0
    for r in public:
        if r['condition']!='whole5s':
            b=baseline[r['source_id'],int(r['input_end_frame'])]
            assert r['shared_yamnet_pcm_sha256']==b['input_pcm_sha256']
            assert float(r['keras_siren_score'])==float(b['keras_siren_score'])
            assert float(r['keras_car_horn_score'])==float(b['keras_horn_score'])
            matched+=1
        else:
            assert r['keras_siren_score']==r['keras_car_horn_score']==''
    public_index={(r['model'],r['condition'],r['source_id'],int(r['input_end_frame'])):r for r in public}
    assert len(public_index)==2850
    all_class_crossings=collections.Counter()
    for model in ['mn04_as','mn10_as']:
        for source in sources:
            cp=read(ROOT/'.runtime/efficientat/study-e113'/model/(source['id']+'.json'))
            assert len(cp['rows'])==19 and cp['source_sha256']==source['sha256']
            for r in cp['rows']:
                values=r['full_scores']
                assert len(values)==527 and all(0<=v<=1 for v in values)
                assert values[396]==r['siren_score'] and values[308]==r['car_horn_score']
                saved=public_index[model,r['condition'],r['source_id'],r['input_end_frame']]
                assert float(saved['siren_score'])==values[396] and float(saved['car_horn_score'])==values[308]
                if all(v>=.2 for v in values):all_class_crossings[model,r['condition']]+=1
    errors=[]
    for model in ['mn04_as','mn10_as']:
        probe=read(ROOT/'research/data/efficientat-duration-e114'/(model+'.json'))
        assert len(probe['results'])==16 and probe['official_weights_identical']
        assert len({r['source_group'] for r in probe['results']})==2
        errors.extend(r['official_full527_max_difference'] for r in probe['results'])
    assert max(errors)==0
    # Refuse source modifications before trying to instantiate a model. This
    # negative test changes only an in-memory function, never saved provenance.
    spec=importlib.util.spec_from_file_location('study',ROOT/'scripts/efficientat_study.py')
    study=importlib.util.module_from_spec(spec);spec.loader.exec_module(study)
    real=study.fingerprints()
    study.fingerprints=lambda:dict(real,**{'scripts/efficientat_study.py':'0'*64})
    refused=False
    try: study.run('mn04_as')
    except ValueError as e:refused='fingerprints changed' in str(e)
    assert refused
    result=dict(passed=True,public_rows=2850,matched_saved_original_rows=matched,
        original_natural_contexts=675,full527_vectors_verified=2850,official_equivalence_controls=32,
        official_full527_max_difference=max(errors),source_mutation_refused=True,
        all527_at_or_above_020={m+' / '+c:n for (m,c),n in all_class_crossings.items()},
        physical_audio_opened=False,verification_model_inferences=0,
        scope='Independent saved vectors/CSV and control-data validation; not human semantic labels or device acceptance')
    destination=ROOT/'research/verification/efficientat-e113/accepted.json'
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
