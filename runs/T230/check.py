#!/usr/bin/env python3
"""T230: the main screen's middle panel, view 1 (1B55:2EFA, called through the dispatcher 1B55:345A): the club's name, strips, country, league, place, stadium capacity, support and squad size, and, on the main screen, its cash and overdraft

    python3 runs/T230/check.py --check       the listing and the tables (committed); the committed screens: every club information panel is the panel the routine draws from the values it shows; then, with .cache, the saved games' clubs draw committed panels and the rules hold for every club of every saved game
    python3 runs/T230/check.py --record      write panel-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F227 cites are present (the routine 1B55:2EFA, the dispatcher 1B55:345A, the club's name 1B55:0F3B, the stadium 1B55:2700, the human test 1B55:0E7A, the cash of a computer club 1B55:357B, the value and the overdraft 1B55:35F5 and 364E with 1B55:265B, the money 1B55:101E with 1B55:0F95, the minimum 24BC:04FA and the decimal 232A:07C9), the string and the tables the routine reads (the stored screens DS:23D8 and DS:2522, the columns of the strips DS:108B, the support words DS:93EC, the countries DS:9A2C, the words DS:8A0C).
2. The screens (committed step records, 80 x 25 text): each distinct panel (rows 1 ... 24, columns 22 ... 55) is read into its values (the club, the country, the league, the place, the capacity, the support, the squad size and, when the second block is drawn, the cash and the overdraft) and drawn again by the routine's drawing: the drawing is the committed panel exactly, the second block is drawn on the main screen (the argument 1 of its two callers) and not on the application screen, and the cash is the money of the left panel (F224) in the same record.
3. The states (private, .cache/saves; rule 14): the clubs of the saved games (their place, squad and league bytes of the record, the stadium and the fans bytes of the club blocks, the chairman's rating) draw committed panels, with the changed readings refused; every club of every saved game obeys the rules.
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
T207 = _load(207)
T227 = T228.T227
T225 = T228.T225
T221 = T228.T221
T216 = T228.T216
T215 = T228.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'panel-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x23D8, 236): '8076f6d516e81ea90ac0035e14c209435e0cc1164b19835c47cee6381628001e',      # the stored screen of the first block
    (0x2522, 143): 'c6e558c2e280c8e3e1377dfba8f5e451b3cd3fef258c99ba90cb1950a930aa74',      # the stored screen of the second block (cash and overdraft)
    (0x108B, 4): '66b75cd9ff6ffaeeb7b8f200ce6b642f583e761225685da444d1a7f4be8749c7',      # the columns of the three strips
    (0x93EC, 12): 'a3d17d6db474ff11297e6761de1e2377789ebbc6254a94808954994b7d2a5b74',      # the word of each support step
    (0x9A2C, 2064): 'f389410dd18202d044f95becb8b20f6cd238bc55b5d6655f1ae76409b7d39fcf',      # the names of the 129 countries, 16 bytes each
    (0x8A0C, 2384): 'd8bf23be83d063ebfcb9fa648ad323386898162e873f50260a4cf970d9e4ba11',      # the words
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',      # the dashed field of 15 cells
}
STRINGS = [   # (file, address, the text): the strings of the code segment, a length byte and its letters
    ('seg_1B55_05.asm', '2EF8', '\x02'),
]
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_05.asm', '2EFA', 'enter 0x106, 0'),
    ('seg_1B55_05.asm', '2EFE', 'imul ax, word ptr [bp + 8], 0x3e'),
    ('seg_1B55_05.asm', '2F02', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_05.asm', '2F06', 'add di, ax'),
    ('seg_1B55_05.asm', '2F08', 'add di, 0xffc2'),
    ('seg_1B55_05.asm', '2F0C', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_05.asm', '2F0F', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_05.asm', '2F12', 'mov di, 0x23d8'),
    ('seg_1B55_05.asm', '2F15', 'push ds'),
    ('seg_1B55_05.asm', '2F16', 'push di'),
    ('seg_1B55_05.asm', '2F17', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '2F1A', 'push ds'),
    ('seg_1B55_05.asm', '2F1B', 'push di'),
    ('seg_1B55_05.asm', '2F1C', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '2F21', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_05.asm', '2F26', 'jmp 0x2f2b'),
    ('seg_1B55_05.asm', '2F28', 'inc word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '2F2B', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '2F2E', 'mov di, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '2F31', 'mov si, di'),
    ('seg_1B55_05.asm', '2F33', 'shl di, 1'),
    ('seg_1B55_05.asm', '2F35', 'add di, si'),
    ('seg_1B55_05.asm', '2F37', 'add di, ax'),
    ('seg_1B55_05.asm', '2F39', 'mov al, byte ptr [di - 0x256e]'),
    ('seg_1B55_05.asm', '2F3D', 'push ax'),
    ('seg_1B55_05.asm', '2F3E', 'mov di, 0x2ef8'),
    ('seg_1B55_05.asm', '2F41', 'push cs'),
    ('seg_1B55_05.asm', '2F42', 'push di'),
    ('seg_1B55_05.asm', '2F43', 'push 6'),
    ('seg_1B55_05.asm', '2F45', 'mov di, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '2F48', 'mov al, byte ptr [di + 0x108b]'),
    ('seg_1B55_05.asm', '2F4C', 'push ax'),
    ('seg_1B55_05.asm', '2F4D', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '2F50', 'push ds'),
    ('seg_1B55_05.asm', '2F51', 'push di'),
    ('seg_1B55_05.asm', '2F52', 'call far 232A:041B'),
    ('seg_1B55_05.asm', '2F57', 'cmp word ptr [bp - 2], 3'),
    ('seg_1B55_05.asm', '2F5B', 'jne 0x2f28'),
    ('seg_1B55_05.asm', '2F5D', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '2F60', 'push 4'),
    ('seg_1B55_05.asm', '2F62', 'push 0x35'),
    ('seg_1B55_05.asm', '2F64', 'push cs'),
    ('seg_1B55_05.asm', '2F65', 'call 0xf3b'),
    ('seg_1B55_05.asm', '2F68', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '2F6B', 'les di, ptr [0xd7b6]'),
    ('seg_1B55_05.asm', '2F6F', 'add di, ax'),
    ('seg_1B55_05.asm', '2F71', 'mov al, byte ptr es:[di - 1]'),
    ('seg_1B55_05.asm', '2F75', 'xor ah, ah'),
    ('seg_1B55_05.asm', '2F77', 'mov di, ax'),
    ('seg_1B55_05.asm', '2F79', 'shl di, 4'),
    ('seg_1B55_05.asm', '2F7C', 'add di, 0x9a2c'),
    ('seg_1B55_05.asm', '2F80', 'push ds'),
    ('seg_1B55_05.asm', '2F81', 'push di'),
    ('seg_1B55_05.asm', '2F82', 'push 8'),
    ('seg_1B55_05.asm', '2F84', 'push 0x35'),
    ('seg_1B55_05.asm', '2F86', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '2F89', 'push ds'),
    ('seg_1B55_05.asm', '2F8A', 'push di'),
    ('seg_1B55_05.asm', '2F8B', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '2F90', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '2F93', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_1B55_05.asm', '2F97', 'cwde'),
    ('seg_1B55_05.asm', '2F98', 'mov di, ax'),
    ('seg_1B55_05.asm', '2F9A', 'shl di, 4'),
    ('seg_1B55_05.asm', '2F9D', 'add di, 0xdce6'),
    ('seg_1B55_05.asm', '2FA1', 'push ds'),
    ('seg_1B55_05.asm', '2FA2', 'push di'),
    ('seg_1B55_05.asm', '2FA3', 'push 0xa'),
    ('seg_1B55_05.asm', '2FA5', 'push 0x35'),
    ('seg_1B55_05.asm', '2FA7', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '2FAA', 'push ds'),
    ('seg_1B55_05.asm', '2FAB', 'push di'),
    ('seg_1B55_05.asm', '2FAC', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '2FB1', 'lea di, [bp - 0x106]'),
    ('seg_1B55_05.asm', '2FB5', 'push ss'),
    ('seg_1B55_05.asm', '2FB6', 'push di'),
    ('seg_1B55_05.asm', '2FB7', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '2FBA', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_1B55_05.asm', '2FBE', 'xor ah, ah'),
    ('seg_1B55_05.asm', '2FC0', 'xor dx, dx'),
    ('seg_1B55_05.asm', '2FC2', 'push dx'),
    ('seg_1B55_05.asm', '2FC3', 'push ax'),
    ('seg_1B55_05.asm', '2FC4', 'call far 232A:07C9'),
    ('seg_1B55_05.asm', '2FC9', 'push 0xc'),
    ('seg_1B55_05.asm', '2FCB', 'push 0x35'),
    ('seg_1B55_05.asm', '2FCD', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '2FD0', 'push ds'),
    ('seg_1B55_05.asm', '2FD1', 'push di'),
    ('seg_1B55_05.asm', '2FD2', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '2FD7', 'lea di, [bp - 0x106]'),
    ('seg_1B55_05.asm', '2FDB', 'push ss'),
    ('seg_1B55_05.asm', '2FDC', 'push di'),
    ('seg_1B55_05.asm', '2FDD', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '2FE0', 'push cs'),
    ('seg_1B55_05.asm', '2FE1', 'call 0x2700'),
    ('seg_1B55_05.asm', '2FE4', 'push dx'),
    ('seg_1B55_05.asm', '2FE5', 'push ax'),
    ('seg_1B55_05.asm', '2FE6', 'call far 232A:07C9'),
    ('seg_1B55_05.asm', '2FEB', 'push 0xe'),
    ('seg_1B55_05.asm', '2FED', 'push 0x35'),
    ('seg_1B55_05.asm', '2FEF', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '2FF2', 'push ds'),
    ('seg_1B55_05.asm', '2FF3', 'push di'),
    ('seg_1B55_05.asm', '2FF4', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '2FF9', 'push 0'),
    ('seg_1B55_05.asm', '2FFB', 'push 0xb'),
    ('seg_1B55_05.asm', '2FFD', 'mov di, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3000', 'mov al, byte ptr [di - 0x26cb]'),
    ('seg_1B55_05.asm', '3004', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3006', 'cdq'),
    ('seg_1B55_05.asm', '3007', 'mov cx, 0x12'),
    ('seg_1B55_05.asm', '300A', 'idiv cx'),
    ('seg_1B55_05.asm', '300C', 'cdq'),
    ('seg_1B55_05.asm', '300D', 'push dx'),
    ('seg_1B55_05.asm', '300E', 'push ax'),
    ('seg_1B55_05.asm', '300F', 'call far 24BC:04FA'),
    ('seg_1B55_05.asm', '3014', 'mov di, ax'),
    ('seg_1B55_05.asm', '3016', 'mov al, byte ptr [di - 0x6c14]'),
    ('seg_1B55_05.asm', '301A', 'xor ah, ah'),
    ('seg_1B55_05.asm', '301C', 'mov di, ax'),
    ('seg_1B55_05.asm', '301E', 'shl di, 4'),
    ('seg_1B55_05.asm', '3021', 'add di, 0x8a0c'),
    ('seg_1B55_05.asm', '3025', 'push ds'),
    ('seg_1B55_05.asm', '3026', 'push di'),
    ('seg_1B55_05.asm', '3027', 'push 0x10'),
    ('seg_1B55_05.asm', '3029', 'push 0x35'),
    ('seg_1B55_05.asm', '302B', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '302E', 'push ds'),
    ('seg_1B55_05.asm', '302F', 'push di'),
    ('seg_1B55_05.asm', '3030', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '3035', 'lea di, [bp - 0x106]'),
    ('seg_1B55_05.asm', '3039', 'push ss'),
    ('seg_1B55_05.asm', '303A', 'push di'),
    ('seg_1B55_05.asm', '303B', 'les di, ptr [bp - 6]'),
    ('seg_1B55_05.asm', '303E', 'mov al, byte ptr es:[di + 0x32]'),
    ('seg_1B55_05.asm', '3042', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3044', 'xor dx, dx'),
    ('seg_1B55_05.asm', '3046', 'push dx'),
    ('seg_1B55_05.asm', '3047', 'push ax'),
    ('seg_1B55_05.asm', '3048', 'call far 232A:07C9'),
    ('seg_1B55_05.asm', '304D', 'push 0x12'),
    ('seg_1B55_05.asm', '304F', 'push 0x35'),
    ('seg_1B55_05.asm', '3051', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3054', 'push ds'),
    ('seg_1B55_05.asm', '3055', 'push di'),
    ('seg_1B55_05.asm', '3056', 'call far 232A:0283'),
    ('seg_1B55_05.asm', '305B', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_05.asm', '305F', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_05.asm', '3062', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_05.asm', '3065', 'mov al, 0'),
    ('seg_1B55_05.asm', '3067', 'or al, al'),
    ('seg_1B55_05.asm', '3069', 'jne 0x3095'),
    ('seg_1B55_05.asm', '306B', 'cmp byte ptr [bp + 6], 0'),
    ('seg_1B55_05.asm', '306F', 'jne 0x3097'),
    ('seg_1B55_05.asm', '3071', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3074', 'push cs'),
    ('seg_1B55_05.asm', '3075', 'call 0xe7a'),
    ('seg_1B55_05.asm', '3078', 'or al, al'),
    ('seg_1B55_05.asm', '307A', 'jne 0x3097'),
    ('seg_1B55_05.asm', '307C', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_05.asm', '307F', 'mov al, byte ptr es:[di + 0x19]'),
    ('seg_1B55_05.asm', '3083', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3085', 'cmp ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3088', 'je 0x3097'),
    ('seg_1B55_05.asm', '308A', 'mov al, byte ptr es:[di + 0x1a]'),
    ('seg_1B55_05.asm', '308E', 'xor ah, ah'),
    ('seg_1B55_05.asm', '3090', 'cmp ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3093', 'je 0x3097'),
    ('seg_1B55_05.asm', '3095', 'jmp 0x3104'),
    ('seg_1B55_05.asm', '3097', 'mov di, 0x2522'),
    ('seg_1B55_05.asm', '309A', 'push ds'),
    ('seg_1B55_05.asm', '309B', 'push di'),
    ('seg_1B55_05.asm', '309C', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '309F', 'push ds'),
    ('seg_1B55_05.asm', '30A0', 'push di'),
    ('seg_1B55_05.asm', '30A1', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '30A6', 'mov word ptr [0xdd64], 0x70'),
    ('seg_1B55_05.asm', '30AC', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '30AF', 'push cs'),
    ('seg_1B55_05.asm', '30B0', 'call 0xe7a'),
    ('seg_1B55_05.asm', '30B3', 'or al, al'),
    ('seg_1B55_05.asm', '30B5', 'je 0x30e2'),
    ('seg_1B55_05.asm', '30B7', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_05.asm', '30BA', 'xor ah, ah'),
    ('seg_1B55_05.asm', '30BC', 'cmp ax, word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '30BF', 'mov al, 0'),
    ('seg_1B55_05.asm', '30C1', 'je 0x30c4'),
    ('seg_1B55_05.asm', '30C3', 'inc ax'),
    ('seg_1B55_05.asm', '30C4', 'xor ah, ah'),
    ('seg_1B55_05.asm', '30C6', 'inc ax'),
    ('seg_1B55_05.asm', '30C7', 'imul ax, ax, 0x5e'),
    ('seg_1B55_05.asm', '30CA', 'les di, ptr [0xdcc4]'),
    ('seg_1B55_05.asm', '30CE', 'add di, ax'),
    ('seg_1B55_05.asm', '30D0', 'push word ptr es:[di - 0xa]'),
    ('seg_1B55_05.asm', '30D4', 'push word ptr es:[di - 0xc]'),
    ('seg_1B55_05.asm', '30D8', 'push 0x14'),
    ('seg_1B55_05.asm', '30DA', 'push 0x36'),
    ('seg_1B55_05.asm', '30DC', 'push cs'),
    ('seg_1B55_05.asm', '30DD', 'call 0x101e'),
    ('seg_1B55_05.asm', '30E0', 'jmp 0x30f3'),
    ('seg_1B55_05.asm', '30E2', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '30E5', 'push cs'),
    ('seg_1B55_05.asm', '30E6', 'call 0x357b'),
    ('seg_1B55_05.asm', '30E9', 'push dx'),
    ('seg_1B55_05.asm', '30EA', 'push ax'),
    ('seg_1B55_05.asm', '30EB', 'push 0x14'),
    ('seg_1B55_05.asm', '30ED', 'push 0x36'),
    ('seg_1B55_05.asm', '30EF', 'push cs'),
    ('seg_1B55_05.asm', '30F0', 'call 0x101e'),
    ('seg_1B55_05.asm', '30F3', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '30F6', 'push cs'),
    ('seg_1B55_05.asm', '30F7', 'call 0x364e'),
    ('seg_1B55_05.asm', '30FA', 'push dx'),
    ('seg_1B55_05.asm', '30FB', 'push ax'),
    ('seg_1B55_05.asm', '30FC', 'push 0x16'),
    ('seg_1B55_05.asm', '30FE', 'push 0x36'),
    ('seg_1B55_05.asm', '3100', 'push cs'),
    ('seg_1B55_05.asm', '3101', 'call 0x101e'),
    ('seg_1B55_05.asm', '3104', 'leave'),
    ('seg_1B55_05.asm', '3105', 'retf 4'),
    ('seg_1B55_05.asm', '357B', 'enter 8, 0'),
    ('seg_1B55_05.asm', '357F', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_05.asm', '3583', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_05.asm', '3587', 'add di, ax'),
    ('seg_1B55_05.asm', '3589', 'mov ax, word ptr es:[di - 0xe]'),
    ('seg_1B55_05.asm', '358D', 'shl ax, 2'),
    ('seg_1B55_05.asm', '3590', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_05.asm', '3594', 'add di, ax'),
    ('seg_1B55_05.asm', '3596', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_05.asm', '359A', 'xor ah, ah'),
    ('seg_1B55_05.asm', '359C', 'xor dx, dx'),
    ('seg_1B55_05.asm', '359E', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_05.asm', '35A1', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_05.asm', '35A4', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_05.asm', '35A7', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_05.asm', '35AA', 'mov cx, 2'),
    ('seg_1B55_05.asm', '35AD', 'xor bx, bx'),
    ('seg_1B55_05.asm', '35AF', 'call far 26C9:0A2A'),
    ('seg_1B55_05.asm', '35B4', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_05.asm', '35B7', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_05.asm', '35BA', 'push word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '35BD', 'push cs'),
    ('seg_1B55_05.asm', '35BE', 'call 0x265b'),
    ('seg_1B55_05.asm', '35C1', 'mov dx, ax'),
    ('seg_1B55_05.asm', '35C3', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_05.asm', '35C6', 'mov al, byte ptr [di - 0x26cb]'),
    ('seg_1B55_05.asm', '35CA', 'xor ah, ah'),
    ('seg_1B55_05.asm', '35CC', 'add ax, dx'),
    ('seg_1B55_05.asm', '35CE', 'cdq'),
    ('seg_1B55_05.asm', '35CF', 'add word ptr [bp - 8], ax'),
    ('seg_1B55_05.asm', '35D2', 'adc word ptr [bp - 6], dx'),
    ('seg_1B55_05.asm', '35D5', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_05.asm', '35D8', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_05.asm', '35DB', 'mov cx, 0x320'),
    ('seg_1B55_05.asm', '35DE', 'xor bx, bx'),
    ('seg_1B55_05.asm', '35E0', 'call far 26C9:0A2A'),
    ('seg_1B55_05.asm', '35E5', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_05.asm', '35E8', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_05.asm', '35EB', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_05.asm', '35EE', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_05.asm', '35F1', 'leave'),
    ('seg_1B55_05.asm', '35F2', 'retf 2'),
    ('seg_1B55_06.asm', '35F5', 'enter 8, 0'),
    ('seg_1B55_06.asm', '35F9', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '35FC', 'push cs'),
    ('seg_1B55_06.asm', '35FD', 'call 0x265b'),
    ('seg_1B55_06.asm', '3600', 'mov dx, ax'),
    ('seg_1B55_06.asm', '3602', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_06.asm', '3606', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_06.asm', '360A', 'add di, ax'),
    ('seg_1B55_06.asm', '360C', 'mov ax, word ptr es:[di - 0xe]'),
    ('seg_1B55_06.asm', '3610', 'shl ax, 2'),
    ('seg_1B55_06.asm', '3613', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_06.asm', '3617', 'add di, ax'),
    ('seg_1B55_06.asm', '3619', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_06.asm', '361D', 'xor ah, ah'),
    ('seg_1B55_06.asm', '361F', 'add ax, dx'),
    ('seg_1B55_06.asm', '3621', 'cdq'),
    ('seg_1B55_06.asm', '3622', 'mov cx, 2'),
    ('seg_1B55_06.asm', '3625', 'idiv cx'),
    ('seg_1B55_06.asm', '3627', 'cdq'),
    ('seg_1B55_06.asm', '3628', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_06.asm', '362B', 'mov word ptr [bp - 6], dx'),
    ('seg_1B55_06.asm', '362E', 'mov ax, word ptr [bp - 8]'),
    ('seg_1B55_06.asm', '3631', 'mov dx, word ptr [bp - 6]'),
    ('seg_1B55_06.asm', '3634', 'mov cx, 0x2710'),
    ('seg_1B55_06.asm', '3637', 'xor bx, bx'),
    ('seg_1B55_06.asm', '3639', 'call far 26C9:0A2A'),
    ('seg_1B55_06.asm', '363E', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '3641', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_06.asm', '3644', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '3647', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '364A', 'leave'),
    ('seg_1B55_06.asm', '364B', 'retf 2'),
    ('seg_1B55_06.asm', '364E', 'enter 4, 0'),
    ('seg_1B55_06.asm', '3652', 'push word ptr [bp + 6]'),
    ('seg_1B55_06.asm', '3655', 'push cs'),
    ('seg_1B55_06.asm', '3656', 'call 0x35f5'),
    ('seg_1B55_06.asm', '3659', 'mov cx, 2'),
    ('seg_1B55_06.asm', '365C', 'xor bx, bx'),
    ('seg_1B55_06.asm', '365E', 'call far 26C9:0A2A'),
    ('seg_1B55_06.asm', '3663', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '3666', 'mov word ptr [bp - 2], dx'),
    ('seg_1B55_06.asm', '3669', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '366C', 'mov dx, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '366F', 'leave'),
    ('seg_1B55_06.asm', '3670', 'retf 2'),
    ('seg_1B55_04.asm', '265B', 'enter 8, 0'),
    ('seg_1B55_04.asm', '265F', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_04.asm', '2663', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_04.asm', '2667', 'add di, ax'),
    ('seg_1B55_04.asm', '2669', 'add di, 0xffc2'),
    ('seg_1B55_04.asm', '266D', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_04.asm', '2670', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_04.asm', '2673', 'cmp byte ptr es:[di + 0x36], 0'),
    ('seg_1B55_04.asm', '2678', 'jne 0x2691'),
    ('seg_1B55_04.asm', '267A', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_04.asm', '267D', 'shl ax, 3'),
    ('seg_1B55_04.asm', '2680', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_04.asm', '2684', 'add di, ax'),
    ('seg_1B55_04.asm', '2686', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_04.asm', '268A', 'xor ah, ah'),
    ('seg_1B55_04.asm', '268C', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '268F', 'jmp 0x269d'),
    ('seg_1B55_04.asm', '2691', 'les di, ptr [bp - 8]'),
    ('seg_1B55_04.asm', '2694', 'mov al, byte ptr es:[di + 0x36]'),
    ('seg_1B55_04.asm', '2698', 'xor ah, ah'),
    ('seg_1B55_04.asm', '269A', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_04.asm', '269D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_04.asm', '26A0', 'mov al, byte ptr es:[di + 0x33]'),
    ('seg_1B55_04.asm', '26A4', 'xor ah, ah'),
    ('seg_1B55_04.asm', '26A6', 'mov dx, ax'),
    ('seg_1B55_04.asm', '26A8', 'mov ax, 0xb1'),
    ('seg_1B55_04.asm', '26AB', 'sub ax, dx'),
    ('seg_1B55_04.asm', '26AD', 'add ax, 0x10'),
    ('seg_1B55_04.asm', '26B0', 'sub ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '26B3', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_04.asm', '26B6', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_04.asm', '26B9', 'leave'),
    ('seg_1B55_04.asm', '26BA', 'retf 2'),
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
    ('seg_1B55_05.asm', '345A', 'push bp'),
    ('seg_1B55_05.asm', '345B', 'mov bp, sp'),
    ('seg_1B55_05.asm', '345D', 'mov di, 0x132e'),
    ('seg_1B55_05.asm', '3460', 'push ds'),
    ('seg_1B55_05.asm', '3461', 'push di'),
    ('seg_1B55_05.asm', '3462', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3465', 'push ds'),
    ('seg_1B55_05.asm', '3466', 'push di'),
    ('seg_1B55_05.asm', '3467', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '346C', 'mov di, 0x6346'),
    ('seg_1B55_05.asm', '346F', 'push ds'),
    ('seg_1B55_05.asm', '3470', 'push di'),
    ('seg_1B55_05.asm', '3471', 'mov di, 0xdd5c'),
    ('seg_1B55_05.asm', '3474', 'push ds'),
    ('seg_1B55_05.asm', '3475', 'push di'),
    ('seg_1B55_05.asm', '3476', 'call far 232A:052F'),
    ('seg_1B55_05.asm', '347B', 'cmp byte ptr [0xd90], 1'),
    ('seg_1B55_05.asm', '3480', 'jne 0x348f'),
    ('seg_1B55_05.asm', '3482', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3485', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_05.asm', '3488', 'push ax'),
    ('seg_1B55_05.asm', '3489', 'push cs'),
    ('seg_1B55_05.asm', '348A', 'call 0x2efa'),
    ('seg_1B55_05.asm', '348D', 'jmp 0x34ad'),
    ('seg_1B55_05.asm', '348F', 'cmp byte ptr [0xd90], 2'),
    ('seg_1B55_05.asm', '3494', 'jne 0x349f'),
    ('seg_1B55_05.asm', '3496', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '3499', 'push cs'),
    ('seg_1B55_05.asm', '349A', 'call 0x1f46'),
    ('seg_1B55_05.asm', '349D', 'jmp 0x34ad'),
    ('seg_1B55_05.asm', '349F', 'cmp byte ptr [0xd90], 3'),
    ('seg_1B55_05.asm', '34A4', 'jne 0x34ad'),
    ('seg_1B55_05.asm', '34A6', 'push word ptr [bp + 8]'),
    ('seg_1B55_05.asm', '34A9', 'push cs'),
    ('seg_1B55_05.asm', '34AA', 'call 0x3323'),
    ('seg_1B55_05.asm', '34AD', 'leave'),
    ('seg_1B55_05.asm', '34AE', 'retf 4'),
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

ROWS = 24                            # the panel's rows: the stored screen DS:23D8 fills the rows 3 ... 19, DS:2522 the rows 19 ... 23
FIRST, LAST = 22, 55                 # its columns: the frame stands on the columns 22 and 55
SCREEN_ROWS, SCREEN_COLS = 25, 80
FIELD = 15                           # the dashed field DS:0F10
RIGHT = 53                           # the column 0x35 of every text and number (2F82 ... 3056)
NAME_ROW = 4                         # 2F60: 0F3B(club, 4, 0x35)
STRIP_ROW, STRIPS = 6, 3             # 2F43: the three strips at the row 6, their columns DS:108B + 1 ... 3
STRIP_COLUMNS = 0x108B               # 2F48: the byte table of the columns
STRIP = '\u263b'                     # 2EF8: the string of the one letter 2, drawn as the face of the screen
COUNTRY_ROW, LEAGUE_ROW, POSITION_ROW, CAPACITY_ROW, SUPPORT_ROW, SQUAD_ROW = 8, 10, 12, 14, 16, 18      # 2F82, 2FA3, 2FCB, 2FEB, 3027, 304D
CASH, OVERDRAFT = (20, 54), (22, 54)         # 30DA, 30EB / 30FC: 101E(value, 0x14 / 0x16, 0x36)
CLUB_RECORD = 62                     # 2EFE: the club's record, 0x3E bytes
SQUAD_AT, POSITION_AT, LEAGUE_AT = 0x32, 0x36, 0x37      # 3040, 2F93, 2F9A: the bytes of the record
COUNTRIES, COUNTRY_NAMES = 0x9A2C, 129       # 2F7C: DS:9A2C + 16 the country byte (the league file's, [DS:D7B6]); the names the table holds
LEAGUES = 0xDCE6                     # 2F9D: DS:DCE6 + 16 the league byte (the league file's names)
SUPPORT_AT, WORDS_AT = 0x93EC, 0x8A0C        # 3016, 3021: the table of the steps and the words
SUPPORT_DIVISOR, SUPPORT_CAP = 18, 11        # 3007 (0x12), 2FF9 (0xB): the fans byte / 18, at most 11
CAPACITY_UNIT = 1000                 # 271B: the byte DS:D9E5[club] times 1000
START_UNIT, START_FACTOR = 800, 2    # 35DB (0x320), 35AA: the cash of a computer club (2 * the rating + the strength + the fans) * 800
TEXT_FIRST = 39                      # the first cell of the texts: the dashed field of 15 cells ends on the column 53
NUMBER_FIRST = 40                    # the first cell of the numbers: the label of the capacity ends on the column 39
MONEY_LABEL = 'Cash available'

Panel = collections.namedtuple('Panel', 'name country league position capacity support squad cash overdraft')      # cash and overdraft: None when the second block is not drawn
Values = collections.namedtuple('Values', 'position capacity support squad league overdraft start_cash')


def pstr(a):
    return T215.pstr(a)


COUNTRY_SET = {pstr(COUNTRIES + 16 * k) for k in range(COUNTRY_NAMES)}
SUPPORT_SET = {pstr(WORDS_AT + 16 * DS[SUPPORT_AT + k]) for k in range(SUPPORT_CAP + 1)}


def support_word(fans, divisor=SUPPORT_DIVISOR, cap=SUPPORT_CAP):
    """2FF9 ... 3030: the word of the step min(11, the fans byte / 18) (24BC:04FA the minimum, the signed divide by 0x12)."""
    return pstr(WORDS_AT + 16 * DS[SUPPORT_AT + min(cap, fans // divisor)])


def start_cash(rating, strength, fans, unit=START_UNIT, factor=START_FACTOR, with_fans=True):
    """1B55:357B: (factor * the chairman's rating + 265B(club) + the fans byte) * 800, 32 bits; 265B(club) is `strength`."""
    return T207.w32((factor * rating + strength + (fans if with_fans else 0)) * unit)


def draw_money(cv, row, col, n):
    """1B55:101E (F218 item 4): the digits of 0F95 from the column, two cells a digit; a comma goes in the cell to the right of the next digit's column, which is not moved."""
    T228.draw_number(cv, row, col, n)


def draw(p):
    """1B55:2EFA: the stored screen DS:23D8 decoded by 232A:052F, the club's field and name, the three strips, the six values; when the second block is drawn the stored screen DS:2522 is decoded over it and the cash and the overdraft are drawn."""
    cv = T221.Canvas(T221.template(0x23D8))
    cv.right(NAME_ROW, RIGHT, pstr(0xF10))
    cv.right(NAME_ROW, RIGHT, p.name)
    for k in range(1, STRIPS + 1):
        cv.left(STRIP_ROW, DS[STRIP_COLUMNS + k], STRIP)
    cv.right(COUNTRY_ROW, RIGHT, p.country)
    cv.right(LEAGUE_ROW, RIGHT, p.league)
    cv.right(POSITION_ROW, RIGHT, str(p.position))
    cv.right(CAPACITY_ROW, RIGHT, str(p.capacity))
    cv.right(SUPPORT_ROW, RIGHT, p.support)
    cv.right(SQUAD_ROW, RIGHT, str(p.squad))
    if p.cash is not None:
        for r, line in enumerate(T221.template(0x2522), 1):
            for c, ch in enumerate(line, 1):
                if ch != ' ':
                    cv.left(r, c, ch)
        draw_money(cv, *CASH, p.cash)
        draw_money(cv, *OVERDRAFT, p.overdraft)
    return cv.lines()


# ---------------------------------------------------------------- the screens

def cells(rows, row, first, last):
    return rows[row - 1][first - 1:last]


def read_money(rows, row):
    """The money, read as 101E writes it: the digits from the column 54 leftwards, two cells a digit, a minus sign in the cell after the last digit (F218 item 4); the commas stand in the cells between and are not read (the drawing checks them)."""
    text, col = '', CASH[1]
    while rows[row - 1][col - 1].isdigit():
        text = rows[row - 1][col - 1] + text
        col -= 2
    if not text:
        return None
    return -int(text) if rows[row - 1][col - 1] == '-' else int(text)


def number(text):
    return int(text) if text.isdigit() else None


def read(text):
    """The panel's values read off its rows 1 ... 24, columns 22 ... 55: a value the panel does not show is None (the cash and the overdraft are None when the second block is not drawn)."""
    rows = [l.ljust(SCREEN_COLS) for l in text.split('\n')]
    shown = lambda r: cells(rows, r, TEXT_FIRST, RIGHT).strip()
    digits = lambda r: number(cells(rows, r, NUMBER_FIRST, RIGHT).strip())
    block = MONEY_LABEL in cells(rows, CASH[0], FIRST, LAST)
    return Panel(shown(NAME_ROW).lstrip('-'), shown(COUNTRY_ROW), shown(LEAGUE_ROW), digits(POSITION_ROW), digits(CAPACITY_ROW), shown(SUPPORT_ROW),
                 digits(SQUAD_ROW), read_money(rows, CASH[0]) if block else None, read_money(rows, OVERDRAFT[0]) if block else None)


def blank(line):
    """The cells of the panel's columns of a screen row, the others blank."""
    return (' ' * (FIRST - 1) + line.ljust(SCREEN_COLS)[FIRST - 1:LAST]).rstrip()


def corpus_panels():
    """({the panel (the rows 1 ... 24, the columns 22 ... 55 by text): [the first record, the number of records]}, {the money of the left panel: {(its club, the panel)}},
    the panels of the main screen, the records of another screen (the application for a job), the records with something over the panel)."""
    seen, pairs, main_keys, other, over = {}, collections.defaultdict(set), set(), 0, 0
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'Stadium capacity' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != SCREEN_ROWS:
            continue
        if not lines[2][FIRST - 1:].startswith('\u250c') or 'Squad size' not in lines[17]:
            over += 1
            continue
        key = '\n'.join(blank(l) for l in lines[:ROWS])
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
        if lines[11].startswith('\u2502 NEXT OPPONENTS  \u2502'):
            main_keys.add(key)
            left = T227.read('\n'.join(l.ljust(T227.COLS)[:T227.WIDTH].rstrip() for l in lines[:T227.PANEL_ROWS]))
            pairs[left.money].add((left.club, key))
        else:
            other += 1
    return seen, pairs, main_keys, other, over


def differences(text):
    """The rows where the panel is not what the routine draws from the values it shows: [(the row, what is drawn, what the screen has)]; the panel which does not read is one difference."""
    p = read(text)
    if None in (p.position, p.capacity, p.squad) or (p.cash is None) != (p.overdraft is None) or p.cash is None and MONEY_LABEL in text:
        return [(0, 'a value', 'unreadable')]
    drawn = [blank(l) for l in draw(p)[:ROWS]]
    return [(r, a, b) for r, (a, b) in enumerate(zip(drawn, text.split('\n')), 1) if a != b]


def explain(text):
    """What disagrees between the panel and the drawing (empty when nothing)."""
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


def panel_rules(p):
    """The rules of a panel's values: [what]."""
    errs = []
    if not 1 <= len(p.name) <= FIELD:
        errs.append('the name')
    if p.country not in COUNTRY_SET:
        errs.append('the country')
    if not 1 <= len(p.league) <= FIELD:
        errs.append('the league')
    if p.capacity % CAPACITY_UNIT:
        errs.append('the capacity')
    if p.support not in SUPPORT_SET:
        errs.append('the support')
    if p.overdraft is not None and p.overdraft % (2 * 10000):
        errs.append('the overdraft')
    return errs


def invariants(panels, pairs, main_keys):
    bad, counts = [], collections.Counter()
    for text, (f, n) in panels.items():
        errs = explain(text)
        if not errs:
            errs = panel_rules(read(text))
        if errs:
            bad.append((f, errs[0]))
        elif (read(text).cash is not None) != (text in main_keys):
            bad.append((f, 'the second block is drawn on the main screen only'))
    for money, group in pairs.items():
        bad += [(money, "the title is not the left panel's club") for club, text in group if read(text).name != club]
        bad += [(money, "the cash is not the left panel's money") for club, text in group if read(text).cash != money]
    if bad:
        return {}, bad
    ps = [read(t) for t in panels]
    counts['panels'] = len(panels)
    counts['records'] = sum(n for _, n in panels.values())
    counts['clubs'] = len({p.name for p in ps})
    counts['panels of the main screen'] = len(main_keys)
    counts['panels with the second block'] = sum(p.cash is not None for p in ps)
    counts['countries'] = len({p.country for p in ps})
    counts['leagues'] = len({p.league for p in ps})
    counts['support words'] = len({p.support for p in ps})
    counts['negative cash'] = sum(p.cash is not None and p.cash < 0 for p in ps)
    counts['screens of the left panels paired'] = sum(len(g) for g in pairs.values())
    return dict(sorted(counts.items())), bad


# ---------------------------------------------------------------- the states

def blocks():
    return T228.blocks()


def values_of(im, club, divisor=SUPPORT_DIVISOR, cap=SUPPORT_CAP, unit=CAPACITY_UNIT, factor=2, position_at=POSITION_AT, squad_at=SQUAD_AT,
              start_unit=START_UNIT, start_factor=START_FACTOR, with_fans=True):
    """What the routine reads of the club in a saved game (the arguments change one reading: the controls): the record's place, squad and league bytes, the stadium's thousands (DS:D9E6), the fans byte (DS:D936),
    the overdraft (364E = factor * 35F5) and the cash of a computer club (357B)."""
    img, B = im.img, blocks()
    rec = B['[DS:D7C2]'] + CLUB_RECORD * (club - 1)
    _, rating, strength, place, first = T207.values(img, club)
    place_term = T207.place_term(place, first)
    fans = img[B['DS:D936'] + club - 1]
    return Values(img[rec + position_at], img[B['DS:D9E6'] + club - 1] * unit, support_word(fans, divisor, cap), img[rec + squad_at], img[rec + LEAGUE_AT],
                  T207.w32(factor * T207.club_value(rating, strength, place_term)),
                  start_cash(rating, 0xB1 - strength + 0x10 - place_term, fans, start_unit, start_factor, with_fans))


def states():
    return T227.states()


def shows(p, v):
    """The panel shows the values of the club: its place, capacity, support, squad size and, when drawn, its overdraft."""
    return (p.position, p.capacity, p.support, p.squad) == (v.position, v.capacity, v.support, v.squad) and (p.overdraft is None or p.overdraft == v.overdraft)


def matches(panels, states_, **reading):
    """{the panel: [(the state, the club)]} the clubs whose values the panel shows, with the readings changed by `reading`."""
    out = {}
    for text in panels:
        p = read(text)
        out[text] = [(name, club) for name, im, _ in states_ for club in range(1, T225.CLUBS + 1) if shows(p, values_of(im, club, **reading))]
    return out


def drawn_by(text, v):
    """The drawing from the values of the club (the club's name, the country and the league as the panel shows them, the cash as the panel shows it) is the panel exactly."""
    p = read(text)
    built = p._replace(position=v.position, capacity=v.capacity, support=v.support, squad=v.squad, overdraft=v.overdraft if p.cash is not None else None)
    return [blank(l) for l in draw(built)[:ROWS]] == text.split('\n')


CONTROLS = {        # a changed reading of the routine: the same data must refuse it
    'the support steps of 16 fans': dict(divisor=16),
    'the support steps of 20 fans': dict(divisor=20),
    'the capacity in hundreds': dict(unit=100),
    'the overdraft once the value': dict(factor=1),
    'the place from the league byte': dict(position_at=LEAGUE_AT),
    'the squad size from the place byte': dict(squad_at=POSITION_AT),
}
START_CONTROLS = {     # a changed reading of 357B: the start cash 452,000 of the main screen must refuse it
    'the rating counted once': dict(start_factor=1),
    'the fans not added': dict(with_fans=False),
    'a unit of 400': dict(start_unit=400),
}
UNWITNESSED = {     # a changed reading no saved game can refuse (counted, not required)
    'the support steps capped at 10': dict(cap=10),
}


def triples(found):
    """{(the panel, the state, the club)} of the matches."""
    return {(text, name, club) for text, clubs in found.items() for name, club in clubs}


def state_matches(panels, states_, **reading):
    """[(the state, the club, the panel is drawn by the club)] over the matches."""
    out = []
    for text, found in matches(panels, states_, **reading).items():
        by_name = {name: im for name, im, _ in states_}
        out += [(name, club, drawn_by(text, values_of(by_name[name], club, **reading))) for name, club in found]
    return out


def learn(panels, found):
    """{the league byte: the league's name} the matched clubs show; [what] when a byte shows two names or a name two bytes."""
    names, bad = {}, []
    by_name = {name: im for name, im, _ in states_cache()}
    for text, clubs in found.items():
        p = read(text)
        for name, club in clubs:
            byte = values_of(by_name[name], club).league
            if names.setdefault(byte, p.league) != p.league:
                bad.append(f'the league byte {byte} shows {names[byte]} and {p.league}')
    if len(set(names.values())) != len(names):
        bad.append('a league name for two bytes')
    return names, bad


_STATES = []


def states_cache():
    if not _STATES:
        _STATES.extend(states())
    return _STATES


def survey(states_):
    """Every club of every saved game: the values obey the rules; what the clubs show the branches of the routine."""
    c, bad = collections.Counter(), []
    for name, im, sha in states_:
        for club in range(1, T225.CLUBS + 1):
            v = values_of(im, club)
            c['clubs'] += 1
            if v.support not in SUPPORT_SET:
                bad.append(f'{name} club {club}: the support')
            if v.overdraft % (2 * 10000):
                bad.append(f'{name} club {club}: the overdraft')
            c[f'clubs of the support {v.support}'] += 1
            c['clubs with a negative start cash'] += v.start_cash < 0
            c['clubs without a place'] += v.position == 0
            c['clubs of a league byte above 4'] += v.league > 4
    return dict(sorted(c.items())), bad


def start_matches(panels, found, states_, **reading):
    """[(the state, the club)] the clubs of the matches whose start cash 357B is the cash a panel of the main screen shows, with the readings changed by `reading`."""
    by_name = {name: im for name, im, _ in states_}
    return [(name, club) for text in panels for name, club in found[text] if read(text).cash is not None and values_of(by_name[name], club, **reading).start_cash == read(text).cash]


def state_counts(panels):
    """The counts of the saved games (empty when .cache has none) and what contradicts the rules: [what]."""
    sts = states()
    if not sts:
        return {}, []
    _STATES[:] = sts
    bad, c = [], collections.Counter()
    found = matches(panels, sts)
    base = state_matches(panels, sts)
    base_triples = triples(found)
    c['saved games'] = len(sts)
    c['panels drawn by a club of a saved game'] = sum(bool(v) for v in found.values())
    c['clubs of saved games drawing a committed panel'] = len(base)
    bad += [f'{name} club {club}: drawn by the club but not the committed panel' for name, club, ok in base if not ok]
    names, errs = learn(panels, found)
    c['league names learned'] = len(names)
    bad += errs
    start = start_matches(panels, found, sts)
    c['panels of the main screen with the start cash of a club'] = len(start)
    for key, reading in CONTROLS.items():
        again = triples(matches(panels, sts, **dict(reading)))
        c[f'clubs drawing a committed panel with {key}'] = len(again)
        if base_triples <= again:
            bad.append(f'control not refused: {key}')
    for key, reading in START_CONTROLS.items():
        n = len(start_matches(panels, found, sts, **reading))
        c[f'panels of the main screen with the start cash of a club with {key}'] = n
        if n >= len(start):
            bad.append(f'control not refused: {key}')
    for key, reading in UNWITNESSED.items():
        c[f'clubs drawing a committed panel with {key}'] = len(triples(matches(panels, sts, **dict(reading))))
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
        raise SystemExit('T230 FAILED (listing, strings or tables):\n  ' + '\n  '.join(errs))
    print(f'T230 listing ok: {len(CITED)} cited instructions, {len(STRINGS)} string, the {len(TABLE_SHAS)} tables')
    panels, pairs, main_keys, other, over = corpus_panels()
    counts, bad = invariants(panels, pairs, main_keys)
    if bad:
        raise SystemExit(f'T230 FAILED: the committed panels contradict the rules: {bad[:5]} ({len(bad)})')
    counts['records of the application screen'] = other
    counts['records with something over the panel'] = over
    print(f'T230 screens ok: {len(panels)} distinct panels of {counts["records"]} records, every one drawn exactly by the routine; {counts}')
    state, bad = state_counts(panels)
    if bad:
        raise SystemExit(f'T230 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T230 states ok: {state}')
    else:
        print('T230 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T230 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T230 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T230', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
