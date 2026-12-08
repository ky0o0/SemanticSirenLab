"""Independent checks using saved outputs and PCM. No AI, network or audio device."""
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data"


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_stride():
    source = defaultdict(dict)
    for row in rows(DATA / "us8k-phase-e129/windows.csv"):
        end = round((float(row["input_end_seconds"]) - float(row["phase_seconds"])) * 16000)
        if end >= 15600:
            key = (row["source_id"], row["model"])
            source[key][end] = (row["entire_context_synthetic_silence"] == "False"
                                and float(row[row["published_slice_class"] + "_score"]) >= .20)
    policy = rows(DATA / "stride-e134/source-policies.csv")
    require(len(source) == 32 and len(policy) == 288, "E134 cohort dimensions")
    for r in policy:
        grid = source[r["source_id"], r["model"]]
        require(len(grid) == 43, "E134 missing endpoint")
        endpoints = sorted(e for e in grid if (e-15600-16*int(r["offset_ms"])) % (16*int(r["stride_ms"])) == 0)
        n = int(r["confirms"])
        first = next((endpoints[k] for k in range(n-1, len(endpoints))
                      if all(grid[t] for t in endpoints[k-n+1:k+1])), None)
        require(r["first_read_frame"] == ("" if first is None else str(first)), "E134 first-read mismatch")
    return len(policy)


def mono16(path):
    raw, rate = sf.read(path, always_2d=True, dtype="float32")
    gcd = math.gcd(rate, 16000)
    return resample_poly(raw.mean(axis=1), 16000//gcd, rate//gcd)


def verify_masking():
    directory = DATA / "masking-e135"
    local = ROOT / ".runtime/masking-e135"
    plan = json.loads((directory / "inputs.json").read_bytes())
    raw = rows(directory / "windows.csv")
    groups = rows(directory / "group-crossings.csv")
    cases = rows(directory / "source-crossings.csv")
    require((len(raw), len(cases), len(groups)) == (6240, 192, 24), "E135 result dimensions")
    backgrounds = {b: mono16(ROOT / "samples/dataset" / (b+".mp3"))[:128000] for b in ("city", "crowd")}
    signed = {}
    seen = {}
    first = {}
    max_db_error = 0.
    max_control_error = 0.
    cursor = 0
    for model, indices in (("yamnet",(390,302)), ("mn04",(396,308))):
        unique = {}
        for source in plan["sources"]:
            audio = ROOT / ".runtime/us8k-e128-r1/audio" / source["filename"]
            require(digest(audio) == source["original_sha256"], "Original WAV identity")
            original = mono16(audio)
            segment = slice(32000, 32000+len(original))
            path = local / (source["filename"]+".npz")
            require(digest(path) == source["input_sha256"], "Prepared E135 source")
            cp_path = local / model / path.name
            signed[cp_path.relative_to(ROOT).as_posix()] = digest(cp_path)
            with np.load(path, allow_pickle=False) as f:
                streams = f["streams"]
            require(np.array_equal(original, streams[0, segment]) and not np.any(streams[0,:32000])
                    and not np.any(streams[0,segment.stop:]), "Clean source identity/placement")
            with np.load(cp_path, allow_pickle=False) as f:
                hashes = f["hashes"]
                scores = f["scores"]
                require(str(f["model"]) == model and str(f["plan"]) == digest(directory / "inputs.json"), "Model/plan identity")
            for k, item in enumerate(source["labels"]):
                wave = streams[k]
                if item["kind"] == "background":
                    bg = backgrounds[item["background"]] * np.float32(item["scale"])
                    require(np.array_equal(wave, bg), "Paired background wrong")
                    mix = streams[k-1]
                    require(np.array_equal(mix, streams[0] + bg), "Additive mixture wrong")
                    recovered = mix.astype(np.float64) - bg
                    error = float(np.max(np.abs(recovered-streams[0])))
                    max_control_error = max(max_control_error, error)
                    ratio = 10*np.log10(np.dot(original.astype("d"), original.astype("d")) /
                                        np.sum(np.square(bg[segment], dtype="d")))
                    max_db_error = max(max_db_error, abs(ratio-item["ratio_db"]))
                first_frame = None
                for j, end in enumerate(range(15600,123121,7680)):
                    block = wave[end-15600:end]
                    if model == "mn04":
                        block = resample_poly(block,2,1)
                    block = block * np.float32(plan["common_gain"])
                    fingerprint = hashlib.sha256(block.tobytes()).hexdigest()
                    r = raw[cursor]
                    cursor += 1
                    require(np.max(np.abs(block)) <= 1 and r["input_sha256"] == fingerprint == hashes[k,j],
                            "PCM fingerprint/range differs")
                    require((r["model"],r["source_id"],r["kind"],r["background"],r["ratio_db"],int(r["read_frame"])) ==
                            (model,source["source_id"],item["kind"],item["background"],
                             "" if item["ratio_db"] is None else str(item["ratio_db"]),end), "CSV row identity differs")
                    require(all(float(r[label]) == float(scores[k,j,col]) for label,col in zip(("siren","car_horn"),indices)),
                            "Saved target columns differ from native scores")
                    output_hash = hashlib.sha256(scores[k,j].tobytes()).hexdigest()
                    require(unique.setdefault(fingerprint,output_hash) == output_hash, "Repeated input score changed")
                    overlaps = bool(end > 32000 and end-15600 < segment.stop)
                    require(r["overlapping"] == str(overlaps), "Window overlap differs")
                    if first_frame is None and overlaps and float(r[source["target"]]) >= .20:
                        first_frame = end-32000
                first[model,source["source_id"],item["kind"],item["background"],item["ratio_db"]] = first_frame
        seen[model] = len(unique)
    require(max_db_error < 1e-4 and max_control_error < 1e-6, "Digital mixer tolerance exceeded")
    keys = set()
    for r in cases:
        m,s,b,q = r["model"],r["source_id"],r["background"],int(r["ratio_db"])
        require((m,s,b,q) not in keys, "Duplicate paired case")
        keys.add((m,s,b,q))
        for field, condition in (("clean_frame",("clean","",None)),("mixed_frame",("mix",b,q)),("control_frame",("background",b,q))):
            expected = first[(m,s) + condition]
            require(r[field] == ("" if expected is None else str(expected)), "First crossing differs")
    for g in groups:
        part = [r for r in cases if all(g[k] == r[k] for k in ("model","target","background","ratio_db"))]
        require(len(set(r["source_id"] for r in part)) == int(g["source_ids"]) == 8, "Incomplete paired group")
        flags = Counter(tuple(bool(r[k]) for k in ("clean_frame","mixed_frame","control_frame")) for r in part)
        for k, check in {
            "clean":lambda c,m,b:c, "mixed":lambda c,m,b:m, "control":lambda c,m,b:b,
            "both":lambda c,m,b:c and m, "lost":lambda c,m,b:c and not m, "gained":lambda c,m,b:m and not c,
            "neither":lambda c,m,b:not c and not m, "mixed_and_control":lambda c,m,b:m and b,
            "mixed_only_vs_control":lambda c,m,b:m and not b,
        }.items():
            require(sum(v for f,v in flags.items() if check(*f)) == int(g[k]), "Grouped count differs")
    return dict(verified_window_references=cursor, verified_source_pairs=len(keys), verified_groups=len(groups),
                unique_inputs=seen, maximum_clip_background_error_db=float(max_db_error),
                maximum_mixed_minus_control_vs_clip_abs=max_control_error, full_score_checkpoint_sha256=signed)


def main():
    result = dict(e134_policies_independently_replayed=verify_stride(), e135=verify_masking(),
                  new_model_calls_for_audit=0, physical_audio_opened=False)
    directory = ROOT / "research/verification/masking-e135"
    directory.mkdir(exist_ok=True)
    path = directory / "audit.json"
    data = (json.dumps(result, indent=2) + "\n").encode()
    if path.exists():
        require(path.read_bytes() == data, "Existing audit differs")
    else:
        with path.open("xb") as stream:
            stream.write(data)
    print(json.dumps({k:v for k,v in result["e135"].items() if k != "full_score_checkpoint_sha256"}))


if __name__ == "__main__":
    main()
