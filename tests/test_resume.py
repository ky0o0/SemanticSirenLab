import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from resume_matrix import remaining
class ResumeIntegrityTest(unittest.TestCase):
    def test_partial_extraction_without_classifier_is_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);case=dict(case_id='C0001',family='snr');target=folder/'cases/C0001';target.mkdir(parents=True);(target/'configuration.json').write_text(json.dumps(case));(target/'summary.json').write_text(json.dumps(dict(case_id='C0001',software_source_hashes={})))
            self.assertEqual(len(remaining(dict(cases=[case]),folder)[0]),1)
            (target/'summary.json').write_text(json.dumps(dict(case_id='C0001',software_source_hashes={},classifier_max_scores={'siren':.1})))
            self.assertEqual(len(remaining(dict(cases=[case]),folder)[1]),1)
    def test_changed_case_configuration_is_not_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);case=dict(case_id='C0001',snr_db=5);target=folder/'cases/C0001';target.mkdir(parents=True);(target/'configuration.json').write_text(json.dumps(case|dict(snr_db=0)));(target/'summary.json').write_text(json.dumps(dict(case_id='C0001',software_source_hashes={},classifier_max_scores={})))
            self.assertEqual(len(remaining(dict(cases=[case]),folder)[0]),1)
if __name__=='__main__':unittest.main()
