#!/usr/bin/env python3
"""T656: the record from the private capture: digests and decoded values; the draws from 8434's entry (or the last 5,000) to the end, with range, value and call chain.

    python3 runs/T656/record.py        writes runs/T656/run-r0001.json
"""
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / '.cache/oracle/T656'


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()


def build():
    doc = json.load(gzip.open(OUT / 'match.json.gz', 'rt'))
    draws = doc.pop('draw_chain_n_value')
    start = next((e['draw'] for e in doc['shootout'] if e['at'] == '8434'), max(0, len(draws) - 5000))
    tail = [[k, n, v, c] for k, (c, n, v) in enumerate(draws) if k >= start]
    used = sorted({c for *_, c in tail})
    record = {'schema': 'watched-shootout/1', **doc}
    record['chain_draws'] = [sum(1 for c, _, _ in draws if c == i) for i in range(len(doc['chains']))]
    record['draw_sequence_sha256'] = digest([(doc['chains'][c], n) for c, n, _ in draws])
    record['tail'] = {'from': start, 'fields': ['number', 'range', 'value', 'index into chains'], 'chains': [doc['chains'][c] for c in used], 'draws': [[k, n, v, used.index(c)] for k, n, v, c in tail]}
    record['rows_sha256'] = digest(record['rows'])
    return record


def main():
    path = HERE / 'run-r0001.json'
    if path.exists():
        print(f'{path.name} exists: records are never overwritten (rule 13)')
        return 1
    path.write_text(json.dumps(build(), separators=(',', ':')) + '\n')
    print('wrote', path.name)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
