"""Digital placement/window controls, no models or real labels."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from study_us8k_phase_e129 import placed_contexts,ENDS,PHASES


class Placement(unittest.TestCase):
    def test_dimensions_and_actual_source_length(self):
        wave=np.ones(960,np.float32)
        for phase in PHASES:
            windows,start,end=placed_contexts(wave,phase)
            self.assertEqual(windows.shape,(15,15600));self.assertEqual(end-start,960)
            self.assertEqual(start,32000+phase)
    def test_identical_unshifted_samples_in_every_overlap(self):
        wave=np.linspace(-.7,.8,12800,dtype=np.float32)
        for phase in PHASES:
            windows,start,end=placed_contexts(wave,phase)
            for block,last in zip(windows,ENDS):
                first=last-15600;lo=max(first,start);hi=min(last,end)
                if hi>lo:np.testing.assert_array_equal(block[lo-first:hi-first],wave[lo-start:hi-start])
    def test_exterior_is_exact_silence(self):
        windows,start,end=placed_contexts(np.ones(960,np.float32),5120)
        count=0
        for block,last in zip(windows,ENDS):
            if last<=start or last-15600>=end:
                self.assertFalse(np.any(block));count+=1
        self.assertGreater(count,0)
    def test_future_mutation_preserves_previous_windows(self):
        wave=np.ones(64000,np.float32);changed=wave.copy();changed[16000:]=-.5
        a,start,_=placed_contexts(wave,0);b,_,_=placed_contexts(changed,0)
        for i,last in enumerate(ENDS):
            if last<=start+16000:np.testing.assert_array_equal(a[i],b[i])
        self.assertTrue(any(not np.array_equal(a[i],b[i]) for i,last in enumerate(ENDS) if last>start+16000))
    def test_input_not_changed_and_no_looping(self):
        wave=np.array([.3,-.8,.4],np.float32);old=wave.copy()
        windows,_,_=placed_contexts(wave,0)
        np.testing.assert_array_equal(wave,old)
        self.assertTrue(all(np.count_nonzero(block)<=3 for block in windows))
    def test_invalid_inputs_rejected(self):
        for wave,phase in [(np.ones(1,np.float64),0),(np.array([np.nan],np.float32),0),
                           (np.ones(96001,np.float32),5120),(np.ones(1,np.float32),1)]:
            with self.assertRaises(ValueError):placed_contexts(wave,phase)


if __name__=='__main__':unittest.main()
