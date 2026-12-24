#!/usr/bin/env python3
"""T697 (F692): the tracked record of runs/T697/page.py's pages: digests of each page and of each of its 25 rows, the cell positions that differ and who wrote them.
No cell's content.   python3 runs/T697/record.py      writes runs/T697/pages-r0001.json
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T697'
NAMES = ('entry', 'wait-01', 'wait-02', 'wait-10', 'squad-list', 'panel-other-page', 'tactics')


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def main():
    path = HERE / 'pages-r0001.json'
    assert not path.exists(), 'records are never overwritten (rule 13)'
    meta = {}
    for f in OUT.glob('*.json'):
        meta.update(json.loads(f.read_text()))
    pages = {n: (OUT / f'{n}.bin').read_bytes() for n in NAMES}

    def differ(a, b):
        return [[i // 160 + 1, i % 160 // 2 + 1] for i in range(0, 4000, 2) if pages[a][i:i + 2] != pages[b][i:i + 2]]
    record = {'schema': 'text-page/1', 'task': 'T697', 'drive': 'oracle/T697/', 'pages': {}, 'differences': {}}
    for name, page in pages.items():
        m = meta.get(name, {})
        record['pages'][name] = {'draw': m.get('draw'), 'wait': m.get('wait'), 'sha256': sha(page), 'row_sha256': [sha(page[160 * r:160 * r + 160]) for r in range(25)]}
    for a, b in (('wait-01', 'wait-02'), ('wait-01', 'wait-10'), ('entry', 'wait-01')):
        cells = differ(a, b)
        record['differences'][f'{a} / {b}'] = {'cells': cells}
        if a == 'wait-01':
            writers = meta['wait-01']['writers']
            record['differences'][f'{a} / {b}']['last_writers_at_wait_01'] = dict(Counter(writers.get(str(160 * (r - 1) + 2 * (c - 1)), 'not written since entry') for r, c in cells))
    writers = meta['wait-01']['writers']
    record['row_3_columns_24_to_31_and_1_last_writers'] = sorted({writers.get(str(320 + 2 * (c - 1) + k), 'not written since entry') for c in (1, 24, 25, 26, 27, 28, 29, 30, 31) for k in (0, 1)})
    path.write_text(json.dumps(record, separators=(',', ':')) + '\n')
    for k, v in record['differences'].items():
        print(k, len(v['cells']), v.get('last_writers_at_wait_01'), sorted({r for r, _ in v['cells']}))


if __name__ == '__main__':
    main()
