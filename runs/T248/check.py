#!/usr/bin/env python3
"""T248: the six items of the seasonal history viewer (F241): they are the game's own screens, shown on the seasonal game that the viewer has loaded; the viewer flag `DS:8606` makes the club browser read-only and the squad screens full (F244).

    python3 runs/T248/check.py --check                       the listing; the model of the browser's flag; the committed run of the original
    python3 runs/T248/check.py --record <run1 dir> <run2 dir>   write viewer-items-r0001.json from two runs of runs/T248/run.py (append-only: refuses to overwrite)

1. The listing (committed under static/): the viewer's flag (`0006:154E`, `16AE`), its menu's dispatch (`1553 ... 1687`), the club browser `0006:07A1` (the flags `07C3 ... 084C`, the legend `08A1`, the keys Return and space
   `09CD ... 0A5D`), the test of a manager's club `1B55:0E7A`, the squad screen's mode `01EF:0F98 ... 1003` and the job application's frame `0006:01D0`.
2. The model: when the browser offers a job, what Return does in each mode, and the squad screen's mode.
3. The run (`viewer-items-r0001.json`): two runs of the original on a mid-season game, the digests of 21 screenshots each, the decoded table of the league against the reading of the screen of item 1, and the relations between the screens
   (the menu's highlight, the inert Return of the clubs, the squad of the space bar).
Records hold digests, counts and decoded values (rules 13, 14); the table is numbers only.
"""
import argparse
import collections
import functools
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T244 = _load(244)
T246 = _load(246)
DS = T244.DS
RECORD = HERE / 'viewer-items-r0001.json'
LISTING = T244.T216.T189.listing
CITED = [   # (file, address, the listing's text)
    ('seg_0006_02.asm', '1553', 'mov di, 0x4c6e'),
    ('seg_0006_02.asm', '1556', 'push ds'),
    ('seg_0006_02.asm', '1557', 'push di'),
    ('seg_0006_02.asm', '1558', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '155B', 'push ds'),
    ('seg_0006_02.asm', '155C', 'push di'),
    ('seg_0006_02.asm', '155D', 'call far 232A:052F'),
    ('seg_0006_02.asm', '154E', 'mov byte ptr [0x8606], 1'),
    ('seg_0006_02.asm', '160A', 'mov di, 0x28'),
    ('seg_0006_02.asm', '160D', 'push ds'),
    ('seg_0006_02.asm', '160E', 'push di'),
    ('seg_0006_02.asm', '160F', 'push 7'),
    ('seg_0006_02.asm', '1611', 'call far 232A:0F8B'),
    ('seg_0006_02.asm', '1616', 'cmp byte ptr [0xde88], 1'),
    ('seg_0006_02.asm', '161B', 'jne 0x1623'),
    ('seg_0006_02.asm', '161D', 'mov byte ptr [bp - 0x10], 1'),
    ('seg_0006_02.asm', '1621', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1623', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0006_02.asm', '1628', 'jne 0x1631'),
    ('seg_0006_02.asm', '162A', 'call far 1B55:3108'),
    ('seg_0006_02.asm', '162F', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1631', 'cmp byte ptr [0xde88], 2'),
    ('seg_0006_02.asm', '1636', 'jne 0x1687'),
    ('seg_0006_02.asm', '1638', 'mov al, byte ptr [0x28]'),
    ('seg_0006_02.asm', '163B', 'cmp al, 1'),
    ('seg_0006_02.asm', '163D', 'jne 0x1648'),
    ('seg_0006_02.asm', '163F', 'push 1'),
    ('seg_0006_02.asm', '1641', 'call far 01EF:4743'),
    ('seg_0006_02.asm', '1646', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1648', 'cmp al, 2'),
    ('seg_0006_02.asm', '164A', 'jne 0x1653'),
    ('seg_0006_02.asm', '164C', 'call far 01EF:48DB'),
    ('seg_0006_02.asm', '1651', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1653', 'cmp al, 3'),
    ('seg_0006_02.asm', '1655', 'jne 0x165f'),
    ('seg_0006_02.asm', '1657', 'push 2'),
    ('seg_0006_02.asm', '1659', 'push cs'),
    ('seg_0006_02.asm', '165A', 'call 0x7a1'),
    ('seg_0006_02.asm', '165D', 'jmp 0x1687'),
    ('seg_0006_02.asm', '165F', 'cmp al, 4'),
    ('seg_0006_02.asm', '1661', 'jne 0x166a'),
    ('seg_0006_02.asm', '1663', 'call far 01EF:1D7A'),
    ('seg_0006_02.asm', '1668', 'jmp 0x1687'),
    ('seg_0006_02.asm', '166A', 'cmp al, 5'),
    ('seg_0006_02.asm', '166C', 'jne 0x1673'),
    ('seg_0006_02.asm', '166E', 'call 0xf7b'),
    ('seg_0006_02.asm', '1671', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1673', 'cmp al, 6'),
    ('seg_0006_02.asm', '1675', 'jne 0x167f'),
    ('seg_0006_02.asm', '1677', 'push 5'),
    ('seg_0006_02.asm', '1679', 'push cs'),
    ('seg_0006_02.asm', '167A', 'call 0x7a1'),
    ('seg_0006_02.asm', '167D', 'jmp 0x1687'),
    ('seg_0006_02.asm', '167F', 'cmp al, 7'),
    ('seg_0006_02.asm', '1681', 'jne 0x1687'),
    ('seg_0006_02.asm', '1683', 'mov byte ptr [bp - 0x10], 1'),
    ('seg_0006_02.asm', '1687', 'cmp byte ptr [bp - 0x10], 0'),
    ('seg_0006_02.asm', '16AE', 'mov byte ptr [0x8606], 0'),
    ('seg_0006_01.asm', '07A1', 'enter 0x1be, 0'),
    ('seg_0006_01.asm', '07C3', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '07C7', 'jne 0x7cd'),
    ('seg_0006_01.asm', '07C9', 'push bp'),
    ('seg_0006_01.asm', '07CA', 'call 0x75d'),
    ('seg_0006_01.asm', '07CD', 'mov al, byte ptr [bp + 6]'),
    ('seg_0006_01.asm', '07D0', 'cmp al, 1'),
    ('seg_0006_01.asm', '07D2', 'jbe 0x7e0'),
    ('seg_0006_01.asm', '07D4', 'cmp al, 4'),
    ('seg_0006_01.asm', '07D6', 'jb 0x7dc'),
    ('seg_0006_01.asm', '07D8', 'cmp al, 5'),
    ('seg_0006_01.asm', '07DA', 'jbe 0x7e0'),
    ('seg_0006_01.asm', '07DC', 'mov al, 0'),
    ('seg_0006_01.asm', '07DE', 'jmp 0x7e2'),
    ('seg_0006_01.asm', '07E0', 'mov al, 1'),
    ('seg_0006_01.asm', '07E2', 'mov byte ptr [bp - 2], al'),
    ('seg_0006_01.asm', '0803', 'push word ptr [bp - 8]'),
    ('seg_0006_01.asm', '0806', 'call far 01EF:49EE'),
    ('seg_0006_01.asm', '080B', 'mov al, byte ptr [bp - 0xd]'),
    ('seg_0006_01.asm', '080E', 'xor ah, ah'),
    ('seg_0006_01.asm', '0810', 'add ax, word ptr [bp - 8]'),
    ('seg_0006_01.asm', '0813', 'dec ax'),
    ('seg_0006_01.asm', '0814', 'mov di, ax'),
    ('seg_0006_01.asm', '0816', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_0006_01.asm', '081A', 'xor ah, ah'),
    ('seg_0006_01.asm', '081C', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0006_01.asm', '081F', 'cmp byte ptr [0x8606], 0'),
    ('seg_0006_01.asm', '0824', 'jne 0x846'),
    ('seg_0006_01.asm', '0826', 'cmp byte ptr [bp + 6], 5'),
    ('seg_0006_01.asm', '082A', 'jne 0x846'),
    ('seg_0006_01.asm', '082C', 'mov al, byte ptr [bp - 0xd]'),
    ('seg_0006_01.asm', '082F', 'xor ah, ah'),
    ('seg_0006_01.asm', '0831', 'add ax, word ptr [bp - 8]'),
    ('seg_0006_01.asm', '0834', 'dec ax'),
    ('seg_0006_01.asm', '0835', 'cmp ax, 0x51'),
    ('seg_0006_01.asm', '0838', 'jae 0x846'),
    ('seg_0006_01.asm', '083A', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '083D', 'call far 1B55:0E7A'),
    ('seg_0006_01.asm', '0842', 'or al, al'),
    ('seg_0006_01.asm', '0844', 'je 0x84a'),
    ('seg_0006_01.asm', '0846', 'mov al, 0'),
    ('seg_0006_01.asm', '0848', 'jmp 0x84c'),
    ('seg_0006_01.asm', '084A', 'mov al, 1'),
    ('seg_0006_01.asm', '084C', 'mov byte ptr [bp - 5], al'),
    ('seg_0006_01.asm', '084F', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '0853', 'jne 0x85d'),
    ('seg_0006_01.asm', '0855', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0858', 'call 0x2ca'),
    ('seg_0006_01.asm', '085B', 'jmp 0x895'),
    ('seg_0006_01.asm', '085D', 'cmp byte ptr [bp + 6], 3'),
    ('seg_0006_01.asm', '0861', 'jne 0x86d'),
    ('seg_0006_01.asm', '0863', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0866', 'call far 06E8:1E98'),
    ('seg_0006_01.asm', '086B', 'jmp 0x895'),
    ('seg_0006_01.asm', '086D', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0006_01.asm', '0871', 'je 0x895'),
    ('seg_0006_01.asm', '0873', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0876', 'mov al, 0'),
    ('seg_0006_01.asm', '0878', 'or al, al'),
    ('seg_0006_01.asm', '087A', 'je 0x883'),
    ('seg_0006_01.asm', '087C', 'cmp byte ptr [0xd90], 3'),
    ('seg_0006_01.asm', '0881', 'jne 0x88d'),
    ('seg_0006_01.asm', '0883', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0006_01.asm', '0887', 'je 0x88d'),
    ('seg_0006_01.asm', '0889', 'mov al, 0'),
    ('seg_0006_01.asm', '088B', 'jmp 0x88f'),
    ('seg_0006_01.asm', '088D', 'mov al, 1'),
    ('seg_0006_01.asm', '088F', 'push ax'),
    ('seg_0006_01.asm', '0890', 'call far 0AB9:9702'),
    ('seg_0006_01.asm', '0895', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0006_01.asm', '0899', 'jne 0x8a1'),
    ('seg_0006_01.asm', '089B', 'push bp'),
    ('seg_0006_01.asm', '089C', 'call 0x645'),
    ('seg_0006_01.asm', '089F', 'jmp 0x8b6'),
    ('seg_0006_01.asm', '08A1', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0006_01.asm', '08A5', 'je 0x8b6'),
    ('seg_0006_01.asm', '08A7', 'mov di, 0x63a8'),
    ('seg_0006_01.asm', '08AA', 'push ds'),
    ('seg_0006_01.asm', '08AB', 'push di'),
    ('seg_0006_01.asm', '08AC', 'mov di, 0xdd5c'),
    ('seg_0006_01.asm', '08AF', 'push ds'),
    ('seg_0006_01.asm', '08B0', 'push di'),
    ('seg_0006_01.asm', '08B1', 'call far 232A:052F'),
    ('seg_0006_01.asm', '08B6', 'mov al, byte ptr [bp - 0xd]'),
    ('seg_0006_01.asm', '0908', 'mov al, byte ptr [0xde88]'),
    ('seg_0006_01.asm', '090B', 'push ax'),
    ('seg_0006_01.asm', '090C', 'call far 26C9:1986'),
    ('seg_0006_01.asm', '0911', 'cmp al, 0xb'),
    ('seg_0006_01.asm', '0913', 'jne 0x930'),
    ('seg_0006_01.asm', '0915', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '09CD', 'cmp al, 2'),
    ('seg_0006_01.asm', '09CF', 'jne 0xa16'),
    ('seg_0006_01.asm', '09D1', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0006_01.asm', '09D5', 'jne 0x9e4'),
    ('seg_0006_01.asm', '09D7', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '09DA', 'lea di, [bp - 1]'),
    ('seg_0006_01.asm', '09DD', 'push ss'),
    ('seg_0006_01.asm', '09DE', 'push di'),
    ('seg_0006_01.asm', '09DF', 'call 0x149'),
    ('seg_0006_01.asm', '09E2', 'jmp 0xa14'),
    ('seg_0006_01.asm', '09E4', 'cmp byte ptr [bp + 6], 3'),
    ('seg_0006_01.asm', '09E8', 'jne 0x9f0'),
    ('seg_0006_01.asm', '09EA', 'mov byte ptr [bp - 1], 1'),
    ('seg_0006_01.asm', '09EE', 'jmp 0xa14'),
    ('seg_0006_01.asm', '09F0', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '09F4', 'jne 0xa00'),
    ('seg_0006_01.asm', '09F6', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '09F9', 'call far 1B55:4119'),
    ('seg_0006_01.asm', '09FE', 'jmp 0xa14'),
    ('seg_0006_01.asm', '0A00', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0006_01.asm', '0A04', 'je 0xa14'),
    ('seg_0006_01.asm', '0A06', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0A09', 'call 0x1d0'),
    ('seg_0006_01.asm', '0A0C', 'or al, al'),
    ('seg_0006_01.asm', '0A0E', 'je 0xa14'),
    ('seg_0006_01.asm', '0A10', 'mov byte ptr [bp - 1], 1'),
    ('seg_0006_01.asm', '0A14', 'jmp 0xa7f'),
    ('seg_0006_01.asm', '0A27', 'cmp al, 4'),
    ('seg_0006_01.asm', '0A29', 'jne 0xa30'),
    ('seg_0006_01.asm', '0A2B', 'call 0x112'),
    ('seg_0006_01.asm', '0A2E', 'jmp 0xa7f'),
    ('seg_0006_01.asm', '0A30', 'cmp al, 0x20'),
    ('seg_0006_01.asm', '0A32', 'jne 0xa5d'),
    ('seg_0006_01.asm', '0A34', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0006_01.asm', '0A38', 'jne 0xa53'),
    ('seg_0006_01.asm', '0A3A', 'imul ax, word ptr [bp - 0xa], 0x3e'),
    ('seg_0006_01.asm', '0A3E', 'les di, ptr [0xd7c2]'),
    ('seg_0006_01.asm', '0A42', 'add di, ax'),
    ('seg_0006_01.asm', '0A44', 'add di, 0xffc2'),
    ('seg_0006_01.asm', '0A48', 'push es'),
    ('seg_0006_01.asm', '0A49', 'push di'),
    ('seg_0006_01.asm', '0A4A', 'push 0'),
    ('seg_0006_01.asm', '0A4C', 'call far 0AB9:AD43'),
    ('seg_0006_01.asm', '0A51', 'jmp 0xa5b'),
    ('seg_0006_01.asm', '0A53', 'push word ptr [bp - 0xa]'),
    ('seg_0006_01.asm', '0A56', 'call far 01EF:0F98'),
    ('seg_0006_01.asm', '0A5B', 'jmp 0xa7f'),
    ('seg_0006_01.asm', '0A5D', 'cmp al, 0x53'),
    ('seg_0006_01.asm', '0A7F', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0006_01.asm', '0A83', 'jne 0xa88'),
    ('seg_0006_01.asm', '0A85', 'jmp 0x803'),
    ('seg_0006_01.asm', '0A88', 'lea di, [bp - 0xbe]'),
    ('seg_0006_01.asm', '01D0', 'enter 0x208, 0'),
    ('seg_0006_01.asm', '01D4', 'les di, ptr [0xd7d2]'),
    ('seg_0006_01.asm', '01D8', 'mov word ptr [bp - 8], di'),
    ('seg_0006_01.asm', '01DB', 'mov word ptr [bp - 6], es'),
    ('seg_0006_01.asm', '01DE', 'mov byte ptr [bp - 1], 0'),
    ('seg_0006_01.asm', '01E2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_01.asm', '01E6', 'xor ah, ah'),
    ('seg_0006_01.asm', '01E8', 'add di, ax'),
    ('seg_0006_01.asm', '01EA', 'mov al, byte ptr es:[di + 0x18]'),
    ('seg_0006_01.asm', '01EE', 'xor ah, ah'),
    ('seg_0006_01.asm', '01F0', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0006_01.asm', '01F3', 'je 0x212'),
    ('seg_0006_01.asm', '0240', 'call far 232A:0098'),
    ('seg_0006_01.asm', '0245', 'or al, al'),
    ('seg_0006_01.asm', '0247', 'jne 0x279'),
    ('seg_0006_01.asm', '0270', 'call far 232A:06E5'),
    ('seg_0006_01.asm', '0275', 'or al, al'),
    ('seg_0006_01.asm', '0277', 'jne 0x27b'),
    ('seg_0006_01.asm', '02B8', 'call far 01EF:38C0'),
    ('seg_0006_01.asm', '02BD', 'mov byte ptr [bp - 1], 1'),
    ('seg_0006_01.asm', '02C1', 'mov al, byte ptr [bp - 1]'),
    ('seg_0006_01.asm', '02C4', 'leave'),
    ('seg_0006_01.asm', '02C5', 'ret 2'),
    ('seg_1B55_02.asm', '0E7A', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0E7E', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_02.asm', '0E81', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0E83', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0E86', 'je 0xe96'),
    ('seg_1B55_02.asm', '0E88', 'mov al, byte ptr [0xdcbb]'),
    ('seg_1B55_02.asm', '0E8B', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0E8D', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0E90', 'je 0xe96'),
    ('seg_1B55_02.asm', '0E92', 'mov al, 0'),
    ('seg_1B55_02.asm', '0E94', 'jmp 0xe98'),
    ('seg_1B55_02.asm', '0E96', 'mov al, 1'),
    ('seg_1B55_02.asm', '0E98', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0E9B', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_02.asm', '0E9E', 'leave'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
    ('seg_01EF_02.asm', '0F98', 'enter 6, 0'),
    ('seg_01EF_02.asm', '0F9C', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_01EF_02.asm', '0FA0', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_02.asm', '0FA4', 'add di, ax'),
    ('seg_01EF_02.asm', '0FA6', 'add di, 0xffc2'),
    ('seg_01EF_02.asm', '0FAA', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_02.asm', '0FAD', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_02.asm', '0FB0', 'cmp byte ptr [0x8606], 0'),
    ('seg_01EF_02.asm', '0FB5', 'jne 0xfe1'),
    ('seg_01EF_02.asm', '0FB7', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '0FBB', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0FBF', 'xor ah, ah'),
    ('seg_01EF_02.asm', '0FC1', 'mov di, ax'),
    ('seg_01EF_02.asm', '0FC3', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_02.asm', '0FC7', 'xor ah, ah'),
    ('seg_01EF_02.asm', '0FC9', 'cmp ax, word ptr [bp + 6]'),
    ('seg_01EF_02.asm', '0FCC', 'je 0xfe1'),
    ('seg_01EF_02.asm', '0FCE', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '0FD2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0FD6', 'xor ah, ah'),
    ('seg_01EF_02.asm', '0FD8', 'mov di, ax'),
    ('seg_01EF_02.asm', '0FDA', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_01EF_02.asm', '0FDF', 'jne 0xfe7'),
    ('seg_01EF_02.asm', '0FE1', 'mov byte ptr [bp - 2], 0'),
    ('seg_01EF_02.asm', '0FE5', 'jmp 0xfeb'),
    ('seg_01EF_02.asm', '0FE7', 'mov byte ptr [bp - 2], 2'),
    ('seg_01EF_02.asm', '0FEB', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '0FEE', 'push es'),
    ('seg_01EF_02.asm', '0FEF', 'push di'),
    ('seg_01EF_02.asm', '0FF0', 'mov al, byte ptr [bp - 2]'),
    ('seg_01EF_02.asm', '0FF3', 'push ax'),
    ('seg_01EF_02.asm', '0FF4', 'call far 0AB9:AD43'),
    ('seg_01EF_02.asm', '0FF9', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_02.asm', '0FFE', 'mov al, 0'),
    ('seg_01EF_02.asm', '1000', 'jne 0x1003'),
    ('seg_01EF_02.asm', '1002', 'inc ax'),
    ('seg_01EF_02.asm', '1003', 'mov byte ptr [bp - 1], al'),
]

DATA_BYTES = {0x8606: 0}                         # the viewer flag starts at 0 in the unpacked data segment
OVERLAY = 0x63A8                                 # the stored screen that the browser decodes when it offers a job: the legend with `division` and `apply for job`
OVERLAY_WORDS = (b'division', b'apply for job')
OVERLAY_SPAN = 0x60


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    errs += [f'DS:{a:X}' for a, v in DATA_BYTES.items() if DS[a] != v]
    span = bytes(DS[OVERLAY + i] for i in range(OVERLAY_SPAN))
    errs += [f'DS:{OVERLAY:X}: {w.decode()}' for w in OVERLAY_WORDS if w not in span]
    return errs


# ---------------------------------------------------------------- the model
JOB_MODE = 5                                    # 0826 (cmp [bp + 6], 5): the browser of the clubs of item 6 (1677: push 5)
FIXTURE_MODE = 2                                # 0855, 09F0: the browser of the fixtures of item 3 (1657: push 2)
BROWSER_MODE = {3: FIXTURE_MODE, 6: JOB_MODE}   # the viewer's items that open the browser (1655 ... 165A, 1677 ... 167A)
JOB_LIMIT = 0x51                                # 0835: the positions below it
RETURN, SPACE = 2, 0x20                         # 09CD (cmp al, 2), 0A30 (cmp al, 0x20)
MODE_CHOOSE, MODE_SELECT, MODE_WATCH = 0, 3, 2  # 09D1, 09E4, 09F0: the modes in which Return does something of its own


def position(cursor, start):
    """080B ... 0814: the cursor's row in the page and the page's first position give the position in the order array DS:D7D5."""
    return cursor + start - 1


def is_manager_club(club, managers):
    """1B55:0E7A: the club is the one of a human manager (DS:DCBA or DS:DCBB)."""
    return club in managers


def job_offered(viewer, mode, index, club, managers):
    """0006:07A1, 081F ... 084C: the byte [bp - 5]: 1 when the flag DS:8606 is 0, the mode is 5, the position is below 0x51 and the club is no manager's."""
    return not viewer and mode == JOB_MODE and index < JOB_LIMIT and not is_manager_club(club, managers)


def return_action(mode, offered):
    """0006:07A1, 09CD ... 0A14: what the key Return does: mode 0 chooses a club (0149), mode 3 selects (leaves), mode 2 watches the game of the club (1B55:4119),
    any other mode asks for the job (01D0) when the browser offers it, else nothing."""
    if mode == MODE_CHOOSE:
        return 'choose'
    if mode == MODE_SELECT:
        return 'select'
    if mode == MODE_WATCH:
        return 'watch'
    return 'apply' if offered else None


def legend_drawn(offered, mode):
    """08A1 ... 08B6: with the mode 0 the routine 0645 draws the list's own legend; with another mode the stored screen DS:63A8 is decoded over the bottom of the left list only when the job is offered."""
    return 'own' if mode == 0 else ('job' if offered else None)


def squad_mode(viewer, club, own_club):
    """01EF:0F98 ... 0FE7: the mode of the squad screen 0AB9:AD43: 0 (everything) when the viewer flag is set, or the club is the manager's (DS:DCB9[m]) or he has none, else 2."""
    if viewer or own_club == club or own_club == 0:
        return 0
    return 2


# ---------------------------------------------------------------- the run
ITEMS = range(1, 7)
ROUTE = (['Return', 'Return'] + [k for i in ITEMS for k in ['Return'] + (['Return', 'Down', 'space', 'Escape', 'Return'] if i == 6 else []) + ['Escape', 'Down']] + ['Escape', 'Escape'])
# the keys that runs/T248/run.py presses once Seasonal history is highlighted: the list, the viewer, each item and back, the extras of item 6, the end
SHOTS = (['01-history-list', '02-viewer'] + [f'item{i}' + s for i in ITEMS for s in ('', '-back')]
         + ['item6-return', 'item6-down', 'item6-space', 'item6-space-esc', 'item6-return-2', 'end-1', 'end-2'])
SHOT_FILES = [s + '.png' for s in SHOTS]
HIGHLIGHT_COLUMNS = range(58, 78)                # the cells of the menu's highlighted row (the 20 columns of the box)
MENU_ROW = {i: 6 + 2 * (i - 1) for i in ITEMS}   # the text row of item i in the viewer's menu
READING = (    # the 16 rows of the screen of item 1, read off `run-r0001/item1.png` (F217: P HW HD HL AW AD AL F A PTS)
    (27, 11, 2, 0, 9, 1, 4, 65, 30, 43), (27, 8, 3, 3, 9, 1, 3, 60, 33, 38), (27, 9, 3, 2, 5, 5, 3, 48, 24, 36), (27, 8, 3, 2, 7, 1, 6, 54, 39, 34),
    (27, 9, 2, 3, 6, 2, 5, 51, 39, 34), (27, 9, 0, 4, 5, 4, 5, 52, 39, 32), (27, 8, 2, 3, 5, 3, 6, 40, 35, 31), (27, 8, 3, 3, 5, 1, 7, 58, 47, 30),
    (27, 8, 1, 4, 4, 4, 6, 49, 42, 29), (27, 5, 7, 2, 5, 2, 6, 39, 40, 29), (27, 5, 4, 5, 2, 8, 3, 27, 29, 26), (27, 4, 3, 7, 4, 1, 8, 27, 48, 20),
    (27, 5, 5, 4, 0, 4, 9, 39, 58, 19), (27, 3, 2, 8, 3, 3, 8, 27, 50, 17), (27, 0, 4, 9, 1, 2, 11, 25, 64, 8), (27, 0, 1, 12, 1, 3, 10, 32, 76, 6))
SEASON_WEEK, SEASON_BYTE = 0x39, 1               # the seasonal file: the game as it was in the week before the season's end, the first season (F240)


def table_errors(table):
    """F217's identities on a decoded league table: P is the sum of the six results, PTS = 2 (HW + AW) + HD + AD, the order is by points, and the goals for and against and the results balance."""
    errs = []
    if len(table) != 16 or any(len(r) != 10 for r in table):
        return ['the table is not 16 rows of 10 numbers']
    for r in table:
        p, hw, hd, hl, aw, ad, al, f, a, pts = r
        if p != hw + hd + hl + aw + ad + al:
            errs.append('P is not the sum of the results')
        if pts != 2 * (hw + aw) + hd + ad:
            errs.append('PTS is not two points a win and one a draw')
    if [r[9] for r in table] != sorted((r[9] for r in table), reverse=True):
        errs.append('the order is not by points')
    sums = [sum(r[i] for r in table) for i in range(10)]
    if sums[7] != sums[8] or sums[1] != sums[6] or sums[2] != sums[5] or sums[3] != sums[4]:
        errs.append('the goals or the results do not balance')
    return errs


def run_errors(rec):
    """What the two runs of runs/T248/run.py must show. `rec` is the record."""
    errs, shots = [], rec['shots']
    if sorted(shots) != sorted(SHOT_FILES) or rec['repeat'] != shots:
        return ['the screenshots are not the two runs\'']
    if rec['keys'] != ROUTE or rec['table_repeat'] != rec['table']:
        errs.append('the keys are not the route, or the second run decoded another table')
    d = lambda name: shots[name + '.png']
    items = [d(f'item{i}') for i in ITEMS]
    others = [d(n) for n in ('01-history-list', '02-viewer', 'end-2')]
    if len(set(items + others)) != 9:
        errs.append('the six items, the list, the menu and the end are not nine different screens')
    if d('item1-back') != d('02-viewer') or len({d(f'item{i}-back') for i in ITEMS}) != 6:
        errs.append('the menu does not come back with the item highlighted')
    if d('end-1') != d('01-history-list') or d('end-2') in (d('end-1'), d('02-viewer')):
        errs.append('Escape does not end the viewer into the list, then the list into the menu')
    if d('item6-return') != d('item6') or d('item6-return-2') != d('item6-down') or d('item6-down') == d('item6'):
        errs.append('Return is not inert in the browser of the clubs')
    if d('item6-space') in (d('item6-down'), d('item6')) or d('item6-space-esc') != d('item6-down'):
        errs.append('the space bar does not show a squad screen that Escape leaves')
    errs += table_errors(rec['table'])
    if tuple(map(tuple, rec['table'])) != READING:
        errs.append('the decoded table is not the one the screen shows')
    if rec['names'] != {'D731': T246.GAME_FILE, 'D73E': 'C:\\' + T246.GAME_FILE, 'D6EC': 'C:\\'}:
        errs.append('the names are not the game\'s')
    seasonal = rec['files'].get('SAVE1.95')
    if not seasonal or (seasonal['week'], seasonal['season'], seasonal['bytes']) != (SEASON_WEEK, SEASON_BYTE, T246.SIZE):
        errs.append('the seasonal file is not the game a week back')
    current = rec['files'].get(T246.GAME_FILE)
    if not current or (current['week'], current['season']) != (0, 2) or (seasonal and current['sha256'] == seasonal['sha256']):
        errs.append('the current game is not the new season\'s, other than the seasonal file')
    if rec['source_week_byte'] == SEASON_WEEK or rec['source_save_sha256'] == rec['crafted_save_sha256']:
        errs.append('the save was not crafted')
    return errs


@functools.lru_cache(maxsize=None)
def cells_in(a, b):
    """The text cells in which two screenshots differ, by row."""
    out = collections.defaultdict(set)
    for r, c in T246.differing_cells(a, b):
        out[r].add(c)
    return {r: frozenset(c) for r, c in out.items()}


def record_errors(rec, directory=HERE / 'run-r0001'):
    errs = run_errors(rec)
    if errs and errs[0].startswith('the screenshots'):
        return errs
    data = {n: (directory / (n + '.png')).read_bytes() for n in SHOTS}
    bad = [f'{n}: digest' for n in SHOTS if hashlib.sha256(data[n]).hexdigest() != rec['shots'][n + '.png']]
    if bad:
        return errs + bad
    for i in ITEMS:
        want = {MENU_ROW[1]: set(HIGHLIGHT_COLUMNS), MENU_ROW[i]: set(HIGHLIGHT_COLUMNS)} if i > 1 else {}
        if cells_in(data['02-viewer'], data[f'item{i}-back']) != want:
            errs.append(f'item{i}-back: the highlight is not on the item\'s row')
    return errs




def make_record(run1, run2):
    d1, d2 = Path(run1), Path(run2)
    raw = json.loads((d1 / 'files.json').read_text())
    other = json.loads((d2 / 'files.json').read_text())
    shots = {f: hashlib.sha256((d1 / f).read_bytes()).hexdigest() for f in SHOT_FILES}
    repeat = {f: hashlib.sha256((d2 / f).read_bytes()).hexdigest() for f in SHOT_FILES}
    last = raw['files'][next(reversed(raw['files']))]
    return {'task': 'T248', 'crafted_save_sha256': raw['crafted_save_sha256'], 'source_save_sha256': raw['source_save_sha256'], 'source_week_byte': raw['source_week_byte'],
            'emulator': 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T248/run.py', 'keys': ROUTE, 'names': raw['before'], 'table': raw['table'],
            'table_repeat': other['table'], 'shots': shots, 'repeat': repeat,
            'files': {n: {k: v[k] for k in ('sha256', 'bytes')} | {'week': v['week_byte'], 'season': v['season_byte']} for n, v in last.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', nargs=2, metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T248 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T248 listing ok: {len(CITED)} cited instructions, {len(DATA_BYTES)} data byte, {len(OVERLAY_WORDS)} overlay words')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(*a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if RECORD.exists():
        errs = record_errors(json.loads(RECORD.read_text()))
        if errs:
            raise SystemExit('T248 FAILED:\n  ' + '\n  '.join(errs))
        print('T248 run ok: the six items show the seasonal game; the menu keeps the highlight; Return is inert in the clubs; the space bar shows the squad')
    return 0


if __name__ == '__main__':
    sys.exit(main())
