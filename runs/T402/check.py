#!/usr/bin/env python3
"""T402: two routines of segment 0AB9, `3155` and `21D7`: the listings they are run from, the rules against the record.

    python3 runs/T402/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the 8-byte rows, the answers of the callees), the record, and the checks of T371's model of 0AB9:13B8 on the answers that revealed F366's signedness
    python3 runs/T402/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't402_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '3155'): ('seg_0AB9_05.asm', '459557dc1e49bf366df6cdf80bf55f4cf7ec0a1390b503d60738b932745685f1', 110),
    ('0AB9', '21D7'): ('seg_0AB9_04.asm', 'f06ce761252d06b7eb37c9c2b15187a99d3f1a4f9c423368bee9c629b7c94808', 137),
}
CITED = [   # (file, address, the listing's text): every instruction of the routines and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_05.asm', '3155', 'enter 0xc, 0'),
    ('seg_0AB9_05.asm', '3159', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '315C', 'cwde'),
    ('seg_0AB9_05.asm', '315D', 'mov di, ax'),
    ('seg_0AB9_05.asm', '315F', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_05.asm', '3163', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '3165', 'inc ax'),
    ('seg_0AB9_05.asm', '3166', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_05.asm', '3169', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_05.asm', '316D', 'jmp 0x3172'),
    ('seg_0AB9_05.asm', '316F', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '3172', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '3175', 'cwde'),
    ('seg_0AB9_05.asm', '3176', 'mov di, ax'),
    ('seg_0AB9_05.asm', '3178', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_05.asm', '317C', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '317E', 'add ax, 0xb'),
    ('seg_0AB9_05.asm', '3181', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_05.asm', '3184', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '3187', 'cwde'),
    ('seg_0AB9_05.asm', '3188', 'mov di, ax'),
    ('seg_0AB9_05.asm', '318A', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_05.asm', '318E', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '3190', 'inc ax'),
    ('seg_0AB9_05.asm', '3191', 'cmp ax, word ptr [bp - 8]'),
    ('seg_0AB9_05.asm', '3194', 'jbe 0x3199'),
    ('seg_0AB9_05.asm', '3196', 'jmp 0x3254'),
    ('seg_0AB9_05.asm', '3199', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_05.asm', '319C', 'jmp 0x31a1'),
    ('seg_0AB9_05.asm', '319E', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_05.asm', '31A1', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_05.asm', '31A5', 'add di, 0xccef'),
    ('seg_0AB9_05.asm', '31A9', 'push ds'),
    ('seg_0AB9_05.asm', '31AA', 'pop es'),
    ('seg_0AB9_05.asm', '31AB', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_05.asm', '31AE', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_05.asm', '31B1', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_05.asm', '31B5', 'shl ax, 3'),
    ('seg_0AB9_05.asm', '31B8', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_05.asm', '31BC', 'add di, ax'),
    ('seg_0AB9_05.asm', '31BE', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_05.asm', '31C2', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '31C4', 'mov di, ax'),
    ('seg_0AB9_05.asm', '31C6', 'shl di, 1'),
    ('seg_0AB9_05.asm', '31C8', 'mov ax, word ptr [di + 0xa3a]'),
    ('seg_0AB9_05.asm', '31CC', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_05.asm', '31CF', 'mov word ptr es:[di + 0xa], ax'),
    ('seg_0AB9_05.asm', '31D3', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '31D6', 'cwde'),
    ('seg_0AB9_05.asm', '31D7', 'mov di, ax'),
    ('seg_0AB9_05.asm', '31D9', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_05.asm', '31DD', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '31DF', 'inc ax'),
    ('seg_0AB9_05.asm', '31E0', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_05.asm', '31E3', 'jae 0x3243'),
    ('seg_0AB9_05.asm', '31E5', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_05.asm', '31E8', 'mov ax, word ptr es:[di + 0xa]'),
    ('seg_0AB9_05.asm', '31EC', 'imul di, word ptr [bp - 6], 0x19'),
    ('seg_0AB9_05.asm', '31F0', 'cmp ax, word ptr [di - 0x3307]'),
    ('seg_0AB9_05.asm', '31F4', 'jne 0x3243'),
    ('seg_0AB9_05.asm', '31F6', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_05.asm', '31F9', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_05.asm', '31FD', 'cwde'),
    ('seg_0AB9_05.asm', '31FE', 'cdq'),
    ('seg_0AB9_05.asm', '31FF', 'xor ax, dx'),
    ('seg_0AB9_05.asm', '3201', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '3203', 'cmp ax, 4'),
    ('seg_0AB9_05.asm', '3206', 'jle 0x3232'),
    ('seg_0AB9_05.asm', '3208', 'cmp byte ptr es:[di + 0xa], 0'),
    ('seg_0AB9_05.asm', '320D', 'mov al, 0'),
    ('seg_0AB9_05.asm', '320F', 'jle 0x3212'),
    ('seg_0AB9_05.asm', '3211', 'inc ax'),
    ('seg_0AB9_05.asm', '3212', 'cwde'),
    ('seg_0AB9_05.asm', '3213', 'mov di, ax'),
    ('seg_0AB9_05.asm', '3215', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '3219', 'cwde'),
    ('seg_0AB9_05.asm', '321A', 'mov si, ax'),
    ('seg_0AB9_05.asm', '321C', 'shl ax, 1'),
    ('seg_0AB9_05.asm', '321E', 'add ax, si'),
    ('seg_0AB9_05.asm', '3220', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_05.asm', '3223', 'sub byte ptr es:[di + 0xa], al'),
    ('seg_0AB9_05.asm', '3227', 'imul di, word ptr [bp - 6], 0x19'),
    ('seg_0AB9_05.asm', '322B', 'sub byte ptr [di - 0x3306], 3'),
    ('seg_0AB9_05.asm', '3230', 'jmp 0x3243'),
    ('seg_0AB9_05.asm', '3232', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_05.asm', '3235', 'add byte ptr es:[di + 0xa], 3'),
    ('seg_0AB9_05.asm', '323A', 'imul di, word ptr [bp - 6], 0x19'),
    ('seg_0AB9_05.asm', '323E', 'sub byte ptr [di - 0x3307], 3'),
    ('seg_0AB9_05.asm', '3243', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_05.asm', '3246', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_05.asm', '3249', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_05.asm', '324C', 'cmp ax, word ptr [bp - 8]'),
    ('seg_0AB9_05.asm', '324F', 'je 0x3254'),
    ('seg_0AB9_05.asm', '3251', 'jmp 0x319e'),
    ('seg_0AB9_05.asm', '3254', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_05.asm', '3258', 'je 0x325d'),
    ('seg_0AB9_05.asm', '325A', 'jmp 0x316f'),
    ('seg_0AB9_05.asm', '325D', 'leave'),
    ('seg_0AB9_05.asm', '325E', 'ret'),
    ('seg_0AB9_04.asm', '21D7', 'enter 0xe, 0'),
    ('seg_0AB9_04.asm', '21DB', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_04.asm', '21DF', 'jmp 0x21e4'),
    ('seg_0AB9_04.asm', '21E1', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '21E4', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '21E7', 'cwde'),
    ('seg_0AB9_04.asm', '21E8', 'mov di, ax'),
    ('seg_0AB9_04.asm', '21EA', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_04.asm', '21EE', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '21F0', 'inc ax'),
    ('seg_0AB9_04.asm', '21F1', 'mov dl, al'),
    ('seg_0AB9_04.asm', '21F3', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '21F6', 'cwde'),
    ('seg_0AB9_04.asm', '21F7', 'mov di, ax'),
    ('seg_0AB9_04.asm', '21F9', 'mov byte ptr [di - 0x2f5c], dl'),
    ('seg_0AB9_04.asm', '21FD', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2200', 'cwde'),
    ('seg_0AB9_04.asm', '2201', 'mov di, ax'),
    ('seg_0AB9_04.asm', '2203', 'mov byte ptr [di - 0x2f5e], 0'),
    ('seg_0AB9_04.asm', '2208', 'mov word ptr [bp - 6], 0x64'),
    ('seg_0AB9_04.asm', '220D', 'mov word ptr [bp - 8], 0x64'),
    ('seg_0AB9_04.asm', '2212', 'mov word ptr [bp - 4], 2'),
    ('seg_0AB9_04.asm', '2217', 'jmp 0x221c'),
    ('seg_0AB9_04.asm', '2219', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '221C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '221F', 'cwde'),
    ('seg_0AB9_04.asm', '2220', 'mov di, ax'),
    ('seg_0AB9_04.asm', '2222', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_04.asm', '2226', 'xor ah, ah'),
    ('seg_0AB9_04.asm', '2228', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_04.asm', '222B', 'imul di, ax, 0x19'),
    ('seg_0AB9_04.asm', '222E', 'add di, 0xccef'),
    ('seg_0AB9_04.asm', '2232', 'push ds'),
    ('seg_0AB9_04.asm', '2233', 'pop es'),
    ('seg_0AB9_04.asm', '2234', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_04.asm', '2237', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_04.asm', '223A', 'push es'),
    ('seg_0AB9_04.asm', '223B', 'push di'),
    ('seg_0AB9_04.asm', '223C', 'push cs'),
    ('seg_0AB9_04.asm', '223D', 'call 0x1ca1'),
    ('seg_0AB9_04.asm', '2240', 'or al, al'),
    ('seg_0AB9_04.asm', '2242', 'je 0x2247'),
    ('seg_0AB9_04.asm', '2244', 'jmp 0x22f0'),
    ('seg_0AB9_04.asm', '2247', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_04.asm', '224A', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '224D', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '2251', 'jne 0x2256'),
    ('seg_0AB9_04.asm', '2253', 'jmp 0x22f0'),
    ('seg_0AB9_04.asm', '2256', 'cmp byte ptr es:[di + 0x13], 0xd'),
    ('seg_0AB9_04.asm', '225B', 'jne 0x2260'),
    ('seg_0AB9_04.asm', '225D', 'jmp 0x22f0'),
    ('seg_0AB9_04.asm', '2260', 'mov al, byte ptr [0xcf46]'),
    ('seg_0AB9_04.asm', '2263', 'cwde'),
    ('seg_0AB9_04.asm', '2264', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2266', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_04.asm', '2269', 'cwde'),
    ('seg_0AB9_04.asm', '226A', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '226C', 'cdq'),
    ('seg_0AB9_04.asm', '226D', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '226F', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2271', 'mov cx, ax'),
    ('seg_0AB9_04.asm', '2273', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_04.asm', '2276', 'cwde'),
    ('seg_0AB9_04.asm', '2277', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '2279', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '227D', 'cwde'),
    ('seg_0AB9_04.asm', '227E', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2280', 'cdq'),
    ('seg_0AB9_04.asm', '2281', 'xor ax, dx'),
    ('seg_0AB9_04.asm', '2283', 'sub ax, dx'),
    ('seg_0AB9_04.asm', '2285', 'add ax, cx'),
    ('seg_0AB9_04.asm', '2287', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_04.asm', '228A', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_0AB9_04.asm', '228D', 'cmp ax, word ptr [bp - 6]'),
    ('seg_0AB9_04.asm', '2290', 'jae 0x22a6'),
    ('seg_0AB9_04.asm', '2292', 'mov dl, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '2296', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '2299', 'cwde'),
    ('seg_0AB9_04.asm', '229A', 'mov di, ax'),
    ('seg_0AB9_04.asm', '229C', 'mov byte ptr [di - 0x2f5c], dl'),
    ('seg_0AB9_04.asm', '22A0', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_0AB9_04.asm', '22A3', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_04.asm', '22A6', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '22A9', 'push es'),
    ('seg_0AB9_04.asm', '22AA', 'push di'),
    ('seg_0AB9_04.asm', '22AB', 'push cs'),
    ('seg_0AB9_04.asm', '22AC', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '22AF', 'cwde'),
    ('seg_0AB9_04.asm', '22B0', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '22B2', 'mov al, byte ptr [0xcf47]'),
    ('seg_0AB9_04.asm', '22B5', 'cwde'),
    ('seg_0AB9_04.asm', '22B6', 'mul dx'),
    ('seg_0AB9_04.asm', '22B8', 'push ax'),
    ('seg_0AB9_04.asm', '22B9', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '22BC', 'push es'),
    ('seg_0AB9_04.asm', '22BD', 'push di'),
    ('seg_0AB9_04.asm', '22BE', 'push cs'),
    ('seg_0AB9_04.asm', '22BF', 'call 0x1ecc'),
    ('seg_0AB9_04.asm', '22C2', 'cwde'),
    ('seg_0AB9_04.asm', '22C3', 'mov dx, ax'),
    ('seg_0AB9_04.asm', '22C5', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_04.asm', '22C8', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_04.asm', '22CC', 'cwde'),
    ('seg_0AB9_04.asm', '22CD', 'mul dx'),
    ('seg_0AB9_04.asm', '22CF', 'pop dx'),
    ('seg_0AB9_04.asm', '22D0', 'cmp ax, dx'),
    ('seg_0AB9_04.asm', '22D2', 'jge 0x22f0'),
    ('seg_0AB9_04.asm', '22D4', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_0AB9_04.asm', '22D7', 'cmp ax, word ptr [bp - 8]'),
    ('seg_0AB9_04.asm', '22DA', 'jae 0x22f0'),
    ('seg_0AB9_04.asm', '22DC', 'mov dl, byte ptr es:[di + 7]'),
    ('seg_0AB9_04.asm', '22E0', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_04.asm', '22E3', 'cwde'),
    ('seg_0AB9_04.asm', '22E4', 'mov di, ax'),
    ('seg_0AB9_04.asm', '22E6', 'mov byte ptr [di - 0x2f5e], dl'),
    ('seg_0AB9_04.asm', '22EA', 'mov ax, word ptr [bp - 0xa]'),
    ('seg_0AB9_04.asm', '22ED', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_04.asm', '22F0', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_04.asm', '22F4', 'je 0x22f9'),
    ('seg_0AB9_04.asm', '22F6', 'jmp 0x2219'),
    ('seg_0AB9_04.asm', '22F9', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_04.asm', '22FD', 'je 0x2302'),
    ('seg_0AB9_04.asm', '22FF', 'jmp 0x21e1'),
    ('seg_0AB9_04.asm', '2302', 'leave'),
    ('seg_0AB9_04.asm', '2303', 'ret'),
    ('seg_0AB9_03.asm', '1CB8', 'retf 4'),
    ('seg_0AB9_03.asm', '1F09', 'retf 4'),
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
    """(routine, args, regions, frame, record, words, rows8, rets)."""
    which = rng.choice(['3155', '21D7'])
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    regions[0x0D56] = bytearray(rng.randrange(4) for _ in range(2))
    cells = regions[0xCCE0]
    for k in range(0, 0x1F):                                       # the players of the cells (words +0xE): below 0x400 (the harness's rows are 0x2000 bytes)
        at = 0xCCEF + 0x19 * k + 0xE - 0xCCE0
        if 0 <= at < len(cells) - 1:
            cells[at], cells[at + 1] = rng.randrange(256), rng.randrange(4)
    rows8 = bytes(rng.choice([0, 1, 2, rng.randrange(256)]) for _ in range(0x2000))
    rets = {}
    if which == '3155':
        for k in range(0, 0x200, 2):                              # the words DS:0A3A + 2 byte: a few values, so that neighbours are equal
            regions[0x0A3A][k], regions[0x0A3A][k + 1] = rng.choice([0, 1, 2, 5, 0xFB, 0xF9, 0x80, 7]), rng.choice([0, 0, 1])
    else:
        rets = {'1CA1': [rng.choice([0, 0, 0, 1, 0x100]) for _ in range(20)], '1ECC': [rng.choice([0, 1, 2, 0x7F, 0x80, 0xFF, 0x1FF, rng.randrange(0x10000)]) for _ in range(40)]}
        regions[0xD09C][3] = rng.choice([0, rng.randrange(256)])    # DS:D09F
        for k in range(0, 0x1F):
            at = 0xCCEF + 0x19 * k - 0xCCE0
            if 0 <= at + 0x13 < len(cells):
                cells[at + 7] = rng.choice([0, 1, 2, rng.randrange(256)])
                cells[at + 0x13] = rng.choice([0, 0xD, 0xD, rng.randrange(256)])
                cells[at], cells[at + 1] = rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)]), rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    return which, [], {lo: bytes(raw) for lo, raw in regions.items()}, bytes(ORACLE.FRAME[1]), bytes(0x40), bytes(0x2000), rows8, rets


SCENE = []


def machine(name, args, regions, frame, record, words, rows8, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, frame, record, words, rows8, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['calls'] != got['calls'] or not want['balanced']


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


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
    """The rule (`model`) against the machine code: every data window, the call to the routine outside the batch with its word, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, frame, record, words, rows8, rets in cases:
        want = machine(name, args, regions, frame, record, words, rows8, rets)
        try:
            got = model.rule(name, regions, rows8, rets)
        except RuntimeError as e:
            got = {'error': str(e)}
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break
    return problems


def table(items, size=0x2000):
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


def cell(n):
    """The address of the cell `n` (cells of 0x19 bytes at DS:CCEF)."""
    return 0xCCEF + 0x19 * n


def N(claim, which, b=None, w=None, rows8=None, rets=None):
    return (claim, which, [], state(b, w), bytes(ORACLE.FRAME[1]), bytes(0x40), bytes(0x2000), table(rows8 or {}), rets or {})


def B(which, **kw):
    return N('b', which, **kw)[1:]


NAMED = [   # (claim, routine, args, regions, frame, record, words, rows8, rets)
    N('3155: the cell\'s word +0xA is set from the table DS:0A3A, by the byte +6 of the 8-byte row of the cell\'s player (word +0xE), for the eleven cells of each side', '3155', w={cell(1) + 0xE: 3, 0xA3A + 2 * 5: 0x1234}, rows8={3 * 8 + 6: 5}),
    N('3155: a cell whose word +0xA equals the previous cell\'s, with |byte +0xA| above 4 and a positive byte: byte +0xA -= 3 * the signed byte DS:A339; the previous cell\'s byte +0xB -= 3', '3155',
      w={0xA3A: 0x0010, cell(1) + 0xE: 1, cell(2) + 0xE: 1}, b={0xA339: 2}, rows8={8 + 6: 0}),
    N('3155: the same with a non-positive byte: DS:A338', '3155', w={0xA3A: 0x00F0, cell(1) + 0xE: 1, cell(2) + 0xE: 1}, b={0xA338: 4}, rows8={8 + 6: 0}),
    N('3155: equal words with |byte +0xA| of 4 or less: the byte +0xA += 3 and the previous cell\'s byte +0xA -= 3', '3155', w={0xA3A: 0x0003, cell(1) + 0xE: 1, cell(2) + 0xE: 1}, rows8={8 + 6: 0}),
    N('3155: the previous cell is the one of the same side only (the first cell of a side is not compared)', '3155', w={0xA3A: 0x0010, cell(1) + 0xE: 1}, rows8={8 + 6: 0}),
    N('21D7: DS:D0A4 + side := DS:D56 + side + 1, DS:D0A2 + side := 0; 1CA1(DS, cell) asked for the cells 2 ... 0xB after DS:D56 + side', '21D7'),
    N('21D7: a cell whose 1CA1 answer is non-zero (low byte), whose byte +7 is DS:D09F or whose byte +0x13 is 0xD is skipped', '21D7', b={0xD09F: 5, cell(2) + 7: 5}, rets={'1CA1': [0, 0, 0x100]}),
    N('21D7: the score is |byte +0 - DS:CF46| + |byte +1 - DS:CF47| (signed bytes); a score below 0x64 and below the best sets DS:D0A4 + side to the cell\'s byte +7', '21D7', b={0xCF46: 3, 0xCF47: 4, cell(2): 5, cell(2) + 1: 9, cell(2) + 7: 0x42}),
    N('21D7: 1ECC is asked twice; the second product (byte +1 x the answer) below the first (DS:CF47 x the answer), signed, and the score below the second best set DS:D0A2 + side', '21D7',
      b={0xCF47: 3, cell(2) + 1: 1, cell(2) + 7: 0x43}, rets={'1ECC': [4, 4]}),
]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for first in (0x0010, 0x00F0, 0x0004, 0x00FC, 0x0005, 0x00FB, 0x0000, 0x0080, 0x007F):
        for table_byte in (0x01, 0xFF, 0x80, 0x7F):
            cases.append(B('3155', w={0xA3A: first, cell(1) + 0xE: 1, cell(2) + 0xE: 1}, b={0xA338: table_byte, 0xA339: table_byte ^ 0x55}, rows8={8 + 6: 0}))
    for value in (0, 1, 3, 4, 5, 0x7F, 0x80, 0xFF):
        cases.append(B('21D7', b={0xCF46: value, 0xCF47: value ^ 3, cell(2): 0x10, cell(2) + 1: 0x20, cell(2) + 7: 9}, rets={'1ECC': [value, value]}))
    for a, c in ((0, 0), (1, 2), (2, 1), (0x7F, 0xFF), (0x80, 0x7F), (0xFF, 0xFF), (0x100, 0x1FF)):
        cases.append(B('21D7', b={0xCF47: 5, cell(2) + 1: 7, cell(2) + 7: 9}, rets={'1ECC': [a, c]}))
    for answer in (1, 2, 3, 0x7F, 0x81):                         # a tie of the two products (and one either side), the compare is signed
        for byte1 in (2, 3, 0x7F, 0x80):
            cases.append(B('21D7', b={0xCF46: 0, 0xCF47: byte1, cell(2): 0, cell(2) + 1: byte1, cell(2) + 7: 9}, rets={'1ECC': [answer, answer]}))
            cases.append(B('21D7', b={0xCF46: 0, 0xCF47: byte1, cell(2): 0, cell(2) + 1: byte1, cell(2) + 7: 9}, rets={'1ECC': [answer, answer + 1]}))
            cases.append(B('21D7', b={0xCF46: 0, 0xCF47: byte1, cell(2): 0, cell(2) + 1: byte1, cell(2) + 7: 9}, rets={'1ECC': [answer + 1, answer]}))
    for c0 in (0x62, 0x63, 0x64):                                # the score 0x63, 0x64 and 0x65 against the limit 0x64 with the second product below the first
        cases.append(B('21D7', b={0xCF46: 0, 0xCF47: 0, cell(2): c0, cell(2) + 1: 1, cell(2) + 7: 9}, rets={'1ECC': [1, 0xFF]}))
    for score_a, score_b in ((0x30, 0x30), (0x64, 0x64), (0x63, 0x63), (0x65, 0x65)):
        cases.append(B('21D7', b={0xCF46: 0, 0xCF47: 0, cell(2): score_a, cell(2) + 1: 0, cell(2) + 7: 9, cell(3): score_b, cell(3) + 1: 0, cell(3) + 7: 8}, rets={'1ECC': [1, 1, 1, 1]}))
    return cases


# ---------------------------------------------------------------- 0AB9:13B8 (T371): the signedness F366 got wrong

def _t371():
    spec = importlib.util.spec_from_file_location('t402_t371_check', ROOT / 'runs/T371/check.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# 4EBF's answers, in the order `13B8` asks them: the value of each available player, and again the value of the one kept (the routine's first ask is of the value, the second of the kept one)
VALUES_13B8 = [
    ('a kept 0xFFFD (-3) is replaced by a later 0 (the new value is zero-extended, the kept one sign-extended)', [0xFFFD, 0xFFFD, 0, 0] + [0] * 20),
    ('a value of 0x8000 replaces a kept 0x7FFF (zero-extended 32768 above 32767)', [0x7FFF, 0x7FFF, 0x8000, 0x8000] + [0] * 20),
    ('a kept 0x8000 (-32768) is replaced by 0x7FFF and by 0xFFFF', [0x8000, 0x8000, 0x7FFF, 0x7FFF, 0xFFFF, 0xFFFF] + [0] * 18),
    ('a tie keeps the earlier player', [5, 5, 5, 5, 5, 5] + [5] * 18),
    ('a kept 0xFFFF (-1) is replaced by 0, and a kept 0 by nothing below it', [0xFFFF, 0xFFFF, 0, 0, 0, 0] + [0] * 18),
]


def t371_problems(model=None):
    """T371's model of `13B8` against its machine code on the 4EBF answers of 0x8000 and above that show the mixed signedness (the new value zero-extended, the kept one sign-extended)."""
    t371 = _t371()
    problems = []
    for claim, values in VALUES_13B8:
        kind, state, args, vals = t371.named('best')
        vals = {'pos': [4] * 60, 'avail': [0] * 12, 'value': list(values)}
        problems += t371.problems_of(kind, state, args, vals, t371.MODEL if model is None else model, claim)
    return problems


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, frame, record, words, rows8, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, frame, record, words, rows8, rets)
        got = model.rule(name, regions, rows8, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, frame, record, words, rows8, rets in NAMED:
        out = machine(name, args, regions, frame, record, words, rows8, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'record': digest(out['record']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T402', 'what': 'the effects of the routine 0AB9:8663, 9FD0 and A8A0 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    problems = listing_problems() + named_problems() + comparison_problems() + t371_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T402 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
