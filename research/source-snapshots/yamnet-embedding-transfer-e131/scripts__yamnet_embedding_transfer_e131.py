"""Independent ten-class linear heads: official1024 embedding vs521 posterior.

This is published primary-clip-label transfer, not field-event detection. Never
changes the original model/default App. Test audio/features are unavailable here.
"""
import argparse,hashlib,json,math,os,sys,time
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='-1')
from us8k_metadata_e126 import ROOT,read,write,sha

PROTOCOL=ROOT/'research/protocols/yamnet-embedding-transfer-e131.json'
OUT=ROOT/'research/data/yamnet-embedding-transfer-e131'
LOCAL=ROOT/'.runtime/us8k-e131'
HP=dict(seed=20261201,learning_rate=.01,l2=.001,max_epochs=1000,patience=50,min_delta=.00001,
        beta1=.9,beta2=.999,epsilon=1e-8,standard_deviation_floor=.001,fixed_audio_gain=.8,checkpoint_every=25)


def fingerprints():
    names=['scripts/yamnet_embedding_transfer_e131.py','backend/yamnet_backend.py',
           'research/protocols/us8k-transfer-data-e130-r1.json']
    result={n:sha(ROOT/n) for n in names}
    result['vendor/yamnet-manifest.json#canonical-json']=hashlib.sha256(json.dumps(read(ROOT/'vendor/yamnet-manifest.json'),sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return result


def prepare():
    if PROTOCOL.exists():raise FileExistsError('Preserve transfer method')
    data=read(ROOT/'research/protocols/us8k-transfer-data-e130-r1.json')
    assert len(data['selection_rows'])==252
    import numpy as np
    write(PROTOCOL,dict(task='New official-published10class primary clip-label classification; never reinterpret other8 as verified target-absent. No human exhaustive event labels or field FPR/FNR.',
        data='E130 exact originalMD5,180train/36validation/36test fsID-groups, originalfold1-6/7-8/9-10; E127known lineage/source conflicts and E12916explored IDs excluded. Unknown aliases/author/pretraining independence not proved. Not official full10fold benchmark.',
        inputs='Whole originalWAV channels arithmetic mean, polyphase16k, fixed0.8 gain allroles, no clipping/normalization/score-based deletion. If any input peak exceeds1 stop and retain failure; no test-driven gain change. Official variable-length YAMNet graph performs its original final padding. Means over ALL returned frames in float64 then float32; includes partial-tail effects. Offline clip classification, not current Live frame deployment.',
        features='Same unchanged originalYAMNet forward yields1024 embedding mean and521 score mean for every clip. No gradients into backbone, no reloading per clip, no different audio by head. Original target score means retained as descriptive baseline, no handpicked10class mapping.',
        heads='Two independently fitted linear10class softmax heads,1024x10+10 vs521x10+10. Not originalnetwork fine-tuning; differs from E115 posterior-only3class. No hidden-layer/feature-search/seed sweep. Train-only per-feature mean/std, floor0.001. Same sample weights, hyperparameters and stopping rule.',
        training_numpy_version=np.__version__,hyperparameters=HP,loss='Fullbatch class-balanced mean crossentropy +0.5*l2*sum(W**2), bias unpenalized; sampleweight=N/(10*count_train_class). Validation model selection by class-balanced crossentropy, no validation gradient/standardization. Adam beta.9/.999 epsilon1e-8; seeded Normal(0,.01)W,zero bias; checkpoint all moments/step/best/history every25epochs or stop.',
        selection='Earliest improvement exceeding1e-5 validation class-balanced loss; stop50epochs without improvement or1000. Each head locks best weightsSHA+epoch and validation outputs before future test audio. Report both heads, no default replacement. No test access in this script. Future E132 must freeze test/threshold metrics and verify both head locks before acquiring test originals.',
        metrics='Validation published10class top1 label agreement and macroF1, plus target scores; conditional on original dominant labels. No real-event accuracy,FPR/FNR,clinical/safety inference or calibrated confidence. No test metrics until untouched held-out test run after selection lock.',
        efficiency='CPU single-thread, existing YAMNet environment for extraction/main environment for tiny linear heads; GPU not needed. Atomic per-source features/full optimizer checkpoints; resume from saved optimizer step, unsaved updates may repeat, completed source inference not repeated. No package/install/model downloads.',
        source_attribution='Salamon/Jacoby/Bello UrbanSound8K, datasetnoncommercial conditions E126 retained. Audio/features/checkpoints stay local, no public weights.',
        data_protocol_sha256=sha(ROOT/'research/protocols/us8k-transfer-data-e130-r1.json'),hashes=fingerprints(),
        official_method_reference='https://www.tensorflow.org/tutorials/audio/transfer_learning_audio',
        models_run=0,training_performed=False,physical_audio_opened=False,default_backend_changed=False))
    print('Prepared E131 method only; data incomplete means extraction/training prohibited')


def protocol():
    p=read(PROTOCOL)
    if p['hashes']!=fingerprints() or p['hyperparameters']!=HP:raise ValueError('Frozen transfer inputs changed')
    return p


def rows(role):
    if role not in ('train','validation'):raise ValueError('No test audio/features before selection lock')
    data=read(ROOT/'research/protocols/us8k-transfer-data-e130-r1.json')
    return [r for r in data['selection_rows'] if r['role']==role]


def require_assets(role):
    selected=rows(role);manifest=ROOT/'research/data/us8k-transfer-data-e130'/(role+'-assets.json')
    if not manifest.exists():raise FileNotFoundError('Full selected '+role+' assets are not acquired; no partial fitting')
    acquired={r['filename']:r for r in read(manifest)}
    assert set(acquired)=={r['slice_file_name'] for r in selected}
    for r in selected:
        path=ROOT/'.runtime/us8k-e130'/role/r['slice_file_name']
        if sha(path)!=acquired[r['slice_file_name']]['sha256'] or hashlib.md5(path.read_bytes()).hexdigest()!=r['expected_original_md5']:
            raise ValueError('Frozen original bytes changed')
    return selected


def canonical_signal(path):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    wave,rate=sf.read(path,dtype='float32',always_2d=True);divisor=math.gcd(rate,16000)
    signal=resample_poly(wave.mean(axis=1,dtype=np.float32),16000//divisor,rate//divisor).astype(np.float32)*np.float32(HP['fixed_audio_gain'])
    if not len(signal) or not np.isfinite(signal).all() or np.abs(signal).max()>1.00001:raise ValueError('Fixed input-range preflight failed; no clipping/drop')
    return signal


def preflight():
    # Entire train+validation waveform range checked before ANY new model load.
    # Original MD5 is checked first; no test signal, scores or gain selection.
    import numpy as np
    checked={};maximum=0.
    for role in ('train','validation'):
        for row in require_assets(role):
            path=ROOT/'.runtime/us8k-e130'/role/row['slice_file_name']
            signal=canonical_signal(path);maximum=max(maximum,float(np.abs(signal).max()))
            checked[role+'/'+row['slice_file_name']]=hashlib.sha256(signal.tobytes()).hexdigest()
    destination=LOCAL/'range-preflight.json';result=dict(protocol_sha256=sha(PROTOCOL),pcm_hashes=checked,maximum_peak=maximum,models_run=0,test_audio_accessed=False)
    if destination.exists():assert read(destination)==result
    else:write(destination,result)
    return result


def extract(role):
    p=protocol();selected=require_assets(role)
    destination=LOCAL/'features'/role;destination.mkdir(parents=True,exist_ok=True)
    pending=[r for r in selected if not (destination/(r['slice_file_name']+'.npz')).exists()]
    if not pending:print('Completed features retained; no model construction');return
    import numpy as np
    check=preflight()
    sys.path.insert(0,str(ROOT/'backend'));from yamnet_backend import Yamnet
    model=Yamnet();started=time.monotonic()
    for r in pending:
        if time.monotonic()-started>300:raise TimeoutError('Feature budget; completed source checkpoints retained')
        path=ROOT/'.runtime/us8k-e130'/role/r['slice_file_name'];signal=canonical_signal(path)
        assert hashlib.sha256(signal.tobytes()).hexdigest()==check['pcm_hashes'][role+'/'+r['slice_file_name']]
        # Official graph/weights, training=False; graph's own variable-length pad.
        scores,embedding,_spec=model.model(signal,training=False)
        scores=scores.numpy();embedding=embedding.numpy()
        assert scores.ndim==2 and scores.shape[1]==521 and embedding.shape==(len(scores),1024)
        assert np.isfinite(scores).all() and np.isfinite(embedding).all()
        target=destination/(r['slice_file_name']+'.npz');temp=target.with_suffix('.partial')
        with temp.open('wb') as f:np.savez_compressed(f,posterior=scores.mean(axis=0,dtype=np.float64).astype(np.float32),
            embedding=embedding.mean(axis=0,dtype=np.float64).astype(np.float32),frame_scores=scores,frame_embedding=embedding,
            protocol_sha256=sha(PROTOCOL),source_sha256=sha(path),pcm_sha256=hashlib.sha256(signal.tobytes()).hexdigest(),class_id=int(r['classID']))
        temp.replace(target)
    print('Extracted '+role+' paired features; original model unchanged')


def loss_and_gradient(x,y,w,b,weights,l2):
    import numpy as np
    logits=x@w+b;shift=logits-logits.max(axis=1,keepdims=True)
    log_prob=shift-np.log(np.exp(shift).sum(axis=1,keepdims=True));prob=np.exp(log_prob)
    loss=-np.sum(weights*log_prob[np.arange(len(y)),y])/len(y)+.5*l2*np.sum(w*w)
    prob[np.arange(len(y)),y]-=1;gradient=prob*(weights[:,None]/len(y))
    gw=x.T@gradient+l2*w;gb=gradient.sum(axis=0)
    if not np.isfinite(loss) or not np.isfinite(gw).all() or not np.isfinite(gb).all():raise ValueError('Nonfinite training objective; preserve checkpoint')
    return float(loss),gw,gb


def adam_step(value,gradient,first,second,step):
    import numpy as np
    first=HP['beta1']*first+(1-HP['beta1'])*gradient
    second=HP['beta2']*second+(1-HP['beta2'])*gradient*gradient
    value=value-HP['learning_rate']*(first/(1-HP['beta1']**step))/(np.sqrt(second/(1-HP['beta2']**step))+HP['epsilon'])
    return value,first,second


def dataset(role,feature):
    import numpy as np
    selected=require_assets(role);vectors=[];labels=[];hashes={}
    for row in selected:
        path=LOCAL/'features'/role/(row['slice_file_name']+'.npz')
        with np.load(path,allow_pickle=False) as cp:
            assert str(cp['protocol_sha256'])==sha(PROTOCOL) and int(cp['class_id'])==int(row['classID'])
            assert str(cp['source_sha256'])==sha(ROOT/'.runtime/us8k-e130'/role/row['slice_file_name'])
            vector=cp[feature].astype(np.float64)
            if vector.shape!=((1024,) if feature=='embedding' else (521,)) or not np.isfinite(vector).all():raise ValueError('Invalid frozen feature')
        vectors.append(vector);labels.append(int(row['classID']));hashes[role+'/'+row['slice_file_name']]=sha(path)
    return np.stack(vectors),np.array(labels),hashes


def fit(feature):
    p=protocol()
    import numpy as np
    if np.__version__!=p['training_numpy_version']:raise ValueError('Frozen NumPy training runtime changed')
    train,y,train_hashes=dataset('train',feature);val,vy,val_hashes=dataset('validation',feature)
    assert set(y)==set(vy)==set(range(10))
    folder=LOCAL/'heads'/feature;folder.mkdir(parents=True,exist_ok=True)
    lock=OUT/(feature+'-selection-lock.json')
    feature_hashes=train_hashes|val_hashes;checkpoint=folder/'last.npz'
    if lock.exists():
        retained=read(lock)
        assert retained['protocol_sha256']==sha(PROTOCOL) and retained['best_checkpoint_sha256']==sha(folder/'best.npz') and retained['last_optimizer_sha256']==sha(checkpoint)
        with np.load(checkpoint,allow_pickle=False) as cp:assert json.loads(str(cp['feature_hashes_json']))==feature_hashes
        print('Finished '+feature+' head retained; no repeated training');return
    mean=train.mean(axis=0);std=np.maximum(train.std(axis=0),HP['standard_deviation_floor']);x=(train-mean)/std;vx=(val-mean)/std
    weights=len(y)/(10*np.bincount(y,minlength=10)[y]);vweights=len(vy)/(10*np.bincount(vy,minlength=10)[vy])
    history=[];step=0;best_loss=float('inf');best_step=0
    if checkpoint.exists():
        with np.load(checkpoint,allow_pickle=False) as cp:
            assert str(cp['protocol_sha256'])==sha(PROTOCOL) and json.loads(str(cp['feature_hashes_json']))==feature_hashes
            w,b,mw,vw,mb,vb,best_w,best_b=[cp[k].copy() for k in ('w','b','mw','vw','mb','vb','best_w','best_b')]
            step=int(cp['step']);best_loss=float(cp['best_loss']);best_step=int(cp['best_step']);history=json.loads(str(cp['history_json']))
            assert np.array_equal(cp['mean'],mean) and np.array_equal(cp['std'],std)
    else:
        rng=np.random.default_rng(HP['seed']);w=rng.normal(0,.01,(x.shape[1],10));b=np.zeros(10)
        mw=np.zeros_like(w);vw=np.zeros_like(w);mb=np.zeros_like(b);vb=np.zeros_like(b);best_w=w.copy();best_b=b.copy()
    while step<HP['max_epochs'] and step-best_step<HP['patience']:
        step+=1;loss,gw,gb=loss_and_gradient(x,y,w,b,weights,HP['l2'])
        w,mw,vw=adam_step(w,gw,mw,vw,step);b,mb,vb=adam_step(b,gb,mb,vb,step)
        # Validation selection uses data loss only, never weight penalty/gradient.
        validation_logits=vx@w+b;validation_logits-=validation_logits.max(axis=1,keepdims=True)
        validation_logprob=validation_logits-np.log(np.exp(validation_logits).sum(axis=1,keepdims=True))
        validation=float(-np.sum(vweights*validation_logprob[np.arange(len(vy)),vy])/len(vy))
        if not np.isfinite(validation):raise ValueError('Nonfinite validation loss; preserve checkpoint')
        if validation<best_loss-HP['min_delta']:
            best_loss=validation;best_step=step;best_w=w.copy();best_b=b.copy()
        history.append(dict(epoch=step,train_loss=loss,validation_balanced_crossentropy=validation))
        if step%HP['checkpoint_every']==0 or step-best_step>=HP['patience'] or step==HP['max_epochs']:
            temp=checkpoint.with_suffix('.partial')
            with temp.open('wb') as f:np.savez_compressed(f,w=w,b=b,mw=mw,vw=vw,mb=mb,vb=vb,best_w=best_w,best_b=best_b,
                mean=mean,std=std,step=step,best_loss=best_loss,best_step=best_step,history_json=json.dumps(history),
                feature_hashes_json=json.dumps(feature_hashes,sort_keys=True),protocol_sha256=sha(PROTOCOL))
            temp.replace(checkpoint)
    best=folder/'best.npz'
    with best.open('wb') as f:np.savez_compressed(f,w=best_w,b=best_b,mean=mean,std=std,protocol_sha256=sha(PROTOCOL))
    logits=vx@best_w+best_b;logits-=logits.max(axis=1,keepdims=True);scores=np.exp(logits);scores/=scores.sum(axis=1,keepdims=True)
    predicted=scores.argmax(axis=1);f1=[]
    for c in range(10):
        tp=np.sum((predicted==c)&(vy==c));den=np.sum(predicted==c)+np.sum(vy==c);f1.append(float(2*tp/den) if den else 0.)
    write(lock,dict(complete=True,feature=feature,protocol_sha256=sha(PROTOCOL),best_checkpoint_relative=best.relative_to(ROOT).as_posix(),
        best_checkpoint_sha256=sha(best),last_optimizer_sha256=sha(checkpoint),best_epoch=best_step,stopped_epoch=step,
        validation_balanced_crossentropy=best_loss,validation_published_label_agreement=float(np.mean(predicted==vy)),
        validation_macro_f1=float(np.mean(f1)),validation_scores=scores.tolist(),validation_label_ids=vy.tolist(),
        train_source_ids=180,validation_source_ids=36,test_audio_accessed=False,field_event_metrics=None,default_backend_changed=False))
    write(OUT/(feature+'-history.json'),history)
    print('Locked '+feature+' head by validation only; no test results')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','extract','fit']);parser.add_argument('--role',choices=['train','validation']);parser.add_argument('--feature',choices=['embedding','posterior']);a=parser.parse_args()
    if a.action=='prepare':prepare()
    elif a.action=='extract' and a.role:extract(a.role)
    elif a.action=='fit' and a.feature:fit(a.feature)
    else:parser.error('Specify role for extraction or feature for fitting; no test option')
