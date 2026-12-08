"""Verify nested E136 timings from local PCM, native scores and E135 exports."""
import csv
import hashlib
import json
import statistics
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data"
OUT = DATA / "masking-stride-e136"
START = 32000


def read(name):
    with name.open(newline="",encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    plan = json.loads((DATA / "masking-e135/inputs.json").read_bytes())
    study = ROOT / "research/protocols/masking-stride-e136.json"
    binding = sha(study) + ":" + sha(ROOT / "scripts/study_masking_stride_e136.py")
    windows = read(OUT / "windows.csv")
    paired = read(OUT / "paired.csv")
    grouped = read(OUT / "groups.csv")
    parent = read(DATA / "masking-e135/windows.csv")
    expected = {(r["source_id"], r["kind"], r["background"],r["ratio_db"], r["read_frame"]):
                (r["input_sha256"], r["car_horn"], r["siren"])
                for r in parent if r["model"] == "yamnet" and r["target"] == "car_horn"}
    times = {}
    all_hashes = set()
    parents = set()
    before_end = {}
    cursor = 0
    cp_hashes = {}
    for s in (s for s in plan["sources"] if s["target"] == "car_horn"):
        source = ROOT / ".runtime/masking-e135" / (s["filename"]+".npz")
        cp = ROOT / ".runtime/masking-stride-e136" / source.name
        check(sha(source) == s["input_sha256"], "Prepared source differs")
        cp_hashes[cp.name] = sha(cp)
        with np.load(cp, allow_pickle=False) as stored, np.load(source, allow_pickle=False) as inputs:
            check(str(stored["binding"]) == binding, "Wrong method or producer")
            hashes, values, streams = stored["hashes"], stored["scores"], inputs["streams"]
            for k, label in enumerate(s["labels"]):
                group = (s["source_id"],label["kind"],label["background"],
                         str(label["ratio_db"]) if label["ratio_db"] is not None else "")
                ends = np.arange(15600,123121,2560)
                overlap = (ends > START) & (ends-15600 < s["stop"])
                for j,end in enumerate(ends):
                    row = windows[cursor]
                    cursor += 1
                    pcm = np.float32(plan["common_gain"]) * streams[k,end-15600:end]
                    h = hashlib.sha256(pcm.tobytes()).hexdigest()
                    key = tuple(row[n] for n in ("source_id","kind","background","ratio_db"))
                    check(key == group and int(row["read_frame"]) == end and row["overlaps"] == str(bool(overlap[j])),
                          "Wrong interval or condition")
                    check(h == hashes[k,j] == row["input_sha256"] and
                          float(row["car_horn"]) == float(values[k,j,302]) and float(row["siren"]) == float(values[k,j,390]),
                          "Native score/PCM hash mismatch")
                    all_hashes.add(h)
                    baseline = group+(str(end),)
                    check((baseline in expected) == (j%3==0) == (row["in_480_grid"]=="True"), "Wrong nested baseline")
                    if baseline in expected:
                        check(expected.pop(baseline) == (h,row["car_horn"],row["siren"]), "E135 row not reproduced")
                        parents.add(h)
                for t in (.1,.2):
                    for step in (1,3):
                        positive = values[k,::step,302].astype("d") >= t
                        idx = np.flatnonzero(positive & overlap[::step])
                        times[group+(str(t),step)] = (int(ends[::step][idx[0]]) if len(idx) else None, bool(np.any(positive)))
                        before_end[group+(str(t),step)] = bool(np.any(positive & overlap[::step] & (ends[::step]<=s["stop"])))
    check(not expected and cursor == len(windows) == 4472, "Incomplete compared windows")
    by_group = {}
    for row in paired:
        key = tuple(row[n] for n in ("source_id","kind","background","ratio_db","threshold"))
        points = []
        for name,step in (("dense",1),("coarse",3)):
            first,anywhere = times[key+(step,)]
            check(row["first_"+name+"_frame"] == ("" if first is None else str(first))
                  and row["anywhere_"+name] == str(anywhere), "First crossing differs")
            points.append(first)
        advance = None if points[1] is None else (points[1]-points[0])/16
        check(row["dense_advance_ms"] == ("" if advance is None else str(advance)), "Delta differs")
        by_group.setdefault(key[1:],[]).append((key,points,advance))
    contrasts = []
    for row in grouped:
        k = tuple(row[n] for n in ("kind","background","ratio_db","threshold"))
        g = by_group.pop(k)
        check(len(set(key[0] for key,_,_ in g)) == len(g) == int(row["source_ids"]) == 8,"Wrong denominators")
        advances = [a for _,_,a in g if a is not None]
        for col,step in (("dense",1),("coarse",3)):
            check(int(row[col]) == sum(times[key+(step,)][0] is not None for key,_,_ in g)
                  and int(row["anywhere_"+col]) == sum(times[key+(step,)][1] for key,_,_ in g),"Aggregated crossings differ")
        check(int(row["added"]) == sum(d is not None and c is None for _,(d,c),_ in g)
              and int(row["neither"]) == sum(d is None and c is None for _,(d,c),_ in g)
              and int(row["both_advanced"]) == sum(a > 0 for a in advances)
              and (float(row["both_median_ms"]) if row["both_median_ms"] else None) ==
              (statistics.median(advances) if advances else None), "Paired summary differs")
        if k[0] == "mix":
            contrasts.append(dict(background=k[1],ratio_db=int(k[2]),threshold=float(k[3]),
                dense_mix_and_control=sum(times[key+(1,)][0] is not None and
                    times[(key[0],"background",*key[2:],1)][0] is not None for key,_,_ in g),
                coarse_crossed_by_clip_end=sum(before_end[key+(3,)] for key,_,_ in g),
                dense_crossed_by_clip_end=sum(before_end[key+(1,)] for key,_,_ in g)))
    check(not by_group and len(paired)==208 and len(grouped)==26, "Incomplete nested comparison")
    report = dict(passed=True, verified_windows=cursor, reused_480ms_rows=8*13*15,
                  distinct_parent_inputs=len(parents), distinct_additional_inputs=len(all_hashes-parents),
                  controls_and_timing=contrasts, native_score_sha256=cp_hashes, verification_model_calls=0)
    dest = ROOT / "research/verification/masking-stride-e136"
    dest.mkdir(exist_ok=True)
    path = dest/"audit.json"
    data = (json.dumps(report,indent=2)+"\n").encode()
    if path.exists(): check(path.read_bytes() == data,"Preserve previous evidence")
    else:
        with path.open("xb") as f: f.write(data)
    print("Verified",cursor,"windows,",len(paired),"policies,",len(grouped),"groups")


if __name__ == "__main__":
    main()
