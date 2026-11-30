"""Synthetic schema faults; not sound labels or listening results."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('gate', Path(__file__).resolve().parents[1] / 'scripts/review_gate_e121.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ReviewGate(unittest.TestCase):
    def setUp(self):
        self.sources = [dict(clip_id='fixture', source_group='generated:g1', sha256='a'*64,
                             role='exploratory_only', project_exposure='explored', seconds=1,
                             license='generated test fixture', source_url='generated:test')]
        self.rows = [dict(clip_id='fixture', source_group='generated:g1', source_sha256='a'*64,
                          target=t, present='', status='pending', reviewer='', reviewed_utc='',
                          protocol='e121-v1', coverage='') for t in ('siren', 'car_horn')]

    def test_pending_never_yields_accuracy(self):
        r = gate.audit(self.sources, self.rows)
        self.assertEqual(r['pending_rows'], 2)
        self.assertIsNone(r['accuracy'])

    def test_seen_source_cannot_be_fresh_test(self):
        self.sources[0]['role'] = 'confirmatory_test'
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_source_group_cannot_cross_roles(self):
        self.sources.append(self.sources[0] | dict(clip_id='second', sha256='b'*64, role='train'))
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_same_bytes_cannot_be_new_source(self):
        self.sources.append(self.sources[0] | dict(clip_id='second', source_group='generated:g2'))
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_changed_sha_rejected(self):
        self.rows[0]['source_sha256'] = 'b'*64
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_pending_cannot_smuggle_truth(self):
        self.rows[0]['present'] = '1'
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_uncertain_never_binary(self):
        self.rows[0].update(status='uncertain', reviewer='synthetic fixture', reviewed_utc='fixture', present='1')
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_missing_second_target_rejected(self):
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows[:1])

    def test_absence_requires_full_clip(self):
        self.rows[0].update(status='verified', reviewer='synthetic fixture', reviewed_utc='fixture', present='0')
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)

    def test_historical_third_target_rejected(self):
        self.rows[0]['target'] = 'bicycle_bell'
        with self.assertRaises(ValueError): gate.audit(self.sources, self.rows)


if __name__ == '__main__': unittest.main()
