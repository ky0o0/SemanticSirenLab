"""无硬件、无播放的持续有状态 IPC 以外模型耐久试验；不冒充麦克风实测。"""
import argparse
import csv
import json
import time
import numpy as np
import psutil
from model import ROOT, BLOCK, RATE, CONTEXT, Extractor
from validate import read_audio


def main():
    p=argparse.ArgumentParser(); p.add_argument("--seconds",type=float,default=120); p.add_argument("--threads",type=int,default=1)
    args=p.parse_args()
    audio,_=read_audio(ROOT/"samples/japanese-ambulance-preview.mp3")
    # 固定音频循环拼接仅用于耐久性，接缝不是连续实景，不评价声音质量。
    n=int(args.seconds*RATE); repeats=int(np.ceil((n+32)/len(audio)))
    audio=np.tile(audio,(repeats,1))[:n+32]
    padded=np.pad(audio,((32,32),(0,0)))
    out=ROOT/"experiments"/f"soak-{int(args.seconds)}s-t{args.threads}"; out.mkdir(parents=True,exist_ok=True)
    model=Extractor(threads=args.threads); model.step(np.zeros((480,2),np.float32)); model.reset()
    process=psutil.Process(); start_rss=process.memory_info().rss
    model_times=[]; rss=[]; start=time.perf_counter(); cpu=time.process_time()
    with (out/"blocks.csv").open("w",newline="") as f:
        writer=csv.writer(f); writer.writerow(["block","model_ms","rss_bytes","elapsed_s"])
        for i,s in enumerate(range(0,n,BLOCK)):
            window=padded[s:s+480]
            if len(window)<480: window=np.pad(window,((0,480-len(window)),(0,0)))
            t=time.perf_counter(); y=model.step(window); ms=(time.perf_counter()-t)*1000
            model_times.append(ms); memory=process.memory_info().rss; rss.append(memory)
            if not np.isfinite(y).all(): raise RuntimeError("Invalid audio")
            writer.writerow([i,ms,memory,time.perf_counter()-start])
            wait=(i+1)*BLOCK/RATE-(time.perf_counter()-start)
            if wait>0: time.sleep(wait)
    wall=time.perf_counter()-start; cpu=time.process_time()-cpu
    result=dict(kind="model-only paced file soak; not hardware or full-app stability",requested_seconds=args.seconds,
                wall_seconds=wall,threads=args.threads,blocks=len(model_times),mean_ms=float(np.mean(model_times)),
                p95_ms=float(np.percentile(model_times,95)),max_ms=float(np.max(model_times)),
                deadline_misses=int(np.sum(np.array(model_times)>BLOCK/RATE*1000)),
                rss_start=start_rss,rss_end=rss[-1],rss_max=max(rss),cpu_one_core_pct=cpu/wall*100,
                acoustic_e2e_ms=None,all_outputs_finite=True)
    (out/"summary.json").write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))


if __name__=="__main__": main()
