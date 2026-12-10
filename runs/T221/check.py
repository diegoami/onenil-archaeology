#!/usr/bin/env python3
"""T221: the staff browser (01EF:3524, 3377, 2FF3, 3332, 3352): the stored screen, the list, the panel and the footer, against the committed screens (F218).

    python3 runs/T221/check.py --check       the listing, the tables (committed); the committed staff screens: each is exactly the screen the routines draw from what it shows, and what it shows obeys the rules of the cost, the bonus and the rating
    python3 runs/T221/check.py --record      write staff-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F218 cites are present; the stored screens DS:6CC2 (the frame) and DS:6322 (the prompt row), the role names DS:0286 ..., the bases DS:02DD ..., the rating words DS:8A0C and their index table DS:0FE0, the countries DS:9A2C and the dashed field DS:0F10 are the bytes F218 reads.
2. The screens (committed step records, 80 x 25 text and the highlighted cells): each distinct screen whose row 2 reads `Currently viewing :` is parsed into the role, the list of 20 names, the panel (the name, the country, the rating, the current and the previous team, the cost, the bonus) and the footer.
3. The rule: the screen is the decoded stored screen DS:6CC2, the role name at (2, 61), the list's initials at the column 11 and its names at the column 13 from the row 4, the panel right-aligned to the column 75 (the cost and the bonus in boxes, two cells a digit, from the column 76), the next and the previous role at (21, 43) and (22, 43), `SACK` over `Hire` when the club's own staff, the name at (23, 49), the prompt row DS:6322;
   the cost is the level times the role's base (06E8:01DF), the bonus is 58 times the cost, or 0 for an unemployed one (01EF:2D98), the rating is the word the role's table gives for the level (1B55:1D7E).
Records hold counts and decoded numbers (rule 13, 14); the people's names are on the screens, not in the record.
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


T220 = _load(220)
T219 = T220.T219
T216 = T220.T216
T215 = T220.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'staff-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x6CC2, 948): 'ec8e7f260c13a0cc4dbaff1624c614775fdd325cfc78df2ba775d446546781bd',      # the stored screen of the staff browser
    (0x6322, 35): '99cd930c59d549f1899302339fb0b1e9b3117015f2a980bb1187cc369d6e0461',       # the prompt row `Esc-exit`
    (0x286, 39): '3d8925df3d8a16cec2bd45c838e8a2bf523d2573d226b049d1234d0d29d725d4',        # the names of the roles 1 ... 3
    (0x2DD, 3): '8d314c86337cc330a67150230fbc67d71925c8899f6b1e15d353b423b6686989',         # the bases of the roles 1 ... 3
    (0x8A0C, 2208): '3e331f1413594688157c9aa65006fec7562c0ce7a1bd750c358a093f51ca13ac',     # the words, 16 bytes each, indexes 0 ... 137
    (0xFE0, 48): '3bc8881b347bd309dcb8831cb0ae8c14ba4be7e604b8dd3e504bae12dd2cf59c',        # the tables of the words' indexes
    (0x9A2C, 2064): 'f389410dd18202d044f95becb8b20f6cd238bc55b5d6655f1ae76409b7d39fcf',     # the countries, 16 bytes each, indexes 0 ... 128
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',         # the dashed field of 15 cells
}
CITED = [   # (file, address, the listing's text)
    ('seg_01EF_05.asm', '2FF3', 'enter 4, 0'),
    ('seg_01EF_05.asm', '2FF7', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '2FFA', 'shl ax, 2'),
    ('seg_01EF_05.asm', '2FFD', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3001', 'add di, ax'),
    ('seg_01EF_05.asm', '3003', 'mov word ptr [bp - 4], di'),
    ('seg_01EF_05.asm', '3006', 'mov word ptr [bp - 2], es'),
    ('seg_01EF_05.asm', '3009', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '300C', 'call 0x28e1'),
    ('seg_01EF_05.asm', '300F', 'mov word ptr [0xdd64], ax'),
    ('seg_01EF_05.asm', '3012', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3015', 'push 5'),
    ('seg_01EF_05.asm', '3017', 'push 0x4b'),
    ('seg_01EF_05.asm', '3019', 'call far 1B55:1E90'),
    ('seg_01EF_05.asm', '301E', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3021', 'les di, ptr [0xdcd0]'),
    ('seg_01EF_05.asm', '3025', 'add di, ax'),
    ('seg_01EF_05.asm', '3027', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_05.asm', '302A', 'xor ah, ah'),
    ('seg_01EF_05.asm', '302C', 'mov di, ax'),
    ('seg_01EF_05.asm', '302E', 'shl di, 4'),
    ('seg_01EF_05.asm', '3031', 'add di, 0x9a2c'),
    ('seg_01EF_05.asm', '3035', 'push ds'),
    ('seg_01EF_05.asm', '3036', 'push di'),
    ('seg_01EF_05.asm', '3037', 'push 7'),
    ('seg_01EF_05.asm', '3039', 'push 0x4b'),
    ('seg_01EF_05.asm', '303B', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '303E', 'push ds'),
    ('seg_01EF_05.asm', '303F', 'push di'),
    ('seg_01EF_05.asm', '3040', 'call far 232A:0283'),
    ('seg_01EF_05.asm', '3045', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3048', 'push 9'),
    ('seg_01EF_05.asm', '304A', 'push 0x4b'),
    ('seg_01EF_05.asm', '304C', 'call far 1B55:1D7E'),
    ('seg_01EF_05.asm', '3051', 'les di, ptr [bp - 4]'),
    ('seg_01EF_05.asm', '3054', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_05.asm', '3058', 'jne 0x306f'),
    ('seg_01EF_05.asm', '305A', 'mov di, 0x2fe3'),
    ('seg_01EF_05.asm', '305D', 'push cs'),
    ('seg_01EF_05.asm', '305E', 'push di'),
    ('seg_01EF_05.asm', '305F', 'push 0xb'),
    ('seg_01EF_05.asm', '3061', 'push 0x4b'),
    ('seg_01EF_05.asm', '3063', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '3066', 'push ds'),
    ('seg_01EF_05.asm', '3067', 'push di'),
    ('seg_01EF_05.asm', '3068', 'call far 232A:0283'),
    ('seg_01EF_05.asm', '306D', 'jmp 0x3081'),
    ('seg_01EF_05.asm', '306F', 'les di, ptr [bp - 4]'),
    ('seg_01EF_05.asm', '3072', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_05.asm', '3075', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3077', 'push ax'),
    ('seg_01EF_05.asm', '3078', 'push 0xb'),
    ('seg_01EF_05.asm', '307A', 'push 0x4b'),
    ('seg_01EF_05.asm', '307C', 'call far 1B55:0F3B'),
    ('seg_01EF_05.asm', '3081', 'les di, ptr [bp - 4]'),
    ('seg_01EF_05.asm', '3084', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_01EF_05.asm', '3089', 'jne 0x30a0'),
    ('seg_01EF_05.asm', '308B', 'mov di, 0x2fee'),
    ('seg_01EF_05.asm', '308E', 'push cs'),
    ('seg_01EF_05.asm', '308F', 'push di'),
    ('seg_01EF_05.asm', '3090', 'push 0xd'),
    ('seg_01EF_05.asm', '3092', 'push 0x4b'),
    ('seg_01EF_05.asm', '3094', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '3097', 'push ds'),
    ('seg_01EF_05.asm', '3098', 'push di'),
    ('seg_01EF_05.asm', '3099', 'call far 232A:0283'),
    ('seg_01EF_05.asm', '309E', 'jmp 0x30b3'),
    ('seg_01EF_05.asm', '30A0', 'les di, ptr [bp - 4]'),
    ('seg_01EF_05.asm', '30A3', 'mov al, byte ptr es:[di + 1]'),
    ('seg_01EF_05.asm', '30A7', 'xor ah, ah'),
    ('seg_01EF_05.asm', '30A9', 'push ax'),
    ('seg_01EF_05.asm', '30AA', 'push 0xd'),
    ('seg_01EF_05.asm', '30AC', 'push 0x4b'),
    ('seg_01EF_05.asm', '30AE', 'call far 1B55:0F3B'),
    ('seg_01EF_05.asm', '30B3', 'mov word ptr [0xdd64], 0x70'),
    ('seg_01EF_05.asm', '30B9', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '30BC', 'call far 06E8:01DF'),
    ('seg_01EF_05.asm', '30C1', 'push dx'),
    ('seg_01EF_05.asm', '30C2', 'push ax'),
    ('seg_01EF_05.asm', '30C3', 'push 0xf'),
    ('seg_01EF_05.asm', '30C5', 'push 0x4c'),
    ('seg_01EF_05.asm', '30C7', 'call far 1B55:101E'),
    ('seg_01EF_05.asm', '30CC', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '30CF', 'call 0x2d98'),
    ('seg_01EF_05.asm', '30D2', 'push dx'),
    ('seg_01EF_05.asm', '30D3', 'push ax'),
    ('seg_01EF_05.asm', '30D4', 'push 0x11'),
    ('seg_01EF_05.asm', '30D6', 'push 0x4c'),
    ('seg_01EF_05.asm', '30D8', 'call far 1B55:101E'),
    ('seg_01EF_05.asm', '30DD', 'leave'),
    ('seg_01EF_05.asm', '30DE', 'ret 4'),
    ('seg_01EF_04.asm', '2D98', 'enter 8, 0'),
    ('seg_01EF_04.asm', '2D9C', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2D9F', 'shl ax, 2'),
    ('seg_01EF_04.asm', '2DA2', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_04.asm', '2DA6', 'add di, ax'),
    ('seg_01EF_04.asm', '2DA8', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_04.asm', '2DAC', 'jne 0x2db8'),
    ('seg_01EF_04.asm', '2DAE', 'xor ax, ax'),
    ('seg_01EF_04.asm', '2DB0', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_04.asm', '2DB3', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_04.asm', '2DB6', 'jmp 0x2dd0'),
    ('seg_01EF_04.asm', '2DB8', 'push word ptr [bp + 4]'),
    ('seg_01EF_04.asm', '2DBB', 'call far 06E8:01DF'),
    ('seg_01EF_04.asm', '2DC0', 'mov cx, 0x3a'),
    ('seg_01EF_04.asm', '2DC3', 'xor bx, bx'),
    ('seg_01EF_04.asm', '2DC5', 'call far 26C9:0A2A'),
    ('seg_01EF_04.asm', '2DCA', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_04.asm', '2DCD', 'mov word ptr [bp - 2], dx'),
    ('seg_01EF_04.asm', '2DD0', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_04.asm', '2DD3', 'mov dx, word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '2DD6', 'leave'),
    ('seg_01EF_04.asm', '2DD7', 'ret 2'),
    ('seg_01EF_04.asm', '28E1', 'enter 6, 0'),
    ('seg_01EF_04.asm', '28E5', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_04.asm', '28E8', 'shl ax, 2'),
    ('seg_01EF_04.asm', '28EB', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_04.asm', '28EF', 'add di, ax'),
    ('seg_01EF_04.asm', '28F1', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_04.asm', '28F4', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_04.asm', '28F7', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_04.asm', '28FB', 'jne 0x2904'),
    ('seg_01EF_04.asm', '28FD', 'mov word ptr [bp - 2], 7'),
    ('seg_01EF_04.asm', '2902', 'jmp 0x2917'),
    ('seg_01EF_04.asm', '2904', 'les di, ptr [bp - 6]'),
    ('seg_01EF_04.asm', '2907', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_04.asm', '290A', 'xor ah, ah'),
    ('seg_01EF_04.asm', '290C', 'push ax'),
    ('seg_01EF_04.asm', '290D', 'call far 1B55:0EA2'),
    ('seg_01EF_04.asm', '2912', 'xor ah, ah'),
    ('seg_01EF_04.asm', '2914', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_04.asm', '2917', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '291A', 'leave'),
    ('seg_01EF_04.asm', '291B', 'ret 2'),
    ('seg_01EF_05.asm', '3332', 'enter 2, 0'),
    ('seg_01EF_05.asm', '3336', 'cmp byte ptr [0x27f], 3'),
    ('seg_01EF_05.asm', '333B', 'jge 0x3347'),
    ('seg_01EF_05.asm', '333D', 'mov al, byte ptr [0x27f]'),
    ('seg_01EF_05.asm', '3340', 'inc al'),
    ('seg_01EF_05.asm', '3342', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_05.asm', '3345', 'jmp 0x334b'),
    ('seg_01EF_05.asm', '3347', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_05.asm', '334B', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_05.asm', '334E', 'leave'),
    ('seg_01EF_05.asm', '334F', 'ret 2'),
    ('seg_01EF_05.asm', '3352', 'enter 2, 0'),
    ('seg_01EF_05.asm', '3356', 'cmp byte ptr [0x27f], 1'),
    ('seg_01EF_05.asm', '335B', 'jle 0x3367'),
    ('seg_01EF_05.asm', '335D', 'mov al, byte ptr [0x27f]'),
    ('seg_01EF_05.asm', '3360', 'dec al'),
    ('seg_01EF_05.asm', '3362', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_05.asm', '3365', 'jmp 0x336b'),
    ('seg_01EF_05.asm', '3367', 'mov byte ptr [bp - 1], 3'),
    ('seg_01EF_05.asm', '336B', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_05.asm', '336E', 'leave'),
    ('seg_01EF_05.asm', '336F', 'ret 2'),
    ('seg_01EF_05.asm', '3377', 'enter 0x106, 0'),
    ('seg_01EF_05.asm', '337B', 'mov di, 0x6cc2'),
    ('seg_01EF_05.asm', '337E', 'push ds'),
    ('seg_01EF_05.asm', '337F', 'push di'),
    ('seg_01EF_05.asm', '3380', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '3383', 'push ds'),
    ('seg_01EF_05.asm', '3384', 'push di'),
    ('seg_01EF_05.asm', '3385', 'call far 232A:052F'),
    ('seg_01EF_05.asm', '338A', 'mov word ptr [bp - 4], 4'),
    ('seg_01EF_05.asm', '338F', 'mov ax, word ptr [0x27c]'),
    ('seg_01EF_05.asm', '3392', 'add ax, 0x13'),
    ('seg_01EF_05.asm', '3395', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_05.asm', '3398', 'mov ax, word ptr [0x27c]'),
    ('seg_01EF_05.asm', '339B', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_05.asm', '339E', 'ja 0x3410'),
    ('seg_01EF_05.asm', '33A0', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_05.asm', '33A3', 'jmp 0x33a8'),
    ('seg_01EF_05.asm', '33A5', 'inc word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '33A8', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '33AB', 'shl di, 1'),
    ('seg_01EF_05.asm', '33AD', 'push word ptr [di - 0x2e26]'),
    ('seg_01EF_05.asm', '33B1', 'call 0x28e1'),
    ('seg_01EF_05.asm', '33B4', 'push ax'),
    ('seg_01EF_05.asm', '33B5', 'lea di, [bp - 0x106]'),
    ('seg_01EF_05.asm', '33B9', 'push ss'),
    ('seg_01EF_05.asm', '33BA', 'push di'),
    ('seg_01EF_05.asm', '33BB', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '33BE', 'shl di, 1'),
    ('seg_01EF_05.asm', '33C0', 'mov ax, word ptr [di - 0x2e26]'),
    ('seg_01EF_05.asm', '33C4', 'les di, ptr [0xdcd4]'),
    ('seg_01EF_05.asm', '33C8', 'add di, ax'),
    ('seg_01EF_05.asm', '33CA', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_05.asm', '33CD', 'push ax'),
    ('seg_01EF_05.asm', '33CE', 'call far 26C9:0C6F'),
    ('seg_01EF_05.asm', '33D3', 'mov al, byte ptr [bp - 4]'),
    ('seg_01EF_05.asm', '33D6', 'push ax'),
    ('seg_01EF_05.asm', '33D7', 'push 0xb'),
    ('seg_01EF_05.asm', '33D9', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '33DC', 'push ds'),
    ('seg_01EF_05.asm', '33DD', 'push di'),
    ('seg_01EF_05.asm', '33DE', 'call far 232A:041B'),
    ('seg_01EF_05.asm', '33E3', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '33E6', 'shl di, 1'),
    ('seg_01EF_05.asm', '33E8', 'imul ax, word ptr [di - 0x2e26], 0xb'),
    ('seg_01EF_05.asm', '33ED', 'les di, ptr [0xdccc]'),
    ('seg_01EF_05.asm', '33F1', 'add di, ax'),
    ('seg_01EF_05.asm', '33F3', 'push es'),
    ('seg_01EF_05.asm', '33F4', 'push di'),
    ('seg_01EF_05.asm', '33F5', 'mov al, byte ptr [bp - 4]'),
    ('seg_01EF_05.asm', '33F8', 'push ax'),
    ('seg_01EF_05.asm', '33F9', 'push 0xd'),
    ('seg_01EF_05.asm', '33FB', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '33FE', 'push ds'),
    ('seg_01EF_05.asm', '33FF', 'push di'),
    ('seg_01EF_05.asm', '3400', 'call far 232A:039D'),
    ('seg_01EF_05.asm', '3405', 'inc word ptr [bp - 4]'),
    ('seg_01EF_05.asm', '3408', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '340B', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_05.asm', '340E', 'jne 0x33a5'),
    ('seg_01EF_05.asm', '3410', 'mov al, byte ptr [0x27e]'),
    ('seg_01EF_05.asm', '3413', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3415', 'add ax, 3'),
    ('seg_01EF_05.asm', '3418', 'push ax'),
    ('seg_01EF_05.asm', '3419', 'push 0xa'),
    ('seg_01EF_05.asm', '341B', 'push 0xe'),
    ('seg_01EF_05.asm', '341D', 'call far 232A:0203'),
    ('seg_01EF_05.asm', '3422', 'mov al, byte ptr [0x27e]'),
    ('seg_01EF_05.asm', '3425', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3427', 'add ax, word ptr [0x27c]'),
    ('seg_01EF_05.asm', '342B', 'dec ax'),
    ('seg_01EF_05.asm', '342C', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '342F', 'mov word ptr ss:[di - 2], ax'),
    ('seg_01EF_05.asm', '3433', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_05.asm', '3437', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '343B', 'xor ah, ah'),
    ('seg_01EF_05.asm', '343D', 'mov di, ax'),
    ('seg_01EF_05.asm', '343F', 'mov dl, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '3443', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '3446', 'mov di, word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '344A', 'shl di, 1'),
    ('seg_01EF_05.asm', '344C', 'mov ax, word ptr [di - 0x2e26]'),
    ('seg_01EF_05.asm', '3450', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3453', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3457', 'add di, ax'),
    ('seg_01EF_05.asm', '3459', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_05.asm', '345C', 'cmp al, dl'),
    ('seg_01EF_05.asm', '345E', 'jne 0x3475'),
    ('seg_01EF_05.asm', '3460', 'push 0xb'),
    ('seg_01EF_05.asm', '3462', 'mov di, 0x3372'),
    ('seg_01EF_05.asm', '3465', 'push cs'),
    ('seg_01EF_05.asm', '3466', 'push di'),
    ('seg_01EF_05.asm', '3467', 'push 0x17'),
    ('seg_01EF_05.asm', '3469', 'push 0x2c'),
    ('seg_01EF_05.asm', '346B', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '346E', 'push ds'),
    ('seg_01EF_05.asm', '346F', 'push di'),
    ('seg_01EF_05.asm', '3470', 'call far 232A:041B'),
    ('seg_01EF_05.asm', '3475', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '3478', 'mov di, word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '347C', 'shl di, 1'),
    ('seg_01EF_05.asm', '347E', 'push word ptr [di - 0x2e26]'),
    ('seg_01EF_05.asm', '3482', 'call 0x28e1'),
    ('seg_01EF_05.asm', '3485', 'push ax'),
    ('seg_01EF_05.asm', '3486', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '3489', 'mov di, word ptr ss:[di - 2]'),
    ('seg_01EF_05.asm', '348D', 'shl di, 1'),
    ('seg_01EF_05.asm', '348F', 'imul ax, word ptr [di - 0x2e26], 0xb'),
    ('seg_01EF_05.asm', '3494', 'les di, ptr [0xdccc]'),
    ('seg_01EF_05.asm', '3498', 'add di, ax'),
    ('seg_01EF_05.asm', '349A', 'push es'),
    ('seg_01EF_05.asm', '349B', 'push di'),
    ('seg_01EF_05.asm', '349C', 'push 0x17'),
    ('seg_01EF_05.asm', '349E', 'push 0x31'),
    ('seg_01EF_05.asm', '34A0', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '34A3', 'push ds'),
    ('seg_01EF_05.asm', '34A4', 'push di'),
    ('seg_01EF_05.asm', '34A5', 'call far 232A:041B'),
    ('seg_01EF_05.asm', '34AA', 'push 7'),
    ('seg_01EF_05.asm', '34AC', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '34AF', 'push di'),
    ('seg_01EF_05.asm', '34B0', 'call 0x3332'),
    ('seg_01EF_05.asm', '34B3', 'cwde'),
    ('seg_01EF_05.asm', '34B4', 'imul di, ax, 0xd'),
    ('seg_01EF_05.asm', '34B7', 'add di, 0x279'),
    ('seg_01EF_05.asm', '34BB', 'push ds'),
    ('seg_01EF_05.asm', '34BC', 'push di'),
    ('seg_01EF_05.asm', '34BD', 'push 0x15'),
    ('seg_01EF_05.asm', '34BF', 'push 0x2b'),
    ('seg_01EF_05.asm', '34C1', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '34C4', 'push ds'),
    ('seg_01EF_05.asm', '34C5', 'push di'),
    ('seg_01EF_05.asm', '34C6', 'call far 232A:041B'),
    ('seg_01EF_05.asm', '34CB', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_05.asm', '34CE', 'push di'),
    ('seg_01EF_05.asm', '34CF', 'call 0x3352'),
    ('seg_01EF_05.asm', '34D2', 'cwde'),
    ('seg_01EF_05.asm', '34D3', 'imul di, ax, 0xd'),
    ('seg_01EF_05.asm', '34D6', 'add di, 0x279'),
    ('seg_01EF_05.asm', '34DA', 'push ds'),
    ('seg_01EF_05.asm', '34DB', 'push di'),
    ('seg_01EF_05.asm', '34DC', 'push 0x16'),
    ('seg_01EF_05.asm', '34DE', 'push 0x2b'),
    ('seg_01EF_05.asm', '34E0', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '34E3', 'push ds'),
    ('seg_01EF_05.asm', '34E4', 'push di'),
    ('seg_01EF_05.asm', '34E5', 'call far 232A:039D'),
    ('seg_01EF_05.asm', '34EA', 'push 0x70'),
    ('seg_01EF_05.asm', '34EC', 'mov al, byte ptr [0x27f]'),
    ('seg_01EF_05.asm', '34EF', 'cwde'),
    ('seg_01EF_05.asm', '34F0', 'imul di, ax, 0xd'),
    ('seg_01EF_05.asm', '34F3', 'add di, 0x279'),
    ('seg_01EF_05.asm', '34F7', 'push ds'),
    ('seg_01EF_05.asm', '34F8', 'push di'),
    ('seg_01EF_05.asm', '34F9', 'push 2'),
    ('seg_01EF_05.asm', '34FB', 'push 0x3d'),
    ('seg_01EF_05.asm', '34FD', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '3500', 'push ds'),
    ('seg_01EF_05.asm', '3501', 'push di'),
    ('seg_01EF_05.asm', '3502', 'call far 232A:041B'),
    ('seg_01EF_05.asm', '3507', 'mov al, byte ptr [0x27e]'),
    ('seg_01EF_05.asm', '350A', 'xor ah, ah'),
    ('seg_01EF_05.asm', '350C', 'add ax, word ptr [0x27c]'),
    ('seg_01EF_05.asm', '3510', 'dec ax'),
    ('seg_01EF_05.asm', '3511', 'push ax'),
    ('seg_01EF_05.asm', '3512', 'push 1'),
    ('seg_01EF_05.asm', '3514', 'push 0xc8'),
    ('seg_01EF_05.asm', '3517', 'push 0x18'),
    ('seg_01EF_05.asm', '3519', 'push 0xb'),
    ('seg_01EF_05.asm', '351B', 'call far 232A:0167'),
    ('seg_01EF_05.asm', '3520', 'leave'),
    ('seg_01EF_05.asm', '3521', 'ret 2'),
    ('seg_01EF_05.asm', '3524', 'enter 4, 0'),
    ('seg_01EF_05.asm', '3528', 'push bp'),
    ('seg_01EF_05.asm', '3529', 'call 0x2efa'),
    ('seg_01EF_05.asm', '352C', 'push bp'),
    ('seg_01EF_05.asm', '352D', 'call 0x3377'),
    ('seg_01EF_05.asm', '3530', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '3533', 'shl di, 1'),
    ('seg_01EF_05.asm', '3535', 'push word ptr [di - 0x2e26]'),
    ('seg_01EF_05.asm', '3539', 'push bp'),
    ('seg_01EF_05.asm', '353A', 'call 0x2ff3'),
    ('seg_01EF_05.asm', '353D', 'mov di, 0x6322'),
    ('seg_01EF_05.asm', '3540', 'push ds'),
    ('seg_01EF_05.asm', '3541', 'push di'),
    ('seg_01EF_05.asm', '3542', 'mov di, 0xdd5c'),
    ('seg_01EF_05.asm', '3545', 'push ds'),
    ('seg_01EF_05.asm', '3546', 'push di'),
    ('seg_01EF_05.asm', '3547', 'call far 232A:052F'),
    ('seg_01EF_05.asm', '354C', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_05.asm', '3550', 'push es'),
    ('seg_01EF_05.asm', '3551', 'push di'),
    ('seg_01EF_05.asm', '3552', 'les di, ptr [0xdd58]'),
    ('seg_01EF_05.asm', '3556', 'push es'),
    ('seg_01EF_05.asm', '3557', 'push di'),
    ('seg_01EF_05.asm', '3558', 'push 0xfa0'),
    ('seg_01EF_05.asm', '355B', 'call far 26C9:0A12'),
    ('seg_01EF_05.asm', '3560', 'call far 232A:099B'),
    ('seg_06E8_01.asm', '01DF', 'enter 0xa, 0'),
    ('seg_06E8_01.asm', '01E3', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_01.asm', '01E6', 'shl ax, 2'),
    ('seg_06E8_01.asm', '01E9', 'les di, ptr [0xdcc8]'),
    ('seg_06E8_01.asm', '01ED', 'add di, ax'),
    ('seg_06E8_01.asm', '01EF', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_01.asm', '01F3', 'xor ah, ah'),
    ('seg_06E8_01.asm', '01F5', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_01.asm', '01F8', 'mov al, byte ptr es:[di + 3]'),
    ('seg_06E8_01.asm', '01FC', 'cwde'),
    ('seg_06E8_01.asm', '01FD', 'mov di, ax'),
    ('seg_06E8_01.asm', '01FF', 'mov al, byte ptr [di + 0x2dc]'),
    ('seg_06E8_01.asm', '0203', 'xor ah, ah'),
    ('seg_06E8_01.asm', '0205', 'mul word ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0208', 'xor dx, dx'),
    ('seg_06E8_01.asm', '020A', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_01.asm', '020D', 'mov word ptr [bp - 2], dx'),
    ('seg_06E8_01.asm', '0210', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_01.asm', '0213', 'mov dx, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '0216', 'leave'),
    ('seg_06E8_01.asm', '0217', 'retf 2'),
    ('seg_1B55_03.asm', '1D7E', 'enter 0x18, 0'),
    ('seg_1B55_03.asm', '1D82', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1D85', 'shl ax, 2'),
    ('seg_1B55_03.asm', '1D88', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_03.asm', '1D8C', 'add di, ax'),
    ('seg_1B55_03.asm', '1D8E', 'mov word ptr [bp - 0x18], di'),
    ('seg_1B55_03.asm', '1D91', 'mov word ptr [bp - 0x16], es'),
    ('seg_1B55_03.asm', '1D94', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1B55_03.asm', '1D98', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1D9A', 'xor dx, dx'),
    ('seg_1B55_03.asm', '1D9C', 'push dx'),
    ('seg_1B55_03.asm', '1D9D', 'push ax'),
    ('seg_1B55_03.asm', '1D9E', 'push 0'),
    ('seg_1B55_03.asm', '1DA0', 'push 1'),
    ('seg_1B55_03.asm', '1DA2', 'call far 24BC:04C0'),
    ('seg_1B55_03.asm', '1DA7', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_03.asm', '1DAA', 'les di, ptr [bp - 0x18]'),
    ('seg_1B55_03.asm', '1DAD', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_03.asm', '1DB1', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1DB3', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_03.asm', '1DB6', 'cmp word ptr [bp - 4], 0xb0'),
    ('seg_1B55_03.asm', '1DBB', 'jbe 0x1dc2'),
    ('seg_1B55_03.asm', '1DBD', 'mov word ptr [bp - 4], 0xb0'),
    ('seg_1B55_03.asm', '1DC2', 'cmp word ptr [bp + 0xa], 0x3be'),
    ('seg_1B55_03.asm', '1DC7', 'jne 0x1de4'),
    ('seg_1B55_03.asm', '1DC9', 'cmp byte ptr [0xdcd8], 9'),
    ('seg_1B55_03.asm', '1DCE', 'jne 0x1de4'),
    ('seg_1B55_03.asm', '1DD0', 'mov di, 0x1d73'),
    ('seg_1B55_03.asm', '1DD3', 'push cs'),
    ('seg_1B55_03.asm', '1DD4', 'push di'),
    ('seg_1B55_03.asm', '1DD5', 'lea di, [bp - 0x14]'),
    ('seg_1B55_03.asm', '1DD8', 'push ss'),
    ('seg_1B55_03.asm', '1DD9', 'push di'),
    ('seg_1B55_03.asm', '1DDA', 'push 0xf'),
    ('seg_1B55_03.asm', '1DDC', 'call far 26C9:0B6D'),
    ('seg_1B55_03.asm', '1DE1', 'jmp 0x1e69'),
    ('seg_1B55_03.asm', '1DE4', 'cmp byte ptr [bp - 1], 1'),
    ('seg_1B55_03.asm', '1DE8', 'je 0x1e2f'),
    ('seg_1B55_03.asm', '1DEA', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1DED', 'xor dx, dx'),
    ('seg_1B55_03.asm', '1DEF', 'add ax, 0xffff'),
    ('seg_1B55_03.asm', '1DF2', 'adc dx, -1'),
    ('seg_1B55_03.asm', '1DF5', 'mov cx, 0x10'),
    ('seg_1B55_03.asm', '1DF8', 'xor bx, bx'),
    ('seg_1B55_03.asm', '1DFA', 'call far 26C9:0A67'),
    ('seg_1B55_03.asm', '1DFF', 'add ax, 1'),
    ('seg_1B55_03.asm', '1E02', 'adc dx, 0'),
    ('seg_1B55_03.asm', '1E05', 'mov dx, ax'),
    ('seg_1B55_03.asm', '1E07', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '1E0A', 'cwde'),
    ('seg_1B55_03.asm', '1E0B', 'imul di, ax, 0xc'),
    ('seg_1B55_03.asm', '1E0E', 'add di, dx'),
    ('seg_1B55_03.asm', '1E10', 'mov al, byte ptr [di + 0xfe0]'),
    ('seg_1B55_03.asm', '1E14', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1E16', 'mov di, ax'),
    ('seg_1B55_03.asm', '1E18', 'shl di, 4'),
    ('seg_1B55_03.asm', '1E1B', 'add di, 0x8a0c'),
    ('seg_1B55_03.asm', '1E1F', 'push ds'),
    ('seg_1B55_03.asm', '1E20', 'push di'),
    ('seg_1B55_03.asm', '1E21', 'lea di, [bp - 0x14]'),
    ('seg_1B55_03.asm', '1E24', 'push ss'),
    ('seg_1B55_03.asm', '1E25', 'push di'),
    ('seg_1B55_03.asm', '1E26', 'push 0xf'),
    ('seg_1B55_03.asm', '1E28', 'call far 26C9:0B6D'),
    ('seg_1B55_03.asm', '1E2D', 'jmp 0x1e69'),
    ('seg_1B55_03.asm', '1E2F', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1E32', 'xor dx, dx'),
    ('seg_1B55_03.asm', '1E34', 'add ax, 0xffff'),
    ('seg_1B55_03.asm', '1E37', 'adc dx, -1'),
    ('seg_1B55_03.asm', '1E3A', 'mov cx, 8'),
    ('seg_1B55_03.asm', '1E3D', 'xor bx, bx'),
    ('seg_1B55_03.asm', '1E3F', 'call far 26C9:0A67'),
    ('seg_1B55_03.asm', '1E44', 'add ax, 1'),
    ('seg_1B55_03.asm', '1E47', 'adc dx, 0'),
    ('seg_1B55_03.asm', '1E4A', 'mov di, ax'),
    ('seg_1B55_03.asm', '1E4C', 'mov al, byte ptr [di + 0xfe1]'),
    ('seg_1B55_03.asm', '1E50', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1E52', 'mov di, ax'),
    ('seg_1B55_03.asm', '1E54', 'shl di, 4'),
    ('seg_1B55_03.asm', '1E57', 'add di, 0x8a0c'),
    ('seg_1B55_03.asm', '1E5B', 'push ds'),
    ('seg_1B55_03.asm', '1E5C', 'push di'),
    ('seg_1B55_03.asm', '1E5D', 'lea di, [bp - 0x14]'),
    ('seg_1B55_03.asm', '1E60', 'push ss'),
    ('seg_1B55_03.asm', '1E61', 'push di'),
    ('seg_1B55_03.asm', '1E62', 'push 0xf'),
    ('seg_1B55_03.asm', '1E64', 'call far 26C9:0B6D'),
    ('seg_1B55_03.asm', '1E69', 'mov al, byte ptr [bp - 0x13]'),
    ('seg_1B55_03.asm', '1E6C', 'push ax'),
    ('seg_1B55_03.asm', '1E6D', 'call far 26C9:1986'),
    ('seg_1B55_03.asm', '1E72', 'mov byte ptr [bp - 0x13], al'),
    ('seg_1B55_03.asm', '1E75', 'lea di, [bp - 0x14]'),
    ('seg_1B55_03.asm', '1E78', 'push ss'),
    ('seg_1B55_03.asm', '1E79', 'push di'),
    ('seg_1B55_03.asm', '1E7A', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1E7D', 'push ax'),
    ('seg_1B55_03.asm', '1E7E', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1E81', 'push ax'),
    ('seg_1B55_03.asm', '1E82', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1E85', 'push ds'),
    ('seg_1B55_03.asm', '1E86', 'push di'),
    ('seg_1B55_03.asm', '1E87', 'call far 232A:0283'),
    ('seg_1B55_03.asm', '1E8C', 'leave'),
    ('seg_1B55_03.asm', '1E8D', 'retf 6'),
    ('seg_1B55_03.asm', '1E90', 'enter 0x100, 0'),
    ('seg_1B55_03.asm', '1E94', 'imul ax, word ptr [bp + 0xa], 0xb'),
    ('seg_1B55_03.asm', '1E98', 'les di, ptr [0xdccc]'),
    ('seg_1B55_03.asm', '1E9C', 'add di, ax'),
    ('seg_1B55_03.asm', '1E9E', 'push es'),
    ('seg_1B55_03.asm', '1E9F', 'push di'),
    ('seg_1B55_03.asm', '1EA0', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1EA3', 'push ax'),
    ('seg_1B55_03.asm', '1EA4', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1EA7', 'push ax'),
    ('seg_1B55_03.asm', '1EA8', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1EAB', 'push ds'),
    ('seg_1B55_03.asm', '1EAC', 'push di'),
    ('seg_1B55_03.asm', '1EAD', 'call far 232A:0283'),
    ('seg_1B55_03.asm', '1EB2', 'lea di, [bp - 0x100]'),
    ('seg_1B55_03.asm', '1EB6', 'push ss'),
    ('seg_1B55_03.asm', '1EB7', 'push di'),
    ('seg_1B55_03.asm', '1EB8', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1EBB', 'les di, ptr [0xdcd4]'),
    ('seg_1B55_03.asm', '1EBF', 'add di, ax'),
    ('seg_1B55_03.asm', '1EC1', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_03.asm', '1EC4', 'push ax'),
    ('seg_1B55_03.asm', '1EC5', 'call far 26C9:0C6F'),
    ('seg_1B55_03.asm', '1ECA', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_03.asm', '1ECD', 'push ax'),
    ('seg_1B55_03.asm', '1ECE', 'imul ax, word ptr [bp + 0xa], 0xb'),
    ('seg_1B55_03.asm', '1ED2', 'les di, ptr [0xdccc]'),
    ('seg_1B55_03.asm', '1ED6', 'add di, ax'),
    ('seg_1B55_03.asm', '1ED8', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_03.asm', '1EDB', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1EDD', 'inc ax'),
    ('seg_1B55_03.asm', '1EDE', 'mov dx, ax'),
    ('seg_1B55_03.asm', '1EE0', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1EE3', 'sub ax, dx'),
    ('seg_1B55_03.asm', '1EE5', 'push ax'),
    ('seg_1B55_03.asm', '1EE6', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1EE9', 'push ds'),
    ('seg_1B55_03.asm', '1EEA', 'push di'),
    ('seg_1B55_03.asm', '1EEB', 'call far 232A:0283'),
    ('seg_1B55_03.asm', '1EF0', 'leave'),
    ('seg_1B55_03.asm', '1EF1', 'retf 6'),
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
    ('seg_1B55_02.asm', '0F95', 'enter 0x11a, 0'),
    ('seg_1B55_02.asm', '0F99', 'lea di, [bp - 0x11a]'),
    ('seg_1B55_02.asm', '0F9D', 'push ss'),
    ('seg_1B55_02.asm', '0F9E', 'push di'),
    ('seg_1B55_02.asm', '0F9F', 'push word ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0FA2', 'push word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0FA5', 'call far 232A:07C9'),
    ('seg_1B55_02.asm', '0FAA', 'lea di, [bp - 0x1a]'),
    ('seg_1B55_02.asm', '0FAD', 'push ss'),
    ('seg_1B55_02.asm', '0FAE', 'push di'),
    ('seg_1B55_02.asm', '0FAF', 'push 0x14'),
    ('seg_1B55_02.asm', '0FB1', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '0FB6', 'xor ax, ax'),
    ('seg_1B55_02.asm', '0FB8', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_02.asm', '0FBB', 'mov al, byte ptr [bp - 0x1a]'),
    ('seg_1B55_02.asm', '0FBE', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0FC0', 'cmp ax, 1'),
    ('seg_1B55_02.asm', '0FC3', 'jb 0x1009'),
    ('seg_1B55_02.asm', '0FC5', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_02.asm', '0FC8', 'jmp 0xfcd'),
    ('seg_1B55_02.asm', '0FCA', 'dec word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FCD', 'inc word ptr [bp - 4]'),
    ('seg_1B55_02.asm', '0FD0', 'cmp word ptr [bp - 4], 3'),
    ('seg_1B55_02.asm', '0FD4', 'jne 0x1003'),
    ('seg_1B55_02.asm', '0FD6', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FD9', 'dec ax'),
    ('seg_1B55_02.asm', '0FDA', 'or ax, ax'),
    ('seg_1B55_02.asm', '0FDC', 'je 0x1003'),
    ('seg_1B55_02.asm', '0FDE', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FE1', 'dec ax'),
    ('seg_1B55_02.asm', '0FE2', 'mov di, ax'),
    ('seg_1B55_02.asm', '0FE4', 'cmp byte ptr [bp + di - 0x1a], 0x2d'),
    ('seg_1B55_02.asm', '0FE8', 'je 0x1003'),
    ('seg_1B55_02.asm', '0FEA', 'mov di, 0xf93'),
    ('seg_1B55_02.asm', '0FED', 'push cs'),
    ('seg_1B55_02.asm', '0FEE', 'push di'),
    ('seg_1B55_02.asm', '0FEF', 'lea di, [bp - 0x1a]'),
    ('seg_1B55_02.asm', '0FF2', 'push ss'),
    ('seg_1B55_02.asm', '0FF3', 'push di'),
    ('seg_1B55_02.asm', '0FF4', 'push 0x14'),
    ('seg_1B55_02.asm', '0FF6', 'push word ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0FF9', 'call far 26C9:0C9C'),
    ('seg_1B55_02.asm', '0FFE', 'xor ax, ax'),
    ('seg_1B55_02.asm', '1000', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_02.asm', '1003', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_02.asm', '1007', 'jne 0xfca'),
    ('seg_1B55_02.asm', '1009', 'lea di, [bp - 0x1a]'),
    ('seg_1B55_02.asm', '100C', 'push ss'),
    ('seg_1B55_02.asm', '100D', 'push di'),
    ('seg_1B55_02.asm', '100E', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '1011', 'push es'),
    ('seg_1B55_02.asm', '1012', 'push di'),
    ('seg_1B55_02.asm', '1013', 'push 0x14'),
    ('seg_1B55_02.asm', '1015', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '101A', 'leave'),
    ('seg_1B55_02.asm', '101B', 'retf 4'),
    ('seg_1B55_02.asm', '101E', 'enter 0x11a, 0'),
    ('seg_1B55_02.asm', '1022', 'mov al, byte ptr [0xdd64]'),
    ('seg_1B55_02.asm', '1025', 'mov byte ptr [0xf20], al'),
    ('seg_1B55_02.asm', '1028', 'lea di, [bp - 0x11a]'),
    ('seg_1B55_02.asm', '102C', 'push ss'),
    ('seg_1B55_02.asm', '102D', 'push di'),
    ('seg_1B55_02.asm', '102E', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_02.asm', '1031', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '1034', 'push cs'),
    ('seg_1B55_02.asm', '1035', 'call 0xf95'),
    ('seg_1B55_02.asm', '1038', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '103B', 'push ss'),
    ('seg_1B55_02.asm', '103C', 'push di'),
    ('seg_1B55_02.asm', '103D', 'push 0x14'),
    ('seg_1B55_02.asm', '103F', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1044', 'mov al, byte ptr [bp - 0x16]'),
    ('seg_1B55_02.asm', '1047', 'xor ah, ah'),
    ('seg_1B55_02.asm', '1049', 'cmp ax, 1'),
    ('seg_1B55_02.asm', '104C', 'jb 0x10a9'),
    ('seg_1B55_02.asm', '104E', 'mov word ptr [bp - 0x18], ax'),
    ('seg_1B55_02.asm', '1051', 'jmp 0x1056'),
    ('seg_1B55_02.asm', '1053', 'dec word ptr [bp - 0x18]'),
    ('seg_1B55_02.asm', '1056', 'mov di, word ptr [bp - 0x18]'),
    ('seg_1B55_02.asm', '1059', 'cmp byte ptr [bp + di - 0x16], 0x2c'),
    ('seg_1B55_02.asm', '105D', 'mov al, 0'),
    ('seg_1B55_02.asm', '105F', 'jne 0x1062'),
    ('seg_1B55_02.asm', '1061', 'inc ax'),
    ('seg_1B55_02.asm', '1062', 'mov byte ptr [bp - 0x19], al'),
    ('seg_1B55_02.asm', '1065', 'mov al, byte ptr [bp - 0x19]'),
    ('seg_1B55_02.asm', '1068', 'cwde'),
    ('seg_1B55_02.asm', '1069', 'mov di, ax'),
    ('seg_1B55_02.asm', '106B', 'mov al, byte ptr [di + 0xf20]'),
    ('seg_1B55_02.asm', '106F', 'push ax'),
    ('seg_1B55_02.asm', '1070', 'lea di, [bp - 0x11a]'),
    ('seg_1B55_02.asm', '1074', 'push ss'),
    ('seg_1B55_02.asm', '1075', 'push di'),
    ('seg_1B55_02.asm', '1076', 'mov di, word ptr [bp - 0x18]'),
    ('seg_1B55_02.asm', '1079', 'mov al, byte ptr [bp + di - 0x16]'),
    ('seg_1B55_02.asm', '107C', 'push ax'),
    ('seg_1B55_02.asm', '107D', 'call far 26C9:0C6F'),
    ('seg_1B55_02.asm', '1082', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '1085', 'push ax'),
    ('seg_1B55_02.asm', '1086', 'mov al, byte ptr [bp - 0x19]'),
    ('seg_1B55_02.asm', '1089', 'xor ah, ah'),
    ('seg_1B55_02.asm', '108B', 'add ax, word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '108E', 'push ax'),
    ('seg_1B55_02.asm', '108F', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '1092', 'push ds'),
    ('seg_1B55_02.asm', '1093', 'push di'),
    ('seg_1B55_02.asm', '1094', 'call far 232A:041B'),
    ('seg_1B55_02.asm', '1099', 'cmp byte ptr [bp - 0x19], 0'),
    ('seg_1B55_02.asm', '109D', 'jne 0x10a3'),
    ('seg_1B55_02.asm', '109F', 'sub word ptr [bp + 6], 2'),
    ('seg_1B55_02.asm', '10A3', 'cmp word ptr [bp - 0x18], 1'),
    ('seg_1B55_02.asm', '10A7', 'jne 0x1053'),
    ('seg_1B55_02.asm', '10A9', 'leave'),
    ('seg_1B55_02.asm', '10AA', 'retf 8'),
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
    ('seg_26C9_02.asm', '0C6F', 'cld'),
    ('seg_26C9_02.asm', '0C70', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0C72', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0C76', 'mov al, 1'),
    ('seg_26C9_02.asm', '0C78', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C79', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0C7D', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C7E', 'retf 2'),
    ('seg_26C9_02.asm', '0C9C', 'push bp'),
    ('seg_26C9_02.asm', '0C9D', 'mov bp, sp'),
    ('seg_26C9_02.asm', '0C9F', 'sub sp, 0x200'),
    ('seg_26C9_02.asm', '0CA3', 'cmp word ptr [bp + 6], 1'),
    ('seg_26C9_02.asm', '0CA7', 'jge 0xcae'),
    ('seg_26C9_02.asm', '0CA9', 'mov word ptr [bp + 6], 1'),
    ('seg_26C9_02.asm', '0CAE', 'lea di, [bp - 0x100]'),
    ('seg_26C9_02.asm', '0CB2', 'push ss'),
    ('seg_26C9_02.asm', '0CB3', 'push di'),
    ('seg_26C9_02.asm', '0CB4', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0CB7', 'push es'),
    ('seg_26C9_02.asm', '0CB8', 'push di'),
    ('seg_26C9_02.asm', '0CB9', 'mov ax, 1'),
    ('seg_26C9_02.asm', '0CBC', 'push ax'),
    ('seg_26C9_02.asm', '0CBD', 'mov ax, word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0CC0', 'dec ax'),
    ('seg_26C9_02.asm', '0CC1', 'push ax'),
    ('seg_26C9_02.asm', '0CC2', 'push cs'),
    ('seg_26C9_02.asm', '0CC3', 'call 0xb91'),
    ('seg_26C9_02.asm', '0CC6', 'les di, ptr [bp + 0xe]'),
    ('seg_26C9_02.asm', '0CC9', 'push es'),
    ('seg_26C9_02.asm', '0CCA', 'push di'),
    ('seg_26C9_02.asm', '0CCB', 'push cs'),
    ('seg_26C9_02.asm', '0CCC', 'call 0xbd2'),
    ('seg_26C9_02.asm', '0CCF', 'lea di, [bp - 0x200]'),
    ('seg_26C9_02.asm', '0CD3', 'push ss'),
    ('seg_26C9_02.asm', '0CD4', 'push di'),
    ('seg_26C9_02.asm', '0CD5', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0CD8', 'push es'),
    ('seg_26C9_02.asm', '0CD9', 'push di'),
    ('seg_26C9_02.asm', '0CDA', 'push word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0CDD', 'mov ax, 0xff'),
    ('seg_26C9_02.asm', '0CE0', 'push ax'),
    ('seg_26C9_02.asm', '0CE1', 'push cs'),
    ('seg_26C9_02.asm', '0CE2', 'call 0xb91'),
    ('seg_26C9_02.asm', '0CE5', 'push cs'),
    ('seg_26C9_02.asm', '0CE6', 'call 0xbd2'),
    ('seg_26C9_02.asm', '0CE9', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0CEC', 'push es'),
    ('seg_26C9_02.asm', '0CED', 'push di'),
    ('seg_26C9_02.asm', '0CEE', 'push word ptr [bp + 8]'),
    ('seg_26C9_02.asm', '0CF1', 'push cs'),
    ('seg_26C9_02.asm', '0CF2', 'call 0xb6d'),
    ('seg_26C9_02.asm', '0CF5', 'mov sp, bp'),
    ('seg_26C9_02.asm', '0CF7', 'pop bp'),
    ('seg_26C9_02.asm', '0CF8', 'retf 0xc'),
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_01EF_05.asm', '311D', 'enter 0x206, 0'),
    ('seg_01EF_05.asm', '3121', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_05.asm', '3125', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_05.asm', '3128', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_05.asm', '312B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '312F', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3131', 'mov di, ax'),
    ('seg_01EF_05.asm', '3133', 'mov dl, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '3137', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '313A', 'shl ax, 2'),
    ('seg_01EF_05.asm', '313D', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3141', 'add di, ax'),
    ('seg_01EF_05.asm', '3143', 'mov al, byte ptr es:[di + 1]'),
    ('seg_01EF_05.asm', '3147', 'cmp al, dl'),
    ('seg_01EF_05.asm', '3149', 'je 0x3195'),
    ('seg_01EF_05.asm', '314B', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '314E', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3151', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3155', 'add di, ax'),
    ('seg_01EF_05.asm', '3157', 'cmp byte ptr es:[di], 0'),
    ('seg_01EF_05.asm', '315B', 'je 0x3191'),
    ('seg_01EF_05.asm', '315D', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '3160', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '3164', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3166', 'mov di, ax'),
    ('seg_01EF_05.asm', '3168', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '316C', 'xor ah, ah'),
    ('seg_01EF_05.asm', '316E', 'push ax'),
    ('seg_01EF_05.asm', '316F', 'call far 1B55:265B'),
    ('seg_01EF_05.asm', '3174', 'push ax'),
    ('seg_01EF_05.asm', '3175', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3178', 'shl ax, 2'),
    ('seg_01EF_05.asm', '317B', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '317F', 'add di, ax'),
    ('seg_01EF_05.asm', '3181', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_05.asm', '3184', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3186', 'push ax'),
    ('seg_01EF_05.asm', '3187', 'call far 1B55:265B'),
    ('seg_01EF_05.asm', '318C', 'pop dx'),
    ('seg_01EF_05.asm', '318D', 'cmp ax, dx'),
    ('seg_01EF_05.asm', '318F', 'jg 0x3195'),
    ('seg_01EF_05.asm', '3191', 'mov al, 0'),
    ('seg_01EF_05.asm', '3193', 'jmp 0x3197'),
    ('seg_01EF_05.asm', '3195', 'mov al, 1'),
    ('seg_01EF_05.asm', '3197', 'push ax'),
    ('seg_01EF_05.asm', '3198', 'lea di, [bp - 0x106]'),
    ('seg_01EF_05.asm', '319C', 'push ss'),
    ('seg_01EF_05.asm', '319D', 'push di'),
    ('seg_01EF_05.asm', '319E', 'imul ax, word ptr [bp + 6], 0xb'),
    ('seg_01EF_05.asm', '31A2', 'les di, ptr [0xdccc]'),
    ('seg_01EF_05.asm', '31A6', 'add di, ax'),
    ('seg_01EF_05.asm', '31A8', 'push es'),
    ('seg_01EF_05.asm', '31A9', 'push di'),
    ('seg_01EF_05.asm', '31AA', 'call far 26C9:0B53'),
    ('seg_01EF_05.asm', '31AF', 'mov di, 0x30e1'),
    ('seg_01EF_05.asm', '31B2', 'push cs'),
    ('seg_01EF_05.asm', '31B3', 'push di'),
    ('seg_01EF_05.asm', '31B4', 'call far 26C9:0BD2'),
    ('seg_01EF_05.asm', '31B9', 'call far 232A:0098'),
    ('seg_01EF_05.asm', '31BE', 'or al, al'),
    ('seg_01EF_05.asm', '31C0', 'jne 0x31ec'),
    ('seg_01EF_05.asm', '31C2', 'lea di, [bp - 0x206]'),
    ('seg_01EF_05.asm', '31C6', 'push ss'),
    ('seg_01EF_05.asm', '31C7', 'push di'),
    ('seg_01EF_05.asm', '31C8', 'imul ax, word ptr [bp + 6], 0xb'),
    ('seg_01EF_05.asm', '31CC', 'les di, ptr [0xdccc]'),
    ('seg_01EF_05.asm', '31D0', 'add di, ax'),
    ('seg_01EF_05.asm', '31D2', 'push es'),
    ('seg_01EF_05.asm', '31D3', 'push di'),
    ('seg_01EF_05.asm', '31D4', 'call far 26C9:0B53'),
    ('seg_01EF_05.asm', '31D9', 'mov di, 0x3103'),
    ('seg_01EF_05.asm', '31DC', 'push cs'),
    ('seg_01EF_05.asm', '31DD', 'push di'),
    ('seg_01EF_05.asm', '31DE', 'call far 26C9:0BD2'),
    ('seg_01EF_05.asm', '31E3', 'call far 232A:06E5'),
    ('seg_01EF_05.asm', '31E8', 'or al, al'),
    ('seg_01EF_05.asm', '31EA', 'jne 0x31ef'),
    ('seg_01EF_05.asm', '31EC', 'jmp 0x32d4'),
    ('seg_01EF_05.asm', '31EF', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '31F2', 'call 0x2d98'),
    ('seg_01EF_05.asm', '31F5', 'mov cx, ax'),
    ('seg_01EF_05.asm', '31F7', 'mov bx, dx'),
    ('seg_01EF_05.asm', '31F9', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '31FC', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '3200', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3202', 'imul ax, ax, 0x5e'),
    ('seg_01EF_05.asm', '3205', 'les di, ptr [0xdcc4]'),
    ('seg_01EF_05.asm', '3209', 'add di, ax'),
    ('seg_01EF_05.asm', '320B', 'add word ptr es:[di - 0x24], cx'),
    ('seg_01EF_05.asm', '320F', 'adc word ptr es:[di - 0x22], bx'),
    ('seg_01EF_05.asm', '3213', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3216', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3219', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '321D', 'add di, ax'),
    ('seg_01EF_05.asm', '321F', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_05.asm', '3222', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3224', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_05.asm', '3227', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '322A', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '322E', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3230', 'mov di, ax'),
    ('seg_01EF_05.asm', '3232', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '3236', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3238', 'imul ax, ax, 0x3e'),
    ('seg_01EF_05.asm', '323B', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_05.asm', '323F', 'add di, ax'),
    ('seg_01EF_05.asm', '3241', 'add di, 0xffc2'),
    ('seg_01EF_05.asm', '3245', 'mov word ptr [bp - 0xa], di'),
    ('seg_01EF_05.asm', '3248', 'mov word ptr [bp - 8], es'),
    ('seg_01EF_05.asm', '324B', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '324E', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3251', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3255', 'add di, ax'),
    ('seg_01EF_05.asm', '3257', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_05.asm', '325B', 'cwde'),
    ('seg_01EF_05.asm', '325C', 'shl ax, 1'),
    ('seg_01EF_05.asm', '325E', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '3261', 'add di, ax'),
    ('seg_01EF_05.asm', '3263', 'cmp word ptr es:[di + 0x28], 0'),
    ('seg_01EF_05.asm', '3268', 'je 0x329b'),
    ('seg_01EF_05.asm', '326A', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '326D', 'shl ax, 2'),
    ('seg_01EF_05.asm', '3270', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '3274', 'add di, ax'),
    ('seg_01EF_05.asm', '3276', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_05.asm', '327A', 'cwde'),
    ('seg_01EF_05.asm', '327B', 'shl ax, 1'),
    ('seg_01EF_05.asm', '327D', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_05.asm', '3280', 'add di, ax'),
    ('seg_01EF_05.asm', '3282', 'push word ptr es:[di + 0x28]'),
    ('seg_01EF_05.asm', '3286', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '3289', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '328D', 'xor ah, ah'),
    ('seg_01EF_05.asm', '328F', 'mov di, ax'),
    ('seg_01EF_05.asm', '3291', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '3295', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3297', 'push ax'),
    ('seg_01EF_05.asm', '3298', 'call 0x2dda'),
    ('seg_01EF_05.asm', '329B', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '329E', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '32A1', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '32A5', 'xor ah, ah'),
    ('seg_01EF_05.asm', '32A7', 'mov di, ax'),
    ('seg_01EF_05.asm', '32A9', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '32AD', 'xor ah, ah'),
    ('seg_01EF_05.asm', '32AF', 'push ax'),
    ('seg_01EF_05.asm', '32B0', 'call 0x2e1c'),
    ('seg_01EF_05.asm', '32B3', 'cmp word ptr [bp - 2], 0'),
    ('seg_01EF_05.asm', '32B7', 'je 0x32d4'),
    ('seg_01EF_05.asm', '32B9', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '32BC', 'shl ax, 2'),
    ('seg_01EF_05.asm', '32BF', 'les di, ptr [0xdcc8]'),
    ('seg_01EF_05.asm', '32C3', 'add di, ax'),
    ('seg_01EF_05.asm', '32C5', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_05.asm', '32C9', 'push ax'),
    ('seg_01EF_05.asm', '32CA', 'call 0x2e68'),
    ('seg_01EF_05.asm', '32CD', 'push ax'),
    ('seg_01EF_05.asm', '32CE', 'push word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '32D1', 'call 0x2e1c'),
    ('seg_01EF_05.asm', '32D4', 'leave'),
    ('seg_01EF_05.asm', '32D5', 'ret 4'),
    ('seg_01EF_05.asm', '32DE', 'enter 0x104, 0'),
    ('seg_01EF_05.asm', '32E2', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_05.asm', '32E6', 'mov word ptr [bp - 4], di'),
    ('seg_01EF_05.asm', '32E9', 'mov word ptr [bp - 2], es'),
    ('seg_01EF_05.asm', '32EC', 'lea di, [bp - 0x104]'),
    ('seg_01EF_05.asm', '32F0', 'push ss'),
    ('seg_01EF_05.asm', '32F1', 'push di'),
    ('seg_01EF_05.asm', '32F2', 'mov di, 0x32d8'),
    ('seg_01EF_05.asm', '32F5', 'push cs'),
    ('seg_01EF_05.asm', '32F6', 'push di'),
    ('seg_01EF_05.asm', '32F7', 'call far 26C9:0B53'),
    ('seg_01EF_05.asm', '32FC', 'imul ax, word ptr [bp + 6], 0xb'),
    ('seg_01EF_05.asm', '3300', 'les di, ptr [0xdccc]'),
    ('seg_01EF_05.asm', '3304', 'add di, ax'),
    ('seg_01EF_05.asm', '3306', 'push es'),
    ('seg_01EF_05.asm', '3307', 'push di'),
    ('seg_01EF_05.asm', '3308', 'call far 26C9:0BD2'),
    ('seg_01EF_05.asm', '330D', 'call far 232A:06E5'),
    ('seg_01EF_05.asm', '3312', 'or al, al'),
    ('seg_01EF_05.asm', '3314', 'je 0x332e'),
    ('seg_01EF_05.asm', '3316', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3319', 'les di, ptr [bp - 4]'),
    ('seg_01EF_05.asm', '331C', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_05.asm', '3320', 'xor ah, ah'),
    ('seg_01EF_05.asm', '3322', 'mov di, ax'),
    ('seg_01EF_05.asm', '3324', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '3328', 'xor ah, ah'),
    ('seg_01EF_05.asm', '332A', 'push ax'),
    ('seg_01EF_05.asm', '332B', 'call 0x2dda'),
    ('seg_01EF_05.asm', '332E', 'leave'),
    ('seg_01EF_05.asm', '332F', 'ret 4'),
    ('seg_232A_01.asm', '0098', 'enter 0x52, 0'),
    ('seg_232A_01.asm', '009C', 'mov bx, ss'),
    ('seg_232A_01.asm', '009E', 'mov es, bx'),
    ('seg_232A_01.asm', '00A0', 'mov bx, ds'),
    ('seg_232A_01.asm', '00A2', 'cld'),
    ('seg_232A_01.asm', '00A3', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00A6', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00A9', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '00AA', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '00AC', 'jb 0xb0'),
    ('seg_232A_01.asm', '00AE', 'mov al, 0x50'),
    ('seg_232A_01.asm', '00B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '00B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '00B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '00B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '00B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00BB', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '00BE', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_232A_01.asm', '00C2', 'je 0xce'),
    ('seg_232A_01.asm', '00C4', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00C7', 'push ss'),
    ('seg_232A_01.asm', '00C8', 'push di'),
    ('seg_232A_01.asm', '00C9', 'call far 24BC:0702'),
    ('seg_232A_01.asm', '00CE', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '00D1', 'leave'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
    ('seg_232A_01.asm', '06E5', 'enter 0x152, 0'),
    ('seg_232A_01.asm', '06E9', 'mov bx, ss'),
    ('seg_232A_01.asm', '06EB', 'mov es, bx'),
    ('seg_232A_01.asm', '06ED', 'mov bx, ds'),
    ('seg_232A_01.asm', '06EF', 'cld'),
    ('seg_232A_01.asm', '06F0', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '06F3', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '06F6', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '06F7', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '06F9', 'jb 0x6fd'),
    ('seg_232A_01.asm', '06FB', 'mov al, 0x50'),
    ('seg_232A_01.asm', '06FD', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '06FE', 'xchg cx, ax'),
    ('seg_232A_01.asm', '06FF', 'xor ch, ch'),
    ('seg_232A_01.asm', '0701', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0703', 'mov ds, bx'),
    ('seg_232A_01.asm', '0705', 'call far 24BC:0568'),
    ('seg_232A_01.asm', '070A', 'lea di, [bp - 0x152]'),
    ('seg_232A_01.asm', '070E', 'push ss'),
    ('seg_232A_01.asm', '070F', 'push di'),
    ('seg_232A_01.asm', '0710', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0713', 'push ss'),
    ('seg_232A_01.asm', '0714', 'push di'),
    ('seg_232A_01.asm', '0715', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '071A', 'mov di, 0x6dd'),
    ('seg_232A_01.asm', '071D', 'push cs'),
    ('seg_232A_01.asm', '071E', 'push di'),
    ('seg_232A_01.asm', '071F', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '0724', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0727', 'push ss'),
    ('seg_232A_01.asm', '0728', 'push di'),
    ('seg_232A_01.asm', '0729', 'push 0x50'),
    ('seg_232A_01.asm', '072B', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '0730', 'push 0x19'),
    ('seg_232A_01.asm', '0732', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0735', 'push ss'),
    ('seg_232A_01.asm', '0736', 'push di'),
    ('seg_232A_01.asm', '0737', 'mov di, 0xdd58'),
    ('seg_232A_01.asm', '073A', 'push ds'),
    ('seg_232A_01.asm', '073B', 'push di'),
    ('seg_232A_01.asm', '073C', 'push cs'),
    ('seg_232A_01.asm', '073D', 'call 0x555'),
    ('seg_232A_01.asm', '0740', 'mov di, 0xa2ca'),
    ('seg_232A_01.asm', '0743', 'push ds'),
    ('seg_232A_01.asm', '0744', 'push di'),
    ('seg_232A_01.asm', '0745', 'push cs'),
    ('seg_232A_01.asm', '0746', 'call 0x795'),
    ('seg_232A_01.asm', '0749', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_01.asm', '074C', 'push ax'),
    ('seg_232A_01.asm', '074D', 'call far 26C9:1986'),
    ('seg_232A_01.asm', '0752', 'cmp al, 0x59'),
    ('seg_232A_01.asm', '0754', 'mov al, 0'),
    ('seg_232A_01.asm', '0756', 'jne 0x759'),
    ('seg_232A_01.asm', '0758', 'inc ax'),
    ('seg_232A_01.asm', '0759', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '075C', 'call far 24BC:0598'),
    ('seg_232A_01.asm', '0761', 'mov byte ptr [0xde88], 0'),
    ('seg_232A_01.asm', '0766', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '0769', 'leave'),
    ('seg_232A_01.asm', '076A', 'retf 4'),
    ('seg_24BC_01.asm', '0702', 'enter 0x152, 0'),
    ('seg_24BC_01.asm', '0706', 'mov bx, ss'),
    ('seg_24BC_01.asm', '0708', 'mov es, bx'),
    ('seg_24BC_01.asm', '070A', 'mov bx, ds'),
    ('seg_24BC_01.asm', '070C', 'cld'),
    ('seg_24BC_01.asm', '070D', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0710', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0713', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0714', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '0716', 'jb 0x71a'),
    ('seg_24BC_01.asm', '0718', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '071A', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '071B', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '071C', 'xor ch, ch'),
    ('seg_24BC_01.asm', '071E', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '0720', 'mov ds, bx'),
    ('seg_24BC_01.asm', '0722', 'push cs'),
    ('seg_24BC_01.asm', '0723', 'call 0x568'),
    ('seg_24BC_01.asm', '0726', 'cmp byte ptr [bp - 0x52], 0'),
    ('seg_24BC_01.asm', '072A', 'je 0x752'),
    ('seg_24BC_01.asm', '072C', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0730', 'push ss'),
    ('seg_24BC_01.asm', '0731', 'push di'),
    ('seg_24BC_01.asm', '0732', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0735', 'push ss'),
    ('seg_24BC_01.asm', '0736', 'push di'),
    ('seg_24BC_01.asm', '0737', 'call far 26C9:0B53'),
    ('seg_24BC_01.asm', '073C', 'mov di, 0x6f2'),
    ('seg_24BC_01.asm', '073F', 'push cs'),
    ('seg_24BC_01.asm', '0740', 'push di'),
    ('seg_24BC_01.asm', '0741', 'call far 26C9:0BD2'),
    ('seg_24BC_01.asm', '0746', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0749', 'push ss'),
    ('seg_24BC_01.asm', '074A', 'push di'),
    ('seg_24BC_01.asm', '074B', 'push 0x50'),
    ('seg_24BC_01.asm', '074D', 'call far 26C9:0B6D'),
    ('seg_24BC_01.asm', '0752', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0756', 'push ss'),
    ('seg_24BC_01.asm', '0757', 'push di'),
    ('seg_24BC_01.asm', '0758', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '075B', 'push ss'),
    ('seg_24BC_01.asm', '075C', 'push di'),
    ('seg_24BC_01.asm', '075D', 'call far 26C9:0B53'),
    ('seg_24BC_01.asm', '0762', 'mov di, 0x6f6'),
    ('seg_24BC_01.asm', '0765', 'push cs'),
    ('seg_24BC_01.asm', '0766', 'push di'),
    ('seg_24BC_01.asm', '0767', 'call far 26C9:0BD2'),
    ('seg_24BC_01.asm', '076C', 'push cs'),
    ('seg_24BC_01.asm', '076D', 'call 0x637'),
    ('seg_24BC_01.asm', '0770', 'push cs'),
    ('seg_24BC_01.asm', '0771', 'call 0xc17'),
    ('seg_24BC_01.asm', '0774', 'push cs'),
    ('seg_24BC_01.asm', '0775', 'call 0x598'),
    ('seg_24BC_01.asm', '0778', 'leave'),
    ('seg_24BC_01.asm', '0779', 'retf 4'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


PSTRS = [   # (file, address, the text): the strings of the code segments the screens show
    ('seg_01EF_04.asm', '2FE3', 'Unemployed'),
    ('seg_01EF_04.asm', '2FEE', 'None'),
    ('seg_01EF_05.asm', '30E1', ' is not interested in joining you'),
    ('seg_01EF_05.asm', '3103', ' agrees to join you. Okay'),
    ('seg_01EF_05.asm', '32D8', 'Sack '),
    ('seg_01EF_05.asm', '3372', 'SACK'),
    ('seg_232A_01.asm', '06DD', '? (Y/N)'),
    ('seg_24BC_01.asm', '06F2', ' : '),
    ('seg_24BC_01.asm', '06F6', 'hit any key'),
]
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


# ---------------------------------------------------------------- the model: the stored screen, the list, the panel, the footer

ROWS, COLS = 25, 80
ROLES = (1, 2, 3)               # 3332, 3352: the role of DS:027F cycles 1 -> 2 -> 3 -> 1
LIST_FIRST, LIST_ROWS = 4, 20   # 3377: the entries DS:027C ... + 0x13 on the rows 4 ...
BONUS_FACTOR = 0x3A             # 2D98: the bonus is 58 times the cost
LEVEL_CAP = 0xB0                # 1D7E: the level is capped before the rating's index
COUNTRIES = 129                 # the countries DS:9A2C + 16 k, k = 0 ... 128
PANEL = (60, 76)                # the cells of the values: the columns of the frame DS:6CC2 between the borders at 59 and 77
PANEL_END = 75                  # 2FF3: the column every value ends on (the numbers start from 76)
ROW = {'name': 5, 'country': 7, 'rating': 9, 'team': 11, 'previous': 13, 'cost': 15, 'bonus': 17}      # 2FF3
GLYPHS = T220.GLYPHS
template = T220.template


class Canvas(T220.Canvas):
    pass


def role_name(role):
    """The pstr DS:0279 + 13 role (3332, 3352, 34E5 ...): with its spaces."""
    return T215.pstr(0x279 + 13 * role)


def next_role(role):
    """3332: the role after, 1 after the last."""
    return role + 1 if role < 3 else 1


def previous_role(role):
    """3352: the role before, 3 before the first."""
    return role - 1 if role > 1 else 3


def base(role):
    """06E8:01DF: the byte DS:02DC + role."""
    return DS[0x2DC + role]


def cost_of(role, level):
    """06E8:01DF: the level (the byte 2 of the staff entry) times the base of its role (the byte 3)."""
    return level * base(role)


def bonus_of(cost, employed):
    """01EF:2D98: 0 when the byte 0 of the staff entry (the team) is 0, else 58 times the cost."""
    return cost * BONUS_FACTOR if employed else 0


def rating_word(role, level):
    """1B55:1D7E: the kind is the role (24BC:04C0 is a maximum, with 1); the level is capped at 0xB0; the role 1 reads DS:0FE1 + (level - 1) / 8 + 1, the others DS:0FE0 + 12 role + (level - 1) / 16 + 1; the index chooses the word DS:8A0C + 16 index,
    its first letter upper-cased (26C9:1986)."""
    level = min(level, LEVEL_CAP)
    if role == 1:
        index = DS[0xFE1 + (level - 1) // 8 + 1]
    else:
        index = DS[0xFE0 + 12 * role + (level - 1) // 16 + 1]
    word = T215.pstr(0x8A0C + 16 * index)
    return word[:1].upper() + word[1:]


def country(k):
    """The pstr DS:9A2C + 16 k."""
    return T215.pstr(0x9A2C + 16 * k)


def group(digits):
    """1B55:0F95: the decimal string with a comma before every third digit from the right, except before the first and after a minus sign."""
    s, count = list(digits), 0
    for i in range(len(s), 0, -1):
        count += 1
        if count == 3 and i - 1 != 0 and s[i - 2] != '-':
            s.insert(i - 1, ',')
            count = 0
    return ''.join(s)


def draw_number(cv, row, n):
    """1B55:101E: the digits from the right, two cells a digit from the column 76; a comma goes in the cell to the right of the next digit's column, which is not moved."""
    col = 76
    for ch in group(str(n))[::-1]:
        comma = ch == ','
        cv.left(row, col + comma, ch)
        if not comma:
            col -= 2


def split_name(name):
    """A name of the list or of the panel: the initial, a space, the surname (1E90, 3377)."""
    return name[0], name[2:]


BARS = {        # the message on the row 25 of the hire and the sack (311D, 32DE): what it says of the surname, and whether the bar is padded with the cells 0xFE
    'refused': (lambda s: s + ' is not interested in joining you' + ' : ' + 'hit any key', False),       # 311D: 30E1, then 0098 -> 24BC:0702 (06F2, 06F6)
    'agrees': (lambda s: s + ' agrees to join you. Okay' + '? (Y/N)', True),                              # 311D: 3103, then 232A:06E5 (06DD)
    'sack': (lambda s: 'Sack ' + s + '? (Y/N)', True),                                                    # 32DE: 32D8, then 232A:06E5
}
FILL = '\u25a0'


def bar_row(kind, surname):
    """The row 25 of a message: the text centred in the 80 cells (the left share the smaller), a padded bar (232A:06E5) with a space on either side of the text and the cell 0xFE (the character `■`) around it; the other bar is bare."""
    make, padded = BARS[kind]
    core = ' ' + make(surname) + ' ' if padded else make(surname)
    left = (COLS - len(core)) // 2
    pad = FILL if padded else ' '
    return pad * left + core + pad * (COLS - left - len(core))


def draw(role, names, team, previous, country_name, cost, own, selected, message=None):
    """01EF:3377 (the list, the footer), 2FF3 (the panel), 34E5 ... (the roles) and 3524 (the prompt row, or the message of the hire or the sack): the screen the routines draw, as 25 lines."""
    cv = Canvas(template(0x6CC2))
    cv.left(2, 61, role_name(role))
    for k, name in enumerate(names):
        if name:
            initial, surname = split_name(name)
            cv.left(LIST_FIRST + k, 11, initial)
            cv.left(LIST_FIRST + k, 13, surname)
    initial, surname = split_name(names[selected])
    cv.right(ROW['name'], PANEL_END, surname)
    cv.right(ROW['name'], PANEL_END - len(surname) - 1, initial)
    cv.right(ROW['country'], PANEL_END, country_name)
    cv.right(ROW['rating'], PANEL_END, rating_word(role, cost // base(role)))
    for key, team_name, none in (('team', team, 'Unemployed'), ('previous', previous, 'None')):
        if team_name is None:
            cv.right(ROW[key], PANEL_END, none)
        else:
            cv.right(ROW[key], PANEL_END, T215.pstr(0xF10))
            cv.right(ROW[key], PANEL_END, team_name)
    draw_number(cv, ROW['cost'], cost)
    draw_number(cv, ROW['bonus'], bonus_of(cost, team is not None))
    cv.left(21, 43, role_name(next_role(role)))
    cv.left(22, 43, role_name(previous_role(role)))
    if own:
        cv.left(23, 44, 'SACK')
    cv.left(23, 49, surname)
    cv.left(25, 1, bar_row(message, surname) if message else template(0x6322)[24])
    return cv.lines()


# ---------------------------------------------------------------- the screens

def corpus_screens():
    """The distinct committed screens of the staff browser: (the text, the highlighted cells, a record file), by text and cells."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'Currently viewing' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) == ROWS and lines[1].strip().startswith('Currently viewing :'):
            seen.setdefault((d['text'], json.dumps(d.get('highlighted'))), f.relative_to(ROOT).as_posix())
    return sorted((text, json.loads(hl), f) for (text, hl), f in seen.items())


def cells(lines, row, first, last):
    """The text of the cells first ... last (1-based) of the row, without the blanks at the ends."""
    return lines[row - 1][first - 1:last].strip()


def read_number(lines, row):
    """The digits of a box row, read as 101E writes them: from the column 76 leftwards, two cells a digit; the comma in the cell to the right of the next digit.
    Returns (the number, the text the cells hold) or None when the row has no digit at the column 76."""
    text, col = '', 76
    while lines[row - 1][col - 1].isdigit():
        text = lines[row - 1][col - 1] + text
        col -= 2
        if len(text.replace(',', '')) % 3 == 0 and lines[row - 1][col] == ',':
            text = ',' + text
    return (int(text.replace(',', '')), text) if text else None


def team_of(text, none):
    """A team cell: the name after the dashes of the dashed field (0F3B), or None for the word 2FF3 draws for no team."""
    return None if text == none else text.lstrip('-')


def explain(text, highlighted):
    """Read the screen into what it shows, then draw it back: the list of what disagrees (empty when the screen is exactly what the routines draw)."""
    lines = [l.ljust(COLS) for l in text.split('\n')]
    errs = []
    title = cells(lines, 2, 61, COLS)
    roles = [r for r in ROLES if role_name(r).strip() == title]
    if not roles:
        return [f'role {title!r}']
    role = roles[0]
    names = [cells(lines, LIST_FIRST + k, 11, 23) for k in range(LIST_ROWS)]
    for name in names:
        if name and (len(name) < 3 or name[1] != ' ' or name[2] == ' '):
            errs.append(f'list entry {name!r}')
    if errs:
        return errs
    values = {key: cells(lines, ROW[key], PANEL[0], PANEL[1]) for key in ('name', 'country', 'rating', 'team', 'previous')}
    cost, bonus = read_number(lines, ROW['cost']), read_number(lines, ROW['bonus'])
    if cost is None or bonus is None:
        return ['a number is missing']
    if not highlighted or len(highlighted) != 2 or highlighted[0] != [1, title] or not 0 <= highlighted[1][0] + 1 - LIST_FIRST < LIST_ROWS:
        return [f'highlighted {highlighted!r}']
    row = highlighted[1][0] + 1
    selected = row - LIST_FIRST
    shown = cells(lines, row, 11, 76) if row in (ROW['cost'], ROW['bonus']) else names[selected]       # the cells of the digit rows share the row's highlight: the record's text runs from the name to the last digit
    if highlighted[1][1] != shown or names[selected] != values['name']:
        return [f'the highlighted entry {highlighted[1][1]!r} is not the panel name {values["name"]!r}']
    if cost[0] % base(role):
        errs.append(f'cost {cost[0]} is not a multiple of {base(role)}')
    if cost[0] // base(role) < 1:
        errs.append('level 0')
    if values['country'] not in [country(k) for k in range(COUNTRIES)]:
        errs.append(f'country {values["country"]!r}')
    team, previous = team_of(values['team'], 'Unemployed'), team_of(values['previous'], 'None')
    for key, name in (('team', team), ('previous', previous)):
        if name is not None and name != name.lstrip():
            errs.append(f'{key} {name!r}')       # a name that starts with a blank is a broken dashed field
    own = lines[22][43:47] == 'SACK'
    if own and team is None:
        errs.append('SACK of an unemployed one')
    if errs:
        return errs
    surname = split_name(values['name'])[1]
    kinds = [k for k in BARS if lines[24].rstrip() == bar_row(k, surname).rstrip()]
    drawn = draw(role, names, team, previous, values['country'], cost[0], own, selected, kinds[0] if kinds else None)
    for r, (a, b) in enumerate(zip(drawn, [l.rstrip() for l in lines]), 1):
        if a != b:
            errs.append(f'row {r}: drawn {a!r}, screen {b!r}')
    return errs


def message_of(lines):
    """The kind of message the row 25 holds, or `none` for the prompt row."""
    surname = split_name(cells(lines, ROW['name'], *PANEL))[1]
    return next((k for k in BARS if lines[24].rstrip() == bar_row(k, surname).rstrip()), 'none')


def invariants(screens):
    bad, counts = [], collections.Counter()
    words = set()
    for text, highlighted, f in screens:
        errs = explain(text, highlighted)
        if errs:
            bad.append((f, errs[0]))
            continue
        lines = [l.ljust(COLS) for l in text.split('\n')]
        role = [r for r in ROLES if role_name(r).strip() == cells(lines, 2, 61, COLS)][0]
        counts[f'role {role}'] += 1
        counts['employed' if cells(lines, ROW['team'], *PANEL) != 'Unemployed' else 'unemployed'] += 1
        counts[f'message {message_of(lines)}'] += 1
        counts['own staff (SACK)' if lines[22][43:47] == 'SACK' else 'for hire'] += 1
        counts['previous team'] += cells(lines, ROW['previous'], *PANEL) != 'None'
        counts['bonus commas'] += ',' in read_number(lines, ROW['bonus'])[1]
        words.add(cells(lines, ROW['rating'], *PANEL))
    counts['screens'] = len(screens)
    counts['rating words'] = len(words)
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + pstr_errors() + table_errors()
    if errs:
        raise SystemExit('T221 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T221 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T221 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T221 screens ok: {len(screens)} distinct committed screens, every one drawn exactly by the routines; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T221 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T221', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
