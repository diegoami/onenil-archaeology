#!/usr/bin/env python3
"""T339: three small routines of the watched engine, `0AB9:9F6E`, `0AB9:8599` and `0AB9:7D86`: the listing they are run from, the rule the finding states (`model.py`) and the routines' own machine code run by
Unicorn (`watch_oracle.py`) with what is another routine's stubbed.

    python3 runs/T339/check.py --check       the listing (digests, every cited instruction, the call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T339/check.py --record      write watch-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings and the data segment's hex (static/1-0-exe), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't339_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('watch_oracle')
MODEL = _load('model')
RECORD = HERE / 'watch-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '9F6E'): ('seg_0AB9_15.asm', '0d23c5f85b45c6b20fd22ea6f705ab7a3dadea46a63057840a0ad519d5f1807d', 35),
    ('0AB9', '8599'): ('seg_0AB9_14.asm', '4a3dd5abc92eed9a4b05d21f5c523ff972089e046afdf125a63657f6e4397e16', 75),
    ('0AB9', '7D86'): ('seg_0AB9_13.asm', '8bcd64816c74c3b3f7f583be20b166a50abd966617f670670a526b4e8450978d', 32),
}
CITED = [   # (file, address, the listing's text): every instruction of 9F6E, 8599 and 7D86
    ('seg_0AB9_15.asm', '9F6E', 'enter 0xa, 0'),
    ('seg_0AB9_15.asm', '9F72', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_15.asm', '9F75', 'shl ax, 3'),
    ('seg_0AB9_15.asm', '9F78', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_15.asm', '9F7C', 'add di, ax'),
    ('seg_0AB9_15.asm', '9F7E', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_15.asm', '9F81', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_15.asm', '9F84', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_15.asm', '9F88', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '9F8A', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_15.asm', '9F8D', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_15.asm', '9F90', 'mov dx, word ptr [bp + 4]'),
    ('seg_0AB9_15.asm', '9F93', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_15.asm', '9F97', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '9F99', 'imul di, ax, 0x16'),
    ('seg_0AB9_15.asm', '9F9C', 'add di, dx'),
    ('seg_0AB9_15.asm', '9F9E', 'mov al, byte ptr [di - 0x6a83]'),
    ('seg_0AB9_15.asm', '9FA2', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '9FA4', 'mov dx, ax'),
    ('seg_0AB9_15.asm', '9FA6', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_15.asm', '9FA9', 'mov al, byte ptr es:[di + 5]'),
    ('seg_0AB9_15.asm', '9FAD', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '9FAF', 'imul di, ax, 0x16'),
    ('seg_0AB9_15.asm', '9FB2', 'add di, dx'),
    ('seg_0AB9_15.asm', '9FB4', 'mov al, byte ptr [di - 0x694f]'),
    ('seg_0AB9_15.asm', '9FB8', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '9FBA', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_15.asm', '9FBD', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_15.asm', '9FC0', 'mul word ptr [bp - 6]'),
    ('seg_0AB9_15.asm', '9FC3', 'shr ax, 5'),
    ('seg_0AB9_15.asm', '9FC6', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_15.asm', '9FC9', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', '9FCC', 'leave'),
    ('seg_0AB9_15.asm', '9FCD', 'ret 4'),
    ('seg_0AB9_14.asm', '8599', 'enter 4, 0'),
    ('seg_0AB9_14.asm', '859D', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_14.asm', '85A0', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '85A3', 'mov byte ptr es:[di + 7], al'),
    ('seg_0AB9_14.asm', '85A7', 'push es'),
    ('seg_0AB9_14.asm', '85A8', 'push di'),
    ('seg_0AB9_14.asm', '85A9', 'push cs'),
    ('seg_0AB9_14.asm', '85AA', 'call 0x1e9f'),
    ('seg_0AB9_14.asm', '85AD', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '85AF', 'shl ax, 1'),
    ('seg_0AB9_14.asm', '85B1', 'push ax'),
    ('seg_0AB9_14.asm', '85B2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '85B5', 'push es'),
    ('seg_0AB9_14.asm', '85B6', 'push di'),
    ('seg_0AB9_14.asm', '85B7', 'push cs'),
    ('seg_0AB9_14.asm', '85B8', 'call 0x1cbb'),
    ('seg_0AB9_14.asm', '85BB', 'cwde'),
    ('seg_0AB9_14.asm', '85BC', 'mov di, ax'),
    ('seg_0AB9_14.asm', '85BE', 'shl di, 1'),
    ('seg_0AB9_14.asm', '85C0', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_14.asm', '85C5', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_14.asm', '85C9', 'add di, ax'),
    ('seg_0AB9_14.asm', '85CB', 'pop ax'),
    ('seg_0AB9_14.asm', '85CC', 'add di, ax'),
    ('seg_0AB9_14.asm', '85CE', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_14.asm', '85D2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '85D5', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_0AB9_14.asm', '85D9', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_14.asm', '85DD', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '85E0', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '85E4', 'add di, ax'),
    ('seg_0AB9_14.asm', '85E6', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_14.asm', '85E9', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '85EB', 'push ax'),
    ('seg_0AB9_14.asm', '85EC', 'call far 1B55:4A37'),
    ('seg_0AB9_14.asm', '85F1', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '85F3', 'push dx'),
    ('seg_0AB9_14.asm', '85F4', 'push ax'),
    ('seg_0AB9_14.asm', '85F5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '85F8', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_14.asm', '85FD', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_14.asm', '8601', 'add di, ax'),
    ('seg_0AB9_14.asm', '8603', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_14.asm', '8606', 'xor dx, dx'),
    ('seg_0AB9_14.asm', '8608', 'push dx'),
    ('seg_0AB9_14.asm', '8609', 'push ax'),
    ('seg_0AB9_14.asm', '860A', 'call far 24BC:04FA'),
    ('seg_0AB9_14.asm', '860F', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '8612', 'mov byte ptr es:[di + 0x12], al'),
    ('seg_0AB9_14.asm', '8616', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_14.asm', '861A', 'shl ax, 3'),
    ('seg_0AB9_14.asm', '861D', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_14.asm', '8621', 'add di, ax'),
    ('seg_0AB9_14.asm', '8623', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_14.asm', '8626', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_14.asm', '8629', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_0AB9_14.asm', '862E', 'jbe 0x863a'),
    ('seg_0AB9_14.asm', '8630', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '8633', 'add byte ptr es:[di + 0x12], 0x20'),
    ('seg_0AB9_14.asm', '8638', 'jmp 0x864c'),
    ('seg_0AB9_14.asm', '863A', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_14.asm', '863D', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_0AB9_14.asm', '8642', 'jbe 0x864c'),
    ('seg_0AB9_14.asm', '8644', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '8647', 'add byte ptr es:[di + 0x12], 0x10'),
    ('seg_0AB9_14.asm', '864C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '864F', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_14.asm', '8653', 'call far 1B55:4F05'),
    ('seg_0AB9_14.asm', '8658', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '865B', 'mov byte ptr es:[di + 0x16], al'),
    ('seg_0AB9_14.asm', '865F', 'leave'),
    ('seg_0AB9_14.asm', '8660', 'retf 6'),
    ('seg_0AB9_13.asm', '7D86', 'enter 4, 0'),
    ('seg_0AB9_13.asm', '7D8A', 'mov al, byte ptr [0xd0ad]'),
    ('seg_0AB9_13.asm', '7D8D', 'cwde'),
    ('seg_0AB9_13.asm', '7D8E', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7D90', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7D94', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7D96', 'add ax, 0xa'),
    ('seg_0AB9_13.asm', '7D99', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_13.asm', '7D9C', 'call 0x1cd6'),
    ('seg_0AB9_13.asm', '7D9F', 'cwde'),
    ('seg_0AB9_13.asm', '7DA0', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7DA2', 'shl di, 1'),
    ('seg_0AB9_13.asm', '7DA4', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_13.asm', '7DA9', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_13.asm', '7DAD', 'add di, ax'),
    ('seg_0AB9_13.asm', '7DAF', 'add di, 0xffc2'),
    ('seg_0AB9_13.asm', '7DB3', 'call 0x1cd6'),
    ('seg_0AB9_13.asm', '7DB6', 'push ax'),
    ('seg_0AB9_13.asm', '7DB7', 'call 0x1cd6'),
    ('seg_0AB9_13.asm', '7DBA', 'push ax'),
    ('seg_0AB9_13.asm', '7DBB', 'push 1'),
    ('seg_0AB9_13.asm', '7DBD', 'call 0x577f'),
    ('seg_0AB9_13.asm', '7DC0', 'push ax'),
    ('seg_0AB9_13.asm', '7DC1', 'push 0'),
    ('seg_0AB9_13.asm', '7DC3', 'push 0x3b'),
    ('seg_0AB9_13.asm', '7DC5', 'call 0xf94'),
    ('seg_0AB9_13.asm', '7DC8', 'call 0x7c3f'),
    ('seg_0AB9_13.asm', '7DCB', 'mov ax, word ptr [0xd0c4]'),
    ('seg_0AB9_13.asm', '7DCE', 'mov word ptr [0xd0c6], ax'),
    ('seg_0AB9_13.asm', '7DD1', 'leave'),
    ('seg_0AB9_13.asm', '7DD2', 'ret'),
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


CALL_SITES = {      # the routine: (the operand's pattern, the sites in the whole listing)
    '9F6E': (r'call 0x(?:ffff)?9f6e\b', [('seg_0AB9_03.asm', '1B60')]),
    '8599': (r'call 0x8599\b', [('seg_0AB9_03.asm', '1971'), ('seg_0AB9_14.asm', '866F')]),
    '7D86': (r'call 0x7d86\b', [('seg_0AB9_21.asm', 'E05B')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems


FUZZ = [(1, 150), (2, 150), (3, 150)]
DATA = ORACLE.data()


def image(state):
    """The data segment as the machine sees it: the committed initial bytes with the state's writes."""
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def rand_p8(rng):
    return bytes([rng.randrange(256), rng.choice([0, 17, 18, 19, 30, 255]), rng.randrange(256), rng.randrange(256), rng.randrange(256), rng.randrange(14), rng.randrange(256), rng.randrange(14)])


def lookup_case(rng):
    state = {'p8': {7: rand_p8(rng)}, 'p15': {7: bytes(15)}}
    return state, rng.choice([0, 1, 5, 21, 40, 300, 65500]), 7


def lookup_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, k, pid) in enumerate(cases if cases is not None else [lookup_case(random.Random(seed * 7919 + i)) for seed, count in FUZZ[:1] for i in range(count)]):
        out = ORACLE.table_lookup(pid, k, state)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            want = model.table_lookup(state, image(state), pid, k)
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if out['ax'] != want:
            problems.append(f'case {n}: the answer is {out["ax"]}, the model says {want}')
    return problems


def scene_case(rng):
    club = rng.choice([5, 9])
    words = [rng.choice([1, 7, 256]) for _ in range(20)]
    squad = bytearray(62)
    other = bytearray(62)
    for i, w in enumerate(words):
        squad[2 * i:2 * i + 2] = w.to_bytes(2, 'little')
        other[2 * i:2 * i + 2] = words[19 - i].to_bytes(2, 'little')
    state = {'p8': {k: rand_p8(rng) for k in (1, 7, 256)}, 'p15': {k: bytes(rng.randrange(256) for _ in range(15)) for k in (1, 7, 256)},
             'clubs': {5: bytes(squad), 9: bytes(other)}, 'scene': bytes(rng.randrange(256) for _ in range(0x30)),
             'ds': {0xD6E2: (5 if club == 9 else 9).to_bytes(2, 'little'), 0xD6E4: club.to_bytes(2, 'little') + (9 if club == 5 else 5).to_bytes(2, 'little')}}
    values = {'slot': [rng.randrange(1, 21)], 'side': [rng.choice([0, 1, 0xFF])], 'rating': [rng.choice([0, 5, 200, 255, 256, 1000, 65535])], 'form': [rng.randrange(256)]}
    return state, rng.randrange(256), values


def scene_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, role, values) in enumerate(cases if cases is not None else [scene_case(random.Random(seed * 104729 + i)) for seed, count in FUZZ[1:2] for i in range(count)]):
        out = ORACLE.scene_fill(role, state, {k: list(v) for k, v in values.items()})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, rec = model.scene_fill(state, image(state), role, {k: list(v) for k, v in values.items()})
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if [e[0] for e in out['events']] != [e[0] for e in events]:
            problems.append(f'case {n}: events {[e[0] for e in out["events"]]} != model {[e[0] for e in events]}')
        if out['scene'] != rec:
            problems.append(f'case {n}: the record is {out["scene"].hex()}, the model says {rec.hex()}')
    return problems


def half_case(rng):
    mem = {0xD0AD: bytes([rng.randrange(2)]), 0xD56: bytes([rng.randrange(40), rng.randrange(40)]), 0xD0C4: bytes([rng.randrange(256), rng.randrange(256)]), 0xD0C6: bytes(2), 0xD09F: bytes(1)}
    values = {'sidenow': [rng.randrange(0, 4) for _ in range(3)], 'place': [rng.randrange(65536)]}
    return {'ds': mem}, values


def half_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, values) in enumerate(cases if cases is not None else [half_case(random.Random(seed * 1299709 + i)) for seed, count in FUZZ[2:3] for i in range(count)]):
        out = ORACLE.half_time(state, {k: list(v) for k, v in values.items()})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, d09f, lo, hi = model.half_time(state, image(state), {k: list(v) for k, v in values.items()})
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if out['events'] != events:
            problems.append(f'case {n}: events {out["events"]} != model {events}')
        if out['ds'][0xD09F] != d09f or out['ds'][0xD0C6] != lo or out['ds'][0xD0C7] != hi:
            problems.append(f'case {n}: DS:D09F, D0C6, D0C7 are {out["ds"][0xD09F]}, {out["ds"][0xD0C6]}, {out["ds"][0xD0C7]}; the model says {d09f}, {lo}, {hi}')
    return problems


def all_problems(model=MODEL):
    return lookup_problems(model) + scene_problems(model) + half_problems(model)


def claim_problems(model=MODEL):
    """Named cases: the table lookup's two tables and the `>> 5`; the scene record's age rule (17, 18, 19), the minimum of the two numbers, the signed side; the half-time call order."""
    problems = []
    base = {'p8': {7: bytes([5, 30, 0, 0, 100, 3, 0, 4])}, 'p15': {7: bytes(15)}}
    for k in (0, 5):
        got = ORACLE.table_lookup(7, k, base)['ax']
        want = model.table_lookup(base, image(base), 7, k)
        if got != want:
            problems.append(f'lookup {k}: machine {got}, model {want}')
    problems += lookup_problems(model, [(base, 0, 7), (base, 5, 7)])
    def scene(age, word0, rating):
        p8 = bytes([5, age, 0, 0, 0, 0, 0, 0])
        squad = bytearray(62)
        squad[0:2] = (7).to_bytes(2, 'little')
        p15 = bytearray(15)
        p15[0:2] = word0.to_bytes(2, 'little')
        state = {'p8': {7: p8}, 'p15': {7: bytes(p15)}, 'clubs': {5: bytes(squad)}, 'scene': bytes(0x30), 'ds': {0xD6E4: (5).to_bytes(2, 'little') * 2}}
        return state, 3, {'slot': [1], 'side': [0], 'rating': [rating], 'form': [9]}
    expect = {17: 0, 18: 0x10, 19: 0x20}
    for age, add in expect.items():
        state, role, values = scene(age, 40, 90)
        out = ORACLE.scene_fill(role, state, {k: list(v) for k, v in values.items()})
        if out['scene'][0x12] != (40 + add) & 0xFF or out['scene'][7] != 3 or out['scene'][0x16] != 9 or out['scene'][0xE:0x10] != (7).to_bytes(2, 'little'):
            problems.append(f'scene age {age}: the record is {out["scene"].hex()}')
    for word0, rating, want in ((40, 90, 40), (90, 40, 40), (300, 400, 300 & 0xFF)):
        state, role, values = scene(30, word0, rating)
        out = ORACLE.scene_fill(role, state, {k: list(v) for k, v in values.items()})
        if out['scene'][0x12] != (want + 0x20) & 0xFF:
            problems.append(f'scene minimum of {word0} and {rating}: +0x12 is {out["scene"][0x12]}')
        problems += scene_problems(model, [(state, role, values)])
    state, values = half_case(random.Random(5))
    problems += half_problems(model, [(state, values)])
    return problems


def build_record():
    stats = {}
    cases = [lookup_case(random.Random(seed * 7919 + i)) for seed, count in FUZZ[:1] for i in range(count)]
    stats['lookup'] = {'cases': len(cases), 'answers': sorted({MODEL.table_lookup(s, image(s), 7, k) for s, k, _ in cases})[:8]}
    cases = [scene_case(random.Random(seed * 104729 + i)) for seed, count in FUZZ[1:2] for i in range(count)]
    stats['scene'] = {'cases': len(cases)}
    stats['half'] = {'cases': FUZZ[2][1]}
    return {'schema': 'watch-small/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], **stats,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T339 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T339 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, {sum(rec[k]["cases"] for k in ("lookup", "scene", "half"))} random cases against the machine code, the named claims, the record')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
