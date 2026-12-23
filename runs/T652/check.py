#!/usr/bin/env python3
"""T652 / F647: which of the human's choices during a watched match reach the engine. `--check` needs no original:
it reads the committed records and listings and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RECORDS = {'tactics': 'tactics-r0001.json', 'more': 'more-r0001.json', 'computer': 'computer-r0001.json'}

# the instructions the rules rest on: listing file, address, text
PINS = (
    # 1A4C(record, row): row 4 answers no while DS:D6DD is 0; rows 1-4 take the player's own bit when his bit
    # row + 4 is set; else the club's bit
    ('seg_0AB9_03.asm', '1A50', 'cmp word ptr [bp + 0xa], 4'),
    ('seg_0AB9_03.asm', '1A56', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_03.asm', '1A63', 'cmp word ptr [bp + 0xa], 5'),
    ('seg_0AB9_03.asm', '1A6C', 'add ax, 4'),
    ('seg_0AB9_03.asm', '1A7E', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_03.asm', '1ACC', 'mov al, byte ptr es:[di - 5]'),
    # the team screen opens the tactics (966F) only for a human club (0E7A)
    ('seg_1B55_02.asm', '0E7E', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_02.asm', '0E88', 'mov al, byte ptr [0xdcbb]'),
    # Space: a club that is neither manager's is shown by AD43, not by the players' screen CBF0
    ('seg_0AB9_20.asm', 'D237', 'call 0xad43'),
)

CLAIMS = {
    # row: the first differing draw against no key (ball with the human's side, with the other side); None: none
    'first_differing': {'row1': (28, 655), 'row2': (9, 689), 'row3': (1038, None), 'row4': (None, 10782),
                        'row5': (10135, 8954), 'row6': (9946, 8765), 'row7': (379, 908), 'row8': (1647, 466),
                        'view1': (188, 359), 'view2': (None, None), 'view3': (None, None), 'view4': (None, None),
                        'own-row1': (28, 655)},
    'bit_of_row': {n: 1 << (n - 1) for n in range(1, 9)},
    # the routines that ask 1A4C for each row, by the return address noted
    'readers': {1: {'329C', '3483', '34C2', '38F0', '3C46', '3C87'}, 2: {'4022'}, 3: {'2336'}, 4: {'3B88', 'DC8D'},
                5: {'3545', '3940', '3AD8'}, 6: {'3531', '3AC8', '4478'}, 7: {'3432', '34F8', '3A73'}},
    # only row 8 fills the marked-opponent words of the on-pitch records
    'marks': {'row8': 10},
    # the computer match, scripts that use the team screen: nothing written, the same draws
    'screen_scripts': ('team-screen', 'tactics-row1', 'other-side-tactics', 'players'),
    'computer_view1_first': 2017,
    'computer_r_first': 0,
    # DC8D (in DBC6) asks only in the run whose rest was played unwatched
    'only_unwatched': 'DC8D',
}


def load():
    return {name: json.loads((HERE / file).read_text()) for name, file in RECORDS.items()}


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def first(run):
    found = run['first_differing_draw']
    return None if found is None else found['index']


def fork_problems(records, claims):
    out = []
    for name, expected in claims['first_differing'].items():
        record = records['tactics' if name.startswith('row') else 'more']
        states = record['states']
        found = tuple(first(states[s]['runs'][name]) for s in ('ball-human', 'ball-other'))
        if found != expected:
            out.append(f'{name}: first differing draws {found}, not {expected}')
    for label, record in records.items():
        for state, data in record['states'].items():
            if first(data['runs']['none']) is not None:
                out.append(f'{label} {state}: the run with no key differs from itself')
    return out


def tactic_problems(records, claims):
    out = []
    for state, data in records['tactics']['states'].items():
        base = data['where']['tactics']
        runs = data['runs']
        if first(runs['looked']) is not None or runs['looked']['tactics_at_end'] != base:
            out.append(f'{state}: the tactics screen opened and left is not neutral')
        for row, bit in claims['bit_of_row'].items():
            if runs[f'row{row}']['tactics_at_end'] ^ base != bit:
                out.append(f'{state} row {row}: the byte does not change by {bit}')
        for name, run in runs.items():
            marked = sum(1 for word in run['marks_at_end'] if word)
            if marked != claims['marks'].get(name, 0):
                out.append(f'{state} {name}: {marked} records marked')
    return out


def reader_problems(records, claims):
    found = {}
    for record in records.values():
        for data in record['states'].values():
            for run in data['runs'].values():
                for caller, row, *_ in run['asked']:
                    found.setdefault(row, set()).add(caller.split(':')[1])
    return [f'row {row}: asked from {sorted(found.get(row, ()))}' for row in sorted(set(found) | set(claims['readers']))
            if found.get(row, set()) != claims['readers'].get(row, set())]


def yes(run, row, side):
    calls = [(c, y) for _, r, s, c, y, _ in run['asked'] if r == row and s == side]
    return sum(y for _, y in calls) / sum(c for c, _ in calls)


def side_problems(records):
    """The club's row 1, flipped from 1 to 0 for the club of the human's records, lowers that side's answers and not
    the other's."""
    out = []
    for state, data in records['tactics']['states'].items():
        none, flipped = data['runs']['none'], data['runs']['row1']
        if not (yes(flipped, 1, 'human') < 0.3 < 0.7 < min(yes(none, 1, 'human'), yes(flipped, 1, 'other'))):
            out.append(f'{state}: row 1 does not act on one side only')
    return out


def computer_problems(records, claims):
    out = []
    data = records['computer']['states']['computer']
    where, runs = data['where'], data['runs']
    for name in claims['screen_scripts']:
        run = runs[name]
        if first(run) is not None or run['club_tactics_at_end'] != where['club_tactics'] or not run['screens']:
            out.append(f'computer {name}: a key changes the match or a tactics byte')
    if first(runs['view1']) != claims['computer_view1_first']:
        out.append('computer view 1: the first differing draw')
    r = runs['r']
    if first(r) != claims['computer_r_first'] or not r['engine_sets']:
        out.append('computer R: the rest of the match is not played unwatched')
    askers = {name for record in records.values() for data in record['states'].values()
              for name, run in data['runs'].items() for caller, *_ in run['asked']
              if caller.split(':')[1] == claims['only_unwatched']}
    if askers != {'r'}:
        out.append(f"{claims['only_unwatched']}: asked in {sorted(askers)}")
    if any(run['engine_sets'] for name, run in runs.items() if name != 'r'):
        out.append('computer: the engine sets a tactics byte while watched')
    return out


def problems(records, claims=CLAIMS):
    return (pin_problems() + fork_problems(records, claims) + tactic_problems(records, claims)
            + reader_problems(records, claims) + side_problems(records) + computer_problems(records, claims))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T652: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
