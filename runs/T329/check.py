#!/usr/bin/env python3
"""T329: four leaves of the watched engine, `0AB9:ABD9`, `0AB9:DB68`, `1998:02DF`, `1998:0B76`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T329/check.py --check       the listing (digests of the routines, every instruction of the four), the rule against the machine code on the named calls, on seeded random data segments, rows and
                                             scripts and on the boundary calls (the value, the calls to the stubs, the data segment, the rows, the record, the stack)
    python3 runs/T329/check.py --record      write leaves-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't329_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'leaves-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)
VALUE = ('0B76',)                                     # the routines that return a word


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'ABD9'): ('seg_0AB9_17.asm', 'fb19eb9e0d26bd27926652a92cdf7769efc83d9078c38b45921d3515a39d44ef', 49),
    ('0AB9', 'DB68'): ('seg_0AB9_20.asm', '9bcb32ecea545c84dde4e2be9a33c5c2538bc3616369ec0ed18e4434a2a2da40', 39),
    ('1998', '02DF'): ('seg_1998_01.asm', '7f91db44661e2f16caf357e6e66ee5c24510aee6af41078726fbc565e71b2065', 39),
    ('1998', '0B76'): ('seg_1998_02.asm', '8877fdf48a9c05f663a55e3903e0ab21c2ae0959197c8d55b0a3d1d68e2449f3', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines
    ('seg_0AB9_17.asm', 'ABD9', 'enter 4, 0'),
    ('seg_0AB9_17.asm', 'ABDD', 'cmp word ptr [bp + 6], 0'),
    ('seg_0AB9_17.asm', 'ABE1', 'jne 0xabe5'),
    ('seg_0AB9_17.asm', 'ABE3', 'jmp 0xac4e'),
    ('seg_0AB9_17.asm', 'ABE5', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'ABE8', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'ABEB', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'ABEF', 'add di, ax'),
    ('seg_0AB9_17.asm', 'ABF1', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_17.asm', 'ABF4', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_17.asm', 'ABF7', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_17.asm', 'ABFC', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'ABFE', 'jne 0xac01'),
    ('seg_0AB9_17.asm', 'AC00', 'inc ax'),
    ('seg_0AB9_17.asm', 'AC01', 'push ax'),
    ('seg_0AB9_17.asm', 'AC02', 'mov di, 0xabb6'),
    ('seg_0AB9_17.asm', 'AC05', 'push cs'),
    ('seg_0AB9_17.asm', 'AC06', 'push di'),
    ('seg_0AB9_17.asm', 'AC07', 'call far 232A:0098'),
    ('seg_0AB9_17.asm', 'AC0C', 'or al, al'),
    ('seg_0AB9_17.asm', 'AC0E', 'je 0xac12'),
    ('seg_0AB9_17.asm', 'AC10', 'jmp 0xac4e'),
    ('seg_0AB9_17.asm', 'AC12', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0AB9_17.asm', 'AC16', 'je 0xac1f'),
    ('seg_0AB9_17.asm', 'AC18', 'mov byte ptr [0xde88], 6'),
    ('seg_0AB9_17.asm', 'AC1D', 'jmp 0xac24'),
    ('seg_0AB9_17.asm', 'AC1F', 'mov byte ptr [0xde88], 5'),
    ('seg_0AB9_17.asm', 'AC24', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'AC27', 'inc byte ptr es:[di + 6]'),
    ('seg_0AB9_17.asm', 'AC2B', 'add di, 6'),
    ('seg_0AB9_17.asm', 'AC2F', 'push es'),
    ('seg_0AB9_17.asm', 'AC30', 'push di'),
    ('seg_0AB9_17.asm', 'AC31', 'push 0xe'),
    ('seg_0AB9_17.asm', 'AC33', 'call far 232A:0EC4'),
    ('seg_0AB9_17.asm', 'AC38', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'AC3B', 'dec byte ptr es:[di + 6]'),
    ('seg_0AB9_17.asm', 'AC3F', 'mov byte ptr [0xde88], 0'),
    ('seg_0AB9_17.asm', 'AC44', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_17.asm', 'AC49', 'je 0xac4e'),
    ('seg_0AB9_17.asm', 'AC4B', 'call 0x110b9'),
    ('seg_0AB9_17.asm', 'AC4E', 'leave'),
    ('seg_0AB9_17.asm', 'AC4F', 'ret 4'),
    ('seg_0AB9_20.asm', 'DB68', 'push bp'),
    ('seg_0AB9_20.asm', 'DB69', 'mov bp, sp'),
    ('seg_0AB9_20.asm', 'DB6B', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_20.asm', 'DB70', 'jne 0xdb80'),
    ('seg_0AB9_20.asm', 'DB72', 'cmp word ptr [0xd0ae], 0'),
    ('seg_0AB9_20.asm', 'DB77', 'je 0xdb80'),
    ('seg_0AB9_20.asm', 'DB79', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_20.asm', 'DB7E', 'je 0xdb82'),
    ('seg_0AB9_20.asm', 'DB80', 'jmp 0xdbc4'),
    ('seg_0AB9_20.asm', 'DB82', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_20.asm', 'DB87', 'jne 0xdbac'),
    ('seg_0AB9_20.asm', 'DB89', 'cmp byte ptr [0xd1cc], 0'),
    ('seg_0AB9_20.asm', 'DB8E', 'jne 0xdba5'),
    ('seg_0AB9_20.asm', 'DB90', 'push 0xe'),
    ('seg_0AB9_20.asm', 'DB92', 'mov di, 0xdb5f'),
    ('seg_0AB9_20.asm', 'DB95', 'push cs'),
    ('seg_0AB9_20.asm', 'DB96', 'push di'),
    ('seg_0AB9_20.asm', 'DB97', 'push 0x19'),
    ('seg_0AB9_20.asm', 'DB99', 'push 0x1e'),
    ('seg_0AB9_20.asm', 'DB9B', 'mov di, 0xdd58'),
    ('seg_0AB9_20.asm', 'DB9E', 'push ds'),
    ('seg_0AB9_20.asm', 'DB9F', 'push di'),
    ('seg_0AB9_20.asm', 'DBA0', 'call far 232A:041B'),
    ('seg_0AB9_20.asm', 'DBA5', 'mov byte ptr [0xd1cc], 1'),
    ('seg_0AB9_20.asm', 'DBAA', 'jmp 0xdbc4'),
    ('seg_0AB9_20.asm', 'DBAC', 'mov byte ptr [0xd074], 1'),
    ('seg_0AB9_20.asm', 'DBB1', 'mov byte ptr [0xd075], 1'),
    ('seg_0AB9_20.asm', 'DBB6', 'mov byte ptr [0xd1cc], 0'),
    ('seg_0AB9_20.asm', 'DBBB', 'push 0'),
    ('seg_0AB9_20.asm', 'DBBD', 'push 1'),
    ('seg_0AB9_20.asm', 'DBBF', 'call far 1998:045C'),
    ('seg_0AB9_20.asm', 'DBC4', 'leave'),
    ('seg_0AB9_20.asm', 'DBC5', 'ret'),
    ('seg_1998_01.asm', '02DF', 'enter 0x104, 0'),
    ('seg_1998_01.asm', '02E3', 'les di, ptr [bp + 6]'),
    ('seg_1998_01.asm', '02E6', 'mov word ptr [bp - 4], di'),
    ('seg_1998_01.asm', '02E9', 'mov word ptr [bp - 2], es'),
    ('seg_1998_01.asm', '02EC', 'push 0x70'),
    ('seg_1998_01.asm', '02EE', 'lea di, [bp - 0x104]'),
    ('seg_1998_01.asm', '02F2', 'push ss'),
    ('seg_1998_01.asm', '02F3', 'push di'),
    ('seg_1998_01.asm', '02F4', 'mov al, byte ptr [0xd0c5]'),
    ('seg_1998_01.asm', '02F7', 'xor ah, ah'),
    ('seg_1998_01.asm', '02F9', 'xor dx, dx'),
    ('seg_1998_01.asm', '02FB', 'push dx'),
    ('seg_1998_01.asm', '02FC', 'push ax'),
    ('seg_1998_01.asm', '02FD', 'call far 232A:07C9'),
    ('seg_1998_01.asm', '0302', 'push 2'),
    ('seg_1998_01.asm', '0304', 'push 0x13'),
    ('seg_1998_01.asm', '0306', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '0309', 'push es'),
    ('seg_1998_01.asm', '030A', 'push di'),
    ('seg_1998_01.asm', '030B', 'call far 232A:030C'),
    ('seg_1998_01.asm', '0310', 'push 0x70'),
    ('seg_1998_01.asm', '0312', 'lea di, [bp - 0x104]'),
    ('seg_1998_01.asm', '0316', 'push ss'),
    ('seg_1998_01.asm', '0317', 'push di'),
    ('seg_1998_01.asm', '0318', 'mov al, byte ptr [0xd0c4]'),
    ('seg_1998_01.asm', '031B', 'xor ah, ah'),
    ('seg_1998_01.asm', '031D', 'xor dx, dx'),
    ('seg_1998_01.asm', '031F', 'push dx'),
    ('seg_1998_01.asm', '0320', 'push ax'),
    ('seg_1998_01.asm', '0321', 'call far 232A:07C9'),
    ('seg_1998_01.asm', '0326', 'push 4'),
    ('seg_1998_01.asm', '0328', 'push 0x13'),
    ('seg_1998_01.asm', '032A', 'les di, ptr [bp - 4]'),
    ('seg_1998_01.asm', '032D', 'push es'),
    ('seg_1998_01.asm', '032E', 'push di'),
    ('seg_1998_01.asm', '032F', 'call far 232A:030C'),
    ('seg_1998_01.asm', '0334', 'leave'),
    ('seg_1998_01.asm', '0335', 'retf 4'),
    ('seg_1998_02.asm', '0B76', 'enter 2, 0'),
    ('seg_1998_02.asm', '0B7A', 'mov al, byte ptr [0xd6dd]'),
    ('seg_1998_02.asm', '0B7D', 'xor ah, ah'),
    ('seg_1998_02.asm', '0B7F', 'mov dx, ax'),
    ('seg_1998_02.asm', '0B81', 'mov al, byte ptr [0xd6dd]'),
    ('seg_1998_02.asm', '0B84', 'cwde'),
    ('seg_1998_02.asm', '0B85', 'mov di, ax'),
    ('seg_1998_02.asm', '0B87', 'mov al, byte ptr [di + 0xd58]'),
    ('seg_1998_02.asm', '0B8B', 'xor ah, ah'),
    ('seg_1998_02.asm', '0B8D', 'add ax, 0xb'),
    ('seg_1998_02.asm', '0B90', 'add ax, dx'),
    ('seg_1998_02.asm', '0B92', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '0B95', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0B98', 'leave'),
    ('seg_1998_02.asm', '0B99', 'retf'),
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


BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, rows, rec, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, rows, rec, script)


def compare(name, args, ds, rows, rec, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the data segment, the rows, the record, the stack."""
    want = machine(name, args, ds, rows, rec, script)
    try:
        value, calls, d2, r2, rec2 = model.rule(name, list(args), ds, rows, rec, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    got_value = want['ax'] & 0xFFFF if name in VALUE else None
    if got_value != value or want['calls'] != calls or want['ds'] != d2 or want['rows'][:len(r2)] != r2 or want['rec'] != rec2 or not want['balanced']:
        return (f'{name}{args}: the routine gives {got_value} calls {want["calls"]}, the rule {value} calls {calls}; data segment {want["ds"] == d2} rows {want["rows"] == r2} '
                f'rec {want["rec"] == rec2} stack {want["balanced"]}')
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [n[1:] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

WORDS = [0, 1, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F, 0xFFFF]        # answers and arguments with a stale high byte
BYTES = [0, 1, 2, 5, 0x7F, 0x80, 0xFF]


def case(name, args=(), put=None, rows=None, rec=None, script=None, rng=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, tuple(args), bytes(ds), bytes(rows if rows is not None else bytes(ORACLE.ROWS_SIZE)), bytes(rec or bytes(32)), {k: list(v) for k, v in (script or {}).items()}


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    put = {}
    for at in (0xD074, 0xD075, 0xD0B8, 0xD0B9, 0xD1CC, 0xD91, 0xDE88, 0xD0C4, 0xD0C5, 0xD6DD):
        put[at] = rng.choice(BYTES)
    word(put, 0xD0AE, rng.choice(WORDS))
    for at in range(0xD50, 0xE60):
        put[at] = rng.randrange(256)
    rows = bytes(rng.choice(BYTES + [rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    script = {'0098': [rng.choice(WORDS) for _ in range(2)]}
    args = ()
    if name == 'ABD9':
        args = (rng.choice([0, 1, 2, 3, 0x20, 0xFF, rng.randrange(0, 0x100)]), rng.choice(WORDS))
    return case(name, args, put, rows, bytes(rng.randrange(256) for _ in range(32)), script)


NAMED = []          # (claim, routine, args, ds, rows, rec, script)


def named(claim, *c):
    NAMED.append((claim, *c))


R7 = bytes([0] * 7 + [1] + [0] * ORACLE.ROWS_SIZE)[:ORACLE.ROWS_SIZE]
named('ABD9: player 0: nothing', *case('ABD9', (0, 1)))
named('ABD9: the player\'s byte +7 is 0: the message 0098(cs:ABB6, 1); a 0 answer: DE88 = 6 (the flag set), the byte +6 is raised for the call 0EC4(row + 6, 0xE) and put back, DE88 = 0', *case('ABD9', (1, 1)))
named('ABD9: the flag 0: DE88 = 5 during the call', *case('ABD9', (1, 0)))
named('ABD9: the byte +7 is not 0: 0098 gets 0', *case('ABD9', (1, 1), rows=bytes([0] * 15 + [1] + [0] * (ORACLE.ROWS_SIZE - 16))))
named('ABD9: the message answered non-zero: nothing else', *case('ABD9', (1, 1), script={'0098': [1]}))
named('ABD9: the shown byte DS:0D91 non-zero: the near routine 10B9 is called last', *case('ABD9', (1, 1), put={0xD91: 1}))
named('DB68: the busy byte DS:D074 set: nothing', *case('DB68', (), put={0xD074: 1}))
named('DB68: the hold byte DS:D0B8 set: the busy and flag bytes are set, DS:D1CC is cleared, 045C(0, 1)', *case('DB68', (), put={0xD074: 0, 0xD0AE: 1, 0xD0B9: 0, 0xD0B8: 1, 0xD1CC: 1}))
named('DB68: no hold, the prompt not shown yet (DS:D1CC 0): the prompt call 041B, then DS:D1CC = 1', *case('DB68', (), put={0xD074: 0, 0xD0AE: 1, 0xD0B9: 0, 0xD0B8: 0, 0xD1CC: 0}))
named('DB68: no hold, the prompt shown: DS:D1CC = 1 without a call', *case('DB68', (), put={0xD074: 0, 0xD0AE: 1, 0xD0B9: 0, 0xD0B8: 0, 0xD1CC: 5}))
named('DB68: the switch word DS:D0AE is 0: nothing', *case('DB68', (), put={0xD074: 0, 0xD0AE: 0, 0xD0AF: 0}))
named('DB68: the lock byte DS:D0B9 set: nothing', *case('DB68', (), put={0xD074: 0, 0xD0AE: 1, 0xD0B9: 1}))
named('02DF: the two numbers DS:D0C5 and DS:D0C4 are written to the window at columns 2 and 4, line 0x13', *case('02DF', (), put={0xD0C4: 7, 0xD0C5: 0x23}))
named('0B76: DS:D6DD + 0xB + the table byte DS:0D58 + the signed D6DD', *case('0B76', (), put={0xD6DD: 3}))
named('0B76: a byte above 0x7F indexes the table below DS:0D58', *case('0B76', (), put={0xD6DD: 0xF0}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for who in (0, 1, 2, 0xFF):
        for flag in (0, 1, 0x100, 0x101):
            for answer in (0, 1, 0x100):
                for row7 in (0, 1):
                    rows = bytearray(ORACLE.ROWS_SIZE)
                    rows[who * 8 + 7] = row7
                    rows[who * 8 + 6] = 0xFF if flag & 1 else 7
                    cases.append(case('ABD9', (who, flag), put={0xD91: flag & 1}, rows=bytes(rows), script={'0098': [answer]}))
    for busy in (0, 1):
        for lo in (0, 1, 0x100):
            for hi in (0, 1):
                for lock in (0, 1):
                    for hold in (0, 1):
                        for showing in (0, 1):
                            put = {0xD074: busy, 0xD0B9: lock, 0xD0B8: hold, 0xD1CC: showing, 0xD075: 0}
                            word(put, 0xD0AE, lo | (hi << 8))
                            cases.append(case('DB68', (), put=put))
    for v in range(0, 256):
        cases.append(case('0B76', (), put={0xD6DD: v}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, ds, rows, rec, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, ds, rows, rec, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, ds, rows, rec, script in NAMED:
        want = machine(routine, args, ds, rows, rec, script)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['ax'] & 0xFFFF if routine in VALUE else None, 'calls': want['calls'], 'data_changed': changed(ds, want['ds']),
                    'rows_changed': changed(rows, want['rows'][:len(rows)]), 'balanced': want['balanced']})
    return {'task': 'T329', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:ABD9, DB68 and 1998:02DF, 0B76 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["data_changed"]}, the routine gives {new["calls"]} {new["data_changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T329 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
