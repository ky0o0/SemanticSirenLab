import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from model import ExtractionBank
from startup_history import apply_history
from experiment import process_audio
from quality_audit import official_forward

class StartupHistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank=ExtractionBank('car_horn',threads=1,block_frames=832)
        t=np.arange(4993)/44100;cls.x=np.stack([.07*np.sin(2*np.pi*421*t),.05*np.sin(2*np.pi*421*t+.2)],axis=1).astype(np.float32)
    def test_actual_official_lookahead_history_and_cost_accounting(self):
        with tempfile.TemporaryDirectory() as directory:
            y,s=process_audio(self.bank,self.x,Path(directory),False,startup_history_seconds=2)
        prefix=round(2*44100/832)*832;p=np.pad(self.x,((prefix,(-len(self.x))%832),(0,0)))
        expected=official_forward(self.bank.base,p)[prefix:prefix+len(self.x)]
        self.assertLess(float(np.abs(y-expected).max()),1e-4)
        self.assertEqual(s['startup_history_frames'],prefix);self.assertGreater(s['startup_history_compute_ms'],0)
        self.assertGreaterEqual(s['wall_seconds']*1000,s['startup_history_compute_ms']);self.assertTrue(s['compute_rtf_includes_artificial_history'])
    def test_default_is_exact_cold_path(self):
        expected=self.bank.base.audio(self.x)
        with tempfile.TemporaryDirectory() as directory:y,s=process_audio(self.bank,self.x,Path(directory),False)
        self.assertTrue(np.array_equal(y,expected));self.assertEqual(s['startup_history_frames'],0)
    def test_invalid_request_rejected(self):
        for value in (True,1,2.1,float('nan'),-2):
            with self.subTest(value=value),self.assertRaises(ValueError):apply_history(self.bank,self.x,value)
    def test_digital_silence_stays_zero_not_a_classifier_metric(self):
        with tempfile.TemporaryDirectory() as directory:y,s=process_audio(self.bank,np.zeros_like(self.x),Path(directory),False,startup_history_seconds=2)
        self.assertTrue(np.array_equal(y,np.zeros_like(y)))
if __name__=='__main__':unittest.main()
