#!/usr/bin/env python3
"""T378: the routine `0AB9:AEB8(side, cell, x)` (a cell of the table at `DS:CCEF` set up after a change of player): the listing it is run from, the rule against the record.

    python3 runs/T378/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the three tables, the answers of the callees), the record
    python3 runs/T378/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't378_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'AEB8'): ('seg_0AB9_17.asm', '412a30e7bf35962eebb55c9a07e8f0b80fc4f1756e5378ff2b3e0e6e8c8db728', 224),
}
CITED = [   # (file, address, the listing's text): every instruction of `AEB8` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_17.asm', 'AEB8', 'enter 0xa, 0'),
    ('seg_0AB9_17.asm', 'AEBC', 'imul di, word ptr [bp + 6], 0x19'),
    ('seg_0AB9_17.asm', 'AEC0', 'add di, 0xccef'),
    ('seg_0AB9_17.asm', 'AEC4', 'push ds'),
    ('seg_0AB9_17.asm', 'AEC5', 'pop es'),
    ('seg_0AB9_17.asm', 'AEC6', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_17.asm', 'AEC9', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_17.asm', 'AECC', 'push 3'),
    ('seg_0AB9_17.asm', 'AECE', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_17.asm', 'AED3', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_17.asm', 'AED7', 'add di, ax'),
    ('seg_0AB9_17.asm', 'AED9', 'add di, 0xb'),
    ('seg_0AB9_17.asm', 'AEDD', 'push es'),
    ('seg_0AB9_17.asm', 'AEDE', 'push di'),
    ('seg_0AB9_17.asm', 'AEDF', 'call far 232A:00D5'),
    ('seg_0AB9_17.asm', 'AEE4', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AEE7', 'cwde'),
    ('seg_0AB9_17.asm', 'AEE8', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'AEEA', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'AEEC', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_17.asm', 'AEF0', 'call far 1B55:0E7A'),
    ('seg_0AB9_17.asm', 'AEF5', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_17.asm', 'AEF8', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_17.asm', 'AEFC', 'je 0xaf01'),
    ('seg_0AB9_17.asm', 'AEFE', 'jmp 0xaf82'),
    ('seg_0AB9_17.asm', 'AF01', 'call far 232A:022E'),
    ('seg_0AB9_17.asm', 'AF06', 'cmp byte ptr [bp + 8], 0'),
    ('seg_0AB9_17.asm', 'AF0A', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'AF0C', 'jne 0xaf0f'),
    ('seg_0AB9_17.asm', 'AF0E', 'inc ax'),
    ('seg_0AB9_17.asm', 'AF0F', 'cwde'),
    ('seg_0AB9_17.asm', 'AF10', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'AF12', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'AF14', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_17.asm', 'AF18', 'call far 1B55:0E7A'),
    ('seg_0AB9_17.asm', 'AF1D', 'or al, al'),
    ('seg_0AB9_17.asm', 'AF1F', 'je 0xaf62'),
    ('seg_0AB9_17.asm', 'AF21', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_17.asm', 'AF26', 'jne 0xaf62'),
    ('seg_0AB9_17.asm', 'AF28', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AF2B', 'cwde'),
    ('seg_0AB9_17.asm', 'AF2C', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'AF2E', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_17.asm', 'AF32', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'AF34', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'AF36', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'AF39', 'sub ax, dx'),
    ('seg_0AB9_17.asm', 'AF3B', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'AF3D', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'AF3F', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AF42', 'cwde'),
    ('seg_0AB9_17.asm', 'AF43', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'AF45', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'AF47', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_17.asm', 'AF4C', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'AF50', 'add di, ax'),
    ('seg_0AB9_17.asm', 'AF52', 'add di, dx'),
    ('seg_0AB9_17.asm', 'AF54', 'push word ptr es:[di - 0x40]'),
    ('seg_0AB9_17.asm', 'AF58', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AF5B', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_17.asm', 'AF5F', 'call 0xadd0'),
    ('seg_0AB9_17.asm', 'AF62', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AF65', 'push ax'),
    ('seg_0AB9_17.asm', 'AF66', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AF69', 'cwde'),
    ('seg_0AB9_17.asm', 'AF6A', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'AF6C', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_17.asm', 'AF70', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'AF72', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'AF74', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'AF77', 'sub ax, dx'),
    ('seg_0AB9_17.asm', 'AF79', 'push ax'),
    ('seg_0AB9_17.asm', 'AF7A', 'push word ptr [bp + 4]'),
    ('seg_0AB9_17.asm', 'AF7D', 'push 0'),
    ('seg_0AB9_17.asm', 'AF7F', 'call 0x10f94'),
    ('seg_0AB9_17.asm', 'AF82', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AF85', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_17.asm', 'AF89', 'cmp ax, word ptr [0xd2e]'),
    ('seg_0AB9_17.asm', 'AF8D', 'jne 0xaf97'),
    ('seg_0AB9_17.asm', 'AF8F', 'mov ax, word ptr [0xd32]'),
    ('seg_0AB9_17.asm', 'AF92', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_17.asm', 'AF95', 'jmp 0xafa1'),
    ('seg_0AB9_17.asm', 'AF97', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AF9A', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_17.asm', 'AF9E', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_17.asm', 'AFA1', 'push word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'AFA4', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AFA7', 'push es'),
    ('seg_0AB9_17.asm', 'AFA8', 'push di'),
    ('seg_0AB9_17.asm', 'AFA9', 'push cs'),
    ('seg_0AB9_17.asm', 'AFAA', 'call 0x8663'),
    ('seg_0AB9_17.asm', 'AFAD', 'push 1'),
    ('seg_0AB9_17.asm', 'AFAF', 'push 1'),
    ('seg_0AB9_17.asm', 'AFB1', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AFB4', 'push es'),
    ('seg_0AB9_17.asm', 'AFB5', 'push di'),
    ('seg_0AB9_17.asm', 'AFB6', 'push cs'),
    ('seg_0AB9_17.asm', 'AFB7', 'call 0x67d0'),
    ('seg_0AB9_17.asm', 'AFBA', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_17.asm', 'AFBE', 'jne 0xb005'),
    ('seg_0AB9_17.asm', 'AFC0', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AFC3', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_17.asm', 'AFC8', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_17.asm', 'AFCC', 'add di, ax'),
    ('seg_0AB9_17.asm', 'AFCE', 'mov byte ptr es:[di + 0xa], 0'),
    ('seg_0AB9_17.asm', 'AFD3', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'AFD6', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_17.asm', 'AFDA', 'call far 1B55:53FB'),
    ('seg_0AB9_17.asm', 'AFDF', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AFE2', 'cwde'),
    ('seg_0AB9_17.asm', 'AFE3', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'AFE5', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_17.asm', 'AFE9', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'AFEB', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'AFED', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'AFF0', 'sub ax, dx'),
    ('seg_0AB9_17.asm', 'AFF2', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'AFF4', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'AFF6', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'AFF9', 'cwde'),
    ('seg_0AB9_17.asm', 'AFFA', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'AFFD', 'add di, dx'),
    ('seg_0AB9_17.asm', 'AFFF', 'mov word ptr [di - 0x2eba], 0x2747'),
    ('seg_0AB9_17.asm', 'B005', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B008', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_17.asm', 'B00C', 'call far 1998:186C'),
    ('seg_0AB9_17.asm', 'B011', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B014', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_17.asm', 'B018', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'B01B', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'B01F', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B021', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_17.asm', 'B026', 'jne 0xb049'),
    ('seg_0AB9_17.asm', 'B028', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_17.asm', 'B02D', 'je 0xb049'),
    ('seg_0AB9_17.asm', 'B02F', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'B032', 'cwde'),
    ('seg_0AB9_17.asm', 'B033', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B035', 'cmp byte ptr [di - 0x2922], 0'),
    ('seg_0AB9_17.asm', 'B03A', 'jne 0xb049'),
    ('seg_0AB9_17.asm', 'B03C', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'B03F', 'cwde'),
    ('seg_0AB9_17.asm', 'B040', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B042', 'mov byte ptr [di - 0x2922], 1'),
    ('seg_0AB9_17.asm', 'B047', 'jmp 0xb053'),
    ('seg_0AB9_17.asm', 'B049', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_17.asm', 'B04C', 'cwde'),
    ('seg_0AB9_17.asm', 'B04D', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B04F', 'dec byte ptr [di - 0x2920]'),
    ('seg_0AB9_17.asm', 'B053', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_17.asm', 'B056', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B059', 'mov word ptr es:[di + 2], ax'),
    ('seg_0AB9_17.asm', 'B05D', 'xor ax, ax'),
    ('seg_0AB9_17.asm', 'B05F', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_17.asm', 'B062', 'mov byte ptr [bp - 4], 0'),
    ('seg_0AB9_17.asm', 'B066', 'jmp 0xb06b'),
    ('seg_0AB9_17.asm', 'B068', 'inc byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B06B', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B06E', 'cwde'),
    ('seg_0AB9_17.asm', 'B06F', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B071', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B073', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_17.asm', 'B077', 'call far 1B55:0E7A'),
    ('seg_0AB9_17.asm', 'B07C', 'or al, al'),
    ('seg_0AB9_17.asm', 'B07E', 'je 0xb0c0'),
    ('seg_0AB9_17.asm', 'B080', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B083', 'cwde'),
    ('seg_0AB9_17.asm', 'B084', 'imul di, ax, 0xa'),
    ('seg_0AB9_17.asm', 'B087', 'push word ptr [di - 0x30a2]'),
    ('seg_0AB9_17.asm', 'B08B', 'call far 1B55:4F89'),
    ('seg_0AB9_17.asm', 'B090', 'or al, al'),
    ('seg_0AB9_17.asm', 'B092', 'je 0xb0c0'),
    ('seg_0AB9_17.asm', 'B094', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B097', 'cwde'),
    ('seg_0AB9_17.asm', 'B098', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B09A', 'mov byte ptr [bp + di - 6], 1'),
    ('seg_0AB9_17.asm', 'B09E', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B0A1', 'cwde'),
    ('seg_0AB9_17.asm', 'B0A2', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B0A4', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B0A6', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_17.asm', 'B0AB', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'B0AF', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B0B1', 'mov dx, word ptr es:[di - 0x3e]'),
    ('seg_0AB9_17.asm', 'B0B5', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B0B8', 'cwde'),
    ('seg_0AB9_17.asm', 'B0B9', 'imul di, ax, 0xa'),
    ('seg_0AB9_17.asm', 'B0BC', 'mov word ptr [di - 0x30a2], dx'),
    ('seg_0AB9_17.asm', 'B0C0', 'cmp byte ptr [bp - 4], 1'),
    ('seg_0AB9_17.asm', 'B0C4', 'jne 0xb068'),
    ('seg_0AB9_17.asm', 'B0C6', 'call 0x1164f'),
    ('seg_0AB9_17.asm', 'B0C9', 'mov byte ptr [bp - 4], 0'),
    ('seg_0AB9_17.asm', 'B0CD', 'jmp 0xb0d2'),
    ('seg_0AB9_17.asm', 'B0CF', 'inc byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B0D2', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B0D5', 'cwde'),
    ('seg_0AB9_17.asm', 'B0D6', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B0D8', 'cmp byte ptr [bp + di - 6], 0'),
    ('seg_0AB9_17.asm', 'B0DC', 'je 0xb0eb'),
    ('seg_0AB9_17.asm', 'B0DE', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B0E1', 'cwde'),
    ('seg_0AB9_17.asm', 'B0E2', 'imul di, ax, 0xa'),
    ('seg_0AB9_17.asm', 'B0E5', 'xor ax, ax'),
    ('seg_0AB9_17.asm', 'B0E7', 'mov word ptr [di - 0x30a2], ax'),
    ('seg_0AB9_17.asm', 'B0EB', 'cmp byte ptr [bp - 4], 1'),
    ('seg_0AB9_17.asm', 'B0EF', 'jne 0xb0cf'),
    ('seg_0AB9_17.asm', 'B0F1', 'leave'),
    ('seg_0AB9_17.asm', 'B0F2', 'ret 6'),
    ('seg_232A_01.asm', '00F5', 'retf 6'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
    ('seg_232A_01.asm', '023F', 'retf'),
    ('seg_0AB9_17.asm', 'AEB5', 'ret 4'),
    ('seg_0AB9_02.asm', '0FFD', 'ret 8'),
    ('seg_0AB9_14.asm', '86E6', 'retf 6'),
    ('seg_0AB9_11.asm', '6846', 'retf 8'),
    ('seg_1B55_08.asm', '54A3', 'retf 2'),
    ('seg_1998_03.asm', '1894', 'retf 2'),
    ('seg_1B55_08.asm', '5008', 'retf 2'),
    ('seg_0AB9_03.asm', '199F', 'ret'),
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
    """(routine, args, regions, clubs, rows8, rows15, rets)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    side, cell = rng.choice([0, 1]), rng.randrange(4, 0x15)
    regions[0x0D56] = bytearray(rng.randrange(4) for _ in range(2))
    regions[0xD6DC][0xD6E4 - 0xD6DC], regions[0xD6DC][0xD6E4 - 0xD6DC + 1] = rng.randrange(2, 0x70), 0
    regions[0xD6DC][0xD6E6 - 0xD6DC], regions[0xD6DC][0xD6E6 - 0xD6DC + 1] = rng.randrange(2, 0x70), 0
    regions[0xD6DC][1] = rng.choice([0, 1])                                  # DS:D6DD
    regions[0xD6DC][2] = rng.choice([0, 0, 1])                               # DS:D6DE
    regions[0xD6DC][3] = rng.choice([0, 0, 1])                               # DS:D6DF
    regions[0xD070][4] = rng.choice([0, 0, 1])                               # DS:D074
    where = 0xCCEF + 0x19 * cell - 0xCCE0
    who = rng.choice([0, 1, 2, rng.randrange(0x200)])
    regions[0xCCE0][where + 0xE], regions[0xCCE0][where + 0xF] = who & 0xFF, who >> 8
    if rng.random() < 0.5:                                                   # the cell's word +2 equals DS:D2E
        regions[0x0D2C][2], regions[0x0D2C][3] = regions[0xCCE0][where + 2], regions[0xCCE0][where + 3]
    for k in range(2):
        v = rng.choice([0, 1, 5, rng.randrange(0x10000)])
        off = 0xCF5E - 0xCF50 + 10 * k
        regions[0xCF50][off], regions[0xCF50][off + 1] = v & 0xFF, v >> 8
    clubs = bytes(rng.randrange(256) for _ in range(0x2000))
    rows8 = bytes(rng.choice([0, 0, 1, rng.randrange(256)]) for _ in range(0x2000))
    rows15 = bytes(rng.randrange(256) for _ in range(0x2000))
    rets = {'0E7A': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(4)], '4F89': [rng.choice([0, 1, 0x100]) for _ in range(2)]}
    return 'AEB8', [side, cell, rng.randrange(0x10000)], {lo: bytes(raw) for lo, raw in regions.items()}, clubs, rows8, rows15, rets


SCENE = []


def machine(name, args, regions, clubs, rows8, rows15, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, clubs, rows8, rows15, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls'] or want['seen'] != got['seen'] or not want['balanced']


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
    for name, args, regions, clubs, rows8, rows15, rets in cases:
        want = machine(name, args, regions, clubs, rows8, rows15, rets)
        try:
            got = model.rule(args, regions, clubs, rows8, rows15, rets)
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


def wtable(words, size=0x2000):
    """A table of `size` bytes with the given words {offset: value}."""
    raw = bytearray(size)
    for k, v in words.items():
        raw[k], raw[k + 1] = v & 0xFF, v >> 8
    return bytes(raw)


CLUB = 5                      # the club row's number the named calls give both sides (DS:D6E4 and D6E6)
CELL = 0xCCEF + 0x19 * 8      # the cell 8's record


def N(claim, side=0, cell=8, x=0x1234, b=None, w=None, clubs=None, rows8=None, rows15=None, rets=None):
    """The named call: `side`, `cell`, `x` the words pushed, `b` / `w` the bytes / words of the data windows, `clubs` {offset: word} of the club rows, `rows8` / `rows15` {offset: byte}."""
    return (claim, 'AEB8', [side, cell, x], state(b, {0xD6E4: CLUB, 0xD6E6: CLUB + 1, **(w or {})}), wtable(clubs or {}), table(rows8 or {}), table(rows15 or {}), rets or {})


NAMED = [   # (claim, routine, args, regions, clubs, rows8, rows15, rets)
    N('AEB8: the flag 0E7A(the side\'s club) false: 00D5(3, the 15-byte row of the cell\'s player + 0xB), 022E, 0E7A(other club), 0F94(side, cell - DS:0D56 + side, x, 0), 8663, 67D0, 53FB, 186C, the two 0E7A of the loop, 164F'),
    N('AEB8: the flag true skips 022E, 0F94, 53FB and the 0x2747 mark', rets={'0E7A': [1]}),
    N('AEB8: the other club\'s 0E7A true and DS:D074 0: ADD0(the club row word at 2 (cell - DS:0D56 + side) - 0x40, the cell\'s player)', w={CELL + 0xE: 7}, clubs={62 * CLUB + 2 * 8 - 0x40: 0x0ABC}, rets={'0E7A': [0, 1]}),
    N('AEB8: ... DS:D074 non-zero skips ADD0', b={0xD074: 1}, rets={'0E7A': [0, 1]}),
    N('AEB8: the flag false: the byte +0xA of the player\'s 15-byte row := 0 and DS:D146 + 0x28 side + 2 index := 0x2747', w={CELL + 0xE: 3}, rows15={3 * 15 + 0xA: 0xFF}),
    N('AEB8: the cell\'s word +2 equal to DS:0D2E becomes DS:0D32 at the end; else it is kept', w={CELL + 2: 0x1111, 0xD2E: 0x1111, 0xD32: 0x2222}),
    N('AEB8: the player\'s 8-byte row byte +7 zero, DS:D6DD non-zero and DS:D6DE + side zero: it is set to 1', w={CELL + 0xE: 4}, b={0xD6DD: 1}),
    N('AEB8: otherwise DS:D6E0 + side is decremented', w={CELL + 0xE: 4}, b={0xD6DD: 0, 0xD6E0: 5}, side=0),
    N('AEB8: the loop over the two sides: 4F89(the word DS:CF5E + 10 club) true: the word := the club row\'s first word, then 164F, then the words are cleared', w={0xCF5E: 0x0123, 0xCF68: 0x0456}, clubs={62 * CLUB - 0x3E: 0x0777, 62 * (CLUB + 1) - 0x3E: 0x0888}, rets={'0E7A': [0, 0, 1, 1], '4F89': [1, 1]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for side in (0, 1):
        for flag in (0, 1, 0x100):
            for other in (0, 1, 0x100):
                for d074 in (0, 1):
                    cases.append(B(side=side, b={0xD074: d074}, w={CELL + 0xE: 3}, rets={'0E7A': [flag, other]}))
    for rows7 in (0, 1):
        for d6dd in (0, 1):
            for d6de in (0, 1):
                for side in (0, 1):
                    cases.append(B(side=side, w={CELL + 0xE: 4}, rows8={4 * 8 + 7: rows7}, b={0xD6DD: d6dd, 0xD6DE + side: d6de, 0xD6E0 + side: 0}))
    for equal in (0, 1):
        cases.append(B(w={CELL + 2: 0x1111, 0xD2E: 0x1111 if equal else 0x1112, 0xD32: 0x2222}))
    for ans in (0, 1, 0x100):
        for ret4 in (0, 1, 0x100):
            cases.append(B(w={0xCF5E: 5, 0xCF68: 6}, rets={'0E7A': [0, 0, ans, ans], '4F89': [ret4, ret4]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, clubs, rows8, rows15, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, clubs, rows8, rows15, rets)
        got = model.rule(args, regions, clubs, rows8, rows15, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, clubs, rows8, rows15, rets in NAMED:
        out = machine(name, args, regions, clubs, rows8, rows15, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']), 'seen': out['seen'],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T378', 'what': 'the effects of the routine 0AB9:AEB8 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T378 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
