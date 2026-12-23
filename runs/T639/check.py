#!/usr/bin/env python3
"""T639 / F634: what the human's keys do during a watched match. `--check` needs no original: it reads the committed
records and listings and holds the claims (`CLAIMS`) against them."""
import argparse
import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
RECORDS = {'polls': 'polls-r0001.json', 'keys': 'keys-r0001.json', 'views': 'views-r0001.json',
           'pause': 'pause-r0001.json', 'screens': 'screens-r0002.json', 'sub': 'sub-r0002.json'}

# the instructions the rules rest on: listing file, address, text
PINS = (
    ('seg_0AB9_13.asm', '7916', 'call far 24BC:0C58'),
    ('seg_0AB9_13.asm', '7983', 'cmp byte ptr [0xde88], 6'),
    ('seg_0AB9_13.asm', '79D5', 'cmp byte ptr [0xd1cc], 0'),
    ('seg_0AB9_12.asm', '701B', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_12.asm', '70BF', 'test byte ptr [di + 0xd36], al'),
    ('seg_0AB9_12.asm', '72A3', 'push 5'),
    ('seg_0AB9_11.asm', '6AF9', 'call far 24BC:19A6'),
    ('seg_0AB9_11.asm', '6B0E', 'mov byte ptr [0xde8a], 1'),
    ('seg_0AB9_11.asm', '6B70', 'cmp byte ptr [0xd6e2], 0'),
    ('seg_0AB9_19.asm', 'CED4', 'cmp byte ptr [0xd0ba], 0'),
    ('seg_0AB9_19.asm', 'CF02', 'mov byte ptr [0xd6e2], 1'),
    ('seg_0AB9_20.asm', 'DBAC', 'mov byte ptr [0xd074], 1'),
)

CLAIMS = {
    'polls_per_tick': 22,
    'ticks_per_match_minute': 33,
    # key: (does it leave the draws as with no key: clock running, clock stopped), the state it changes (from the
    # snapshot, at the key step's return)
    'keys': {
        'space': (True, True, {}),
        'Esc': (True, True, {}),
        'Return': (True, True, {}),
        'Up': (True, True, {'view': 4}),
        'Down': (False, True, {'view': 1}),
        'Left': (True, True, {'speed': 8}),
        'Right': (True, True, {'speed': 6}),
        'F9': (True, True, {'A2EC': 0}),
        'r': (False, True, {}),
    },
    'r_running': {'D074': 1, 'D075': 1},
    'r_stopped': {'D1CC': 1},
    # markers in the set DS:0D36, of 22, by view
    'markers': {'none': 22, 'view4': 22, 'view1': 18},
    'view_changes_draws': {'view4': False, 'view1': True},
    # the team screen, per script: does it leave the draws as with no key, and the club's state it changes
    'screens': {
        'leave': (True, ()), 'other-side': (True, ()), 'match-stats': (True, ()), 'players-look': (True, ()),
        'tactics-toggle': (False, ('tactics',)), 'tactics-twice': (True, ()), 'taker': (False, ('taker_bits',)),
        'ask-substitution': (True, ('D6E2',)), 'ask-twice': (True, ()),
    },
    # opened and left: the only data-segment cells that differ from the run with no key, besides the timer, text
    # scratch and the key itself; and the two bytes of the on-pitch records (25 bytes each from DS:CCEF)
    'left_alone_cells': {'leave': (), 'match-stats': (), 'players-look': (),
                         'other-side': ((0xD1D4, 0xD1DA), (0xD676, 0xD682))},
    'left_alone_record_bytes': (4, 0x12),
    'tactics_bit_of_row_1': 1,
    # the player's own tactics byte after Return on row 1 (the record names it `taker_bits`): the override of row 1
    'own_tactics_byte': 16,
    # after a request: (the draws as with no request, the request still standing at the end)
    'substitution': {'notice-let-pass': (True, 1), 'opened-and-left': (True, 1), 'substitute': (False, 0)},
    'places_swapped': (11, 12),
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


def changed(state, base):
    return {k: v for k, v in state.items() if v != base[k]}


def poll_problems(record, claims):
    out = []
    if record['polls_per_tick'] != {str(claims['polls_per_tick']): record['ticks'][1] - record['ticks'][0] + 1}:
        out.append(f"polls a tick: {record['polls_per_tick']}")
    ticks = [c['at_tick'] for c in record['clock_changes']]
    if [b - a for a, b in zip(ticks, ticks[1:])] != [claims['ticks_per_match_minute']] * (len(ticks) - 1):
        out.append(f'match minutes at ticks {ticks}')
    return out


def key_problems(record, claims):
    out = []
    for column, name in enumerate(('clock-running', 'clock-stopped')):
        snapshot = record['snapshots'][name]
        base, runs = snapshot['where']['state'], snapshot['runs']
        none = runs['none']
        if (base['D0B8'] != 0) != (name == 'clock-running'):
            out.append(f'{name}: D0B8 is {base["D0B8"]}')
        if runs['none2'] != none:
            out.append(f'{name}: the two runs with no key differ')
        for key, (same_running, same_stopped, writes) in claims['keys'].items():
            run = runs[key]
            if (run['draw_digest'] == none['draw_digest']) != (same_running, same_stopped)[column]:
                out.append(f'{name} {key}: draws against the run with no key')
            if key != 'r':
                state = changed(run['state_at_return'], base)
                if state != writes:
                    out.append(f'{name} {key}: changes {state}, not {writes}')
        r = runs['r']
        if name == 'clock-running':
            if changed(r['state_at_return'], base) != claims['r_running'] or r['ticks_after'] != 0:
                out.append('R with the clock running does not end the watching at once')
        elif changed(r['state_at_return'], base) != claims['r_stopped'] or r['state_at_end']['D074']:
            out.append('R with the clock stopped is not only asked for')
        if runs['F10']['end'] != 'ends the program':
            out.append(f'{name}: F10 does not end the program')
    return out


def view_problems(record, claims):
    runs, out = record['snapshot']['runs'], []
    for key, count in claims['markers'].items():
        if runs[key]['markers_in_the_set'] != count:
            out.append(f'{key}: {runs[key]["markers_in_the_set"]} markers in the set, not {count}')
    for key, differs in claims['view_changes_draws'].items():
        if (runs[key]['first_differing_draw'] is not None) != differs:
            out.append(f'{key}: draws against view 0')
    return out


def pause_problems(record):
    run, base = record['snapshot']['runs']['r'], record['snapshot']['where']['state']
    end = run['state_at_end']
    if base['D0B8'] == 0 and end['D074'] == end['D075'] == 1 and run['ticks_after'] > 0:
        return []
    return ['the R asked for with the clock stopped does not act later']


def screen_problems(record, claims):
    out = []
    base, runs = record['snapshot']['where']['state'], record['snapshot']['runs']
    none = runs['none']
    if runs['none2'] != none:
        out.append('the two team-screen runs with no key differ')
    watched = ('tactics', 'taker_bits', 'squad', 'D6E2', 'D6DE', 'D6E0')
    for key, (same, writes) in claims['screens'].items():
        run = runs[key]
        if (run['draw_digest'] == none['draw_digest']) != same:
            out.append(f'{key}: draws against the run with no key')
        found = tuple(k for k in watched if run['state_at_end'][k] != base[k])
        if found != writes:
            out.append(f'{key}: changes {found}, not {writes}')
    where = record['snapshot']['where']
    scratch = {0xD5A, 0xDD64, 0xCF32, 0xCF39, 0xCF40, 0xDE88, 0xDE89, 0xDE8A, 0xDE8B}
    screens = [where['pointers']['D092'], where['pointers']['D096'], where['pointers']['D096'] - 4000]
    for key, cells in claims['left_alone_cells'].items():
        for moment in ('step', 'later'):
            found = runs[key][f'differs_{moment}']
            for offset in (start + i for start, length in found['ds'] for i in range(length)):
                if offset in scratch or any(a <= offset <= b for a, b in cells):
                    continue
                if 0xCCEF <= offset < 0xCCEF + 25 * 23 and (offset - 0xCCEF) % 25 in claims['left_alone_record_bytes']:
                    continue
                out.append(f'{key}: DS:{offset:04X} differs')
                break
            for address in (start + i for start, length in found['other'] for i in range(length)):
                # the screen buffers, the BIOS tick count; the stack
                if any(a <= address < a + 4000 for a in screens) or address in (0x46C, 0x46D):
                    continue
                if where['ss'] <= address < where['ss'] + 0x4000:
                    continue
                out.append(f'{key}: the byte at {address:05X} differs')
                break
    if base['tactics'] ^ runs['tactics-toggle']['state_at_end']['tactics'] != claims['tactics_bit_of_row_1']:
        out.append('the first tactics row does not flip that bit')
    bits = [(a, b) for a, b in zip(base['taker_bits'], runs['taker']['state_at_end']['taker_bits']) if a != b]
    if bits != [(0, claims['own_tactics_byte'])]:
        out.append(f"a player's own tactics byte goes {bits}")
    return out


def substitution_problems(record, claims):
    out = []
    base, runs = record['snapshot']['where']['state'], record['snapshot']['runs']
    none = runs['none']
    for key, (same, standing) in claims['substitution'].items():
        run = runs[key]
        if (run['draw_digest'] == none['draw_digest']) != same:
            out.append(f'{key}: draws against the run with no request')
        if run['state_at_end']['D6E2'] != standing:
            out.append(f"{key}: the request reads {run['state_at_end']['D6E2']}")
    end = runs['substitute']['state_at_end']
    first, second = (place - 1 for place in claims['places_swapped'])
    out_player, in_player = base['squad'][first], base['squad'][second]
    if sorted(end['squad'][:11]) != sorted(set(base['squad'][:11]) - {out_player} | {in_player}):
        out.append('the eleven after the swap is not the old one with the two places exchanged')
    if end['squad'][second] != out_player:
        out.append('the player taken off is not on the substitute\'s place')
    used = [a - b for a, b in zip(base['D6E0'].to_bytes(2, 'little'), end['D6E0'].to_bytes(2, 'little'))]
    if sorted(used) != [0, 1] or end['D6DE'] != base['D6DE']:
        out.append('the swap does not take one from the allowance')
    return out


def problems(records, claims=CLAIMS):
    return (pin_problems() + poll_problems(records['polls'], claims) + key_problems(records['keys'], claims)
            + view_problems(records['views'], claims) + pause_problems(records['pause'])
            + screen_problems(records['screens'], claims) + substitution_problems(records['sub'], claims))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    found = problems(load())
    for line in found:
        print(line)
    print('T639: ' + (f'{len(found)} problem(s)' if found else 'the claims hold on the records'))
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
