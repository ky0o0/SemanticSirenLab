"""Offline independent reconstruction of E137 inputs, score columns and crossings."""
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data/level-channel-e137"
LOCAL = ROOT / ".runtime/level-channel-e137"


def check(value, detail):
    if not value:
        raise ValueError(detail)


def rows(name):
    with (DATA / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    path = DATA / "inputs.json"
    cfg = json.loads(path.read_bytes())
    method = ROOT / "research/protocols/level-channel-e137.json"
    check(cfg["protocol"] == sha(method) and cfg["implementation"] == sha(ROOT / "scripts/study_level_channel_e137.py"), "Method fingerprint")
    for name, fingerprint in json.loads(method.read_bytes())["pins"].items():
        check(sha(ROOT / name) == fingerprint, name)
    parent = json.loads((ROOT / "research/data/masking-e135/inputs.json").read_bytes())
    sources = [s for s in parent["sources"] if s["target"] == "car_horn"]
    levels = rows("source-levels.csv")
    windows = iter(rows("windows.csv"))
    audit = {}
    row_index = 0
    frame_count = 0
    for s in sources:
        original = ROOT / ".runtime/us8k-e128-r1/audio" / s["filename"]
        check(sha(original) == s["original_sha256"], "Original WAV digest")
        audio, rate = sf.read(original, always_2d=True, dtype="float32")
        channels = {"mean":audio.mean(axis=1)}
        if audio.shape[1] == 2:
            channels.update(left=audio[:,0], right=audio[:,1])
        for channel, raw in channels.items():
            divisor = math.gcd(rate,16000)
            mono = resample_poly(raw,16000//divisor,rate//divisor)
            energy = np.sqrt(np.mean(mono.astype("d")**2))
            for arm, target in (("baseline",None),("rms02",.02),("rms06",.06)):
                row = levels[row_index]
                condition = cfg["conditions"][row_index]
                row_index += 1
                identity = (s["source_id"],channel,arm)
                for item in (row,condition):
                    check(tuple(item[k] for k in ("source_id","channel","arm")) == identity, "Source / arm identity")
                gain = parent["common_gain"] if target is None else target/energy
                signal = mono * np.float32(gain)
                peak = float(np.max(np.abs(signal)))
                check(peak == float(row["peak"]) and math.isclose(float(row["actual_rms"]),np.sqrt(np.mean(signal.astype("d")**2)),abs_tol=1e-12), "Actual level")
                check(peak <= 1 and row["status"] == condition["status"] == "included", "Unexpected skipped condition or clipping")
                check(hashlib.sha256(signal.tobytes()).hexdigest() == condition["pcm_sha256"], "Scaled PCM")
                timeline = np.pad(signal,(32000,128000-32000-len(signal)))
                cp_path = LOCAL / (s["filename"]+"-"+channel+"_"+arm+"-scores.npz")
                with np.load(cp_path,allow_pickle=False) as cp:
                    check(str(cp["inputs"]) == sha(path), "Checkpoint binding")
                    values, hashes = cp["scores"], cp["hashes"]
                audit[cp_path.name] = sha(cp_path)
                check(values.shape == (43,521) and np.isfinite(values).all() and values.min()>=0 and values.max()<=1,"Native score matrix")
                horn = []
                for j, end in enumerate(range(15600,123121,2560)):
                    w = next(windows)
                    check(tuple(w[k] for k in ("source_id","channel","arm")) == identity and int(w["read_frame"]) == end, "Window identity")
                    digest = hashlib.sha256(timeline[end-15600:end].tobytes()).hexdigest()
                    check(digest == w["input_sha256"] == hashes[j], "Window PCM")
                    check(float(w["car_horn"]) == float(values[j,302]) and float(w["siren"]) == float(values[j,390]), "CSV target score")
                    overlap = end > 32000 and end-15600 < 32000+len(signal)
                    check(str(overlap) == w["overlaps"], "Clip overlap")
                    if overlap:
                        horn.append((end,float(values[j,302])))
                    frame_count += 1
                check(float(row["max_score"]) == max(v for _,v in horn), "Peak score")
                for threshold, field in ((.1,"first_010_frame"),(.2,"first_020_frame")):
                    check(next((str(t) for t,v in horn if v >= threshold),"") == row[field], "First crossing")
    check(next(windows,None) is None and row_index == len(cfg["conditions"]) == len(levels) == 66 and frame_count == 2838, "Complete cohort")
    report = dict(passed=True, source_ids=len(sources), arms=row_index, windows=frame_count, model_calls=0,
                  method_sha256=sha(method), csv_sha256={n:sha(DATA/n) for n in ("source-levels.csv","windows.csv")}, checkpoint_sha256=audit)
    dest = ROOT / "research/verification/level-channel-e137/audit.json"
    dest.parent.mkdir(exist_ok=True)
    raw = (json.dumps(report,indent=2)+"\n").encode()
    if dest.exists():
        check(dest.read_bytes()==raw,"Retain previous audit")
    else:
        with dest.open("xb") as stream:
            stream.write(raw)
    print(f"Verified {len(sources)} sources, {row_index} conditions, {frame_count} windows without inference")


if __name__ == "__main__":
    main()
