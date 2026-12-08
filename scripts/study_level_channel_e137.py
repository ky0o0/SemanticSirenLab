"""Offline fixed-gain / equal-RMS / channel comparisons on exposed horn clips."""
import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from study_masking_e135 import ROOT, checked_scores, csv_bytes, json_bytes, rms, save_exact, sha, write_arrays

METHOD = ROOT / "research/protocols/level-channel-e137.json"
DATA = ROOT / "research/data"
OUT = DATA / "level-channel-e137"
LOCAL = ROOT / ".runtime/level-channel-e137"
GRID = tuple(range(15600,123121,2560))


def parents():
    for filename, value in json.loads(METHOD.read_bytes())["pins"].items():
        if sha(ROOT/filename) != value:
            raise ValueError("Changed input: "+filename)
    plan = json.loads((DATA/"masking-e135/inputs.json").read_bytes())
    audit = json.loads((ROOT/"research/verification/masking-stride-e136/audit.json").read_bytes())
    return plan, audit


def prepare():
    plan, _ = parents()
    OUT.mkdir(exist_ok=True)
    LOCAL.mkdir(exist_ok=True)
    conditions = []
    for s in (s for s in plan["sources"] if s["target"] == "car_horn"):
        path = ROOT / ".runtime/us8k-e128-r1/audio" / s["filename"]
        if sha(path) != s["original_sha256"]:
            raise ValueError("Original WAV identity differs")
        native, rate = sf.read(path, dtype="float32", always_2d=True)
        if native.shape[1] not in (1,2):
            raise ValueError("Unsupported layout for fixed study")
        channels = {"mean":native.mean(axis=1)}
        if native.shape[1] == 2:
            channels.update(left=native[:,0], right=native[:,1])
        div = math.gcd(16000,rate)
        arrays = {}
        for name, native_mono in channels.items():
            source = resample_poly(native_mono,16000//div,rate//div).astype(np.float32)
            energy = float(rms(source))
            for arm, desired in (("baseline",None),("rms02",.02),("rms06",.06)):
                key = name+"_"+arm
                gain = plan["common_gain"] if desired is None else (desired/energy if energy else None)
                row = dict(source_id=s["source_id"],filename=s["filename"],key=key,channel=name,arm=arm,
                           original_channels=native.shape[1],source_frames=len(source),raw_rms=energy,
                           gain=None,actual_rms=None,peak=None,pcm_sha256=None,status="zero_input")
                if gain is not None:
                    gain = np.float32(gain)
                    signal = source*gain
                    peak = float(np.max(np.abs(signal)))
                    row.update(gain=float(gain),actual_rms=float(rms(signal)),peak=peak)
                    if peak > 1:
                        row["status"] = "range_exceeded"
                    else:
                        arrays[key] = signal
                        row.update(status="included",pcm_sha256=hashlib.sha256(signal.tobytes()).hexdigest())
                conditions.append(row)
        path = LOCAL/(s["filename"]+".npz")
        if path.exists():
            with np.load(path,allow_pickle=False) as cp:
                if set(cp.files) != set(arrays) or any(not np.array_equal(cp[k],v) for k,v in arrays.items()):
                    raise ValueError("Partial plan disagrees with existing input")
        else:
            write_arrays(path,**arrays)
    save_exact(OUT/"inputs.json",json_bytes(dict(protocol=sha(METHOD),implementation=sha(Path(__file__)),conditions=conditions)))
    print("Prepared",len(conditions),"channel/level settings")


def run():
    plan, audit = parents()
    inputs_path = OUT/"inputs.json"
    prepared = json.loads(inputs_path.read_bytes())
    if prepared["implementation"] != sha(Path(__file__)) or prepared["protocol"] != sha(METHOD):
        raise ValueError("E137 preparation changed")
    cache = {}
    baseline_keys = {}
    for s in (s for s in plan["sources"] if s["target"]=="car_horn"):
        name = s["filename"]+".npz"
        path = ROOT / ".runtime/masking-stride-e136" / name
        if sha(path) != audit["native_score_sha256"][name]:
            raise ValueError("Original full-score checkpoint changed")
        with np.load(path,allow_pickle=False) as cp:
            hashes = cp["hashes"][0]
            cache.update(zip(hashes,cp["scores"][0]))
            baseline_keys[s["source_id"]] = hashes
    original_count = len(cache)
    model = None
    records, summaries = [], []
    for s in prepared["conditions"]:
        summary = {k:s[k] for k in ("source_id","filename","channel","arm","actual_rms","peak","status")}
        summary.update(max_score=None,first_020_frame=None,first_010_frame=None)
        if s["status"] == "included":
            with np.load(LOCAL/(s["filename"]+".npz"),allow_pickle=False) as cp:
                signal = cp[s["key"]]
            if hashlib.sha256(signal.tobytes()).hexdigest() != s["pcm_sha256"]:
                raise ValueError("Prepared signal changed")
            timeline = np.zeros(128000,np.float32)
            timeline[32000:32000+len(signal)] = signal
            blocks = [timeline[end-15600:end] for end in GRID]
            hashes = np.array([hashlib.sha256(w.tobytes()).hexdigest() for w in blocks])
            if s["key"] == "mean_baseline" and not np.array_equal(baseline_keys[s["source_id"]],hashes):
                raise ValueError("Mean baseline no longer equals every E136 PCM window")
            path = LOCAL/(s["filename"]+"-"+s["key"]+"-scores.npz")
            if path.exists():
                with np.load(path,allow_pickle=False) as cp:
                    if str(cp["inputs"]) != sha(inputs_path) or not np.array_equal(cp["hashes"],hashes):
                        raise ValueError("Wrong condition checkpoint")
                    scores = cp["scores"]
            else:
                for key,block in zip(hashes,blocks):
                    if key not in cache:
                        if model is None:
                            os.environ.update(CUDA_VISIBLE_DEVICES="-1",TF_NUM_INTRAOP_THREADS="1",TF_NUM_INTEROP_THREADS="1")
                            sys.path.insert(0,str(ROOT/"backend"))
                            from yamnet_backend import Yamnet
                            model = Yamnet()
                        cache[key] = model.scores(block)
                scores = np.stack([cache[key] for key in hashes])
                write_arrays(path,inputs=sha(inputs_path),hashes=hashes,scores=scores)
            checked_scores(scores,"yamnet")
            if scores.shape != (43,521): raise ValueError("Incomplete native score matrix")
            for end,key,value in zip(GRID,hashes,scores):
                if not np.array_equal(value,cache.setdefault(key,value)):
                    raise ValueError("Repeated identical PCM produced different scores")
                overlap = end > 32000 and end-15600 < 32000+len(signal)
                score = float(value[302])
                records.append(dict(source_id=s["source_id"],channel=s["channel"],arm=s["arm"],read_frame=end,
                                    overlaps=overlap,input_sha256=key,car_horn=score,siren=float(value[390])))
                if overlap:
                    summary["max_score"] = max(score,summary["max_score"] or 0.)
                    for threshold,col in ((.20,"first_020_frame"),(.10,"first_010_frame")):
                        if score >= threshold and summary[col] is None:
                            summary[col] = end
        summaries.append(summary)
    save_exact(OUT/"windows.csv",csv_bytes(records))
    save_exact(OUT/"source-levels.csv",csv_bytes(summaries))
    print(json.dumps(dict(conditions=len(summaries),passed=sum(r["status"]=="included" for r in summaries),
                          references=len(records),unique_parent=original_count,unique_additional=len(cache)-original_count)))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("prepare","run"))
    if p.parse_args().action == "prepare": prepare()
    else: run()
