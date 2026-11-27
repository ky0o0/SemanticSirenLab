"""发布研究副本不得仅凭samples文件夹名信任输入。"""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from export_research import ROOT,public_sources,public_test

class PublicationPrivacyTest(unittest.TestCase):
    def test_known_manifest_source_requires_matching_input_hash(self):
        known=public_sources();self.assertTrue(known)
        path,digest=next(iter(known.items()))
        self.assertTrue(public_test(dict(input_file=path,input_sha256=digest),known))
        self.assertFalse(public_test(dict(input_file=path,input_sha256='0'*64),known))
        self.assertFalse(public_test(dict(input_file=path),known))
    def test_unknown_audio_in_samples_is_not_published(self):
        known=public_sources();digest=next(iter(known.values()))
        self.assertFalse(public_test(dict(input_file=str(ROOT/'samples/private-recording-not-created.wav'),input_sha256=digest),known))
        self.assertFalse(public_test({},known))

if __name__=='__main__':unittest.main()
