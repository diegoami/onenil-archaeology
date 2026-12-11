#!/usr/bin/env python3
"""T231: the fixtures of a game week (1B55:42D7, with the list builders 1B55:421A and 1B55:791E, the sort 1B55:7826 and the match line 1B55:167D): the screen's drawing, the list a week has in a saved game and the paging

    python3 runs/T231/check.py --check       the listing and the tables (committed); the committed screens: every fixtures screen is the screen the routine draws from the values it shows; then, with .cache, the lists the saved games' calendars give
    python3 runs/T231/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F228 cites are present (the screen 1B55:42D7, the list 1B55:421A, the match line 1B55:167D, the sort 1B55:791E with 1B55:7826 and the decimal 232A:07C9) and the stored screens and tables the routine reads (DS:2906, DS:4342, DS:1CFC, the classes DS:A26A, the blocks DS:1327).
2. The screens (committed step records, 80 x 25 text): each distinct screen is read into its values (the game week, the number of the first row and for each row the tick, the match line and the competition's label) and drawn again by the routine's drawing: the drawing is the committed screen exactly, the rows are numbered from the first, and the rows of two screens of one week agree.
3. The states (private, .cache/saves; rule 14): for each saved game and each game week the list 421A builds from the calendar is checked against the rules (every club once, each fixture the other's too, the sorted weeks hold the five blocks of eight), the labels are the competition's, and the paging reaches the windows the screens show.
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


T228 = _load(228)
T219 = _load(219)
T214 = _load(214)
T227 = T228.T227
T225 = T228.T225
T221 = T228.T221
T216 = T228.T216
T215 = T228.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x2906, 545): 'bf5e268e21ea2ed0a6f1e2fc9bc9465d6f1e991824f3ca0215da98645eb78f30',      # the stored screen of the list
    (0x4342, 36): '39a306940e1cc2d07bd16cbf778370969eaf691c4d8fb41205fb98cf9364807d',      # the stored screen of the game name box
    (0x1CFC, 18): 'cc68127f8158b07df2ab0adbb463ec11af93641604bdd651d2d6644360fffaa5',      # the stored screen of the watch key
    (0xA26A, 59): '8f73cee8a35bcc6ce979ec71e19d5ebe1207af09855c091b2b53f6c909e84232',      # the class of each game week
    (0x1327, 6): '3ecef5ee2b7e522696290ab7abc6d26ea2dd709e860160ee2c46b9ca70a5934b',      # the first position of each block of the sort
}
STRINGS = [   # (file, address, the text): the strings of the code segment, a length byte and its letters
    ('seg_1B55_07.asm', '42D5', '\xfb'),
]
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_07.asm', '42D7', 'enter 0x110, 0'),
    ('seg_1B55_07.asm', '42DB', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '42DE', 'inc ax'),
    ('seg_1B55_07.asm', '42DF', 'cmp ax, 0x3a'),
    ('seg_1B55_07.asm', '42E2', 'jbe 0x42e7'),
    ('seg_1B55_07.asm', '42E4', 'jmp 0x44d8'),
    ('seg_1B55_07.asm', '42E7', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '42EA', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_1B55_07.asm', '42EF', 'jne 0x42fa'),
    ('seg_1B55_07.asm', '42F1', 'push word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '42F4', 'push cs'),
    ('seg_1B55_07.asm', '42F5', 'call 0x791e'),
    ('seg_1B55_07.asm', '42F8', 'jmp 0x4301'),
    ('seg_1B55_07.asm', '42FA', 'push word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '42FD', 'push cs'),
    ('seg_1B55_07.asm', '42FE', 'call 0x421a'),
    ('seg_1B55_07.asm', '4301', 'cmp word ptr [0xd686], 0'),
    ('seg_1B55_07.asm', '4306', 'jne 0x430b'),
    ('seg_1B55_07.asm', '4308', 'jmp 0x44d8'),
    ('seg_1B55_07.asm', '430B', 'mov word ptr [bp - 8], 1'),
    ('seg_1B55_07.asm', '4310', 'mov byte ptr [bp - 1], 1'),
    ('seg_1B55_07.asm', '4314', 'mov di, 0x2906'),
    ('seg_1B55_07.asm', '4317', 'push ds'),
    ('seg_1B55_07.asm', '4318', 'push di'),
    ('seg_1B55_07.asm', '4319', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '431C', 'push ds'),
    ('seg_1B55_07.asm', '431D', 'push di'),
    ('seg_1B55_07.asm', '431E', 'call far 232A:052F'),
    ('seg_1B55_07.asm', '4323', 'mov di, 0x4342'),
    ('seg_1B55_07.asm', '4326', 'push ds'),
    ('seg_1B55_07.asm', '4327', 'push di'),
    ('seg_1B55_07.asm', '4328', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '432B', 'push ds'),
    ('seg_1B55_07.asm', '432C', 'push di'),
    ('seg_1B55_07.asm', '432D', 'call far 232A:052F'),
    ('seg_1B55_07.asm', '4332', 'push 0xb'),
    ('seg_1B55_07.asm', '4334', 'lea di, [bp - 0x10a]'),
    ('seg_1B55_07.asm', '4338', 'push ss'),
    ('seg_1B55_07.asm', '4339', 'push di'),
    ('seg_1B55_07.asm', '433A', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '433D', 'xor dx, dx'),
    ('seg_1B55_07.asm', '433F', 'push dx'),
    ('seg_1B55_07.asm', '4340', 'push ax'),
    ('seg_1B55_07.asm', '4341', 'call far 232A:07C9'),
    ('seg_1B55_07.asm', '4346', 'push 2'),
    ('seg_1B55_07.asm', '4348', 'push 0x18'),
    ('seg_1B55_07.asm', '434A', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '434D', 'push ds'),
    ('seg_1B55_07.asm', '434E', 'push di'),
    ('seg_1B55_07.asm', '434F', 'call far 232A:030C'),
    ('seg_1B55_07.asm', '4354', 'mov word ptr [bp - 6], 6'),
    ('seg_1B55_07.asm', '4359', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_07.asm', '435C', 'xor ah, ah'),
    ('seg_1B55_07.asm', '435E', 'add ax, word ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4361', 'dec ax'),
    ('seg_1B55_07.asm', '4362', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_07.asm', '4365', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4368', 'add ax, 0xf'),
    ('seg_1B55_07.asm', '436B', 'mov word ptr [bp - 0xc], ax'),
    ('seg_1B55_07.asm', '436E', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4371', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '4374', 'jbe 0x4379'),
    ('seg_1B55_07.asm', '4376', 'jmp 0x4456'),
    ('seg_1B55_07.asm', '4379', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_07.asm', '437C', 'jmp 0x4381'),
    ('seg_1B55_07.asm', '437E', 'inc word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4381', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4384', 'cmp ax, word ptr [0xd686]'),
    ('seg_1B55_07.asm', '4388', 'jbe 0x438d'),
    ('seg_1B55_07.asm', '438A', 'jmp 0x444b'),
    ('seg_1B55_07.asm', '438D', 'push 5'),
    ('seg_1B55_07.asm', '438F', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_07.asm', '4393', 'push ss'),
    ('seg_1B55_07.asm', '4394', 'push di'),
    ('seg_1B55_07.asm', '4395', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '4398', 'xor dx, dx'),
    ('seg_1B55_07.asm', '439A', 'push dx'),
    ('seg_1B55_07.asm', '439B', 'push ax'),
    ('seg_1B55_07.asm', '439C', 'call far 232A:07C9'),
    ('seg_1B55_07.asm', '43A1', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_07.asm', '43A4', 'push ax'),
    ('seg_1B55_07.asm', '43A5', 'push 0x11'),
    ('seg_1B55_07.asm', '43A7', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '43AA', 'push ds'),
    ('seg_1B55_07.asm', '43AB', 'push di'),
    ('seg_1B55_07.asm', '43AC', 'call far 232A:030C'),
    ('seg_1B55_07.asm', '43B1', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '43B4', 'mov si, ax'),
    ('seg_1B55_07.asm', '43B6', 'shl ax, 1'),
    ('seg_1B55_07.asm', '43B8', 'add ax, si'),
    ('seg_1B55_07.asm', '43BA', 'mov dx, ax'),
    ('seg_1B55_07.asm', '43BC', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '43BF', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_07.asm', '43C3', 'xor ah, ah'),
    ('seg_1B55_07.asm', '43C5', 'imul ax, ax, 0xae'),
    ('seg_1B55_07.asm', '43C9', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_07.asm', '43CD', 'add di, ax'),
    ('seg_1B55_07.asm', '43CF', 'add di, dx'),
    ('seg_1B55_07.asm', '43D1', 'add di, 0xff4f'),
    ('seg_1B55_07.asm', '43D5', 'mov word ptr [bp - 0x10], di'),
    ('seg_1B55_07.asm', '43D8', 'mov word ptr [bp - 0xe], es'),
    ('seg_1B55_07.asm', '43DB', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '43DE', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_07.asm', '43E2', 'xor ah, ah'),
    ('seg_1B55_07.asm', '43E4', 'imul ax, ax, 0x3e'),
    ('seg_1B55_07.asm', '43E7', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '43EB', 'add di, ax'),
    ('seg_1B55_07.asm', '43ED', 'cmp byte ptr es:[di - 4], 0'),
    ('seg_1B55_07.asm', '43F2', 'je 0x440b'),
    ('seg_1B55_07.asm', '43F4', 'push 0xe'),
    ('seg_1B55_07.asm', '43F6', 'mov di, 0x42d5'),
    ('seg_1B55_07.asm', '43F9', 'push cs'),
    ('seg_1B55_07.asm', '43FA', 'push di'),
    ('seg_1B55_07.asm', '43FB', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_07.asm', '43FE', 'push ax'),
    ('seg_1B55_07.asm', '43FF', 'push 0x13'),
    ('seg_1B55_07.asm', '4401', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '4404', 'push ds'),
    ('seg_1B55_07.asm', '4405', 'push di'),
    ('seg_1B55_07.asm', '4406', 'call far 232A:041B'),
    ('seg_1B55_07.asm', '440B', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '440E', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_07.asm', '4412', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4414', 'push ax'),
    ('seg_1B55_07.asm', '4415', 'push word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4418', 'push word ptr [bp - 6]'),
    ('seg_1B55_07.asm', '441B', 'push 0x27'),
    ('seg_1B55_07.asm', '441D', 'push cs'),
    ('seg_1B55_07.asm', '441E', 'call 0x167d'),
    ('seg_1B55_07.asm', '4421', 'push 5'),
    ('seg_1B55_07.asm', '4423', 'lea di, [bp - 0x110]'),
    ('seg_1B55_07.asm', '4427', 'push ss'),
    ('seg_1B55_07.asm', '4428', 'push di'),
    ('seg_1B55_07.asm', '4429', 'les di, ptr [bp - 0x10]'),
    ('seg_1B55_07.asm', '442C', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_07.asm', '442F', 'push ax'),
    ('seg_1B55_07.asm', '4430', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4433', 'push ax'),
    ('seg_1B55_07.asm', '4434', 'push cs'),
    ('seg_1B55_07.asm', '4435', 'call 0x142b'),
    ('seg_1B55_07.asm', '4438', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_07.asm', '443B', 'push ax'),
    ('seg_1B55_07.asm', '443C', 'push 0x3e'),
    ('seg_1B55_07.asm', '443E', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '4441', 'push ds'),
    ('seg_1B55_07.asm', '4442', 'push di'),
    ('seg_1B55_07.asm', '4443', 'call far 232A:041B'),
    ('seg_1B55_07.asm', '4448', 'inc word ptr [bp - 6]'),
    ('seg_1B55_07.asm', '444B', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_07.asm', '444E', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '4451', 'je 0x4456'),
    ('seg_1B55_07.asm', '4453', 'jmp 0x437e'),
    ('seg_1B55_07.asm', '4456', 'mov di, 0x1cfc'),
    ('seg_1B55_07.asm', '4459', 'push ds'),
    ('seg_1B55_07.asm', '445A', 'push di'),
    ('seg_1B55_07.asm', '445B', 'mov di, 0xdd5c'),
    ('seg_1B55_07.asm', '445E', 'push ds'),
    ('seg_1B55_07.asm', '445F', 'push di'),
    ('seg_1B55_07.asm', '4460', 'call far 232A:052F'),
    ('seg_1B55_07.asm', '4465', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_07.asm', '4468', 'xor ah, ah'),
    ('seg_1B55_07.asm', '446A', 'add ax, 5'),
    ('seg_1B55_07.asm', '446D', 'push ax'),
    ('seg_1B55_07.asm', '446E', 'push 0x13'),
    ('seg_1B55_07.asm', '4470', 'push 1'),
    ('seg_1B55_07.asm', '4472', 'call far 232A:0203'),
    ('seg_1B55_07.asm', '4477', 'push word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '447A', 'push 1'),
    ('seg_1B55_07.asm', '447C', 'push word ptr [0xd686]'),
    ('seg_1B55_07.asm', '4480', 'push 0x17'),
    ('seg_1B55_07.asm', '4482', 'push 0x16'),
    ('seg_1B55_07.asm', '4484', 'call far 232A:0167'),
    ('seg_1B55_07.asm', '4489', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_07.asm', '448D', 'push es'),
    ('seg_1B55_07.asm', '448E', 'push di'),
    ('seg_1B55_07.asm', '448F', 'les di, ptr [0xdd58]'),
    ('seg_1B55_07.asm', '4493', 'push es'),
    ('seg_1B55_07.asm', '4494', 'push di'),
    ('seg_1B55_07.asm', '4495', 'push 0xfa0'),
    ('seg_1B55_07.asm', '4498', 'call far 26C9:0A12'),
    ('seg_1B55_07.asm', '449D', 'call far 232A:099B'),
    ('seg_1B55_07.asm', '44A2', 'mov al, byte ptr [0xde88]'),
    ('seg_1B55_07.asm', '44A5', 'cmp al, 2'),
    ('seg_1B55_07.asm', '44A7', 'jne 0x44b9'),
    ('seg_1B55_07.asm', '44A9', 'mov di, word ptr [bp - 0xa]'),
    ('seg_1B55_07.asm', '44AC', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_07.asm', '44B0', 'xor ah, ah'),
    ('seg_1B55_07.asm', '44B2', 'push ax'),
    ('seg_1B55_07.asm', '44B3', 'push cs'),
    ('seg_1B55_07.asm', '44B4', 'call 0x4119'),
    ('seg_1B55_07.asm', '44B7', 'jmp 0x44ce'),
    ('seg_1B55_07.asm', '44B9', 'lea di, [bp - 1]'),
    ('seg_1B55_07.asm', '44BC', 'push ss'),
    ('seg_1B55_07.asm', '44BD', 'push di'),
    ('seg_1B55_07.asm', '44BE', 'lea di, [bp - 8]'),
    ('seg_1B55_07.asm', '44C1', 'push ss'),
    ('seg_1B55_07.asm', '44C2', 'push di'),
    ('seg_1B55_07.asm', '44C3', 'push 0x10'),
    ('seg_1B55_07.asm', '44C5', 'push word ptr [0xd686]'),
    ('seg_1B55_07.asm', '44C9', 'call far 232A:0FD7'),
    ('seg_1B55_07.asm', '44CE', 'cmp byte ptr [0xde88], 1'),
    ('seg_1B55_07.asm', '44D3', 'je 0x44d8'),
    ('seg_1B55_07.asm', '44D5', 'jmp 0x4314'),
    ('seg_1B55_07.asm', '44D8', 'leave'),
    ('seg_1B55_07.asm', '44D9', 'retf 2'),
    ('seg_1B55_07.asm', '421A', 'enter 0xb6, 0'),
    ('seg_1B55_07.asm', '421E', 'xor ax, ax'),
    ('seg_1B55_07.asm', '4220', 'mov word ptr [0xd686], ax'),
    ('seg_1B55_07.asm', '4223', 'lea di, [bp - 0xb0]'),
    ('seg_1B55_07.asm', '4227', 'push ss'),
    ('seg_1B55_07.asm', '4228', 'push di'),
    ('seg_1B55_07.asm', '4229', 'push 0xb0'),
    ('seg_1B55_07.asm', '422C', 'push 0'),
    ('seg_1B55_07.asm', '422E', 'call far 24BC:0222'),
    ('seg_1B55_07.asm', '4233', 'mov word ptr [bp - 0xb2], 1'),
    ('seg_1B55_07.asm', '4239', 'jmp 0x423f'),
    ('seg_1B55_07.asm', '423B', 'inc word ptr [bp - 0xb2]'),
    ('seg_1B55_07.asm', '423F', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4242', 'mov si, ax'),
    ('seg_1B55_07.asm', '4244', 'shl ax, 1'),
    ('seg_1B55_07.asm', '4246', 'add ax, si'),
    ('seg_1B55_07.asm', '4248', 'mov dx, ax'),
    ('seg_1B55_07.asm', '424A', 'mov di, word ptr [bp - 0xb2]'),
    ('seg_1B55_07.asm', '424E', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_1B55_07.asm', '4252', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4254', 'imul ax, ax, 0xae'),
    ('seg_1B55_07.asm', '4258', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_07.asm', '425C', 'add di, ax'),
    ('seg_1B55_07.asm', '425E', 'add di, dx'),
    ('seg_1B55_07.asm', '4260', 'add di, 0xff4f'),
    ('seg_1B55_07.asm', '4264', 'mov word ptr [bp - 0xb6], di'),
    ('seg_1B55_07.asm', '4268', 'mov word ptr [bp - 0xb4], es'),
    ('seg_1B55_07.asm', '426C', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_1B55_07.asm', '4271', 'je 0x42c6'),
    ('seg_1B55_07.asm', '4273', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '4277', 'and al, 0xf'),
    ('seg_1B55_07.asm', '4279', 'or al, al'),
    ('seg_1B55_07.asm', '427B', 'je 0x42c6'),
    ('seg_1B55_07.asm', '427D', 'mov di, word ptr [bp - 0xb2]'),
    ('seg_1B55_07.asm', '4281', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_1B55_07.asm', '4285', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4287', 'mov di, ax'),
    ('seg_1B55_07.asm', '4289', 'cmp byte ptr [bp + di - 0xb1], 0'),
    ('seg_1B55_07.asm', '428E', 'jne 0x42c6'),
    ('seg_1B55_07.asm', '4290', 'mov di, word ptr [bp - 0xb2]'),
    ('seg_1B55_07.asm', '4294', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_1B55_07.asm', '4298', 'xor ah, ah'),
    ('seg_1B55_07.asm', '429A', 'mov di, ax'),
    ('seg_1B55_07.asm', '429C', 'mov byte ptr [bp + di - 0xb1], 1'),
    ('seg_1B55_07.asm', '42A1', 'les di, ptr [bp - 0xb6]'),
    ('seg_1B55_07.asm', '42A5', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_07.asm', '42A9', 'xor ah, ah'),
    ('seg_1B55_07.asm', '42AB', 'mov di, ax'),
    ('seg_1B55_07.asm', '42AD', 'mov byte ptr [bp + di - 0xb1], 1'),
    ('seg_1B55_07.asm', '42B2', 'inc word ptr [0xd686]'),
    ('seg_1B55_07.asm', '42B6', 'mov di, word ptr [bp - 0xb2]'),
    ('seg_1B55_07.asm', '42BA', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_1B55_07.asm', '42BE', 'mov di, word ptr [0xd686]'),
    ('seg_1B55_07.asm', '42C2', 'mov byte ptr [di - 0x2b05], al'),
    ('seg_1B55_07.asm', '42C6', 'cmp word ptr [bp - 0xb2], 0xb0'),
    ('seg_1B55_07.asm', '42CC', 'je 0x42d1'),
    ('seg_1B55_07.asm', '42CE', 'jmp 0x423b'),
    ('seg_1B55_07.asm', '42D1', 'leave'),
    ('seg_1B55_07.asm', '42D2', 'retf 2'),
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
    ('seg_1B55_12.asm', '7826', 'enter 6, 0'),
    ('seg_1B55_12.asm', '782A', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_12.asm', '782D', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_12.asm', '7830', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7833', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_12.asm', '7836', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_12.asm', '7839', 'add ax, word ptr [bp + 6]'),
    ('seg_1B55_12.asm', '783C', 'shr ax, 1'),
    ('seg_1B55_12.asm', '783E', 'mov di, ax'),
    ('seg_1B55_12.asm', '7840', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_12.asm', '7844', 'xor ah, ah'),
    ('seg_1B55_12.asm', '7846', 'shl ax, 4'),
    ('seg_1B55_12.asm', '7849', 'les di, ptr [0xd7b2]'),
    ('seg_1B55_12.asm', '784D', 'add di, ax'),
    ('seg_1B55_12.asm', '784F', 'add di, 0xfff0'),
    ('seg_1B55_12.asm', '7853', 'push es'),
    ('seg_1B55_12.asm', '7854', 'push di'),
    ('seg_1B55_12.asm', '7855', 'mov di, 0xd792'),
    ('seg_1B55_12.asm', '7858', 'push ds'),
    ('seg_1B55_12.asm', '7859', 'push di'),
    ('seg_1B55_12.asm', '785A', 'push 0xf'),
    ('seg_1B55_12.asm', '785C', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7861', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7864', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_12.asm', '7868', 'xor ah, ah'),
    ('seg_1B55_12.asm', '786A', 'shl ax, 4'),
    ('seg_1B55_12.asm', '786D', 'les di, ptr [0xd7b2]'),
    ('seg_1B55_12.asm', '7871', 'add di, ax'),
    ('seg_1B55_12.asm', '7873', 'add di, 0xfff0'),
    ('seg_1B55_12.asm', '7877', 'push es'),
    ('seg_1B55_12.asm', '7878', 'push di'),
    ('seg_1B55_12.asm', '7879', 'mov di, 0xd792'),
    ('seg_1B55_12.asm', '787C', 'push ds'),
    ('seg_1B55_12.asm', '787D', 'push di'),
    ('seg_1B55_12.asm', '787E', 'call far 26C9:0C44'),
    ('seg_1B55_12.asm', '7883', 'jae 0x788a'),
    ('seg_1B55_12.asm', '7885', 'inc word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7888', 'jmp 0x7861'),
    ('seg_1B55_12.asm', '788A', 'mov di, 0xd792'),
    ('seg_1B55_12.asm', '788D', 'push ds'),
    ('seg_1B55_12.asm', '788E', 'push di'),
    ('seg_1B55_12.asm', '788F', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '7892', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_12.asm', '7896', 'xor ah, ah'),
    ('seg_1B55_12.asm', '7898', 'shl ax, 4'),
    ('seg_1B55_12.asm', '789B', 'les di, ptr [0xd7b2]'),
    ('seg_1B55_12.asm', '789F', 'add di, ax'),
    ('seg_1B55_12.asm', '78A1', 'add di, 0xfff0'),
    ('seg_1B55_12.asm', '78A5', 'push es'),
    ('seg_1B55_12.asm', '78A6', 'push di'),
    ('seg_1B55_12.asm', '78A7', 'call far 26C9:0C44'),
    ('seg_1B55_12.asm', '78AC', 'jae 0x78b3'),
    ('seg_1B55_12.asm', '78AE', 'dec word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78B1', 'jmp 0x788a'),
    ('seg_1B55_12.asm', '78B3', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '78B6', 'cmp ax, word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78B9', 'ja 0x78e5'),
    ('seg_1B55_12.asm', '78BB', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '78BE', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_12.asm', '78C2', 'xor ah, ah'),
    ('seg_1B55_12.asm', '78C4', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_12.asm', '78C7', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78CA', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_1B55_12.asm', '78CE', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '78D1', 'mov byte ptr [di - 0x2b05], al'),
    ('seg_1B55_12.asm', '78D5', 'mov al, byte ptr [bp - 6]'),
    ('seg_1B55_12.asm', '78D8', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78DB', 'mov byte ptr [di - 0x2b05], al'),
    ('seg_1B55_12.asm', '78DF', 'inc word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '78E2', 'dec word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78E5', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '78E8', 'cmp ax, word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78EB', 'ja 0x78f0'),
    ('seg_1B55_12.asm', '78ED', 'jmp 0x7861'),
    ('seg_1B55_12.asm', '78F0', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_12.asm', '78F3', 'cmp ax, word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78F6', 'jae 0x7905'),
    ('seg_1B55_12.asm', '78F8', 'push word ptr [bp + 8]'),
    ('seg_1B55_12.asm', '78FB', 'push word ptr [bp - 4]'),
    ('seg_1B55_12.asm', '78FE', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_12.asm', '7901', 'push di'),
    ('seg_1B55_12.asm', '7902', 'call 0x7826'),
    ('seg_1B55_12.asm', '7905', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7908', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_12.asm', '790B', 'jae 0x791a'),
    ('seg_1B55_12.asm', '790D', 'push word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7910', 'push word ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7913', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_12.asm', '7916', 'push di'),
    ('seg_1B55_12.asm', '7917', 'call 0x7826'),
    ('seg_1B55_12.asm', '791A', 'leave'),
    ('seg_1B55_12.asm', '791B', 'ret 6'),
    ('seg_1B55_12.asm', '791E', 'enter 4, 0'),
    ('seg_1B55_12.asm', '7922', 'push word ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7925', 'push cs'),
    ('seg_1B55_12.asm', '7926', 'call 0x421a'),
    ('seg_1B55_12.asm', '7929', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_12.asm', '792E', 'jmp 0x7933'),
    ('seg_1B55_12.asm', '7930', 'inc word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7933', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7936', 'mov al, byte ptr [di + 0x1327]'),
    ('seg_1B55_12.asm', '793A', 'xor ah, ah'),
    ('seg_1B55_12.asm', '793C', 'push ax'),
    ('seg_1B55_12.asm', '793D', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_12.asm', '7940', 'mov al, byte ptr [di + 0x1327]'),
    ('seg_1B55_12.asm', '7944', 'xor ah, ah'),
    ('seg_1B55_12.asm', '7946', 'add ax, 7'),
    ('seg_1B55_12.asm', '7949', 'push ax'),
    ('seg_1B55_12.asm', '794A', 'push bp'),
    ('seg_1B55_12.asm', '794B', 'call 0x7826'),
    ('seg_1B55_12.asm', '794E', 'cmp word ptr [bp - 2], 5'),
    ('seg_1B55_12.asm', '7952', 'jne 0x7930'),
    ('seg_1B55_12.asm', '7954', 'leave'),
    ('seg_1B55_12.asm', '7955', 'retf 2'),
    ('seg_232A_01.asm', '07C9', 'enter 0x16, 0'),
    ('seg_232A_01.asm', '07CD', 'push word ptr [bp + 8]'),
    ('seg_232A_01.asm', '07D0', 'push word ptr [bp + 6]'),
    ('seg_232A_01.asm', '07D3', 'push 0'),
    ('seg_232A_01.asm', '07D5', 'lea di, [bp - 0x16]'),
    ('seg_232A_01.asm', '07D8', 'push ss'),
    ('seg_232A_01.asm', '07D9', 'push di'),
    ('seg_232A_01.asm', '07DA', 'push 0x14'),
    ('seg_232A_01.asm', '07DC', 'call far 26C9:190A'),
    ('seg_232A_01.asm', '07E1', 'lea di, [bp - 0x16]'),
    ('seg_232A_01.asm', '07E4', 'push ss'),
    ('seg_232A_01.asm', '07E5', 'push di'),
    ('seg_232A_01.asm', '07E6', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '07E9', 'push es'),
    ('seg_232A_01.asm', '07EA', 'push di'),
    ('seg_232A_01.asm', '07EB', 'push 0x14'),
    ('seg_232A_01.asm', '07ED', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '07F2', 'leave'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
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

SCREEN_ROWS, SCREEN_COLS = 25, 80
LAST_WEEK = 57                       # 42DB ... 42E2: the week + 1 is at most 0x3A, else the routine returns
HEADER = (2, 24)                     # 434C: 030C(the week, 2, 0x18): right-aligned
FIRST_ROW = 6                        # 4354: the row of the first entry
PAGE = 16                            # 436B ... 4371, 44C3: the entries first ... first + 15, the navigator's page
NUMBER_COL, TICK_COL, MATCH_COL, LABEL_COL = 17, 19, 39, 62      # 43A5, 43FF, 441B, 443C
NUMBER_CELLS, LABEL_CELLS = (16, 17), (62, 79)         # the cells of the frame the number and the label stand in (the label's box: 18 cells, the longest label has 18 letters)
TICK = '\u221a'                      # 42D5: the letter 0xFB (the tick of the screens)
CLUB_RECORD, DONE_AT = 62, 0x3A      # 43E4, 43ED: the club's record and its byte +0x3A (the tick of the row)
ENTRY_BASE, ENTRY_SIZE = 3, 174      # 4254, 4242: the calendar's 3 bytes a week, 174 a club; the first week is the entry 0
UNSORTED = (0,)                      # the classes DS:A26A of the weeks whose list is sorted (42EA)
BLOCKS = (1, 9, 17, 25, 33)          # 7936: DS:1327 + k, the first position of the five blocks of eight
BLOCK = 8

Match = collections.namedtuple('Match', 'home away goals ticks')
Row = collections.namedtuple('Row', 'done match label')
Screen = collections.namedtuple('Screen', 'week first rows')


def class_of(week):
    return DS[0xA26A + week]


def is_sorted_week(week):
    """42EA: the week's class is 0: the list is `791E`'s (sorted in blocks), else `421A`'s."""
    return class_of(week) in UNSORTED


def labels():
    """Every label the competition can give a match of a game week 1 ... 57 (T227's 1B55:142B)."""
    return {T227.competition(week, kind) for week in range(1, LAST_WEEK + 1) for kind in range(9)}


LABELS = labels()


def overlay(cv, addr):
    """232A:052F over a screen: the cells of the stored screen that are not blank are written, the others stay."""
    for r, line in enumerate(T221.template(addr), 1):
        for c, ch in enumerate(line, 1):
            if ch != ' ':
                cv.left(r, c, ch)


def entry_of(match):
    return dict(home=match.home, away=match.away, goals=match.goals, ticks=list(match.ticks), leg1=None, leg2=None)


def draw(s):
    """1B55:42D7: the stored screens DS:2906 and DS:4342, the game week, the rows (the number, the tick, the match line 167D, the label), then DS:1CFC with the watch key."""
    cv = T221.Canvas(T221.template(0x2906))
    overlay(cv, 0x4342)
    cv.right(*HEADER, str(s.week))
    for k, row in enumerate(s.rows):
        r = FIRST_ROW + k
        cv.right(r, NUMBER_COL, str(s.first + k))
        if row.done:
            cv.left(r, TICK_COL, TICK)
        T219.draw_match(cv, r, MATCH_COL, entry_of(row.match), False)
        cv.left(r, LABEL_COL, row.label)
    overlay(cv, 0x1CFC)
    return cv.lines()


# ---------------------------------------------------------------- the screens

def cells(rows, row, first, last):
    return rows[row - 1][first - 1:last]


def number(text):
    return int(text) if text.isdigit() else None


def read(text):
    """The screen's values read off its 25 rows: the game week, the number of the first row and the rows (the rows run from the row 6 until the first without a number); None for a value that is not there."""
    rows = [l.ljust(SCREEN_COLS) for l in text.split('\n')]
    week = number(cells(rows, HEADER[0], 22, HEADER[1]).strip())
    out, first = [], None
    for k in range(PAGE):
        r = FIRST_ROW + k
        n = number(cells(rows, r, *NUMBER_CELLS).strip())
        if n is None:
            break
        if first is None:
            first = n
        match = T219.parse_match(rows[r - 1], MATCH_COL)
        out.append(Row(cells(rows, r, TICK_COL, TICK_COL) == TICK, None if match is None else Match(match['home'], match['away'], match['goals'], tuple(match['ticks'])),
                       cells(rows, r, *LABEL_CELLS).strip()))
    return Screen(week, first, tuple(out))


def corpus_screens():
    """({the screen (the 25 rows by text): [the first record, the number of records]})."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'FIXTURES FOR GAME' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != SCREEN_ROWS or not lines[1].lstrip('\u2502 ').startswith('FIXTURES FOR GAME #'):
            continue
        key = '\n'.join(l.rstrip() for l in lines)
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
    return seen


def differences(text):
    """The rows where the screen is not what the routine draws from the values it shows: [(the row, what is drawn, what the screen has)]; the screen which does not read is one difference."""
    s = read(text)
    if s.week is None or not s.rows or any(row.match is None for row in s.rows):
        return [(0, 'a value', 'unreadable')]
    return [(r, a, b) for r, (a, b) in enumerate(zip(draw(s), text.split('\n')), 1) if a != b.rstrip()]


def explain(text):
    """What disagrees between the screen and the drawing (empty when nothing)."""
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


def screen_rules(s):
    """The rules of a screen's values: [what]."""
    errs = []
    if not 0 <= s.week <= LAST_WEEK:
        errs.append('the week')
    if s.first < 1:
        errs.append('the first row')
    if not 1 <= len(s.rows) <= PAGE:
        errs.append('the rows')
    for row in s.rows:
        if row.match.home == row.match.away:
            errs.append('a club against itself')
        if row.label not in LABELS:
            errs.append('the label')
    return sorted(set(errs), key=errs.index)


def invariants(screens):
    bad, counts, rows_of = [], collections.Counter(), {}
    for text, (f, n) in screens.items():
        errs = explain(text)
        if not errs:
            errs = screen_rules(read(text))
        if errs:
            bad.append((f, errs[0]))
            continue
        s = read(text)
        for k, row in enumerate(s.rows):
            if rows_of.setdefault((s.week, s.first + k), row) != row:
                bad.append((f, 'the rows of two screens of the week disagree'))
    if bad:
        return {}, bad
    ss = [read(t) for t in screens]
    counts['screens'] = len(screens)
    counts['records'] = sum(n for _, n in screens.values())
    counts['weeks'] = len({s.week for s in ss})
    counts['rows'] = sum(len(s.rows) for s in ss)
    counts['distinct rows'] = len(rows_of)
    counts['rows with a tick'] = sum(row.done for s in ss for row in s.rows)
    counts['rows with a score'] = sum(row.match.goals is not None for s in ss for row in s.rows)
    counts['labels'] = len({row.label for s in ss for row in s.rows})
    counts['screens from the second row'] = sum(s.first > 1 for s in ss)
    return dict(sorted(counts.items())), bad


# ---------------------------------------------------------------- the states

def blocks():
    return T228.blocks()


def states():
    return T227.states()


def calendar(img, club, week, shift=1):
    """The club's calendar entry of the game week (DS:D7CA + 174 club + 3 week - 0xB1): (the kind, the opponent, the venue and status byte); `shift` changes the reading of the week's index."""
    o = blocks()['[DS:D7CA]'] + ENTRY_SIZE * (club - 1) + ENTRY_BASE * (week - shift)
    return img[o], img[o + 1], img[o + 2]


def fixtures(img, week, shift=1, paired=True, venue=True, by_number=False):
    """1B55:421A: the clubs in the order of DS:D7D6 whose entry of the week has an opponent and a venue nibble and that are not yet paired: [(club, opponent, kind, status)] (the listed club is the home one);
    the arguments change one reading (the controls)."""
    b = blocks()
    seen, out = set(), []
    order = range(1, T225.CLUBS + 1) if by_number else [img[b['DS:D7D6'] + i] for i in range(T225.CLUBS)]
    for club in order:
        kind, opp, status = calendar(img, club, week, shift)
        if opp and (status & 0xF or not venue) and (club not in seen or not paired):
            seen.update((club, opp))
            out.append((club, opp, kind, status))
    return out


def list_errors(img, week):
    """What the list of the week contradicts: [what]; the sorted weeks hold the five blocks of eight."""
    errs, items = [], fixtures(img, week)
    clubs = [c for c, *_ in items] + [o for _, o, *_ in items]
    if len(set(clubs)) != len(clubs):
        errs.append('a club twice')
    for club, opp, kind, status in items:
        back = calendar(img, opp, week)
        if back[1] != club:
            errs.append('the opponent does not face the club')
        if (status & 0xF, back[2] & 0xF) not in ((1, 0), (2, 2)):
            errs.append('the venues')
        if T227.competition(week, kind) not in LABELS:
            errs.append('the label')
    if is_sorted_week(week) and items and len(items) != len(BLOCKS) * BLOCK:
        errs.append('the sorted list is not five blocks of eight')
    return sorted(set(errs), key=errs.index)


def reachable(count, first, page=PAGE):
    """Whether the first row `first` of a window is reached by the navigator from the opening (1, 1): the keys move the window by one row at a time or by pages."""
    seen, todo = set(), [(1, 1)]
    while todo:
        top, row = todo.pop()
        if (top, row) in seen:
            continue
        seen.add((top, row))
        todo += [T214.navigate(count, page, top, row, key) for key in (T214.DOWN, T214.UP, T214.PGDN, T214.PGUP, T214.HOME, T214.END)]
    return any(top == first for top, _ in seen)


def shows(s, items, week):
    """The screen is the window of the list: its rows are the entries first ... first + 15 (as many as there are) and the labels the competition's."""
    window = items[s.first - 1:s.first - 1 + PAGE]
    return s.week == week and len(window) == len(s.rows) and all(T227.competition(week, kind) == row.label for (_, _, kind, _), row in zip(window, s.rows))


def matches(screens, states_, **reading):
    """{the screen: [(the state)]} the saved games whose list of the screen's week the screen is a window of (the rows' number and labels), with the readings changed by `reading`."""
    out = {}
    for text in screens:
        s = read(text)
        out[text] = [name for name, im, _ in states_ if shows(s, fixtures(im.img, s.week, **reading), s.week)]
    return out


def survey(states_):
    """Every game week of every saved game: the list obeys the rules; what the lists show the branches of the routine."""
    c, bad = collections.Counter(), []
    for name, im, sha in states_:
        for week in range(1, LAST_WEEK + 1):
            items = fixtures(im.img, week)
            errs = list_errors(im.img, week)
            bad += [f'{name} week {week}: {e}' for e in errs]
            if not items:
                c['weeks without a fixture'] += 1
                continue
            c['weeks with a list'] += 1
            c['fixtures'] += len(items)
            c['weeks of the sorted list'] += is_sorted_week(week)
            c['lists above one page'] += len(items) > PAGE
            c['lists of one fixture'] += len(items) == 1
            c['fixtures played'] += sum(s >> 4 > 1 for *_, s in items)
    return dict(sorted(c.items())), bad


# The readings that each change one rule of 421A (fixtures); the screens must lose a (screen, saved game) match where the rule is witnessed.
CONTROLS = {'week index 3*week': dict(shift=0), 'a club listed twice': dict(paired=False), 'no venue nibble': dict(venue=False), 'clubs by number': dict(by_number=True)}


def state_counts(screens):
    """The counts of the saved games (empty when .cache has none) and what contradicts the rules: [what]."""
    sts = states()
    if not sts:
        return {}, []
    bad, c = [], collections.Counter()
    found = matches(screens, sts)
    c['saved games'] = len(sts)
    c['screens that are a window of a list of a saved game'] = sum(bool(v) for v in found.values())
    bad += [f'{read(t).week}: no saved game holds the list' for t, v in found.items() if not v]
    for text in screens:
        s = read(text)
        count = max(len(fixtures(im.img, s.week)) for _, im, _ in sts)
        c[f'screens reached by the keys'] += reachable(count, s.first)
    for name, reading in CONTROLS.items():
        lost = {(t, n) for t, v in found.items() for n in v} - {(t, n) for t, v in matches(screens, sts, **reading).items() for n in v}
        c['controls refused'] += bool(lost)
        c[f'control {name}: pairs of (screen, saved game) lost'] = len(lost)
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
        raise SystemExit('T231 FAILED (listing, strings or tables):\n  ' + '\n  '.join(errs))
    print(f'T231 listing ok: {len(CITED)} cited instructions, {len(STRINGS)} string, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T231 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T231 screens ok: {len(screens)} distinct screens of {counts["records"]} records, every one drawn exactly by the routine; {counts}')
    state, bad = state_counts(screens)
    if bad:
        raise SystemExit(f'T231 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T231 states ok: {state}')
    else:
        print('T231 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T231 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T231 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T231', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
