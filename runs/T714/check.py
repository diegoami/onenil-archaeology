#!/usr/bin/env python3
"""T714: the note in F523 (what stands under the season-end question) against the record, without the originals.

    python3 runs/T714/check.py --check       points 2 to 5 of the note
    python3 runs/T714/check.py --mutation    each changed fact must be refused
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def verify(cases):
    assert set(cases) == {'watch off', 'watch on', 'no club, watch off', 'no club, watch on', 'no sale list, watch off'}
    pages = {}
    for name, case in cases.items():
        assert case['at'][-1][0] == 'question', name
        assert case['at'][-1][3] == case['at'][-2][3], name        # the question has drawn nothing yet: the page of the last hook before it
        pages[name] = case['at'][-1][2]
    for watch in ('watch off', 'watch on'):
        assert pages[watch] == 'PLAYER SKILLS', watch                 # point 3: the offer page
        assert pages['no club, ' + watch] == 'TRANSFER', watch        # point 2: the news page, and point 5: the main menu until then
        assert [h for n, _, h, _ in cases['no club, ' + watch]['at'] if n in ('matchday', 'finance', 'squad', 'injuries', 'market', 'sales')] == ['main menu'] * 7, watch
        assert [h for _, _, h, _ in cases[watch]['at']] == [h for _, _, h, _ in cases['watch off']['at']], watch
    emptied = cases['no sale list, watch off']
    assert emptied['sale_list_emptied'] and pages['no sale list, watch off'] == 'CASH FLOW', 'point 4'
    assert [c['sale_list_emptied'] for c in cases.values()].count(True) == 1


def mutation(cases):
    for name in cases:
        changed = copy.deepcopy(cases)
        changed[name]['at'][-1][2] = changed[name]['at'][-2][2] = 'other'
        try:
            verify(changed)
        except AssertionError:
            continue
        raise SystemExit('a mutation passed: ' + name)


def main():
    cases = json.loads((HERE / 'probe-r0001.json').read_text())['cases']
    if sys.argv[1:] == ['--mutation']:
        mutation(cases)
        print('T714: every mutation refused')
        return 0
    if sys.argv[1:] != ['--check']:
        print(__doc__)
        return 2
    verify(cases)
    note = (ROOT / 'findings/F523.md').read_text()
    assert 'What stands under the season-end question (T714' in note and 'runs/T714/probe-r0001.json' in note
    print('T714: five cases ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
