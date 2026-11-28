"""SNR、负样本及通道/采样率实验。指标区分目标录音轨与不存在的纯净警笛真值。"""
import argparse,csv,json,time
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from math import gcd
from model import ROOT,RATE,Extractor
from validate import read_audio
from experiment import process_audio,canonical

def rms(x):return float(np.sqrt(np.mean(x.astype(np.float64)**2)))
def sisdr(pred,ref):
    values=[]
    for ch in range(2):
        p=pred[:,ch].astype(np.float64);r=ref[:,ch].astype(np.float64);p-=p.mean();r-=r.mean();t=r*np.dot(p,r)/(np.dot(r,r)+1e-20)
        values.append(10*np.log10((np.dot(t,t)+1e-20)/(np.sum((p-t)**2)+1e-20)))
    return float(np.mean(values))
def snr(pred,ref):return float(10*np.log10((np.sum(ref.astype(np.float64)**2)+1e-20)/(np.sum((pred.astype(np.float64)-ref)**2)+1e-20)))
def fit_component_metrics(y,target,noise):
    a=np.stack([target.reshape(-1),noise.reshape(-1)],axis=1).astype(np.float64);b=y.reshape(-1).astype(np.float64)
    gains=np.linalg.lstsq(a,b,rcond=None)[0]
    return dict(projected_target_gain_db=float(20*np.log10(abs(gains[0])+1e-10)),projected_added_background_suppression_db=float(-20*np.log10(abs(gains[1])+1e-10)),
                projection_residual_rms=float(np.sqrt(np.mean((b-a@gains)**2))),projection_condition=float(np.linalg.cond(a)),projection_note='Least-squares diagnostic, not causal isolation or complete perceptual quality')

def save_table(path,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'experiments/study-v2')
    args=parser.parse_args();root=args.output
    if root.exists() and any(root.iterdir()):raise FileExistsError('Use a new output directory; existing research is preserved: '+str(root))
    root.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/'samples/dataset/manifest.json').read_text(encoding='utf-8'))
    clips={r['id']:r for r in manifest['clips']};model=Extractor(threads=2,block_frames=832);model.step(np.zeros((896,2),np.float32))
    negatives=[];rows=[];compatible=[]
    for ident,clip in clips.items():
        x,sr=read_audio(ROOT/clip['file']);x=canonical(x)
        if clip['target_label_from_source'] is False:
            out,stats=process_audio(model,x[:RATE*8],root/'negatives'/ident,details=dict(clip_id=ident,category=clip['category'],target_present_from_source=False,manually_confirmed=False))
            stats['output_to_input_rms_db']=20*np.log10((rms(out)+1e-12)/(rms(x[:len(out)])+1e-12));negatives.append(stats)
    backgrounds=['rain','wind1','engine1','crowd','city']
    for target_id in ['japan_kyoto','japan_kyoto2','japan_chiba','esc_siren']:
        t,_=read_audio(ROOT/clips[target_id]['file']);t=canonical(t)[:RATE*5];t=t/max(rms(t),1e-10)*.08
        for bg_id in backgrounds:
            n,_=read_audio(ROOT/clips[bg_id]['file']);n=canonical(n)
            if len(n)<len(t):n=np.tile(n,(int(np.ceil(len(t)/len(n))),1))
            n=n[:len(t)]
            for level in [-10,-5,0,5,10,20]:
                noise=n/max(rms(n),1e-10)*rms(t)*10**(-level/20)
                scale=min(1,.95/np.max(np.abs(t+noise)));target=(t*scale).astype(np.float32);noise=(noise*scale).astype(np.float32);mix=target+noise
                folder=root/'snr'/f'{target_id}-{bg_id}-{level:+03d}dB'
                out,stats=process_audio(model,mix,folder,details=dict(clip_id=target_id,background=bg_id,snr_db=level,artificial_additive_mixture=True,
                    reference_scope='whole independent source recording, includes original ambient noise; NOT clean isolated siren',clean_siren_si_sdr=None,channels_mode='ordinary stereo or mono duplicated; not ear-binaural'))
                before=sisdr(mix,target);after=sisdr(out,target)
                stats.update(actual_component_snr_db=20*np.log10(rms(target)/rms(noise)),component_reference_si_sdr_input_db=before,component_reference_si_sdr_output_db=after,
                             component_reference_si_sdr_improvement_db=after-before,component_reference_snr_improvement_db=snr(out,target)-snr(mix,target),**fit_component_metrics(out,target,noise))
                sf.write(folder/'source_component.wav',target,RATE,subtype='FLOAT');sf.write(folder/'added_background.wav',noise,RATE,subtype='FLOAT')
                (folder/'summary.json').write_text(json.dumps(stats,indent=2),encoding='utf-8');rows.append(stats)
            print('Completed mixtures:',target_id,bg_id,flush=True);save_table(root/'snr.csv',rows)
    # 输入兼容性：变更文件采样率后统一重采样回模型规定44.1k，不错误地将48k当44.1k解释。
    original,_=read_audio(ROOT/clips['japan_kyoto']['file']);original=original[:RATE*8]
    baseline=model.audio(original)
    for sample_rate in [16000,22050,44100,48000,96000]:
        g=gcd(RATE,sample_rate);encoded=resample_poly(original,sample_rate//g,RATE//g).astype(np.float32)
        for mode in ['original','mono','left']:
            source=canonical(encoded,mode);g=gcd(sample_rate,RATE)
            x=resample_poly(source,RATE//g,sample_rate//g).astype(np.float32) if sample_rate!=RATE else source
            folder=root/'compatibility'/f'{sample_rate}-{mode}'
            output,stats=process_audio(model,x,folder,details=dict(source_sample_rate=sample_rate,input_mode=mode,reference_scope='no clean reference; numeric comparison to same-model original-input output only'))
            length=min(len(output),len(baseline));stats['output_difference_rms_vs_original_input']=rms(output[:length]-baseline[:length]);stats['input_rms']=rms(x)
            stats['quality_metric_not_available']=True
            (folder/'summary.json').write_text(json.dumps(stats,indent=2),encoding='utf-8');compatible.append(stats)
    save_table(root/'negatives.csv',negatives);save_table(root/'compatibility.csv',compatible)
    (root/'study.json').write_text(json.dumps(dict(kind='recording source-component study; not clean-siren accuracy',mixtures=len(rows),negative_clips=len(negatives),compatibility_cases=len(compatible),clean_siren_reference_available=False),indent=2))
    print('STUDY COMPLETE',len(rows),len(negatives),len(compatible),flush=True)

if __name__=='__main__':main()
