"""E115 exploratory weak-clip-label head on FROZEN original YAMNet posteriors.

This does NOT fine-tune YAMNet, use embeddings, or validate streaming events.
Only existing numerical score checkpoints are read; no model inference/audio IO.
"""
import argparse
import copy
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import time

os.environ['CUDA_VISIBLE_DEVICES']='-1'
os.environ['OMP_NUM_THREADS']='1'
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'research/data/new-source-float-v053'
LOCAL=ROOT/'.runtime/traffic-head-e115'
OUT=ROOT/'research/data/traffic-head-e115'
PROTOCOL=ROOT/'research/protocols/traffic-head-e115.json'
CLASSES=['other_metadata','car_horn','siren']


def encode_checkpoint(value,torch):
    # PyTorch1.13's restricted unpickler cannot read Python BINFLOAT metadata.
    # Preserve all doubles exactly as tensor scalars while keeping model and
    # optimizer tensors intact; never need unrestricted loading on resume.
    if isinstance(value,float):return {'__python_float__':torch.tensor(value,dtype=torch.float64)}
    if isinstance(value,dict):return {k:encode_checkpoint(v,torch) for k,v in value.items()}
    if isinstance(value,list):return [encode_checkpoint(v,torch) for v in value]
    if isinstance(value,tuple):return tuple(encode_checkpoint(v,torch) for v in value)
    return value


def decode_checkpoint(value):
    if isinstance(value,dict):
        if set(value)=={'__python_float__'}:return float(value['__python_float__'])
        return {k:decode_checkpoint(v) for k,v in value.items()}
    if isinstance(value,list):return [decode_checkpoint(v) for v in value]
    if isinstance(value,tuple):return tuple(decode_checkpoint(v) for v in value)
    return value


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.partial');tmp.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8');tmp.replace(p)
def csv_write(p,values):
    f=io.StringIO(newline='');w=csv.DictWriter(f,list(values[0]));w.writeheader();w.writerows(values)
    tmp=p.with_suffix(p.suffix+'.partial');tmp.write_text(f.getvalue(),encoding='utf-8');tmp.replace(p)


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve existing head protocol/split')
    import numpy as np
    sources=read(BASE/'sources.json')
    partitions={};group_partitions={};features=[];manifest=[];input_hashes={}
    for source in sources:
        part='train' if int(source['fold'])<=3 else 'validation' if source['fold']=='4' else 'test'
        old=group_partitions.setdefault(source['source_group'],part)
        if old!=part:raise ValueError('Source group crosses partitions; refuse fitting')
        partitions[source['id']]=part
        file=ROOT/'experiments/new-source-float-v053/checkpoints'/(source['id']+'.npz')
        input_hashes[source['id']]=sha(file)
        with np.load(file,allow_pickle=False) as cp:
            x=cp['keras'];meta=json.loads(str(cp['rows_json']))
            if str(cp['source_sha256'])!=source['sha256'] or x.shape!=(10,521):raise ValueError('Invalid original score checkpoint')
            indices=[i for i,r in enumerate(meta) if r['artificial_zero_frames']==0]
            if len(indices)!=9:raise ValueError('Natural contexts required')
            natural=x[indices]
            if not np.isfinite(natural).all() or np.any((natural<0)|(natural>1)):raise ValueError('Invalid original posteriors')
            features.append(np.concatenate([natural.mean(axis=0),natural.max(axis=0)]).astype(np.float32))
        category=source['category'];label=category if category in CLASSES else 'other_metadata'
        manifest.append(dict(source_id=source['id'],source_group=source['source_group'],fold=source['fold'],partition=part,
            category_metadata=category,training_category=label,source_sha256=source['sha256'],label_kind='ESC clip metadata; no verified temporal/multilabel annotation'))
    LOCAL.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(LOCAL/'features.npz',features=np.stack(features))
    csv_write(OUT/'split.csv',manifest)
    write(PROTOCOL,dict(purpose='Small exploratory classifier workflow after E113/E114 current EfficientAT configurations showed no deployment-ready short-context advantage; not a final model ranking',
        model='Linear1042→3 softmax head on mean+max of nine saved521-class original YAMNet posterior vectors per5s clip',
        original_yamnet_weights='Frozen, unmodified. This is posterior transfer, not embedding transfer or end-to-end fine-tuning.',
        classes=CLASSES,split='ESC official folds1/2/3 train,4 validation,5 test, source-group disjoint checked before fitting',
        known_exposure='All75 clips already explored in prior research. Test is held out from THIS head fitting/validation only, not a pristine project-wide confirmatory holdout. Unknown original AudioSet pretraining overlap.',
        label_limits='Single ESC clip category; other_metadata means engine/rain/wind metadata, not verified absence of siren/horn. No event recall/FPR/FNR or road accuracy.',
        hyperparameters=dict(seed=20261201,optimizer='Adam',learning_rate=.01,l2=.01,batch='all training clips',max_steps=500,evaluate_every=10,patience_evaluations=8,improvement_minimum=1e-6),
        normalization='Training-only feature mean/std, std floor0.05. Save with checkpoint; no validation/test normalization fit.',
        sample_weight='Inverse training recordings per source group, then inverse total training group-weight per metadata class; mean-normalized. Validation ordinary clip cross entropy.',
        selection='Lowest validation cross entropy. No hyperparameter/threshold search. Test evaluated once only after best validation checkpoint chosen; preserve failure, never overwrite finished run.',
        reference='Original YAMNet maximum target scores across same9 natural windows, >=0.20 then larger target score, else other_metadata',
        evaluation='Clip-metadata confusion counts and agreement, not event detection accuracy. Test very small and incompletely representative; no production replacement.',
        resources='One CPU thread;3130-ish parameters do not justify GPU allocation. No new YAMNet inference or audio IO.',
        checkpoints='Atomic local torch checkpoint every10 steps and finished flag; contains optimizer/current/best state and normalization; resume identical protocol only',
        hashes=dict(script=sha(Path(__file__)),sources=sha(BASE/'sources.json'),features=sha(LOCAL/'features.npz'),split=sha(OUT/'split.csv')),
        original_score_checkpoint_hashes=input_hashes,physical_audio_opened=False,default_backend_changed=False))
    print('Frozen E115 source-group split and cached posterior features; no training yet')


def run():
    protocol=read(PROTOCOL)
    actual=dict(script=sha(Path(__file__)),sources=sha(BASE/'sources.json'),features=sha(LOCAL/'features.npz'),split=sha(OUT/'split.csv'))
    if protocol['hashes']!=actual:
        amendment=read(ROOT/'research/verification/traffic-head-e115/recovery-format.json')
        if (amendment['protocol_sha256']!=sha(PROTOCOL) or amendment['original_script_sha256']!=protocol['hashes']['script']
            or amendment['recovery_script_sha256']!=actual['script'] or not all(actual[k]==protocol['hashes'][k] for k in actual if k!='script')
            or not (LOCAL/'training-safe.pt').is_file()):
            raise ValueError('Frozen head inputs/code changed')
    if (OUT/'summary.json').exists():
        if read(OUT/'summary.json').get('complete'):print('Completed head experiment retained; no refitting/test re-evaluation');return
    for source,expected in protocol['original_score_checkpoint_hashes'].items():
        if sha(ROOT/'experiments/new-source-float-v053/checkpoints'/(source+'.npz'))!=expected:raise ValueError('Original posterior checkpoint changed')
    import numpy as np
    import torch
    torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.manual_seed(20261201)
    with np.load(LOCAL/'features.npz',allow_pickle=False) as z:x=z['features'].copy()
    with (OUT/'split.csv').open(encoding='utf-8',newline='') as f:manifest=list(csv.DictReader(f))
    partitions={p:[i for i,r in enumerate(manifest) if r['partition']==p] for p in ('train','validation','test')}
    for p,indices in partitions.items():
        if not indices or set(CLASSES)!=set(manifest[i]['training_category'] for i in indices):raise ValueError('All3 metadata classes required in each partition')
    means=x[partitions['train']].mean(axis=0);std=np.maximum(x[partitions['train']].std(axis=0),.05)
    normalized=torch.from_numpy((x-means)/std)
    labels=torch.tensor([CLASSES.index(r['training_category']) for r in manifest],dtype=torch.long)
    train=partitions['train'];valid=partitions['validation'];test=partitions['test']
    group_count={g:sum(manifest[i]['source_group']==g for i in train) for g in {manifest[i]['source_group'] for i in train}}
    initial=np.array([1/group_count[manifest[i]['source_group']] for i in train])
    class_total={c:sum(initial[j] for j,i in enumerate(train) if manifest[i]['training_category']==c) for c in CLASSES}
    weights=np.array([initial[j]/class_total[manifest[i]['training_category']] for j,i in enumerate(train)],dtype=np.float32)
    weights/=weights.mean();weights=torch.from_numpy(weights)
    head=torch.nn.Linear(1042,3)
    optimizer=torch.optim.Adam(head.parameters(),lr=.01)
    checkpoint=LOCAL/'training-safe.pt'
    start=0;best_loss=float('inf');best_state=None;best_step=0;no_improvement=0;history=[];training_complete=False
    if checkpoint.exists():
        saved=decode_checkpoint(torch.load(checkpoint,map_location='cpu',weights_only=True))
        if saved['protocol_sha256']!=sha(PROTOCOL):raise ValueError('Refuse incompatible training resume')
        head.load_state_dict(saved['current']);optimizer.load_state_dict(saved['optimizer'])
        start=saved['step'];best_loss=saved['best_loss'];best_state=saved['best'];best_step=saved['best_step'];no_improvement=saved['no_improvement'];history=saved['history']
        training_complete=saved['finished_training']
    begin=time.perf_counter();cpu_begin=time.process_time();deadline=time.monotonic()+120
    step=start
    for step in range(start+1,start+1 if training_complete else 501):
        head.train();optimizer.zero_grad()
        ce=torch.nn.functional.cross_entropy(head(normalized[train]),labels[train],reduction='none')
        objective=(ce*weights).mean()+.01*sum(p.square().sum() for p in head.parameters())
        objective.backward();optimizer.step()
        if step%10==0:
            head.eval()
            with torch.no_grad():loss=float(torch.nn.functional.cross_entropy(head(normalized[valid]),labels[valid]))
            history.append(dict(step=step,train_objective=float(objective),validation_cross_entropy=loss))
            if loss<best_loss-1e-6:best_loss=loss;best_state=copy.deepcopy(head.state_dict());best_step=step;no_improvement=0
            else:no_improvement+=1
            saved=dict(protocol_sha256=sha(PROTOCOL),current=head.state_dict(),optimizer=optimizer.state_dict(),step=step,
                best=best_state,best_loss=best_loss,best_step=best_step,no_improvement=no_improvement,history=history,
                means=torch.from_numpy(means),std=torch.from_numpy(std),classes=CLASSES,finished_training=no_improvement>=8 or step==500)
            tmp=checkpoint.with_suffix('.partial');torch.save(encode_checkpoint(saved,torch),tmp);tmp.replace(checkpoint)
            csv_write(OUT/'learning.csv',history)
            if saved['finished_training']:break
            if time.monotonic()>deadline:raise TimeoutError('120s bounded fitting; optimizer/checkpoint retained for resume')
    # Once fitting is finished, test access occurs here only. The completion
    # file prevents another normal invocation from fitting/testing again.
    head.load_state_dict(best_state);head.eval()
    evaluation=LOCAL/'evaluation.json'
    if evaluation.exists():
        stored=read(evaluation)
        trusted=[sha(checkpoint)]
        # Original evaluation was made before the lossless storage migration.
        legacy=LOCAL/'training.pt'
        if legacy.is_file():trusted.append(sha(legacy))
        if stored['protocol_sha256']!=sha(PROTOCOL) or stored['checkpoint_sha256'] not in trusted:
            raise ValueError('Refuse evaluation from different head/checkpoint')
        probabilities=np.asarray(stored['probabilities'],dtype=np.float32)
    else:
        with torch.no_grad():probabilities=torch.softmax(head(normalized),dim=-1).numpy()
        write(evaluation,dict(protocol_sha256=sha(PROTOCOL),checkpoint_sha256=sha(checkpoint),probabilities=probabilities.tolist()))
    predictions=[];metrics={}
    for partition,indices in partitions.items():
        matrix=[[0]*3 for _ in range(3)];base_matrix=[[0]*3 for _ in range(3)]
        for i in indices:
            pred=int(probabilities[i].argmax());truth=int(labels[i]);matrix[truth][pred]+=1
            siren=float(x[i,521+390]);horn=float(x[i,521+302])
            base=0 if max(siren,horn)<.2 else 2 if siren>=horn else 1
            base_matrix[truth][base]+=1
            predictions.append(dict(**manifest[i],prediction=CLASSES[pred],original_rule_prediction=CLASSES[base],
                other_metadata_score=float(probabilities[i,0]),car_horn_score=float(probabilities[i,1]),siren_score=float(probabilities[i,2]),
                score_semantics='Experimental clip head softmax, not calibrated event probability',original_max_siren=siren,original_max_car_horn=horn))
        metrics[partition]=dict(recordings=len(indices),source_groups=len({manifest[i]['source_group'] for i in indices}),
            head_metadata_confusion=matrix,original_rule_metadata_confusion=base_matrix,
            head_metadata_agreement=sum(matrix[j][j] for j in range(3))/len(indices),
            original_rule_metadata_agreement=sum(base_matrix[j][j] for j in range(3))/len(indices),
            category_counts={c:sum(manifest[i]['category_metadata']==c for i in indices) for c in sorted({r['category_metadata'] for r in manifest})})
    csv_write(OUT/'predictions.csv',predictions)
    write(OUT/'summary.json',dict(complete=True,kind='Exploratory frozen YAMNet posterior transfer head; clip metadata only',
        parameters=sum(p.numel() for p in head.parameters()),best_step=best_step,training_steps=step,best_validation_cross_entropy=best_loss,
        this_invocation_training_wall_seconds=time.perf_counter()-begin,this_invocation_cpu_seconds=time.process_time()-cpu_begin,
        classes=CLASSES,metrics=metrics,source_group_intersections=[],features=1042,
        original_yamnet_weights_changed=False,new_yamnet_inferences=0,physical_audio_opened=False,default_backend_changed=False,
        event_detection_accuracy=None,event_false_positive_rate=None,event_miss_rate=None,acoustic_response=None,
        limitations=protocol['label_limits']+' '+protocol['known_exposure'],protocol_sha256=sha(PROTOCOL),
        local_checkpoint_sha256=sha(checkpoint),checkpoint_distributed=False))
    print(json.dumps(read(OUT/'summary.json'),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
    prepare() if a.action=='prepare' else run()
