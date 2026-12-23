#!/usr/bin/env python3
"""T662 / F657: the cases F652 names as not run. `--check` needs no original: it reads the committed records and
listings and holds the claims (`CLAIMS`) against them."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RECORDS = ('refusals', 'terms', 'staff', 'tactics', 'mark')

PINS = (
    # where the chairman is asked: the release, the contract offer, the take-off from the list
    ('seg_0AB9_16.asm', 'A1BC', 'call far 1B55:3875'),
    ('seg_0AB9_18.asm', 'C01E', 'call far 1B55:3875'),
    ('seg_0AB9_19.asm', 'C390', 'call far 1B55:36B5'),
    # the panel's Mark row is offered only while the match sets this flag
    ('seg_0AB9_21.asm', 'E2DC', 'mov byte ptr [0xd91], 1'),
    ('seg_0AB9_21.asm', 'E46B', 'mov byte ptr [0xd91], 0'),
)
# the Sell action, from its entry to its return, asks neither chairman's test
SELL = ('seg_1B55_10.asm', 0x66EE, 0x6787, ('1B55:3875', '1B55:36B5'))

W = 23006
# visit: (record, draws of the visit, draws of the week, the tags of the answers in order, the fields changed against
# the control: (table, row, offset) -> (before, after), None where the table of bytes is only counted)
CLAIMS = {
    'visits': {
        'debt-list-15': ('refusals', 0, 23026, ['listed'], {('players15', 2595, 13): (0, 2)}),
        'debt-release-15': ('refusals', 0, W, ['cost-question', 'chairman'], {}),
        'debt-unlist-10': ('refusals', 0, W, ['chairman'], {}),
        'debt-contract-15': ('refusals', 3, W, ['chairman'], {}),
        'debt-hire-from-club': ('refusals', 1, 22850, ['agrees'], {('finance', 0, 58): (0, 43152)}),
        'contract-more': ('terms', 3, W, ['accepted'], {('players15', 2595, 9): (203, 213),
                                                        ('players15', 2595, 12): (25, 58),
                                                        ('finance', 0, 58): (0, 147500)}),
        'contract-low-once': ('terms', 3, W, ['rejected+money'], {}),
        'contract-low-ends': ('terms', 3, W, ['rejected+money'] * 3 + ['disagreement'], {}),
        'contract-no-internationals': ('terms', 3, W, ['rejected'], {}),
        'physio-sack': ('staff', 0, W, ['sack-question'], {('clubs', 129, 44): (530, 0), ('staff', 530, 0): (130, 0)}),
        'physio-sack-then-hire': ('staff', 1, W, ['sack-question', 'agrees'],
                                  {('clubs', 129, 44): (0, 471), ('finance', 0, 58): (0, 28304)}),
        'physio-hire-from-club': ('staff', 1, W, ['agrees'],
                                  {('clubs', 129, 44): (530, 471), ('clubs', 70, 44): (471, 530),
                                   ('finance', 0, 58): (0, 28304)}),
        'scout-sack': ('staff', 0, W, ['sack-question'], {('clubs', 129, 46): (730, 0), ('staff', 730, 0): (130, 0)}),
        'scout-sack-then-hire': ('staff', 1, W, ['sack-question', 'agrees'],
                                 {('clubs', 129, 46): (0, 671), ('finance', 0, 58): (0, 31552)}),
        'scout-hire-from-club': ('staff', 1, W, ['agrees'], {('clubs', 129, 46): (218, 159),
                                                             ('finance', 0, 58): (0, 31552)}),
        'own-row2': ('tactics', 0, W, [], {('players15', 2595, 10): (50, 18)}),
        'own-row3': ('tactics', 0, W, [], {('players15', 2595, 10): (50, 114)}),
        'own-row4': ('tactics', 0, W, [], {('players15', 2595, 10): (50, 178)}),
        # four Downs from row 1 come back to row 1: no fifth row outside a match
        'own-four-downs': ('tactics', 0, W, [], {('players15', 2595, 10): (50, 51)}),
    },
    'debt': {'table': 'finance', 'row': 0, 'offset': 0x52, 'from': 452000, 'to': -10000000},
    # the player in place 2: the bytes +0xA and +0xB and the on-pitch records that mark someone, by script
    'mark': {'none': ((178, 0), []), 'look': ((178, 0), []), 'mark-once': ((178, 64), []),
             'mark-twice': ((178, 64), [[2, 2203]])},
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
    name, first, last, calls = SELL
    listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
    lines = [line for line in listing.split('\n')
             if re.match(r'[0-9A-F]{4}  ', line) and first <= int(line[:4], 16) <= last]
    if not lines or any(call in line for line in lines for call in calls):
        out.append('the Sell action asks the chairman')
    return out


def field(rows, table, row, offset, before_after):
    """The (before, after) of the field at `offset`, read as wide as the claimed values need, from the differing
    bytes; a byte that did not differ is the same on both sides, so it is taken from the claim's own value."""
    width = max(1, (max(before_after).bit_length() + 7) // 8)
    by = {o: (a, b) for t, r, o, a, b in rows if t == table and r == row}
    found = []
    for side in (0, 1):
        value = 0
        for k in range(width):
            kept = before_after[side] >> 8 * k & 0xFF
            if offset + k in by:
                value |= by[offset + k][side] << 8 * k
            elif before_after[0] >> 8 * k & 0xFF == before_after[1] >> 8 * k & 0xFF:
                value |= kept << 8 * k
        found.append(value)
    return tuple(found)


def visit_problems(records, claims):
    out = []
    for name, (record, draws, week, said, fields) in claims['visits'].items():
        visit = records[record]['visits'][name]
        if visit.get('failed') or visit['unsupported'] or visit['week'].get('error'):
            out.append(f'{name}: the run failed')
            continue
        if visit['draws'] != draws or visit['week']['draws'] != week:
            out.append(f"{name}: draws {visit['draws']}, week {visit['week']['draws']}")
        found = ['+'.join(tags) for _, tags in visit['said']]
        if found != said:
            out.append(f'{name}: the screens say {found}')
        rows = visit['against_control_after_visit']
        if not fields and (rows or visit['against_control_after_week']):
            if [r for r in rows if r[0] != 'seed'] or visit['against_control_after_week']:
                out.append(f'{name}: a refusal leaves {rows[:4]} and {visit["against_control_after_week"]}')
        for (table, row, offset), expected in fields.items():
            if field(rows, table, row, offset, expected) != expected:
                out.append(f'{name} {table} {row}+{offset}: {field(rows, table, row, offset, expected)}')
    return out


def debt_problems(records, claims):
    out = []
    for name, visit in records['refusals']['visits'].items():
        change = visit.get('image_change')
        if name.startswith('debt-') != bool(change):
            out.append(f'{name}: the declared change is missing or unexpected')
        elif change and {k: change[k] for k in claims['debt']} != claims['debt']:
            out.append(f'{name}: the declared change is another')
    return out


def mark_problems(records, claims):
    out = []
    for state, data in records['mark']['states'].items():
        for name, (own, marks) in claims['mark'].items():
            run = data['runs'][name]
            found = [[i + 1, word] for i, word in enumerate(run['marks_at_end']) if word]
            if tuple(run['own_bytes_at_end'][1]) != own or found != marks:
                out.append(f"mark {state} {name}: {run['own_bytes_at_end'][1]} {found}")
            if run['end'] != 'ran on' or run['first_differing_draw'] is not None:
                out.append(f'mark {state} {name}: the draws differ')
    return out


def problems(records, claims=CLAIMS):
    return (pin_problems() + visit_problems(records, claims) + debt_problems(records, claims)
            + mark_problems(records, claims))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T662: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
