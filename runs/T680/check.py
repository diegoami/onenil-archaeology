#!/usr/bin/env python3
"""T680 / F675: a saved view 2 to the end of a match, Mark and the list's `r` and `C` in a watched match, and the
listing lines for two human managers. `--check` needs no original: it reads this task's three records, T676's view-0
record and the listings."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

PINS = (
    # Mark is the panel's call of the marker's step; `C` in the list is AC52, on an age byte above 0x11
    ('seg_0AB9_17.asm', 'B331', 'call 0xb0f5'),
    ('seg_0AB9_19.asm', 'CF75', 'cmp al, 0x43'),
    ('seg_0AB9_19.asm', 'CF95', 'call 0xac52'),
    ('seg_0AB9_17.asm', 'AC6A', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_0AB9_17.asm', 'AC75', 'mov byte ptr es:[di + 6], al'),
    # the team screen's side: side 1 when it is human
    ('seg_0AB9_20.asm', 'D5FB', 'mov al, byte ptr [0xd6e6]'),
    ('seg_0AB9_20.asm', 'D633', 'mov byte ptr [bp - 2], 1'),
    ('seg_0AB9_20.asm', 'D671', 'mov byte ptr [bp - 2], 0'),
    ('seg_0AB9_20.asm', 'D677', 'mov byte ptr [bp - 2], 1'),
    # half time: one team screen when either club is human
    ('seg_0AB9_13.asm', '7E43', 'cmp byte ptr [0xd1cb], 0'),
    ('seg_0AB9_13.asm', '7E4C', 'call 0xd5d6'),
    ('seg_0AB9_14.asm', '88D5', 'mov byte ptr [0xd1cb], al'),
    # the notice: the screen after it takes no side; one flag for both
    ('seg_0AB9_11.asm', '6BC4', 'push 1'),
    ('seg_0AB9_11.asm', '6BC6', 'call 0xd5d6'),
    ('seg_0AB9_11.asm', '6B70', 'cmp byte ptr [0xd6e2], 0'),
    ('seg_0AB9_19.asm', 'CB64', 'mov byte ptr [0xd6e2], 0'),
    # the kick order: each human side its own screen
    ('seg_0AB9_14.asm', '84C1', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '84CB', 'call 0x7ef0'),
    ('seg_0AB9_14.asm', '84D1', 'call 0x8256'),
    # the result screen's key loop, inside E008, which the match routine calls
    ('seg_0AB9_21.asm', 'E1EC', 'jmp 0xe1b0'),
    ('seg_0AB9_21.asm', 'E432', 'call 0xe008'),
)

PLAIN = ('none', 'looked', 'mark-once', 'c-place5', 'r-c-place5')
CLAIMS = {
    'view_draws': 176134,
    'view_image': '99f27031',
    'draws': {**{name: 164012 for name in PLAIN}, 'mark-twice': 165776, 'r-place5': 171187},
    'first_difference': {**{name: None for name in PLAIN}, 'mark-twice': 12107, 'r-place5': 14},
    'mark_byte': {name: 64 if name.startswith('mark') else 0 for name in (*PLAIN, 'mark-twice', 'r-place5')},
    'marked': {'mark-twice': [[2, 2203]]},
    # the list: after `r` player 2594 has role 6 in place 6; `C`, and `r` then `C`, change nothing
    'list': {'c-place5': [], 'r-place5': [[5, [2586, 5, 5]], [6, [2594, 6, 5]]], 'r-c-place5': []},
}


def load():
    read = lambda path: json.loads((ROOT / path).read_text())
    return {'view': read('runs/T680/view-r0001.json'), 'zero': read('runs/T676/run-v0-r0001.json'),
            'forks': read('runs/T680/forks-r0001.json'), 'list': read('runs/T680/list-r0001.json')}


def pin_problems():
    out = []
    for name, address, text in PINS:
        listing = (ROOT / 'static/1-0-exe/code' / name).read_text()
        line = re.search(rf'^{address}  (?:[0-9A-F]{{2}} )+ *(.*)$', listing, re.M)
        if not line or ' '.join(line.group(1).split(';')[0].split()) != text:
            out.append(f'{name} {address}: not `{text}`')
    return out


def problems(records, claims=CLAIMS):
    out = pin_problems()
    view, zero = records['view'], records['zero']
    if view['draw_count'] != claims['view_draws'] or not view['image_sha256'].startswith(claims['view_image']):
        out.append(f"view 2: {view['draw_count']} draws, image {view['image_sha256'][:8]}")
    for key in ('draw_count', 'chain_value_sequence_sha256', 'site_sequence_sha256', 'chain_draws', 'result', 'rows',
                'goal_lists', 'key_waits', 'actions', 'week', 'team_selections'):
        if view[key] != zero[key]:
            out.append(f'view 2 and view 0: {key} differs')
    if (view['view_at_start'], view['view_at_end'], view['view_in_image'], view['view_writes']) != (2, 2, 2, []):
        out.append('view 2: the byte did not stay 2')
    runs = records['forks']['runs']
    if set(runs) != set(claims['draws']):
        return out + [f'the forks: {sorted(runs)}']
    for name, run in runs.items():
        first = run['first_differing_draw']
        if run['draws'] != claims['draws'][name]:
            out.append(f"{name}: {run['draws']} draws")
        if (None if first is None else first['index']) != claims['first_difference'][name]:
            out.append(f'{name}: the first difference {first}')
        if (run['draw_digest'] == runs['none']['draw_digest']) != (claims['first_difference'][name] is None):
            out.append(f'{name}: the digest against `none`')
        if run['rows_at_end']['2']['byte_0b'] != claims['mark_byte'][name]:
            out.append(f"{name}: the byte {run['rows_at_end']['2']['byte_0b']}")
        marked = [[i + 1, word] for i, word in enumerate(run['rows_at_end']['marks']) if word]
        if marked != claims['marked'].get(name, []):
            out.append(f'{name}: marked {marked}')
    for name, changed in claims['list'].items():
        run = records['list']['runs'][name]
        got = [[i + 1, after] for i, (before, after) in enumerate(zip(run['before'], run['after'])) if before != after]
        if got != changed:
            out.append(f'{name}: the list changed {got}')
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T680: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
