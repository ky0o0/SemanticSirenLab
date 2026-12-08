"""Paired offline E135 experiment. CPU only. Never opens devices or fetches assets."""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from study_stride_e134 import csv_bytes, save_exact
from study_us8k_phase_e129 import source_mono

ROOT = Path(__file__).resolve().parents[1]
METHOD = ROOT / "research/protocols/masking-e135.json"
PARENT = ROOT / "research/protocols/us8k-phase-e129.json"
OUT = ROOT / "research/data/masking-e135"
LOCAL = ROOT / ".runtime/masking-e135"
PLAN = OUT / "inputs.json"
START = 32000
ENDS = np.arange(15600, 123121, 7680)
RATIOS = (-5, 5, 15)
TARGETS = {"yamnet": (390, 302), "mn04": (396, 308)}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def checked_method():
    method = json.loads(METHOD.read_bytes())
    for filename, fingerprint in method["sources_sha256"].items():
        if sha(ROOT / filename) != fingerprint:
            raise ValueError("Changed registered input: " + filename)
    return json.loads(PARENT.read_bytes())


def write_arrays(path, **arrays):
    if path.exists():
        raise FileExistsError(path)
    temporary = path.with_name(path.name + ".partial-" + str(time.time_ns()))
    with temporary.open("xb") as stream:
        np.savez_compressed(stream, **arrays)
    temporary.rename(path)


def background(name):
    wave, rate = sf.read(ROOT / "samples/dataset" / (name + ".mp3"), dtype="float32", always_2d=True)
    div = math.gcd(rate, 16000)
    mono = resample_poly(wave.mean(axis=1), 16000 // div, rate // div)[:128000]
    if mono.shape != (128000,) or not np.isfinite(mono).all():
        raise ValueError("Background must cover the entire experiment")
    return mono


def rms(x):
    return np.sqrt(np.mean(np.square(x, dtype=np.float64)))


def stimuli(source, backgrounds):
    signal = source_mono(source)
    stop = START + len(signal)
    clean = np.zeros(128000, np.float32)
    clean[START:stop] = signal
    streams = [clean]
    labels = [dict(kind="clean", background="", ratio_db=None, scale=0.0, achieved_db=None)]
    for name, bg in backgrounds.items():
        for ratio in RATIOS:
            factor = np.float32(rms(signal) / rms(bg[START:stop]) * 10**(-ratio/20))
            control = bg * factor
            achieved = float(20*np.log10(rms(signal)/rms(control[START:stop])))
            if abs(achieved-ratio) > 1e-4:
                raise ValueError("Unexpected digital clip/background ratio")
            for kind, wave in (("mix", clean + control), ("background", control)):
                labels.append(dict(kind=kind, background=name, ratio_db=ratio,
                                   scale=float(factor), achieved_db=achieved))
                streams.append(wave)
    return np.stack(streams), labels, stop


def windows(streams, model):
    blocks = np.stack([streams[:, end-15600:end] for end in ENDS], axis=1)
    if model == "mn04":
        blocks = resample_poly(blocks, 2, 1, axis=-1)
    return np.ascontiguousarray(blocks, dtype=np.float32)


def prepare():
    parent = checked_method()
    if PLAN.exists():
        load_plan()
        return
    LOCAL.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    bgs = {name: background(name) for name in ("city", "crowd")}
    selected = json.loads((ROOT / "research/protocols/us8k-transfer-data-e130-r2.json").read_bytes())["selection_rows"]
    exploratory = {s["source_id"].split(":")[-1] for s in parent["sources"]} | {"479562", "845919"}
    if exploratory.intersection(r["fsID"] for r in selected):
        raise ValueError("Known exploratory source also in E130 cohort")
    peak = 0.0
    cases = []
    for s in parent["sources"]:
        streams, labels, stop = stimuli(s, bgs)
        for model in TARGETS:
            peak = max(peak, float(np.max(np.abs(windows(streams, model)))))
        cases.append((s, streams, labels, stop))
    gain = np.float32(min(1., .99 / peak))
    sources = []
    for s, streams, labels, stop in cases:
        path = LOCAL / (s["filename"] + ".npz")
        if path.exists():
            with np.load(path, allow_pickle=False) as old:
                if not np.array_equal(old["streams"], streams):
                    raise ValueError("Incomplete preparation has different PCM")
        else:
            write_arrays(path, streams=streams)
        sources.append(dict(filename=s["filename"], source_id=s["source_id"], target=s["published_slice_class"],
                            short=float(s["metadata_slice_seconds"]) < .975, stop=stop, labels=labels,
                            input_sha256=sha(path), original_sha256=s["sha256"]))
    plan = dict(protocol_sha256=sha(METHOD), script_sha256=sha(Path(__file__)), common_gain=float(gain),
                pre_gain_window_peak=peak, models=["yamnet","mn04"], sources=sources)
    save_exact(PLAN, json_bytes(plan))
    print(f"Prepared {len(sources)} sources before inference; common gain {gain:.9f}", flush=True)


def load_plan():
    checked_method()
    plan = json.loads(PLAN.read_bytes())
    if plan["protocol_sha256"] != sha(METHOD) or plan["script_sha256"] != sha(Path(__file__)):
        raise ValueError("Prepared method or implementation differs")
    return plan


def checked_scores(array, model):
    expected = 521 if model == "yamnet" else 527
    if (array.shape[-1] != expected or not np.isfinite(array).all()
            or np.min(array) < 0 or np.max(array) > 1):
        raise ValueError("Invalid native scores")


def input_blocks(source, model, gain):
    path = LOCAL / (source["filename"] + ".npz")
    if sha(path) != source["input_sha256"]:
        raise ValueError("Prepared PCM changed")
    with np.load(path, allow_pickle=False) as f:
        blocks = windows(f["streams"], model) * np.float32(gain)
    if not np.isfinite(blocks).all() or np.max(np.abs(blocks)) > 1:
        raise ValueError("Global gain preflight failed")
    return blocks


def run(model):
    plan = load_plan()
    directory = LOCAL / model
    directory.mkdir(exist_ok=True)
    identity = sha(PLAN)
    cache = {}
    predict = None
    calls = 0
    deadline = time.monotonic() + 300
    for s in plan["sources"]:
        path = directory / (s["filename"] + ".npz")
        blocks = input_blocks(s, model, plan["common_gain"])
        hashes = np.array([[hashlib.sha256(x.tobytes()).hexdigest() for x in condition] for condition in blocks])
        if path.exists():
            with np.load(path, allow_pickle=False) as cp:
                if (str(cp["plan"]) != identity or not np.array_equal(cp["hashes"], hashes)
                        or str(cp["model"]) != model):
                    raise ValueError("Checkpoint identity differs")
                scores = cp["scores"]
                checked_scores(scores, model)
                for key, score in zip(hashes.flat, scores.reshape(-1, scores.shape[-1])):
                    cache[key] = score
            continue
        if time.monotonic() >= deadline:
            raise TimeoutError("Five-minute boundary; completed source checkpoints retained")
        if predict is None:
            os.environ.update(CUDA_VISIBLE_DEVICES="-1", OMP_NUM_THREADS="1",
                              TF_NUM_INTRAOP_THREADS="1", TF_NUM_INTEROP_THREADS="1")
            if model == "yamnet":
                sys.path.insert(0, str(ROOT / "backend"))
                from yamnet_backend import Yamnet
                predict = Yamnet().scores
            else:
                from efficientat_study import Efficient
                engine = Efficient("mn04_as")
                predict = lambda x: engine.scores(x)[0]
        score_rows = []
        for condition, hash_row in zip(blocks, hashes):
            row = []
            for wave, key in zip(condition, hash_row):
                if key not in cache:
                    value = predict(wave)
                    checked_scores(value, model)
                    cache[key] = value
                    calls += 1
                row.append(cache[key])
            score_rows.append(row)
        write_arrays(path, plan=identity, model=model, hashes=hashes, scores=np.array(score_rows))
    print(f"{model}: {calls} new unique scored inputs; {len(cache)} unique overall", flush=True)


def summarize():
    plan = load_plan()
    identity = sha(PLAN)
    records, outcomes = [], []
    for model, (siren, horn) in TARGETS.items():
        for s in plan["sources"]:
            results = {}
            with np.load(LOCAL / model / (s["filename"] + ".npz"), allow_pickle=False) as cp:
                if str(cp["plan"]) != identity or str(cp["model"]) != model:
                    raise ValueError("Incorrect score checkpoint")
                scores, hashes = cp["scores"], cp["hashes"]
                checked_scores(scores, model)
            if scores.shape[:2] != (13, 15) or hashes.shape != (13, 15):
                raise ValueError("Incomplete condition grid")
            for k, label in enumerate(s["labels"]):
                crossings = []
                for j, end in enumerate(ENDS):
                    row = dict(source_id=s["source_id"], model=model, target=s["target"], short=s["short"],
                               kind=label["kind"], background=label["background"], ratio_db=label["ratio_db"],
                               read_frame=int(end), overlapping=bool(end > START and end-15600 < s["stop"]),
                               input_sha256=hashes[k,j], siren=float(scores[k,j,siren]), car_horn=float(scores[k,j,horn]))
                    records.append(row)
                    if row["overlapping"] and row[s["target"]] >= .20:
                        crossings.append(int(end)-START)
                results[label["kind"], label["background"], label["ratio_db"]] = min(crossings, default=None)
            for bg in ("city", "crowd"):
                for ratio in RATIOS:
                    outcomes.append(dict(source_id=s["source_id"], target=s["target"], model=model, short=s["short"],
                                         background=bg, ratio_db=ratio, clean_frame=results["clean","",None],
                                         mixed_frame=results["mix",bg,ratio], control_frame=results["background",bg,ratio]))
    groups = []
    for model in TARGETS:
        for label in ("car_horn", "siren"):
            for bg in ("city", "crowd"):
                for ratio in RATIOS:
                    part = [r for r in outcomes if (r["model"],r["target"],r["background"],r["ratio_db"]) == (model,label,bg,ratio)]
                    if len({r["source_id"] for r in part}) != 8:
                        raise ValueError("Incomplete source block")
                    counts = Counter()
                    for r in part:
                        clean,mix,control = (r[k] is not None for k in ("clean_frame","mixed_frame","control_frame"))
                        for key, flag in dict(clean=clean, mixed=mix, control=control, both=clean and mix,
                                              lost=clean and not mix, gained=mix and not clean,
                                              neither=not (clean or mix), mixed_and_control=mix and control,
                                              mixed_only_vs_control=mix and not control).items():
                            counts[key] += int(flag)
                    groups.append(dict(model=model, target=label, background=bg, ratio_db=ratio, source_ids=len(part), **counts))
    for name, rows in (("windows.csv",records),("source-crossings.csv",outcomes),("group-crossings.csv",groups)):
        save_exact(OUT / name, csv_bytes(rows))
    print(f"{len(records)} scored window references, {len(outcomes)} source comparisons, {len(groups)} strata")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare","yamnet","mn04","summarize"))
    action = parser.parse_args().action
    if action == "prepare":
        prepare()
    elif action == "summarize":
        summarize()
    else:
        run(action)
