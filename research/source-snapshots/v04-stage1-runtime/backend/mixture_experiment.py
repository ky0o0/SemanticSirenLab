"""可复现的已知加法混合实验。指标参考整条警笛录音，非纯净警笛真值。"""
import json
import numpy as np
import soundfile as sf
from model import ROOT, RATE, Extractor
from validate import measure, read_audio


def si_sdr(pred, reference):
    p=pred.astype(np.float64).reshape(-1); r=reference.astype(np.float64).reshape(-1)
    p-=p.mean(); r-=r.mean()
    projection=r*np.dot(p,r)/(np.dot(r,r)+1e-12)
    return float(10*np.log10((np.sum(projection**2)+1e-12)/(np.sum((p-projection)**2)+1e-12)))


def main():
    target,_=read_audio(ROOT/"samples/esc50-siren.wav")
    rain,_=read_audio(ROOT/"samples/esc50-rain.wav")
    target=np.repeat(target,2,axis=1); rain=np.repeat(rain,2,axis=1)
    target=target/np.sqrt(np.mean(target**2))*.1
    rain=rain/np.sqrt(np.mean(rain**2))*.1
    mix=target+rain
    scale=min(1,.95/np.max(np.abs(mix))); target*=scale; rain*=scale; mix*=scale
    out=ROOT/"experiments/known-mixture-0db"; out.mkdir(parents=True,exist_ok=True)
    sf.write(out/"reference_recording.wav",target,RATE,subtype="FLOAT")
    sf.write(out/"added_background.wav",rain,RATE,subtype="FLOAT")
    model=Extractor(threads=1)
    stats=measure(model,mix,out,"ESC50 siren recording + rain, equal RMS, mono duplicated")
    result,_=sf.read(out/"output.wav",always_2d=True,dtype="float32")
    before=si_sdr(mix,target); after=si_sdr(result,target)
    stats.update(reference_si_sdr_input_db=before,reference_si_sdr_output_db=after,
                 reference_si_sdr_improvement_db=after-before,normalization_scale=float(scale),
                 limitation="Reference is a field recording containing siren and its ambient noise, not an isolated clean siren. Dataset may overlap model training. Single constructed mixture cannot establish real-world accuracy or Japan generalization.")
    (out/"reference_metrics.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
    print(json.dumps(stats,indent=2))


if __name__=="__main__": main()
