"""Post-hoc description of native YAMNet patch peaks. Reads frozen E132 evidence."""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import yamnet_embedding_transfer_e131 as transfer
import numpy as np

ROOT = transfer.ROOT
E132 = ROOT / "research/data/heldout-primary-label-e132-r1"
LOCAL = ROOT / ".runtime/us8k-e132-evaluation"
ORIGINALS = ROOT / ".runtime/us8k-e132-sealed/originals"
OUT = ROOT / "research/data/posthoc-yamnet-window-peaks"
RELEASE_SHA = "c9476f838a72df37ec40c0541faa86ff618df74b08c41b15074f0ed900578bae"
TARGETS = {"car_horn": 302, "siren": 390}
THRESHOLD = 0.20
HOP = 7680
CONTEXT = 15600


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verified_json(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, "Digest mismatch: " + path.name)
    return json.loads(data)


def csv_bytes(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf8")


def collect():
    release = verified_json(E132 / "test-release.json", RELEASE_SHA)
    manifest = verified_json(E132 / "prediction-manifest.json", release["manifest_sha256"])
    preflight = verified_json(LOCAL / "preflight.json", manifest["preflight_sha256"])
    validation = verified_json(ROOT / "research/protocols/heldout-primary-label-e132-r1.json", release["protocol_sha256"])
    pins = validation["evidence_sha256"]
    train_method = "research/protocols/yamnet-embedding-transfer-e131-r2.json"
    frozen = verified_json(ROOT/train_method, pins[train_method])
    require(frozen["hashes"] == transfer.fingerprints(), "Preprocessing or model manifest changed")
    transfer.HP = frozen["hyperparameters"]
    require(transfer.HP["fixed_audio_gain"] == .75, "Input gain mismatch")
    source_method = "research/protocols/us8k-transfer-data-e130-r2.json"
    selection = verified_json(ROOT/source_method,pins[source_method])["selection_rows"]
    cohort = [r for r in selection if r["role"] == "test"]
    ids = [r["fsID"] for r in cohort]
    require(len(ids) == len(set(ids)) == 36 and set(ids) == set(preflight["sources"]) == set(manifest["prediction_sha256"]), "Cohort mismatch")
    sys.path.insert(0, str(ROOT/"backend"))
    from yamnet_backend import Yamnet
    model = Yamnet()
    require(model.names[302] == "Vehicle horn, car horn, honking" and model.names[390] == "Siren", "Class map mismatch")
    windows, peaks = [], {name: [] for name in TARGETS}
    for row in cohort:
        key, filename = row["fsID"], row["slice_file_name"]
        path = ORIGINALS / filename
        identity = preflight["sources"][key]
        require(transfer.sha(path) == identity["raw_sha256"], "Original changed: " + filename)
        signal = transfer.canonical_signal(path)
        require(hashlib.sha256(signal.tobytes()).hexdigest() == identity["pcm_sha256"], "Input PCM changed: " + filename)
        baseline = verified_json(LOCAL/"predictions"/(key+".json"), manifest["prediction_sha256"][key])
        scores = model.model(signal, training=False)[0].numpy()
        count = 1 + (max(0,len(signal)-CONTEXT) + HOP-1)//HOP
        require(scores.shape == (count,521) and baseline["patches"] == count, "Window count mismatch")
        require(np.isfinite(scores).all() and scores.min() >= 0 and scores.max() <= 1, "Invalid native scores")
        ident = dict(filename=filename, fsID=key, fold=row["fold"], primary_label=row["class"])
        for i, frame in enumerate(scores):
            windows.append(dict(**ident, window_index=i, start_seconds=i*HOP/16000,
                                padded_samples=max(0,i*HOP+CONTEXT-len(signal)),
                                **{name:float(frame[idx]) for name,idx in TARGETS.items()}))
        for name, idx in TARGETS.items():
            values = scores[:,idx]
            mean = float(np.float32(values.mean(dtype=np.float64)))
            np.testing.assert_allclose(mean, baseline["original"][name], rtol=1e-5, atol=1e-7)
            i = int(values.argmax())
            peak = float(values[i])
            peaks[name].append(dict(**ident, window_count=count, peak_score=peak, peak_window_index=i,
                                    peak_start_seconds=i*HOP/16000, peak_padded_samples=max(0,i*HOP+CONTEXT-len(signal)),
                                    reaches_0_20=int(peak >= THRESHOLD)))
    return windows, peaks


def main():
    windows, peaks = collect()
    summary = dict(analysis="post-hoc", threshold=THRESHOLD, comparator=">=", original_release_sha256=RELEASE_SHA,
                   source_clips=36, native_windows=len(windows), targets={})
    for target, rows in peaks.items():
        groups = {}
        for name, group in (("all",rows), ("target_primary",[r for r in rows if r["primary_label"] == target]),
                            ("other_primary",[r for r in rows if r["primary_label"] != target])):
            groups[name] = dict(clips=len(group), at_or_above=sum(r["reaches_0_20"] for r in group))
        summary["targets"][target] = groups
    files = {"windows.csv":csv_bytes(windows), **{name+"-peaks.csv":csv_bytes(rows) for name,rows in peaks.items()},
             "summary.json":(json.dumps(summary,indent=2)+"\n").encode()}
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        path = OUT/name
        if path.exists():
            require(path.read_bytes() == data, "Existing post-hoc output differs: "+name)
        else:
            with path.open("xb") as f:
                f.write(data)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
