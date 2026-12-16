#!/usr/bin/env python3
"""T262: the cup pages' round lists `06E8:14E6` and the first pages `15E2`, `1615`: the listing they are run from, the rule the finding states (`model.py`) and the routines' own machine code run by Unicorn (`oracle.py`) with the drawing primitives stubbed.

    python3 runs/T262/check.py --check       the listing (digests of the routines, every instruction of the four, the callers), the rule against the machine code on the named cases and on
                                             seeded random calendars, orders, kinds, weeks and flags
    python3 runs/T262/check.py --record      write rounds-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't262_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'rounds-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('06E8', '14E6'): ('seg_06E8_02.asm', '65d1fbed63bb0a81080b785ac06834e5615efed3dad21aa531f111ee65fc69f1', 97),
    ('06E8', '15E2'): ('seg_06E8_02.asm', 'b17298ce91804f2482febd0a6a39689f2cd0e71786fe716063ee55f78ca46a1a', 24),
    ('06E8', '1615'): ('seg_06E8_02.asm', 'cbf5294d6f7d68035199ef549e34b1d386d6f30fe6b4cda6896561aa019ab736', 28),
    ('06E8', '0000'): ('seg_06E8_01.asm', '352e844a17b9000b9ccb821114ed09c4e0e1459ace45bd124314b00bc7ed7038', 25),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines and the callers' sites
    ('seg_06E8_02.asm', '14E6', 'enter 0x106, 0'),
    ('seg_06E8_02.asm', '14EA', 'push 0'),
    ('seg_06E8_02.asm', '14EC', 'push 1'),
    ('seg_06E8_02.asm', '14EE', 'push 0x50'),
    ('seg_06E8_02.asm', '14F0', 'push 1'),
    ('seg_06E8_02.asm', '14F2', 'push 0x18'),
    ('seg_06E8_02.asm', '14F4', 'mov di, 0xdd5c'),
    ('seg_06E8_02.asm', '14F7', 'push ds'),
    ('seg_06E8_02.asm', '14F8', 'push di'),
    ('seg_06E8_02.asm', '14F9', 'call far 232A:0507'),
    ('seg_06E8_02.asm', '14FE', 'push 7'),
    ('seg_06E8_02.asm', '1500', 'lea di, [bp - 0x106]'),
    ('seg_06E8_02.asm', '1504', 'push ss'),
    ('seg_06E8_02.asm', '1505', 'push di'),
    ('seg_06E8_02.asm', '1506', 'mov al, byte ptr [bp + 4]'),
    ('seg_06E8_02.asm', '1509', 'push ax'),
    ('seg_06E8_02.asm', '150A', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_02.asm', '150D', 'push ax'),
    ('seg_06E8_02.asm', '150E', 'call far 1B55:12B1'),
    ('seg_06E8_02.asm', '1513', 'push 2'),
    ('seg_06E8_02.asm', '1515', 'push 1'),
    ('seg_06E8_02.asm', '1517', 'mov di, 0xdd5c'),
    ('seg_06E8_02.asm', '151A', 'push ds'),
    ('seg_06E8_02.asm', '151B', 'push di'),
    ('seg_06E8_02.asm', '151C', 'call far 232A:041B'),
    ('seg_06E8_02.asm', '1521', 'mov word ptr [bp - 4], 5'),
    ('seg_06E8_02.asm', '1526', 'mov word ptr [bp - 6], 0x13'),
    ('seg_06E8_02.asm', '152B', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_02.asm', '1530', 'jmp 0x1535'),
    ('seg_06E8_02.asm', '1532', 'inc word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '1535', 'mov ax, word ptr [bp + 8]'),
    ('seg_06E8_02.asm', '1538', 'mov si, ax'),
    ('seg_06E8_02.asm', '153A', 'shl ax, 1'),
    ('seg_06E8_02.asm', '153C', 'add ax, si'),
    ('seg_06E8_02.asm', '153E', 'mov dx, ax'),
    ('seg_06E8_02.asm', '1540', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '1543', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_02.asm', '1547', 'xor ah, ah'),
    ('seg_06E8_02.asm', '1549', 'imul ax, ax, 0xae'),
    ('seg_06E8_02.asm', '154D', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_02.asm', '1551', 'add di, ax'),
    ('seg_06E8_02.asm', '1553', 'add di, dx'),
    ('seg_06E8_02.asm', '1555', 'add di, 0xff4f'),
    ('seg_06E8_02.asm', '1559', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_02.asm', '155E', 'je 0x15c0'),
    ('seg_06E8_02.asm', '1560', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_02.asm', '1564', 'and al, 0xf'),
    ('seg_06E8_02.asm', '1566', 'cmp al, 1'),
    ('seg_06E8_02.asm', '1568', 'jne 0x15c0'),
    ('seg_06E8_02.asm', '156A', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_02.asm', '156D', 'cmp al, byte ptr [bp + 4]'),
    ('seg_06E8_02.asm', '1570', 'jne 0x15c0'),
    ('seg_06E8_02.asm', '1572', 'inc word ptr [bp - 4]'),
    ('seg_06E8_02.asm', '1575', 'cmp word ptr [bp - 4], 0x15'),
    ('seg_06E8_02.asm', '1579', 'jbe 0x1585'),
    ('seg_06E8_02.asm', '157B', 'mov word ptr [bp - 4], 6'),
    ('seg_06E8_02.asm', '1580', 'mov word ptr [bp - 6], 0x3b'),
    ('seg_06E8_02.asm', '1585', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '1588', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_02.asm', '158C', 'xor ah, ah'),
    ('seg_06E8_02.asm', '158E', 'push ax'),
    ('seg_06E8_02.asm', '158F', 'push word ptr [bp + 8]'),
    ('seg_06E8_02.asm', '1592', 'push word ptr [bp - 4]'),
    ('seg_06E8_02.asm', '1595', 'push word ptr [bp - 6]'),
    ('seg_06E8_02.asm', '1598', 'call far 1B55:167D'),
    ('seg_06E8_02.asm', '159D', 'cmp word ptr [bp + 6], 0'),
    ('seg_06E8_02.asm', '15A1', 'je 0x15c0'),
    ('seg_06E8_02.asm', '15A3', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '15A6', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_02.asm', '15AA', 'xor ah, ah'),
    ('seg_06E8_02.asm', '15AC', 'push ax'),
    ('seg_06E8_02.asm', '15AD', 'push word ptr [bp + 8]'),
    ('seg_06E8_02.asm', '15B0', 'push word ptr [bp + 6]'),
    ('seg_06E8_02.asm', '15B3', 'lea di, [bp - 4]'),
    ('seg_06E8_02.asm', '15B6', 'push ss'),
    ('seg_06E8_02.asm', '15B7', 'push di'),
    ('seg_06E8_02.asm', '15B8', 'push word ptr [bp - 6]'),
    ('seg_06E8_02.asm', '15BB', 'call far 1B55:18BB'),
    ('seg_06E8_02.asm', '15C0', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_06E8_02.asm', '15C5', 'je 0x15ca'),
    ('seg_06E8_02.asm', '15C7', 'jmp 0x1532'),
    ('seg_06E8_02.asm', '15CA', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_02.asm', '15CE', 'push es'),
    ('seg_06E8_02.asm', '15CF', 'push di'),
    ('seg_06E8_02.asm', '15D0', 'les di, ptr [0xdd58]'),
    ('seg_06E8_02.asm', '15D4', 'push es'),
    ('seg_06E8_02.asm', '15D5', 'push di'),
    ('seg_06E8_02.asm', '15D6', 'push 0xfa0'),
    ('seg_06E8_02.asm', '15D9', 'call far 26C9:0A12'),
    ('seg_06E8_02.asm', '15DE', 'leave'),
    ('seg_06E8_02.asm', '15DF', 'ret 6'),
    ('seg_06E8_02.asm', '15E2', 'push bp'),
    ('seg_06E8_02.asm', '15E3', 'mov bp, sp'),
    ('seg_06E8_02.asm', '15E5', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_02.asm', '15E9', 'je 0x15fa'),
    ('seg_06E8_02.asm', '15EB', 'mov di, 0x4ef4'),
    ('seg_06E8_02.asm', '15EE', 'push ds'),
    ('seg_06E8_02.asm', '15EF', 'push di'),
    ('seg_06E8_02.asm', '15F0', 'mov di, 0xdd5c'),
    ('seg_06E8_02.asm', '15F3', 'push ds'),
    ('seg_06E8_02.asm', '15F4', 'push di'),
    ('seg_06E8_02.asm', '15F5', 'call far 232A:052F'),
    ('seg_06E8_02.asm', '15FA', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_02.asm', '15FD', 'push 0'),
    ('seg_06E8_02.asm', '15FF', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_02.asm', '1602', 'push ax'),
    ('seg_06E8_02.asm', '1603', 'call 0x14e6'),
    ('seg_06E8_02.asm', '1606', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_02.asm', '160A', 'je 0x1611'),
    ('seg_06E8_02.asm', '160C', 'call far 232A:099B'),
    ('seg_06E8_02.asm', '1611', 'leave'),
    ('seg_06E8_02.asm', '1612', 'retf 6'),
    ('seg_06E8_02.asm', '1615', 'enter 6, 0'),
    ('seg_06E8_02.asm', '1619', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_02.asm', '161D', 'je 0x162e'),
    ('seg_06E8_02.asm', '161F', 'mov di, 0x4ef4'),
    ('seg_06E8_02.asm', '1622', 'push ds'),
    ('seg_06E8_02.asm', '1623', 'push di'),
    ('seg_06E8_02.asm', '1624', 'mov di, 0xdd5c'),
    ('seg_06E8_02.asm', '1627', 'push ds'),
    ('seg_06E8_02.asm', '1628', 'push di'),
    ('seg_06E8_02.asm', '1629', 'call far 232A:052F'),
    ('seg_06E8_02.asm', '162E', 'push 0xa'),
    ('seg_06E8_02.asm', '1630', 'push 0xc'),
    ('seg_06E8_02.asm', '1632', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_02.asm', '1635', 'push ax'),
    ('seg_06E8_02.asm', '1636', 'call 0x14e6'),
    ('seg_06E8_02.asm', '1639', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_02.asm', '163D', 'jne 0x1641'),
    ('seg_06E8_02.asm', '163F', 'jmp 0x164c'),
    ('seg_06E8_02.asm', '1641', 'push cs'),
    ('seg_06E8_02.asm', '1642', 'call 0'),
    ('seg_06E8_02.asm', '1645', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_06E8_02.asm', '164A', 'je 0x162e'),
    ('seg_06E8_02.asm', '164C', 'leave'),
    ('seg_06E8_02.asm', '164D', 'retf 4'),
    ('seg_06E8_01.asm', '0000', 'push bp'),
    ('seg_06E8_01.asm', '0001', 'mov bp, sp'),
    ('seg_06E8_01.asm', '0003', 'call far 232A:099B'),
    ('seg_06E8_01.asm', '0008', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_01.asm', '000B', 'cmp al, 2'),
    ('seg_06E8_01.asm', '000D', 'je 0x13'),
    ('seg_06E8_01.asm', '000F', 'cmp al, 0xc'),
    ('seg_06E8_01.asm', '0011', 'jne 0x1a'),
    ('seg_06E8_01.asm', '0013', 'mov byte ptr [0xde88], 6'),
    ('seg_06E8_01.asm', '0018', 'jmp 0x2e'),
    ('seg_06E8_01.asm', '001A', 'mov al, byte ptr [0xde88]'),
    ('seg_06E8_01.asm', '001D', 'cmp al, 0xb'),
    ('seg_06E8_01.asm', '001F', 'je 0x29'),
    ('seg_06E8_01.asm', '0021', 'cmp al, 0xe'),
    ('seg_06E8_01.asm', '0023', 'jb 0x2e'),
    ('seg_06E8_01.asm', '0025', 'cmp al, 0xf'),
    ('seg_06E8_01.asm', '0027', 'ja 0x2e'),
    ('seg_06E8_01.asm', '0029', 'mov byte ptr [0xde88], 5'),
    ('seg_06E8_01.asm', '002E', 'leave'),
    ('seg_06E8_01.asm', '002F', 'retf'),
    ('seg_01EF_07.asm', '494C', 'call far 06E8:15E2'),
    ('seg_01EF_07.asm', '4961', 'call far 06E8:1615'),
    ('seg_01EF_07.asm', '4BA5', 'call far 06E8:15E2'),
    ('seg_01EF_07.asm', '4BDC', 'call far 06E8:15E2'),
    ('seg_01EF_07.asm', '4C1B', 'call far 06E8:1615'),
]
FUZZ = [(1, 120), (2, 120), (3, 120)]       # (seed, cases) of the random pages, per page routine
CUP_KINDS = [3, 4, 6, 7, 8]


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


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


def random_case(rng):
    """A page call: (which, arguments, order, calendar, keys)."""
    order = list(range(1, ORACLE.CLUBS + 1))
    rng.shuffle(order)
    which = rng.choice(['a', 'b'])
    kind = rng.choice(CUP_KINDS + [0, 1, 2, 5, 9])
    flag = rng.choice([0, 0, 1])
    week = rng.choice([8, 0x17, 10, rng.randrange(1, 58)]) if which == 'a' else 10
    calendar = {}
    density = rng.choice([0.0, 0.05, 0.15, 0.5, 0.9])
    for club in range(1, ORACLE.CLUBS + 1):
        for wk in {week, 12, rng.randrange(1, 58)}:
            if rng.random() < density:
                calendar[(club, wk)] = (rng.choice([kind, kind, kind, rng.choice(CUP_KINDS)]), rng.choice([0, rng.randrange(1, 177), rng.randrange(1, 177)]),
                                        rng.choice([1, 1, 2, 0, 0x11, 0x21, 0x41, 0xF1, 9, 0xB, 0x19]))
    keys = []
    if flag:
        keys = [0xD] * rng.randrange(0, 3) + [rng.choice([1, 2, 5, 6, 0x20, 0xC])]
    args = (week, kind, flag) if which == 'a' else (kind, flag)
    return which, args, order, calendar, keys


def machine(which, args, order, calendar, keys):
    if not ROUNDS:
        ROUNDS.append(ORACLE.Rounds())
    r = ROUNDS[0]
    return r.first_page_a(*args, order, calendar, keys) if which == 'a' else r.first_page_b(*args, order, calendar, keys)


ROUNDS = []


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random page calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            for _ in range(count * 2):
                cases.append(random_case(rng))
        cases += [(w, a, o, c, k) for _, w, a, o, c, k in NAMED]
    problems = []
    for which, args, order, calendar, keys in cases:
        want = machine(which, args, order, calendar, keys)
        try:
            events = (model.first_page_a(*args, order, calendar, keys) if which == 'a' else model.first_page_b(*args, order, calendar, keys))
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{which}{args}: the rule fails with {e!r}')
            continue
        if 'error' in want or want['events'] != events:
            problems.append(f'{which}{args}: the routine gives {want.get("events", want)[:6]}, the rule {events[:6]}')
    return problems


def ties(clubs, week, kind, status=1, opponent=99):
    return {(c, week): (kind, opponent, status) for c in clubs}


NAMED = [   # (name, which, arguments, order, calendar, keys)
    ('the League Cup\'s first page lists the home ties of the week 8', 'a', (8, 3, 0), list(range(1, 177)), {**ties([5, 9, 20], 8, 3), **ties([30], 8, 3, status=2)}, []),
    ('the order of the table decides the order of the ties', 'a', (8, 3, 0), list(range(176, 0, -1)), ties([5, 9, 20], 8, 3), []),
    ('a tie of another kind, with no opponent, or away is not listed', 'a', (8, 3, 0), list(range(1, 177)),
     {**ties([1], 8, 4), (2, 8): (3, 0, 1), (3, 8): (3, 7, 2), (4, 8): (3, 7, 0), (5, 8): (3, 7, 0x11)}, []),
    ('past the 16th tie the list goes on from the row 6 in the column 59', 'a', (8, 3, 0), list(range(1, 177)), ties(range(1, 21), 8, 3), []),
    ('the European cups\' first page lists the week 10 with the second leg of the week 12', 'b', (8, 0), list(range(1, 177)), ties([5, 9], 10, 8), []),
    ('with the flag the stored screen is decoded first and a key ends the page', 'a', (8, 3, 1), list(range(1, 177)), ties([5], 8, 3), [2]),
    ('with the flag Insert draws the page again', 'b', (8, 1), list(range(1, 177)), ties([5], 10, 8), [0xD, 0xD, 1]),
]


def named_problems(named=None, model=MODEL):
    problems = []
    for name, which, args, order, calendar, keys in (NAMED if named is None else named):
        want = machine(which, args, order, calendar, keys)['events']
        got = model.first_page_a(*args, order, calendar, keys) if which == 'a' else model.first_page_b(*args, order, calendar, keys)
        if want != got:
            problems.append(f'{name}: the routine gives {want}, the rule {got}')
    return problems


def build_record():
    rows = []
    for name, which, args, order, calendar, keys in NAMED:
        out = machine(which, args, order, calendar, keys)
        rows.append({'claim': name, 'routine': '15E2' if which == 'a' else '1615', 'arguments': list(args), 'keys': keys,
                     'ties': {f'{c}:{w}': list(e) for (c, w), e in sorted(calendar.items())} if len(calendar) <= 24 else f'{len(calendar)} entries',
                     'events': [list(e) for e in out['events']]})
    return {'task': 'T262', 'what': 'the calls the stubs see when 06E8:15E2 and 1615 run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["events"][:5]}, the routine gives {new["events"][:5]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T262 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named pages, {2 * sum(c for _, c in FUZZ)} random page calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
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
