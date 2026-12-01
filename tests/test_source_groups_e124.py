"""Synthetic public-metadata fixtures; no network/features/model/audio."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from source_groups_e124 import pack_links,pack_summary,csv_summary


class SourceGroups(unittest.TestCase):
    def test_exact_author_pack_only(self):
        raw=b'<a href="/people/a/packs/12/"></a><a href="/people/b/packs/13/"></a>'
        self.assertEqual(pack_links(raw,'a'),['https://freesound.org/people/a/packs/12/'])
    def test_external_host_not_accepted(self):
        self.assertEqual(pack_links(b'<a href="https://bad.invalid/people/a/packs/12/">','a'),[])
    def test_pack_membership_not_complete_claim(self):
        d=pack_summary(b'<title>Freesound - Pack</title><a href="/people/a/sounds/3/">','a','3')
        self.assertTrue(d['selected_id_observed']);self.assertFalse(d['complete_membership_asserted'])
    def test_numbered_names_not_parent_mapping(self):
        d=csv_summary(b'filename,mfcc\nambulance1.wav,1\nambulance2.wav,2\n')
        self.assertEqual(d['unique_filenames'],2);self.assertFalse(d['session_mapping_established'])
        self.assertEqual(d['explicit_parent_group_columns'],[])
    def test_explicit_parent_column_detected_but_not_auto_validated(self):
        d=csv_summary(b'filename,session_id\na.wav,s1\n')
        self.assertEqual(d['explicit_parent_group_columns'],['session_id'])
        self.assertFalse(d['session_mapping_established'])
    def test_duplicate_headers_rejected(self):
        with self.assertRaises(ValueError):csv_summary(b'filename,filename\na,b\n')
    def test_duplicate_feature_headers_preserved_by_position(self):
        d=csv_summary(b'filename,mfcc15,mfcc15\na.wav,1,2\n')
        self.assertEqual(d['headers'],['filename','mfcc15','mfcc15'])
        self.assertEqual(d['duplicate_header_names'],{'mfcc15':2})
    def test_missing_fields_rejected(self):
        with self.assertRaises(ValueError):csv_summary(b'filename,mfcc\na.wav\n')
    def test_headerless_road_retains_first_data_record(self):
        d=csv_summary(b'road324.wav,1,Road\nroad325.wav,2,Road\n')
        self.assertFalse(d['header_present']);self.assertEqual(d['rows'],2)
        self.assertEqual(d['unique_filenames'],2);self.assertEqual(d['headers'],[])
    def test_headerless_inference_requires_every_filename(self):
        with self.assertRaises(ValueError):csv_summary(b'road324.wav,1\nnot-a-filename,2\n')
    def test_empty_csv_rejected(self):
        with self.assertRaises(ValueError):csv_summary(b'filename\n')
    def test_extra_fields_rejected(self):
        with self.assertRaises(ValueError):csv_summary(b'filename,mfcc\na.wav,1,extra\n')


if __name__=='__main__':unittest.main()
