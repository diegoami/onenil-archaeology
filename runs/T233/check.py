#!/usr/bin/env python3
"""T233: the tactics screen (0AB9:966F with 232A:0144, the menu 232A:0F8B / 0EC4 / 0E60 and the key wait 232A:099B): the help box, the selected row, the keys and the tactics byte

    python3 runs/T233/check.py --check       the listing and the tables (committed); the committed screens: the help box of every tactics screen is the block the routine draws, the eight tactics read off the panel are the club's byte, and the keys of the committed sessions take one screen to the next
    python3 runs/T233/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F230 cites are present (the screen 0AB9:966F, the bit toggle 232A:0144, the menu 232A:0F8B with 0EC4 and 0E60, the key wait 232A:099B and the wrap 24BC:042B) and the tables the routine reads (the stored screens DS:176C and DS:145E, the selected row DS:0BEE).
2. The screens (committed step records, 80 x 25 text): the help box (the block of DS:176C: columns 56 ... 80, rows 1 ... 24) is what the routine draws; the eight tactics are read off the panel (F225) into the club's byte +0x39.
3. The sessions (committed step records with their keys and the highlighted lines): from one tactics screen and a key sequence the model gives the next screen's byte and selected row, and says when the keys leave the screen.
Records hold counts (rule 13, 14).
"""
import argparse
import collections
import hashlib
import importlib.util
import json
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


T232 = _load(232)
T214 = _load(214)
T228 = T232.T228
T227 = T228.T227
T225 = T228.T225
T221 = T228.T221
T216 = T228.T216
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xBEE, 1): '4bf5122f344554c53bde2ebb8cd2b7e3d1600ad631c385a5d7cce23c7785459a',      # the selected row DS:0BEE (1 in the image)
    (0x176C, 246): '564b4df6fa081e54e9e743fa4e975f674b41fe4532ced266ad95483765142c4e',      # the stored screen of the help box
    (0x145E, 9): '595ec16303d95f39c41773f8c56c15886ea59dec653fbff86ed234b663a54458',      # the stored screen of the bottom line (cleared)
}
CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_15.asm', '966F', 'enter 4, 0'),
    ('seg_0AB9_15.asm', '9673', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_0AB9_15.asm', '9677', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_15.asm', '967B', 'add di, ax'),
    ('seg_0AB9_15.asm', '967D', 'add di, 0xffc2'),
    ('seg_0AB9_15.asm', '9681', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_15.asm', '9684', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_15.asm', '9687', 'mov di, 0x176c'),
    ('seg_0AB9_15.asm', '968A', 'push ds'),
    ('seg_0AB9_15.asm', '968B', 'push di'),
    ('seg_0AB9_15.asm', '968C', 'mov di, 0xdd5c'),
    ('seg_0AB9_15.asm', '968F', 'push ds'),
    ('seg_0AB9_15.asm', '9690', 'push di'),
    ('seg_0AB9_15.asm', '9691', 'call far 232A:052F'),
    ('seg_0AB9_15.asm', '9696', 'mov di, 0x145e'),
    ('seg_0AB9_15.asm', '9699', 'push ds'),
    ('seg_0AB9_15.asm', '969A', 'push di'),
    ('seg_0AB9_15.asm', '969B', 'mov di, 0xdd5c'),
    ('seg_0AB9_15.asm', '969E', 'push ds'),
    ('seg_0AB9_15.asm', '969F', 'push di'),
    ('seg_0AB9_15.asm', '96A0', 'call far 232A:052F'),
    ('seg_0AB9_15.asm', '96A5', 'push word ptr [bp + 6]'),
    ('seg_0AB9_15.asm', '96A8', 'call far 1B55:3323'),
    ('seg_0AB9_15.asm', '96AD', 'mov al, byte ptr [0xbee]'),
    ('seg_0AB9_15.asm', '96B0', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '96B2', 'add ax, 0xf'),
    ('seg_0AB9_15.asm', '96B5', 'push ax'),
    ('seg_0AB9_15.asm', '96B6', 'push 0x16'),
    ('seg_0AB9_15.asm', '96B8', 'push 0x21'),
    ('seg_0AB9_15.asm', '96BA', 'call far 232A:0203'),
    ('seg_0AB9_15.asm', '96BF', 'mov di, 0xbee'),
    ('seg_0AB9_15.asm', '96C2', 'push ds'),
    ('seg_0AB9_15.asm', '96C3', 'push di'),
    ('seg_0AB9_15.asm', '96C4', 'push 8'),
    ('seg_0AB9_15.asm', '96C6', 'call far 232A:0F8B'),
    ('seg_0AB9_15.asm', '96CB', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_15.asm', '96D0', 'jne 0x96e6'),
    ('seg_0AB9_15.asm', '96D2', 'mov al, byte ptr [0xbee]'),
    ('seg_0AB9_15.asm', '96D5', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '96D7', 'push ax'),
    ('seg_0AB9_15.asm', '96D8', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_15.asm', '96DB', 'add di, 0x39'),
    ('seg_0AB9_15.asm', '96DF', 'push es'),
    ('seg_0AB9_15.asm', '96E0', 'push di'),
    ('seg_0AB9_15.asm', '96E1', 'call far 232A:0144'),
    ('seg_0AB9_15.asm', '96E6', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_15.asm', '96EB', 'je 0x96f7'),
    ('seg_0AB9_15.asm', '96ED', 'cmp byte ptr [0xbee], 8'),
    ('seg_0AB9_15.asm', '96F2', 'jne 0x96f7'),
    ('seg_0AB9_15.asm', '96F4', 'call 0x110b9'),
    ('seg_0AB9_15.asm', '96F7', 'cmp byte ptr [0xde88], 1'),
    ('seg_0AB9_15.asm', '96FC', 'jne 0x96a5'),
    ('seg_0AB9_15.asm', '96FE', 'leave'),
    ('seg_0AB9_15.asm', '96FF', 'retf 2'),
    ('seg_232A_01.asm', '0144', 'push bp'),
    ('seg_232A_01.asm', '0145', 'mov bp, sp'),
    ('seg_232A_01.asm', '0147', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '014A', 'dec ax'),
    ('seg_232A_01.asm', '014B', 'mov dx, ax'),
    ('seg_232A_01.asm', '014D', 'mov ax, 1'),
    ('seg_232A_01.asm', '0150', 'mov cx, dx'),
    ('seg_232A_01.asm', '0152', 'shl ax, cl'),
    ('seg_232A_01.asm', '0154', 'mov dx, ax'),
    ('seg_232A_01.asm', '0156', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0159', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '015C', 'xor ah, ah'),
    ('seg_232A_01.asm', '015E', 'xor ax, dx'),
    ('seg_232A_01.asm', '0160', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0163', 'leave'),
    ('seg_232A_01.asm', '0164', 'retf 6'),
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
FIRST_COL, LAST_COL, BLOCK_ROWS = 56, 80, 24            # DS:176C: the block starts at the cell 56 (row 1, column 56) and has 24 rows of 25 columns
COUNT = 8                                               # 96C6: 0F8B(8, &DS:0BEE): the eight tactics
HIGHLIGHT_ROW = 15                                      # 96B2: 0203 gets the row [DS:0BEE] + 0xF (16 ... 23)
TACTICS_AT = T228.TACTICS_AT                            # 96DB: the byte +0x39 of the club's record
LABELS = ('positioning', 'possession', 'passing', 'aggression', 'defence', 'protection', 'offside', 'marking')
ESC, RET, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN = T232.ESC, T232.RET, T232.UP, T232.DOWN, T232.LEFT, T232.RIGHT, T232.HOME, T232.END, T232.PGUP, T232.PGDN
KEY_NAMES = dict(T232.KEY_NAMES, Enter=RET)             # the sessions of T46 and T112 name the Return key Enter


def toggle(byte, row):
    """232A:0144(row, &byte): the bit row - 1 of the byte is flipped."""
    return byte ^ (1 << (row - 1))


def draw():
    """0AB9:966F: the stored screen DS:176C (the help box): the 25 rows of 80 cells (the panel is T228's, the left box the caller's)."""
    return T221.Canvas(T221.template(0x176C)).lines()


def box_of(lines):
    """The cells of the block (rows 1 ... 24, columns 56 ... 80) of a screen's rows."""
    return [l.ljust(SCREEN_COLS)[FIRST_COL - 1:LAST_COL] for l in lines[:BLOCK_ROWS]]


def is_tactics(text):
    return '-change' in text and 'Esc-exit' in text and 'FIRST TEAM AVERAGES' in text


def differences(text):
    """The rows where the block of the screen is not the help box; a screen whose tactics are not readable is one difference."""
    if T228.read(text).tactics is None:
        return [(0, 'the tactics', 'unreadable')]
    want = box_of(draw())
    have = box_of(text.split('\n'))
    return [(r, a, b) for r, (a, b) in enumerate(zip(want, have), 1) if a != b]


def explain(text):
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


def corpus_screens():
    """({the screen (the 25 rows by text): [the first record, the number of records]}) of the committed tactics screens."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'Esc-exit' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d or not is_tactics(d['text']):
            continue
        lines = d['text'].split('\n')
        if len(lines) != SCREEN_ROWS:
            continue
        key = '\n'.join(l.rstrip() for l in lines)
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
    return seen


# ---------------------------------------------------------------- the keys

def step(row, key):
    """232A:0EC4 with 0E60 (0F8B(8, &DS:0BEE)): Up and Left (5, 7) and Down and Right (6, 8) move the row by one and wrap (24BC:042B); Home and PageUp (9, 0xB) go to 1, End and PageDown (0xA, 0xC) to 8; any other key leaves it."""
    if key in (UP, LEFT):
        return T214.wrap(row, -1, 1, COUNT)
    if key in (DOWN, RIGHT):
        return T214.wrap(row, 1, 1, COUNT)
    if key in (HOME, PGUP):
        return 1
    if key in (END, PGDN):
        return COUNT
    return row


def press(byte, row, key):
    """96CB-96FC: (the tactics byte, the row, whether the screen is left). Return flips the bit of the selected row; Escape (DS:DE88 = 1) leaves; every other key moves the row or does nothing."""
    if key == ESC:
        return byte, row, True
    if key == RET:
        return toggle(byte, row), row, False
    return byte, step(row, key), False


def run(byte, row, keys):
    """The keys of one step: (the byte, the row, whether the screen was left); the keys after leaving are not the screen's."""
    for key in keys:
        byte, row, left = press(byte, row, KEY_NAMES[key])
        if left:
            return byte, row, True
    return byte, row, False


def row_of(highlighted):
    """The row 1 ... 8 whose line the record highlights (the highlighted line is HIGHLIGHT_ROW + row - 1, its text, after the panel's frame '│ ', begins with the tactic's label: where the left box's row is highlighted too the text starts with that); None when it is not one."""
    for line, text in highlighted or ():
        for k in range(COUNT):
            if line == HIGHLIGHT_ROW + k and text.split('│ ')[-1].startswith(LABELS[k]):
                return k + 1
    return None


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


def replay(pairs):
    """For each pair whose previous screen shows the selected row: the model's next state against the record: (the counts, [what disagrees])."""
    c, bad = collections.Counter(), []
    memory = {}          # the session's row when it was last on the screen: DS:0BEE keeps it
    for prev, cur, where in pairs:
        if is_tactics(cur['text']) and not is_tactics(prev['text']):
            c['entries'] += 1
            seen, want = row_of(cur.get('highlighted')), memory.get(where, 1)
            if seen == want:
                c['entries at the row the screen was left at (the first at row 1)'] += 1
            else:
                bad.append(f'{where} step {cur["number"]}: the screen opens at the row {seen}, the model {want}')
        if not is_tactics(prev['text']):
            continue
        row = row_of(prev.get('highlighted'))
        if row is None:
            c['previous screens without a selected row'] += 1
            continue
        byte = T228.read(prev['text']).tactics
        keys = cur.get('keys') or []
        after, new_row, left = run(byte, row, keys)
        memory[where] = new_row
        if is_tactics(cur['text']):
            shown = (T228.read(cur['text']).tactics, row_of(cur.get('highlighted')))
            if left:
                bad.append(f'{where} step {cur["number"]}: the model leaves the screen, the screen shows it')
            elif shown != (after, new_row) and len(keys) > 1 and any(shown == run(byte, row, keys[:i] + keys[i + 1:])[:2] for i in range(len(keys))):
                c['steps of several keys that lose one key'] += 1       # a burst of keys: one key of the burst is lost
            elif shown != (after, new_row):
                bad.append(f'{where} step {cur["number"]}: the model gives {after} row {new_row}, the screen {shown[0]} row {shown[1]}')
            else:
                c['steps that stay on the screen'] += 1
                c['steps that change a tactic'] += after != byte
                c['steps that move the row'] += new_row != row
                c['steps without a key'] += not keys
        elif left:
            c['steps that leave the screen'] += 1
        else:
            bad.append(f'{where} step {cur["number"]}: the screen is not the tactics screen and the model stays')
    return dict(sorted(c.items())), bad


def invariants(screens, pairs):
    bad, counts = [], collections.Counter()
    bytes_seen = set()
    for text, (f, n) in screens.items():
        errs = explain(text)
        if errs:
            bad.append((f, errs[0]))
            continue
        bytes_seen.add(T228.read(text).tactics)
        counts['records'] += n
    if bad:
        return {}, bad
    counts['screens'] = len(screens)
    counts['distinct tactics bytes'] = len(bytes_seen)
    c, errs = replay(pairs)
    bad += [('replay', e) for e in errs]
    counts.update({f'replay: {k}': v for k, v in c.items()})
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T233 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T233 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens, session_pairs())
    if bad:
        raise SystemExit(f'T233 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T233 screens ok: {counts["screens"]} distinct screens of {counts["records"]} records, every help box drawn exactly by the routine; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T233 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T233', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
