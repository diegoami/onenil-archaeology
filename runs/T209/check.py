#!/usr/bin/env python3
"""T209: the cup appearance money of the weekly statement: 1B55:34B1 with DS:108A, posted by the cup draws 06E8:0AD1 and 1384 and by the final's winner 1B55:72D6 (F206).

    python3 runs/T209/check.py --check       the listing and the tables (committed), the committed screens, then (with .cache) the ten saves
    python3 runs/T209/check.py --record      write prize-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F206 cites are present.
2. The tables (committed, static data dump): DS:108A (nine words, the prize in thousands by calendar kind), DS:02FC (the next-round weeks) and DS:A26A (the kind of each week) are pinned by digest.
3. The screens (committed, `runs/*/session-*/step-*.json`): in the 61 distinct CASH FLOW statements the Prize money is 0 or a sum of at most two table prizes (25,000, 40,000, 50,000, 100,000 occur).
4. The saves (private, .cache/saves; rule 14): in the ten saves the printed prize (`R+0x26`) is the sum of the draw posting (the week's kind is 3 or 4 and not a final: the human has a fixture of that kind with an opponent
   in the next round's week) and the final posting (a domestic final week, the human's win), 25,000 in the weeks 25 and 37 and 0 in the other eight; changed readings are refused.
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


T208 = _load(208)
T207, T206, T205, T204 = T208.T207, T208.T206, T208.T205, T208.T204
T201, T193, T189 = T208.T201, T208.T193, T208.T189
DS, GAME, HUMAN, cal = T189.DS, T189.GAME, T189.HUMAN, T201.cal
RECORD = HERE / 'prize-r0001.json'
TABLE_SHAS = {
    (0x108A, 18): '55af91537db6aaa6d7d2a4f8419134304a04371dd03b335b8477af6f14b0cc37',
    (0x2FC, 59): 'b016011d341f1b577defd9d5b5fda6c4dffa0467037ca3f475f762d6f1e6ae15',
    (0xA26A, 59): '8f73cee8a35bcc6ce979ec71e19d5ebe1207af09855c091b2b53f6c909e84232',
}
DOMESTIC_FINALS = {0x25: 3, 0x33: 4}                       # 1B55:73D5's calls (F184): the weeks of the League Cup and FA Cup finals
EUROPEAN_FINALS = {0x30: 7, 0x35: 8, 0x39: 6}

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_05.asm', '34B1', 'enter 4, 0'),
    ('seg_1B55_05.asm', '34B5', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_05.asm', '34B8', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_1B55_05.asm', '34BD', 'je 0x3511'),
    ('seg_1B55_05.asm', '34BF', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '34C2', 'mov si, ax'),
    ('seg_1B55_05.asm', '34C4', 'shl ax, 1'),
    ('seg_1B55_05.asm', '34C6', 'add ax, si'),
    ('seg_1B55_05.asm', '34C8', 'mov dx, ax'),
    ('seg_1B55_05.asm', '34CA', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_05.asm', '34CD', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_05.asm', '34D1', 'xor ah, ah'),
    ('seg_1B55_05.asm', '34D3', 'imul ax, ax, 0xae'),
    ('seg_1B55_05.asm', '34D7', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_05.asm', '34DB', 'add di, ax'),
    ('seg_1B55_05.asm', '34DD', 'add di, dx'),
    ('seg_1B55_05.asm', '34DF', 'cmp byte ptr es:[di - 0xb0], 0'),
    ('seg_1B55_05.asm', '34E5', 'je 0x3511'),
    ('seg_1B55_05.asm', '34E7', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '34EA', 'mov si, ax'),
    ('seg_1B55_05.asm', '34EC', 'shl ax, 1'),
    ('seg_1B55_05.asm', '34EE', 'add ax, si'),
    ('seg_1B55_05.asm', '34F0', 'mov dx, ax'),
    ('seg_1B55_05.asm', '34F2', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_05.asm', '34F5', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_05.asm', '34F9', 'xor ah, ah'),
    ('seg_1B55_05.asm', '34FB', 'imul ax, ax, 0xae'),
    ('seg_1B55_05.asm', '34FF', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_05.asm', '3503', 'add di, ax'),
    ('seg_1B55_05.asm', '3505', 'add di, dx'),
    ('seg_1B55_05.asm', '3507', 'mov al, byte ptr es:[di - 0xb1]'),
    ('seg_1B55_05.asm', '350C', 'cmp al, byte ptr [bp + 6]'),
    ('seg_1B55_05.asm', '350F', 'je 0x3513'),
    ('seg_1B55_05.asm', '3511', 'jmp 0x3577'),
    ('seg_1B55_05.asm', '3513', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3516', 'mov si, ax'),
    ('seg_1B55_05.asm', '3518', 'shl ax, 1'),
    ('seg_1B55_05.asm', '351A', 'add ax, si'),
    ('seg_1B55_05.asm', '351C', 'mov dx, ax'),
    ('seg_1B55_05.asm', '351E', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_05.asm', '3521', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_05.asm', '3525', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3527', 'imul ax, ax, 0xae'),
    ('seg_1B55_05.asm', '352B', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_05.asm', '352F', 'add di, ax'),
    ('seg_1B55_05.asm', '3531', 'add di, dx'),
    ('seg_1B55_05.asm', '3533', 'mov al, byte ptr es:[di - 0xb1]'),
    ('seg_1B55_05.asm', '3538', 'cwde'),
    ('seg_1B55_05.asm', '3539', 'mov di, ax'),
    ('seg_1B55_05.asm', '353B', 'shl di, 1'),
    ('seg_1B55_05.asm', '353D', 'mov ax, word ptr [di + 0x108a]'),
    ('seg_1B55_05.asm', '3541', 'xor dx, dx'),
    ('seg_1B55_05.asm', '3543', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_05.asm', '3546', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_05.asm', '3549', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_05.asm', '354C', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '354F', 'mov cx, 0x3e8'),
    ('seg_1B55_05.asm', '3552', 'xor bx, bx'),
    ('seg_1B55_05.asm', '3554', 'call far 26C9:0A2A'),
    ('seg_1B55_05.asm', '3559', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_05.asm', '355C', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_05.asm', '355F', 'mov cx, word ptr [bp - 4]'),
    ('seg_1B55_05.asm', '3562', 'mov bx, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3565', 'imul ax, word ptr [bp + 0xa], 0x5e'),
    ('seg_1B55_05.asm', '3569', 'les di, ptr [0xdcc4]'),
    ('seg_1B55_05.asm', '356D', 'add di, ax'),
    ('seg_1B55_05.asm', '356F', 'add word ptr es:[di - 0x3c], cx'),
    ('seg_1B55_05.asm', '3573', 'adc word ptr es:[di - 0x3a], bx'),
    ('seg_1B55_05.asm', '3577', 'leave'),
    ('seg_1B55_05.asm', '3578', 'retf 6'),
    ('seg_06E8_01.asm', '0B8F', 'push word ptr [bp - 4]'),
    ('seg_06E8_01.asm', '0B92', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_01.asm', '0B95', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0B97', 'push ax'),
    ('seg_06E8_01.asm', '0B98', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_01.asm', '0B9B', 'push ax'),
    ('seg_06E8_01.asm', '0B9C', 'push 1'),
    ('seg_06E8_01.asm', '0B9E', 'call 0x8a3'),
    ('seg_06E8_01.asm', '0BA1', 'cmp byte ptr [bp + 8], 8'),
    ('seg_06E8_01.asm', '0BA5', 'je 0xbad'),
    ('seg_06E8_01.asm', '0BA7', 'cmp byte ptr [bp + 8], 0x17'),
    ('seg_06E8_01.asm', '0BAB', 'jne 0xbaf'),
    ('seg_06E8_01.asm', '0BAD', 'jmp 0xc1f'),
    ('seg_06E8_01.asm', '0BAF', 'mov byte ptr [0x2d6], 1'),
    ('seg_06E8_01.asm', '0BB4', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_01.asm', '0BB7', 'push ax'),
    ('seg_06E8_01.asm', '0BB8', 'push 1'),
    ('seg_06E8_01.asm', '0BBA', 'push cs'),
    ('seg_06E8_01.asm', '0BBB', 'call 0x1b31'),
    ('seg_06E8_01.asm', '0BBE', 'mov byte ptr [0x2d6], 0'),
    ('seg_06E8_01.asm', '0BC3', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_01.asm', '0BC6', 'cmp al, 0xe'),
    ('seg_06E8_01.asm', '0BC8', 'je 0xbde'),
    ('seg_06E8_01.asm', '0BCA', 'cmp al, 0x12'),
    ('seg_06E8_01.asm', '0BCC', 'je 0xbde'),
    ('seg_06E8_01.asm', '0BCE', 'cmp al, 0x19'),
    ('seg_06E8_01.asm', '0BD0', 'je 0xbde'),
    ('seg_06E8_01.asm', '0BD2', 'cmp al, 0x1d'),
    ('seg_06E8_01.asm', '0BD4', 'je 0xbde'),
    ('seg_06E8_01.asm', '0BD6', 'cmp al, 0x23'),
    ('seg_06E8_01.asm', '0BD8', 'je 0xbde'),
    ('seg_06E8_01.asm', '0BDA', 'cmp al, 0x29'),
    ('seg_06E8_01.asm', '0BDC', 'jne 0xbe9'),
    ('seg_06E8_01.asm', '0BDE', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_01.asm', '0BE1', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0BE3', 'push ax'),
    ('seg_06E8_01.asm', '0BE4', 'call far 1B55:3D6D'),
    ('seg_06E8_01.asm', '0BE9', 'les di, ptr [bp - 0xa]'),
    ('seg_06E8_01.asm', '0BEC', 'mov al, byte ptr es:[di + 3]'),
    ('seg_06E8_01.asm', '0BF0', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0BF2', 'mov word ptr [bp - 0xc], ax'),
    ('seg_06E8_01.asm', '0BF5', 'mov ax, 1'),
    ('seg_06E8_01.asm', '0BF8', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0BFB', 'ja 0xc1f'),
    ('seg_06E8_01.asm', '0BFD', 'mov word ptr [bp - 2], ax'),
    ('seg_06E8_01.asm', '0C00', 'jmp 0xc05'),
    ('seg_06E8_01.asm', '0C02', 'inc word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0C05', 'push word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0C08', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_01.asm', '0C0B', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0C0D', 'push ax'),
    ('seg_06E8_01.asm', '0C0E', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_01.asm', '0C11', 'push ax'),
    ('seg_06E8_01.asm', '0C12', 'call far 1B55:34B1'),
    ('seg_06E8_01.asm', '0C17', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0C1A', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_06E8_01.asm', '0C1D', 'jne 0xc02'),
    ('seg_06E8_01.asm', '0C1F', 'leave'),
    ('seg_06E8_01.asm', '0C20', 'retf 4'),
    ('seg_06E8_02.asm', '14CB', 'push word ptr [bp - 4]'),
    ('seg_06E8_02.asm', '14CE', 'push word ptr [bp + 8]'),
    ('seg_06E8_02.asm', '14D1', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_02.asm', '14D4', 'push ax'),
    ('seg_06E8_02.asm', '14D5', 'call far 1B55:34B1'),
    ('seg_06E8_02.asm', '14DA', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_02.asm', '14DD', 'cmp ax, word ptr [bp - 6]'),
    ('seg_06E8_02.asm', '14E0', 'jne 0x14c8'),
    ('seg_06E8_02.asm', '14E2', 'leave'),
    ('seg_1B55_11.asm', '72D6', 'enter 6, 0'),
    ('seg_1B55_11.asm', '72DA', 'cmp byte ptr [bp + 0xa], 8'),
    ('seg_1B55_11.asm', '72DE', 'jne 0x7328'),
    ('seg_1B55_11.asm', '72E0', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '72E3', 'push word ptr ss:[di + 8]'),
    ('seg_1B55_11.asm', '72E7', 'push 0x30'),
    ('seg_1B55_11.asm', '72E9', 'push 0x35'),
    ('seg_1B55_11.asm', '72EB', 'push cs'),
    ('seg_1B55_11.asm', '72EC', 'call 0x1ada'),
    ('seg_1B55_11.asm', '72EF', 'or al, al'),
    ('seg_1B55_11.asm', '72F1', 'je 0x72ff'),
    ('seg_1B55_11.asm', '72F3', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '72F6', 'mov ax, word ptr ss:[di + 8]'),
    ('seg_1B55_11.asm', '72FA', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_11.asm', '72FD', 'jmp 0x7326'),
    ('seg_1B55_11.asm', '72FF', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '7302', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_1B55_11.asm', '7306', 'mov si, ax'),
    ('seg_1B55_11.asm', '7308', 'shl ax, 1'),
    ('seg_1B55_11.asm', '730A', 'add ax, si'),
    ('seg_1B55_11.asm', '730C', 'mov dx, ax'),
    ('seg_1B55_11.asm', '730E', 'imul ax, word ptr ss:[di + 8], 0xae'),
    ('seg_1B55_11.asm', '7314', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_11.asm', '7318', 'add di, ax'),
    ('seg_1B55_11.asm', '731A', 'add di, dx'),
    ('seg_1B55_11.asm', '731C', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_11.asm', '7321', 'xor ah, ah'),
    ('seg_1B55_11.asm', '7323', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_11.asm', '7326', 'jmp 0x736e'),
    ('seg_1B55_11.asm', '7328', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '732B', 'push word ptr ss:[di + 8]'),
    ('seg_1B55_11.asm', '732F', 'push word ptr ss:[di + 6]'),
    ('seg_1B55_11.asm', '7333', 'push cs'),
    ('seg_1B55_11.asm', '7334', 'call 0x1735'),
    ('seg_1B55_11.asm', '7337', 'or al, al'),
    ('seg_1B55_11.asm', '7339', 'je 0x7347'),
    ('seg_1B55_11.asm', '733B', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '733E', 'mov ax, word ptr ss:[di + 8]'),
    ('seg_1B55_11.asm', '7342', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_11.asm', '7345', 'jmp 0x736e'),
    ('seg_1B55_11.asm', '7347', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '734A', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_1B55_11.asm', '734E', 'mov si, ax'),
    ('seg_1B55_11.asm', '7350', 'shl ax, 1'),
    ('seg_1B55_11.asm', '7352', 'add ax, si'),
    ('seg_1B55_11.asm', '7354', 'mov dx, ax'),
    ('seg_1B55_11.asm', '7356', 'imul ax, word ptr ss:[di + 8], 0xae'),
    ('seg_1B55_11.asm', '735C', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_11.asm', '7360', 'add di, ax'),
    ('seg_1B55_11.asm', '7362', 'add di, dx'),
    ('seg_1B55_11.asm', '7364', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_11.asm', '7369', 'xor ah, ah'),
    ('seg_1B55_11.asm', '736B', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_11.asm', '736E', 'push word ptr [bp - 2]'),
    ('seg_1B55_11.asm', '7371', 'push word ptr [bp + 6]'),
    ('seg_1B55_11.asm', '7374', 'push cs'),
    ('seg_1B55_11.asm', '7375', 'call 0x4b1c'),
    ('seg_1B55_11.asm', '7378', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_1B55_11.asm', '737C', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_11.asm', '7380', 'add di, ax'),
    ('seg_1B55_11.asm', '7382', 'add di, 0xffc2'),
    ('seg_1B55_11.asm', '7386', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_11.asm', '7389', 'mov byte ptr es:[di + 0x38], al'),
    ('seg_1B55_11.asm', '738D', 'push word ptr [bp - 2]'),
    ('seg_1B55_11.asm', '7390', 'push cs'),
    ('seg_1B55_11.asm', '7391', 'call 0xe7a'),
    ('seg_1B55_11.asm', '7394', 'or al, al'),
    ('seg_1B55_11.asm', '7396', 'je 0x73d1'),
    ('seg_1B55_11.asm', '7398', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_11.asm', '739B', 'xor ah, ah'),
    ('seg_1B55_11.asm', '739D', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1B55_11.asm', '73A0', 'mov al, 0'),
    ('seg_1B55_11.asm', '73A2', 'je 0x73a5'),
    ('seg_1B55_11.asm', '73A4', 'inc ax'),
    ('seg_1B55_11.asm', '73A5', 'xor ah, ah'),
    ('seg_1B55_11.asm', '73A7', 'inc ax'),
    ('seg_1B55_11.asm', '73A8', 'push ax'),
    ('seg_1B55_11.asm', '73A9', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_1B55_11.asm', '73AC', 'push ax'),
    ('seg_1B55_11.asm', '73AD', 'push cs'),
    ('seg_1B55_11.asm', '73AE', 'call 0x6f7f'),
    ('seg_1B55_11.asm', '73B1', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_11.asm', '73B4', 'xor ah, ah'),
    ('seg_1B55_11.asm', '73B6', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1B55_11.asm', '73B9', 'mov al, 0'),
    ('seg_1B55_11.asm', '73BB', 'je 0x73be'),
    ('seg_1B55_11.asm', '73BD', 'inc ax'),
    ('seg_1B55_11.asm', '73BE', 'xor ah, ah'),
    ('seg_1B55_11.asm', '73C0', 'inc ax'),
    ('seg_1B55_11.asm', '73C1', 'push ax'),
    ('seg_1B55_11.asm', '73C2', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '73C5', 'push word ptr ss:[di + 6]'),
    ('seg_1B55_11.asm', '73C9', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_1B55_11.asm', '73CC', 'push ax'),
    ('seg_1B55_11.asm', '73CD', 'push cs'),
    ('seg_1B55_11.asm', '73CE', 'call 0x34b1'),
    ('seg_1B55_11.asm', '73D1', 'leave'),
    ('seg_1B55_11.asm', '73D2', 'ret 8'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


def prize_words(table=None):
    t = table or DS
    return [t[0x108A + 2 * i] | t[0x108B + 2 * i] << 8 for i in range(9)]


def appearance_money(kind, table=None):
    """1B55:34B1 (353D-3559): the word of DS:108A at the kind, times 1000 (a long)."""
    return prize_words(table)[kind] * 1000


def posts(entry_kind, opponent, kind):
    """1B55:34B1 (34DF-350F): a manager with a club is paid only if the club's entry of the week has an opponent and the kind asked for."""
    return opponent != 0 and entry_kind == kind


def draw_round(week):
    """The week handler (F186 item 1): the kind-3 and kind-4 weeks other than the finals draw the next round: (the round's week, the kind), else None."""
    kind = DS[0xA26A + week]
    if kind in (3, 4) and week not in DOMESTIC_FINALS:
        return DS[0x2FC + week], kind
    return None


def final_kind(week):
    return DOMESTIC_FINALS.get(week)


def expected_prize(week, entry_of, human_won, **kw):
    """The prize posted to the human club during the advance of the week: the draw posting plus the winner's posting; `entry_of(week)` is the club's (kind, opponent) of that week."""
    total = 0
    if not kw.get('no_draw'):
        d = draw_round(week) if not kw.get('draw_finals') else (DS[0x2FC + week], DS[0xA26A + week]) if DS[0xA26A + week] in (3, 4) else None
        if d:
            r, kind = d
            ek, opp = entry_of(week if kw.get('this_week') else r)
            if posts(ek, opp, kind):
                total += appearance_money(kind)
    k = final_kind(week)
    if k and human_won and not kw.get('no_final'):
        ek, opp = entry_of(week)
        if posts(ek, opp, k):
            total += appearance_money(k)
    return total


def possible_prizes(table=None):
    """0, a table prize of a kind 3 ... 8, or the sum of two."""
    ps = [appearance_money(k, table) for k in range(3, 9)]
    return {0} | set(ps) | {a + b for a in ps for b in ps}


def screen_survey(seen, table=None):
    cnt = dict(statements=len(seen), possible=0, values={})
    allowed = possible_prizes(table)
    for key in seen:
        p = dict(key)['Prize money']
        cnt['possible'] += int(p in allowed)
        cnt['values'][p] = cnt['values'].get(p, 0) + 1
    cnt['values'] = dict(sorted(cnt['values'].items()))
    return cnt


TABLE_MUTATIONS = {'league_cup_30': {3: 30}, 'league_cup_20': {3: 20}, 'fa_cup_45': {4: 45}}


def mutated_table(changes):
    t = {i: DS[i] for i in range(0x108A, 0x108A + 18)}
    for kind, thousands in changes.items():
        t[0x108A + 2 * kind], t[0x108B + 2 * kind] = thousands & 255, thousands >> 8
    return t


def season_survey(games):
    cnt = dict(saves=0, ok=0, paid=[], draws=[], finals=[])
    mut = {k: 0 for k in ('no_draw', 'no_final', 'draw_finals', 'this_week')}
    for _, img in games:
        w = img[GAME]
        entry_of = lambda wk, img=img: cal(img, HUMAN, wk)[:2]
        own, other, status = T206.result(img, w)
        won = T206.won(own, other, status)
        rec = T204.record_of(img)
        cnt['saves'] += 1
        cnt['ok'] += int(expected_prize(w, entry_of, won) == rec[0x26])
        if rec[0x26]:
            cnt['paid'].append((w, rec[0x26]))
        if draw_round(w):
            cnt['draws'].append((w,) + draw_round(w))
        if final_kind(w):
            cnt['finals'].append((w, int(won)))
        for k in mut:
            mut[k] += int(expected_prize(w, entry_of, won, **{k: True}) != rec[0x26])
    cnt['mutations'] = mut
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T209 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T209 listing ok: {len(CITED)} cited instructions and the three tables')
    seen = T205.screens()
    sc = screen_survey(seen)
    refused = {k: screen_survey(seen, mutated_table(ch))['possible'] for k, ch in TABLE_MUTATIONS.items()}
    if sc['statements'] < 61 or sc['possible'] != sc['statements'] or any(v == sc['statements'] for v in refused.values()):
        raise SystemExit(f'T209 FAILED: the screens: {sc} {refused}')
    sc['table_mutations'] = refused
    print(f"T209 screens ok: {sc['statements']} statements, prizes {sc['values']} all among the sums of two table prizes; a changed table prize is refused ({refused})")
    out = {'screens': json.loads(json.dumps(sc))}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T209 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        if (ss['saves'], ss['ok'], ss['paid'], ss['draws'], ss['finals']) != (10, 10, [(25, 25000), (37, 25000)], [(25, 31, 3)], [(37, 1)]):
            raise SystemExit(f'T209 FAILED: {ss}')
        if ss['mutations']['no_draw'] == 0 or ss['mutations']['no_final'] == 0 or ss['mutations']['draw_finals'] or ss['mutations']['this_week']:
            raise SystemExit(f'T209 FAILED: a changed reading is not refused (or an equivalent one is): {ss}')
        print(f"T209 ok: {ss['saves']} saves: the printed prize is the schedule's in {ss['ok']}: {ss['paid']} (the draw at week 25 for the kind-3 round of week 31; the week-37 final won) and 0 in the other eight; "
              f"readings contradicted by {ss['mutations']} saves (no draw posting, no final posting; the draw also in a final week and the draw read at the week itself are equal in the ten saves)")
        out['season'] = json.loads(json.dumps(ss))
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T209 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T209', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
