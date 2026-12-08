"""Replay E129 on an integer-frame timeline. No model, device or network access."""
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from statistics import median

import numpy as np
from scipy.signal import resample_poly
from study_us8k_phase_e129 import source_mono

ROOT = Path(__file__).resolve().parents[1]
METHOD = ROOT / "research/protocols/stride-e134.json"
PARENT = ROOT / "research/protocols/us8k-phase-e129.json"
OUT = ROOT / "research/data/stride-e134"
RATE = 16000
WINDOW = 15600
STEP = 2560
START = 32000
ENDS = tuple(range(WINDOW, 123120 + 1, STEP))
POLICIES = [(160, 0, n) for n in (1, 2, 4)] + [
    (480, offset, n) for offset in (0, 160, 320) for n in (1, 2)
]
INDICES = {"yamnet": (390, 302), "mn04": (396, 308)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def csv_bytes(rows):
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return text.getvalue().encode("utf-8")


def save_exact(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Existing research output differs: {path.name}")
    else:
        with path.open("xb") as stream:
            stream.write(data)


def build_grid(source, model, scores, parent):
    filename = source["filename"]
    mono = source_mono(source)
    zeros = np.zeros(128000, dtype=np.float32)
    zeros[START:START + len(mono)] = mono
    gain = np.float32(parent["fixed_common_gain"])
    clip_end = START + len(mono)
    source_rows = [r for r in scores if r["filename"] == filename and r["model"] == model]
    if len(source_rows) != 45:
        raise ValueError("Expected exactly 45 original references")
    grid = {}
    path = ROOT / ".runtime/us8k-e129" / model / (filename + ".npz")
    with np.load(path, allow_pickle=False) as archive:
        if (str(archive["protocol_sha256"]) != digest(PARENT.read_bytes())
                or str(archive["source_sha256"]) != source["sha256"]):
            raise ValueError("Full-score checkpoint identity differs")
        full = archive["scores"]
        for r in source_rows:
            phase = round(float(r["phase_seconds"]) * RATE)
            j = int(r["window_index"])
            if phase not in (0, STEP, 2 * STEP) or not 0 <= j < 15:
                raise ValueError("Invalid original grid")
            end = WINDOW + j * 3 * STEP - phase
            if end < WINDOW:
                continue
            if end in grid or end not in ENDS:
                raise ValueError("Unexpected or duplicate read endpoint")
            samples = zeros[end - WINDOW:end]
            if model == "mn04":
                samples = resample_poly(samples, 2, 1).astype(np.float32)
            if digest((samples * gain).tobytes()) != r["input_sha256"]:
                raise ValueError("Reconstructed dense-grid PCM differs")
            idx = (phase // STEP) * 15 + j
            for cls, col in zip(("siren", "car_horn"), INDICES[model]):
                if float(full[idx, col]) != float(r[cls + "_score"]):
                    raise ValueError("CSV score differs from native output")
            overlaps = end > START and end - WINDOW < clip_end
            if overlaps != (r["entire_context_synthetic_silence"] == "False"):
                raise ValueError("Translated placement overlap differs")
            grid[end] = (float(r[source["published_slice_class"] + "_score"]), overlaps)
    if set(grid) != set(ENDS):
        raise ValueError("Incomplete dense grid")
    return grid, clip_end


def first_read(grid, hop, offset, confirms):
    count = 0
    for end in ENDS[offset // 160::hop // 160]:
        score, overlap = grid[end]
        count = count + 1 if overlap and score >= 0.20 else 0
        if count == confirms:
            return end
    return None


def main():
    method = json.loads(METHOD.read_text(encoding="utf-8"))
    for name, expected in method["inputs"].items():
        if digest((ROOT / name).read_bytes()) != expected:
            raise ValueError(f"Registered input differs: {name}")
    parent = json.loads(PARENT.read_bytes())
    with (ROOT / "research/data/us8k-phase-e129/windows.csv").open(newline="") as f:
        scores = list(csv.DictReader(f))
    results, pairs = [], []
    for s in parent["sources"]:
        label = s["published_slice_class"]
        for model in INDICES:
            grid, clip_end = build_grid(s, model, scores, parent)
            common = dict(source_id=s["source_id"], filename=s["filename"], target=label,
                          length_group="short" if float(s["metadata_slice_seconds"]) < .975 else "long",
                          model=model)
            times = {}
            for policy in POLICIES:
                hop, offset, n = policy
                end = first_read(grid, *policy)
                times[policy] = end
                results.append(dict(**common, stride_ms=hop, offset_ms=offset, confirms=n,
                                    first_read_frame=end, frames_after_clip_start=end-START if end is not None else None,
                                    frames_after_clip_end=end-clip_end if end is not None else None))
            for offset in (0, 160, 320):
                for a, b in ((1, 1), (2, 2), (2, 4)):
                    slow = times[480, offset, a]
                    fast = times[160, 0, b]
                    status = ("both" if fast is not None else "coarse_only") if slow is not None else (
                        "dense_only" if fast is not None else "neither")
                    delta = slow-fast if status == "both" else None
                    if a == b == 1 and (status == "coarse_only" or (delta is not None and delta < 0)):
                        raise ValueError("Nested-grid invariant failed")
                    pairs.append(dict(**common, coarse_offset_ms=offset, coarse_confirms=a, dense_confirms=b,
                                      outcome=status, coarse_minus_dense_ms=delta/16 if delta is not None else None))
    groups = []
    for model in INDICES:
        for a, b in ((1, 1), (2, 2), (2, 4)):
            for target in ("car_horn", "siren"):
                for length in ("all", "short", "long"):
                    subset = [r for r in pairs if r["model"] == model and r["coarse_confirms"] == a
                              and r["dense_confirms"] == b and r["target"] == target
                              and (length == "all" or length == r["length_group"])]
                    counts = Counter(r["outcome"] for r in subset)
                    delays = [r["coarse_minus_dense_ms"] for r in subset if r["outcome"] == "both"]
                    groups.append(dict(model=model, target=target, length_group=length,
                                       coarse_confirms=a, dense_confirms=b, source_ids=len({r["source_id"] for r in subset}),
                                       offset_comparisons=len(subset), both=counts["both"], dense_only=counts["dense_only"],
                                       coarse_only=counts["coarse_only"], neither=counts["neither"],
                                       dense_earlier=sum(x > 0 for x in delays),
                                       paired_median_ms=median(delays) if delays else None,
                                       paired_min_ms=min(delays, default=None), paired_max_ms=max(delays, default=None)))
    OUT.mkdir(exist_ok=True)
    files = {"source-policies.csv": csv_bytes(results), "paired-offsets.csv": csv_bytes(pairs),
             "group-comparisons.csv": csv_bytes(groups)}
    for name, data in files.items():
        save_exact(OUT / name, data)
    print(json.dumps(dict(source_policies=len(results), comparisons=len(pairs), groups=len(groups),
                          checked_pcm_and_score_pairs=len(parent["sources"])*len(INDICES)*len(ENDS),
                          output_sha256={k: digest(v) for k, v in files.items()})))


if __name__ == "__main__":
    main()
