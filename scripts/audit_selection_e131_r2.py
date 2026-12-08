"""Recompute held-in validation metrics from saved checkpoints without running YAMNet."""
import hashlib
import json
import os
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".runtime/us8k-e131-r2"
RESULTS = ROOT / "research/data/yamnet-embedding-transfer-e131-r2"
VERIFY = ROOT / "research/verification/yamnet-embedding-transfer-e131-r2"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def audit():
    method = ROOT / "research/protocols/yamnet-embedding-transfer-e131-r2.json"
    protocol_hash = digest(method)
    proof = read(VERIFY / "features-train180-validation36.json")
    check(proof["protocol_sha256"] == protocol_hash and proof["passed"], "Paired features unverified")
    hp = read(method)["hyperparameters"]
    heads = {}
    original = {}
    for head in ("embedding", "posterior"):
        lock = read(RESULTS / (head + "-selection-lock.json"))
        folder = LOCAL / "heads" / head
        check(lock["protocol_sha256"] == protocol_hash and lock["best_checkpoint_sha256"] == digest(folder / "best.npz")
              and lock["last_optimizer_sha256"] == digest(folder / "last.npz"), "Checkpoint fingerprint differs")
        features, labels = {}, {}
        for role in ("train", "validation"):
            files = read(ROOT / f"research/data/us8k-transfer-data-e130/{role}-assets.json")
            values, published = [], []
            for item in files:
                key = role + "/" + item["filename"]
                path = LOCAL / "features" / (key + ".npz")
                check(digest(path) == proof["feature_sha256"][key], "Saved feature changed")
                with np.load(path, allow_pickle=False) as data:
                    values.append(data[head])
                    published.append(int(item["filename"].split("-")[1]))
            features[role] = np.asarray(values, dtype=np.float64)
            labels[role] = np.asarray(published)
        with np.load(folder / "best.npz", allow_pickle=False) as best, np.load(folder / "last.npz", allow_pickle=False) as last:
            check(str(best["protocol_sha256"]) == str(last["protocol_sha256"]) == protocol_hash, "Protocol mismatch")
            np.testing.assert_array_equal(best["mean"], features["train"].mean(axis=0))
            np.testing.assert_array_equal(best["std"], np.maximum(hp["standard_deviation_floor"], features["train"].std(axis=0)))
            for k in ("w", "b"):
                np.testing.assert_array_equal(best[k], last["best_" + k])
            history = read(RESULTS / (head + "-history.json"))
            check(json.loads(str(last["history_json"])) == history and len(history) == int(last["step"]), "Incomplete optimizer history")
            best_epoch, low = 0, float("inf")
            for epoch, row in enumerate(history, 1):
                score = row["validation_balanced_crossentropy"]
                check(row["epoch"] == epoch, "History missing epoch")
                if score < low - hp["min_delta"]:
                    best_epoch, low = epoch, score
            check(best_epoch == lock["best_epoch"] == int(last["best_step"])
                  and len(history) == lock["stopped_epoch"] and (len(history)-best_epoch == hp["patience"] or len(history)==hp["max_epochs"]), "Invalid selection/early stop")
            logits = ((features["validation"] - best["mean"]) / best["std"]) @ best["w"] + best["b"]
        scores = np.exp(logits - np.logaddexp.reduce(logits, axis=1)[:, None])
        np.testing.assert_allclose(scores, lock["validation_scores"], rtol=1e-10, atol=1e-14)
        y = labels["validation"]
        np.testing.assert_array_equal(y, lock["validation_label_ids"])
        predicted = scores.argmax(axis=1)
        matrix = np.zeros((10, 10), int)
        np.add.at(matrix, (y, predicted), 1)
        correct = int(matrix.trace())
        macro_f1 = float(np.mean(2 * np.diag(matrix) / (matrix.sum(0) + matrix.sum(1))))
        log_loss = float(np.mean([-np.log(scores[y == c, c]).mean() for c in range(10)]))
        np.testing.assert_allclose([correct/len(y), macro_f1, log_loss],
                                   [lock["validation_published_label_agreement"], lock["validation_macro_f1"], lock["validation_balanced_crossentropy"]])
        heads[head] = dict(best_epoch=best_epoch, stopped_epoch=len(history), correct=correct, total=len(y),
                           macro_f1=macro_f1, balanced_crossentropy=log_loss, confusion_true_rows=matrix.tolist())
        if head == "posterior":
            for name, published_id, original_id in (("car_horn",1,302), ("siren",8,390)):
                subset = features["validation"][y == published_id, original_id]
                original[name] = dict(n=len(subset), median_clip_mean=float(np.median(subset)), min=float(subset.min()), max=float(subset.max()))
    report = dict(protocol_sha256=protocol_hash, passed=True, heads=heads, original_descriptive_scores_on_primary_target_labels=original,
                  selection_used_validation=True, test_audio_accessed=False, new_model_calls=0)
    dest = VERIFY / "selection-audit.json"
    data = (json.dumps(report, indent=2) + "\n").encode()
    if dest.exists():
        check(dest.read_bytes() == data, "Existing audit differs")
    else:
        with dest.open("xb") as output:
            output.write(data)
    for name, head in heads.items():
        print(name, {k:v for k,v in head.items() if k != "confusion_true_rows"}, "horn/siren", head["confusion_true_rows"][1][1], head["confusion_true_rows"][8][8])
    print(original)


if __name__ == "__main__":
    audit()
