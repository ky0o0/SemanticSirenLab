"""Synthetic annotation/schema cases, not real labels/audio or model tests."""
import hashlib,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from us8k_metadata_e126 import parse,summarize,verified_csv

HEADER=b'slice_file_name,fsID,start,end,salience,fold,classID,class\n'
ROW=b'123-1-0-0.wav,123,1.0,1.2,1,1,1,car_horn\n'


class Metadata(unittest.TestCase):
    def test_consistent_original_fields(self):
        row=parse(HEADER+ROW)[0]
        self.assertEqual(row['source_id'],'freesound:123');self.assertAlmostEqual(row['seconds'],.2)
    def test_source_mismatch(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.replace(b',123,',b',124,'))
    def test_class_mismatch(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.replace(b'car_horn',b'siren'))
    def test_duplicate_slice(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW+ROW)
    def test_negative_interval(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.replace(b'1.0,1.2',b'2.0,1.0'))
    def test_nonfinite_interval(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.replace(b'1.0,1.2',b'nan,1.0'))
    def test_invalid_fold(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.replace(b',1,1,1,car_horn',b',1,11,1,car_horn'))
    def test_invalid_salience(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.replace(b',1,1,1,car_horn',b',0,1,1,car_horn'))
    def test_ragged_row(self):
        with self.assertRaises(ValueError):parse(HEADER+ROW.rstrip()+b',extra\n')
    def test_exact_md5_required(self):
        with self.assertRaises(ValueError):verified_csv(HEADER+ROW,'0'*32)
    def test_only_expected_hash_proves_crlf_recovery(self):
        raw=HEADER+ROW;expected=raw.replace(b'\n',b'\r\n')
        restored,mode=verified_csv(raw,hashlib.md5(expected).hexdigest())
        self.assertEqual(restored,expected);self.assertEqual(mode,'CRLF-only')
    def test_changed_value_cannot_be_hidden_by_line_endings(self):
        raw=HEADER+ROW;changed=raw.replace(b',1.0,',b',1.1,')
        with self.assertRaises(ValueError):verified_csv(changed,hashlib.md5(raw).hexdigest())
    def test_source_group_fold_conflict_reported(self):
        rows=parse(HEADER+ROW+ROW.replace(b'0-0.wav',b'0-1.wav').replace(b',1,1,1,car_horn',b',1,2,1,car_horn'))
        d=summarize(rows,{'freesound:123':['known fixture']})
        self.assertEqual(d['source_id_fold_conflicts'],{'freesound:123':[1,2]})
        self.assertFalse(d['precision_recall_false_alarm_rate_computed'])


if __name__=='__main__':unittest.main()
