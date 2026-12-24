#!/usr/bin/env python3
"""T697 (F692): the digest record against itself and the finding. Reads tracked files only.

    python3 runs/T697/check.py --check
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def j(path):
    return json.loads(Path(path).read_text())


def problems(read=j):
    out = []

    def need(ok, what):
        if not ok:
            out.append(what)

    r = read(HERE / 'pages-r0001.json')
    pages = r['pages']
    need(all(len(p['row_sha256']) == 25 for p in pages.values()), '25 rows a page')
    need((pages['wait-01']['draw'], pages['wait-01']['wait'], pages['wait-10']['draw'], pages['wait-10']['wait']) == (9211, 1, 9753, 10), 'the waits')
    for name, d in r['differences'].items():
        a, b = name.split(' / ')
        rows = sorted({row for row, _ in d['cells']})
        need(rows == [i + 1 for i in range(25) if pages[a]['row_sha256'][i] != pages[b]['row_sha256'][i]], f'{name}: the rows that differ')
    ten = r['differences']['wait-01 / wait-10']
    need(len(ten['cells']) == 11 and {c[0] for c in ten['cells']} == {16} and ten['last_writers_at_wait_01'] == {'24BC:02A9': 11}, 'waits 1 and 10')
    need(r['row_3_columns_24_to_31_and_1_last_writers'] == ['24BC:002F'], 'row 3: its writer')
    need(all(3 not in {c[0] for c in d['cells']} for d in r['differences'].values()), 'row 3 differs somewhere')
    finding = (ROOT / 'findings/F692.md').read_text()
    need('11 cells of row 16' in finding and '34 cells of rows 17 and 19' in finding and '102 cells' in finding, 'the finding\'s counts')
    need(len(r['differences']['wait-01 / wait-02']['cells']) == 34 and len(r['differences']['entry / wait-01']['cells']) == 102, 'the counts')
    return out


def main():
    found = problems()
    for p in found:
        print('problem:', p)
    print('T697:', 'ok' if not found else f'{len(found)} problems')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
