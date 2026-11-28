import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'scripts')]
from research_batch import plan,validate_cases
from resume_matrix import remaining
class ScopeTest(unittest.TestCase):
    def test_smoke_resume_does_not_expand_to_unrequested_cases(self):
        cases=plan()['cases'][:3]
        with tempfile.TemporaryDirectory() as d:
            pending,done=remaining(dict(cases=cases,executed_case_ids=[cases[1]['case_id']]),Path(d))
            self.assertEqual(pending,[cases[1]]);self.assertFalse(done)
        with self.assertRaises(ValueError):remaining(dict(cases=cases,executed_case_ids=['unknown']),Path('unused'))
    def test_normal_matrix_has_two_targets_only(self):
        p=plan();self.assertTrue(p['cases']);self.assertEqual(len(p['cases']),482)
        self.assertTrue(all(c['type'] in ('siren','car_horn') for case in p['cases'] for c in case['components']))
    def test_old_bell_case_rejected_before_model_load(self):
        from research_batch import Sources
        p=plan()['cases'][0];p=dict(p,components=[dict(clip_id='bicycle_bell',type='bicycle_bell')])
        with self.assertRaises(ValueError):validate_cases([p],Sources())
    def test_extraction_only_resume_and_incomplete_case(self):
        case=plan()['cases'][0]
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/'cases'/case['case_id'];folder.mkdir(parents=True)
            (folder/'configuration.json').write_text(json.dumps(case),encoding='utf-8')
            row=dict(case_id=case['case_id'],scope_version=4,has_extraction_output=True,software_source_hashes={})
            (folder/'summary.json').write_text(json.dumps(row),encoding='utf-8')
            pending,done=remaining(dict(cases=[case]),root);self.assertEqual(len(done),1);self.assertFalse(pending)
            row['has_extraction_output']=False;(folder/'summary.json').write_text(json.dumps(row),encoding='utf-8')
            self.assertEqual(len(remaining(dict(cases=[case]),root)[0]),1)
if __name__=='__main__':unittest.main()
