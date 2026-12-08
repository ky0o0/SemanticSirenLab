"""Bounded source inventory, no inference, playback or test-domain access."""
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/data/background-exposure-e140"
DATASET = "samples/dataset/manifest.json"
ESC = "samples/esc-targets-v053/manifest.json"
REVIEW = "research/data/review-e121/sources.json"
CATEGORIES = {"rain", "rain_negative", "wind", "engine", "urban_traffic", "crowd_conversation",
              "music", "bicycle_bell", "church_bells", "clock_alarm"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT/path).read_bytes())


def csv_rows(path):
    with (ROOT/path).open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def candidates():
    for manifest in (DATASET,ESC):
        for r in read(manifest)["clips"]:
            if r["category"] not in CATEGORIES or r.get("available") is False:
                continue
            if any(r.get(k) is True for k in ("manually_audited_target_presence","event_boundaries_verified","human_reviewed_in_this_project")):
                raise ValueError("Inspect potential annotation before estimating exposure")
            yield manifest,r,r["category"]
    for r in read(REVIEW):
        if r["original_metadata_class"] in {"NB","CN","SL","LV"} and r["original_split"]=="train":
            if r["target_truth"]!="unreviewed":
                raise ValueError("Inspect changed E121 review")
            yield REVIEW,r,r["original_metadata_class"]


def save(name,raw):
    path=OUT/name
    if path.exists():
        if path.read_bytes()!=raw: raise ValueError("Preserve existing evidence: "+name)
    else:
        with path.open("xb") as f: f.write(raw)


def main():
    forms=["research/data/review-e121/reviews-PENDING.csv","research/data/annotations-template.csv",
           "research/data/threshold-d108/review-candidates-UNREVIEWED.csv"]
    reviews, annotations, legacy = [csv_rows(p) for p in forms]
    if annotations or any(r["status"]!="pending" or r["present"] or r["coverage"] for r in reviews):
        raise ValueError("Changed annotation form needs review")
    if any(any(r[k] for k in ("reviewed_event_label","onset_seconds","offset_seconds")) for r in legacy):
        raise ValueError("Changed D108 annotations need review")
    by_hash={}
    manifest_counts=Counter()
    for manifest,r,category in candidates():
        local=r.get("file") or r["local_audio"]
        path=ROOT/local
        sha=digest(path)
        if sha!=r["sha256"]: raise ValueError("Source digest changed: "+local)
        info=sf.info(path)
        secs=info.frames/info.samplerate
        if not math.isclose(secs,r["seconds"],abs_tol=1e-6):
            raise ValueError("Duration changed: "+local)
        for key,value in (("frames",info.frames),("sample_rate",info.samplerate),("channels",info.channels)):
            if key in r and r[key]!=value: raise ValueError("Audio format differs: "+local)
        manifest_counts[manifest]+=1
        if sha in by_hash:
            entry=by_hash[sha]
            if entry["source_group"]!=r["source_group"]: raise ValueError("Ambiguous source alias")
        else:
            entry=dict(source_group=r["source_group"],sha256=sha,seconds=secs,frames=info.frames,
                       rate=info.samplerate,channels=info.channels,provenance=[])
            by_hash[sha]=entry
        entry["provenance"].append(dict(manifest=manifest,category=category,file=local,
            url=r.get("original_url") or r["source_url"],credit=r.get("author","Li et al., URTSED"),
            terms=r.get("license") or r["dataset_license"],source_terms=r.get("source_license"),
            license_url=r.get("license_url") or r.get("dataset_license_url")))
    rows=sorted(by_hash.values(),key=lambda x:(x["source_group"],x["sha256"]))
    maxima=defaultdict(float)
    for r in rows:
        maxima[r["source_group"]]=max(maxima[r["source_group"]],r["seconds"])
    seconds=math.fsum(r["seconds"] for r in rows)
    info=dict(method_sha256=digest(ROOT/"research/protocols/background-exposure-e140.json"),
              input_manifest_and_form_sha256={p:digest(ROOT/p) for p in (DATASET,ESC,REVIEW,*forms)},
              entries_by_manifest=dict(manifest_counts),unique_clip_bytes_count=len(rows),
              declared_groups=len(maxima),seconds_each_distinct_file_once=seconds,
              candidate_hours=seconds/3600,seconds_one_longest_per_group=math.fsum(maxima.values()),
              longest_local_file=max(r["seconds"] for r in rows),
              files_at_least_seconds={str(t):sum(r["seconds"]>=t for r in rows) for t in (30,60,300)},
              e121_pending_rows=len(reviews),d108_unreviewed_rows=len(legacy),
              reviewed_absent_hours={"siren":0,"car_horn":0,"both":0},field_alert_rate_per_hour=None,
              note="Bounded inventory of listed sources and review records only; group identity does not prove independence. Clip-duration sum is not continuous time.")
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,rows[0].keys(),lineterminator="\n");w.writeheader()
    for r in rows:
        w.writerow(dict(r,provenance=json.dumps(r["provenance"],ensure_ascii=False,sort_keys=True)))
    OUT.mkdir(exist_ok=True)
    save("background-files.csv",buf.getvalue().encode())
    save("summary.json",(json.dumps(info,indent=2)+"\n").encode())
    print(json.dumps({k:v for k,v in info.items() if "sha256" not in k}))


if __name__=="__main__":
    main()
