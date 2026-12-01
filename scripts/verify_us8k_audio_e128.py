"""Independent original-file and full offline PCM verification. No inference/device."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT=Path(__file__).resolve().parents[1]


def verify(destination):
    if destination.exists():raise FileExistsError('Retain previous verification')
    def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
    protocol=read('research/protocols/us8k-audio-probe-e128-r1.json')
    attempt=read('research/data/us8k-audio-probe-e128/r1-attempt.json')
    index=read('.runtime/us8k-e126/urbansound8k_index_1.0.json')
    with (ROOT/'.runtime/us8k-e126/UrbanSound8K.csv').open(encoding='utf-8-sig',newline='') as f:
        original={r['slice_file_name']:r for r in csv.DictReader(f)}
    with (ROOT/'.runtime/us8k-e127/retained-metadata.csv').open(encoding='utf-8',newline='') as f:
        retained={r['slice_file_name']:r for r in csv.DictReader(f)}
    observed={r['filename']:r for r in attempt['observed']};assert len(observed)==16
    records=[];sources=set()
    for selected in protocol['selection_rows']:
        name=selected['slice_file_name'];metadata={k:v for k,v in selected.items() if k!='expected_original_md5'}
        assert metadata==original[name]==retained[name]
        assert 1<=int(metadata['fold'])<=8 and metadata['fsID'] not in sources;sources.add(metadata['fsID'])
        path=ROOT/'.runtime/us8k-e128-r1/audio'/name;raw=path.read_bytes()
        assert hashlib.md5(raw).hexdigest()==index['clips'][name[:-4]]['audio'][1]==selected['expected_original_md5']
        assert hashlib.sha256(raw).hexdigest()==observed[name]['asset_sha256']
        data,rate=sf.read(path,always_2d=True,dtype='float64');info=sf.info(path)
        assert len(data)==info.frames and len(data)>0 and np.isfinite(data).all()
        assert info.frames==observed[name]['frames'] and rate==observed[name]['sample_rate']
        mono=data.mean(axis=1);stereo_power=float(np.mean(data*data));mono_power=float(np.mean(mono*mono))
        records.append(dict(filename=name,source_id='freesound:'+metadata['fsID'],
            source_url='https://freesound.org/s/'+metadata['fsID']+'/',published_slice_class=metadata['class'],
            original_fold=int(metadata['fold']),source_start_seconds=float(metadata['start']),source_end_seconds=float(metadata['end']),
            metadata_slice_seconds=float(metadata['end'])-float(metadata['start']),
            actual_file_seconds=len(data)/rate,sample_rate=rate,channels=data.shape[1],frames=len(data),subtype=info.subtype,
            full_file_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),original_md5=hashlib.md5(raw).hexdigest(),
            native_peak=float(np.abs(data).max()),native_rms=float(np.sqrt(stereo_power)),
            mono_mean_power_over_channel_mean_power=mono_power/stereo_power if stereo_power else None,
            independently_human_audited=False,exhaustive_event_labels=False))
    destination.mkdir(parents=True)
    with (destination/'assets.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    result=dict(passed=True,files_fully_decoded=len(records),source_ids=len(sources),exact_original_md5_matches=len(records),
        bytes=sum(r['full_file_bytes'] for r in records),actual_slice_seconds_sum=sum(r['actual_file_seconds'] for r in records),
        actual_duration_range=[min(r['actual_file_seconds'] for r in records),max(r['actual_file_seconds'] for r in records)],
        native_sample_rates=sorted({r['sample_rate'] for r in records}),native_channels=sorted({r['channels'] for r in records}),
        max_absolute_metadata_duration_difference=max(abs(r['actual_file_seconds']-r['metadata_slice_seconds']) for r in records),
        source_and_original_fold_fields_identical=True,folds9_10_audio_accessed=False,
        independent_target_presence_or_absence_verified=False,models_run=0,physical_audio_opened=False)
    (destination/'summary.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();verify(a.output)
