"""Toy arrays ONLY: checkpoint integration, not a real model/dataset result."""
import json,sys,tempfile,unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import yamnet_embedding_transfer_e131 as study


class Checkpoints(unittest.TestCase):
    def test_interruption_matches_uninterrupted_and_rejects_changed_features(self):
        rng=np.random.default_rng(4)
        y=np.repeat(np.arange(10),[15,30,15,15,15,15,15,15,30,15])
        vy=np.repeat(np.arange(10),[3,6,3,3,3,3,3,3,6,3])
        centers=rng.normal(size=(10,4));x=centers[y]+rng.normal(size=(180,4))*.2;vx=centers[vy]+rng.normal(size=(36,4))*.2
        def dataset(role,feature):
            return (x.copy(),y.copy(),{'train':'unchanged'}) if role=='train' else (vx.copy(),vy.copy(),{'validation':'unchanged'})
        hp=dict(study.HP,max_epochs=30,checkpoint_every=5,patience=12)
        original_step=study.adam_step
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);protocol=root/'protocol.json';protocol.write_text('{"synthetic":true}')
            with ExitStack() as stack:
                for name,value in [('ROOT',root),('PROTOCOL',protocol),('HP',hp)]:stack.enter_context(patch.object(study,name,value))
                stack.enter_context(patch.object(study,'protocol',return_value={'training_numpy_version':np.__version__}))
                stack.enter_context(patch.object(study,'dataset',side_effect=dataset))
                with patch.object(study,'LOCAL',root/'reference'),patch.object(study,'OUT',root/'reference-out'):
                    study.fit('embedding')
                calls=0
                def interrupt(value,gradient,first,second,step):
                    nonlocal calls
                    calls+=1
                    if calls==13:raise InterruptedError('Synthetic interruption after saved epoch5')
                    return original_step(value,gradient,first,second,step)
                with patch.object(study,'LOCAL',root/'resumed'),patch.object(study,'OUT',root/'resumed-out'):
                    with patch.object(study,'adam_step',side_effect=interrupt):
                        with self.assertRaises(InterruptedError):study.fit('embedding')
                    with np.load(root/'resumed/heads/embedding/last.npz',allow_pickle=False) as cp:self.assertEqual(int(cp['step']),5)
                    study.fit('embedding')
                    with patch.object(study,'adam_step',side_effect=AssertionError('Completed head trained again')):study.fit('embedding')
                    def changed(role,feature):
                        a,b,c=dataset(role,feature)
                        if role=='train':c['train']='modified'
                        return a,b,c
                    with patch.object(study,'dataset',side_effect=changed):
                        with self.assertRaises(AssertionError):study.fit('embedding')
                for name in ('last.npz','best.npz'):
                    with np.load(root/'reference/heads/embedding'/name,allow_pickle=False) as a,np.load(root/'resumed/heads/embedding'/name,allow_pickle=False) as b:
                        self.assertEqual(set(a.files),set(b.files))
                        for key in a.files:np.testing.assert_array_equal(a[key],b[key])
                ref=json.loads((root/'reference-out/embedding-selection-lock.json').read_text())
                resumed=json.loads((root/'resumed-out/embedding-selection-lock.json').read_text())
                for key in ('best_epoch','stopped_epoch','validation_scores','validation_balanced_crossentropy'):
                    self.assertEqual(ref[key],resumed[key])


if __name__=='__main__':unittest.main()
