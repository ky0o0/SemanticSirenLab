import sys
import unittest
from pathlib import Path
import numpy as np
import torch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from model import Extractor, BLOCK, labels
from latency import analyze


class InferenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.extractor=Extractor(threads=1)

    def test_official_label_order(self):
        self.assertEqual(len(labels()),20)
        self.assertEqual(labels().index("siren"),16)

    def test_stateful_stream_matches_official_whole_forward(self):
        m=self.extractor
        x=np.random.default_rng(42).normal(0,.05,(BLOCK*8,2)).astype(np.float32)
        streamed=m.audio(x)
        with torch.inference_mode():
            whole=m.model({"mixture":torch.from_numpy(x.T.copy()).unsqueeze(0),"label_vector":m.label})["x"][0].T.numpy()
        self.assertLess(np.max(np.abs(streamed-whole)),1e-4)
        np.testing.assert_array_equal(streamed,m.audio(x))

    def test_malformed_or_nonfinite_input_rejected(self):
        with self.assertRaises(ValueError): self.extractor.step(np.zeros((416,2),np.float32))
        with self.assertRaises(ValueError): self.extractor.step(np.full((480,2),np.nan,np.float32))

    def test_latency_algorithm_known_delay_is_not_physical_measurement(self):
        sr=44100; x=np.random.default_rng(2).normal(0,.1,sr)
        y=np.concatenate([np.zeros(2205),x[:-2205]])
        result=analyze(np.stack([x,y],axis=1),sr)
        self.assertAlmostEqual(result["candidate_delay_ms"],50)
        self.assertFalse(result["acoustic_e2e_verified"])

    def test_latency_silence_rejected(self):
        with self.assertRaises(ValueError): analyze(np.zeros((44100,2)),44100)


if __name__=="__main__": unittest.main()
