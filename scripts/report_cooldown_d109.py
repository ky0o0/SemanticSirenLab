"""Independent scalar export checks. No classifier, audio, third-party packages or devices."""
import argparse,csv,json,math
from pathlib import Path
from collections import defaultdict

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output
 if out.exists():raise FileExistsError('Choose a new independent report directory')
 base=a.root/'research/data/cooldown-d109';protocol=json.loads((a.root/'research/protocols/cooldown-d109.json').read_text(encoding='utf8'));scenarios={s['id']:s for s in protocol['scenarios']}
 def read(name):
  with (base/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
 grouped=defaultdict(list)
 for r in read('traces.csv'):
  sc=scenarios[r['scenario']];i=int(r['grid_index']);assert i not in sc['missing_indices'];assert int(r['input_frame'])==42998+i*21168
  assert float(r['scripted_siren_score'])==(.8 if i in sc['siren_high_indices'] else 0);assert float(r['scripted_horn_score'])==(.8 if i in sc['horn_high_indices'] else 0)
  assert 0<=float(r['music_factor'])<=1;assert int(r['notification_class_mask']) in [0,1,2,3];grouped[r['scenario'],r['policy']].append(r)
 policy=read('policies.csv');assert len(policy)==27
 for r in policy:
  seq=grouped[r['scenario'],r['policy']];assert len(seq)==int(r['observations']);assert sum(int(x['notification_class_mask'])!=0 for x in seq)==int(r['notification_commands'])
  baseline=grouped[r['scenario'],'production_shared8s'];assert [(x['active'],x['music_factor']) for x in seq]==[(x['active'],x['music_factor']) for x in baseline]
 echo=read('ideal-echo-boundaries.csv');assert len(echo)==18
 for r in echo:
  cue,phase=int(r['cue_frames']),int(r['cue_start_phase_frames']);start=44100+phase;end=start+cue+15435;resume=math.ceil(end/882)*882;discard=r['policy']=='research_discard_first_read'
  expected_retained=0 if discard else end-(resume-882);first=resume-882+(882 if discard else 0)+42998;offer=math.ceil(first/882)*882
  assert int(r['retained_tail_frames'])==expected_retained and int(r['first_fresh_window_end_frame'])==first and int(r['first_offer_read_end_frame'])==offer
  assert abs(float(r['ideal_context_unavailable_ms'])-(first-start)/44.1)<1e-9;assert abs(float(r['ideal_read_offer_unavailable_ms'])-(offer-start)/44.1)<1e-9
 current=[r for r in echo if r['policy']=='current_read_end_predicate'];default=[r for r in current if int(r['cue_frames'])==10584]
 report={'passed':True,'scope':'Synthetic policy commands and ideal read-clock equations only; not real event detection/miss rates or acoustic echo measurement','policy_conditions':27,'synthetic_observed_steps':len(read('traces.csv')),'same_ducking_trace_conditions':27,'ideal_echo_conditions':18,'current_ideal_pre_gate_end_frames_range':[min(int(r['retained_tail_frames']) for r in current),max(int(r['retained_tail_frames']) for r in current)],'default_cue_ideal_read_offer_unavailable_ms_range':[min(float(r['ideal_read_offer_unavailable_ms']) for r in default),max(float(r['ideal_read_offer_unavailable_ms']) for r in default)],'new_AI_calls':0,'physical_microphone_opened':False,'physical_audio_opened':False,'production_changes':0}
 out.mkdir(parents=True);(out/'independent.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report))

if __name__=='__main__':main()
