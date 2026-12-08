"""One frozen E132 release. Validation check uses saved frames only."""
import argparse
import hashlib
import json
import os
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

import yamnet_embedding_transfer_e131 as transfer
import numpy as np
from development_guard import operate
from heldout_metrics_e132 import evaluate, index_unique

ROOT = transfer.ROOT
METHOD = ROOT / "research/protocols/heldout-primary-label-e132-r1.json"
METHOD_SHA = "ce27bcfff158a37aeba00e4e8b2e7777c8503a8b549df77a6adefa9ca7d116b4"
ACQUISITION = ROOT / "research/protocols/heldout-wav-acquisition-e132-r1.json"
ACQUISITION_SHA = "92558c5b08b902d3c092a423ee25576d01ecd35d360b791ca9174611c978db6f"
BYTE_AUDIT = ROOT / "research/verification/heldout-wav-acquisition-e132-r1/sealed-byte-audit.json"
LOCAL = ROOT / ".runtime/us8k-e132-evaluation"
AUDIO = ROOT / ".runtime/us8k-e132-sealed/originals"
OUT = ROOT / "research/data/heldout-primary-label-e132-r1"
RELEASE = OUT / "test-release.json"
HEADS = ("embedding", "posterior")
DEADLINE = datetime.fromisoformat("2026-12-05T06:00:00+09:00").timestamp()
TARGETS = {"car_horn": (1, 302), "siren": (8, 390)}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seal(path, value):
    payload = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        check(path.read_bytes() == payload, "Sealed artifact differs: " + path.name)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".partial")
    with temp.open("xb") as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    # Windows rename refuses to overwrite an existing destination.
    temp.rename(path)


def frozen_heads():
    check(sha(METHOD) == METHOD_SHA, "Evaluation protocol digest")
    protocol = read(METHOD)
    for name, digest in protocol["evidence_sha256"].items():
        check(sha(ROOT / name) == digest, "Frozen input changed: " + name)
    training = read(ROOT / "research/protocols/yamnet-embedding-transfer-e131-r2.json")
    check(training["hashes"] == transfer.fingerprints(), "Backbone manifest or preprocessing changed")
    transfer.HP = training["hyperparameters"]
    check(transfer.HP["fixed_audio_gain"] == 0.75, "Fixed gain")
    weights = {}
    for key in HEADS:
        path = ROOT / ".runtime/us8k-e131-r2/heads" / key / "best.npz"
        with np.load(path, allow_pickle=False) as cp:
            weights[key] = {k: cp[k].copy() for k in ("mean","std","w","b")}
    return weights


def summarize_frames(scores, embeddings, weights):
    check(scores.ndim == 2 and scores.shape[1] == 521 and len(scores) > 0
          and embeddings.shape == (len(scores),1024), "YAMNet frame dimensions")
    result = {"patches":len(scores), "logits":{}}
    for name, frames in (("embedding", embeddings), ("posterior", scores)):
        check(frames.dtype == np.float32 and np.isfinite(frames).all(), "Invalid feature frames")
        mean = frames.mean(axis=0, dtype=np.float64).astype(np.float32)
        w = weights[name]
        logits = ((mean.astype(np.float64) - w["mean"])/w["std"]) @ w["w"] + w["b"]
        check(logits.shape == (10,) and np.isfinite(logits).all(), "Invalid logits")
        result["logits"][name] = logits.tolist()
        if name == "posterior":
            result["original"] = {k:float(mean[idx]) for k, (_, idx) in TARGETS.items()}
    return result


def validation_check(weights):
    assets = read(ROOT / "research/data/us8k-transfer-data-e130/validation-assets.json")
    for i, asset in enumerate(assets):
        cache = ROOT / ".runtime/us8k-e131-r2/features/validation" / (asset["filename"] + ".npz")
        with np.load(cache, allow_pickle=False) as cp:
            row = summarize_frames(cp["frame_scores"],cp["frame_embedding"],weights)
        for name in HEADS:
            logits = np.array(row["logits"][name])
            scores = np.exp(logits - np.logaddexp.reduce(logits))
            lock = read(ROOT / f"research/data/yamnet-embedding-transfer-e131-r2/{name}-selection-lock.json")
            np.testing.assert_allclose(scores, lock["validation_scores"][i], rtol=1e-10, atol=1e-14)
    print("Saved validation frames reproduced both locked predictions for all", len(assets), "clips")


def verified_cohort():
    check(sha(ACQUISITION) == ACQUISITION_SHA, "Acquisition protocol digest")
    acquisition = read(ACQUISITION)
    for name, digest in acquisition["parent_sha256"].items():
        check(sha(ROOT/name) == digest, "Acquisition binding: " + name)
    rows = read(ROOT / "research/protocols/us8k-transfer-data-e130-r2.json")["selection_rows"]
    rows = [r for r in rows if r["role"] == "test"]
    check([{k:v for k,v in r.items() if k != "metadata_row_offset"} for r in acquisition["cohort"]] == rows, "Cohort mismatch")
    audit = read(BYTE_AUDIT)
    check(audit["protocol_sha256"] == ACQUISITION_SHA and len(rows) == len(audit["files"]) == audit["independently_verified"] == 36, "Incomplete independent proof")
    check(len(index_unique((r["fsID"], r) for r in rows)) == 36, "Repeated source")
    for r, a in zip(rows, audit["files"]):
        check((r["slice_file_name"],r["fsID"],r["fold"],r["expected_original_md5"]) ==
              (a["filename"],a["fsID"],a["fold"],a["md5"]) and a["expected_md5"] == a["md5"], "Original identity")
        raw = (AUDIO / a["filename"]).read_bytes()
        check(hashlib.sha256(raw).hexdigest() == a["sha256"] and hashlib.md5(raw).hexdigest() == a["md5"], "Original bytes changed")
    return rows, audit["files"]


def release(rows, predictions, manifest_path):
    expected = index_unique((r["fsID"], int(r["classID"])) for r in rows)
    maps = [index_unique((key, row["logits"][head]) for key,row in predictions.items()) for head in HEADS]
    results = evaluate(expected, *maps)
    results["macro_f1_embedding_minus_posterior"] = results["embedding"]["macro_f1"] - results["posterior"]["macro_f1"]
    reference = {}
    for target, (cls, _) in TARGETS.items():
        vals = [predictions[key]["original"][target] for key in expected if expected[key] == cls]
        reference[target] = dict(n=len(vals), median=float(np.median(vals)), minimum=min(vals), maximum=max(vals))
        for name in HEADS:
            cmrow = results[name]["confusion_true_rows"][cls]
            results[name].setdefault("target_matches",{})[target] = dict(correct=cmrow[cls], n=sum(cmrow))
    seal(RELEASE, dict(protocol_sha256=METHOD_SHA, manifest_sha256=sha(manifest_path), n=len(rows),
                       metrics=results, original_published_target_score_summaries=reference))


def run(weights, token):
    def guard():
        check(time.time() < DEADLINE and operate(ROOT,"renew",token=token)["ok"], "Time or lease limit")
    guard()
    if RELEASE.exists():
        print("Existing release retained")
        return
    failure = LOCAL / "failure.json"
    check(not failure.exists(), "Review preserved failure before another invocation")
    stage, current = "identity", None
    try:
        rows, originals = verified_cohort()
        stage = "all-source preflight"
        signals, identities = {}, {}
        for row, asset in zip(rows, originals):
            guard()
            current = row["fsID"]
            signal = transfer.canonical_signal(AUDIO / asset["filename"])
            signals[current] = signal
            identities[current] = dict(raw_sha256=asset["sha256"], pcm_sha256=hashlib.sha256(signal.tobytes()).hexdigest())
        method = dict(evaluation_sha256=METHOD_SHA, acquisition_sha256=ACQUISITION_SHA,
                      byte_audit_sha256=sha(BYTE_AUDIT), implementation_sha256=sha(Path(__file__)),
                      numpy_version=np.__version__, backbone_manifest_sha256=sha(ROOT/"vendor/yamnet-manifest.json"))
        seal(LOCAL/"preflight.json",dict(method=method, sources=identities, maximum_peak=max(float(np.abs(s).max()) for s in signals.values())))
        stage = "predictions"
        guard()
        paths = {}
        model = None
        for row in rows:
            guard()
            current = row["fsID"]
            binding = dict(method=method, fsID=current, **identities[current])
            path = LOCAL / "predictions" / (current+".json")
            paths[current] = path
            if path.exists():
                check(read(path)["binding"] == binding, "Saved prediction binding")
                continue
            if model is None:
                sys.path.insert(0,str(ROOT/"backend"))
                from yamnet_backend import Yamnet
                model = Yamnet()
            scores, embeddings, _ = model.model(signals[current], training=False)
            prediction = summarize_frames(scores.numpy(), embeddings.numpy(), weights)
            seal(path,dict(binding=binding, **prediction))
        guard()
        stage, current = "sealed predictions and release", None
        manifest = OUT / "prediction-manifest.json"
        seal(manifest,dict(method=method, preflight_sha256=sha(LOCAL/"preflight.json"),
                           prediction_sha256={key:sha(p) for key,p in paths.items()}))
        predictions = {key:read(p) for key,p in paths.items()}
        release(rows, predictions, manifest)
        print("Released",len(predictions),"paired predictions")
    except Exception as error:
        seal(failure,dict(stage=stage, source=current, error=type(error).__name__, reason=str(error), protocol_sha256=METHOD_SHA))
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["validate-implementation","score"])
    args = parser.parse_args()
    if args.mode == "validate-implementation":
        validation_check(frozen_heads())
    else:
        check(time.time() < DEADLINE, "Deadline reached")
        lease = operate(ROOT, "acquire",owner="e132-heldout-"+str(os.getpid()))
        check(lease["ok"], "Development lease unavailable")
        try:
            run(frozen_heads(), lease["token"])
        finally:
            check(operate(ROOT,"release",token=lease["token"])["ok"], "Unable to release lease")
