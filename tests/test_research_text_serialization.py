"""Frozen hash recovery must accept only text serialization, no value edits."""
import hashlib
import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pack',ROOT/'scripts/package_research_source.py')
pack=importlib.util.module_from_spec(spec);spec.loader.exec_module(pack)


class TextTests(unittest.TestCase):
    def test_original_unchanged(self):
        x=b'a\nb\n';self.assertEqual(pack.restore(x,hashlib.sha256(x).hexdigest()),x)
    def test_crlf_exact(self):
        x=b'a\r\nb\r\n';self.assertEqual(pack.restore(b'a\nb\n',hashlib.sha256(x).hexdigest()),x)
    def test_lf_exact(self):
        x=b'a\nb\n';self.assertEqual(pack.restore(b'a\r\nb\r\n',hashlib.sha256(x).hexdigest()),x)
    def test_historical_csv_double_translation_exact(self):
        x=b'a\r\r\nb\r\r\n';self.assertEqual(pack.restore(b'a\r\nb\r\n',hashlib.sha256(x).hexdigest()),x)
    def test_values_refused(self):
        with self.assertRaises(ValueError):pack.restore(b'0.21\r\n',hashlib.sha256(b'0.20\n').hexdigest())
    def test_binary_refused(self):
        with self.assertRaises(ValueError):pack.restore(b'\0x\r\n','0'*64)


if __name__=='__main__':unittest.main()
