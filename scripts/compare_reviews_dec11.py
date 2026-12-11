"""Compare original YAMNet file-mode decisions with the two human review exports."""
import csv
import hashlib
import json
from pathlib import Path

from review_gate_e121 import audit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/data/review-comparison-dec11"
PLAN = ROOT / "research/protocols/review-comparison-dec11.json"
TARGETS = ("car_horn", "siren")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def output(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def compare(study, sources, name):
    pack = ROOT / f".runtime/{study}-review-pack"
    reviews = records(OUT / "originals" / name)
    if study == "e121":
        audit(sources, reviews)
    expected = {(s["clip_id"], t) for s in sources for t in TARGETS}
    score_rows = records(pack / "sources-and-scores.csv")
    def index(rows):
        indexed = {(r["clip_id"], r["target"]): r for r in rows}
        if len(rows) != len(indexed) or set(indexed) != expected:
            raise ValueError(f"{study}: duplicate or missing clip/target")
        return indexed

    labels, scores = index(reviews), index(score_rows)
    output_rows = []
    for number, source in enumerate(sources, 1):
        saved = json.loads((pack / f"scores-{number:02d}.json").read_bytes())
        if study == "e121":
            identity = saved["binding"]["original_sha256"]
            exposure = source["project_exposure"]
        else:
            identity = saved["sha256"]
            exposure = "YAMNet-scored for E123 review preparation"
            assert saved["protocol"] == digest(ROOT / "research/protocols/e123-review-pack-dec10.json")
        assert identity == source["sha256"]
        for target in TARGETS:
            key = source["clip_id"], target
            label, entry = labels[key], scores[key]
            assert label["source_sha256"] == entry["source_sha256"] == identity
            assert label["source_group"] == entry["source_group"] == source["source_group"]
            assert label["protocol"] == ("e121-v1" if study == "e121" else "e123-review-dec10")
            assert label["reviewer"] and label["reviewed_utc"]
            values = [frame[target] for frame in saved["frames"]]
            assert len(values) == int(entry["window_count"]) and all(0 <= v <= 1 for v in values)
            peak = max(values)
            assert peak == float(entry["peak"])
            prediction = int(peak >= 0.20)
            if label["status"] == "uncertain":
                assert not label["present"]
                human, outcome = "uncertain", "uncertain"
            else:
                assert label["status"] == "verified" and label["coverage"] == "full_clip"
                human = label["present"]
                outcome = {("1", 1): "TP", ("1", 0): "FN", ("0", 1): "FP", ("0", 0): "TN"}[human, prediction]
            output_rows.append(dict(study=study.upper(), number=number, clip_id=key[0], target=target,
                                    source_sha256=identity, prior_exposure=exposure, human=human,
                                    window_count=len(values), peak=peak, predicted=prediction, outcome=outcome))
    return output_rows


def main():
    assert digest(PLAN) == PLAN.with_suffix(".sha256").read_text().split()[0]
    for path, expected in json.loads(PLAN.read_bytes())["inputs_sha256"].items():
        assert digest(ROOT / path) == expected
    first = json.loads((ROOT / "research/data/review-e121/sources.json").read_bytes())
    second = json.loads((ROOT / "research/data/japan-candidates-e123/sources.json").read_bytes())["clips"]
    assert (len(first), len(second)) == (27, 2)
    rows = compare("e121", first, "E121-reviews (1).csv") + compare("e123", second, "E123-reviews.csv")
    assert len({s["sha256"] for s in first + second}) == 29
    output("per-recording.csv", rows)
    output("uncertain.csv", [r for r in rows if r["human"] == "uncertain"])
    summaries = []
    for study in ("E121", "E123", "combined"):
        for target in TARGETS:
            group = [r for r in rows if r["target"] == target and study in (r["study"], "combined")]
            counts = {k: sum(r["outcome"] == k for r in group) for k in ("TP", "FP", "FN", "TN", "uncertain")}
            assert sum(counts.values()) == len(group)
            summaries.append(dict(study=study, target=target, clips=len(group), evaluated=len(group)-counts["uncertain"],
                                  human_positive=counts["TP"]+counts["FN"], human_negative=counts["FP"]+counts["TN"], **counts))
    output("counts.csv", summaries)


if __name__ == "__main__":
    main()
