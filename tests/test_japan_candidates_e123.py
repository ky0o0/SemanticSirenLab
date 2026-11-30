"""Only synthetic HTML parser fixtures, no network/audio/model."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from collect_japan_e123 import SOURCES, preview_url


class PreviewParser(unittest.TestCase):
    def page(self,sid='679336',license=None):
        return ((license or SOURCES[0]['license_url'])+' https://cdn.freesound.org/previews/679/'+sid+'_1234-hq.mp3').encode()
    def test_explicit_license_exact_preview(self):
        self.assertTrue(preview_url(self.page(),SOURCES[0]).endswith('679336_1234-hq.mp3'))
    def test_missing_license_rejected(self):
        with self.assertRaises(ValueError):preview_url(self.page(license='https://example.invalid/license'),SOURCES[0])
    def test_other_sound_id_rejected(self):
        with self.assertRaises(ValueError):preview_url(self.page(sid='679337'),SOURCES[0])
    def test_fake_cdn_rejected(self):
        raw=self.page().replace(b'cdn.freesound.org',b'cdn.freesound.org.attacker.invalid')
        with self.assertRaises(ValueError):preview_url(raw,SOURCES[0])
    def test_multiple_different_previews_rejected(self):
        raw=self.page()+b' https://cdn.freesound.org/previews/679/679336_999-hq.mp3'
        with self.assertRaises(ValueError):preview_url(raw,SOURCES[0])
    def test_duplicate_same_url_allowed(self):
        self.assertTrue(preview_url(self.page()+self.page(),SOURCES[0]))


if __name__=='__main__':unittest.main()
