#!/usr/bin/env python3
"""T220: the league table and the European Cup group tables (01EF:4743, 467A, 44D1, 47EE, 487C): the stored screens, the rows and the ten columns, against the committed screens (F217).

    python3 runs/T220/check.py --check       the listing, the tables (committed); the committed table screens: each is exactly the screen the routines draw from the rows it shows, and the rows obey the columns' arithmetic and the order
    python3 runs/T220/check.py --record      write table-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F217 cites are present; the stored screens DS:7766 (the league table), DS:5666 (the group tables), DS:4EDA and DS:6C6C (the prompt rows) and the table DS:02BC are the bytes F217 reads.
2. The screens (committed step records, 80 x 25 text): each distinct screen of the league table (the header `P HW HD HL AW AD AL F A PTS` in row 3) and of the group tables (`EUROPEAN CUP GROUP STAGE`) is parsed into the title, the rows (a name and ten numbers) and the prompt row.
3. The rule: the screen is the decoded stored screen, the title at (2, 7), each row's name in a 15-cell dashed field at the column 7 and its ten numbers right-aligned to the columns 26 ... 74 (the 12-byte record's bytes in the order P, HW, HD, HL, AW, AD, AL, F, A, PTS of F217), the prompt row; the rows obey P = HW + HD + HL + AW + AD + AL,
   PTS = 2 (HW + AW) + HD + AD, the order of F41, and, where the rows are a whole league or group, the totals of home and away columns cross-check.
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


T219 = _load(219)
T216 = T219.T216
T215 = T219.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'table-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x7766, 1072): '8353e7d1b19aa6ff06b63bbd6b58e4a439de47a4e14b91f5e1bae34c75bf8619',     # the stored screen of the league table
    (0x5666, 831): '3d22898f605ed4283892e6d9cf46ff22caeb2c36cfa8482f8c338026b047cc9d',      # the stored screen of the group tables
    (0x6C6C, 86): 'ecef4409165a706a1b4ef9683843b1a9f45120b23a49733fae108d2377bc9e47',       # the prompt row of the table when it is browsed
    (0x4EDA, 25): '37d72f4c6ab4174b8983f8d41a7d2ec124c3f64f3469ac1d80051ec4a9d0acf1',       # the prompt row `press any key`
    (0x2BC, 2): '5b14ff9634f797f01b64af9964c0b9a43a06989180386a60cdedc811e772e8bb',         # the first rows of the two groups' lists
}
CITED = [   # (file, address, the listing's text)
    ('seg_01EF_07.asm', '467A', 'enter 8, 0'),
    ('seg_01EF_07.asm', '467E', 'mov di, 0x7766'),
    ('seg_01EF_07.asm', '4681', 'push ds'),
    ('seg_01EF_07.asm', '4682', 'push di'),
    ('seg_01EF_07.asm', '4683', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '4686', 'push ds'),
    ('seg_01EF_07.asm', '4687', 'push di'),
    ('seg_01EF_07.asm', '4688', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '468D', 'mov word ptr [bp - 2], 4'),
    ('seg_01EF_07.asm', '4692', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_07.asm', '4695', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_07.asm', '4699', 'xor ah, ah'),
    ('seg_01EF_07.asm', '469B', 'imul ax, ax, 0x3e'),
    ('seg_01EF_07.asm', '469E', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_07.asm', '46A2', 'add di, ax'),
    ('seg_01EF_07.asm', '46A4', 'add di, 0xffc2'),
    ('seg_01EF_07.asm', '46A8', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_07.asm', '46AB', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_07.asm', '46AE', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_01EF_07.asm', '46B2', 'cwde'),
    ('seg_01EF_07.asm', '46B3', 'mov di, ax'),
    ('seg_01EF_07.asm', '46B5', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_01EF_07.asm', '46B9', 'push ax'),
    ('seg_01EF_07.asm', '46BA', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '46BD', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_01EF_07.asm', '46C1', 'cwde'),
    ('seg_01EF_07.asm', '46C2', 'mov di, ax'),
    ('seg_01EF_07.asm', '46C4', 'shl di, 4'),
    ('seg_01EF_07.asm', '46C7', 'add di, 0xdce6'),
    ('seg_01EF_07.asm', '46CB', 'push ds'),
    ('seg_01EF_07.asm', '46CC', 'push di'),
    ('seg_01EF_07.asm', '46CD', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '46D0', 'dec ax'),
    ('seg_01EF_07.asm', '46D1', 'dec ax'),
    ('seg_01EF_07.asm', '46D2', 'push ax'),
    ('seg_01EF_07.asm', '46D3', 'push 7'),
    ('seg_01EF_07.asm', '46D5', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '46D8', 'push ds'),
    ('seg_01EF_07.asm', '46D9', 'push di'),
    ('seg_01EF_07.asm', '46DA', 'call far 232A:041B'),
    ('seg_01EF_07.asm', '46DF', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_07.asm', '46E2', 'add ax, 0xf'),
    ('seg_01EF_07.asm', '46E5', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_07.asm', '46E8', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_07.asm', '46EB', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '46EE', 'ja 0x472b'),
    ('seg_01EF_07.asm', '46F0', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_07.asm', '46F3', 'jmp 0x46f8'),
    ('seg_01EF_07.asm', '46F5', 'inc word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '46F8', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '46FB', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_07.asm', '46FF', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4701', 'imul ax, ax, 0xc'),
    ('seg_01EF_07.asm', '4704', 'les di, ptr [0xd7c6]'),
    ('seg_01EF_07.asm', '4708', 'add di, ax'),
    ('seg_01EF_07.asm', '470A', 'add di, 0xfff4'),
    ('seg_01EF_07.asm', '470E', 'push es'),
    ('seg_01EF_07.asm', '470F', 'push di'),
    ('seg_01EF_07.asm', '4710', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4713', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_07.asm', '4717', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4719', 'push ax'),
    ('seg_01EF_07.asm', '471A', 'push word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '471D', 'call 0x44d1'),
    ('seg_01EF_07.asm', '4720', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4723', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4726', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '4729', 'jne 0x46f5'),
    ('seg_01EF_07.asm', '472B', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_07.asm', '472F', 'push es'),
    ('seg_01EF_07.asm', '4730', 'push di'),
    ('seg_01EF_07.asm', '4731', 'les di, ptr [0xdd58]'),
    ('seg_01EF_07.asm', '4735', 'push es'),
    ('seg_01EF_07.asm', '4736', 'push di'),
    ('seg_01EF_07.asm', '4737', 'push 0xfa0'),
    ('seg_01EF_07.asm', '473A', 'call far 26C9:0A12'),
    ('seg_01EF_07.asm', '473F', 'leave'),
    ('seg_01EF_07.asm', '4740', 'ret 2'),
    ('seg_01EF_07.asm', '4743', 'enter 6, 0'),
    ('seg_01EF_07.asm', '4747', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_07.asm', '474B', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_07.asm', '474E', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_07.asm', '4751', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_07.asm', '4755', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4757', 'mov di, ax'),
    ('seg_01EF_07.asm', '4759', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_01EF_07.asm', '475E', 'jne 0x4766'),
    ('seg_01EF_07.asm', '4760', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_07.asm', '4764', 'jmp 0x478a'),
    ('seg_01EF_07.asm', '4766', 'les di, ptr [bp - 6]'),
    ('seg_01EF_07.asm', '4769', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_07.asm', '476D', 'xor ah, ah'),
    ('seg_01EF_07.asm', '476F', 'mov di, ax'),
    ('seg_01EF_07.asm', '4771', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_07.asm', '4775', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4777', 'imul ax, ax, 0x3e'),
    ('seg_01EF_07.asm', '477A', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_07.asm', '477E', 'add di, ax'),
    ('seg_01EF_07.asm', '4780', 'mov al, byte ptr es:[di - 7]'),
    ('seg_01EF_07.asm', '4784', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4786', 'inc ax'),
    ('seg_01EF_07.asm', '4787', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_07.asm', '478A', 'cmp byte ptr [bp + 6], 0'),
    ('seg_01EF_07.asm', '478E', 'je 0x47a1'),
    ('seg_01EF_07.asm', '4790', 'mov di, 0x6c6c'),
    ('seg_01EF_07.asm', '4793', 'push ds'),
    ('seg_01EF_07.asm', '4794', 'push di'),
    ('seg_01EF_07.asm', '4795', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '4798', 'push ds'),
    ('seg_01EF_07.asm', '4799', 'push di'),
    ('seg_01EF_07.asm', '479A', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '479F', 'jmp 0x47b0'),
    ('seg_01EF_07.asm', '47A1', 'mov di, 0x4eda'),
    ('seg_01EF_07.asm', '47A4', 'push ds'),
    ('seg_01EF_07.asm', '47A5', 'push di'),
    ('seg_01EF_07.asm', '47A6', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '47A9', 'push ds'),
    ('seg_01EF_07.asm', '47AA', 'push di'),
    ('seg_01EF_07.asm', '47AB', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '47B0', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_07.asm', '47B3', 'xor ah, ah'),
    ('seg_01EF_07.asm', '47B5', 'dec ax'),
    ('seg_01EF_07.asm', '47B6', 'shl ax, 4'),
    ('seg_01EF_07.asm', '47B9', 'inc ax'),
    ('seg_01EF_07.asm', '47BA', 'push ax'),
    ('seg_01EF_07.asm', '47BB', 'call 0x467a'),
    ('seg_01EF_07.asm', '47BE', 'call far 06E8:0000'),
    ('seg_01EF_07.asm', '47C3', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_07.asm', '47C8', 'je 0x47d7'),
    ('seg_01EF_07.asm', '47CA', 'cmp byte ptr [bp + 6], 0'),
    ('seg_01EF_07.asm', '47CE', 'jne 0x47d7'),
    ('seg_01EF_07.asm', '47D0', 'mov byte ptr [0xde88], 1'),
    ('seg_01EF_07.asm', '47D5', 'jmp 0x47e3'),
    ('seg_01EF_07.asm', '47D7', 'lea di, [bp - 1]'),
    ('seg_01EF_07.asm', '47DA', 'push ss'),
    ('seg_01EF_07.asm', '47DB', 'push di'),
    ('seg_01EF_07.asm', '47DC', 'push 5'),
    ('seg_01EF_07.asm', '47DE', 'call far 232A:0EC4'),
    ('seg_01EF_07.asm', '47E3', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_07.asm', '47E8', 'jne 0x47b0'),
    ('seg_01EF_07.asm', '47EA', 'leave'),
    ('seg_01EF_07.asm', '47EB', 'retf 2'),
    ('seg_01EF_07.asm', '47EE', 'enter 0xa, 0'),
    ('seg_01EF_07.asm', '47F2', 'cmp word ptr [bp + 6], 1'),
    ('seg_01EF_07.asm', '47F6', 'mov al, 0'),
    ('seg_01EF_07.asm', '47F8', 'jne 0x47fb'),
    ('seg_01EF_07.asm', '47FA', 'inc ax'),
    ('seg_01EF_07.asm', '47FB', 'cwde'),
    ('seg_01EF_07.asm', '47FC', 'mov di, ax'),
    ('seg_01EF_07.asm', '47FE', 'mov al, byte ptr [di + 0x2bc]'),
    ('seg_01EF_07.asm', '4802', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4804', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_07.asm', '4807', 'cmp byte ptr [0xdca6], 0'),
    ('seg_01EF_07.asm', '480C', 'je 0x4878'),
    ('seg_01EF_07.asm', '480E', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '4811', 'add ax, 3'),
    ('seg_01EF_07.asm', '4814', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_07.asm', '4817', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '481A', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '481D', 'ja 0x4878'),
    ('seg_01EF_07.asm', '481F', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_07.asm', '4822', 'jmp 0x4827'),
    ('seg_01EF_07.asm', '4824', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4827', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '482A', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_01EF_07.asm', '482E', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4830', 'imul ax, ax, 0xc'),
    ('seg_01EF_07.asm', '4833', 'les di, ptr [0xdcb6]'),
    ('seg_01EF_07.asm', '4837', 'add di, ax'),
    ('seg_01EF_07.asm', '4839', 'add di, 0xfff4'),
    ('seg_01EF_07.asm', '483D', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4840', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_01EF_07.asm', '4844', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4846', 'imul ax, ax, 0xc'),
    ('seg_01EF_07.asm', '4849', 'les di, ptr [0xdcb6]'),
    ('seg_01EF_07.asm', '484D', 'add di, ax'),
    ('seg_01EF_07.asm', '484F', 'add di, 0xfff4'),
    ('seg_01EF_07.asm', '4853', 'push es'),
    ('seg_01EF_07.asm', '4854', 'push di'),
    ('seg_01EF_07.asm', '4855', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4858', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_01EF_07.asm', '485C', 'xor ah, ah'),
    ('seg_01EF_07.asm', '485E', 'mov di, ax'),
    ('seg_01EF_07.asm', '4860', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_01EF_07.asm', '4864', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4866', 'push ax'),
    ('seg_01EF_07.asm', '4867', 'push word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '486A', 'call 0x44d1'),
    ('seg_01EF_07.asm', '486D', 'inc word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4870', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4873', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '4876', 'jne 0x4824'),
    ('seg_01EF_07.asm', '4878', 'leave'),
    ('seg_01EF_07.asm', '487C', 'push bp'),
    ('seg_01EF_07.asm', '487D', 'mov bp, sp'),
    ('seg_01EF_07.asm', '487F', 'mov di, 0x5666'),
    ('seg_01EF_07.asm', '4882', 'push ds'),
    ('seg_01EF_07.asm', '4883', 'push di'),
    ('seg_01EF_07.asm', '4884', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '4887', 'push ds'),
    ('seg_01EF_07.asm', '4888', 'push di'),
    ('seg_01EF_07.asm', '4889', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '488E', 'push 1'),
    ('seg_01EF_07.asm', '4890', 'push bp'),
    ('seg_01EF_07.asm', '4891', 'call 0x47ee'),
    ('seg_01EF_07.asm', '4894', 'push 5'),
    ('seg_01EF_07.asm', '4896', 'push bp'),
    ('seg_01EF_07.asm', '4897', 'call 0x47ee'),
    ('seg_01EF_07.asm', '489A', 'cmp byte ptr [bp + 4], 0'),
    ('seg_01EF_07.asm', '489E', 'je 0x48af'),
    ('seg_01EF_07.asm', '48A0', 'mov di, 0x4eda'),
    ('seg_01EF_07.asm', '48A3', 'push ds'),
    ('seg_01EF_07.asm', '48A4', 'push di'),
    ('seg_01EF_07.asm', '48A5', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '48A8', 'push ds'),
    ('seg_01EF_07.asm', '48A9', 'push di'),
    ('seg_01EF_07.asm', '48AA', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '48AF', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_07.asm', '48B3', 'push es'),
    ('seg_01EF_07.asm', '48B4', 'push di'),
    ('seg_01EF_07.asm', '48B5', 'les di, ptr [0xdd58]'),
    ('seg_01EF_07.asm', '48B9', 'push es'),
    ('seg_01EF_07.asm', '48BA', 'push di'),
    ('seg_01EF_07.asm', '48BB', 'push 0xfa0'),
    ('seg_01EF_07.asm', '48BE', 'call far 26C9:0A12'),
    ('seg_01EF_07.asm', '48C3', 'cmp byte ptr [bp + 4], 0'),
    ('seg_01EF_07.asm', '48C7', 'jne 0x48cb'),
    ('seg_01EF_07.asm', '48C9', 'jmp 0x48d7'),
    ('seg_01EF_07.asm', '48CB', 'call far 06E8:0000'),
    ('seg_01EF_07.asm', '48D0', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_07.asm', '48D5', 'je 0x487f'),
    ('seg_01EF_07.asm', '48D7', 'leave'),
    ('seg_01EF_07.asm', '48D8', 'ret 2'),
    ('seg_01EF_06.asm', '44D1', 'enter 0x104, 0'),
    ('seg_01EF_06.asm', '44D5', 'les di, ptr [bp + 8]'),
    ('seg_01EF_06.asm', '44D8', 'mov word ptr [bp - 4], di'),
    ('seg_01EF_06.asm', '44DB', 'mov word ptr [bp - 2], es'),
    ('seg_01EF_06.asm', '44DE', 'push word ptr [bp + 6]'),
    ('seg_01EF_06.asm', '44E1', 'push word ptr [bp + 4]'),
    ('seg_01EF_06.asm', '44E4', 'push 7'),
    ('seg_01EF_06.asm', '44E6', 'call far 1B55:0EE3'),
    ('seg_01EF_06.asm', '44EB', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '44EF', 'push ss'),
    ('seg_01EF_06.asm', '44F0', 'push di'),
    ('seg_01EF_06.asm', '44F1', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '44F4', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_06.asm', '44F7', 'xor ah, ah'),
    ('seg_01EF_06.asm', '44F9', 'xor dx, dx'),
    ('seg_01EF_06.asm', '44FB', 'push dx'),
    ('seg_01EF_06.asm', '44FC', 'push ax'),
    ('seg_01EF_06.asm', '44FD', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4502', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4505', 'push ax'),
    ('seg_01EF_06.asm', '4506', 'push 0x1a'),
    ('seg_01EF_06.asm', '4508', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '450B', 'push ds'),
    ('seg_01EF_06.asm', '450C', 'push di'),
    ('seg_01EF_06.asm', '450D', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4512', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4516', 'push ss'),
    ('seg_01EF_06.asm', '4517', 'push di'),
    ('seg_01EF_06.asm', '4518', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '451B', 'mov al, byte ptr es:[di + 2]'),
    ('seg_01EF_06.asm', '451F', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4521', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4523', 'push dx'),
    ('seg_01EF_06.asm', '4524', 'push ax'),
    ('seg_01EF_06.asm', '4525', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '452A', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '452D', 'push ax'),
    ('seg_01EF_06.asm', '452E', 'push 0x1f'),
    ('seg_01EF_06.asm', '4530', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4533', 'push ds'),
    ('seg_01EF_06.asm', '4534', 'push di'),
    ('seg_01EF_06.asm', '4535', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '453A', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '453E', 'push ss'),
    ('seg_01EF_06.asm', '453F', 'push di'),
    ('seg_01EF_06.asm', '4540', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4543', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_06.asm', '4547', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4549', 'xor dx, dx'),
    ('seg_01EF_06.asm', '454B', 'push dx'),
    ('seg_01EF_06.asm', '454C', 'push ax'),
    ('seg_01EF_06.asm', '454D', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4552', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4555', 'push ax'),
    ('seg_01EF_06.asm', '4556', 'push 0x24'),
    ('seg_01EF_06.asm', '4558', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '455B', 'push ds'),
    ('seg_01EF_06.asm', '455C', 'push di'),
    ('seg_01EF_06.asm', '455D', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4562', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4566', 'push ss'),
    ('seg_01EF_06.asm', '4567', 'push di'),
    ('seg_01EF_06.asm', '4568', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '456B', 'mov al, byte ptr es:[di + 6]'),
    ('seg_01EF_06.asm', '456F', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4571', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4573', 'push dx'),
    ('seg_01EF_06.asm', '4574', 'push ax'),
    ('seg_01EF_06.asm', '4575', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '457A', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '457D', 'push ax'),
    ('seg_01EF_06.asm', '457E', 'push 0x29'),
    ('seg_01EF_06.asm', '4580', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4583', 'push ds'),
    ('seg_01EF_06.asm', '4584', 'push di'),
    ('seg_01EF_06.asm', '4585', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '458A', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '458E', 'push ss'),
    ('seg_01EF_06.asm', '458F', 'push di'),
    ('seg_01EF_06.asm', '4590', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4593', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_06.asm', '4597', 'xor ah, ah'),
    ('seg_01EF_06.asm', '4599', 'xor dx, dx'),
    ('seg_01EF_06.asm', '459B', 'push dx'),
    ('seg_01EF_06.asm', '459C', 'push ax'),
    ('seg_01EF_06.asm', '459D', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '45A2', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '45A5', 'push ax'),
    ('seg_01EF_06.asm', '45A6', 'push 0x2e'),
    ('seg_01EF_06.asm', '45A8', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '45AB', 'push ds'),
    ('seg_01EF_06.asm', '45AC', 'push di'),
    ('seg_01EF_06.asm', '45AD', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '45B2', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '45B6', 'push ss'),
    ('seg_01EF_06.asm', '45B7', 'push di'),
    ('seg_01EF_06.asm', '45B8', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '45BB', 'mov al, byte ptr es:[di + 5]'),
    ('seg_01EF_06.asm', '45BF', 'xor ah, ah'),
    ('seg_01EF_06.asm', '45C1', 'xor dx, dx'),
    ('seg_01EF_06.asm', '45C3', 'push dx'),
    ('seg_01EF_06.asm', '45C4', 'push ax'),
    ('seg_01EF_06.asm', '45C5', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '45CA', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '45CD', 'push ax'),
    ('seg_01EF_06.asm', '45CE', 'push 0x33'),
    ('seg_01EF_06.asm', '45D0', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '45D3', 'push ds'),
    ('seg_01EF_06.asm', '45D4', 'push di'),
    ('seg_01EF_06.asm', '45D5', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '45DA', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '45DE', 'push ss'),
    ('seg_01EF_06.asm', '45DF', 'push di'),
    ('seg_01EF_06.asm', '45E0', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '45E3', 'mov al, byte ptr es:[di + 7]'),
    ('seg_01EF_06.asm', '45E7', 'xor ah, ah'),
    ('seg_01EF_06.asm', '45E9', 'xor dx, dx'),
    ('seg_01EF_06.asm', '45EB', 'push dx'),
    ('seg_01EF_06.asm', '45EC', 'push ax'),
    ('seg_01EF_06.asm', '45ED', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '45F2', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '45F5', 'push ax'),
    ('seg_01EF_06.asm', '45F6', 'push 0x38'),
    ('seg_01EF_06.asm', '45F8', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '45FB', 'push ds'),
    ('seg_01EF_06.asm', '45FC', 'push di'),
    ('seg_01EF_06.asm', '45FD', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4602', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4606', 'push ss'),
    ('seg_01EF_06.asm', '4607', 'push di'),
    ('seg_01EF_06.asm', '4608', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '460B', 'mov ax, word ptr es:[di + 8]'),
    ('seg_01EF_06.asm', '460F', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4611', 'push dx'),
    ('seg_01EF_06.asm', '4612', 'push ax'),
    ('seg_01EF_06.asm', '4613', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4618', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '461B', 'push ax'),
    ('seg_01EF_06.asm', '461C', 'push 0x3e'),
    ('seg_01EF_06.asm', '461E', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4621', 'push ds'),
    ('seg_01EF_06.asm', '4622', 'push di'),
    ('seg_01EF_06.asm', '4623', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4628', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '462C', 'push ss'),
    ('seg_01EF_06.asm', '462D', 'push di'),
    ('seg_01EF_06.asm', '462E', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4631', 'mov ax, word ptr es:[di + 0xa]'),
    ('seg_01EF_06.asm', '4635', 'xor dx, dx'),
    ('seg_01EF_06.asm', '4637', 'push dx'),
    ('seg_01EF_06.asm', '4638', 'push ax'),
    ('seg_01EF_06.asm', '4639', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '463E', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4641', 'push ax'),
    ('seg_01EF_06.asm', '4642', 'push 0x44'),
    ('seg_01EF_06.asm', '4644', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '4647', 'push ds'),
    ('seg_01EF_06.asm', '4648', 'push di'),
    ('seg_01EF_06.asm', '4649', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '464E', 'lea di, [bp - 0x104]'),
    ('seg_01EF_06.asm', '4652', 'push ss'),
    ('seg_01EF_06.asm', '4653', 'push di'),
    ('seg_01EF_06.asm', '4654', 'les di, ptr [bp - 4]'),
    ('seg_01EF_06.asm', '4657', 'mov al, byte ptr es:[di + 1]'),
    ('seg_01EF_06.asm', '465B', 'xor ah, ah'),
    ('seg_01EF_06.asm', '465D', 'xor dx, dx'),
    ('seg_01EF_06.asm', '465F', 'push dx'),
    ('seg_01EF_06.asm', '4660', 'push ax'),
    ('seg_01EF_06.asm', '4661', 'call far 232A:07C9'),
    ('seg_01EF_06.asm', '4666', 'mov al, byte ptr [bp + 4]'),
    ('seg_01EF_06.asm', '4669', 'push ax'),
    ('seg_01EF_06.asm', '466A', 'push 0x4a'),
    ('seg_01EF_06.asm', '466C', 'mov di, 0xdd5c'),
    ('seg_01EF_06.asm', '466F', 'push ds'),
    ('seg_01EF_06.asm', '4670', 'push di'),
    ('seg_01EF_06.asm', '4671', 'call far 232A:0283'),
    ('seg_01EF_06.asm', '4676', 'leave'),
    ('seg_01EF_06.asm', '4677', 'ret 8'),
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
    ('seg_232A_01.asm', '0283', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '0287', 'mov bx, ss'),
    ('seg_232A_01.asm', '0289', 'mov es, bx'),
    ('seg_232A_01.asm', '028B', 'mov bx, ds'),
    ('seg_232A_01.asm', '028D', 'cld'),
    ('seg_232A_01.asm', '028E', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0292', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0295', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '0296', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0297', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0298', 'xor ch, ch'),
    ('seg_232A_01.asm', '029A', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '029C', 'mov ds, bx'),
    ('seg_232A_01.asm', '029E', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '02A2', 'xor ah, ah'),
    ('seg_232A_01.asm', '02A4', 'mov dx, ax'),
    ('seg_232A_01.asm', '02A6', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '02A9', 'xor ah, ah'),
    ('seg_232A_01.asm', '02AB', 'sub ax, dx'),
    ('seg_232A_01.asm', '02AD', 'inc ax'),
    ('seg_232A_01.asm', '02AE', 'shl ax, 1'),
    ('seg_232A_01.asm', '02B0', 'mov dx, ax'),
    ('seg_232A_01.asm', '02B2', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '02B5', 'xor ah, ah'),
    ('seg_232A_01.asm', '02B7', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '02BB', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '02BE', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '02C1', 'add di, ax'),
    ('seg_232A_01.asm', '02C3', 'add di, dx'),
    ('seg_232A_01.asm', '02C5', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '02C9', 'push es'),
    ('seg_232A_01.asm', '02CA', 'push di'),
    ('seg_232A_01.asm', '02CB', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '02CE', 'push ax'),
    ('seg_232A_01.asm', '02CF', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '02D3', 'xor ah, ah'),
    ('seg_232A_01.asm', '02D5', 'push ax'),
    ('seg_232A_01.asm', '02D6', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '02DB', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '02DF', 'push ss'),
    ('seg_232A_01.asm', '02E0', 'push di'),
    ('seg_232A_01.asm', '02E1', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '02E4', 'xor ah, ah'),
    ('seg_232A_01.asm', '02E6', 'shl ax, 1'),
    ('seg_232A_01.asm', '02E8', 'mov dx, ax'),
    ('seg_232A_01.asm', '02EA', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '02ED', 'xor ah, ah'),
    ('seg_232A_01.asm', '02EF', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '02F3', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '02F6', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '02F9', 'add di, ax'),
    ('seg_232A_01.asm', '02FB', 'add di, dx'),
    ('seg_232A_01.asm', '02FD', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0301', 'push es'),
    ('seg_232A_01.asm', '0302', 'push di'),
    ('seg_232A_01.asm', '0303', 'call far 24BC:0294'),
    ('seg_232A_01.asm', '0308', 'leave'),
    ('seg_232A_01.asm', '0309', 'retf 0xc'),
    ('seg_232A_01.asm', '039D', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '03A1', 'mov bx, ss'),
    ('seg_232A_01.asm', '03A3', 'mov es, bx'),
    ('seg_232A_01.asm', '03A5', 'mov bx, ds'),
    ('seg_232A_01.asm', '03A7', 'cld'),
    ('seg_232A_01.asm', '03A8', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '03AC', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '03AF', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '03B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '03B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '03B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '03B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '03B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '03B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '03BB', 'xor ah, ah'),
    ('seg_232A_01.asm', '03BD', 'shl ax, 1'),
    ('seg_232A_01.asm', '03BF', 'mov dx, ax'),
    ('seg_232A_01.asm', '03C1', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '03C4', 'xor ah, ah'),
    ('seg_232A_01.asm', '03C6', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '03CA', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '03CD', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '03D0', 'add di, ax'),
    ('seg_232A_01.asm', '03D2', 'add di, dx'),
    ('seg_232A_01.asm', '03D4', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '03D8', 'push es'),
    ('seg_232A_01.asm', '03D9', 'push di'),
    ('seg_232A_01.asm', '03DA', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '03DD', 'push ax'),
    ('seg_232A_01.asm', '03DE', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '03E2', 'xor ah, ah'),
    ('seg_232A_01.asm', '03E4', 'push ax'),
    ('seg_232A_01.asm', '03E5', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '03EA', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '03EE', 'push ss'),
    ('seg_232A_01.asm', '03EF', 'push di'),
    ('seg_232A_01.asm', '03F0', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '03F3', 'xor ah, ah'),
    ('seg_232A_01.asm', '03F5', 'shl ax, 1'),
    ('seg_232A_01.asm', '03F7', 'mov dx, ax'),
    ('seg_232A_01.asm', '03F9', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '03FC', 'xor ah, ah'),
    ('seg_232A_01.asm', '03FE', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0402', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0405', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0408', 'add di, ax'),
    ('seg_232A_01.asm', '040A', 'add di, dx'),
    ('seg_232A_01.asm', '040C', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0410', 'push es'),
    ('seg_232A_01.asm', '0411', 'push di'),
    ('seg_232A_01.asm', '0412', 'call far 24BC:0277'),
    ('seg_232A_01.asm', '0417', 'leave'),
    ('seg_232A_01.asm', '0418', 'retf 0xc'),
    ('seg_232A_01.asm', '041B', 'enter 0x100, 0'),
    ('seg_232A_01.asm', '041F', 'mov bx, ss'),
    ('seg_232A_01.asm', '0421', 'mov es, bx'),
    ('seg_232A_01.asm', '0423', 'mov bx, ds'),
    ('seg_232A_01.asm', '0425', 'cld'),
    ('seg_232A_01.asm', '0426', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '042A', 'lds si, ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '042D', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '042E', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '042F', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0430', 'xor ch, ch'),
    ('seg_232A_01.asm', '0432', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0434', 'mov ds, bx'),
    ('seg_232A_01.asm', '0436', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '0439', 'xor ah, ah'),
    ('seg_232A_01.asm', '043B', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '043E', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0441', 'xor ah, ah'),
    ('seg_232A_01.asm', '0443', 'shl ax, 1'),
    ('seg_232A_01.asm', '0445', 'mov dx, ax'),
    ('seg_232A_01.asm', '0447', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '044A', 'xor ah, ah'),
    ('seg_232A_01.asm', '044C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0450', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0453', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0456', 'add di, ax'),
    ('seg_232A_01.asm', '0458', 'add di, dx'),
    ('seg_232A_01.asm', '045A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '045E', 'push es'),
    ('seg_232A_01.asm', '045F', 'push di'),
    ('seg_232A_01.asm', '0460', 'mov al, byte ptr [0xdd64]'),
    ('seg_232A_01.asm', '0463', 'push ax'),
    ('seg_232A_01.asm', '0464', 'mov al, byte ptr [bp - 0x100]'),
    ('seg_232A_01.asm', '0468', 'xor ah, ah'),
    ('seg_232A_01.asm', '046A', 'push ax'),
    ('seg_232A_01.asm', '046B', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '0470', 'lea di, [bp - 0x100]'),
    ('seg_232A_01.asm', '0474', 'push ss'),
    ('seg_232A_01.asm', '0475', 'push di'),
    ('seg_232A_01.asm', '0476', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0479', 'xor ah, ah'),
    ('seg_232A_01.asm', '047B', 'shl ax, 1'),
    ('seg_232A_01.asm', '047D', 'mov dx, ax'),
    ('seg_232A_01.asm', '047F', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0482', 'xor ah, ah'),
    ('seg_232A_01.asm', '0484', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0488', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '048B', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '048E', 'add di, ax'),
    ('seg_232A_01.asm', '0490', 'add di, dx'),
    ('seg_232A_01.asm', '0492', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '0496', 'push es'),
    ('seg_232A_01.asm', '0497', 'push di'),
    ('seg_232A_01.asm', '0498', 'call far 24BC:0277'),
    ('seg_232A_01.asm', '049D', 'leave'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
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


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model: the stored screens, the rows, the columns

ROWS, COLS, WIDTH = 25, 80, 15
FIELDS = (      # 44D1: (the column's name, the byte of the 12-byte record, its width in bytes, the column the number ends on)
    ('P', 0, 1, 26), ('HW', 2, 1, 31), ('HD', 4, 1, 36), ('HL', 6, 1, 41), ('AW', 3, 1, 46), ('AD', 5, 1, 51), ('AL', 7, 1, 56), ('F', 8, 2, 62), ('A', 10, 2, 68), ('PTS', 1, 1, 74),
)
SEPS = (23, 28, 33, 38, 43, 48, 53, 58, 64, 70, 76)      # the stored screens' separators: the cells of the ten columns lie between them
LEAGUE_ROWS = 16        # 467A: the positions start ... start + 15 of DS:D7D5, the rows 4 ... 19
GROUP_FIRST = {'A': DS[0x2BD], 'B': DS[0x2BC]}       # 47EE: the first row of the group 1 (A) and of the group 5 (B)
GROUP_SIZE = 4


GLYPHS = {0x11: '◄', 0x18: '↑', 0x19: '↓'}       # the control codes of the prompt row DS:6C6C are drawn as the arrows, as the committed screens show them


def template(addr):
    """The stored screen decoded by 232A:052F: its 25 rows of characters (code page 437), a zero cell a space."""
    buf = bytearray(T216.CELLS)
    T216.decode_block(addr, buf)
    return [''.join(GLYPHS.get(buf[r * 160 + c * 2]) or bytes([buf[r * 160 + c * 2] or 32]).decode('cp437') for c in range(COLS)).rstrip() for r in range(ROWS)]


PROMPTS = {'any key': 0x4EDA, 'browse': 0x6C6C}        # 4743: DS:6C6C when its argument is not 0 (the table is browsed), else DS:4EDA; 487C: DS:4EDA when its argument is not 0


class Canvas(T219.Canvas):
    def __init__(self, rows):
        self.rows = [list(r.ljust(COLS)) for r in rows]


def draw_row(cv, row, name, values):
    """44D1: the club's name over a dashed field of 15 cells at the column 7 (1B55:0EE3), then the ten numbers right-aligned to their columns (232A:0283 of the decimal 232A:07C9)."""
    cv.left(row, 7, '-' * WIDTH)
    cv.left(row, 7, name)
    for key, _, _, end in FIELDS:
        cv.right(row, end, str(values[key]))


def draw_league(title, rows, prompt):
    """01EF:467A and 4743: the stored screen DS:7766, the league's name at (2, 7), the rows from the row 4, the prompt row."""
    cv = Canvas(template(0x7766))
    cv.left(2, 7, title)
    for k, (name, values) in enumerate(rows):
        draw_row(cv, 4 + k, name, values)
    cv.left(25, 1, template(PROMPTS[prompt])[24])
    return cv.lines()


def draw_groups(groups, prompt):
    """01EF:487C and 47EE: the stored screen DS:5666, the rows of the groups A and B from their first rows, the prompt row `press any key` when the argument is not 0."""
    cv = Canvas(template(0x5666))
    for g, rows in groups.items():
        for k, (name, values) in enumerate(rows):
            draw_row(cv, GROUP_FIRST[g] + k, name, values)
    if prompt:
        cv.left(25, 1, template(PROMPTS[prompt])[24])
    return cv.lines()


# ---------------------------------------------------------------- the screens

def corpus_screens():
    """The distinct committed screens of the league table and of the group tables: (the text, a record file), by text."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'HW' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) >= 7 and 'P─┬─HW─┬─HD' in lines[2] + lines[6]:
            seen.setdefault(d['text'], f.relative_to(ROOT).as_posix())
    return sorted(seen.items())


def parse_row(line):
    """One row of the table: (name, the ten numbers by column) or None when the line is not one."""
    full = line.ljust(COLS)
    m = re.fullmatch(r'(\S(?:.*?\S)?)(-*)', full[6:6 + WIDTH])
    if not m:
        return None
    values = {}
    for k, (key, _, _, _) in enumerate(FIELDS):
        cell = full[SEPS[k]:SEPS[k + 1] - 1]
        if not re.fullmatch(r' *\d+ *', cell):
            return None
        values[key] = int(cell)
    return m.group(1), values


def parse_rows(lines, first, count):
    """The rows from the row `first`, at most `count`, up to the first line that is not a row."""
    out = []
    for r in range(first, first + count):
        row = parse_row(lines[r - 1])
        if row is None:
            break
        out.append(row)
    return out


def explain(text):
    """('league', title, prompt, rows) or ('groups', None, prompt, {group: rows}) when the routines draw exactly this screen, else None."""
    lines = [ln.rstrip() for ln in text.split('\n')]
    lines += [''] * (ROWS - len(lines))
    prompts = [p for p in PROMPTS if lines[24] == template(PROMPTS[p])[24]]
    if len(lines) != ROWS:
        return None
    if lines[2] == template(0x7766)[2] and len(prompts) == 1:
        title = lines[1][6:]
        rows = parse_rows(lines, 4, LEAGUE_ROWS)
        if title and draw_league(title, rows, prompts[0]) == lines:
            return 'league', title, prompts[0], rows
    if lines[6] == template(0x5666)[6]:
        groups = {g: parse_rows(lines, first, GROUP_SIZE) for g, first in GROUP_FIRST.items()}
        prompt = prompts[0] if prompts else None
        if draw_groups(groups, prompt) == lines:
            return 'groups', None, prompt, groups
    return None


def s8(x):
    """The low byte of x as a signed 8-bit number (F41's goal difference)."""
    x &= 255
    return x - 256 if x > 127 else x


def row_errors(values):
    """The arithmetic of a row: the games and the points."""
    errs = []
    if values['P'] != sum(values[k] for k in ('HW', 'HD', 'HL', 'AW', 'AD', 'AL')):
        errs.append('P')
    if values['PTS'] != 2 * (values['HW'] + values['AW']) + values['HD'] + values['AD']:
        errs.append('PTS')
    return errs


def order_key(values):
    """F41: the points, the signed 8-bit low byte of the goal difference, the goals for."""
    return values['PTS'], s8(values['F'] - values['A']), values['F']


def totals_hold(rows):
    """Each match is a home win and an away loss (or two draws, or a home loss and an away win) of two clubs of the table, so the home and away columns cross-check."""
    t = {k: sum(v[k] for _, v in rows) for k, _, _, _ in FIELDS}
    return t['F'] == t['A'] and t['HW'] == t['AL'] and t['HD'] == t['AD'] and t['HL'] == t['AW']


def invariants(screens):
    """Explain each committed screen; the counts, and the screens the routines do not draw or whose rows break the rules."""
    counts, bad = collections.Counter(), []
    for text, rec in screens:
        r = explain(text)
        if r is None:
            bad.append(rec)
            continue
        family, title, prompt, rows = r
        tables = [rows] if family == 'league' else [rows[g] for g in sorted(rows)]
        counts['screens'] += 1
        counts[f'{family} screens'] += 1
        counts[f'prompt {prompt}'] += 1
        for t in tables:
            counts['rows'] += len(t)
            counts['tables'] += 1
            ok = all(not row_errors(v) for _, v in t) and [order_key(v) for _, v in t] == sorted((order_key(v) for _, v in t), reverse=True)
            ok = ok and (len(t) not in (GROUP_SIZE, LEAGUE_ROWS) or totals_hold(t))
            counts['tables obeying the rules'] += ok
            if not ok:
                bad.append(rec)
            counts['complete tables'] += len(t) in (GROUP_SIZE, LEAGUE_ROWS)
        if family == 'league':
            counts[f'title {title}'] += 1
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T220 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T220 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T220 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T220 screens ok: {len(screens)} distinct committed screens, every one drawn exactly by the routines; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T220 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T220', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
