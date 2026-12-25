#!/usr/bin/env python3
"""T680 part 1: the record of the watched week 1 at view 2, from the private captures of runs/T680/view.py and of
T676's view-0 week. Digests and decoded values only.

    python3 runs/T680/record.py      writes runs/T680/view-r0001.json
"""
import gzip
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t680_t676_record', ROOT / 'runs/T676/record.py')
T676 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T676)
CAPTURES = {0: ROOT / '.cache/oracle/T676/view-0', 2: ROOT / '.cache/oracle/T680/view-2'}


def main():
    docs = {v: json.load(gzip.open(p / 'match.json.gz', 'rt')) for v, p in CAPTURES.items()}
    spelled = {v: [[d['chains'][c], n, value] for c, n, value in d['draws']] for v, d in docs.items()}
    images = {v: (p / 'image.1-0').read_bytes() for v, p in CAPTURES.items()}
    doc = docs[2]
    record = {'schema': 'onenil-arch/t680-view/1', **{k: v for k, v in doc.items() if k not in T676.DROP}}
    counts = Counter(c for c, _, _ in doc['draws'])
    record['draw_count'] = len(doc['draws'])
    record['site_sequence_sha256'] = T676.sha(''.join(f'{T676.site(c)}:{n};' for c, n, _ in spelled[2]).encode())
    record['chain_value_sequence_sha256'] = T676.digest(spelled[2])
    record['chain_draws'] = [[doc['chains'][i], counts[i]] for i in sorted(counts)]
    record['screen_count'] = len(doc['screens'])
    record['rows_sha256'] = T676.digest(doc['rows'])
    zero = docs[0]
    record['against_view_0'] = {
        'first_differing_draw': next((i for i, (a, b) in enumerate(zip(spelled[0], spelled[2])) if a != b), None),
        'draw_count': len(spelled[0]),
        'equal': {k: zero[k] == doc[k] for k in ('result', 'rows', 'goal_lists', 'key_waits', 'actions', 'week',
                                                 'team_selections')},
        'screens_differing': [i for i, (a, b) in enumerate(zip(zero['screens'], doc['screens'])) if a != b],
        'image_bytes_differing': [[i, a, b] for i, (a, b) in enumerate(zip(images[0], images[2])) if a != b],
        'image_lengths': [len(images[0]), len(images[2])]}
    with open(HERE / 'view-r0001.json', 'x') as handle:
        handle.write(json.dumps(record, separators=(',', ':')) + '\n')
    print(record['draw_count'], record['against_view_0'])


if __name__ == '__main__':
    main()
