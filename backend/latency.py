"""同一时钟双通道录音的延迟候选值；不声称已完成物理端到端测试。"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import correlate, correlation_lags


def analyze(audio, sr, max_ms=2000):
    if audio.ndim!=2 or audio.shape[1]!=2 or len(audio)<sr//2:
        raise ValueError("需要至少0.5秒双声道同步录音：左=参考，右=实际声学输出")
    if not np.isfinite(audio).all():
        raise ValueError("录音含非有限数值")
    x,y=audio[:,0]-audio[:,0].mean(),audio[:,1]-audio[:,1].mean()
    if min(np.sqrt(np.mean(x*x)),np.sqrt(np.mean(y*y)))<1e-5:
        raise ValueError("参考或声学输出过弱，无法分析")
    c=correlate(y,x,method="fft")
    lags=correlation_lags(len(y),len(x))
    valid=(lags>=0)&(lags<=int(sr*max_ms/1000))
    c, lags = np.abs(c[valid]), lags[valid]
    best=int(np.argmax(c)); lag=int(lags[best])
    score=float(c[best]/np.sqrt(np.sum(x*x)*np.sum(y*y)))
    distant=np.abs(lags-lag)>int(sr*.005)
    competitor=float(np.max(c[distant])/c[best]) if np.any(distant) else 0
    accepted=score>=.3 and competitor<.95 and best not in (0,len(c)-1)
    return dict(candidate_delay_ms=lag/sr*1000, normalized_correlation=score,
                competing_peak_ratio=competitor, unambiguous_candidate=accepted,
                acoustic_e2e_verified=False,
                note="Candidate only. Verify same-clock physical recording, channel routing, no direct leakage, propagation distance and waveform alignment. Periodic sirens can give ambiguous peaks.")


def main():
    p=argparse.ArgumentParser(); p.add_argument("recording",type=Path); p.add_argument("--max-ms",type=float,default=2000)
    args=p.parse_args(); audio,sr=sf.read(args.recording,always_2d=True,dtype="float64")
    result=analyze(audio,sr,args.max_ms)
    result.update(sample_rate=sr,recording=str(args.recording.resolve()),sha256=hashlib.sha256(args.recording.read_bytes()).hexdigest())
    root=Path(__file__).resolve().parents[1]; out=root/"experiments/latency"; out.mkdir(parents=True,exist_ok=True)
    destination=out/(args.recording.stem+"-analysis.json")
    destination.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2)); print("Saved:",destination)


if __name__=="__main__": main()
