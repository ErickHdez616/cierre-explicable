"""Route a question to one approved fact. Narrative text cannot set an amount."""
from pathlib import Path
from collections import Counter
import json
import re

ROOT = Path(__file__).resolve().parent
DAYS = ('2026-11-30', '2026-12-07', '2026-12-15')
FIELDS = {'balance', 'overdue', 'held', 'open', 'past', 'cents', 'credits', 'unapplied',
          'paid', 'excess', 'documents', 'current'}


def baseline(item):
    """Basic literal search. The first matching rule wins."""
    text = item['question'].lower()
    dates = [(r'30 de noviembre|30/11|nov(?:ember)? 30|cierre de noviembre', DAYS[0]),
             (r'7 de diciembre|7/12|dec(?:ember)? 7', DAYS[1]),
             (r'15 de diciembre|15/12|dec(?:ember)? 15', DAYS[2])]
    words = [(r'notas de crédito|credit notes', 'credits'),
             (r'a favor|overapplication', 'excess'),
             (r'pendiente|abierto|outstanding|open', 'balance'),
             (r'vencid|atrasad|overdue|past due', 'overdue'),
             (r'pagos|cobros|cash', 'paid'),
             (r'factura|invoice', 'documents')]
    day = next((d for pat, d in dates if re.search(pat, text)), None)
    key = next((k for pat, k in words if re.search(pat, text)), None)
    if not (key and day):
        day = key = None
    return dict(id=item['id'], day=day, key=key)


def resolve(choice, snapshots, request_id):
    """Return a value from the selected snapshot only. This cannot check intent."""
    if (not isinstance(choice, dict) or set(choice) != {'id', 'day', 'key'}
            or choice['id'] != request_id):
        raise ValueError('Invalid choice')
    day, key = choice['day'], choice['key']
    if day is None and key is None:
        return None
    if not isinstance(key, str) or key not in FIELDS or day not in DAYS:
        raise ValueError('Unknown reference')
    versions = [r for r in snapshots if r['day'] == day]
    if len(versions) != 1:
        raise ValueError('Need one snapshot')
    report = versions[0]
    source = 'bands' if key == 'current' else 'totals'
    value = report[source].get(key)
    if type(value) is not int or value < 0:
        raise ValueError('Invalid number')
    unit = 'count' if key in {'documents', 'open', 'past', 'unapplied'} else 'centavos'
    return dict(day=day, field=key, source=source, amount=value, unit=unit)


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def compare(questions, outputs, expected):
    ids = [r['id'] for r in questions]
    if len(set(ids)) != len(ids) or ids != [r['id'] for r in outputs] or ids != [r['id'] for r in expected]:
        raise ValueError('One choice per task in order')
    results = Counter(correct=0, avoided=0, wrong=0, unsupported=0, missed=0)
    for proposed, gold in zip(outputs, expected):
        if proposed == gold:
            results['correct' if gold['key'] else 'avoided'] += 1
        elif not proposed['key']:
            results['missed'] += 1
        else:
            results['wrong' if gold['key'] else 'unsupported'] += 1
    return dict(results)


if __name__ == '__main__':
    items = read('docs/tasks.json')['questions']
    snapshots = read('docs/snapshots.json')
    for method, outputs in [('literal', list(map(baseline, items))), ('ai', read('docs/choices.json'))]:
        for item, output in zip(items, outputs):
            resolve(output, snapshots, item['id'])
        print(method, compare(items, outputs, read('tests/expected.json')))
    other = read('docs/second.json')
    for method, outputs in [('literal', list(map(baseline, other['questions']))),
                            ('ai', other['choices'])]:
        for item, output in zip(other['questions'], outputs):
            resolve(output, snapshots, item['id'])
        print('independent', method, compare(other['questions'], outputs,
                                             read('tests/second-key.json')))
