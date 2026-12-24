import unittest
from router import read, compare, resolve, baseline, FIELDS, DAYS

reports = read('docs/snapshots.json')
primary = read('docs/tasks.json')['questions']
answers = read('docs/choices.json')
reference = read('tests/expected.json')
independent = read('docs/second.json')
holdout = read('tests/second-key.json')


class Selection(unittest.TestCase):
    def test_first_attempt(self):
        self.assertEqual(compare(primary, answers, reference), {
            'correct': 27, 'avoided': 13, 'wrong': 0, 'unsupported': 0, 'missed': 0})

    def test_independent_batch(self):
        score = compare(independent['questions'], independent['choices'], holdout)
        self.assertEqual((score['correct'], score['avoided']), (15, 9))

    def test_baseline(self):
        score = compare(primary, list(map(baseline, primary)), reference)
        self.assertEqual((score['correct'], score['avoided'], score['wrong']), (8, 10, 11))

    def test_resolve_all(self):
        for r in answers + independent['choices']:
            result = resolve(r, reports, r['id'])
            if result is None:
                self.assertIsNone(r['key'])
            else:
                self.assertEqual(result['day'], r['day'])
                self.assertEqual(result['field'], r['key'])

    def test_selected_amount_is_always_from_ledger(self):
        self.assertEqual(resolve(answers[0], reports, 'Q01')['amount'], 6249001)

    def test_amounts_and_counts_are_different(self):
        self.assertEqual(resolve(answers[0], reports, 'Q01')['unit'], 'centavos')
        self.assertEqual(resolve(answers[4], reports, 'Q05')['unit'], 'count')

    def test_invalid_numbers_dates_and_fields(self):
        for ref in answers + independent['choices']:
            for field, value in [('id', 'different'), ('amount', 99), ('day', '2026-12-30'),
                                 ('key', 'other'), ('key', []), ('extra', False)]:
                with self.subTest(id=ref['id'], field=field), self.assertRaises(ValueError):
                    resolve({**ref, field: value}, reports, ref['id'])

    def test_bad_date_index(self):
        for data in [reports[1:], reports + reports[:1]]:
            with self.assertRaises(ValueError):
                resolve(answers[0], data, 'Q01')

    def test_even_one_wrong_metric_can_pass_the_schema(self):
        # A selection error can be valid for the ledger and wrong for the question.
        a = resolve(dict(answers[0], key='held'), reports, 'Q01')
        self.assertEqual(a['amount'], 156000)
        self.assertNotEqual(a['amount'], resolve(answers[0], reports, 'Q01')['amount'])

    def test_well_formed_alternatives_require_intent_review(self):
        accepted = 0
        for r in reference + holdout:
            if r['key'] is None:
                continue
            for day in DAYS:
                for key in sorted(FIELDS):
                    if (key, day) == (r['key'], r['day']):
                        continue
                    candidate = dict(r, key=key, day=day)
                    self.assertIsNotNone(resolve(candidate, reports, r['id']))
                    accepted += 1
        self.assertEqual(accepted, 1470)

    def test_difference_needs_two_cuts_even_when_a_single_reference_is_valid(self):
        item = next(row for row in independent['questions'] if row['id'] == 'B03')
        saved = next(row for row in independent['choices'] if row['id'] == item['id'])
        self.assertIsNone(resolve(saved, reports, item['id']))
        earlier = resolve(baseline(item), reports, item['id'])
        self.assertEqual((earlier['day'], earlier['field'], earlier['amount']),
                         ('2026-11-30', 'overdue', 3436501))
        later = resolve(dict(saved, day='2026-12-07', key='overdue'), reports, item['id'])
        self.assertEqual(later['amount'] - earlier['amount'], 150000)

    def test_no_report_changes_when_replaying_questions(self):
        for r in answers + independent['choices']:
            resolve(r, reports, r['id'])
        self.assertEqual(reports, read('docs/snapshots.json'))

    def test_cannot_score_an_incomplete_batch(self):
        with self.assertRaises(ValueError):
            compare(primary, answers[1:], reference)
