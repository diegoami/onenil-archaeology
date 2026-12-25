#!/usr/bin/env python3
"""T691 (F686): the records show what the finding says, without the originals.   python3 runs/T691/check.py --check"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = {'a': [3000], 'b': [3000, 3500], 'c': [42000]}


def records():
    return {n: json.loads((HERE / f'{n}-r0001.json').read_text()) for n in SCRIPTS}


def problems(runs):
    bad = []
    for name, polls in SCRIPTS.items():
        r = runs[name]
        if [e['at']['poll'] for e in r['script_week1']] != polls:
            bad.append(f'{name}: not the declared keys')
        if [x['poll'] for x in r['at_R']] != polls[:1]:
            bad.append(f'{name}: R is not taken at its first poll alone')
        before, after = r['at_R'][0]['before'], r['at_R'][0]['after_step']
        if name == 'c':
            if not (before['D0B8'] == 0 and before['D1CC'] == 0 and after['D1CC'] == 1 and after['D074'] == 0 and after['D075'] == 0):
                bad.append('c: R with the clock stopped is not held in D1CC')
        elif not (before['D0B8'] == 1 and after['D074'] == 1 and after['D075'] == 1):
            bad.append(f'{name}: R with the clock running does not set D074 and D075')
        first = r['flags_at_first_tick'][1]
        if any(first[k] for k in ('D0B8', 'D074', 'D075', 'D1CC')):
            bad.append(f'{name}: a word of R stands at week 2\'s first tick')
        if [s['minutes_left'] for s in r['statistics_drawn'] if s['week'] == 2] != [45, 0] or r['ticks'][1] < 3000:
            bad.append(f'{name}: week 2 is not watched to its end')
    keys = ('draws', 'sequence_sha256', 'image_sha256')
    for week in (0, 1):
        if any(runs['a']['weeks'][week][k] != runs['b']['weeks'][week][k] for k in keys):
            bad.append(f'a and b differ in week {week + 1}')
    return bad


def main():
    found = problems(records())
    for line in found:
        print(line)
    print('T691 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
