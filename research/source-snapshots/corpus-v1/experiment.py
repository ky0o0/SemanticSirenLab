"""正式离线实验：所有数值来自官方模型；从不自动播放。"""
import argparse,csv,hashlib,json,time,uuid,subprocess,shutil
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import psutil
import soundfile as sf
from scipy.signal import welch,resample_poly
from math import gcd
from model import ROOT,RATE,Extractor,ExtractionBank,target_names
from validate import read_audio

def distribution(values,budget):
    v=np.asarray(values,dtype=float)
    return dict(mean_ms=float(np.mean(v)),p50_ms=float(np.percentile(v,50)),p95_ms=float(np.percentile(v,95)),p99_ms=float(np.percentile(v,99)),max_ms=float(np.max(v)),
                rtf=float(np.mean(v)/budget),deadline_misses=int(np.sum(v>budget)),blocks=len(v),deadline_ms=budget)

def canonical(x,mode='original'):
    if x.shape[1]==1:return np.repeat(x,2,axis=1)
    if mode=='mono':return np.repeat(x.mean(axis=1,keepdims=True),2,axis=1)
    if mode=='left':return np.repeat(x[:,:1],2,axis=1)
    return x

def process_audio(model,audio,directory,save_audio=True,details=None):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    if audio.shape[1]!=2 or not len(audio):raise ValueError('Expected nonempty stereo canonical input')
    block=model.block_frames;count=(len(audio)+block-1)//block
    padded=np.pad(audio,((32,count*block-len(audio)+32),(0,0)))
    output=np.empty_like(audio);model.reset();times=[];cpu_values=[];proc=psutil.Process()
    stems={name:np.empty_like(audio) for name in getattr(model,'targets',())} if getattr(model,'strategy','joint')=='independent' else {}
    proc.cpu_percent();last_cpu=time.perf_counter();cpu_value=0;rss_first=proc.memory_info().rss;rss_peak=rss_first
    origin=time.perf_counter();cpu_origin=time.process_time()
    with (directory/'blocks.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f);writer.writerow(['block','input_start_frame','model_ms','budget_ms','cpu_one_core_pct','rss_bytes'])
        for i in range(count):
            s=i*block;t=time.perf_counter_ns();y=model.step(padded[s:s+block+64]);ms=(time.perf_counter_ns()-t)/1e6
            valid=min(block,len(audio)-s);output[s:s+valid]=y[:valid];times.append(ms)
            for name,values in stems.items():values[s:s+valid]=model.stems[name][:valid]
            if time.perf_counter()-last_cpu>.5:cpu_value=proc.cpu_percent();last_cpu=time.perf_counter();cpu_values.append(cpu_value)
            rss=proc.memory_info().rss;rss_peak=max(rss_peak,rss);writer.writerow([i,s,ms,block/RATE*1000,cpu_value,rss])
    wall=time.perf_counter()-origin;cpu=time.process_time()-cpu_origin
    if save_audio:
        sf.write(directory/'input.wav',audio,RATE,subtype='FLOAT');sf.write(directory/'output.wav',output,RATE,subtype='FLOAT')
        for name,values in stems.items():sf.write(directory/(name+'.wav'),values,RATE,subtype='FLOAT')
    stats=dict(kind='offline official model extraction',timestamp_utc=datetime.now(timezone.utc).isoformat(),sample_rate=RATE,channels=2,frames=len(audio),seconds=len(audio)/RATE,
               block_frames=block,wall_seconds=wall,compute_rtf=wall/(len(audio)/RATE),cpu_mean_one_core_pct=cpu/wall*100,cpu_peak_half_second_pct=max(cpu_values) if cpu_values else None,
               rss_start=rss_first,rss_end=proc.memory_info().rss,rss_peak=rss_peak,input_rms=float(np.sqrt(np.mean(audio**2))),output_rms=float(np.sqrt(np.mean(output**2))),
               input_peak=float(np.max(np.abs(audio))),output_peak=float(np.max(np.abs(output))),output_samples_sha256=hashlib.sha256(output.tobytes()).hexdigest(),
               targets=list(getattr(model,'targets',())),extraction_strategy=getattr(model,'strategy','single'),has_extraction_output=True,
               independent_stem_files={name:name+'.wav' for name in stems} if save_audio else {},acoustic_e2e_ms=None,**distribution(times,block/RATE*1000))
    if details:stats.update(details)
    (directory/'summary.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding='utf-8')
    return output,stats

def analysis(audio,output=None):
    # min/max包络保留峰值；频谱均由实际样本计算，静音显示-160dB下限。
    def envelope(x):
        channel=x[:,0];edges=np.linspace(0,len(x),801,dtype=int)
        return [[float(np.min(channel[a:b])),float(np.max(channel[a:b]))] if b>a else [0.,0.] for a,b in zip(edges[:-1],edges[1:])]
    def spectrum(x):
        f,p=welch(x[:RATE*30,0],RATE,nperseg=min(4096,len(x)))
        return list(zip(f[::2].tolist(),(10*np.log10(np.maximum(p[::2],1e-16))).tolist()))
    data=dict(seconds=len(audio)/RATE,input_envelope=envelope(audio),input_spectrum=spectrum(audio))
    if output is not None:data.update(output_envelope=envelope(output),output_spectrum=spectrum(output))
    return data

def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--threads',type=int,default=2);p.add_argument('--block',type=int,default=832);p.add_argument('--mode',choices=['original','mono','left'],default='original');p.add_argument('--output',type=Path)
    p.add_argument('--targets',default='siren');p.add_argument('--strategy',choices=['joint','independent'],default='joint');p.add_argument('--bell',action='store_true')
    p.add_argument('--start',type=float,default=0);p.add_argument('--end',type=float);p.add_argument('--source-rate',type=int,choices=[16000,22050,44100,48000,96000])
    args=p.parse_args();out=args.output
    # Path拼接使用显式字符串，兼容中文路径。
    if args.output is None:out=ROOT/'experiments/tests'/(datetime.now().strftime('%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:6])
    if out.exists() and any(out.iterdir()):raise FileExistsError('Existing experiment is preserved; choose a new output directory')
    sound=sf.info(args.input)
    if sound.duration>600:raise ValueError('Interactive Test accepts at most 10 minutes; use stability suite for long runs')
    if not np.isfinite(args.start) or args.start<0 or args.start>=sound.duration or (args.end is not None and (not np.isfinite(args.end) or args.end<=args.start or args.end>sound.duration+.001)):raise ValueError('Invalid selected time interval')
    x,sr=read_audio(args.input);audio=canonical(x,args.mode)
    audio=audio[int(round(args.start*RATE)):None if args.end is None else int(round(args.end*RATE))]
    if args.source_rate and args.source_rate!=RATE:
        g=gcd(args.source_rate,RATE);audio=resample_poly(resample_poly(audio,args.source_rate//g,RATE//g),RATE//g,args.source_rate//g).astype(np.float32)
    metadata=dict(input_file=str(args.input.resolve()),input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),source_sample_rate=sr,source_channels=x.shape[1],input_mode=args.mode,threads=args.threads,
                  selected_start_seconds=args.start,selected_end_seconds=args.end if args.end is not None else sound.duration,simulated_source_rate=args.source_rate,reference_scope='no clean reference; quality metrics not computed')
    output=None;out.mkdir(parents=True,exist_ok=True)
    if args.targets:
        print('Loaded real audio; loading official extraction model',flush=True)
        model=ExtractionBank(args.targets,args.strategy,threads=args.threads,block_frames=args.block);model.step(np.zeros((args.block+64,2),np.float32))
        output,stats=process_audio(model,audio,out,details=metadata)
    elif args.bell:
        sf.write(out/'input.wav',audio,RATE,subtype='FLOAT')
        stats=dict(kind='classification-only; no separated audio',has_extraction_output=False,targets=[],seconds=len(audio)/RATE,mean_ms=None,p50_ms=None,p95_ms=None,p99_ms=None,max_ms=None,rtf=None,deadline_misses=None,acoustic_e2e_ms=None,**metadata)
    else:raise ValueError('Select at least one extraction target or the bell classifier')
    if args.bell:
        python=ROOT/'.venv-yamnet/Scripts/python.exe'
        if not python.exists():raise RuntimeError('Bicycle bell classification requires AuxSetup.cmd; extraction model does not support bell separation')
        run=subprocess.run([str(python),'-X','utf8',str(ROOT/'backend/yamnet_backend.py'),'--input',str(out/'input.wav'),'--output',str(out/'classification')],capture_output=True,text=True,encoding='utf-8',timeout=180)
        if run.returncode:raise RuntimeError('Independent classifier failed: '+run.stderr[-1500:])
        stats['classification']=json.loads((out/'classification/summary.json').read_text(encoding='utf-8'));stats['classifier_mean_ms']=stats['classification']['mean_ms']
        shutil.copyfile(out/'classification/predictions.csv',out/'bell-predictions.csv')
    (out/'summary.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding='utf-8')
    data=analysis(audio,output)
    if output is not None and args.strategy=='independent':
        data['independent_stems']={name:analysis(audio,sf.read(out/(name+'.wav'),dtype='float32',always_2d=True)[0])['output_envelope'] for name in target_names(args.targets)}
    (out/'analysis.json').write_text(json.dumps(data),encoding='utf-8')
    print('RESULT_DIR='+str(out.resolve()),flush=True)

if __name__=='__main__':main()
