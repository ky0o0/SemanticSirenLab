"""Replay two confirmation policies on previously measured E135 window scores."""
import csv
import hashlib
import io
import json
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data/masking-e135"
OUT = ROOT / "research/data/mixed-confirmation-e139"
METHOD = ROOT / "research/protocols/mixed-confirmation-e139.json"
ENDS = tuple(range(15600, 123121, 7680))
MODELS = ("yamnet","mn04")
TARGETS = ("siren","car_horn")
RATIOS = ("-5","5","15")


def table(name):
    with (DATA/name).open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def save_rows(name, records):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, records[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    raw = buf.getvalue().encode()
    dest = OUT/name
    if dest.exists():
        if dest.read_bytes() != raw:
            raise ValueError("Preserve existing results: "+name)
    else:
        with dest.open("xb") as stream:
            stream.write(raw)


def replay(rows, label):
    ordered = sorted(rows,key=lambda r:int(r["read_frame"]))
    if tuple(int(r["read_frame"]) for r in ordered) != ENDS:
        raise ValueError("Incomplete or duplicate read endpoints")
    passed = [r["overlapping"]=="True" and float(r[label])>=.20 for r in ordered]
    hits = [end for end,hit in zip(ENDS,passed) if hit]
    pairs = [end for end,a,b in zip(ENDS[1:],passed,passed[1:]) if a and b]
    return len(hits), min(hits,default=None), min(pairs,default=None)


def summarize(rows):
    losses = [r for r in rows if r["one"] is not None and r["two"] is None]
    delays = [r["delay_ms"] for r in rows if r["two"] is not None]
    return dict(conditions=len(rows),source_ids=len({r["source_id"] for r in rows}),both=len(delays),
                one_only=len(losses),neither=sum(r["one"] is None for r in rows),
                ids_with_any_loss=len({r["source_id"] for r in losses}),
                lost_multiple_isolated=sum(r["hits"]>1 for r in losses),
                delay_min_ms=min(delays,default=None),delay_median_ms=median(delays) if delays else None,
                delay_max_ms=max(delays,default=None))


def main():
    for path,fingerprint in json.loads(METHOD.read_bytes())["inputs"].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=fingerprint:
            raise ValueError("Changed evidence: "+path)
    groups = defaultdict(list)
    for r in table("windows.csv"):
        if r["kind"] in ("mix","background"):
            groups[r["model"],r["target"],r["source_id"],r["short"],r["background"],r["ratio_db"],r["kind"]].append(r)
    result = []
    for r in table("source-crossings.csv"):
        for kind,col in (("mix","mixed_frame"),("background","control_frame")):
            key = (r["model"],r["target"],r["source_id"],r["short"],r["background"],r["ratio_db"],kind)
            hits,one,two = replay(groups.pop(key),r["target"])
            if (one-32000 if one is not None else None) != (int(r[col]) if r[col] else None):
                raise ValueError("Single-window baseline changed")
            result.append(dict(model=r["model"],target=r["target"],source_id=r["source_id"],short=r["short"],
                               background=r["background"],ratio_db=r["ratio_db"],kind=kind,hits=hits,
                               one=one,two=two,delay_ms=(two-one)/16 if two is not None else None))
    if groups or len(result)!=384:
        raise ValueError("Incomplete or duplicated paired cohort")
    stats = []
    for model,target,kind in product(MODELS,TARGETS,("mix","background")):
        selected = [r for r in result if (r["model"],r["target"],r["kind"])==(model,target,kind)]
        strata = [("all","all",selected)] + [
            ("duration",size,[r for r in selected if r["short"]==flag])
            for size,flag in (("short","True"),("long","False"))
        ] + [(bg,ratio,[r for r in selected if (r["background"],r["ratio_db"])==(bg,ratio)])
             for bg,ratio in product(("city","crowd"),RATIOS)]
        for axis,level,subset in strata:
            expected = 48 if axis=="all" else 24 if axis=="duration" else 8
            if len(subset)!=expected:
                raise ValueError("Stratum missing")
            stats.append(dict(model=model,target=target,kind=kind,axis=axis,level=level,**summarize(subset)))
    OUT.mkdir(exist_ok=True)
    save_rows("conditions.csv",result)
    save_rows("strata.csv",stats)
    for r in stats:
        if r["axis"]=="all" and r["kind"]=="mix":
            print(r)


if __name__ == "__main__":
    main()
