"""Apply the preregistered SNR extension using only the exploratory E135 cohort."""
import csv
import json
import sys
from statistics import median
from study_masking_e135 import ROOT, PLAN, START, ENDS, sha, checked_method, background, rms, source_mono, np, csv_bytes, save_exact

method = ROOT/"research/protocols/snr-gap-dec10.json"
out = ROOT/"research/data/snr-gap-dec10"
assert sha(method) == method.with_suffix(".sha256").read_text().split()[0]
for name, h in json.loads(method.read_bytes())["inputs_sha256"].items():
    assert sha(ROOT/name) == h
parent = checked_method()
gain = np.float32(json.loads(PLAN.read_bytes())["common_gain"])
out.mkdir(exist_ok=True)
assert not (out/"groups.csv").exists()
records = []
windows = []
for r in csv.DictReader((PLAN.parent/"source-crossings.csv").open()):
    if r["model"] == "yamnet" and int(r["ratio_db"]) in (-5,5):
        records.append(dict(source=r["source_id"], target=r["target"], bg=r["background"], db=int(r["ratio_db"]),
                            first_s=float(r["mixed_frame"])/16000 if r["mixed_frame"] else None,
                            control_s=float(r["control_frame"])/16000 if r["control_frame"] else None,
                            evidence="E135"))
sys.path.insert(0,str(ROOT/"backend"))
from yamnet_backend import Yamnet
model = Yamnet()
bgs = {b:background(b) for b in ("city","crowd")}
plan = {r["filename"]:r for r in json.loads(PLAN.read_bytes())["sources"]}
for original in parent["sources"]:
    s = {**original, "target":plan[original["filename"]]["target"]}
    wave = source_mono(s)
    end = START+len(wave)
    clean = np.zeros(128000,np.float32)
    clean[START:end] = wave
    for b,bg in bgs.items():
        for db in (0,10):
            control = bg*np.float32(rms(wave)/rms(bg[START:end])*10**(-db/20))
            achieved = 20*np.log10(rms(wave)/rms(control[START:end]))
            assert abs(achieved-db)<1e-4
            found = {}
            for kind, sig in (("mix",clean+control),("control",control)):
                sig = sig*gain
                assert np.max(np.abs(sig))<=1
                hits = []
                for n in ENDS:
                    if n<=START or n-15600>=end:
                        continue
                    score = float(model.scores(sig[n-15600:n])[302 if s["target"]=="car_horn" else 390])
                    rel = (int(n)-START)/16000
                    windows.append(dict(source=s["source_id"],target=s["target"],bg=b,db=db,achieved_db=achieved,kind=kind,relative_read_end_s=rel,score=score))
                    if score>=.20:hits.append(rel)
                found[kind]=min(hits) if hits else None
            records.append(dict(source=s["source_id"],target=s["target"],bg=b,db=db,first_s=found["mix"],control_s=found["control"],evidence="new"))
groups=[]
for t in ("car_horn","siren"):
    for b in bgs:
        for db in (10,5,0,-5):
            part=[r for r in records if (r["target"],r["bg"],r["db"])==(t,b,db)]
            assert len(set(r["source"] for r in part))==len(part)==8
            hits=[r["first_s"] for r in part if r["first_s"] is not None]
            groups.append(dict(target=t,bg=b,db=db,hits=len(hits),n=len(part),fraction=len(hits)/len(part),
                               median_first_s=median(hits) if hits else None,background_hits=sum(r["control_s"] is not None for r in part)))
for name,data in (("new-windows",windows),("per-source",records),("groups",groups)):
    save_exact(out/(name+".csv"),csv_bytes(data))
