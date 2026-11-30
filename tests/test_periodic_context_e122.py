"""Feature-control construction only, no AI or recordings."""
import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from periodic_context_e122 import periodic, CONDITIONS


class PeriodicControl(unittest.TestCase):
    def setUp(self):self.tile=np.arange(128*96,dtype=np.float32).reshape(1,1,128,96)/2000
    def test_each_declared_control_has_same_histogram(self):
        for repeats,phase in CONDITIONS:
            x,drift=periodic(self.tile,repeats,phase)
            self.assertEqual(x.shape[-1],96*repeats)
            self.assertLess(drift,1e-10)
            self.assertTrue(np.array_equal(np.sort(x[...,:96],axis=-1),np.sort(self.tile,axis=-1)))
    def test_original_not_mutated(self):
        before=self.tile.copy();x,_=periodic(self.tile,5,32);x.fill(0)
        self.assertTrue(np.array_equal(before,self.tile))
    def test_undeclared_phase_rejected(self):
        with self.assertRaises(ValueError):periodic(self.tile,5,31)
    def test_undeclared_repetition_rejected(self):
        with self.assertRaises(ValueError):periodic(self.tile,2,0)
    def test_nonfinite_rejected(self):
        self.tile[...,0]=np.nan
        with self.assertRaises(ValueError):periodic(self.tile,1,0)
    def test_changed_shape_rejected(self):
        with self.assertRaises(ValueError):periodic(self.tile[...,:95],1,0)


if __name__=='__main__':unittest.main()
