#!/usr/bin/env python3
"""T217: the bars of the PLAYER DETAILS panel (0AB9:8D6F): their lengths and colours, measured on the committed screenshots (F214).

    python3 runs/T217/check.py --check       the listing and the tables (committed); the six players of T50: the model's bars against the bars measured on T50's screenshots (the decoded records are T216's, committed); the committed panels' bars against the words
                                             they sit on; then (with .cache) the saves
    python3 runs/T217/check.py --record      write bars-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F214 cites are present.
2. The screenshots (committed PNG, 720 x 400, cells of 9 x 16): a bar is the run of cells, from the first cell of its word, whose background is not the panel's (0, 40, 0): grey (170, 170, 170) is the attribute 0x70, red (170, 0, 0) is 0x40.
3. The six players (committed: T216's panel-r0001.json holds their decoded records): the model's six bars (confidence, fitness, energy, hardness, leadership, rating) are the six bars measured on T50's screenshots, 36 of 36.
4. The committed panels (150 distinct screenshots of panels with their text): each bar's length lies in the set the word it sits on allows (the tables behind the words are pinned), the injured player's fitness bar is red and no other bar is, a bar is a run from the word's first cell, and no bar stands beside "Can't play" or "too young to tell".
5. The saves (private, .cache; rule 14): the model's bars on the committed panels against the ten saves, bar by bar.
Records hold measured lengths, decoded numbers and digests (rule 13, 14).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T216 = _load(216)
T215 = T216.T215
DS = T216.DS
RECORD = HERE / 'bars-r0001.json'
T50 = T216.T50
TABLE_SHAS = {
    (0x935B, 149): 'bd87b278fa191aa4be5da4a9c17f0aba079189d3135f44e39c5a95d115047520',
    (0x8A0C, 2384): 'd8bf23be83d063ebfcb9fa648ad323386898162e873f50260a4cf970d9e4ba11',
}
CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_14.asm', '9019', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '901C', 'cmp byte ptr es:[di + 6], 0x20'),
    ('seg_0AB9_14.asm', '9021', 'jge 0x9044'),
    ('seg_0AB9_14.asm', '9023', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '9027', 'add di, 0x33a'),
    ('seg_0AB9_14.asm', '902B', 'push es'),
    ('seg_0AB9_14.asm', '902C', 'push di'),
    ('seg_0AB9_14.asm', '902D', 'push 0x70'),
    ('seg_0AB9_14.asm', '902F', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9032', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_14.asm', '9036', 'cwde'),
    ('seg_0AB9_14.asm', '9037', 'inc ax'),
    ('seg_0AB9_14.asm', '9038', 'cdq'),
    ('seg_0AB9_14.asm', '9039', 'mov cx, 2'),
    ('seg_0AB9_14.asm', '903C', 'idiv cx'),
    ('seg_0AB9_14.asm', '903E', 'push ax'),
    ('seg_0AB9_14.asm', '903F', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9044', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9047', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_0AB9_14.asm', '904C', 'jne 0x9076'),
    ('seg_0AB9_14.asm', '904E', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '9052', 'add di, 0x3da'),
    ('seg_0AB9_14.asm', '9056', 'push es'),
    ('seg_0AB9_14.asm', '9057', 'push di'),
    ('seg_0AB9_14.asm', '9058', 'push 0x40'),
    ('seg_0AB9_14.asm', '905A', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '905D', 'mov al, byte ptr es:[di + 0xe]'),
    ('seg_0AB9_14.asm', '9061', 'cwde'),
    ('seg_0AB9_14.asm', '9062', 'cdq'),
    ('seg_0AB9_14.asm', '9063', 'push dx'),
    ('seg_0AB9_14.asm', '9064', 'push ax'),
    ('seg_0AB9_14.asm', '9065', 'push 0'),
    ('seg_0AB9_14.asm', '9067', 'push 0x10'),
    ('seg_0AB9_14.asm', '9069', 'call far 24BC:04FA'),
    ('seg_0AB9_14.asm', '906E', 'push ax'),
    ('seg_0AB9_14.asm', '906F', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9074', 'jmp 0x9097'),
    ('seg_0AB9_14.asm', '9076', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '907A', 'add di, 0x3da'),
    ('seg_0AB9_14.asm', '907E', 'push es'),
    ('seg_0AB9_14.asm', '907F', 'push di'),
    ('seg_0AB9_14.asm', '9080', 'push 0x70'),
    ('seg_0AB9_14.asm', '9082', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '9085', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_14.asm', '9089', 'cwde'),
    ('seg_0AB9_14.asm', '908A', 'inc ax'),
    ('seg_0AB9_14.asm', '908B', 'cdq'),
    ('seg_0AB9_14.asm', '908C', 'mov cx, 2'),
    ('seg_0AB9_14.asm', '908F', 'idiv cx'),
    ('seg_0AB9_14.asm', '9091', 'push ax'),
    ('seg_0AB9_14.asm', '9092', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '9097', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '909B', 'add di, 0x47a'),
    ('seg_0AB9_14.asm', '909F', 'push es'),
    ('seg_0AB9_14.asm', '90A0', 'push di'),
    ('seg_0AB9_14.asm', '90A1', 'push 0x70'),
    ('seg_0AB9_14.asm', '90A3', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_14.asm', '90A6', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_14.asm', '90AA', 'cwde'),
    ('seg_0AB9_14.asm', '90AB', 'inc ax'),
    ('seg_0AB9_14.asm', '90AC', 'cdq'),
    ('seg_0AB9_14.asm', '90AD', 'mov cx, 2'),
    ('seg_0AB9_14.asm', '90B0', 'idiv cx'),
    ('seg_0AB9_14.asm', '90B2', 'push ax'),
    ('seg_0AB9_14.asm', '90B3', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '90B8', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '90BC', 'add di, 0x51a'),
    ('seg_0AB9_14.asm', '90C0', 'push es'),
    ('seg_0AB9_14.asm', '90C1', 'push di'),
    ('seg_0AB9_14.asm', '90C2', 'push 0x70'),
    ('seg_0AB9_14.asm', '90C4', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '90C7', 'call far 1B55:4E0C'),
    ('seg_0AB9_14.asm', '90CC', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '90CE', 'push ax'),
    ('seg_0AB9_14.asm', '90CF', 'call far 24BC:034B'),
    ('seg_0AB9_14.asm', '92E1', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_14.asm', '92E5', 'add di, 0x412'),
    ('seg_0AB9_14.asm', '92E9', 'push es'),
    ('seg_0AB9_14.asm', '92EA', 'push di'),
    ('seg_0AB9_14.asm', '92EB', 'push 0x70'),
    ('seg_0AB9_14.asm', '92ED', 'push word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '92F0', 'call far 1B55:4EBF'),
    ('seg_0AB9_14.asm', '92F5', 'imul ax, ax, 0xa'),
    ('seg_0AB9_14.asm', '92F8', 'shr ax, 3'),
    ('seg_0AB9_14.asm', '92FB', 'push ax'),
    ('seg_0AB9_14.asm', '92FC', 'call far 24BC:034B'),
    ('seg_1B55_08.asm', '4C4A', 'enter 2, 0'),
    ('seg_1B55_08.asm', '4C4E', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '4C51', 'push 1'),
    ('seg_1B55_08.asm', '4C53', 'push cs'),
    ('seg_1B55_08.asm', '4C54', 'call 0x4b4a'),
    ('seg_1B55_08.asm', '4C57', 'shr ax, 4'),
    ('seg_1B55_08.asm', '4C5A', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '4C5D', 'cmp word ptr [bp - 2], 0x10'),
    ('seg_1B55_08.asm', '4C61', 'jbe 0x4c68'),
    ('seg_1B55_08.asm', '4C63', 'mov word ptr [bp - 2], 0x10'),
    ('seg_1B55_08.asm', '4C68', 'cmp word ptr [bp - 2], 0'),
    ('seg_1B55_08.asm', '4C6C', 'jne 0x4c92'),
    ('seg_1B55_08.asm', '4C6E', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '4C71', 'push cs'),
    ('seg_1B55_08.asm', '4C72', 'call 0x4f89'),
    ('seg_1B55_08.asm', '4C75', 'or al, al'),
    ('seg_1B55_08.asm', '4C77', 'je 0x4c92'),
    ('seg_1B55_08.asm', '4C79', 'mov di, 0x4c2d'),
    ('seg_1B55_08.asm', '4C7C', 'push cs'),
    ('seg_1B55_08.asm', '4C7D', 'push di'),
    ('seg_1B55_08.asm', '4C7E', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4C81', 'push ax'),
    ('seg_1B55_08.asm', '4C82', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4C85', 'push ax'),
    ('seg_1B55_08.asm', '4C86', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4C89', 'push ds'),
    ('seg_1B55_08.asm', '4C8A', 'push di'),
    ('seg_1B55_08.asm', '4C8B', 'call far 232A:039D'),
    ('seg_1B55_08.asm', '4C90', 'jmp 0x4d08'),
    ('seg_1B55_08.asm', '4C92', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_08.asm', '4C95', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4C98', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4C9C', 'add di, ax'),
    ('seg_1B55_08.asm', '4C9E', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1B55_08.asm', '4CA3', 'jae 0x4cbe'),
    ('seg_1B55_08.asm', '4CA5', 'mov di, 0x4c38'),
    ('seg_1B55_08.asm', '4CA8', 'push cs'),
    ('seg_1B55_08.asm', '4CA9', 'push di'),
    ('seg_1B55_08.asm', '4CAA', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4CAD', 'push ax'),
    ('seg_1B55_08.asm', '4CAE', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4CB1', 'push ax'),
    ('seg_1B55_08.asm', '4CB2', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4CB5', 'push ds'),
    ('seg_1B55_08.asm', '4CB6', 'push di'),
    ('seg_1B55_08.asm', '4CB7', 'call far 232A:039D'),
    ('seg_1B55_08.asm', '4CBC', 'jmp 0x4d08'),
    ('seg_1B55_08.asm', '4CBE', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4CC1', 'mov al, byte ptr [di - 0x6c72]'),
    ('seg_1B55_08.asm', '4CC5', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4CC7', 'mov di, ax'),
    ('seg_1B55_08.asm', '4CC9', 'shl di, 4'),
    ('seg_1B55_08.asm', '4CCC', 'add di, 0x8a0c'),
    ('seg_1B55_08.asm', '4CD0', 'push ds'),
    ('seg_1B55_08.asm', '4CD1', 'push di'),
    ('seg_1B55_08.asm', '4CD2', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_08.asm', '4CD5', 'push ax'),
    ('seg_1B55_08.asm', '4CD6', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4CD9', 'push ax'),
    ('seg_1B55_08.asm', '4CDA', 'mov di, 0xdd5c'),
    ('seg_1B55_08.asm', '4CDD', 'push ds'),
    ('seg_1B55_08.asm', '4CDE', 'push di'),
    ('seg_1B55_08.asm', '4CDF', 'call far 232A:039D'),
    ('seg_1B55_08.asm', '4CE4', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4CE7', 'shl ax, 1'),
    ('seg_1B55_08.asm', '4CE9', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4CEB', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_1B55_08.asm', '4CF0', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_08.asm', '4CF4', 'add di, ax'),
    ('seg_1B55_08.asm', '4CF6', 'add di, dx'),
    ('seg_1B55_08.asm', '4CF8', 'add di, 0xff5e'),
    ('seg_1B55_08.asm', '4CFC', 'push es'),
    ('seg_1B55_08.asm', '4CFD', 'push di'),
    ('seg_1B55_08.asm', '4CFE', 'push 0x70'),
    ('seg_1B55_08.asm', '4D00', 'push word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4D03', 'call far 24BC:034B'),
    ('seg_1B55_08.asm', '4D08', 'leave'),
    ('seg_1B55_08.asm', '4D09', 'retf 6'),
    ('seg_1B55_08.asm', '4E0C', 'enter 8, 0'),
    ('seg_1B55_08.asm', '4E10', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4E13', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4E16', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4E1A', 'add di, ax'),
    ('seg_1B55_08.asm', '4E1C', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_08.asm', '4E1F', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_08.asm', '4E22', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1B55_08.asm', '4E27', 'jae 0x4e5d'),
    ('seg_1B55_08.asm', '4E29', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4E2D', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E2F', 'dec ax'),
    ('seg_1B55_08.asm', '4E30', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4E33', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_08.asm', '4E37', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E39', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4E3B', 'mov ax, 0x12'),
    ('seg_1B55_08.asm', '4E3E', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4E40', 'mov si, ax'),
    ('seg_1B55_08.asm', '4E42', 'shl ax, 1'),
    ('seg_1B55_08.asm', '4E44', 'add ax, si'),
    ('seg_1B55_08.asm', '4E46', 'sub word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4E49', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4E4C', 'cdq'),
    ('seg_1B55_08.asm', '4E4D', 'push dx'),
    ('seg_1B55_08.asm', '4E4E', 'push ax'),
    ('seg_1B55_08.asm', '4E4F', 'push 0'),
    ('seg_1B55_08.asm', '4E51', 'push 0'),
    ('seg_1B55_08.asm', '4E53', 'call far 24BC:04C0'),
    ('seg_1B55_08.asm', '4E58', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4E5B', 'jmp 0x4e7a'),
    ('seg_1B55_08.asm', '4E5D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_08.asm', '4E60', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1B55_08.asm', '4E64', 'shr al, 1'),
    ('seg_1B55_08.asm', '4E66', 'mov al, 0'),
    ('seg_1B55_08.asm', '4E68', 'jae 0x4e6b'),
    ('seg_1B55_08.asm', '4E6A', 'inc ax'),
    ('seg_1B55_08.asm', '4E6B', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E6D', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4E6F', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4E73', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E75', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4E77', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4E7A', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_08.asm', '4E7D', 'leave'),
    ('seg_1B55_08.asm', '4E7E', 'retf 2'),
    ('seg_1B55_08.asm', '4EBF', 'enter 8, 0'),
    ('seg_1B55_08.asm', '4EC3', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4EC6', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4EC9', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4ECD', 'add di, ax'),
    ('seg_1B55_08.asm', '4ECF', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4ED3', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4ED5', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4ED7', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1B55_08.asm', '4EDB', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4EDD', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4EDF', 'cdq'),
    ('seg_1B55_08.asm', '4EE0', 'mov cx, 8'),
    ('seg_1B55_08.asm', '4EE3', 'idiv cx'),
    ('seg_1B55_08.asm', '4EE5', 'xchg dx, ax'),
    ('seg_1B55_08.asm', '4EE6', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4EE9', 'cmp byte ptr es:[di + 1], 0x15'),
    ('seg_1B55_08.asm', '4EEE', 'jae 0x4ef8'),
    ('seg_1B55_08.asm', '4EF0', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4EF3', 'shr ax, 1'),
    ('seg_1B55_08.asm', '4EF5', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4EF8', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4EFB', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_08.asm', '4EFE', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_08.asm', '4F01', 'leave'),
    ('seg_1B55_08.asm', '4F02', 'retf 2'),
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


# ---------------------------------------------------------------- the screenshots

SIZE = (720, 400)               # 80 x 25 cells of 9 x 16 pixels
PANEL = (0, 40, 0)              # the background of a cell with the attribute of the panel
ATTRS = {0x70: (170, 170, 170), 0x40: (170, 0, 0)}      # the backgrounds of the two attributes 8D6F paints
BARS = {   # name: (row, first column, the cells after it that may belong to the bar)
    'confidence': (6, 14, 16), 'fitness': (7, 14, 16), 'energy': (8, 14, 16), 'hardness': (9, 14, 16), 'leadership': (7, 42, 8), 'rating': (23, 10, 16),
}


def cell_bg(im, col, row):
    """The background of the cell (row, col), 1-based: the pixel at its top left corner, which no glyph covers."""
    return im.getpixel((9 * (col - 1), 16 * (row - 1)))


def bar_of(im, row, col, track):
    """(n, attribute, ok): the run of coloured cells from the cell (row, col); ok when no other cell of the row's track and the five after it is coloured."""
    run, attr = 0, None
    while run < track and cell_bg(im, col + run, row) != PANEL:
        bg = cell_bg(im, col + run, row)
        found = [a for a, rgb in ATTRS.items() if rgb == bg]
        if not found or (attr is not None and found[0] != attr):
            return (run, attr, False)
        attr = found[0]
        run += 1
    others = sum(cell_bg(im, col + k, row) != PANEL for k in range(run, track + 5))
    return (run, attr, others == 0)


def measured(im):
    if im.size != SIZE:
        raise ValueError(f'a screenshot is {SIZE}, not {im.size}')
    return {k: bar_of(im, *geo) for k, geo in BARS.items()}


# ---------------------------------------------------------------- the model: the bars 8D6F paints

def paint(n, attr):
    return (n, attr if n else None)


def bars(rec):
    """24BC:034B(cell, attribute, n) for each bar, as (n, attribute) with n = 0 for no bar.
    confidence: (p15[6] + 1) div 2 when p15[6] < 0x20 (9019); fitness: a red (0x40) min(p15[0xE], 16) when p15[8] = 0, else (p15[7] + 1) div 2 (9044); energy: (p15[8] + 1) div 2 (9097);
    hardness: the byte 4E0C (90B8); leadership: 4EBF * 10 >> 3 (92E1); rating: the index r of the word, none for "Can't play" and "too young to tell" (4C4A)."""
    p8, p15 = rec['p8'], rec['p15']
    out = {'confidence': paint((p15[6] + 1) // 2 if T216.s8(p15[6]) < 0x20 else 0, 0x70)}
    out['fitness'] = paint(min(p15[0xE], 16), 0x40) if p15[8] == 0 else paint((p15[7] + 1) // 2, 0x70)
    out['energy'] = paint((p15[8] + 1) // 2, 0x70)
    out['hardness'] = paint(T215.hardness(p8), 0x70)
    out['leadership'] = paint((T215.leadership(p8) * 10 & 0xFFFF) >> 3, 0x70)
    kind, r = T216.rating_kind(rec)
    out['rating'] = paint(r if kind == 'word' else 0, 0x70)
    return out


# ---------------------------------------------------------------- the oracle: T50's six

def t50_measure(step):
    return measured(Image.open(T50 / f'step-{step:04d}.png').convert('RGB'))


def replay_players(players):
    """The record's decoded players: the names whose modelled bars differ from the bars measured on T50's screenshots, with the bars that differ."""
    bad = []
    for p in players:
        got, want = bars(p['rec']), t50_measure(p['step'])
        diff = [k for k in BARS if got[k] != (want[k][0], want[k][1]) or not want[k][2]]
        if diff:
            bad.append((p['name'], diff))
    return bad


# ---------------------------------------------------------------- the oracle: every committed panel with a screenshot

def corpus_bars():
    """Every distinct (panel text, bars) of the committed screens that have both: (rows 2 ... 12, rows 13 ... 24, the measured bars)."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'Games remaining' not in raw:
            continue
        d = json.loads(raw)
        pair = T216.full_panel_of(d.get('text', '')) if isinstance(d, dict) else None
        png = f.parent / d['screenshot'] if pair and d.get('screenshot') else None
        if not png or not png.exists():
            continue
        m = measured(Image.open(png).convert('RGB'))
        seen.setdefault(('\n'.join(pair[0] + pair[1]), tuple(m[k] for k in BARS)), (pair[0], pair[1], m))
    return [seen[k] for k in sorted(seen)]


def word_at(line, col):
    """The word the panel writes from (row, col): up to the first square of the track, two spaces or the frame."""
    s = line[col - 1:col + 19]
    for stop in ('■', '  ', '│'):
        if stop in s:
            s = s[:s.index(stop)]
    return s.rstrip()


def allowed(word, table, lo, hi, f):
    return {f(b) for b in range(lo, hi) if T215.word(DS[table + b]) == word}


def invariants(panels):
    """Each bar against the word it sits on: the lengths the word's table allows. Returns (counts, violations)."""
    counts, bad = {}, []

    def count(k):
        counts[k] = counts.get(k, 0) + 1

    def fail(kind, upper):
        bad.append((kind, upper[0].strip()))
    zero_energy = T215.word(DS[0x93C2])
    for upper, lower, m in panels:
        if T215.header_of(upper) is None:
            count('empty')
            if any(m[k][0] for k in BARS):
                fail('a bar on the empty panel', upper)
            continue
        count('panels')
        rows = upper + lower
        row = lambda n: rows[n - 2]
        for k in BARS:
            if not m[k][2]:
                fail(f'the {k} bar is not a run from its word', upper)
            if m[k][0]:
                count('bar_' + k)
        w = {k: word_at(row(BARS[k][0]), BARS[k][1]) for k in BARS}
        conf = allowed(w['confidence'], 0x935B, 0, 32, lambda b: (b + 1) // 2) | ({0} if T215.word(DS[0x935B + 32]) == w['confidence'] else set())
        if m['confidence'][0] not in conf:
            fail('the confidence bar against its word', upper)
        if m['energy'][0] not in allowed(w['energy'], 0x93C2, 0, 34, lambda b: (b + 1) // 2):
            fail('the energy bar against its word', upper)
        if w['energy'] == zero_energy:
            count('injured')
            if m['fitness'][1] != 0x40:
                fail('the injured fitness bar is not red', upper)
        else:
            if m['fitness'][1] == 0x40:
                fail('a red fitness bar on a player who is not injured', upper)
            if m['fitness'][0] not in allowed(w['fitness'], 0x93A0, 0, 34, lambda b: (b + 1) // 2):
                fail('the fitness bar against its word', upper)
        if any(m[k][1] == 0x40 for k in BARS if k != 'fitness'):
            fail('a red bar other than the fitness bar', upper)
        if m['hardness'][0] not in allowed(w['hardness'], 0x937C, 0, 17, lambda b: b):
            fail('the hardness bar against its word', upper)
        if m['leadership'][0] not in allowed(w['leadership'], 0x93E4, 0, 8, lambda b: (b * 10) >> 3):
            fail('the leadership bar against its word', upper)
        if w['rating'] in ("Can't play", 'too young to tell'):
            count('rating_none')
            if m['rating'][0]:
                fail('a rating bar beside a word that has none', upper)
        elif m['rating'][0] not in allowed(w['rating'], 0x938E, 0, 17, lambda i: i):
            fail('the rating bar against its word', upper)
    return counts, bad


# ---------------------------------------------------------------- the oracle: the saves (private)

SUPPLIED, LEAGUE = T216.SUPPLIED, T216.LEAGUE
BRANCHES = {   # label: (the bar it decides, the test on the decoded record): counted where the bar agrees in the save where the test holds
    'confidence_bar': ('confidence', lambda r: T216.s8(r['p15'][6]) < 0x20),
    'confidence_none_from_32': ('confidence', lambda r: T216.s8(r['p15'][6]) >= 0x20),
    'fitness_grey': ('fitness', lambda r: r['p15'][8] != 0),
    'fitness_injured_red': ('fitness', lambda r: r['p15'][8] == 0),
    'fitness_injured_recovery_zero': ('fitness', lambda r: r['p15'][8] == 0 and r['p15'][0xE] == 0),
    'energy_bar': ('energy', lambda r: r['p15'][8] != 0),
    'energy_none': ('energy', lambda r: r['p15'][8] == 0),
    'hardness_below_18': ('hardness', lambda r: r['p8'][1] < 18),
    'hardness_from_18': ('hardness', lambda r: r['p8'][1] >= 18),
    'leadership_none': ('leadership', lambda r: bars(r)['leadership'][0] == 0),
    'leadership_bar': ('leadership', lambda r: bars(r)['leadership'][0] > 0),
    'rating_bar': ('rating', lambda r: T216.rating_kind(r)[0] == 'word'),
    'rating_none_cant_play': ('rating', lambda r: T216.rating_kind(r)[0] == 'cant'),
    'rating_none_too_young': ('rating', lambda r: T216.rating_kind(r)[0] == 'young'),
}


def survey(panels, saves, league):
    """Each panel's player is looked up (name, age, club) in every save; the model's bars are compared with the measured ones, bar by bar, and the branches counted where their bar agrees."""
    indexes = {name: T215.index_of(img, league) for name, img in saves.items()}
    counts = {k: 0 for k in BARS}
    witness = {k: 0 for k in BRANCHES}
    out = {'panels': len(panels), 'no_header': 0, 'unresolved': 0, 'resolved': 0, 'exact': 0, 'bars': counts, 'witness': witness}
    for upper, lower, m in panels:
        key = T215.header_of(upper)
        if key is None:
            out['no_header'] += 1
            continue
        verdicts, seen, exact = {}, set(), False
        for name, img in saves.items():
            ids = indexes[name].get(key, [])
            if len(ids) != 1:
                continue
            rec = T216.record_of(img, league, ids[0])
            got = bars(rec)
            verdicts[name] = {k: got[k] == (m[k][0], m[k][1]) for k in BARS}
            exact = exact or all(verdicts[name].values())
            seen.update(label for label, (bar, test) in BRANCHES.items() if verdicts[name][bar] and test(rec))
        if not verdicts:
            out['unresolved'] += 1
            continue
        out['resolved'] += 1
        for k in BARS:
            counts[k] += any(v[k] for v in verdicts.values())
        for label in seen:
            witness[label] += 1
        out['exact'] += exact
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T217 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T217 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    players = json.loads(T216.RECORD.read_text())['counts']['players']
    bad = replay_players(players)
    if bad:
        raise SystemExit(f'T217 FAILED: the modelled bars differ from the bars measured on T50\'s screenshots: {bad}')
    t50 = {p['name']: {k: list(v[:2]) for k, v in t50_measure(p['step']).items()} for p in players}
    print(f'T217 players ok: the model\'s {len(BARS)} bars of each of the {len(players)} players of T50 are the bars measured on their screenshots ({len(BARS) * len(players)} of {len(BARS) * len(players)})')
    panels = corpus_bars()
    counts, bad = invariants(panels)
    if bad:
        raise SystemExit(f'T217 FAILED: the committed screenshots contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T217 panels ok: {len(panels)} distinct committed panel screenshots, every bar agrees with its word; {counts}')
    out = {'t50': t50, 'invariants': counts}
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if want['t50'] != t50 or want['invariants'] != counts:
            raise SystemExit('T217 FAILED: differs from the record')
    if not SUPPLIED.exists():
        print('T217 saves skipped: no .cache (rule 14)')
    else:
        save, league = SUPPLIED.read_bytes(), LEAGUE.read_bytes()
        saves, _ = T215.load_saves()
        sv = survey(panels, saves, league)
        out['survey'] = sv
        print(f"T217 corpus ok: {sv['panels']} distinct panels, {sv['resolved']} resolved in the ten saves, {sv['exact']} agree on all six bars; the bars: {sv['bars']}; the rules' branches witnessed: {sv['witness']}")
        out['save'] = hashlib.sha256(save).hexdigest()
        if RECORD.exists() and any(want[k] != out[k] for k in out):
            raise SystemExit('T217 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if 'survey' not in out:
            raise SystemExit('--record needs .cache')
        RECORD.write_text(json.dumps({'task': 'T217', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
