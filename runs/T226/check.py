#!/usr/bin/env python3
"""T226: what a match result does to the staff ratings of the two clubs (1998:1126 with 1B55:265B and 1B55:4A8F; the switch [DS:D6DD] set at 0AB9:E5EF), against the saved games (F223).

    python3 runs/T226/check.py --check       the listing (committed); then, with .cache, the saved games: the week between two saves that are one week apart is replayed fixture by fixture
    python3 runs/T226/check.py --record      write result-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F223 cites are present (the routine, the setup that sets the switch, the call with its arguments, the club's value 265B and the raise 4A8F).
2. The rule (the model below): after a match whose calendar kind is not 1, 2 or 9 the two clubs are moved: the first two staff members of the home club by `(v(away) - v(home)) / 32 + goals margin` (a win adds the margin, a defeat takes twice the margin), of the away club by
   `(v(home) - v(away)) / 32 +` (a win adds twice the margin, a defeat takes the margin), the divisions truncating toward 0, `v(c) = 0xB1 - rec[0x33] + 0x10 - place` (the place in the division, or the strength of the club's first player when it is 0), each rating clamped to 1 ... 0xB0 (4A8F).
3. The states (private, .cache/saves; rule 14): two saves one week apart (weeks 4 and 5): every fixture of the week, read from the later save's calendar and score bytes, moves the 160 staff ratings of its 80 clubs exactly as the rule says, on the earlier save's values;
   no other staff rating moves; each of five changed readings (the sign of the value term, the weights, the rounding, the venue, the clamp) fails on the same data.
Records hold counts and the digests of the saves (rule 14); no name.
"""
import argparse
import ast
import collections
import hashlib
import importlib.util
import json
import re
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


T225 = _load(225)
T224 = T225.T224
T216 = T225.T216
RECORD = HERE / 'result-r0001.json'
CITED = [   # (file, address, the listing's text)
    ('seg_1998_02.asm', '1126', 'enter 8, 0'),
    ('seg_1998_02.asm', '112A', 'mov al, byte ptr [0xd087]'),
    ('seg_1998_02.asm', '112D', 'xor ah, ah'),
    ('seg_1998_02.asm', '112F', 'mov dx, ax'),
    ('seg_1998_02.asm', '1131', 'mov al, byte ptr [0xd086]'),
    ('seg_1998_02.asm', '1134', 'xor ah, ah'),
    ('seg_1998_02.asm', '1136', 'sub ax, dx'),
    ('seg_1998_02.asm', '1138', 'cdq'),
    ('seg_1998_02.asm', '1139', 'xor ax, dx'),
    ('seg_1998_02.asm', '113B', 'sub ax, dx'),
    ('seg_1998_02.asm', '113D', 'mov word ptr [bp - 8], ax'),
    ('seg_1998_02.asm', '1140', 'push word ptr [bp + 8]'),
    ('seg_1998_02.asm', '1143', 'call far 1B55:265B'),
    ('seg_1998_02.asm', '1148', 'push ax'),
    ('seg_1998_02.asm', '1149', 'push word ptr [bp + 6]'),
    ('seg_1998_02.asm', '114C', 'call far 1B55:265B'),
    ('seg_1998_02.asm', '1151', 'pop dx'),
    ('seg_1998_02.asm', '1152', 'sub ax, dx'),
    ('seg_1998_02.asm', '1154', 'cdq'),
    ('seg_1998_02.asm', '1155', 'mov cx, 0x20'),
    ('seg_1998_02.asm', '1158', 'idiv cx'),
    ('seg_1998_02.asm', '115A', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '115D', 'mov al, byte ptr [0xd086]'),
    ('seg_1998_02.asm', '1160', 'cmp al, byte ptr [0xd087]'),
    ('seg_1998_02.asm', '1164', 'jbe 0x116e'),
    ('seg_1998_02.asm', '1166', 'mov ax, word ptr [bp - 8]'),
    ('seg_1998_02.asm', '1169', 'add word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '116C', 'jmp 0x1176'),
    ('seg_1998_02.asm', '116E', 'mov ax, word ptr [bp - 8]'),
    ('seg_1998_02.asm', '1171', 'shl ax, 1'),
    ('seg_1998_02.asm', '1173', 'sub word ptr [bp - 2], ax'),
    ('seg_1998_02.asm', '1176', 'push word ptr [bp + 6]'),
    ('seg_1998_02.asm', '1179', 'call far 1B55:265B'),
    ('seg_1998_02.asm', '117E', 'push ax'),
    ('seg_1998_02.asm', '117F', 'push word ptr [bp + 8]'),
    ('seg_1998_02.asm', '1182', 'call far 1B55:265B'),
    ('seg_1998_02.asm', '1187', 'pop dx'),
    ('seg_1998_02.asm', '1188', 'sub ax, dx'),
    ('seg_1998_02.asm', '118A', 'cdq'),
    ('seg_1998_02.asm', '118B', 'mov cx, 0x20'),
    ('seg_1998_02.asm', '118E', 'idiv cx'),
    ('seg_1998_02.asm', '1190', 'mov word ptr [bp - 4], ax'),
    ('seg_1998_02.asm', '1193', 'mov al, byte ptr [0xd087]'),
    ('seg_1998_02.asm', '1196', 'cmp al, byte ptr [0xd086]'),
    ('seg_1998_02.asm', '119A', 'jbe 0x11a6'),
    ('seg_1998_02.asm', '119C', 'mov ax, word ptr [bp - 8]'),
    ('seg_1998_02.asm', '119F', 'shl ax, 1'),
    ('seg_1998_02.asm', '11A1', 'add word ptr [bp - 4], ax'),
    ('seg_1998_02.asm', '11A4', 'jmp 0x11ac'),
    ('seg_1998_02.asm', '11A6', 'mov ax, word ptr [bp - 8]'),
    ('seg_1998_02.asm', '11A9', 'sub word ptr [bp - 4], ax'),
    ('seg_1998_02.asm', '11AC', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_1998_02.asm', '11B1', 'je 0x11c9'),
    ('seg_1998_02.asm', '11B3', 'push word ptr [bp + 8]'),
    ('seg_1998_02.asm', '11B6', 'push word ptr [bp - 2]'),
    ('seg_1998_02.asm', '11B9', 'call far 1B55:4A8F'),
    ('seg_1998_02.asm', '11BE', 'push word ptr [bp + 6]'),
    ('seg_1998_02.asm', '11C1', 'push word ptr [bp - 4]'),
    ('seg_1998_02.asm', '11C4', 'call far 1B55:4A8F'),
    ('seg_1998_02.asm', '11C9', 'push word ptr [bp + 8]'),
    ('seg_1998_02.asm', '11CC', 'push word ptr [bp + 6]'),
    ('seg_1998_02.asm', '11CF', 'push cs'),
    ('seg_1998_02.asm', '11D0', 'call 0x1b99'),
    ('seg_1998_02.asm', '11D3', 'or al, al'),
    ('seg_1998_02.asm', '11D5', 'je 0x11e4'),
    ('seg_1998_02.asm', '11D7', 'cmp byte ptr [0xd075], 0'),
    ('seg_1998_02.asm', '11DC', 'jne 0x11e4'),
    ('seg_1998_02.asm', '11DE', 'push bp'),
    ('seg_1998_02.asm', '11DF', 'call 0x10ca'),
    ('seg_1998_02.asm', '11E2', 'jmp 0x11e8'),
    ('seg_1998_02.asm', '11E4', 'push bp'),
    ('seg_1998_02.asm', '11E5', 'call 0xf06'),
    ('seg_1998_02.asm', '11E8', 'leave'),
    ('seg_1998_02.asm', '11E9', 'retf 4'),
    ('seg_0AB9_21.asm', 'E5EF', 'enter 4, 0'),
    ('seg_0AB9_21.asm', 'E5F3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_21.asm', 'E5F6', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_0AB9_21.asm', 'E5FA', 'mov si, ax'),
    ('seg_0AB9_21.asm', 'E5FC', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'E5FE', 'add ax, si'),
    ('seg_0AB9_21.asm', 'E600', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'E602', 'mov di, word ptr ss:[di - 2]'),
    ('seg_0AB9_21.asm', 'E606', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_0AB9_21.asm', 'E60A', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E60C', 'imul ax, ax, 0xae'),
    ('seg_0AB9_21.asm', 'E610', 'les di, ptr [0xd7ca]'),
    ('seg_0AB9_21.asm', 'E614', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E616', 'add di, dx'),
    ('seg_0AB9_21.asm', 'E618', 'add di, 0xff4f'),
    ('seg_0AB9_21.asm', 'E61C', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_21.asm', 'E61F', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_21.asm', 'E622', 'cmp byte ptr es:[di], 1'),
    ('seg_0AB9_21.asm', 'E626', 'je 0xe634'),
    ('seg_0AB9_21.asm', 'E628', 'cmp byte ptr es:[di], 2'),
    ('seg_0AB9_21.asm', 'E62C', 'je 0xe634'),
    ('seg_0AB9_21.asm', 'E62E', 'cmp byte ptr es:[di], 9'),
    ('seg_0AB9_21.asm', 'E632', 'jne 0xe638'),
    ('seg_0AB9_21.asm', 'E634', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'E636', 'jmp 0xe63a'),
    ('seg_0AB9_21.asm', 'E638', 'mov al, 1'),
    ('seg_0AB9_21.asm', 'E63A', 'mov byte ptr [0xd6dd], al'),
    ('seg_0AB9_21.asm', 'E63D', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'E63F', 'mov word ptr [0xd086], ax'),
    ('seg_0AB9_21.asm', 'E642', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_21.asm', 'E645', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_21.asm', 'E648', 'mov byte ptr ss:[di - 7], al'),
    ('seg_0AB9_21.asm', 'E64C', 'mov di, word ptr ss:[di - 2]'),
    ('seg_0AB9_21.asm', 'E650', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_0AB9_21.asm', 'E654', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E656', 'mov word ptr [0xd6e6], ax'),
    ('seg_0AB9_21.asm', 'E659', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E65C', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_21.asm', 'E660', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E662', 'mov word ptr [0xd6e4], ax'),
    ('seg_0AB9_21.asm', 'E665', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_21.asm', 'E669', 'and al, 0xf'),
    ('seg_0AB9_21.asm', 'E66B', 'cmp al, 1'),
    ('seg_0AB9_21.asm', 'E66D', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'E66F', 'jne 0xe672'),
    ('seg_0AB9_21.asm', 'E671', 'inc ax'),
    ('seg_0AB9_21.asm', 'E672', 'mov byte ptr [0xd29], al'),
    ('seg_0AB9_21.asm', 'E675', 'leave'),
    ('seg_0AB9_21.asm', 'E676', 'ret 4'),
    ('seg_0AB9_21.asm', 'E740', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_21.asm', 'E743', 'mov di, word ptr ss:[di - 2]'),
    ('seg_0AB9_21.asm', 'E747', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_0AB9_21.asm', 'E74B', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E74D', 'push ax'),
    ('seg_0AB9_21.asm', 'E74E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_21.asm', 'E751', 'push di'),
    ('seg_0AB9_21.asm', 'E752', 'call 0xe532'),
    ('seg_0AB9_21.asm', 'E755', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_21.asm', 'E758', 'mov di, word ptr ss:[di - 2]'),
    ('seg_0AB9_21.asm', 'E75C', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_0AB9_21.asm', 'E760', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E762', 'push ax'),
    ('seg_0AB9_21.asm', 'E763', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E766', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_21.asm', 'E76A', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E76C', 'push ax'),
    ('seg_0AB9_21.asm', 'E76D', 'call far 1998:1126'),
    ('seg_0AB9_21.asm', 'E772', 'mov di, 0xd086'),
    ('seg_0AB9_21.asm', 'E775', 'push ds'),
    ('seg_0AB9_21.asm', 'E776', 'push di'),
    ('seg_0AB9_21.asm', 'E777', 'mov di, 0xd087'),
    ('seg_0AB9_21.asm', 'E77A', 'push ds'),
    ('seg_0AB9_21.asm', 'E77B', 'push di'),
    ('seg_0AB9_21.asm', 'E77C', 'push 1'),
    ('seg_0AB9_21.asm', 'E77E', 'call far 24BC:0203'),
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
    ('seg_1B55_07.asm', '4A8F', 'enter 0xc, 0'),
    ('seg_1B55_07.asm', '4A93', 'imul ax, word ptr [bp + 8], 0x3e'),
    ('seg_1B55_07.asm', '4A97', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '4A9B', 'add di, ax'),
    ('seg_1B55_07.asm', '4A9D', 'add di, 0xffc2'),
    ('seg_1B55_07.asm', '4AA1', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_07.asm', '4AA4', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_07.asm', '4AA7', 'mov byte ptr [bp - 3], 0'),
    ('seg_1B55_07.asm', '4AAB', 'jmp 0x4ab0'),
    ('seg_1B55_07.asm', '4AAD', 'inc byte ptr [bp - 3]'),
    ('seg_1B55_07.asm', '4AB0', 'mov al, byte ptr [bp - 3]'),
    ('seg_1B55_07.asm', '4AB3', 'cwde'),
    ('seg_1B55_07.asm', '4AB4', 'shl ax, 1'),
    ('seg_1B55_07.asm', '4AB6', 'les di, ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4AB9', 'add di, ax'),
    ('seg_1B55_07.asm', '4ABB', 'cmp word ptr es:[di + 0x28], 0'),
    ('seg_1B55_07.asm', '4AC0', 'je 0x4b12'),
    ('seg_1B55_07.asm', '4AC2', 'mov al, byte ptr [bp - 3]'),
    ('seg_1B55_07.asm', '4AC5', 'cwde'),
    ('seg_1B55_07.asm', '4AC6', 'shl ax, 1'),
    ('seg_1B55_07.asm', '4AC8', 'les di, ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4ACB', 'add di, ax'),
    ('seg_1B55_07.asm', '4ACD', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_1B55_07.asm', '4AD1', 'shl ax, 2'),
    ('seg_1B55_07.asm', '4AD4', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_07.asm', '4AD8', 'add di, ax'),
    ('seg_1B55_07.asm', '4ADA', 'mov word ptr [bp - 0xc], di'),
    ('seg_1B55_07.asm', '4ADD', 'mov word ptr [bp - 0xa], es'),
    ('seg_1B55_07.asm', '4AE0', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '4AE4', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4AE6', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_07.asm', '4AE9', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4AEC', 'add word ptr [bp - 2], ax'),
    ('seg_1B55_07.asm', '4AEF', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_07.asm', '4AF3', 'jge 0x4afc'),
    ('seg_1B55_07.asm', '4AF5', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_07.asm', '4AFA', 'jmp 0x4b08'),
    ('seg_1B55_07.asm', '4AFC', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_1B55_07.asm', '4B01', 'jle 0x4b08'),
    ('seg_1B55_07.asm', '4B03', 'mov word ptr [bp - 2], 0xb0'),
    ('seg_1B55_07.asm', '4B08', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_07.asm', '4B0B', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '4B0E', 'mov byte ptr es:[di + 2], al'),
    ('seg_1B55_07.asm', '4B12', 'cmp byte ptr [bp - 3], 1'),
    ('seg_1B55_07.asm', '4B16', 'jne 0x4aad'),
    ('seg_1B55_07.asm', '4B18', 'leave'),
    ('seg_1B55_07.asm', '4B19', 'retf 4'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


# ---------------------------------------------------------------- the model: the value of a club, the two moves, the clamp

WEIGHTS = (1, 2, 2, 1)             # 1166, 1171, 119C, 11A9: the margin counts once for a home win, twice for a home defeat, twice for an away win, once for an away defeat
DIVISOR = 32                       # 1155, 118B: idiv by 0x20
NOT_COUNTED = (1, 2, 9)            # E622 ... E632: the kinds of calendar entry that leave [DS:D6DD] at 0 (friendlies and the testimonial)
BASE, BONUS = 0xB1, 0x10           # 26A8, 26AD: the value of a club is 0xB1 - rec[0x33] + 0x10 - its place
RATING_MAX = 0xB0                  # 4AFC: the ratings stay in 1 ... 0xB0
CLUB_STRENGTH, CLUB_PLACE = 0x33, 0x36
HOME, PLAYED = 1, 4                # the calendar entry's third byte: the venue (low nibble, 1 for the home club) and the status (high nibble, 4 once played)
STAFF_WORDS = (0, 1)               # the first two staff words of the club record (+0x28, +0x2A): the ones 4A8F moves
CLUBS = T225.CLUBS


def divide(a, floor=False):
    """idiv by 0x20: truncating toward 0 (the original); `floor` is the changed reading."""
    return a // DIVISOR if floor else int(a / DIVISOR)


def value(strength, place, first_player):
    """1B55:265B: a club's value from its record byte +0x33, its place in the division (byte +0x36) or, with place 0, byte 5 of its first player's 8 byte entry."""
    return BASE - strength + BONUS - (place or first_player)


def terms(value_home, value_away, sign=1, floor=False):
    """The value terms of the two moves (1126 up to 115A, 1190): what the opponent is worth above the club, over 32."""
    return sign * divide(value_away - value_home, floor), sign * divide(value_home - value_away, floor)


def deltas(value_home, value_away, goals_home, goals_away, weights=WEIGHTS, sign=1, floor=False):
    """1998:1126: the moves of the home club and of the away club."""
    lead = goals_home - goals_away         # the home club's lead (a defeat is negative)
    home_win, home_defeat, away_win, away_defeat = weights
    xh, xa = terms(value_home, value_away, sign, floor)
    dh = xh + home_win * max(lead, 0) + home_defeat * min(lead, 0)
    da = xa + away_win * max(-lead, 0) + away_defeat * min(-lead, 0)
    return dh, da


def moved(rating, delta, clamp=True):
    """1B55:4A8F: a staff rating moved by `delta`, kept in 1 ... 0xB0."""
    return min(max(rating + delta, 1), RATING_MAX) if clamp else rating + delta


class Game(T225.Image):
    """A saved game with the club record, the calendar and the score bytes."""

    def record(self, club):
        o = T225.BLOCKS['[DS:D7C2]'] + 62 * (club - 1)
        return self.img[o:o + 62]

    def calendar(self, club, week):
        o = T225.BLOCKS['[DS:D7CA]'] + 174 * (club - 1) + 3 * (week - 1)
        return tuple(self.img[o:o + 3])

    def score(self, club, week):
        return self.img[T225.BLOCKS['[DS:D7CE]'] + 58 * (club - 1) + week - 1]

    def player5(self, player):
        return self.img[T225.BLOCKS['[DS:D7BA]'] + 8 * player + 5]

    def value(self, club):
        r = self.record(club)
        return value(r[CLUB_STRENGTH], r[CLUB_PLACE], self.player5(r[0] | r[1] << 8))

    def rating(self, club, kind):
        word = self.word(club, kind)
        return self.entry(word)['rating'] if word else None


def fixtures(game, home=HOME):
    """The played fixtures of the game's week, as the home club's calendar entry gives them: [(home, away, kind, home goals, away goals)] (the score byte: the club's goals low, the opponent's high)."""
    out = []
    for c in range(1, CLUBS + 1):
        kind, opponent, v = game.calendar(c, game.week)
        if v >> 4 == PLAYED and v & 15 == home:
            s = game.score(c, game.week)
            out.append((c, opponent, kind, s & 15, s >> 4))
    return out


def replay(pre, post, sign=1, weights=WEIGHTS, floor=False, home=HOME, clamp=True):
    """The week of `post` (one week after `pre`) fixture by fixture over the values of `pre`: the counts of what the rule explains and of what it does not."""
    c = collections.Counter()
    expect = {}
    for h, a, kind, gh, ga in fixtures(post, home):
        c['fixtures'] += 1
        if kind in NOT_COUNTED:
            continue
        c['counted fixtures'] += 1
        c['home wins'] += gh > ga
        c['draws'] += gh == ga
        c['away wins'] += ga > gh
        vh, va = pre.value(h), pre.value(a)
        c['fixtures with a value term'] += any(terms(vh, va))
        dh, da = deltas(vh, va, gh, ga, weights, sign, floor)
        for club, d in ((h, dh), (a, da)):
            for k in STAFF_WORDS:
                if pre.word(club, k):
                    expect[club, k] = moved(pre.rating(club, k), d, clamp)
                    c['entries moved by the rule'] += d != 0
                    c['entries clamped'] += moved(pre.rating(club, k), d) != pre.rating(club, k) + d
    for club in range(1, CLUBS + 1):
        for k in STAFF_WORDS:
            w = pre.word(club, k)
            if not w:
                continue
            after = post.entry(w)['rating']
            if (club, k) in expect:
                c['entries compared'] += 1
                c['entries exact'] += after == expect[club, k]
            else:
                c['other entries compared'] += 1
                c['other entries moved'] += after != pre.entry(w)['rating']
    return c


# ---------------------------------------------------------------- the saved games

def games():
    """[(name, Game, sha)] of the saves of T225's line of play found under .cache/saves."""
    out = []
    for name in T225.SEQ:
        f = ROOT / '.cache' / 'saves' / name / 'SAVE1.1-0'
        if f.exists():
            out.append((name, Game(f.read_bytes()), hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


CONTROLS = {        # the changed readings the same data must refuse
    'the value term with the other sign': dict(sign=-1),
    'the weights of home and away exchanged': dict(weights=(2, 1, 1, 2)),
    'the value term rounded down': dict(floor=True),
    'the home club read as the venue 0': dict(home=0),
    'no clamp': dict(clamp=False),
}


def survey(states):
    """The counts over the pairs of saves one week apart (not in a week of the manager's award, F221: that raise would be mixed in)."""
    c = collections.Counter()
    for (_, pre, _), (_, post, _) in zip(states, states[1:]):
        if post.week != pre.week + 1:
            continue
        if post.week in T224.month_weeks():
            c['pairs in an award week skipped'] += 1
            continue
        c['pairs of one week'] += 1
        c.update(replay(pre, post))
        for label, kw in CONTROLS.items():
            r = replay(pre, post, **kw)
            c[f'control, {label}: entries not exact'] += r['entries compared'] - r['entries exact']
    return dict(sorted(c.items()))


def invariants(c):
    """What the saves must bear out: the list of what fails."""
    c = collections.Counter(c)
    bad = []
    if not c['pairs of one week']:
        bad.append('no pair of one week')
    if c['entries compared'] != c['entries exact']:
        bad.append('an entry is not moved as the rule says')
    if c['other entries moved']:
        bad.append('a club without a fixture moved')
    if c['counted fixtures'] != c['home wins'] + c['draws'] + c['away wins']:
        bad.append('the results do not add up')
    bad += [label for label in CONTROLS if not c[f'control, {label}: entries not exact']]
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T226 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T226 listing ok: {len(CITED)} cited instructions')
    states = games()
    if len(states) < 2:
        print('T226 states skipped: no saves under .cache (rule 14)')
        return
    counts = survey(states)
    bad = invariants(counts)
    if bad:
        raise SystemExit(f'T226 FAILED: {bad}: {counts}')
    print(f'T226 states ok: {len(states)} saves; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T226 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T226', 'counts': counts, 'games': {n: s for n, _, s in states}}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
