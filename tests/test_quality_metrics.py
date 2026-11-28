import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from quality_metrics import si_sdr,snr,compare,diagnostic_lag
from study import sisdr
class MetricsTest(unittest.TestCase):
    def test_independent_closed_form_and_legacy_agreement(self):
        rng=np.random.default_rng(271);r=rng.normal(size=(4096,2));n=rng.normal(size=r.shape);n-=n.mean(0);r-=r.mean(0)
        n-=r*np.sum(n*r,axis=0)/np.sum(r*r,axis=0);n*=np.sqrt(np.sum(r*r,axis=0)/np.sum(n*n,axis=0))
        y=.5*r+.05*n
        self.assertAlmostEqual(si_sdr(y,r),20,places=10);self.assertAlmostEqual(si_sdr(y,r),sisdr(y,r),places=9)
        self.assertAlmostEqual(snr(y,r),10*np.log10(1/.2525),places=9)
        c=compare(y,r+n,r,n);self.assertAlmostEqual(c['target_projection_gain_db'],20*np.log10(.5),places=9)
        self.assertAlmostEqual(c['added_background_projection_suppression_db'],-20*np.log10(.05),places=9)
    def test_scale_invariance_does_not_measure_loudness(self):
        rng=np.random.default_rng(25);r=rng.normal(size=(300,2));y=r+rng.normal(size=r.shape)*.1
        self.assertAlmostEqual(si_sdr(y,r),si_sdr(y*.001,r),places=10)
        self.assertLess(snr(y*.001,r),snr(y,r))
    def test_undefined_and_invalid(self):
        self.assertIsNone(si_sdr(np.zeros((30,2)),np.ones((30,2))))
        with self.assertRaises(ValueError):si_sdr(np.zeros((30,1)),np.ones((30,2)))
    def test_lag_is_diagnostic_not_score_correction(self):
        r=np.zeros((2000,2));r[100:500]=np.random.default_rng(2).normal(size=(400,2));y=np.roll(r,17,axis=0)
        self.assertEqual(diagnostic_lag(y,r),17)
if __name__=='__main__':unittest.main()
