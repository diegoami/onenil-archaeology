#!/usr/bin/env python3
"""T657 / F652: the player's own actions at the main menu, as runs of the original. `--check` needs no original: it
reads the committed records and listings and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RECORDS = ('release', 'transfer', 'tactics', 'contract', 'staff', 'seed', 'draws', 'young')

PINS = (
    # the Sell action's mark, the release's posting, the contract's posting
    ('seg_1B55_10.asm', '6781', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_0AB9_16.asm', 'A1D7', 'add word ptr es:[di - 0x24], cx'),
    ('seg_0AB9_18.asm', 'C32D', 'add word ptr es:[di - 0x24], cx'),
    # the week's table of draws takes its seed from the week's counter bytes
    ('seg_0AB9_03.asm', '19CE', 'mov word ptr [bp - 4], 0x3a'),
    ('seg_0AB9_03.asm', '19D7', 'mov al, byte ptr es:[di]'),
)

# visit: (record, draws of the visit, draws of the week after it, bytes differing from the control after the visit
# by table, tables differing from the control after the week)
W = 23006
CLAIMS = {
    'visits': {
        'squad-look': ('release', 0, W, {'players8': 1}, {'players8'}),
        'release-15-no': ('release', 0, W, {}, set()),
        'release-15': ('release', 0, 22881, {'players8': 8, 'players15': 9, 'clubs': 3, 'best': 10, 'finance': 3},
                       {'players8', 'players15', 'clubs', 'D7CE', 'seed', 'best', 'finance'}),
        'release-17-no': ('release', 0, W, {}, set()),
        'release-17': ('release', 0, 22881, {'players8': 8, 'players15': 9, 'clubs': 3, 'best': 10, 'finance': 3},
                       {'players8', 'players15', 'clubs', 'D7CE', 'seed', 'best', 'finance'}),
        # the declared copy of the image with the player of row 15 made 17 (from 29)
        'young-release-no': ('young', 0, 22881, {}, set()),
        'young-release': ('young', 0, 22881, {'players8': 8, 'players15': 9, 'clubs': 3, 'best': 10, 'finance': 3},
                          {'players8', 'players15', 'clubs', 'D7CE', 'best', 'finance'}),
        'youth-hire': ('release', 11, 23018, {'players8': 6, 'players15': 7, 'clubs': 1, 'game': 2, 'seed': 2,
                                              '[DS:D7AA]': 1},
                       {'players8', 'players15', 'clubs', 'seed', 'best', 'finance', '[DS:D7AA]'}),
        'youth-release': ('release', 11, 23018, {}, set()),
        'list-15-no': ('transfer', 0, W, {}, set()),
        'list-15': ('transfer', 0, 23026, {'players15': 1},
                    {'players8', 'players15', 'clubs', 'seed', 'best', '[DS:D7AA]'}),
        'unlist-10-no': ('transfer', 0, W, {}, set()),
        'unlist-10': ('transfer', 0, W, {'players15': 1}, {'players15'}),
        'own-look': ('tactics', 0, W, {}, set()),
        'own-row1': ('tactics', 0, W, {'players15': 1}, {'players15'}),
        'contract-look': ('contract', 3, W, {'seed': 2}, set()),
        'contract-15': ('contract', 3, W, {'players15': 1, 'finance': 3}, {'players15', 'finance'}),
        'staff-look': ('staff', 0, W, {}, set()),
        'hire-refused': ('staff', 0, W, {}, set()),
        'hire-from-club': ('staff', 1, 22850, {'clubs': 2, 'seed': 2, 'finance': 2, 'staff': 4}, None),
        'hire-unemployed': ('staff', 0, 22850, {'clubs': 1, 'staff': 3}, None),
        'sack': ('staff', 0, 22850, {'clubs': 2, 'staff': 2}, None),
        'sack-then-hire': ('staff', 1, 22850, {'clubs': 3, 'seed': 2, 'finance': 2, 'staff': 3}, None),
    },
    # (record, visit, table, row, offset): (before, after), the bytes read low first
    'values': {
        ('release', 'squad-look', 'players8', 0, 6): (0, 14),
        ('release', 'release-15', 'finance', 0, 58): (0, 71250),
        ('release', 'release-17', 'finance', 0, 58): (0, 331800),
        ('young', 'young-release', 'finance', 0, 58): (0, 71250),
        ('release', 'release-15', 'clubs', 129, 50): (18, 17),
        ('release', 'youth-hire', 'clubs', 129, 50): (18, 19),
        ('release', 'youth-hire', 'players15', 3532, 13): (0, 3),
        ('transfer', 'list-15', 'players15', 2595, 13): (0, 2),
        ('transfer', 'unlist-10', 'players15', 2590, 13): (2, 0),
        ('tactics', 'own-row1', 'players15', 2595, 10): (50, 51),
        ('contract', 'contract-15', 'players15', 2595, 12): (25, 58),
        ('contract', 'contract-15', 'finance', 0, 58): (0, 142500),
        ('staff', 'hire-from-club', 'finance', 0, 58): (0, 43152),
        ('staff', 'hire-from-club', 'clubs', 129, 42): (74, 15),
        ('staff', 'hire-from-club', 'clubs', 70, 42): (15, 74),
        ('staff', 'hire-unemployed', 'clubs', 129, 42): (74, 122),
    },
    # the draws of a visit: the routine that asks, in order
    'draw_callers': {
        'contract-look': ['1B55:49F4', '1B55:49FC', '0AB9:C227'],
        'contract-15': ['1B55:49F4', '1B55:49FC', '0AB9:C227'],
        'hire-from-club': ['01EF:2E7E'],
        'sack-then-hire': ['01EF:2E7E'],
    },
    'youth_draws': 11,
    'week_first_seed': 59,
    'young_change': {'player': 2595, 'offset': 1, 'from': 29, 'to': 17},
    # the week after the release is one image whether the released player was 29 or 17
    'young_week_equals': ('release', 'release-15'),
    'young_age_cleared': (17, 0),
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


def against(visit):
    return visit.get('against_control_after_visit', visit['changes'])


def count(rows):
    found = {}
    for table, *_ in rows:
        found[table] = found.get(table, 0) + 1
    return found


def value(rows, table, row, offset):
    """(before, after) of the field starting at `offset`, from the differing bytes there (bytes that did not differ
    are left out, so a field with an unchanged high byte reads as its low bytes)."""
    before = after = 0
    by = {o: (a, b) for t, r, o, a, b in rows if t == table and r == row}
    k = 0
    while offset + k in by:
        before |= by[offset + k][0] << 8 * k
        after |= by[offset + k][1] << 8 * k
        k += 1
    return before, after


def visit_problems(records, claims):
    out = []
    for name, (record, draws, week, changed, after_week) in claims['visits'].items():
        visit = records[record]['visits'][name]
        if visit.get('failed') or visit['unsupported'] or visit['week'].get('error'):
            out.append(f'{name}: the run failed')
            continue
        if visit['draws'] != draws or visit['week']['draws'] != week:
            out.append(f"{name}: draws {visit['draws']}, week {visit['week']['draws']}")
        if count(against(visit)) != changed:
            out.append(f'{name}: changes {count(against(visit))}')
        if after_week is not None and set(visit['against_control_after_week']) != after_week:
            out.append(f"{name}: after the week differs in {sorted(visit['against_control_after_week'])}")
    return out


def value_problems(records, claims):
    out = []
    for (record, name, table, row, offset), expected in claims['values'].items():
        found = value(against(records[record]['visits'][name]), table, row, offset)
        if found != expected:
            out.append(f'{name} {table} {row}+{offset}: {found}, not {expected}')
    return out


def draw_problems(records, claims):
    out = []
    visits = records['draws']['visits']
    for name, callers in claims['draw_callers'].items():
        found = [c[2] for _, c in visits[name]['draw_calls']]
        if found != callers:
            out.append(f'{name}: drawn from {found}')
    if len(visits['youth-hire']['draw_calls']) != claims['youth_draws']:
        out.append('the youth takes another number of draws')
    seeds = {name: v['week']['first_draw']['seed_before'] for r in ('seed', 'draws')
             for name, v in records[r]['visits'].items()}
    if set(seeds.values()) != {claims['week_first_seed']}:
        out.append(f'the weeks start from the seeds {sorted(set(seeds.values()))}')
    return out


def same_problems(records):
    """The runs repeat: one visit gives one image and one week in every record that holds it, and every record starts
    from one image."""
    out, seen = [], {}
    for record, data in records.items():
        for name, visit in data['visits'].items():
            key = (visit['start_image_sha256'], visit['image_sha256'], visit['week']['image_sha256'])
            if seen.setdefault(name, key) != key:
                out.append(f'{record} {name}: another run of the same visit differs')
    young = {key[0] for name, key in seen.items() if name.startswith('young-')}
    rest = {key[0] for name, key in seen.items() if not name.startswith('young-')}
    if len(young) != 1 or len(rest) != 1 or young == rest:
        out.append('the visits do not start from one image and its declared copy')
    return out


def young_problems(records, claims):
    out = []
    visits = records['young']['visits']
    for name, visit in visits.items():
        if {k: visit['image_change'][k] for k in claims['young_change']} != claims['young_change']:
            out.append(f'{name}: the declared change is another')
    age = [(a, b) for table, row, offset, a, b in against(visits['young-release'])
           if (table, row, offset) == ('players8', 2595, 1)]
    if age != [claims['young_age_cleared']]:
        out.append(f'the age byte of the released youth goes {age}')
    record, name = claims['young_week_equals']
    if visits['young-release']['week']['image_sha256'] != records[record]['visits'][name]['week']['image_sha256']:
        out.append('the week after the young release is another')
    return out


def problems(records, claims=CLAIMS):
    return (pin_problems() + visit_problems(records, claims) + value_problems(records, claims)
            + draw_problems(records, claims) + same_problems(records) + young_problems(records, claims))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T657: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
