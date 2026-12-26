"""Rebuild a receivables snapshot using only local, synthetic postings."""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date
from pathlib import Path
import argparse
import csv
import json
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
QUERIES = (ROOT / 'age.sql').read_text(encoding='utf-8')
DATES = ['2026-11-30', '2026-12-07', '2026-12-15']
BANDS = ('current', '1-30', '31-60', '61-90', '91+')
SCHEMA = """
CREATE TABLE invoices(
  id TEXT PRIMARY KEY, store TEXT NOT NULL, issued TEXT NOT NULL, due TEXT NOT NULL,
  cents INTEGER NOT NULL CHECK(cents>0)
) STRICT;
CREATE TABLE events(
  id TEXT PRIMARY KEY, invoice TEXT, posted TEXT NOT NULL, recorded TEXT NOT NULL,
  cents INTEGER NOT NULL CHECK(cents>0), kind TEXT NOT NULL, undo TEXT UNIQUE
) STRICT;
CREATE INDEX postings ON events(invoice, recorded);
"""


def valid_day(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError('ISO date required')
    return value


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(obj, fields, pattern):
    require(isinstance(obj, dict) and set(obj) == set(fields.split()), 'Unexpected columns')
    require(isinstance(obj['id'], str) and re.fullmatch(pattern, obj['id']), 'Invalid key')
    require(type(obj['cents']) is int and 1 <= obj['cents'] <= 1_000_000_000, 'Invalid cents')


def select_rows(data, day):
    """Separate retries from defects. An unresolved payment stays unapplied."""
    valid_day(day)
    require(isinstance(data, dict) and set(data) == {'invoices', 'events'}, 'Expected two lists')
    for it in data.values():
        require(isinstance(it, list) and len(it) <= 100_000, 'Invalid batch')
    invoices, events = {}, {}
    retries = 0
    for row in data['invoices']:
        check(row, 'id store issued due cents', r'F[0-9]{2,6}')
        require(valid_day(row['issued']) <= valid_day(row['due']), 'Due before issue')
        require(row['store'] in ('Centro', 'Norte', 'Sur'), 'Unknown branch')
        if row['issued'] > day:
            continue
        require(row['id'] not in invoices, 'Repeated invoice')
        invoices[row['id']] = row

    for row in data['events']:
        check(row, 'id invoice posted recorded cents kind undo', r'[PNR][0-9]{2,6}')
        require(valid_day(row['posted']) <= valid_day(row['recorded']), 'Impossible capture')
        if row['recorded'] > day:
            continue
        require(row['invoice'] is None or
                isinstance(row['invoice'], str) and re.fullmatch(r'F[0-9]{2,6}', row['invoice']),
                'Invalid reference')
        kind = row['kind']
        require(kind in ('payment', 'credit', 'reverse'), 'Unknown event')
        require(row['id'][0] == {'payment': 'P', 'credit': 'N', 'reverse': 'R'}[kind], 'Key prefix')
        if kind == 'reverse':
            require(isinstance(row['undo'], str) and re.fullmatch(r'P[0-9]{2,6}', row['undo']),
                    'Missing payment reference')
        else:
            require(row['undo'] is None, 'Unexpected payment reference')
        if row['id'] in events:
            require(row == events[row['id']], 'Conflicting postings')
            retries += 1
        events[row['id']] = row

    reversed_ids = set()
    linked, held = [], []
    for key, row in sorted(events.items(), key=lambda pair: (pair[1]['recorded'], pair[0])):
        doc = invoices.get(row['invoice'])
        if not doc or row['posted'] < doc['issued']:
            require(row['kind'] == 'payment', 'An adjustment must match its document')
            issue = 'missing' if row['invoice'] is None else 'unknown' if not doc else 'advance'
            held.append(dict(row, issue=issue))
            continue
        if row['kind'] == 'reverse':
            prior = events.get(row['undo'])
            require(prior and prior['kind'] == 'payment' and prior['invoice'] == row['invoice']
                    and prior['cents'] == row['cents'] and prior['posted'] >= doc['issued']
                    and prior['posted'] <= row['posted'] and prior['recorded'] <= row['recorded']
                    and prior['id'] not in reversed_ids, 'Invalid reversal')
            reversed_ids.add(prior['id'])
        linked.append(row)
    return list(invoices.values()), linked, held, retries


def report(data, day):
    invoices, events, held, retries = select_rows(data, day)
    with closing(sqlite3.connect(':memory:')) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        db.executemany('INSERT INTO invoices VALUES(:id,:store,:issued,:due,:cents)', invoices)
        db.executemany('INSERT INTO events VALUES(:id,:invoice,:posted,:recorded,:cents,:kind,:undo)', events)
        rows = list(map(dict, db.execute(QUERIES, {'day': day})))
    postings = defaultdict(list)
    for item in events:
        postings[item['invoice']].append(item)
    for row in rows:
        row['items'] = postings[row['id']]
    totals = {key: sum(x[key] for x in rows)
              for key in ('cents', 'paid', 'credits', 'balance', 'overdue', 'excess')}
    totals.update(held=sum(x['cents'] for x in held), retries=retries,
                  documents=len(rows), open=sum(x['balance'] > 0 for x in rows),
                  past=sum(x['overdue'] > 0 for x in rows),
                  unapplied=len(held), posted=len(events))
    bands = {b: sum(x['balance'] for x in rows if x['band'] == b) for b in BANDS}
    verify(invoices, events, rows, totals, bands)
    return dict(day=day, totals=totals, bands=bands, rows=rows, held=held)


def verify(invoices, events, rows, t, bands):
    """Independent controls over raw rows, without summing query joins."""
    require(t['documents'] == len(invoices), 'Document count')
    require(t['cents'] == sum(i['cents'] for i in invoices), 'Issued total')
    by_type = Counter()
    for event in events:
        by_type[event['kind']] += event['cents']
    require(t['paid'] == by_type['payment'] - by_type['reverse'], 'Receipt control')
    require(t['credits'] == by_type['credit'], 'Credit control')
    require(t['cents'] - t['paid'] - t['credits'] + t['excess'] == t['balance'], 'Open balance')
    require(sum(bands.values()) == t['balance'] and
            t['balance'] - bands['current'] == t['overdue'], 'Band total')
    require(all(len(x['items']) == x['entries'] for x in rows), 'Event trace')


def load(path=ROOT / 'example.json'):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def build():
    # Only export the included ledger.
    dest = ROOT / 'docs'
    data = load()
    history = [report(data, day) for day in DATES]
    (dest / 'snapshots.json').write_text(json.dumps(history, ensure_ascii=False, indent=2) + '\n',
                                         encoding='utf-8')
    columns = ['cutoff', 'id', 'store', 'issued', 'due', 'cents', 'paid', 'credits',
               'balance', 'excess', 'overdue', 'days', 'band']
    with (dest / 'snapshots.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, columns, extrasaction='ignore', lineterminator='\n')
        writer.writeheader()
        for record in history:
            for row in record['rows']:
                writer.writerow(dict(row, cutoff=record['day']))
    print(json.dumps({r['day']: r['totals'] for r in history}, indent=2))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--as-of', default=DATES[0])
    p.add_argument('--file', type=Path, default=ROOT / 'example.json')
    p.add_argument('--export', action='store_true', help='Regenerate only synthetic files')
    p.add_argument('--demo', action='store_true', dest='export', help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.export:
        if args.file != ROOT / 'example.json' or args.as_of != DATES[0]:
            p.error('--export always uses the included inputs')
        build()
    else:
        print(json.dumps(report(load(args.file), args.as_of), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
