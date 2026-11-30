"""Describe saved score span and censoring, not true event response or recovery."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def table(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def main():
    out=ROOT/'research/data/new-domain-e119'
    rows=table(out/'windows.csv')+table(out/'yamnet-derived-long.csv')
    keys=sorted({(r['source_id'],r['model'],r['condition']) for r in rows})
    result=[]
    for source,model,condition in keys:
        selected=sorted((r for r in rows if (r['source_id'],r['model'],r['condition'])==(source,model,condition)),key=lambda r:float(r['input_end_seconds']))
        times=[float(r['input_end_seconds']) for r in selected]
        for target in ['siren','car_horn']:
            for threshold in [.10,.20]:
                above=[float(r['input_end_seconds']) for r in selected if float(r[target+'_score'])>=threshold]
                result.append(dict(source_id=source,dominant_class_code=selected[0]['dominant_class_code'],model=model,condition=condition,
                    target=target,threshold=threshold,first_available_context_end=times[0],last_available_context_end=times[-1],
                    first_above_threshold=min(above) if above else '',last_above_threshold=max(above) if above else '',
                    above_threshold_contexts=len(above),at_first_available=bool(above and min(above)==times[0]),
                    at_last_available=bool(above and max(above)==times[-1]),
                    event_onset_verified=False,event_offset_verified=False,acoustic_response_measured=False))
    with (out/'score-span.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(result[0]),lineterminator='\n');writer.writeheader();writer.writerows(result)
    selected=[r for r in result if r['source_id']=='URTSED_006040' and r['target']=='car_horn' and r['threshold']==.2]
    print(json.dumps(dict(rows=len(result),example_first_preselected_HN=selected,scope='Threshold span on saved input-end clock. No semantic response/recovery time; first/last-available flags expose left/right censoring.'),indent=2))


if __name__=='__main__':main()
