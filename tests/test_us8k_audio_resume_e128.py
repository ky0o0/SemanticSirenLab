"""Completed E128 acquisition must return before any repeat network request."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import us8k_audio_probe_e128 as original
import us8k_audio_probe_e128_r1 as amended


class Completed(unittest.TestCase):
    @unittest.skipUnless((original.OUT/'attempt.json').exists() and amended.OUT.exists(),'Requires retained local E128 attempts')
    def test_finished_attempts_never_repeat_network(self):
        before=[(original.OUT/'attempt.json').read_bytes(),amended.OUT.read_bytes()]
        with patch('urllib.request.urlopen',side_effect=AssertionError('Unexpected repeated network')):
            original.run();amended.run()
        self.assertEqual(before,[(original.OUT/'attempt.json').read_bytes(),amended.OUT.read_bytes()])


if __name__=='__main__':unittest.main()
