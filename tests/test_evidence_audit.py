"""Standard-library regressions. Synthetic timing cases never enter saved outcomes."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import evidence_audit as audit
from event_outcomes import evaluate


class EvidenceTests(unittest.TestCase):
    def test_archived_inputs(self):
        actual = audit.audit()
        self.assertEqual(actual, audit.read(audit.REGISTRY.with_name('results.json')))
        self.assertEqual(actual['recordings']['either_hits_wrong_class_only_at_020'], 1)
        self.assertEqual(actual['timing']['counts']['car_horn_480_short']['at_least_150ms_left'], 0)
        self.assertEqual(actual['parity']['0.2']['v1_asset']['either_changed'], 75)
        self.assertEqual(actual['parity']['0.2']['original_float']['either_changed'], 0)
        self.assertEqual(len(actual['exposure']['test_targets']['prior_source_ids']), 5)

    def test_known_and_repeated(self):
        _, keys, hashes = audit.exposure()
        fresh = dict(source_group='freesound:999999999', role='test', sha256='a'*64)
        audit.screen([fresh], keys, hashes)
        for other in [dict(fresh, source_group='freesound:138468'),
                      dict(fresh, sha256=next(iter(hashes))),
                      dict(fresh, source_group='freesound:00138468'),
                      dict(fresh, source_group='unknown'), dict(fresh, sha256='bad')]:
            with self.assertRaises(ValueError):
                audit.screen([other], keys, hashes)
        for other in [dict(fresh, sha256='b'*64), dict(fresh, source_group='freesound:999999998')]:
            with self.assertRaises(ValueError):
                audit.screen([fresh, dict(other, role='train')], keys, hashes)

    def test_invalid_pairs(self):
        for data in [[], [[0, float('nan')]], [[0, 2]], [[.2]]]:
            with self.assertRaises(ValueError):
                audit.compare([[.1,.2]], data, .2)
        with self.assertRaises(ValueError):
            audit.index([1,1], lambda v: v)
        self.assertEqual(audit.compare([[.2,0]], [[0,.2]], .2)['either_changed'], 0)

    def session(self):
        return dict(source_group='fixture', sha256='a'*64, duration_ms=1000, review='complete',
                    events=[dict(target='siren', start_ms=100, end_ms=300),
                            dict(target='car_horn', start_ms=200, end_ms=400),
                            dict(target='car_horn', start_ms=600, end_ms=650)],
                    marks=[dict(input_end_ms=90, at_ms=110), dict(input_end_ms=110, at_ms=130),
                           dict(input_end_ms=120, at_ms=160), dict(input_end_ms=640, at_ms=680)])

    def test_events(self):
        session = self.session()
        score = evaluate(dict(stage='request', condition='fixture', sessions=[session]))
        self.assertEqual(score['events'], 2)
        self.assertEqual(score['timely_recall'], .5)
        self.assertEqual(score['matched_delays_ms'], [30])
        self.assertEqual(score['unmatched_marks'], 3)
        self.assertIsNone(score['negative_marks_per_hour'])

    def test_negative_and_exclusions(self):
        session = dict(self.session(), events=[], duration_ms=3600000, marks=[dict(at_ms=300)])
        score = evaluate(dict(stage='button', condition='fixture', sessions=[
            session, dict(session, sha256='b'*64, review='uncertain')]))
        self.assertIsNone(score['timely_recall'])
        self.assertEqual(score['negative_marks_per_hour'], 1)
        self.assertEqual(score['excluded'], 1)

    def test_reject_bad_clocks_and_duplicates(self):
        s = self.session()
        for sessions in [[s,s], [dict(s, marks=[dict(input_end_ms=200,at_ms=199)])],
                         [dict(s, duration_ms=0)], [dict(s, marks=list(reversed(s['marks'])))]]:
            with self.assertRaises(ValueError):
                evaluate(dict(stage='acoustic', condition='fixture', sessions=sessions))


if __name__ == '__main__':
    unittest.main()
