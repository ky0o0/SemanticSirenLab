"""Synthetic transport lineage cases; no audio, network or classifier labels."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import verify_transfer_increment_e130 as verifier


class Increment(unittest.TestCase):
    def test_failure_not_counted_as_an_acquired_source(self):
        result=verifier.accepted({'observed':[{'filename':'one.wav','status':'verified_existing'},
            {'filename':'two.wav','status':'acquired_exact_original'},{'filename':'three.wav','status':'deferred'}]})
        self.assertEqual([r['filename'] for r in result],['one.wav','two.wav'])
    def test_duplicate_verified_source_rejected(self):
        with self.assertRaises(ValueError):verifier.accepted({'observed':[{'filename':'same.wav','status':'verified_existing'}]*2})
    def method_case(self,change=None,parent_changed=False,unknown=False):
        with tempfile.TemporaryDirectory(dir=verifier.ROOT/'.runtime',prefix='increment-unit-') as temp:
            root=Path(temp);folder=root/'research/protocols';folder.mkdir(parents=True)
            parent={key:[] for key in ('selection_rows','counts','exposed_source_ids_excluded','known_lineage_check')}
            parent.update(selection_rows=[{'source':'one','role':'validation'}],view_sha256='view',csv_sha256='csv',index_sha256='index')
            path=folder/'us8k-transfer-data-e130-r1.json';path.write_text(json.dumps(parent),encoding='utf-8')
            child=copy.deepcopy(parent);child['size_amendment']={'parent_r1_sha256':verifier.sha(path)}
            if change:child[change]=[{'source':'one','role':'train'}] if change=='selection_rows' else 'modified'
            second=folder/'us8k-transfer-data-e130-r2.json';second.write_text(json.dumps(child),encoding='utf-8')
            if parent_changed:path.write_text(json.dumps(dict(parent,csv_sha256='changed')),encoding='utf-8')
            with patch.object(verifier,'ROOT',root):return verifier.method_for('unknown' if unknown else verifier.sha(second))
    def test_transport_only_amendment_preserves_role(self):
        _,method=self.method_case();self.assertEqual(method['selection_rows'][0]['role'],'validation')
    def test_changed_split_rejected_even_under_known_child_path(self):
        with self.assertRaises(ValueError):self.method_case(change='selection_rows')
    def test_changed_exposure_or_metadata_rejected(self):
        for key in ('exposed_source_ids_excluded','csv_sha256','counts'):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):self.method_case(change=key)
    def test_parent_edited_after_freeze_rejected(self):
        with self.assertRaises(ValueError):self.method_case(parent_changed=True)
    def test_unknown_method_rejected(self):
        with self.assertRaises(ValueError):self.method_case(unknown=True)


if __name__=='__main__':unittest.main()
