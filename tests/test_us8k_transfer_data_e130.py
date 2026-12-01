import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from us8k_transfer_data_e130 import select,acquire


def row(sid,fold=1,name=None):
    return dict(fsID=str(sid),fold=str(fold),slice_file_name=name or f'{sid}-1.wav',**{'class':'car_horn'})


class Sources(unittest.TestCase):
    def test_original_roles(self):
        selected,_=select([row(1,6),row(2,7),row(3,8),row(4,9),row(5,10)],set())
        self.assertEqual({r['fsID']:r['role'] for r in selected},{'1':'train','2':'validation','3':'validation','4':'test','5':'test'})
    def test_explored_sources_excluded_entirely(self):
        selected,_=select([row(1),row(1,name='alias.wav'),row(2,7)],{'freesound:1'})
        self.assertEqual([r['fsID'] for r in selected],['2'])
    def test_one_original_id_across_all_roles(self):
        selected,_=select([row(1),row(1,7),row(1,10),row(1,name='take2.wav')],set())
        self.assertEqual(len(selected),1)
    def test_order_independent(self):
        rows=[row(i) for i in range(60)]
        self.assertEqual(select(rows,set()),select(list(reversed(rows)),set()))
    def test_shortage_not_filled_from_other_folds(self):
        _,counts=select([row(1,1)],set())
        self.assertEqual([(r['requested'],r['selected']) for r in counts],[(30,1),(6,0),(6,0)])
    def test_test_audio_not_an_acquisition_option(self):
        with self.assertRaises(ValueError):acquire('test')


if __name__=='__main__':unittest.main()
