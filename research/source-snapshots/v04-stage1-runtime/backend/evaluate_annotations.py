"""从人工核实的二元标注计算检出/误报；不把输出音量当成声音类别。"""
import argparse
import csv
import json
from pathlib import Path


def evaluate(path):
    counts={"TP":0,"FN":0,"FP":0,"TN":0}; excluded=0
    with path.open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            truth=row["target_present"].strip(); prediction=row["target_audible_in_output"].strip()
            if truth=="" or prediction=="": excluded+=1; continue
            if truth not in ("0","1") or prediction not in ("0","1"):
                raise ValueError("Labels must be 0, 1 or blank (excluded)")
            key={("1","1"):"TP",("1","0"):"FN",("0","1"):"FP",("0","0"):"TN"}[(truth,prediction)]
            counts[key]+=1
    def rate(a,b): return a/b if b else None
    return dict(counts=counts,excluded=excluded,
                detection_rate=rate(counts["TP"],counts["TP"]+counts["FN"]),
                false_positive_rate=rate(counts["FP"],counts["FP"]+counts["TN"]),
                precision=rate(counts["TP"],counts["TP"]+counts["FP"]),
                method="Human annotated audible target retention, not an automatic model classifier. Report sample selection, listening protocol, raters and denominators.")


if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("annotations",type=Path); args=p.parse_args()
    result=evaluate(args.annotations)
    out=args.annotations.with_suffix(".metrics.json"); out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
