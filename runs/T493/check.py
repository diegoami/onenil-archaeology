#!/usr/bin/env python3
"""T493 (F488): nine routines of the library unit `24BC` (`00E4 0294 02B2 036D 039D 0534 06BE 08C0 08E5`).

    python3 runs/T493/check.py --check       the listing (digest of each routine, every instruction), the rules (model.py)
                                             against the machine code on named calls and seeded random states, the call sites
    python3 runs/T493/check.py --record      write library-r0002.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'library-r0002.json'


def _load(name):
    spec = importlib.util.spec_from_file_location(f't493_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
NAMES = list(ORACLE.ENTRIES)
FILES = {name: 'seg_24BC_02.asm' if name in ('08C0', '08E5') else 'seg_24BC_01.asm' for name in NAMES}

PINS = {    # routine: (sha256 of the routine's listing lines, number of lines)
    '00E4': ('28d53386dfb3987d056ac55546aa6a386c5768dc80e900ce98cb51ee56da4bc5', 101),
    '0294': ('fbf56acb69996623103cd463407c7504304515db19c6fd153ab52ac9ad0944cc', 20),
    '02B2': ('2abf05170b1300a75fe8d26e0941fbba32e7b6dec917a3175c4304a7f9d5d574', 73),
    '036D': ('d42a185f6aab7e1d12d2c4cb234cc98ff8120ceefc178a44930c6a863e361e0e', 25),
    '039D': ('82fd6459bee17e098492850809883158b2c78b705a63f05d5c9019c8e38e70a8', 33),
    '0534': ('e9a2b1f2d58762ba4953c5ea28088a14e93fd96b5e8b05c73b3a1ed06cd676cb', 27),
    '06BE': ('0e88024d3ae0b5e862183341b9b1e08b871b9e213fa4fddb0e8096b1e243038b', 32),
    '08C0': ('ec2293309ca620500857fcaeef97d9e8422748c6205d994dc38854b757137477', 16),
    '08E5': ('cebbcef29ad6a794dd5e66ee4207fe8bd626439627b575afa81567eb2b387ef2', 28),
}
CITED = [   # (routine, address, the listing's text): every instruction of the nine
    ('00E4', '00E4', 'enter 0x1a4, 0'),
    ('00E4', '00E8', 'mov bx, ss'),
    ('00E4', '00EA', 'mov es, bx'),
    ('00E4', '00EC', 'mov bx, ds'),
    ('00E4', '00EE', 'cld'),
    ('00E4', '00EF', 'lea di, [bp - 0x52]'),
    ('00E4', '00F2', 'lds si, ptr [bp + 8]'),
    ('00E4', '00F5', 'lodsb al, byte ptr [si]'),
    ('00E4', '00F6', 'cmp al, 0x50'),
    ('00E4', '00F8', 'jb 0xfc'),
    ('00E4', '00FA', 'mov al, 0x50'),
    ('00E4', '00FC', 'stosb byte ptr es:[di], al'),
    ('00E4', '00FD', 'xchg cx, ax'),
    ('00E4', '00FE', 'xor ch, ch'),
    ('00E4', '0100', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('00E4', '0102', 'mov ds, bx'),
    ('00E4', '0104', 'mov al, byte ptr [bp - 0x52]'),
    ('00E4', '0107', 'xor ah, ah'),
    ('00E4', '0109', 'mov dx, ax'),
    ('00E4', '010B', 'mov al, byte ptr [bp + 6]'),
    ('00E4', '010E', 'xor ah, ah'),
    ('00E4', '0110', 'sub ax, dx'),
    ('00E4', '0112', 'cmp ax, 2'),
    ('00E4', '0115', 'jge 0x11e'),
    ('00E4', '0117', 'mov byte ptr [bp - 0xa4], 0'),
    ('00E4', '011C', 'jmp 0x148'),
    ('00E4', '011E', 'lea di, [bp - 0x1a4]'),
    ('00E4', '0122', 'push ss'),
    ('00E4', '0123', 'push di'),
    ('00E4', '0124', 'push 0x20'),
    ('00E4', '0126', 'mov al, byte ptr [bp - 0x52]'),
    ('00E4', '0129', 'xor ah, ah'),
    ('00E4', '012B', 'mov dx, ax'),
    ('00E4', '012D', 'mov al, byte ptr [bp + 6]'),
    ('00E4', '0130', 'xor ah, ah'),
    ('00E4', '0132', 'sub ax, dx'),
    ('00E4', '0134', 'shr ax, 1'),
    ('00E4', '0136', 'push ax'),
    ('00E4', '0137', 'push cs'),
    ('00E4', '0138', 'call 0x534'),
    ('00E4', '013B', 'lea di, [bp - 0xa4]'),
    ('00E4', '013F', 'push ss'),
    ('00E4', '0140', 'push di'),
    ('00E4', '0141', 'push 0x50'),
    ('00E4', '0143', 'call far 26C9:0B6D'),
    ('00E4', '0148', 'lea di, [bp - 0x1a4]'),
    ('00E4', '014C', 'push ss'),
    ('00E4', '014D', 'push di'),
    ('00E4', '014E', 'lea di, [bp - 0xa4]'),
    ('00E4', '0152', 'push ss'),
    ('00E4', '0153', 'push di'),
    ('00E4', '0154', 'call far 26C9:0B53'),
    ('00E4', '0159', 'lea di, [bp - 0x52]'),
    ('00E4', '015C', 'push ss'),
    ('00E4', '015D', 'push di'),
    ('00E4', '015E', 'call far 26C9:0BD2'),
    ('00E4', '0163', 'lea di, [bp - 0xa4]'),
    ('00E4', '0167', 'push ss'),
    ('00E4', '0168', 'push di'),
    ('00E4', '0169', 'call far 26C9:0BD2'),
    ('00E4', '016E', 'lea di, [bp - 0xa4]'),
    ('00E4', '0172', 'push ss'),
    ('00E4', '0173', 'push di'),
    ('00E4', '0174', 'push 0x50'),
    ('00E4', '0176', 'call far 26C9:0B6D'),
    ('00E4', '017B', 'mov al, byte ptr [bp - 0xa4]'),
    ('00E4', '017F', 'cmp al, byte ptr [bp + 6]'),
    ('00E4', '0182', 'jae 0x1ac'),
    ('00E4', '0184', 'lea di, [bp - 0x1a4]'),
    ('00E4', '0188', 'push ss'),
    ('00E4', '0189', 'push di'),
    ('00E4', '018A', 'lea di, [bp - 0xa4]'),
    ('00E4', '018E', 'push ss'),
    ('00E4', '018F', 'push di'),
    ('00E4', '0190', 'call far 26C9:0B53'),
    ('00E4', '0195', 'mov di, 0xe2'),
    ('00E4', '0198', 'push cs'),
    ('00E4', '0199', 'push di'),
    ('00E4', '019A', 'call far 26C9:0BD2'),
    ('00E4', '019F', 'lea di, [bp - 0xa4]'),
    ('00E4', '01A3', 'push ss'),
    ('00E4', '01A4', 'push di'),
    ('00E4', '01A5', 'push 0x50'),
    ('00E4', '01A7', 'call far 26C9:0B6D'),
    ('00E4', '01AC', 'lea di, [bp - 0xa4]'),
    ('00E4', '01B0', 'push ss'),
    ('00E4', '01B1', 'push di'),
    ('00E4', '01B2', 'les di, ptr [bp + 0xc]'),
    ('00E4', '01B5', 'push es'),
    ('00E4', '01B6', 'push di'),
    ('00E4', '01B7', 'push 0x50'),
    ('00E4', '01B9', 'call far 26C9:0B6D'),
    ('00E4', '01BE', 'leave'),
    ('00E4', '01BF', 'retf 6'),
    ('0294', '0294', 'push bp'),
    ('0294', '0295', 'mov bp, sp'),
    ('0294', '0297', 'push ds'),
    ('0294', '0298', 'lds si, ptr [bp + 0xa]'),
    ('0294', '029C', 'les di, ptr [bp + 6]'),
    ('0294', '02A0', 'xor cx, cx'),
    ('0294', '02A2', 'mov cl, byte ptr [si]'),
    ('0294', '02A4', 'jcxz 0x2ad'),
    ('0294', '02A6', 'add si, cx'),
    ('0294', '02A8', 'std'),
    ('0294', '02A9', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('0294', '02AA', 'dec di'),
    ('0294', '02AB', 'loop 0x2a9'),
    ('0294', '02AD', 'pop ds'),
    ('0294', '02AE', 'leave'),
    ('0294', '02AF', 'retf 8'),
    ('02B2', '02B2', 'enter 0x100, 0'),
    ('02B2', '02B6', 'mov bx, ss'),
    ('02B2', '02B8', 'mov es, bx'),
    ('02B2', '02BA', 'mov bx, ds'),
    ('02B2', '02BC', 'cld'),
    ('02B2', '02BD', 'lea di, [bp - 0x100]'),
    ('02B2', '02C1', 'lds si, ptr [bp + 0xa]'),
    ('02B2', '02C4', 'lodsb al, byte ptr [si]'),
    ('02B2', '02C5', 'stosb byte ptr es:[di], al'),
    ('02B2', '02C6', 'xchg cx, ax'),
    ('02B2', '02C7', 'xor ch, ch'),
    ('02B2', '02C9', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('02B2', '02CB', 'mov ds, bx'),
    ('02B2', '02CD', 'cmp word ptr [0xf872], 0x19'),
    ('02B2', '02D2', 'jbe 0x30c'),
    ('02B2', '02D4', 'lea di, [bp - 0x100]'),
    ('02B2', '02D8', 'push ss'),
    ('02B2', '02D9', 'push di'),
    ('02B2', '02DA', 'mov ax, word ptr [bp + 8]'),
    ('02B2', '02DD', 'and ax, 0xf'),
    ('02B2', '02E0', 'push ax'),
    ('02B2', '02E1', 'mov ax, word ptr [bp + 8]'),
    ('02B2', '02E4', 'shr ax, 4'),
    ('02B2', '02E7', 'push ax'),
    ('02B2', '02E8', 'mov al, byte ptr [0xe0e8]'),
    ('02B2', '02EB', 'xor ah, ah'),
    ('02B2', '02ED', 'mov cx, ax'),
    ('02B2', '02EF', 'mov ax, word ptr [bp + 6]'),
    ('02B2', '02F2', 'xor dx, dx'),
    ('02B2', '02F4', 'div word ptr [0xe0dc]'),
    ('02B2', '02F8', 'mul cx'),
    ('02B2', '02FA', 'push ax'),
    ('02B2', '02FB', 'mov ax, word ptr [bp + 6]'),
    ('02B2', '02FE', 'xor dx, dx'),
    ('02B2', '0300', 'div word ptr [0xe0dc]'),
    ('02B2', '0304', 'xchg dx, ax'),
    ('02B2', '0305', 'push ax'),
    ('02B2', '0306', 'push cs'),
    ('02B2', '0307', 'call 0x1cec'),
    ('02B2', '030A', 'jmp 0x347'),
    ('02B2', '030C', 'mov ax, word ptr [bp + 6]'),
    ('02B2', '030F', 'shl ax, 1'),
    ('02B2', '0311', 'les di, ptr [0xde1e]'),
    ('02B2', '0315', 'add di, ax'),
    ('02B2', '0317', 'add di, 0xfffe'),
    ('02B2', '031B', 'push es'),
    ('02B2', '031C', 'push di'),
    ('02B2', '031D', 'mov al, byte ptr [bp + 8]'),
    ('02B2', '0320', 'push ax'),
    ('02B2', '0321', 'mov al, byte ptr [bp - 0x100]'),
    ('02B2', '0325', 'xor ah, ah'),
    ('02B2', '0327', 'push ax'),
    ('02B2', '0328', 'push cs'),
    ('02B2', '0329', 'call 0x34b'),
    ('02B2', '032C', 'lea di, [bp - 0x100]'),
    ('02B2', '0330', 'push ss'),
    ('02B2', '0331', 'push di'),
    ('02B2', '0332', 'mov ax, word ptr [bp + 6]'),
    ('02B2', '0335', 'shl ax, 1'),
    ('02B2', '0337', 'les di, ptr [0xde1e]'),
    ('02B2', '033B', 'add di, ax'),
    ('02B2', '033D', 'add di, 0xfffe'),
    ('02B2', '0341', 'push es'),
    ('02B2', '0342', 'push di'),
    ('02B2', '0343', 'push cs'),
    ('02B2', '0344', 'call 0x277'),
    ('02B2', '0347', 'leave'),
    ('02B2', '0348', 'retf 8'),
    ('036D', '036D', 'push bp'),
    ('036D', '036E', 'mov bp, sp'),
    ('036D', '0370', 'cmp word ptr [0xf872], 0x19'),
    ('036D', '0375', 'jbe 0x385'),
    ('036D', '0377', 'push 0'),
    ('036D', '0379', 'push word ptr [0xf872]'),
    ('036D', '037D', 'push 0'),
    ('036D', '037F', 'push cs'),
    ('036D', '0380', 'call 0x1b30'),
    ('036D', '0383', 'jmp 0x395'),
    ('036D', '0385', 'les di, ptr [0xde1e]'),
    ('036D', '0389', 'push es'),
    ('036D', '038A', 'push di'),
    ('036D', '038B', 'push 0x7d0'),
    ('036D', '038E', 'push 0x200'),
    ('036D', '0391', 'push cs'),
    ('036D', '0392', 'call 0x243'),
    ('036D', '0395', 'mov word ptr [0xa33a], 1'),
    ('036D', '039B', 'leave'),
    ('036D', '039C', 'retf'),
    ('039D', '039D', 'enter 0x52, 0'),
    ('039D', '03A1', 'mov bx, ss'),
    ('039D', '03A3', 'mov es, bx'),
    ('039D', '03A5', 'mov bx, ds'),
    ('039D', '03A7', 'cld'),
    ('039D', '03A8', 'lea di, [bp - 0x52]'),
    ('039D', '03AB', 'lds si, ptr [bp + 6]'),
    ('039D', '03AE', 'lodsb al, byte ptr [si]'),
    ('039D', '03AF', 'cmp al, 0x50'),
    ('039D', '03B1', 'jb 0x3b5'),
    ('039D', '03B3', 'mov al, 0x50'),
    ('039D', '03B5', 'stosb byte ptr es:[di], al'),
    ('039D', '03B6', 'xchg cx, ax'),
    ('039D', '03B7', 'xor ch, ch'),
    ('039D', '03B9', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('039D', '03BB', 'mov ds, bx'),
    ('039D', '03BD', 'cmp byte ptr [bp + 0xa], 0'),
    ('039D', '03C1', 'je 0x3cc'),
    ('039D', '03C3', 'lea di, [bp - 0x52]'),
    ('039D', '03C6', 'push ss'),
    ('039D', '03C7', 'push di'),
    ('039D', '03C8', 'push cs'),
    ('039D', '03C9', 'call 0x66f'),
    ('039D', '03CC', 'mov al, byte ptr [bp + 0xa]'),
    ('039D', '03CF', 'mov byte ptr [bp - 1], al'),
    ('039D', '03D2', 'mov al, byte ptr [bp - 1]'),
    ('039D', '03D5', 'leave'),
    ('039D', '03D6', 'retf 6'),
    ('0534', '0534', 'enter 0x52, 0'),
    ('0534', '0538', 'mov al, byte ptr [bp + 6]'),
    ('0534', '053B', 'mov byte ptr [bp - 0x52], al'),
    ('0534', '053E', 'lea di, [bp - 0x51]'),
    ('0534', '0541', 'push ss'),
    ('0534', '0542', 'push di'),
    ('0534', '0543', 'mov al, byte ptr [bp + 6]'),
    ('0534', '0546', 'xor ah, ah'),
    ('0534', '0548', 'push ax'),
    ('0534', '0549', 'mov al, byte ptr [bp + 8]'),
    ('0534', '054C', 'xor ah, ah'),
    ('0534', '054E', 'push ax'),
    ('0534', '054F', 'push cs'),
    ('0534', '0550', 'call 0x222'),
    ('0534', '0553', 'lea di, [bp - 0x52]'),
    ('0534', '0556', 'push ss'),
    ('0534', '0557', 'push di'),
    ('0534', '0558', 'les di, ptr [bp + 0xa]'),
    ('0534', '055B', 'push es'),
    ('0534', '055C', 'push di'),
    ('0534', '055D', 'push 0x50'),
    ('0534', '055F', 'call far 26C9:0B6D'),
    ('0534', '0564', 'leave'),
    ('0534', '0565', 'retf 4'),
    ('06BE', '06BE', 'enter 0x52, 0'),
    ('06BE', '06C2', 'mov bx, ss'),
    ('06BE', '06C4', 'mov es, bx'),
    ('06BE', '06C6', 'mov bx, ds'),
    ('06BE', '06C8', 'cld'),
    ('06BE', '06C9', 'lea di, [bp - 0x52]'),
    ('06BE', '06CC', 'lds si, ptr [bp + 6]'),
    ('06BE', '06CF', 'lodsb al, byte ptr [si]'),
    ('06BE', '06D0', 'cmp al, 0x50'),
    ('06BE', '06D2', 'jb 0x6d6'),
    ('06BE', '06D4', 'mov al, 0x50'),
    ('06BE', '06D6', 'stosb byte ptr es:[di], al'),
    ('06BE', '06D7', 'xchg cx, ax'),
    ('06BE', '06D8', 'xor ch, ch'),
    ('06BE', '06DA', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('06BE', '06DC', 'mov ds, bx'),
    ('06BE', '06DE', 'lea di, [bp - 0x52]'),
    ('06BE', '06E1', 'push ss'),
    ('06BE', '06E2', 'push di'),
    ('06BE', '06E3', 'push cs'),
    ('06BE', '06E4', 'call 0x66f'),
    ('06BE', '06E7', 'xor ax, ax'),
    ('06BE', '06E9', 'call far 26C9:0116'),
    ('06BE', '06EE', 'leave'),
    ('06BE', '06EF', 'retf 4'),
    ('08C0', '08C0', 'enter 0x14, 0'),
    ('08C0', '08C4', 'mov word ptr [bp - 0x14], 4'),
    ('08C0', '08C9', 'mov ax, word ptr [bp + 0xa]'),
    ('08C0', '08CC', 'mov word ptr [bp - 0x10], ax'),
    ('08C0', '08CF', 'mov ax, word ptr [bp + 0xc]'),
    ('08C0', '08D2', 'mov word ptr [bp - 0xe], ax'),
    ('08C0', '08D5', 'push 0x33'),
    ('08C0', '08D7', 'lea di, [bp - 0x14]'),
    ('08C0', '08DA', 'push ss'),
    ('08C0', '08DB', 'push di'),
    ('08C0', '08DC', 'call far 26B8:00B2'),
    ('08C0', '08E1', 'leave'),
    ('08C0', '08E2', 'retf 8'),
    ('08E5', '08E5', 'enter 0x14, 0'),
    ('08E5', '08E9', 'mov word ptr [bp - 0x14], 7'),
    ('08E5', '08EE', 'mov ax, word ptr [bp + 6]'),
    ('08E5', '08F1', 'shl ax, 1'),
    ('08E5', '08F3', 'mov word ptr [bp - 0x10], ax'),
    ('08E5', '08F6', 'mov ax, word ptr [bp + 4]'),
    ('08E5', '08F9', 'shl ax, 1'),
    ('08E5', '08FB', 'mov word ptr [bp - 0xe], ax'),
    ('08E5', '08FE', 'push 0x33'),
    ('08E5', '0900', 'lea di, [bp - 0x14]'),
    ('08E5', '0903', 'push ss'),
    ('08E5', '0904', 'push di'),
    ('08E5', '0905', 'call far 26B8:00B2'),
    ('08E5', '090A', 'mov word ptr [bp - 0x14], 8'),
    ('08E5', '090F', 'mov ax, word ptr [bp + 0xa]'),
    ('08E5', '0912', 'mov word ptr [bp - 0x10], ax'),
    ('08E5', '0915', 'mov ax, word ptr [bp + 8]'),
    ('08E5', '0918', 'mov word ptr [bp - 0xe], ax'),
    ('08E5', '091B', 'push 0x33'),
    ('08E5', '091D', 'lea di, [bp - 0x14]'),
    ('08E5', '0920', 'push ss'),
    ('08E5', '0921', 'push di'),
    ('08E5', '0922', 'call far 26B8:00B2'),
    ('08E5', '0927', 'leave'),
    ('08E5', '0928', 'ret 8'),
]
# the call sites in every listing: (routine) -> [(file, address)]
SITES = {
    '00E4': [('seg_24BC_01.asm', '0622')],
    '0294': [('seg_232A_01.asm', '0303'), ('seg_232A_01.asm', '0394')],
    '02B2': [('seg_24BC_01.asm', '060D'), ('seg_24BC_01.asm', '0630')],
    '036D': [('seg_24BC_04.asm', '1E5B')],
    '039D': [('seg_24BC_03.asm', '14AD')],
    '0534': [('seg_24BC_01.asm', '0138')],
    '06BE': [('seg_232A_01.asm', '081B'), ('seg_24BC_04.asm', '1E06'), ('seg_24BC_04.asm', '1E40')],
    '08C0': [('seg_24BC_02.asm', '096E'), ('seg_24BC_02.asm', '0AB4')],
    '08E5': [('seg_24BC_02.asm', '0961')],
}


def listing_lines(name):
    lines, on = [], False
    for line in (CODE / FILES[name]).read_text().splitlines():
        if line.startswith('; ---- routine '):
            on = line.startswith(f'; ---- routine 24BC:{name} ')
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
        own = path.name.startswith('seg_24BC_')
        near = rf'call 0x{int(name, 16):x}$'
        for line in path.read_text().splitlines():
            if re.search(rf'call far 24BC:{name}\b', line) or (own and re.search(near, line)):
                found.append((path.name, line[:4]))
    return found


def listing_problems():
    out = []
    for name in NAMES:
        lines = listing_lines(name)
        digest, count = PINS[name]
        if len(lines) != count or hashlib.sha256('\n'.join(lines).encode()).hexdigest() != digest:
            out.append(f'{name}: the listing changed')
        want = [(a, t) for r, a, t in CITED if r == name]
        if instructions(name) != want:
            out.append(f'{name}: the cited instructions differ')
        if call_sites(name) != SITES[name]:
            out.append(f'{name}: the call sites differ: {call_sites(name)}')
    return out


def pascal(s):
    return bytes([len(s)]) + bytes(s)


def _region(size, writes, base=b''):
    region = bytearray(bytes(base).ljust(size, b'\0'))
    for offset, value in writes.items():
        region[offset] = value
    return bytes(region)


def one(machine, model, name, state):
    """The differences of one call between the machine code and the rule."""
    sizes = ORACLE.SIZES
    T, O, S = ORACLE.TEXT, ORACLE.OUT, ORACLE.SCREEN
    ds_words, text, screen, words = [], b'', b'', []
    want = {'calls': [], 'exited': False, 'sp': 0, 'df': False}
    out_writes, screen_writes, data_writes = {}, {}, {}
    if name == '00E4':
        text, words = pascal(state['text']), [O, 0, T, 0, state['width']]
        out_writes = dict(enumerate(pascal(model.centred(state['text'], state['width']))))
        want['sp'] = -4
    elif name == '0294':
        text, words = pascal(state['text']), [T, 0, S, state['at']]
        screen = state['screen']
        screen_writes = {state['at'] + k: v for k, v in model.reversed_cells(state['text']).items()}
        want['df'] = model.direction_after(state['text'], state['df'])
    elif name == '02B2':
        text, words = pascal(state['text']), [T, 0, state['attribute'], state['position']]
        screen = state['screen']
        ds_words = [(0xF872, state['mode']), (0xE0DC, state['columns']), (0xE0E8, state['height']),
                    (0xDE1E, 0), (0xDE20, S)]
        writes, want['calls'] = model.draw(state['text'], state['attribute'], state['position'], state['mode'],
                                           state['columns'], 0, state['height'])
        screen_writes = writes
    elif name == '036D':
        screen = state['screen']
        ds_words = [(0xF872, state['mode']), (0xDE1E, 0), (0xDE20, S)]
        cells, want['calls'] = model.clear(state['mode'])
        for i in range(cells):
            screen_writes[2 * i], screen_writes[2 * i + 1] = model.BLANK & 255, model.BLANK >> 8
        data_writes = {0xA33A: 1, 0xA33B: 0}
    elif name == '039D':
        text, words = pascal(state['text']), [state['flag'], T, 0]
        want['ax'], want['calls'] = model.report(state['text'], state['flag'])
    elif name == '0534':
        words = [O, 0, state['char'], state['count']]
        out_writes = dict(enumerate(pascal(model.repeated(state['char'] & 255, state['count'] & 255))))
        want['sp'] = -4
    elif name == '06BE':
        text, words = pascal(state['text']), [T, 0]
        want['calls'], want['exited'] = model.fatal(state['text']), True
    elif name == '08C0':
        words = [state['y'], state['x'], T, 0]
        want['calls'] = model.mouse_move(state['x'], state['y'])
    else:
        words = [state['top'], state['bottom'], state['left'], state['right']]
        want['calls'] = model.mouse_limits(state['left'], state['right'], state['top'], state['bottom'])
    got = machine.run(name, words, ds_words, text, screen, df=state.get('df', False))
    calls = [(c[0], c[1], struct.unpack('<HxxHH', c[2])) if c[0] == '00B2' else c for c in got['calls']]
    out = []
    data = bytearray(0x10000)
    for offset, value in ds_words:
        struct.pack_into('<H', data, offset, value & 0xFFFF)
    for offset, value in data_writes.items():
        data[offset] = value
    if calls != want['calls']:
        out.append(f'calls {calls} != {want["calls"]}')
    if got['exited'] != want['exited']:
        out.append('exit')
    if not want['exited']:
        if got['sp'] != want['sp']:
            out.append(f'stack {got["sp"]}')
        if got['df'] != want['df']:
            out.append('direction flag')
        if got['ds'] != ORACLE.DS:
            out.append('DS not restored')
        if 'ax' in want and got['ax'] != want['ax']:
            out.append(f'answer {got["ax"]}')
    if got['data'] != bytes(data):
        out.append('data segment')
    if got['out'] != _region(sizes[O], out_writes):
        out.append('output string')
    if got['screen'] != _region(sizes[S], screen_writes, screen):
        out.append('screen')
    if got['text'] != bytes(text).ljust(sizes[T], b'\0'):
        out.append('input string')
    return out


def _string(rng, longest=120):
    n = rng.choice([0, 1, 2, 79, 80, 81, rng.randrange(longest + 1)])
    return bytes(rng.randrange(1, 256) for _ in range(n))


def states(name, seed, count):
    """The named calls and `count` seeded random states of a routine."""
    rng = random.Random(f'{name}-{seed}')
    screen = bytes(rng.randrange(256) for _ in range(0x1400))
    named = {
        '00E4': [{'text': b'abc', 'width': w} for w in (0, 3, 4, 5, 6, 7, 80, 163)] + [{'text': b'', 'width': 1}],
        '0294': [{'text': t, 'at': 0x200, 'screen': screen, 'df': df} for t in (b'', b'a', b'abc') for df in (False, True)],
        '02B2': [{'text': b'Hi', 'attribute': 0x2F, 'position': p, 'mode': m, 'columns': 80, 'height': 16, 'screen': screen}
                 for p, m in ((1, 3), (81, 0x19), (81, 0x1A), (162, 0x101))],
        '036D': [{'mode': m, 'screen': screen} for m in (0, 3, 0x19, 0x1A, 0x101)],
        '039D': [{'text': b'oops', 'flag': f} for f in (0, 1, 0x100, 0xFF)],
        '0534': [{'char': 0x2D, 'count': n} for n in (0, 1, 80, 81)],
        '06BE': [{'text': b'bye'}],
        '08C0': [{'x': 100, 'y': 200}],
        '08E5': [{'left': 0, 'right': 639, 'top': 0, 'bottom': 479}, {'left': 0x9000, 'right': 1, 'top': 2, 'bottom': 3}],
    }[name]
    out = list(named)
    for _ in range(count):
        if name == '00E4':
            text = _string(rng)
            out.append({'text': text, 'width': rng.choice([rng.randrange(81), min(len(text[:80]) + rng.randrange(-3, 8), 80)
                                                           % 256, rng.randrange(81, 161)])})
        elif name == '0294':
            out.append({'text': _string(rng), 'at': 0x400 + rng.randrange(64), 'screen': screen,
                        'df': rng.random() < 0.5})
        elif name == '02B2':
            out.append({'text': _string(rng), 'attribute': rng.randrange(65536), 'position': rng.randrange(1, 1900),
                        'mode': rng.choice([0, 3, 0x19, 0x1A, 0xC8, rng.randrange(65536)]),
                        'columns': rng.choice([40, 80, 100]), 'height': rng.choice([8, 14, 16]), 'screen': screen})
        elif name == '036D':
            out.append({'mode': rng.choice([0, 0x19, 0x1A, rng.randrange(65536)]), 'screen': screen})
        elif name == '039D':
            out.append({'text': _string(rng), 'flag': rng.randrange(65536)})
        elif name == '0534':
            out.append({'char': rng.randrange(65536), 'count': rng.choice([rng.randrange(82), 80, 81])})
        elif name == '06BE':
            out.append({'text': _string(rng)})
        elif name == '08C0':
            out.append({'x': rng.randrange(65536), 'y': rng.randrange(65536)})
        else:
            out.append({k: rng.randrange(65536) for k in ('left', 'right', 'top', 'bottom')})
    return out


def comparison_problems(model=MODEL, seed=493, count=60):
    out = []
    machine = ORACLE.Machine()
    for name in NAMES:
        for i, state in enumerate(states(name, seed, count)):
            found = one(machine, model, name, state)
            if found:
                out.append(f'{name}, state {i}: {found[:3]}')
                break
    return out


def build(seed=493, count=60):
    return {'schema': 't493-library/1', 'edition': '96', 'seed': seed, 'random_per_routine': count,
            'calls': {name: len(states(name, seed, count)) for name in NAMES},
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
    print('F488 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
