"""Score identical source windows on the MN04 native 32 kHz frontend."""
import argparse,csv,hashlib,json
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.signal import resample_poly
from yamnet_embedding_transfer_e131 import ROOT
import yamnet_embedding_transfer_e131 as base

method=ROOT/"research/protocols/mn04-duration-dec10.json"
old=ROOT/"research/data/horn-duration-gap-r1"
out=ROOT/"research/data/mn04-duration-dec10"
cache=ROOT/".runtime/mn04-duration-dec10"
def read(p):return json.loads(p.read_bytes())
def rows(p):
    with p.open(encoding="utf8",newline="") as f:return list(csv.DictReader(f))
def save(name, items):
    with (out/name).open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
def main(mode):
    assert base.sha(method)==method.with_suffix(".sha256").read_text().split()[0]
    for n,h in read(method)["inputs_sha256"].items():assert base.sha(ROOT/n)==h
    entries=rows(old/"windows.csv")
    if mode=="prepare":
        cache.mkdir(exist_ok=True);base.HP={**base.HP,"fixed_audio_gain":.75}
        index={}
        for c in read(ROOT/"research/protocols/horn-duration-gap-r1.json")["cohort"]:
            assert c["role"] in ("train","validation")
            p=ROOT/".runtime/us8k-e130"/c["role"]/c["filename"]
            assert hashlib.md5(p.read_bytes()).hexdigest()==c["md5"]
            x=base.canonical_signal(p); pad=np.pad(x,(16000,15600))
            for r in entries:
                if r["source"]!=c["fsID"]:continue
                start=int(r["start_sample"]);key=c["fsID"]+"-"+str(start)
                a=pad[start:start+15600]
                b=resample_poly(a,2,1).astype(np.float32)
                assert len(b)==31200 and np.isfinite(b).all() and np.max(np.abs(b))<=1.00001
                with (cache/(key+".npy")).open("xb") as f:np.save(f,b)
                index[key]=[hashlib.sha256(a.tobytes()).hexdigest(),hashlib.sha256(b.tobytes()).hexdigest()]
        assert len(index)==len(entries)
        (cache/"index.json").write_text(json.dumps(index))
        return
    from efficientat_study import Efficient
    net=Efficient("mn04_as");out.mkdir(exist_ok=True)
    index=read(cache/"index.json");win=[];by=defaultdict(list)
    for r in entries:
        start=int(r["start_sample"]);key=r["source"]+"-"+str(start)
        b=np.load(cache/(key+".npy"),allow_pickle=False);h16,h32=index[key]
        assert hashlib.sha256(b.tobytes()).hexdigest()==h32
        score=float(net.scores(b)[0][net.target_indices["car_horn"]])
        win.append(dict(**r,mn04_horn=score,pcm16_sha256=h16,pcm32_sha256=h32))
        for hop in (480,240,160):
            if start%(16*hop)==0:by[(r["source"],str(hop))].append(score)
    peaks=[dict(**r,mn04_peak=max(by[(r["fsID"],r["hop_ms"])])) for r in rows(old/"source-peaks.csv")]
    comp=[]
    for r in rows(old/"rates.csv"):
        part=[x["mn04_peak"] for x in peaks if x["hop_ms"]==r["hop_ms"] and x["group_ms"]==r["group_ms"] and r["role"] in (x["role"],"pooled")]
        assert len(part)==int(r["n"])
        hits=sum(x>=float(r["threshold"]) for x in part)
        comp.append(dict(**r,mn04_hits=hits,mn04_fraction=hits/len(part) if part else "NA"))
    save("windows.csv",win);save("peaks.csv",peaks);save("paired-rates.csv",comp)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["prepare","score"]);main(p.parse_args().stage)
