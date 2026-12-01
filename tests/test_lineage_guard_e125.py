"""Synthetic provenance-policy tests, no audio labels or model scores."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from lineage_guard_e125 import audit


def row(item,role,study='synthetic-fixture'):return dict(study=study,item=item,role=role)
def edge(a,b,relation='derived_from'):return dict(child=a,parent=b,relation=relation,evidence='synthetic fixture only')


class Lineage(unittest.TestCase):
    def test_independent_nodes_do_not_prove_unknown_isolation(self):
        d=audit([row('a','train'),row('b','test')],[])
        self.assertTrue(d['passed']);self.assertFalse(d['unknown_aliases_or_pretraining_independence_proven'])
    def test_crop_sharing_parent_rejected(self):
        d=audit([row('crop1','train'),row('crop2','test')],[edge('crop1','raw'),edge('crop2','raw')])
        self.assertFalse(d['passed'])
    def test_mixture_sharing_any_parent_rejected(self):
        d=audit([row('mix','train'),row('background','validation')],
                [edge('mix','target'),edge('mix','background')])
        self.assertFalse(d['passed'])
    def test_author_group_rejected_without_same_waveform_claim(self):
        d=audit([row('clip1','train'),row('clip2','test')],
                [edge('clip1','author','conservative_author_group'),edge('clip2','author','conservative_author_group')])
        self.assertFalse(d['passed'])
    def test_transitive_alias_rejected(self):
        d=audit([row('take','train'),row('reencode','test')],
                [edge('reencode','alias'),edge('alias','take','same_recording')])
        self.assertFalse(d['passed'])
    def test_same_role_family_passes(self):
        self.assertTrue(audit([row('a','train'),row('b','train')],[edge('a','b')])['passed'])
    def test_studies_not_silently_conflated(self):
        self.assertTrue(audit([row('a','train','study1'),row('a','test','study2')],[])['passed'])
    def test_duplicate_assignment_rejected(self):
        with self.assertRaises(ValueError):audit([row('a','train'),row('a','train')],[])
    def test_evidence_required(self):
        with self.assertRaises(ValueError):audit([], [dict(child='a',parent='b',relation='same_recording')])
    def test_invalid_role_rejected(self):
        with self.assertRaises(ValueError):audit([row('a','fake_truth')],[])
    def test_hidden_whitespace_identity_rejected(self):
        with self.assertRaises(ValueError):audit([row('a ','train')],[])
        with self.assertRaises(ValueError):audit([], [edge('a\nb','c')])
    def test_edge_order_does_not_change_component_identity(self):
        es=[edge('b','c'),edge('a','b')];rs=[row('a','train'),row('c','train')]
        self.assertEqual(audit(rs,es)['assignment_components'],audit(rs,es[::-1])['assignment_components'])
    def test_cycle_terminates_and_groups(self):
        self.assertFalse(audit([row('a','train'),row('c','test')],[edge('a','b'),edge('b','c'),edge('c','a')])['passed'])


if __name__=='__main__':unittest.main()
