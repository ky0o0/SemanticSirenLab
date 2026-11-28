"""Synthetic arithmetic/provenance cases only; not model accuracy experiments."""
import copy,importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('reviews',Path(__file__).resolve().parents[1]/'scripts/review_detection_labels.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class ReviewsTest(unittest.TestCase):
    def setUp(self):
        self.clips=[dict(id='a',sha256='sha-a',source_group='group-a',seconds=5),dict(id='b',sha256='sha-b',source_group='group-b',seconds=5)]
        self.reviews=[dict(source_id=c['id'],sha256=c['sha256'],source_group=c['source_group'],split='test',review_method=m.METHOD,audited_seconds='5',siren_present=str(int(c['id']=='a')),car_horn_present='0',reviewer_code='synthetic-unit-case') for c in self.clips]
        self.scores=[dict(source_id=id,input_end_frame=end,siren_score=score,horn_score=0) for id,score in [('a',.8),('b',.1)] for end in [42998,64166]]
    def test_known_counts(self):
        x=m.evaluate(self.reviews,self.scores,self.clips,.35,2);self.assertEqual(x['metrics']['siren']['tp'],1);self.assertEqual(x['metrics']['siren']['tn'],1);self.assertIsNone(x['metrics']['car_horn']['recall'])
    def test_unreviewed_not_negative(self):
        self.reviews[0]['siren_present']=''
        with self.assertRaises(ValueError):m.evaluate(self.reviews,self.scores,self.clips,.35,2)
    def test_group_leak(self):
        self.clips[1]['source_group']='group-a';self.reviews[1]['source_group']='group-a';self.reviews[1]['split']='calibration'
        with self.assertRaises(ValueError):m.evaluate(self.reviews,self.scores,self.clips,.35,2)
    def test_bad_audit_or_hash(self):
        for key,value in [('review_method','source_description'),('audited_seconds','2'),('sha256','changed'),('reviewer_code','')]:
            r=copy.deepcopy(self.reviews);r[0][key]=value
            with self.assertRaises(ValueError):m.evaluate(r,self.scores,self.clips,.35,2)
    def test_missing_or_reordered_windows(self):
        for rows in [self.scores[:2],self.scores[::-1]]:
            with self.assertRaises(ValueError):m.evaluate(self.reviews,rows,self.clips,.35,2)
    def test_confirmation_is_consecutive(self):
        self.scores[1]['siren_score']=.1;x=m.evaluate(self.reviews,self.scores,self.clips,.35,2);self.assertEqual(x['metrics']['siren']['fn'],1)
if __name__=='__main__':unittest.main()
