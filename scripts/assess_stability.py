"""运行完成≠实时稳定通过。只生成旁注，不改历史原始测量。"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rows=[]
for name in ('stability-v2','stability-passive-v3'):
    source=ROOT/'experiments'/name/'suite-status.json'
    if not source.exists():continue
    suite=json.loads(source.read_text())
    for run in suite['runs']:
        if 'summary' not in run:continue
        s=run['summary'];rows.append(dict(suite=name,minutes=run['minutes'],execution_completed=run.get('exit_code')==0,
            requests_complete=s.get('completed_blocks')==s.get('expected_blocks'),dropped_blocks=s.get('dropped_blocks'),crashes=s.get('crashes'),
            deadline_misses=s.get('deadline_misses'),simulated_queue_overflow_events=s.get('simulated_queue_overflow_events'),
            simulated_queue_capacity_criterion_met=s.get('simulated_queue_overflow_events')==0 and s.get('dropped_blocks')==0,
            hard_realtime_guarantee=False,physical_audio_tested=False))
out=ROOT/'experiments/quality-assessment.json'
out.write_text(json.dumps(dict(legacy_status_note='Historical passed means process exited zero, not zero deadline misses or queue overflows. See each measured counter.',assessments=rows),indent=2),encoding='utf-8')
print(json.dumps(rows))
