#!/usr/bin/env python3
"""T207: the sundries and the directors' hand-out of the weekly statement: 06E8:0380 with 1B55:35F5, 364E, 38CA, 265B and 24BC:04C0 (F204).

    python3 runs/T207/check.py --check       the listing, the committed screens, then (with .cache) the saved season
    python3 runs/T207/check.py --record      write sundries-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F204 cites are present.
2. The screens (committed, `runs/*/session-*/step-*.json`): in each of the 61 distinct CASH FLOW statements Sundries are 0 or
   `max(500, trunc(Overdraft facility / 120) - 7000)` (the overdraft row is `364E`), and the Directors hand-out are 0.
3. The season (private, .cache/saves; rule 14): in the ten saves the human club's Sundries (`R+0x16`) are that formula of the club's value
   `35F5 = trunc((chairman's rating + 177 - club byte +0x33 + 16 - place) / 2) * 10000` in the nine league and cup weeks and 0 in the friendly week;
   the funds are positive and below 99,000,000 in each, so the directors' hand-out and the excess are not witnessed.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T206 = _load(206)
T205, T204 = T206.T205, T206.T204
T201, T197, T193, T189 = T206.T201, T206.T197, T206.T193, T206.T189
DS, GAME, HUMAN, cal = T189.DS, T189.GAME, T189.HUMAN, T201.cal
RECORD = HERE / 'sundries-r0001.json'
STAFF = T189.OFF['[DS:DCC8]']
CAP = 99_000_000

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_01.asm', '0380', 'enter 0xc, 0'),
    ('seg_06E8_01.asm', '0384', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_01.asm', '0387', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '038B', 'xor ah, ah'),
    ('seg_06E8_01.asm', '038D', 'imul ax, ax, 0x3e'),
    ('seg_06E8_01.asm', '0390', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_01.asm', '0394', 'add di, ax'),
    ('seg_06E8_01.asm', '0396', 'add di, 0xffc2'),
    ('seg_06E8_01.asm', '039A', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_01.asm', '039D', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_01.asm', '03A0', 'imul ax, word ptr [bp + 4], 0x5e'),
    ('seg_06E8_01.asm', '03A4', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '03A8', 'add di, ax'),
    ('seg_06E8_01.asm', '03AA', 'add di, 0xffa2'),
    ('seg_06E8_01.asm', '03AE', 'mov word ptr [bp - 8], di'),
    ('seg_06E8_01.asm', '03B1', 'mov word ptr [bp - 6], es'),
    ('seg_06E8_01.asm', '03B4', 'xor ax, ax'),
    ('seg_06E8_01.asm', '03B6', 'mov word ptr es:[di + 0x12], ax'),
    ('seg_06E8_01.asm', '03BA', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_06E8_01.asm', '03BE', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '03C2', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '03C5', 'xor ah, ah'),
    ('seg_06E8_01.asm', '03C7', 'mov si, ax'),
    ('seg_06E8_01.asm', '03C9', 'shl ax, 1'),
    ('seg_06E8_01.asm', '03CB', 'add ax, si'),
    ('seg_06E8_01.asm', '03CD', 'mov dx, ax'),
    ('seg_06E8_01.asm', '03CF', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_01.asm', '03D2', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '03D6', 'xor ah, ah'),
    ('seg_06E8_01.asm', '03D8', 'imul ax, ax, 0xae'),
    ('seg_06E8_01.asm', '03DC', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_01.asm', '03E0', 'add di, ax'),
    ('seg_06E8_01.asm', '03E2', 'add di, dx'),
    ('seg_06E8_01.asm', '03E4', 'add di, 0xff4f'),
    ('seg_06E8_01.asm', '03E8', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_01.asm', '03ED', 'je 0x3fa'),
    ('seg_06E8_01.asm', '03EF', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '03F2', 'cmp al, 1'),
    ('seg_06E8_01.asm', '03F4', 'jb 0x409'),
    ('seg_06E8_01.asm', '03F6', 'cmp al, 2'),
    ('seg_06E8_01.asm', '03F8', 'ja 0x409'),
    ('seg_06E8_01.asm', '03FA', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '03FD', 'xor ax, ax'),
    ('seg_06E8_01.asm', '03FF', 'mov word ptr es:[di + 0x16], ax'),
    ('seg_06E8_01.asm', '0403', 'mov word ptr es:[di + 0x18], ax'),
    ('seg_06E8_01.asm', '0407', 'jmp 0x43f'),
    ('seg_06E8_01.asm', '0409', 'push 0'),
    ('seg_06E8_01.asm', '040B', 'push 0x1f4'),
    ('seg_06E8_01.asm', '040E', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_01.asm', '0411', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '0415', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0417', 'push ax'),
    ('seg_06E8_01.asm', '0418', 'call far 1B55:364E'),
    ('seg_06E8_01.asm', '041D', 'mov cx, 0x78'),
    ('seg_06E8_01.asm', '0420', 'xor bx, bx'),
    ('seg_06E8_01.asm', '0422', 'call far 26C9:0A67'),
    ('seg_06E8_01.asm', '0427', 'add ax, 0xe4a8'),
    ('seg_06E8_01.asm', '042A', 'adc dx, -1'),
    ('seg_06E8_01.asm', '042D', 'push dx'),
    ('seg_06E8_01.asm', '042E', 'push ax'),
    ('seg_06E8_01.asm', '042F', 'call far 24BC:04C0'),
    ('seg_06E8_01.asm', '0434', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '0437', 'mov word ptr es:[di + 0x16], ax'),
    ('seg_06E8_01.asm', '043B', 'mov word ptr es:[di + 0x18], dx'),
    ('seg_06E8_01.asm', '043F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_01.asm', '0442', 'cmp word ptr es:[di + 0x30], 0'),
    ('seg_06E8_01.asm', '0447', 'jne 0x44c'),
    ('seg_06E8_01.asm', '0449', 'jmp 0x4d7'),
    ('seg_06E8_01.asm', '044C', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '044F', 'cmp word ptr es:[di + 0x54], 0'),
    ('seg_06E8_01.asm', '0454', 'jl 0x45f'),
    ('seg_06E8_01.asm', '0456', 'jg 0x4a8'),
    ('seg_06E8_01.asm', '0458', 'cmp word ptr es:[di + 0x52], 0'),
    ('seg_06E8_01.asm', '045D', 'jae 0x4a8'),
    ('seg_06E8_01.asm', '045F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_01.asm', '0462', 'mov ax, word ptr es:[di + 0x30]'),
    ('seg_06E8_01.asm', '0466', 'shl ax, 2'),
    ('seg_06E8_01.asm', '0469', 'les di, ptr [0xdcc8]'),
    ('seg_06E8_01.asm', '046D', 'add di, ax'),
    ('seg_06E8_01.asm', '046F', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_01.asm', '0473', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0475', 'mov dx, ax'),
    ('seg_06E8_01.asm', '0477', 'mov ax, 0xb0'),
    ('seg_06E8_01.asm', '047A', 'sub ax, dx'),
    ('seg_06E8_01.asm', '047C', 'add ax, 0x20'),
    ('seg_06E8_01.asm', '047F', 'shr ax, 2'),
    ('seg_06E8_01.asm', '0482', 'push ax'),
    ('seg_06E8_01.asm', '0483', 'call far 24BC:0D1C'),
    ('seg_06E8_01.asm', '0488', 'or al, al'),
    ('seg_06E8_01.asm', '048A', 'je 0x4a8'),
    ('seg_06E8_01.asm', '048C', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_01.asm', '048F', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '0493', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0495', 'push ax'),
    ('seg_06E8_01.asm', '0496', 'call far 1B55:38CA'),
    ('seg_06E8_01.asm', '049B', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '049E', 'mov word ptr es:[di + 0x12], ax'),
    ('seg_06E8_01.asm', '04A2', 'mov word ptr es:[di + 0x14], dx'),
    ('seg_06E8_01.asm', '04A6', 'jmp 0x4d7'),
    ('seg_06E8_01.asm', '04A8', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '04AB', 'cmp word ptr es:[di + 0x54], 0x5e6'),
    ('seg_06E8_01.asm', '04B1', 'jg 0x4bd'),
    ('seg_06E8_01.asm', '04B3', 'jl 0x4d7'),
    ('seg_06E8_01.asm', '04B5', 'cmp word ptr es:[di + 0x52], 0x9ec0'),
    ('seg_06E8_01.asm', '04BB', 'jbe 0x4d7'),
    ('seg_06E8_01.asm', '04BD', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '04C0', 'mov ax, word ptr es:[di + 0x52]'),
    ('seg_06E8_01.asm', '04C4', 'mov dx, word ptr es:[di + 0x54]'),
    ('seg_06E8_01.asm', '04C8', 'sub ax, 0x9ec0'),
    ('seg_06E8_01.asm', '04CB', 'sbb dx, 0x5e6'),
    ('seg_06E8_01.asm', '04CF', 'add word ptr es:[di + 0x16], ax'),
    ('seg_06E8_01.asm', '04D3', 'adc word ptr es:[di + 0x18], dx'),
    ('seg_06E8_01.asm', '04D7', 'leave'),
    ('seg_06E8_01.asm', '04D8', 'ret 2'),
    ('seg_1B55_06.asm', '35F5', 'enter 8, 0'),
    ('seg_1B55_06.asm', '35F9', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '35FC', 'push cs'),
    ('seg_1B55_06.asm', '35FD', 'call 0x265b'),
    ('seg_1B55_06.asm', '3600', 'mov dx, ax'),
    ('seg_1B55_06.asm', '3602', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_06.asm', '3606', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_06.asm', '360A', 'add di, ax'),
    ('seg_1B55_06.asm', '360C', 'mov ax, word ptr es:[di - 0xe]'),
    ('seg_1B55_06.asm', '3610', 'shl ax, 2'),
    ('seg_1B55_06.asm', '3613', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_06.asm', '3617', 'add di, ax'),
    ('seg_1B55_06.asm', '3619', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_06.asm', '361D', 'xor ah, ah'),
    ('seg_1B55_06.asm', '361F', 'add ax, dx'),
    ('seg_1B55_06.asm', '3621', 'cdq'),
    ('seg_1B55_06.asm', '3622', 'mov cx, 2'),
    ('seg_1B55_06.asm', '3625', 'idiv cx'),
    ('seg_1B55_06.asm', '3627', 'cdq'),
    ('seg_1B55_06.asm', '3628', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_06.asm', '362B', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_06.asm', '362E', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3631', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_06.asm', '3634', 'mov cx, 0x2710'),
    ('seg_1B55_06.asm', '3637', 'xor bx, bx'),
    ('seg_1B55_06.asm', '3639', 'call far 26C9:0A2A'),
    ('seg_1B55_06.asm', '363E', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '3641', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_06.asm', '3644', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '3647', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '364A', 'leave'),
    ('seg_1B55_06.asm', '364B', 'retf 2'),
    ('seg_1B55_06.asm', '364E', 'enter 4, 0'),
    ('seg_1B55_06.asm', '3652', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '3655', 'push cs'),
    ('seg_1B55_06.asm', '3656', 'call 0x35f5'),
    ('seg_1B55_06.asm', '3659', 'mov cx, 2'),
    ('seg_1B55_06.asm', '365C', 'xor bx, bx'),
    ('seg_1B55_06.asm', '365E', 'call far 26C9:0A2A'),
    ('seg_1B55_06.asm', '3663', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '3666', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_06.asm', '3669', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '366C', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '366F', 'leave'),
    ('seg_1B55_06.asm', '3670', 'retf 2'),
    ('seg_1B55_06.asm', '38CA', 'enter 4, 0'),
    ('seg_1B55_06.asm', '38CE', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '38D1', 'push cs'),
    ('seg_1B55_06.asm', '38D2', 'call 0x35f5'),
    ('seg_1B55_06.asm', '38D5', 'mov cx, 4'),
    ('seg_1B55_06.asm', '38D8', 'xor bx, bx'),
    ('seg_1B55_06.asm', '38DA', 'call far 26C9:0A67'),
    ('seg_1B55_06.asm', '38DF', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '38E2', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_06.asm', '38E5', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '38E8', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '38EB', 'leave'),
    ('seg_1B55_06.asm', '38EC', 'retf 2'),
    ('seg_1B55_04.asm', '265B', 'enter 8, 0'),
    ('seg_1B55_04.asm', '265F', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_04.asm', '2663', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_04.asm', '2667', 'add di, ax'),
    ('seg_1B55_04.asm', '2669', 'add di, 0xffc2'),
    ('seg_1B55_04.asm', '266D', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_04.asm', '2670', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_04.asm', '2673', 'cmp byte ptr es:[di + 0x36], 0'),
    ('seg_1B55_04.asm', '2678', 'jne 0x2691'),
    ('seg_1B55_04.asm', '267A', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_04.asm', '267D', 'shl ax, 3'),
    ('seg_1B55_04.asm', '2680', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_04.asm', '2684', 'add di, ax'),
    ('seg_1B55_04.asm', '2686', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_04.asm', '268A', 'xor ah, ah'),
    ('seg_1B55_04.asm', '268C', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '268F', 'jmp 0x269d'),
    ('seg_1B55_04.asm', '2691', 'les di, ptr [bp - 8]'),
    ('seg_1B55_04.asm', '2694', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_1B55_04.asm', '2698', 'xor ah, ah'),
    ('seg_1B55_04.asm', '269A', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '269D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_04.asm', '26A0', 'mov al, byte ptr es:[di + 0x33]'),
    ('seg_1B55_04.asm', '26A4', 'xor ah, ah'),
    ('seg_1B55_04.asm', '26A6', 'mov dx, ax'),
    ('seg_1B55_04.asm', '26A8', 'mov ax, 0xb1'),
    ('seg_1B55_04.asm', '26AB', 'sub ax, dx'),
    ('seg_1B55_04.asm', '26AD', 'add ax, 0x10'),
    ('seg_1B55_04.asm', '26B0', 'sub ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '26B3', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_04.asm', '26B6', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '26B9', 'leave'),
    ('seg_1B55_04.asm', '26BA', 'retf 2'),
    ('seg_24BC_01.asm', '04C0', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04C4', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04C7', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04CA', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04CD', 'jg 0x4d6'),
    ('seg_24BC_01.asm', '04CF', 'jl 0x4e4'),
    ('seg_24BC_01.asm', '04D1', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04D4', 'jbe 0x4e4'),
    ('seg_24BC_01.asm', '04D6', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04D9', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04DC', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04DF', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04E2', 'jmp 0x4f0'),
    ('seg_24BC_01.asm', '04E4', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04E7', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04EA', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '04ED', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '04F0', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '04F3', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '04F6', 'leave'),
    ('seg_24BC_01.asm', '04F7', 'retf 8'),
    ('seg_1B55_06.asm', '3AA6', 'les di, ptr [bp - 4]'),
    ('seg_1B55_06.asm', '3AA9', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_06.asm', '3AAD', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3AAF', 'mov di, ax'),
    ('seg_1B55_06.asm', '3AB1', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_06.asm', '3AB5', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3AB7', 'push ax'),
    ('seg_1B55_06.asm', '3AB8', 'push cs'),
    ('seg_1B55_06.asm', '3AB9', 'call 0x364e'),
    ('seg_1B55_06.asm', '3ABC', 'push dx'),
    ('seg_1B55_06.asm', '3ABD', 'push ax'),
    ('seg_1B55_06.asm', '3ABE', 'push 0x17'),
    ('seg_1B55_06.asm', '3AC0', 'push 0x4f'),
    ('seg_1B55_06.asm', '3AC2', 'push cs'),
    ('seg_1B55_06.asm', '3AC3', 'call 0x101e'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def w32(x):
    """A signed 32-bit value (the long registers dx:ax)."""
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def trunc_div(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def place_term(place, first_player_byte5):
    """1B55:265B (2673-2698): the club record's byte +0x36 if non-zero, else byte 5 of the 8-byte entry of the club's first word."""
    return place if place else first_player_byte5


def club_value(rating, rec33, place_or_byte5):
    """1B55:35F5: trunc((rating + (0xB1 - rec[0x33] + 0x10 - place)) / 2) as a signed 16-bit idiv, times 10000 (the long multiply)."""
    x = 0xB1 - rec33 + 0x10 - place_or_byte5
    return w32(trunc_div(rating + x, 2) * 10000)


def overdraft(value):
    """1B55:364E: twice the club value."""
    return w32(value * 2)


def handout(value):
    """1B55:38CA: a quarter of the club value (the signed 32-bit divide, truncating)."""
    return trunc_div(value, 4)


def maximum(a, b):
    """24BC:04C0: the signed 32-bit maximum."""
    return a if a > b else b


def sundries_base(ovd):
    """0380 (0409-043B): max(500, ovd / 120 - 7000) for a fixture with an opponent and a kind other than the friendlies 1, 2."""
    return maximum(500, w32(trunc_div(ovd, 120) - 7000))


def has_sundries(kind, opponent):
    return opponent != 0 and kind not in (1, 2)


def chance(rating):
    """0380 (0462-047F): the directors' draw is 1 in ((0xB0 - rating + 0x20) >> 2), a 16-bit value."""
    return ((0xB0 - rating + 0x20) & 0xFFFF) >> 2


def statement(kind, opponent, chairman, funds, rating, value, hit):
    """0380 in full: (directors' hand-out, sundries); `hit` is the outcome of the 1-in-`chance` draw, taken only when the chairman word is non-zero and the funds are negative."""
    direct, sund = 0, 0
    if has_sundries(kind, opponent):
        sund = sundries_base(overdraft(value))
    if chairman == 0:
        return direct, sund
    if funds < 0 and hit:
        return handout(value), sund
    if funds > CAP:
        sund = w32(sund + funds - CAP)
    return direct, sund


def values(img, club=HUMAN):
    """(chairman word, rating, byte +0x33, place, byte 5 of the first word's entry) of the club."""
    rec = T193.rec(img, club)
    chairman = rec[0x30] | rec[0x31] << 8
    first = rec[0] | rec[1] << 8
    return chairman, img[STAFF + 4 * chairman + 2], rec[0x33], rec[0x36], T193.p8(img, first)[5]


def parse_overdraft(s):
    return s['Overdraft facility']


def screen_survey(seen):
    cnt = dict(statements=len(seen), formula=0, zero=0, nonzero=0, directors_zero=0, overdrafts=set())
    mut = {'seven': 0, 'six': 0, 'div100': 0, 'div140': 0, 'plain': 0}
    for key in seen:
        s = dict(key)
        o, sd = s['Overdraft facility'], s['Sundries']
        cnt['formula'] += int(sd in (0, sundries_base(o)))
        cnt['zero'] += int(sd == 0)
        cnt['nonzero'] += int(sd != 0)
        cnt['directors_zero'] += int(s['Directors hand-out'] == 0)
        cnt['overdrafts'].add(o)
        mut['seven'] += int(sd not in (0, max(500, trunc_div(o, 120) - 8000)))
        mut['six'] += int(sd not in (0, max(500, trunc_div(o, 120) - 6000)))
        mut['div100'] += int(sd not in (0, max(500, trunc_div(o, 100) - 7000)))
        mut['div140'] += int(sd not in (0, max(500, trunc_div(o, 140) - 7000)))
        mut['plain'] += int(sd not in (0, trunc_div(o, 120)))
    cnt['overdrafts'] = sorted(cnt['overdrafts'])
    cnt['mutations'] = mut
    return cnt


VALUE_MUTATIONS = {
    'no_place': lambda r, c, p, b: club_value(r, c, 0),
    'no_rec33': lambda r, c, p, b: club_value(r, 0, p),
    'no_rating': lambda r, c, p, b: club_value(0, c, p),
    'plus_place': lambda r, c, p, b: w32(trunc_div(r + 0xB1 - c + 0x10 + p, 2) * 10000),
    'offset_0x20': lambda r, c, p, b: w32(trunc_div(r + 0xB1 - c + 0x20 - p, 2) * 10000),
    'base_0xB0': lambda r, c, p, b: w32(trunc_div(r + 0xB0 - c + 0x10 - p, 2) * 10000),
    'by_four': lambda r, c, p, b: w32(trunc_div(r + 0xB1 - c + 0x10 - p, 4) * 10000),
    'times_1000': lambda r, c, p, b: w32(trunc_div(r + 0xB1 - c + 0x10 - p, 2) * 1000),
}


def season_survey(games):
    cnt = dict(saves=0, overdrafts=[], formula_ok=0, friendly_zero=0, league_cup=0, directors_zero=0, funds_in_range=0, chairman=set(), ratings=set(), values=[])
    mut = {k: 0 for k in VALUE_MUTATIONS}
    for _, img in games:
        w = img[GAME]
        rec = T204.record_of(img)
        kind, opp = cal(img, HUMAN, w)[:2]
        chairman, rating, c33, place, b5 = values(img)
        value = club_value(rating, c33, place_term(place, b5))
        _, sund = statement(kind, opp, chairman, rec[0x52], rating, value, False)
        cnt['saves'] += 1
        cnt['formula_ok'] += int(sund == rec[0x16])
        if has_sundries(kind, opp):
            cnt['league_cup'] += 1
            for k, f in VALUE_MUTATIONS.items():
                m = max(500, trunc_div(overdraft(f(rating, c33, place_term(place, b5), b5)), 120) - 7000)
                mut[k] += int(m != rec[0x16])
        else:
            cnt['friendly_zero'] += int(rec[0x16] == 0)
        cnt['directors_zero'] += int(rec[0x12] == 0)
        cnt['funds_in_range'] += int(0 <= rec[0x52] <= CAP)
        cnt['chairman'].add(chairman)
        cnt['ratings'].add(rating)
        cnt['values'].append((w, value))
        if has_sundries(kind, opp):
            cnt['overdrafts'].append(overdraft(value))
    cnt['chairman'] = sorted(cnt['chairman'])
    cnt['ratings'] = sorted(cnt['ratings'])
    cnt['mutations'] = mut
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T207 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T207 listing ok: {len(CITED)} cited instructions')
    sc = screen_survey(T205.screens())
    if sc['statements'] < 61 or sc['formula'] != sc['statements'] or sc['directors_zero'] != sc['statements'] or sc['nonzero'] < 42 or 0 in sc['mutations'].values():
        raise SystemExit(f'T207 FAILED: the screens: {sc}')
    print(f"T207 screens ok: {sc['statements']} statements, {sc['nonzero']} with sundries = max(500, overdraft/120 - 7000) over the overdrafts {sc['overdrafts']}, "
          f"{sc['zero']} with none; the directors' hand-out is 0 in all; changed constants refused ({sc['mutations']})")
    out = {'screens': json.loads(json.dumps(sc))}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T207 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        if (ss['saves'], ss['formula_ok'], ss['league_cup'], ss['friendly_zero'], ss['directors_zero'], ss['funds_in_range']) != (10, 10, 9, 1, 10, 10):
            raise SystemExit(f'T207 FAILED: {ss}')
        if 0 in ss['mutations'].values():
            raise SystemExit(f'T207 FAILED: a changed reading is not refused: {ss}')
        if not set(ss['overdrafts']) <= set(sc['overdrafts']):
            raise SystemExit(f'T207 FAILED: the overdraft row of the screens is not the saves 364E: {ss}')
        print(f"T207 ok: {ss['saves']} saves: Sundries = the formula of the club value in the {ss['league_cup']} league and cup weeks and 0 in the friendly; chairman {ss['chairman']}, rating {ss['ratings']};")
        print(f"  the funds are in 0 ... 99,000,000 in all, so the directors' hand-out and the excess are not witnessed; changed readings contradicted by {ss['mutations']} saves")
        out['season'] = json.loads(json.dumps(ss))
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T207 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T207', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
