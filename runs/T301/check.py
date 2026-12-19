#!/usr/bin/env python3
"""T301: the match engine's post-match rating update `1998:0F06`, `10CA`, `0F7E`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T301/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the three), the rule against the machine code on the named
                                             calls, on seeded random records, data segments, rows and scripts and on the boundary calls (the calls to the stub, the data segment, the rating rows)
    python3 runs/T301/check.py --record      write rating-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't301_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'rating-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1998', '0F06'): ('seg_1998_02.asm', 'a8a9d728b7b212b5f22b6b0d40042b7520ff0455d21f7731438ac6dddd149b63', 47),
    ('1998', '10CA'): ('seg_1998_02.asm', 'b7d7dbb268cd93cc041910dd77d76a20aacebcc5db37bac8e3007b7bcd3e9d0f', 35),
    ('1998', '0F7E'): ('seg_1998_02.asm', 'a201c0d98ca1af143db15dd846cccede0b4c5453a206953b58041739b19159b4', 131),
    ('1998', '0E25'): ('seg_1998_02.asm', 'fe25b89fbd7d7ac4f01ad821384762b1bdfde50eba6e43d6a94a4839bd09ecf5', 102),
    ('1998', '0DD5'): ('seg_1998_02.asm', '2064a45a5aa40da146dda8e74e1e11204a70d2bbd9719e28744e90cb0144e480', 30),
    ('1998', '0DAE'): ('seg_1998_02.asm', '2b77d88ebca58d6dff68cbae4514f7817482030e71ac0d093c96387025753833', 16),
    ('24BC', '0259'): ('seg_24BC_01.asm', '57e56f99b324b49d1fad4c9b157110e7b6013c4e623eee45007419e9df894fa3', 13),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines
    ('seg_1998_02.asm', '0F06', 'enter 2, 0'),
    ('seg_1998_02.asm', '0F0A', 'mov word ptr [bp - 2], 1'),
    ('seg_1998_02.asm', '0F0F', 'jmp 0xf14'),
    ('seg_1998_02.asm', '0F11', 'inc word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0F14', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0F17', 'shl ax, 1'),
    ('seg_1998_02.asm', '0F19', 'mov dx, ax'),
    ('seg_1998_02.asm', '0F1B', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0F1E', 'imul ax, word ptr ss:[di + 8], 0x3e'),
    ('seg_1998_02.asm', '0F23', 'les di, ptr [0xd7c2]'),
    ('seg_1998_02.asm', '0F27', 'add di, ax'),
    ('seg_1998_02.asm', '0F29', 'add di, dx'),
    ('seg_1998_02.asm', '0F2B', 'push word ptr es:[di - 0x40]'),
    ('seg_1998_02.asm', '0F2F', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0F32', 'push word ptr ss:[di - 2]'),
    ('seg_1998_02.asm', '0F36', 'mov ax, word ptr ss:[di - 2]'),
    ('seg_1998_02.asm', '0F3A', 'cdq'),
    ('seg_1998_02.asm', '0F3B', 'xor ax, dx'),
    ('seg_1998_02.asm', '0F3D', 'sub ax, dx'),
    ('seg_1998_02.asm', '0F3F', 'push ax'),
    ('seg_1998_02.asm', '0F40', 'push di'),
    ('seg_1998_02.asm', '0F41', 'call 0xe25'),
    ('seg_1998_02.asm', '0F44', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '0F47', 'shl ax, 1'),
    ('seg_1998_02.asm', '0F49', 'mov dx, ax'),
    ('seg_1998_02.asm', '0F4B', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0F4E', 'imul ax, word ptr ss:[di + 6], 0x3e'),
    ('seg_1998_02.asm', '0F53', 'les di, ptr [0xd7c2]'),
    ('seg_1998_02.asm', '0F57', 'add di, ax'),
    ('seg_1998_02.asm', '0F59', 'add di, dx'),
    ('seg_1998_02.asm', '0F5B', 'push word ptr es:[di - 0x40]'),
    ('seg_1998_02.asm', '0F5F', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '0F62', 'push word ptr ss:[di - 4]'),
    ('seg_1998_02.asm', '0F66', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_1998_02.asm', '0F6A', 'cdq'),
    ('seg_1998_02.asm', '0F6B', 'xor ax, dx'),
    ('seg_1998_02.asm', '0F6D', 'sub ax, dx'),
    ('seg_1998_02.asm', '0F6F', 'push ax'),
    ('seg_1998_02.asm', '0F70', 'push di'),
    ('seg_1998_02.asm', '0F71', 'call 0xe25'),
    ('seg_1998_02.asm', '0F74', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1998_02.asm', '0F78', 'jne 0xf11'),
    ('seg_1998_02.asm', '0F7A', 'leave'),
    ('seg_1998_02.asm', '0F7B', 'ret 2'),
    ('seg_1998_02.asm', '10CA', 'enter 2, 0'),
    ('seg_1998_02.asm', '10CE', 'mov word ptr [bp - 2], 1'),
    ('seg_1998_02.asm', '10D3', 'jmp 0x10d8'),
    ('seg_1998_02.asm', '10D5', 'inc word ptr [bp - 2]'),
    ('seg_1998_02.asm', '10D8', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '10DB', 'shl ax, 1'),
    ('seg_1998_02.asm', '10DD', 'mov dx, ax'),
    ('seg_1998_02.asm', '10DF', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '10E2', 'imul ax, word ptr ss:[di + 8], 0x3e'),
    ('seg_1998_02.asm', '10E7', 'les di, ptr [0xd7c2]'),
    ('seg_1998_02.asm', '10EB', 'add di, ax'),
    ('seg_1998_02.asm', '10ED', 'add di, dx'),
    ('seg_1998_02.asm', '10EF', 'push word ptr es:[di - 0x40]'),
    ('seg_1998_02.asm', '10F3', 'push word ptr [bp - 2]'),
    ('seg_1998_02.asm', '10F6', 'push bp'),
    ('seg_1998_02.asm', '10F7', 'call 0xf7e'),
    ('seg_1998_02.asm', '10FA', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '10FD', 'shl ax, 1'),
    ('seg_1998_02.asm', '10FF', 'mov dx, ax'),
    ('seg_1998_02.asm', '1101', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '1104', 'imul ax, word ptr ss:[di + 6], 0x3e'),
    ('seg_1998_02.asm', '1109', 'les di, ptr [0xd7c2]'),
    ('seg_1998_02.asm', '110D', 'add di, ax'),
    ('seg_1998_02.asm', '110F', 'add di, dx'),
    ('seg_1998_02.asm', '1111', 'push word ptr es:[di - 0x40]'),
    ('seg_1998_02.asm', '1115', 'push word ptr [bp - 2]'),
    ('seg_1998_02.asm', '1118', 'push bp'),
    ('seg_1998_02.asm', '1119', 'call 0xf7e'),
    ('seg_1998_02.asm', '111C', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_1998_02.asm', '1120', 'jne 0x10d5'),
    ('seg_1998_02.asm', '1122', 'leave'),
    ('seg_1998_02.asm', '1123', 'ret 2'),
    ('seg_1998_02.asm', '0F7E', 'enter 8, 0'),
    ('seg_1998_02.asm', '0F82', 'cmp word ptr [bp + 8], 0'),
    ('seg_1998_02.asm', '0F86', 'jne 0xf8b'),
    ('seg_1998_02.asm', '0F88', 'jmp 0x10c6'),
    ('seg_1998_02.asm', '0F8B', 'cmp word ptr [bp + 6], 0xc'),
    ('seg_1998_02.asm', '0F8F', 'jb 0xfb0'),
    ('seg_1998_02.asm', '0F91', 'push 3'),
    ('seg_1998_02.asm', '0F93', 'imul ax, word ptr [bp + 8], 0xf'),
    ('seg_1998_02.asm', '0F97', 'les di, ptr [0xd7be]'),
    ('seg_1998_02.asm', '0F9B', 'add di, ax'),
    ('seg_1998_02.asm', '0F9D', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1998_02.asm', '0FA1', 'xor ah, ah'),
    ('seg_1998_02.asm', '0FA3', 'push ax'),
    ('seg_1998_02.asm', '0FA4', 'call far 24BC:0259'),
    ('seg_1998_02.asm', '0FA9', 'or al, al'),
    ('seg_1998_02.asm', '0FAB', 'jne 0xfb0'),
    ('seg_1998_02.asm', '0FAD', 'jmp 0x10c6'),
    ('seg_1998_02.asm', '0FB0', 'mov ax, word ptr [bp + 8]'),
    ('seg_1998_02.asm', '0FB3', 'shl ax, 3'),
    ('seg_1998_02.asm', '0FB6', 'les di, ptr [0xd7ba]'),
    ('seg_1998_02.asm', '0FBA', 'add di, ax'),
    ('seg_1998_02.asm', '0FBC', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1998_02.asm', '0FC1', 'jne 0xfee'),
    ('seg_1998_02.asm', '0FC3', 'mov ax, word ptr [bp + 8]'),
    ('seg_1998_02.asm', '0FC6', 'shl ax, 3'),
    ('seg_1998_02.asm', '0FC9', 'les di, ptr [0xd7ba]'),
    ('seg_1998_02.asm', '0FCD', 'add di, ax'),
    ('seg_1998_02.asm', '0FCF', 'mov al, byte ptr es:[di]'),
    ('seg_1998_02.asm', '0FD2', 'xor ah, ah'),
    ('seg_1998_02.asm', '0FD4', 'cmp ax, word ptr [0xd6e4]'),
    ('seg_1998_02.asm', '0FD8', 'mov al, 0'),
    ('seg_1998_02.asm', '0FDA', 'jne 0xfdd'),
    ('seg_1998_02.asm', '0FDC', 'inc ax'),
    ('seg_1998_02.asm', '0FDD', 'cwde'),
    ('seg_1998_02.asm', '0FDE', 'mov di, ax'),
    ('seg_1998_02.asm', '0FE0', 'cmp byte ptr [di - 0x2f3c], 0'),
    ('seg_1998_02.asm', '0FE5', 'jne 0xfee'),
    ('seg_1998_02.asm', '0FE7', 'mov word ptr [bp - 4], 0x190'),
    ('seg_1998_02.asm', '0FEC', 'jmp 0x101f'),
    ('seg_1998_02.asm', '0FEE', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_02.asm', '0FF1', 'shl ax, 1'),
    ('seg_1998_02.asm', '0FF3', 'mov dx, ax'),
    ('seg_1998_02.asm', '0FF5', 'mov ax, word ptr [bp + 8]'),
    ('seg_1998_02.asm', '0FF8', 'shl ax, 3'),
    ('seg_1998_02.asm', '0FFB', 'les di, ptr [0xd7ba]'),
    ('seg_1998_02.asm', '0FFF', 'add di, ax'),
    ('seg_1998_02.asm', '1001', 'mov al, byte ptr es:[di]'),
    ('seg_1998_02.asm', '1004', 'xor ah, ah'),
    ('seg_1998_02.asm', '1006', 'cmp ax, word ptr [0xd6e6]'),
    ('seg_1998_02.asm', '100A', 'mov al, 0'),
    ('seg_1998_02.asm', '100C', 'jne 0x100f'),
    ('seg_1998_02.asm', '100E', 'inc ax'),
    ('seg_1998_02.asm', '100F', 'cwde'),
    ('seg_1998_02.asm', '1010', 'imul di, ax, 0x28'),
    ('seg_1998_02.asm', '1013', 'add di, dx'),
    ('seg_1998_02.asm', '1015', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_1998_02.asm', '1019', 'sub ax, 0x37'),
    ('seg_1998_02.asm', '101C', 'mov word ptr [bp - 4], ax'),
    ('seg_1998_02.asm', '101F', 'cmp word ptr [bp - 4], 0x1388'),
    ('seg_1998_02.asm', '1024', 'jle 0x102b'),
    ('seg_1998_02.asm', '1026', 'sub word ptr [bp - 4], 0x2710'),
    ('seg_1998_02.asm', '102B', 'cmp word ptr [bp - 4], -0x32'),
    ('seg_1998_02.asm', '102F', 'jge 0x1038'),
    ('seg_1998_02.asm', '1031', 'mov word ptr [bp - 2], 0xfffc'),
    ('seg_1998_02.asm', '1036', 'jmp 0x108d'),
    ('seg_1998_02.asm', '1038', 'cmp word ptr [bp - 4], 0'),
    ('seg_1998_02.asm', '103C', 'jge 0x1045'),
    ('seg_1998_02.asm', '103E', 'mov word ptr [bp - 2], 0xfffd'),
    ('seg_1998_02.asm', '1043', 'jmp 0x108d'),
    ('seg_1998_02.asm', '1045', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_1998_02.asm', '1049', 'jge 0x1052'),
    ('seg_1998_02.asm', '104B', 'mov word ptr [bp - 2], 0xfffe'),
    ('seg_1998_02.asm', '1050', 'jmp 0x108d'),
    ('seg_1998_02.asm', '1052', 'cmp word ptr [bp - 4], 0x28'),
    ('seg_1998_02.asm', '1056', 'jge 0x105f'),
    ('seg_1998_02.asm', '1058', 'mov word ptr [bp - 2], 0xffff'),
    ('seg_1998_02.asm', '105D', 'jmp 0x108d'),
    ('seg_1998_02.asm', '105F', 'cmp word ptr [bp - 4], 0x50'),
    ('seg_1998_02.asm', '1063', 'jge 0x106c'),
    ('seg_1998_02.asm', '1065', 'xor ax, ax'),
    ('seg_1998_02.asm', '1067', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '106A', 'jmp 0x108d'),
    ('seg_1998_02.asm', '106C', 'cmp word ptr [bp - 4], 0x96'),
    ('seg_1998_02.asm', '1071', 'jge 0x107a'),
    ('seg_1998_02.asm', '1073', 'mov word ptr [bp - 2], 1'),
    ('seg_1998_02.asm', '1078', 'jmp 0x108d'),
    ('seg_1998_02.asm', '107A', 'cmp word ptr [bp - 4], 0x12c'),
    ('seg_1998_02.asm', '107F', 'jge 0x1088'),
    ('seg_1998_02.asm', '1081', 'mov word ptr [bp - 2], 2'),
    ('seg_1998_02.asm', '1086', 'jmp 0x108d'),
    ('seg_1998_02.asm', '1088', 'mov word ptr [bp - 2], 3'),
    ('seg_1998_02.asm', '108D', 'imul ax, word ptr [bp + 8], 0xf'),
    ('seg_1998_02.asm', '1091', 'les di, ptr [0xd7be]'),
    ('seg_1998_02.asm', '1095', 'add di, ax'),
    ('seg_1998_02.asm', '1097', 'mov word ptr [bp - 8], di'),
    ('seg_1998_02.asm', '109A', 'mov word ptr [bp - 6], es'),
    ('seg_1998_02.asm', '109D', 'push word ptr [bp + 8]'),
    ('seg_1998_02.asm', '10A0', 'mov di, word ptr [bp + 4]'),
    ('seg_1998_02.asm', '10A3', 'mov di, word ptr ss:[di + 4]'),
    ('seg_1998_02.asm', '10A7', 'push di'),
    ('seg_1998_02.asm', '10A8', 'call 0xdd5'),
    ('seg_1998_02.asm', '10AB', 'mov dx, ax'),
    ('seg_1998_02.asm', '10AD', 'les di, ptr [bp - 8]'),
    ('seg_1998_02.asm', '10B0', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_02.asm', '10B4', 'cwde'),
    ('seg_1998_02.asm', '10B5', 'add ax, word ptr [bp - 2]'),
    ('seg_1998_02.asm', '10B8', 'add ax, dx'),
    ('seg_1998_02.asm', '10BA', 'push ax'),
    ('seg_1998_02.asm', '10BB', 'push cs'),
    ('seg_1998_02.asm', '10BC', 'call 0xdae'),
    ('seg_1998_02.asm', '10BF', 'les di, ptr [bp - 8]'),
    ('seg_1998_02.asm', '10C2', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_02.asm', '10C6', 'leave'),
    ('seg_1998_02.asm', '10C7', 'ret 6'),
]
NAMES = list(ORACLE.ENTRIES)
ACT = 0xCCEF
FL = ORACLE.FRAME_LOW
FUZZ = [(1, 250), (2, 250), (3, 250), (4, 250)]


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


def table_problems(raw=None, model=MODEL):
    """No data table is read by the three routines (the rows and the globals are the match's own): nothing to pin."""
    return []


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {}


def base():
    if not BASE:
        BASE.append(ORACLE.with_rows_pointer(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put(buf, at, **fields):
    """Set fields of a record at `at` in a buffer: `b7=3` a byte at +7, `w4=300` a word at +4 (the key's hex digits are the offset)."""
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            buf[at + off] = v & 0xFF
        else:
            buf[at + off:at + off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return buf


def actor(ds, i, **fields):
    return put(ds, ACT + 25 * i, **fields)


def world(**fields):
    """A data segment: the teams of the match `DS:D6E4`, `D6E6`; other bytes by address (`D0C4=1`, the key is the whole address)."""
    ds = base()
    ds[0xD6E4:0xD6E8] = bytes([1, 0, 2, 0])
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    return bytes(put(bytearray(32), 0, **fields))


def team_bytes(rng=None, wanted=None):
    """The team records: 12 records of 62 bytes; the words of a record random (or the given words in the slots of team 1)."""
    raw = bytearray(ORACLE.TEAMS_SIZE)
    if rng is not None:
        for i in range(0, len(raw), 2):
            raw[i:i + 2] = rng.choice([0, 1, 5, 0x77, 0x1234, rng.randrange(65536)]).to_bytes(2, 'little')
    for i, w in enumerate(wanted or []):
        raw[2 * i:2 * i + 2] = w.to_bytes(2, 'little')
    return bytes(raw)


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x13, 0x37, 0x38, 0x7F, 0x80, 0xE6, 0xFB, 0xFF]
    for a in range(0xD100, 0xD1C0):
        ds[a] = rng.choice(small) if rng.random() < 0.7 else rng.randrange(256)
    ds[0xD0C4:0xD0C6] = bytes([rng.choice([0, 0, 1]), rng.choice([0, 0, 1])])
    ds[0xD6E4:0xD6E8] = rng.choice([1, 2, 3, 4]).to_bytes(2, 'little') + rng.choice([1, 2, 3, 4]).to_bytes(2, 'little')
    for off in range(0xD146, 0xD146 + 2 * 42, 2):                                         # the scores: the words around the thresholds of `0F7E`
        ds[off:off + 2] = rng.choice([0, 0x37, 0x37 + 19, 0x37 + 20, 0x37 + 39, 0x37 + 40, 0x37 + 79, 0x37 + 80, 0x37 + 149, 0x37 + 150, 0x37 + 299, 0x37 + 300, 5, 0x37 - 1, 0x37 - 50, 0x37 - 51,
                                      0x37 + 0x1388, 0x37 + 0x1389, 0x37 + 0x2710, 0xFFFF, 0x8000, rng.randrange(65536)]).to_bytes(2, 'little')
    record = bytes(32)
    rows = bytearray((rng.choice([0, 1, 2, 3, 4]) if i % 8 == 0 else rng.choice([0, 0, 1, 2]) if i % 8 == 7 else rng.randrange(256)) for i in range(ORACLE.ROWS_SIZE))
    rows15 = bytearray((rng.choice([0, 1, 5, 7, 8, 0xF, 0x10, 0x17, 0x18, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF]) if i % 15 == 6 else rng.choice([0, 4, 0xFF, rng.randrange(256)]) if i % 15 == 0xB else rng.randrange(256))
                       for i in range(ORACLE.ROWS15_SIZE))
    teams = bytearray(ORACLE.TEAMS_SIZE)
    for i in range(0, len(teams), 2):
        teams[i:i + 2] = rng.choice([0, 0, 1, 2, 3, 5, 7, 20, 30, 40, rng.randrange(0, 100)]).to_bytes(2, 'little')
    table2 = bytes(ORACLE.TABLE2_SIZE)
    script = {'0D01': [rng.choice([0, 1, 2, 3, 5, 7, 0x10, 0x11, 0xFFFF]) for _ in range(60)]}
    if name in ('0F06', '10CA'):
        args = [rng.choice([0, 1, 0xFFFF, 3, 0xFFFD, 0x7FFF, 0x8000, rng.randrange(65536)]), rng.choice([0, 1, 0xFFFF, 2, 0xFFFE, 5, rng.randrange(65536)]), rng.choice([1, 2, 3]), rng.choice([1, 2, 3])]
    else:
        args = [rng.choice([0, 1, 5, 20, 30, 40, 99]), rng.choice([1, 5, 11, 12, 13, 20, 0])]
    return name, args, record, ORACLE.with_rows_pointer(ds), bytes(rows), bytes(rows15), bytes(teams), table2, script


HELPERS = []


def machine(name, args, rec_, ds, rows, rows15, teams, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, rows15, teams, script, b'', b'', table2)


def compare(name, args, rec_, ds, rows, rows15, teams, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, rows15, teams, table2, script)
    try:
        value, calls, r2, d2, f2 = model.rule(name, args, rec_, ds, rows, rows15, teams, table2, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = None
    if got != value or want['calls'] != calls or want['rec'][:32] != r2.ljust(32, b'\0')[:32] or want['ds'] != d2 or want['rows15'] != f2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; '
                f'rows15 {want["rows15"] == f2} data segment differs at {changed} stack {want["balanced"]}')
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


NAMED = []          # (claim, routine, args, record, data segment, rows, rows15, teams, table2, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, rows15=None, teams=None, table2=None, script=None):
    NAMED.append((claim, routine, list(args), bytes(32) if record is None else record, world() if ds is None else ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes(ORACLE.ROWS15_SIZE) if rows15 is None else rows15, bytes(ORACLE.TEAMS_SIZE) if teams is None else teams, bytes(ORACLE.TABLE2_SIZE) if table2 is None else table2, script or {}))


def team_words(**teams):
    """The team records: `t<n>=[ids]` the players of the team n (positions 1 ...)."""
    raw = bytearray(ORACLE.TEAMS_SIZE)
    for key, ids in teams.items():
        base_ = (int(key[1:]) - 1) * 62
        for i, who in enumerate(ids):
            raw[base_ + 2 * i:base_ + 2 * i + 2] = who.to_bytes(2, 'little')
    return bytes(raw)


def with_rating(who, rating, flags=0):
    raw = bytearray(ORACLE.ROWS15_SIZE)
    raw[who * 15 + 6] = rating
    raw[who * 15 + 0xB] = flags
    return bytes(raw)


named('0F06: both teams: the draws and the ratings of the eleven positions each (a win and a loss)', '0F06', [0xFFFE, 2, 1, 2], teams=team_words(t1=[5, 6, 7], t2=[8, 9, 10]), rows15=with_rating(5, 12), script={'0D01': [1, 3, 0, 1, 2, 3]})
named('0F06: a drawn score (0): two draws of spread + 2', '0F06', [0, 0, 1, 2], teams=team_words(t1=[5]), rows15=with_rating(5, 12), script={'0D01': [2, 3]})
named('0F7E: the player 0 is skipped', '0F7E', [0, 3])
named('0F7E: a position above 11 needs the bit 3 of the byte +0xB', '0F7E', [5, 12], rows15=with_rating(5, 12, 0), rows=bytes([1, 0, 0, 0, 0, 0, 0, 1] * 8))
named('0F7E: a starter whose side has the flag clear: the value 0x190 and the class 3', '0F7E', [5, 3], rows15=with_rating(5, 12), rows=bytes(ORACLE.ROWS_SIZE))
named('0F7E: the score words decide the class', '0F7E', [5, 3], ds=put(world(D0C4=1, D0C5=1), 0xD146 + 40 + 6, w0=0x37 + 100), rows15=with_rating(5, 12), rows=bytes([1, 0, 0, 0, 0, 0, 0, 1] * 8))
named('10CA: the positions 1 ... 20 of both teams', '10CA', [0, 0, 1, 2], teams=team_words(t1=[5, 6], t2=[7, 8]), rows15=with_rating(5, 12))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(1200)]
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, rows15, teams, table2, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, rows15, teams, table2, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, rows15, teams, table2, script in NAMED:
        want = machine(routine, args, record, ds, rows, rows15, teams, table2, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': None, 'calls': want['calls'], 'rows15_changed': changed(rows15, want['rows15']),
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T301', 'what': 'the calls to the stub and the bytes written by the routines 1998:0F06, 10CA and 0F7E run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]}, the routine gives {new["calls"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T301 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
