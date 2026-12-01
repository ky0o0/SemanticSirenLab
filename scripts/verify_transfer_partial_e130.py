"""Independent verification of partial acquired originals and respectful deferral."""
import csv,hashlib,json,sys,time
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1]


def main():
    destination=ROOT/'research/verification/us8k-transfer-data-e130/partial-27.json'
    if destination.exists():raise FileExistsError('Retain historical partial verification')
    def read(p):return json.loads(p.read_text(encoding='utf-8'))
    protocol=read(ROOT/'research/protocols/us8k-transfer-data-e130-r1.json')
    expected={r['slice_file_name']:r for r in protocol['selection_rows']}
    ids=set();total=0;files=sorted((ROOT/'.runtime/us8k-e130/train').glob('*.wav'))
    assert len(files)==27
    with (ROOT/'.runtime/us8k-e127/retained-metadata.csv').open(encoding='utf-8',newline='') as f:
        retained={r['slice_file_name']:r for r in csv.DictReader(f)}
    for path in files:
        row=expected[path.name];assert row['role']=='train' and 1<=int(row['fold'])<=6
        assert {k:v for k,v in row.items() if k not in ('role','expected_original_md5')}==retained[path.name]
        assert row['fsID'] not in ids;ids.add(row['fsID']);raw=path.read_bytes();total+=len(raw)
        assert hashlib.md5(raw).hexdigest()==row['expected_original_md5']
        wave,rate=sf.read(path,dtype='float32',always_2d=True)
        assert len(wave)>0 and rate>0 and np.isfinite(wave).all()
    assert not list((ROOT/'.runtime/us8k-e130/test').glob('*.wav'))
    assert not list((ROOT/'.runtime/us8k-e130/validation').glob('*.wav'))
    state=ROOT/'.runtime/us8k-e130/http-state.json';before=state.read_bytes();s=read(state)
    assert time.time()<s['server_not_before_epoch']
    sys.path.insert(0,str(ROOT/'scripts'));import us8k_transfer_data_e130 as study
    with patch('urllib.request.urlopen',side_effect=AssertionError('Unexpected request during cooldown')) as network:
        study.acquire('train')
    assert network.call_count==0 and state.read_bytes()==before
    latest=max((ROOT/'research/data/us8k-transfer-data-e130').glob('train-attempt-*.json'),key=lambda p:p.name)
    deferred=read(latest)
    assert deferred['invocation_requests']==0 and deferred['observed'][-1]['status']=='deferred'
    assert sum(r['status']=='verified_existing' for r in deferred['observed'])==27
    destination.parent.mkdir(parents=True,exist_ok=True)
    result=dict(passed=True,independently_full_decoded_originals=27,source_ids=27,bytes=total,
        original_md5_and_retained_metadata_verified=True,training_dataset_complete=False,
        validation_audio_accessed=False,test_audio_accessed=False,cooldown_not_before_epoch=s['server_not_before_epoch'],
        forbidden_network_resume_passed=True,reused_verified_existing_assets=27,zero_requests_during_cooldown=True,
        pacing_state_unchanged=True,models_run=0,training_performed=False,physical_audio_opened=False)
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
