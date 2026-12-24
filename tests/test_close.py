"""Tests are independent from the browser view and use integer cents."""
from copy import deepcopy
from datetime import date, timedelta
import csv
import json
import subprocess
import sys
import unittest

from close import DATES, ROOT, load, report, select_rows, verify

DAY = DATES[0]


class Cutoff(unittest.TestCase):
    def setUp(self):
        self.data = load()

    def result(self, day=DAY):
        return report(self.data, day)

    def one(self, id_, d=DAY):
        return next(x for x in self.result(d)['rows'] if x['id'] == id_)

    def event(self, id_):
        return next(x for x in self.data['events'] if x['id'] == id_)

    def test_control_totals_first_cut(self):
        self.assertEqual(self.result()['totals'], {
            'cents': 10801074, 'paid': 4453574, 'credits': 133499, 'balance': 6249001,
            'overdue': 3436501, 'excess': 35000, 'held': 156000, 'retries': 1,
            'documents': 15, 'open': 12, 'past': 7, 'unapplied': 2, 'posted': 16
        })

    def test_residual_is_never_negative_in_ageing(self):
        self.assertEqual(self.one('F06')['balance'], 0)
        self.assertEqual(self.one('F06')['excess'], 15000)
        self.assertEqual(self.one('F06')['net'], -15000)

    def test_day_of_due_date_is_current(self):
        self.assertEqual(self.one('F11')['overdue'], 0)
        self.assertEqual(self.one('F11', '2026-12-01')['overdue'], 1150000)

    def test_no_past_events_before_first_invoice(self):
        self.assertEqual(self.result('2026-01-01')['totals']['documents'], 0)

    def test_first_cut_is_historical_even_after_late_capture(self):
        self.assertEqual(self.one('F09')['balance'], 460000)
        self.assertEqual(self.one('F09', '2026-12-02')['balance'], 460000)
        self.assertEqual(self.one('F09', '2026-12-03')['balance'], 0)

    def test_new_cut_may_improve_open_while_past_due_grows(self):
        a = self.result()['totals']
        b = self.result(DATES[1])['totals']
        self.assertEqual(b['balance'] - a['balance'], -1118453)
        self.assertEqual(b['overdue'] - a['overdue'], 150000)

    def test_different_days_are_snapshots(self):
        self.assertEqual(self.result(DATES[2])['totals']['balance'], 4436501)
        self.assertEqual(self.result(DATES[2])['totals']['overdue'], 3036501)

    def test_credits_do_not_count_as_cash(self):
        a = self.one('F01')
        self.assertEqual((a['entries'], a['paid'], a['credits']), (3, 650050, 100000))

    def test_reversed_payment_reopens(self):
        self.assertEqual(self.one('F05', '2026-11-21')['paid'], 250000)
        self.assertEqual(self.one('F05', '2026-11-22')['paid'], 0)
        self.assertEqual(self.one('F05', '2026-12-07')['balance'], 0)

    def test_multiple_postings_do_not_inflate_issued(self):
        self.assertEqual(self.one('F01')['cents'], 1250050)
        self.assertEqual(self.one('F01', DATES[1])['cents'], 1250050)

    def test_missing_invoice_is_not_in_paid(self):
        held = self.result()['held']
        self.assertEqual([h['issue'] for h in held], ['missing', 'unknown'])
        self.data['events'].remove(self.event('P14'))
        self.assertEqual(self.result()['totals']['paid'], 4453574)

    def test_advance_never_auto_assigned(self):
        self.event('P14')['invoice'] = 'F15'
        self.assertEqual(self.result()['held'][1]['issue'], 'advance')
        self.assertEqual(self.one('F15')['paid'], 0)

    def test_missing_and_invalid_dates(self):
        for day in ['20261130', '2026-11-31', '30/11/26', '2026-11', None]:
            with self.subTest(day=day), self.assertRaises(ValueError):
                self.result(day)

    def test_statement_consistent_after_sort(self):
        ref = self.result()
        for seq in self.data.values():
            seq.reverse()
        self.assertEqual(self.result(), ref)

    def test_duplicate_retry(self):
        a = self.result()['totals']
        self.data['events'] += [self.event('P01').copy()] * 1000
        b = self.result()['totals']
        self.assertEqual(b.pop('retries') - a.pop('retries'), 1000)
        self.assertEqual(a, b)

    def test_conflict_becomes_known_after_cutoff(self):
        self.data['events'].append(dict(self.event('P01'), recorded='2026-12-02', cents=8000))
        self.assertEqual(self.result()['totals']['documents'], 15)
        with self.assertRaises(ValueError):
            self.result('2026-12-02')

    def test_duplicate_invoice(self):
        self.data['invoices'].append(self.data['invoices'][0])
        with self.assertRaises(ValueError):
            self.result()

    def test_credit_needs_a_reference(self):
        self.event('N01')['invoice'] = None
        with self.assertRaises(ValueError):
            self.result()

    def test_reversal_requires_exact_original(self):
        original = self.event('R01').copy()
        for field, value in [('invoice', 'F01'), ('undo', 'P99'), ('cents', 5),
                             ('posted', '2026-11-14'), ('undo', 'N01'), ('undo', [])]:
            self.event('R01').update(original)
            self.event('R01')[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.result()

    def test_cannot_reverse_twice(self):
        self.data['events'].append(dict(self.event('R01'), id='R03'))
        with self.assertRaises(ValueError):
            self.result()

    def test_no_blank_or_bool_or_float_money(self):
        for money in [None, 0, -1, '1000', True, 0.1, 1_000_000_001]:
            self.event('P01')['cents'] = money
            with self.subTest(money=money), self.assertRaises(ValueError):
                self.result()

    def test_future_invoice_is_not_known_yet(self):
        self.event('P14')['invoice'] = 'F18'
        self.assertEqual(self.result()['held'][1]['issue'], 'unknown')

    def test_capture_cannot_predate_payment(self):
        self.event('P15')['recorded'] = '2026-11-28'
        with self.assertRaises(ValueError):
            self.result()

    def test_contract_for_optional_columns(self):
        self.event('P12')['notes'] = 'extra'
        with self.assertRaises(ValueError):
            self.result()

    def test_one_cent_overpayment(self):
        self.event('P10')['cents'] = 830001
        row = self.one('F10')
        self.assertEqual([row['balance'], row['overdue'], row['excess']], [0, 0, 1])

    def test_bands_at_limits(self):
        self.data['events'] = []
        target = self.data['invoices'][0]
        for n, band in [(0, 'current'), (1, '1-30'), (30, '1-30'), (31, '31-60'),
                        (60, '31-60'), (61, '61-90'), (90, '61-90'), (91, '91+')]:
            target['due'] = (date.fromisoformat(DAY) - timedelta(days=n)).isoformat()
            with self.subTest(days=n):
                self.assertEqual(self.one('F01')['band'], band)

    def test_control_failure_is_detected(self):
        report_ = self.result()
        invoices, events, *_ = select_rows(self.data, DAY)
        for key in ['paid', 'credits', 'documents', 'balance', 'cents', 'excess', 'overdue']:
            broken = deepcopy(report_['totals'])
            broken[key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(invoices, events, report_['rows'], broken, report_['bands'])

    def test_example_file_and_default_cli_reproduce_the_same_december_report(self):
        def run(*options):
            cmd = [sys.executable, '-B', '-X', 'utf8', 'close.py', *options, '--as-of', DATES[1]]
            return json.loads(subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True).stdout)

        explicit = run('--file', 'example.json')
        self.assertEqual(explicit, run())
        self.assertEqual(explicit, self.result(DATES[1]))

    def test_overdue_change_is_explained_by_six_distinct_invoices(self):
        before, after = (self.result(day) for day in DATES[:2])
        previous = {row['id']: row['overdue'] for row in before['rows']}
        delta = {row['id']: row['overdue'] - previous.get(row['id'], 0)
                 for row in after['rows'] if row['overdue'] != previous.get(row['id'], 0)}
        self.assertEqual(delta, {'F01': -200000, 'F05': -750000, 'F09': -460000,
                                 'F11': 1150000, 'F12': 120000, 'F13': 290000})
        self.assertEqual(sum(v for v in delta.values() if v > 0), 1560000)
        self.assertEqual(sum(v for v in delta.values() if v < 0), -1410000)
        self.assertEqual(sum(delta.values()), after['totals']['overdue'] - before['totals']['overdue'])

    def test_csv_has_one_exact_row_per_cutoff_and_invoice(self):
        with (ROOT / 'docs/snapshots.csv').open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 50)
        self.assertEqual(len({(r['cutoff'], r['id']) for r in rows}), 50)
        columns = 'id store issued due cents paid credits balance excess overdue days band'.split()
        expected = []
        for day in DATES:
            for row in self.result(day)['rows']:
                expected.append({'cutoff': day, **{k: str(row[k]) for k in columns}})
        self.assertEqual(rows, expected)

    def test_served_views_equal_rebuilt_data(self):
        a = json.loads((ROOT / 'docs/snapshots.json').read_text(encoding='utf-8'))
        self.assertEqual(a, [self.result(day) for day in DATES])


if __name__ == '__main__':
    unittest.main()
