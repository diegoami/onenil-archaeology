#!/usr/bin/env python3
"""T638: one append-only record per watched week, from the private capture of runs/T638/match.py. Digests and decoded values only.

    python3 runs/T638/record.py --record A      writes runs/T638/run-A-r0001.json
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / '.cache/oracle/T638'
DROP = ('draw_chain_n',)


def digest(value):
    return hashlib.sha256(json.dumps(value, separators=(',', ':')).encode()).hexdigest()


def build(run):
    doc = json.load(gzip.open(OUT / run / 'match.json.gz', 'rt'))
    record = {'schema': 'watched-week/1', **{k: v for k, v in doc.items() if k not in DROP}}
    record['chain_draws'] = [sum(1 for c, _ in doc['draw_chain_n'] if c == i) for i in range(len(doc['chains']))]
    record['draw_sequence_sha256'] = digest([(doc['chains'][i], n) for i, n in doc['draw_chain_n']])
    record['rows_sha256'] = digest(record['rows'])
    return record


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--record', required=True)
    a = ap.parse_args()
    path = HERE / f'run-{a.record}-r0001.json'
    if path.exists():
        print(f'{path.name} exists: records are never overwritten (rule 13)')
        return 1
    path.write_text(json.dumps(build(a.record), separators=(',', ':')) + '\n')
    print('wrote', path.name)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
