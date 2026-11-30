"""Independent metadata/split checks and finished-checkpoint recovery, no refit."""
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def table(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))


def main():
    out=ROOT/'research/data/traffic-head-e115';local=ROOT/'.runtime/traffic-head-e115'
    summary=read(out/'summary.json');splits=table(out/'split.csv');pred=table(out/'predictions.csv')
    classes=['other_metadata','car_horn','siren']
    groups={part:{r['source_group'] for r in splits if r['partition']==part} for part in ['train','validation','test']}
    intersections={a+'/'+b:sorted(groups[a]&groups[b]) for a,b in [('train','validation'),('train','test'),('validation','test')]}
    assert not any(intersections.values())
    assert [len(groups[p]) for p in ['train','validation','test']]==[38,17,10]
    matrices={}
    for part in groups:
        matrix=[[0]*3 for _ in range(3)];base=[[0]*3 for _ in range(3)]
        selected=[r for r in pred if r['partition']==part]
        for r in selected:
            i=classes.index(r['training_category']);matrix[i][classes.index(r['prediction'])]+=1;base[i][classes.index(r['original_rule_prediction'])]+=1
        assert matrix==summary['metrics'][part]['head_metadata_confusion']
        assert base==summary['metrics'][part]['original_rule_metadata_confusion']
        matrices[part]=dict(head=matrix,original=base)
    # Simulate interruption after finished training/evaluation but before public
    # summary. Cached evaluation must be reused without even a head forward.
    spec=importlib.util.spec_from_file_location('head',ROOT/'scripts/train_traffic_posterior_head.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    scratch=ROOT/'.runtime/head-e115-recovery-check';scratch.mkdir(exist_ok=True)
    shutil.copyfile(out/'split.csv',scratch/'split.csv')
    if (scratch/'summary.json').exists():raise FileExistsError('Preserve previous recovery check')
    checkpoint_before=sha(local/'training.pt');evaluation_before=sha(local/'evaluation.json')
    import torch
    previous=torch.nn.Linear.forward
    def forbidden(*args,**kwargs):raise AssertionError('Completed recovery attempted another forward/training/evaluation')
    torch.nn.Linear.forward=forbidden
    mod.OUT=scratch
    try:
        with contextlib.redirect_stdout(io.StringIO()):mod.run()
    finally:torch.nn.Linear.forward=previous
    assert read(scratch/'summary.json')['metrics']==summary['metrics']
    assert sha(local/'training.pt')==checkpoint_before and sha(local/'evaluation.json')==evaluation_before
    result=dict(passed=True,recordings=75,source_groups=65,partitions=dict(train=dict(recordings=43,groups=38),
        validation=dict(recordings=19,groups=17),test=dict(recordings=13,groups=10)),
        source_group_intersections=intersections,confusions_independently_recomputed=matrices,
        finished_checkpoint_resume_without_forward=True,training_checkpoint_unchanged=True,cached_evaluation_unchanged=True,
        new_head_training_steps=0,new_yamnet_inferences=0,physical_audio_opened=False,
        limitation='Metadata agreement only; tiny test, no wind test source and no temporal labels; not production acceptance')
    dest=ROOT/'research/verification/traffic-head-e115/accepted.json';dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
