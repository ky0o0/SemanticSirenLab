import csv
import io
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import survey_denominators as survey


def csv_input(rows, header=None):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header if header is not None else
                    ['Q' + str(q) + '．' + text for q, text in survey.QUESTIONS.items()])
    writer.writerows(rows)
    buf.seek(0)
    return buf


class SurveyTests(unittest.TestCase):
    def test_different_people_and_multiselect(self):
        first, second = list(survey.OPTIONS)[:2]
        doc = survey.audit(csv_input([
            ['使用する','主にANCを使用する','ある','ない','',first+', '+second],
            ['使用しない','','','','',second],
            ['使用する','','覚えていない','ある','ANCを使用していた',''],
            ['']*6]))
        self.assertEqual(doc['rows'], 3)
        self.assertEqual(doc['by_question']['11']['answered'], 2)
        self.assertEqual(doc['by_question']['23']['answered'], 2)
        self.assertEqual(doc['checks']['q11_and_q23_answered'], 1)
        self.assertEqual(doc['checks']['q11_blank_among_nonusers'], 1)
        self.assertEqual(doc['q11'], {'yes':1,'unsure':1})
        self.assertEqual(doc['q23_people_per_choice'], {'pause':1,'duck':2})

    def test_never_echo_free_text_or_silently_drop_conflicts(self):
        item = next(s for s, tag in survey.OPTIONS.items() if tag == 'none')
        doc = survey.audit(csv_input([['','','PRIVATE','','test',item+','+item+', PRIVATE']]))
        self.assertNotIn('PRIVATE', str(doc))
        self.assertEqual(doc['q23_people_per_choice'], {'none':1,'unmapped':1})
        self.assertEqual(doc['checks']['q23_duplicate_tokens'], 1)
        self.assertEqual(doc['checks']['q23_exclusive_conflict'], 1)
        self.assertEqual(doc['checks']['q19_outside_q13_yes'], 1)

    def test_reconciliation_catches_wrong_counts_even_with_matching_totals(self):
        fixture = dict(rows=457, by_question={'11':dict(answered=426)},
                       q11=dict(yes=250, no=127, unsure=49))
        self.assertEqual(survey.reconcile_poster(fixture), {})
        fixture['q11'].update(yes=249, no=128)
        self.assertEqual(set(survey.reconcile_poster(fixture)), {'yes', 'no'})

    def test_a_subset_must_not_be_certified_as_the_poster(self):
        result = survey.audit(csv_input([['使用する','','ある','ない','','']]))
        before = str(result)
        self.assertEqual(survey.reconcile_poster(result)['rows']['observed'], 1)
        self.assertEqual(str(result), before)

    def test_reject_wrong_form_or_ragged_rows(self):
        for stream in [csv_input([['x']],['Q11．wrong']), csv_input([['x']]), csv_input([])]:
            with self.assertRaises(ValueError):
                survey.audit(stream)


if __name__ == '__main__':
    unittest.main()
