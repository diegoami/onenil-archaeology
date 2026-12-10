#!/usr/bin/env python3
"""T219: the human managers' cup draw and results screens (06E8:1B31) of the League Cup, FA Cup, Cup Winners' Cup and UEFA Cup: the title, the blocks and the fixture lines, against the committed screens (F216).

    python3 runs/T219/check.py --check       the listing, the tables and the strings (committed); the committed screens of the four competitions: every screen is the screen the layout draws for some game week
    python3 runs/T219/check.py --record      write draw-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F216 cites are present; the tables DS:033C ... 0353 (the weeks, rows and columns of the blocks), DS:0F30 (the competitions' names), DS:0F10, DS:4EAE and DS:4EF4 (the prompt row) and the strings are the bytes F216 reads.
2. The screens (committed step records, 80 x 25 text): each distinct screen of the League Cup, FA Cup, Cup Winners' Cup and UEFA Cup with the prompt `CUP DRAW` or `RESULTS` is parsed: the titles (competition, round), the match lines and the leg lines.
3. The rule: the layout draws, for a game week, the blocks of its competition at fixed rows and columns, each with a title and its fixture lines (a dashed field of 15 cells either side of `v`, the goals, the ticks, the legs); a screen is explained when some game week's blocks, with the fixture lines read from the screen, draw exactly the screen's text.
   The two-leg ties show the sum of the legs, the second leg from the opponent's side.
Records hold counts and decoded numbers (rule 13, 14); the clubs' names are on the screens, not in the record.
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


T218 = _load(218)
T216 = T218.T216
T215 = T216.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'draw-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x33C, 24): 'dbebbba77506d045a04c73213a5c107d3a44fd138ffeec757fc7a64c8cfde6ae',      # the weeks of the League Cup and the FA Cup, the rows and the columns of the blocks
    (0xF30, 160): '3d3cfbdbbac818a10f7b1be22fe79c8132532f1d152ac159ea39a8315710290b',     # the 10 competitions' names, 16 bytes each
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',      # the dashed field: 15 dashes
    (0x4EAE, 43): '3b1623e5d555ab7d2a58aac525c09dde905ef6027f38548b049fd133ce1bbdb7',     # the prompt row of a draw
    (0x4EF4, 43): '1f8845d989f5c8e29caab5ebb84273217fdaaa4a916f5f2a3e9c43fbe1b3bb93',     # the prompt row of the results
    (0x354, 2): 'bf60e4349cace6bce0d552e8d783428db66d0d649bd9e430a3627e2ee14ac839',      # the rows at which the two groups' lists start
    (0xA26A, 64): '87c9bf6c6f62f6d5171b80dcf5f7b6b74221de3b83e2075974e08d959b972863',     # the kind of each week: 5 is a group week
}
TEXTS = [   # (file, address, the string of the pstr)
    ('seg_1B55_02.asm', '1189', 'Round 1'),
    ('seg_1B55_02.asm', '1191', 'Round 2'),
    ('seg_1B55_02.asm', '1199', 'Round 3'),
    ('seg_1B55_02.asm', '11A1', 'Quarter Finals'),
    ('seg_1B55_02.asm', '11B0', 'Semi Finals'),
    ('seg_1B55_02.asm', '11BC', 'Final'),
    ('seg_1B55_03.asm', '18A3', '1st leg:  v'),
    ('seg_1B55_03.asm', '18AF', '2nd leg:  v'),
]
BYTES = [   # (file, address, the db bytes)
    ('seg_1B55_02.asm', '12AF', '01 20'),        # " "
    ('seg_1B55_03.asm', '15CD', '01 FB'),        # the tick
    ('seg_1B55_03.asm', '167B', '01 76'),        # "v"
]
CITED = [   # (file, address, the listing's text)
    ('seg_06E8_03.asm', '16EF', 'enter 4, 0'),
    ('seg_06E8_03.asm', '16F3', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '16F6', 'mov si, ax'),
    ('seg_06E8_03.asm', '16F8', 'shl ax, 1'),
    ('seg_06E8_03.asm', '16FA', 'add ax, si'),
    ('seg_06E8_03.asm', '16FC', 'mov dx, ax'),
    ('seg_06E8_03.asm', '16FE', 'imul ax, word ptr [bp + 0xe], 0xae'),
    ('seg_06E8_03.asm', '1703', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '1707', 'add di, ax'),
    ('seg_06E8_03.asm', '1709', 'add di, dx'),
    ('seg_06E8_03.asm', '170B', 'add di, 0xff4f'),
    ('seg_06E8_03.asm', '170F', 'les di, ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1712', 'inc word ptr es:[di]'),
    ('seg_06E8_03.asm', '1715', 'push word ptr [bp + 0xe]'),
    ('seg_06E8_03.asm', '1718', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '171B', 'push word ptr es:[di]'),
    ('seg_06E8_03.asm', '171E', 'push word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1721', 'call far 1B55:167D'),
    ('seg_06E8_03.asm', '1726', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_06E8_03.asm', '172A', 'je 0x1742'),
    ('seg_06E8_03.asm', '172C', 'push word ptr [bp + 0xe]'),
    ('seg_06E8_03.asm', '172F', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1732', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_03.asm', '1735', 'les di, ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1738', 'push es'),
    ('seg_06E8_03.asm', '1739', 'push di'),
    ('seg_06E8_03.asm', '173A', 'push word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '173D', 'call far 1B55:18BB'),
    ('seg_06E8_03.asm', '1742', 'leave'),
    ('seg_06E8_03.asm', '1743', 'ret 0xc'),
    ('seg_06E8_03.asm', '1746', 'enter 0x108, 0'),
    ('seg_06E8_03.asm', '174A', 'xor ax, ax'),
    ('seg_06E8_03.asm', '174C', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_03.asm', '174F', 'mov ax, word ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1752', 'dec ax'),
    ('seg_06E8_03.asm', '1753', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '1756', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1759', 'sub ax, 0x12'),
    ('seg_06E8_03.asm', '175C', 'mov word ptr [bp - 8], ax'),
    ('seg_06E8_03.asm', '175F', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '1764', 'jmp 0x1769'),
    ('seg_06E8_03.asm', '1766', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1769', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '176C', 'mov si, ax'),
    ('seg_06E8_03.asm', '176E', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1770', 'add ax, si'),
    ('seg_06E8_03.asm', '1772', 'mov dx, ax'),
    ('seg_06E8_03.asm', '1774', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1777', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_03.asm', '177B', 'xor ah, ah'),
    ('seg_06E8_03.asm', '177D', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '1781', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '1785', 'add di, ax'),
    ('seg_06E8_03.asm', '1787', 'add di, dx'),
    ('seg_06E8_03.asm', '1789', 'add di, 0xff4f'),
    ('seg_06E8_03.asm', '178D', 'mov word ptr [bp - 0xc], di'),
    ('seg_06E8_03.asm', '1790', 'mov word ptr [bp - 0xa], es'),
    ('seg_06E8_03.asm', '1793', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_03.asm', '1798', 'jne 0x179d'),
    ('seg_06E8_03.asm', '179A', 'jmp 0x1834'),
    ('seg_06E8_03.asm', '179D', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '17A0', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '17A3', 'cmp al, byte ptr ss:[di + 8]'),
    ('seg_06E8_03.asm', '17A7', 'je 0x17ac'),
    ('seg_06E8_03.asm', '17A9', 'jmp 0x1834'),
    ('seg_06E8_03.asm', '17AC', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_03.asm', '17AF', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '17B3', 'and al, 0xf'),
    ('seg_06E8_03.asm', '17B5', 'or al, al'),
    ('seg_06E8_03.asm', '17B7', 'je 0x1834'),
    ('seg_06E8_03.asm', '17B9', 'inc word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '17BC', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '17BF', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_03.asm', '17C3', 'xor ah, ah'),
    ('seg_06E8_03.asm', '17C5', 'push ax'),
    ('seg_06E8_03.asm', '17C6', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '17C9', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_03.asm', '17CC', 'lea di, [bp + 8]'),
    ('seg_06E8_03.asm', '17CF', 'push ss'),
    ('seg_06E8_03.asm', '17D0', 'push di'),
    ('seg_06E8_03.asm', '17D1', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '17D4', 'call 0x16ef'),
    ('seg_06E8_03.asm', '17D7', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_03.asm', '17DA', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '17DE', 'and al, 0xf'),
    ('seg_06E8_03.asm', '17E0', 'cmp al, 2'),
    ('seg_06E8_03.asm', '17E2', 'jne 0x1834'),
    ('seg_06E8_03.asm', '17E4', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '17E7', 'mov si, ax'),
    ('seg_06E8_03.asm', '17E9', 'shl ax, 1'),
    ('seg_06E8_03.asm', '17EB', 'add ax, si'),
    ('seg_06E8_03.asm', '17ED', 'mov dx, ax'),
    ('seg_06E8_03.asm', '17EF', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_03.asm', '17F3', 'xor ah, ah'),
    ('seg_06E8_03.asm', '17F5', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '17F9', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '17FD', 'add di, ax'),
    ('seg_06E8_03.asm', '17FF', 'add di, dx'),
    ('seg_06E8_03.asm', '1801', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_06E8_03.asm', '1806', 'and al, 0xf0'),
    ('seg_06E8_03.asm', '1808', 'xor ah, ah'),
    ('seg_06E8_03.asm', '180A', 'add ax, 0'),
    ('seg_06E8_03.asm', '180D', 'mov cl, al'),
    ('seg_06E8_03.asm', '180F', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1812', 'mov si, ax'),
    ('seg_06E8_03.asm', '1814', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1816', 'add ax, si'),
    ('seg_06E8_03.asm', '1818', 'mov dx, ax'),
    ('seg_06E8_03.asm', '181A', 'les di, ptr [bp - 0xc]'),
    ('seg_06E8_03.asm', '181D', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_03.asm', '1821', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1823', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '1827', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '182B', 'add di, ax'),
    ('seg_06E8_03.asm', '182D', 'add di, dx'),
    ('seg_06E8_03.asm', '182F', 'mov byte ptr es:[di - 0xaf], cl'),
    ('seg_06E8_03.asm', '1834', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_06E8_03.asm', '1839', 'je 0x183e'),
    ('seg_06E8_03.asm', '183B', 'jmp 0x1766'),
    ('seg_06E8_03.asm', '183E', 'push word ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1841', 'call 0x1650'),
    ('seg_06E8_03.asm', '1844', 'cmp word ptr [bp - 4], 0'),
    ('seg_06E8_03.asm', '1848', 'jbe 0x188a'),
    ('seg_06E8_03.asm', '184A', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '184D', 'cmp byte ptr ss:[di + 8], 6'),
    ('seg_06E8_03.asm', '1852', 'jne 0x185f'),
    ('seg_06E8_03.asm', '1854', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1857', 'cmp al, 0x14'),
    ('seg_06E8_03.asm', '1859', 'je 0x185f'),
    ('seg_06E8_03.asm', '185B', 'cmp al, 0x39'),
    ('seg_06E8_03.asm', '185D', 'jne 0x188a'),
    ('seg_06E8_03.asm', '185F', 'push 7'),
    ('seg_06E8_03.asm', '1861', 'lea di, [bp - 0x108]'),
    ('seg_06E8_03.asm', '1865', 'push ss'),
    ('seg_06E8_03.asm', '1866', 'push di'),
    ('seg_06E8_03.asm', '1867', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '186A', 'mov al, byte ptr ss:[di + 8]'),
    ('seg_06E8_03.asm', '186E', 'push ax'),
    ('seg_06E8_03.asm', '186F', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_06E8_03.asm', '1872', 'push ax'),
    ('seg_06E8_03.asm', '1873', 'call far 1B55:12B1'),
    ('seg_06E8_03.asm', '1878', 'mov al, byte ptr [bp - 6]'),
    ('seg_06E8_03.asm', '187B', 'push ax'),
    ('seg_06E8_03.asm', '187C', 'mov al, byte ptr [bp - 8]'),
    ('seg_06E8_03.asm', '187F', 'push ax'),
    ('seg_06E8_03.asm', '1880', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1883', 'push ds'),
    ('seg_06E8_03.asm', '1884', 'push di'),
    ('seg_06E8_03.asm', '1885', 'call far 232A:041B'),
    ('seg_06E8_03.asm', '188A', 'leave'),
    ('seg_06E8_03.asm', '188B', 'ret 0xa'),
    ('seg_06E8_03.asm', '188E', 'enter 0xa, 0'),
    ('seg_06E8_03.asm', '1892', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1896', 'mov word ptr [bp - 0xa], di'),
    ('seg_06E8_03.asm', '1899', 'mov word ptr [bp - 8], es'),
    ('seg_06E8_03.asm', '189C', 'push 0'),
    ('seg_06E8_03.asm', '189E', 'push 1'),
    ('seg_06E8_03.asm', '18A0', 'push 0x50'),
    ('seg_06E8_03.asm', '18A2', 'push 1'),
    ('seg_06E8_03.asm', '18A4', 'push 0x18'),
    ('seg_06E8_03.asm', '18A6', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '18A9', 'push ds'),
    ('seg_06E8_03.asm', '18AA', 'push di'),
    ('seg_06E8_03.asm', '18AB', 'call far 232A:0507'),
    ('seg_06E8_03.asm', '18B0', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '18B3', 'cmp byte ptr ss:[di + 8], 3'),
    ('seg_06E8_03.asm', '18B8', 'jne 0x18c7'),
    ('seg_06E8_03.asm', '18BA', 'mov ax, 0x33c'),
    ('seg_06E8_03.asm', '18BD', 'mov dx, ds'),
    ('seg_06E8_03.asm', '18BF', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '18C2', 'mov word ptr [bp - 4], dx'),
    ('seg_06E8_03.asm', '18C5', 'jmp 0x18d2'),
    ('seg_06E8_03.asm', '18C7', 'mov ax, 0x342'),
    ('seg_06E8_03.asm', '18CA', 'mov dx, ds'),
    ('seg_06E8_03.asm', '18CC', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '18CF', 'mov word ptr [bp - 4], dx'),
    ('seg_06E8_03.asm', '18D2', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '18D7', 'jmp 0x18dc'),
    ('seg_06E8_03.asm', '18D9', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '18DC', 'cmp word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '18E0', 'je 0x18f7'),
    ('seg_06E8_03.asm', '18E2', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '18E5', 'dec ax'),
    ('seg_06E8_03.asm', '18E6', 'les di, ptr [bp - 6]'),
    ('seg_06E8_03.asm', '18E9', 'add di, ax'),
    ('seg_06E8_03.asm', '18EB', 'mov al, byte ptr es:[di - 1]'),
    ('seg_06E8_03.asm', '18EF', 'les di, ptr [bp - 0xa]'),
    ('seg_06E8_03.asm', '18F2', 'cmp al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '18F5', 'ja 0x1923'),
    ('seg_06E8_03.asm', '18F7', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '18FA', 'les di, ptr [bp - 6]'),
    ('seg_06E8_03.asm', '18FD', 'add di, ax'),
    ('seg_06E8_03.asm', '18FF', 'mov al, byte ptr es:[di - 1]'),
    ('seg_06E8_03.asm', '1903', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1905', 'push ax'),
    ('seg_06E8_03.asm', '1906', 'push 0'),
    ('seg_06E8_03.asm', '1908', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '190B', 'mov al, byte ptr [di + 0x347]'),
    ('seg_06E8_03.asm', '190F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1911', 'push ax'),
    ('seg_06E8_03.asm', '1912', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1915', 'mov al, byte ptr [di + 0x34d]'),
    ('seg_06E8_03.asm', '1919', 'xor ah, ah'),
    ('seg_06E8_03.asm', '191B', 'push ax'),
    ('seg_06E8_03.asm', '191C', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '191F', 'push di'),
    ('seg_06E8_03.asm', '1920', 'call 0x1746'),
    ('seg_06E8_03.asm', '1923', 'cmp word ptr [bp - 2], 5'),
    ('seg_06E8_03.asm', '1927', 'jne 0x18d9'),
    ('seg_06E8_03.asm', '1929', 'leave'),
    ('seg_06E8_03.asm', '192A', 'ret 2'),
    ('seg_06E8_03.asm', '192D', 'enter 4, 0'),
    ('seg_06E8_03.asm', '1931', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1935', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_03.asm', '1938', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_03.asm', '193B', 'push 0'),
    ('seg_06E8_03.asm', '193D', 'push 1'),
    ('seg_06E8_03.asm', '193F', 'push 0x50'),
    ('seg_06E8_03.asm', '1941', 'push 1'),
    ('seg_06E8_03.asm', '1943', 'push 0x18'),
    ('seg_06E8_03.asm', '1945', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1948', 'push ds'),
    ('seg_06E8_03.asm', '1949', 'push di'),
    ('seg_06E8_03.asm', '194A', 'call far 232A:0507'),
    ('seg_06E8_03.asm', '194F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1952', 'cmp byte ptr es:[di], 0xc'),
    ('seg_06E8_03.asm', '1956', 'jb 0x196f'),
    ('seg_06E8_03.asm', '1958', 'push 0x14'),
    ('seg_06E8_03.asm', '195A', 'push 0x16'),
    ('seg_06E8_03.asm', '195C', 'mov al, byte ptr [0x348]'),
    ('seg_06E8_03.asm', '195F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1961', 'push ax'),
    ('seg_06E8_03.asm', '1962', 'mov al, byte ptr [0x34e]'),
    ('seg_06E8_03.asm', '1965', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1967', 'push ax'),
    ('seg_06E8_03.asm', '1968', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '196B', 'push di'),
    ('seg_06E8_03.asm', '196C', 'call 0x1746'),
    ('seg_06E8_03.asm', '196F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1972', 'cmp byte ptr es:[di], 0x16'),
    ('seg_06E8_03.asm', '1976', 'jb 0x198f'),
    ('seg_06E8_03.asm', '1978', 'push 0x1b'),
    ('seg_06E8_03.asm', '197A', 'push 0x21'),
    ('seg_06E8_03.asm', '197C', 'mov al, byte ptr [0x348]'),
    ('seg_06E8_03.asm', '197F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1981', 'push ax'),
    ('seg_06E8_03.asm', '1982', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '1985', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1987', 'push ax'),
    ('seg_06E8_03.asm', '1988', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '198B', 'push di'),
    ('seg_06E8_03.asm', '198C', 'call 0x1746'),
    ('seg_06E8_03.asm', '198F', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1992', 'cmp byte ptr es:[di], 0x21'),
    ('seg_06E8_03.asm', '1996', 'jb 0x19af'),
    ('seg_06E8_03.asm', '1998', 'push 0x27'),
    ('seg_06E8_03.asm', '199A', 'push 0x2b'),
    ('seg_06E8_03.asm', '199C', 'mov al, byte ptr [0x34a]'),
    ('seg_06E8_03.asm', '199F', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19A1', 'push ax'),
    ('seg_06E8_03.asm', '19A2', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '19A5', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19A7', 'push ax'),
    ('seg_06E8_03.asm', '19A8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '19AB', 'push di'),
    ('seg_06E8_03.asm', '19AC', 'call 0x1746'),
    ('seg_06E8_03.asm', '19AF', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '19B2', 'cmp byte ptr es:[di], 0x2b'),
    ('seg_06E8_03.asm', '19B6', 'jb 0x19ef'),
    ('seg_06E8_03.asm', '19B8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '19BB', 'cmp byte ptr ss:[di + 8], 7'),
    ('seg_06E8_03.asm', '19C0', 'jne 0x19d8'),
    ('seg_06E8_03.asm', '19C2', 'push 0x30'),
    ('seg_06E8_03.asm', '19C4', 'push 0'),
    ('seg_06E8_03.asm', '19C6', 'mov al, byte ptr [0x34b]'),
    ('seg_06E8_03.asm', '19C9', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19CB', 'push ax'),
    ('seg_06E8_03.asm', '19CC', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '19CF', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19D1', 'push ax'),
    ('seg_06E8_03.asm', '19D2', 'push di'),
    ('seg_06E8_03.asm', '19D3', 'call 0x1746'),
    ('seg_06E8_03.asm', '19D6', 'jmp 0x19ef'),
    ('seg_06E8_03.asm', '19D8', 'push 0x30'),
    ('seg_06E8_03.asm', '19DA', 'push 0x35'),
    ('seg_06E8_03.asm', '19DC', 'mov al, byte ptr [0x34b]'),
    ('seg_06E8_03.asm', '19DF', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19E1', 'push ax'),
    ('seg_06E8_03.asm', '19E2', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '19E5', 'xor ah, ah'),
    ('seg_06E8_03.asm', '19E7', 'push ax'),
    ('seg_06E8_03.asm', '19E8', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '19EB', 'push di'),
    ('seg_06E8_03.asm', '19EC', 'call 0x1746'),
    ('seg_06E8_03.asm', '19EF', 'leave'),
    ('seg_06E8_03.asm', '19F0', 'ret 2'),
    ('seg_06E8_03.asm', '1B31', 'enter 2, 0'),
    ('seg_06E8_03.asm', '1B35', 'mov word ptr [0xdd64], 7'),
    ('seg_06E8_03.asm', '1B3B', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1B3E', 'cmp al, 3'),
    ('seg_06E8_03.asm', '1B40', 'jb 0x1b4c'),
    ('seg_06E8_03.asm', '1B42', 'cmp al, 4'),
    ('seg_06E8_03.asm', '1B44', 'ja 0x1b4c'),
    ('seg_06E8_03.asm', '1B46', 'push bp'),
    ('seg_06E8_03.asm', '1B47', 'call 0x188e'),
    ('seg_06E8_03.asm', '1B4A', 'jmp 0x1b5c'),
    ('seg_06E8_03.asm', '1B4C', 'cmp byte ptr [bp + 8], 6'),
    ('seg_06E8_03.asm', '1B50', 'jne 0x1b58'),
    ('seg_06E8_03.asm', '1B52', 'push bp'),
    ('seg_06E8_03.asm', '1B53', 'call 0x1aaa'),
    ('seg_06E8_03.asm', '1B56', 'jmp 0x1b5c'),
    ('seg_06E8_03.asm', '1B58', 'push bp'),
    ('seg_06E8_03.asm', '1B59', 'call 0x192d'),
    ('seg_06E8_03.asm', '1B5C', 'cmp byte ptr [0x2d6], 0'),
    ('seg_06E8_03.asm', '1B61', 'je 0x1b74'),
    ('seg_06E8_03.asm', '1B63', 'mov di, 0x4eae'),
    ('seg_06E8_03.asm', '1B66', 'push ds'),
    ('seg_06E8_03.asm', '1B67', 'push di'),
    ('seg_06E8_03.asm', '1B68', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1B6B', 'push ds'),
    ('seg_06E8_03.asm', '1B6C', 'push di'),
    ('seg_06E8_03.asm', '1B6D', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1B72', 'jmp 0x1b89'),
    ('seg_06E8_03.asm', '1B74', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_03.asm', '1B78', 'je 0x1b89'),
    ('seg_06E8_03.asm', '1B7A', 'mov di, 0x4ef4'),
    ('seg_06E8_03.asm', '1B7D', 'push ds'),
    ('seg_06E8_03.asm', '1B7E', 'push di'),
    ('seg_06E8_03.asm', '1B7F', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1B82', 'push ds'),
    ('seg_06E8_03.asm', '1B83', 'push di'),
    ('seg_06E8_03.asm', '1B84', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1B89', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_03.asm', '1B8D', 'push es'),
    ('seg_06E8_03.asm', '1B8E', 'push di'),
    ('seg_06E8_03.asm', '1B8F', 'les di, ptr [0xdd58]'),
    ('seg_06E8_03.asm', '1B93', 'push es'),
    ('seg_06E8_03.asm', '1B94', 'push di'),
    ('seg_06E8_03.asm', '1B95', 'push 0xfa0'),
    ('seg_06E8_03.asm', '1B98', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '1B9D', 'cmp byte ptr [bp + 6], 0'),
    ('seg_06E8_03.asm', '1BA1', 'jne 0x1ba5'),
    ('seg_06E8_03.asm', '1BA3', 'jmp 0x1bb0'),
    ('seg_06E8_03.asm', '1BA5', 'push cs'),
    ('seg_06E8_03.asm', '1BA6', 'call 0'),
    ('seg_06E8_03.asm', '1BA9', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_06E8_03.asm', '1BAE', 'je 0x1b35'),
    ('seg_06E8_03.asm', '1BB0', 'leave'),
    ('seg_06E8_03.asm', '1BB1', 'retf 4'),
    ('seg_1B55_02.asm', '0EE3', 'push bp'),
    ('seg_1B55_02.asm', '0EE4', 'mov bp, sp'),
    ('seg_1B55_02.asm', '0EE6', 'push 9'),
    ('seg_1B55_02.asm', '0EE8', 'mov di, 0xf10'),
    ('seg_1B55_02.asm', '0EEB', 'push ds'),
    ('seg_1B55_02.asm', '0EEC', 'push di'),
    ('seg_1B55_02.asm', '0EED', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0EF0', 'push ax'),
    ('seg_1B55_02.asm', '0EF1', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0EF4', 'push ax'),
    ('seg_1B55_02.asm', '0EF5', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0EF8', 'push ds'),
    ('seg_1B55_02.asm', '0EF9', 'push di'),
    ('seg_1B55_02.asm', '0EFA', 'call far 232A:041B'),
    ('seg_1B55_02.asm', '0EFF', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_1B55_02.asm', '0F03', 'jne 0xf07'),
    ('seg_1B55_02.asm', '0F05', 'jmp 0xf37'),
    ('seg_1B55_02.asm', '0F07', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '0F0A', 'push cs'),
    ('seg_1B55_02.asm', '0F0B', 'call 0xea2'),
    ('seg_1B55_02.asm', '0F0E', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0F10', 'mov word ptr [0xdd64], ax'),
    ('seg_1B55_02.asm', '0F13', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '0F16', 'shl ax, 4'),
    ('seg_1B55_02.asm', '0F19', 'les di, ptr [0xd7b2]'),
    ('seg_1B55_02.asm', '0F1D', 'add di, ax'),
    ('seg_1B55_02.asm', '0F1F', 'add di, 0xfff0'),
    ('seg_1B55_02.asm', '0F23', 'push es'),
    ('seg_1B55_02.asm', '0F24', 'push di'),
    ('seg_1B55_02.asm', '0F25', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0F28', 'push ax'),
    ('seg_1B55_02.asm', '0F29', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0F2C', 'push ax'),
    ('seg_1B55_02.asm', '0F2D', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0F30', 'push ds'),
    ('seg_1B55_02.asm', '0F31', 'push di'),
    ('seg_1B55_02.asm', '0F32', 'call far 232A:039D'),
    ('seg_1B55_02.asm', '0F37', 'leave'),
    ('seg_1B55_02.asm', '0F38', 'retf 6'),
    ('seg_1B55_02.asm', '0F3B', 'push bp'),
    ('seg_1B55_02.asm', '0F3C', 'mov bp, sp'),
    ('seg_1B55_02.asm', '0F3E', 'push 9'),
    ('seg_1B55_02.asm', '0F40', 'mov di, 0xf10'),
    ('seg_1B55_02.asm', '0F43', 'push ds'),
    ('seg_1B55_02.asm', '0F44', 'push di'),
    ('seg_1B55_02.asm', '0F45', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0F48', 'push ax'),
    ('seg_1B55_02.asm', '0F49', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0F4C', 'push ax'),
    ('seg_1B55_02.asm', '0F4D', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0F50', 'push ds'),
    ('seg_1B55_02.asm', '0F51', 'push di'),
    ('seg_1B55_02.asm', '0F52', 'call far 232A:030C'),
    ('seg_1B55_02.asm', '0F57', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_1B55_02.asm', '0F5B', 'jne 0xf5f'),
    ('seg_1B55_02.asm', '0F5D', 'jmp 0xf8f'),
    ('seg_1B55_02.asm', '0F5F', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '0F62', 'push cs'),
    ('seg_1B55_02.asm', '0F63', 'call 0xea2'),
    ('seg_1B55_02.asm', '0F66', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0F68', 'mov word ptr [0xdd64], ax'),
    ('seg_1B55_02.asm', '0F6B', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '0F6E', 'shl ax, 4'),
    ('seg_1B55_02.asm', '0F71', 'les di, ptr [0xd7b2]'),
    ('seg_1B55_02.asm', '0F75', 'add di, ax'),
    ('seg_1B55_02.asm', '0F77', 'add di, 0xfff0'),
    ('seg_1B55_02.asm', '0F7B', 'push es'),
    ('seg_1B55_02.asm', '0F7C', 'push di'),
    ('seg_1B55_02.asm', '0F7D', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0F80', 'push ax'),
    ('seg_1B55_02.asm', '0F81', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0F84', 'push ax'),
    ('seg_1B55_02.asm', '0F85', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0F88', 'push ds'),
    ('seg_1B55_02.asm', '0F89', 'push di'),
    ('seg_1B55_02.asm', '0F8A', 'call far 232A:0283'),
    ('seg_1B55_02.asm', '0F8F', 'leave'),
    ('seg_1B55_02.asm', '0F90', 'retf 6'),
    ('seg_1B55_02.asm', '11C2', 'push bp'),
    ('seg_1B55_02.asm', '11C3', 'mov bp, sp'),
    ('seg_1B55_02.asm', '11C5', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '11C8', 'mov byte ptr es:[di], 0'),
    ('seg_1B55_02.asm', '11CC', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_02.asm', '11CF', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_1B55_02.asm', '11D3', 'cmp al, 0xa'),
    ('seg_1B55_02.asm', '11D5', 'je 0x11e3'),
    ('seg_1B55_02.asm', '11D7', 'cmp al, 0xc'),
    ('seg_1B55_02.asm', '11D9', 'je 0x11e3'),
    ('seg_1B55_02.asm', '11DB', 'cmp al, 8'),
    ('seg_1B55_02.asm', '11DD', 'je 0x11e3'),
    ('seg_1B55_02.asm', '11DF', 'cmp al, 0x17'),
    ('seg_1B55_02.asm', '11E1', 'jne 0x11f7'),
    ('seg_1B55_02.asm', '11E3', 'mov di, 0x1189'),
    ('seg_1B55_02.asm', '11E6', 'push cs'),
    ('seg_1B55_02.asm', '11E7', 'push di'),
    ('seg_1B55_02.asm', '11E8', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '11EB', 'push es'),
    ('seg_1B55_02.asm', '11EC', 'push di'),
    ('seg_1B55_02.asm', '11ED', 'push 0xf'),
    ('seg_1B55_02.asm', '11EF', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '11F4', 'jmp 0x12ab'),
    ('seg_1B55_02.asm', '11F7', 'cmp al, 0x14'),
    ('seg_1B55_02.asm', '11F9', 'je 0x1207'),
    ('seg_1B55_02.asm', '11FB', 'cmp al, 0x16'),
    ('seg_1B55_02.asm', '11FD', 'je 0x1207'),
    ('seg_1B55_02.asm', '11FF', 'cmp al, 0xe'),
    ('seg_1B55_02.asm', '1201', 'je 0x1207'),
    ('seg_1B55_02.asm', '1203', 'cmp al, 0x1d'),
    ('seg_1B55_02.asm', '1205', 'jne 0x121b'),
    ('seg_1B55_02.asm', '1207', 'mov di, 0x1191'),
    ('seg_1B55_02.asm', '120A', 'push cs'),
    ('seg_1B55_02.asm', '120B', 'push di'),
    ('seg_1B55_02.asm', '120C', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '120F', 'push es'),
    ('seg_1B55_02.asm', '1210', 'push di'),
    ('seg_1B55_02.asm', '1211', 'push 0xf'),
    ('seg_1B55_02.asm', '1213', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1218', 'jmp 0x12ab'),
    ('seg_1B55_02.asm', '121B', 'cmp al, 0x12'),
    ('seg_1B55_02.asm', '121D', 'je 0x1223'),
    ('seg_1B55_02.asm', '121F', 'cmp al, 0x23'),
    ('seg_1B55_02.asm', '1221', 'jne 0x1236'),
    ('seg_1B55_02.asm', '1223', 'mov di, 0x1199'),
    ('seg_1B55_02.asm', '1226', 'push cs'),
    ('seg_1B55_02.asm', '1227', 'push di'),
    ('seg_1B55_02.asm', '1228', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '122B', 'push es'),
    ('seg_1B55_02.asm', '122C', 'push di'),
    ('seg_1B55_02.asm', '122D', 'push 0xf'),
    ('seg_1B55_02.asm', '122F', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1234', 'jmp 0x12ab'),
    ('seg_1B55_02.asm', '1236', 'cmp al, 0x1b'),
    ('seg_1B55_02.asm', '1238', 'je 0x1246'),
    ('seg_1B55_02.asm', '123A', 'cmp al, 0x21'),
    ('seg_1B55_02.asm', '123C', 'je 0x1246'),
    ('seg_1B55_02.asm', '123E', 'cmp al, 0x19'),
    ('seg_1B55_02.asm', '1240', 'je 0x1246'),
    ('seg_1B55_02.asm', '1242', 'cmp al, 0x29'),
    ('seg_1B55_02.asm', '1244', 'jne 0x1259'),
    ('seg_1B55_02.asm', '1246', 'mov di, 0x11a1'),
    ('seg_1B55_02.asm', '1249', 'push cs'),
    ('seg_1B55_02.asm', '124A', 'push di'),
    ('seg_1B55_02.asm', '124B', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '124E', 'push es'),
    ('seg_1B55_02.asm', '124F', 'push di'),
    ('seg_1B55_02.asm', '1250', 'push 0xf'),
    ('seg_1B55_02.asm', '1252', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1257', 'jmp 0x12ab'),
    ('seg_1B55_02.asm', '1259', 'cmp al, 0x27'),
    ('seg_1B55_02.asm', '125B', 'je 0x1269'),
    ('seg_1B55_02.asm', '125D', 'cmp al, 0x2b'),
    ('seg_1B55_02.asm', '125F', 'je 0x1269'),
    ('seg_1B55_02.asm', '1261', 'cmp al, 0x1f'),
    ('seg_1B55_02.asm', '1263', 'je 0x1269'),
    ('seg_1B55_02.asm', '1265', 'cmp al, 0x2e'),
    ('seg_1B55_02.asm', '1267', 'jne 0x127c'),
    ('seg_1B55_02.asm', '1269', 'mov di, 0x11b0'),
    ('seg_1B55_02.asm', '126C', 'push cs'),
    ('seg_1B55_02.asm', '126D', 'push di'),
    ('seg_1B55_02.asm', '126E', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '1271', 'push es'),
    ('seg_1B55_02.asm', '1272', 'push di'),
    ('seg_1B55_02.asm', '1273', 'push 0xf'),
    ('seg_1B55_02.asm', '1275', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '127A', 'jmp 0x12ab'),
    ('seg_1B55_02.asm', '127C', 'cmp al, 0x30'),
    ('seg_1B55_02.asm', '127E', 'je 0x1290'),
    ('seg_1B55_02.asm', '1280', 'cmp al, 0x35'),
    ('seg_1B55_02.asm', '1282', 'je 0x1290'),
    ('seg_1B55_02.asm', '1284', 'cmp al, 0x25'),
    ('seg_1B55_02.asm', '1286', 'je 0x1290'),
    ('seg_1B55_02.asm', '1288', 'cmp al, 0x33'),
    ('seg_1B55_02.asm', '128A', 'je 0x1290'),
    ('seg_1B55_02.asm', '128C', 'cmp al, 0x39'),
    ('seg_1B55_02.asm', '128E', 'jne 0x12ab'),
    ('seg_1B55_02.asm', '1290', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_02.asm', '1293', 'cmp byte ptr ss:[di + 8], 7'),
    ('seg_1B55_02.asm', '1298', 'jne 0x12ab'),
    ('seg_1B55_02.asm', '129A', 'mov di, 0x11bc'),
    ('seg_1B55_02.asm', '129D', 'push cs'),
    ('seg_1B55_02.asm', '129E', 'push di'),
    ('seg_1B55_02.asm', '129F', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '12A2', 'push es'),
    ('seg_1B55_02.asm', '12A3', 'push di'),
    ('seg_1B55_02.asm', '12A4', 'push 0xf'),
    ('seg_1B55_02.asm', '12A6', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '12AB', 'leave'),
    ('seg_1B55_02.asm', '12AC', 'ret 2'),
    ('seg_1B55_02.asm', '12B1', 'enter 0x200, 0'),
    ('seg_1B55_02.asm', '12B5', 'lea di, [bp - 0x100]'),
    ('seg_1B55_02.asm', '12B9', 'push ss'),
    ('seg_1B55_02.asm', '12BA', 'push di'),
    ('seg_1B55_02.asm', '12BB', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '12BE', 'cwde'),
    ('seg_1B55_02.asm', '12BF', 'mov di, ax'),
    ('seg_1B55_02.asm', '12C1', 'shl di, 4'),
    ('seg_1B55_02.asm', '12C4', 'add di, 0xf30'),
    ('seg_1B55_02.asm', '12C8', 'push ds'),
    ('seg_1B55_02.asm', '12C9', 'push di'),
    ('seg_1B55_02.asm', '12CA', 'call far 26C9:0B53'),
    ('seg_1B55_02.asm', '12CF', 'mov di, 0x12af'),
    ('seg_1B55_02.asm', '12D2', 'push cs'),
    ('seg_1B55_02.asm', '12D3', 'push di'),
    ('seg_1B55_02.asm', '12D4', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '12D9', 'lea di, [bp - 0x200]'),
    ('seg_1B55_02.asm', '12DD', 'push ss'),
    ('seg_1B55_02.asm', '12DE', 'push di'),
    ('seg_1B55_02.asm', '12DF', 'push bp'),
    ('seg_1B55_02.asm', '12E0', 'call 0x11c2'),
    ('seg_1B55_02.asm', '12E3', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '12E8', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '12EB', 'push es'),
    ('seg_1B55_02.asm', '12EC', 'push di'),
    ('seg_1B55_02.asm', '12ED', 'push 0x1e'),
    ('seg_1B55_02.asm', '12EF', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '12F4', 'leave'),
    ('seg_1B55_02.asm', '12F5', 'retf 4'),
    ('seg_1B55_03.asm', '1542', 'enter 0x102, 0'),
    ('seg_1B55_03.asm', '1546', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1549', 'push ax'),
    ('seg_1B55_03.asm', '154A', 'lea di, [bp - 2]'),
    ('seg_1B55_03.asm', '154D', 'push ss'),
    ('seg_1B55_03.asm', '154E', 'push di'),
    ('seg_1B55_03.asm', '154F', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '1554', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_03.asm', '1557', 'cmp al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '155A', 'je 0x1575'),
    ('seg_1B55_03.asm', '155C', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_03.asm', '155F', 'cmp al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '1562', 'mov al, 0'),
    ('seg_1B55_03.asm', '1564', 'jbe 0x1567'),
    ('seg_1B55_03.asm', '1566', 'inc ax'),
    ('seg_1B55_03.asm', '1567', 'cwde'),
    ('seg_1B55_03.asm', '1568', 'mov di, ax'),
    ('seg_1B55_03.asm', '156A', 'mov al, byte ptr [di + 0xfe0]'),
    ('seg_1B55_03.asm', '156E', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1570', 'mov word ptr [0xdd64], ax'),
    ('seg_1B55_03.asm', '1573', 'jmp 0x157b'),
    ('seg_1B55_03.asm', '1575', 'mov word ptr [0xdd64], 6'),
    ('seg_1B55_03.asm', '157B', 'lea di, [bp - 0x102]'),
    ('seg_1B55_03.asm', '157F', 'push ss'),
    ('seg_1B55_03.asm', '1580', 'push di'),
    ('seg_1B55_03.asm', '1581', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_03.asm', '1584', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1586', 'xor dx, dx'),
    ('seg_1B55_03.asm', '1588', 'push dx'),
    ('seg_1B55_03.asm', '1589', 'push ax'),
    ('seg_1B55_03.asm', '158A', 'call far 232A:07C9'),
    ('seg_1B55_03.asm', '158F', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1592', 'push ax'),
    ('seg_1B55_03.asm', '1593', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1596', 'push ax'),
    ('seg_1B55_03.asm', '1597', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '159A', 'push ds'),
    ('seg_1B55_03.asm', '159B', 'push di'),
    ('seg_1B55_03.asm', '159C', 'call far 232A:0283'),
    ('seg_1B55_03.asm', '15A1', 'lea di, [bp - 0x102]'),
    ('seg_1B55_03.asm', '15A5', 'push ss'),
    ('seg_1B55_03.asm', '15A6', 'push di'),
    ('seg_1B55_03.asm', '15A7', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '15AA', 'xor ah, ah'),
    ('seg_1B55_03.asm', '15AC', 'xor dx, dx'),
    ('seg_1B55_03.asm', '15AE', 'push dx'),
    ('seg_1B55_03.asm', '15AF', 'push ax'),
    ('seg_1B55_03.asm', '15B0', 'call far 232A:07C9'),
    ('seg_1B55_03.asm', '15B5', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_03.asm', '15B8', 'push ax'),
    ('seg_1B55_03.asm', '15B9', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '15BC', 'inc ax'),
    ('seg_1B55_03.asm', '15BD', 'inc ax'),
    ('seg_1B55_03.asm', '15BE', 'push ax'),
    ('seg_1B55_03.asm', '15BF', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '15C2', 'push ds'),
    ('seg_1B55_03.asm', '15C3', 'push di'),
    ('seg_1B55_03.asm', '15C4', 'call far 232A:039D'),
    ('seg_1B55_03.asm', '15C9', 'leave'),
    ('seg_1B55_03.asm', '15CA', 'retf 6'),
    ('seg_1B55_03.asm', '15CF', 'push bp'),
    ('seg_1B55_03.asm', '15D0', 'mov bp, sp'),
    ('seg_1B55_03.asm', '15D2', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '15D5', 'mov si, ax'),
    ('seg_1B55_03.asm', '15D7', 'shl ax, 1'),
    ('seg_1B55_03.asm', '15D9', 'add ax, si'),
    ('seg_1B55_03.asm', '15DB', 'mov dx, ax'),
    ('seg_1B55_03.asm', '15DD', 'imul ax, word ptr [bp + 0xa], 0xae'),
    ('seg_1B55_03.asm', '15E2', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '15E6', 'add di, ax'),
    ('seg_1B55_03.asm', '15E8', 'add di, dx'),
    ('seg_1B55_03.asm', '15EA', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_1B55_03.asm', '15EF', 'and al, 0xf0'),
    ('seg_1B55_03.asm', '15F1', 'xor ah, ah'),
    ('seg_1B55_03.asm', '15F3', 'shr ax, 4'),
    ('seg_1B55_03.asm', '15F6', 'cmp ax, 8'),
    ('seg_1B55_03.asm', '15F9', 'jne 0x1616'),
    ('seg_1B55_03.asm', '15FB', 'mov di, 0x15cd'),
    ('seg_1B55_03.asm', '15FE', 'push cs'),
    ('seg_1B55_03.asm', '15FF', 'push di'),
    ('seg_1B55_03.asm', '1600', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1603', 'push ax'),
    ('seg_1B55_03.asm', '1604', 'mov ax, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1607', 'dec ax'),
    ('seg_1B55_03.asm', '1608', 'dec ax'),
    ('seg_1B55_03.asm', '1609', 'push ax'),
    ('seg_1B55_03.asm', '160A', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '160D', 'push ds'),
    ('seg_1B55_03.asm', '160E', 'push di'),
    ('seg_1B55_03.asm', '160F', 'call far 232A:039D'),
    ('seg_1B55_03.asm', '1614', 'jmp 0x1677'),
    ('seg_1B55_03.asm', '1616', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1619', 'mov si, ax'),
    ('seg_1B55_03.asm', '161B', 'shl ax, 1'),
    ('seg_1B55_03.asm', '161D', 'add ax, si'),
    ('seg_1B55_03.asm', '161F', 'mov cx, ax'),
    ('seg_1B55_03.asm', '1621', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1624', 'mov si, ax'),
    ('seg_1B55_03.asm', '1626', 'shl ax, 1'),
    ('seg_1B55_03.asm', '1628', 'add ax, si'),
    ('seg_1B55_03.asm', '162A', 'mov dx, ax'),
    ('seg_1B55_03.asm', '162C', 'imul ax, word ptr [bp + 0xa], 0xae'),
    ('seg_1B55_03.asm', '1631', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '1635', 'add di, ax'),
    ('seg_1B55_03.asm', '1637', 'add di, dx'),
    ('seg_1B55_03.asm', '1639', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_03.asm', '163E', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1640', 'imul ax, ax, 0xae'),
    ('seg_1B55_03.asm', '1644', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '1648', 'add di, ax'),
    ('seg_1B55_03.asm', '164A', 'add di, cx'),
    ('seg_1B55_03.asm', '164C', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_1B55_03.asm', '1651', 'and al, 0xf0'),
    ('seg_1B55_03.asm', '1653', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1655', 'shr ax, 4'),
    ('seg_1B55_03.asm', '1658', 'cmp ax, 8'),
    ('seg_1B55_03.asm', '165B', 'jne 0x1677'),
    ('seg_1B55_03.asm', '165D', 'mov di, 0x15cd'),
    ('seg_1B55_03.asm', '1660', 'push cs'),
    ('seg_1B55_03.asm', '1661', 'push di'),
    ('seg_1B55_03.asm', '1662', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1665', 'push ax'),
    ('seg_1B55_03.asm', '1666', 'mov ax, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1669', 'add ax, 4'),
    ('seg_1B55_03.asm', '166C', 'push ax'),
    ('seg_1B55_03.asm', '166D', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1670', 'push ds'),
    ('seg_1B55_03.asm', '1671', 'push di'),
    ('seg_1B55_03.asm', '1672', 'call far 232A:039D'),
    ('seg_1B55_03.asm', '1677', 'leave'),
    ('seg_1B55_03.asm', '1678', 'ret 8'),
    ('seg_1B55_03.asm', '167D', 'push bp'),
    ('seg_1B55_03.asm', '167E', 'mov bp, sp'),
    ('seg_1B55_03.asm', '1680', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '1683', 'push word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1686', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1689', 'sub ax, 3'),
    ('seg_1B55_03.asm', '168C', 'push ax'),
    ('seg_1B55_03.asm', '168D', 'push cs'),
    ('seg_1B55_03.asm', '168E', 'call 0xf3b'),
    ('seg_1B55_03.asm', '1691', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1694', 'mov si, ax'),
    ('seg_1B55_03.asm', '1696', 'shl ax, 1'),
    ('seg_1B55_03.asm', '1698', 'add ax, si'),
    ('seg_1B55_03.asm', '169A', 'mov dx, ax'),
    ('seg_1B55_03.asm', '169C', 'imul ax, word ptr [bp + 0xc], 0xae'),
    ('seg_1B55_03.asm', '16A1', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '16A5', 'add di, ax'),
    ('seg_1B55_03.asm', '16A7', 'add di, dx'),
    ('seg_1B55_03.asm', '16A9', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_03.asm', '16AE', 'xor ah, ah'),
    ('seg_1B55_03.asm', '16B0', 'push ax'),
    ('seg_1B55_03.asm', '16B1', 'push word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '16B4', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '16B7', 'add ax, 5'),
    ('seg_1B55_03.asm', '16BA', 'push ax'),
    ('seg_1B55_03.asm', '16BB', 'push cs'),
    ('seg_1B55_03.asm', '16BC', 'call 0xee3'),
    ('seg_1B55_03.asm', '16BF', 'push 5'),
    ('seg_1B55_03.asm', '16C1', 'mov di, 0x167b'),
    ('seg_1B55_03.asm', '16C4', 'push cs'),
    ('seg_1B55_03.asm', '16C5', 'push di'),
    ('seg_1B55_03.asm', '16C6', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_03.asm', '16C9', 'push ax'),
    ('seg_1B55_03.asm', '16CA', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '16CD', 'inc ax'),
    ('seg_1B55_03.asm', '16CE', 'push ax'),
    ('seg_1B55_03.asm', '16CF', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '16D2', 'push ds'),
    ('seg_1B55_03.asm', '16D3', 'push di'),
    ('seg_1B55_03.asm', '16D4', 'call far 232A:041B'),
    ('seg_1B55_03.asm', '16D9', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '16DC', 'mov si, ax'),
    ('seg_1B55_03.asm', '16DE', 'shl ax, 1'),
    ('seg_1B55_03.asm', '16E0', 'add ax, si'),
    ('seg_1B55_03.asm', '16E2', 'mov dx, ax'),
    ('seg_1B55_03.asm', '16E4', 'imul ax, word ptr [bp + 0xc], 0xae'),
    ('seg_1B55_03.asm', '16E9', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '16ED', 'add di, ax'),
    ('seg_1B55_03.asm', '16EF', 'add di, dx'),
    ('seg_1B55_03.asm', '16F1', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_1B55_03.asm', '16F6', 'and al, 0xf0'),
    ('seg_1B55_03.asm', '16F8', 'xor ah, ah'),
    ('seg_1B55_03.asm', '16FA', 'shr ax, 4'),
    ('seg_1B55_03.asm', '16FD', 'cmp ax, 1'),
    ('seg_1B55_03.asm', '1700', 'jle 0x1731'),
    ('seg_1B55_03.asm', '1702', 'mov dx, word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1705', 'imul ax, word ptr [bp + 0xc], 0x3a'),
    ('seg_1B55_03.asm', '1709', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_03.asm', '170D', 'add di, ax'),
    ('seg_1B55_03.asm', '170F', 'add di, dx'),
    ('seg_1B55_03.asm', '1711', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '1715', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1717', 'push ax'),
    ('seg_1B55_03.asm', '1718', 'push word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '171B', 'push word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '171E', 'push cs'),
    ('seg_1B55_03.asm', '171F', 'call 0x1542'),
    ('seg_1B55_03.asm', '1722', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '1725', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1728', 'push word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '172B', 'push word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '172E', 'call 0x15cf'),
    ('seg_1B55_03.asm', '1731', 'leave'),
    ('seg_1B55_03.asm', '1732', 'retf 8'),
    ('seg_1B55_03.asm', '17F9', 'enter 2, 0'),
    ('seg_1B55_03.asm', '17FD', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '1800', 'imul ax, word ptr [bp + 0xe], 0x3a'),
    ('seg_1B55_03.asm', '1804', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_03.asm', '1808', 'add di, ax'),
    ('seg_1B55_03.asm', '180A', 'add di, dx'),
    ('seg_1B55_03.asm', '180C', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '1810', 'push ax'),
    ('seg_1B55_03.asm', '1811', 'lea di, [bp - 2]'),
    ('seg_1B55_03.asm', '1814', 'push ss'),
    ('seg_1B55_03.asm', '1815', 'push di'),
    ('seg_1B55_03.asm', '1816', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '181B', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_03.asm', '181E', 'les di, ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1821', 'mov byte ptr es:[di], al'),
    ('seg_1B55_03.asm', '1824', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '1827', 'mov byte ptr es:[di + 1], al'),
    ('seg_1B55_03.asm', '182B', 'mov dx, word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '182E', 'imul ax, word ptr [bp + 0xe], 0x3a'),
    ('seg_1B55_03.asm', '1832', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_03.asm', '1836', 'add di, ax'),
    ('seg_1B55_03.asm', '1838', 'add di, dx'),
    ('seg_1B55_03.asm', '183A', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '183E', 'push ax'),
    ('seg_1B55_03.asm', '183F', 'lea di, [bp - 2]'),
    ('seg_1B55_03.asm', '1842', 'push ss'),
    ('seg_1B55_03.asm', '1843', 'push di'),
    ('seg_1B55_03.asm', '1844', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '1849', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_03.asm', '184C', 'les di, ptr [bp + 6]'),
    ('seg_1B55_03.asm', '184F', 'add byte ptr es:[di], al'),
    ('seg_1B55_03.asm', '1852', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '1855', 'add byte ptr es:[di + 1], al'),
    ('seg_1B55_03.asm', '1859', 'leave'),
    ('seg_1B55_03.asm', '185A', 'retf 0xa'),
    ('seg_1B55_03.asm', '185D', 'enter 4, 0'),
    ('seg_1B55_03.asm', '1861', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '1864', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1867', 'push word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '186A', 'lea di, [bp - 2]'),
    ('seg_1B55_03.asm', '186D', 'push ss'),
    ('seg_1B55_03.asm', '186E', 'push di'),
    ('seg_1B55_03.asm', '186F', 'push cs'),
    ('seg_1B55_03.asm', '1870', 'call 0x17f9'),
    ('seg_1B55_03.asm', '1873', 'push word ptr [bp - 2]'),
    ('seg_1B55_03.asm', '1876', 'lea di, [bp - 3]'),
    ('seg_1B55_03.asm', '1879', 'push ss'),
    ('seg_1B55_03.asm', '187A', 'push di'),
    ('seg_1B55_03.asm', '187B', 'call far 232A:01C5'),
    ('seg_1B55_03.asm', '1880', 'mov al, byte ptr [bp - 3]'),
    ('seg_1B55_03.asm', '1883', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1885', 'push ax'),
    ('seg_1B55_03.asm', '1886', 'push word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1889', 'push word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '188C', 'push cs'),
    ('seg_1B55_03.asm', '188D', 'call 0x1542'),
    ('seg_1B55_03.asm', '1890', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '1893', 'push word ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1896', 'push word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1899', 'push word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '189C', 'call 0x15cf'),
    ('seg_1B55_03.asm', '189F', 'leave'),
    ('seg_1B55_03.asm', '18A0', 'ret 0xa'),
    ('seg_1B55_03.asm', '18BB', 'enter 4, 0'),
    ('seg_1B55_03.asm', '18BF', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_1B55_03.asm', '18C2', 'mov si, ax'),
    ('seg_1B55_03.asm', '18C4', 'shl ax, 1'),
    ('seg_1B55_03.asm', '18C6', 'add ax, si'),
    ('seg_1B55_03.asm', '18C8', 'mov dx, ax'),
    ('seg_1B55_03.asm', '18CA', 'imul ax, word ptr [bp + 0x10], 0xae'),
    ('seg_1B55_03.asm', '18CF', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '18D3', 'add di, ax'),
    ('seg_1B55_03.asm', '18D5', 'add di, dx'),
    ('seg_1B55_03.asm', '18D7', 'add di, 0xff4f'),
    ('seg_1B55_03.asm', '18DB', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_03.asm', '18DE', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_03.asm', '18E1', 'les di, ptr [bp + 8]'),
    ('seg_1B55_03.asm', '18E4', 'inc word ptr es:[di]'),
    ('seg_1B55_03.asm', '18E7', 'push 5'),
    ('seg_1B55_03.asm', '18E9', 'mov di, 0x18a3'),
    ('seg_1B55_03.asm', '18EC', 'push cs'),
    ('seg_1B55_03.asm', '18ED', 'push di'),
    ('seg_1B55_03.asm', '18EE', 'les di, ptr [bp + 8]'),
    ('seg_1B55_03.asm', '18F1', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_03.asm', '18F4', 'push ax'),
    ('seg_1B55_03.asm', '18F5', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '18F8', 'sub ax, 0x11'),
    ('seg_1B55_03.asm', '18FB', 'push ax'),
    ('seg_1B55_03.asm', '18FC', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '18FF', 'push ds'),
    ('seg_1B55_03.asm', '1900', 'push di'),
    ('seg_1B55_03.asm', '1901', 'call far 232A:041B'),
    ('seg_1B55_03.asm', '1906', 'mov di, 0x18af'),
    ('seg_1B55_03.asm', '1909', 'push cs'),
    ('seg_1B55_03.asm', '190A', 'push di'),
    ('seg_1B55_03.asm', '190B', 'les di, ptr [bp + 8]'),
    ('seg_1B55_03.asm', '190E', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_03.asm', '1911', 'push ax'),
    ('seg_1B55_03.asm', '1912', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1915', 'push ax'),
    ('seg_1B55_03.asm', '1916', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1919', 'push ds'),
    ('seg_1B55_03.asm', '191A', 'push di'),
    ('seg_1B55_03.asm', '191B', 'call far 232A:039D'),
    ('seg_1B55_03.asm', '1920', 'les di, ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1923', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_03.asm', '1927', 'and al, 0xf0'),
    ('seg_1B55_03.asm', '1929', 'xor ah, ah'),
    ('seg_1B55_03.asm', '192B', 'shr ax, 4'),
    ('seg_1B55_03.asm', '192E', 'cmp ax, 1'),
    ('seg_1B55_03.asm', '1931', 'jle 0x195a'),
    ('seg_1B55_03.asm', '1933', 'mov dx, word ptr [bp + 0xe]'),
    ('seg_1B55_03.asm', '1936', 'imul ax, word ptr [bp + 0x10], 0x3a'),
    ('seg_1B55_03.asm', '193A', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_03.asm', '193E', 'add di, ax'),
    ('seg_1B55_03.asm', '1940', 'add di, dx'),
    ('seg_1B55_03.asm', '1942', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '1946', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1948', 'push ax'),
    ('seg_1B55_03.asm', '1949', 'les di, ptr [bp + 8]'),
    ('seg_1B55_03.asm', '194C', 'push word ptr es:[di]'),
    ('seg_1B55_03.asm', '194F', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1952', 'sub ax, 8'),
    ('seg_1B55_03.asm', '1955', 'push ax'),
    ('seg_1B55_03.asm', '1956', 'push cs'),
    ('seg_1B55_03.asm', '1957', 'call 0x1542'),
    ('seg_1B55_03.asm', '195A', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '195D', 'mov si, ax'),
    ('seg_1B55_03.asm', '195F', 'shl ax, 1'),
    ('seg_1B55_03.asm', '1961', 'add ax, si'),
    ('seg_1B55_03.asm', '1963', 'mov dx, ax'),
    ('seg_1B55_03.asm', '1965', 'imul ax, word ptr [bp + 0x10], 0xae'),
    ('seg_1B55_03.asm', '196A', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_03.asm', '196E', 'add di, ax'),
    ('seg_1B55_03.asm', '1970', 'add di, dx'),
    ('seg_1B55_03.asm', '1972', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_1B55_03.asm', '1977', 'and al, 0xf0'),
    ('seg_1B55_03.asm', '1979', 'xor ah, ah'),
    ('seg_1B55_03.asm', '197B', 'shr ax, 4'),
    ('seg_1B55_03.asm', '197E', 'cmp ax, 1'),
    ('seg_1B55_03.asm', '1981', 'jle 0x19c9'),
    ('seg_1B55_03.asm', '1983', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '1986', 'les di, ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1989', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_03.asm', '198D', 'xor ah, ah'),
    ('seg_1B55_03.asm', '198F', 'imul ax, ax, 0x3a'),
    ('seg_1B55_03.asm', '1992', 'les di, ptr [0xd7ce]'),
    ('seg_1B55_03.asm', '1996', 'add di, ax'),
    ('seg_1B55_03.asm', '1998', 'add di, dx'),
    ('seg_1B55_03.asm', '199A', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '199E', 'xor ah, ah'),
    ('seg_1B55_03.asm', '19A0', 'push ax'),
    ('seg_1B55_03.asm', '19A1', 'les di, ptr [bp + 8]'),
    ('seg_1B55_03.asm', '19A4', 'push word ptr es:[di]'),
    ('seg_1B55_03.asm', '19A7', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '19AA', 'add ax, 9'),
    ('seg_1B55_03.asm', '19AD', 'push ax'),
    ('seg_1B55_03.asm', '19AE', 'push cs'),
    ('seg_1B55_03.asm', '19AF', 'call 0x1542'),
    ('seg_1B55_03.asm', '19B2', 'push word ptr [bp + 0x10]'),
    ('seg_1B55_03.asm', '19B5', 'push word ptr [bp + 0xe]'),
    ('seg_1B55_03.asm', '19B8', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '19BB', 'les di, ptr [bp + 8]'),
    ('seg_1B55_03.asm', '19BE', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_03.asm', '19C1', 'dec ax'),
    ('seg_1B55_03.asm', '19C2', 'push ax'),
    ('seg_1B55_03.asm', '19C3', 'push word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '19C6', 'call 0x185d'),
    ('seg_1B55_03.asm', '19C9', 'leave'),
    ('seg_1B55_03.asm', '19CA', 'retf 0xc'),
    ('seg_232A_01.asm', '01C5', 'push bp'),
    ('seg_232A_01.asm', '01C6', 'mov bp, sp'),
    ('seg_232A_01.asm', '01C8', 'mov al, byte ptr [bp + 0xb]'),
    ('seg_232A_01.asm', '01CB', 'xor ah, ah'),
    ('seg_232A_01.asm', '01CD', 'shl ax, 4'),
    ('seg_232A_01.asm', '01D0', 'mov dx, ax'),
    ('seg_232A_01.asm', '01D2', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '01D5', 'xor ah, ah'),
    ('seg_232A_01.asm', '01D7', 'add ax, dx'),
    ('seg_232A_01.asm', '01D9', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '01DC', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '01DF', 'leave'),
    ('seg_232A_01.asm', '01E0', 'retf 6'),
    ('seg_232A_01.asm', '01E3', 'push bp'),
    ('seg_232A_01.asm', '01E4', 'mov bp, sp'),
    ('seg_232A_01.asm', '01E6', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '01E9', 'and al, 0xf'),
    ('seg_232A_01.asm', '01EB', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '01EE', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '01F1', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '01F4', 'and al, 0xf0'),
    ('seg_232A_01.asm', '01F6', 'xor ah, ah'),
    ('seg_232A_01.asm', '01F8', 'shr ax, 4'),
    ('seg_232A_01.asm', '01FB', 'mov byte ptr es:[di + 1], al'),
    ('seg_232A_01.asm', '01FF', 'leave'),
    ('seg_232A_01.asm', '0200', 'retf 6'),
    ('seg_232A_01.asm', '030C', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '0310', 'mov bx, ss'),
    ('seg_232A_01.asm', '0312', 'mov es, bx'),
    ('seg_232A_01.asm', '0314', 'mov bx, ds'),
    ('seg_232A_01.asm', '0316', 'cld'),
    ('seg_232A_01.asm', '0317', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '031B', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '031E', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '031F', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0320', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0321', 'xor ch, ch'),
    ('seg_232A_01.asm', '0323', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0325', 'mov ds, bx'),
    ('seg_232A_01.asm', '0327', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '032A', 'xor ah, ah'),
    ('seg_232A_01.asm', '032C', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '032F', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0333', 'xor ah, ah'),
    ('seg_232A_01.asm', '0335', 'mov dx, ax'),
    ('seg_232A_01.asm', '0337', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '033A', 'xor ah, ah'),
    ('seg_232A_01.asm', '033C', 'sub ax, dx'),
    ('seg_232A_01.asm', '033E', 'inc ax'),
    ('seg_232A_01.asm', '033F', 'shl ax, 1'),
    ('seg_232A_01.asm', '0341', 'mov dx, ax'),
    ('seg_232A_01.asm', '0343', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0346', 'xor ah, ah'),
    ('seg_232A_01.asm', '0348', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '034C', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '034F', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0352', 'add di, ax'),
    ('seg_232A_01.asm', '0354', 'add di, dx'),
    ('seg_232A_01.asm', '0356', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '035A', 'push es'),
    ('seg_232A_01.asm', '035B', 'push di'),
    ('seg_232A_01.asm', '035C', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '035F', 'push ax'),
    ('seg_232A_01.asm', '0360', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0364', 'xor ah, ah'),
    ('seg_232A_01.asm', '0366', 'push ax'),
    ('seg_232A_01.asm', '0367', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '036C', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0370', 'push ss'),
    ('seg_232A_01.asm', '0371', 'push di'),
    ('seg_232A_01.asm', '0372', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0375', 'xor ah, ah'),
    ('seg_232A_01.asm', '0377', 'shl ax, 1'),
    ('seg_232A_01.asm', '0379', 'mov dx, ax'),
    ('seg_232A_01.asm', '037B', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '037E', 'xor ah, ah'),
    ('seg_232A_01.asm', '0380', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0384', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0387', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '038A', 'add di, ax'),
    ('seg_232A_01.asm', '038C', 'add di, dx'),
    ('seg_232A_01.asm', '038E', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0392', 'push es'),
    ('seg_232A_01.asm', '0393', 'push di'),
    ('seg_232A_01.asm', '0394', 'call far 24BC:0294'),
    ('seg_232A_01.asm', '0399', 'leave'),
    ('seg_1B55_03.asm', '1798', 'enter 2, 0'),
    ('seg_1B55_03.asm', '179C', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '179F', 'cmp byte ptr [di - 0x5d96], 5'),
    ('seg_1B55_03.asm', '17A4', 'jne 0x17b2'),
    ('seg_1B55_03.asm', '17A6', 'cmp word ptr [bp + 6], 0x16'),
    ('seg_1B55_03.asm', '17AA', 'jbe 0x17b2'),
    ('seg_1B55_03.asm', '17AC', 'cmp word ptr [bp + 6], 0x39'),
    ('seg_1B55_03.asm', '17B0', 'jb 0x17b6'),
    ('seg_1B55_03.asm', '17B2', 'mov al, 0'),
    ('seg_1B55_03.asm', '17B4', 'jmp 0x17b8'),
    ('seg_1B55_03.asm', '17B6', 'mov al, 1'),
    ('seg_1B55_03.asm', '17B8', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_03.asm', '17BB', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '17BE', 'leave'),
    ('seg_1B55_03.asm', '17BF', 'retf 2'),
    ('seg_06E8_03.asm', '19F3', 'enter 0xc, 0'),
    ('seg_06E8_03.asm', '19F7', 'mov di, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '19FA', 'cmp byte ptr [di - 0x235b], 0'),
    ('seg_06E8_03.asm', '19FF', 'jne 0x1a04'),
    ('seg_06E8_03.asm', '1A01', 'jmp 0x1aa6'),
    ('seg_06E8_03.asm', '1A04', 'cmp word ptr [bp + 6], 1'),
    ('seg_06E8_03.asm', '1A08', 'mov al, 0'),
    ('seg_06E8_03.asm', '1A0A', 'jne 0x1a0d'),
    ('seg_06E8_03.asm', '1A0C', 'inc ax'),
    ('seg_06E8_03.asm', '1A0D', 'cwde'),
    ('seg_06E8_03.asm', '1A0E', 'mov di, ax'),
    ('seg_06E8_03.asm', '1A10', 'mov al, byte ptr [di + 0x354]'),
    ('seg_06E8_03.asm', '1A14', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A16', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_03.asm', '1A19', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '1A1E', 'jmp 0x1a23'),
    ('seg_06E8_03.asm', '1A20', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1A23', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1A26', 'add ax, 3'),
    ('seg_06E8_03.asm', '1A29', 'mov word ptr [bp - 8], ax'),
    ('seg_06E8_03.asm', '1A2C', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1A2F', 'cmp ax, word ptr [bp - 8]'),
    ('seg_06E8_03.asm', '1A32', 'ja 0x1a9d'),
    ('seg_06E8_03.asm', '1A34', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_03.asm', '1A37', 'jmp 0x1a3c'),
    ('seg_06E8_03.asm', '1A39', 'inc word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A3C', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1A3F', 'mov al, byte ptr [di - 0x5da5]'),
    ('seg_06E8_03.asm', '1A43', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A45', 'mov si, ax'),
    ('seg_06E8_03.asm', '1A47', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1A49', 'add ax, si'),
    ('seg_06E8_03.asm', '1A4B', 'mov dx, ax'),
    ('seg_06E8_03.asm', '1A4D', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A50', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_03.asm', '1A54', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A56', 'imul ax, ax, 0xae'),
    ('seg_06E8_03.asm', '1A5A', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_03.asm', '1A5E', 'add di, ax'),
    ('seg_06E8_03.asm', '1A60', 'add di, dx'),
    ('seg_06E8_03.asm', '1A62', 'add di, 0xff4f'),
    ('seg_06E8_03.asm', '1A66', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '1A6A', 'and al, 0xf'),
    ('seg_06E8_03.asm', '1A6C', 'cmp al, 1'),
    ('seg_06E8_03.asm', '1A6E', 'jne 0x1a95'),
    ('seg_06E8_03.asm', '1A70', 'inc word ptr [bp - 6]'),
    ('seg_06E8_03.asm', '1A73', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A76', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_03.asm', '1A7A', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A7C', 'push ax'),
    ('seg_06E8_03.asm', '1A7D', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1A80', 'mov al, byte ptr [di - 0x5da5]'),
    ('seg_06E8_03.asm', '1A84', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A86', 'push ax'),
    ('seg_06E8_03.asm', '1A87', 'push word ptr [bp - 6]'),
    ('seg_06E8_03.asm', '1A8A', 'mov al, byte ptr [0x34f]'),
    ('seg_06E8_03.asm', '1A8D', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1A8F', 'push ax'),
    ('seg_06E8_03.asm', '1A90', 'call far 1B55:167D'),
    ('seg_06E8_03.asm', '1A95', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1A98', 'cmp ax, word ptr [bp - 8]'),
    ('seg_06E8_03.asm', '1A9B', 'jne 0x1a39'),
    ('seg_06E8_03.asm', '1A9D', 'cmp word ptr [bp - 2], 6'),
    ('seg_06E8_03.asm', '1AA1', 'je 0x1aa6'),
    ('seg_06E8_03.asm', '1AA3', 'jmp 0x1a20'),
    ('seg_06E8_03.asm', '1AA6', 'leave'),
    ('seg_06E8_03.asm', '1AA7', 'ret 4'),
    ('seg_06E8_03.asm', '1AAA', 'push bp'),
    ('seg_06E8_03.asm', '1AAB', 'mov bp, sp'),
    ('seg_06E8_03.asm', '1AAD', 'push 0'),
    ('seg_06E8_03.asm', '1AAF', 'push 1'),
    ('seg_06E8_03.asm', '1AB1', 'push 0x50'),
    ('seg_06E8_03.asm', '1AB3', 'push 1'),
    ('seg_06E8_03.asm', '1AB5', 'push 0x18'),
    ('seg_06E8_03.asm', '1AB7', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1ABA', 'push ds'),
    ('seg_06E8_03.asm', '1ABB', 'push di'),
    ('seg_06E8_03.asm', '1ABC', 'call far 232A:0507'),
    ('seg_06E8_03.asm', '1AC1', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1AC4', 'cmp byte ptr ss:[di + 6], 0'),
    ('seg_06E8_03.asm', '1AC9', 'jne 0x1aed'),
    ('seg_06E8_03.asm', '1ACB', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1ACF', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '1AD2', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1AD4', 'push ax'),
    ('seg_06E8_03.asm', '1AD5', 'call far 1B55:1798'),
    ('seg_06E8_03.asm', '1ADA', 'or al, al'),
    ('seg_06E8_03.asm', '1ADC', 'je 0x1aed'),
    ('seg_06E8_03.asm', '1ADE', 'mov di, 0x59a6'),
    ('seg_06E8_03.asm', '1AE1', 'push ds'),
    ('seg_06E8_03.asm', '1AE2', 'push di'),
    ('seg_06E8_03.asm', '1AE3', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1AE6', 'push ds'),
    ('seg_06E8_03.asm', '1AE7', 'push di'),
    ('seg_06E8_03.asm', '1AE8', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1AED', 'push 0x14'),
    ('seg_06E8_03.asm', '1AEF', 'push 0x16'),
    ('seg_06E8_03.asm', '1AF1', 'mov al, byte ptr [0x348]'),
    ('seg_06E8_03.asm', '1AF4', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1AF6', 'push ax'),
    ('seg_06E8_03.asm', '1AF7', 'mov al, byte ptr [0x34e]'),
    ('seg_06E8_03.asm', '1AFA', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1AFC', 'push ax'),
    ('seg_06E8_03.asm', '1AFD', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1B00', 'push di'),
    ('seg_06E8_03.asm', '1B01', 'call 0x1746'),
    ('seg_06E8_03.asm', '1B04', 'push 1'),
    ('seg_06E8_03.asm', '1B06', 'push bp'),
    ('seg_06E8_03.asm', '1B07', 'call 0x19f3'),
    ('seg_06E8_03.asm', '1B0A', 'push 5'),
    ('seg_06E8_03.asm', '1B0C', 'push bp'),
    ('seg_06E8_03.asm', '1B0D', 'call 0x19f3'),
    ('seg_06E8_03.asm', '1B10', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '1B14', 'cmp byte ptr es:[di], 0x35'),
    ('seg_06E8_03.asm', '1B18', 'jb 0x1b2d'),
    ('seg_06E8_03.asm', '1B1A', 'push 0x39'),
    ('seg_06E8_03.asm', '1B1C', 'push 0'),
    ('seg_06E8_03.asm', '1B1E', 'push 0x17'),
    ('seg_06E8_03.asm', '1B20', 'mov al, byte ptr [0x34e]'),
    ('seg_06E8_03.asm', '1B23', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1B25', 'push ax'),
    ('seg_06E8_03.asm', '1B26', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1B29', 'push di'),
    ('seg_06E8_03.asm', '1B2A', 'call 0x1746'),
    ('seg_06E8_03.asm', '1B2D', 'leave'),
    ('seg_06E8_03.asm', '1B2E', 'ret 2'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


def _lines(name, addr, kind):
    return [ln for ln in (CODE / name).read_text().splitlines() if ln.startswith(addr + ' ') and f' {kind} ' in ln]


def text_errors():
    errs = []
    for name, addr, want in TEXTS:
        lines = _lines(name, addr, 'pstr')
        if not lines or ast.literal_eval(lines[0].split(' pstr ', 1)[1]) != want:
            errs.append(f'{name} {addr}')
    for name, addr, want in BYTES:
        lines = _lines(name, addr, 'db')
        if not lines or not lines[0].split(' db ', 1)[1].startswith(want):
            errs.append(f'{name} {addr}')
    return errs


# ---------------------------------------------------------------- the model: the layout of the screen 06E8:1B31

KINDS = (3, 4, 7, 8)            # the League Cup, the FA Cup (188E), the Cup Winners' Cup, the UEFA Cup (192D); the European Cup (6, 1AAA) is a block of the same layout and, in the group weeks, the lists of 19F3
NAMES = {k: T215.pstr(0xF30 + 16 * k) for k in range(10)}
WORDS = {k: [t for f, a, t in TEXTS if a == addr][0] for k, addr in (('R1', '1189'), ('R2', '1191'), ('R3', '1199'), ('QF', '11A1'), ('SF', '11B0'), ('F', '11BC'))}
ROUND_WEEKS = {     # 11C2: the weeks that name a round
    'R1': (0xA, 0xC, 8, 0x17), 'R2': (0x14, 0x16, 0xE, 0x1D), 'R3': (0x12, 0x23), 'QF': (0x1B, 0x21, 0x19, 0x29), 'SF': (0x27, 0x2B, 0x1F, 0x2E),
    'F': (0x30, 0x35, 0x25, 0x33, 0x39),
}
ROWS, COLS, WIDTH = 25, 80, 15      # the screen's rows and columns; the cells of a club's field


def round_name(kind, week):
    """1B55:11C2: the round's name of a week; the final's only for the kind 7, and no name for the other weeks (the string stays empty)."""
    for key, weeks in ROUND_WEEKS.items():
        if week in weeks:
            return WORDS[key] if key != 'F' or kind == 7 else ''
    return ''


def title(kind, week):
    """1B55:12B1: the competition's name (DS:0F30 + 16 kind), a space and the round's name, cut at 30 characters."""
    return (NAMES[kind] + ' ' + round_name(kind, week))[:30]


def blocks(kind, game_week):
    """The blocks the layout shows when the game week is `game_week`: (round week, flag, row, column).
    188E (kinds 3 and 4): five rounds, the weeks of DS:033C or DS:0342, the block k at the row DS:0347[k] and the column DS:034D[k], shown when the previous round's week is not after the game week; the flag is 0 (one match a round).
    192D (the others): the round of the weeks 0x14 and 0x16 from the game week 0xC, 0x1B and 0x21 from 0x16, 0x27 and 0x2B from 0x21, the final of 0x30 (and 0x35 but for the kind 7) from 0x2B; the flag is the second leg's week."""
    out = []
    if kind == 6:
        out.append((0x14, 0x16, DS[0x348], DS[0x34E]))
        if game_week >= 0x35:
            out.append((0x39, 0, 0x17, DS[0x34E]))
    elif kind in (3, 4):
        base = 0x33C if kind == 3 else 0x342
        for k in range(1, 6):
            if k == 1 or DS[base + k - 2] <= game_week:
                out.append((DS[base + k - 1], 0, DS[0x347 + k], DS[0x34D + k]))
    else:
        if game_week >= 0xC:
            out.append((0x14, 0x16, DS[0x348], DS[0x34E]))
        if game_week >= 0x16:
            out.append((0x1B, 0x21, DS[0x348], DS[0x34F]))
        if game_week >= 0x21:
            out.append((0x27, 0x2B, DS[0x34A], DS[0x34F]))
        if game_week >= 0x2B:
            out.append((0x30, 0 if kind == 7 else 0x35, DS[0x34B], DS[0x34F]))
    return out


def group_week(game_week):
    """1B55:1798: the week is one of the group stage's (the week's kind DS:A26A[w] is 5, the week above 0x16 and below 0x39)."""
    return DS[0xA26A + game_week] == 5 and 0x16 < game_week < 0x39


GROUP_ROWS = {1: DS[0x355], 5: DS[0x354]}


def prompt_rows():
    """The 25th row of the two stored prompts DS:4EAE (draw) and DS:4EF4 (results), decoded by 232A:052F (1B74, 1B63)."""
    out = {}
    for name, addr in (('draw', 0x4EAE), ('results', 0x4EF4)):
        buf = bytearray(T216.CELLS)
        T216.decode_block(addr, buf)
        out[name] = ''.join(bytes([buf[24 * 160 + c * 2] or 32]).decode('cp437') for c in range(COLS)).rstrip()
    return out


class Canvas:
    """The text screen: 25 rows of 80 cells, the cells 1-based as in the listing."""

    def __init__(self):
        self.rows = [[' '] * COLS for _ in range(ROWS)]

    def left(self, row, col, text):
        """039D / 041B: the text from the cell."""
        for i, ch in enumerate(text):
            self.rows[row - 1][col - 1 + i] = ch

    def right(self, row, col, text):
        """0283 / 030C: the text ending on the cell."""
        self.left(row, col - len(text) + 1, text)

    def lines(self):
        return [''.join(r).rstrip() for r in self.rows]


def agg(leg1, leg2):
    """17F9, 185D: the sum of the club's goals over the two legs; the second leg is read from the opponent's record (18BB), so its sides are crossed."""
    return (leg1[0] + leg2[1], leg1[1] + leg2[0])


def shown(leg1, leg2):
    """The score on the match line of a two-leg tie: the sum once the second leg is played (185D), else the first leg's (167D)."""
    return agg(leg1, leg2) if leg2 else leg1


def draw_match(cv, row, col, e, flagged):
    """1B55:167D with 0F3B, 0EE3, 1542 and 15CF: the match line of the entry e at the row and the column of its block."""
    dashes = ''.join(chr(DS[0xF11 + i]) for i in range(WIDTH))
    cv.right(row, col - 3, dashes)
    cv.right(row, col - 3, e['home'])
    cv.left(row, col + 1, 'v')
    cv.left(row, col + 5, dashes)
    cv.left(row, col + 5, e['away'])
    goals = shown(e['leg1'], e['leg2']) if flagged and e['leg1'] else None if flagged else e['goals']
    if goals:
        cv.right(row, col, str(goals[0]))
        cv.left(row, col + 2, str(goals[1]))
    for side in e['ticks']:
        cv.left(row, col - 2 if side == 'home' else col + 4, WORDS['tick'])


WORDS['tick'] = '√'


def draw_legs(cv, row, col, e):
    """1B55:18BB: the leg line of the entry: the labels, and the goals of the legs played."""
    cv.left(row, col - 17, WORDS_LEG1)
    if e['leg1']:
        cv.right(row, col - 8, str(e['leg1'][0]))
        cv.left(row, col - 6, str(e['leg1'][1]))
    cv.left(row, col, WORDS_LEG2)
    if e['leg2']:
        cv.right(row, col + 9, str(e['leg2'][0]))
        cv.left(row, col + 11, str(e['leg2'][1]))


WORDS_LEG1 = [t for f, a, t in TEXTS if a == '18A3'][0]
WORDS_LEG2 = [t for f, a, t in TEXTS if a == '18AF'][0]


def draw(kind, game_week, entries, prompt, groups=((), ())):
    """The whole screen: `entries[k]` the fixture entries of the k-th block that has any (1746 prints its title when it lists a match); the prompt row of 1B31."""
    cv = Canvas()
    for (week, flag, row, col), es in zip(blocks(kind, game_week), entries):
        if not es:
            continue
        cv.left(row - 1, col - 18, title(kind, week))
        r = row
        for e in es:
            r += 1
            draw_match(cv, r, col, e, bool(flag))
            if flag:
                r += 1
                draw_legs(cv, r, col, e)
    for g, es in zip((1, 5), groups):
        for k, e in enumerate(es):
            draw_match(cv, GROUP_ROWS[g] + 1 + k, DS[0x34F], e, False)
    cv.left(25, 1, prompt_rows()[prompt])
    return cv.lines()


def draw_round1(kind, week, flagged, entries, prompt):
    """06E8:14E6: the first round's screen: the title at the row 2, column 1; the ties from the row 6 in the column 19, 16 rows to a column (two rows a tie when it has legs), then the column 59."""
    cv = Canvas()
    cv.left(2, 1, title(kind, week))
    r, col = 5, 19
    for e in entries:
        r += 1
        if r > 21:
            r, col = 6, 59
        draw_match(cv, r, col, e, flagged)
        if flagged:
            r += 1
            draw_legs(cv, r, col, e)
    cv.left(25, 1, prompt_rows()[prompt])
    return cv.lines()


# ---------------------------------------------------------------- the screens

def corpus_screens():
    """Every distinct screen of the draw and results of the committed records: (the text, a record file), by text."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'press any key' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        last = d['text'].split('\n')[-1]
        if 'press any key' in last and (last.strip().startswith('CUP DRAW') or last.strip().startswith('RESULTS')):
            seen.setdefault(d['text'], f.relative_to(ROOT).as_posix())
    return sorted(seen.items())


def kind_of(lines):
    """The competition a screen shows: the one whose name starts a title, at the first column or the 41st."""
    kinds = set()
    for ln in lines[:24]:
        ln = ln.ljust(COLS)
        for k in KINDS + (6,):
            if ln.startswith(NAMES[k] + ' ') or ln[40:].startswith(NAMES[k] + ' '):
                kinds.add(k)
    return kinds.pop() if len(kinds) == 1 else None


def region(line, col):
    """The 37 cells of a block's lines: the columns col - 17 ... col + 19."""
    return line.ljust(COLS)[col - 18:col + 19]


def parse_goals(home, away):
    """The goals of the two cells' pairs of a match line: (home, away) or None; None when a pair is not digits."""
    if not re.fullmatch(r'\d\d|\s\d|\s\s', home) or not re.fullmatch(r'\d\d|\d\s|\s\s', away):
        return False
    return None if not home.strip() and not away.strip() else (int(home), int(away)) if home.strip() and away.strip() else False


def parse_match(line, col):
    """One match line of a block at the column col, or None when it is not one."""
    s = region(line, col)
    home, mid, away = s[0:WIDTH], s[WIDTH:WIDTH + 7], s[22:37]
    m = re.fullmatch(r'(-*)(\S(?:.*\S)?)', home)
    n = re.fullmatch(r'(\S(?:.*?\S)?)(-*)', away)
    if not m or not n or mid[3] != 'v' or mid[0] not in ' √' or mid[6] not in ' √':
        return None
    goals = parse_goals(mid[1:3], mid[4:6])
    if goals is False:
        return None
    return {'home': m.group(2), 'away': n.group(1), 'goals': goals, 'ticks': [side for side, c in (('home', mid[0]), ('away', mid[6])) if c == '√'], 'leg1': None, 'leg2': None}


def parse_legs(line, col, e):
    """The leg line of a two-leg block: the goals of the legs played, put on the entry; False when the line is not one."""
    full = line.ljust(COLS)
    a, b = full[col - 18:col - 1].rstrip(), full[col - 1:col + 19].rstrip()
    m1 = re.fullmatch(re.escape(WORDS_LEG1[:8]) + r'(.{2})v(.{0,2})', a)
    m2 = re.fullmatch(re.escape(WORDS_LEG2[:8]) + r'(.{2})v(.{0,2})', b)
    if not m1 or not m2:
        return False
    for key, m in (('leg1', m1), ('leg2', m2)):
        g = parse_goals(m.group(1), m.group(2).ljust(2))
        if g is False:
            return False
        e[key] = g
    return True


def explain_round1(text):
    """(kind, prompt, weeks, flagged) when the first round's layout draws exactly this screen for the weeks listed, else None."""
    lines = text.split('\n')
    lines = [ln.rstrip() for ln in lines] + [''] * (ROWS - len(lines))
    kind = kind_of(lines)
    prompt = [p for p, row in prompt_rows().items() if lines[24] == row]
    if kind is None or len(prompt) != 1:
        return None
    for flagged in (False, True):
        entries = []
        for col in (19, 59):
            r = 6
            while r <= 21 and (e := parse_match(lines[r - 1], col)):
                if flagged:
                    if not parse_legs(lines[r], col, e):
                        break
                    r += 1
                entries.append(e)
                r += 1
        if not entries:
            continue
        weeks = [wk for wk in range(0, 0x40) if draw_round1(kind, wk, flagged, entries, prompt[0]) == lines]
        if weeks:
            return kind, prompt[0], weeks, flagged
    return None


def explain(text):
    """The game weeks for which the layout draws exactly this screen, with the entries read from the screen; None when no week does."""
    lines = text.split('\n')
    lines = [ln.rstrip() for ln in lines] + [''] * (ROWS - len(lines))
    kind = kind_of(lines)
    if kind not in KINDS + (6,):
        return None
    prompt = [p for p, row in prompt_rows().items() if lines[24] == row]
    if len(prompt) != 1:
        return None
    seen = {}
    for r, ln in enumerate(lines[:24], 1):
        for col in (1, 41):
            if ln.ljust(COLS)[col - 1:col + 39].startswith(NAMES[kind] + ' '):
                seen[(r, col)] = ln.ljust(COLS)[col - 1:col + 39].rstrip()
    weeks = []
    for gw in range(0, 61):
        bl = blocks(kind, gw)
        want = {(row - 1, col - 18): title(kind, wk).rstrip() for wk, flag, row, col in bl}
        if any(k not in want or want[k] != v for k, v in seen.items()):
            continue
        entries = []
        for wk, flag, row, col in bl:
            es = []
            if (row - 1, col - 18) in seen:
                r = row + 1
                while r <= 24 and (e := parse_match(lines[r - 1], col)):
                    if flag:
                        if not parse_legs(lines[r], col, e):
                            break
                        r += 1
                    es.append(e)
                    r += 1
            entries.append(es)
        groups = [[], []]
        if kind == 6 and group_week(gw):
            for g, es in zip((1, 5), groups):
                r = GROUP_ROWS[g] + 1
                while r <= GROUP_ROWS[g] + 12 and (e := parse_match(lines[r - 1], DS[0x34F])):
                    es.append(e)
                    r += 1
        if draw(kind, gw, entries, prompt[0], groups) == lines:
            weeks.append((gw, entries, groups))
    return (kind, prompt[0], weeks) if weeks else None


def entries_of(result):
    """All the entries of an explanation: the first game week's (the entries read do not depend on which week explains the screen)."""
    kind, prompt, weeks = result[:3]
    if isinstance(weeks[0], int):       # round 1: the weeks listed, the entries read are not kept
        return None
    gw, entries, groups = weeks[0]
    return [e for es in entries for e in es], [e for es in groups for e in es]


def invariants(screens):
    """Explain each distinct committed screen; the counts, and the screens no layout draws."""
    counts, bad = collections.Counter(), []
    for text, rec in screens:
        r = explain(text)
        fam = 'blocks'
        if r is None:
            r = explain_round1(text)
            fam = 'round1'
        if r is None:
            bad.append(rec)
            continue
        kind, prompt = r[0], r[1]
        counts['screens'] += 1
        counts[f'{fam} kind {kind}'] += 1
        counts[f'{fam} {prompt}'] += 1
        if fam == 'blocks':
            counts['both families'] += explain_round1(text) is not None
            es, gs = entries_of(r)
            counts['matches'] += len(es)
            counts['group matches'] += len(gs)
            counts['two-leg ties'] += sum(1 for e in es if e['leg1'] or e['leg2'])
            counts['second legs played'] += sum(1 for e in es if e['leg2'])
            counts['ticks'] += sum(len(e['ticks']) for e in es + gs)
            counts['blocks drawn'] += len([b for b in r[2][0][1] if b])
        else:
            counts['round 1 weeks listed'] += len(r[2])
            counts['round 1 flagged'] += bool(r[3])
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors() + text_errors()
    if errs:
        raise SystemExit('T219 FAILED (listing, tables or strings):\n  ' + '\n  '.join(errs))
    print(f'T219 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables, the {len(TEXTS) + len(BYTES)} strings')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T219 FAILED: no layout draws these committed screens: {bad[:5]} ({len(bad)})')
    print(f'T219 screens ok: {len(screens)} distinct committed screens, every one drawn exactly by the layout; {counts}')
    if RECORD.exists():
        if json.loads(RECORD.read_text())['counts'] != counts:
            raise SystemExit('T219 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T219', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
