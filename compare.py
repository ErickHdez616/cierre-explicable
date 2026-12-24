"""Compare every daily snapshot with direct event scans, without the SQL query."""
from datetime import date, timedelta
from close import load, report
from decimal import Decimal

data = load()
rows = tests = 0
for offset in range(191):
    day = (date(2026, 7, 1) + timedelta(days=offset)).isoformat()
    result = report(data, day)
    selected = [i for i in data['invoices'] if i['issued'] <= day]
    assert [i['id'] for i in selected] == [x['id'] for x in result['rows']]
    unique = {e['id']: e for e in data['events'] if e['recorded'] <= day and e['posted'] <= day}
    for doc, row in zip(selected, result['rows']):
        gross = Decimal(doc['cents']) / 100
        for posting in unique.values():
            if posting['invoice'] == doc['id']:
                gross += Decimal(posting['cents']) / 100 * (1 if posting['kind'] == 'reverse' else -1)
        due = max(0, gross * 100) if doc['due'] < day else 0
        delta = (date.fromisoformat(day) - date.fromisoformat(doc['due'])).days
        assert (row['net'], row['overdue'], row['days'], row['balance'], row['excess']) == (
            gross * 100, due, delta, max(0, gross * 100), max(0, -gross * 100))
        rows += 1
    tests += 1
print(f'{tests} days / {rows} invoice-day rows / {rows * 5} individual fields match')
