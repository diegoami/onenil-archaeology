#!/usr/bin/env python3
"""T360: the corrections onenil's lanes found, each read against the listing: the routines (digests) and the instructions (the text of each cited address) the verdicts rest on, and the record `corrections-r0001.json`.

    python3 runs/T360/check.py --check       the listing's digests and instruction texts, the record
    python3 runs/T360/check.py --record      write corrections-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'corrections-r0001.json'

# the routines the verdicts rest on: (listing file, segment, routine)
ROUTINES = [
    ('seg_1998_03.asm', '1998', '186C'), ('seg_1998_02.asm', '1998', '0DAE'), ('seg_1998_02.asm', '1998', '11EC'), ('seg_232A_01.asm', '232A', '076D'), ('seg_24BC_02.asm', '24BC', '0D01'),
    ('seg_24BC_02.asm', '24BC', '0CDC'), ('seg_24BC_02.asm', '24BC', '0D1C'), ('seg_1B55_05.asm', '1B55', '34B1'), ('seg_1B55_10.asm', '1B55', '6447'), ('seg_06E8_04.asm', '06E8', '2593'),
    ('seg_06E8_03.asm', '06E8', '1D4F'), ('seg_06E8_04.asm', '06E8', '26C3'), ('seg_1B55_08.asm', '1B55', '535B'), ('seg_1B55_08.asm', '1B55', '5516'), ('seg_0AB9_22.asm', '0AB9', 'E8F3'),
    ('seg_01EF_01.asm', '01EF', '07CC'), ('seg_01EF_01.asm', '01EF', '0B1F'),
]
# the verdicts: (id, finding, item, claim, verdict, evidence [(listing file, address)], note)
ITEMS = [
    ('C1', 'F195', 'the loop', 'an empty slot skips to the loop test (slot 20 ends the loop), the loop does not stop at the first empty word',
     'confirmed', [('seg_1998_03.asm', '18CE'), ('seg_1998_03.asm', '18D3'), ('seg_1998_03.asm', '18D5'), ('seg_1998_03.asm', '1A6F'), ('seg_1998_03.asm', '1A73'), ('seg_1998_03.asm', '1A75')], 'jmp 1A6F then cmp 0x14 / jmp 18C1'),
    ('C2', 'F195', 'the clamps', '0DAE and 11EC take signed byte arguments', 'confirmed',
     [('seg_1998_02.asm', '0DB2'), ('seg_1998_02.asm', '0DB6'), ('seg_1998_02.asm', '0DBE'), ('seg_1998_02.asm', '0DC2'), ('seg_1998_02.asm', '1202'), ('seg_1998_02.asm', '1206')], 'cmp byte ptr [bp+n] with jge / jle: signed'),
    ('C3', 'F195', 'item 3', 'random(0) = 1: a clean-sheet goalkeeper gets +1 form', 'confirmed',
     [('seg_1998_03.asm', '1ACF'), ('seg_1998_03.asm', '1AD2'), ('seg_1998_03.asm', '1AE1'), ('seg_24BC_02.asm', '0CF2'), ('seg_24BC_02.asm', '0CF6')], 'random(n) = high word of (seed * n) + 1: n = 0 gives 1'),
    ('C4', 'F186/F198', '34B1', '1B55:34B1 pays a prize; it is not a screen', 'confirmed',
     [('seg_1B55_05.asm', '34B8'), ('seg_1B55_05.asm', '34DF'), ('seg_1B55_05.asm', '350C'), ('seg_1B55_05.asm', '353D'), ('seg_1B55_05.asm', '3554'), ('seg_1B55_05.asm', '356F'), ('seg_1B55_05.asm', '3573')],
     'prize = DS:[0x108A + 2 kind] * 1000 (26C9:0A2A) added to the long at [DS:DCC4] + 0x5E m - 0x3C, when the club has an entry of that kind with an opponent'),
    ('C5', 'F191', 'item 1', 'the +0x1C entry takes byte +5 of the 15-byte record', 'confirmed', [('seg_1B55_10.asm', '6463'), ('seg_1B55_10.asm', '6469'), ('seg_1B55_10.asm', '64B8'), ('seg_1B55_10.asm', '64BB')],
     '[bp-8] is [DS:D7BE] + 0xF id (6463-6469); 64B8 loads it, 64BB reads byte +5'),
    ('C6', 'F182', 'item 6', '2593 counts the weeks 1 ... 0x3A', 'confirmed', [('seg_06E8_04.asm', '259C'), ('seg_06E8_04.asm', '25D4'), ('seg_06E8_04.asm', '25D8')], 'the loop ends when the counter is 0x3A'),
    ('C7', 'F182', 'item 7', 'the second-squad loop passes State+4 (the active manager) every time', 'confirmed',
     [('seg_06E8_04.asm', '2770'), ('seg_06E8_04.asm', '277A'), ('seg_06E8_04.asm', '2782'), ('seg_06E8_04.asm', '2790'), ('seg_06E8_04.asm', '2795'), ('seg_06E8_04.asm', '27A3'), ('seg_06E8_04.asm', '27A6')],
     'the loop index only gates (DS:DCB9[index] != 0); the club and the squad pointer come from the byte [DS:D7D2] + 4'),
    ('C8', 'F187/F188', '535B', 'DS:12CF[0] = DS:12CE[1] (both 29: the goalkeeper\'s rating base)', 'confirmed',
     [('seg_1B55_08.asm', '5392'), ('seg_1B55_08.asm', '55E8')], '535B reads [12CE + kp], 5516 reads [12CF + p8[7]]: the byte at 0x12CF is DS:12CE[1] (data 26, 29)'),
    ('C9', 'F196', 'item 5', '24BC:0D1C(n) tests the draw against 1', 'confirmed', [('seg_24BC_02.asm', '0D2A'), ('seg_24BC_02.asm', '0D2D'), ('seg_0AB9_22.asm', 'EA5E'), ('seg_0AB9_22.asm', 'EA63'), ('seg_0AB9_22.asm', 'EA65')],
     'returns 1 when random(n) = 1 (n = 2: a draw of 1 of 2); F196 reads it so'),
    ('C10', 'F208', 'item 2', 'the price rule against the witnessed Gould purchase (bid 370,000 accepted, price >= 825,000 by the rule)', 'open',
     [('seg_01EF_01.asm', '0841'), ('seg_01EF_01.asm', '0848'), ('seg_01EF_01.asm', '084C'), ('seg_01EF_01.asm', '0858'), ('seg_01EF_01.asm', '0B7F'), ('seg_01EF_01.asm', '0BAA'), ('seg_01EF_01.asm', '0BC0')],
     'the listing accepts a bid at or above [bp-4..-2] of 0B1F (the price of 0B7F or 0BAA, scaled by 342F); the default bid is 485D(pid) unscaled (0BC0); whether the price can be 825,000 for a bid of 370,000 to pass is not decided by the listing alone: a run must show the price'),
]


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def instruction(name, address, read=read_listing):
    found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]
    return found[0] if len(found) == 1 else None


def listing_problems(routines=None, items=None, read=read_listing):
    problems = []
    for name, seg, address in (ROUTINES if routines is None else routines):
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
    for item in (ITEMS if items is None else items):
        for name, address in item[5]:
            if instruction(name, address, read) is None:
                problems.append(f'{item[0]}: {name} {address} is not one instruction')
    return problems


def digests(read=read_listing):
    out = {}
    for name, seg, address in ROUTINES:
        body = routine_lines(read(name), address)
        out[f'{seg}:{address}'] = [hashlib.sha256('\n'.join(body).encode()).hexdigest(), len(body)]
    return out


def build_record(read=read_listing):
    return {'task': 'T360', 'what': 'the corrections of onenil\'s lanes read against the listing: the verdicts, the instructions they rest on',
            'routines': digests(read),
            'items': [{'id': i, 'finding': f, 'where': w, 'claim': c, 'verdict': v, 'evidence': [{'file': n, 'address': a, 'text': instruction(n, a, read)} for n, a in ev], 'note': note} for i, f, w, c, v, ev, note in ITEMS]}


def record_problems(record=None, read=read_listing):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record(read)))
    problems = []
    if record.get('routines') != want['routines']:
        problems.append('a routine of the record changed in the listing')
    for old, new in zip(record.get('items', []), want['items']):
        if old != new:
            problems.append(f'{old["id"]}: the record and the listing differ')
    if len(record.get('items', [])) != len(want['items']):
        problems.append('the record and the items differ in number')
    return problems


def check():
    problems = listing_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T360 ok: {len(ROUTINES)} routines, {len(ITEMS)} items ({sum(1 for i in ITEMS if i[4] == "confirmed")} confirmed, {sum(1 for i in ITEMS if i[4] == "open")} open), '
          f'{sum(len(i[5]) for i in ITEMS)} instructions cited')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
