#!/usr/bin/env python3
"""T225: the weekly exchange of staff between neighbouring leagues (01EF:37A6 with 36E5, 2DDA, 2E1C, 2E68 and 23B9), against the saved games (F222).

    python3 runs/T225/check.py --check       the listing and the tables (committed); then, with .cache, the saved games: every pass between two saves is explained by exactly one sequence of events of the model
    python3 runs/T225/check.py --record      write exchange-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F222 cites are present; the tables the pass reads (`DS:02AD`, the three league offsets; `DS:0272`, the five windows of the pool), and the message of the human side (`cs:36C8`).
2. The rule (the model below): at the end of a week of the month set (the weeks of F221) that lies in 10 ... 47, the pass makes six attempts, the leagues 1 ... 3 each for the managers (kind 0) then the assistants (kind 1):
   two draws of 1 ... 8 choose a club A in the lower half of the league (slots 9 ... 16 of its 16) and a club B in the upper half of the next league (slots 1 ... 8 of the 16 of the league below); if A's staff member of that kind is rated below B's,
   A is not a human club and B is not human (for the assistant a human B only gets a message), the two are exchanged: A's is sacked, B's is sacked and joins A, B hires a free one of the pool, and each computer club puts the better of its two into the manager's entry (23B9).
3. The states (private, .cache/saves; rule 14): the ten saved games of one line of play, from week 4 to week 56: where a pass lies between two saves (five pairs) the model explains the difference by exactly one sequence of events (the draws are not saved: they are read from the result), the events obey the rating rule, the exchanges of 23B9 follow the rating rule on the earlier ratings;
   where none lies (four pairs) no staff entry or staff word of a club changes.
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


T224 = _load(224)
T216 = T224.T216
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'exchange-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x2AD, 4): 'fc620bc4e7b4b73c1092e32b86b19c6eca079be0c59d994cb9814c3d07a0d657',      # the offsets of the leagues' slots: 0, 16, 32, 48
    (0x272, 10): '6e829f308c8a498e99c07152b3a0ee3a5b96eab00fa49b05eeb01f029b216b70',      # the first entry of the five windows of the pool: 1, 201, 401, 601, 801
}
PSTRS = [   # (file, address, the text)
    ('seg_01EF_05.asm', '36C8', ': your assistant has joined '),
]
CITED = [   # (file, address, the listing's text)
    ('seg_01EF_03.asm', '23B9', 'enter 4, 0'),
    ('seg_01EF_03.asm', '23BD', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_01EF_03.asm', '23C1', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_03.asm', '23C5', 'add di, ax'),
    ('seg_01EF_03.asm', '23C7', 'add di, 0xffc2'),
    ('seg_01EF_03.asm', '23CB', 'mov word ptr [bp - 4], di'),
    ('seg_01EF_03.asm', '23CE', 'mov word ptr [bp - 2], es'),
    ('seg_01EF_03.asm', '23D1', 'push word ptr [bp + 4]'),
    ('seg_01EF_03.asm', '23D4', 'call far 1B55:0E7A'),
    ('seg_01EF_03.asm', '23D9', 'or al, al'),
    ('seg_01EF_03.asm', '23DB', 'jne 0x2417'),
    ('seg_01EF_03.asm', '23DD', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '23E0', 'cmp word ptr es:[di + 0x2a], 0'),
    ('seg_01EF_03.asm', '23E5', 'je 0x2417'),
    ('seg_01EF_03.asm', '23E7', 'cmp word ptr es:[di + 0x28], 0'),
    ('seg_01EF_03.asm', '23EC', 'je 0x2417'),
    ('seg_01EF_03.asm', '23EE', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_01EF_03.asm', '23F2', 'shl ax, 2'),
    ('seg_01EF_03.asm', '23F5', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_03.asm', '23F9', 'add di, ax'),
    ('seg_01EF_03.asm', '23FB', 'mov dl, byte ptr es:[di + 2]'),
    ('seg_01EF_03.asm', '23FF', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '2402', 'mov ax, word ptr es:[di + 0x2a]'),
    ('seg_01EF_03.asm', '2406', 'shl ax, 2'),
    ('seg_01EF_03.asm', '2409', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_03.asm', '240D', 'add di, ax'),
    ('seg_01EF_03.asm', '240F', 'mov al, byte ptr es:[di + 2]'),
    ('seg_01EF_03.asm', '2413', 'cmp al, dl'),
    ('seg_01EF_03.asm', '2415', 'ja 0x241a'),
    ('seg_01EF_03.asm', '2417', 'jmp 0x24e0'),
    ('seg_01EF_03.asm', '241A', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '241D', 'mov ax, word ptr es:[di + 0x2a]'),
    ('seg_01EF_03.asm', '2421', 'les di, ptr [0xdcd4]'),
    ('seg_01EF_03.asm', '2425', 'add di, ax'),
    ('seg_01EF_03.asm', '2427', 'push es'),
    ('seg_01EF_03.asm', '2428', 'push di'),
    ('seg_01EF_03.asm', '2429', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '242C', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_01EF_03.asm', '2430', 'les di, ptr [0xdcd4]'),
    ('seg_01EF_03.asm', '2434', 'add di, ax'),
    ('seg_01EF_03.asm', '2436', 'push es'),
    ('seg_01EF_03.asm', '2437', 'push di'),
    ('seg_01EF_03.asm', '2438', 'push 1'),
    ('seg_01EF_03.asm', '243A', 'call far 24BC:0203'),
    ('seg_01EF_03.asm', '243F', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '2442', 'imul ax, word ptr es:[di + 0x2a], 0xb'),
    ('seg_01EF_03.asm', '2447', 'les di, ptr [0xdccc]'),
    ('seg_01EF_03.asm', '244B', 'add di, ax'),
    ('seg_01EF_03.asm', '244D', 'push es'),
    ('seg_01EF_03.asm', '244E', 'push di'),
    ('seg_01EF_03.asm', '244F', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '2452', 'imul ax, word ptr es:[di + 0x28], 0xb'),
    ('seg_01EF_03.asm', '2457', 'les di, ptr [0xdccc]'),
    ('seg_01EF_03.asm', '245B', 'add di, ax'),
    ('seg_01EF_03.asm', '245D', 'push es'),
    ('seg_01EF_03.asm', '245E', 'push di'),
    ('seg_01EF_03.asm', '245F', 'push 0xb'),
    ('seg_01EF_03.asm', '2461', 'call far 24BC:0203'),
    ('seg_01EF_03.asm', '2466', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '2469', 'mov ax, word ptr es:[di + 0x2a]'),
    ('seg_01EF_03.asm', '246D', 'shl ax, 2'),
    ('seg_01EF_03.asm', '2470', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_03.asm', '2474', 'add di, ax'),
    ('seg_01EF_03.asm', '2476', 'push es'),
    ('seg_01EF_03.asm', '2477', 'push di'),
    ('seg_01EF_03.asm', '2478', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '247B', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_01EF_03.asm', '247F', 'shl ax, 2'),
    ('seg_01EF_03.asm', '2482', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_03.asm', '2486', 'add di, ax'),
    ('seg_01EF_03.asm', '2488', 'push es'),
    ('seg_01EF_03.asm', '2489', 'push di'),
    ('seg_01EF_03.asm', '248A', 'push 4'),
    ('seg_01EF_03.asm', '248C', 'call far 24BC:0203'),
    ('seg_01EF_03.asm', '2491', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '2494', 'mov ax, word ptr es:[di + 0x2a]'),
    ('seg_01EF_03.asm', '2498', 'les di, ptr [0xdcd0]'),
    ('seg_01EF_03.asm', '249C', 'add di, ax'),
    ('seg_01EF_03.asm', '249E', 'push es'),
    ('seg_01EF_03.asm', '249F', 'push di'),
    ('seg_01EF_03.asm', '24A0', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '24A3', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_01EF_03.asm', '24A7', 'les di, ptr [0xdcd0]'),
    ('seg_01EF_03.asm', '24AB', 'add di, ax'),
    ('seg_01EF_03.asm', '24AD', 'push es'),
    ('seg_01EF_03.asm', '24AE', 'push di'),
    ('seg_01EF_03.asm', '24AF', 'push 1'),
    ('seg_01EF_03.asm', '24B1', 'call far 24BC:0203'),
    ('seg_01EF_03.asm', '24B6', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '24B9', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_01EF_03.asm', '24BD', 'shl ax, 2'),
    ('seg_01EF_03.asm', '24C0', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_03.asm', '24C4', 'add di, ax'),
    ('seg_01EF_03.asm', '24C6', 'mov byte ptr es:[di + 3], 0'),
    ('seg_01EF_03.asm', '24CB', 'les di, ptr [bp - 4]'),
    ('seg_01EF_03.asm', '24CE', 'mov ax, word ptr es:[di + 0x2a]'),
    ('seg_01EF_03.asm', '24D2', 'shl ax, 2'),
    ('seg_01EF_03.asm', '24D5', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_03.asm', '24D9', 'add di, ax'),
    ('seg_01EF_03.asm', '24DB', 'mov byte ptr es:[di + 3], 1'),
    ('seg_01EF_03.asm', '24E0', 'leave'),
    ('seg_01EF_03.asm', '24E1', 'ret 2'),
    ('seg_01EF_04.asm', '2DDA', 'enter 4, 0'),
    ('seg_01EF_04.asm', '2DDE', 'cmp word ptr [bp + 6], 0'),
    ('seg_01EF_04.asm', '2DE2', 'jne 0x2de6'),
    ('seg_01EF_04.asm', '2DE4', 'jmp 0x2e18'),
    ('seg_01EF_04.asm', '2DE6', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '2DE9', 'shl ax, 2'),
    ('seg_01EF_04.asm', '2DEC', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_04.asm', '2DF0', 'add di, ax'),
    ('seg_01EF_04.asm', '2DF2', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_04.asm', '2DF5', 'mov byte ptr es:[di + 1], al'),
    ('seg_01EF_04.asm', '2DF9', 'mov byte ptr es:[di], 0'),
    ('seg_01EF_04.asm', '2DFD', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_04.asm', '2E01', 'cwde'),
    ('seg_01EF_04.asm', '2E02', 'shl ax, 1'),
    ('seg_01EF_04.asm', '2E04', 'mov dx, ax'),
    ('seg_01EF_04.asm', '2E06', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_01EF_04.asm', '2E0A', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_04.asm', '2E0E', 'add di, ax'),
    ('seg_01EF_04.asm', '2E10', 'add di, dx'),
    ('seg_01EF_04.asm', '2E12', 'xor ax, ax'),
    ('seg_01EF_04.asm', '2E14', 'mov word ptr es:[di - 0x16], ax'),
    ('seg_01EF_04.asm', '2E18', 'leave'),
    ('seg_01EF_04.asm', '2E19', 'ret 4'),
    ('seg_01EF_04.asm', '2E1C', 'enter 4, 0'),
    ('seg_01EF_04.asm', '2E20', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '2E23', 'shl ax, 2'),
    ('seg_01EF_04.asm', '2E26', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_04.asm', '2E2A', 'add di, ax'),
    ('seg_01EF_04.asm', '2E2C', 'mov word ptr [bp - 4], di'),
    ('seg_01EF_04.asm', '2E2F', 'mov word ptr [bp - 2], es'),
    ('seg_01EF_04.asm', '2E32', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_04.asm', '2E36', 'je 0x2e3f'),
    ('seg_01EF_04.asm', '2E38', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_04.asm', '2E3B', 'mov byte ptr es:[di + 1], al'),
    ('seg_01EF_04.asm', '2E3F', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2E42', 'les di, ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2E45', 'mov byte ptr es:[di], al'),
    ('seg_01EF_04.asm', '2E48', 'mov cx, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '2E4B', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_04.asm', '2E4F', 'cwde'),
    ('seg_01EF_04.asm', '2E50', 'shl ax, 1'),
    ('seg_01EF_04.asm', '2E52', 'mov dx, ax'),
    ('seg_01EF_04.asm', '2E54', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_01EF_04.asm', '2E58', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_04.asm', '2E5C', 'add di, ax'),
    ('seg_01EF_04.asm', '2E5E', 'add di, dx'),
    ('seg_01EF_04.asm', '2E60', 'mov word ptr es:[di - 0x16], cx'),
    ('seg_01EF_04.asm', '2E64', 'leave'),
    ('seg_01EF_04.asm', '2E65', 'ret 4'),
    ('seg_01EF_04.asm', '2E68', 'enter 8, 0'),
    ('seg_01EF_04.asm', '2E6C', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_04.asm', '2E70', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_04.asm', '2E73', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_04.asm', '2E76', 'push 0xc7'),
    ('seg_01EF_04.asm', '2E79', 'call far 232A:076D'),
    ('seg_01EF_04.asm', '2E7E', 'cdq'),
    ('seg_01EF_04.asm', '2E7F', 'mov cx, ax'),
    ('seg_01EF_04.asm', '2E81', 'mov bx, dx'),
    ('seg_01EF_04.asm', '2E83', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2E86', 'cwde'),
    ('seg_01EF_04.asm', '2E87', 'mov di, ax'),
    ('seg_01EF_04.asm', '2E89', 'shl di, 1'),
    ('seg_01EF_04.asm', '2E8B', 'mov ax, word ptr [di + 0x272]'),
    ('seg_01EF_04.asm', '2E8F', 'xor dx, dx'),
    ('seg_01EF_04.asm', '2E91', 'add ax, cx'),
    ('seg_01EF_04.asm', '2E93', 'adc dx, bx'),
    ('seg_01EF_04.asm', '2E95', 'sub ax, 1'),
    ('seg_01EF_04.asm', '2E98', 'sbb dx, 0'),
    ('seg_01EF_04.asm', '2E9B', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_04.asm', '2E9E', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2EA1', 'shl ax, 2'),
    ('seg_01EF_04.asm', '2EA4', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_04.asm', '2EA8', 'add di, ax'),
    ('seg_01EF_04.asm', '2EAA', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_04.asm', '2EAE', 'jne 0x2ec5'),
    ('seg_01EF_04.asm', '2EB0', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2EB3', 'les di, ptr [bp - 8]'),
    ('seg_01EF_04.asm', '2EB6', 'cmp ax, word ptr es:[di + 5]'),
    ('seg_01EF_04.asm', '2EBA', 'je 0x2ec5'),
    ('seg_01EF_04.asm', '2EBC', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2EBF', 'cmp ax, word ptr es:[di + 7]'),
    ('seg_01EF_04.asm', '2EC3', 'jne 0x2eed'),
    ('seg_01EF_04.asm', '2EC5', 'inc word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2EC8', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2ECB', 'cwde'),
    ('seg_01EF_04.asm', '2ECC', 'mov di, ax'),
    ('seg_01EF_04.asm', '2ECE', 'shl di, 1'),
    ('seg_01EF_04.asm', '2ED0', 'mov ax, word ptr [di + 0x272]'),
    ('seg_01EF_04.asm', '2ED4', 'add ax, 0xc7'),
    ('seg_01EF_04.asm', '2ED7', 'cmp ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2EDA', 'jae 0x2eeb'),
    ('seg_01EF_04.asm', '2EDC', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2EDF', 'cwde'),
    ('seg_01EF_04.asm', '2EE0', 'mov di, ax'),
    ('seg_01EF_04.asm', '2EE2', 'shl di, 1'),
    ('seg_01EF_04.asm', '2EE4', 'mov ax, word ptr [di + 0x272]'),
    ('seg_01EF_04.asm', '2EE8', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_04.asm', '2EEB', 'jmp 0x2e9e'),
    ('seg_01EF_04.asm', '2EED', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2EF0', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_04.asm', '2EF3', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '2EF6', 'leave'),
    ('seg_01EF_04.asm', '2EF7', 'ret 2'),
    ('seg_01EF_05.asm', '36E5', 'enter 0x102, 0'),
    ('seg_01EF_05.asm', '36E9', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '36EC', 'push word ptr ss:[di - 4]'),
    ('seg_01EF_05.asm', '36F0', 'call far 1B55:0E7A'),
    ('seg_01EF_05.asm', '36F5', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_05.asm', '36F8', 'cmp byte ptr [bp - 1], 0'),
    ('seg_01EF_05.asm', '36FC', 'je 0x3749'),
    ('seg_01EF_05.asm', '36FE', 'lea di, [bp - 0x102]'),
    ('seg_01EF_05.asm', '3702', 'push ss'),
    ('seg_01EF_05.asm', '3703', 'push di'),
    ('seg_01EF_05.asm', '3704', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '3707', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_01EF_05.asm', '370B', 'shl ax, 4'),
    ('seg_01EF_05.asm', '370E', 'les di, ptr [0xd7b2]'),
    ('seg_01EF_05.asm', '3712', 'add di, ax'),
    ('seg_01EF_05.asm', '3714', 'add di, 0xfff0'),
    ('seg_01EF_05.asm', '3718', 'push es'),
    ('seg_01EF_05.asm', '3719', 'push di'),
    ('seg_01EF_05.asm', '371A', 'call far 26C9:0B53'),
    ('seg_01EF_05.asm', '371F', 'mov di, 0x36c8'),
    ('seg_01EF_05.asm', '3722', 'push cs'),
    ('seg_01EF_05.asm', '3723', 'push di'),
    ('seg_01EF_05.asm', '3724', 'call far 26C9:0BD2'),
    ('seg_01EF_05.asm', '3729', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '372C', 'mov ax, word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '3730', 'shl ax, 4'),
    ('seg_01EF_05.asm', '3733', 'les di, ptr [0xd7b2]'),
    ('seg_01EF_05.asm', '3737', 'add di, ax'),
    ('seg_01EF_05.asm', '3739', 'add di, 0xfff0'),
    ('seg_01EF_05.asm', '373D', 'push es'),
    ('seg_01EF_05.asm', '373E', 'push di'),
    ('seg_01EF_05.asm', '373F', 'call far 26C9:0BD2'),
    ('seg_01EF_05.asm', '3744', 'call far 24BC:0702'),
    ('seg_01EF_05.asm', '3749', 'push word ptr [bp + 8]'),
    ('seg_01EF_05.asm', '374C', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '374F', 'push word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '3753', 'call 0x2dda'),
    ('seg_01EF_05.asm', '3756', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3759', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '375C', 'push word ptr ss:[di - 4]'),
    ('seg_01EF_05.asm', '3760', 'call 0x2dda'),
    ('seg_01EF_05.asm', '3763', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3766', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '3769', 'push word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '376D', 'call 0x2e1c'),
    ('seg_01EF_05.asm', '3770', 'cmp byte ptr [bp - 1], 0'),
    ('seg_01EF_05.asm', '3774', 'jne 0x3788'),
    ('seg_01EF_05.asm', '3776', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_01EF_05.asm', '3779', 'push ax'),
    ('seg_01EF_05.asm', '377A', 'call 0x2e68'),
    ('seg_01EF_05.asm', '377D', 'push ax'),
    ('seg_01EF_05.asm', '377E', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '3781', 'push word ptr ss:[di - 4]'),
    ('seg_01EF_05.asm', '3785', 'call 0x2e1c'),
    ('seg_01EF_05.asm', '3788', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '378B', 'push word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '378F', 'call 0x23b9'),
    ('seg_01EF_05.asm', '3792', 'cmp byte ptr [bp - 1], 0'),
    ('seg_01EF_05.asm', '3796', 'jne 0x37a2'),
    ('seg_01EF_05.asm', '3798', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '379B', 'push word ptr ss:[di - 4]'),
    ('seg_01EF_05.asm', '379F', 'call 0x23b9'),
    ('seg_01EF_05.asm', '37A2', 'leave'),
    ('seg_01EF_05.asm', '37A3', 'ret 8'),
    ('seg_01EF_05.asm', '37A6', 'enter 0xe, 0'),
    ('seg_01EF_05.asm', '37AA', 'mov byte ptr [bp - 9], 1'),
    ('seg_01EF_05.asm', '37AE', 'jmp 0x37b3'),
    ('seg_01EF_05.asm', '37B0', 'inc byte ptr [bp - 9]'),
    ('seg_01EF_05.asm', '37B3', 'mov byte ptr [bp - 0xa], 0'),
    ('seg_01EF_05.asm', '37B7', 'jmp 0x37bc'),
    ('seg_01EF_05.asm', '37B9', 'inc byte ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '37BC', 'push 8'),
    ('seg_01EF_05.asm', '37BE', 'call far 232A:076D'),
    ('seg_01EF_05.asm', '37C3', 'add ax, 8'),
    ('seg_01EF_05.asm', '37C6', 'mov dx, ax'),
    ('seg_01EF_05.asm', '37C8', 'mov al, byte ptr [bp - 9]'),
    ('seg_01EF_05.asm', '37CB', 'cwde'),
    ('seg_01EF_05.asm', '37CC', 'mov di, ax'),
    ('seg_01EF_05.asm', '37CE', 'mov al, byte ptr [di + 0x2ad]'),
    ('seg_01EF_05.asm', '37D2', 'xor ah, ah'),
    ('seg_01EF_05.asm', '37D4', 'add ax, dx'),
    ('seg_01EF_05.asm', '37D6', 'mov di, ax'),
    ('seg_01EF_05.asm', '37D8', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_05.asm', '37DC', 'xor ah, ah'),
    ('seg_01EF_05.asm', '37DE', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_05.asm', '37E1', 'push 8'),
    ('seg_01EF_05.asm', '37E3', 'call far 232A:076D'),
    ('seg_01EF_05.asm', '37E8', 'add ax, 0x10'),
    ('seg_01EF_05.asm', '37EB', 'mov dx, ax'),
    ('seg_01EF_05.asm', '37ED', 'mov al, byte ptr [bp - 9]'),
    ('seg_01EF_05.asm', '37F0', 'cwde'),
    ('seg_01EF_05.asm', '37F1', 'mov di, ax'),
    ('seg_01EF_05.asm', '37F3', 'mov al, byte ptr [di + 0x2ad]'),
    ('seg_01EF_05.asm', '37F7', 'xor ah, ah'),
    ('seg_01EF_05.asm', '37F9', 'add ax, dx'),
    ('seg_01EF_05.asm', '37FB', 'mov di, ax'),
    ('seg_01EF_05.asm', '37FD', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_05.asm', '3801', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3803', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_05.asm', '3806', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_01EF_05.asm', '380A', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_05.asm', '380E', 'add di, ax'),
    ('seg_01EF_05.asm', '3810', 'add di, 0xffc2'),
    ('seg_01EF_05.asm', '3814', 'mov word ptr [bp - 0xe], di'),
    ('seg_01EF_05.asm', '3817', 'mov word ptr [bp - 0xc], es'),
    ('seg_01EF_05.asm', '381A', 'mov al, byte ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '381D', 'cwde'),
    ('seg_01EF_05.asm', '381E', 'shl ax, 1'),
    ('seg_01EF_05.asm', '3820', 'mov dx, ax'),
    ('seg_01EF_05.asm', '3822', 'imul ax, word ptr [bp - 4], 0x3e'),
    ('seg_01EF_05.asm', '3826', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_05.asm', '382A', 'add di, ax'),
    ('seg_01EF_05.asm', '382C', 'add di, dx'),
    ('seg_01EF_05.asm', '382E', 'mov ax, word ptr es:[di - 0x16]'),
    ('seg_01EF_05.asm', '3832', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3835', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3839', 'add di, ax'),
    ('seg_01EF_05.asm', '383B', 'mov dl, byte ptr es:[di + 2]'),
    ('seg_01EF_05.asm', '383F', 'mov al, byte ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '3842', 'cwde'),
    ('seg_01EF_05.asm', '3843', 'shl ax, 1'),
    ('seg_01EF_05.asm', '3845', 'les di, ptr [bp - 0xe]'),
    ('seg_01EF_05.asm', '3848', 'add di, ax'),
    ('seg_01EF_05.asm', '384A', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_01EF_05.asm', '384E', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3851', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3855', 'add di, ax'),
    ('seg_01EF_05.asm', '3857', 'mov al, byte ptr es:[di + 2]'),
    ('seg_01EF_05.asm', '385B', 'cmp al, dl'),
    ('seg_01EF_05.asm', '385D', 'jae 0x38ac'),
    ('seg_01EF_05.asm', '385F', 'push word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '3862', 'call far 1B55:0E7A'),
    ('seg_01EF_05.asm', '3867', 'or al, al'),
    ('seg_01EF_05.asm', '3869', 'jne 0x38ac'),
    ('seg_01EF_05.asm', '386B', 'push word ptr [bp - 4]'),
    ('seg_01EF_05.asm', '386E', 'call far 1B55:0E7A'),
    ('seg_01EF_05.asm', '3873', 'or al, al'),
    ('seg_01EF_05.asm', '3875', 'je 0x387d'),
    ('seg_01EF_05.asm', '3877', 'cmp byte ptr [bp - 0xa], 1'),
    ('seg_01EF_05.asm', '387B', 'jne 0x38ac'),
    ('seg_01EF_05.asm', '387D', 'mov al, byte ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '3880', 'push ax'),
    ('seg_01EF_05.asm', '3881', 'mov al, byte ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '3884', 'cwde'),
    ('seg_01EF_05.asm', '3885', 'shl ax, 1'),
    ('seg_01EF_05.asm', '3887', 'les di, ptr [bp - 0xe]'),
    ('seg_01EF_05.asm', '388A', 'add di, ax'),
    ('seg_01EF_05.asm', '388C', 'push word ptr es:[di + 0x28]'),
    ('seg_01EF_05.asm', '3890', 'mov al, byte ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '3893', 'cwde'),
    ('seg_01EF_05.asm', '3894', 'shl ax, 1'),
    ('seg_01EF_05.asm', '3896', 'mov dx, ax'),
    ('seg_01EF_05.asm', '3898', 'imul ax, word ptr [bp - 4], 0x3e'),
    ('seg_01EF_05.asm', '389C', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_05.asm', '38A0', 'add di, ax'),
    ('seg_01EF_05.asm', '38A2', 'add di, dx'),
    ('seg_01EF_05.asm', '38A4', 'push word ptr es:[di - 0x16]'),
    ('seg_01EF_05.asm', '38A8', 'push bp'),
    ('seg_01EF_05.asm', '38A9', 'call 0x36e5'),
    ('seg_01EF_05.asm', '38AC', 'cmp byte ptr [bp - 0xa], 1'),
    ('seg_01EF_05.asm', '38B0', 'je 0x38b5'),
    ('seg_01EF_05.asm', '38B2', 'jmp 0x37b9'),
    ('seg_01EF_05.asm', '38B5', 'cmp byte ptr [bp - 9], 3'),
    ('seg_01EF_05.asm', '38B9', 'je 0x38be'),
    ('seg_01EF_05.asm', '38BB', 'jmp 0x37b0'),
    ('seg_01EF_05.asm', '38BE', 'leave'),
    ('seg_01EF_05.asm', '38BF', 'ret'),
    ('seg_01EF_07.asm', '4EE6', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '4EE9', 'cmp byte ptr es:[di], 9'),
    ('seg_01EF_07.asm', '4EED', 'jbe 0x4ef8'),
    ('seg_01EF_07.asm', '4EEF', 'cmp byte ptr es:[di], 0x30'),
    ('seg_01EF_07.asm', '4EF3', 'jae 0x4ef8'),
    ('seg_01EF_07.asm', '4EF5', 'call 0x37a6'),
    ('seg_01EF_07.asm', '4EF8', 'les di, ptr [bp - 8]'),
    ('seg_24BC_01.asm', '0203', 'push bp'),
    ('seg_24BC_01.asm', '0204', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0206', 'push ds'),
    ('seg_24BC_01.asm', '0207', 'lds si, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '020B', 'les di, ptr [bp + 8]'),
    ('seg_24BC_01.asm', '020F', 'mov cx, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0213', 'cld'),
    ('seg_24BC_01.asm', '0214', 'mov al, byte ptr es:[di]'),
    ('seg_24BC_01.asm', '0217', 'xchg byte ptr [si], al'),
    ('seg_24BC_01.asm', '0219', 'inc si'),
    ('seg_24BC_01.asm', '021A', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '021B', 'loop 0x214'),
    ('seg_24BC_01.asm', '021D', 'pop ds'),
    ('seg_24BC_01.asm', '021E', 'leave'),
    ('seg_24BC_01.asm', '021F', 'retf 0xa'),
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


def pstr_errors():
    cache, errs = {}, []
    for name, addr, text in PSTRS:
        if name not in cache:
            cache[name] = {m.group(1): ast.literal_eval(m.group(2)) for m in map(PSTR_LINE.match, (CODE / name).read_text().splitlines()) if m}
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: pstr {text!r}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model: the week, the attempts, the event, the exchange

LEAGUES = (1, 2, 3)                # 37A6: [bp - 9] runs 1 ... 3, the league whose lower half meets the upper half of the next
KINDS = (0, 1)                     # 37A6: [bp - 0xa] runs 0 ... 1: the manager's word of the club record (+0x28), then the assistant's (+0x2A)
DRAWS = 8                          # 37BC, 37E1: 232A:076D(8), a draw of 1 ... 8
LOWER, UPPER = 8, 16               # 37C3, 37E8: the draws add 8 (the lower half of the league) and 16 (the upper half of the next one) to DS:02AD[league]
FIRST_WEEK, LAST_WEEK = 9, 0x30    # 4EE9, 4EEF: nothing in the weeks <= 9 and >= 0x30
CLUBS, ENTRIES = 176, 1000         # the clubs 1 ... 0xB0; the staff entries 1 ... 0x3E8
WINDOWS = (1, 201, 401, 601, 801)  # DS:0272: the pool's first entry for each kind of entry
WINDOW = 0xC7                      # 2E68: the window is 0xC7 + 1 entries wide, the draw is 1 ... 0xC7
SLOT_BASE = (0, 16, 32, 48)        # DS:02AD: the offset of the slots of each league
ATTEMPTS = [(league, kind) for league in LEAGUES for kind in KINDS]
EMPTY = dict(team=0, prev=0, rating=0, kind=0, name=b'', d0=0, d4=0)


def pass_weeks():
    """The weeks after which the pass runs: those of the month set (F221) in 10 ... 47."""
    return [w for w in T224.month_weeks() if FIRST_WEEK < w < LAST_WEEK]


def passes(w1, w2):
    """The passes between two saves of the weeks w1 < w2: the weeks w1 + 1 ... w2 of the set."""
    return [w for w in pass_weeks() if w1 < w <= w2]


def slot_a(league, draw):
    """37C3 ... 37D8: the club A of the draw, in the lower half of the league: the slot DS:02AD[league] + 8 + draw."""
    return SLOT_BASE[league] + LOWER + draw


def slot_b(league, draw):
    """37E8 ... 37FD: the club B of the draw, in the upper half of the next league: the slot DS:02AD[league] + 16 + draw."""
    return SLOT_BASE[league] + UPPER + draw


class Base:
    """A world of plain data: the staff entries (a dict of id -> entry), the clubs' staff words, the two human clubs, the club of each slot, the two excluded entries."""

    def __init__(self, entries=None, words=None, humans=(0, 0), slots=None, excluded=(0, 0)):
        self.entries, self.words, self.humans, self.slots, self.excluded = entries or {}, words or {}, tuple(humans), slots or {}, tuple(excluded)

    def entry(self, i):
        return dict(self.entries.get(i, EMPTY))

    def word(self, club, kind):
        return self.words.get((club, kind), 0)

    def slot(self, i):
        return self.slots.get(i, 0)


class World:
    """A base with the changes made over it (the base is not touched)."""

    def __init__(self, base):
        self.base, self.e, self.w = base, {}, {}

    def clone(self):
        t = World(self.base)
        t.e, t.w = dict(self.e), dict(self.w)
        return t

    def entry(self, i):
        return dict(self.e[i]) if i in self.e else self.base.entry(i)

    def word(self, club, kind):
        return self.w[club, kind] if (club, kind) in self.w else self.base.word(club, kind)

    def human(self, club):
        return club in self.base.humans

    def slot(self, i):
        return self.base.slot(i)


def sack(w, i, club):
    """2DDA(i, club): the entry (if any) goes to the pool, remembering its club, and the club's word for its kind is cleared."""
    if i == 0:
        return
    e = w.entry(i)
    e['prev'], e['team'] = e['team'], 0
    w.e[i] = e
    w.w[club, e['kind']] = 0


def hire(w, i, club):
    """2E1C(i, club): the entry joins the club (a club it had is remembered when it had one) and is the club's word of its kind."""
    e = w.entry(i)
    if e['team'] != 0:
        e['prev'] = e['team']
    e['team'] = club
    w.e[i] = e
    w.w[club, e['kind']] = i


def pool(w, kind, draw):
    """2E68: the entry of the pool for a draw of 1 ... 0xC7: from the window's `draw`th entry up the first with no club that is neither of the two excluded; after the end of the window, from its start."""
    base = WINDOWS[kind]
    i = base + draw - 1
    while True:
        if w.entry(i)['team'] == 0 and i not in w.base.excluded:
            return i
        i += 1
        if base + WINDOW < i:
            i = base


def rating(w, i):
    """The rating of an entry (byte +2 of the 4 byte entry)."""
    return w.entry(i)['rating']


def better_second(w, club):
    """23B9: whether the club's second staff member is rated above the first."""
    return rating(w, w.word(club, 1)) > rating(w, w.word(club, 0))


def rule(w, club):
    """23B9's decision by the rating: None for a human club and for a club with a staff word missing (23B9 does nothing), else whether the second is rated above the first."""
    if w.human(club) or not w.word(club, 0) or not w.word(club, 1):
        return None
    return better_second(w, club)


def order(w, club, exchange=None):
    """23B9: a computer club with both staff words set puts the second's contents into the manager's entry when the second is rated above the first (the contents of both entries are exchanged: name, entry and the two bytes of DS:DCD0, DS:DCD4; the manager's entry keeps kind 0, the other kind 1).
    `exchange` None follows the rating, True and False force the decision (the replay reads it from the result). Returns the decision (None when 23B9 does not decide)."""
    r = rule(w, club)
    if r is None:
        return None
    a, b = w.word(club, 0), w.word(club, 1)
    do = r if exchange is None else exchange
    if do:
        ea, eb = w.entry(a), w.entry(b)
        ea2, eb2 = dict(eb, kind=0), dict(ea, kind=1)
        w.e[a], w.e[b] = ea2, eb2
    return do


def attempt_ok(w, a, b, kind):
    """3806 ... 387B: the guards of an attempt: A's staff member of the kind is rated below B's, A is not human, B is not human (or it is the assistant)."""
    if not rating(w, w.word(a, kind)) < rating(w, w.word(b, kind)):
        return False
    return not w.human(a) and (not w.human(b) or kind == 1)


def middle(w, a, b, kind):
    """36E5 up to the pool: A's and B's staff members of the kind are sacked and B's is hired by A (a copy of the world)."""
    t = w.clone()
    wa, wb = t.word(a, kind), t.word(b, kind)
    sack(t, wa, a)
    sack(t, wb, b)
    hire(t, wb, a)
    return t


def event(w, a, b, kind, draw, exchange_a=None, exchange_b=None, log=None):
    """01EF:36E5 for the clubs A and B and a kind (a copy of the world): the exchange of B's staff member for A's; a computer B hires the pool entry of `draw`; then 23B9 for A and, for a computer B, for B.
    A human B is only told (no change). `log` collects the decisions of 23B9: (club, the decision, what the rating rule says)."""
    t = middle(w, a, b, kind)
    human_b = t.human(b)
    if not human_b:
        hire(t, pool(t, kind, draw), b)
    for club, forced in ((a, exchange_a), (b, exchange_b)):
        if club == b and human_b:
            continue
        r = rule(t, club)
        do = order(t, club, forced)
        if log is not None and do is not None:
            log.append((club, do, r, abs(rating(t, t.word(club, 1)) - rating(t, t.word(club, 0)))))
    return t


def sig(e):
    """What of an entry the replay compares: club, the club before, kind, name, the two bytes of the other tables."""
    return (e['team'], e['prev'], e['kind'], e['name'], e['d0'], e['d4'])


def changed_entries(pre, post):
    return {i for i in range(1, ENTRIES + 1) if sig(pre.entry(i)) != sig(post.entry(i))}


def changed_clubs(pre, post, entries):
    return {c for c in range(1, CLUBS + 1) for k in KINDS if pre.word(c, k) != post.word(c, k) or pre.word(c, k) in entries}


def settled(w, q, league):
    """Whether the clubs of the league's draws (the eight of the lower half and the eight of the upper half of the next) have in `w` the staff they have in the world `q`: later attempts do not draw them again (the pruning of the solver)."""
    clubs = [w.slot(slot_a(league, j)) for j in range(1, DRAWS + 1)] + [w.slot(slot_b(league, j)) for j in range(1, DRAWS + 1)]
    return all(w.word(c, k) == q.word(c, k) and sig(w.entry(w.word(c, k))) == sig(q.entry(q.word(c, k))) for c in clubs for k in KINDS)


def solve(pre, post):
    """The sequences of events that lead from the base `pre` to the base `post` over the six attempts: [(league, kind, draw1, draw2, A, B, the pool entry, exchange A, exchange B)] with None for an attempt without an event.
    A draw that leaves the pool entry the same is one event. The search is limited to the clubs whose staff changed and to pool entries that differ between the two (a hire that a later event undoes exactly is not searched)."""
    p, q = World(pre), World(post)
    changed = changed_entries(pre, post)
    clubs = changed_clubs(pre, post, changed)
    sols = []

    def final_ok(t):
        return all(sig(t.entry(i)) == sig(q.entry(i)) for i in changed | set(t.e))

    def dfs(n, t, ev):
        if n == len(ATTEMPTS):
            if final_ok(t):
                sols.append(list(ev))
            return
        league, kind = ATTEMPTS[n]

        def go(t2, e2):
            if kind == KINDS[-1] and not settled(t2, q, league):       # both kinds of the league are done: its clubs are what they will be
                return
            dfs(n + 1, t2, e2)
        go(t, ev + [None])
        for d1 in range(1, DRAWS + 1):
            a = t.slot(slot_a(league, d1))
            if a not in clubs or t.human(a):
                continue
            for d2 in range(1, DRAWS + 1):
                b = t.slot(slot_b(league, d2))
                if b not in clubs or (t.human(b) and kind != 1):
                    continue
                draws = [None] if t.human(b) else range(1, WINDOW + 1)
                mid, seen = middle(t, a, b, kind), set()
                for d in draws:
                    key = None if d is None else pool(mid, kind, d)
                    if key in seen or (key is not None and key not in changed):       # a hire changes the entry's club: the pool entry is one that differs
                        continue
                    seen.add(key)
                    for fa in (False, True):
                        for fb in ((False, True) if not t.human(b) else (False,)):
                            go(event(t, a, b, kind, d, fa, fb), ev + [(league, kind, d1, d2, a, b, key, fa, fb)])
    dfs(0, p, [])
    return sols, len(changed), sorted(clubs)


def replay(pre, sol):
    """The events of a solution applied in order over the base `pre`: the worlds before each event, the final world, the decisions of 23B9."""
    t, before, log = World(pre), [], []
    for ev in sol:
        if ev is None:
            continue
        league, kind, d1, d2, a, b, key, fa, fb = ev
        before.append((ev, t))
        # the pool entry is given: the draw that leads to it is the entry's position in the window
        t = event(t, a, b, kind, key - WINDOWS[kind] + 1 if key is not None else None, fa, fb, log)
    return before, t, log


# ---------------------------------------------------------------- the saved games

SEQ = ['interrupted-week-file', 'league-one-verified', 'league-four-reloaded', 'league8', 'league10', 'league12-cup-qf', 'league16',
       'cup-winner', 'league24', 'post-league30']      # the saves of one line of play, by week: 4, 5, 9, 16, 19, 25, 32, 37, 47, 56
BLOCKS = {}


def _offsets():
    spec = importlib.util.spec_from_file_location('save', ROOT / 'tools' / 'data' / 'save.py')
    save = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(save)
    o = 0
    for dest, size in save.BLOCKS:
        BLOCKS[dest] = o
        o += size


class Image(Base):
    """A saved game as a base (rule 14: read from .cache at run time, never kept)."""

    def __init__(self, img):
        if not BLOCKS:
            _offsets()
        self.img = img
        self.humans = (img[BLOCKS['DS:DCBA']], img[BLOCKS['DS:DCBA'] + 1])
        g = BLOCKS['[DS:D7D2]']
        self.excluded = (img[g + 5] | img[g + 6] << 8, img[g + 7] | img[g + 8] << 8)
        self.week = img[g]

    def entry(self, i):
        im, s = self.img, BLOCKS['[DS:DCC8]'] + 4 * i
        n = BLOCKS['[DS:DCCC]'] + 11 * i
        return dict(team=im[s], prev=im[s + 1], rating=im[s + 2], kind=im[s + 3], name=bytes(im[n:n + 11]),
                    d0=im[BLOCKS['[DS:DCD0]'] + i], d4=im[BLOCKS['[DS:DCD4]'] + i])

    def word(self, club, kind):
        o = BLOCKS['[DS:D7C2]'] + 62 * (club - 1) + 0x28 + 2 * kind
        return self.img[o] | self.img[o + 1] << 8

    def slot(self, i):
        return self.img[BLOCKS['DS:D7D6'] + i - 1]


def saves():
    """[(name, Image)] of the saves of SEQ found under .cache/saves, in the order of the weeks."""
    out = []
    for name in SEQ:
        f = ROOT / '.cache' / 'saves' / name / 'SAVE1.1-0'
        if f.exists():
            out.append((name, Image(f.read_bytes()), hashlib.sha256(f.read_bytes()).hexdigest()))
    return out


def survey(states):
    """The counts of the saves: for each pair of neighbours the passes between them, and what the model makes of the difference."""
    c = collections.Counter()

    def add(key, n=1):
        c[key] += n
    for (n1, s1, _), (n2, s2, _) in zip(states, states[1:]):
        ps = passes(s1.week, s2.week)
        changed = changed_entries(s1, s2)
        if not ps:
            add('pairs without a pass')
            add('entries changed in a pair without a pass', len(changed))
            add('staff words changed in a pair without a pass', len(changed_clubs(s1, s2, set())))
            continue
        add('pairs with one pass')
        sols, nchanged, clubs = solve(s1, s2)
        add('entries changed in a pair with a pass', nchanged)
        add('solutions', len(sols))
        add('reversed pairs explained', bool(solve(s2, s1)[0]))       # the control: the model does not explain what it did not make
        if len(sols) != 1:
            continue
        before, end, log = replay(s1, sols[0])
        add('events', len(before))
        add('attempts without an event', len(ATTEMPTS) - len(before))
        for (league, kind, d1, d2, a, b, key, fa, fb), w in before:
            add(f'events of the kind {kind}')
            add(f'events of the league {league}')
            add('events satisfying the rating condition', attempt_ok(w, a, b, kind))
            add('events with a human B', w.human(b))
            add('events with the pool entry of the attempt kind', key is None or w.entry(key)['kind'] == kind)
        add('decisions of 23B9', len(log))
        add('decisions that follow the rating rule', sum(do == r for _, do, r, _ in log))
        add('decisions that exchange', sum(do for _, do, _, _ in log))
        c['largest margin of a decision against the rule'] = max([c['largest margin of a decision against the rule']] + [m for _, do, r, m in log if do != r])
    for (_, s1, _), (_, s3, _) in zip(states, states[2:]):
        if len(passes(s1.week, s3.week)) > 1:
            add('spans of two passes')
            add('spans of two passes explained by one pass', bool(solve(s1, s3)[0]))      # the control: one pass of six attempts does not reach two passes' changes
    return dict(sorted(c.items()))


def invariants(c):
    """The statements the saves must bear out: the list of what fails."""
    c = collections.Counter(c)
    bad = []
    if c['entries changed in a pair without a pass'] or c['staff words changed in a pair without a pass']:
        bad.append('a pair without a pass changed staff')
    if c['solutions'] != c['pairs with one pass']:
        bad.append('a pass is not explained by exactly one sequence')
    if c['events satisfying the rating condition'] != c['events']:
        bad.append('an event does not satisfy the rating condition')
    if c['reversed pairs explained'] or c['spans of two passes explained by one pass']:
        bad.append('the model explains what it did not make')
    if c['events with a human B']:
        bad.append('an event with a human B')
    if c['decisions that follow the rating rule'] * 20 < c['decisions of 23B9'] * 19:
        bad.append('the exchanges of 23B9 do not follow the rating')
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors() + pstr_errors()
    if errs:
        raise SystemExit('T225 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T225 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables, the passes after the weeks {pass_weeks()}')
    states = saves()
    if len(states) < 2:
        print('T225 states skipped: no saves under .cache (rule 14)')
        return
    counts = survey(states)
    bad = invariants(counts)
    if bad:
        raise SystemExit(f'T225 FAILED: {bad}: {counts}')
    print(f'T225 states ok: {len(states)} saves; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T225 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T225', 'counts': counts, 'games': {n: s for n, _, s in states}}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
