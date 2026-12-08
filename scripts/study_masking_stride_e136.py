"""YAMNet nested-grid comparison on the exact saved E135 mixture timelines."""
import json
import os
import sys
from pathlib import Path
import time
from collections import Counter

import numpy as np

from study_masking_e135 import ROOT, LOCAL, checked_scores, csv_bytes, load_plan, save_exact, sha, write_arrays
from study_stride_e134 import digest

METHOD = ROOT / "research/protocols/masking-stride-e136.json"
DEST = ROOT / "research/data/masking-stride-e136"
PRIVATE = ROOT / ".runtime/masking-stride-e136"
GRID = list(range(15600,123121,2560))


def analyze(s, scores, hashes):
    rows, pairs = [], []
    for k, condition in enumerate(s["labels"]):
        for j, end in enumerate(GRID):
            rows.append(dict(source_id=s["source_id"], kind=condition["kind"], background=condition["background"],
                             ratio_db=condition["ratio_db"], read_frame=end, input_sha256=hashes[k,j],
                             in_480_grid=j%3 == 0, overlaps=end > 32000 and end-15600 < s["stop"],
                             car_horn=float(scores[k,j,302]), siren=float(scores[k,j,390])))
        for threshold in (.20, .10):
            eligible = [j for j, end in enumerate(GRID) if end > 32000 and end-15600 < s["stop"]
                        and float(scores[k,j,302]) >= threshold]
            first_dense = GRID[eligible[0]] if eligible else None
            first_coarse = next((GRID[j] for j in eligible if j%3 == 0), None)
            pairs.append(dict(source_id=s["source_id"], kind=condition["kind"], background=condition["background"],
                              ratio_db=condition["ratio_db"], threshold=threshold,
                              first_dense_frame=first_dense, first_coarse_frame=first_coarse,
                              dense_advance_ms=(first_coarse-first_dense)/16 if first_coarse is not None else None,
                              anywhere_dense=any(float(v)>=threshold for v in scores[k,:,302]),
                              anywhere_coarse=any(float(v)>=threshold for v in scores[k,::3,302])))
    return rows, pairs


def main():
    method = json.loads(METHOD.read_bytes())
    for name, value in method["pins"].items():
        if sha(ROOT / name) != value:
            raise ValueError("Registered parent changed: " + name)
    plan = load_plan()
    registered = json.loads((ROOT/"research/verification/masking-e135/audit.json").read_bytes())["e135"]["full_score_checkpoint_sha256"]
    sources = [s for s in plan["sources"] if s["target"] == "car_horn"]
    if len({s["source_id"] for s in sources}) != 8:
        raise ValueError("Wrong cohort")
    PRIVATE.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    binding = sha(METHOD) + ":" + sha(Path(__file__))
    old = {}
    for s in sources:
        path = LOCAL / "yamnet" / (s["filename"] + ".npz")
        if sha(path) != registered[path.relative_to(ROOT).as_posix()]:
            raise ValueError("E135 full-score checkpoint changed")
        with np.load(path, allow_pickle=False) as cp:
            values = cp["scores"].reshape(-1,521)
            old.update(zip(cp["hashes"].flat, values))
    model = None
    cache = dict(old)
    deadline = time.monotonic() + 300
    windows, pairs = [], []
    for s in sources:
        src = LOCAL / (s["filename"]+".npz")
        if sha(src) != s["input_sha256"]:
            raise ValueError("Prepared E135 streams differ")
        with np.load(src, allow_pickle=False) as archive:
            waves = archive["streams"] * np.float32(plan["common_gain"])
        frame_hashes = np.array([[digest(w[e-15600:e].tobytes()) for e in GRID] for w in waves])
        checkpoint = PRIVATE / src.name
        if checkpoint.exists():
            with np.load(checkpoint, allow_pickle=False) as cp:
                if str(cp["binding"]) != binding or not np.array_equal(cp["hashes"], frame_hashes):
                    raise ValueError("Existing E136 checkpoint differs")
                scores = cp["scores"]
        else:
            if time.monotonic() >= deadline:
                raise TimeoutError("Source progress saved; invocation reached time bound")
            score_rows = []
            for wave, keys in zip(waves,frame_hashes):
                values = []
                for end,key in zip(GRID,keys):
                    if key not in cache:
                        if model is None:
                            os.environ.update(CUDA_VISIBLE_DEVICES="-1", TF_NUM_INTRAOP_THREADS="1", TF_NUM_INTEROP_THREADS="1")
                            sys.path.insert(0, str(ROOT/"backend"))
                            from yamnet_backend import Yamnet
                            model = Yamnet()
                        value = model.scores(wave[end-15600:end])
                        checked_scores(value,"yamnet")
                        cache[key] = value
                    values.append(cache[key])
                score_rows.append(values)
            scores = np.array(score_rows)
            write_arrays(checkpoint, hashes=frame_hashes, scores=scores, binding=binding)
        checked_scores(scores,"yamnet")
        if scores.shape != (13,43,521):
            raise ValueError("Incomplete dense scores")
        for key,value in zip(frame_hashes.flat, scores.reshape(-1,521)):
            if not np.array_equal(cache.setdefault(key,value),value):
                raise ValueError("Identical input produced inconsistent score")
        for key,value in zip(frame_hashes[:,::3].flat, scores[:,::3].reshape(-1,521)):
            if key not in old or not np.array_equal(old[key],value):
                raise ValueError("Baseline changed")
        raw, individual = analyze(s,scores,frame_hashes)
        windows.extend(raw)
        pairs.extend(individual)
    grouped = []
    for template in sources[0]["labels"]:
        for threshold in (.20,.10):
            selected = [r for r in pairs if r["threshold"] == threshold and
                        all(r[key] == template[key] for key in ("kind","background","ratio_db"))]
            counts = Counter()
            advances = []
            for r in selected:
                coarse = r["first_coarse_frame"] is not None
                dense = r["first_dense_frame"] is not None
                for key, flag in dict(dense=dense,coarse=coarse,added=dense and not coarse,
                                      neither=not dense and not coarse,anywhere_dense=r["anywhere_dense"],
                                      anywhere_coarse=r["anywhere_coarse"]).items():
                    counts[key] += int(flag)
                if coarse:
                    advances.append(r["dense_advance_ms"])
            grouped.append(dict(kind=template["kind"],background=template["background"],ratio_db=template["ratio_db"],
                                threshold=threshold,source_ids=len(selected),**counts,
                                both_advanced=sum(x>0 for x in advances),
                                both_median_ms=float(np.median(advances)) if advances else None))
    for name, data in (("windows.csv",windows),("paired.csv",pairs),("groups.csv",grouped)):
        save_exact(DEST/name, csv_bytes(data))
    print(json.dumps(dict(unique_parent=len(old),unique_additional=len(cache)-len(old),
                          read_references=len(windows), source_pairs=len(pairs),groups=len(grouped))))


if __name__ == "__main__":
    main()
