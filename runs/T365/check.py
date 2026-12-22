#!/usr/bin/env python3
"""T365: two routines of the match engine's side change, `0AB9:4EAA` and `53D7`: the listing they are run from (with the runtime's byte clamp), the rules (`model.py`) and the routines' machine code.

    python3 runs/T365/check.py --check       the listing (digests of the two and of `24BC:0402`, every instruction of the two), the rules against the machine code on the named calls, on seeded random states and on the
                                             boundary calls (the calls to the stubs, the data segment, the record, the stack)
    python3 runs/T365/check.py --record      write side-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't365_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'side-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '4EAA'): ('seg_0AB9_08.asm', '2bc1063a4af580092b56693d38bf415d5aa152fdf998323d04b4b0ef44e12b7a', 115),
    ('0AB9', '53D7'): ('seg_0AB9_09.asm', '7b2bee2347572651368a5769a65ef891d1c921a02e04505f91de11e616397d10', 124),
    ('24BC', '0402'): ('seg_24BC_01.asm', '916c6dbc107d804303f51203ab7adc323f602fadbc108b192ba9b77c51d76497', 19),
}
CITED = [   # (file, address, the listing's text): every instruction of the two routines
    ('seg_0AB9_08.asm', '4EAA', 'push bp'),
    ('seg_0AB9_08.asm', '4EAB', 'mov bp, sp'),
    ('seg_0AB9_08.asm', '4EAD', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_08.asm', '4EB2', 'je 0x4eba'),
    ('seg_0AB9_08.asm', '4EB4', 'call 0x4e5c'),
    ('seg_0AB9_08.asm', '4EB7', 'jmp 0x4f91'),
    ('seg_0AB9_08.asm', '4EBA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4EBD', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_08.asm', '4EC1', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4EC5', 'je 0x4f09'),
    ('seg_0AB9_08.asm', '4EC7', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4ECA', 'or al, al'),
    ('seg_0AB9_08.asm', '4ECC', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4ECE', 'jne 0x4ed1'),
    ('seg_0AB9_08.asm', '4ED0', 'inc ax'),
    ('seg_0AB9_08.asm', '4ED1', 'cwde'),
    ('seg_0AB9_08.asm', '4ED2', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4ED4', 'mov al, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_08.asm', '4ED8', 'push ax'),
    ('seg_0AB9_08.asm', '4ED9', 'call 0x1cd6'),
    ('seg_0AB9_08.asm', '4EDC', 'cwde'),
    ('seg_0AB9_08.asm', '4EDD', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4EDF', 'mov al, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_08.asm', '4EE3', 'pop dx'),
    ('seg_0AB9_08.asm', '4EE4', 'cmp al, dl'),
    ('seg_0AB9_08.asm', '4EE6', 'jb 0x4efd'),
    ('seg_0AB9_08.asm', '4EE8', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_08.asm', '4EEB', 'xor ah, ah'),
    ('seg_0AB9_08.asm', '4EED', 'imul di, ax, 0x19'),
    ('seg_0AB9_08.asm', '4EF0', 'mov ax, word ptr [di - 0x3311]'),
    ('seg_0AB9_08.asm', '4EF4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4EF7', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_08.asm', '4EFB', 'jmp 0x4f06'),
    ('seg_0AB9_08.asm', '4EFD', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F00', 'push es'),
    ('seg_0AB9_08.asm', '4F01', 'push di'),
    ('seg_0AB9_08.asm', '4F02', 'push cs'),
    ('seg_0AB9_08.asm', '4F03', 'call 0x32da'),
    ('seg_0AB9_08.asm', '4F06', 'jmp 0x4f91'),
    ('seg_0AB9_08.asm', '4F09', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F0C', 'push es'),
    ('seg_0AB9_08.asm', '4F0D', 'push di'),
    ('seg_0AB9_08.asm', '4F0E', 'push cs'),
    ('seg_0AB9_08.asm', '4F0F', 'call 0x1f99'),
    ('seg_0AB9_08.asm', '4F12', 'or al, al'),
    ('seg_0AB9_08.asm', '4F14', 'jne 0x4f21'),
    ('seg_0AB9_08.asm', '4F16', 'push 0x10'),
    ('seg_0AB9_08.asm', '4F18', 'call far 24BC:0D1C'),
    ('seg_0AB9_08.asm', '4F1D', 'or al, al'),
    ('seg_0AB9_08.asm', '4F1F', 'je 0x4f91'),
    ('seg_0AB9_08.asm', '4F21', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F24', 'push es'),
    ('seg_0AB9_08.asm', '4F25', 'push di'),
    ('seg_0AB9_08.asm', '4F26', 'push cs'),
    ('seg_0AB9_08.asm', '4F27', 'call 0x1ecc'),
    ('seg_0AB9_08.asm', '4F2A', 'cwde'),
    ('seg_0AB9_08.asm', '4F2B', 'mov si, ax'),
    ('seg_0AB9_08.asm', '4F2D', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '4F2F', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '4F31', 'add ax, si'),
    ('seg_0AB9_08.asm', '4F33', 'mov dx, ax'),
    ('seg_0AB9_08.asm', '4F35', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F38', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_08.asm', '4F3C', 'cwde'),
    ('seg_0AB9_08.asm', '4F3D', 'cmp ax, dx'),
    ('seg_0AB9_08.asm', '4F3F', 'je 0x4f59'),
    ('seg_0AB9_08.asm', '4F41', 'push es'),
    ('seg_0AB9_08.asm', '4F42', 'push di'),
    ('seg_0AB9_08.asm', '4F43', 'push cs'),
    ('seg_0AB9_08.asm', '4F44', 'call 0x1ecc'),
    ('seg_0AB9_08.asm', '4F47', 'cwde'),
    ('seg_0AB9_08.asm', '4F48', 'mov si, ax'),
    ('seg_0AB9_08.asm', '4F4A', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '4F4C', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '4F4E', 'add ax, si'),
    ('seg_0AB9_08.asm', '4F50', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F53', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_08.asm', '4F57', 'jmp 0x4f91'),
    ('seg_0AB9_08.asm', '4F59', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F5C', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_08.asm', '4F60', 'cwde'),
    ('seg_0AB9_08.asm', '4F61', 'cdq'),
    ('seg_0AB9_08.asm', '4F62', 'xor ax, dx'),
    ('seg_0AB9_08.asm', '4F64', 'sub ax, dx'),
    ('seg_0AB9_08.asm', '4F66', 'cmp ax, 6'),
    ('seg_0AB9_08.asm', '4F69', 'je 0x4f8e'),
    ('seg_0AB9_08.asm', '4F6B', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_0AB9_08.asm', '4F70', 'mov al, 0'),
    ('seg_0AB9_08.asm', '4F72', 'jge 0x4f75'),
    ('seg_0AB9_08.asm', '4F74', 'inc ax'),
    ('seg_0AB9_08.asm', '4F75', 'cwde'),
    ('seg_0AB9_08.asm', '4F76', 'mov di, ax'),
    ('seg_0AB9_08.asm', '4F78', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_08.asm', '4F7C', 'cwde'),
    ('seg_0AB9_08.asm', '4F7D', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '4F7F', 'mov si, ax'),
    ('seg_0AB9_08.asm', '4F81', 'shl ax, 1'),
    ('seg_0AB9_08.asm', '4F83', 'add ax, si'),
    ('seg_0AB9_08.asm', '4F85', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_08.asm', '4F88', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_08.asm', '4F8C', 'jmp 0x4f91'),
    ('seg_0AB9_08.asm', '4F8E', 'call 0x4e5c'),
    ('seg_0AB9_08.asm', '4F91', 'leave'),
    ('seg_0AB9_08.asm', '4F92', 'retf 4'),
    ('seg_0AB9_09.asm', '53D7', 'enter 8, 0'),
    ('seg_0AB9_09.asm', '53DB', 'mov di, 0xcf47'),
    ('seg_0AB9_09.asm', '53DE', 'push ds'),
    ('seg_0AB9_09.asm', '53DF', 'push di'),
    ('seg_0AB9_09.asm', '53E0', 'push -0x26'),
    ('seg_0AB9_09.asm', '53E2', 'push 0x26'),
    ('seg_0AB9_09.asm', '53E4', 'call far 24BC:0402'),
    ('seg_0AB9_09.asm', '53E9', 'mov di, 0xcf46'),
    ('seg_0AB9_09.asm', '53EC', 'push ds'),
    ('seg_0AB9_09.asm', '53ED', 'push di'),
    ('seg_0AB9_09.asm', '53EE', 'push -1'),
    ('seg_0AB9_09.asm', '53F0', 'push 1'),
    ('seg_0AB9_09.asm', '53F2', 'call far 24BC:0402'),
    ('seg_0AB9_09.asm', '53F7', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '53FC', 'je 0x540d'),
    ('seg_0AB9_09.asm', '53FE', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '5401', 'or al, al'),
    ('seg_0AB9_09.asm', '5403', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5405', 'jne 0x5408'),
    ('seg_0AB9_09.asm', '5407', 'inc ax'),
    ('seg_0AB9_09.asm', '5408', 'mov byte ptr [bp - 4], al'),
    ('seg_0AB9_09.asm', '540B', 'jmp 0x5413'),
    ('seg_0AB9_09.asm', '540D', 'call 0x1cd6'),
    ('seg_0AB9_09.asm', '5410', 'mov byte ptr [bp - 4], al'),
    ('seg_0AB9_09.asm', '5413', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '5418', 'je 0x5420'),
    ('seg_0AB9_09.asm', '541A', 'mov byte ptr [bp - 3], 0x27'),
    ('seg_0AB9_09.asm', '541E', 'jmp 0x5424'),
    ('seg_0AB9_09.asm', '5420', 'mov byte ptr [bp - 3], 0x26'),
    ('seg_0AB9_09.asm', '5424', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '5427', 'cwde'),
    ('seg_0AB9_09.asm', '5428', 'mov di, ax'),
    ('seg_0AB9_09.asm', '542A', 'inc byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_09.asm', '542E', 'mov di, 0xdd58'),
    ('seg_0AB9_09.asm', '5431', 'push ds'),
    ('seg_0AB9_09.asm', '5432', 'push di'),
    ('seg_0AB9_09.asm', '5433', 'call far 1998:02DF'),
    ('seg_0AB9_09.asm', '5438', 'cmp byte ptr [bp - 4], 0'),
    ('seg_0AB9_09.asm', '543C', 'mov al, 0'),
    ('seg_0AB9_09.asm', '543E', 'jne 0x5441'),
    ('seg_0AB9_09.asm', '5440', 'inc ax'),
    ('seg_0AB9_09.asm', '5441', 'cwde'),
    ('seg_0AB9_09.asm', '5442', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5444', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_09.asm', '5448', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '544A', 'inc ax'),
    ('seg_0AB9_09.asm', '544B', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '544E', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '5452', 'push ds'),
    ('seg_0AB9_09.asm', '5453', 'pop es'),
    ('seg_0AB9_09.asm', '5454', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_09.asm', '5457', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_09.asm', '545A', 'call far 24BC:0D3F'),
    ('seg_0AB9_09.asm', '545F', 'or al, al'),
    ('seg_0AB9_09.asm', '5461', 'je 0x5470'),
    ('seg_0AB9_09.asm', '5463', 'push 0x24'),
    ('seg_0AB9_09.asm', '5465', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5468', 'push es'),
    ('seg_0AB9_09.asm', '5469', 'push di'),
    ('seg_0AB9_09.asm', '546A', 'push cs'),
    ('seg_0AB9_09.asm', '546B', 'call 0x1e28'),
    ('seg_0AB9_09.asm', '546E', 'jmp 0x547b'),
    ('seg_0AB9_09.asm', '5470', 'push 0x25'),
    ('seg_0AB9_09.asm', '5472', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5475', 'push es'),
    ('seg_0AB9_09.asm', '5476', 'push di'),
    ('seg_0AB9_09.asm', '5477', 'push cs'),
    ('seg_0AB9_09.asm', '5478', 'call 0x1e28'),
    ('seg_0AB9_09.asm', '547B', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '5480', 'je 0x548b'),
    ('seg_0AB9_09.asm', '5482', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_09.asm', '5485', 'push ax'),
    ('seg_0AB9_09.asm', '5486', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '5489', 'jmp 0x54db'),
    ('seg_0AB9_09.asm', '548B', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_09.asm', '5490', 'je 0x5499'),
    ('seg_0AB9_09.asm', '5492', 'call 0x6d83'),
    ('seg_0AB9_09.asm', '5495', 'or al, al'),
    ('seg_0AB9_09.asm', '5497', 'je 0x54bb'),
    ('seg_0AB9_09.asm', '5499', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '549C', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '549E', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '54A1', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '54A5', 'push ds'),
    ('seg_0AB9_09.asm', '54A6', 'push di'),
    ('seg_0AB9_09.asm', '54A7', 'push cs'),
    ('seg_0AB9_09.asm', '54A8', 'call 0x1cbb'),
    ('seg_0AB9_09.asm', '54AB', 'push ax'),
    ('seg_0AB9_09.asm', '54AC', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_09.asm', '54AF', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '54B1', 'push ax'),
    ('seg_0AB9_09.asm', '54B2', 'push word ptr [0xd0b2]'),
    ('seg_0AB9_09.asm', '54B6', 'call 0x5083'),
    ('seg_0AB9_09.asm', '54B9', 'jmp 0x54db'),
    ('seg_0AB9_09.asm', '54BB', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_09.asm', '54BE', 'push ax'),
    ('seg_0AB9_09.asm', '54BF', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '54C2', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_09.asm', '54C5', 'cwde'),
    ('seg_0AB9_09.asm', '54C6', 'mov di, ax'),
    ('seg_0AB9_09.asm', '54C8', 'dec byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_09.asm', '54CC', 'call 0x6dc0'),
    ('seg_0AB9_09.asm', '54CF', 'mov di, 0xdd58'),
    ('seg_0AB9_09.asm', '54D2', 'push ds'),
    ('seg_0AB9_09.asm', '54D3', 'push di'),
    ('seg_0AB9_09.asm', '54D4', 'call far 1998:02DF'),
    ('seg_0AB9_09.asm', '54D9', 'jmp 0x54de'),
    ('seg_0AB9_09.asm', '54DB', 'call 0x52b6'),
    ('seg_0AB9_09.asm', '54DE', 'leave'),
    ('seg_0AB9_09.asm', '54DF', 'ret 2'),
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


def machine(name, args, ds, rec, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, rec, script)


def compare(name, args, ds, rec, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the record, the stack."""
    want = machine(name, args, ds, rec, script)
    try:
        calls, d2, r2 = model.rule(name, list(args), ds, rec, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['rec'] != r2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} record {want["rec"] == r2} stack {want["balanced"]}'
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

WORDS = [0, 1, 2, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F, 0xFFFF]          # answers with a stale high byte
SIGNED_BYTES = [0, 1, 2, 3, 0x7F, 0x80, 0xFF, 0xFE, 0x101, 0x1FF, 0xFF80, 0x25, 0x26, 0x27]


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def case(name, put=None, rec=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, (), bytes(ds), bytes(rec or b'').ljust(ORACLE.REC_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    put = {}
    for at in range(0xD0C4 - 0x80, 0xD0C4 + 0x80):
        put[at] = rng.choice([0, 1, 2, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    for at in range(0xA2B8, 0xA3B8):
        put[at] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFB, 0xFF, rng.randrange(256)])
    for at in range(0xCCEF, 0xCCEF + 0x19 * 4):
        put[at] = rng.randrange(256)
    put[0xD1CA] = rng.choice([0, 0, 1])
    put[0xD09F] = rng.choice([0, 1, 2, 3])
    put[0xD56], put[0xD57] = rng.choice([0, 1, 2]), rng.choice([0, 1, 2])
    put[0xD0B9] = rng.choice([0, 0, 1])
    put[0xD0A1] = rng.choice([0, 1])
    word(put, 0xD0B2, rng.choice(WORDS))
    put[0xCF47], put[0xCF46] = rng.choice([0, 1, 0x25, 0x26, 0x27, 0x7F, 0x80, 0xD9, 0xDA, 0xDB, 0xFF]), rng.choice([0, 1, 2, 0x7F, 0x80, 0xFE, 0xFF])
    rec = bytearray(rng.randrange(256) for _ in range(ORACLE.REC_SIZE))
    rec[7] = rng.choice([put[0xD09F], put[0xD09F], (put[0xD09F] + 1) & 0xFF])
    rec[8] = rng.choice([0, 1, 5, 6, 7, 0x7F, 0x80, 0xFA, 0xFA, 0xF9, 0xFF, rng.randrange(256)])
    rec[9] = rng.choice([0, 5, 10, 0xFB, 0xF6, 0x7F, 0x80, rng.randrange(256)])
    script = {'1CD6': [rng.choice(SIGNED_BYTES) for _ in range(2)], '1F99': [rng.choice(WORDS)], '0D1C': [rng.choice(WORDS)], '1ECC': [rng.choice(SIGNED_BYTES) for _ in range(2)],
              '0D3F': [rng.choice(SIGNED_BYTES)], '6D83': [rng.choice(WORDS)], '1CBB': [rng.choice(WORDS)]}
    if name == '4EAA' and rng.random() < 0.3:                          # the second answer of 1ECC makes the first byte's 5 x step equal (the `4F59` branch)
        step = rng.choice([0, 1, 2, -1, -2, 3])
        rec[9] = (5 * step) & 0xFF
        script['1ECC'] = [step & 0xFF, step & 0xFF]
    return case(name, put, bytes(rec), script)


NAMED = []          # (claim, routine, args, ds, rec, script)


def named(claim, *c):
    NAMED.append((claim, *c))


def side(h=1, **kw):
    return {0xD09F: h, **kw}


named('4EAA: DS:D1CA set: only 4E5C()', *case('4EAA', {0xD1CA: 1}))
named('4EAA: another side than the human one: 1CD6 twice; the second counter below the first: 32DA(rec); otherwise the record\'s word +8 := the human side\'s first record word', *case('4EAA', {0xD09F: 1, 0xD0C4: 5, 0xD0C5: 3}, rec=bytes([0] * 7 + [2] + [9] * 8), script={'1CD6': [1, 0]}))
named('4EAA: ... the counters the other way round: the record\'s word +8 is set', *case('4EAA', {0xD09F: 1, 0xD0C4: 3, 0xD0C5: 5, 0xCCEF + 0x19: 0x34, 0xCCEF + 0x19 + 1: 0x12}, rec=bytes([0] * 7 + [2] + [9] * 8), script={'1CD6': [1, 0]}))
named('4EAA: the human side: 1F99 zero and the draw 0D1C(0x10) zero: nothing', *case('4EAA', {0xD09F: 1}, rec=bytes([0] * 7 + [1])))
named('4EAA: ... 1F99 non-zero: the byte +9 is not 5 x the step of 1ECC: it is set to 5 x the second answer', *case('4EAA', {0xD09F: 1}, rec=bytes([0] * 7 + [1, 0, 7]), script={'1F99': [1], '1ECC': [2, 3]}))
named('4EAA: ... equal: the byte +8 of magnitude 6 calls 4E5C(); else it is set to 6 x the signed byte at DS:A338 + 0 or 1', *case('4EAA', {0xD09F: 1}, rec=bytes([0] * 7 + [1, 6, 10]), script={'1F99': [1], '1ECC': [2, 2]}))
named('4EAA: ... equal, the byte +8 not 6 in magnitude: set from the table', *case('4EAA', {0xD09F: 1, 0xA338: 1, 0xA339: 0xFF}, rec=bytes([0] * 7 + [1, 3, 10]), script={'1F99': [1], '1ECC': [2, 2]}))
named('53D7: the clamps of DS:CF47 to -0x26 ... 0x26 and DS:CF46 to -1 ... 1; the side counter, the screen call, the kind 0x24 or 0x25, the notice or 5083, then 52B6', *case('53D7', {0xCF47: 0x30, 0xCF46: 5}, script={'1CD6': [1]}))
named('53D7: DS:D1CA set: the side is 1 - (1CD6 non-zero)', *case('53D7', {0xD1CA: 1}, script={'1CD6': [0]}))
named('53D7: DS:D0B9 set: the notice 1DB7(0x26) (0x27 when D1CA is set), then 52B6', *case('53D7', {0xD0B9: 1}, script={'1CD6': [1]}))
named('53D7: DS:D0A1 set and 6D83 zero: the notice, the counter lowered, 6DC0 and the screen call; no 52B6', *case('53D7', {0xD0A1: 1}, script={'1CD6': [1], '6D83': [0]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for v in range(0, 256):                                             # the clamps over every byte
        cases.append(case('53D7', {0xCF47: v, 0xCF46: v}, script={'1CD6': [1]}))
    for first in range(0, 256, 1):                                      # the first byte against the magnitude 6 and the sign
        cases.append(case('4EAA', {0xD09F: 1, 0xA338: 3, 0xA339: 0xFD}, rec=bytes([0] * 7 + [1, first, 10]), script={'1F99': [1], '1ECC': [2, 2]}))
    for a in (0, 1, 2):                                                 # the counters compared as unsigned bytes
        for b in (0, 1, 2, 0x7F, 0x80, 0xFF):
            cases.append(case('4EAA', {0xD09F: 1, 0xD0C4: a, 0xD0C5: b, 0xD0C6: b}, rec=bytes([0] * 7 + [2] + [9] * 8), script={'1CD6': [0, 1]}))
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
    for claim, name, args, ds, rec, script in NAMED:
        want = machine(name, args, ds, rec, script)
        out.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'rec_changed': changed(rec, want['rec']), 'balanced': want['balanced']})
    return {'task': 'T365', 'what': 'the calls to the stubs and the bytes written by the routines 0AB9:4EAA and 53D7 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T365 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
