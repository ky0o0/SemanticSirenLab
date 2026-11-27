"""分进程、真实录音、原版网络的CPU配置比较；不修改权重。"""
import argparse, csv, gc, json, os, subprocess, sys, time
from pathlib import Path
import numpy as np
import torch
from model import ROOT, Extractor, RATE
from validate import read_audio

def child(args):
    torch.set_num_interop_threads(1)
    torch.backends.mkldnn.enabled=bool(args.mkldnn)
    x,_=read_audio(ROOT/'samples/japanese-ambulance-preview.mp3')
    frames=args.block; model=Extractor(threads=args.threads,block_frames=frames,legacy_copy=bool(args.legacy))
    pad=np.pad(x,((32,frames+64),(0,0)))
    for i in range(30): model.step(pad[(i*frames)%(len(x)-frames):(i*frames)%(len(x)-frames)+frames+64])
    model.reset()
    wall=[]; cpu=[]
    for i in range(args.steps):
        s=(i*frames)%(len(x)-frames-64)
        c=time.process_time_ns(); t=time.perf_counter_ns(); model.step(pad[s:s+frames+64])
        wall.append((time.perf_counter_ns()-t)/1e6); cpu.append((time.process_time_ns()-c)/1e6)
    deadline=frames/RATE*1000
    result=dict(threads=args.threads,block_frames=frames,legacy_copy=bool(args.legacy),mkldnn=bool(args.mkldnn),
                deadline_ms=deadline,steps=len(wall),mean_ms=float(np.mean(wall)),p50_ms=float(np.percentile(wall,50)),
                p95_ms=float(np.percentile(wall,95)),p99_ms=float(np.percentile(wall,99)),max_ms=max(wall),
                rtf=float(np.sum(wall)/(len(wall)*deadline)),misses=int(np.sum(np.array(wall)>deadline)),
                mean_cpu_ms=float(np.mean(cpu)))
    # 多块合并必须与原版forward匹配，而不只是“运行更快”。
    sample=x[:1664*4]; stream=model.audio(sample)
    with torch.inference_mode(): whole=model.model({'mixture':torch.from_numpy(sample.T.copy()).unsqueeze(0),'label_vector':model.label})['x'][0].T.numpy()
    result['max_abs_error_vs_whole']=float(np.max(np.abs(stream-whole)))
    if result['max_abs_error_vs_whole']>1e-4: raise RuntimeError('Quality equivalence failed')
    directory=Path(args.out); directory.mkdir(parents=True,exist_ok=True)
    stem=f"t{args.threads}-b{frames}-legacy{args.legacy}-mkl{args.mkldnn}"
    if (directory/(stem+'.csv')).exists() or (directory/(stem+'.json')).exists():raise FileExistsError('Configuration results already exist; use a new --out directory')
    with (directory/(stem+'.csv')).open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['block','wall_ms','cpu_ms','deadline_ms']); w.writerows((i,t,c,deadline) for i,(t,c) in enumerate(zip(wall,cpu)))
    (directory/(stem+'.json')).write_text(json.dumps(result,indent=2)); print(json.dumps(result))

def main():
    p=argparse.ArgumentParser(); p.add_argument('--child',action='store_true'); p.add_argument('--threads',type=int,default=2)
    p.add_argument('--block',type=int,default=416); p.add_argument('--mkldnn',type=int,default=1); p.add_argument('--legacy',type=int,default=0)
    p.add_argument('--steps',type=int,default=350); p.add_argument('--out',default=str(ROOT/'experiments/tuning-v2'))
    args=p.parse_args()
    if args.child: child(args); return
    out=Path(args.out)
    if out.exists() and any(out.iterdir()):raise FileExistsError('Existing tuning results are preserved; use a new --out directory')
    configs=[(2,416,1,1)] + [(t,b,0,1) for b in (416,832,1664) for t in (1,2,4)] + [(2,416,0,0),(2,832,0,0)]
    results=[]
    for t,b,legacy,mkl in configs:
        cmd=[sys.executable,__file__,'--child','--threads',str(t),'--block',str(b),'--legacy',str(legacy),'--mkldnn',str(mkl),'--steps',str(args.steps),'--out',args.out]
        run=subprocess.run(cmd,capture_output=True,text=True,check=True)
        result=json.loads(run.stdout.strip()); results.append(result); print(run.stdout.strip(),flush=True)
    out=Path(args.out)
    (out/'comparison.json').write_text(json.dumps(results,indent=2))
    with (out/'comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)

if __name__=='__main__': main()
