#!/usr/bin/env python3
"""T240: the manager's nationality list of a new game (0006:0AA0, 0B57; 1B55:1BB2, 1BFB, 1C99; the box DS:7076 and the names DS:9A2C): the page, the bar, the keys and the default, against the committed sessions.

    python3 runs/T240/check.py --check       the listing and the tables (committed); the committed sessions: every list screen is the model's drawing of the box and of the frame on the left, its highlighted row is the selected name, the default is the country of the chosen league file, and every list ends with Return
    python3 runs/T240/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F237 cites are present (the loop of the managers, the prompt, the list with its page set-up and drawing, the print and bar routines) and the tables it reads (the stored screens DS:3138, DS:145E, DS:6322, DS:7076 and the 128 names DS:9A2C).
2. The sessions (committed step records under runs/T42, T43, T44, 80 x 25 text): the club browser behind the box is dynamic and not modelled; the cells of the box (rows 3 ... 22, columns 56 ... 74) and of the frame on the left (rows 21 ... 23, columns 1 ... 19) are.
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
T237 = _load(237)
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x9a2c, 2064): 'f389410dd18202d044f95becb8b20f6cd238bc55b5d6655f1ae76409b7d39fcf',      # the 128 country names, 16 bytes each, and the next (1B55:1BFB)
    (0x7076, 209): '44e3bfb2bb6cc678e08a16bb4493f5d7538a5272f7ccb7461239b4ccdcbe69f5',      # the stored screen of the list box (1B55:1BFB)
    (0x6322, 35): '99cd930c59d549f1899302339fb0b1e9b3117015f2a980bb1187cc369d6e0461',      # the stored screen of the frame on the left (1B55:1C99)
    (0x3138, 67): '2df87e812a9fd185ba5707b699807f35ab4dc37caf91e11820863c95fd45b042',      # the stored screens drawn before the list (0006:0AA0)
    (0x145e, 9): '595ec16303d95f39c41773f8c56c15886ea59dec653fbff86ed234b663a54458',      # the stored screen drawn before the list (0006:0AA0)
}
CITED = [   # (file, address, the listing's text)
    ('seg_0006_02.asm', '0AA0', 'enter 6, 0'),
    ('seg_0006_02.asm', '0AA4', 'mov di, 0x226c'),
    ('seg_0006_02.asm', '0AA7', 'push ds'),
    ('seg_0006_02.asm', '0AA8', 'push di'),
    ('seg_0006_02.asm', '0AA9', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0AAC', 'push ds'),
    ('seg_0006_02.asm', '0AAD', 'push di'),
    ('seg_0006_02.asm', '0AAE', 'call far 232A:052F'),
    ('seg_0006_02.asm', '0AB3', 'mov di, 0x49b2'),
    ('seg_0006_02.asm', '0AB6', 'push ds'),
    ('seg_0006_02.asm', '0AB7', 'push di'),
    ('seg_0006_02.asm', '0AB8', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0ABB', 'push ds'),
    ('seg_0006_02.asm', '0ABC', 'push di'),
    ('seg_0006_02.asm', '0ABD', 'call far 232A:052F'),
    ('seg_0006_02.asm', '0AC2', 'les di, ptr [0xdd5c]'),
    ('seg_0006_02.asm', '0AC6', 'push es'),
    ('seg_0006_02.asm', '0AC7', 'push di'),
    ('seg_0006_02.asm', '0AC8', 'les di, ptr [0xdd58]'),
    ('seg_0006_02.asm', '0ACC', 'push es'),
    ('seg_0006_02.asm', '0ACD', 'push di'),
    ('seg_0006_02.asm', '0ACE', 'push 0xfa0'),
    ('seg_0006_02.asm', '0AD1', 'call far 26C9:0A12'),
    ('seg_0006_02.asm', '0AD6', 'push word ptr [bp + 4]'),
    ('seg_0006_02.asm', '0AD9', 'push 0x17'),
    ('seg_0006_02.asm', '0ADB', 'push 4'),
    ('seg_0006_02.asm', '0ADD', 'mov di, 0xa9f'),
    ('seg_0006_02.asm', '0AE0', 'push cs'),
    ('seg_0006_02.asm', '0AE1', 'push di'),
    ('seg_0006_02.asm', '0AE2', 'push 0'),
    ('seg_0006_02.asm', '0AE4', 'call 2'),
    ('seg_0006_02.asm', '0AE7', 'mov di, 0x3138'),
    ('seg_0006_02.asm', '0AEA', 'push ds'),
    ('seg_0006_02.asm', '0AEB', 'push di'),
    ('seg_0006_02.asm', '0AEC', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0AEF', 'push ds'),
    ('seg_0006_02.asm', '0AF0', 'push di'),
    ('seg_0006_02.asm', '0AF1', 'call far 232A:052F'),
    ('seg_0006_02.asm', '0AF6', 'mov di, 0x145e'),
    ('seg_0006_02.asm', '0AF9', 'push ds'),
    ('seg_0006_02.asm', '0AFA', 'push di'),
    ('seg_0006_02.asm', '0AFB', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '0AFE', 'push ds'),
    ('seg_0006_02.asm', '0AFF', 'push di'),
    ('seg_0006_02.asm', '0B00', 'call far 232A:052F'),
    ('seg_0006_02.asm', '0B05', 'les di, ptr [0xdd5c]'),
    ('seg_0006_02.asm', '0B09', 'push es'),
    ('seg_0006_02.asm', '0B0A', 'push di'),
    ('seg_0006_02.asm', '0B0B', 'les di, ptr [0xdd58]'),
    ('seg_0006_02.asm', '0B0F', 'push es'),
    ('seg_0006_02.asm', '0B10', 'push di'),
    ('seg_0006_02.asm', '0B11', 'push 0xfa0'),
    ('seg_0006_02.asm', '0B14', 'call far 26C9:0A12'),
    ('seg_0006_02.asm', '0B19', 'mov ax, word ptr [bp + 4]'),
    ('seg_0006_02.asm', '0B1C', 'les di, ptr [0xdcd0]'),
    ('seg_0006_02.asm', '0B20', 'add di, ax'),
    ('seg_0006_02.asm', '0B22', 'mov ax, di'),
    ('seg_0006_02.asm', '0B24', 'mov dx, es'),
    ('seg_0006_02.asm', '0B26', 'mov word ptr [bp - 4], ax'),
    ('seg_0006_02.asm', '0B29', 'mov word ptr [bp - 2], dx'),
    ('seg_0006_02.asm', '0B2C', 'mov al, byte ptr [0xdcd8]'),
    ('seg_0006_02.asm', '0B2F', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0B32', 'mov byte ptr es:[di], al'),
    ('seg_0006_02.asm', '0B35', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0B38', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '0B3B', 'push ax'),
    ('seg_0006_02.asm', '0B3C', 'call far 1B55:1C99'),
    ('seg_0006_02.asm', '0B41', 'mov byte ptr [bp - 5], al'),
    ('seg_0006_02.asm', '0B44', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0006_02.asm', '0B48', 'je 0xb53'),
    ('seg_0006_02.asm', '0B4A', 'mov al, byte ptr [bp - 5]'),
    ('seg_0006_02.asm', '0B4D', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0B50', 'mov byte ptr es:[di], al'),
    ('seg_0006_02.asm', '0B53', 'leave'),
    ('seg_0006_02.asm', '0B54', 'ret 2'),
    ('seg_0006_02.asm', '0B57', 'enter 4, 0'),
    ('seg_0006_02.asm', '0B5B', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '0B5F', 'mov word ptr [bp - 4], di'),
    ('seg_0006_02.asm', '0B62', 'mov word ptr [bp - 2], es'),
    ('seg_0006_02.asm', '0B65', 'mov byte ptr es:[di + 4], 0'),
    ('seg_0006_02.asm', '0B6A', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0B6D', 'inc byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0B71', 'push 0'),
    ('seg_0006_02.asm', '0B73', 'push cs'),
    ('seg_0006_02.asm', '0B74', 'call 0x7a1'),
    ('seg_0006_02.asm', '0B77', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0B7A', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0B7E', 'xor ah, ah'),
    ('seg_0006_02.asm', '0B80', 'mov di, ax'),
    ('seg_0006_02.asm', '0B82', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_0006_02.asm', '0B87', 'jne 0xb90'),
    ('seg_0006_02.asm', '0B89', 'xor ax, ax'),
    ('seg_0006_02.asm', '0B8B', 'call far 26C9:0116'),
    ('seg_0006_02.asm', '0B90', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0B93', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0B97', 'xor ah, ah'),
    ('seg_0006_02.asm', '0B99', 'mov di, ax'),
    ('seg_0006_02.asm', '0B9B', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0006_02.asm', '0B9F', 'xor ah, ah'),
    ('seg_0006_02.asm', '0BA1', 'imul ax, ax, 0x3e'),
    ('seg_0006_02.asm', '0BA4', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '0BA8', 'add di, ax'),
    ('seg_0006_02.asm', '0BAA', 'mov dx, word ptr es:[di - 0x16]'),
    ('seg_0006_02.asm', '0BAE', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0BB1', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0BB5', 'xor ah, ah'),
    ('seg_0006_02.asm', '0BB7', 'shl ax, 1'),
    ('seg_0006_02.asm', '0BB9', 'add di, ax'),
    ('seg_0006_02.asm', '0BBB', 'mov word ptr es:[di + 3], dx'),
    ('seg_0006_02.asm', '0BBF', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0BC2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0BC6', 'xor ah, ah'),
    ('seg_0006_02.asm', '0BC8', 'shl ax, 1'),
    ('seg_0006_02.asm', '0BCA', 'add di, ax'),
    ('seg_0006_02.asm', '0BCC', 'push word ptr es:[di + 3]'),
    ('seg_0006_02.asm', '0BD0', 'call 0xaa0'),
    ('seg_0006_02.asm', '0BD3', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0BD6', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0BDA', 'xor ah, ah'),
    ('seg_0006_02.asm', '0BDC', 'mov di, ax'),
    ('seg_0006_02.asm', '0BDE', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0006_02.asm', '0BE2', 'xor ah, ah'),
    ('seg_0006_02.asm', '0BE4', 'imul ax, ax, 0x3e'),
    ('seg_0006_02.asm', '0BE7', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '0BEB', 'add di, ax'),
    ('seg_0006_02.asm', '0BED', 'mov byte ptr es:[di - 4], 1'),
    ('seg_0006_02.asm', '0BF2', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0BF5', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0BF9', 'xor ah, ah'),
    ('seg_0006_02.asm', '0BFB', 'push ax'),
    ('seg_0006_02.asm', '0BFC', 'call far 01EF:27E1'),
    ('seg_0006_02.asm', '0C01', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '0C04', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '0C08', 'cmp al, byte ptr es:[di + 3]'),
    ('seg_0006_02.asm', '0C0C', 'je 0xc11'),
    ('seg_0006_02.asm', '0C0E', 'jmp 0xb6a'),
    ('seg_0006_02.asm', '0C11', 'mov byte ptr es:[di + 4], 1'),
    ('seg_0006_02.asm', '0C16', 'leave'),
    ('seg_0006_02.asm', '0C17', 'retf'),
    ('seg_1B55_03.asm', '1BB2', 'push bp'),
    ('seg_1B55_03.asm', '1BB3', 'mov bp, sp'),
    ('seg_1B55_03.asm', '1BB5', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1BB8', 'mov word ptr ss:[di - 4], 1'),
    ('seg_1B55_03.asm', '1BBE', 'mov byte ptr ss:[di - 5], 1'),
    ('seg_1B55_03.asm', '1BC3', 'cmp byte ptr ss:[di + 6], 0'),
    ('seg_1B55_03.asm', '1BC8', 'jne 0x1bcc'),
    ('seg_1B55_03.asm', '1BCA', 'jmp 0x1bf7'),
    ('seg_1B55_03.asm', '1BCC', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1BCF', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_1B55_03.asm', '1BD3', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1BD5', 'dec ax'),
    ('seg_1B55_03.asm', '1BD6', 'cdq'),
    ('seg_1B55_03.asm', '1BD7', 'mov cx, 0x10'),
    ('seg_1B55_03.asm', '1BDA', 'idiv cx'),
    ('seg_1B55_03.asm', '1BDC', 'xchg dx, ax'),
    ('seg_1B55_03.asm', '1BDD', 'inc ax'),
    ('seg_1B55_03.asm', '1BDE', 'mov byte ptr ss:[di - 5], al'),
    ('seg_1B55_03.asm', '1BE2', 'mov al, byte ptr ss:[di - 5]'),
    ('seg_1B55_03.asm', '1BE6', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1BE8', 'mov dx, ax'),
    ('seg_1B55_03.asm', '1BEA', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_1B55_03.asm', '1BEE', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1BF0', 'sub ax, dx'),
    ('seg_1B55_03.asm', '1BF2', 'inc ax'),
    ('seg_1B55_03.asm', '1BF3', 'mov word ptr ss:[di - 4], ax'),
    ('seg_1B55_03.asm', '1BF7', 'leave'),
    ('seg_1B55_03.asm', '1BF8', 'ret 2'),
    ('seg_1B55_03.asm', '1BFB', 'enter 6, 0'),
    ('seg_1B55_03.asm', '1BFF', 'mov di, 0x7076'),
    ('seg_1B55_03.asm', '1C02', 'push ds'),
    ('seg_1B55_03.asm', '1C03', 'push di'),
    ('seg_1B55_03.asm', '1C04', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1C07', 'push ds'),
    ('seg_1B55_03.asm', '1C08', 'push di'),
    ('seg_1B55_03.asm', '1C09', 'call far 232A:052F'),
    ('seg_1B55_03.asm', '1C0E', 'mov word ptr [0xdd64], 2'),
    ('seg_1B55_03.asm', '1C14', 'mov word ptr [bp - 4], 4'),
    ('seg_1B55_03.asm', '1C19', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1C1C', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_1B55_03.asm', '1C20', 'add ax, 0xf'),
    ('seg_1B55_03.asm', '1C23', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_03.asm', '1C26', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_1B55_03.asm', '1C2A', 'cmp ax, word ptr [bp - 6]'),
    ('seg_1B55_03.asm', '1C2D', 'ja 0x1c62'),
    ('seg_1B55_03.asm', '1C2F', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_03.asm', '1C32', 'jmp 0x1c37'),
    ('seg_1B55_03.asm', '1C34', 'inc word ptr [bp - 2]'),
    ('seg_1B55_03.asm', '1C37', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_03.asm', '1C3A', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1C3C', 'mov di, ax'),
    ('seg_1B55_03.asm', '1C3E', 'shl di, 4'),
    ('seg_1B55_03.asm', '1C41', 'add di, 0x9a2c'),
    ('seg_1B55_03.asm', '1C45', 'push ds'),
    ('seg_1B55_03.asm', '1C46', 'push di'),
    ('seg_1B55_03.asm', '1C47', 'mov al, byte ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1C4A', 'push ax'),
    ('seg_1B55_03.asm', '1C4B', 'push 0x3a'),
    ('seg_1B55_03.asm', '1C4D', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1C50', 'push ds'),
    ('seg_1B55_03.asm', '1C51', 'push di'),
    ('seg_1B55_03.asm', '1C52', 'call far 232A:039D'),
    ('seg_1B55_03.asm', '1C57', 'inc word ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1C5A', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_03.asm', '1C5D', 'cmp ax, word ptr [bp - 6]'),
    ('seg_1B55_03.asm', '1C60', 'jne 0x1c34'),
    ('seg_1B55_03.asm', '1C62', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1C65', 'mov al, byte ptr ss:[di - 5]'),
    ('seg_1B55_03.asm', '1C69', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1C6B', 'add ax, 3'),
    ('seg_1B55_03.asm', '1C6E', 'push ax'),
    ('seg_1B55_03.asm', '1C6F', 'push 0x39'),
    ('seg_1B55_03.asm', '1C71', 'push 0x11'),
    ('seg_1B55_03.asm', '1C73', 'call far 232A:0203'),
    ('seg_1B55_03.asm', '1C78', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1C7B', 'mov al, byte ptr ss:[di - 5]'),
    ('seg_1B55_03.asm', '1C7F', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1C81', 'add ax, word ptr ss:[di - 4]'),
    ('seg_1B55_03.asm', '1C85', 'dec ax'),
    ('seg_1B55_03.asm', '1C86', 'push ax'),
    ('seg_1B55_03.asm', '1C87', 'push 1'),
    ('seg_1B55_03.asm', '1C89', 'push 0x84'),
    ('seg_1B55_03.asm', '1C8C', 'push 0x15'),
    ('seg_1B55_03.asm', '1C8E', 'push 0x3a'),
    ('seg_1B55_03.asm', '1C90', 'call far 232A:0167'),
    ('seg_1B55_03.asm', '1C95', 'leave'),
    ('seg_1B55_03.asm', '1C96', 'ret 2'),
    ('seg_1B55_03.asm', '1C99', 'enter 6, 0'),
    ('seg_1B55_03.asm', '1C9D', 'mov di, 0x6322'),
    ('seg_1B55_03.asm', '1CA0', 'push ds'),
    ('seg_1B55_03.asm', '1CA1', 'push di'),
    ('seg_1B55_03.asm', '1CA2', 'mov di, 0xdd5c'),
    ('seg_1B55_03.asm', '1CA5', 'push ds'),
    ('seg_1B55_03.asm', '1CA6', 'push di'),
    ('seg_1B55_03.asm', '1CA7', 'call far 232A:052F'),
    ('seg_1B55_03.asm', '1CAC', 'mov byte ptr [bp - 1], 0'),
    ('seg_1B55_03.asm', '1CB0', 'push bp'),
    ('seg_1B55_03.asm', '1CB1', 'call 0x1bb2'),
    ('seg_1B55_03.asm', '1CB4', 'push bp'),
    ('seg_1B55_03.asm', '1CB5', 'call 0x1bfb'),
    ('seg_1B55_03.asm', '1CB8', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_03.asm', '1CBC', 'push es'),
    ('seg_1B55_03.asm', '1CBD', 'push di'),
    ('seg_1B55_03.asm', '1CBE', 'les di, ptr [0xdd58]'),
    ('seg_1B55_03.asm', '1CC2', 'push es'),
    ('seg_1B55_03.asm', '1CC3', 'push di'),
    ('seg_1B55_03.asm', '1CC4', 'push 0xfa0'),
    ('seg_1B55_03.asm', '1CC7', 'call far 26C9:0A12'),
    ('seg_1B55_03.asm', '1CCC', 'call far 232A:099B'),
    ('seg_1B55_03.asm', '1CD1', 'mov al, byte ptr [0xde88]'),
    ('seg_1B55_03.asm', '1CD4', 'cmp al, 5'),
    ('seg_1B55_03.asm', '1CD6', 'je 0x1cdc'),
    ('seg_1B55_03.asm', '1CD8', 'cmp al, 7'),
    ('seg_1B55_03.asm', '1CDA', 'jne 0x1cf7'),
    ('seg_1B55_03.asm', '1CDC', 'cmp byte ptr [bp - 5], 1'),
    ('seg_1B55_03.asm', '1CE0', 'jbe 0x1ce7'),
    ('seg_1B55_03.asm', '1CE2', 'dec byte ptr [bp - 5]'),
    ('seg_1B55_03.asm', '1CE5', 'jmp 0x1cf5'),
    ('seg_1B55_03.asm', '1CE7', 'cmp word ptr [bp - 4], 0x10'),
    ('seg_1B55_03.asm', '1CEB', 'jbe 0x1cf5'),
    ('seg_1B55_03.asm', '1CED', 'sub word ptr [bp - 4], 0x10'),
    ('seg_1B55_03.asm', '1CF1', 'mov byte ptr [bp - 5], 0x10'),
    ('seg_1B55_03.asm', '1CF5', 'jmp 0x1d56'),
    ('seg_1B55_03.asm', '1CF7', 'cmp al, 6'),
    ('seg_1B55_03.asm', '1CF9', 'je 0x1cff'),
    ('seg_1B55_03.asm', '1CFB', 'cmp al, 8'),
    ('seg_1B55_03.asm', '1CFD', 'jne 0x1d1a'),
    ('seg_1B55_03.asm', '1CFF', 'cmp byte ptr [bp - 5], 0x10'),
    ('seg_1B55_03.asm', '1D03', 'jae 0x1d0a'),
    ('seg_1B55_03.asm', '1D05', 'inc byte ptr [bp - 5]'),
    ('seg_1B55_03.asm', '1D08', 'jmp 0x1d18'),
    ('seg_1B55_03.asm', '1D0A', 'cmp word ptr [bp - 4], 0x71'),
    ('seg_1B55_03.asm', '1D0E', 'jae 0x1d18'),
    ('seg_1B55_03.asm', '1D10', 'add word ptr [bp - 4], 0x10'),
    ('seg_1B55_03.asm', '1D14', 'mov byte ptr [bp - 5], 1'),
    ('seg_1B55_03.asm', '1D18', 'jmp 0x1d56'),
    ('seg_1B55_03.asm', '1D1A', 'cmp al, 0xb'),
    ('seg_1B55_03.asm', '1D1C', 'jne 0x1d2a'),
    ('seg_1B55_03.asm', '1D1E', 'cmp word ptr [bp - 4], 0x10'),
    ('seg_1B55_03.asm', '1D22', 'jbe 0x1d28'),
    ('seg_1B55_03.asm', '1D24', 'sub word ptr [bp - 4], 0x10'),
    ('seg_1B55_03.asm', '1D28', 'jmp 0x1d56'),
    ('seg_1B55_03.asm', '1D2A', 'cmp al, 0xc'),
    ('seg_1B55_03.asm', '1D2C', 'jne 0x1d3a'),
    ('seg_1B55_03.asm', '1D2E', 'cmp word ptr [bp - 4], 0x71'),
    ('seg_1B55_03.asm', '1D32', 'jae 0x1d38'),
    ('seg_1B55_03.asm', '1D34', 'add word ptr [bp - 4], 0x10'),
    ('seg_1B55_03.asm', '1D38', 'jmp 0x1d56'),
    ('seg_1B55_03.asm', '1D3A', 'cmp al, 9'),
    ('seg_1B55_03.asm', '1D3C', 'jne 0x1d49'),
    ('seg_1B55_03.asm', '1D3E', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_03.asm', '1D43', 'mov byte ptr [bp - 5], 1'),
    ('seg_1B55_03.asm', '1D47', 'jmp 0x1d56'),
    ('seg_1B55_03.asm', '1D49', 'cmp al, 0xa'),
    ('seg_1B55_03.asm', '1D4B', 'jne 0x1d56'),
    ('seg_1B55_03.asm', '1D4D', 'mov word ptr [bp - 4], 0x71'),
    ('seg_1B55_03.asm', '1D52', 'mov byte ptr [bp - 5], 0x10'),
    ('seg_1B55_03.asm', '1D56', 'cmp byte ptr [0xde88], 2'),
    ('seg_1B55_03.asm', '1D5B', 'je 0x1d60'),
    ('seg_1B55_03.asm', '1D5D', 'jmp 0x1cb4'),
    ('seg_1B55_03.asm', '1D60', 'mov al, byte ptr [bp - 5]'),
    ('seg_1B55_03.asm', '1D63', 'xor ah, ah'),
    ('seg_1B55_03.asm', '1D65', 'add ax, word ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1D68', 'dec ax'),
    ('seg_1B55_03.asm', '1D69', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_03.asm', '1D6C', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_03.asm', '1D6F', 'leave'),
    ('seg_1B55_03.asm', '1D70', 'retf 2'),
    ('seg_232A_01.asm', '0167', 'push bp'),
    ('seg_232A_01.asm', '0168', 'mov bp, sp'),
    ('seg_232A_01.asm', '016A', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '016D', 'cmp ax, word ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0170', 'jbe 0x195'),
    ('seg_232A_01.asm', '0172', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_01.asm', '0175', 'shl ax, 1'),
    ('seg_232A_01.asm', '0177', 'mov dx, ax'),
    ('seg_232A_01.asm', '0179', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_232A_01.asm', '017E', 'les di, ptr [0xdd5c]'),
    ('seg_232A_01.asm', '0182', 'add di, ax'),
    ('seg_232A_01.asm', '0184', 'add di, dx'),
    ('seg_232A_01.asm', '0186', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '018A', 'push es'),
    ('seg_232A_01.asm', '018B', 'push di'),
    ('seg_232A_01.asm', '018C', 'push 0xe'),
    ('seg_232A_01.asm', '018E', 'push 1'),
    ('seg_232A_01.asm', '0190', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '0195', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0198', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '019B', 'jae 0x1c1'),
    ('seg_232A_01.asm', '019D', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_01.asm', '01A0', 'inc ax'),
    ('seg_232A_01.asm', '01A1', 'shl ax, 1'),
    ('seg_232A_01.asm', '01A3', 'mov dx, ax'),
    ('seg_232A_01.asm', '01A5', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_232A_01.asm', '01AA', 'les di, ptr [0xdd5c]'),
    ('seg_232A_01.asm', '01AE', 'add di, ax'),
    ('seg_232A_01.asm', '01B0', 'add di, dx'),
    ('seg_232A_01.asm', '01B2', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '01B6', 'push es'),
    ('seg_232A_01.asm', '01B7', 'push di'),
    ('seg_232A_01.asm', '01B8', 'push 0xe'),
    ('seg_232A_01.asm', '01BA', 'push 1'),
    ('seg_232A_01.asm', '01BC', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '01C1', 'leave'),
    ('seg_232A_01.asm', '01C2', 'retf 0xa'),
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
    ('seg_24BC_01.asm', '0277', 'push bp'),
    ('seg_24BC_01.asm', '0278', 'mov bp, sp'),
    ('seg_24BC_01.asm', '027A', 'push ds'),
    ('seg_24BC_01.asm', '027B', 'lds si, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '027F', 'les di, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0283', 'cld'),
    ('seg_24BC_01.asm', '0284', 'xor cx, cx'),
    ('seg_24BC_01.asm', '0286', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0287', 'mov cl, al'),
    ('seg_24BC_01.asm', '0289', 'jcxz 0x28f'),
    ('seg_24BC_01.asm', '028B', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '028C', 'inc di'),
    ('seg_24BC_01.asm', '028D', 'loop 0x28b'),
    ('seg_24BC_01.asm', '028F', 'pop ds'),
    ('seg_24BC_01.asm', '0290', 'leave'),
    ('seg_24BC_01.asm', '0291', 'retf 8'),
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
PAGE = 16                                       # 1BFB 1C20: 232A:039D draws the names start ... start + 15; 1BD7: the row is taken modulo 0x10
LAST_START = 0x71                               # 1D0A, 1D2E: the last page starts at the name 113
NAMES = LAST_START + PAGE - 1                   # 1D4D, 1D52: End: the page of 113 and its row 16: the name 128
NAME_AT, NAME_SIZE = 0x9A2C, 16                 # 1C3C ... 1C41: the string of the name i at DS:9A2C + 16 i
NAME_ROW, NAME_COL = 3, 57                      # 1C14, 1C4B: the row 4 (1-based) and the column 0x3A: the 0-based cells of the first name
BAR_ROW, BAR_COL, BAR_WIDTH = 2, 56, 17         # 1C6B ... 1C73: 232A:0203(row + 3, 0x39, 0x11): the 0-based row of the bar is the row of the page plus 2
NAME_ATTR, BAR_ATTR = 2, 0x70                   # 1C0E: DS:DD64 = 2; 0203
ARROW_ROW, ARROW_COL, ARROW_ATTR = 20, 57, 0xE  # 1C8C ... 1C90: 232A:0167(.., 1, 0x84, 0x15, 0x3A): the attribute of the two arrow cells
ARROW_LAST = 0x84                               # 1C89
BOX_ROWS, BOX_COLS = (2, 22), (55, 74)          # the rows 2 ... 21 and the columns 55 ... 73 of the box DS:7076
FRAME_ROWS, FRAME_COLS = (20, 23), (0, 19)      # the rows 20 ... 22 and the columns 0 ... 18 of the frame DS:6322
LEFT, UP, DOWN, RIGHT, HOME, END, PGUP, PGDN, RETURN = 7, 5, 6, 8, 9, 0xA, 0xB, 0xC, 2


def pstr(addr):
    return bytes(DS[addr + 1 + i] for i in range(DS[addr])).decode('latin1')


def name(i):
    """1C3C ... 1C41: the string of the name i."""
    return pstr(NAME_AT + NAME_SIZE * i)


class Nations:
    def __init__(self, default):
        """1B55:1BB2: the page of the default code and its row in the page (1 and 1 when the code is 0)."""
        self.start, self.row = 1, 1
        if default:
            self.row = (default - 1) % PAGE + 1
            self.start = default - self.row + 1

    def index(self):
        """1D60 ... 1D69: the name the bar is on."""
        return self.start + self.row - 1

    def press(self, code):
        """1B55:1C99 1CD1 ... 1D5B: a key moves the bar; the code 2 ends the list (True); no other key does."""
        if code in (UP, LEFT):
            if self.row > 1:
                self.row -= 1
            elif self.start != 1:                        # 1CE7: start > 0x10; the pages start at 1, 17, 33 ...
                self.start -= PAGE
                self.row = PAGE
        elif code in (DOWN, RIGHT):
            if self.row < PAGE:
                self.row += 1
            elif self.start < LAST_START:
                self.start += PAGE
                self.row = 1
        elif code == PGUP:
            if self.start != 1:                          # 1D1E: start > 0x10
                self.start -= PAGE
        elif code == PGDN:
            if self.start < LAST_START:
                self.start += PAGE
        elif code == HOME:
            self.start = self.row = 1
        elif code == END:
            self.start, self.row = LAST_START, PAGE
        return code == RETURN

    def page(self):
        """1BFB 1C26 ... 1C60: the 16 names of the page."""
        return [name(self.start + k) for k in range(PAGE)]


def nationality(default, chosen):
    """0006:0AA0 0B19 ... 0B50: the byte of the club is the league's country, and the chosen code when it is not 0."""
    return chosen if chosen else default


def arrows(index):
    """232A:0167: the cells whose attribute is 0xE: the first when the name is not the first, the second when it is not the last of 0x84: [(row, col)]."""
    out = []
    if index > 1:
        out.append((ARROW_ROW, ARROW_COL))
    if index < ARROW_LAST:
        out.append((ARROW_ROW, ARROW_COL + 1))
    return out


def screen(nat):
    """The cells the list draws: 0006:0AA0 decodes DS:3138 (the frame) and DS:145E, 1B55:1C99 DS:6322, 1BFB the box DS:7076, and the names; the rest of the screen is the club browser's."""
    lines = [[' '] * SCREEN_COLS for _ in range(SCREEN_ROWS)]
    for addr in (0x3138, 0x145E, 0x6322, 0x7076):
        for r, row in enumerate(T236.stored(addr)):
            for c, ch in enumerate(row):
                if ch != ' ':
                    lines[r][c] = ch
    for k, text in enumerate(nat.page()):
        for i, ch in enumerate(text):
            lines[NAME_ROW + k][NAME_COL + i] = ch
    return [''.join(r) for r in lines]


def view(lines):
    """The cells of the box and of the frame: the rows of the box, then the rows of the frame."""
    rows = [l.ljust(SCREEN_COLS) for l in lines]
    return ([r[BOX_COLS[0]:BOX_COLS[1]] for r in rows[BOX_ROWS[0]:BOX_ROWS[1]]]
            + [r[FRAME_COLS[0]:FRAME_COLS[1]] for r in rows[FRAME_ROWS[0]:FRAME_ROWS[1]]])


def highlighted(nat, shown):
    """0203 over the 17 cells of the row: the highlighted text of the row ends with the selected name, once."""
    row = BAR_ROW + nat.row
    return sum(1 for r, text in shown if r == row and text.endswith(name(nat.index()))) == 1


def is_list(lines):
    return len(lines) == SCREEN_ROWS and '↑↓-move' in lines[20] and 'PLEASE SELECT' in lines[20] and 'NATIONALITY' in lines[22]


def apply_keys(nat, keys):
    for key in keys:
        if nat.press(T236.code_of(key)):
            return True
    return False


def walk(steps, default):
    """One session: [{'screens': [(path, drawn, bar)], 'ended', 'chosen'}]."""
    found, nat, current = [], None, None
    for path, st in steps:
        lines = st['text'].split('\n')
        if is_list(lines):
            if nat is None:
                nat = Nations(default)
                current = {'screens': []}
                found.append(current)
            elif apply_keys(nat, st['keys']):
                current['early'] = True
            current['screens'].append((path, view(screen(nat)) == view(lines), highlighted(nat, st['highlighted'])))
        elif nat is not None:
            current['ended'] = apply_keys(nat, st['keys'])
            current['chosen'] = name(nat.index())
            current['code'] = nationality(default, nat.index())
            nat = None
    return found


def invariants(sessions_):
    """(the counts, the failures) of the committed sessions: every list screen and its bar are the model's, the default is the country of the chosen league file, and the list ends with Return."""
    c, bad = collections.Counter(), []
    for folder, steps in sessions_:
        seasons = [s for s in T237.walk(steps) if 'chosen' in s]
        if not seasons:
            continue
        default = seasons[0]['chosen'][0]
        for nat in walk(steps, default):
            c['lists'] += 1
            for path, drawn, bar in nat['screens']:
                c['list screens'] += 1
                c['screens drawn'] += drawn
                c['bars right'] += bar
                if not drawn or not bar:
                    bad.append((path, drawn, bar))
            if nat.get('early') or not nat.get('ended'):
                bad.append((folder, 'not ended by Return'))
                continue
            c['chosen ' + nat['chosen']] += 1
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T240 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T240 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    counts, bad = invariants(T236.sessions())
    if bad or not counts:
        raise SystemExit(f'T240 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T240 screens ok: {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T240 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T240', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
