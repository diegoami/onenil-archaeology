#!/usr/bin/env python3
"""T338: the menu screen `0AB9:B271` (the position bits of a player's byte +0xA): the listing it is run from, the rule against the record.

    python3 runs/T338/check.py --check       the listing (digests of the routine and of the bit routines `232A:00D5` and `00F8`, every instruction of them, the `ret` of the stubbed callees), the machine code
                                             on the named calls and on seeded random states (the data windows, the 15-byte rows, the calls to the routines outside the batch, the stack), the record
    python3 runs/T338/check.py --record      write record-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't338_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'B271'): ('seg_0AB9_17.asm', '29804a80bf281fc40072d40a45254c81cd96c9055f8c06f61dbb0d30305c8945', 181),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of `B271` and of the bit routines `232A:00D5` and `00F8`, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_17.asm', 'B271', 'enter 6, 0'),
    ('seg_0AB9_17.asm', 'B275', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_0AB9_17.asm', 'B279', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_17.asm', 'B27D', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B27F', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_17.asm', 'B282', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_17.asm', 'B285', 'mov byte ptr [0x9a2a], 0'),
    ('seg_0AB9_17.asm', 'B28A', 'mov di, 0x176c'),
    ('seg_0AB9_17.asm', 'B28D', 'push ds'),
    ('seg_0AB9_17.asm', 'B28E', 'push di'),
    ('seg_0AB9_17.asm', 'B28F', 'mov di, 0xdd5c'),
    ('seg_0AB9_17.asm', 'B292', 'push ds'),
    ('seg_0AB9_17.asm', 'B293', 'push di'),
    ('seg_0AB9_17.asm', 'B294', 'call far 232A:052F'),
    ('seg_0AB9_17.asm', 'B299', 'mov di, 0x145e'),
    ('seg_0AB9_17.asm', 'B29C', 'push ds'),
    ('seg_0AB9_17.asm', 'B29D', 'push di'),
    ('seg_0AB9_17.asm', 'B29E', 'mov di, 0xdd5c'),
    ('seg_0AB9_17.asm', 'B2A1', 'push ds'),
    ('seg_0AB9_17.asm', 'B2A2', 'push di'),
    ('seg_0AB9_17.asm', 'B2A3', 'call far 232A:052F'),
    ('seg_0AB9_17.asm', 'B2A8', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_17.asm', 'B2AD', 'je 0xb2d5'),
    ('seg_0AB9_17.asm', 'B2AF', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'B2B2', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'B2B5', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'B2B9', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B2BB', 'cmp byte ptr es:[di + 6], 1'),
    ('seg_0AB9_17.asm', 'B2C0', 'jbe 0xb2d5'),
    ('seg_0AB9_17.asm', 'B2C2', 'cmp byte ptr [0x37e], 0xc'),
    ('seg_0AB9_17.asm', 'B2C7', 'jae 0xb2d5'),
    ('seg_0AB9_17.asm', 'B2C9', 'push word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'B2CC', 'call far 1B55:4F89'),
    ('seg_0AB9_17.asm', 'B2D1', 'or al, al'),
    ('seg_0AB9_17.asm', 'B2D3', 'je 0xb2d9'),
    ('seg_0AB9_17.asm', 'B2D5', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'B2D7', 'jmp 0xb2db'),
    ('seg_0AB9_17.asm', 'B2D9', 'mov al, 1'),
    ('seg_0AB9_17.asm', 'B2DB', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_17.asm', 'B2DE', 'cmp byte ptr [0xc74], 5'),
    ('seg_0AB9_17.asm', 'B2E3', 'jne 0xb2f0'),
    ('seg_0AB9_17.asm', 'B2E5', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_17.asm', 'B2E9', 'jne 0xb2f0'),
    ('seg_0AB9_17.asm', 'B2EB', 'mov byte ptr [0xc74], 1'),
    ('seg_0AB9_17.asm', 'B2F0', 'push word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'B2F3', 'push cs'),
    ('seg_0AB9_17.asm', 'B2F4', 'call 0x95b3'),
    ('seg_0AB9_17.asm', 'B2F7', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B2FA', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B2FC', 'add ax, 0xd'),
    ('seg_0AB9_17.asm', 'B2FF', 'push ax'),
    ('seg_0AB9_17.asm', 'B300', 'push 2'),
    ('seg_0AB9_17.asm', 'B302', 'push 0x23'),
    ('seg_0AB9_17.asm', 'B304', 'call far 232A:0203'),
    ('seg_0AB9_17.asm', 'B309', 'mov di, 0xc74'),
    ('seg_0AB9_17.asm', 'B30C', 'push ds'),
    ('seg_0AB9_17.asm', 'B30D', 'push di'),
    ('seg_0AB9_17.asm', 'B30E', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B311', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B313', 'add ax, 4'),
    ('seg_0AB9_17.asm', 'B316', 'push ax'),
    ('seg_0AB9_17.asm', 'B317', 'call far 232A:0F8B'),
    ('seg_0AB9_17.asm', 'B31C', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_17.asm', 'B321', 'je 0xb326'),
    ('seg_0AB9_17.asm', 'B323', 'jmp 0xb408'),
    ('seg_0AB9_17.asm', 'B326', 'cmp byte ptr [0xc74], 5'),
    ('seg_0AB9_17.asm', 'B32B', 'jne 0xb337'),
    ('seg_0AB9_17.asm', 'B32D', 'push word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'B330', 'push bp'),
    ('seg_0AB9_17.asm', 'B331', 'call 0xb0f5'),
    ('seg_0AB9_17.asm', 'B334', 'jmp 0xb408'),
    ('seg_0AB9_17.asm', 'B337', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B33A', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B33C', 'add ax, 4'),
    ('seg_0AB9_17.asm', 'B33F', 'push ax'),
    ('seg_0AB9_17.asm', 'B340', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B343', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_17.asm', 'B347', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B349', 'push ax'),
    ('seg_0AB9_17.asm', 'B34A', 'call far 24BC:0259'),
    ('seg_0AB9_17.asm', 'B34F', 'or al, al'),
    ('seg_0AB9_17.asm', 'B351', 'jne 0xb381'),
    ('seg_0AB9_17.asm', 'B353', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B356', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B358', 'add ax, 4'),
    ('seg_0AB9_17.asm', 'B35B', 'push ax'),
    ('seg_0AB9_17.asm', 'B35C', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B35F', 'add di, 0xa'),
    ('seg_0AB9_17.asm', 'B363', 'push es'),
    ('seg_0AB9_17.asm', 'B364', 'push di'),
    ('seg_0AB9_17.asm', 'B365', 'call far 232A:00D5'),
    ('seg_0AB9_17.asm', 'B36A', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B36D', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B36F', 'push ax'),
    ('seg_0AB9_17.asm', 'B370', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B373', 'add di, 0xa'),
    ('seg_0AB9_17.asm', 'B377', 'push es'),
    ('seg_0AB9_17.asm', 'B378', 'push di'),
    ('seg_0AB9_17.asm', 'B379', 'call far 232A:00F8'),
    ('seg_0AB9_17.asm', 'B37E', 'jmp 0xb408'),
    ('seg_0AB9_17.asm', 'B381', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B384', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B386', 'push ax'),
    ('seg_0AB9_17.asm', 'B387', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B38A', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_17.asm', 'B38E', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B390', 'push ax'),
    ('seg_0AB9_17.asm', 'B391', 'call far 24BC:0259'),
    ('seg_0AB9_17.asm', 'B396', 'or al, al'),
    ('seg_0AB9_17.asm', 'B398', 'jne 0xb3b0'),
    ('seg_0AB9_17.asm', 'B39A', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B39D', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B39F', 'push ax'),
    ('seg_0AB9_17.asm', 'B3A0', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B3A3', 'add di, 0xa'),
    ('seg_0AB9_17.asm', 'B3A7', 'push es'),
    ('seg_0AB9_17.asm', 'B3A8', 'push di'),
    ('seg_0AB9_17.asm', 'B3A9', 'call far 232A:00D5'),
    ('seg_0AB9_17.asm', 'B3AE', 'jmp 0xb408'),
    ('seg_0AB9_17.asm', 'B3B0', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B3B3', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B3B5', 'add ax, 4'),
    ('seg_0AB9_17.asm', 'B3B8', 'push ax'),
    ('seg_0AB9_17.asm', 'B3B9', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B3BC', 'add di, 0xa'),
    ('seg_0AB9_17.asm', 'B3C0', 'push es'),
    ('seg_0AB9_17.asm', 'B3C1', 'push di'),
    ('seg_0AB9_17.asm', 'B3C2', 'call far 232A:00F8'),
    ('seg_0AB9_17.asm', 'B3C7', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B3CA', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B3CC', 'push ax'),
    ('seg_0AB9_17.asm', 'B3CD', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B3D0', 'add di, 0xa'),
    ('seg_0AB9_17.asm', 'B3D4', 'push es'),
    ('seg_0AB9_17.asm', 'B3D5', 'push di'),
    ('seg_0AB9_17.asm', 'B3D6', 'mov al, byte ptr [0xc74]'),
    ('seg_0AB9_17.asm', 'B3D9', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B3DB', 'push ax'),
    ('seg_0AB9_17.asm', 'B3DC', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'B3DF', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'B3E2', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'B3E6', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B3E8', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_17.asm', 'B3EB', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B3ED', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_17.asm', 'B3F0', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'B3F4', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B3F6', 'mov al, byte ptr es:[di - 5]'),
    ('seg_0AB9_17.asm', 'B3FA', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B3FC', 'push ax'),
    ('seg_0AB9_17.asm', 'B3FD', 'call far 24BC:0259'),
    ('seg_0AB9_17.asm', 'B402', 'push ax'),
    ('seg_0AB9_17.asm', 'B403', 'call far 232A:011D'),
    ('seg_0AB9_17.asm', 'B408', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_17.asm', 'B40B', 'cmp al, 1'),
    ('seg_0AB9_17.asm', 'B40D', 'je 0xb416'),
    ('seg_0AB9_17.asm', 'B40F', 'cmp al, 0xd'),
    ('seg_0AB9_17.asm', 'B411', 'je 0xb416'),
    ('seg_0AB9_17.asm', 'B413', 'jmp 0xb2f0'),
    ('seg_0AB9_17.asm', 'B416', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_17.asm', 'B41B', 'jne 0xb42a'),
    ('seg_0AB9_17.asm', 'B41D', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_17.asm', 'B422', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'B424', 'jne 0xb427'),
    ('seg_0AB9_17.asm', 'B426', 'inc ax'),
    ('seg_0AB9_17.asm', 'B427', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_17.asm', 'B42A', 'leave'),
    ('seg_0AB9_17.asm', 'B42B', 'ret 4'),
    ('seg_232A_01.asm', '00D5', 'push bp'),
    ('seg_232A_01.asm', '00D6', 'mov bp, sp'),
    ('seg_232A_01.asm', '00D8', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00DB', 'dec ax'),
    ('seg_232A_01.asm', '00DC', 'mov dx, ax'),
    ('seg_232A_01.asm', '00DE', 'mov ax, 1'),
    ('seg_232A_01.asm', '00E1', 'mov cx, dx'),
    ('seg_232A_01.asm', '00E3', 'shl ax, cl'),
    ('seg_232A_01.asm', '00E5', 'mov dx, ax'),
    ('seg_232A_01.asm', '00E7', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00EA', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '00ED', 'xor ah, ah'),
    ('seg_232A_01.asm', '00EF', 'or ax, dx'),
    ('seg_232A_01.asm', '00F1', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00F4', 'leave'),
    ('seg_232A_01.asm', '00F5', 'retf 6'),
    ('seg_232A_01.asm', '00F8', 'push bp'),
    ('seg_232A_01.asm', '00F9', 'mov bp, sp'),
    ('seg_232A_01.asm', '00FB', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00FE', 'dec ax'),
    ('seg_232A_01.asm', '00FF', 'mov dx, ax'),
    ('seg_232A_01.asm', '0101', 'mov ax, 1'),
    ('seg_232A_01.asm', '0104', 'mov cx, dx'),
    ('seg_232A_01.asm', '0106', 'shl ax, cl'),
    ('seg_232A_01.asm', '0108', 'not ax'),
    ('seg_232A_01.asm', '010A', 'mov dx, ax'),
    ('seg_232A_01.asm', '010C', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '010F', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '0112', 'xor ah, ah'),
    ('seg_232A_01.asm', '0114', 'and ax, dx'),
    ('seg_232A_01.asm', '0116', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0119', 'leave'),
    ('seg_232A_01.asm', '011A', 'retf 6'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_0AB9_15.asm', '95CE', 'retf 2'),
    ('seg_232A_01.asm', '022B', 'retf 6'),
    ('seg_232A_02.asm', '0FB3', 'retf 6'),
    ('seg_0AB9_17.asm', 'B26E', 'ret 4'),
    ('seg_1B55_08.asm', '5008', 'retf 2'),
    ('seg_24BC_01.asm', '0274', 'retf 4'),
    ('seg_232A_01.asm', '0141', 'retf 8'),
]
FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)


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


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def random_case(rng):
    """(routine, args, regions, rows8, rows15, clubs, rets, effects)."""
    regions = {lo: bytearray(ORACLE.REGIONS[lo]) for lo in ORACLE.REGIONS}

    def put(a, v, n=1):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                for k in range(n):
                    raw[a - lo + k] = (v >> (8 * k)) & 0xFF
    put(0x0D91, rng.choice([0, 1, 1]))
    put(0x037E, rng.choice([0, 5, 0xB, 0xC, 0xD]))
    put(0x0C74, rng.choice([1, 2, 3, 4, 5]))
    put(0x9A2A, rng.choice([0, 1]))
    rows8 = bytearray(rng.choice([0, 1, 2, 5]) for _ in range(0x400))
    for i in range(0, 0x400, 8):          # the byte +0 of a player's row names his club (1 ...: the club row's byte -5 is read)
        rows8[i] = rng.randrange(1, 6)
    rows15 = bytes(rng.choice([0, 1, 0xFF, 0x0F, 0xF0, rng.randrange(256)]) for _ in range(0x400))
    clubs = bytes(rng.randrange(256) for _ in range(0x400))
    keys = [[(0xDE88, rng.choice([0, 2, 2, 3]))] for _ in range(rng.randrange(0, 5))] + [[(0xDE88, rng.choice([1, 0xD]))]]
    for k in keys:
        if rng.random() < 0.5:
            k.append((0x0C74, rng.choice([1, 2, 3, 4, 5])))
    rets = {'4F89': [rng.choice([0, 1, 0x100])], '0259': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(20)]}
    return 'B271', [rng.randrange(1, 20), rng.randrange(256)], {lo: bytes(raw) for lo, raw in regions.items()}, bytes(rows8), rows15, clubs, rets, {'0F8B': keys}


SCENE = []


def machine(name, args, regions, rows8, rows15, clubs, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rows8, rows15, clubs, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls'] or not want['balanced']


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine: the right rule makes a few calls per turn of the loop; where the machine code loops forever too (the menu's keys are out) both stop


def guarded(model):
    """The model's `Machine.stub` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub = model.Machine.stub
    if not getattr(stub, 'guarded', False):
        def limited(self, *args):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub(self, *args)
        limited.guarded = True
        model.Machine.stub = limited
    return model


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the 15-byte rows, the calls to the routines outside the batch with their words, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, rows8, rows15, clubs, rets, effects in cases:
        want = machine(name, args, regions, rows8, rows15, clubs, rets, effects)
        try:
            got = model.rule(args, regions, rows8, rows15, clubs, rets, effects)
        except RuntimeError as e:
            got = {'error': str(e)}      # the rule loops forever: the same as the machine code's step limit, a difference when the machine code returns
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


def rows(table, size=0x400, fill=0):
    """A table of `size` bytes with the given {offset: value}."""
    raw = bytearray([fill]) * size
    for k, v in table.items():
        raw[k] = v
    return bytes(raw)


ROWS8 = rows({k * 8: 2 for k in range(0, 0x80)})            # the byte +0 of every player's row: the club 2
CLUBS = rows({62 * 2 - 5: 0x21})                            # the club 2's byte -5


def W(b=None, w=None):
    """The data windows: the selection DS:0C74 = 1 and the given bytes / words."""
    return state({**{0x0C74: 1}, **(b or {})}, w)


def N(claim, args=(3, 0), regions=None, rows8=ROWS8, rows15=bytes(0x400), clubs=CLUBS, rets=None, keys=((1,),)):
    """`keys`: the successive calls of the menu: (the key DE88, [the selection C74]) ... (the last must end the loop: 1 or 0xD)."""
    effects = {'0F8B': [[(0xDE88, k[0])] + ([(0x0C74, k[1])] if len(k) > 1 else []) for k in keys]}
    return (claim, 'B271', list(args), W() if regions is None else regions, rows8, rows15, clubs, rets or {}, effects)


NAMED = [   # (claim, routine, args, regions, rows8, rows15, clubs, rets, effects)
    N('B271: the screen strings 052F (twice), 95B3(player), 0203(selection + 0xD, 2, 0x23), the menu 0F8B(DS:0C74, flag + 4); key 1 ends it and leaves DS:9A2A 0'),
    N('B271: key 0xD ends it and sets DS:9A2A (the byte cleared at the entry, turned over)', keys=((0xD,),)),
    N('B271: key 0xD with DS:9A2A set before the call still leaves it 1 (the entry clears it first, the toggle sets it)', regions=W(b={0x9A2A: 1}), keys=((0xD,),)),
    N('B271: another key (3) goes round again until the key 1', keys=((3,), (0,), (1,))),
    N('B271: a row byte +6 above 1, DS:0D91 set and DS:037E below 0xC: 4F89(player) false makes the menu\'s flag 1 (0F8B(..., 5))', regions=W(b={0x0D91: 1, 0x037E: 5}), rows8=rows({3 * 8 + 6: 2, **{k * 8: 2 for k in range(0, 0x80)}}), rets={'4F89': [0]}),
    N('B271: 4F89 true leaves the flag 0', regions=W(b={0x0D91: 1, 0x037E: 5}), rows8=rows({3 * 8 + 6: 2, **{k * 8: 2 for k in range(0, 0x80)}}), rets={'4F89': [1]}),
    N('B271: DS:037E of 0xC or more leaves the flag 0 without calling 4F89', regions=W(b={0x0D91: 1, 0x037E: 0xC}), rows8=rows({3 * 8 + 6: 2, **{k * 8: 2 for k in range(0, 0x80)}})),
    N('B271: a row byte +6 of 1 leaves the flag 0', regions=W(b={0x0D91: 1, 0x037E: 5}), rows8=rows({3 * 8 + 6: 1, **{k * 8: 2 for k in range(0, 0x80)}})),
    N('B271: the selection 5 with the flag 0 becomes 1', regions=W(b={0x0C74: 5})),
    N('B271: the selection 5 with the flag 1 stays (the menu reads it)', regions=W(b={0x0C74: 5, 0x0D91: 1, 0x037E: 5}), rows8=rows({3 * 8 + 6: 2, **{k * 8: 2 for k in range(0, 0x80)}}), rets={'4F89': [0]}),
    N('B271: key 2 on the selection 5 calls B0F5(player, frame)', regions=W(b={0x0C74: 5, 0x0D91: 1, 0x037E: 5}), rows8=rows({3 * 8 + 6: 2, **{k * 8: 2 for k in range(0, 0x80)}}), rets={'4F89': [0]}, keys=((2,), (1,))),
    N('B271: key 2, 0259(selection + 4, byte) false: bit selection + 3 is set and bit selection - 1 cleared of the byte +0xA', regions=W(b={0x0C74: 2}), rows15=rows({3 * 15 + 0xA: 0x05}), keys=((2,), (1,)),
      rets={'0259': [0]}),
    N('B271: key 2, the first 0259 true and the second false: bit selection - 1 is set', regions=W(b={0x0C74: 3}), rows15=rows({3 * 15 + 0xA: 0x00}), keys=((2,), (1,)), rets={'0259': [1, 0]}),
    N('B271: key 2, both 0259 true: bit selection + 3 cleared, 0259(selection, the club row byte) and 011D(selection, segment, offset, the answer)', regions=W(b={0x0C74: 4}),
      rows15=rows({3 * 15 + 0xA: 0xFF}), keys=((2,), (1,)), rets={'0259': [1, 1, 0x155]}),
]


def B(args=(3, 0), regions=None, rows8=ROWS8, rows15=bytes(0x400), clubs=CLUBS, rets=None, keys=((1,),)):
    return N('b', args, regions, rows8, rows15, clubs, rets, keys)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for line in (1, 2, 3, 4, 5):
        for byte in (0x00, 0x01, 0x0F, 0x10, 0xF0, 0xFF, 0x55):
            for a1 in (0, 1, 0x100):
                for a2 in (0, 1, 0x100):
                    cases.append(B(regions=W(b={0x0C74: line}), rows15=rows({3 * 15 + 0xA: byte}), keys=((2,), (1,)), rets={'0259': [a1, a2, 7]}))
    for d91 in (0, 1):
        for d37e in (0xB, 0xC, 0xD):
            for plus6 in (0, 1, 2):
                for reply in (0, 1, 0x100):
                    cases.append(B(regions=W(b={0x0D91: d91, 0x037E: d37e}), rows8=rows({3 * 8 + 6: plus6, **{k * 8: 2 for k in range(0, 0x80)}}), rets={'4F89': [reply]}))
    for first in (1, 0xD):
        for before in (0, 1):
            cases.append(B(regions=W(b={0x9A2A: before}), keys=((first,),)))
    for key in (0, 2, 3, 4, 0xC, 0xE, 0xFF):
        cases.append(B(keys=((key,), (1,))))
    for club in (1, 2, 5):
        cases.append(B(regions=W(b={0x0C74: 3}), rows8=rows({3 * 8: club}), clubs=rows({62 * club - 5: 0x77}), rows15=rows({3 * 15 + 0xA: 0xFF}), keys=((2,), (1,)), rets={'0259': [1, 1, 0xFFFF]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, rows8, rows15, clubs, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, rows8, rows15, clubs, rets, effects)
        got = model.rule(args, regions, rows8, rows15, clubs, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rows8, rows15, clubs, rets, effects in NAMED:
        out = machine(name, args, regions, rows8, rows15, clubs, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T338', 'what': 'the effects of the routine 0AB9:B271 run as machine code from the listing bytes (the calls to the stubbed routines with the words they pop, digests of the 15-byte rows and the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:4]}, the routine gives {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T338 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
