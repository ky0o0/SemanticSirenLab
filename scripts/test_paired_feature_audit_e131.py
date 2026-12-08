"""Offline fixtures for the E131 paired-feature audit. No model or dataset access."""
import unittest

import numpy as np

from verify_paired_features_e131 import patch_count, verify_pair


class PairedFeatureAuditTests(unittest.TestCase):
    def test_patch_padding_boundaries(self):
        for rate, frames, expected in [(16000,1,1),(16000,15599,1),(16000,15600,1),
                                       (16000,15601,2),(16000,23280,2),(16000,23281,3),
                                       (48000,46800,1),(48000,46801,2)]:
            with self.subTest(rate=rate, frames=frames):
                self.assertEqual(patch_count(frames,rate), expected)

    def test_frame_mean_and_corruption(self):
        scores = np.tile(np.array([.125,.25,.75], dtype=np.float32)[:,None], (1,521))
        embeddings = np.tile(scores[:,:1], (1,1024))
        p = scores.mean(axis=0,dtype=np.float64).astype(np.float32)
        e = embeddings.mean(axis=0,dtype=np.float64).astype(np.float32)
        verify_pair(scores,embeddings,p,e,3)
        invalid = {
            "changed posterior mean": (scores,embeddings,p+.001,e,3),
            "missing frame": (scores,embeddings,p,e,2),
            "short embedding": (scores,embeddings,p,e[:-1],3),
            "negative posterior": (-scores,embeddings,-p,e,3),
        }
        for name, args in invalid.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify_pair(*args)


if __name__ == "__main__":
    unittest.main()
