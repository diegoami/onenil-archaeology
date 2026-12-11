#!/usr/bin/env python3
"""T228: the main screen's middle panel, view 3 (1B55:3323, called through the dispatcher 1B55:345A): the club, the formation, the four averages of the first team, the team value and the eight tactics, against the committed screens and the saved games (F225).

    python3 runs/T228/check.py --check       the listing and the tables (committed); the committed screens: every middle panel is the panel the routine draws from the values it shows; then, with .cache, the saved games: the panel of each saved game is the committed panel of its money, and each of the changed readings is refused
    python3 runs/T228/check.py --record      write panel-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F225 cites are present (the routine 1B55:3323, the dispatcher 1B55:345A, the formation 1B55:10AF, the averages 1B55:311E, the ratings and the team value 1B55:321F, the bit test 24BC:0259, the paint of the bars 232A:0203 with 24BC:034B), the stored screen DS:3B82, the group of each position DS:0F22 and the tactics' texts DS:8608 ... DS:8707 are the bytes F225 reads, and the string of the code segment (the dash 1B55:10AD) is its text.
2. The screens (committed step records, 80 x 25 text): each distinct middle panel (rows 1 ... 24, columns 21 ... 55) of the records that show the first-team averages is read into its values (the club, the formation, the four words, the team value in its digit boxes and the eight tactics) and drawn back from them; a panel is explained when the drawing is the panel, cell for cell; the words are the words of their tables, the formation has the three groups, the club is the club of the left panel (F224).
3. The states (private, .cache/saves; rule 14): each saved game of the sequence draws its panel from its human club's record, its first team's players and the tactics byte, and the drawing is the committed panel of the same money; each of the changed readings (the unavailable players, the cap of the confidence, the divisor, the order of the groups, the order of the tactics, the byte of the tactics, the hardness) is refused by at least one saved game; those the saved games cannot refuse are counted.
Records hold counts (rule 13, 14); the names of the clubs are on the screens, not in the record.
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


T227 = _load(227)
T225 = T227.T225
T221 = T227.T221
T216 = T227.T216
T215 = T227.T215
T213 = _load(213)
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'panel-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x3B82, 496): '78cb018c3bd3eb59e5f514701630a0a5284c5f01ec91138c16434f3429c9404d',      # the stored screen of the view 3
    (0xF22, 14): 'efc4d6cce1f6dfa5643294636370eccb23d1bf6a45a804896d3549d3a7a06615',      # the group (0 goalkeeper, 1 defence, 2 midfield, 3 attack) of each position
    (0x8608, 256): 'de4f2caeb70040130b18dc66d6bfd41525d6beb31f8dba3d16db29b78e553e9a',      # the texts of the eight tactics, two of 16 bytes each
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',      # the dashed field of 15 cells
}
STRINGS = [   # (file, address, the text): the strings of the code segment, a length byte and its letters
    ('seg_1B55_02.asm', '10AD', '-'),
]
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_02.asm', '10AF', 'enter 0x30a, 0'),
    ('seg_1B55_02.asm', '10B3', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_02.asm', '10B7', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_02.asm', '10BB', 'add di, ax'),
    ('seg_1B55_02.asm', '10BD', 'add di, 0xffc2'),
    ('seg_1B55_02.asm', '10C1', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_02.asm', '10C4', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_02.asm', '10C7', 'xor ax, ax'),
    ('seg_1B55_02.asm', '10C9', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_02.asm', '10CC', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_02.asm', '10CF', 'mov word ptr [bp - 6], 1'),
    ('seg_1B55_02.asm', '10D4', 'jmp 0x10d9'),
    ('seg_1B55_02.asm', '10D6', 'inc word ptr [bp - 6]'),
    ('seg_1B55_02.asm', '10D9', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_02.asm', '10DC', 'shl ax, 1'),
    ('seg_1B55_02.asm', '10DE', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_02.asm', '10E1', 'add di, ax'),
    ('seg_1B55_02.asm', '10E3', 'push word ptr es:[di - 2]'),
    ('seg_1B55_02.asm', '10E7', 'push cs'),
    ('seg_1B55_02.asm', '10E8', 'call 0x4f89'),
    ('seg_1B55_02.asm', '10EB', 'or al, al'),
    ('seg_1B55_02.asm', '10ED', 'jne 0x1119'),
    ('seg_1B55_02.asm', '10EF', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_02.asm', '10F2', 'shl ax, 1'),
    ('seg_1B55_02.asm', '10F4', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_02.asm', '10F7', 'add di, ax'),
    ('seg_1B55_02.asm', '10F9', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_02.asm', '10FD', 'shl ax, 3'),
    ('seg_1B55_02.asm', '1100', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_02.asm', '1104', 'add di, ax'),
    ('seg_1B55_02.asm', '1106', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1B55_02.asm', '110A', 'xor ah, ah'),
    ('seg_1B55_02.asm', '110C', 'mov di, ax'),
    ('seg_1B55_02.asm', '110E', 'mov al, byte ptr [di + 0xf22]'),
    ('seg_1B55_02.asm', '1112', 'xor ah, ah'),
    ('seg_1B55_02.asm', '1114', 'mov di, ax'),
    ('seg_1B55_02.asm', '1116', 'inc byte ptr [bp + di - 4]'),
    ('seg_1B55_02.asm', '1119', 'cmp word ptr [bp - 6], 0xb'),
    ('seg_1B55_02.asm', '111D', 'jne 0x10d6'),
    ('seg_1B55_02.asm', '111F', 'lea di, [bp - 0x10a]'),
    ('seg_1B55_02.asm', '1123', 'push ss'),
    ('seg_1B55_02.asm', '1124', 'push di'),
    ('seg_1B55_02.asm', '1125', 'mov al, byte ptr [bp - 3]'),
    ('seg_1B55_02.asm', '1128', 'xor ah, ah'),
    ('seg_1B55_02.asm', '112A', 'xor dx, dx'),
    ('seg_1B55_02.asm', '112C', 'push dx'),
    ('seg_1B55_02.asm', '112D', 'push ax'),
    ('seg_1B55_02.asm', '112E', 'call far 232A:07C9'),
    ('seg_1B55_02.asm', '1133', 'mov di, 0x10ad'),
    ('seg_1B55_02.asm', '1136', 'push cs'),
    ('seg_1B55_02.asm', '1137', 'push di'),
    ('seg_1B55_02.asm', '1138', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '113D', 'lea di, [bp - 0x20a]'),
    ('seg_1B55_02.asm', '1141', 'push ss'),
    ('seg_1B55_02.asm', '1142', 'push di'),
    ('seg_1B55_02.asm', '1143', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_02.asm', '1146', 'xor ah, ah'),
    ('seg_1B55_02.asm', '1148', 'xor dx, dx'),
    ('seg_1B55_02.asm', '114A', 'push dx'),
    ('seg_1B55_02.asm', '114B', 'push ax'),
    ('seg_1B55_02.asm', '114C', 'call far 232A:07C9'),
    ('seg_1B55_02.asm', '1151', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '1156', 'mov di, 0x10ad'),
    ('seg_1B55_02.asm', '1159', 'push cs'),
    ('seg_1B55_02.asm', '115A', 'push di'),
    ('seg_1B55_02.asm', '115B', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '1160', 'lea di, [bp - 0x30a]'),
    ('seg_1B55_02.asm', '1164', 'push ss'),
    ('seg_1B55_02.asm', '1165', 'push di'),
    ('seg_1B55_02.asm', '1166', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_02.asm', '1169', 'xor ah, ah'),
    ('seg_1B55_02.asm', '116B', 'xor dx, dx'),
    ('seg_1B55_02.asm', '116D', 'push dx'),
    ('seg_1B55_02.asm', '116E', 'push ax'),
    ('seg_1B55_02.asm', '116F', 'call far 232A:07C9'),
    ('seg_1B55_02.asm', '1174', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '1179', 'les di, ptr [bp + 8]'),
    ('seg_1B55_02.asm', '117C', 'push es'),
    ('seg_1B55_02.asm', '117D', 'push di'),
    ('seg_1B55_02.asm', '117E', 'push 0xa'),
    ('seg_1B55_02.asm', '1180', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1185', 'leave'),
    ('seg_1B55_02.asm', '1186', 'retf 2'),
    ('seg_1B55_05.asm', '311E', 'enter 0xa, 0'),
    ('seg_1B55_05.asm', '3122', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_05.asm', '3126', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_05.asm', '312A', 'add di, ax'),
    ('seg_1B55_05.asm', '312C', 'add di, 0xffc2'),
    ('seg_1B55_05.asm', '3130', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_05.asm', '3133', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_05.asm', '3136', 'xor ax, ax'),
    ('seg_1B55_05.asm', '3138', 'mov word ptr [0xd1d4], ax'),
    ('seg_1B55_05.asm', '313B', 'xor ax, ax'),
    ('seg_1B55_05.asm', '313D', 'mov word ptr [0xd1d6], ax'),
    ('seg_1B55_05.asm', '3140', 'xor ax, ax'),
    ('seg_1B55_05.asm', '3142', 'mov word ptr [0xd1da], ax'),
    ('seg_1B55_05.asm', '3145', 'xor ax, ax'),
    ('seg_1B55_05.asm', '3147', 'mov word ptr [0xd1d8], ax'),
    ('seg_1B55_05.asm', '314A', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_05.asm', '314F', 'jmp 0x3154'),
    ('seg_1B55_05.asm', '3151', 'inc word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3154', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3157', 'shl ax, 1'),
    ('seg_1B55_05.asm', '3159', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '315C', 'add di, ax'),
    ('seg_1B55_05.asm', '315E', 'push word ptr es:[di - 2]'),
    ('seg_1B55_05.asm', '3162', 'push cs'),
    ('seg_1B55_05.asm', '3163', 'call 0x4f89'),
    ('seg_1B55_05.asm', '3166', 'or al, al'),
    ('seg_1B55_05.asm', '3168', 'jne 0x31d1'),
    ('seg_1B55_05.asm', '316A', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '316D', 'shl ax, 1'),
    ('seg_1B55_05.asm', '316F', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '3172', 'add di, ax'),
    ('seg_1B55_05.asm', '3174', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_1B55_05.asm', '3179', 'les di, ptr [0xd7be]'),
    ('seg_1B55_05.asm', '317D', 'add di, ax'),
    ('seg_1B55_05.asm', '317F', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_05.asm', '3182', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_05.asm', '3185', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1B55_05.asm', '3189', 'cwde'),
    ('seg_1B55_05.asm', '318A', 'cdq'),
    ('seg_1B55_05.asm', '318B', 'push dx'),
    ('seg_1B55_05.asm', '318C', 'push ax'),
    ('seg_1B55_05.asm', '318D', 'push 0'),
    ('seg_1B55_05.asm', '318F', 'push 0x20'),
    ('seg_1B55_05.asm', '3191', 'call far 24BC:04FA'),
    ('seg_1B55_05.asm', '3196', 'add word ptr [0xd1d4], ax'),
    ('seg_1B55_05.asm', '319A', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_05.asm', '319D', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1B55_05.asm', '31A2', 'jle 0x31ad'),
    ('seg_1B55_05.asm', '31A4', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1B55_05.asm', '31A8', 'cwde'),
    ('seg_1B55_05.asm', '31A9', 'add word ptr [0xd1d6], ax'),
    ('seg_1B55_05.asm', '31AD', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '31B0', 'shl ax, 1'),
    ('seg_1B55_05.asm', '31B2', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '31B5', 'add di, ax'),
    ('seg_1B55_05.asm', '31B7', 'push word ptr es:[di - 2]'),
    ('seg_1B55_05.asm', '31BB', 'push cs'),
    ('seg_1B55_05.asm', '31BC', 'call 0x4e0c'),
    ('seg_1B55_05.asm', '31BF', 'xor ah, ah'),
    ('seg_1B55_05.asm', '31C1', 'add word ptr [0xd1da], ax'),
    ('seg_1B55_05.asm', '31C5', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_05.asm', '31C8', 'mov al, byte ptr es:[di + 8]'),
    ('seg_1B55_05.asm', '31CC', 'cwde'),
    ('seg_1B55_05.asm', '31CD', 'add word ptr [0xd1d8], ax'),
    ('seg_1B55_05.asm', '31D1', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1B55_05.asm', '31D5', 'je 0x31da'),
    ('seg_1B55_05.asm', '31D7', 'jmp 0x3151'),
    ('seg_1B55_05.asm', '31DA', 'mov ax, word ptr [0xd1d4]'),
    ('seg_1B55_05.asm', '31DD', 'xor dx, dx'),
    ('seg_1B55_05.asm', '31DF', 'mov cx, 0xb'),
    ('seg_1B55_05.asm', '31E2', 'div cx'),
    ('seg_1B55_05.asm', '31E4', 'mov word ptr [0xd1d4], ax'),
    ('seg_1B55_05.asm', '31E7', 'mov ax, word ptr [0xd1d6]'),
    ('seg_1B55_05.asm', '31EA', 'xor dx, dx'),
    ('seg_1B55_05.asm', '31EC', 'mov cx, 0xb'),
    ('seg_1B55_05.asm', '31EF', 'div cx'),
    ('seg_1B55_05.asm', '31F1', 'mov word ptr [0xd1d6], ax'),
    ('seg_1B55_05.asm', '31F4', 'mov ax, word ptr [0xd1da]'),
    ('seg_1B55_05.asm', '31F7', 'xor dx, dx'),
    ('seg_1B55_05.asm', '31F9', 'mov cx, 0xb'),
    ('seg_1B55_05.asm', '31FC', 'div cx'),
    ('seg_1B55_05.asm', '31FE', 'mov word ptr [0xd1da], ax'),
    ('seg_1B55_05.asm', '3201', 'mov ax, word ptr [0xd1d8]'),
    ('seg_1B55_05.asm', '3204', 'xor dx, dx'),
    ('seg_1B55_05.asm', '3206', 'mov cx, 0xb'),
    ('seg_1B55_05.asm', '3209', 'div cx'),
    ('seg_1B55_05.asm', '320B', 'mov word ptr [0xd1d8], ax'),
    ('seg_1B55_05.asm', '320E', 'cmp word ptr [0xd1d4], 1'),
    ('seg_1B55_05.asm', '3213', 'jae 0x321b'),
    ('seg_1B55_05.asm', '3215', 'mov word ptr [0xd1d4], 1'),
    ('seg_1B55_05.asm', '321B', 'leave'),
    ('seg_1B55_05.asm', '321C', 'retf 2'),
    ('seg_1B55_05.asm', '321F', 'enter 0xa, 0'),
    ('seg_1B55_05.asm', '3223', 'push word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '3226', 'push 1'),
    ('seg_1B55_05.asm', '3228', 'push 0'),
    ('seg_1B55_05.asm', '322A', 'push cs'),
    ('seg_1B55_05.asm', '322B', 'call 0x50eb'),
    ('seg_1B55_05.asm', '322E', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_05.asm', '3233', 'jmp 0x3238'),
    ('seg_1B55_05.asm', '3235', 'inc word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3238', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '323B', 'shl di, 2'),
    ('seg_1B55_05.asm', '323E', 'mov ax, word ptr [di - 0x298a]'),
    ('seg_1B55_05.asm', '3242', 'shr ax, 2'),
    ('seg_1B55_05.asm', '3245', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3248', 'shl di, 2'),
    ('seg_1B55_05.asm', '324B', 'mov word ptr [di - 0x298a], ax'),
    ('seg_1B55_05.asm', '324F', 'cmp word ptr [bp - 2], 3'),
    ('seg_1B55_05.asm', '3253', 'jne 0x3235'),
    ('seg_1B55_05.asm', '3255', 'xor ax, ax'),
    ('seg_1B55_05.asm', '3257', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_05.asm', '325A', 'jmp 0x325f'),
    ('seg_1B55_05.asm', '325C', 'inc word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '325F', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3262', 'shl di, 2'),
    ('seg_1B55_05.asm', '3265', 'cmp word ptr [di - 0x298a], 0x100'),
    ('seg_1B55_05.asm', '326B', 'jbe 0x3279'),
    ('seg_1B55_05.asm', '326D', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3270', 'shl di, 2'),
    ('seg_1B55_05.asm', '3273', 'mov word ptr [di - 0x298a], 0x100'),
    ('seg_1B55_05.asm', '3279', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '327C', 'add ax, 9'),
    ('seg_1B55_05.asm', '327F', 'push ax'),
    ('seg_1B55_05.asm', '3280', 'push 0x27'),
    ('seg_1B55_05.asm', '3282', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3285', 'shl di, 2'),
    ('seg_1B55_05.asm', '3288', 'mov ax, word ptr [di - 0x298a]'),
    ('seg_1B55_05.asm', '328C', 'shr ax, 4'),
    ('seg_1B55_05.asm', '328F', 'push ax'),
    ('seg_1B55_05.asm', '3290', 'call far 232A:0203'),
    ('seg_1B55_05.asm', '3295', 'cmp word ptr [bp - 2], 3'),
    ('seg_1B55_05.asm', '3299', 'jne 0x325c'),
    ('seg_1B55_05.asm', '329B', 'xor ax, ax'),
    ('seg_1B55_05.asm', '329D', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_05.asm', '32A0', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_05.asm', '32A3', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_05.asm', '32A8', 'jmp 0x32ad'),
    ('seg_1B55_05.asm', '32AA', 'inc word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '32AD', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_05.asm', '32B1', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_05.asm', '32B5', 'add di, ax'),
    ('seg_1B55_05.asm', '32B7', 'add di, 0xffc2'),
    ('seg_1B55_05.asm', '32BB', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_05.asm', '32BE', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_05.asm', '32C1', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '32C4', 'shl ax, 1'),
    ('seg_1B55_05.asm', '32C6', 'add di, ax'),
    ('seg_1B55_05.asm', '32C8', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1B55_05.asm', '32CD', 'je 0x3305'),
    ('seg_1B55_05.asm', '32CF', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '32D2', 'shl ax, 1'),
    ('seg_1B55_05.asm', '32D4', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_05.asm', '32D7', 'add di, ax'),
    ('seg_1B55_05.asm', '32D9', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_05.asm', '32DD', 'shl ax, 3'),
    ('seg_1B55_05.asm', '32E0', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_05.asm', '32E4', 'add di, ax'),
    ('seg_1B55_05.asm', '32E6', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_1B55_05.asm', '32EB', 'jbe 0x3305'),
    ('seg_1B55_05.asm', '32ED', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '32F0', 'shl ax, 1'),
    ('seg_1B55_05.asm', '32F2', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_05.asm', '32F5', 'add di, ax'),
    ('seg_1B55_05.asm', '32F7', 'push word ptr es:[di - 2]'),
    ('seg_1B55_05.asm', '32FB', 'push cs'),
    ('seg_1B55_05.asm', '32FC', 'call 0x485d'),
    ('seg_1B55_05.asm', '32FF', 'add word ptr [bp - 6], ax'),
    ('seg_1B55_05.asm', '3302', 'adc word ptr [bp - 4], dx'),
    ('seg_1B55_05.asm', '3305', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1B55_05.asm', '3309', 'jne 0x32aa'),
    ('seg_1B55_05.asm', '330B', 'mov word ptr [0xdd64], 0x70'),
    ('seg_1B55_05.asm', '3311', 'push word ptr [bp - 4]'),
    ('seg_1B55_05.asm', '3314', 'push word ptr [bp - 6]'),
    ('seg_1B55_05.asm', '3317', 'push 0xe'),
    ('seg_1B55_05.asm', '3319', 'push 0x36'),
    ('seg_1B55_05.asm', '331B', 'push cs'),
    ('seg_1B55_05.asm', '331C', 'call 0x101e'),
    ('seg_1B55_05.asm', '331F', 'leave'),
    ('seg_1B55_05.asm', '3320', 'retf 2'),
    ('seg_1B55_05.asm', '3323', 'enter 0x106, 0'),
    ('seg_1B55_05.asm', '3327', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_05.asm', '332B', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_05.asm', '332F', 'add di, ax'),
    ('seg_1B55_05.asm', '3331', 'add di, 0xffc2'),
    ('seg_1B55_05.asm', '3335', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_05.asm', '3338', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_05.asm', '333B', 'mov byte ptr [0xd90], 3'),
    ('seg_1B55_05.asm', '3340', 'mov di, 0x3b82'),
    ('seg_1B55_05.asm', '3343', 'push ds'),
    ('seg_1B55_05.asm', '3344', 'push di'),
    ('seg_1B55_05.asm', '3345', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3348', 'push ds'),
    ('seg_1B55_05.asm', '3349', 'push di'),
    ('seg_1B55_05.asm', '334A', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '334F', 'push word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '3352', 'push 1'),
    ('seg_1B55_05.asm', '3354', 'push 0x17'),
    ('seg_1B55_05.asm', '3356', 'push cs'),
    ('seg_1B55_05.asm', '3357', 'call 0xee3'),
    ('seg_1B55_05.asm', '335A', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_05.asm', '335F', 'jmp 0x3364'),
    ('seg_1B55_05.asm', '3361', 'inc word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3364', 'push word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '3367', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '336A', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_1B55_05.asm', '336E', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3370', 'push ax'),
    ('seg_1B55_05.asm', '3371', 'call far 24BC:0259'),
    ('seg_1B55_05.asm', '3376', 'cwde'),
    ('seg_1B55_05.asm', '3377', 'shl ax, 4'),
    ('seg_1B55_05.asm', '337A', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '337D', 'shl di, 5'),
    ('seg_1B55_05.asm', '3380', 'add di, ax'),
    ('seg_1B55_05.asm', '3382', 'add di, 0x85e8'),
    ('seg_1B55_05.asm', '3386', 'push ds'),
    ('seg_1B55_05.asm', '3387', 'push di'),
    ('seg_1B55_05.asm', '3388', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '338B', 'add ax, 0xf'),
    ('seg_1B55_05.asm', '338E', 'push ax'),
    ('seg_1B55_05.asm', '338F', 'push 0x35'),
    ('seg_1B55_05.asm', '3391', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3394', 'push ds'),
    ('seg_1B55_05.asm', '3395', 'push di'),
    ('seg_1B55_05.asm', '3396', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '339B', 'cmp word ptr [bp - 2], 8'),
    ('seg_1B55_05.asm', '339F', 'jne 0x3361'),
    ('seg_1B55_05.asm', '33A1', 'lea di, [bp - 0x106]'),
    ('seg_1B55_05.asm', '33A5', 'push ss'),
    ('seg_1B55_05.asm', '33A6', 'push di'),
    ('seg_1B55_05.asm', '33A7', 'push word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '33AA', 'push cs'),
    ('seg_1B55_05.asm', '33AB', 'call 0x10af'),
    ('seg_1B55_05.asm', '33AE', 'push 2'),
    ('seg_1B55_05.asm', '33B0', 'push 0x35'),
    ('seg_1B55_05.asm', '33B2', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '33B5', 'push ds'),
    ('seg_1B55_05.asm', '33B6', 'push di'),
    ('seg_1B55_05.asm', '33B7', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '33BC', 'push word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '33BF', 'push cs'),
    ('seg_1B55_05.asm', '33C0', 'call 0x311e'),
    ('seg_1B55_05.asm', '33C3', 'mov di, word ptr [0xd1d4]'),
    ('seg_1B55_05.asm', '33C7', 'mov al, byte ptr [di - 0x6ca5]'),
    ('seg_1B55_05.asm', '33CB', 'xor ah, ah'),
    ('seg_1B55_05.asm', '33CD', 'mov di, ax'),
    ('seg_1B55_05.asm', '33CF', 'shl di, 4'),
    ('seg_1B55_05.asm', '33D2', 'add di, 0x8a0c'),
    ('seg_1B55_05.asm', '33D6', 'push ds'),
    ('seg_1B55_05.asm', '33D7', 'push di'),
    ('seg_1B55_05.asm', '33D8', 'push 4'),
    ('seg_1B55_05.asm', '33DA', 'push 0x35'),
    ('seg_1B55_05.asm', '33DC', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '33DF', 'push ds'),
    ('seg_1B55_05.asm', '33E0', 'push di'),
    ('seg_1B55_05.asm', '33E1', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '33E6', 'mov di, word ptr [0xd1d6]'),
    ('seg_1B55_05.asm', '33EA', 'mov al, byte ptr [di - 0x6c60]'),
    ('seg_1B55_05.asm', '33EE', 'xor ah, ah'),
    ('seg_1B55_05.asm', '33F0', 'mov di, ax'),
    ('seg_1B55_05.asm', '33F2', 'shl di, 4'),
    ('seg_1B55_05.asm', '33F5', 'add di, 0x8a0c'),
    ('seg_1B55_05.asm', '33F9', 'push ds'),
    ('seg_1B55_05.asm', '33FA', 'push di'),
    ('seg_1B55_05.asm', '33FB', 'push 5'),
    ('seg_1B55_05.asm', '33FD', 'push 0x35'),
    ('seg_1B55_05.asm', '33FF', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3402', 'push ds'),
    ('seg_1B55_05.asm', '3403', 'push di'),
    ('seg_1B55_05.asm', '3404', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '3409', 'mov di, word ptr [0xd1d8]'),
    ('seg_1B55_05.asm', '340D', 'mov al, byte ptr [di - 0x6c3e]'),
    ('seg_1B55_05.asm', '3411', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3413', 'mov di, ax'),
    ('seg_1B55_05.asm', '3415', 'shl di, 4'),
    ('seg_1B55_05.asm', '3418', 'add di, 0x8a0c'),
    ('seg_1B55_05.asm', '341C', 'push ds'),
    ('seg_1B55_05.asm', '341D', 'push di'),
    ('seg_1B55_05.asm', '341E', 'push 6'),
    ('seg_1B55_05.asm', '3420', 'push 0x35'),
    ('seg_1B55_05.asm', '3422', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3425', 'push ds'),
    ('seg_1B55_05.asm', '3426', 'push di'),
    ('seg_1B55_05.asm', '3427', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '342C', 'mov di, word ptr [0xd1da]'),
    ('seg_1B55_05.asm', '3430', 'mov al, byte ptr [di - 0x6c84]'),
    ('seg_1B55_05.asm', '3434', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3436', 'mov di, ax'),
    ('seg_1B55_05.asm', '3438', 'shl di, 4'),
    ('seg_1B55_05.asm', '343B', 'add di, 0x8a0c'),
    ('seg_1B55_05.asm', '343F', 'push ds'),
    ('seg_1B55_05.asm', '3440', 'push di'),
    ('seg_1B55_05.asm', '3441', 'push 7'),
    ('seg_1B55_05.asm', '3443', 'push 0x35'),
    ('seg_1B55_05.asm', '3445', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3448', 'push ds'),
    ('seg_1B55_05.asm', '3449', 'push di'),
    ('seg_1B55_05.asm', '344A', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '344F', 'push word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '3452', 'push cs'),
    ('seg_1B55_05.asm', '3453', 'call 0x321f'),
    ('seg_1B55_05.asm', '3456', 'leave'),
    ('seg_1B55_05.asm', '3457', 'retf 2'),
    ('seg_1B55_05.asm', '345A', 'push bp'),
    ('seg_1B55_05.asm', '345B', 'mov bp, sp'),
    ('seg_1B55_05.asm', '345D', 'mov di, 0x132e'),
    ('seg_1B55_05.asm', '3460', 'push ds'),
    ('seg_1B55_05.asm', '3461', 'push di'),
    ('seg_1B55_05.asm', '3462', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3465', 'push ds'),
    ('seg_1B55_05.asm', '3466', 'push di'),
    ('seg_1B55_05.asm', '3467', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '346C', 'mov di, 0x6346'),
    ('seg_1B55_05.asm', '346F', 'push ds'),
    ('seg_1B55_05.asm', '3470', 'push di'),
    ('seg_1B55_05.asm', '3471', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3474', 'push ds'),
    ('seg_1B55_05.asm', '3475', 'push di'),
    ('seg_1B55_05.asm', '3476', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '347B', 'cmp byte ptr [0xd90], 1'),
    ('seg_1B55_05.asm', '3480', 'jne 0x348f'),
    ('seg_1B55_05.asm', '3482', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3485', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_05.asm', '3488', 'push ax'),
    ('seg_1B55_05.asm', '3489', 'push cs'),
    ('seg_1B55_05.asm', '348A', 'call 0x2efa'),
    ('seg_1B55_05.asm', '348D', 'jmp 0x34ad'),
    ('seg_1B55_05.asm', '348F', 'cmp byte ptr [0xd90], 2'),
    ('seg_1B55_05.asm', '3494', 'jne 0x349f'),
    ('seg_1B55_05.asm', '3496', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3499', 'push cs'),
    ('seg_1B55_05.asm', '349A', 'call 0x1f46'),
    ('seg_1B55_05.asm', '349D', 'jmp 0x34ad'),
    ('seg_1B55_05.asm', '349F', 'cmp byte ptr [0xd90], 3'),
    ('seg_1B55_05.asm', '34A4', 'jne 0x34ad'),
    ('seg_1B55_05.asm', '34A6', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '34A9', 'push cs'),
    ('seg_1B55_05.asm', '34AA', 'call 0x3323'),
    ('seg_1B55_05.asm', '34AD', 'leave'),
    ('seg_1B55_05.asm', '34AE', 'retf 4'),
    ('seg_24BC_01.asm', '0259', 'enter 2, 0'),
    ('seg_24BC_01.asm', '025D', 'mov ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0260', 'dec ax'),
    ('seg_24BC_01.asm', '0261', 'mov dx, ax'),
    ('seg_24BC_01.asm', '0263', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0266', 'mov cx, dx'),
    ('seg_24BC_01.asm', '0268', 'shr ax, cl'),
    ('seg_24BC_01.asm', '026A', 'and ax, 1'),
    ('seg_24BC_01.asm', '026D', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_01.asm', '0270', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_01.asm', '0273', 'leave'),
    ('seg_24BC_01.asm', '0274', 'retf 4'),
    ('seg_232A_01.asm', '0203', 'push bp'),
    ('seg_232A_01.asm', '0204', 'mov bp, sp'),
    ('seg_232A_01.asm', '0206', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_01.asm', '0209', 'shl ax, 1'),
    ('seg_232A_01.asm', '020B', 'mov dx, ax'),
    ('seg_232A_01.asm', '020D', 'imul ax, word ptr [bp + 0xa], 0xa0'),
    ('seg_232A_01.asm', '0212', 'les di, ptr [0xdd5c]'),
    ('seg_232A_01.asm', '0216', 'add di, ax'),
    ('seg_232A_01.asm', '0218', 'add di, dx'),
    ('seg_232A_01.asm', '021A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '021E', 'push es'),
    ('seg_232A_01.asm', '021F', 'push di'),
    ('seg_232A_01.asm', '0220', 'push 0x70'),
    ('seg_232A_01.asm', '0222', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '0225', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '022A', 'leave'),
    ('seg_232A_01.asm', '022B', 'retf 6'),
    ('seg_24BC_01.asm', '034B', 'push bp'),
    ('seg_24BC_01.asm', '034C', 'mov bp, sp'),
    ('seg_24BC_01.asm', '034E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_01.asm', '0352', 'jbe 0x369'),
    ('seg_24BC_01.asm', '0354', 'push ds'),
    ('seg_24BC_01.asm', '0355', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0359', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '035D', 'mov cx, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0361', 'cld'),
    ('seg_24BC_01.asm', '0362', 'jcxz 0x368'),
    ('seg_24BC_01.asm', '0364', 'inc di'),
    ('seg_24BC_01.asm', '0365', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0366', 'loop 0x364'),
    ('seg_24BC_01.asm', '0368', 'pop ds'),
    ('seg_24BC_01.asm', '0369', 'leave'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


PSTR_LINE = re.compile(r"^([0-9A-F]{4})\s+pstr (.*)$")
DB_LINE = re.compile(r"^([0-9A-F]{4})\s+db 01 ([0-9A-F]{2})\b")      # a string of one letter is listed as bytes


def string_errors():
    cache, errs = {}, []
    for name, addr, text in STRINGS:
        if name not in cache:
            found = {}
            for line in (CODE / name).read_text().splitlines():
                m = PSTR_LINE.match(line)
                if m:
                    found[m.group(1)] = ast.literal_eval(m.group(2))
                m = DB_LINE.match(line)
                if m:
                    found[m.group(1)] = chr(int(m.group(2), 16))
            cache[name] = found
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: string {text!r}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model: the values and the drawing

DASH = {int(addr, 16): text for _, addr, text in STRINGS}[0x10AD]      # the separator of the formation
ROWS = 24                            # the panel's rows: the stored screen DS:3B82 fills the rows 1 ... 24
FIRST, LAST = 21, 55                 # its columns: the frame stands on the columns 21 and 55
FIELD = 15                           # the dashed field DS:0F10
CLUB = (1, 23)                       # 3354: 0EE3(club, 1, 0x17)
FORMATION = (2, 53)                  # 33B0: 0283 right-aligned on the column 0x35
RIGHT = 53                           # 33DA, 3424, 3443: the same column for the words and for the tactics
TEXT = 15                            # the longest text: a 16-byte string of DS:8A0C or DS:85E8 has 15 letters; the labels of the stored screen end before the cell RIGHT - TEXT
WORD_ROWS = (4, 5, 6, 7)             # 33D8: 4, 33FB: 5, 341E: 6, 3441: 7
ORDER = ('confidence', 'fitness', 'energy', 'hardness')      # the words' order by row: D1D4, D1D6, D1D8, D1DA
WORD_TABLES = {'confidence': 0x935B, 'fitness': 0x93A0, 'energy': 0x93C2, 'hardness': 0x937C}     # the byte table each average indexes (33C7, 33E6, 3409, 342C)
INDEXES = {'confidence': (1, 33), 'fitness': (0, 34), 'energy': (0, 34), 'hardness': (0, 36)}      # the indexes each table has: the next table's address less its own; the confidence is 1 ... 32 (3215, the cap 318F)
VALUE = (14, 54)                     # 3317: 101E(value, 0xE, 0x36): the digits from the column 54 leftwards, two cells a digit
TACTIC_ROW = 15                      # 338B: the row 0xF + k, k = 1 ... 8
TACTICS = 8
TACTIC_TEXT = 0x85E8                 # 3382: DS:85E8 + 32 k + 16 bit
TACTICS_AT = 0x39                    # 336A: the byte of the club's record
GROUP_BASE = 0xF22                   # 110E: the group of the position p8[6]
GROUPS = (1, 2, 3)                   # 1116: [bp + group - 4]: the groups 1, 2, 3 are the three counters, drawn in this order
FIRST_TEAM = 11                      # 10D9, 3154, 32AD: the first eleven words of the club's record
DIVISOR = 11                         # 31DF ...: the averages
CAP = 0x20                           # 318F: the confidence is at most 32
ADULT = 0x11                         # 32E6: the team value counts the players older than 17
CLUB_RECORD = 62                     # 3327: the club's record, 0x3E bytes


def s8(b):
    return b - 256 if b > 127 else b


Panel = collections.namedtuple('Panel', 'club formation words value tactics')      # the words in the order of ORDER, the tactics byte
Place = collections.namedtuple('Place', 'pid p8 p15')


def word(table, index):
    """The word of an average: the byte of the table at the index, then DS:8A0C + 16 of it (T215)."""
    return T215.word(DS[WORD_TABLES[table] + index])


def tactic(k, bit):
    """The text of the tactic k (1 ... 8): the bit 0 or 1 of the byte."""
    return T215.pstr(TACTIC_TEXT + 32 * k + 16 * bit)


def tactic_bit(byte, k):
    """24BC:0259(k, byte): the bit k - 1 of the byte."""
    return byte >> (k - 1) & 1


def unavailable(place):
    """1B55:4F89 (T216): the id 0, or the energy below 1, or one of the bits 2, 3, 6, 8 of p15[0xB]."""
    return T216.unavailable(dict(pid=place.pid, p15=place.p15))


def formation(places, skip=True, groups=GROUPS):
    """1B55:10AF: a counter for each group of the places which are not unavailable; the groups of `groups` joined by the dash (0B6D with the limit 10 never cuts: the longest is `11-11-11`)."""
    count = collections.Counter(DS[GROUP_BASE + p.p8[6]] for p in places if not (skip and unavailable(p)))
    return DASH.join(str(count[g]) for g in groups)


def averages(places, skip=True, cap=CAP, divisor=DIVISOR, hardness=T215.hardness):
    """1B55:311E: the four sums over the places which are not unavailable, each a 16-bit word, each divided by 11 (unsigned); the confidence is at least 1.
    The confidence is the signed minimum of p15[6] and 32, the fitness p15[7] (signed), the hardness 4E0C, the energy p15[8] (signed). The test of the fitness (319D: p15[8] above 0, signed) is always true here:
    a place with the energy below 1 is unavailable (4F89) and was skipped before it."""
    s = dict.fromkeys(ORDER, 0)
    for p in places:
        if skip and unavailable(p):
            continue
        s['confidence'] += min(s8(p.p15[6]), cap)
        s['fitness'] += s8(p.p15[7])
        s['hardness'] += hardness(p.p8)
        s['energy'] += s8(p.p15[8])
    avg = {k: (v & 0xFFFF) // divisor for k, v in s.items()}
    avg['confidence'] = max(avg['confidence'], 1)
    return avg


def team_value(places, values, age=ADULT):
    """1B55:321F: the sum of 485D over the places with an id and an age above 17."""
    return sum(values[p.pid] for p in places if p.pid and p.p8[1] > age)


def panel_of(club, places, values, tactics, **reading):
    """The values the routine shows for a club: its name, the formation, the words of the four averages, the team value and the tactics byte. `reading` changes one reading of the routine (the controls)."""
    avg = averages(places, **{k: v for k, v in reading.items() if k in ('skip', 'cap', 'divisor', 'hardness')})
    words = tuple(word(k, avg[k]) for k in ORDER)
    return Panel(club, formation(places, **{k: v for k, v in reading.items() if k in ('skip', 'groups')}), words,
                 team_value(places, values, **{k: v for k, v in reading.items() if k == 'age'}), tactics)


def draw_number(cv, row, col, n):
    """1B55:101E (F218 item 4): the digits of 0F95 from the column, two cells a digit; a comma goes in the cell to the right of the next digit's column, which is not moved."""
    for ch in T221.group(str(n))[::-1]:
        comma = ch == ','
        cv.left(row, col + comma, ch)
        if not comma:
            col -= 2


def draw(p, reverse=False):
    """1B55:3323: the stored screen DS:3B82 decoded by 232A:052F, the club's field, the eight tactics, the formation, the four words and the team value."""
    cv = T221.Canvas(T221.template(0x3B82))
    T227.field(cv, *CLUB, p.club)
    for k in range(1, TACTICS + 1):
        cv.right(TACTIC_ROW + k, RIGHT, tactic(k, tactic_bit(p.tactics, TACTICS + 1 - k if reverse else k)))
    cv.right(*FORMATION, p.formation)
    for row, w in zip(WORD_ROWS, p.words):
        cv.right(row, RIGHT, w)
    draw_number(cv, *VALUE, p.value)
    return cv.lines()


# ---------------------------------------------------------------- the screens

def cells(rows, row, first, last):
    return rows[row - 1][first - 1:last]


def read_value(rows):
    """The digits of the team value, read as 101E writes them: from the column 54 leftwards, two cells a digit (F218 item 4); the commas stand in the cells between and are not read (the drawing checks them)."""
    row, text, col = rows[VALUE[0] - 1], '', VALUE[1]
    while row[col - 1].isdigit():
        text = row[col - 1] + text
        col -= 2
    return int(text) if text else None


def read(text):
    """The panel's values read off its rows 1 ... 24, columns 21 ... 55 (the cells of the screen's own rows): a value the panel does not show is None."""
    rows = [l.ljust(SCREEN_COLS) for l in text.split('\n')]
    texts = {}
    for k in range(1, TACTICS + 1):
        shown = cells(rows, TACTIC_ROW + k, RIGHT - TEXT + 1, RIGHT).strip()
        texts[k] = [b for b in (0, 1) if tactic(k, b) == shown]
    tactics = None if any(not v for v in texts.values()) else sum(v[0] << (k - 1) for k, v in texts.items())
    return Panel(cells(rows, CLUB[0], CLUB[1], CLUB[1] + FIELD - 1).rstrip().rstrip('-').rstrip(), cells(rows, FORMATION[0], RIGHT - TEXT + 1, RIGHT).strip(),
                 tuple(cells(rows, r, RIGHT - TEXT + 1, RIGHT).strip() for r in WORD_ROWS), read_value(rows), tactics)


SCREEN_ROWS, SCREEN_COLS = 25, 80


def blank(line):
    """The cells of the panel's columns of a screen row, the others blank."""
    return (' ' * (FIRST - 1) + line.ljust(SCREEN_COLS)[FIRST - 1:LAST]).rstrip()


def corpus_panels():
    """({the panel (the rows 1 ... 24, the columns 21 ... 55 by text): [the first record, the number of records]}, {the money of the left panel: {(its club, the panel)}},
    the records of another view of the panel on the main screen, the records of the panel beside another left panel (the match screens), the records with a dialog over the left panel)."""
    seen, pairs, other, beside = {}, collections.defaultdict(set), 0, 0
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'FIRST TEAM AVERAGES' not in raw and 'NEXT OPPONENTS' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != SCREEN_ROWS:
            continue
        main = lines[11].startswith('│ NEXT OPPONENTS  │')
        if not lines[2][FIRST - 1:].startswith('├─FIRST TEAM AVERAGES'):
            other += main
            continue
        key = '\n'.join(blank(l) for l in lines[:ROWS])
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
        if not main:
            beside += 1
            continue
        left = T227.read('\n'.join(l.ljust(T227.COLS)[:T227.WIDTH].rstrip() for l in lines[:T227.PANEL_ROWS]))
        pairs[left.money].add((left.club, key))
    return seen, pairs, other, beside


def differences(text):
    """The rows where the panel is not what the routine draws from the values it shows: [(the row, what is drawn, what the screen has)]; the panel which does not read is one difference."""
    p = read(text)
    if p.value is None or p.tactics is None:
        return [(0, 'a value', 'unreadable')]
    drawn = [blank(l) for l in draw(p)[:ROWS]]
    return [(r, a, b) for r, (a, b) in enumerate(zip(drawn, text.split('\n')), 1) if a != b]


def explain(text):
    """What disagrees between the panel and the drawing (empty when nothing)."""
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


def words_of(table):
    return {word(table, i) for i in range(*INDEXES[table])}


def panel_rules(p):
    """The rules of a panel's values: [what]."""
    errs = []
    m = re.fullmatch(r'(\d+)-(\d+)-(\d+)', p.formation)
    if not m or sum(map(int, m.groups())) > FIRST_TEAM:
        errs.append('the formation')
    errs += [f'the word of the {k}' for k, w in zip(ORDER, p.words) if w not in words_of(k)]
    if p.value % 1000:
        errs.append('the value is not a multiple of 1000')
    return errs


def invariants(panels, pairs):
    bad, counts = [], collections.Counter()
    for text, (f, n) in panels.items():
        errs = explain(text)
        if not errs:
            errs = panel_rules(read(text))
        if errs:
            bad.append((f, errs[0]))
    for money, group in pairs.items():
        bad += [(money, 'the title is not the left panel\'s club') for club, text in group if read(text).club != club]
    if bad:
        return {}, bad
    ps = [read(t) for t in panels]
    counts['panels'] = len(panels)
    counts['records'] = sum(n for _, n in panels.values())
    counts['clubs'] = len({p.club for p in ps})
    counts['formations'] = len({p.formation for p in ps})
    counts['tactics bytes'] = len({p.tactics for p in ps})
    counts['team values'] = len({p.value for p in ps})
    counts['panels with a team value of 8 digits or more'] = sum(p.value >= 10 ** 7 for p in ps)
    for i, k in enumerate(ORDER):
        counts[f'words of the {k}'] = len({p.words[i] for p in ps})
    counts['screens of the left panels paired'] = sum(len(g) for g in pairs.values())
    return dict(sorted(counts.items())), bad


# ---------------------------------------------------------------- the states

def blocks():
    if not T225.BLOCKS:
        T225._offsets()
    return T225.BLOCKS


def squad_of(im, club, tactics_at=TACTICS_AT):
    """The club's first team in a saved game: ([Place of the eleven words of the club's record], {the id: 485D of the player}, the byte of the tactics)."""
    img, B = im.img, blocks()
    rec = B['[DS:D7C2]'] + CLUB_RECORD * (club - 1)
    places = []
    for k in range(FIRST_TEAM):
        pid = img[rec + 2 * k] | img[rec + 2 * k + 1] << 8
        places.append(Place(pid, bytes(img[B['[DS:D7BA]'] + 8 * pid:][:8]), bytes(img[B['[DS:D7BE]'] + 15 * pid:][:15])))
    return places, {p.pid: T213.value_of(img, p.pid) for p in places if p.pid}, img[rec + tactics_at]


def states():
    return T227.states()


def explained(states_, pairs, **reading):
    """[(the name of the state, the drawing is the committed panel of its money)] with the readings changed by `reading`."""
    out = []
    for name, im, _ in states_:
        f = T227.facts(im)
        places, values, tactics = squad_of(im, f.club, **{k: v for k, v in reading.items() if k == 'tactics_at'})
        out.append((name, any([blank(l) for l in draw(panel_of(club, places, values, tactics, **reading), reverse=reading.get('reverse', False))[:ROWS]] == text.split('\n')
                              for club, text in pairs.get(f.money, ()))))
    return out


CONTROLS = {        # a changed reading of the routine: the same data must refuse it
    'the unavailable players counted': dict(skip=False),
    'the confidence capped at 31': dict(cap=31),
    'the averages over ten places': dict(divisor=10),
    'the formation read attack first': dict(groups=(3, 2, 1)),
    'the tactics in the opposite order': dict(reverse=True),
    'the tactics byte at +0x38': dict(tactics_at=0x38),
    'the hardness as the byte p8[5]': dict(hardness=lambda p8: p8[5]),
}
UNWITNESSED = {     # a changed reading no saved game can refuse (counted, not required)
    'the team value from the age 17': dict(age=0x10),
    'the team value from the age 19': dict(age=0x12),
}


def outside(avg):
    """The averages whose index is not one of its table's (INDEXES)."""
    return [k for k in ORDER if not INDEXES[k][0] <= avg[k] < INDEXES[k][1]]


def place_counts(places):
    """What the places of a first team show the branches of the routine."""
    c = collections.Counter()
    c['places'] += len(places)
    c['places without a player'] += sum(not q.pid for q in places)
    c['places of an unavailable player'] += sum(unavailable(q) for q in places)
    c['places of a player at the cap of the confidence'] += sum(s8(q.p15[6]) >= CAP for q in places)
    c['places of a player of the age 17 or less'] += sum(bool(q.pid) and q.p8[1] <= ADULT for q in places)
    c['places of an available player with a negative fitness'] += sum(not unavailable(q) and s8(q.p15[7]) < 0 for q in places)
    return c


def survey(states_):
    """Every club of every saved game: the panel's values obey the rules; the places the branches of the routine see."""
    c, bad = collections.Counter(), []
    for name, im, sha in states_:
        for club in range(1, T225.CLUBS + 1):
            places, values, tactics = squad_of(im, club)
            p = panel_of(f'club {club}', places, values, tactics)
            c['clubs'] += 1
            bad += [f'{name} club {club}: {e}' for e in panel_rules(p)]
            bad += [f'{name} club {club}: the index of the {k}' for k in outside(averages(places))]
            c.update(place_counts(places))
    return dict(sorted(c.items())), bad


def state_counts(panels, pairs):
    """The counts of the saved games (empty when .cache has none) and what contradicts the rules: [what]."""
    sts = states()
    if not sts:
        return {}, []
    bad, c = [], collections.Counter()
    base = explained(sts, pairs)
    c['saved games'] = len(sts)
    c['saved games drawn as the committed panel'] = sum(ok for _, ok in base)
    bad += [f'{name}: not the committed panel' for name, ok in base if not ok]
    for key, reading in CONTROLS.items():
        n = sum(ok for _, ok in explained(sts, pairs, **dict(reading)))
        c[f'saved games drawn as the committed panel with {key}'] = n
        if n >= c['saved games drawn as the committed panel']:
            bad.append(f'control not refused: {key}')
    for key, reading in UNWITNESSED.items():
        c[f'saved games drawn as the committed panel with {key}'] = sum(ok for _, ok in explained(sts, pairs, **dict(reading)))
    s, errs = survey(sts)
    c.update({f'survey: {k}': v for k, v in s.items()})
    bad += errs
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + string_errors() + table_errors()
    if errs:
        raise SystemExit('T228 FAILED (listing, strings or tables):\n  ' + '\n  '.join(errs))
    print(f'T228 listing ok: {len(CITED)} cited instructions, {len(STRINGS)} string, the {len(TABLE_SHAS)} tables')
    panels, pairs, other, beside = corpus_panels()
    counts, bad = invariants(panels, pairs)
    if bad:
        raise SystemExit(f'T228 FAILED: the committed panels contradict the rules: {bad[:5]} ({len(bad)})')
    counts['records of another view of the panel'] = other
    counts['records of the panel beside another left panel'] = beside
    print(f'T228 screens ok: {len(panels)} distinct panels of {counts["records"]} records, every one drawn exactly by the routine; {counts}')
    state, bad = state_counts(panels, pairs)
    if bad:
        raise SystemExit(f'T228 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T228 states ok: {state}')
    else:
        print('T228 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T228 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T228 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T228', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
