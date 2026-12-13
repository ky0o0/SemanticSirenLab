"""E141: compare one person's horn onset/offset annotations with YAMNet first threshold reads.

Post-hoc exploratory analysis. Reuses E136 window scores (E135 placement: source starts
at 32000 samples = 2.000 s in a 16 kHz stream). No model is run here.

Usage: python scripts/study_horn_onset_e141.py [annotations.csv] [e136-windows.csv] [out.csv]
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "research/data/horn-onset-e141"
ANN = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / "annotations.csv"
WIN = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "research/data/masking-stride-e136/windows.csv"
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else DATA / "onset-vs-crossing.csv"
START, SR, THRESHOLD = 32000, 16000, 0.20

ann = defaultdict(list)
meta = {}
for r in csv.DictReader(open(ANN, encoding="utf-8-sig")):
    fid = r["filename"].split("-")[0]
    meta[fid] = (int(r["clip_number"]), float(r["clip_duration_s"]), r["unsure"] == "1")
    if r["onset_s"]:
        ann[fid].append((float(r["onset_s"]), float(r["offset_s"])))

rows = defaultdict(list)
for r in csv.DictReader(open(WIN, encoding="utf-8")):
    if r["kind"] == "background":
        continue
    fid = r["source_id"].split(":")[1]
    cond = "clean" if r["kind"] == "clean" else f"{r['background']}{int(float(r['ratio_db'])):+d}"
    rows[(fid, cond)].append((int(r["read_frame"]), r["in_480_grid"] == "True",
                              r["overlaps"] == "True", float(r["car_horn"])))

out = []
for (fid, cond), ws in sorted(rows.items(), key=lambda k: (meta[k[0][0]][0], k[0][1] != "clean", k[0][1])):
    ws.sort()
    num, dur, unsure = meta[fid]
    onset = min((a for a, _ in ann[fid]), default=None)
    offset = max((b for _, b in ann[fid]), default=None)
    rec = dict(clip_number=num, source=fid, condition=cond, clip_duration_s=dur,
               annotator_unsure=int(unsure), annotated_onset_s=onset, annotated_offset_s=offset,
               max_score_overlap=round(max(s for _, _, o, s in ws if o), 4))
    for grid, keep in (("480ms", lambda g: g), ("160ms", lambda g: True)):
        first = next(((f - START) / SR for f, g, o, s in ws if keep(g) and o and s >= THRESHOLD), None)
        rec[f"first_cross_{grid}_s"] = first
        rec[f"delay_from_onset_{grid}_ms"] = None if first is None or onset is None else round((first - onset) * 1000)
        rec[f"cross_before_offset_{grid}"] = None if first is None or offset is None else int(first <= offset + 1e-9)
    out.append(rec)

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader()
    w.writerows(out)
print(f"{len(out)} source/condition rows -> {OUT}")
