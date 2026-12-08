"""Approved E132 original-byte acquisition; no audio decoder or model imports."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode, urljoin

from development_guard import operate
from research_http_pacing import Pacer, DeferredUntil, next_allowed
from us8k_audio_probe_e128 import ROOT, asset_url, checked_row

METHOD = ROOT / "research/protocols/heldout-wav-acquisition-e132-r1.json"
PIN = "92558c5b08b902d3c092a423ee25576d01ecd35d360b791ca9174611c978db6f"
LOCAL = ROOT / ".runtime/us8k-e132-sealed"
WAV = LOCAL / "originals"
REPORTS = ROOT / "research/verification/heldout-wav-acquisition-e132-r1"
INDEX = ROOT / ".runtime/us8k-e126/urbansound8k_index_1.0.json"
PACER = Pacer(ROOT / ".runtime/us8k-e130/http-state.json")
END = datetime.fromisoformat("2026-12-04T06:00:00+09:00").timestamp()
META_URL = "https://datasets-server.huggingface.co/rows?"
MIB = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def save_json(path, record):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, indent=2)
        f.write("\n")


def digests(path):
    md5, sha = hashlib.md5(), hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        while chunk := f.read(65536):
            size += len(chunk)
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest(), size


def cohort():
    require(digests(METHOD)[1] == PIN and METHOD.with_suffix(".sha256").read_text().split()[0] == PIN, "Frozen protocol changed")
    spec = load(METHOD)
    for name, digest in spec["parent_sha256"].items():
        require(digests(ROOT / name)[1] == digest, "Frozen input changed: " + name)
    rows = spec["cohort"]
    index = load(INDEX)["clips"]
    require(len(rows) == len({r["fsID"] for r in rows}) == len({r["slice_file_name"] for r in rows}) == 36, "Incomplete cohort")
    for row in rows:
        name = row["slice_file_name"]
        require(Path(name).name == name and name.endswith(".wav") and row["role"] == "test" and row["fold"] in ("9","10"), "Invalid sealed role")
        require(index[name[:-4]]["audio"][1] == row["expected_original_md5"], "Author MD5 binding changed")
    return rows


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Requests:
    def __init__(self, token):
        self.token = token
        self.start = time.monotonic()
        self.count = 0
        self.opener = urllib.request.build_opener(NoRedirect())

    def get(self, url, cap):
        for _ in range(8):
            require(time.time()+21 < END and time.monotonic()-self.start < 595, "Invocation time bound")
            require(operate(ROOT, "renew", token=self.token)["ok"], "Lease unavailable")
            PACER.reserve()
            self.count += 1
            req = urllib.request.Request(url, headers={"User-Agent":"SemanticSirenLab noncommercial indoor research"})
            try:
                with self.opener.open(req, timeout=15) as response:
                    data = response.read(cap + 1)
            except urllib.error.HTTPError as error:
                with error:
                    if error.code == 429:
                        PACER.honor_429(error.headers)
                        raise DeferredUntil(PACER.read()["server_not_before_epoch"]) from None
                    if error.code in (301,302,303,307,308) and error.headers.get("Location"):
                        url, _ = asset_url({"src": urljoin(url, error.headers["Location"])})
                        continue
                    raise ValueError("HTTP " + str(error.code)) from None
            require(0 < len(data) <= cap, "Empty or oversized response")
            return data
        raise ValueError("Redirect limit")


def accept(row, requests, stamp):
    name = row["slice_file_name"]
    target = WAV / name
    if not target.exists():
        query = urlencode(dict(dataset="danavery/urbansound8K", config="default", split="train", offset=row["metadata_row_offset"], length=1))
        metadata = requests.get(META_URL + query, 512*1024)
        (LOCAL / (stamp+"-"+name+".metadata")).write_bytes(metadata)
        entry = checked_row(json.loads(metadata), row)
        url, _ = asset_url(entry["audio"])
        raw = requests.get(url, 8*MIB)
        temp = LOCAL / (stamp+"-"+name+".partial")
        with temp.open("xb") as f:
            f.write(raw)
        require(digests(temp)[0] == row["expected_original_md5"], "Author MD5 mismatch; original response retained separately")
        temp.rename(target)
    md5, sha, size = digests(target)
    require(md5 == row["expected_original_md5"], "Existing file differs from author index")
    return dict(filename=name, fsID=row["fsID"], fold=row["fold"], expected_md5=row["expected_original_md5"], md5=md5, sha256=sha, bytes=size)


def acquire(token):
    rows = cohort()
    REPORTS.mkdir(parents=True, exist_ok=True)
    final = REPORTS / "sealed-byte-audit.json"
    if final.exists():
        print("Completed receipt retained")
        return
    previous = sorted(REPORTS.glob("attempt-*.json"))
    previous_hashes = {}
    for path in previous:
        receipt = load(path)
        require(receipt["protocol_sha256"] == PIN, "Attempt protocol mismatch")
        for item in receipt["verified"]:
            previous_hashes[item["filename"]] = item["sha256"]
    if previous and load(previous[-1])["status"] == "failed":
        raise RuntimeError("Previous failure retained; no automatic retry")
    now = time.time()
    earliest, _ = next_allowed(PACER.read(), now)
    if earliest > now + 4.01:
        print("Deferred by existing ledger until", earliest)
        return
    WAV.mkdir(parents=True, exist_ok=True)
    require(all((WAV / name).is_file() for name in previous_hashes), "Previously verified file missing")
    requests = Requests(token)
    stamp = str(time.time_ns())
    out = dict(protocol_sha256=PIN, status="in_progress", verified=[], test_decodes=0, feature_extractions=0, scores=0)
    try:
        for row in rows:
            out["current_filename"] = row["slice_file_name"]
            record = accept(row, requests, stamp)
            require(previous_hashes.get(record["filename"],record["sha256"]) == record["sha256"], "Previous SHA-256 mismatch")
            out["verified"].append(record)
        require(operate(ROOT, "assert", token=token)["ok"], "Lease unavailable for final audit")
        originals = load(INDEX)["clips"]
        checked = []
        require(set(f.name for f in WAV.iterdir()) == {r["slice_file_name"] for r in rows}, "Sealed inventory differs")
        for row, first in zip(rows,out["verified"]):
            name = row["slice_file_name"]
            md5, sha, size = digests(WAV / name)
            require(name == first["filename"] and md5 == originals[name[:-4]]["audio"][1] == first["md5"]
                    and sha == first["sha256"] and size == first["bytes"], "Independent byte audit failed")
            checked.append(first)
        save_json(final,dict(protocol_sha256=PIN, independently_verified=len(checked), files=checked, test_decodes=0, feature_extractions=0, scores=0))
        out["status"] = "complete"
    except DeferredUntil as deferred:
        out.update(status="deferred", not_before_epoch=deferred.epoch)
    except Exception as error:
        reason = str(error) if type(error) is ValueError and "http" not in str(error).lower()[:4] and "://" not in str(error) else type(error).__name__
        if isinstance(error,ValueError) and str(error).startswith("HTTP "):
            reason = str(error)
        out.update(status="failed", reason=reason[:180])
    out["invocation_requests"] = requests.count
    save_json(REPORTS / ("attempt-"+stamp+".json"),out)
    print(out["status"], "MD5 verified", len(out["verified"]), "requests", requests.count, out.get("reason",""), out.get("not_before_epoch",""), flush=True)
    if out["status"] == "failed":
        raise SystemExit(2)


if __name__ == "__main__":
    if time.time() >= END:
        raise SystemExit("Deadline reached")
    lease = operate(ROOT,"acquire",owner="sealed-e132-"+str(os.getpid()))
    require(lease["ok"], "Development lease unavailable")
    try:
        acquire(lease["token"])
    finally:
        require(operate(ROOT,"release",token=lease["token"])["ok"], "Lease release failed")
