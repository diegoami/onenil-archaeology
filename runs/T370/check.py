#!/usr/bin/env python3
"""T370: three small routines of segment 0AB9 (`8663`, `9FD0`, `A8A0`): the listings they are run from, the rules against the record.

    python3 runs/T370/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the memory the far pointers reach, the parent's frame, the answers of the callees), the record
    python3 runs/T370/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't370_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '8663'): ('seg_0AB9_14.asm', 'c142d00cf3eebc796917e3180198a3ac53e127ff9194be1b9ee1bcd41ed23814', 55),
    ('0AB9', '9FD0'): ('seg_0AB9_15.asm', 'ad83492e09f43f53eeba63d1453e432e6945750d7a8c4794a9b72bf54c159d53', 68),
    ('0AB9', 'A8A0'): ('seg_0AB9_16.asm', '0f6d7bf9505b10f6a5ae973917d0b45b3befd9b5ebe21d3ca8c7f69200829ddb', 65),
}
CITED = [   # (file, address, the listing's text): every instruction of the routines and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_14.asm', '8663', 'push bp'),
    ('seg_0AB9_14.asm', '8664', 'mov bp, sp'),
    ('seg_0AB9_14.asm', '8666', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_14.asm', '8669', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '866C', 'push es'),
    ('seg_0AB9_14.asm', '866D', 'push di'),
    ('seg_0AB9_14.asm', '866E', 'push cs'),
    ('seg_0AB9_14.asm', '866F', 'call 0x8599'),
    ('seg_0AB9_14.asm', '8672', 'mov ax, word ptr [0xd32]'),
    ('seg_0AB9_14.asm', '8675', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '8678', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_14.asm', '867B', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_14.asm', '867E', 'mov word ptr es:[di + 2], ax'),
    ('seg_0AB9_14.asm', '8682', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '8686', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8688', 'push ax'),
    ('seg_0AB9_14.asm', '8689', 'call 0x10000'),
    ('seg_0AB9_14.asm', '868C', 'or al, al'),
    ('seg_0AB9_14.asm', '868E', 'je 0x86a9'),
    ('seg_0AB9_14.asm', '8690', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '8693', 'push es'),
    ('seg_0AB9_14.asm', '8694', 'push di'),
    ('seg_0AB9_14.asm', '8695', 'push cs'),
    ('seg_0AB9_14.asm', '8696', 'call 0x1cbb'),
    ('seg_0AB9_14.asm', '8699', 'cwde'),
    ('seg_0AB9_14.asm', '869A', 'mov di, ax'),
    ('seg_0AB9_14.asm', '869C', 'mov al, byte ptr [di - 0x2f36]'),
    ('seg_0AB9_14.asm', '86A0', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '86A3', 'mov byte ptr es:[di + 5], al'),
    ('seg_0AB9_14.asm', '86A7', 'jmp 0x86c0'),
    ('seg_0AB9_14.asm', '86A9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '86AC', 'push es'),
    ('seg_0AB9_14.asm', '86AD', 'push di'),
    ('seg_0AB9_14.asm', '86AE', 'push cs'),
    ('seg_0AB9_14.asm', '86AF', 'call 0x1cbb'),
    ('seg_0AB9_14.asm', '86B2', 'cwde'),
    ('seg_0AB9_14.asm', '86B3', 'mov di, ax'),
    ('seg_0AB9_14.asm', '86B5', 'mov al, byte ptr [di - 0x2f38]'),
    ('seg_0AB9_14.asm', '86B9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '86BC', 'mov byte ptr es:[di + 5], al'),
    ('seg_0AB9_14.asm', '86C0', 'mov ax, word ptr [0xd2c]'),
    ('seg_0AB9_14.asm', '86C3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_14.asm', '86C6', 'mov word ptr es:[di + 0xc], ax'),
    ('seg_0AB9_14.asm', '86CA', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '86CC', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_14.asm', '86D0', 'mov byte ptr es:[di + 0x11], 0'),
    ('seg_0AB9_14.asm', '86D5', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '86D7', 'mov word ptr es:[di + 0x17], ax'),
    ('seg_0AB9_14.asm', '86DB', 'mov byte ptr es:[di + 6], 0'),
    ('seg_0AB9_14.asm', '86E0', 'mov byte ptr es:[di + 0x10], 5'),
    ('seg_0AB9_14.asm', '86E5', 'leave'),
    ('seg_0AB9_14.asm', '86E6', 'retf 6'),
    ('seg_0AB9_15.asm', '9FD0', 'enter 6, 0'),
    ('seg_0AB9_15.asm', '9FD4', 'mov di, 0x3d72'),
    ('seg_0AB9_15.asm', '9FD7', 'push ds'),
    ('seg_0AB9_15.asm', '9FD8', 'push di'),
    ('seg_0AB9_15.asm', '9FD9', 'mov di, 0xdd5c'),
    ('seg_0AB9_15.asm', '9FDC', 'push ds'),
    ('seg_0AB9_15.asm', '9FDD', 'push di'),
    ('seg_0AB9_15.asm', '9FDE', 'call far 232A:052F'),
    ('seg_0AB9_15.asm', '9FE3', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_15.asm', '9FE8', 'jmp 0x9fed'),
    ('seg_0AB9_15.asm', '9FEA', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', '9FED', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', '9FF0', 'shl ax, 1'),
    ('seg_0AB9_15.asm', '9FF2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_15.asm', '9FF5', 'add di, ax'),
    ('seg_0AB9_15.asm', '9FF7', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_15.asm', '9FFB', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', '9FFE', 'inc ax'),
    ('seg_0AB9_15.asm', '9FFF', 'push ax'),
    ('seg_0AB9_15.asm', 'A000', 'push 0x3c'),
    ('seg_0AB9_15.asm', 'A002', 'call far 1B55:1FF1'),
    ('seg_0AB9_15.asm', 'A007', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_15.asm', 'A00B', 'jne 0x9fea'),
    ('seg_0AB9_15.asm', 'A00D', 'mov word ptr [bp - 2], 0xc'),
    ('seg_0AB9_15.asm', 'A012', 'jmp 0xa017'),
    ('seg_0AB9_15.asm', 'A014', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', 'A017', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', 'A01A', 'shl ax, 1'),
    ('seg_0AB9_15.asm', 'A01C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_15.asm', 'A01F', 'add di, ax'),
    ('seg_0AB9_15.asm', 'A021', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_15.asm', 'A025', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', 'A028', 'inc ax'),
    ('seg_0AB9_15.asm', 'A029', 'inc ax'),
    ('seg_0AB9_15.asm', 'A02A', 'push ax'),
    ('seg_0AB9_15.asm', 'A02B', 'push 0x3c'),
    ('seg_0AB9_15.asm', 'A02D', 'call far 1B55:1FF1'),
    ('seg_0AB9_15.asm', 'A032', 'cmp word ptr [bp - 2], 0xe'),
    ('seg_0AB9_15.asm', 'A036', 'jne 0xa014'),
    ('seg_0AB9_15.asm', 'A038', 'mov word ptr [bp - 2], 0xf'),
    ('seg_0AB9_15.asm', 'A03D', 'jmp 0xa042'),
    ('seg_0AB9_15.asm', 'A03F', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', 'A042', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', 'A045', 'shl ax, 1'),
    ('seg_0AB9_15.asm', 'A047', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_15.asm', 'A04A', 'add di, ax'),
    ('seg_0AB9_15.asm', 'A04C', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_15.asm', 'A050', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_15.asm', 'A053', 'add ax, 3'),
    ('seg_0AB9_15.asm', 'A056', 'push ax'),
    ('seg_0AB9_15.asm', 'A057', 'push 0x3c'),
    ('seg_0AB9_15.asm', 'A059', 'call far 1B55:1FF1'),
    ('seg_0AB9_15.asm', 'A05E', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_0AB9_15.asm', 'A062', 'jne 0xa03f'),
    ('seg_0AB9_15.asm', 'A064', 'leave'),
    ('seg_0AB9_15.asm', 'A065', 'retf 4'),
    ('seg_0AB9_16.asm', 'A8A0', 'enter 4, 0'),
    ('seg_0AB9_16.asm', 'A8A4', 'call far 1998:0B76'),
    ('seg_0AB9_16.asm', 'A8A9', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_16.asm', 'A8AC', 'mov ax, 0xc'),
    ('seg_0AB9_16.asm', 'A8AF', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A8B2', 'jbe 0xa8b7'),
    ('seg_0AB9_16.asm', 'A8B4', 'jmp 0xa947'),
    ('seg_0AB9_16.asm', 'A8B7', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_16.asm', 'A8BA', 'jmp 0xa8bf'),
    ('seg_0AB9_16.asm', 'A8BC', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A8BF', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A8C2', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_0AB9_16.asm', 'A8C6', 'cwde'),
    ('seg_0AB9_16.asm', 'A8C7', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A8C9', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_16.asm', 'A8CD', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A8CF', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'A8D1', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A8D4', 'mov ax, word ptr ss:[di + 8]'),
    ('seg_0AB9_16.asm', 'A8D8', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'A8DA', 'imul di, ax, 0x19'),
    ('seg_0AB9_16.asm', 'A8DD', 'mov dx, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'A8E1', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A8E4', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A8E6', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A8E9', 'les di, ptr ss:[di + 0xa]'),
    ('seg_0AB9_16.asm', 'A8ED', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A8EF', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A8F3', 'cmp ax, dx'),
    ('seg_0AB9_16.asm', 'A8F5', 'je 0xa93c'),
    ('seg_0AB9_16.asm', 'A8F7', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A8FA', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A8FC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A8FF', 'les di, ptr ss:[di + 0xa]'),
    ('seg_0AB9_16.asm', 'A903', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A905', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A909', 'call far 1B55:4F89'),
    ('seg_0AB9_16.asm', 'A90E', 'or al, al'),
    ('seg_0AB9_16.asm', 'A910', 'jne 0xa93c'),
    ('seg_0AB9_16.asm', 'A912', 'mov dl, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A915', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A918', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A91A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A91D', 'les di, ptr ss:[di + 0xa]'),
    ('seg_0AB9_16.asm', 'A921', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A923', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A927', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'A92A', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'A92E', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A930', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_16.asm', 'A934', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A936', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A938', 'mov byte ptr [di - 0x2f8a], dl'),
    ('seg_0AB9_16.asm', 'A93C', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A93F', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A942', 'je 0xa947'),
    ('seg_0AB9_16.asm', 'A944', 'jmp 0xa8bc'),
    ('seg_0AB9_16.asm', 'A947', 'leave'),
    ('seg_0AB9_16.asm', 'A948', 'ret 2'),
    ('seg_0AB9_14.asm', '8660', 'retf 6'),
    ('seg_0AB9_01.asm', '001D', 'ret 2'),
    ('seg_0AB9_03.asm', '1CD3', 'retf 4'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_1B55_04.asm', '20AE', 'retf 6'),
    ('seg_1998_02.asm', '0B99', 'retf'),
    ('seg_1B55_08.asm', '5008', 'retf 2'),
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


REC, WORDS = ORACLE.REC_SEG, ORACLE.WORDS_SEG
FP = 0x8000                  # the parent's frame pointer the named calls of `A8A0` give


def frame_of(side=0, word=8, at=0):
    """The parent's frame bytes `A8A0` reads, from its pointer: the byte +6, the word +8, the pointer +0xA (offset) and +0xC (segment)."""
    raw = bytearray(ORACLE.FRAME[1])
    raw[6] = side
    raw[8], raw[9] = word & 0xFF, word >> 8
    raw[0xA], raw[0xB] = at & 0xFF, at >> 8
    raw[0xC], raw[0xD] = WORDS & 0xFF, WORDS >> 8
    return bytes(raw)


def byte_at(regions, a):
    """The byte of the data windows at the address `a`."""
    for lo, raw in regions.items():
        if lo <= a < lo + len(raw):
            return raw[a - lo]
    raise IndexError(a)


def random_case(rng):
    """(routine, args, regions, frame, record, words, rows8, rets)."""
    which = rng.choice(['8663', '9FD0', 'A8A0'])
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    record = bytes(rng.randrange(256) for _ in range(0x40))
    words = bytearray(0x2000)
    for k in range(0, 0x100, 2):
        v = rng.choice([0, 1, 2, rng.randrange(0x400)])
        words[k], words[k + 1] = v & 0xFF, v >> 8
    rows8 = bytes(rng.randrange(256) for _ in range(0x2000))
    frame = bytes(ORACLE.FRAME[1])
    rets = {}
    if which == '8663':
        args = [rng.randrange(0x10000), REC, rng.randrange(0x20)]
        rets = {'0000': [rng.choice([0, 1, 0x100, 0x101])], '1CBB': [rng.choice([0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x17F, rng.randrange(0x10000)])]}
    elif which == '9FD0':
        args = [WORDS, rng.randrange(0x40)]
    else:
        args = [FP]
        side, word, at = rng.choice([0, 1]), rng.choice([rng.randrange(4, 0x14), 0x100 + rng.randrange(4, 0x14)]), rng.choice([2 * rng.randrange(0x20), 0x100 + 2 * rng.randrange(0x20)])
        regions[0x0D56] = bytearray(rng.randrange(4) for _ in range(2))
        frame = frame_of(side, word, at)
        for k in range(at, at + 0x30, 2):
            words[k], words[k + 1] = rng.choice([0, 1, 2]), rng.randrange(4)
        cell = 0xCCFD + 0x19 * (word - regions[0x0D56][side])
        if rng.random() < 0.6:
            for i in range(0xC, 0x15):
                if rng.random() < 0.3:
                    v = byte_at(regions, cell) | byte_at(regions, cell + 1) << 8
                    words[at + 2 * i - 2], words[at + 2 * i - 1] = v & 0xFF, v >> 8
        rets = {'0B76': [rng.choice([0xB, 0xC, 0xC, 0xD, 0x10, 0x14])], '4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(10)]}
    return which, args, {lo: bytes(raw) for lo, raw in regions.items()}, frame, record, bytes(words), rows8, rets


SCENE = []


def machine(name, args, regions, frame, record, words, rows8, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, frame, record, words, rows8, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['record'] != got['record'] or want['calls'] != got['calls'] or not want['balanced']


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
            got = model.rule(name, args, regions, frame, record, words, rows8, rets)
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


def wtable(words, at=0):
    """A table of words (at the offset `at` in the words' memory)."""
    raw = bytearray(0x2000)
    for i, v in enumerate(words):
        raw[at + 2 * i], raw[at + 2 * i + 1] = v & 0xFF, v >> 8
    return bytes(raw)


def N8663(claim, who=5, at=0x10, b=None, w=None, record=None, rets=None):
    return (claim, '8663', [who, REC, at], state(b, w), bytes(ORACLE.FRAME[1]), table(record or {}, 0x40), bytes(0x2000), bytes(0x2000), rets or {})


def N9FD0(claim, at=0x10, words=()):
    return (claim, '9FD0', [WORDS, at], state(), bytes(ORACLE.FRAME[1]), bytes(0x40), wtable(words, at), bytes(0x2000), {})


def NA8A0(claim, side=0, word=8, at=0x10, words=(), b=None, w=None, rows=None, rets=None):
    """`words` the list's words from the word 0xC on (the list at offset `at`), `b` / `w` the data windows' bytes / words, `rows` {offset: byte} of the 8-byte rows."""
    raw = bytearray(0x2000)
    for i, v in enumerate(words):
        raw[at + 2 * (0xC + i) - 2], raw[at + 2 * (0xC + i) - 1] = v & 0xFF, v >> 8
    return (claim, 'A8A0', [FP], state(b, w), frame_of(side, word, at), bytes(0x40), bytes(raw), table(rows or {}), rets or {})


def cell(n):
    return 0xCCFD + 0x19 * n


NAMED = [   # (claim, routine, args, regions, frame, record, words, rows8, rets)
    N8663('8663: 8599(word, record pointer); the word DS:0D32 into the record at +0 and +2; 0000(the byte +7); 1CBB(record pointer)'),
    N8663('8663: the byte +7 non-zero: 0000 answers non-zero: the byte +5 is DS:[D0CA + 1CBB\'s signed byte]', record={7: 9}, rets={'0000': [1], '1CBB': [2]}, b={0xD0CA + 2: 0x55, 0xD0C8 + 2: 0x66}),
    N8663('8663: 0000 answering 0: the byte +5 is DS:[D0C8 + the signed byte]', rets={'0000': [0], '1CBB': [0xFF]}, b={0xD0C8 - 1: 0x77, 0xD0CA - 1: 0x88}),
    N8663('8663: the word DS:0D2C into +0xC; +0x14, +0x15, +0x11, +0x17, +0x18, +6 cleared; +0x10 := 5', w={0xD2C: 0x1234, 0xD32: 0x5678}, record={k: 0xEE for k in range(0x10, 0x20)}),
    N9FD0('9FD0: the string 052F(DS:3D72, DS:DD5C), then 1FF1(word i, i + 1, 0x3C) for i = 1 ... 0xB, i + 2 for 0xC ... 0xE, i + 3 for 0xF ... 0x14', words=[0x100 + k for k in range(20)]),
    NA8A0('A8A0: 0B76 below 0xC ends the routine at once', rets={'0B76': [0xB]}),
    NA8A0('A8A0: the word i = 0xC differs from the cell word and 4F89 is false: DS:D076 + the row byte +7 := 0xC', words=[0x20], b={0xD56: 0, 0xD57: 1}, rows={0x20 * 8 + 7: 3}, rets={'0B76': [0xC], '4F89': [0]}),
    NA8A0('A8A0: a word equal to the cell word (DS:CCFD + 0x19 (word - DS:0D56 + side)) is skipped without 4F89', words=[0x0777], w={cell(8): 0x0777}, rets={'0B76': [0xC]}),
    NA8A0('A8A0: 4F89 true skips the entry', words=[0x20], rows={0x20 * 8 + 7: 3}, rets={'0B76': [0xC], '4F89': [1]}),
    NA8A0('A8A0: the loop runs from 0xC to the count (inclusive)', words=[0x21, 0x22, 0x23], rows={0x21 * 8 + 7: 1, 0x22 * 8 + 7: 2, 0x23 * 8 + 7: 3}, rets={'0B76': [0xE]}),
    NA8A0('A8A0: the side picks the byte DS:0D56 + side taken from the frame word', side=1, words=[0x20], b={0xD56: 0, 0xD57: 2}, w={cell(6): 0x0020}, rets={'0B76': [0xC]}),
]


def B8(**kw):
    return N8663('b', **kw)[1:]


def BA(**kw):
    return NA8A0('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for ans in (0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x17F, 0x180):
        for flag in (0, 1, 0x100, 0x101):
            cases.append(B8(rets={'0000': [flag], '1CBB': [ans]}, b={0xD0C8 + k: (k + 0x21) & 0xFF for k in range(-8, 8)}))
    for count in (0xA, 0xB, 0xC, 0xD, 0x10):
        cases.append(BA(words=[0x20, 0x21, 0x22, 0x23, 0x24], rows={0x20 * 8 + 7: 1, 0x21 * 8 + 7: 2, 0x22 * 8 + 7: 3, 0x23 * 8 + 7: 4, 0x24 * 8 + 7: 5}, rets={'0B76': [count]}))
    for side in (0, 1):
        for word in (4, 8, 0x13):
            cases.append(BA(side=side, word=word, words=[0x20], rets={'0B76': [0xC]}, rows={0x20 * 8 + 7: 9}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, frame, record, words, rows8, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, frame, record, words, rows8, rets)
        got = model.rule(name, args, regions, frame, record, words, rows8, rets)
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
    return {'task': 'T370', 'what': 'the effects of the routine 0AB9:8663, 9FD0 and A8A0 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T370 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
