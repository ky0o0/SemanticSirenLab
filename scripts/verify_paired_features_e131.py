"""Verify complete saved E131 paired features before fitting, offline without TensorFlow."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data/us8k-transfer-data-e130"
PROOFS = ROOT / "research/verification/us8k-transfer-data-e130"
LOCAL = ROOT / ".runtime/us8k-e131"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def patch_count(native_samples, rate):
    """Length after polyphase conversion, then official YAMNet right padding."""
    n = (native_samples * 16000 + rate - 1) // rate
    return 1 + (max(0, n - 15600) + 7679) // 7680


def verify_pair(frame_scores, frame_embeddings, posterior, embedding, expected):
    for frames, mean, width in ((frame_scores, posterior, 521), (frame_embeddings, embedding, 1024)):
        require(frames.shape == (expected, width) and mean.shape == (width,), "Frame/feature dimensions")
        require(frames.dtype == mean.dtype == np.float32 and np.isfinite(frames).all(), "Invalid feature values")
        rebuilt = np.add.reduce(frames, axis=0, dtype=np.float64) / expected
        require(np.array_equal(rebuilt.astype(np.float32), mean), "Clip mean differs from stored frames")
    require(np.all((frame_scores >= 0) & (frame_scores <= 1)), "Scores outside sigmoid range")


def main(method_path=ROOT / "research/protocols/yamnet-embedding-transfer-e131.json",
         local=LOCAL, destination=ROOT / "research/verification/yamnet-embedding-transfer-e131/features-train180-validation36.json"):
    method = sha(method_path)
    sources = read(ROOT / "research/protocols/us8k-transfer-data-e130-r2.json")["selection_rows"]
    preflight = read(local / "range-preflight.json")
    require(preflight["protocol_sha256"] == method and preflight["test_audio_accessed"] is False, "Preflight binding")
    feature_hashes = {}
    role_summary = {}
    for role, total in (("train",180), ("validation",36)):
        proof = read(PROOFS / f"{role}-progress-{total}.json")
        require(proof["passed"] and proof["invocation_complete"] and proof["current_verified_total"] == total, "Independent role proof")
        attempt = ROOT / proof["current_attempt"]
        require(sha(attempt) == proof["current_attempt_sha256"], "Acquisition attempt digest")
        assets = read(DATA / (role+"-assets.json"))
        selected = [s for s in sources if s["role"] == role]
        require(len(assets) == len(selected) == total and assets == read(attempt)["observed"], "Incomplete role manifest")
        folder = local / "features" / role
        expected_files = {s["slice_file_name"]+".npz" for s in selected}
        require({p.name for p in folder.glob("*.npz")} == expected_files, "Missing or unexpected feature files")
        frame_total = 0
        for asset, row in zip(assets,selected):
            name = row["slice_file_name"]
            key = role+"/"+name
            require(asset["filename"] == name and asset["role"] == role, "Manifest order or role")
            feature = folder / (name+".npz")
            with np.load(feature, allow_pickle=False) as cp:
                require(str(cp["protocol_sha256"]) == method and str(cp["source_sha256"]) == asset["sha256"]
                        and str(cp["pcm_sha256"]) == preflight["pcm_hashes"][key]
                        and int(cp["class_id"]) == int(row["classID"]), "Feature identity differs: "+key)
                count = patch_count(asset["frames"],asset["sample_rate"])
                verify_pair(cp["frame_scores"],cp["frame_embedding"],cp["posterior"],cp["embedding"],count)
                frame_total += count
            feature_hashes[key] = sha(feature)
        role_summary[role] = dict(files=total, patches=frame_total)
    require(set(feature_hashes) == set(preflight["pcm_hashes"]), "Unexpected preflight cohort")
    report = dict(passed=True, protocol_sha256=method, roles=role_summary, feature_sha256=feature_hashes,
                  new_model_calls=0, test_audio_accessed=False)
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = (json.dumps(report,indent=2)+"\n").encode()
    if destination.exists():
        require(destination.read_bytes()==content,"Retain historical audit")
    else:
        with destination.open("xb") as f:
            f.write(content)
    print(json.dumps(role_summary))


if __name__ == "__main__":
    main()
