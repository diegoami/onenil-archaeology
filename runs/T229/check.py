#!/usr/bin/env python3
"""T229: the main screen's middle panel, view 2 (1B55:1F46, called through the dispatcher 1B55:345A): the club's five staff (the manager, the assistant, the physio, the scout and the chairman) with their names, countries and ratings, against the committed screens and the saved games (F226).

    python3 runs/T229/check.py --check       the listing and the tables (committed); the committed screens: every staff panel is the panel the routine draws from the values it shows; then, with .cache, the saved games: the staff panels of the saved games are the committed panels, and each of the changed readings is refused
    python3 runs/T229/check.py --record      write panel-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F226 cites are present (the routine 1B55:1F46, the rating word 1B55:1D7E, the name 1B55:1E90 and the helpers 24BC:04C0, 26C9:0C6F, 26C9:1986, 26C9:0A67), the stored screen DS:39AA, the table of the rating words' indexes DS:0FE0, the countries DS:9A2C, the words DS:8A0C and the dashed field DS:0F10 are the bytes F226 reads, and the string of the code segment (`Large chin`, 1B55:1D73) is its text.
2. The screens (committed step records, 80 x 25 text): each distinct staff panel (rows 1 ... 24, columns 22 ... 55) is read into its values (the club, and for each of the five staff the initial, the surname, the country and the rating) and drawn back from them; a panel is explained when the drawing is the panel, cell for cell; the countries and the ratings are the words of their tables.
3. The states (private, .cache/saves; rule 14): the staff of every club of every saved game are drawn (names, countries and ratings from the entries of the club's record), the drawing of a club is a committed panel (for the two panels the early saves hold), and each of the changed readings (the role, the cap of the level, the columns of the country and of the initial, the upper-casing, the order of the rows) is refused by at least one of those drawings.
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
T227 = T228.T227
T225 = T228.T225
T221 = T228.T221
T216 = T228.T216
T215 = T228.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'panel-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x39AA, 472): '23cb4afd93c632f141629c5c030f8771da25d8ca8d026d242e112ffed22db0ce',      # the stored screen of the view 2
    (0xFE0, 64): '83009e6dd0a26a7c732c49108783d340c61074bad4a11787af3f45fa2cfd30e0',      # the indexes of the rating words by role and level
    (0x9A2C, 2064): 'f389410dd18202d044f95becb8b20f6cd238bc55b5d6655f1ae76409b7d39fcf',      # the names of the 129 countries, 16 bytes each
    (0x8A0C, 2384): 'd8bf23be83d063ebfcb9fa648ad323386898162e873f50260a4cf970d9e4ba11',      # the words
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',      # the dashed field of 15 cells
}
STRINGS = [   # (file, address, the text): the strings of the code segment, a length byte and its letters
    ('seg_1B55_03.asm', '1D73', 'Large chin'),
]
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_04.asm', '1F46', 'enter 0xa, 0'),
    ('seg_1B55_04.asm', '1F4A', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_04.asm', '1F4E', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_04.asm', '1F52', 'add di, ax'),
    ('seg_1B55_04.asm', '1F54', 'add di, 0xffc2'),
    ('seg_1B55_04.asm', '1F58', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_04.asm', '1F5B', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_04.asm', '1F5E', 'mov di, 0x39aa'),
    ('seg_1B55_04.asm', '1F61', 'push ds'),
    ('seg_1B55_04.asm', '1F62', 'push di'),
    ('seg_1B55_04.asm', '1F63', 'mov di, 0xdd5c'),
    ('seg_1B55_04.asm', '1F66', 'push ds'),
    ('seg_1B55_04.asm', '1F67', 'push di'),
    ('seg_1B55_04.asm', '1F68', 'call far 232A:052F'),
    ('seg_1B55_04.asm', '1F6D', 'push word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '1F70', 'push 2'),
    ('seg_1B55_04.asm', '1F72', 'push 0x22'),
    ('seg_1B55_04.asm', '1F74', 'push cs'),
    ('seg_1B55_04.asm', '1F75', 'call 0xee3'),
    ('seg_1B55_04.asm', '1F78', 'mov word ptr [bp - 4], 4'),
    ('seg_1B55_04.asm', '1F7D', 'mov byte ptr [bp - 1], 0'),
    ('seg_1B55_04.asm', '1F81', 'jmp 0x1f86'),
    ('seg_1B55_04.asm', '1F83', 'inc byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '1F86', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '1F89', 'cwde'),
    ('seg_1B55_04.asm', '1F8A', 'shl ax, 1'),
    ('seg_1B55_04.asm', '1F8C', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_04.asm', '1F8F', 'add di, ax'),
    ('seg_1B55_04.asm', '1F91', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_1B55_04.asm', '1F95', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_04.asm', '1F98', 'cmp word ptr [bp - 6], 0'),
    ('seg_1B55_04.asm', '1F9C', 'je 0x1fe3'),
    ('seg_1B55_04.asm', '1F9E', 'push word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '1FA1', 'push word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '1FA4', 'push 0x35'),
    ('seg_1B55_04.asm', '1FA6', 'push cs'),
    ('seg_1B55_04.asm', '1FA7', 'call 0x1e90'),
    ('seg_1B55_04.asm', '1FAA', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '1FAD', 'les di, ptr [0xdcd0]'),
    ('seg_1B55_04.asm', '1FB1', 'add di, ax'),
    ('seg_1B55_04.asm', '1FB3', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '1FB6', 'xor ah, ah'),
    ('seg_1B55_04.asm', '1FB8', 'mov di, ax'),
    ('seg_1B55_04.asm', '1FBA', 'shl di, 4'),
    ('seg_1B55_04.asm', '1FBD', 'add di, 0x9a2c'),
    ('seg_1B55_04.asm', '1FC1', 'push ds'),
    ('seg_1B55_04.asm', '1FC2', 'push di'),
    ('seg_1B55_04.asm', '1FC3', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '1FC6', 'inc ax'),
    ('seg_1B55_04.asm', '1FC7', 'push ax'),
    ('seg_1B55_04.asm', '1FC8', 'push 0x35'),
    ('seg_1B55_04.asm', '1FCA', 'mov di, 0xdd5c'),
    ('seg_1B55_04.asm', '1FCD', 'push ds'),
    ('seg_1B55_04.asm', '1FCE', 'push di'),
    ('seg_1B55_04.asm', '1FCF', 'call far 232A:0283'),
    ('seg_1B55_04.asm', '1FD4', 'push word ptr [bp - 6]'),
    ('seg_1B55_04.asm', '1FD7', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_04.asm', '1FDA', 'inc ax'),
    ('seg_1B55_04.asm', '1FDB', 'inc ax'),
    ('seg_1B55_04.asm', '1FDC', 'push ax'),
    ('seg_1B55_04.asm', '1FDD', 'push 0x35'),
    ('seg_1B55_04.asm', '1FDF', 'push cs'),
    ('seg_1B55_04.asm', '1FE0', 'call 0x1d7e'),
    ('seg_1B55_04.asm', '1FE3', 'add word ptr [bp - 4], 4'),
    ('seg_1B55_04.asm', '1FE7', 'cmp byte ptr [bp - 1], 4'),
    ('seg_1B55_04.asm', '1FEB', 'jne 0x1f83'),
    ('seg_1B55_04.asm', '1FED', 'leave'),
    ('seg_1B55_04.asm', '1FEE', 'retf 2'),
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
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_26C9_02.asm', '0A67', 'cmp byte ptr [0xa52a], 2'),
    ('seg_26C9_02.asm', '0A6C', 'jb 0xa95'),
    ('seg_26C9_02.asm', '0A6E', 'shl eax, 0x10'),
    ('seg_26C9_02.asm', '0A72', 'shrd eax, edx, 0x10'),
    ('seg_26C9_02.asm', '0A77', 'shl ecx, 0x10'),
    ('seg_26C9_02.asm', '0A7B', 'shrd ecx, ebx, 0x10'),
    ('seg_26C9_02.asm', '0A80', 'je 0xae0'),
    ('seg_26C9_02.asm', '0A82', 'cdq'),
    ('seg_26C9_02.asm', '0A84', 'idiv ecx'),
    ('seg_26C9_02.asm', '0A87', 'mov ecx, edx'),
    ('seg_26C9_02.asm', '0A8A', 'shld edx, eax, 0x10'),
    ('seg_26C9_02.asm', '0A8F', 'shld ebx, ecx, 0x10'),
    ('seg_26C9_02.asm', '0A94', 'retf'),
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

JOKE = {int(addr, 16): text for _, addr, text in STRINGS}[0x1D73]      # the rating of the staff 0x3BE in an English game
ROWS = 24                            # the panel's rows: the stored screen DS:39AA fills the rows 1 ... 24
FIRST, LAST = 22, 55                 # its columns: the frame stands on the columns 22 and 55
FIELD = 15                           # the dashed field DS:0F10
CLUB = (2, 34)                       # 1F70: 0EE3(club, 2, 0x22)
PEOPLE = 5                           # 1FE7: the loop of the counter 0 ... 4: the manager, the assistant, the physio, the scout, the chairman
FIRST_ROW, STEP = 4, 4               # 1F78: the row 4, then 4 more for each of them (1FE3)
RIGHT = 53                           # 1FA4, 1FC8, 1FDD: the column 0x35 of the three texts
TEXT = 15                            # the longest text: a 16-byte string of DS:8A0C or DS:9A2C has 15 letters; the labels of the stored screen end before the cell RIGHT - TEXT
STAFF_AT = 0x28                      # 1F91: the word k of the club's record at +0x28 is the staff entry of the k-th person
CLUB_RECORD = 62                     # 1F4A: the club's record, 0x3E bytes
LEVEL_CAP = 0xB0                     # 1DB6: the level is at most 176
ASSISTANTS_AT, OTHERS_AT = 0xFE1, 0xFE0      # 1E4C, 1E10: the tables of the indexes of the words
COUNTRIES, COUNTRY_NAMES = 0x9A2C, 129       # 1FBD: DS:9A2C + 16 the country byte; the names the table holds (UNKNOWN ... YEMEN AR)
JOKE_ID, JOKE_LEAGUE = 0x3BE, 9              # 1DC2, 1DC9: the staff 0x3BE when the game's league country DS:DCD8 is 9
SURNAME = 10                         # the names of DS:DCCC: 11 bytes, a length byte and 10 letters

Person = collections.namedtuple('Person', 'initial surname country rating')
Panel = collections.namedtuple('Panel', 'club people')      # the five people: a Person, or None for the entry 0


def role_of(kind):
    """24BC:04C0 is the signed maximum: the role of a staff entry of the kind byte is at least 1."""
    return max(kind, 1)


def upper_first(word):
    """26C9:1986 on the first letter."""
    return word[:1].upper() + word[1:]


def rating_word(kind, level, ident=None, league=None, role=role_of, cap=LEVEL_CAP, upper=True):
    """1B55:1D7E: the word of the level (at most 0xB0, `cap`) and the role; the staff 0x3BE in the league country 9 has the joke; the index is of the table DS:0FE1 (the role 1) or DS:0FE0 + 12 role (the others),
    (level - 1) / 8 or / 16 + 1 a signed truncating divide (26C9:0A67: the level 0 gives the index of the level 1), the word DS:8A0C + 16 index, its first letter upper-cased (26C9:1986)."""
    level, r = min(level, cap), role(kind)
    if ident == JOKE_ID and league == JOKE_LEAGUE:
        word = JOKE
    elif r == 1:
        word = T215.pstr(0x8A0C + 16 * DS[ASSISTANTS_AT + int((level - 1) / 8) + 1])
    else:
        word = T215.pstr(0x8A0C + 16 * DS[OTHERS_AT + 12 * r + int((level - 1) / 16) + 1])
    return upper_first(word) if upper else word


def country_name(k):
    return T215.pstr(COUNTRIES + 16 * k)


def draw(p, swap=False):
    """1B55:1F46: the stored screen DS:39AA decoded by 232A:052F, the club's field, then for each person of the club's record: the name (1B55:1E90: the surname ending on the column 53, the initial on the cell before
    the space before it), the country at the next row and the rating (1B55:1D7E) at the row after. `swap` exchanges the rows of the country and of the rating (a control)."""
    cv = T221.Canvas(T221.template(0x39AA))
    T227.field(cv, *CLUB, p.club)
    for k, who in enumerate(p.people):
        if who is None:
            continue
        row = FIRST_ROW + STEP * k
        cv.right(row, RIGHT, who.surname)
        cv.right(row, RIGHT - len(who.surname) - 1, who.initial)
        cv.right(row + 1 + swap, RIGHT, who.country)
        cv.right(row + 2 - swap, RIGHT, who.rating)
    return cv.lines()


# ---------------------------------------------------------------- the screens

def blank(line):
    """The cells of the panel's columns of a screen row, the others blank."""
    return (' ' * (FIRST - 1) + line.ljust(T228.SCREEN_COLS)[FIRST - 1:LAST]).rstrip()


def read(text):
    """The panel's values read off its rows 1 ... 24, columns 21 ... 55; a name without the initial and the space is the surname of an empty initial (the drawing then refuses it)."""
    rows = [l.ljust(T228.SCREEN_COLS) for l in text.split('\n')]
    club = T228.cells(rows, CLUB[0], CLUB[1], CLUB[1] + FIELD - 1).rstrip().rstrip('-').rstrip()
    people = []
    for k in range(PEOPLE):
        row = FIRST_ROW + STEP * k
        name, country, rating = (T228.cells(rows, r, RIGHT - TEXT + 1, RIGHT).strip() for r in (row, row + 1, row + 2))
        if not (name or country or rating):
            people.append(None)
        elif name[1:2] == ' ':
            people.append(Person(name[0], name[2:], country, rating))
        else:
            people.append(Person('', name, country, rating))
    return Panel(club, tuple(people))


def corpus_panels():
    """({the panel (the rows 1 ... 24, the columns 21 ... 55 by text): [the first record, the number of records]})."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'STAFF for' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != T228.SCREEN_ROWS or not lines[1][FIRST - 1:].startswith('│ STAFF for '):
            continue
        entry = seen.setdefault('\n'.join(blank(l) for l in lines[:ROWS]), [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
    return seen


def differences(text, **reading):
    """The rows where the panel is not what the routine draws from the values it shows: [(the row, what is drawn, what the screen has)]."""
    drawn = [blank(l) for l in draw(read(text), **reading)[:ROWS]]
    return [(r, a, b) for r, (a, b) in enumerate(zip(drawn, text.split('\n')), 1) if a != b]


def explain(text):
    """What disagrees between the panel and the drawing (empty when nothing)."""
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


COUNTRY_SET = {country_name(k) for k in range(COUNTRY_NAMES)}
ROLES, ASSISTANT_STEPS, OTHER_STEPS = 4, 22, 11     # the roles 1 ... 4 (the kinds 0 ... 4); the steps of the levels 1 ... 176: (175 / 8) + 1 for the role 1, (175 / 16) + 1 for the others
RATING_SET = ({upper_first(T215.pstr(0x8A0C + 16 * DS[ASSISTANTS_AT + 1 + s])) for s in range(ASSISTANT_STEPS)}
              | {upper_first(T215.pstr(0x8A0C + 16 * DS[OTHERS_AT + 12 * r + 1 + s])) for r in range(2, ROLES + 1) for s in range(OTHER_STEPS)} | {JOKE})


def person_rules(who):
    """The rules of a person's values: [what]."""
    errs = []
    if len(who.initial) != 1:
        errs.append('the initial')
    if not 1 <= len(who.surname) <= SURNAME:
        errs.append('the surname')
    if who.country not in COUNTRY_SET:
        errs.append('the country')
    if who.rating not in RATING_SET:
        errs.append('the rating')
    return errs


def panel_rules(p):
    return [e for who in p.people if who is not None for e in person_rules(who)]


def invariants(panels):
    bad, counts = [], collections.Counter()
    for text, (f, n) in panels.items():
        errs = explain(text) or panel_rules(read(text))
        if errs:
            bad.append((f, errs[0]))
    if bad:
        return {}, bad
    if any(not differences(t, swap=True) for t in panels):
        return {}, [('swap', 'a panel the exchanged rows of the country and of the rating draw as well')]
    ps = [read(t) for t in panels]
    counts['panels'] = len(panels)
    counts['records'] = sum(n for _, n in panels.values())
    counts['clubs'] = len({p.club for p in ps})
    counts['people'] = sum(who is not None for p in ps for who in p.people)
    counts['empty places'] = sum(who is None for p in ps for who in p.people)
    counts['surnames'] = len({who.surname for p in ps for who in p.people if who})
    counts['countries'] = len({who.country for p in ps for who in p.people if who})
    counts['ratings'] = len({who.rating for p in ps for who in p.people if who})
    return dict(sorted(counts.items())), bad


# ---------------------------------------------------------------- the states

def person_of(im, ident, league, columns=False, **reading):
    """The person of a staff entry of a saved game: the entry's name (DS:DCCC, 11 bytes), the initial (DS:DCD4) and the country (DS:DCD0) bytes of its id, the level (byte 2) and the kind (byte 3) of its entry;
    `columns` exchanges the bytes of the initial and of the country (a control)."""
    e = im.entry(ident)
    initial, country = (e['d0'], e['d4']) if columns else (e['d4'], e['d0'])
    return Person(chr(initial), bytes(e['name'][1:1 + e['name'][0]]).decode('latin1'), country_name(country),
                  rating_word(e['kind'], e['rating'], ident, league, **reading))


def people_of(im, club, **reading):
    """The five people of a club: the words at +0x28 of its record (0: nobody)."""
    B = T228.blocks()
    img = im.img
    league = img[B['DS:DCD8']]
    o = B['[DS:D7C2]'] + CLUB_RECORD * (club - 1) + STAFF_AT
    ids = [img[o + 2 * k] | img[o + 2 * k + 1] << 8 for k in range(PEOPLE)]
    return tuple(person_of(im, i, league, **reading) if i else None for i in ids)


def matches(panels, states_, **reading):
    """{the panel: [(the state, the club) whose people the panel shows]} with the readings changed by `reading`."""
    out = {}
    for text in panels:
        want = read(text).people
        out[text] = [(name, club) for name, im, _ in states_ for club in range(1, T225.CLUBS + 1) if people_of(im, club, **reading) == want]
    return out


CONTROLS = {        # a changed reading of the routine: the same data must refuse it
    'the role is the kind itself': dict(role=lambda kind: kind),
    'the level is capped at 0x80': dict(cap=0x80),
    'the initial and the country bytes exchanged': dict(columns=True),
    'the first letter of the rating not upper-cased': dict(upper=False),
}
UNWITNESSED = {     # a changed reading no saved game can refuse (counted, not required)
    'the level is not capped': dict(cap=0xFFFF),
}


def survey(states_):
    """Every club of every saved game: the five people obey the rules; what the places show the branches of the routine."""
    c, bad = collections.Counter(), []
    for name, im, sha in states_:
        B = T228.blocks()
        league = im.img[B['DS:DCD8']]
        for club in range(1, T225.CLUBS + 1):
            people = people_of(im, club)
            c['clubs'] += 1
            c['places'] += len(people)
            c['places without a person'] += sum(who is None for who in people)
            bad += [f'{name} club {club}: {e}' for e in panel_rules(Panel('', people))]
            o = B['[DS:D7C2]'] + CLUB_RECORD * (club - 1) + STAFF_AT
            for k in range(PEOPLE):
                ident = im.img[o + 2 * k] | im.img[o + 2 * k + 1] << 8
                if ident:
                    e = im.entry(ident)
                    c[f'people of the role {role_of(e["kind"])}'] += 1
                    c['people of a level above the cap'] += e['rating'] > LEVEL_CAP
                    c['people of the level 0'] += e['rating'] == 0
                    c['people of the joke'] += ident == JOKE_ID and league == JOKE_LEAGUE
                    c['people with a surname of 10 letters'] += e['name'][0] == SURNAME
    return dict(sorted(c.items())), bad


def state_counts(panels):
    """The counts of the saved games (empty when .cache has none) and what contradicts the rules: [what]."""
    sts = T228.states()
    if not sts:
        return {}, []
    bad, c = [], collections.Counter()
    base = matches(panels, sts)
    total = sum(len(v) for v in base.values())
    c['saved games'] = len(sts)
    c['committed panels drawn by a club of a saved game'] = sum(bool(v) for v in base.values())
    c['clubs of saved games drawing a committed panel'] = total
    c['saved games drawing a committed panel'] = len({name for v in base.values() for name, _ in v})
    if not total:
        bad.append('no saved game draws a committed panel')
    for key, reading in CONTROLS.items():
        n = sum(len(v) for v in matches(panels, sts, **reading).values())
        c[f'clubs drawing a committed panel with {key}'] = n
        if n >= total:
            bad.append(f'control not refused: {key}')
    for key, reading in UNWITNESSED.items():
        c[f'clubs drawing a committed panel with {key}'] = sum(len(v) for v in matches(panels, sts, **reading).values())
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
        raise SystemExit('T229 FAILED (listing, strings or tables):\n  ' + '\n  '.join(errs))
    print(f'T229 listing ok: {len(CITED)} cited instructions, {len(STRINGS)} string, the {len(TABLE_SHAS)} tables')
    panels = corpus_panels()
    counts, bad = invariants(panels)
    if bad:
        raise SystemExit(f'T229 FAILED: the committed panels contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T229 screens ok: {len(panels)} distinct panels of {counts["records"]} records, every one drawn exactly by the routine; {counts}')
    state, bad = state_counts(panels)
    if bad:
        raise SystemExit(f'T229 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T229 states ok: {state}')
    else:
        print('T229 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T229 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T229 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T229', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
