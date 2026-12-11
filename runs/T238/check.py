#!/usr/bin/env python3
"""T238: the number-of-players prompt of a new game (1B55:0BA1 with the chooser 232A:0F8B, 0EC4, 0E60 and the box DS:7B96): the screen, the keys and the count it stores, against the committed sessions.

    python3 runs/T238/check.py --check       the listing and the tables (committed); the committed sessions: every players-box screen is the model's drawing of the choice its keys give, the highlighted cell is the choice, and the choice is the number of manager prompts that follow
    python3 runs/T238/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F235 cites are present (the prompt, the chooser and its wrap, the box routines it calls) and the tables it reads (the stored screens DS:7B96 and DS:6AE8, the selection, the two bar columns and the two texts DS:0F04 ...).
2. The sessions (committed step records under runs/T42, T43, T44, 80 x 25 text): the first box screen follows the season list with ONE selected; the keys of the steps that follow move the choice as the chooser says; every box screen and its highlighted cell are the model's; the Return that ends the box stores the choice, which is the number of managers' names the session then asks for.
Records hold counts (rule 13, 14).
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import re
import struct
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


T234 = _load(234)
T236 = _load(236)
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xf04, 12): '266cc73014021b46f63dc0dd47f8d98cc59d24220a50d5dac3dafa7c2d905a37',      # the choice, the two bar columns and the texts ONE and TWO (1B55:0BA1)
    (0x7b96, 231): 'f5b4c9b170f3ff128fb7804ea1af4469cfbf76f361edb5ff12a129d8197def83',      # the stored screen of the players box (1B55:0BA1)
    (0x6ae8, 297): '7846051309fd7dca22b218a2fa1f8aff89c59af645e330ce690b6bab6b89047f',      # the stored title screen (1B55:0CF2)
}
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_02.asm', '0BA1', 'enter 4, 0'),
    ('seg_1B55_02.asm', '0BA5', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_02.asm', '0BA9', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_02.asm', '0BAC', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_02.asm', '0BAF', 'mov di, 0x7b96'),
    ('seg_1B55_02.asm', '0BB2', 'push ds'),
    ('seg_1B55_02.asm', '0BB3', 'push di'),
    ('seg_1B55_02.asm', '0BB4', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0BB7', 'push ds'),
    ('seg_1B55_02.asm', '0BB8', 'push di'),
    ('seg_1B55_02.asm', '0BB9', 'call far 232A:052F'),
    ('seg_1B55_02.asm', '0BBE', 'push 5'),
    ('seg_1B55_02.asm', '0BC0', 'cmp byte ptr [0xf04], 2'),
    ('seg_1B55_02.asm', '0BC5', 'mov al, 0'),
    ('seg_1B55_02.asm', '0BC7', 'jne 0xbca'),
    ('seg_1B55_02.asm', '0BC9', 'inc ax'),
    ('seg_1B55_02.asm', '0BCA', 'cwde'),
    ('seg_1B55_02.asm', '0BCB', 'mov di, ax'),
    ('seg_1B55_02.asm', '0BCD', 'shl di, 2'),
    ('seg_1B55_02.asm', '0BD0', 'add di, 0xf08'),
    ('seg_1B55_02.asm', '0BD4', 'push ds'),
    ('seg_1B55_02.asm', '0BD5', 'push di'),
    ('seg_1B55_02.asm', '0BD6', 'push 0x18'),
    ('seg_1B55_02.asm', '0BD8', 'push 0x24'),
    ('seg_1B55_02.asm', '0BDA', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0BDD', 'push ds'),
    ('seg_1B55_02.asm', '0BDE', 'push di'),
    ('seg_1B55_02.asm', '0BDF', 'call far 232A:041B'),
    ('seg_1B55_02.asm', '0BE4', 'push 0x15'),
    ('seg_1B55_02.asm', '0BE6', 'cmp byte ptr [0xf04], 2'),
    ('seg_1B55_02.asm', '0BEB', 'mov al, 0'),
    ('seg_1B55_02.asm', '0BED', 'jne 0xbf0'),
    ('seg_1B55_02.asm', '0BEF', 'inc ax'),
    ('seg_1B55_02.asm', '0BF0', 'cwde'),
    ('seg_1B55_02.asm', '0BF1', 'mov di, ax'),
    ('seg_1B55_02.asm', '0BF3', 'mov al, byte ptr [di + 0xf06]'),
    ('seg_1B55_02.asm', '0BF7', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0BF9', 'push ax'),
    ('seg_1B55_02.asm', '0BFA', 'push 7'),
    ('seg_1B55_02.asm', '0BFC', 'call far 232A:0203'),
    ('seg_1B55_02.asm', '0C01', 'mov di, 0xf04'),
    ('seg_1B55_02.asm', '0C04', 'push ds'),
    ('seg_1B55_02.asm', '0C05', 'push di'),
    ('seg_1B55_02.asm', '0C06', 'push 2'),
    ('seg_1B55_02.asm', '0C08', 'call far 232A:0F8B'),
    ('seg_1B55_02.asm', '0C0D', 'mov al, byte ptr [0xde88]'),
    ('seg_1B55_02.asm', '0C10', 'cmp al, 2'),
    ('seg_1B55_02.asm', '0C12', 'jne 0xc20'),
    ('seg_1B55_02.asm', '0C14', 'mov al, byte ptr [0xf04]'),
    ('seg_1B55_02.asm', '0C17', 'les di, ptr [bp - 4]'),
    ('seg_1B55_02.asm', '0C1A', 'mov byte ptr es:[di + 3], al'),
    ('seg_1B55_02.asm', '0C1E', 'jmp 0xc2b'),
    ('seg_1B55_02.asm', '0C20', 'cmp al, 1'),
    ('seg_1B55_02.asm', '0C22', 'jne 0xc2b'),
    ('seg_1B55_02.asm', '0C24', 'xor ax, ax'),
    ('seg_1B55_02.asm', '0C26', 'call far 26C9:0116'),
    ('seg_1B55_02.asm', '0C2B', 'les di, ptr [bp - 4]'),
    ('seg_1B55_02.asm', '0C2E', 'cmp byte ptr es:[di + 3], 0'),
    ('seg_1B55_02.asm', '0C33', 'jne 0xc38'),
    ('seg_1B55_02.asm', '0C35', 'jmp 0xbaf'),
    ('seg_1B55_02.asm', '0C38', 'leave'),
    ('seg_1B55_02.asm', '0C39', 'ret'),
    ('seg_1B55_02.asm', '0D90', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D94', 'jne 0xd99'),
    ('seg_1B55_02.asm', '0D96', 'call 0xba1'),
    ('seg_1B55_02.asm', '0D99', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_01.asm', '08C1', 'push 0x10'),
    ('seg_1B55_01.asm', '08C3', 'push 0x1a'),
    ('seg_1B55_01.asm', '08C5', 'push 0x3f'),
    ('seg_1B55_01.asm', '08C7', 'push 0xe'),
    ('seg_1B55_01.asm', '08C9', 'push 0x19'),
    ('seg_1B55_01.asm', '08CB', 'mov di, 0xdd5c'),
    ('seg_1B55_01.asm', '08CE', 'push ds'),
    ('seg_1B55_01.asm', '08CF', 'push di'),
    ('seg_1B55_01.asm', '08D0', 'call far 232A:0507'),
    ('seg_1B55_01.asm', '08D5', 'leave'),
    ('seg_1B55_01.asm', '08D6', 'retf 2'),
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
    ('seg_232A_01.asm', '04A1', 'enter 2, 0'),
    ('seg_232A_01.asm', '04A5', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '04A8', 'mov byte ptr [bp - 2], al'),
    ('seg_232A_01.asm', '04AB', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '04AE', 'cmp al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '04B1', 'ja 0x503'),
    ('seg_232A_01.asm', '04B3', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '04B6', 'jmp 0x4bb'),
    ('seg_232A_01.asm', '04B8', 'inc byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04BB', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '04BE', 'xor ah, ah'),
    ('seg_232A_01.asm', '04C0', 'shl ax, 1'),
    ('seg_232A_01.asm', '04C2', 'mov dx, ax'),
    ('seg_232A_01.asm', '04C4', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04C7', 'xor ah, ah'),
    ('seg_232A_01.asm', '04C9', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '04CD', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '04D0', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '04D3', 'add di, ax'),
    ('seg_232A_01.asm', '04D5', 'add di, dx'),
    ('seg_232A_01.asm', '04D7', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '04DB', 'push es'),
    ('seg_232A_01.asm', '04DC', 'push di'),
    ('seg_232A_01.asm', '04DD', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '04E0', 'xor ah, ah'),
    ('seg_232A_01.asm', '04E2', 'mov dx, ax'),
    ('seg_232A_01.asm', '04E4', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '04E7', 'xor ah, ah'),
    ('seg_232A_01.asm', '04E9', 'sub ax, dx'),
    ('seg_232A_01.asm', '04EB', 'inc ax'),
    ('seg_232A_01.asm', '04EC', 'push ax'),
    ('seg_232A_01.asm', '04ED', 'mov ax, word ptr [0xdd64]'),
    ('seg_232A_01.asm', '04F0', 'shl ax, 8'),
    ('seg_232A_01.asm', '04F3', 'add ax, 0x20'),
    ('seg_232A_01.asm', '04F6', 'push ax'),
    ('seg_232A_01.asm', '04F7', 'push cs'),
    ('seg_232A_01.asm', '04F8', 'call 0x26c'),
    ('seg_232A_01.asm', '04FB', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '04FE', 'cmp al, byte ptr [bp - 2]'),
    ('seg_232A_01.asm', '0501', 'jne 0x4b8'),
    ('seg_232A_01.asm', '0503', 'leave'),
    ('seg_232A_01.asm', '0504', 'retf 0xc'),
    ('seg_232A_01.asm', '0507', 'push bp'),
    ('seg_232A_01.asm', '0508', 'mov bp, sp'),
    ('seg_232A_01.asm', '050A', 'mov al, byte ptr [bp + 0x12]'),
    ('seg_232A_01.asm', '050D', 'xor ah, ah'),
    ('seg_232A_01.asm', '050F', 'mov word ptr [0xdd64], ax'),
    ('seg_232A_01.asm', '0512', 'mov al, byte ptr [bp + 0x10]'),
    ('seg_232A_01.asm', '0515', 'push ax'),
    ('seg_232A_01.asm', '0516', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0519', 'push ax'),
    ('seg_232A_01.asm', '051A', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '051D', 'push ax'),
    ('seg_232A_01.asm', '051E', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0521', 'push ax'),
    ('seg_232A_01.asm', '0522', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0525', 'push es'),
    ('seg_232A_01.asm', '0526', 'push di'),
    ('seg_232A_01.asm', '0527', 'push cs'),
    ('seg_232A_01.asm', '0528', 'call 0x4a1'),
    ('seg_232A_01.asm', '052B', 'leave'),
    ('seg_232A_01.asm', '052C', 'retf 0xe'),
    ('seg_232A_01.asm', '052F', 'push bp'),
    ('seg_232A_01.asm', '0530', 'mov bp, sp'),
    ('seg_232A_01.asm', '0532', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0535', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0538', 'push es'),
    ('seg_232A_01.asm', '0539', 'push di'),
    ('seg_232A_01.asm', '053A', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '053D', 'push es'),
    ('seg_232A_01.asm', '053E', 'push di'),
    ('seg_232A_01.asm', '053F', 'call far 24BC:0000'),
    ('seg_232A_01.asm', '0544', 'leave'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_232A_02.asm', '099B', 'push bp'),
    ('seg_232A_02.asm', '099C', 'mov bp, sp'),
    ('seg_232A_02.asm', '099E', 'call far 24BC:0C17'),
    ('seg_232A_02.asm', '09A3', 'cmp byte ptr [0xde88], 0xcd'),
    ('seg_232A_02.asm', '09A8', 'jne 0x9b6'),
    ('seg_232A_02.asm', '09AA', 'push 1'),
    ('seg_232A_02.asm', '09AC', 'push 0x50'),
    ('seg_232A_02.asm', '09AE', 'push 1'),
    ('seg_232A_02.asm', '09B0', 'push 0x18'),
    ('seg_232A_02.asm', '09B2', 'push cs'),
    ('seg_232A_02.asm', '09B3', 'call 0x869'),
    ('seg_232A_02.asm', '09B6', 'cmp byte ptr [0xde88], 0xcd'),
    ('seg_232A_02.asm', '09BB', 'je 0x99e'),
    ('seg_232A_02.asm', '09BD', 'leave'),
    ('seg_232A_02.asm', '09BE', 'retf'),
    ('seg_232A_02.asm', '0E60', 'push bp'),
    ('seg_232A_02.asm', '0E61', 'mov bp, sp'),
    ('seg_232A_02.asm', '0E63', 'mov ax, word ptr [0xde88]'),
    ('seg_232A_02.asm', '0E66', 'cmp ax, 5'),
    ('seg_232A_02.asm', '0E69', 'je 0xe70'),
    ('seg_232A_02.asm', '0E6B', 'cmp ax, 7'),
    ('seg_232A_02.asm', '0E6E', 'jne 0xe7e'),
    ('seg_232A_02.asm', '0E70', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0E73', 'cmp byte ptr es:[di], 1'),
    ('seg_232A_02.asm', '0E77', 'jbe 0xe7c'),
    ('seg_232A_02.asm', '0E79', 'dec byte ptr es:[di]'),
    ('seg_232A_02.asm', '0E7C', 'jmp 0xec0'),
    ('seg_232A_02.asm', '0E7E', 'cmp ax, 6'),
    ('seg_232A_02.asm', '0E81', 'je 0xe88'),
    ('seg_232A_02.asm', '0E83', 'cmp ax, 8'),
    ('seg_232A_02.asm', '0E86', 'jne 0xe9a'),
    ('seg_232A_02.asm', '0E88', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0E8B', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0E8E', 'xor ah, ah'),
    ('seg_232A_02.asm', '0E90', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0E93', 'jge 0xe98'),
    ('seg_232A_02.asm', '0E95', 'inc byte ptr es:[di]'),
    ('seg_232A_02.asm', '0E98', 'jmp 0xec0'),
    ('seg_232A_02.asm', '0E9A', 'cmp ax, 9'),
    ('seg_232A_02.asm', '0E9D', 'je 0xea4'),
    ('seg_232A_02.asm', '0E9F', 'cmp ax, 0xb'),
    ('seg_232A_02.asm', '0EA2', 'jne 0xead'),
    ('seg_232A_02.asm', '0EA4', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0EA7', 'mov byte ptr es:[di], 1'),
    ('seg_232A_02.asm', '0EAB', 'jmp 0xec0'),
    ('seg_232A_02.asm', '0EAD', 'cmp ax, 0xa'),
    ('seg_232A_02.asm', '0EB0', 'je 0xeb7'),
    ('seg_232A_02.asm', '0EB2', 'cmp ax, 0xc'),
    ('seg_232A_02.asm', '0EB5', 'jne 0xec0'),
    ('seg_232A_02.asm', '0EB7', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0EBA', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0EBD', 'mov byte ptr es:[di], al'),
    ('seg_232A_02.asm', '0EC0', 'leave'),
    ('seg_232A_02.asm', '0EC1', 'retf 6'),
    ('seg_232A_02.asm', '0EC4', 'push bp'),
    ('seg_232A_02.asm', '0EC5', 'mov bp, sp'),
    ('seg_232A_02.asm', '0EC7', 'mov ax, word ptr [0xde88]'),
    ('seg_232A_02.asm', '0ECA', 'cmp ax, 5'),
    ('seg_232A_02.asm', '0ECD', 'je 0xed4'),
    ('seg_232A_02.asm', '0ECF', 'cmp ax, 7'),
    ('seg_232A_02.asm', '0ED2', 'jne 0xee8'),
    ('seg_232A_02.asm', '0ED4', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0ED7', 'push es'),
    ('seg_232A_02.asm', '0ED8', 'push di'),
    ('seg_232A_02.asm', '0ED9', 'push 1'),
    ('seg_232A_02.asm', '0EDB', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0EDE', 'push ax'),
    ('seg_232A_02.asm', '0EDF', 'push -1'),
    ('seg_232A_02.asm', '0EE1', 'call far 24BC:048C'),
    ('seg_232A_02.asm', '0EE6', 'jmp 0xf12'),
    ('seg_232A_02.asm', '0EE8', 'cmp ax, 6'),
    ('seg_232A_02.asm', '0EEB', 'je 0xef2'),
    ('seg_232A_02.asm', '0EED', 'cmp ax, 8'),
    ('seg_232A_02.asm', '0EF0', 'jne 0xf06'),
    ('seg_232A_02.asm', '0EF2', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0EF5', 'push es'),
    ('seg_232A_02.asm', '0EF6', 'push di'),
    ('seg_232A_02.asm', '0EF7', 'push 1'),
    ('seg_232A_02.asm', '0EF9', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0EFC', 'push ax'),
    ('seg_232A_02.asm', '0EFD', 'push 1'),
    ('seg_232A_02.asm', '0EFF', 'call far 24BC:048C'),
    ('seg_232A_02.asm', '0F04', 'jmp 0xf12'),
    ('seg_232A_02.asm', '0F06', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F09', 'push es'),
    ('seg_232A_02.asm', '0F0A', 'push di'),
    ('seg_232A_02.asm', '0F0B', 'push word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0F0E', 'push cs'),
    ('seg_232A_02.asm', '0F0F', 'call 0xe60'),
    ('seg_232A_02.asm', '0F12', 'leave'),
    ('seg_232A_02.asm', '0F13', 'retf 6'),
    ('seg_232A_02.asm', '0F8B', 'push bp'),
    ('seg_232A_02.asm', '0F8C', 'mov bp, sp'),
    ('seg_232A_02.asm', '0F8E', 'les di, ptr [0xdd5c]'),
    ('seg_232A_02.asm', '0F92', 'push es'),
    ('seg_232A_02.asm', '0F93', 'push di'),
    ('seg_232A_02.asm', '0F94', 'les di, ptr [0xdd58]'),
    ('seg_232A_02.asm', '0F98', 'push es'),
    ('seg_232A_02.asm', '0F99', 'push di'),
    ('seg_232A_02.asm', '0F9A', 'push 0xfa0'),
    ('seg_232A_02.asm', '0F9D', 'call far 26C9:0A12'),
    ('seg_232A_02.asm', '0FA2', 'push cs'),
    ('seg_232A_02.asm', '0FA3', 'call 0x99b'),
    ('seg_232A_02.asm', '0FA6', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0FA9', 'push es'),
    ('seg_232A_02.asm', '0FAA', 'push di'),
    ('seg_232A_02.asm', '0FAB', 'push word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FAE', 'push cs'),
    ('seg_232A_02.asm', '0FAF', 'call 0xec4'),
    ('seg_232A_02.asm', '0FB2', 'leave'),
    ('seg_232A_02.asm', '0FB3', 'retf 6'),
    ('seg_24BC_01.asm', '042B', 'push bp'),
    ('seg_24BC_01.asm', '042C', 'mov bp, sp'),
    ('seg_24BC_01.asm', '042E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_01.asm', '0432', 'jle 0x45f'),
    ('seg_24BC_01.asm', '0434', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0437', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '043A', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '043D', 'cmp ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0440', 'jg 0x44a'),
    ('seg_24BC_01.asm', '0442', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0445', 'add word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0448', 'jmp 0x45d'),
    ('seg_24BC_01.asm', '044A', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '044D', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '0450', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0453', 'sub ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0456', 'add ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0459', 'dec ax'),
    ('seg_24BC_01.asm', '045A', 'mov word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '045D', 'jmp 0x488'),
    ('seg_24BC_01.asm', '045F', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0462', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '0465', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0468', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '046B', 'jl 0x475'),
    ('seg_24BC_01.asm', '046D', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0470', 'add word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0473', 'jmp 0x488'),
    ('seg_24BC_01.asm', '0475', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0478', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '047B', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '047E', 'add ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0481', 'sub ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0484', 'inc ax'),
    ('seg_24BC_01.asm', '0485', 'mov word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0488', 'leave'),
    ('seg_24BC_01.asm', '0489', 'retf 0xa'),
    ('seg_24BC_01.asm', '048C', 'enter 2, 0'),
    ('seg_24BC_01.asm', '0490', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0493', 'mov al, byte ptr es:[di]'),
    ('seg_24BC_01.asm', '0496', 'xor ah, ah'),
    ('seg_24BC_01.asm', '0498', 'mov word ptr [bp - 2], ax'),
    ('seg_24BC_01.asm', '049B', 'lea di, [bp - 2]'),
    ('seg_24BC_01.asm', '049E', 'push ss'),
    ('seg_24BC_01.asm', '049F', 'push di'),
    ('seg_24BC_01.asm', '04A0', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04A3', 'xor ah, ah'),
    ('seg_24BC_01.asm', '04A5', 'push ax'),
    ('seg_24BC_01.asm', '04A6', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04A9', 'xor ah, ah'),
    ('seg_24BC_01.asm', '04AB', 'push ax'),
    ('seg_24BC_01.asm', '04AC', 'push word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04AF', 'push cs'),
    ('seg_24BC_01.asm', '04B0', 'call 0x42b'),
    ('seg_24BC_01.asm', '04B3', 'mov al, byte ptr [bp - 2]'),
    ('seg_24BC_01.asm', '04B6', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04B9', 'mov byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '04BC', 'leave'),
    ('seg_24BC_01.asm', '04BD', 'retf 0xa'),
    ('seg_26C9_02.asm', '0A12', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0A14', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0A16', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0A1A', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0A1E', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0A22', 'cld'),
    ('seg_26C9_02.asm', '0A23', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0A25', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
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
CHOICES = 2                                     # 0C06: 232A:0F8B(&DS:0F04, 2)
FIRST_SEL = DS[0xF04]                           # DS:0F04: the choice the box opens at (a static variable: the box opens at the choice it was last left at)
BAR_ROW, BAR_WIDTH = 20, 7                      # 0BE4 ... 0BFC: 232A:0203(row 0x15, column DS:0F06 + k, width 7): the 0-based row of the bar
BAR_COLS = (DS[0xF06], DS[0xF07])               # DS:0F06, DS:0F07: the 1-based columns of the bars of ONE and TWO
TEXT_ROW, TEXT_COL = 23, 35                     # 0BD6, 0BD8: 232A:041B(.., row 0x18, column 0x24, ..): the 0-based row and cell of the text
TEXT_ATTR, BAR_ATTR = 5, 0x70                   # 0BBE, 0225 (232A:0203): the attributes
LEFT, RIGHT, UP, DOWN, HOME, END, PGUP, PGDN, RETURN, ESCAPE = 7, 8, 5, 6, 9, 0xA, 0xB, 0xC, 2, 1


def pstr(addr):
    return bytes(DS[addr + 1 + i] for i in range(DS[addr])).decode('latin1')


LABELS = (pstr(0xF08), pstr(0xF0C))             # DS:0F08, DS:0F0C: the two texts, 4 bytes each


def step(value, delta, low=1, high=CHOICES):
    """24BC:042B: the value moved by one (delta is 1 or -1), wrapping from one end to the other."""
    moved = value + delta
    return low if moved > high else high if moved < low else moved


class Players:
    def __init__(self, sel=FIRST_SEL):
        self.sel = sel

    def press(self, code):
        """232A:0EC4 and 0E60: Left and Up (7, 5) and Right and Down (8, 6) move by one and wrap; Home and PageUp (9, 0xB) choose the first, End and PageDown (0xA, 0xC) the last. 1B55:0BA1: the code 2 ends the box with the choice stored, the code 1 leaves the program; any other key draws the box again. Returns 'store', 'exit' or None."""
        if code in (UP, LEFT):
            self.sel = step(self.sel, -1)
        elif code in (DOWN, RIGHT):
            self.sel = step(self.sel, 1)
        elif code in (HOME, PGUP):
            self.sel = 1
        elif code in (END, PGDN):
            self.sel = CHOICES
        elif code == RETURN:
            return 'store'
        elif code == ESCAPE:
            return 'exit'
        return None

    def index(self):
        """0BC0 ... 0BCA, 0BE6 ... 0BF0: 1 when the choice is 2, else 0."""
        return 1 if self.sel == 2 else 0


def template_rows():
    return [r.ljust(SCREEN_COLS) for r in T236.stored(0x6AE8)]


def screen(box):
    """1B55:0BA1's drawing: the title (DS:6AE8), the stored box DS:7B96 over it, the text of the choice over the cells 36 ... 38 of the last row of the box."""
    lines = [list(r) for r in template_rows()]
    for r, row in enumerate(T236.stored(0x7B96)):
        for c, ch in enumerate(row):
            if ch != ' ':
                lines[r][c] = ch
    for i, ch in enumerate(LABELS[box.index()]):
        lines[TEXT_ROW][TEXT_COL + i] = ch
    return [''.join(r).rstrip() for r in lines]


def highlighted(box):
    """0203 over the 7 cells from the column DS:0F06 + k of the row 21: [the 0-based row, the text of the cells]."""
    at = BAR_COLS[box.index()] - 1
    return [[BAR_ROW, screen(box)[BAR_ROW].ljust(SCREEN_COLS)[at:at + BAR_WIDTH].strip()]]


def is_box(lines):
    return len(lines) == SCREEN_ROWS and any('PLEASE SELECT NUMBER OF PLAYERS' in l for l in lines)


def apply_keys(box, keys):
    """The keys of a step, until one ends the box; the end ('store', 'exit') or None."""
    for name in keys:
        done = box.press(T236.code_of(name))
        if done:
            return done
    return None


MENU_ON = re.compile(r'║ (NEXT PLAYER|PLAY NEXT GAME)')


def walk(steps):
    """One session: [{'screens': [(path, the drawing is the model's, the bar is)], 'ended', 'players', 'prompts', 'menu'}]."""
    found, box, current = [], None, None
    for i, (path, st) in enumerate(steps):
        lines = st['text'].split('\n')
        if is_box(lines):
            if box is None:
                box = Players()
                current = {'screens': []}
                found.append(current)
            else:
                if apply_keys(box, st['keys']):
                    current['early'] = True
            current['screens'].append((path, screen(box) == [l.rstrip() for l in lines], st.get('highlighted') == highlighted(box)))
        elif box is not None:
            current['ended'] = apply_keys(box, st['keys'])
            current['players'] = box.sel
            current['prompts'] = sum(1 for p in T236.walk_session(steps) if p['kind'] == 'manager')
            menu = None
            for _, s in steps[i:]:
                m = MENU_ON.search(s['text'])
                if m:
                    menu = m.group(1)
                    break
            current['menu'] = menu
            box = None
    return found


def invariants(sessions_):
    """(the counts, the failures) of the committed sessions: every box screen and its bar are the model's, the box ends with the count the session then acts on."""
    c, bad = collections.Counter(), []
    for folder, steps in sessions_:
        for box in walk(steps):
            c['boxes'] += 1
            for path, drawn, bar in box['screens']:
                c['box screens'] += 1
                c['screens drawn'] += drawn
                c['bars right'] += bar
                if not drawn or not bar:
                    bad.append((path, drawn, bar))
            if box.get('early') or box.get('ended') != 'store':
                bad.append((folder, 'not ended by Return'))
                continue
            c['chosen ' + LABELS[box['players'] - 1]] += 1
            if box['prompts'] == 0:
                c['prompts not shown'] += 1
            elif box['prompts'] != box['players']:
                bad.append((folder, 'prompts', box['prompts'], box['players']))
            else:
                c['prompts of the choice'] += 1
            if box['menu'] is None:
                c['menus not shown'] += 1
            elif (box['menu'] == 'NEXT PLAYER') != (box['players'] == 2):
                bad.append((folder, 'menu', box['menu'], box['players']))
            else:
                c['menus of the choice'] += 1
    return dict(sorted(c.items())), bad


OFF = T216.T189.OFF
COUNT_AT = 3                                    # 0C1A: es:[di + 3] of [DS:D7D2]: the count of the human managers


def saved_counts():
    """(the counts, the failures) of the saved games: the byte +3 of the game state is a count the box can store (1 or 2); ({}, []) without the saved games."""
    states_ = T234.states()
    if not states_:
        return {}, []
    c, bad = collections.Counter(), []
    for name, im, _ in states_:
        n = im.img[OFF['[DS:D7D2]'] + COUNT_AT]
        c['saved games'] += 1
        c[f'saved games of {n} player' + ('s' if n != 1 else '')] += 1
        if n not in (1, 2):
            bad.append((name, n))
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T238 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T238 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    counts, bad = invariants(T236.sessions())
    if bad or not counts:
        raise SystemExit(f'T238 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T238 screens ok: {counts}')
    saved, bad = saved_counts()
    if bad:
        raise SystemExit(f'T238 FAILED: the saved games hold a count the box cannot store: {bad}')
    if saved:
        print(f'T238 saved games ok: {saved}')
    else:
        print('T238 saved games skipped: none under .cache')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T238 FAILED: differs from the record')
    if RECORD.exists() and saved and json.loads(RECORD.read_text())['saved'] != saved:
        raise SystemExit('T238 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not saved:
            raise SystemExit('--record needs the saved games under .cache')
        RECORD.write_text(json.dumps({'task': 'T238', 'counts': counts, 'saved': saved}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
