"""Descriptive paired class ranking on the 36 saved validation clips only."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "research/verification/yamnet-embedding-transfer-e131-r2"
D = ROOT / "research/data/yamnet-embedding-transfer-e131-r2"
read = lambda path: json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    protocol = ROOT / "research/protocols/yamnet-embedding-transfer-e131-r2.json"
    assets = read(ROOT / "research/data/us8k-transfer-data-e130/validation-assets.json")
    proof = read(V / "features-train180-validation36.json")
    labels, original = [], []
    assert proof["passed"] and len(assets) == 36
    for row in assets:
        name = row["filename"]
        p = ROOT / ".runtime/us8k-e131-r2/features/validation" / (name + ".npz")
        assert sha(p) == proof["feature_sha256"]["validation/" + name]
        with np.load(p, allow_pickle=False) as saved:
            assert str(saved["source_sha256"]) == row["sha256"] and str(saved["protocol_sha256"]) == sha(protocol)
            labels.append(int(saved["class_id"]))
            original.append(saved["posterior"][[302, 390]])
    labels = np.asarray(labels)
    arrays = {"original": np.asarray(original)}
    report = {"protocol_sha256":sha(protocol), "heads":{}, "validation_only":True, "test_clips_read":0}
    for name in ("embedding", "posterior"):
        lockpath = D / (name + "-selection-lock.json")
        lock = read(lockpath)
        assert lock["complete"] and lock["protocol_sha256"] == sha(protocol)
        np.testing.assert_array_equal(labels, lock["validation_label_ids"])
        best = ROOT / lock["best_checkpoint_relative"]
        assert sha(best) == lock["best_checkpoint_sha256"] and sha(best.with_name("last.npz")) == lock["last_optimizer_sha256"]
        arrays[name] = np.asarray(lock["validation_scores"])[:, [1, 8]]
        report["heads"][name] = {k:lock[k] for k in ("best_epoch","stopped_epoch","best_checkpoint_sha256","last_optimizer_sha256","validation_macro_f1","validation_published_label_agreement")}
        report["heads"][name]["selection_lock_sha256"] = sha(lockpath)
    report["measure"] = "Post-selection descriptive validation AUC using the published primary label; 6 vs 30 per target, half credit for ties. Same source order; no event absence assumed."
    report["targets"] = {}
    for idx, (target, cls) in enumerate((("Horn",1),("Siren",8))):
        report["targets"][target] = {}
        for name, columns in arrays.items():
            yes, other = columns[labels == cls,idx], columns[labels != cls,idx]
            assert (len(yes),len(other)) == (6,30) and np.isfinite(columns).all()
            diff = yes[:, None] - other[None, :]
            wins, ties = int((diff > 0).sum()), int((diff == 0).sum())
            report["targets"][target][name] = dict(wins=wins,ties=ties,pairs=diff.size,auc=(wins+ties/2)/diff.size,median_target_score=float(np.median(yes)))
    content = (json.dumps(report,indent=2) + "\n").encode()
    dest = V / "validation-target-comparison-lock.json"
    if dest.exists():
        if dest.read_bytes() != content:
            raise ValueError("Existing lock differs")
    else:
        with dest.open("xb") as output:
            output.write(content)
    print(report["targets"])
    print(sha(dest))


if __name__ == "__main__":
    main()
