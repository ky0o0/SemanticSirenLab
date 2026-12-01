"""Synthetic filtering/lineage policy cases, no real labels or classifier."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from us8k_view_e127 import select,expand_known


def row(sid,category='car_horn',fold=1):return dict(source_id=sid,category=category,fold=fold)


class View(unittest.TestCase):
    def test_entire_source_removed_across_classes(self):
        kept,excluded,_=select([row('freesound:1'),row('freesound:1','engine_idling'),row('freesound:2')],{'freesound:1'},[],set())
        self.assertEqual(len(excluded['freesound:1']),2);self.assertEqual(len(kept),1)
    def test_transitive_known_author_expansion(self):
        edges=[dict(child='freesound:1',parent='author'),dict(child='freesound:2',parent='author')]
        self.assertEqual(expand_known({'freesound:1'},edges),{'freesound:1','freesound:2'})
    def test_unknown_nodes_not_marked_known(self):
        self.assertEqual(expand_known({'freesound:1'},[]),{'freesound:1'})
    def test_fold_conflict_excluded_without_overlap_assumption(self):
        kept,excluded,reasons=select([row('freesound:3',fold=1),row('freesound:3',fold=2)],set(),[],{'freesound:3'})
        self.assertEqual(kept,[]);self.assertEqual(len(excluded),1)
        self.assertIn('same_fsID_in_multiple_original_folds',reasons['freesound:3'])
    def test_all_exclusion_reasons_preserved(self):
        _,_,reasons=select([row('freesound:1')],{'freesound:1'},[],{'freesound:1'})
        self.assertEqual(len(reasons['freesound:1']),2)
    def test_retained_records_unchanged(self):
        original=row('freesound:4',fold=8);original['seconds']=.05
        kept,_,_=select([original],set(),[],set())
        self.assertIs(kept[0],original);self.assertEqual(kept[0]['seconds'],.05)
    def test_cycle_is_bounded(self):
        self.assertEqual(expand_known({'freesound:1'},[dict(child='freesound:1',parent='x'),dict(child='x',parent='freesound:1')]),{'freesound:1'})


if __name__=='__main__':unittest.main()
