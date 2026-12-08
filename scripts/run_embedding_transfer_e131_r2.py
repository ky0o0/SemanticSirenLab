"""Frozen E131 amendment. Train and validation only, with independent evidence gates."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import yamnet_embedding_transfer_e131 as base

ROOT = base.ROOT
PARENT = base.PROTOCOL
PARENT_SHA = "3d456a7e4033e558684d92916981f926e5b0df97134d3404593d546bbab476af"
METHOD = PARENT.with_name("yamnet-embedding-transfer-e131-r2.json")
DIGEST = METHOD.with_suffix(".sha256")
IDENTITY = ROOT / "research/verification/us8k-transfer-data-e130/identity-train180-val36.json"
PROOF = ROOT / "research/verification/yamnet-embedding-transfer-e131-r2/features-train180-validation36.json"
DEADLINE = datetime.fromisoformat("2026-12-03T06:00:00+09:00")


def require(value, message):
    if not value:
        raise ValueError(message)


def expected_method():
    require(base.sha(PARENT) == PARENT_SHA, "Parent protocol changed")
    method = base.protocol()
    method["hyperparameters"] = {**method["hyperparameters"], "fixed_audio_gain": 0.75}
    require("fixed0.8 gain" in method["inputs"], "Unknown parent gain")
    method["inputs"] = method["inputs"].replace("fixed0.8 gain", "fixed0.75 gain")
    data2 = ROOT / "research/protocols/us8k-transfer-data-e130-r2.json"
    require(base.read(data2)["selection_rows"] == base.read(ROOT / "research/protocols/us8k-transfer-data-e130-r1.json")["selection_rows"], "E130 cohort changed")
    identity = base.read(IDENTITY)
    require(identity["unique_source_ids"] == identity["unique_original_byte_hashes"] == 216, "Incomplete independent identity proof")
    evidence = [data2, IDENTITY, Path(__file__).resolve(), ROOT / "scripts/verify_paired_features_e131.py"]
    for ext in ("json", "csv"):
        evidence.append(ROOT / f"research/verification/yamnet-embedding-transfer-e131/range-rejection-216.{ext}")
    for role, total in (("train", 180), ("validation", 36)):
        record = identity["roles"][role]
        proof = IDENTITY.parent / f"{role}-progress-{total}.json"
        manifest = ROOT / f"research/data/us8k-transfer-data-e130/{role}-assets.json"
        require(record["complete"] and record["count"] == total and base.sha(proof) == record["proof_sha256"]
                and base.sha(manifest) == record["manifest_sha256"], "Role proof changed: " + role)
        evidence.extend([proof, manifest])
    method["revision"] = dict(parent_sha256=PARENT_SHA, reason="Authorized uniform input-gain change after retained r1 range failure.",
                              future_e132_fixed_audio_gain=0.75, test_audio_sealed=True,
                              provenance_sha256={p.relative_to(ROOT).as_posix(): base.sha(p) for p in evidence})
    return (json.dumps(method, indent=2, ensure_ascii=False) + "\n").encode()


def retain(path, data):
    if path.exists():
        require(path.read_bytes() == data, "Retain existing evidence: " + path.name)
    else:
        with path.open("xb") as output:
            output.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "preflight", "extract", "verify", "fit"])
    parser.add_argument("--role", choices=["train", "validation"])
    parser.add_argument("--head", choices=["embedding", "posterior"])
    args = parser.parse_args()
    require(datetime.now(timezone.utc) < DEADLINE, "Research deadline reached")
    payload = expected_method()
    digest = hashlib.sha256(payload).hexdigest()
    sidecar = (digest + "  " + METHOD.name + "\n").encode()
    if args.action == "freeze":
        retain(METHOD, payload)
        retain(DIGEST, sidecar)
        print(digest)
        return
    require(METHOD.read_bytes() == payload and DIGEST.read_bytes() == sidecar, "Frozen amendment or evidence changed")
    base.PROTOCOL = METHOD
    base.LOCAL = ROOT / ".runtime/us8k-e131-r2"
    base.OUT = ROOT / "research/data/yamnet-embedding-transfer-e131-r2"
    base.HP = {**base.HP, "fixed_audio_gain": 0.75}
    base.protocol()
    if args.action == "preflight":
        result = base.preflight()
        print("Inputs:", len(result["pcm_hashes"]), "maximum:", result["maximum_peak"])
    elif args.action == "extract" and args.role:
        base.extract(args.role)
    elif args.action == "verify":
        from verify_paired_features_e131 import main as verify
        verify(METHOD, base.LOCAL, PROOF)
    elif args.action == "fit" and args.head:
        proof = base.read(PROOF)
        require(proof["passed"] and proof["protocol_sha256"] == digest and proof["test_audio_accessed"] is False, "Missing independent feature verification")
        for role, total in (("train", 180), ("validation", 36)):
            keys = [role + "/" + row["slice_file_name"] for row in base.rows(role)]
            require(len(keys) == proof["roles"][role]["files"] == total, "Incomplete verified feature cohort")
            for key in keys:
                require(base.sha(base.LOCAL / "features" / (key + ".npz")) == proof["feature_sha256"][key], "Feature changed: " + key)
        base.fit(args.head)
    else:
        parser.error("Use --role for extract or --head for fit")


if __name__ == "__main__":
    main()
