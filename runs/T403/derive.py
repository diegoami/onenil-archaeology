#!/usr/bin/env python3
"""T403: the draw-site census of the watched week and its cross-reference with the findings and checkers.

    python3 runs/T403/derive.py            print the routines that draw, their counts and their class (read, partial, covered, named, unmentioned)

`census(doc)` turns the private capture of the week (`runs/T403/capture.py`: for every RNG draw the caller chain and the argument) into the record's tables: the sites (the first caller outside the runtime's
segments `24BC`, `232A`, `26B8`), their draws in the match window (from the mark `match entry 0AB9:E1F2` to `match return to 0AB9:EBE2`) and after it, the routines that hold them, the draws' arguments and the
most frequent four-deep chains. `cross(routines)` gives each routine its class by `xref_base` (T367's method).
"""
import hashlib
import importlib.util
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t403_xref_base', HERE / 'xref_base.py')
BASE = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = BASE
spec.loader.exec_module(BASE)
SKIP = ('24BC', '232A', '26B8')
ENTRY_MARK, RETURN_MARK = 'match entry 0AB9:E1F2', 'match return to 0AB9:EBE2'


def site(chain):
    return next((c for c in chain if c.split(':')[0] not in SKIP), '?')


def census(doc):
    marks = {m[2].get('what'): m[0] for m in doc['marks'] if m[1] == 'mark'}
    start, cut = marks[ENTRY_MARK], marks[RETURN_MARK]
    sites = defaultdict(lambda: [0, 0])
    args = defaultdict(Counter)
    chains = Counter()
    digest = hashlib.sha256()
    for k, (ci, n) in enumerate(doc['draw_chain_n']):
        chain = doc['chains'][ci]
        s = site(chain)
        sites[s][0 if start <= k < cut else 1] += 1
        args[s][n] += 1
        chains[' < '.join(chain[:4])] += 1
        digest.update(f'{s}:{n};'.encode())
    routines = defaultdict(lambda: [0, 0, set()])
    for s, (a, b) in sites.items():
        seg, off = s.split(':')
        begin = BASE.routine_of(seg, int(off, 16))
        r = f'{seg}:{begin:04X}'
        routines[r][0] += a
        routines[r][1] += b
        routines[r][2].add(s)
    return {'draws': len(doc['draw_chain_n']), 'window': [start, cut], 'in_window': cut - start, 'after_window': len(doc['draw_chain_n']) - cut, 'before_window': start,
            'sites': {s: sites[s] for s in sorted(sites)}, 'site_arguments': {s: dict(sorted(args[s].items())) for s in sorted(args)},
            'routines': {r: [v[0], v[1], sorted(v[2])] for r, v in sorted(routines.items())}, 'chains_distinct': len(chains), 'chains': dict(chains.most_common(60)),
            'sequence_sha256': digest.hexdigest()}


def cross(routines):
    """{routine: (area, class, covers, tasks, mentions)} by T367's method for the routines given."""
    BASE.LIST = list(routines)
    return {row[0]: (row[1], row[3], row[4], row[5], row[6]) for row in BASE.derive()}


if __name__ == '__main__':
    import gzip
    import json
    rec = json.loads((HERE / 'census-r0001.json').read_text())
    table = cross(list(rec['routines']))
    for r, (a, b, subs) in rec['routines'].items():
        print(r, a, b, table[r][0], table[r][1], ' '.join(table[r][2]), ' '.join(table[r][3]), len(table[r][4]))
