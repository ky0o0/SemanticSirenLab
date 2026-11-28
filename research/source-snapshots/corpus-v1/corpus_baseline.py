"""Real, source-labelled corpus baseline. Raw scores/energy only; no false accuracy claim."""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import csv,hashlib,json,time,shutil,uuid
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from model import ROOT,RATE,ExtractionBank
from experiment import canonical,process_audio
from validate import read_audio
from classifier_client import ClassifierClient

def run(out,resume=False):
    if out.exists() and not resume:raise FileExistsError('Existing corpus baseline preserved; use --resume for verified completed sources')
    if resume and not (out/'suite-status.json').is_file():raise ValueError('No resumable status')
    out.mkdir(parents=True,exist_ok=resume);(out/'research-policy.json').write_text(json.dumps(dict(public_export_allowed=True)))
    manifest=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'));torch.set_num_interop_threads(1);bank=ExtractionBank(['siren','car_horn'],'independent',1,1664);rows=[];started=time.monotonic()
    status=dict(complete=False,completed=0,recordings=len(manifest['clips']),physical_audio_opened=False,manual_event_labels_verified=False,reused_completed_sources=0,source_sha256={name:hashlib.sha256((ROOT/'backend'/name).read_bytes()).hexdigest() for name in ('model.py','experiment.py','corpus_baseline.py','classifier_client.py','yamnet_backend.py')})
    def save():(out/'suite-status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    save()
    try:
        with ClassifierClient() as classifier:
            for clip in manifest['clips']:
                if time.monotonic()-started>900:raise TimeoutError('Corpus bound 15 minutes')
                source=ROOT/clip['file']
                if hashlib.sha256(source.read_bytes()).hexdigest()!=clip['sha256']:raise ValueError('Registered clip changed: '+clip['id'])
                original,sr=read_audio(source);audio=canonical(original);audio=audio[:5*RATE];folder=out/clip['id'];common_scale=min(1,.95/max(float(np.max(np.abs(audio))),1e-12)) if np.max(np.abs(audio))>1 else 1;audio=(audio*common_scale).astype(np.float32)
                saved=json.loads((folder/'summary.json').read_text()) if (folder/'summary.json').exists() else {}
                reuse=resume and 'classifier_max_scores' in saved and saved.get('input_sha256')==clip['sha256'] and (folder/'predictions.csv').exists()
                if reuse:
                    stats=saved;audio,_=sf.read(folder/'input.wav',dtype='float32',always_2d=True);status['reused_completed_sources']+=1
                else:
                    if folder.exists():folder=out/(clip['id']+'-normalized-'+uuid.uuid4().hex[:6])
                    folder.mkdir()
                    output,stats=process_audio(bank,audio,folder,save_audio=True,details=dict(input_file=clip['file'],input_sha256=clip['sha256'],source_group=clip['source_group'],source_primary_category=clip['category'],manual_event_labels_verified=False,reference_scope='no clean reference; no separation accuracy computed',input_common_scale=common_scale,source_decoding_peak_can_exceed_one=True))
                if reuse:
                    with (folder/'predictions.csv').open(encoding='utf-8-sig') as f:predictions=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
                else:predictions=classifier.audio(audio)
                if not reuse:
                    with (folder/'predictions.csv').open('w',newline='',encoding='utf-8-sig') as stream:w=csv.DictWriter(stream,list(predictions[0]));w.writeheader();w.writerows(predictions)
                rms=lambda a:float(np.sqrt(np.mean(a.astype(np.float64)**2)))
                row=dict(clip_id=clip['id'],source_group=clip['source_group'],source_category=clip['category'],seconds=len(audio)/RATE,input_rms=rms(audio),source_labelled_warning_types=','.join(clip.get('traffic_target_types_from_source',[])),has_manually_verified_event_labels=False,classifier_resample_common_scale=predictions[0].get('resample_common_scale',1),source_folder=folder.relative_to(out).as_posix(),input_common_scale=stats.get('input_common_scale',1),reused_completed_source=reuse)
                for name in ('siren','car_horn'):
                    stem,_=sf.read(folder/(name+'.wav'),dtype='float32',always_2d=True);row[name+'_output_to_input_rms_db']=20*np.log10(max(rms(stem),1e-12)/max(rms(audio),1e-12))
                for name in ('siren','car_horn','bicycle_bell'):row[name+'_max_raw_score']=max(r[name+'_score'] for r in predictions)
                stats.update(classifier_max_scores={name:row[name+'_max_raw_score'] for name in ('siren','car_horn','bicycle_bell')},classifier_mean_ms=float(np.mean([r['model_ms'] for r in predictions])),classifier_precision=None,classifier_recall=None,classifier_f1=None,classifier_false_positive_rate=None)
                if not reuse:(folder/'summary.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
                rows.append(row);status['completed']=len(rows);save();print('Completed source',clip['id'],flush=True)
        with (out/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
        status.update(complete=True,elapsed_seconds=time.monotonic()-started);save()
    except BaseException as exc:status.update(complete=False,error=str(exc));save();raise
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args();run(a.output,a.resume)
