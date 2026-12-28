#!/usr/bin/env python3
"""T715: the note in F696 (where the refusal line stands on row 25) against the records, without the originals.

    python3 runs/T715/check.py --check       the run's row and the seven recorded pages
    python3 runs/T715/check.py --mutation    each changed fact must be refused
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
PAGES = ['T106/session-r0002/step-0014', 'T106/session-r0002/step-0016', 'T106/session-r0003/step-0013',
         'T106/session-r0004/step-0013', 'T106/session-r0013/step-0043', 'T56/session-r0001/step-0093',
         'T61/session-r0001/step-0011']
ROW = '6428c365eb2659b6aedb1dcbc0476f0c6bf512177c822da7ba45b36f14b695d8'


def left(length):
    return (80 - length) // 2          # 24BC:00E4: a shift, so the smaller share stands on the left


def pages():
    found = {}
    for name in PAGES:
        line = json.loads((RUNS / f'{name}.json').read_text())['text'].split('\n')[24]
        assert 'ineligible player in the first team' in line and line.rstrip().endswith('hit any key'), name
        found[name] = (len(line) - len(line.lstrip()), len(line.strip()))
    return found


def verify(record, found):
    assert record['row'] == 25 and record['refusal'] == 'ineligible player in the first team'
    assert record['blanks_before'] == left(record['text_length'])
    assert record['blanks_before'] + record['text_length'] + record['blanks_after'] == 80
    assert record['attributes'] == [3] and record['ds'] == {'E0DE': 0, 'E0DC': 80, 'A334': 3}
    assert record['row_sha256'] == ROW and record['draws'] == 259
    assert len(found) == 7
    for name, (blanks, length) in found.items():
        assert blanks == left(length) and length == record['text_length'], name


def mutation(record, found):
    for key, value in [('blanks_before', 0), ('text_length', 66), ('attributes', [3, 7]), ('row_sha256', '0' * 64)]:
        changed = copy.deepcopy(record)
        changed[key] = value
        try:
            verify(changed, found)
        except AssertionError:
            continue
        raise SystemExit(f'not refused: {key}')
    moved = {**found, PAGES[0]: (0, 68)}
    try:
        verify(record, moved)
    except AssertionError:
        return
    raise SystemExit('not refused: a page at the left')


def main():
    record, found = json.loads((HERE / 'row-r0001.json').read_text()), pages()
    verify(record, found)
    if '--mutation' in sys.argv:
        mutation(record, found)
    print(f'T715: the run and {len(found)} recorded pages, centred: ok')


if __name__ == '__main__':
    main()
