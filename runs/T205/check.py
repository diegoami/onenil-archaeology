#!/usr/bin/env python3
"""T205: the income and maintenance rows of the weekly statement: TV and radio (06E8:0278), sponsorship (0596), ground maintenance (04DB with 1B55:2700)
and the league prize money (051B) (F202).

    python3 runs/T205/check.py --check       the listing and tables, the committed screens, then (with .cache) the saved season
    python3 runs/T205/check.py --record      write rows-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F202 cites are present.
2. The tables (committed, static/1-0-exe/data): the radio and TV chances `DS:02E2` and `DS:02E8` (one per division 0..4), the prize table `DS:02ED` (three
   places per division) and the sponsorship base `DS:02FE`.
3. The screens (committed, `runs/*/session-*/step-*.json`): the 61 distinct CASH FLOW statements the sessions captured: TV is 0 or 10000, radio 0 or 1000, a
   TV payment never comes without radio, sponsorship is 0 or `(48 + 17 - place) x 1000` for a place of 1 to 16, ground maintenance is 0 or 7750.
4. The season (private, .cache/saves; rule 14): in the ten saves the human club's TV and radio follow its calendar entry of the week (a cup week pays both, a
   friendly neither, a league week pays by chance), the ground maintenance is the stadium's thousands x 1000 / 4, the sponsorship is 0 in each of the weeks
   that are no multiple of 6, and each division's places `+0x36` are the numbers 1 to 16.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import glob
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


T204 = _load(204)
T202 = _load(202)
T201, T193, T189 = T202.T201, T202.T193, T202.T189
DS, GAME, HUMAN, cal = T189.DS, T189.GAME, T189.HUMAN, T201.cal
RECORD = HERE / 'rows-r0001.json'

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_01.asm', '0278', 'enter 0xa, 0'),
    ('seg_06E8_01.asm', '027C', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '0280', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '0284', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0286', 'imul ax, ax, 0x5e'),
    ('seg_06E8_01.asm', '0289', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '028D', 'add di, ax'),
    ('seg_06E8_01.asm', '028F', 'add di, 0xffa2'),
    ('seg_06E8_01.asm', '0293', 'mov word ptr [bp - 6], di'),
    ('seg_06E8_01.asm', '0296', 'mov word ptr [bp - 4], es'),
    ('seg_06E8_01.asm', '0299', 'xor ax, ax'),
    ('seg_06E8_01.asm', '029B', 'mov word ptr es:[di + 6], ax'),
    ('seg_06E8_01.asm', '029F', 'mov word ptr es:[di + 8], ax'),
    ('seg_06E8_01.asm', '02A3', 'xor ax, ax'),
    ('seg_06E8_01.asm', '02A5', 'mov word ptr es:[di + 0xa], ax'),
    ('seg_06E8_01.asm', '02A9', 'mov word ptr es:[di + 0xc], ax'),
    ('seg_06E8_01.asm', '02AD', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '02B1', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '02B5', 'xor ah, ah'),
    ('seg_06E8_01.asm', '02B7', 'mov di, ax'),
    ('seg_06E8_01.asm', '02B9', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '02BD', 'xor ah, ah'),
    ('seg_06E8_01.asm', '02BF', 'mov word ptr [bp - 2], ax'),
    ('seg_06E8_01.asm', '02C2', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '02C6', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '02C9', 'xor ah, ah'),
    ('seg_06E8_01.asm', '02CB', 'mov si, ax'),
    ('seg_06E8_01.asm', '02CD', 'shl ax, 1'),
    ('seg_06E8_01.asm', '02CF', 'add ax, si'),
    ('seg_06E8_01.asm', '02D1', 'mov dx, ax'),
    ('seg_06E8_01.asm', '02D3', 'imul ax, word ptr [bp - 2], 0xae'),
    ('seg_06E8_01.asm', '02D8', 'les di, ptr [0xd7ca]'),
    ('seg_06E8_01.asm', '02DC', 'add di, ax'),
    ('seg_06E8_01.asm', '02DE', 'add di, dx'),
    ('seg_06E8_01.asm', '02E0', 'add di, 0xff4f'),
    ('seg_06E8_01.asm', '02E4', 'mov word ptr [bp - 0xa], di'),
    ('seg_06E8_01.asm', '02E7', 'mov word ptr [bp - 8], es'),
    ('seg_06E8_01.asm', '02EA', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_01.asm', '02EF', 'je 0x2fc'),
    ('seg_06E8_01.asm', '02F1', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '02F4', 'cmp al, 1'),
    ('seg_06E8_01.asm', '02F6', 'jb 0x2ff'),
    ('seg_06E8_01.asm', '02F8', 'cmp al, 2'),
    ('seg_06E8_01.asm', '02FA', 'ja 0x2ff'),
    ('seg_06E8_01.asm', '02FC', 'jmp 0x37e'),
    ('seg_06E8_01.asm', '02FF', 'les di, ptr [bp - 0xa]'),
    ('seg_06E8_01.asm', '0302', 'cmp byte ptr es:[di], 0'),
    ('seg_06E8_01.asm', '0306', 'jne 0x329'),
    ('seg_06E8_01.asm', '0308', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_06E8_01.asm', '030C', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_01.asm', '0310', 'add di, ax'),
    ('seg_06E8_01.asm', '0312', 'mov al, byte ptr es:[di - 7]'),
    ('seg_06E8_01.asm', '0316', 'cwde'),
    ('seg_06E8_01.asm', '0317', 'mov di, ax'),
    ('seg_06E8_01.asm', '0319', 'mov al, byte ptr [di + 0x2e8]'),
    ('seg_06E8_01.asm', '031D', 'xor ah, ah'),
    ('seg_06E8_01.asm', '031F', 'push ax'),
    ('seg_06E8_01.asm', '0320', 'call far 24BC:0D1C'),
    ('seg_06E8_01.asm', '0325', 'or al, al'),
    ('seg_06E8_01.asm', '0327', 'je 0x338'),
    ('seg_06E8_01.asm', '0329', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '032C', 'mov word ptr es:[di + 6], 0x2710'),
    ('seg_06E8_01.asm', '0332', 'mov word ptr es:[di + 8], 0'),
    ('seg_06E8_01.asm', '0338', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '033B', 'mov ax, word ptr es:[di + 6]'),
    ('seg_06E8_01.asm', '033F', 'or ax, word ptr es:[di + 8]'),
    ('seg_06E8_01.asm', '0343', 'jne 0x36f'),
    ('seg_06E8_01.asm', '0345', 'les di, ptr [bp - 0xa]'),
    ('seg_06E8_01.asm', '0348', 'cmp byte ptr es:[di], 0'),
    ('seg_06E8_01.asm', '034C', 'jne 0x36f'),
    ('seg_06E8_01.asm', '034E', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_06E8_01.asm', '0352', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_01.asm', '0356', 'add di, ax'),
    ('seg_06E8_01.asm', '0358', 'mov al, byte ptr es:[di - 7]'),
    ('seg_06E8_01.asm', '035C', 'cwde'),
    ('seg_06E8_01.asm', '035D', 'mov di, ax'),
    ('seg_06E8_01.asm', '035F', 'mov al, byte ptr [di + 0x2e2]'),
    ('seg_06E8_01.asm', '0363', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0365', 'push ax'),
    ('seg_06E8_01.asm', '0366', 'call far 24BC:0D1C'),
    ('seg_06E8_01.asm', '036B', 'or al, al'),
    ('seg_06E8_01.asm', '036D', 'je 0x37e'),
    ('seg_06E8_01.asm', '036F', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0372', 'mov word ptr es:[di + 0xa], 0x3e8'),
    ('seg_06E8_01.asm', '0378', 'mov word ptr es:[di + 0xc], 0'),
    ('seg_06E8_01.asm', '037E', 'leave'),
    ('seg_06E8_01.asm', '037F', 'ret'),
    ('seg_06E8_01.asm', '04DB', 'enter 4, 0'),
    ('seg_06E8_01.asm', '04DF', 'imul ax, word ptr [bp + 4], 0x5e'),
    ('seg_06E8_01.asm', '04E3', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '04E7', 'add di, ax'),
    ('seg_06E8_01.asm', '04E9', 'add di, 0xffa2'),
    ('seg_06E8_01.asm', '04ED', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_01.asm', '04F0', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_01.asm', '04F3', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_01.asm', '04F6', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '04FA', 'xor ah, ah'),
    ('seg_06E8_01.asm', '04FC', 'push ax'),
    ('seg_06E8_01.asm', '04FD', 'call far 1B55:2700'),
    ('seg_06E8_01.asm', '0502', 'mov cx, 4'),
    ('seg_06E8_01.asm', '0505', 'xor bx, bx'),
    ('seg_06E8_01.asm', '0507', 'call far 26C9:0A67'),
    ('seg_06E8_01.asm', '050C', 'les di, ptr [bp - 4]'),
    ('seg_06E8_01.asm', '050F', 'mov word ptr es:[di + 0x46], ax'),
    ('seg_06E8_01.asm', '0513', 'mov word ptr es:[di + 0x48], dx'),
    ('seg_06E8_01.asm', '0517', 'leave'),
    ('seg_06E8_01.asm', '0518', 'ret 2'),
    ('seg_06E8_01.asm', '051B', 'enter 8, 0'),
    ('seg_06E8_01.asm', '051F', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_01.asm', '0522', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '0526', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0528', 'imul ax, ax, 0x3e'),
    ('seg_06E8_01.asm', '052B', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_01.asm', '052F', 'add di, ax'),
    ('seg_06E8_01.asm', '0531', 'add di, 0xffc2'),
    ('seg_06E8_01.asm', '0535', 'mov word ptr [bp - 8], di'),
    ('seg_06E8_01.asm', '0538', 'mov word ptr [bp - 6], es'),
    ('seg_06E8_01.asm', '053B', 'cmp byte ptr es:[di + 0x36], 3'),
    ('seg_06E8_01.asm', '0540', 'jbe 0x544'),
    ('seg_06E8_01.asm', '0542', 'jmp 0x592'),
    ('seg_06E8_01.asm', '0544', 'les di, ptr [bp - 8]'),
    ('seg_06E8_01.asm', '0547', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_06E8_01.asm', '054B', 'xor ah, ah'),
    ('seg_06E8_01.asm', '054D', 'mov dx, ax'),
    ('seg_06E8_01.asm', '054F', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_06E8_01.asm', '0553', 'cwde'),
    ('seg_06E8_01.asm', '0554', 'mov di, ax'),
    ('seg_06E8_01.asm', '0556', 'mov si, di'),
    ('seg_06E8_01.asm', '0558', 'shl di, 1'),
    ('seg_06E8_01.asm', '055A', 'add di, si'),
    ('seg_06E8_01.asm', '055C', 'add di, dx'),
    ('seg_06E8_01.asm', '055E', 'mov al, byte ptr [di + 0x2ed]'),
    ('seg_06E8_01.asm', '0562', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0564', 'xor dx, dx'),
    ('seg_06E8_01.asm', '0566', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_01.asm', '0569', 'mov word ptr [bp - 2], dx'),
    ('seg_06E8_01.asm', '056C', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_01.asm', '056F', 'mov dx, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0572', 'mov cx, 0x3e8'),
    ('seg_06E8_01.asm', '0575', 'xor bx, bx'),
    ('seg_06E8_01.asm', '0577', 'call far 26C9:0A2A'),
    ('seg_06E8_01.asm', '057C', 'mov cx, ax'),
    ('seg_06E8_01.asm', '057E', 'mov bx, dx'),
    ('seg_06E8_01.asm', '0580', 'imul ax, word ptr [bp + 4], 0x5e'),
    ('seg_06E8_01.asm', '0584', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '0588', 'add di, ax'),
    ('seg_06E8_01.asm', '058A', 'add word ptr es:[di - 0x3c], cx'),
    ('seg_06E8_01.asm', '058E', 'adc word ptr es:[di - 0x3a], bx'),
    ('seg_06E8_01.asm', '0592', 'leave'),
    ('seg_06E8_01.asm', '0593', 'ret 2'),
    ('seg_06E8_01.asm', '0596', 'enter 0xa, 0'),
    ('seg_06E8_01.asm', '059A', 'imul ax, word ptr [bp + 4], 0x5e'),
    ('seg_06E8_01.asm', '059E', 'les di, ptr [0xdcc4]'),
    ('seg_06E8_01.asm', '05A2', 'add di, ax'),
    ('seg_06E8_01.asm', '05A4', 'add di, 0xffa2'),
    ('seg_06E8_01.asm', '05A8', 'mov word ptr [bp - 6], di'),
    ('seg_06E8_01.asm', '05AB', 'mov word ptr [bp - 4], es'),
    ('seg_06E8_01.asm', '05AE', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '05B2', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_01.asm', '05B5', 'xor ah, ah'),
    ('seg_06E8_01.asm', '05B7', 'cdq'),
    ('seg_06E8_01.asm', '05B8', 'mov cx, 6'),
    ('seg_06E8_01.asm', '05BB', 'idiv cx'),
    ('seg_06E8_01.asm', '05BD', 'xchg dx, ax'),
    ('seg_06E8_01.asm', '05BE', 'or ax, ax'),
    ('seg_06E8_01.asm', '05C0', 'je 0x5d2'),
    ('seg_06E8_01.asm', '05C2', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '05C5', 'xor ax, ax'),
    ('seg_06E8_01.asm', '05C7', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '05CB', 'mov word ptr es:[di + 0x10], ax'),
    ('seg_06E8_01.asm', '05CF', 'jmp 0x653'),
    ('seg_06E8_01.asm', '05D2', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_01.asm', '05D6', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_01.asm', '05DA', 'xor ah, ah'),
    ('seg_06E8_01.asm', '05DC', 'mov di, ax'),
    ('seg_06E8_01.asm', '05DE', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_06E8_01.asm', '05E2', 'xor ah, ah'),
    ('seg_06E8_01.asm', '05E4', 'imul ax, ax, 0x3e'),
    ('seg_06E8_01.asm', '05E7', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_01.asm', '05EB', 'add di, ax'),
    ('seg_06E8_01.asm', '05ED', 'add di, 0xffc2'),
    ('seg_06E8_01.asm', '05F1', 'mov word ptr [bp - 0xa], di'),
    ('seg_06E8_01.asm', '05F4', 'mov word ptr [bp - 8], es'),
    ('seg_06E8_01.asm', '05F7', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_06E8_01.asm', '05FB', 'cwde'),
    ('seg_06E8_01.asm', '05FC', 'mov di, ax'),
    ('seg_06E8_01.asm', '05FE', 'mov al, byte ptr [di + 0x2fe]'),
    ('seg_06E8_01.asm', '0602', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0604', 'xor dx, dx'),
    ('seg_06E8_01.asm', '0606', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0609', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '060D', 'mov word ptr es:[di + 0x10], dx'),
    ('seg_06E8_01.asm', '0611', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_06E8_01.asm', '0615', 'mov dx, word ptr es:[di + 0x10]'),
    ('seg_06E8_01.asm', '0619', 'mov cx, 0x3e8'),
    ('seg_06E8_01.asm', '061C', 'xor bx, bx'),
    ('seg_06E8_01.asm', '061E', 'call far 26C9:0A2A'),
    ('seg_06E8_01.asm', '0623', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0626', 'mov word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '062A', 'mov word ptr es:[di + 0x10], dx'),
    ('seg_06E8_01.asm', '062E', 'les di, ptr [bp - 0xa]'),
    ('seg_06E8_01.asm', '0631', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_06E8_01.asm', '0635', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0637', 'mov dx, ax'),
    ('seg_06E8_01.asm', '0639', 'mov ax, 0x11'),
    ('seg_06E8_01.asm', '063C', 'sub ax, dx'),
    ('seg_06E8_01.asm', '063E', 'mov word ptr [bp - 2], ax'),
    ('seg_06E8_01.asm', '0641', 'imul ax, word ptr [bp - 2], 0x3e8'),
    ('seg_06E8_01.asm', '0646', 'xor dx, dx'),
    ('seg_06E8_01.asm', '0648', 'les di, ptr [bp - 6]'),
    ('seg_06E8_01.asm', '064B', 'add word ptr es:[di + 0xe], ax'),
    ('seg_06E8_01.asm', '064F', 'adc word ptr es:[di + 0x10], dx'),
    ('seg_06E8_01.asm', '0653', 'leave'),
    ('seg_06E8_01.asm', '0654', 'ret 2'),
    ('seg_1B55_04.asm', '2700', 'enter 8, 0'),
    ('seg_1B55_04.asm', '2704', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '2707', 'mov al, byte ptr [di - 0x261b]'),
    ('seg_1B55_04.asm', '270B', 'xor ah, ah'),
    ('seg_1B55_04.asm', '270D', 'xor dx, dx'),
    ('seg_1B55_04.asm', '270F', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_04.asm', '2712', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_04.asm', '2715', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_04.asm', '2718', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '271B', 'mov cx, 0x3e8'),
    ('seg_1B55_04.asm', '271E', 'xor bx, bx'),
    ('seg_1B55_04.asm', '2720', 'call far 26C9:0A2A'),
    ('seg_1B55_04.asm', '2725', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '2728', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_04.asm', '272B', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '272E', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '2731', 'leave'),
    ('seg_1B55_04.asm', '2732', 'retf 2'),
]
TV_OF = [DS[0x2E8 + i] for i in range(5)]
RADIO_OF = [DS[0x2E2 + i] for i in range(5)]
TV_EXPECT, RADIO_EXPECT = [2, 8, 12, 24, 32], [1, 4, 6, 12, 16]
SPONSOR_EXPECT = [64, 48, 32, 16, 0]
PRIZE_EXPECT = [[100, 80, 60], [70, 50, 30], [50, 30, 15], [30, 15, 10], [20, 10, 5]]       # by division 0..4, places 1..3
TV_PAY, RADIO_PAY, SPONSOR_PERIOD, PRIZE_PLACES = 10000, 1000, 6, 3


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    errs = []
    if [DS[0x2E8 + i] for i in range(5)] != TV_EXPECT:
        errs.append('DS:02E8')
    if [DS[0x2E2 + i] for i in range(5)] != RADIO_EXPECT:
        errs.append('DS:02E2')
    if [DS[0x2FE + i] for i in range(5)] != SPONSOR_EXPECT:
        errs.append('DS:02FE')
    for level in range(5):
        if [DS[0x2ED + 3 * level + p] for p in (1, 2, 3)] != PRIZE_EXPECT[level]:
            errs.append(f'DS:02ED division {level}')
    return errs


def tv_radio(kind, opponent, level, draw):
    """06E8:0278-037F. `draw(n)` is the game's `random(n)` (24BC:0D1C asks whether it is 1). Returns (TV, radio)."""
    tv = radio = 0
    if opponent != 0 and (kind == 0 or kind > 2):
        if kind != 0 or draw(TV_OF[level]) == 1:
            tv = TV_PAY
        if tv != 0 or kind != 0 or draw(RADIO_OF[level]) == 1:
            radio = RADIO_PAY
    return tv, radio


def possible_tv_radio(kind, opponent, level=1):
    """Every (TV, radio) pair the rule can pay for a fixture, over every outcome of the draws."""
    out = set()
    for tv_hit in (False, True):
        for radio_hit in (False, True):
            hits = iter((tv_hit, radio_hit))

            def draw(n):
                return 1 if next(hits) else 2
            out.add(tv_radio(kind, opponent, level, draw))
    return out


def sponsorship(week, level, place):
    """06E8:0596-0654: every sixth week `(base + 17 - place) x 1000`, else 0."""
    if week % SPONSOR_PERIOD != 0:
        return 0
    return (DS[0x2FE + level] * 1000) + ((17 - place) * 1000 & 0xFFFF)


def ground_maintenance(capacity_thousands):
    """06E8:04DB with 1B55:2700: the stadium's thousands x 1000, divided by 4."""
    return capacity_thousands * 1000 // 4


def prize(level, place):
    """06E8:051B-0593, in the season's last week: places 0 to 3 of a division take the table's amount x 1000."""
    return DS[0x2ED + 3 * level + place] * 1000 if place <= PRIZE_PLACES else 0


ROWS = ['Gate receipts', 'Prize money', 'TV coverage', 'Radio coverage', 'Players sold', 'Sponsorship', 'Directors hand-out', 'TOTAL IN',
        'Player salaries', 'Win bonuses', 'Staff salaries', 'Ground maintenance', 'Players bought', 'Contracts', 'Interest', 'Sundries',
        'TOTAL OUT', 'Club funds', 'Overdraft facility']


def parse_screen(text):
    """The rows of a captured CASH FLOW screen: each label is followed by one box per digit (and comma) up to the next label."""
    out = {}
    cells = [re.split('[│║╢╟╓╖┌┐└┘├┤┬┴┼─╫╬]', line) for line in text.split('\n')]
    for toks in cells:
        i = 0
        while i < len(toks):
            label = next((r for r in ROWS if toks[i].strip().startswith(r)), None)
            if label is None:
                i += 1
                continue
            j, digits = i + 1, ''
            while j < len(toks) and not any(toks[j].strip().startswith(r) for r in ROWS):
                digits += re.sub('[^0-9-]', '', toks[j])
                j += 1
            out[label] = int(digits) if digits.strip('-') else 0
            i = j
    return out


def screens():
    """The distinct statements of the sessions' CASH FLOW screens, with the number of steps that show each."""
    seen = {}
    for path in sorted(glob.glob(str(ROOT / 'runs/*/session-*/step-*.json'))):
        try:
            text = json.loads(Path(path).read_text()).get('text', '')
        except ValueError:
            continue
        if 'CASH FLOW FOR' not in text:
            continue
        s = parse_screen(text)
        if len(s) == len(ROWS):
            seen.setdefault(tuple(sorted(s.items())), []).append(path)
    return {k: len(v) for k, v in seen.items()}


def screen_survey(seen, sponsor_base=None):
    base = DS[0x2FE + 1] if sponsor_base is None else sponsor_base
    cnt = dict(statements=len(seen), sums=0, tv_values=set(), radio_values=set(), tv_without_radio=0, sponsor_values=set(), sponsor_bad=0, ground_values=set())
    for key in seen:
        s = dict(key)
        cash_in = sum(s[r] for r in ROWS[:7])
        cash_out = sum(s[r] for r in ROWS[8:16])
        cnt['sums'] += int(cash_in == s['TOTAL IN'] and cash_out == s['TOTAL OUT'])
        cnt['tv_values'].add(s['TV coverage'])
        cnt['radio_values'].add(s['Radio coverage'])
        cnt['tv_without_radio'] += int(s['TV coverage'] != 0 and s['Radio coverage'] == 0)
        cnt['sponsor_values'].add(s['Sponsorship'])
        cnt['sponsor_bad'] += int(s['Sponsorship'] != 0 and s['Sponsorship'] not in {(base + 17 - p) * 1000 for p in range(1, 17)})
        cnt['ground_values'].add(s['Ground maintenance'])
    for k in ('tv_values', 'radio_values', 'sponsor_values', 'ground_values'):
        cnt[k] = sorted(cnt[k])
    return cnt


def season_survey(games):
    cnt = dict(saves=0, rows_ok=0, ground_ok=0, sponsor_zero=0, places_ok=0, levels_ok=0, weeks=[])
    pos = T202.positions(games[-1][1])
    for _, img in games:
        w = img[GAME]
        rec = T204.record_of(img)
        kind, opp = cal(img, HUMAN, w)[:2]
        cnt['saves'] += 1
        cnt['weeks'].append(w)
        cnt['rows_ok'] += int((rec[0x06], rec[0x0A]) in possible_tv_radio(kind, opp, T193.rec(img, HUMAN)[0x37]))
        cnt['ground_ok'] += int(rec[0x46] == ground_maintenance(img[T189.OFF['DS:D9E6'] + HUMAN - 1]))
        cnt['sponsor_zero'] += int(rec[0x0E] == 0 and w % SPONSOR_PERIOD != 0)
        blocks = [[T193.rec(img, pos[16 * b + i]) for i in range(16)] for b in range(5)]
        cnt['places_ok'] += sum(sorted(r[0x36] for r in blk) == list(range(1, 17)) for blk in blocks)
        cnt['levels_ok'] += sum(all(r[0x37] == b for r in blk) for b, blk in enumerate(blocks))
    cnt['refuted_periods'] = [k for k in range(1, 59) if any(w % k == 0 for w in cnt['weeks'])]
    return cnt


FIXTURE_MUTATIONS = {
    'cup_radio_only': lambda kind, opp: {(0, 1000)} if opp and kind > 2 else None,
    'cup_none': lambda kind, opp: {(0, 0)} if opp and kind > 2 else None,
    'league_none': lambda kind, opp: {(0, 0)} if opp and kind == 0 else None,
    'league_radio_always': lambda kind, opp: {(0, 1000), (10000, 1000)} if opp and kind == 0 else None,
    'friendly_pays': lambda kind, opp: {(10000, 1000)} if opp and kind in (1, 2) else None,
}


def refused_fixtures(games):
    """For each changed reading of which pairs a fixture can pay, how many of the saves it contradicts."""
    out = {}
    for name, rule in FIXTURE_MUTATIONS.items():
        n = 0
        for _, img in games:
            w = img[GAME]
            rec = T204.record_of(img)
            kind, opp = cal(img, HUMAN, w)[:2]
            allowed = rule(kind, opp)
            n += int(allowed is not None and (rec[0x06], rec[0x0A]) not in allowed)
        out[name] = n
    return out


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T205 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T205 listing ok: {len(CITED)} cited instructions and the four tables')
    seen = screens()
    sc = screen_survey(seen)
    if (sc['statements'] < 61 or sc['sums'] != sc['statements'] or sc['tv_values'] != [0, TV_PAY] or sc['radio_values'] != [0, RADIO_PAY]
            or sc['tv_without_radio'] or sc['sponsor_bad'] or sc['ground_values'] != [0, 7750]):
        raise SystemExit(f'T205 FAILED: the screens: {sc}')
    for base in (40, 60):
        if screen_survey(seen, base)['sponsor_bad'] == 0:
            raise SystemExit(f'T205 FAILED: a sponsorship base of {base} is not refused')
    print(f"T205 screens ok: {sc['statements']} distinct statements, TV {sc['tv_values']}, radio {sc['radio_values']} (never TV alone), ground {sc['ground_values']},")
    print(f"  sponsorship {sc['sponsor_values']}: each (48 + 17 - place) x 1000; bases 40 and 60 are refused")
    out = {'screens': {k: v for k, v in sc.items()}}
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T205 states skipped: no saves under .cache (rule 14)')
    else:
        final = path.read_bytes()
        games = sorted(T189.games() + [('post-league30', final)], key=lambda t: t[1][GAME])
        ss = season_survey(games)
        n = ss['saves']
        if (n, ss['rows_ok'], ss['ground_ok'], ss['sponsor_zero'], ss['places_ok'], ss['levels_ok']) != (n, n, n, n, 5 * n, 5 * n) or 6 in ss['refuted_periods']:
            raise SystemExit(f'T205 FAILED: {ss}')
        ref = refused_fixtures(games)
        if 0 in ref.values():
            raise SystemExit(f'T205 FAILED: a changed reading is not refused: {ref}')
        print(f'T205 ok: {n} saves: the human club\'s TV and radio are among those its calendar entry can pay; ground maintenance = capacity x 1000 / 4;')
        print(f"  sponsorship 0 in the weeks {ss['weeks']} (none a multiple of {SPONSOR_PERIOD}); every division's places are 1 to 16; periods refuted: {ss['refuted_periods']}")
        print(f'  changed readings and the saves that contradict each: {ref}')
        out['season'] = ss
        out['fixture_mutations'] = ref
        out['saves'] = [sha(g) for _, g in games]
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        have = json.loads(json.dumps(out))
        if any(want[k] != have[k] for k in have):      # without .cache only the screens are re-read
            raise SystemExit('T205 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T205', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
