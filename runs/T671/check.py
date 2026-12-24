#!/usr/bin/env python3
"""T671 / F666: the week's contract questions answered the other way. `--check` needs no original: it reads the
committed records and listings and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RECORDS = ('notice', 'expiry')

PINS = (
    ('seg_01EF_01.asm', '00DD', 'cmp byte ptr es:[di + 0xc], 0xa'),     # ten weeks left: the notice
    ('seg_01EF_01.asm', '0117', 'call far 0AB9:C0A3'),                  # a yes opens the contract screen
    ('seg_01EF_01.asm', '0194', 'call far 0AB9:C0A3'),                  # none left and 18 or more: the screen at once
    ('seg_01EF_01.asm', '01A0', 'mov byte ptr es:[di + 0xd], 2'),       # refused there: the player is listed
)

# the image the usual answers leave after the expiry week is the save DOSBox-X made of that week (F160)
CORPUS_AFTER_EXPIRY = 'd17a7abbb72d6810dd4b23cb93b90419a9f47ecee5ce17e9830533c10d8bfd5d'

# visit: (record, draws of the two weeks, rejections, the screen's writes: (table, field offset) -> (before, after),
# the player's row after week 1 against the usual answer: (table, offset) -> (usual, here))
CLAIMS = {
    'visits': {
        'notice-no': ('notice', (21407, 16540), 0, None, None),
        'notice-yes': ('notice', (21418, 16608), 0, {('players15', 12): (10, 58), ('finance', 58): (0, 75000)},
                       {('players15', 12): (10, 58)}),
        'notice-yes-other': ('notice', (21418, 16608), 0, {('players15', 9): (176, 186), ('players15', 12): (10, 232),
                                                           ('finance', 58): (0, 75000)},
                             {('players15', 9): (176, 186), ('players15', 12): (10, 232)}),
        'notice-yes-up3': ('notice', (21418, 16608), 0, {('players15', 12): (10, 116), ('finance', 58): (0, 75000)},
                           {('players15', 12): (10, 116)}),
        'notice-yes-refused': ('notice', (21418, 16608), 4, {}, {}),
        'expiry-usual': ('expiry', (21574, 21606), 0, {('players15', 9): (217, 215), ('players15', 12): (0, 58),
                                                       ('finance', 58): (0, 190000)}, None),
        'expiry-other': ('expiry', (21574, 21606), 0, {('players15', 9): (217, 225), ('players15', 12): (0, 232),
                                                       ('finance', 58): (0, 190000)},
                         {('players15', 9): (215, 225), ('players15', 12): (58, 232)}),
        'expiry-refused': ('expiry', (21574, 21624), 4, {}, {('players15', 9): (215, 217), ('players15', 12): (58, 0),
                                                             ('players15', 13): (0, 2)}),
    },
    'screen_draws': 3,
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


def fields(rows, expected):
    """The claimed fields read from the differing bytes, low byte first; a byte that did not differ counts as the
    claimed one when the claim has it equal on both sides. Anything else that differs (but the seed) is returned too."""
    by = {(table, offset): (a, b) for table, _, offset, a, b in rows}
    found, used = {}, set()
    for (table, offset), pair in expected.items():
        width = max(1, (max(pair).bit_length() + 7) // 8)
        sides = [0, 0]
        for k in range(width):
            both = [pair[side] >> 8 * k & 0xFF for side in (0, 1)]
            here = by.get((table, offset + k), tuple(both) if both[0] == both[1] else (None, None))
            used.add((table, offset + k))
            for side in (0, 1):
                sides[side] = -1 if here[side] is None or sides[side] < 0 else sides[side] | here[side] << 8 * k
        found[(table, offset)] = tuple(sides)
    for table, offset in by:
        if table != 'seed' and (table, offset) not in used:
            found[(table, offset)] = by[(table, offset)]
    return found


def problems(records, claims=CLAIMS):
    out = pin_problems()
    for name, (record, draws, rejected, screen, after) in claims['visits'].items():
        visit = records[record]['visits'][name]
        if tuple(week['draws'] for week in visit['weeks']) != draws:
            out.append(f"{name}: the weeks draw {[week['draws'] for week in visit['weeks']]}")
        said = [key for key in visit['keys'] if key['key'] == 0x20 and 'rejected' in key['says']]
        if len(said) != rejected:
            out.append(f'{name}: {len(said)} rejections')
        if screen is None:
            if visit['screen'] is not None or [c[0] for c in visit['calls']] != ['3082']:
                out.append(f'{name}: the contract screen opened')
            continue
        if fields(visit['screen']['changes'], screen) != screen:
            out.append(f"{name}: the screen writes {fields(visit['screen']['changes'], screen)}")
        if visit['screen']['draws'][1] - visit['screen']['draws'][0] != claims['screen_draws']:
            out.append(f'{name}: the screen draws another number')
        if after is not None:
            rows = [r for r in visit['against_control'][0]['player_club_finance'] if r[0] == 'players15']
            if fields(rows, after) != after:
                out.append(f'{name}: after the week {fields(rows, after)}')
    if records['expiry']['visits']['expiry-usual']['weeks'][0]['image_sha256'] != CORPUS_AFTER_EXPIRY:
        out.append('the usual week is not the DOSBox-X save')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T671: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
