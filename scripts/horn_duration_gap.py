"""Frozen train/validation-only horn masking-by-duration description."""
import csv
import hashlib
import io
import json
import sys
from decimal import Decimal
from pathlib import Path

import yamnet_embedding_transfer_e131 as transfer
import numpy as np

ROOT = transfer.ROOT
METHOD = ROOT/"research/protocols/horn-duration-gap-r1.json"
OUT = ROOT/"research/data/horn-duration-gap-r1"
BINS = ("<200", "200-500", ">500")
HOPS = (480,240,160)
THRESHOLDS = (.20,.15,.10)


def save(name, rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf,fieldnames=rows[0],lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    p = OUT/name
    encoded = buf.getvalue().encode()
    if p.exists():
        if p.read_bytes() != encoded:
            raise ValueError("Existing data differs")
    else:
        with p.open("xb") as f:
            f.write(encoded)


def main():
    digest = transfer.sha(METHOD)
    if digest != "5084bcb4904e3927c1a10d297092f0ad661b72006b1f636458f29d66ad061b2c" or METHOD.with_suffix(".sha256").read_text().split()[0] != digest:
        raise ValueError("Frozen protocol mismatch")
    method = json.loads(METHOD.read_bytes())
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/"rates.csv").exists():
        raise FileExistsError("Completed study already exists")
    r2 = json.loads((ROOT/"research/protocols/yamnet-embedding-transfer-e131-r2.json").read_bytes())
    if transfer.fingerprints() != r2["hashes"] or r2["hyperparameters"]["fixed_audio_gain"] != .75:
        raise ValueError("Original model or PCM method changed")
    transfer.HP = r2["hyperparameters"]
    sys.path.insert(0,str(ROOT/"backend"))
    from yamnet_backend import Yamnet
    model = Yamnet()
    peaks, windows = [], []
    for c in method["cohort"]:
        if c["role"] not in ("train","validation"):
            raise ValueError("Invalid role")
        path = ROOT/".runtime/us8k-e130"/c["role"]/c["filename"]
        if hashlib.md5(path.read_bytes()).hexdigest() != c["md5"]:
            raise ValueError("Source mismatch")
        signal = transfer.canonical_signal(path)
        end = 16000+len(signal)
        padded = np.pad(signal,(16000,15600))
        grids = {h:[n for n in range(0,end,16*h) if n+15600>16000] for h in HOPS}
        scores = {}
        for n in sorted(set().union(*grids.values())):
            scores[n] = float(model.scores(padded[n:n+15600])[302])
            windows.append(dict(source=c["fsID"],role=c["role"],start_sample=n,overlap_samples=min(n+15600,end)-max(n,16000),score=scores[n]))
        ms = Decimal(c["occurrence_span_ms"])
        group = BINS[0] if ms < 200 else BINS[1] if ms <= 500 else BINS[2]
        for hop, starts in grids.items():
            peaks.append(dict(**c,group_ms=group,hop_ms=hop,windows=len(starts),peak=max(scores[n] for n in starts)))
    summary = []
    for role in ("train","validation","pooled"):
        for group in BINS:
            for hop in HOPS:
                subset = [r["peak"] for r in peaks if r["group_ms"]==group and r["hop_ms"]==hop and role in ("pooled",r["role"])]
                for t in THRESHOLDS:
                    hits = sum(v>=t for v in subset)
                    summary.append(dict(role=role,group_ms=group,hop_ms=hop,threshold=t,hits=hits,n=len(subset),fraction=hits/len(subset) if subset else "NA"))
    save("windows.csv",windows)
    save("source-peaks.csv",peaks)
    save("rates.csv",summary)
    print(len(windows),"windows;",len(peaks),"source/hop peaks")


if __name__ == "__main__":
    main()
