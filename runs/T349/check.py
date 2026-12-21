#!/usr/bin/env python3
"""T349: the match engine's per-side substitution pass `0AB9:6B2F`: the listing it is run from (with the runtime's bit test), the rule (`model.py`) and the routine's machine code.

    python3 runs/T349/check.py --check       the listing (digests of the routine and of `24BC:0259`, every instruction of `6B2F`), the rule against the machine code on the named calls, on seeded random states and on the
                                             boundary calls (the calls to the stubs, the data segment, the rows, the stack)
    python3 runs/T349/check.py --record      write pass-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't349_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'pass-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6B2F'): ('seg_0AB9_11.asm', 'fc5b08aff3d13377759b52974684b326bebe0fe9a72218a9cda92039194415bb', 170),
    ('24BC', '0259'): ('seg_24BC_01.asm', '57e56f99b324b49d1fad4c9b157110e7b6013c4e623eee45007419e9df894fa3', 13),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_11.asm', '6B2F', 'enter 0xe, 0'),
    ('seg_0AB9_11.asm', '6B33', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_11.asm', '6B37', 'jmp 0x6b3c'),
    ('seg_0AB9_11.asm', '6B39', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6B3C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6B3F', 'cwde'),
    ('seg_0AB9_11.asm', '6B40', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6B42', 'shl di, 1'),
    ('seg_0AB9_11.asm', '6B44', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_11.asm', '6B48', 'call far 1B55:0E7A'),
    ('seg_0AB9_11.asm', '6B4D', 'or al, al'),
    ('seg_0AB9_11.asm', '6B4F', 'jne 0x6b54'),
    ('seg_0AB9_11.asm', '6B51', 'jmp 0x6bd1'),
    ('seg_0AB9_11.asm', '6B54', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6B57', 'cwde'),
    ('seg_0AB9_11.asm', '6B58', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6B5A', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_11.asm', '6B5E', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6B60', 'inc ax'),
    ('seg_0AB9_11.asm', '6B61', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6B64', 'push word ptr [di - 0x3303]'),
    ('seg_0AB9_11.asm', '6B68', 'call far 1B55:4F89'),
    ('seg_0AB9_11.asm', '6B6D', 'mov byte ptr [bp - 5], al'),
    ('seg_0AB9_11.asm', '6B70', 'cmp byte ptr [0xd6e2], 0'),
    ('seg_0AB9_11.asm', '6B75', 'je 0x6bce'),
    ('seg_0AB9_11.asm', '6B77', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_11.asm', '6B7B', 'jne 0x6b95'),
    ('seg_0AB9_11.asm', '6B7D', 'mov ax, word ptr [0xd0ae]'),
    ('seg_0AB9_11.asm', '6B80', 'add ax, word ptr [0xd0b4]'),
    ('seg_0AB9_11.asm', '6B84', 'or ax, ax'),
    ('seg_0AB9_11.asm', '6B86', 'jbe 0x6bce'),
    ('seg_0AB9_11.asm', '6B88', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6B8B', 'push ax'),
    ('seg_0AB9_11.asm', '6B8C', 'call far 1B55:4759'),
    ('seg_0AB9_11.asm', '6B91', 'or ax, ax'),
    ('seg_0AB9_11.asm', '6B93', 'jbe 0x6bce'),
    ('seg_0AB9_11.asm', '6B95', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6B98', 'push ax'),
    ('seg_0AB9_11.asm', '6B99', 'call far 1B55:4759'),
    ('seg_0AB9_11.asm', '6B9E', 'or ax, ax'),
    ('seg_0AB9_11.asm', '6BA0', 'jbe 0x6ba7'),
    ('seg_0AB9_11.asm', '6BA2', 'mov byte ptr [0xd0ba], 1'),
    ('seg_0AB9_11.asm', '6BA7', 'call far 232A:022E'),
    ('seg_0AB9_11.asm', '6BAC', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_11.asm', '6BAF', 'push ax'),
    ('seg_0AB9_11.asm', '6BB0', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6BB3', 'push ax'),
    ('seg_0AB9_11.asm', '6BB4', 'call 0x6a7a'),
    ('seg_0AB9_11.asm', '6BB7', 'cmp byte ptr [0xde8a], 1'),
    ('seg_0AB9_11.asm', '6BBC', 'jne 0x6bc4'),
    ('seg_0AB9_11.asm', '6BBE', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_11.asm', '6BC2', 'je 0x6bc9'),
    ('seg_0AB9_11.asm', '6BC4', 'push 1'),
    ('seg_0AB9_11.asm', '6BC6', 'call 0xd5d6'),
    ('seg_0AB9_11.asm', '6BC9', 'mov byte ptr [0xd0ba], 0'),
    ('seg_0AB9_11.asm', '6BCE', 'jmp 0x6cc3'),
    ('seg_0AB9_11.asm', '6BD1', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6BD4', 'push ax'),
    ('seg_0AB9_11.asm', '6BD5', 'call far 1B55:4759'),
    ('seg_0AB9_11.asm', '6BDA', 'or ax, ax'),
    ('seg_0AB9_11.asm', '6BDC', 'ja 0x6be1'),
    ('seg_0AB9_11.asm', '6BDE', 'jmp 0x6cc3'),
    ('seg_0AB9_11.asm', '6BE1', 'mov word ptr [bp - 4], 0xb'),
    ('seg_0AB9_11.asm', '6BE6', 'jmp 0x6beb'),
    ('seg_0AB9_11.asm', '6BE8', 'dec word ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6BEB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6BEE', 'cwde'),
    ('seg_0AB9_11.asm', '6BEF', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6BF1', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_11.asm', '6BF5', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6BF7', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6BFA', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6BFD', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6C01', 'push ds'),
    ('seg_0AB9_11.asm', '6C02', 'pop es'),
    ('seg_0AB9_11.asm', '6C03', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_11.asm', '6C06', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_11.asm', '6C09', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_11.asm', '6C0E', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_11.asm', '6C12', 'add di, ax'),
    ('seg_0AB9_11.asm', '6C14', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_11.asm', '6C17', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_11.asm', '6C1A', 'push 6'),
    ('seg_0AB9_11.asm', '6C1C', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_11.asm', '6C20', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6C22', 'push ax'),
    ('seg_0AB9_11.asm', '6C23', 'call far 24BC:0259'),
    ('seg_0AB9_11.asm', '6C28', 'or al, al'),
    ('seg_0AB9_11.asm', '6C2A', 'je 0x6c2f'),
    ('seg_0AB9_11.asm', '6C2C', 'jmp 0x6cba'),
    ('seg_0AB9_11.asm', '6C2F', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_11.asm', '6C32', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_0AB9_11.asm', '6C37', 'jg 0x6c3c'),
    ('seg_0AB9_11.asm', '6C39', 'jmp 0x6cba'),
    ('seg_0AB9_11.asm', '6C3C', 'cmp word ptr [0xd0ae], 1'),
    ('seg_0AB9_11.asm', '6C41', 'jbe 0x6cba'),
    ('seg_0AB9_11.asm', '6C43', 'cmp word ptr [bp - 4], 1'),
    ('seg_0AB9_11.asm', '6C47', 'jbe 0x6cba'),
    ('seg_0AB9_11.asm', '6C49', 'cmp word ptr [0xd0ae], 0x23'),
    ('seg_0AB9_11.asm', '6C4E', 'jae 0x6cba'),
    ('seg_0AB9_11.asm', '6C50', 'mov ax, 0x5a'),
    ('seg_0AB9_11.asm', '6C53', 'sub ax, word ptr [0xd0ae]'),
    ('seg_0AB9_11.asm', '6C57', 'xor dx, dx'),
    ('seg_0AB9_11.asm', '6C59', 'mov cx, ax'),
    ('seg_0AB9_11.asm', '6C5B', 'mov bx, dx'),
    ('seg_0AB9_11.asm', '6C5D', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6C60', 'shl ax, 1'),
    ('seg_0AB9_11.asm', '6C62', 'mov dx, ax'),
    ('seg_0AB9_11.asm', '6C64', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6C67', 'cwde'),
    ('seg_0AB9_11.asm', '6C68', 'imul di, ax, 0x28'),
    ('seg_0AB9_11.asm', '6C6B', 'add di, dx'),
    ('seg_0AB9_11.asm', '6C6D', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_0AB9_11.asm', '6C71', 'cdq'),
    ('seg_0AB9_11.asm', '6C72', 'cmp dx, bx'),
    ('seg_0AB9_11.asm', '6C74', 'jl 0x6c7c'),
    ('seg_0AB9_11.asm', '6C76', 'jg 0x6cba'),
    ('seg_0AB9_11.asm', '6C78', 'cmp ax, cx'),
    ('seg_0AB9_11.asm', '6C7A', 'jae 0x6cba'),
    ('seg_0AB9_11.asm', '6C7C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6C7F', 'cwde'),
    ('seg_0AB9_11.asm', '6C80', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6C82', 'shl di, 1'),
    ('seg_0AB9_11.asm', '6C84', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_11.asm', '6C89', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_11.asm', '6C8D', 'add di, ax'),
    ('seg_0AB9_11.asm', '6C8F', 'add di, 0xffc2'),
    ('seg_0AB9_11.asm', '6C93', 'push es'),
    ('seg_0AB9_11.asm', '6C94', 'push di'),
    ('seg_0AB9_11.asm', '6C95', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_11.asm', '6C98', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_11.asm', '6C9C', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6C9E', 'push ax'),
    ('seg_0AB9_11.asm', '6C9F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6CA2', 'push ax'),
    ('seg_0AB9_11.asm', '6CA3', 'push 0'),
    ('seg_0AB9_11.asm', '6CA5', 'call 0xa94b'),
    ('seg_0AB9_11.asm', '6CA8', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6CAB', 'cwde'),
    ('seg_0AB9_11.asm', '6CAC', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6CAE', 'cmp byte ptr [di - 0x2920], 0'),
    ('seg_0AB9_11.asm', '6CB3', 'jne 0x6cba'),
    ('seg_0AB9_11.asm', '6CB5', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_11.asm', '6CBA', 'cmp word ptr [bp - 4], 1'),
    ('seg_0AB9_11.asm', '6CBE', 'je 0x6cc3'),
    ('seg_0AB9_11.asm', '6CC0', 'jmp 0x6be8'),
    ('seg_0AB9_11.asm', '6CC3', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_11.asm', '6CC7', 'je 0x6ccc'),
    ('seg_0AB9_11.asm', '6CC9', 'jmp 0x6b39'),
    ('seg_0AB9_11.asm', '6CCC', 'leave'),
    ('seg_0AB9_11.asm', '6CCD', 'ret'),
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


def machine(name, args, ds, rows15, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, rows15, script)


def compare(name, args, ds, rows15, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the rows, the stack."""
    want = machine(name, args, ds, rows15, script)
    try:
        calls, d2, r2 = model.rule(name, list(args), ds, rows15, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['rows15'] != r2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} rows {want["rows15"] == r2} stack {want["balanced"]}'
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
BYTES = [0, 1, 2, 5, 0x7F, 0x80, 0xFF]


def case(name='6B2F', put=None, rows15=None, script=None):
    ds = base_ds()
    ds[0xD6E2] = 1
    for at, v in (put or {}).items():
        ds[at] = v
    return name, (), bytes(ds), bytes(rows15 or b'').ljust(ORACLE.ROWS15_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def random_case(rng, name=None):
    mode = rng.choice(['mixed', 'deep', 'deep', 'human', 'all'])
    put = {}
    for at in range(0xCCEF, 0xCCEF + 0x19 * 0x30):                     # the records: the word +0xE names a player below 0x400, +7 a byte
        put[at] = rng.randrange(256)
    for k in range(0, 0x30):
        word(put, 0xCCEF + 0x19 * k + 0xE, rng.choice([0, 1, 2, 3, 0x10, 0x100, 0x3FF, rng.randrange(0x400)]) if mode == 'mixed' else rng.randrange(0, 12))
    for s in (0, 1):
        word(put, 0xD6E4 + 2 * s, rng.choice([1, 2, 3, 0x20]))
        put[0xD56 + s] = rng.choice([0, 1, 5, 0x10])
        put[0xD6E0 + s] = rng.choice([0, 1])
    put[0xD6E2] = rng.choice([0, 1, 1, 2]) if mode == 'mixed' else 1
    count = rng.choice([0, 1, 2, 5, 0x22, 0x23, 0x24, 0x100, 0xFFFF, rng.randrange(0x40)]) if mode == 'mixed' else rng.choice([2, 3, 5, 0x20, 0x22])
    word(put, 0xD0AE, count)
    word(put, 0xD0B4, rng.choice([0, 1, 0xFFFF, rng.randrange(0x40)]) if mode != 'human' else rng.choice([0, 1, 5]))
    put[0xD0BA] = rng.choice([0, 7])
    put[0xDE8A] = rng.choice([0, 1, 2])
    for at in range(0xD140, 0xD1A0):
        put[at] = rng.choice([0, 0xFF, 0x30, 0x50, 0x58, 0x59, 0x5A, 0x7F, 0x80, rng.randrange(256)])
    if mode != 'mixed':                                                # the side's words that are compared with the bound
        for at in range(0xD146, 0xD196, 2):
            word(put, at, rng.choice([0, 1, 0x30, 0x37, 0x38, 0x39, 0x57, 0x58, 0x59, 0xFFFF, 0x8000, 0x7FFF, 0x8001]))
    if mode == 'mixed':
        rows15 = bytes(rng.choice([0, 1, 5, 0x20, 0x7F, 0x80, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.ROWS15_SIZE))
    else:                                                              # rows whose status byte (+0xB) and form byte (+8) take the values the tests tell apart
        rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS15_SIZE))
        for p in range(0, 12):
            rows[15 * p + 0xB] = rng.choice([0, 0x10, 0x20, 0x30, 0xFF, 0xDF])
            rows[15 * p + 8] = rng.choice([0, 1, 0x7F, 0x80, 0xFF])
        rows15 = bytes(rows)
    if mode == 'all':                                                  # every test of the loop passes: the loop runs on after each substitution
        for p in range(0, 12):
            rows[15 * p + 0xB], rows[15 * p + 8] = rng.choice([0, 0x10]), rng.choice([1, 5])
        rows15 = bytes(rows)
        for at in range(0xD146, 0xD196, 2):
            word(put, at, rng.choice([0, 1, 5]))
        word(put, 0xD0AE, rng.choice([2, 3, 0x22]))
    nothuman = mode in ('deep', 'all')
    script = {'0E7A': [0 if nothuman else rng.choice(WORDS) for _ in range(2)], '4F89': [rng.choice(WORDS) for _ in range(rng.choice([2, 0]))],
              '4759': [rng.choice(WORDS + [0xFFFF, 0x8000]) if not nothuman else rng.choice([1, 0x100, 5]) for _ in range(rng.choice([0, 3, 6]) if not nothuman else 2)],
              '6A7A': [rng.choice([0, 1, 2, 0x101, 0x100]) for _ in range(rng.choice([1, 2]))]}
    if mode == 'human':
        script['0E7A'] = [1, rng.choice([0, 1])]
        script['4759'] = [rng.choice([0, 1, 0x100, 5]) for _ in range(4)]
    return case('6B2F', put, rows15, script)


NAMED = []          # (claim, routine, args, ds, rows15, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('6B2F: DS:D6E2 zero and both sides human: nothing but the 4F89 asks', *case(put={0xD6E2: 0}, script={'0E7A': [1, 1]}))
named('6B2F: a human side, offers open (DS:D6E2), 4F89 non-zero: the window: 4759, 022E, 6A7A(1, side), then D5D6(1)', *case(script={'0E7A': [1, 1], '4F89': [1, 1], '4759': [1, 1], '6A7A': [0, 0]}))
named('6B2F: a human side with 4F89 zero and the sum DS:D0AE + DS:D0B4 zero: skipped', *case(script={'0E7A': [1, 1], '4F89': [0, 0]}))
named('6B2F: a human side with 4F89 zero, the sum non-zero and 4759 non-zero: the window; DE8A = 1 after it and 4F89 zero: no D5D6', *case(put={0xD0AE: 3}, script={'0E7A': [1, 1], '4F89': [0, 0], '4759': [5] * 4, '6A7A': [1, 1]}))
named('6B2F: a side that is not human with 4759 zero: skipped', *case(script={'0E7A': [0, 0], '4759': [0, 0]}))
named('6B2F: a side that is not human, 4759 non-zero, the second rule: A94B(team, the record\'s byte +7, side, 0) for a tired player at place 11 ... 2', *case(put={0xD0AE: 5, 0xD6E0: 1, 0xD6E1: 1}, rows15=bytes([5] * ORACLE.ROWS15_SIZE) and bytes([0] * 8 + [1] + [0] * 6) * 1000, script={'0E7A': [0, 0], '4759': [1, 1]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(500)]
    for count in (0, 1, 2, 0x21, 0x22, 0x23, 0x24):
        for tired in (0x30, 0x59, 0x5A, 0x7F, 0x80, 0xFF):
            for human in (0, 1):
                put = {0xD0AE: count, 0xD6E0: human, 0xD6E1: human}
                for k in range(0, 24):
                    word(put, 0xD146 + 2 * k, tired | (0 if tired < 0x80 else 0xFF00))
                    word(put, 0xD146 + 0x28 + 2 * k, tired)
                cases.append(case(put=put, rows15=bytes([0] * 8 + [1] + [0] * 6) * 1000, script={'0E7A': [0, 0], '4759': [1, 1]}))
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
    for claim, name, args, ds, rows15, script in NAMED:
        want = machine(name, args, ds, rows15, script)
        out.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'rows_changed': changed(rows15, want['rows15']), 'balanced': want['balanced']})
    return {'task': 'T349', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:6B2F run as machine code from the listing bytes', 'cases': out}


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
    print(f'T349 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
