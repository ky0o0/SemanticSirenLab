import sys,unittest
from pathlib import Path
import numpy as np
import torch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from model import Extractor,ExtractionBank,labels,target_names

class TargetExtractionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=Extractor(threads=2,block_frames=832)
    def test_official_traffic_classes_and_rejection(self):
        self.assertEqual(labels().index('car_horn'),4);self.assertEqual(labels().index('siren'),16)
        self.assertNotIn('bicycle_bell',labels())
        for names in ('bicycle_bell','','siren,siren','unknown'):
            with self.assertRaises(ValueError):target_names(names)
    def test_joint_multi_hot_matches_original_forward(self):
        x=np.random.default_rng(81).normal(0,.02,(832*5,2)).astype(np.float32)
        branch=self.model.fork(['siren','car_horn']);stream=branch.audio(x)
        self.assertEqual(torch.nonzero(branch.label[0]).flatten().tolist(),[4,16])
        with torch.inference_mode():whole=branch.model(dict(mixture=torch.from_numpy(x.T.copy()).unsqueeze(0),label_vector=branch.label))['x'][0].T.numpy()
        np.testing.assert_allclose(stream,whole,atol=1e-4,rtol=1e-4)
    def test_shared_weights_have_independent_states(self):
        x=np.random.default_rng(82).normal(0,.02,(832*4,2)).astype(np.float32)
        a=self.model.fork('car_horn');b=self.model.fork('siren')
        self.assertIs(a.model,b.model);self.assertIsNot(a.buffers[0],b.buffers[0])
        ref_a=a.audio(x).copy();ref_b=b.audio(x).copy();a.reset();b.reset()
        padded=np.pad(x,((32,32),(0,0)));oa=[];ob=[]
        for s in range(0,len(x),832):oa.append(a.step(padded[s:s+896]).copy());ob.append(b.step(padded[s:s+896]).copy())
        np.testing.assert_array_equal(np.concatenate(oa),ref_a);np.testing.assert_array_equal(np.concatenate(ob),ref_b)
    def test_target_switch_resets_history(self):
        x=np.random.default_rng(83).normal(0,.02,(896,2)).astype(np.float32)
        a=self.model.fork('siren');a.step(x);a.set_targets('car_horn')
        np.testing.assert_array_equal(a.step(x),self.model.fork('car_horn').step(x))
    def test_shared_weight_fork_supports_different_application_blocks(self):
        x=np.random.default_rng(84).normal(0,.02,(1664*2+17,2)).astype(np.float32)
        reference=self.model.fork('car_horn',416).audio(x)
        for frames in (832,1664):
            branch=self.model.fork('car_horn',frames);self.assertIs(branch.model,self.model.model)
            np.testing.assert_allclose(branch.audio(x),reference,atol=1e-4,rtol=1e-4)

if __name__=='__main__':unittest.main()
