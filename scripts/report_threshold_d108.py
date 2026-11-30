"""Independent read-only validation and aggregation of actual-score policy exports. No AI/audio."""
import argparse, csv, json, math, hashlib
from pathlib import Path
from collections import Counter, defaultdict

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    root=a.root.resolve();base=root/'research/data/threshold-d108';out=a.output
    if out.exists():raise FileExistsError('Choose a new report directory; evidence is immutable')
    def rows(path):
        with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
    expected={};excluded=Counter()
    for r in rows(root/'research/data/new-source-float-v053/windows.csv'):
        if int(r['artificial_zero_frames']):excluded[r['source_id']]+=1;continue
        expected[r['source_id'],int(r['input_end_frame'])]=(float(r['keras_siren_score']),float(r['keras_horn_score']))
    for sid,name,frames in [('city_mix','research/data/defaults-d90/scores.csv',1984500),('japan_chiba','research/data/japan-r98/japan_chiba/saved-scores.csv',971667),('japan_kyoto2','research/data/japan-r98/japan_kyoto2/saved-scores.csv',442370)]:
        for r in rows(root/name):
            if int(r['context_end_frame'])>frames:excluded[sid]+=1;continue
            expected[sid,int(r['context_end_frame'])]=(float(r['siren_score']),float(r['horn_score']))
    events=rows(base/'windows.csv');conditions=rows(base/'conditions.csv');grouped=defaultdict(list)
    for r in events:
        key=r['source_id'],int(r['input_end_frame']);assert key in expected,key
        s,h=expected[key];assert abs(float(r['siren_score'])-s)<1e-11 and abs(float(r['horn_score'])-h)<1e-11,'Export changed actual score beyond12-significant-digit serialization'
        assert math.isfinite(float(r['configured_envelope'])) and 0<=float(r['configured_envelope'])<=1
        grouped[r['source_id'],r['horn_threshold']].append(r)
    totals=defaultdict(Counter);categories=defaultdict(Counter);firsts={}
    for r in conditions:
        sid,t=r['source_id'],r['horn_threshold'];seq=grouped[sid,t];assert len(seq)==int(r['natural_windows']);assert int(r['excluded_padded_windows'])==excluded[sid]
        valid=[expected[sid,int(e['input_end_frame'])] for e in seq];assert sum(h>=float(t) for s,h in valid)==int(r['horn_windows_at_threshold']);assert sum(h>=float(t) or s>=.2 for s,h in valid)==int(r['combined_high_windows'])
        active=[e['policy_active']=='true' for e in seq];cues=sum(e['policy_cue']=='true' for e in seq);activations=sum(v and (i==0 or not active[i-1]) for i,v in enumerate(active));releases=sum(not v and i>0 and active[i-1] for i,v in enumerate(active))
        assert cues==int(r['policy_cues']) and activations==int(r['policy_activations']) and releases==int(r['releases']);assert int(r['activations_without_cue'])==activations-cues
        first=next((int(e['input_end_frame'])/44100 for e in seq if e['policy_active']=='true'),None);assert first is None and not r['first_policy_activation_input_seconds'] or first is not None and abs(first-float(r['first_policy_activation_input_seconds']))<1e-12
        firsts[sid,t]=first
        keys=['horn_windows_at_threshold','combined_high_windows','policy_activations','policy_cues','activations_without_cue','releases'];totals[t].update({k:int(r[k]) for k in keys});categories[r['category_metadata'],t].update({'source_entries':1,**{k:int(r[k]) for k in keys}})
    assert len(events)==len(expected)*2 and len(grouped)==len(conditions)==156
    advances=[firsts[sid,'0.20']-firsts[sid,'0.10'] for sid in {s for s,t in grouped} if firsts[sid,'0.20'] is not None and firsts[sid,'0.10'] is not None]
    report={'passed':True,'scope':'Independent CSV/score/window/policy-export consistency; metadata categories are not reviewed event labels','source_entries':len(conditions)//2,'natural_windows':len(expected),'excluded_padded_windows':sum(excluded.values()),'totals':dict(totals),'first_policy_input_advance_seconds_when_both':{'entries':len(advances),'earlier_entries':sum(x>0 for x in advances),'max':max(advances,default=None)},'new_AI_calls':0,'physical_audio_opened':False,'physical_microphone_opened':False,'classification_accuracy_available':False}
    out.mkdir(parents=True);(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    fields=['category_metadata','horn_threshold','source_entries','horn_windows_at_threshold','combined_high_windows','policy_activations','policy_cues','activations_without_cue','releases']
    with (out/'metadata-categories.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader()
        for (category,t),counts in sorted(categories.items()):w.writerow({'category_metadata':category,'horn_threshold':t,**counts})
    print(json.dumps(report,ensure_ascii=True))

if __name__=='__main__':main()
