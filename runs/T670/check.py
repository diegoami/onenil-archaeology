#!/usr/bin/env python3
"""T670 / F665: the squad screen's actions and the team's tactics from the main menu. `--check` needs no original: it
reads the committed records and listings and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RECORDS = ('squad', 'tactics')

PINS = (
    ('seg_0AB9_19.asm', 'C421', 'call far 24BC:0203'),           # the second Return swaps the two words
    ('seg_0AB9_19.asm', 'C466', 'call far 1B55:7777'),           # and outside a match re-sorts the list
)

SENTINEL = ['players8', 0, 6, 0, 14]
W = 23006
# visit: (record, control, draws of the week, writes by key: (the key's code, the fields changed against the image at
# the wait before; the sentinel left out))
CLAIMS = {
    'visits': {
        'squad-look': ('squad', 'none', W, []),
        'swap-2-3': ('squad', 'squad-look', W, [(2, {(129, 2): (22, 23), (129, 4): (23, 22)})]),
        'swap-10-12': ('squad', 'squad-look', 22577, [(2, {(129, 6): (24, 32), (129, 8): (25, 24), (129, 10): (26, 25),
                                                           (129, 12): (27, 26), (129, 14): (28, 27),
                                                           (129, 16): (29, 28), (129, 18): (30, 29),
                                                           (129, 22): (32, 30)})]),
        'swap-1-2': ('squad', 'squad-look', W, []),
        'swap-15-20': ('squad', 'squad-look', W, [(2, {(129, 28): (35, 0), (129, 29): (10, 0), (129, 38): (0, 35),
                                                       (129, 39): (0, 10)})]),
        'pick-empty': ('squad', 'squad-look', W, []),
        'r-row5': ('squad', 'squad-look', 22881, [(ord('r'), {(2585, 6): (4, 5)})]),
        'R-row5': ('squad', 'squad-look', 23096, [(ord('R'), {(2585, 6): (4, 3)})]),
        'r-keeper': ('squad', 'squad-look', W, []),
        'club-position': ('squad', 'r-row5', W, [(ord('r'), {(2585, 6): (4, 5)}), (ord('C'), {(2585, 6): (5, 4)})]),
        'young-r': ('squad', 'young-look', 22881, [(ord('r'), {(2585, 6): (4, 5)})]),
        'young-club-position': ('squad', 'young-r', 22881, [(ord('r'), {(2585, 6): (4, 5)})]),
        'tactics-row1': ('tactics', 'tactics-look', W, [(2, {(129, 57): (75, 74)})]),
        'tactics-row4': ('tactics', 'tactics-look', W, [(2, {(129, 57): (75, 67)})]),
        'tactics-row8': ('tactics', 'tactics-look', W, [(2, {(129, 57): (75, 203)})]),
        'tactics-row8-twice': ('tactics', 'tactics-look', W, [(2, {(129, 57): (75, 203)}),
                                                              (2, {(129, 57): (203, 75)})]),
    },
    # these weeks are one image
    'same_week': (('squad', 'swap-1-2', 'squad-look'), ('squad', 'pick-empty', 'squad-look'),
                  ('squad', 'r-keeper', 'squad-look'), ('squad', 'club-position', 'squad-look'),
                  ('squad', 'young-club-position', 'young-r'), ('tactics', 'tactics-row8-twice', 'none'),
                  ('tactics', 'tactics-look', 'none')),
    # after the week a flipped tactic is the only difference
    'only_the_byte': ('tactics-row1', 'tactics-row4', 'tactics-row8'),
    # the visits that leave the squad screen write the sentinel, at their last key
    'sentinel_at': 'the last key',
    'young_change': {'player': 2585, 'offset': 1, 'from': 25, 'to': 17},
}


def load():
    return {name: json.loads((HERE / f'{name}-r0001.json').read_text()) for name in RECORDS}


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def writes(visit):
    """[(key code, {(row, offset): (before, after)})] for the keys that wrote anything but the sentinel."""
    out = []
    for key in visit['keys']:
        found = {(row, offset): (a, b) for table, row, offset, a, b in key['changes']
                 if [table, row, offset, a, b] != SENTINEL}
        if found:
            out.append((key['key'], found))
    return out


def problems(records, claims=CLAIMS):
    out = pin_problems()
    for name, (record, control, week, expected) in claims['visits'].items():
        visit = records[record]['visits'][name]
        if visit['control'] != control or visit['unsupported'] or visit['draws'] or visit['week']['draws'] != week:
            out.append(f"{name}: control {visit['control']}, draws {visit['draws']}, week {visit['week']['draws']}")
        if writes(visit) != expected:
            out.append(f'{name}: writes {writes(visit)}')
    for record, data in records.items():
        for name, visit in data['visits'].items():
            at = [i for i, key in enumerate(visit['keys']) if SENTINEL in key['changes']]
            squad = bool(visit['declared_keys']) and visit['declared_keys'][0] == 0x20
            if at != ([len(visit['keys']) - 1] if squad else []):
                out.append(f'{name}: the sentinel at keys {at}, not {claims["sentinel_at"]}')
            change = visit.get('image_change')
            if name.startswith('young-') != bool(change) or (
                    change and {k: change[k] for k in claims['young_change']} != claims['young_change']):
                out.append(f'{name}: the declared change')
    for record, one, other in claims['same_week']:
        visits = records[record]['visits']
        if visits[one]['week']['image_sha256'] != visits[other]['week']['image_sha256']:
            out.append(f'{one} and {other}: the weeks differ')
    for name in claims['only_the_byte']:
        if records['tactics']['visits'][name]['against_control_after_week'] != {'clubs': 1}:
            out.append(f'{name}: the week differs in more than the byte')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T670: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
