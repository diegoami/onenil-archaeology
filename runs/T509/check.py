#!/usr/bin/env python3
"""T509 (F504): five routines of segment `1B55` (`0000 0AE5 2A7C 3F0F 4019`); the sixth of the task, `4119`, was run as machine code by T257 (F252).

    python3 runs/T529/check.py --check       the listing (digest of each routine, every instruction), the rules (model.py)
                                             against the machine code on seeded random states, the call sites
    python3 runs/T529/check.py --record      write five-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'five-r0001.json'


def _load(name):
    spec = importlib.util.spec_from_file_location(f't509_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
NAMES = list(ORACLE.ENTRIES)
SEGMENTS = {name: '1B55' for name in NAMES}
FILES = {'0000': 'seg_1B55_01.asm', '0AE5': 'seg_1B55_02.asm', '2A7C': 'seg_1B55_04.asm', '3F0F': 'seg_1B55_06.asm',
         '4019': 'seg_1B55_06.asm'}

PINS = {    # routine: (sha256 of the routine's listing lines, number of lines)
    '0000': ('f9d78dea54ba1327f6e59a9af915c14473dcba72f9935389356c91ea8f6db628', 22),
    '0AE5': ('2eea98511f0f2d72f62e20b5746364b4ad4145d4bb2a6f931583cf7dd05d2c98', 84),
    '2A7C': ('32ae65c219e278d2a0aba254505f9602e00f2d1a60fb5f7115050a626eae1888', 34),
    '3F0F': ('8e6dfd0e6617db0aa25f26551445ef09c17e6abe42d1e0b5deb3e9f36ed294ae', 110),
    '4019': ('7129677cb64d715176c69e86b8a2f1d6d1e4d398b743599f6792e3a290d20d3f', 83),
}
CITED = [   # (routine, address, the listing's text): every instruction of the five
    ('0000', '0000', 'enter 2, 0'),
    ('0000', '0004', 'cmp byte ptr [bp + 6], 0x20'),
    ('0000', '0008', 'jbe 0x11'),
    ('0000', '000A', 'mov word ptr [bp - 2], 0x61'),
    ('0000', '000F', 'jmp 0x21'),
    ('0000', '0011', 'mov al, byte ptr [bp + 6]'),
    ('0000', '0014', 'xor ah, ah'),
    ('0000', '0016', 'mov di, ax'),
    ('0000', '0018', 'mov al, byte ptr [di + 0xe69]'),
    ('0000', '001C', 'xor ah, ah'),
    ('0000', '001E', 'mov word ptr [bp - 2], ax'),
    ('0000', '0021', 'mov ax, word ptr [bp - 2]'),
    ('0000', '0024', 'leave'),
    ('0000', '0025', 'retf 2'),
    ('0AE5', '0AE5', 'enter 0x100, 0'),
    ('0AE5', '0AE9', 'mov di, 0xec6'),
    ('0AE5', '0AEC', 'push ds'),
    ('0AE5', '0AED', 'push di'),
    ('0AE5', '0AEE', 'mov di, 0xdd5c'),
    ('0AE5', '0AF1', 'push ds'),
    ('0AE5', '0AF2', 'push di'),
    ('0AE5', '0AF3', 'call far 232A:052F'),
    ('0AE5', '0AF8', 'les di, ptr [0xdd5c]'),
    ('0AE5', '0AFC', 'add di, 0xf00'),
    ('0AE5', '0B00', 'push es'),
    ('0AE5', '0B01', 'push di'),
    ('0AE5', '0B02', 'les di, ptr [0xdd58]'),
    ('0AE5', '0B06', 'add di, 0xf00'),
    ('0AE5', '0B0A', 'push es'),
    ('0AE5', '0B0B', 'push di'),
    ('0AE5', '0B0C', 'push 0xa0'),
    ('0AE5', '0B0F', 'call far 24BC:01C2'),
    ('0AE5', '0B14', 'lea di, [bp - 0x100]'),
    ('0AE5', '0B18', 'push ss'),
    ('0AE5', '0B19', 'push di'),
    ('0AE5', '0B1A', 'mov di, 0xd731'),
    ('0AE5', '0B1D', 'push ds'),
    ('0AE5', '0B1E', 'push di'),
    ('0AE5', '0B1F', 'push 1'),
    ('0AE5', '0B21', 'mov di, 0xade'),
    ('0AE5', '0B24', 'push cs'),
    ('0AE5', '0B25', 'push di'),
    ('0AE5', '0B26', 'mov di, 0xd731'),
    ('0AE5', '0B29', 'push ds'),
    ('0AE5', '0B2A', 'push di'),
    ('0AE5', '0B2B', 'call far 26C9:0BFE'),
    ('0AE5', '0B30', 'dec ax'),
    ('0AE5', '0B31', 'push ax'),
    ('0AE5', '0B32', 'call far 26C9:0B91'),
    ('0AE5', '0B37', 'mov di, 0xd73e'),
    ('0AE5', '0B3A', 'push ds'),
    ('0AE5', '0B3B', 'push di'),
    ('0AE5', '0B3C', 'push 0x50'),
    ('0AE5', '0B3E', 'call far 26C9:0B6D'),
    ('0AE5', '0B43', 'mov di, 0xd73e'),
    ('0AE5', '0B46', 'push ds'),
    ('0AE5', '0B47', 'push di'),
    ('0AE5', '0B48', 'push 0x50'),
    ('0AE5', '0B4A', 'push 0x24'),
    ('0AE5', '0B4C', 'push 0x2d'),
    ('0AE5', '0B4E', 'push 0x19'),
    ('0AE5', '0B50', 'call far 232A:0C5C'),
    ('0AE5', '0B55', 'lea di, [bp - 0x100]'),
    ('0AE5', '0B59', 'push ss'),
    ('0AE5', '0B5A', 'push di'),
    ('0AE5', '0B5B', 'mov di, 0xd73e'),
    ('0AE5', '0B5E', 'push ds'),
    ('0AE5', '0B5F', 'push di'),
    ('0AE5', '0B60', 'call far 26C9:0B53'),
    ('0AE5', '0B65', 'mov di, 0xae0'),
    ('0AE5', '0B68', 'push cs'),
    ('0AE5', '0B69', 'push di'),
    ('0AE5', '0B6A', 'call far 26C9:0BD2'),
    ('0AE5', '0B6F', 'mov di, 0xd6ec'),
    ('0AE5', '0B72', 'push ds'),
    ('0AE5', '0B73', 'push di'),
    ('0AE5', '0B74', 'call far 24BC:14EE'),
    ('0AE5', '0B79', 'lea di, [bp - 0x100]'),
    ('0AE5', '0B7D', 'push ss'),
    ('0AE5', '0B7E', 'push di'),
    ('0AE5', '0B7F', 'mov di, 0xd6ec'),
    ('0AE5', '0B82', 'push ds'),
    ('0AE5', '0B83', 'push di'),
    ('0AE5', '0B84', 'call far 26C9:0B53'),
    ('0AE5', '0B89', 'mov di, 0xd731'),
    ('0AE5', '0B8C', 'push ds'),
    ('0AE5', '0B8D', 'push di'),
    ('0AE5', '0B8E', 'call far 26C9:0BD2'),
    ('0AE5', '0B93', 'mov di, 0xd73e'),
    ('0AE5', '0B96', 'push ds'),
    ('0AE5', '0B97', 'push di'),
    ('0AE5', '0B98', 'push 0x50'),
    ('0AE5', '0B9A', 'call far 26C9:0B6D'),
    ('0AE5', '0B9F', 'leave'),
    ('0AE5', '0BA0', 'ret'),
    ('2A7C', '2A7C', 'enter 6, 0'),
    ('2A7C', '2A80', 'mov word ptr [bp - 2], 1'),
    ('2A7C', '2A85', 'jmp 0x2a8a'),
    ('2A7C', '2A87', 'inc word ptr [bp - 2]'),
    ('2A7C', '2A8A', 'push word ptr [bp - 2]'),
    ('2A7C', '2A8D', 'push cs'),
    ('2A7C', '2A8E', 'call 0xe7a'),
    ('2A7C', '2A91', 'or al, al'),
    ('2A7C', '2A93', 'jne 0x2ac6'),
    ('2A7C', '2A95', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('2A7C', '2A99', 'les di, ptr [0xd7c2]'),
    ('2A7C', '2A9D', 'add di, ax'),
    ('2A7C', '2A9F', 'add di, 0xffc2'),
    ('2A7C', '2AA3', 'cmp byte ptr es:[di + 0x37], 3'),
    ('2A7C', '2AA8', 'jge 0x2ac6'),
    ('2A7C', '2AAA', 'mov al, byte ptr es:[di + 0x37]'),
    ('2A7C', '2AAE', 'cwde'),
    ('2A7C', '2AAF', 'mov di, ax'),
    ('2A7C', '2AB1', 'mov al, byte ptr [di + 0x1088]'),
    ('2A7C', '2AB5', 'mov di, word ptr [bp - 2]'),
    ('2A7C', '2AB8', 'cmp al, byte ptr [di - 0x261b]'),
    ('2A7C', '2ABC', 'jbe 0x2ac6'),
    ('2A7C', '2ABE', 'mov di, word ptr [bp - 2]'),
    ('2A7C', '2AC1', 'add byte ptr [di - 0x261b], 5'),
    ('2A7C', '2AC6', 'cmp word ptr [bp - 2], 0xb0'),
    ('2A7C', '2ACB', 'jne 0x2a87'),
    ('2A7C', '2ACD', 'leave'),
    ('2A7C', '2ACE', 'retf'),
    ('3F0F', '3F0F', 'enter 0xb8, 0'),
    ('3F0F', '3F13', 'mov di, 0xd7d6'),
    ('3F0F', '3F16', 'push ds'),
    ('3F0F', '3F17', 'push di'),
    ('3F0F', '3F18', 'lea di, [bp - 0xb8]'),
    ('3F0F', '3F1C', 'push ss'),
    ('3F0F', '3F1D', 'push di'),
    ('3F0F', '3F1E', 'push 0xb0'),
    ('3F0F', '3F21', 'call far 24BC:01C2'),
    ('3F0F', '3F26', 'mov word ptr [bp - 2], 1'),
    ('3F0F', '3F2B', 'jmp 0x3f30'),
    ('3F0F', '3F2D', 'inc word ptr [bp - 2]'),
    ('3F0F', '3F30', 'mov di, word ptr [bp - 2]'),
    ('3F0F', '3F33', 'mov dl, byte ptr [bp + di - 0xb9]'),
    ('3F0F', '3F37', 'mov di, word ptr [bp - 2]'),
    ('3F0F', '3F3A', 'mov al, byte ptr [bp + di - 0xb9]'),
    ('3F0F', '3F3E', 'xor ah, ah'),
    ('3F0F', '3F40', 'imul ax, ax, 0x3e'),
    ('3F0F', '3F43', 'les di, ptr [0xd7c2]'),
    ('3F0F', '3F47', 'add di, ax'),
    ('3F0F', '3F49', 'mov al, byte ptr es:[di - 0xb]'),
    ('3F0F', '3F4D', 'xor ah, ah'),
    ('3F0F', '3F4F', 'mov di, ax'),
    ('3F0F', '3F51', 'mov byte ptr [di - 0x282b], dl'),
    ('3F0F', '3F55', 'cmp word ptr [bp - 2], 0xb0'),
    ('3F0F', '3F5A', 'jne 0x3f2d'),
    ('3F0F', '3F5C', 'call 0x3c82'),
    ('3F0F', '3F5F', 'xor ax, ax'),
    ('3F0F', '3F61', 'mov word ptr [bp - 8], ax'),
    ('3F0F', '3F64', 'cmp word ptr [bp - 8], 4'),
    ('3F0F', '3F68', 'jb 0x3f6d'),
    ('3F0F', '3F6A', 'jmp 0x4002'),
    ('3F0F', '3F6D', 'inc word ptr [bp - 8]'),
    ('3F0F', '3F70', 'mov word ptr [bp - 2], 1'),
    ('3F0F', '3F75', 'jmp 0x3f7a'),
    ('3F0F', '3F77', 'inc word ptr [bp - 2]'),
    ('3F0F', '3F7A', 'mov word ptr [bp - 4], 1'),
    ('3F0F', '3F7F', 'jmp 0x3f84'),
    ('3F0F', '3F81', 'inc word ptr [bp - 4]'),
    ('3F0F', '3F84', 'mov ax, word ptr [bp - 4]'),
    ('3F0F', '3F87', 'mov di, word ptr [bp - 2]'),
    ('3F0F', '3F8A', 'shl di, 4'),
    ('3F0F', '3F8D', 'add di, ax'),
    ('3F0F', '3F8F', 'cmp byte ptr [di + 0x1153], 0'),
    ('3F0F', '3F94', 'je 0x3ff0'),
    ('3F0F', '3F96', 'mov ax, word ptr [bp - 4]'),
    ('3F0F', '3F99', 'mov di, word ptr [bp - 2]'),
    ('3F0F', '3F9C', 'shl di, 4'),
    ('3F0F', '3F9F', 'add di, ax'),
    ('3F0F', '3FA1', 'mov al, byte ptr [di + 0x1153]'),
    ('3F0F', '3FA5', 'mov di, word ptr [bp - 8]'),
    ('3F0F', '3FA8', 'cmp al, byte ptr [di + 0x126f]'),
    ('3F0F', '3FAC', 'jne 0x3ff0'),
    ('3F0F', '3FAE', 'mov word ptr [bp - 6], 1'),
    ('3F0F', '3FB3', 'jmp 0x3fb8'),
    ('3F0F', '3FB5', 'inc word ptr [bp - 6]'),
    ('3F0F', '3FB8', 'mov di, word ptr [bp - 6]'),
    ('3F0F', '3FBB', 'mov al, byte ptr [di + 0x1263]'),
    ('3F0F', '3FBF', 'xor ah, ah'),
    ('3F0F', '3FC1', 'add ax, word ptr [bp - 2]'),
    ('3F0F', '3FC4', 'mov di, ax'),
    ('3F0F', '3FC6', 'mov al, byte ptr [di - 0x282b]'),
    ('3F0F', '3FCA', 'push ax'),
    ('3F0F', '3FCB', 'mov di, word ptr [bp - 6]'),
    ('3F0F', '3FCE', 'mov al, byte ptr [di + 0x1263]'),
    ('3F0F', '3FD2', 'xor ah, ah'),
    ('3F0F', '3FD4', 'add ax, word ptr [bp - 4]'),
    ('3F0F', '3FD7', 'mov di, ax'),
    ('3F0F', '3FD9', 'mov al, byte ptr [di - 0x282b]'),
    ('3F0F', '3FDD', 'push ax'),
    ('3F0F', '3FDE', 'mov al, byte ptr [bp - 8]'),
    ('3F0F', '3FE1', 'push ax'),
    ('3F0F', '3FE2', 'push 1'),
    ('3F0F', '3FE4', 'push 0'),
    ('3F0F', '3FE6', 'push cs'),
    ('3F0F', '3FE7', 'call 0x3b99'),
    ('3F0F', '3FEA', 'cmp word ptr [bp - 6], 0xb'),
    ('3F0F', '3FEE', 'jne 0x3fb5'),
    ('3F0F', '3FF0', 'cmp word ptr [bp - 4], 0x10'),
    ('3F0F', '3FF4', 'jne 0x3f81'),
    ('3F0F', '3FF6', 'cmp word ptr [bp - 2], 0x10'),
    ('3F0F', '3FFA', 'je 0x3fff'),
    ('3F0F', '3FFC', 'jmp 0x3f77'),
    ('3F0F', '3FFF', 'jmp 0x3f64'),
    ('3F0F', '4002', 'lea di, [bp - 0xb8]'),
    ('3F0F', '4006', 'push ss'),
    ('3F0F', '4007', 'push di'),
    ('3F0F', '4008', 'mov di, 0xd7d6'),
    ('3F0F', '400B', 'push ds'),
    ('3F0F', '400C', 'push di'),
    ('3F0F', '400D', 'push 0xb0'),
    ('3F0F', '4010', 'call far 24BC:01C2'),
    ('3F0F', '4015', 'leave'),
    ('3F0F', '4016', 'ret 2'),
    ('4019', '4019', 'enter 8, 0'),
    ('4019', '401D', 'push bp'),
    ('4019', '401E', 'call 0x3f0f'),
    ('4019', '4021', 'mov word ptr [bp - 2], 1'),
    ('4019', '4026', 'jmp 0x402b'),
    ('4019', '4028', 'inc word ptr [bp - 2]'),
    ('4019', '402B', 'mov word ptr [bp - 4], 1'),
    ('4019', '4030', 'jmp 0x4035'),
    ('4019', '4032', 'inc word ptr [bp - 4]'),
    ('4019', '4035', 'mov ax, word ptr [bp - 4]'),
    ('4019', '4038', 'mov di, word ptr [bp - 2]'),
    ('4019', '403B', 'shl di, 4'),
    ('4019', '403E', 'add di, ax'),
    ('4019', '4040', 'cmp byte ptr [di + 0x1153], 0'),
    ('4019', '4045', 'je 0x409d'),
    ('4019', '4047', 'mov word ptr [bp - 6], 1'),
    ('4019', '404C', 'jmp 0x4051'),
    ('4019', '404E', 'inc word ptr [bp - 6]'),
    ('4019', '4051', 'mov di, word ptr [bp - 6]'),
    ('4019', '4054', 'mov al, byte ptr [di + 0x1263]'),
    ('4019', '4058', 'xor ah, ah'),
    ('4019', '405A', 'add ax, word ptr [bp - 2]'),
    ('4019', '405D', 'mov di, ax'),
    ('4019', '405F', 'mov al, byte ptr [di - 0x282b]'),
    ('4019', '4063', 'push ax'),
    ('4019', '4064', 'mov di, word ptr [bp - 6]'),
    ('4019', '4067', 'mov al, byte ptr [di + 0x1263]'),
    ('4019', '406B', 'xor ah, ah'),
    ('4019', '406D', 'add ax, word ptr [bp - 4]'),
    ('4019', '4070', 'mov di, ax'),
    ('4019', '4072', 'mov al, byte ptr [di - 0x282b]'),
    ('4019', '4076', 'push ax'),
    ('4019', '4077', 'mov ax, word ptr [bp - 4]'),
    ('4019', '407A', 'mov di, word ptr [bp - 2]'),
    ('4019', '407D', 'shl di, 4'),
    ('4019', '4080', 'add di, ax'),
    ('4019', '4082', 'mov al, byte ptr [di + 0x1153]'),
    ('4019', '4086', 'xor ah, ah'),
    ('4019', '4088', 'mov di, ax'),
    ('4019', '408A', 'mov al, byte ptr [di - 0x7603]'),
    ('4019', '408E', 'push ax'),
    ('4019', '408F', 'push 0'),
    ('4019', '4091', 'push 0'),
    ('4019', '4093', 'push cs'),
    ('4019', '4094', 'call 0x3b99'),
    ('4019', '4097', 'cmp word ptr [bp - 6], 5'),
    ('4019', '409B', 'jne 0x404e'),
    ('4019', '409D', 'cmp word ptr [bp - 4], 0x10'),
    ('4019', '40A1', 'jne 0x4032'),
    ('4019', '40A3', 'cmp word ptr [bp - 2], 0x10'),
    ('4019', '40A7', 'je 0x40ac'),
    ('4019', '40A9', 'jmp 0x4028'),
    ('4019', '40AC', 'mov word ptr [bp - 2], 1'),
    ('4019', '40B1', 'jmp 0x40b6'),
    ('4019', '40B3', 'inc word ptr [bp - 2]'),
    ('4019', '40B6', 'mov di, word ptr [bp - 2]'),
    ('4019', '40B9', 'cmp byte ptr [di - 0x2347], 0'),
    ('4019', '40BE', 'je 0x40d7'),
    ('4019', '40C0', 'mov di, word ptr [bp - 2]'),
    ('4019', '40C3', 'mov al, byte ptr [di - 0x2347]'),
    ('4019', '40C7', 'xor ah, ah'),
    ('4019', '40C9', 'imul ax, ax, 0x3e'),
    ('4019', '40CC', 'les di, ptr [0xd7c2]'),
    ('4019', '40D0', 'add di, ax'),
    ('4019', '40D2', 'mov byte ptr es:[di - 4], 1'),
    ('4019', '40D7', 'cmp word ptr [bp - 2], 2'),
    ('4019', '40DB', 'jne 0x40b3'),
    ('4019', '40DD', 'leave'),
    ('4019', '40DE', 'retf'),
]
SITES = {
    '0000': [('seg_01EF_04.asm', '275D'), ('seg_01EF_04.asm', '27A8')],
    '0AE5': [('seg_1B55_02.asm', '0D51')],
    '2A7C': [('seg_01EF_04.asm', '2D8B')],
    '3F0F': [('seg_1B55_06.asm', '401E')],
    '4019': [('seg_01EF_04.asm', '2D11')],
}


def listing_lines(name):
    lines, on = [], False
    for line in (CODE / FILES[name]).read_text().splitlines():
        if line.startswith('; ---- routine '):
            on = line.startswith(f'; ---- routine {SEGMENTS[name]}:{name} ')
        if on:
            lines.append(line)
    return lines


def instructions(name):
    found = []
    for line in listing_lines(name):
        m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+ *(\S.*)$', line)
        if m:
            found.append((m.group(1), m.group(2)))
    return found


def call_sites(name):
    found = []
    for path in sorted(CODE.glob('seg_*.asm')):
        own = path.name.startswith(f'seg_{SEGMENTS[name]}_')
        for line in path.read_text().splitlines():
            if re.search(rf'call far {SEGMENTS[name]}:{name}\b', line) or (own and re.search(rf'call 0x{int(name, 16):x}$', line)):
                found.append((path.name, line[:4]))
    return found


def listing_problems():
    out = []
    for name in NAMES:
        lines = listing_lines(name)
        digest, count = PINS[name]
        if len(lines) != count or hashlib.sha256('\n'.join(lines).encode()).hexdigest() != digest:
            out.append(f'{name}: the listing changed')
        if instructions(name) != [(a, t) for r, a, t in CITED if r == name]:
            out.append(f'{name}: the cited instructions differ')
        if call_sites(name) != SITES[name]:
            out.append(f'{name}: the call sites differ: {call_sites(name)}')
    return out


def make_memory(rng):
    memory = {region: bytearray(size) for region, (_, size) in ORACLE.REGIONS.items()}
    ds = memory['ds']
    initial = ORACLE.T256.data_bytes(0, 0x10000)
    ds[:len(initial)] = initial[:0x10000]
    for offset, region in ORACLE.POINTERS.items():
        ds[offset:offset + 4] = bytes([0, 0]) + ORACLE.REGIONS[region][0].to_bytes(2, 'little')
    for region in ('club', 'game', 'calendar', 'screen', 'backup'):
        memory[region][:] = bytes(rng.getrandbits(8) for _ in range(len(memory[region])))
    for club in range(1, 177):
        base = 62 * club - 62
        memory['club'][base + 0x37] = rng.choice([0, 1, 2, 3, 5, 127, 128, 255])
        memory['club'][base + 0x3A] = rng.choice([0, 1, 1, 2, 255])
    clubs = rng.sample(range(1, 177), 176)
    for club, place in zip(range(1, 177), rng.sample(range(1, 177), 176)):
        memory['club'][62 * club - 62 + 0x33] = place
    memory['club'][62 * 176 + 0x37] = 0                             # past the last club, to see the loops stop
    memory['club'][62 * 176 + 0x33] = 1
    ds[MODEL.REPUTATION + 177] = 0
    for i in range(1, 177):
        ds[MODEL.ORDER + i] = clubs[i - 1]
        ds[MODEL.REPUTATION + i] = rng.choice([0, 1, 10, 100, 250, 254, 255, rng.randrange(256)])
    for offset in range(MODEL.CAP - 8, MODEL.CAP + 8):
        ds[offset] = rng.choice([1, 10, 100, 250, 254, 255, rng.randrange(256)])
    for offset in range(MODEL.OFFSETS, MODEL.OFFSETS + 16):
        ds[offset] = rng.randrange(20)
    for i in range(1, 17):
        for j in range(1, 17):
            ds[MODEL.MATRIX + 16 * i + j] = rng.choice([0, 0, 0, 1, 2, 3, rng.randrange(1, 6)])
    for k in range(1, 6):
        ds[MODEL.ROUND_CODES + k] = rng.choice([1, 2, 3, 4, 5])
    for offset in range(MODEL.CODE_MAP, MODEL.CODE_MAP + 8):
        ds[offset] = rng.randrange(256)
    return memory


def one(machine, model, name, state):
    """The differences of one call between the machine code and the rule."""
    memory = state['memory']
    want = {region: bytearray(content) for region, content in memory.items()}
    calls, ax, script, words = [], None, {}, []
    if name == '0000':
        words = [state['value']]
        ax = model.class_code(want, state['value'])
    elif name == '0AE5':
        script = {k: state[k] for k in ('typed', 'directory', 'file')}
        calls = model.ask_name(want, state['typed'], state['directory'], state['file'])
    elif name == '2A7C':
        model.raise_reputations(want)
    elif name == '3F0F':
        words = [0]
        calls = model.arrange(want)
    else:
        calls = model.schedule(want)
    got = machine.run(name, words, memory, script)
    out = []
    if got['calls'] != calls:
        out.append(f'calls {got["calls"][:4]} != {calls[:4]} ({len(got["calls"])}, {len(calls)})')
    if got['sp'] != 0:
        out.append(f'stack {got["sp"]}')
    if got['ds_register'] != ORACLE.DS:
        out.append('DS not restored')
    if ax is not None and got['ax'] != ax:
        out.append(f'answer {got["ax"]} != {ax}')
    for region, content in want.items():
        if got['memory'][region] != bytes(content):
            at = [i for i, (a, b) in enumerate(zip(got['memory'][region], content)) if a != b]
            out.append(f'{region} differs at {at[:4]}')
    return out


def _text(rng, longest, dots=False):
    alphabet = range(65, 90)
    s = bytes(rng.choice(alphabet) for _ in range(rng.choice([0, 1, longest, rng.randrange(longest + 1)])))
    if dots and s and rng.random() < 0.7:
        at = rng.randrange(len(s))
        s = s[:at] + b'.' + s[at + 1:]
    return s


def states(name, seed, count):
    rng = random.Random(f'{name}-{seed}')
    out, base = [], None
    for i in range(count):
        if i % 8 == 0:
            base = make_memory(rng)
        memory = {region: bytearray(content) for region, content in base.items()}
        state = {'memory': memory}
        ds = memory['ds']
        if name == '0000':
            state['value'] = rng.choice([0, 1, 0x1F, 0x20, 0x21, 0xFF, 0x100, 0x120, rng.randrange(65536)])
        elif name == '0AE5':
            current = _text(rng, 12, dots=True)
            ds[MODEL.NAME:MODEL.NAME + 1 + len(current)] = bytes([len(current)]) + current
            state.update(typed=_text(rng, 40), directory=_text(rng, 68), file=_text(rng, 12, dots=True))
        elif name in ('2A7C', '4019'):
            humans = rng.sample(range(1, 177), 2)
            for k in (0, 1):
                ds[MODEL.HUMANS[k]] = rng.choice([0, humans[k], humans[k]])
                ds[MODEL.MANAGERS + 1 + k] = rng.choice([0, humans[k], rng.randrange(1, 177)])
        out.append(state)
    return out


COUNTS = {'0000': 80, '0AE5': 60, '2A7C': 40, '3F0F': 16, '4019': 16}


def comparison_problems(model=MODEL, seed=509):
    out = []
    machine = ORACLE.Machine()
    for name in NAMES:
        for i, state in enumerate(states(name, seed, COUNTS[name])):
            found = one(machine, model, name, state)
            if found:
                out.append(f'{name}, state {i}: {found[:3]}')
                break
    return out


def build(seed=509):
    return {'schema': 't509-five/1', 'edition': '96', 'seed': seed, 'calls': COUNTS,
            'call_sites': {name: SITES[name] for name in NAMES}}


def record_problems(record=None):
    record = record if record is not None else json.loads(RECORD.read_text())
    return [] if record == json.loads(json.dumps(build())) else ['the record differs']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        with open(RECORD, 'x') as out:
            json.dump(build(), out, separators=(',', ':'))
            out.write('\n')
        return 0
    problems = listing_problems() + comparison_problems() + record_problems()
    for problem in problems:
        print(problem)
    print('F504 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
