#!/usr/bin/env python3
"""T537 (F532): ten routines of segment `1B55` (`1D7E 1E90 1F46 2700 2EFA 311E 321F 3323 35F5 38CA`).

    python3 runs/T529/check.py --check       the listing (digest of each routine, every instruction), the rules (model.py)
                                             against the machine code on seeded random states, the call sites
    python3 runs/T529/check.py --record      write ten-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'ten-r0001.json'


def _load(name):
    spec = importlib.util.spec_from_file_location(f't537_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
NAMES = list(ORACLE.ENTRIES)
SEGMENTS = {name: '1B55' for name in NAMES}
FILES = {'1D7E': 'seg_1B55_03.asm', '1E90': 'seg_1B55_03.asm', '1F46': 'seg_1B55_04.asm', '2700': 'seg_1B55_04.asm',
         '2EFA': 'seg_1B55_05.asm', '311E': 'seg_1B55_05.asm', '321F': 'seg_1B55_05.asm', '3323': 'seg_1B55_05.asm',
         '35F5': 'seg_1B55_06.asm', '38CA': 'seg_1B55_06.asm'}

PINS = {    # routine: (sha256 of the routine's listing lines, number of lines)
    '1D7E': ('f4fc85d1f5aa43cf1138ccc46c008bd2288a376868b77bddffbbc8c519a2a7ad', 111),
    '1E90': ('19b816bf18bda31915ce73b5d1f770c0e1f21f5545991b48c48b1994adfc8626', 44),
    '1F46': ('204b2751c055518447b00ddc62864e852abef531834a342993fa9176f7ca6091', 74),
    '2700': ('5175fb986b85a49a85e9ca6bef9c9f378ea66c9fd01a0baee7488b398b374741', 21),
    '2EFA': ('0d0a85ee301b09a91a9fa558b7a8b695a0472fcb023159c9e6e80c79983ce33a', 231),
    '311E': ('8d305533ecc224555bbb6a18ccde736fe2bd71a55b64b0c423c584246157f0e6', 101),
    '321F': ('040a1d21d2ba5436c3b9830ba2854c08be273d35f13b1b35e1c47973afe04ba1', 99),
    '3323': ('2ace13c7d9dc28fa92240f88c72148c00f89d4ee29fbdd6fd6eab0225bfbeed2', 128),
    '35F5': ('f1a71a502e4ac8909e8023113a64215b9e7d319ddac94df36784637cdedf7d62', 35),
    '38CA': ('868958169c997fe7adccafd7e91e296805a5b87b4d0d1f926c14f6692f9d34a8', 16),
}
CITED = [   # (routine, address, the listing's text): every instruction of the ten
    ('1D7E', '1D7E', 'enter 0x18, 0'),
    ('1D7E', '1D82', 'mov ax, word ptr [bp + 0xa]'),
    ('1D7E', '1D85', 'shl ax, 2'),
    ('1D7E', '1D88', 'les di, ptr [0xdcc8]'),
    ('1D7E', '1D8C', 'add di, ax'),
    ('1D7E', '1D8E', 'mov word ptr [bp - 0x18], di'),
    ('1D7E', '1D91', 'mov word ptr [bp - 0x16], es'),
    ('1D7E', '1D94', 'mov al, byte ptr es:[di + 3]'),
    ('1D7E', '1D98', 'xor ah, ah'),
    ('1D7E', '1D9A', 'xor dx, dx'),
    ('1D7E', '1D9C', 'push dx'),
    ('1D7E', '1D9D', 'push ax'),
    ('1D7E', '1D9E', 'push 0'),
    ('1D7E', '1DA0', 'push 1'),
    ('1D7E', '1DA2', 'call far 24BC:04C0'),
    ('1D7E', '1DA7', 'mov byte ptr [bp - 1], al'),
    ('1D7E', '1DAA', 'les di, ptr [bp - 0x18]'),
    ('1D7E', '1DAD', 'mov al, byte ptr es:[di + 2]'),
    ('1D7E', '1DB1', 'xor ah, ah'),
    ('1D7E', '1DB3', 'mov word ptr [bp - 4], ax'),
    ('1D7E', '1DB6', 'cmp word ptr [bp - 4], 0xb0'),
    ('1D7E', '1DBB', 'jbe 0x1dc2'),
    ('1D7E', '1DBD', 'mov word ptr [bp - 4], 0xb0'),
    ('1D7E', '1DC2', 'cmp word ptr [bp + 0xa], 0x3be'),
    ('1D7E', '1DC7', 'jne 0x1de4'),
    ('1D7E', '1DC9', 'cmp byte ptr [0xdcd8], 9'),
    ('1D7E', '1DCE', 'jne 0x1de4'),
    ('1D7E', '1DD0', 'mov di, 0x1d73'),
    ('1D7E', '1DD3', 'push cs'),
    ('1D7E', '1DD4', 'push di'),
    ('1D7E', '1DD5', 'lea di, [bp - 0x14]'),
    ('1D7E', '1DD8', 'push ss'),
    ('1D7E', '1DD9', 'push di'),
    ('1D7E', '1DDA', 'push 0xf'),
    ('1D7E', '1DDC', 'call far 26C9:0B6D'),
    ('1D7E', '1DE1', 'jmp 0x1e69'),
    ('1D7E', '1DE4', 'cmp byte ptr [bp - 1], 1'),
    ('1D7E', '1DE8', 'je 0x1e2f'),
    ('1D7E', '1DEA', 'mov ax, word ptr [bp - 4]'),
    ('1D7E', '1DED', 'xor dx, dx'),
    ('1D7E', '1DEF', 'add ax, 0xffff'),
    ('1D7E', '1DF2', 'adc dx, -1'),
    ('1D7E', '1DF5', 'mov cx, 0x10'),
    ('1D7E', '1DF8', 'xor bx, bx'),
    ('1D7E', '1DFA', 'call far 26C9:0A67'),
    ('1D7E', '1DFF', 'add ax, 1'),
    ('1D7E', '1E02', 'adc dx, 0'),
    ('1D7E', '1E05', 'mov dx, ax'),
    ('1D7E', '1E07', 'mov al, byte ptr [bp - 1]'),
    ('1D7E', '1E0A', 'cwde'),
    ('1D7E', '1E0B', 'imul di, ax, 0xc'),
    ('1D7E', '1E0E', 'add di, dx'),
    ('1D7E', '1E10', 'mov al, byte ptr [di + 0xfe0]'),
    ('1D7E', '1E14', 'xor ah, ah'),
    ('1D7E', '1E16', 'mov di, ax'),
    ('1D7E', '1E18', 'shl di, 4'),
    ('1D7E', '1E1B', 'add di, 0x8a0c'),
    ('1D7E', '1E1F', 'push ds'),
    ('1D7E', '1E20', 'push di'),
    ('1D7E', '1E21', 'lea di, [bp - 0x14]'),
    ('1D7E', '1E24', 'push ss'),
    ('1D7E', '1E25', 'push di'),
    ('1D7E', '1E26', 'push 0xf'),
    ('1D7E', '1E28', 'call far 26C9:0B6D'),
    ('1D7E', '1E2D', 'jmp 0x1e69'),
    ('1D7E', '1E2F', 'mov ax, word ptr [bp - 4]'),
    ('1D7E', '1E32', 'xor dx, dx'),
    ('1D7E', '1E34', 'add ax, 0xffff'),
    ('1D7E', '1E37', 'adc dx, -1'),
    ('1D7E', '1E3A', 'mov cx, 8'),
    ('1D7E', '1E3D', 'xor bx, bx'),
    ('1D7E', '1E3F', 'call far 26C9:0A67'),
    ('1D7E', '1E44', 'add ax, 1'),
    ('1D7E', '1E47', 'adc dx, 0'),
    ('1D7E', '1E4A', 'mov di, ax'),
    ('1D7E', '1E4C', 'mov al, byte ptr [di + 0xfe1]'),
    ('1D7E', '1E50', 'xor ah, ah'),
    ('1D7E', '1E52', 'mov di, ax'),
    ('1D7E', '1E54', 'shl di, 4'),
    ('1D7E', '1E57', 'add di, 0x8a0c'),
    ('1D7E', '1E5B', 'push ds'),
    ('1D7E', '1E5C', 'push di'),
    ('1D7E', '1E5D', 'lea di, [bp - 0x14]'),
    ('1D7E', '1E60', 'push ss'),
    ('1D7E', '1E61', 'push di'),
    ('1D7E', '1E62', 'push 0xf'),
    ('1D7E', '1E64', 'call far 26C9:0B6D'),
    ('1D7E', '1E69', 'mov al, byte ptr [bp - 0x13]'),
    ('1D7E', '1E6C', 'push ax'),
    ('1D7E', '1E6D', 'call far 26C9:1986'),
    ('1D7E', '1E72', 'mov byte ptr [bp - 0x13], al'),
    ('1D7E', '1E75', 'lea di, [bp - 0x14]'),
    ('1D7E', '1E78', 'push ss'),
    ('1D7E', '1E79', 'push di'),
    ('1D7E', '1E7A', 'mov al, byte ptr [bp + 8]'),
    ('1D7E', '1E7D', 'push ax'),
    ('1D7E', '1E7E', 'mov al, byte ptr [bp + 6]'),
    ('1D7E', '1E81', 'push ax'),
    ('1D7E', '1E82', 'mov di, 0xdd5c'),
    ('1D7E', '1E85', 'push ds'),
    ('1D7E', '1E86', 'push di'),
    ('1D7E', '1E87', 'call far 232A:0283'),
    ('1D7E', '1E8C', 'leave'),
    ('1D7E', '1E8D', 'retf 6'),
    ('1E90', '1E90', 'enter 0x100, 0'),
    ('1E90', '1E94', 'imul ax, word ptr [bp + 0xa], 0xb'),
    ('1E90', '1E98', 'les di, ptr [0xdccc]'),
    ('1E90', '1E9C', 'add di, ax'),
    ('1E90', '1E9E', 'push es'),
    ('1E90', '1E9F', 'push di'),
    ('1E90', '1EA0', 'mov al, byte ptr [bp + 8]'),
    ('1E90', '1EA3', 'push ax'),
    ('1E90', '1EA4', 'mov al, byte ptr [bp + 6]'),
    ('1E90', '1EA7', 'push ax'),
    ('1E90', '1EA8', 'mov di, 0xdd5c'),
    ('1E90', '1EAB', 'push ds'),
    ('1E90', '1EAC', 'push di'),
    ('1E90', '1EAD', 'call far 232A:0283'),
    ('1E90', '1EB2', 'lea di, [bp - 0x100]'),
    ('1E90', '1EB6', 'push ss'),
    ('1E90', '1EB7', 'push di'),
    ('1E90', '1EB8', 'mov ax, word ptr [bp + 0xa]'),
    ('1E90', '1EBB', 'les di, ptr [0xdcd4]'),
    ('1E90', '1EBF', 'add di, ax'),
    ('1E90', '1EC1', 'mov al, byte ptr es:[di]'),
    ('1E90', '1EC4', 'push ax'),
    ('1E90', '1EC5', 'call far 26C9:0C6F'),
    ('1E90', '1ECA', 'mov al, byte ptr [bp + 8]'),
    ('1E90', '1ECD', 'push ax'),
    ('1E90', '1ECE', 'imul ax, word ptr [bp + 0xa], 0xb'),
    ('1E90', '1ED2', 'les di, ptr [0xdccc]'),
    ('1E90', '1ED6', 'add di, ax'),
    ('1E90', '1ED8', 'mov al, byte ptr es:[di]'),
    ('1E90', '1EDB', 'xor ah, ah'),
    ('1E90', '1EDD', 'inc ax'),
    ('1E90', '1EDE', 'mov dx, ax'),
    ('1E90', '1EE0', 'mov ax, word ptr [bp + 6]'),
    ('1E90', '1EE3', 'sub ax, dx'),
    ('1E90', '1EE5', 'push ax'),
    ('1E90', '1EE6', 'mov di, 0xdd5c'),
    ('1E90', '1EE9', 'push ds'),
    ('1E90', '1EEA', 'push di'),
    ('1E90', '1EEB', 'call far 232A:0283'),
    ('1E90', '1EF0', 'leave'),
    ('1E90', '1EF1', 'retf 6'),
    ('1F46', '1F46', 'enter 0xa, 0'),
    ('1F46', '1F4A', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('1F46', '1F4E', 'les di, ptr [0xd7c2]'),
    ('1F46', '1F52', 'add di, ax'),
    ('1F46', '1F54', 'add di, 0xffc2'),
    ('1F46', '1F58', 'mov word ptr [bp - 0xa], di'),
    ('1F46', '1F5B', 'mov word ptr [bp - 8], es'),
    ('1F46', '1F5E', 'mov di, 0x39aa'),
    ('1F46', '1F61', 'push ds'),
    ('1F46', '1F62', 'push di'),
    ('1F46', '1F63', 'mov di, 0xdd5c'),
    ('1F46', '1F66', 'push ds'),
    ('1F46', '1F67', 'push di'),
    ('1F46', '1F68', 'call far 232A:052F'),
    ('1F46', '1F6D', 'push word ptr [bp + 6]'),
    ('1F46', '1F70', 'push 2'),
    ('1F46', '1F72', 'push 0x22'),
    ('1F46', '1F74', 'push cs'),
    ('1F46', '1F75', 'call 0xee3'),
    ('1F46', '1F78', 'mov word ptr [bp - 4], 4'),
    ('1F46', '1F7D', 'mov byte ptr [bp - 1], 0'),
    ('1F46', '1F81', 'jmp 0x1f86'),
    ('1F46', '1F83', 'inc byte ptr [bp - 1]'),
    ('1F46', '1F86', 'mov al, byte ptr [bp - 1]'),
    ('1F46', '1F89', 'cwde'),
    ('1F46', '1F8A', 'shl ax, 1'),
    ('1F46', '1F8C', 'les di, ptr [bp - 0xa]'),
    ('1F46', '1F8F', 'add di, ax'),
    ('1F46', '1F91', 'mov ax, word ptr es:[di + 0x28]'),
    ('1F46', '1F95', 'mov word ptr [bp - 6], ax'),
    ('1F46', '1F98', 'cmp word ptr [bp - 6], 0'),
    ('1F46', '1F9C', 'je 0x1fe3'),
    ('1F46', '1F9E', 'push word ptr [bp - 6]'),
    ('1F46', '1FA1', 'push word ptr [bp - 4]'),
    ('1F46', '1FA4', 'push 0x35'),
    ('1F46', '1FA6', 'push cs'),
    ('1F46', '1FA7', 'call 0x1e90'),
    ('1F46', '1FAA', 'mov ax, word ptr [bp - 6]'),
    ('1F46', '1FAD', 'les di, ptr [0xdcd0]'),
    ('1F46', '1FB1', 'add di, ax'),
    ('1F46', '1FB3', 'mov al, byte ptr es:[di]'),
    ('1F46', '1FB6', 'xor ah, ah'),
    ('1F46', '1FB8', 'mov di, ax'),
    ('1F46', '1FBA', 'shl di, 4'),
    ('1F46', '1FBD', 'add di, 0x9a2c'),
    ('1F46', '1FC1', 'push ds'),
    ('1F46', '1FC2', 'push di'),
    ('1F46', '1FC3', 'mov ax, word ptr [bp - 4]'),
    ('1F46', '1FC6', 'inc ax'),
    ('1F46', '1FC7', 'push ax'),
    ('1F46', '1FC8', 'push 0x35'),
    ('1F46', '1FCA', 'mov di, 0xdd5c'),
    ('1F46', '1FCD', 'push ds'),
    ('1F46', '1FCE', 'push di'),
    ('1F46', '1FCF', 'call far 232A:0283'),
    ('1F46', '1FD4', 'push word ptr [bp - 6]'),
    ('1F46', '1FD7', 'mov ax, word ptr [bp - 4]'),
    ('1F46', '1FDA', 'inc ax'),
    ('1F46', '1FDB', 'inc ax'),
    ('1F46', '1FDC', 'push ax'),
    ('1F46', '1FDD', 'push 0x35'),
    ('1F46', '1FDF', 'push cs'),
    ('1F46', '1FE0', 'call 0x1d7e'),
    ('1F46', '1FE3', 'add word ptr [bp - 4], 4'),
    ('1F46', '1FE7', 'cmp byte ptr [bp - 1], 4'),
    ('1F46', '1FEB', 'jne 0x1f83'),
    ('1F46', '1FED', 'leave'),
    ('1F46', '1FEE', 'retf 2'),
    ('2700', '2700', 'enter 8, 0'),
    ('2700', '2704', 'mov di, word ptr [bp + 6]'),
    ('2700', '2707', 'mov al, byte ptr [di - 0x261b]'),
    ('2700', '270B', 'xor ah, ah'),
    ('2700', '270D', 'xor dx, dx'),
    ('2700', '270F', 'mov word ptr [bp - 8], ax'),
    ('2700', '2712', 'mov word ptr [bp - 6], dx'),
    ('2700', '2715', 'mov ax, word ptr [bp - 8]'),
    ('2700', '2718', 'mov dx, word ptr [bp - 6]'),
    ('2700', '271B', 'mov cx, 0x3e8'),
    ('2700', '271E', 'xor bx, bx'),
    ('2700', '2720', 'call far 26C9:0A2A'),
    ('2700', '2725', 'mov word ptr [bp - 4], ax'),
    ('2700', '2728', 'mov word ptr [bp - 2], dx'),
    ('2700', '272B', 'mov ax, word ptr [bp - 4]'),
    ('2700', '272E', 'mov dx, word ptr [bp - 2]'),
    ('2700', '2731', 'leave'),
    ('2700', '2732', 'retf 2'),
    ('2EFA', '2EFA', 'enter 0x106, 0'),
    ('2EFA', '2EFE', 'imul ax, word ptr [bp + 8], 0x3e'),
    ('2EFA', '2F02', 'les di, ptr [0xd7c2]'),
    ('2EFA', '2F06', 'add di, ax'),
    ('2EFA', '2F08', 'add di, 0xffc2'),
    ('2EFA', '2F0C', 'mov word ptr [bp - 6], di'),
    ('2EFA', '2F0F', 'mov word ptr [bp - 4], es'),
    ('2EFA', '2F12', 'mov di, 0x23d8'),
    ('2EFA', '2F15', 'push ds'),
    ('2EFA', '2F16', 'push di'),
    ('2EFA', '2F17', 'mov di, 0xdd5c'),
    ('2EFA', '2F1A', 'push ds'),
    ('2EFA', '2F1B', 'push di'),
    ('2EFA', '2F1C', 'call far 232A:052F'),
    ('2EFA', '2F21', 'mov word ptr [bp - 2], 1'),
    ('2EFA', '2F26', 'jmp 0x2f2b'),
    ('2EFA', '2F28', 'inc word ptr [bp - 2]'),
    ('2EFA', '2F2B', 'mov ax, word ptr [bp - 2]'),
    ('2EFA', '2F2E', 'mov di, word ptr [bp + 8]'),
    ('2EFA', '2F31', 'mov si, di'),
    ('2EFA', '2F33', 'shl di, 1'),
    ('2EFA', '2F35', 'add di, si'),
    ('2EFA', '2F37', 'add di, ax'),
    ('2EFA', '2F39', 'mov al, byte ptr [di - 0x256e]'),
    ('2EFA', '2F3D', 'push ax'),
    ('2EFA', '2F3E', 'mov di, 0x2ef8'),
    ('2EFA', '2F41', 'push cs'),
    ('2EFA', '2F42', 'push di'),
    ('2EFA', '2F43', 'push 6'),
    ('2EFA', '2F45', 'mov di, word ptr [bp - 2]'),
    ('2EFA', '2F48', 'mov al, byte ptr [di + 0x108b]'),
    ('2EFA', '2F4C', 'push ax'),
    ('2EFA', '2F4D', 'mov di, 0xdd5c'),
    ('2EFA', '2F50', 'push ds'),
    ('2EFA', '2F51', 'push di'),
    ('2EFA', '2F52', 'call far 232A:041B'),
    ('2EFA', '2F57', 'cmp word ptr [bp - 2], 3'),
    ('2EFA', '2F5B', 'jne 0x2f28'),
    ('2EFA', '2F5D', 'push word ptr [bp + 8]'),
    ('2EFA', '2F60', 'push 4'),
    ('2EFA', '2F62', 'push 0x35'),
    ('2EFA', '2F64', 'push cs'),
    ('2EFA', '2F65', 'call 0xf3b'),
    ('2EFA', '2F68', 'mov ax, word ptr [bp + 8]'),
    ('2EFA', '2F6B', 'les di, ptr [0xd7b6]'),
    ('2EFA', '2F6F', 'add di, ax'),
    ('2EFA', '2F71', 'mov al, byte ptr es:[di - 1]'),
    ('2EFA', '2F75', 'xor ah, ah'),
    ('2EFA', '2F77', 'mov di, ax'),
    ('2EFA', '2F79', 'shl di, 4'),
    ('2EFA', '2F7C', 'add di, 0x9a2c'),
    ('2EFA', '2F80', 'push ds'),
    ('2EFA', '2F81', 'push di'),
    ('2EFA', '2F82', 'push 8'),
    ('2EFA', '2F84', 'push 0x35'),
    ('2EFA', '2F86', 'mov di, 0xdd5c'),
    ('2EFA', '2F89', 'push ds'),
    ('2EFA', '2F8A', 'push di'),
    ('2EFA', '2F8B', 'call far 232A:0283'),
    ('2EFA', '2F90', 'les di, ptr [bp - 6]'),
    ('2EFA', '2F93', 'mov al, byte ptr es:[di + 0x37]'),
    ('2EFA', '2F97', 'cwde'),
    ('2EFA', '2F98', 'mov di, ax'),
    ('2EFA', '2F9A', 'shl di, 4'),
    ('2EFA', '2F9D', 'add di, 0xdce6'),
    ('2EFA', '2FA1', 'push ds'),
    ('2EFA', '2FA2', 'push di'),
    ('2EFA', '2FA3', 'push 0xa'),
    ('2EFA', '2FA5', 'push 0x35'),
    ('2EFA', '2FA7', 'mov di, 0xdd5c'),
    ('2EFA', '2FAA', 'push ds'),
    ('2EFA', '2FAB', 'push di'),
    ('2EFA', '2FAC', 'call far 232A:0283'),
    ('2EFA', '2FB1', 'lea di, [bp - 0x106]'),
    ('2EFA', '2FB5', 'push ss'),
    ('2EFA', '2FB6', 'push di'),
    ('2EFA', '2FB7', 'les di, ptr [bp - 6]'),
    ('2EFA', '2FBA', 'mov al, byte ptr es:[di + 0x36]'),
    ('2EFA', '2FBE', 'xor ah, ah'),
    ('2EFA', '2FC0', 'xor dx, dx'),
    ('2EFA', '2FC2', 'push dx'),
    ('2EFA', '2FC3', 'push ax'),
    ('2EFA', '2FC4', 'call far 232A:07C9'),
    ('2EFA', '2FC9', 'push 0xc'),
    ('2EFA', '2FCB', 'push 0x35'),
    ('2EFA', '2FCD', 'mov di, 0xdd5c'),
    ('2EFA', '2FD0', 'push ds'),
    ('2EFA', '2FD1', 'push di'),
    ('2EFA', '2FD2', 'call far 232A:0283'),
    ('2EFA', '2FD7', 'lea di, [bp - 0x106]'),
    ('2EFA', '2FDB', 'push ss'),
    ('2EFA', '2FDC', 'push di'),
    ('2EFA', '2FDD', 'push word ptr [bp + 8]'),
    ('2EFA', '2FE0', 'push cs'),
    ('2EFA', '2FE1', 'call 0x2700'),
    ('2EFA', '2FE4', 'push dx'),
    ('2EFA', '2FE5', 'push ax'),
    ('2EFA', '2FE6', 'call far 232A:07C9'),
    ('2EFA', '2FEB', 'push 0xe'),
    ('2EFA', '2FED', 'push 0x35'),
    ('2EFA', '2FEF', 'mov di, 0xdd5c'),
    ('2EFA', '2FF2', 'push ds'),
    ('2EFA', '2FF3', 'push di'),
    ('2EFA', '2FF4', 'call far 232A:0283'),
    ('2EFA', '2FF9', 'push 0'),
    ('2EFA', '2FFB', 'push 0xb'),
    ('2EFA', '2FFD', 'mov di, word ptr [bp + 8]'),
    ('2EFA', '3000', 'mov al, byte ptr [di - 0x26cb]'),
    ('2EFA', '3004', 'xor ah, ah'),
    ('2EFA', '3006', 'cdq'),
    ('2EFA', '3007', 'mov cx, 0x12'),
    ('2EFA', '300A', 'idiv cx'),
    ('2EFA', '300C', 'cdq'),
    ('2EFA', '300D', 'push dx'),
    ('2EFA', '300E', 'push ax'),
    ('2EFA', '300F', 'call far 24BC:04FA'),
    ('2EFA', '3014', 'mov di, ax'),
    ('2EFA', '3016', 'mov al, byte ptr [di - 0x6c14]'),
    ('2EFA', '301A', 'xor ah, ah'),
    ('2EFA', '301C', 'mov di, ax'),
    ('2EFA', '301E', 'shl di, 4'),
    ('2EFA', '3021', 'add di, 0x8a0c'),
    ('2EFA', '3025', 'push ds'),
    ('2EFA', '3026', 'push di'),
    ('2EFA', '3027', 'push 0x10'),
    ('2EFA', '3029', 'push 0x35'),
    ('2EFA', '302B', 'mov di, 0xdd5c'),
    ('2EFA', '302E', 'push ds'),
    ('2EFA', '302F', 'push di'),
    ('2EFA', '3030', 'call far 232A:0283'),
    ('2EFA', '3035', 'lea di, [bp - 0x106]'),
    ('2EFA', '3039', 'push ss'),
    ('2EFA', '303A', 'push di'),
    ('2EFA', '303B', 'les di, ptr [bp - 6]'),
    ('2EFA', '303E', 'mov al, byte ptr es:[di + 0x32]'),
    ('2EFA', '3042', 'xor ah, ah'),
    ('2EFA', '3044', 'xor dx, dx'),
    ('2EFA', '3046', 'push dx'),
    ('2EFA', '3047', 'push ax'),
    ('2EFA', '3048', 'call far 232A:07C9'),
    ('2EFA', '304D', 'push 0x12'),
    ('2EFA', '304F', 'push 0x35'),
    ('2EFA', '3051', 'mov di, 0xdd5c'),
    ('2EFA', '3054', 'push ds'),
    ('2EFA', '3055', 'push di'),
    ('2EFA', '3056', 'call far 232A:0283'),
    ('2EFA', '305B', 'les di, ptr [0xd7d2]'),
    ('2EFA', '305F', 'mov word ptr [bp - 0xa], di'),
    ('2EFA', '3062', 'mov word ptr [bp - 8], es'),
    ('2EFA', '3065', 'mov al, 0'),
    ('2EFA', '3067', 'or al, al'),
    ('2EFA', '3069', 'jne 0x3095'),
    ('2EFA', '306B', 'cmp byte ptr [bp + 6], 0'),
    ('2EFA', '306F', 'jne 0x3097'),
    ('2EFA', '3071', 'push word ptr [bp + 8]'),
    ('2EFA', '3074', 'push cs'),
    ('2EFA', '3075', 'call 0xe7a'),
    ('2EFA', '3078', 'or al, al'),
    ('2EFA', '307A', 'jne 0x3097'),
    ('2EFA', '307C', 'les di, ptr [bp - 0xa]'),
    ('2EFA', '307F', 'mov al, byte ptr es:[di + 0x19]'),
    ('2EFA', '3083', 'xor ah, ah'),
    ('2EFA', '3085', 'cmp ax, word ptr [bp + 8]'),
    ('2EFA', '3088', 'je 0x3097'),
    ('2EFA', '308A', 'mov al, byte ptr es:[di + 0x1a]'),
    ('2EFA', '308E', 'xor ah, ah'),
    ('2EFA', '3090', 'cmp ax, word ptr [bp + 8]'),
    ('2EFA', '3093', 'je 0x3097'),
    ('2EFA', '3095', 'jmp 0x3104'),
    ('2EFA', '3097', 'mov di, 0x2522'),
    ('2EFA', '309A', 'push ds'),
    ('2EFA', '309B', 'push di'),
    ('2EFA', '309C', 'mov di, 0xdd5c'),
    ('2EFA', '309F', 'push ds'),
    ('2EFA', '30A0', 'push di'),
    ('2EFA', '30A1', 'call far 232A:052F'),
    ('2EFA', '30A6', 'mov word ptr [0xdd64], 0x70'),
    ('2EFA', '30AC', 'push word ptr [bp + 8]'),
    ('2EFA', '30AF', 'push cs'),
    ('2EFA', '30B0', 'call 0xe7a'),
    ('2EFA', '30B3', 'or al, al'),
    ('2EFA', '30B5', 'je 0x30e2'),
    ('2EFA', '30B7', 'mov al, byte ptr [0xdcba]'),
    ('2EFA', '30BA', 'xor ah, ah'),
    ('2EFA', '30BC', 'cmp ax, word ptr [bp + 8]'),
    ('2EFA', '30BF', 'mov al, 0'),
    ('2EFA', '30C1', 'je 0x30c4'),
    ('2EFA', '30C3', 'inc ax'),
    ('2EFA', '30C4', 'xor ah, ah'),
    ('2EFA', '30C6', 'inc ax'),
    ('2EFA', '30C7', 'imul ax, ax, 0x5e'),
    ('2EFA', '30CA', 'les di, ptr [0xdcc4]'),
    ('2EFA', '30CE', 'add di, ax'),
    ('2EFA', '30D0', 'push word ptr es:[di - 0xa]'),
    ('2EFA', '30D4', 'push word ptr es:[di - 0xc]'),
    ('2EFA', '30D8', 'push 0x14'),
    ('2EFA', '30DA', 'push 0x36'),
    ('2EFA', '30DC', 'push cs'),
    ('2EFA', '30DD', 'call 0x101e'),
    ('2EFA', '30E0', 'jmp 0x30f3'),
    ('2EFA', '30E2', 'push word ptr [bp + 8]'),
    ('2EFA', '30E5', 'push cs'),
    ('2EFA', '30E6', 'call 0x357b'),
    ('2EFA', '30E9', 'push dx'),
    ('2EFA', '30EA', 'push ax'),
    ('2EFA', '30EB', 'push 0x14'),
    ('2EFA', '30ED', 'push 0x36'),
    ('2EFA', '30EF', 'push cs'),
    ('2EFA', '30F0', 'call 0x101e'),
    ('2EFA', '30F3', 'push word ptr [bp + 8]'),
    ('2EFA', '30F6', 'push cs'),
    ('2EFA', '30F7', 'call 0x364e'),
    ('2EFA', '30FA', 'push dx'),
    ('2EFA', '30FB', 'push ax'),
    ('2EFA', '30FC', 'push 0x16'),
    ('2EFA', '30FE', 'push 0x36'),
    ('2EFA', '3100', 'push cs'),
    ('2EFA', '3101', 'call 0x101e'),
    ('2EFA', '3104', 'leave'),
    ('2EFA', '3105', 'retf 4'),
    ('311E', '311E', 'enter 0xa, 0'),
    ('311E', '3122', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('311E', '3126', 'les di, ptr [0xd7c2]'),
    ('311E', '312A', 'add di, ax'),
    ('311E', '312C', 'add di, 0xffc2'),
    ('311E', '3130', 'mov word ptr [bp - 6], di'),
    ('311E', '3133', 'mov word ptr [bp - 4], es'),
    ('311E', '3136', 'xor ax, ax'),
    ('311E', '3138', 'mov word ptr [0xd1d4], ax'),
    ('311E', '313B', 'xor ax, ax'),
    ('311E', '313D', 'mov word ptr [0xd1d6], ax'),
    ('311E', '3140', 'xor ax, ax'),
    ('311E', '3142', 'mov word ptr [0xd1da], ax'),
    ('311E', '3145', 'xor ax, ax'),
    ('311E', '3147', 'mov word ptr [0xd1d8], ax'),
    ('311E', '314A', 'mov word ptr [bp - 2], 1'),
    ('311E', '314F', 'jmp 0x3154'),
    ('311E', '3151', 'inc word ptr [bp - 2]'),
    ('311E', '3154', 'mov ax, word ptr [bp - 2]'),
    ('311E', '3157', 'shl ax, 1'),
    ('311E', '3159', 'les di, ptr [bp - 6]'),
    ('311E', '315C', 'add di, ax'),
    ('311E', '315E', 'push word ptr es:[di - 2]'),
    ('311E', '3162', 'push cs'),
    ('311E', '3163', 'call 0x4f89'),
    ('311E', '3166', 'or al, al'),
    ('311E', '3168', 'jne 0x31d1'),
    ('311E', '316A', 'mov ax, word ptr [bp - 2]'),
    ('311E', '316D', 'shl ax, 1'),
    ('311E', '316F', 'les di, ptr [bp - 6]'),
    ('311E', '3172', 'add di, ax'),
    ('311E', '3174', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('311E', '3179', 'les di, ptr [0xd7be]'),
    ('311E', '317D', 'add di, ax'),
    ('311E', '317F', 'mov word ptr [bp - 0xa], di'),
    ('311E', '3182', 'mov word ptr [bp - 8], es'),
    ('311E', '3185', 'mov al, byte ptr es:[di + 6]'),
    ('311E', '3189', 'cwde'),
    ('311E', '318A', 'cdq'),
    ('311E', '318B', 'push dx'),
    ('311E', '318C', 'push ax'),
    ('311E', '318D', 'push 0'),
    ('311E', '318F', 'push 0x20'),
    ('311E', '3191', 'call far 24BC:04FA'),
    ('311E', '3196', 'add word ptr [0xd1d4], ax'),
    ('311E', '319A', 'les di, ptr [bp - 0xa]'),
    ('311E', '319D', 'cmp byte ptr es:[di + 8], 0'),
    ('311E', '31A2', 'jle 0x31ad'),
    ('311E', '31A4', 'mov al, byte ptr es:[di + 7]'),
    ('311E', '31A8', 'cwde'),
    ('311E', '31A9', 'add word ptr [0xd1d6], ax'),
    ('311E', '31AD', 'mov ax, word ptr [bp - 2]'),
    ('311E', '31B0', 'shl ax, 1'),
    ('311E', '31B2', 'les di, ptr [bp - 6]'),
    ('311E', '31B5', 'add di, ax'),
    ('311E', '31B7', 'push word ptr es:[di - 2]'),
    ('311E', '31BB', 'push cs'),
    ('311E', '31BC', 'call 0x4e0c'),
    ('311E', '31BF', 'xor ah, ah'),
    ('311E', '31C1', 'add word ptr [0xd1da], ax'),
    ('311E', '31C5', 'les di, ptr [bp - 0xa]'),
    ('311E', '31C8', 'mov al, byte ptr es:[di + 8]'),
    ('311E', '31CC', 'cwde'),
    ('311E', '31CD', 'add word ptr [0xd1d8], ax'),
    ('311E', '31D1', 'cmp word ptr [bp - 2], 0xb'),
    ('311E', '31D5', 'je 0x31da'),
    ('311E', '31D7', 'jmp 0x3151'),
    ('311E', '31DA', 'mov ax, word ptr [0xd1d4]'),
    ('311E', '31DD', 'xor dx, dx'),
    ('311E', '31DF', 'mov cx, 0xb'),
    ('311E', '31E2', 'div cx'),
    ('311E', '31E4', 'mov word ptr [0xd1d4], ax'),
    ('311E', '31E7', 'mov ax, word ptr [0xd1d6]'),
    ('311E', '31EA', 'xor dx, dx'),
    ('311E', '31EC', 'mov cx, 0xb'),
    ('311E', '31EF', 'div cx'),
    ('311E', '31F1', 'mov word ptr [0xd1d6], ax'),
    ('311E', '31F4', 'mov ax, word ptr [0xd1da]'),
    ('311E', '31F7', 'xor dx, dx'),
    ('311E', '31F9', 'mov cx, 0xb'),
    ('311E', '31FC', 'div cx'),
    ('311E', '31FE', 'mov word ptr [0xd1da], ax'),
    ('311E', '3201', 'mov ax, word ptr [0xd1d8]'),
    ('311E', '3204', 'xor dx, dx'),
    ('311E', '3206', 'mov cx, 0xb'),
    ('311E', '3209', 'div cx'),
    ('311E', '320B', 'mov word ptr [0xd1d8], ax'),
    ('311E', '320E', 'cmp word ptr [0xd1d4], 1'),
    ('311E', '3213', 'jae 0x321b'),
    ('311E', '3215', 'mov word ptr [0xd1d4], 1'),
    ('311E', '321B', 'leave'),
    ('311E', '321C', 'retf 2'),
    ('321F', '321F', 'enter 0xa, 0'),
    ('321F', '3223', 'push word ptr [bp + 6]'),
    ('321F', '3226', 'push 1'),
    ('321F', '3228', 'push 0'),
    ('321F', '322A', 'push cs'),
    ('321F', '322B', 'call 0x50eb'),
    ('321F', '322E', 'mov word ptr [bp - 2], 1'),
    ('321F', '3233', 'jmp 0x3238'),
    ('321F', '3235', 'inc word ptr [bp - 2]'),
    ('321F', '3238', 'mov di, word ptr [bp - 2]'),
    ('321F', '323B', 'shl di, 2'),
    ('321F', '323E', 'mov ax, word ptr [di - 0x298a]'),
    ('321F', '3242', 'shr ax, 2'),
    ('321F', '3245', 'mov di, word ptr [bp - 2]'),
    ('321F', '3248', 'shl di, 2'),
    ('321F', '324B', 'mov word ptr [di - 0x298a], ax'),
    ('321F', '324F', 'cmp word ptr [bp - 2], 3'),
    ('321F', '3253', 'jne 0x3235'),
    ('321F', '3255', 'xor ax, ax'),
    ('321F', '3257', 'mov word ptr [bp - 2], ax'),
    ('321F', '325A', 'jmp 0x325f'),
    ('321F', '325C', 'inc word ptr [bp - 2]'),
    ('321F', '325F', 'mov di, word ptr [bp - 2]'),
    ('321F', '3262', 'shl di, 2'),
    ('321F', '3265', 'cmp word ptr [di - 0x298a], 0x100'),
    ('321F', '326B', 'jbe 0x3279'),
    ('321F', '326D', 'mov di, word ptr [bp - 2]'),
    ('321F', '3270', 'shl di, 2'),
    ('321F', '3273', 'mov word ptr [di - 0x298a], 0x100'),
    ('321F', '3279', 'mov ax, word ptr [bp - 2]'),
    ('321F', '327C', 'add ax, 9'),
    ('321F', '327F', 'push ax'),
    ('321F', '3280', 'push 0x27'),
    ('321F', '3282', 'mov di, word ptr [bp - 2]'),
    ('321F', '3285', 'shl di, 2'),
    ('321F', '3288', 'mov ax, word ptr [di - 0x298a]'),
    ('321F', '328C', 'shr ax, 4'),
    ('321F', '328F', 'push ax'),
    ('321F', '3290', 'call far 232A:0203'),
    ('321F', '3295', 'cmp word ptr [bp - 2], 3'),
    ('321F', '3299', 'jne 0x325c'),
    ('321F', '329B', 'xor ax, ax'),
    ('321F', '329D', 'mov word ptr [bp - 6], ax'),
    ('321F', '32A0', 'mov word ptr [bp - 4], ax'),
    ('321F', '32A3', 'mov word ptr [bp - 2], 1'),
    ('321F', '32A8', 'jmp 0x32ad'),
    ('321F', '32AA', 'inc word ptr [bp - 2]'),
    ('321F', '32AD', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('321F', '32B1', 'les di, ptr [0xd7c2]'),
    ('321F', '32B5', 'add di, ax'),
    ('321F', '32B7', 'add di, 0xffc2'),
    ('321F', '32BB', 'mov word ptr [bp - 0xa], di'),
    ('321F', '32BE', 'mov word ptr [bp - 8], es'),
    ('321F', '32C1', 'mov ax, word ptr [bp - 2]'),
    ('321F', '32C4', 'shl ax, 1'),
    ('321F', '32C6', 'add di, ax'),
    ('321F', '32C8', 'cmp word ptr es:[di - 2], 0'),
    ('321F', '32CD', 'je 0x3305'),
    ('321F', '32CF', 'mov ax, word ptr [bp - 2]'),
    ('321F', '32D2', 'shl ax, 1'),
    ('321F', '32D4', 'les di, ptr [bp - 0xa]'),
    ('321F', '32D7', 'add di, ax'),
    ('321F', '32D9', 'mov ax, word ptr es:[di - 2]'),
    ('321F', '32DD', 'shl ax, 3'),
    ('321F', '32E0', 'les di, ptr [0xd7ba]'),
    ('321F', '32E4', 'add di, ax'),
    ('321F', '32E6', 'cmp byte ptr es:[di + 1], 0x11'),
    ('321F', '32EB', 'jbe 0x3305'),
    ('321F', '32ED', 'mov ax, word ptr [bp - 2]'),
    ('321F', '32F0', 'shl ax, 1'),
    ('321F', '32F2', 'les di, ptr [bp - 0xa]'),
    ('321F', '32F5', 'add di, ax'),
    ('321F', '32F7', 'push word ptr es:[di - 2]'),
    ('321F', '32FB', 'push cs'),
    ('321F', '32FC', 'call 0x485d'),
    ('321F', '32FF', 'add word ptr [bp - 6], ax'),
    ('321F', '3302', 'adc word ptr [bp - 4], dx'),
    ('321F', '3305', 'cmp word ptr [bp - 2], 0xb'),
    ('321F', '3309', 'jne 0x32aa'),
    ('321F', '330B', 'mov word ptr [0xdd64], 0x70'),
    ('321F', '3311', 'push word ptr [bp - 4]'),
    ('321F', '3314', 'push word ptr [bp - 6]'),
    ('321F', '3317', 'push 0xe'),
    ('321F', '3319', 'push 0x36'),
    ('321F', '331B', 'push cs'),
    ('321F', '331C', 'call 0x101e'),
    ('321F', '331F', 'leave'),
    ('321F', '3320', 'retf 2'),
    ('3323', '3323', 'enter 0x106, 0'),
    ('3323', '3327', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('3323', '332B', 'les di, ptr [0xd7c2]'),
    ('3323', '332F', 'add di, ax'),
    ('3323', '3331', 'add di, 0xffc2'),
    ('3323', '3335', 'mov word ptr [bp - 6], di'),
    ('3323', '3338', 'mov word ptr [bp - 4], es'),
    ('3323', '333B', 'mov byte ptr [0xd90], 3'),
    ('3323', '3340', 'mov di, 0x3b82'),
    ('3323', '3343', 'push ds'),
    ('3323', '3344', 'push di'),
    ('3323', '3345', 'mov di, 0xdd5c'),
    ('3323', '3348', 'push ds'),
    ('3323', '3349', 'push di'),
    ('3323', '334A', 'call far 232A:052F'),
    ('3323', '334F', 'push word ptr [bp + 6]'),
    ('3323', '3352', 'push 1'),
    ('3323', '3354', 'push 0x17'),
    ('3323', '3356', 'push cs'),
    ('3323', '3357', 'call 0xee3'),
    ('3323', '335A', 'mov word ptr [bp - 2], 1'),
    ('3323', '335F', 'jmp 0x3364'),
    ('3323', '3361', 'inc word ptr [bp - 2]'),
    ('3323', '3364', 'push word ptr [bp - 2]'),
    ('3323', '3367', 'les di, ptr [bp - 6]'),
    ('3323', '336A', 'mov al, byte ptr es:[di + 0x39]'),
    ('3323', '336E', 'xor ah, ah'),
    ('3323', '3370', 'push ax'),
    ('3323', '3371', 'call far 24BC:0259'),
    ('3323', '3376', 'cwde'),
    ('3323', '3377', 'shl ax, 4'),
    ('3323', '337A', 'mov di, word ptr [bp - 2]'),
    ('3323', '337D', 'shl di, 5'),
    ('3323', '3380', 'add di, ax'),
    ('3323', '3382', 'add di, 0x85e8'),
    ('3323', '3386', 'push ds'),
    ('3323', '3387', 'push di'),
    ('3323', '3388', 'mov ax, word ptr [bp - 2]'),
    ('3323', '338B', 'add ax, 0xf'),
    ('3323', '338E', 'push ax'),
    ('3323', '338F', 'push 0x35'),
    ('3323', '3391', 'mov di, 0xdd5c'),
    ('3323', '3394', 'push ds'),
    ('3323', '3395', 'push di'),
    ('3323', '3396', 'call far 232A:0283'),
    ('3323', '339B', 'cmp word ptr [bp - 2], 8'),
    ('3323', '339F', 'jne 0x3361'),
    ('3323', '33A1', 'lea di, [bp - 0x106]'),
    ('3323', '33A5', 'push ss'),
    ('3323', '33A6', 'push di'),
    ('3323', '33A7', 'push word ptr [bp + 6]'),
    ('3323', '33AA', 'push cs'),
    ('3323', '33AB', 'call 0x10af'),
    ('3323', '33AE', 'push 2'),
    ('3323', '33B0', 'push 0x35'),
    ('3323', '33B2', 'mov di, 0xdd5c'),
    ('3323', '33B5', 'push ds'),
    ('3323', '33B6', 'push di'),
    ('3323', '33B7', 'call far 232A:0283'),
    ('3323', '33BC', 'push word ptr [bp + 6]'),
    ('3323', '33BF', 'push cs'),
    ('3323', '33C0', 'call 0x311e'),
    ('3323', '33C3', 'mov di, word ptr [0xd1d4]'),
    ('3323', '33C7', 'mov al, byte ptr [di - 0x6ca5]'),
    ('3323', '33CB', 'xor ah, ah'),
    ('3323', '33CD', 'mov di, ax'),
    ('3323', '33CF', 'shl di, 4'),
    ('3323', '33D2', 'add di, 0x8a0c'),
    ('3323', '33D6', 'push ds'),
    ('3323', '33D7', 'push di'),
    ('3323', '33D8', 'push 4'),
    ('3323', '33DA', 'push 0x35'),
    ('3323', '33DC', 'mov di, 0xdd5c'),
    ('3323', '33DF', 'push ds'),
    ('3323', '33E0', 'push di'),
    ('3323', '33E1', 'call far 232A:0283'),
    ('3323', '33E6', 'mov di, word ptr [0xd1d6]'),
    ('3323', '33EA', 'mov al, byte ptr [di - 0x6c60]'),
    ('3323', '33EE', 'xor ah, ah'),
    ('3323', '33F0', 'mov di, ax'),
    ('3323', '33F2', 'shl di, 4'),
    ('3323', '33F5', 'add di, 0x8a0c'),
    ('3323', '33F9', 'push ds'),
    ('3323', '33FA', 'push di'),
    ('3323', '33FB', 'push 5'),
    ('3323', '33FD', 'push 0x35'),
    ('3323', '33FF', 'mov di, 0xdd5c'),
    ('3323', '3402', 'push ds'),
    ('3323', '3403', 'push di'),
    ('3323', '3404', 'call far 232A:0283'),
    ('3323', '3409', 'mov di, word ptr [0xd1d8]'),
    ('3323', '340D', 'mov al, byte ptr [di - 0x6c3e]'),
    ('3323', '3411', 'xor ah, ah'),
    ('3323', '3413', 'mov di, ax'),
    ('3323', '3415', 'shl di, 4'),
    ('3323', '3418', 'add di, 0x8a0c'),
    ('3323', '341C', 'push ds'),
    ('3323', '341D', 'push di'),
    ('3323', '341E', 'push 6'),
    ('3323', '3420', 'push 0x35'),
    ('3323', '3422', 'mov di, 0xdd5c'),
    ('3323', '3425', 'push ds'),
    ('3323', '3426', 'push di'),
    ('3323', '3427', 'call far 232A:0283'),
    ('3323', '342C', 'mov di, word ptr [0xd1da]'),
    ('3323', '3430', 'mov al, byte ptr [di - 0x6c84]'),
    ('3323', '3434', 'xor ah, ah'),
    ('3323', '3436', 'mov di, ax'),
    ('3323', '3438', 'shl di, 4'),
    ('3323', '343B', 'add di, 0x8a0c'),
    ('3323', '343F', 'push ds'),
    ('3323', '3440', 'push di'),
    ('3323', '3441', 'push 7'),
    ('3323', '3443', 'push 0x35'),
    ('3323', '3445', 'mov di, 0xdd5c'),
    ('3323', '3448', 'push ds'),
    ('3323', '3449', 'push di'),
    ('3323', '344A', 'call far 232A:0283'),
    ('3323', '344F', 'push word ptr [bp + 6]'),
    ('3323', '3452', 'push cs'),
    ('3323', '3453', 'call 0x321f'),
    ('3323', '3456', 'leave'),
    ('3323', '3457', 'retf 2'),
    ('35F5', '35F5', 'enter 8, 0'),
    ('35F5', '35F9', 'push word ptr [bp + 6]'),
    ('35F5', '35FC', 'push cs'),
    ('35F5', '35FD', 'call 0x265b'),
    ('35F5', '3600', 'mov dx, ax'),
    ('35F5', '3602', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('35F5', '3606', 'les di, ptr [0xd7c2]'),
    ('35F5', '360A', 'add di, ax'),
    ('35F5', '360C', 'mov ax, word ptr es:[di - 0xe]'),
    ('35F5', '3610', 'shl ax, 2'),
    ('35F5', '3613', 'les di, ptr [0xdcc8]'),
    ('35F5', '3617', 'add di, ax'),
    ('35F5', '3619', 'mov al, byte ptr es:[di + 2]'),
    ('35F5', '361D', 'xor ah, ah'),
    ('35F5', '361F', 'add ax, dx'),
    ('35F5', '3621', 'cdq'),
    ('35F5', '3622', 'mov cx, 2'),
    ('35F5', '3625', 'idiv cx'),
    ('35F5', '3627', 'cdq'),
    ('35F5', '3628', 'mov word ptr [bp - 8], ax'),
    ('35F5', '362B', 'mov word ptr [bp - 6], dx'),
    ('35F5', '362E', 'mov ax, word ptr [bp - 8]'),
    ('35F5', '3631', 'mov dx, word ptr [bp - 6]'),
    ('35F5', '3634', 'mov cx, 0x2710'),
    ('35F5', '3637', 'xor bx, bx'),
    ('35F5', '3639', 'call far 26C9:0A2A'),
    ('35F5', '363E', 'mov word ptr [bp - 4], ax'),
    ('35F5', '3641', 'mov word ptr [bp - 2], dx'),
    ('35F5', '3644', 'mov ax, word ptr [bp - 4]'),
    ('35F5', '3647', 'mov dx, word ptr [bp - 2]'),
    ('35F5', '364A', 'leave'),
    ('35F5', '364B', 'retf 2'),
    ('38CA', '38CA', 'enter 4, 0'),
    ('38CA', '38CE', 'push word ptr [bp + 6]'),
    ('38CA', '38D1', 'push cs'),
    ('38CA', '38D2', 'call 0x35f5'),
    ('38CA', '38D5', 'mov cx, 4'),
    ('38CA', '38D8', 'xor bx, bx'),
    ('38CA', '38DA', 'call far 26C9:0A67'),
    ('38CA', '38DF', 'mov word ptr [bp - 4], ax'),
    ('38CA', '38E2', 'mov word ptr [bp - 2], dx'),
    ('38CA', '38E5', 'mov ax, word ptr [bp - 4]'),
    ('38CA', '38E8', 'mov dx, word ptr [bp - 2]'),
    ('38CA', '38EB', 'leave'),
    ('38CA', '38EC', 'retf 2'),
]
SITES = {
    '1D7E': [('seg_01EF_05.asm', '304C'), ('seg_1B55_04.asm', '1FE0')],
    '1E90': [('seg_01EF_05.asm', '3019'), ('seg_1B55_04.asm', '1FA7')],
    '1F46': [('seg_1B55_05.asm', '349A')],
    '2700': [('seg_06E8_01.asm', '04FD'), ('seg_1B55_04.asm', '28AA'), ('seg_1B55_04.asm', '28CA'), ('seg_1B55_05.asm', '2FE1')],
    '2EFA': [('seg_1B55_05.asm', '348A')],
    '311E': [('seg_1B55_05.asm', '33C0')],
    '321F': [('seg_1B55_05.asm', '3453')],
    '3323': [('seg_0AB9_15.asm', '96A8'), ('seg_1B55_05.asm', '34AA')],
    '35F5': [('seg_1B55_06.asm', '3656'), ('seg_1B55_06.asm', '38D2')],
    '38CA': [('seg_06E8_01.asm', '0496')],
}


def listing_lines(name):
    lines, on = [], False
    for line in (CODE / FILES[name]).read_text().splitlines():
        if line.startswith('; ---- routine '):
            on = line.startswith(f'; ---- routine {SEGMENTS[name]}:{name} ')
        if on:
            lines.append(line)
    return lines


def instructions(name):
    found = []
    for line in listing_lines(name):
        m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+ *(\S.*)$', line)
        if m:
            found.append((m.group(1), m.group(2)))
    return found


def call_sites(name):
    found = []
    for path in sorted(CODE.glob('seg_*.asm')):
        own = path.name.startswith(f'seg_{SEGMENTS[name]}_')
        for line in path.read_text().splitlines():
            if re.search(rf'call far {SEGMENTS[name]}:{name}\b', line) or (own and re.search(rf'call 0x{int(name, 16):x}$', line)):
                found.append((path.name, line[:4]))
    return found


def listing_problems():
    out = []
    for name in NAMES:
        lines = listing_lines(name)
        digest, count = PINS[name]
        if len(lines) != count or hashlib.sha256('\n'.join(lines).encode()).hexdigest() != digest:
            out.append(f'{name}: the listing changed')
        if instructions(name) != [(a, t) for r, a, t in CITED if r == name]:
            out.append(f'{name}: the cited instructions differ')
        if call_sites(name) != SITES[name]:
            out.append(f'{name}: the call sites differ: {call_sites(name)}')
    return out


def make_memory(rng):
    memory = {region: bytearray(size) for region, (_, size) in ORACLE.REGIONS.items()}
    ds = memory['ds']
    initial = ORACLE.T256.data_bytes(0, 0x10000)
    ds[:len(initial)] = initial[:0x10000]
    for offset, region in ORACLE.POINTERS.items():
        ds[offset:offset + 4] = bytes([0, 0]) + ORACLE.REGIONS[region][0].to_bytes(2, 'little')
    for region in ('club', 'p8', 'p15', 'game', 'staff', 'd0', 'd4', 'managers', 'd7b6', 'names'):
        memory[region][:] = bytes(rng.getrandbits(8) for _ in range(len(memory[region])))
    for club in range(1, 177):
        base = 62 * club - 62
        for slot in range(20):
            MODEL.put_word(memory['club'], base + 2 * slot, rng.choice([0, rng.randrange(1, 250)]))
        for k in range(5):
            MODEL.put_word(memory['club'], base + 0x28 + 2 * k, rng.choice([0, rng.randrange(1, 800), 0x3BE]))
        MODEL.put_word(memory['club'], base + 0x30, rng.randrange(1, 800))
        memory['club'][base + 0x37] = rng.choice([0, 1, 2, 3, 4, 5])
    for index in range(1000):
        n = rng.choice([0, 1, 4, 10])
        memory['names'][11 * index] = n
    for k in range(256):
        ds[0xD4FB + k] = rng.randrange(1, 177)
    # the strings and tables of the data segment are replaced by random ones, so that which one is read shows
    for at in list(range(MODEL.NAMES_A, MODEL.NAMES_A + 16 * 64, 16)) + list(range(MODEL.NAMES_B, MODEL.NAMES_B + 16 * 64, 16)) + \
            list(range(MODEL.LEAGUE_NAMES, MODEL.LEAGUE_NAMES + 16 * 8, 16)) + list(range(MODEL.TEAM_FLAGS, MODEL.TEAM_FLAGS + 16 * 20, 16)):
        n = rng.randrange(0, 15)
        ds[at] = n
        ds[at + 1:at + 1 + n] = bytes(rng.randrange(97, 123) for _ in range(n))
    for offset in list(range(MODEL.TABLE_A, MODEL.TABLE_A + 40)) + list(range(MODEL.D93EC, MODEL.D93EC + 12)):
        ds[offset] = rng.randrange(64)
    for table in MODEL.FACTORS:
        for offset in range(table, table + 64):
            ds[offset] = rng.randrange(64)
    for offset in range(MODEL.FORMS, MODEL.FORMS + 3 * 180):
        ds[offset] = rng.randrange(256)
    for offset in range(MODEL.CODES, MODEL.CODES + 8):
        ds[offset] = rng.randrange(256)
    for i in range(1, 200):
        ds[MODEL.MARKS + i] = rng.randrange(256)
        ds[MODEL.D935 + i] = rng.choice([0, 17, 18, 197, 198, 216, 255, rng.randrange(256)])
    for pid in range(250):
        memory['p8'][8 * pid + 1] = rng.choice([16, 17, 18, rng.randrange(256)])
        memory['p15'][15 * pid + 8] = rng.choice([0, 1, 2, 0xFF, rng.randrange(256)])
    MODEL.put_word(ds, MODEL.FUNDS + 16, rng.randrange(65536))
    for k in range(1, 4):
        MODEL.put_word(ds, MODEL.FUNDS + 4 * k, rng.choice([0, 3, 0x100, 0x3FF, 0x400, 0x404, 0xFFFF, rng.randrange(65536)]))
    MODEL.put_word(ds, MODEL.FUNDS, rng.choice([0, 0x100, 0x101, rng.randrange(65536)]))
    ds[MODEL.CHIN_FLAG] = rng.choice([9, 9, 0])
    ds[0x0D90] = 0
    MODEL.put_word(ds, 0xDD64, 0)
    for k in (0xDCBA, 0xDCBB):
        ds[k] = rng.randrange(1, 177)
    return memory


def script_for(rng):
    return {'4F89': {p: rng.choice([0, 0, 0, 1, 0x80]) for p in range(1, 250)},
            '4E0C': {p: rng.choice([0, 1, 7, 255]) for p in range(1, 250)},
            '485D': {p: rng.choice([0, 5, 100000, 2 ** 31]) for p in range(1, 250)},
            '357B': rng.getrandbits(32), '364E': rng.getrandbits(32),
            '265B': rng.choice([0, 1, 100, 32767, 0x8000, 0xFFFF, rng.getrandbits(16)]),
            '10AF': bytes(rng.randrange(48, 58) for _ in range(rng.randrange(8)))}


def one(machine, model, name, state):
    """The differences of one call between the machine code and the rule."""
    memory, script = state['memory'], state['script']
    want = {region: bytearray(content) for region, content in memory.items()}
    calls, answer, words = [], None, []
    if name == '1D7E':
        words = [state['staff'], state['row'], state['column']]
        calls = model.staff_word(want, *words)
    elif name == '1E90':
        words = [state['staff'], state['row'], state['column']]
        calls = model.staff_line(want, *words)
    elif name == '1F46':
        words = [state['club']]
        calls = model.club_staff(want, state['club'])
    elif name == '2700':
        words = [state['club']]
        answer = model.mark_value(want, state['club'])
    elif name == '2EFA':
        words = [state['club'], state['flag']]
        calls = model.club_report(want, state['club'], state['flag'], script)
    elif name == '311E':
        words = [state['club']]
        calls = model.averages(want, state['club'], script)
    elif name == '321F':
        words = [state['club']]
        calls = model.finances(want, state['club'], script)
    elif name == '3323':
        words = [state['club']]
        calls = model.team_page(want, state['club'], script)
    elif name == '35F5':
        words = [state['club']]
        answer, calls = model.sundries(want, state['club'], script)
    else:
        words = [state['club']]
        answer, calls = model.handout(want, state['club'], script)
    got = machine.run(name, words, memory, script)
    out = []
    if got['calls'] != calls:
        first = next((i for i, (a, b) in enumerate(zip(got['calls'], calls)) if a != b), min(len(calls), len(got['calls'])))
        out.append(f'calls at {first}: {got["calls"][first:first + 2]} != {calls[first:first + 2]}')
    if got['sp'] != 0:
        out.append(f'stack {got["sp"]}')
    if got['ds_register'] != ORACLE.DS:
        out.append('DS not restored')
    if answer is not None and got['ax'] | got['dx'] << 16 != answer:
        out.append(f'answer {got["dx"]:04X}{got["ax"]:04X} != {answer:08X}')
    for region, content in want.items():
        if got['memory'][region] != bytes(content):
            at = [i for i, (a, b) in enumerate(zip(got['memory'][region], content)) if a != b]
            out.append(f'{region} differs at {at[:4]}')
    return out


def states(name, seed, count):
    rng = random.Random(f'{name}-{seed}')
    out, base = [], None
    for i in range(count):
        if i % 8 == 0:
            base = make_memory(rng)
        memory = {region: bytearray(content) for region, content in base.items()}
        state = {'memory': memory, 'script': script_for(rng), 'club': rng.choice([1, 2, 176, rng.randrange(1, 177)])}
        ds = memory['ds']
        if name in ('1D7E', '1E90'):
            state.update(staff=rng.choice([1, 0x3BE, rng.randrange(1, 900)]), row=rng.randrange(1, 25),
                         column=rng.choice([1, 0x35, rng.randrange(80)]))
            memory['staff'][4 * state['staff'] + 2] = rng.choice([0, 1, 8, 9, 0xB0, 0xB1, 255, rng.randrange(256)])
            memory['staff'][4 * state['staff'] + 3] = rng.choice([0, 1, 2, 3, 0x80, 0xFF, rng.randrange(1, 5)])
        elif name == '2EFA':
            state['flag'] = rng.choice([0, 0, 1, 0x100])
            club = state['club']
            game = memory['game']
            case = rng.randrange(5)
            game[0x19] = club if case == 1 else 0
            game[0x1A] = club if case == 2 else 0
            if case == 3:
                ds[0xDCBA] = club
            elif case == 4:
                ds[0xDCBB] = club
            else:
                for k in (0xDCBA, 0xDCBB):
                    ds[k] = 1 + club % 176
        elif name == '321F':
            pass
        out.append(state)
    return out


COUNTS = {'1D7E': 120, '1E90': 40, '1F46': 30, '2700': 40, '2EFA': 80, '311E': 40, '321F': 40, '3323': 40, '35F5': 80, '38CA': 80}


def comparison_problems(model=MODEL, seed=537):
    out = []
    machine = ORACLE.Machine()
    for name in NAMES:
        for i, state in enumerate(states(name, seed, COUNTS[name])):
            found = one(machine, model, name, state)
            if found:
                out.append(f'{name}, state {i}: {found[:3]}')
                break
    return out


def build(seed=537):
    return {'schema': 't537-ten/1', 'edition': '96', 'seed': seed, 'calls': COUNTS,
            'call_sites': {name: SITES[name] for name in NAMES}}


def record_problems(record=None):
    record = record if record is not None else json.loads(RECORD.read_text())
    return [] if record == json.loads(json.dumps(build())) else ['the record differs']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        with open(RECORD, 'x') as out:
            json.dump(build(), out, separators=(',', ':'))
            out.write('\n')
        return 0
    problems = listing_problems() + comparison_problems() + record_problems()
    for problem in problems:
        print(problem)
    print('F532 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
