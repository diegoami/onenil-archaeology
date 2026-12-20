#!/usr/bin/env python3
"""T373: the match engine's match-phase set-up and turn loop `0AB9:8434`: the listing it is run from (with the runtime's fill and block move), the rule (`model.py`) and the routine's machine code.

    python3 runs/T373/check.py --check       the listing (digests of the routine, `24BC:0222` and `26C9:0A12`, every instruction of `8434`), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the calls to the stubs, the data segment, the first map, the table, the stack)
    python3 runs/T373/check.py --record      write turns-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't373_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'turns-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '8434'): ('seg_0AB9_14.asm', '5e15493b2d96887f14e6b102bbf8866620823bf3782f9f3e38bd1bb95d476351', 151),
    ('24BC', '0222'): ('seg_24BC_01.asm', '96abfad49cd3c2385167b08625ba8989f0a7b7e52afc05caf7a48f8991b88041', 16),
    ('26C9', '0A12'): ('seg_26C9_02.asm', 'f9169e2b5cd5030a089fabfda3b6bef5d17f77b231d807f2b6cc37249ee99d65', 10),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_14.asm', '8434', 'enter 0x26, 0'),
    ('seg_0AB9_14.asm', '8438', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_14.asm', '843C', 'mov word ptr [bp - 0x26], di'),
    ('seg_0AB9_14.asm', '843F', 'mov word ptr [bp - 0x24], es'),
    ('seg_0AB9_14.asm', '8442', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_14.asm', '8446', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8448', 'mov word ptr [bp - 0x22], ax'),
    ('seg_0AB9_14.asm', '844B', 'cmp byte ptr es:[di + 2], 0x1e'),
    ('seg_0AB9_14.asm', '8450', 'jae 0x8456'),
    ('seg_0AB9_14.asm', '8452', 'inc byte ptr es:[di + 2]'),
    ('seg_0AB9_14.asm', '8456', 'les di, ptr [bp - 0x26]'),
    ('seg_0AB9_14.asm', '8459', 'cmp byte ptr es:[di + 2], 2'),
    ('seg_0AB9_14.asm', '845E', 'jae 0x8465'),
    ('seg_0AB9_14.asm', '8460', 'mov byte ptr es:[di + 2], 2'),
    ('seg_0AB9_14.asm', '8465', 'push 0'),
    ('seg_0AB9_14.asm', '8467', 'call 0x1c7e'),
    ('seg_0AB9_14.asm', '846A', 'push 0x3d'),
    ('seg_0AB9_14.asm', '846C', 'call 0x1e14'),
    ('seg_0AB9_14.asm', '846F', 'cmp byte ptr [0xd1cb], 0'),
    ('seg_0AB9_14.asm', '8474', 'je 0x8480'),
    ('seg_0AB9_14.asm', '8476', 'mov di, 0x8422'),
    ('seg_0AB9_14.asm', '8479', 'push cs'),
    ('seg_0AB9_14.asm', '847A', 'push di'),
    ('seg_0AB9_14.asm', '847B', 'call far 24BC:0702'),
    ('seg_0AB9_14.asm', '8480', 'mov byte ptr [0xd074], 0'),
    ('seg_0AB9_14.asm', '8485', 'lea di, [bp - 0x1a]'),
    ('seg_0AB9_14.asm', '8488', 'push ss'),
    ('seg_0AB9_14.asm', '8489', 'push di'),
    ('seg_0AB9_14.asm', '848A', 'push 0x18'),
    ('seg_0AB9_14.asm', '848C', 'push 0'),
    ('seg_0AB9_14.asm', '848E', 'call far 24BC:0222'),
    ('seg_0AB9_14.asm', '8493', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '8495', 'mov word ptr [0xd0c4], ax'),
    ('seg_0AB9_14.asm', '8498', 'mov byte ptr [bp - 0x1f], 0'),
    ('seg_0AB9_14.asm', '849C', 'jmp 0x84a1'),
    ('seg_0AB9_14.asm', '849E', 'inc byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '84A1', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '84A4', 'cwde'),
    ('seg_0AB9_14.asm', '84A5', 'mov di, ax'),
    ('seg_0AB9_14.asm', '84A7', 'mov byte ptr [bp + di - 0x1e], 1'),
    ('seg_0AB9_14.asm', '84AB', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '84AE', 'cwde'),
    ('seg_0AB9_14.asm', '84AF', 'mov di, ax'),
    ('seg_0AB9_14.asm', '84B1', 'mov byte ptr [bp + di - 0x1c], 5'),
    ('seg_0AB9_14.asm', '84B5', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '84B8', 'cwde'),
    ('seg_0AB9_14.asm', '84B9', 'mov di, ax'),
    ('seg_0AB9_14.asm', '84BB', 'shl di, 1'),
    ('seg_0AB9_14.asm', '84BD', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_14.asm', '84C1', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '84C6', 'or al, al'),
    ('seg_0AB9_14.asm', '84C8', 'je 0x84d0'),
    ('seg_0AB9_14.asm', '84CA', 'push bp'),
    ('seg_0AB9_14.asm', '84CB', 'call 0x7ef0'),
    ('seg_0AB9_14.asm', '84CE', 'jmp 0x84d4'),
    ('seg_0AB9_14.asm', '84D0', 'push bp'),
    ('seg_0AB9_14.asm', '84D1', 'call 0x8256'),
    ('seg_0AB9_14.asm', '84D4', 'cmp byte ptr [bp - 0x1f], 1'),
    ('seg_0AB9_14.asm', '84D8', 'jne 0x849e'),
    ('seg_0AB9_14.asm', '84DA', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_14.asm', '84DF', 'mov al, byte ptr [0xd0ad]'),
    ('seg_0AB9_14.asm', '84E2', 'mov byte ptr [bp - 0x1f], al'),
    ('seg_0AB9_14.asm', '84E5', 'call 0xda41'),
    ('seg_0AB9_14.asm', '84E8', 'les di, ptr [0xd092]'),
    ('seg_0AB9_14.asm', '84EC', 'push es'),
    ('seg_0AB9_14.asm', '84ED', 'push di'),
    ('seg_0AB9_14.asm', '84EE', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_14.asm', '84F2', 'push es'),
    ('seg_0AB9_14.asm', '84F3', 'push di'),
    ('seg_0AB9_14.asm', '84F4', 'push 0xfa0'),
    ('seg_0AB9_14.asm', '84F7', 'call far 26C9:0A12'),
    ('seg_0AB9_14.asm', '84FC', 'mov al, byte ptr [0xd0c4]'),
    ('seg_0AB9_14.asm', '84FF', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8501', 'mov cx, ax'),
    ('seg_0AB9_14.asm', '8503', 'mov al, byte ptr [bp - 0x1b]'),
    ('seg_0AB9_14.asm', '8506', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8508', 'mov dx, ax'),
    ('seg_0AB9_14.asm', '850A', 'mov al, byte ptr [0xd0c5]'),
    ('seg_0AB9_14.asm', '850D', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '850F', 'add ax, dx'),
    ('seg_0AB9_14.asm', '8511', 'cmp ax, cx'),
    ('seg_0AB9_14.asm', '8513', 'jl 0x8587'),
    ('seg_0AB9_14.asm', '8515', 'mov al, byte ptr [0xd0c5]'),
    ('seg_0AB9_14.asm', '8518', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '851A', 'mov cx, ax'),
    ('seg_0AB9_14.asm', '851C', 'mov al, byte ptr [bp - 0x1c]'),
    ('seg_0AB9_14.asm', '851F', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8521', 'mov dx, ax'),
    ('seg_0AB9_14.asm', '8523', 'mov al, byte ptr [0xd0c4]'),
    ('seg_0AB9_14.asm', '8526', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8528', 'add ax, dx'),
    ('seg_0AB9_14.asm', '852A', 'cmp ax, cx'),
    ('seg_0AB9_14.asm', '852C', 'jl 0x8587'),
    ('seg_0AB9_14.asm', '852E', 'push bp'),
    ('seg_0AB9_14.asm', '852F', 'call 0x8354'),
    ('seg_0AB9_14.asm', '8532', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '8535', 'cwde'),
    ('seg_0AB9_14.asm', '8536', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8538', 'cmp byte ptr [bp + di - 0x1c], 0'),
    ('seg_0AB9_14.asm', '853C', 'jbe 0x8547'),
    ('seg_0AB9_14.asm', '853E', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '8541', 'cwde'),
    ('seg_0AB9_14.asm', '8542', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8544', 'dec byte ptr [bp + di - 0x1c]'),
    ('seg_0AB9_14.asm', '8547', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '854A', 'cmp al, byte ptr [0xd0ad]'),
    ('seg_0AB9_14.asm', '854E', 'jne 0x856c'),
    ('seg_0AB9_14.asm', '8550', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '8553', 'cwde'),
    ('seg_0AB9_14.asm', '8554', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8556', 'cmp byte ptr [bp + di - 0x1c], 0'),
    ('seg_0AB9_14.asm', '855A', 'jne 0x856c'),
    ('seg_0AB9_14.asm', '855C', 'cmp byte ptr [bp - 0x1f], 0'),
    ('seg_0AB9_14.asm', '8560', 'mov al, 0'),
    ('seg_0AB9_14.asm', '8562', 'jne 0x8565'),
    ('seg_0AB9_14.asm', '8564', 'inc ax'),
    ('seg_0AB9_14.asm', '8565', 'cwde'),
    ('seg_0AB9_14.asm', '8566', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8568', 'mov byte ptr [bp + di - 0x1c], 1'),
    ('seg_0AB9_14.asm', '856C', 'mov al, byte ptr [bp - 0x1f]'),
    ('seg_0AB9_14.asm', '856F', 'cmp al, byte ptr [0xd0ad]'),
    ('seg_0AB9_14.asm', '8573', 'je 0x8578'),
    ('seg_0AB9_14.asm', '8575', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8578', 'cmp byte ptr [bp - 0x1f], 0'),
    ('seg_0AB9_14.asm', '857C', 'mov al, 0'),
    ('seg_0AB9_14.asm', '857E', 'jne 0x8581'),
    ('seg_0AB9_14.asm', '8580', 'inc ax'),
    ('seg_0AB9_14.asm', '8581', 'mov byte ptr [bp - 0x1f], al'),
    ('seg_0AB9_14.asm', '8584', 'jmp 0x84fc'),
    ('seg_0AB9_14.asm', '8587', 'mov al, byte ptr [bp - 0x22]'),
    ('seg_0AB9_14.asm', '858A', 'les di, ptr [bp - 0x26]'),
    ('seg_0AB9_14.asm', '858D', 'mov byte ptr es:[di + 2], al'),
    ('seg_0AB9_14.asm', '8591', 'mov al, byte ptr [0xd075]'),
    ('seg_0AB9_14.asm', '8594', 'mov byte ptr [0xd074], al'),
    ('seg_0AB9_14.asm', '8597', 'leave'),
    ('seg_0AB9_14.asm', '8598', 'ret'),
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


def machine(name, args, ds, map_a, map_b, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, map_a, map_b, table2, script)


def compare(name, args, ds, map_a, map_b, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the drawn map, the second map, the table, the stack."""
    want = machine(name, args, ds, map_a, map_b, table2, script)
    try:
        calls, d2, a2, t2 = model.rule(name, list(args), ds, map_a, map_b, table2, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['map_a'] != a2 or want['map_b'] != map_b or want['table2'] != t2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} map {want["map_a"] == a2} table {want["table2"] == t2} stack {want["balanced"]}'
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

WORDS = [0, 1, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F]          # answers with a stale high byte
ENDS = [0x00FF, 0x01FF, 0x0AFF, 0x8000, 0x7FFF]                  # a counter answer that ends the loop: DS:D0C4 above the sum of the other counter and the turns


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def case(put=None, table2=None, map_b=None, script=None):
    ds = base_ds()
    ds[0xD0AD] = 0
    for at, v in (put or {}).items():
        ds[at] = v
    return '8434', (), bytes(ds), bytes(ORACLE.MAP_SIZE), bytes(map_b or b'').ljust(ORACLE.MAP_SIZE, b'\0'), bytes(table2 or b'').ljust(ORACLE.TABLE2_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    put = {0xD0AD: rng.choice([0, 1]), 0xD1CB: rng.choice([0, 1, 0xFF]), 0xD075: rng.choice([0, 1, 0xFF]), 0xD074: rng.choice([0, 1])}
    word(put, 0xD6E4, rng.randrange(0x10000))
    word(put, 0xD6E6, rng.randrange(0x10000))
    put[0xD0C4], put[0xD0C5] = rng.choice([0, 1, 5, 0xFF]), rng.choice([0, 1, 5, 0xFF])
    table2 = bytes([0, 0, rng.choice([0, 1, 2, 0x1D, 0x1E, 0x1F, 0xFF, rng.randrange(256)])])
    map_b = rng.randbytes(ORACLE.MAP_SIZE)
    rounds = rng.choice([1, 2, 4, 8])
    answers = [rng.choice([0, 0x0101, 0x0302, 0x0203, 0x0A0A, 0x0500, 0x0005, rng.randrange(0x10000)]) for _ in range(rounds - 1)] + [rng.choice(ENDS)]
    script = {'8354': answers, '0E7A': [rng.choice(WORDS) for _ in range(2)]}
    return case(put, table2, map_b, script)


NAMED = []          # (claim, routine, args, ds, map_a, map_b, table2, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('8434: the table byte +2 is raised by 1 (up to 0x1E), made at least 2, restored at the end; 1C7E(0), 1E14(0x3D); the counters cleared; the two sides are given to 8256 (not human) or 7EF0 (human); DA41; the map copy; the loop of 8354 until a counter decides', *case(table2=bytes([0, 0, 5]), script={'8354': [0x0000, 0x00FF]}))
named('8434: the table byte at 0x1E is not raised; below 2 it is made 2 (and restored)', *case(table2=bytes([0, 0, 0x1E]), script={'8354': [0x00FF]}))
named('8434: the table byte 0 becomes 1 then 2 during the routine', *case(table2=bytes([0, 0, 0]), script={'8354': [0x00FF]}))
named('8434: DS:D1CB set: the message 0702(cs:8422)', *case({0xD1CB: 1}, script={'8354': [0x00FF]}))
named('8434: human sides (0E7A non-zero): 7EF0 instead of 8256', *case(script={'0E7A': [1, 0], '8354': [0x00FF]}))
named('8434: the first turn on side 1; the turn counts run down: the side that began gets 1 turn when at 0', *case({0xD0AD: 1}, script={'8354': [0x0000] * 12 + [0x00FF]}))
named('8434: DS:D074 is set from DS:D075 at the end; the maps: the first gets the first 0xFA0 bytes of the second', *case({0xD075: 7, 0xD074: 1}, map_b=bytes(range(256)) * 20, script={'8354': [0x00FF]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for first in (0, 1):
        for rounds in range(1, 25):
            for c4, c5 in ((0, 0), (1, 0), (0, 1), (5, 5), (6, 0), (0, 6)):
                cases.append(case({0xD0AD: first}, table2=bytes([0, 0, 3]), script={'8354': [c4 | c5 << 8] * (rounds - 1) + [0x00FF]}))
    for _ in range(300):                                           # the turns run down against the small counters
        first = rng.choice([0, 1])
        rounds = rng.randrange(1, 17)
        answers = [rng.randrange(0, 9) | rng.randrange(0, 9) << 8 for _ in range(rounds - 1)] + [0x00FF]
        cases.append(case({0xD0AD: first, 0xD0C4: rng.choice([0, 3]), 0xD0C5: rng.choice([0, 3])}, table2=bytes([0, 0, 3]), script={'8354': answers}))
    for c in range(0, 16):                                         # the two exit tests against the counters and the turns (5 each)
        for first in (0, 1):
            cases.append(case({0xD0AD: first}, script={'8354': [c, c << 8, 0x00FF]}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, *c in (NAMED if named_ is None else named_):
        p = compare(*c, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, name, args, ds, map_a, map_b, table2, script in NAMED:
        want = machine(name, args, ds, map_a, map_b, table2, script)
        out.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'map_changed': changed(map_a, want['map_a']),
                    'table_changed': changed(table2, want['table2']), 'balanced': want['balanced']})
    return {'task': 'T373', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:8434 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T373 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
