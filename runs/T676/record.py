#!/usr/bin/env python3
"""T676: one append-only record per view, from the private captures of runs/T676/run.py. Digests and decoded values
only. The whole draw sequence stays private (`.cache/oracle/T676/view-N/match.json.gz`); the record holds its digests,
its counts per call chain and the draws around the first difference between the two views.

    python3 runs/T676/record.py      writes runs/T676/run-v0-r0001.json and run-v1-r0001.json
"""
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / '.cache/oracle/T676'
SKIP = ('24BC', '232A', '26B8')                  # as runs/T403/derive.py: the runtime's own segments
AROUND = 20
DROP = ('chains', 'draws', 'screens')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(json.dumps(value, separators=(',', ':')).encode())


def site(chain):
    return next((c for c in chain if c.split(':')[0] not in SKIP), '?')


def read(view):
    return json.load(gzip.open(OUT / f'view-{view}/match.json.gz', 'rt'))


def main():
    docs = {view: read(view) for view in (0, 1)}
    spelled = {v: [[d['chains'][c], n, value] for c, n, value in d['draws']] for v, d in docs.items()}
    at = next((i for i, (a, b) in enumerate(zip(spelled[0], spelled[1])) if a != b), None)
    for view, doc in docs.items():
        record = {'schema': 'onenil-arch/t676-week/1', **{k: v for k, v in doc.items() if k not in DROP}}
        counts = Counter(c for c, _, _ in doc['draws'])
        record['draw_count'] = len(doc['draws'])
        # T403's and T478's digest: `site:n;` for every draw
        record['site_sequence_sha256'] = sha(''.join(f'{site(c)}:{n};' for c, n, _ in spelled[view]).encode())
        record['chain_value_sequence_sha256'] = digest(spelled[view])
        record['chain_draws'] = [[doc['chains'][i], counts[i]] for i in sorted(counts)]
        record['screen_count'] = len(doc['screens'])
        record['rows_sha256'] = digest(doc['rows'])
        record['first_difference'] = at
        record['around_first_difference'] = spelled[view][max(0, at - AROUND):at + AROUND]
        path = HERE / f'run-v{view}-r0001.json'
        with open(path, 'x') as handle:
            handle.write(json.dumps(record, separators=(',', ':')) + '\n')
        print('wrote', path.name, record['draw_count'], record['site_sequence_sha256'][:8], record['image_sha256'][:8])


if __name__ == '__main__':
    main()
