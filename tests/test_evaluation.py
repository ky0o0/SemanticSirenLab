import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from evaluate_labels import evaluate,confusion
class VerifiedEvaluationTest(unittest.TestCase):
    def rows(self):
        return [dict(interval_id=str(i),target='siren',source_group='group'+str(i),human_verified=True,present=str(y),score=s,split=split,annotator='unit-test synthetic fixture',label_protocol='mathematical fixture, not measured experiment') for i,(y,s,split) in enumerate([(1,.8,'parameter_selection'),(0,.2,'parameter_selection'),(1,.6,'held_out'),(0,.7,'held_out')])]
    def test_test_labels_never_select_threshold(self):
        rows=self.rows();a=evaluate(rows);rows[2]['score']=.99;rows[3]['score']=.01;b=evaluate(rows)
        self.assertEqual(a['results']['siren']['threshold'],b['results']['siren']['threshold']);self.assertNotEqual(a['results']['siren']['held_out'],b['results']['siren']['held_out'])
    def test_source_leakage_rejected(self):
        rows=self.rows();rows[2]['source_group']=rows[0]['source_group']
        with self.assertRaises(ValueError):evaluate(rows)
    def test_unverified_annotations_cannot_create_accuracy(self):
        rows=self.rows()
        for r in rows:r['human_verified']=False
        with self.assertRaises(ValueError):evaluate(rows)
    def test_undefined_denominators_remain_null(self):
        self.assertIsNone(confusion([0,0],[.1,.2],.9)['precision']);self.assertIsNone(confusion([0,0],[.1,.2],.9)['recall'])
if __name__=='__main__':unittest.main()
