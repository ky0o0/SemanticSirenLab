"""Audit the E130 acquisition manifests against the original index before fitting.

Accept only train/validation proof files. Compare original byte identities across
available roles without opening audio or accessing held-out test records on disk.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data/us8k-transfer-data-e130"
PROOFS = ROOT / "research/verification/us8k-transfer-data-e130"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit(proofs):
    protocol_path = ROOT / "research/protocols/us8k-transfer-data-e130-r2.json"
    protocol = read(protocol_path)
    index_path = ROOT / ".runtime/us8k-e126/urbansound8k_index_1.0.json"
    require(sha(index_path) == protocol["index_sha256"], "Original index digest differs")
    index = read(index_path)["clips"]
    roles = {}
    fsids = set()
    by_digest = defaultdict(list)
    for proof_path in proofs:
        proof = read(proof_path)
        role = proof["role"]
        require(role in ("train","validation") and role not in roles, "Unexpected or duplicate role")
        require(proof["passed"] and proof["protocol_sha256"] == sha(protocol_path), "Unverified or changed protocol")
        path = ROOT / proof["current_attempt"]
        require(path.parent == DATA and path.name.startswith(role+"-attempt-"), "Unexpected attempt path")
        require(sha(path) == proof["current_attempt_sha256"], "Producer / proof mismatch")
        attempt = read(path)
        require(attempt["role"] == role and attempt["test_audio_requested"] is False, "Role mismatch")
        records = [r for r in attempt["observed"] if r["status"] in {"verified_existing","acquired_exact_original"}]
        selected = [r for r in protocol["selection_rows"] if r["role"] == role]
        require(len(records) == proof["current_verified_total"] <= len(selected), "Cohort count mismatch")
        manifest_sha = None
        if attempt["complete"]:
            manifest = DATA / (role+"-assets.json")
            require(len(records) == len(selected) and read(manifest) == records, "E131 entry manifest differs")
            manifest_sha = sha(manifest)
        counts = Counter()
        for entry, row in zip(records, selected):
            name = row["slice_file_name"]
            source = "freesound:"+row["fsID"]
            require(entry["filename"] == name and entry["source_id"] == source and entry["role"] == role,
                    "Registered source, order or role differs")
            require(source not in fsids, "Repeated source ID within or across roles")
            fsids.add(source)
            require(index[Path(name).stem]["audio"] == ["audio/fold"+row["fold"]+"/"+name,entry["md5"]]
                    and entry["md5"] == row["expected_original_md5"], "Author index path / MD5 mismatch")
            counts[row["class"]] += 1
            by_digest[entry["sha256"]].append((role,name))
        require(dict(counts) == proof["published_class_counts"], "Class counts differ")
        roles[role] = dict(count=len(records), target_count=len(selected), complete=attempt["complete"],
                           manifest_sha256=manifest_sha, proof_sha256=sha(proof_path))
    duplicates = [items for items in by_digest.values() if len(items)>1]
    return dict(roles=roles, unique_source_ids=len(fsids), unique_original_byte_hashes=len(by_digest),
                repeated_original_bytes=duplicates, cross_role_repeated_bytes=sum(len({r for r,_ in group})>1 for group in duplicates),
                scope="Original-file byte identity only. Re-encoding, excerpts, sessions, authors and pretraining overlap are unresolved.",
                inspected_audio_files=0, model_calls=0, test_audio_accessed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("proof", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.proof)
    content = (json.dumps(result,indent=2)+"\n").encode()
    require(args.out.resolve().parent == PROOFS, "Use the existing verification directory")
    if args.out.exists():
        require(args.out.read_bytes() == content,"Existing evidence differs")
    else:
        with args.out.open("xb") as stream:
            stream.write(content)
    print(json.dumps(result))
