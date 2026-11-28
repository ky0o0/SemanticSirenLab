import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from classifier_client import ClassifierClient
class ClassifierPreprocessingTest(unittest.TestCase):
    def client(self):
        client=ClassifierClient.__new__(ClassifierClient)
        def inspect(window):
            self.assertEqual(window.shape,(15600,));self.assertLessEqual(float(np.max(np.abs(window))),1.000001);self.assertTrue(np.isfinite(window).all());return {}
        client.score=inspect
        return client
    def test_valid_low_level_input_keeps_gain(self):
        wave=np.sin(np.arange(44100,dtype=np.float32)*.02)*.1
        rows=self.client().audio(wave);self.assertTrue(all(r['resample_common_scale']==1 for r in rows));self.assertEqual(rows[0]['zero_padded_samples'],0)
    def test_full_scale_square_resampling_uses_recorded_gain(self):
        wave=np.sign(np.sin(np.arange(44100,dtype=np.float32)*.021))
        rows=self.client().audio(wave);self.assertTrue(all(0<r['resample_common_scale']<1 for r in rows))
    def test_short_input_padding_and_nonfinite_failure(self):
        rows=self.client().audio(np.zeros(100,np.float32),rate=16000);self.assertEqual(rows[0]['zero_padded_samples'],15500)
        with self.assertRaises(ValueError):self.client().audio(np.array([np.nan],np.float32),rate=16000)
if __name__=='__main__':unittest.main()
