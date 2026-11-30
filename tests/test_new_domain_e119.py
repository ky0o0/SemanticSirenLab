"""Causal crop and sampling-grid verification; no model, devices or real audio."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('study',ROOT/'scripts/study_new_domain_e119.py')
study=importlib.util.module_from_spec(spec);spec.loader.exec_module(study)


class ContextTests(unittest.TestCase):
    def test_shapes_and_real_endpoint_grid(self):
        x=study.contexts(np.zeros(480000,np.float32))
        self.assertEqual(x['short16'].shape,(19,15600));self.assertEqual(x['short32'].shape,(19,31200));self.assertEqual(x['long32'].shape,(11,154080))
        self.assertEqual(study.ENDS[8],231120);self.assertEqual(study.ENDS[-1],461520)
        self.assertEqual(study.ENDS[8]-46800,8*23040)

    def test_short_context_rejects_future_samples(self):
        base=np.zeros(480000,np.float32);mutated=base.copy();mutated[46800:]=.2
        a,b=study.contexts(base),study.contexts(mutated)
        self.assertTrue(np.array_equal(a['short16'][0],b['short16'][0]));self.assertTrue(np.array_equal(a['short32'][0],b['short32'][0]))
        self.assertGreater(float(b['short32'][1].max()),0)

    def test_long_context_rejects_future_samples(self):
        base=np.zeros(480000,np.float32);mutated=base.copy();mutated[231120:]=.2
        self.assertTrue(np.array_equal(study.contexts(base)['long32'][0],study.contexts(mutated)['long32'][0]))

    def test_nine_patch_union_exactly_long_context(self):
        for i in range(8,19):
            first=study.ENDS[i-8]-46800;last=study.ENDS[i]
            self.assertEqual(last-first,231120)

    def test_nonfinite_and_wrong_shape_refused(self):
        x=np.zeros(480000,np.float32);x[0]=np.nan
        with self.assertRaises(ValueError):study.contexts(x)
        with self.assertRaises(ValueError):study.contexts(np.zeros(480000,np.float64))
        with self.assertRaises(ValueError):study.contexts(np.zeros(48000,np.float32))

    def test_range_failure_is_not_silently_normalized(self):
        with self.assertRaises(ValueError):study.contexts(np.full(480000,2.,np.float32))


if __name__=='__main__':unittest.main()
