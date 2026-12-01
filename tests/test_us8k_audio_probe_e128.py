"""Acquisition identity and bounded selection checks; no network/model/audio device."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from us8k_audio_probe_e128 import choose,asset_url,checked_row


def row(sid,name=None,category='car_horn',fold=1,duration=.5):
    return dict(fsID=str(sid),slice_file_name=name or f'{sid}-1.wav',
                **{'class':category},fold=str(fold),classID='1',salience='1',start='0',end=str(duration))


class Acquisition(unittest.TestCase):
    def test_selection_order_independent(self):
        rows=[row(i) for i in range(20)]
        self.assertEqual(choose(rows),choose(list(reversed(rows))))
    def test_one_slice_per_source_across_strata(self):
        rows=[row(1),row(1,'other.wav',duration=2),row(2,duration=2)]
        selected,_=choose(rows,1)
        self.assertEqual([r['fsID'] for r in selected],['1','2'])
    def test_holdout_folds_never_selected(self):
        selected,_=choose([row(1,fold=9),row(2,fold=10),row(3,fold=8),row(4,fold=0)])
        self.assertEqual([r['fsID'] for r in selected],['3'])
    def test_boundary_and_shortages_explicit(self):
        selected,strata=choose([row(1,duration=.975)],4)
        self.assertEqual(len(selected),1)
        self.assertEqual([s['selected'] for s in strata],[0,1,0,0])
        self.assertTrue(all(s['requested']==4 for s in strata))
    def test_row_identity_checks_every_field(self):
        expected=row(1);payload={'rows':[{'row':expected.copy()}]}
        self.assertEqual(checked_row(payload,expected),expected)
        changes=dict(slice_file_name='other.wav',fsID='2',fold='2',classID='3',
                     salience='2',start='1',end='2',**{'class':'siren'})
        for key,value in changes.items():
            with self.subTest(key=key):
                bad=copy.deepcopy(payload);bad['rows'][0]['row'][key]=value
                with self.assertRaises(ValueError):checked_row(bad,expected)
    def test_nonfinite_time_rejected(self):
        for value in ('NaN','Infinity','-Infinity'):
            bad=row(1);bad['start']=value
            with self.assertRaises(ValueError):checked_row({'rows':[{'row':bad}]},row(1))
    def test_missing_or_ambiguous_row_rejected(self):
        for rows in ([],[{'row':row(1)},{'row':row(1)}]):
            with self.assertRaises(ValueError):checked_row({'rows':rows},row(1))
    def test_only_explicit_wav_preferred(self):
        sources=[dict(src='https://datasets-server.huggingface.co/a.mp3',type='audio/mpeg'),
                 dict(src='https://datasets-server.huggingface.co/a.wav?x=1',type='audio/wav')]
        self.assertEqual(asset_url(sources),(sources[1]['src'],'audio/wav'))
        self.assertEqual(asset_url(sources[0]),(sources[0]['src'],'audio/mpeg'))
    def test_host_spoof_and_credentials_rejected(self):
        for url in ('http://huggingface.co/a','https://huggingface.co.evil.example/a',
                    'https://user@huggingface.co/a','https://unrelated.example/a'):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):asset_url(dict(src=url))


if __name__=='__main__':unittest.main()
