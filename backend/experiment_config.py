"""User-selected file experiments: validated JSON, bounded repeats, one model load per module."""
import os
os.environ.setdefault('KMP_BLOCKTIME','0')
import argparse,csv,hashlib,json,math,time
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly
from model import ROOT,RATE,ExtractionBank,target_names
from experiment import canonical,analysis,process_audio
from validate import read_audio
from study import sisdr,snr,fit_component_metrics
from classifier_client import ClassifierClient

PROFILES={'low_latency':(2,416),'balanced':(2,832),'low_power':(1,1664)}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rms(audio):return float(np.sqrt(np.mean(audio.astype(np.float64)**2)))
def validate(config):
    if config.get('schema_version')!=1 or config.get('mode','file')!='file':raise ValueError('Expected schema_version 1, file mode')
    if config.get('profile','balanced') not in PROFILES:raise ValueError('Unknown runtime profile')
    if config.get('strategy','joint') not in ('joint','independent'):raise ValueError('Unknown extraction strategy')
    targets=config.get('targets',['siren'])
    if not isinstance(targets,list) or any(t not in ('siren','car_horn') for t in targets) or len(set(targets))!=len(targets):raise ValueError('Only official siren/car_horn extraction targets are available')
    if not targets and not config.get('bell',False):raise ValueError('Select extraction or experimental bell recognition')
    if type(config.get('repeats',1)) is not int or not 1<=config.get('repeats',1)<=20:raise ValueError('Repeat count must be 1..20; repeats are not independent sources')
    if config.get('channel_mode','original') not in ('original','mono','left') or config.get('source_rate',44100) not in (16000,22050,44100,48000,96000):raise ValueError('Unsupported input format')
    for key,default,lo,hi in [('snr_db',0,-20,30),('input_gain',1,.01,4),('start_seconds',0,0,600)]:
        value=config.get(key,default)
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:raise ValueError('Invalid '+key)
    if not isinstance(config.get('input_file'),str) or not config['input_file']:raise ValueError('Select an input recording')
    if type(config.get('bell',False)) is not bool:raise ValueError('bell must be Boolean')
    if type(config.get('seed',20261128)) is not int or not 0<=config.get('seed',20261128)<=2147483647:raise ValueError('seed must be a bounded integer')
    if config.get('background_file') is not None and not isinstance(config['background_file'],str):raise ValueError('Invalid background path')
    return config

def resolve(name):
    path=Path(name);return path.resolve() if path.is_absolute() else (ROOT/path).resolve()

def run(config,out):
    validate(config)
    if out.exists() and any(out.iterdir()):raise FileExistsError('Existing experiment is preserved')
    source=resolve(config['input_file']);info=sf.info(source)
    if info.channels not in (1,2) or not 0<info.duration<=600:raise ValueError('Expected mono/stereo file, at most 10 minutes')
    start=config.get('start_seconds',0);end=config.get('end_seconds')
    end=info.duration if end is None else float(end)
    if not math.isfinite(end) or not 0<=start<end<=info.duration+.001 or end-start>60:raise ValueError('Select a valid interval of at most 60 seconds')
    source_hash=sha(source);audio,original_rate=read_audio(source);audio=canonical(audio,config.get('channel_mode','original'))[int(round(start*RATE)):int(round(end*RATE))]
    if not len(audio) or not np.isfinite(audio).all():raise ValueError('Selected audio is empty/nonfinite')
    original=audio.copy();noise=None;background_crop_start=0;background=None;background_hash=None
    if config.get('background_file'):
        background=resolve(config['background_file']);background_hash=sha(background);bg_info=sf.info(background)
        if bg_info.channels not in (1,2) or not 0<bg_info.duration<=120:raise ValueError('Background must be mono/stereo and at most 120 seconds')
        noise,_=read_audio(background);noise=canonical(noise,config.get('channel_mode','original'))
        if len(noise)<len(audio):noise=np.tile(noise,(int(math.ceil(len(audio)/len(noise))),1))
        if rms(audio)<1e-10 or rms(noise)<1e-10:raise ValueError('SNR is undefined for silent foreground or background')
        background_crop_start=int(np.random.default_rng(config.get('seed',20261128)).integers(0,len(noise)-len(audio)+1))
        noise=noise[background_crop_start:background_crop_start+len(audio)];noise=noise/max(rms(noise),1e-12)*rms(audio)*10**(-config.get('snr_db',0)/20);audio=audio+noise
    gain=config.get('input_gain',1);scale=min(1,.95/max(float(np.max(np.abs(audio)))*gain,1e-12));audio=(audio*gain*scale).astype(np.float32);original=(original*gain*scale).astype(np.float32)
    rate=config.get('source_rate',44100)
    if rate!=RATE:
        g=math.gcd(rate,RATE)
        def convert(x):return resample_poly(resample_poly(x,rate//g,RATE//g),RATE//g,rate//g).astype(np.float32)
        audio,original=convert(audio),convert(original)
    out.mkdir(parents=True);(out/'configuration.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'));public={str((ROOT/r['file']).resolve()).casefold():r['sha256'] for r in manifest['clips']}
    publish=public.get(str(source).casefold())==source_hash and (background is None or public.get(str(background).casefold())==background_hash)
    (out/'research-policy.json').write_text(json.dumps(dict(public_export_allowed=publish,reason='All original inputs matched licensed path and digest' if publish else 'User-selected file not in verified public source manifest; preserve locally only'),indent=2),encoding='utf-8')
    threads,frames=PROFILES[config.get('profile','balanced')];torch.set_num_interop_threads(1);targets=config.get('targets',['siren']);model=None;classifier=None
    status=dict(started_utc=datetime.now(timezone.utc).isoformat(),complete=False,requested_repeats=config.get('repeats',1),completed=0,physical_audio_opened=False)
    def save_status():
        temp=out/'suite-status.partial';temp.write_text(json.dumps(status,indent=2),encoding='utf-8');temp.replace(out/'suite-status.json')
    save_status();started=time.monotonic()
    source_hashes={name:sha(ROOT/'backend'/name) for name in ('model.py','experiment.py','experiment_config.py','classifier_client.py','yamnet_backend.py','preprocessing.py')}
    official=json.loads((ROOT/'vendor/manifest.json').read_text(encoding='utf-8-sig'))
    try:
        if targets:model=ExtractionBank(targets,config.get('strategy','joint'),threads,frames);model.step(np.zeros((frames+64,2),np.float32))
        if config.get('bell'):classifier=ClassifierClient()
        results=[]
        for repetition in range(config.get('repeats',1)):
            if time.monotonic()-started>1800:raise TimeoutError('Configured batch exceeded 30-minute processing bound')
            folder=out/f'repeat-{repetition+1:02d}';folder.mkdir()
            details=dict(input_file=str(source),input_sha256=source_hash,background_file=str(background) if background else None,background_sha256=background_hash,
                         software_source_sha256=source_hashes,official_checkpoint_sha256=official['checkpoint_sha256'],background_crop_start_frame=background_crop_start,
                         selected_start_seconds=start,selected_end_seconds=end,source_sample_rate=original_rate,simulated_source_rate=rate,input_mode=config.get('channel_mode','original'),profile=config.get('profile','balanced'),threads=threads,
                         replicate_index=repetition+1,replicates_are_independent_sources=False,snr_db=config.get('snr_db') if background else None,input_gain=gain,safety_scale=scale,
                         input_samples_sha256=hashlib.sha256(audio.tobytes()).hexdigest(),random_seed=config.get('seed',20261128),public_export_allowed=publish,
                         reference_scope='whole original recording component, not clean isolated target',clean_reference_available=False,acoustic_e2e_ms=None)
            output=None
            if model:output,stats=process_audio(model,audio,folder,details=details)
            else:
                sf.write(folder/'input.wav',audio,RATE,subtype='FLOAT');stats=dict(kind='classification only; no separated waveform',has_extraction_output=False,mean_ms=None,p50_ms=None,p95_ms=None,p99_ms=None,max_ms=None,rtf=None,**details)
            if output is not None and background is not None:
                valid=rms(output)>1e-10 and rms(original)>1e-10;before=sisdr(audio,original);after=sisdr(output,original) if valid else None
                stats.update(component_reference_si_sdr_input_db=before,component_reference_si_sdr_output_db=after,component_reference_si_sdr_improvement_db=after-before if after is not None else None,
                             component_reference_snr_improvement_db=snr(output,original)-snr(audio,original),**fit_component_metrics(output,original,audio-original))
                sf.write(folder/'source_component.wav',original,RATE,subtype='FLOAT');sf.write(folder/'added_background.wav',audio-original,RATE,subtype='FLOAT')
            if classifier:
                rows=classifier.audio(audio)
                with (folder/'predictions.csv').open('w',newline='',encoding='utf-8-sig') as stream:writer=csv.DictWriter(stream,list(rows[0]));writer.writeheader();writer.writerows(rows)
                stats.update(classifier_mean_ms=float(np.mean([r['model_ms'] for r in rows])),classifier_max_scores={name:max(r[name+'_score'] for r in rows) for name in ('siren','car_horn','bicycle_bell')},classifier_context_seconds=.975,classifier_hop_seconds=.48,
                             classifier_precision=None,classifier_recall=None,classifier_f1=None,classifier_false_positive_rate=None,classifier_score_note='Uncalibrated scores, not probabilities; verified labels/threshold not supplied')
            data=analysis(audio,output)
            if model and model.strategy=='independent':data['independent_stems']={name:analysis(audio,sf.read(folder/(name+'.wav'),dtype='float32',always_2d=True)[0])['output_envelope'] for name in targets}
            (folder/'analysis.json').write_text(json.dumps(data),encoding='utf-8');(folder/'summary.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
            results.append({k:v for k,v in stats.items() if not isinstance(v,(dict,list))});status['completed']=len(results);save_status();print('Completed replicate',repetition+1,flush=True)
        with (out/'results.csv').open('w',newline='',encoding='utf-8-sig') as stream:keys=list(dict.fromkeys(k for r in results for k in r));writer=csv.DictWriter(stream,keys);writer.writeheader();writer.writerows(results)
        status.update(complete=True,finished_utc=datetime.now(timezone.utc).isoformat());save_status();print('RESULT_DIR='+str(out))
    except BaseException as error:
        status.update(complete=False,error=str(error),failed_utc=datetime.now(timezone.utc).isoformat());save_status();raise
    finally:
        if classifier:classifier.close()

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();run(json.loads(args.config.read_text(encoding='utf-8-sig')),args.output)
if __name__=='__main__':main()
