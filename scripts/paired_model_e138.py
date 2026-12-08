"""Source-paired analysis of frozen E135 outputs. No audio decoding or inference."""
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data/masking-e135"
OUT = ROOT / "research/data/paired-model-e138"
METHOD = ROOT / "research/protocols/paired-model-e138.json"
MODELS = ("yamnet", "mn04")
CELLS = ("both", "yamnet_only", "mn04_only", "neither")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_once(name, data):
    path = OUT / name
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("Existing output differs: " + name)
    else:
        with path.open("xb") as f:
            f.write(data)


def save_rows(name, rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    write_once(name, buf.getvalue().encode())


def read_times():
    windows = defaultdict(list)
    for r in read_csv(DATA / "windows.csv"):
        key = (r["source_id"], r["target"], r["kind"], r["background"], r["ratio_db"], r["model"])
        windows[key].append(r)
    times = {}
    for key, group in windows.items():
        if sorted(int(r["read_frame"]) for r in group) != list(range(15600,123121,7680)):
            raise ValueError("Incomplete or repeated original grid")
        times[key] = min((int(r["read_frame"])-32000 for r in group if r["overlapping"] == "True"
                          and float(r[key[1]]) >= .20), default=None)
    checked = {}
    for r in read_csv(DATA / "source-crossings.csv"):
        for kind, col in (("clean","clean_frame"),("mix","mixed_frame"),("background","control_frame")):
            bg, ratio = ("","") if kind == "clean" else (r["background"],r["ratio_db"])
            key = (r["source_id"],r["target"],kind,bg,ratio,r["model"])
            value = int(r[col]) if r[col] else None
            if times[key] != value or (key in checked and checked[key] != value):
                raise ValueError("Saved first crossing differs")
            checked[key] = value
    if checked != times or len(times) != 16*13*2:
        raise ValueError("First-crossing table incomplete")
    return times


def main():
    for path, digest in json.loads(METHOD.read_bytes())["inputs"].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest() != digest:
            raise ValueError("Changed E135 evidence: " + path)
    times = read_times()
    rows, groups, sources = [], defaultdict(list), defaultdict(list)
    for source, target, kind, bg, ratio in sorted({key[:-1] for key in times}):
        a,b = (times[source,target,kind,bg,ratio,model] for model in MODELS)
        outcome = {(True,True):"both",(True,False):"yamnet_only",(False,True):"mn04_only",(False,False):"neither"}[a is not None,b is not None]
        delta = (a-b)/16 if outcome == "both" else None
        row = dict(source_id=source,target=target,kind=kind,background=bg,ratio_db=ratio,
                   yamnet_frame=a,mn04_frame=b,outcome=outcome,yamnet_minus_mn04_ms=delta)
        rows.append(row)
        groups[target,kind,bg,ratio].append(row)
        if kind=="mix":
            sources[source,target].append(row)
    summary = []
    for (target,kind,bg,ratio),group in sorted(groups.items()):
        if len({r["source_id"] for r in group}) != len(group) or len(group)!=8:
            raise ValueError("Incomplete/duplicated source group")
        count = Counter(r["outcome"] for r in group)
        deltas = [r["yamnet_minus_mn04_ms"] for r in group if r["outcome"]=="both"]
        summary.append(dict(target=target,kind=kind,background=bg,ratio_db=ratio,source_ids=8,
                            **{k:count[k] for k in CELLS},mn04_earlier=sum(v>0 for v in deltas),
                            yamnet_earlier=sum(v<0 for v in deltas),tie=deltas.count(0)))
    source_rows = []
    for (source,target),group in sorted(sources.items()):
        if {(r["background"],r["ratio_db"]) for r in group} != set(product(("city","crowd"),("-5","5","15"))):
            raise ValueError("Missing paired background")
        count = Counter(r["outcome"] for r in group)
        source_rows.append(dict(source_id=source,target=target,**{k:count[k] for k in CELLS},
                                mn04_earlier=sum((r["yamnet_minus_mn04_ms"] or 0)>0 for r in group),
                                neither_all_six=count["neither"]==6))
    OUT.mkdir(exist_ok=True)
    save_rows("paired-conditions.csv",rows)
    save_rows("strata.csv",summary)
    save_rows("by-source.csv",source_rows)
    print(f"{len(rows)} paired conditions; {len(summary)} strata; {len(source_rows)} sources")


if __name__ == "__main__":
    main()
