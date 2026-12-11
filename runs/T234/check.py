#!/usr/bin/env python3
"""T234: the club's fixture list (0006:02CA with the date 1B55:3B02, the score 1B55:1542 and the opening 0006:075D): the weeks, the attendance or the date, the opponent, the venue, the label and the score

    python3 runs/T234/check.py --check       the listing and the tables (committed); the committed screens: every fixture list is the routine's drawing from the values it shows, the keys of the sessions take one first week to the next; with the saved games under .cache/saves: the club, the rows, the names, the controls and the survey
    python3 runs/T234/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F231 cites are present (the routine 02CA, the date 3B02, the score 1542, the opening 075D, the pages of the keys PgUp and PgDn, the minimum 24BC:04FA) and the tables the routine reads (the stored screens DS:4F5E, DS:1AD6 and DS:6322, the months DS:1098, the month and the day of each game week DS:10C7 and DS:1101).
2. The screens (committed step records, 80 x 25 text): the right part of the screen (columns 22 ... 80) and the bottom lines are what the routine draws from the values read off the rows (the tick, the attendance or the date, the club, the venue, the label, the score); the date is the tables' for the week; the browser's left list is not this routine's.
3. The sessions (committed step records with their keys): PgUp and PgDn move the first week by 16 within 1 ... 49, the other keys leave it.
4. The saved games (.cache/saves, when present): the club and the game week whose calendar, attendance and score bytes are the rows of every screen, with the club names learned from the screens (one to one); the opening, the controls and the survey of every club and game week.
Records hold counts (rule 13, 14).
"""
import argparse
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


T228 = _load(228)
T214 = _load(214)
T227 = T228.T227
T225 = T228.T225
T221 = T228.T221
T216 = T228.T216
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x4F5E, 264): 'bd400d7455dec45adfd13b2ba1e389cf7afbb2b0d60a77c7df3255ba41ef9d84',      # the stored screen of the frame
    (0x1AD6, 58): '98101edd40ff248c162b9c7b5b338d671c1dd78426e3048c79c5104b416a4264',      # the stored screen over it (the division and watch lines)
    (0x6322, 35): '99cd930c59d549f1899302339fb0b1e9b3117015f2a980bb1187cc369d6e0461',      # the stored screen of the bottom line
    (0x1098, 45): '0ec27fafde43f1a3cdcf05372a7f48883ac4722a2ce454e67f9b8b127ffaebf5',      # the month words (pstr of 4 bytes; the last one, the length 0, is the cell 0x10C4)
    (0x10C7, 58): '7a4756febed0906ec21fb4662b4af7f30850e743ba7bb8186e459f7c087d6f18',      # the month of each game week 0 ... 57 (the week 58's is the first byte of the table of the days)
    (0x1101, 59): '2fa79d797ca553a7b316dbb9c19cc01ffda08ab2b6c4fee3a9eb18dcd90f2387',      # the day of each game week (0: none)
}
CITED = [   # (file, address, the listing's text)
    ('seg_0006_01.asm', '02CA', 'enter 0x116, 0'),
    ('seg_0006_01.asm', '02CE', 'mov di, 0x4f5e'),
    ('seg_0006_01.asm', '02D1', 'push ds'),
    ('seg_0006_01.asm', '02D2', 'push di'),
    ('seg_0006_01.asm', '02D3', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '02D6', 'push ds'),
    ('seg_0006_01.asm', '02D7', 'push di'),
    ('seg_0006_01.asm', '02D8', 'call far 232A:052F'),
    ('seg_0006_01.asm', '02DD', 'mov di, 0x1ad6'),
    ('seg_0006_01.asm', '02E0', 'push ds'),
    ('seg_0006_01.asm', '02E1', 'push di'),
    ('seg_0006_01.asm', '02E2', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '02E5', 'push ds'),
    ('seg_0006_01.asm', '02E6', 'push di'),
    ('seg_0006_01.asm', '02E7', 'call far 232A:052F'),
    ('seg_0006_01.asm', '02EC', 'mov di, 0x6322'),
    ('seg_0006_01.asm', '02EF', 'push ds'),
    ('seg_0006_01.asm', '02F0', 'push di'),
    ('seg_0006_01.asm', '02F1', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '02F4', 'push ds'),
    ('seg_0006_01.asm', '02F5', 'push di'),
    ('seg_0006_01.asm', '02F6', 'call far 232A:052F'),
    ('seg_0006_01.asm', '02FB', 'cmp byte ptr [0xe2], 0x2f'),
    ('seg_0006_01.asm', '0300', 'jae 0x315'),
    ('seg_0006_01.asm', '0302', 'les di, ptr [0xdd5c]'),
    ('seg_0006_01.asm', '0306', 'add di, 0xcb0'),
    ('seg_0006_01.asm', '030A', 'push es'),
    ('seg_0006_01.asm', '030B', 'push di'),
    ('seg_0006_01.asm', '030C', 'push 0xe'),
    ('seg_0006_01.asm', '030E', 'push 4'),
    ('seg_0006_01.asm', '0310', 'call far 24BC:034B'),
    ('seg_0006_01.asm', '0315', 'cmp byte ptr [0xe2], 1'),
    ('seg_0006_01.asm', '031A', 'jbe 0x32f'),
    ('seg_0006_01.asm', '031C', 'les di, ptr [0xdd5c]'),
    ('seg_0006_01.asm', '0320', 'add di, 0xcba'),
    ('seg_0006_01.asm', '0324', 'push es'),
    ('seg_0006_01.asm', '0325', 'push di'),
    ('seg_0006_01.asm', '0326', 'push 0xe'),
    ('seg_0006_01.asm', '0328', 'push 4'),
    ('seg_0006_01.asm', '032A', 'call far 24BC:034B'),
    ('seg_0006_01.asm', '032F', 'mov word ptr [bp - 4], 4'),
    ('seg_0006_01.asm', '0334', 'mov al, byte ptr [0xe2]'),
    ('seg_0006_01.asm', '0337', 'xor ah, ah'),
    ('seg_0006_01.asm', '0339', 'add ax, 0xf'),
    ('seg_0006_01.asm', '033C', 'cdq'),
    ('seg_0006_01.asm', '033D', 'push dx'),
    ('seg_0006_01.asm', '033E', 'push ax'),
    ('seg_0006_01.asm', '033F', 'push 0'),
    ('seg_0006_01.asm', '0341', 'push 0x3a'),
    ('seg_0006_01.asm', '0343', 'call far 24BC:04FA'),
    ('seg_0006_01.asm', '0348', 'mov word ptr [bp - 0xe], ax'),
    ('seg_0006_01.asm', '034B', 'mov al, byte ptr [0xe2]'),
    ('seg_0006_01.asm', '034E', 'xor ah, ah'),
    ('seg_0006_01.asm', '0350', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0006_01.asm', '0353', 'jbe 0x358'),
    ('seg_0006_01.asm', '0355', 'jmp 0x53c'),
    ('seg_0006_01.asm', '0358', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_01.asm', '035B', 'jmp 0x360'),
    ('seg_0006_01.asm', '035D', 'inc word ptr [bp - 2]'),
    ('seg_0006_01.asm', '0360', 'mov ax, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '0363', 'mov si, ax'),
    ('seg_0006_01.asm', '0365', 'shl ax, 1'),
    ('seg_0006_01.asm', '0367', 'add ax, si'),
    ('seg_0006_01.asm', '0369', 'mov dx, ax'),
    ('seg_0006_01.asm', '036B', 'imul ax, word ptr [bp + 4], 0xae'),
    ('seg_0006_01.asm', '0370', 'les di, ptr [0xd7ca]'),
    ('seg_0006_01.asm', '0374', 'add di, ax'),
    ('seg_0006_01.asm', '0376', 'add di, dx'),
    ('seg_0006_01.asm', '0378', 'add di, 0xff4f'),
    ('seg_0006_01.asm', '037C', 'mov word ptr [bp - 0x12], di'),
    ('seg_0006_01.asm', '037F', 'mov word ptr [bp - 0x10], es'),
    ('seg_0006_01.asm', '0382', 'les di, ptr [0xd7d2]'),
    ('seg_0006_01.asm', '0386', 'mov al, byte ptr es:[di]'),
    ('seg_0006_01.asm', '0389', 'xor ah, ah'),
    ('seg_0006_01.asm', '038B', 'inc ax'),
    ('seg_0006_01.asm', '038C', 'cmp ax, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '038F', 'jne 0x3b9'),
    ('seg_0006_01.asm', '0391', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_0006_01.asm', '0395', 'les di, ptr [0xd7c2]'),
    ('seg_0006_01.asm', '0399', 'add di, ax'),
    ('seg_0006_01.asm', '039B', 'cmp byte ptr es:[di - 4], 0'),
    ('seg_0006_01.asm', '03A0', 'je 0x3b9'),
    ('seg_0006_01.asm', '03A2', 'push 0xf'),
    ('seg_0006_01.asm', '03A4', 'mov di, 0x2c8'),
    ('seg_0006_01.asm', '03A7', 'push cs'),
    ('seg_0006_01.asm', '03A8', 'push di'),
    ('seg_0006_01.asm', '03A9', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_01.asm', '03AC', 'push ax'),
    ('seg_0006_01.asm', '03AD', 'push 0x17'),
    ('seg_0006_01.asm', '03AF', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '03B2', 'push ds'),
    ('seg_0006_01.asm', '03B3', 'push di'),
    ('seg_0006_01.asm', '03B4', 'call far 232A:041B'),
    ('seg_0006_01.asm', '03B9', 'mov byte ptr [bp - 7], 0'),
    ('seg_0006_01.asm', '03BD', 'mov word ptr [bp - 6], 1'),
    ('seg_0006_01.asm', '03C2', 'jmp 0x3c7'),
    ('seg_0006_01.asm', '03C4', 'inc word ptr [bp - 6]'),
    ('seg_0006_01.asm', '03C7', 'mov ax, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '03CA', 'shl ax, 2'),
    ('seg_0006_01.asm', '03CD', 'mov dx, ax'),
    ('seg_0006_01.asm', '03CF', 'imul ax, word ptr [bp - 6], 0xe8'),
    ('seg_0006_01.asm', '03D4', 'les di, ptr [0xdcdc]'),
    ('seg_0006_01.asm', '03D8', 'add di, ax'),
    ('seg_0006_01.asm', '03DA', 'add di, dx'),
    ('seg_0006_01.asm', '03DC', 'mov al, byte ptr es:[di - 0xe9]'),
    ('seg_0006_01.asm', '03E1', 'xor ah, ah'),
    ('seg_0006_01.asm', '03E3', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0006_01.asm', '03E6', 'je 0x3eb'),
    ('seg_0006_01.asm', '03E8', 'jmp 0x478'),
    ('seg_0006_01.asm', '03EB', 'mov ax, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '03EE', 'shl ax, 2'),
    ('seg_0006_01.asm', '03F1', 'mov dx, ax'),
    ('seg_0006_01.asm', '03F3', 'imul ax, word ptr [bp - 6], 0xe8'),
    ('seg_0006_01.asm', '03F8', 'les di, ptr [0xdcdc]'),
    ('seg_0006_01.asm', '03FC', 'add di, ax'),
    ('seg_0006_01.asm', '03FE', 'add di, dx'),
    ('seg_0006_01.asm', '0400', 'add di, 0xff14'),
    ('seg_0006_01.asm', '0404', 'mov word ptr [bp - 0x16], di'),
    ('seg_0006_01.asm', '0407', 'mov word ptr [bp - 0x14], es'),
    ('seg_0006_01.asm', '040A', 'mov byte ptr [bp - 7], 1'),
    ('seg_0006_01.asm', '040E', 'mov al, byte ptr es:[di]'),
    ('seg_0006_01.asm', '0411', 'xor ah, ah'),
    ('seg_0006_01.asm', '0413', 'xor dx, dx'),
    ('seg_0006_01.asm', '0415', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0006_01.asm', '0418', 'mov word ptr [bp - 0xa], dx'),
    ('seg_0006_01.asm', '041B', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_0006_01.asm', '041E', 'mov dx, word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0421', 'mov cx, 0x3e8'),
    ('seg_0006_01.asm', '0424', 'xor bx, bx'),
    ('seg_0006_01.asm', '0426', 'call far 26C9:0A2A'),
    ('seg_0006_01.asm', '042B', 'mov cx, ax'),
    ('seg_0006_01.asm', '042D', 'mov bx, dx'),
    ('seg_0006_01.asm', '042F', 'les di, ptr [bp - 0x16]'),
    ('seg_0006_01.asm', '0432', 'mov ax, word ptr es:[di + 1]'),
    ('seg_0006_01.asm', '0436', 'xor dx, dx'),
    ('seg_0006_01.asm', '0438', 'add ax, cx'),
    ('seg_0006_01.asm', '043A', 'adc dx, bx'),
    ('seg_0006_01.asm', '043C', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0006_01.asm', '043F', 'mov word ptr [bp - 0xa], dx'),
    ('seg_0006_01.asm', '0442', 'mov di, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '0445', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_0006_01.asm', '044A', 'mov al, 0'),
    ('seg_0006_01.asm', '044C', 'jne 0x44f'),
    ('seg_0006_01.asm', '044E', 'inc ax'),
    ('seg_0006_01.asm', '044F', 'cwde'),
    ('seg_0006_01.asm', '0450', 'mov di, ax'),
    ('seg_0006_01.asm', '0452', 'mov al, byte ptr [di + 0xda2]'),
    ('seg_0006_01.asm', '0456', 'push ax'),
    ('seg_0006_01.asm', '0457', 'lea di, [bp - 0x116]'),
    ('seg_0006_01.asm', '045B', 'push ss'),
    ('seg_0006_01.asm', '045C', 'push di'),
    ('seg_0006_01.asm', '045D', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0460', 'push word ptr [bp - 0xc]'),
    ('seg_0006_01.asm', '0463', 'call far 1B55:0F95'),
    ('seg_0006_01.asm', '0468', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_01.asm', '046B', 'push ax'),
    ('seg_0006_01.asm', '046C', 'push 0x1e'),
    ('seg_0006_01.asm', '046E', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '0471', 'push ds'),
    ('seg_0006_01.asm', '0472', 'push di'),
    ('seg_0006_01.asm', '0473', 'call far 232A:030C'),
    ('seg_0006_01.asm', '0478', 'cmp word ptr [bp - 6], 2'),
    ('seg_0006_01.asm', '047C', 'je 0x481'),
    ('seg_0006_01.asm', '047E', 'jmp 0x3c4'),
    ('seg_0006_01.asm', '0481', 'cmp byte ptr [bp - 7], 0'),
    ('seg_0006_01.asm', '0485', 'jne 0x494'),
    ('seg_0006_01.asm', '0487', 'push word ptr [bp - 2]'),
    ('seg_0006_01.asm', '048A', 'push word ptr [bp - 4]'),
    ('seg_0006_01.asm', '048D', 'push 0x1d'),
    ('seg_0006_01.asm', '048F', 'call far 1B55:3B02'),
    ('seg_0006_01.asm', '0494', 'lea di, [bp - 0x112]'),
    ('seg_0006_01.asm', '0498', 'push ss'),
    ('seg_0006_01.asm', '0499', 'push di'),
    ('seg_0006_01.asm', '049A', 'les di, ptr [bp - 0x12]'),
    ('seg_0006_01.asm', '049D', 'mov al, byte ptr es:[di]'),
    ('seg_0006_01.asm', '04A0', 'push ax'),
    ('seg_0006_01.asm', '04A1', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_01.asm', '04A4', 'push ax'),
    ('seg_0006_01.asm', '04A5', 'call far 1B55:142B'),
    ('seg_0006_01.asm', '04AA', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_01.asm', '04AD', 'push ax'),
    ('seg_0006_01.asm', '04AE', 'push 0x38'),
    ('seg_0006_01.asm', '04B0', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '04B3', 'push ds'),
    ('seg_0006_01.asm', '04B4', 'push di'),
    ('seg_0006_01.asm', '04B5', 'call far 232A:039D'),
    ('seg_0006_01.asm', '04BA', 'les di, ptr [bp - 0x12]'),
    ('seg_0006_01.asm', '04BD', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0006_01.asm', '04C2', 'je 0x4fb'),
    ('seg_0006_01.asm', '04C4', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0006_01.asm', '04C8', 'xor ah, ah'),
    ('seg_0006_01.asm', '04CA', 'push ax'),
    ('seg_0006_01.asm', '04CB', 'push word ptr [bp - 4]'),
    ('seg_0006_01.asm', '04CE', 'push 0x20'),
    ('seg_0006_01.asm', '04D0', 'call far 1B55:0EE3'),
    ('seg_0006_01.asm', '04D5', 'les di, ptr [bp - 0x12]'),
    ('seg_0006_01.asm', '04D8', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0006_01.asm', '04DC', 'and al, 0xf'),
    ('seg_0006_01.asm', '04DE', 'xor ah, ah'),
    ('seg_0006_01.asm', '04E0', 'mov di, ax'),
    ('seg_0006_01.asm', '04E2', 'shl di, 3'),
    ('seg_0006_01.asm', '04E5', 'add di, 0xa244'),
    ('seg_0006_01.asm', '04E9', 'push ds'),
    ('seg_0006_01.asm', '04EA', 'push di'),
    ('seg_0006_01.asm', '04EB', 'mov al, byte ptr [bp - 4]'),
    ('seg_0006_01.asm', '04EE', 'push ax'),
    ('seg_0006_01.asm', '04EF', 'push 0x30'),
    ('seg_0006_01.asm', '04F1', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '04F4', 'push ds'),
    ('seg_0006_01.asm', '04F5', 'push di'),
    ('seg_0006_01.asm', '04F6', 'call far 232A:039D'),
    ('seg_0006_01.asm', '04FB', 'les di, ptr [bp - 0x12]'),
    ('seg_0006_01.asm', '04FE', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0006_01.asm', '0502', 'and al, 0xf0'),
    ('seg_0006_01.asm', '0504', 'xor ah, ah'),
    ('seg_0006_01.asm', '0506', 'shr ax, 4'),
    ('seg_0006_01.asm', '0509', 'cmp ax, 1'),
    ('seg_0006_01.asm', '050C', 'jle 0x52e'),
    ('seg_0006_01.asm', '050E', 'mov dx, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '0511', 'imul ax, word ptr [bp + 4], 0x3a'),
    ('seg_0006_01.asm', '0515', 'les di, ptr [0xd7ce]'),
    ('seg_0006_01.asm', '0519', 'add di, ax'),
    ('seg_0006_01.asm', '051B', 'add di, dx'),
    ('seg_0006_01.asm', '051D', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_0006_01.asm', '0521', 'xor ah, ah'),
    ('seg_0006_01.asm', '0523', 'push ax'),
    ('seg_0006_01.asm', '0524', 'push word ptr [bp - 4]'),
    ('seg_0006_01.asm', '0527', 'push 0x4c'),
    ('seg_0006_01.asm', '0529', 'call far 1B55:1542'),
    ('seg_0006_01.asm', '052E', 'inc word ptr [bp - 4]'),
    ('seg_0006_01.asm', '0531', 'mov ax, word ptr [bp - 2]'),
    ('seg_0006_01.asm', '0534', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0006_01.asm', '0537', 'je 0x53c'),
    ('seg_0006_01.asm', '0539', 'jmp 0x35d'),
    ('seg_0006_01.asm', '053C', 'leave'),
    ('seg_0006_01.asm', '053D', 'ret 2'),
    ('seg_0006_01.asm', '075D', 'enter 4, 0'),
    ('seg_0006_01.asm', '0761', 'les di, ptr [0xd7d2]'),
    ('seg_0006_01.asm', '0765', 'mov word ptr [bp - 4], di'),
    ('seg_0006_01.asm', '0768', 'mov word ptr [bp - 2], es'),
    ('seg_0006_01.asm', '076B', 'cmp byte ptr es:[di], 0x10'),
    ('seg_0006_01.asm', '076F', 'jae 0x778'),
    ('seg_0006_01.asm', '0771', 'mov byte ptr [0xe2], 1'),
    ('seg_0006_01.asm', '0776', 'jmp 0x79d'),
    ('seg_0006_01.asm', '0778', 'les di, ptr [bp - 4]'),
    ('seg_0006_01.asm', '077B', 'cmp byte ptr es:[di], 0x20'),
    ('seg_0006_01.asm', '077F', 'jae 0x788'),
    ('seg_0006_01.asm', '0781', 'mov byte ptr [0xe2], 0x11'),
    ('seg_0006_01.asm', '0786', 'jmp 0x79d'),
    ('seg_0006_01.asm', '0788', 'les di, ptr [bp - 4]'),
    ('seg_0006_01.asm', '078B', 'cmp byte ptr es:[di], 0x30'),
    ('seg_0006_01.asm', '078F', 'jae 0x798'),
    ('seg_0006_01.asm', '0791', 'mov byte ptr [0xe2], 0x21'),
    ('seg_0006_01.asm', '0796', 'jmp 0x79d'),
    ('seg_0006_01.asm', '0798', 'mov byte ptr [0xe2], 0x31'),
    ('seg_0006_01.asm', '079D', 'leave'),
    ('seg_0006_01.asm', '079E', 'ret 2'),
    ('seg_0006_01.asm', '0908', 'mov al, byte ptr [0xde88]'),
    ('seg_0006_01.asm', '090B', 'push ax'),
    ('seg_0006_01.asm', '090C', 'call far 26C9:1986'),
    ('seg_0006_01.asm', '0911', 'cmp al, 0xb'),
    ('seg_0006_01.asm', '0913', 'jne 0x930'),
    ('seg_0006_01.asm', '0915', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '0919', 'je 0x921'),
    ('seg_0006_01.asm', '091B', 'mov byte ptr [bp - 0xd], 1'),
    ('seg_0006_01.asm', '091F', 'jmp 0x92d'),
    ('seg_0006_01.asm', '0921', 'cmp byte ptr [0xe2], 1'),
    ('seg_0006_01.asm', '0926', 'je 0x92d'),
    ('seg_0006_01.asm', '0928', 'sub byte ptr [0xe2], 0x10'),
    ('seg_0006_01.asm', '092D', 'jmp 0xa7f'),
    ('seg_0006_01.asm', '0930', 'cmp al, 0xc'),
    ('seg_0006_01.asm', '0932', 'jne 0x94f'),
    ('seg_0006_01.asm', '0934', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '0938', 'je 0x940'),
    ('seg_0006_01.asm', '093A', 'mov byte ptr [bp - 0xd], 0x10'),
    ('seg_0006_01.asm', '093E', 'jmp 0x94c'),
    ('seg_0006_01.asm', '0940', 'cmp byte ptr [0xe2], 0x31'),
    ('seg_0006_01.asm', '0945', 'je 0x94c'),
    ('seg_0006_01.asm', '0947', 'add byte ptr [0xe2], 0x10'),
    ('seg_0006_01.asm', '094C', 'jmp 0xa7f'),
    ('seg_1B55_06.asm', '3B02', 'enter 0x100, 0'),
    ('seg_1B55_06.asm', '3B06', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_06.asm', '3B0A', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_06.asm', '3B0D', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3B0F', 'inc ax'),
    ('seg_1B55_06.asm', '3B10', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '3B13', 'mov al, 0'),
    ('seg_1B55_06.asm', '3B15', 'jne 0x3b18'),
    ('seg_1B55_06.asm', '3B17', 'inc ax'),
    ('seg_1B55_06.asm', '3B18', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3B1A', 'shl ax, 7'),
    ('seg_1B55_06.asm', '3B1D', 'mov dx, ax'),
    ('seg_1B55_06.asm', '3B1F', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '3B22', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_1B55_06.asm', '3B27', 'mov al, 0'),
    ('seg_1B55_06.asm', '3B29', 'jne 0x3b2c'),
    ('seg_1B55_06.asm', '3B2B', 'inc ax'),
    ('seg_1B55_06.asm', '3B2C', 'cwde'),
    ('seg_1B55_06.asm', '3B2D', 'mov di, ax'),
    ('seg_1B55_06.asm', '3B2F', 'mov al, byte ptr [di + 0xda2]'),
    ('seg_1B55_06.asm', '3B33', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3B35', 'add ax, dx'),
    ('seg_1B55_06.asm', '3B37', 'push ax'),
    ('seg_1B55_06.asm', '3B38', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '3B3B', 'mov al, byte ptr [di + 0x10c7]'),
    ('seg_1B55_06.asm', '3B3F', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3B41', 'mov di, ax'),
    ('seg_1B55_06.asm', '3B43', 'shl di, 2'),
    ('seg_1B55_06.asm', '3B46', 'add di, 0x1098'),
    ('seg_1B55_06.asm', '3B4A', 'push ds'),
    ('seg_1B55_06.asm', '3B4B', 'push di'),
    ('seg_1B55_06.asm', '3B4C', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_06.asm', '3B4F', 'push ax'),
    ('seg_1B55_06.asm', '3B50', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '3B53', 'sub ax, 4'),
    ('seg_1B55_06.asm', '3B56', 'push ax'),
    ('seg_1B55_06.asm', '3B57', 'mov di, 0xdd5c'),
    ('seg_1B55_06.asm', '3B5A', 'push ds'),
    ('seg_1B55_06.asm', '3B5B', 'push di'),
    ('seg_1B55_06.asm', '3B5C', 'call far 232A:041B'),
    ('seg_1B55_06.asm', '3B61', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '3B64', 'cmp byte ptr [di + 0x1101], 0'),
    ('seg_1B55_06.asm', '3B69', 'je 0x3b95'),
    ('seg_1B55_06.asm', '3B6B', 'lea di, [bp - 0x100]'),
    ('seg_1B55_06.asm', '3B6F', 'push ss'),
    ('seg_1B55_06.asm', '3B70', 'push di'),
    ('seg_1B55_06.asm', '3B71', 'mov di, word ptr [bp + 0xa]'),
    ('seg_1B55_06.asm', '3B74', 'mov al, byte ptr [di + 0x1101]'),
    ('seg_1B55_06.asm', '3B78', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3B7A', 'xor dx, dx'),
    ('seg_1B55_06.asm', '3B7C', 'push dx'),
    ('seg_1B55_06.asm', '3B7D', 'push ax'),
    ('seg_1B55_06.asm', '3B7E', 'call far 232A:07C9'),
    ('seg_1B55_06.asm', '3B83', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_06.asm', '3B86', 'push ax'),
    ('seg_1B55_06.asm', '3B87', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_06.asm', '3B8A', 'push ax'),
    ('seg_1B55_06.asm', '3B8B', 'mov di, 0xdd5c'),
    ('seg_1B55_06.asm', '3B8E', 'push ds'),
    ('seg_1B55_06.asm', '3B8F', 'push di'),
    ('seg_1B55_06.asm', '3B90', 'call far 232A:039D'),
    ('seg_1B55_06.asm', '3B95', 'leave'),
    ('seg_1B55_06.asm', '3B96', 'retf 6'),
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
    ('seg_24BC_01.asm', '04FA', 'enter 4, 0'),
    ('seg_24BC_01.asm', '04FE', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0501', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0504', 'cmp dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0507', 'jg 0x510'),
    ('seg_24BC_01.asm', '0509', 'jl 0x51e'),
    ('seg_24BC_01.asm', '050B', 'cmp ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '050E', 'jbe 0x51e'),
    ('seg_24BC_01.asm', '0510', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0513', 'mov dx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0516', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0519', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '051C', 'jmp 0x52a'),
    ('seg_24BC_01.asm', '051E', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0521', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0524', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_01.asm', '0527', 'mov word ptr [bp - 2], dx'),
    ('seg_24BC_01.asm', '052A', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_01.asm', '052D', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_01.asm', '0530', 'leave'),
    ('seg_24BC_01.asm', '0531', 'retf 8'),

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


# ---------------------------------------------------------------- the model

SCREEN_ROWS, SCREEN_COLS = 25, 80
LAST_WEEK = 0x3A                        # 0343: the weeks first ... min(first + 15, 0x3A) (24BC:04FA is the minimum)
PAGE = 16                               # 0339: first + 15
FIRST_ROW = 4                           # 032F
FIRSTS = (1, 0x11, 0x21, 0x31)          # 075D: the first week of the screen when it opens; PgUp and PgDn (0921 ... 094C) move it by 16 within 1 ... 0x31
TICK_COL, MONTH_COL, DAY_COL, ATT_COL, CLUB_COL, VENUE_COL, LABEL_COL, SCORE_COL = 0x17, 0x1D - 4, 0x1D, 0x1E, 0x20, 0x30, 0x38, 0x4C       # 03AD, 3B53, 0x1D, 046C, 04CE, 04EF, 04AE, 0527
GOALS_GAP = 2                           # 15B9: the away goals stand two cells after the column
TICK = '√'                         # 02C8: the letter 0xFB
ENTRY_SIZE, ENTRY_WEEK = 174, 3         # 036B, 0363: the calendar's 174 bytes a club, 3 a week (the first week is the entry 0: 0378 adds 0xFF4F = -0xB1)
CLUB_RECORD, DONE_AT = 62, 0x3A         # 0391, 039B: the club's record and its byte +0x3A
SLOTS, SLOT_SIZE, WEEK_SIZE = (1, 2), 232, 4        # 03C7 ... 03DC: two records of 58 weeks of 4 bytes in DS:DCDC; the club at +3, the thousands at +0, the rest (a word) at +1
SCORE_SIZE = 0x3A                       # 0511: the score bytes of a club (a byte a week) in DS:D7CE
GLYPHS = {0x1B: '←', 0x1A: '→'}          # the arrows of DS:1AD6 (the cells 0x1B and 0x1A) as the committed screens show them
NAME_CELLS = (CLUB_COL, CLUB_COL + 14)             # the field of 0EE3: 15 cells
LEFT_CELLS = (2, 21)                    # the left list's rows 2 ... 21 and columns 1 ... 21 are the browser's (0006:07A1), not this routine's
LABEL_CELLS = (LABEL_COL, 73)           # the cells the label stands in (the box ends at the cell 74)
Row = collections.namedtuple('Row', 'week tick attendance month day label opponent venue score')
ReadRow = collections.namedtuple('ReadRow', 'tick attendance date club venue label score')
Screen = collections.namedtuple('Screen', 'rows')
KINDS = 11                              # 142B: the kinds 0 ... 10 have a name in the table of the labels (the calendar of the saved games holds the kinds 0 ... 8 and 10)
VENUES = T227.VENUES                    # 04E5: DS:A244 + 8 (the venue nibble): away, home, neutral


def pstr(addr):
    return bytes(DS[addr + 1 + i] for i in range(DS[addr])).decode('latin1')


def month_of(week):
    """3B3B ... 3B46: the month word, the pstr DS:1098 + 4 DS[0x10C7 + week]."""
    return pstr(0x1098 + 4 * DS[0x10C7 + week])


def day_of(week):
    """3B64 ... 3B74: the day, DS[0x1101 + week]; 0 draws no day."""
    return DS[0x1101 + week]


def stored(addr):
    """The stored screen decoded by 232A:052F: 25 rows."""
    return [r.replace('\x1b', GLYPHS[0x1B]).replace('\x1a', GLYPHS[0x1A]) for r in T221.template(addr)]


def frame():
    """02CA ... 02F6: DS:4F5E decoded, DS:1AD6 and DS:6322 over it (the cells that are not blank are written)."""
    cv = T221.Canvas(stored(0x4F5E))
    for addr in (0x1AD6, 0x6322):
        for r, line in enumerate(stored(addr), 1):
            for c, ch in enumerate(line, 1):
                if ch != ' ':
                    cv.left(r, c, ch)
    return cv


_FRAME_ROW = []


def frame_row():
    """The first list row of the frame (the right part of every list row is the same cells)."""
    if not _FRAME_ROW:
        _FRAME_ROW.append(frame().lines()[FIRST_ROW - 1])
    return _FRAME_ROW[0]


def open_first(current):
    """075D: the first week of the screen when it opens: by the game week DS:D7D2[0] (the weeks passed): below 0x10 1, below 0x20 0x11, below 0x30 0x21, else 0x31."""
    return 1 if current < 0x10 else 0x11 if current < 0x20 else 0x21 if current < 0x30 else 0x31


def page(first, key):
    """0911 ... 094C: PgUp (0xB) takes 16 off the first week unless it is 1, PgDn (0xC) adds 16 unless it is 0x31; the other keys leave it."""
    if key == T214.PGUP:
        return first if first == 1 else first - 0x10
    if key == T214.PGDN:
        return first if first == 0x31 else first + 0x10
    return first


def last_week(first):
    return min(first + PAGE - 1, LAST_WEEK)


_BLOCKS = {}


def blocks():
    if not _BLOCKS:
        _BLOCKS.update(T228.blocks())
    return _BLOCKS


def calendar(img, club, week, shift=1):
    """The club's calendar entry of the game week (DS:D7CA + 174 club + 3 week - 0xB1): (the kind, the opponent, the venue and status byte); `shift` changes the reading of the week's index."""
    o = blocks()['[DS:D7CA]'] + ENTRY_SIZE * (club - 1) + ENTRY_WEEK * (week - shift)
    return img[o], img[o + 1], img[o + 2]


def current(img):
    """DS:D7D2[0]: the game weeks passed."""
    return img[blocks()['[DS:D7D2]']]


def attendance(img, club, week, slots=SLOTS, club_at=3):
    """03C7 ... 0463: for the records k of the slots whose club byte (at +3) is the club: the thousands (the byte at +0) times 1000 and the word at +1."""
    out = []
    for k in slots:
        o = blocks()['[DS:DCDC]'] + SLOT_SIZE * (k - 1) + WEEK_SIZE * (week - 1)
        if img[o + club_at] == club:
            out.append(img[o] * 1000 + img[o + 1] + 256 * img[o + 2])
    return out


def score_of(img, club, week):
    """0511 ... 051D: the score byte of the club's week: (its low nibble, its high nibble) as 1542 draws them."""
    byte = img[blocks()['[DS:D7CE]'] + SCORE_SIZE * (club - 1) + week - 1]
    return byte & 0xF, byte >> 4


def row_of(img, club, week, now=None, shift=1, swap=False, slots=SLOTS, club_at=3, both=False, tick_any=False):
    """The values 02CA computes for the club's game week: `now` is the game weeks passed when the saved game is read as it was then (the later weeks unplayed); the other arguments change one reading (the controls)."""
    cur = current(img) if now is None else now
    seen = week <= (LAST_WEEK if now is None else now)       # the weeks after `now` are unplayed when the game is read as it was then
    kind, opp, status = calendar(img, club, week, shift)
    played = status >> 4 > 1 and seen
    flag = img[blocks()['[DS:D7C2]'] + CLUB_RECORD * (club - 1) + DONE_AT] != 0
    att = attendance(img, club, week, slots, club_at) if seen else []
    score = None
    if played:
        score = score_of(img, club, week)
        score = score[::-1] if swap else score
    return Row(week, (tick_any or cur + 1 == week) and flag, att, month_of(week), day_of(week), T227.competition(week, kind), opp or None,
               VENUES[status & 0xF] if opp and status & 0xF < len(VENUES) else '?' if opp else None, score)


def draw_row(cv, r, row, name_of, both=False):
    """02CA 0358 ... 052E: the tick, the attendance (else the date), the label, the opponent and its venue, the score."""
    if row.tick:
        cv.left(r, TICK_COL, TICK)
    for a in row.attendance:
        cv.right(r, ATT_COL, T227.grouped(a))
    if not row.attendance or both:
        cv.left(r, MONTH_COL, row.month)
        if row.day:
            cv.left(r, DAY_COL, str(row.day))
    cv.left(r, LABEL_COL, row.label)
    if row.opponent is not None:
        T227.field(cv, r, CLUB_COL, name_of(row.opponent))
        cv.left(r, VENUE_COL, row.venue)
    if row.score is not None:
        cv.right(r, SCORE_COL, str(row.score[0]))
        cv.left(r, SCORE_COL + GOALS_GAP, str(row.score[1]))


def draw(rows, name_of, **reading):
    """02CA: the frame, then the rows from the row 4."""
    cv = frame()
    for k, row in enumerate(rows):
        draw_row(cv, FIRST_ROW + k, row, name_of, **reading)
    return cv.lines()


def rows_of(img, club, first, now=None, **reading):
    return [row_of(img, club, w, now, **reading) for w in range(first, last_week(first) + 1)]


# ---------------------------------------------------------------- the screens

def cells(line, first, last):
    return line.ljust(SCREEN_COLS)[first - 1:last]


def corpus_screens():
    """({the screen (the 25 rows by text): [the first record, the number of records]}) of the committed fixture-list screens."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'PgDn,PgUp-more' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != SCREEN_ROWS or 'PgDn,PgUp-more' not in lines[20]:
            continue
        key = '\n'.join(l.rstrip() for l in lines)
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
    return seen


DATE = re.compile(r'([A-Z][a-z]{2})(?: (\d{1,2}))?')
ATTENDANCE = re.compile(r'\d{1,3}(?:,\d{3})*')


def read_row(line):
    """The values of one row read off the screen; None when the row is not one (a cell that is none of the routine's)."""
    tick = cells(line, TICK_COL, TICK_COL)
    left = cells(line, 24, ATT_COL).strip()
    att, date = None, None
    if ATTENDANCE.fullmatch(left) and cells(line, ATT_COL + 1, ATT_COL + 1) == ' ':
        att = int(left.replace(',', ''))
    else:
        m = DATE.fullmatch(cells(line, MONTH_COL, 31).strip())
        if cells(line, MONTH_COL, 31).strip() and not m:
            return None
        date = (m.group(1), int(m.group(2)) if m.group(2) else 0) if m else ('', 0)
    club = cells(line, CLUB_COL, NAME_CELLS[1]).rstrip().rstrip('-').rstrip()
    venue = cells(line, VENUE_COL, LABEL_COL - 1).strip()
    label = cells(line, *LABEL_CELLS).strip()
    home, away = cells(line, SCORE_COL - 1, SCORE_COL).strip(), cells(line, SCORE_COL + GOALS_GAP, SCORE_COL + GOALS_GAP + 1).strip()
    if tick not in (' ', TICK) or bool(home) != bool(away) or not (home + away).isdigit() and home + away:
        return None
    return ReadRow(tick == TICK, att, date, club or None, venue or None, label, (int(home), int(away)) if home else None)


def read(text):
    """The screen's rows read off its text: the rows from the row 4 until the first without a label; None for a screen that does not read."""
    lines = text.split('\n')
    out = []
    for r in range(FIRST_ROW, FIRST_ROW + PAGE):
        row = read_row(lines[r - 1])
        if row is None:
            return None
        if not row.label:
            break
        out.append(row)
    return Screen(tuple(out)) if out else None


def labels_of(week):
    """Every label the competition can give a match of the game week (T227's 1B55:142B)."""
    return {T227.competition(week, kind) for kind in range(KINDS)}


def model_rows(first, s):
    """The rows the routine draws for the game weeks first ... when the screen shows these values: the date is the tables'."""
    return [Row(first + k, r.tick, [] if r.attendance is None else [r.attendance], month_of(first + k), day_of(first + k), r.label, r.club, r.venue, r.score)
            for k, r in enumerate(s.rows)]


def fits(text):
    """The first weeks (of FIRSTS) at which the routine draws the screen from the values it shows: (the date rows are the tables', the labels the weeks'); the left list is the browser's."""
    s = read(text)
    if s is None:
        return []
    out = []
    for first in FIRSTS:
        if last_week(first) - first + 1 != len(s.rows):
            continue
        rows = model_rows(first, s)
        if any(r.attendance is None and (r.date != (row.month, row.day)) for r, row in zip(s.rows, rows)):
            continue
        if any(row.label not in labels_of(row.week) for row in rows):
            continue
        if differences(draw(rows, lambda n: n), text) == []:
            out.append(first)
    return out


def differences(drawn, text):
    """The cells where the drawing and the screen disagree, the browser's left list apart: [(row, column)]."""
    lines = text.split('\n')
    out = []
    for r in range(SCREEN_ROWS):
        a, b = drawn[r].ljust(SCREEN_COLS), lines[r].ljust(SCREEN_COLS)
        for c in range(SCREEN_COLS):
            if LEFT_CELLS[0] <= r + 1 <= LEFT_CELLS[1] and c + 1 <= 21:
                continue
            if a[c] != b[c]:
                out.append((r + 1, c + 1))
    return out


# ---------------------------------------------------------------- the saved games

def states():
    return T227.states()


def screen_line(text, r):
    return text.split('\n')[r - 1]


def mask(line):
    """The row's cells from the column 22 with the club field's cells replaced by dashes (names unknown) when there is a field."""
    line = line.ljust(SCREEN_COLS)
    field = line[NAME_CELLS[0] - 1:NAME_CELLS[1]]
    field = '-' * len(field) if field.strip() else field
    return line[21:NAME_CELLS[0] - 1] + field + line[NAME_CELLS[1]:]


def row_line(row, **draw_reading):
    """The cells from the column 22 of the row 4 of the screen with the row drawn in it (the club's name left out)."""
    cv = T221.Canvas([frame_row(), ''])
    draw_row(cv, 1, row, lambda n: '', **draw_reading)
    return mask(cv.lines()[0])


ROW_READINGS = ('shift', 'swap', 'slots', 'club_at', 'tick_any')


def split_reading(reading):
    return {k: v for k, v in reading.items() if k in ROW_READINGS}, {k: v for k, v in reading.items() if k not in ROW_READINGS}


def locate(text, firsts, states_, **reading):
    """[(the saved game's name, the game weeks passed `now` the game is read at (None: as saved), the club, the first week)] whose rows (club names apart) are the screen's rows: the clubs of every saved game read as saved
    and as it was after any earlier game week."""
    row_kw, draw_kw = split_reading(reading)
    s = read(text)
    want = [mask(screen_line(text, FIRST_ROW + k)) for k in range(len(s.rows))]
    out = []
    for name, im, _ in states_:
        cur = current(im.img)
        for now in [None] + list(range(cur)):
            for club in range(1, T225.CLUBS + 1):
                for first in firsts:
                    if all(row_line(row_of(im.img, club, w, now, **row_kw), **draw_kw) == want[w - first] for w in range(first, last_week(first) + 1)):
                        out.append((name, now, club, first))
    return out


def highlighted(path):
    """The name of the club the record highlights in the left list (None when it highlights none)."""
    d = json.loads((ROOT / path).read_text(errors='replace'))
    lit = d.get('highlighted') or []
    return lit[0][1].rstrip().rstrip('-').rstrip() if lit else None


def learn(names, hit, text, light, states_):
    """The names a hit gives: the club's (the highlighted one) and its opponents' (the rows' fields): [what contradicts an earlier name]."""
    name, now, club, first = hit
    im = [x for n, x, _ in states_ if n == name][0]
    s = read(text)
    pairs = [(club, light)] if light else []
    for k, r in enumerate(s.rows):
        opp = row_of(im.img, club, first + k, now).opponent
        if opp:
            pairs.append((opp, r.club))
    return [(i, n) for i, n in pairs if names.setdefault(i, n) != n]


def one_to_one(names):
    return len(set(names.values())) == len(names)


def resolve(screens, states_, **reading):
    """({the screen: [hits]}, {the screen: the chosen hit}, the names, [what contradicts]): the hits are located, the screens with one hit give the names, the others take the hit whose names agree with them and are one to one."""
    found, bad = {}, []
    for text, (path, _) in screens.items():
        found[text] = locate(text, fits(text), states_, **reading)
    names, chosen = {}, {}
    todo = sorted(found, key=lambda t: len(found[t]))
    for text in todo:
        for hit in found[text]:
            trial = dict(names)
            if not learn(trial, hit, text, highlighted(screens[text][0]), states_) and one_to_one(trial):
                names.update(trial)
                chosen[text] = hit
                break
    return found, chosen, names, bad


def drawn_exactly(text, hit, names, states_, **reading):
    """The routine's drawing of the hit's club and weeks, with the names learned, is the screen (the left list apart)."""
    name, now, club, first = hit
    im = [x for n, x, _ in states_ if n == name][0]
    row_kw, draw_kw = split_reading(reading)
    rows = [row_of(im.img, club, w, now, **row_kw) for w in range(first, last_week(first) + 1)]
    return differences(draw(rows, lambda i: names.get(i, '?'), **draw_kw), text) == []


KEY_NAMES = {'Prior': T214.PGUP, 'Next': T214.PGDN}


def session_pairs():
    """[(the previous record, the record, the session)] of consecutive steps of the committed sessions (the records with a text and a number)."""
    out = []
    for d in sorted({f.parent for f in (ROOT / 'runs').rglob('step-*.json')}):
        steps = {}
        for f in d.glob('step-*.json'):
            x = json.loads(f.read_text(errors='replace'))
            if isinstance(x, dict) and 'text' in x and 'number' in x:
                steps[x['number']] = x
        for n, x in sorted(steps.items()):
            if n - 1 in steps:
                out.append((steps[n - 1], x, d.relative_to(ROOT).as_posix()))
    return out


def is_list(text):
    lines = text.split('\n')
    return len(lines) == SCREEN_ROWS and 'PgDn,PgUp-more' in lines[20]


def first_of(text):
    """The first week of the screen (None when the values do not fix one)."""
    f = fits(text)
    return f[0] if len(f) == 1 else None


def replay(pairs):
    """From one fixture list and the keys of the next record: the first week the model gives against the screen's: (the counts, [what disagrees])."""
    c, bad = collections.Counter(), []
    for prev, cur, where in pairs:
        if not is_list(prev['text']):
            continue
        first, keys = first_of(prev['text']), cur.get('keys') or []
        if first is None:
            bad.append(f'{where} step {prev["number"]}: the screen does not fix its first week')
            continue
        for key in keys:
            first = page(first, KEY_NAMES.get(key))
            c['PgUp keys' if KEY_NAMES.get(key) == T214.PGUP else 'PgDn keys' if KEY_NAMES.get(key) == T214.PGDN else 'other keys'] += 1
        if is_list(cur['text']):
            seen = first_of(cur['text'])
            if seen != first:
                bad.append(f'{where} step {cur["number"]}: the model gives the first week {first}, the screen {seen}')
            else:
                c['steps that stay on the screen'] += 1
                c['steps that move the first week'] += first != first_of(prev['text'])
        else:
            c['steps that leave the screen'] += 1
    return dict(sorted(c.items())), bad


def invariants(screens, pairs):
    """The saved-game-free checks: every screen is the routine's drawing of the values it shows, at one first week, and the keys of the sessions take one first week to the next."""
    bad, counts = [], collections.Counter()
    firsts = set()
    for text, (f, n) in screens.items():
        found = fits(text)
        if len(found) != 1:
            bad.append((f, f'fits {found}'))
            continue
        firsts.add(found[0])
        s = read(text)
        counts['records'] += n
        counts['rows'] += len(s.rows)
        counts['rows with an attendance'] += sum(r.attendance is not None for r in s.rows)
        counts['rows with a date and no day'] += sum(r.attendance is None and r.date[1] == 0 for r in s.rows)
        counts['rows with an opponent'] += sum(r.club is not None for r in s.rows)
        counts['rows with a score'] += sum(r.score is not None for r in s.rows)
        counts['rows with a tick'] += sum(r.tick for r in s.rows)
    if bad:
        return {}, bad
    counts['screens'] = len(screens)
    counts['distinct first weeks'] = len(firsts)
    c, errs = replay(pairs)
    bad += [('replay', e) for e in errs]
    counts.update({f'replay: {k}': v for k, v in c.items()})
    return dict(sorted(counts.items())), bad


# The readings that each change one rule of 02CA; the screens must lose a hit where the rule is witnessed.
CONTROLS = {
    'the calendar entry of the week, not of the week before': dict(shift=0),
    'the goals exchanged': dict(swap=True),
    'the date drawn with the attendance': dict(both=True),
    'the attendance of the second record only': dict(slots=(2,)),
    'the attendance club byte at +0': dict(club_at=0),
    'the tick on every week of a club that is done': dict(tick_any=True),
}


def survey(states_):
    """Every club, game week of every saved game: the rules of the values 02CA reads: (the counts, [what contradicts])."""
    c, bad = collections.Counter(), []
    for name, im, _ in states_:
        img = im.img
        for club in range(1, T225.CLUBS + 1):
            for week in range(1, LAST_WEEK + 1):
                row = row_of(img, club, week)
                kind, opp, status = calendar(img, club, week)
                c['rows'] += 1
                c['rows with an opponent'] += bool(opp)
                if row.label not in labels_of(week):
                    bad.append(f'{name} club {club} week {week}: the label')
                if opp and status & 0xF >= len(VENUES):
                    bad.append(f'{name} club {club} week {week}: the venue nibble')
                if not opp and status & 0xF:
                    bad.append(f'{name} club {club} week {week}: a venue without an opponent')
                c['neutral rows'] += bool(opp) and status & 0xF == 2
                c['rows with a tick'] += row.tick
                if status >> 4 > 1:
                    c['played rows'] += 1
                    if not opp:
                        bad.append(f'{name} club {club} week {week}: played without an opponent')
                    elif score_of(img, opp, week) != row.score[::-1]:
                        bad.append(f'{name} club {club} week {week}: the opponent\'s score is not the exchange')
                elif any(score_of(img, club, week)):
                    bad.append(f'{name} club {club} week {week}: a score without a played match')
                c['rows with an attendance from the second record'] += bool(attendance(img, club, week, slots=(2,)))
                if row.attendance:
                    c['rows with an attendance'] += 1
                    if not status >> 4 > 1 or not opp:
                        bad.append(f'{name} club {club} week {week}: an attendance without a played match')
    return dict(sorted(c.items())), bad


def state_counts(screens):
    """The counts of the saved games (empty when .cache has none) and what contradicts the rules: [what]."""
    sts = states()
    if not sts:
        return {}, []
    bad, c = [], collections.Counter()
    found, chosen, names, errs = resolve(screens, sts)
    bad += errs
    c['saved games'] = len(sts)
    c['screens'] = len(screens)
    c['screens located in a saved game'] = sum(bool(v) for v in found.values())
    c['screens read as the game was earlier than saved'] = sum(chosen[t][1] is not None for t in chosen)
    c['screens chosen'] = len(chosen)
    c['names learned'] = len(names)
    for text in screens:
        if text not in chosen:
            bad.append(f'{screens[text][0]}: no club and saved game explain the screen')
        elif not drawn_exactly(text, chosen[text], names, sts):
            bad.append(f'{screens[text][0]}: the routine\'s drawing is not the screen')
        else:
            c['screens drawn exactly with the learned names'] += 1
    if not one_to_one(names):
        bad.append('the names are not one to one')
    for prev, cur, where in session_pairs():
        if is_list(cur['text']) and not is_list(prev['text']) and cur['text'] in chosen:
            name, now, club, first = chosen[cur['text']]
            im = [x for n, x, _ in sts if n == name][0]
            if first != open_first(current(im.img) if now is None else now):
                bad.append(f'{where} step {cur["number"]}: the screen opens at the first week {first}, 075D gives {open_first(current(im.img) if now is None else now)}')
            else:
                c['screens opened at 075D\'s first week'] += 1
                c[f'openings at the first week {first}'] += 1
    for label, reading in CONTROLS.items():
        lost = {t for t in screens if t in chosen and not locate(t, [chosen[t][3]], [s for s in sts if s[0] == chosen[t][0]], **reading)}
        c['controls refused'] += bool(lost)
        c[f'control {label}: screens lost'] = len(lost)
    s, errs = survey(sts)
    bad += errs
    c.update({f'survey: {k}': v for k, v in s.items()})
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T234 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T234 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens, session_pairs())
    if bad:
        raise SystemExit(f'T234 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T234 screens ok: {counts["screens"]} distinct screens of {counts["records"]} records, every one drawn exactly by the routine from the values it shows; {counts}')
    state, bad = state_counts(screens)
    if bad:
        raise SystemExit(f'T234 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T234 states ok: {state}')
    else:
        print('T234 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T234 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T234 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T234', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
