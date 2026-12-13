#!/usr/bin/env python3
"""T243: the season-end question and the seasonal save (01EF:4E5D-4EC3; 1B55:7991 with 795A and 00C1): the gate, the question, the name `<game>.<yy>` and the state the save writes, against the committed sessions and the T61 file record.

    python3 runs/T243/check.py --check       the listing and the tables (committed); the committed sessions: the question screens, the answers and the file the record lists
    python3 runs/T243/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F240 cites are present, and the tables it reads (the set of the questions' keys DS:A2CA, the attributes DS:A2A6).
2. The sessions (committed step records under runs/T*/session-r*) and runs/T61/new-season-game-files-r0001.json (the names, sizes and digests of the files after the question).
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
T239 = _load(239)
SAVE = _load(0, ROOT / 'tools/data/save.py')
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xa2ca, 32): '4da1d1fe2acf5c1c8ca092f90bc6499247e3611b666a3b0eb4c7679fa243cca7',      # the set of the keys the questions accept (232A:0795)
    (0xa2a6, 2): '2951615453d56a659e6f6cb95bc9619d035fd2045b35d89c7b7bfe5d9ebe3b58',      # the attributes of the message row and of its letters (232A:0555)
}
CITED = [   # (file, address, the listing's text)
    ('seg_01EF_07.asm', '4E5D', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '4E60', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_07.asm', '4E63', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4E65', 'cdq'),
    ('seg_01EF_07.asm', '4E66', 'mov cx, 6'),
    ('seg_01EF_07.asm', '4E69', 'idiv cx'),
    ('seg_01EF_07.asm', '4E6B', 'xchg dx, ax'),
    ('seg_01EF_07.asm', '4E6C', 'or ax, ax'),
    ('seg_01EF_07.asm', '4E6E', 'jne 0x4e75'),
    ('seg_01EF_07.asm', '4E70', 'call far 1B55:6E74'),
    ('seg_01EF_07.asm', '4E75', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '4E78', 'cmp byte ptr es:[di], 0x3a'),
    ('seg_01EF_07.asm', '4E7C', 'jne 0x4eaf'),
    ('seg_01EF_07.asm', '4E7E', 'mov di, 0x4cb6'),
    ('seg_01EF_07.asm', '4E81', 'push cs'),
    ('seg_01EF_07.asm', '4E82', 'push di'),
    ('seg_01EF_07.asm', '4E83', 'call far 232A:06E5'),
    ('seg_01EF_07.asm', '4E88', 'or al, al'),
    ('seg_01EF_07.asm', '4E8A', 'je 0x4e91'),
    ('seg_01EF_07.asm', '4E8C', 'call far 1B55:7991'),
    ('seg_01EF_07.asm', '4E91', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_07.asm', '4E96', 'jmp 0x4e9b'),
    ('seg_01EF_07.asm', '4E98', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4E9B', 'push word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4E9E', 'call 0x29ce'),
    ('seg_01EF_07.asm', '4EA1', 'cmp word ptr [bp - 2], 2'),
    ('seg_01EF_07.asm', '4EA5', 'jne 0x4e98'),
    ('seg_01EF_07.asm', '4EA7', 'call 0x25fd'),
    ('seg_01EF_07.asm', '4EAA', 'call 0x2cd1'),
    ('seg_01EF_07.asm', '4EAD', 'jmp 0x4ec5'),
    ('seg_01EF_07.asm', '4EAF', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_07.asm', '4EB4', 'jmp 0x4eb9'),
    ('seg_01EF_07.asm', '4EB6', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4EB9', 'push word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4EBC', 'call 0x29ce'),
    ('seg_01EF_07.asm', '4EBF', 'cmp word ptr [bp - 2], 2'),
    ('seg_01EF_07.asm', '4EC3', 'jne 0x4eb6'),
    ('seg_1B55_12.asm', '7991', 'enter 0x2a8, 0'),
    ('seg_1B55_12.asm', '7995', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_12.asm', '7999', 'mov word ptr [bp - 0xa8], di'),
    ('seg_1B55_12.asm', '799D', 'mov word ptr [bp - 0xa6], es'),
    ('seg_1B55_12.asm', '79A1', 'dec byte ptr es:[di]'),
    ('seg_1B55_12.asm', '79A4', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '79A7', 'push ds'),
    ('seg_1B55_12.asm', '79A8', 'push di'),
    ('seg_1B55_12.asm', '79A9', 'lea di, [bp - 0xa4]'),
    ('seg_1B55_12.asm', '79AD', 'push ss'),
    ('seg_1B55_12.asm', '79AE', 'push di'),
    ('seg_1B55_12.asm', '79AF', 'push 0x50'),
    ('seg_1B55_12.asm', '79B1', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '79B6', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '79B9', 'push ds'),
    ('seg_1B55_12.asm', '79BA', 'push di'),
    ('seg_1B55_12.asm', '79BB', 'lea di, [bp - 0x52]'),
    ('seg_1B55_12.asm', '79BE', 'push ss'),
    ('seg_1B55_12.asm', '79BF', 'push di'),
    ('seg_1B55_12.asm', '79C0', 'push 0x52'),
    ('seg_1B55_12.asm', '79C2', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '79C7', 'lea di, [bp - 0x1a8]'),
    ('seg_1B55_12.asm', '79CB', 'push ss'),
    ('seg_1B55_12.asm', '79CC', 'push di'),
    ('seg_1B55_12.asm', '79CD', 'push cs'),
    ('seg_1B55_12.asm', '79CE', 'call 0x795a'),
    ('seg_1B55_12.asm', '79D1', 'mov di, 0x798f'),
    ('seg_1B55_12.asm', '79D4', 'push cs'),
    ('seg_1B55_12.asm', '79D5', 'push di'),
    ('seg_1B55_12.asm', '79D6', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '79DB', 'lea di, [bp - 0x2a8]'),
    ('seg_1B55_12.asm', '79DF', 'push ss'),
    ('seg_1B55_12.asm', '79E0', 'push di'),
    ('seg_1B55_12.asm', '79E1', 'les di, ptr [bp - 0xa8]'),
    ('seg_1B55_12.asm', '79E5', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_12.asm', '79E9', 'xor ah, ah'),
    ('seg_1B55_12.asm', '79EB', 'add ax, word ptr [0xdcda]'),
    ('seg_1B55_12.asm', '79EF', 'dec ax'),
    ('seg_1B55_12.asm', '79F0', 'push ax'),
    ('seg_1B55_12.asm', '79F1', 'push cs'),
    ('seg_1B55_12.asm', '79F2', 'call 0xc1'),
    ('seg_1B55_12.asm', '79F5', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '79FA', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '79FD', 'push ds'),
    ('seg_1B55_12.asm', '79FE', 'push di'),
    ('seg_1B55_12.asm', '79FF', 'push 0xc'),
    ('seg_1B55_12.asm', '7A01', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A06', 'lea di, [bp - 0x1a8]'),
    ('seg_1B55_12.asm', '7A0A', 'push ss'),
    ('seg_1B55_12.asm', '7A0B', 'push di'),
    ('seg_1B55_12.asm', '7A0C', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7A0F', 'push ds'),
    ('seg_1B55_12.asm', '7A10', 'push di'),
    ('seg_1B55_12.asm', '7A11', 'call far 26C9:0B53'),
    ('seg_1B55_12.asm', '7A16', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7A19', 'push ds'),
    ('seg_1B55_12.asm', '7A1A', 'push di'),
    ('seg_1B55_12.asm', '7A1B', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '7A20', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7A23', 'push ds'),
    ('seg_1B55_12.asm', '7A24', 'push di'),
    ('seg_1B55_12.asm', '7A25', 'push 0x50'),
    ('seg_1B55_12.asm', '7A27', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A2C', 'push cs'),
    ('seg_1B55_12.asm', '7A2D', 'call 0xde2'),
    ('seg_1B55_12.asm', '7A30', 'lea di, [bp - 0x52]'),
    ('seg_1B55_12.asm', '7A33', 'push ss'),
    ('seg_1B55_12.asm', '7A34', 'push di'),
    ('seg_1B55_12.asm', '7A35', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7A38', 'push ds'),
    ('seg_1B55_12.asm', '7A39', 'push di'),
    ('seg_1B55_12.asm', '7A3A', 'push 0x52'),
    ('seg_1B55_12.asm', '7A3C', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '7A41', 'lea di, [bp - 0xa4]'),
    ('seg_1B55_12.asm', '7A45', 'push ss'),
    ('seg_1B55_12.asm', '7A46', 'push di'),
    ('seg_1B55_12.asm', '7A47', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7A4A', 'push ds'),
    ('seg_1B55_12.asm', '7A4B', 'push di'),
    ('seg_1B55_12.asm', '7A4C', 'push 0x50'),
    ('seg_1B55_12.asm', '7A4E', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A53', 'les di, ptr [bp - 0xa8]'),
    ('seg_1B55_12.asm', '7A57', 'mov byte ptr es:[di], 0x3a'),
    ('seg_1B55_12.asm', '7A5B', 'leave'),
    ('seg_1B55_12.asm', '7A5C', 'retf'),
    ('seg_1B55_12.asm', '795A', 'enter 0x100, 0'),
    ('seg_1B55_12.asm', '795E', 'lea di, [bp - 0x100]'),
    ('seg_1B55_12.asm', '7962', 'push ss'),
    ('seg_1B55_12.asm', '7963', 'push di'),
    ('seg_1B55_12.asm', '7964', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7967', 'push ds'),
    ('seg_1B55_12.asm', '7968', 'push di'),
    ('seg_1B55_12.asm', '7969', 'push 1'),
    ('seg_1B55_12.asm', '796B', 'mov di, 0x7958'),
    ('seg_1B55_12.asm', '796E', 'push cs'),
    ('seg_1B55_12.asm', '796F', 'push di'),
    ('seg_1B55_12.asm', '7970', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7973', 'push ds'),
    ('seg_1B55_12.asm', '7974', 'push di'),
    ('seg_1B55_12.asm', '7975', 'call far 26C9:0BFE'),
    ('seg_1B55_12.asm', '797A', 'dec ax'),
    ('seg_1B55_12.asm', '797B', 'push ax'),
    ('seg_1B55_12.asm', '797C', 'call far 26C9:0B91'),
    ('seg_1B55_12.asm', '7981', 'les di, ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7984', 'push es'),
    ('seg_1B55_12.asm', '7985', 'push di'),
    ('seg_1B55_12.asm', '7986', 'push 0xf'),
    ('seg_1B55_12.asm', '7988', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '798D', 'leave'),
    ('seg_1B55_12.asm', '798E', 'retf'),
    ('seg_1B55_01.asm', '00C1', 'enter 0x10c, 0'),
    ('seg_1B55_01.asm', '00C5', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_01.asm', '00C9', 'push ss'),
    ('seg_1B55_01.asm', '00CA', 'push di'),
    ('seg_1B55_01.asm', '00CB', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_01.asm', '00CE', 'xor dx, dx'),
    ('seg_1B55_01.asm', '00D0', 'mov cx, 0x64'),
    ('seg_1B55_01.asm', '00D3', 'div cx'),
    ('seg_1B55_01.asm', '00D5', 'xchg dx, ax'),
    ('seg_1B55_01.asm', '00D6', 'xor dx, dx'),
    ('seg_1B55_01.asm', '00D8', 'push dx'),
    ('seg_1B55_01.asm', '00D9', 'push ax'),
    ('seg_1B55_01.asm', '00DA', 'call far 232A:07C9'),
    ('seg_1B55_01.asm', '00DF', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '00E2', 'push ss'),
    ('seg_1B55_01.asm', '00E3', 'push di'),
    ('seg_1B55_01.asm', '00E4', 'push 0xa'),
    ('seg_1B55_01.asm', '00E6', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '00EB', 'cmp byte ptr [bp - 0xc], 1'),
    ('seg_1B55_01.asm', '00EF', 'jne 0x117'),
    ('seg_1B55_01.asm', '00F1', 'lea di, [bp - 0x10c]'),
    ('seg_1B55_01.asm', '00F5', 'push ss'),
    ('seg_1B55_01.asm', '00F6', 'push di'),
    ('seg_1B55_01.asm', '00F7', 'mov di, 0xbf'),
    ('seg_1B55_01.asm', '00FA', 'push cs'),
    ('seg_1B55_01.asm', '00FB', 'push di'),
    ('seg_1B55_01.asm', '00FC', 'call far 26C9:0B53'),
    ('seg_1B55_01.asm', '0101', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '0104', 'push ss'),
    ('seg_1B55_01.asm', '0105', 'push di'),
    ('seg_1B55_01.asm', '0106', 'call far 26C9:0BD2'),
    ('seg_1B55_01.asm', '010B', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '010E', 'push ss'),
    ('seg_1B55_01.asm', '010F', 'push di'),
    ('seg_1B55_01.asm', '0110', 'push 0xa'),
    ('seg_1B55_01.asm', '0112', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0117', 'lea di, [bp - 0xc]'),
    ('seg_1B55_01.asm', '011A', 'push ss'),
    ('seg_1B55_01.asm', '011B', 'push di'),
    ('seg_1B55_01.asm', '011C', 'les di, ptr [bp + 8]'),
    ('seg_1B55_01.asm', '011F', 'push es'),
    ('seg_1B55_01.asm', '0120', 'push di'),
    ('seg_1B55_01.asm', '0121', 'push 0xa'),
    ('seg_1B55_01.asm', '0123', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '0128', 'leave'),
    ('seg_1B55_01.asm', '0129', 'retf 2'),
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
    ('seg_26C9_03.asm', '190A', 'push bp'),
    ('seg_26C9_03.asm', '190B', 'mov bp, sp'),
    ('seg_26C9_03.asm', '190D', 'sub sp, 0x20'),
    ('seg_26C9_03.asm', '1910', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_26C9_03.asm', '1913', 'mov dx, word ptr [bp + 0x10]'),
    ('seg_26C9_03.asm', '1916', 'lea di, [bp]'),
    ('seg_26C9_03.asm', '1919', 'push ss'),
    ('seg_26C9_03.asm', '191A', 'pop es'),
    ('seg_26C9_03.asm', '191B', 'call 0x1827'),
    ('seg_26C9_03.asm', '191E', 'push ds'),
    ('seg_26C9_03.asm', '191F', 'mov si, di'),
    ('seg_26C9_03.asm', '1921', 'push ss'),
    ('seg_26C9_03.asm', '1922', 'pop ds'),
    ('seg_26C9_03.asm', '1923', 'les di, ptr [bp + 8]'),
    ('seg_26C9_03.asm', '1926', 'mov dx, word ptr [bp + 6]'),
    ('seg_26C9_03.asm', '1929', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_26C9_03.asm', '192C', 'cmp ax, dx'),
    ('seg_26C9_03.asm', '192E', 'jle 0x1932'),
    ('seg_26C9_03.asm', '1930', 'mov ax, dx'),
    ('seg_26C9_03.asm', '1932', 'cmp cx, dx'),
    ('seg_26C9_03.asm', '1934', 'jle 0x1938'),
    ('seg_26C9_03.asm', '1936', 'mov cx, dx'),
    ('seg_26C9_03.asm', '1938', 'cmp ax, cx'),
    ('seg_26C9_03.asm', '193A', 'jge 0x193e'),
    ('seg_26C9_03.asm', '193C', 'mov ax, cx'),
    ('seg_26C9_03.asm', '193E', 'cld'),
    ('seg_26C9_03.asm', '193F', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_03.asm', '1940', 'sub ax, cx'),
    ('seg_26C9_03.asm', '1942', 'je 0x194c'),
    ('seg_26C9_03.asm', '1944', 'push cx'),
    ('seg_26C9_03.asm', '1945', 'mov cx, ax'),
    ('seg_26C9_03.asm', '1947', 'mov al, 0x20'),
    ('seg_26C9_03.asm', '1949', 'rep stosb byte ptr es:[di], al'),
    ('seg_26C9_03.asm', '194B', 'pop cx'),
    ('seg_26C9_03.asm', '194C', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_03.asm', '194E', 'pop ds'),
    ('seg_26C9_03.asm', '194F', 'mov sp, bp'),
    ('seg_26C9_03.asm', '1951', 'pop bp'),
    ('seg_26C9_03.asm', '1952', 'retf 0xc'),
    ('seg_26C9_02.asm', '0A12', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0A14', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0A16', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0A1A', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0A1E', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0A22', 'cld'),
    ('seg_26C9_02.asm', '0A23', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0A25', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_26C9_02.asm', '0B53', 'cld'),
    ('seg_26C9_02.asm', '0B54', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B56', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B58', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0B5C', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0B60', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0B61', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0B62', 'mov cl, al'),
    ('seg_26C9_02.asm', '0B64', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0B66', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0B68', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0B6A', 'retf 4'),
    ('seg_26C9_02.asm', '0B6D', 'cld'),
    ('seg_26C9_02.asm', '0B6E', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B70', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B72', 'lds si, ptr ss:[bx + 0xa]'),
    ('seg_26C9_02.asm', '0B76', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0B7A', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0B7E', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0B7F', 'cmp al, cl'),
    ('seg_26C9_02.asm', '0B81', 'jbe 0xb85'),
    ('seg_26C9_02.asm', '0B83', 'mov al, cl'),
    ('seg_26C9_02.asm', '0B85', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0B86', 'mov cl, al'),
    ('seg_26C9_02.asm', '0B88', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0B8A', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0B8C', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0B8E', 'retf 0xa'),
    ('seg_26C9_02.asm', '0B91', 'cld'),
    ('seg_26C9_02.asm', '0B92', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0B94', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0B96', 'les di, ptr ss:[bx + 0xc]'),
    ('seg_26C9_02.asm', '0B9A', 'lds si, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0B9E', 'mov al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0BA0', 'xor ah, ah'),
    ('seg_26C9_02.asm', '0BA2', 'mov cx, word ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0BA6', 'or cx, cx'),
    ('seg_26C9_02.asm', '0BA8', 'jg 0xbad'),
    ('seg_26C9_02.asm', '0BAA', 'mov cx, 1'),
    ('seg_26C9_02.asm', '0BAD', 'add si, cx'),
    ('seg_26C9_02.asm', '0BAF', 'sub ax, cx'),
    ('seg_26C9_02.asm', '0BB1', 'jb 0xbc6'),
    ('seg_26C9_02.asm', '0BB3', 'inc ax'),
    ('seg_26C9_02.asm', '0BB4', 'mov cx, word ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0BB8', 'or cx, cx'),
    ('seg_26C9_02.asm', '0BBA', 'jge 0xbbe'),
    ('seg_26C9_02.asm', '0BBC', 'xor cx, cx'),
    ('seg_26C9_02.asm', '0BBE', 'cmp ax, cx'),
    ('seg_26C9_02.asm', '0BC0', 'jbe 0xbc8'),
    ('seg_26C9_02.asm', '0BC2', 'mov ax, cx'),
    ('seg_26C9_02.asm', '0BC4', 'jmp 0xbc8'),
    ('seg_26C9_02.asm', '0BC6', 'xor ax, ax'),
    ('seg_26C9_02.asm', '0BC8', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0BC9', 'mov cx, ax'),
    ('seg_26C9_02.asm', '0BCB', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0BCD', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0BCF', 'retf 8'),
    ('seg_26C9_02.asm', '0BD2', 'cld'),
    ('seg_26C9_02.asm', '0BD3', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0BD5', 'mov dx, ds'),
    ('seg_26C9_02.asm', '0BD7', 'les di, ptr ss:[bx + 8]'),
    ('seg_26C9_02.asm', '0BDB', 'lds si, ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0BDF', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0BE2', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0BE4', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0BE5', 'add byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0BE8', 'jae 0xbf2'),
    ('seg_26C9_02.asm', '0BEA', 'mov byte ptr es:[di], 0xff'),
    ('seg_26C9_02.asm', '0BEE', 'mov al, cl'),
    ('seg_26C9_02.asm', '0BF0', 'not al'),
    ('seg_26C9_02.asm', '0BF2', 'add di, cx'),
    ('seg_26C9_02.asm', '0BF4', 'inc di'),
    ('seg_26C9_02.asm', '0BF5', 'mov cl, al'),
    ('seg_26C9_02.asm', '0BF7', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_26C9_02.asm', '0BF9', 'mov ds, dx'),
    ('seg_26C9_02.asm', '0BFB', 'retf 4'),
    ('seg_26C9_02.asm', '0BFE', 'push bp'),
    ('seg_26C9_02.asm', '0BFF', 'mov bp, sp'),
    ('seg_26C9_02.asm', '0C01', 'push ds'),
    ('seg_26C9_02.asm', '0C02', 'lds si, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0C05', 'cld'),
    ('seg_26C9_02.asm', '0C06', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0C07', 'or al, al'),
    ('seg_26C9_02.asm', '0C09', 'je 0xc37'),
    ('seg_26C9_02.asm', '0C0B', 'mov dl, al'),
    ('seg_26C9_02.asm', '0C0D', 'xor dh, dh'),
    ('seg_26C9_02.asm', '0C0F', 'les di, ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0C12', 'mov cl, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C15', 'xor ch, ch'),
    ('seg_26C9_02.asm', '0C17', 'sub cx, dx'),
    ('seg_26C9_02.asm', '0C19', 'jb 0xc37'),
    ('seg_26C9_02.asm', '0C1B', 'inc cx'),
    ('seg_26C9_02.asm', '0C1C', 'inc di'),
    ('seg_26C9_02.asm', '0C1D', 'lodsb al, byte ptr [si]'),
    ('seg_26C9_02.asm', '0C1E', 'repne scasb al, byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C20', 'jne 0xc37'),
    ('seg_26C9_02.asm', '0C22', 'mov ax, di'),
    ('seg_26C9_02.asm', '0C24', 'mov bx, cx'),
    ('seg_26C9_02.asm', '0C26', 'mov cx, dx'),
    ('seg_26C9_02.asm', '0C28', 'dec cx'),
    ('seg_26C9_02.asm', '0C29', 'repe cmpsb byte ptr [si], byte ptr es:[di]'),
    ('seg_26C9_02.asm', '0C2B', 'je 0xc3b'),
    ('seg_26C9_02.asm', '0C2D', 'mov di, ax'),
    ('seg_26C9_02.asm', '0C2F', 'mov cx, bx'),
    ('seg_26C9_02.asm', '0C31', 'mov si, word ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0C34', 'inc si'),
    ('seg_26C9_02.asm', '0C35', 'jmp 0xc1d'),
    ('seg_26C9_02.asm', '0C37', 'xor ax, ax'),
    ('seg_26C9_02.asm', '0C39', 'jmp 0xc3f'),
    ('seg_26C9_02.asm', '0C3B', 'dec ax'),
    ('seg_26C9_02.asm', '0C3C', 'sub ax, word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0C3F', 'pop ds'),
    ('seg_26C9_02.asm', '0C40', 'pop bp'),
    ('seg_26C9_02.asm', '0C41', 'retf 8'),
    ('seg_26C9_02.asm', '0E1F', 'mov ch, al'),
    ('seg_26C9_02.asm', '0E21', 'mov cl, 3'),
    ('seg_26C9_02.asm', '0E23', 'shr ch, cl'),
    ('seg_26C9_02.asm', '0E25', 'sub ch, dh'),
    ('seg_26C9_02.asm', '0E27', 'jb 0xe3a'),
    ('seg_26C9_02.asm', '0E29', 'cmp ch, dl'),
    ('seg_26C9_02.asm', '0E2B', 'jae 0xe3a'),
    ('seg_26C9_02.asm', '0E2D', 'mov dl, ch'),
    ('seg_26C9_02.asm', '0E2F', 'xor dh, dh'),
    ('seg_26C9_02.asm', '0E31', 'and al, 7'),
    ('seg_26C9_02.asm', '0E33', 'mov cl, al'),
    ('seg_26C9_02.asm', '0E35', 'mov al, ah'),
    ('seg_26C9_02.asm', '0E37', 'rol al, cl'),
    ('seg_26C9_02.asm', '0E39', 'retf'),
    ('seg_26C9_02.asm', '0E3A', 'cdq'),
    ('seg_26C9_02.asm', '0E3B', 'xchg dx, ax'),
    ('seg_26C9_02.asm', '0E3C', 'xor dx, dx'),
    ('seg_26C9_02.asm', '0E3E', 'retf'),
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_232A_01.asm', '0555', 'enter 0x15a, 0'),
    ('seg_232A_01.asm', '0559', 'mov bx, ss'),
    ('seg_232A_01.asm', '055B', 'mov es, bx'),
    ('seg_232A_01.asm', '055D', 'mov bx, ds'),
    ('seg_232A_01.asm', '055F', 'cld'),
    ('seg_232A_01.asm', '0560', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0563', 'lds si, ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '0566', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '0567', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '0569', 'jb 0x56d'),
    ('seg_232A_01.asm', '056B', 'mov al, 0x50'),
    ('seg_232A_01.asm', '056D', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '056E', 'xchg cx, ax'),
    ('seg_232A_01.asm', '056F', 'xor ch, ch'),
    ('seg_232A_01.asm', '0571', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0573', 'mov ds, bx'),
    ('seg_232A_01.asm', '0575', 'cmp byte ptr [bp - 0x51], 0x20'),
    ('seg_232A_01.asm', '0579', 'je 0x5a1'),
    ('seg_232A_01.asm', '057B', 'lea di, [bp - 0x15a]'),
    ('seg_232A_01.asm', '057F', 'push ss'),
    ('seg_232A_01.asm', '0580', 'push di'),
    ('seg_232A_01.asm', '0581', 'mov di, 0x548'),
    ('seg_232A_01.asm', '0584', 'push cs'),
    ('seg_232A_01.asm', '0585', 'push di'),
    ('seg_232A_01.asm', '0586', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '058B', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '058E', 'push ss'),
    ('seg_232A_01.asm', '058F', 'push di'),
    ('seg_232A_01.asm', '0590', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '0595', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0598', 'push ss'),
    ('seg_232A_01.asm', '0599', 'push di'),
    ('seg_232A_01.asm', '059A', 'push 0x50'),
    ('seg_232A_01.asm', '059C', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '05A1', 'lea di, [bp - 0x15a]'),
    ('seg_232A_01.asm', '05A5', 'push ss'),
    ('seg_232A_01.asm', '05A6', 'push di'),
    ('seg_232A_01.asm', '05A7', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '05AA', 'push ss'),
    ('seg_232A_01.asm', '05AB', 'push di'),
    ('seg_232A_01.asm', '05AC', 'call far 26C9:0B53'),
    ('seg_232A_01.asm', '05B1', 'mov di, 0x548'),
    ('seg_232A_01.asm', '05B4', 'push cs'),
    ('seg_232A_01.asm', '05B5', 'push di'),
    ('seg_232A_01.asm', '05B6', 'call far 26C9:0BD2'),
    ('seg_232A_01.asm', '05BB', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '05BE', 'push ss'),
    ('seg_232A_01.asm', '05BF', 'push di'),
    ('seg_232A_01.asm', '05C0', 'push 0x50'),
    ('seg_232A_01.asm', '05C2', 'call far 26C9:0B6D'),
    ('seg_232A_01.asm', '05C7', 'mov al, byte ptr [bp - 0x52]'),
    ('seg_232A_01.asm', '05CA', 'xor ah, ah'),
    ('seg_232A_01.asm', '05CC', 'mov word ptr [bp - 0x54], ax'),
    ('seg_232A_01.asm', '05CF', 'mov ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05D2', 'inc ax'),
    ('seg_232A_01.asm', '05D3', 'mov di, ax'),
    ('seg_232A_01.asm', '05D5', 'lea di, [bp + di - 0x52]'),
    ('seg_232A_01.asm', '05D8', 'push ss'),
    ('seg_232A_01.asm', '05D9', 'push di'),
    ('seg_232A_01.asm', '05DA', 'mov ax, 0x50'),
    ('seg_232A_01.asm', '05DD', 'sub ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05E0', 'push ax'),
    ('seg_232A_01.asm', '05E1', 'push 0xfe'),
    ('seg_232A_01.asm', '05E4', 'call far 24BC:0222'),
    ('seg_232A_01.asm', '05E9', 'mov ax, 0x50'),
    ('seg_232A_01.asm', '05EC', 'sub ax, word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '05EF', 'shr ax, 1'),
    ('seg_232A_01.asm', '05F1', 'inc ax'),
    ('seg_232A_01.asm', '05F2', 'mov word ptr [bp - 0x56], ax'),
    ('seg_232A_01.asm', '05F5', 'lea di, [bp - 0x51]'),
    ('seg_232A_01.asm', '05F8', 'push ss'),
    ('seg_232A_01.asm', '05F9', 'push di'),
    ('seg_232A_01.asm', '05FA', 'mov di, word ptr [bp - 0x56]'),
    ('seg_232A_01.asm', '05FD', 'lea di, [bp + di - 0x52]'),
    ('seg_232A_01.asm', '0600', 'push ss'),
    ('seg_232A_01.asm', '0601', 'push di'),
    ('seg_232A_01.asm', '0602', 'push word ptr [bp - 0x54]'),
    ('seg_232A_01.asm', '0605', 'call far 24BC:01C2'),
    ('seg_232A_01.asm', '060A', 'lea di, [bp - 0x51]'),
    ('seg_232A_01.asm', '060D', 'push ss'),
    ('seg_232A_01.asm', '060E', 'push di'),
    ('seg_232A_01.asm', '060F', 'mov ax, word ptr [bp - 0x56]'),
    ('seg_232A_01.asm', '0612', 'dec ax'),
    ('seg_232A_01.asm', '0613', 'push ax'),
    ('seg_232A_01.asm', '0614', 'push 0xfe'),
    ('seg_232A_01.asm', '0617', 'call far 24BC:0222'),
    ('seg_232A_01.asm', '061C', 'mov byte ptr [bp - 0x52], 0x50'),
    ('seg_232A_01.asm', '0620', 'mov di, 0x54a'),
    ('seg_232A_01.asm', '0623', 'push cs'),
    ('seg_232A_01.asm', '0624', 'push di'),
    ('seg_232A_01.asm', '0625', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0628', 'push ss'),
    ('seg_232A_01.asm', '0629', 'push di'),
    ('seg_232A_01.asm', '062A', 'call far 26C9:0BFE'),
    ('seg_232A_01.asm', '062F', 'or ax, ax'),
    ('seg_232A_01.asm', '0631', 'jne 0x64d'),
    ('seg_232A_01.asm', '0633', 'mov al, byte ptr [0xa2a6]'),
    ('seg_232A_01.asm', '0636', 'push ax'),
    ('seg_232A_01.asm', '0637', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '063A', 'push ss'),
    ('seg_232A_01.asm', '063B', 'push di'),
    ('seg_232A_01.asm', '063C', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '063F', 'push ax'),
    ('seg_232A_01.asm', '0640', 'push 1'),
    ('seg_232A_01.asm', '0642', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0645', 'push es'),
    ('seg_232A_01.asm', '0646', 'push di'),
    ('seg_232A_01.asm', '0647', 'push cs'),
    ('seg_232A_01.asm', '0648', 'call 0x41b'),
    ('seg_232A_01.asm', '064B', 'jmp 0x663'),
    ('seg_232A_01.asm', '064D', 'push -0x7e'),
    ('seg_232A_01.asm', '064F', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0652', 'push ss'),
    ('seg_232A_01.asm', '0653', 'push di'),
    ('seg_232A_01.asm', '0654', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '0657', 'push ax'),
    ('seg_232A_01.asm', '0658', 'push 1'),
    ('seg_232A_01.asm', '065A', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '065D', 'push es'),
    ('seg_232A_01.asm', '065E', 'push di'),
    ('seg_232A_01.asm', '065F', 'push cs'),
    ('seg_232A_01.asm', '0660', 'call 0x41b'),
    ('seg_232A_01.asm', '0663', 'mov di, 0x54d'),
    ('seg_232A_01.asm', '0666', 'push cs'),
    ('seg_232A_01.asm', '0667', 'push di'),
    ('seg_232A_01.asm', '0668', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '066B', 'push ss'),
    ('seg_232A_01.asm', '066C', 'push di'),
    ('seg_232A_01.asm', '066D', 'call far 26C9:0BFE'),
    ('seg_232A_01.asm', '0672', 'mov word ptr [bp - 0x58], ax'),
    ('seg_232A_01.asm', '0675', 'cmp word ptr [bp - 0x58], 0'),
    ('seg_232A_01.asm', '0679', 'jne 0x67d'),
    ('seg_232A_01.asm', '067B', 'jmp 0x6d9'),
    ('seg_232A_01.asm', '067D', 'mov ax, word ptr [bp - 0x58]'),
    ('seg_232A_01.asm', '0680', 'add ax, 3'),
    ('seg_232A_01.asm', '0683', 'shl ax, 1'),
    ('seg_232A_01.asm', '0685', 'mov dx, ax'),
    ('seg_232A_01.asm', '0687', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '068A', 'xor ah, ah'),
    ('seg_232A_01.asm', '068C', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '0690', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0693', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '0696', 'add di, ax'),
    ('seg_232A_01.asm', '0698', 'add di, dx'),
    ('seg_232A_01.asm', '069A', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '069E', 'push es'),
    ('seg_232A_01.asm', '069F', 'push di'),
    ('seg_232A_01.asm', '06A0', 'mov al, byte ptr [0xa2a7]'),
    ('seg_232A_01.asm', '06A3', 'push ax'),
    ('seg_232A_01.asm', '06A4', 'push 1'),
    ('seg_232A_01.asm', '06A6', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '06AB', 'mov ax, word ptr [bp - 0x58]'),
    ('seg_232A_01.asm', '06AE', 'add ax, 5'),
    ('seg_232A_01.asm', '06B1', 'shl ax, 1'),
    ('seg_232A_01.asm', '06B3', 'mov dx, ax'),
    ('seg_232A_01.asm', '06B5', 'mov al, byte ptr [bp + 0xe]'),
    ('seg_232A_01.asm', '06B8', 'xor ah, ah'),
    ('seg_232A_01.asm', '06BA', 'imul ax, ax, 0xa0'),
    ('seg_232A_01.asm', '06BE', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '06C1', 'les di, ptr es:[di]'),
    ('seg_232A_01.asm', '06C4', 'add di, ax'),
    ('seg_232A_01.asm', '06C6', 'add di, dx'),
    ('seg_232A_01.asm', '06C8', 'add di, 0xff5e'),
    ('seg_232A_01.asm', '06CC', 'push es'),
    ('seg_232A_01.asm', '06CD', 'push di'),
    ('seg_232A_01.asm', '06CE', 'mov al, byte ptr [0xa2a7]'),
    ('seg_232A_01.asm', '06D1', 'push ax'),
    ('seg_232A_01.asm', '06D2', 'push 1'),
    ('seg_232A_01.asm', '06D4', 'call far 24BC:034B'),
    ('seg_232A_01.asm', '06D9', 'leave'),
    ('seg_232A_01.asm', '06DA', 'retf 0xa'),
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
    ('seg_232A_01.asm', '0795', 'enter 0x20, 0'),
    ('seg_232A_01.asm', '0799', 'mov bx, ss'),
    ('seg_232A_01.asm', '079B', 'mov es, bx'),
    ('seg_232A_01.asm', '079D', 'mov bx, ds'),
    ('seg_232A_01.asm', '079F', 'cld'),
    ('seg_232A_01.asm', '07A0', 'lea di, [bp - 0x20]'),
    ('seg_232A_01.asm', '07A3', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '07A6', 'mov cx, 0x20'),
    ('seg_232A_01.asm', '07A9', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '07AB', 'mov ds, bx'),
    ('seg_232A_01.asm', '07AD', 'push cs'),
    ('seg_232A_01.asm', '07AE', 'call 0x99b'),
    ('seg_232A_01.asm', '07B1', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_01.asm', '07B4', 'mov ah, 1'),
    ('seg_232A_01.asm', '07B6', 'mov dx, 0x20'),
    ('seg_232A_01.asm', '07B9', 'call far 26C9:0E1F'),
    ('seg_232A_01.asm', '07BE', 'mov di, dx'),
    ('seg_232A_01.asm', '07C0', 'test byte ptr [bp + di - 0x20], al'),
    ('seg_232A_01.asm', '07C3', 'je 0x7ad'),
    ('seg_232A_01.asm', '07C5', 'leave'),
    ('seg_232A_01.asm', '07C6', 'retf 4'),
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
    ('seg_24BC_01.asm', '01C2', 'push bp'),
    ('seg_24BC_01.asm', '01C3', 'mov bp, sp'),
    ('seg_24BC_01.asm', '01C5', 'push ds'),
    ('seg_24BC_01.asm', '01C6', 'lds si, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '01CA', 'les di, ptr [bp + 8]'),
    ('seg_24BC_01.asm', '01CE', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '01D2', 'mov dx, 0'),
    ('seg_24BC_01.asm', '01D5', 'mov bx, 2'),
    ('seg_24BC_01.asm', '01D8', 'div bx'),
    ('seg_24BC_01.asm', '01DA', 'mov cx, ax'),
    ('seg_24BC_01.asm', '01DC', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '01E0', 'cld'),
    ('seg_24BC_01.asm', '01E1', 'cmp si, di'),
    ('seg_24BC_01.asm', '01E3', 'ja 0x1f6'),
    ('seg_24BC_01.asm', '01E5', 'std'),
    ('seg_24BC_01.asm', '01E6', 'add si, ax'),
    ('seg_24BC_01.asm', '01E8', 'dec si'),
    ('seg_24BC_01.asm', '01E9', 'add di, ax'),
    ('seg_24BC_01.asm', '01EB', 'dec di'),
    ('seg_24BC_01.asm', '01EC', 'cmp dl, 0'),
    ('seg_24BC_01.asm', '01EF', 'je 0x1f2'),
    ('seg_24BC_01.asm', '01F1', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '01F2', 'dec si'),
    ('seg_24BC_01.asm', '01F3', 'dec di'),
    ('seg_24BC_01.asm', '01F4', 'jmp 0x1fc'),
    ('seg_24BC_01.asm', '01F6', 'cmp dl, 0'),
    ('seg_24BC_01.asm', '01F9', 'je 0x1fc'),
    ('seg_24BC_01.asm', '01FB', 'movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '01FC', 'rep movsw word ptr es:[di], word ptr [si]'),
    ('seg_24BC_01.asm', '01FE', 'pop ds'),
    ('seg_24BC_01.asm', '01FF', 'leave'),
    ('seg_24BC_01.asm', '0200', 'retf 0xa'),
    ('seg_24BC_01.asm', '0222', 'push bp'),
    ('seg_24BC_01.asm', '0223', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0225', 'mov cx, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0229', 'push cx'),
    ('seg_24BC_01.asm', '022A', 'shr cx, 1'),
    ('seg_24BC_01.asm', '022C', 'cld'),
    ('seg_24BC_01.asm', '022D', 'les di, ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0231', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0235', 'mov ah, al'),
    ('seg_24BC_01.asm', '0237', 'rep stosw word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0239', 'pop cx'),
    ('seg_24BC_01.asm', '023A', 'and cx, 1'),
    ('seg_24BC_01.asm', '023D', 'rep stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '023F', 'leave'),
    ('seg_24BC_01.asm', '0240', 'retf 8'),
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
    ('seg_24BC_01.asm', '0568', 'push bp'),
    ('seg_24BC_01.asm', '0569', 'mov bp, sp'),
    ('seg_24BC_01.asm', '056B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '0570', 'je 0x596'),
    ('seg_24BC_01.asm', '0572', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '0577', 'jne 0x596'),
    ('seg_24BC_01.asm', '0579', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '057C', 'shl ax, 1'),
    ('seg_24BC_01.asm', '057E', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '0582', 'add di, ax'),
    ('seg_24BC_01.asm', '0584', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '0588', 'push es'),
    ('seg_24BC_01.asm', '0589', 'push di'),
    ('seg_24BC_01.asm', '058A', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '058D', 'push ds'),
    ('seg_24BC_01.asm', '058E', 'push di'),
    ('seg_24BC_01.asm', '058F', 'push 0xa0'),
    ('seg_24BC_01.asm', '0592', 'push cs'),
    ('seg_24BC_01.asm', '0593', 'call 0x1c2'),
    ('seg_24BC_01.asm', '0596', 'leave'),
    ('seg_24BC_01.asm', '0597', 'retf'),
    ('seg_24BC_01.asm', '0598', 'push bp'),
    ('seg_24BC_01.asm', '0599', 'mov bp, sp'),
    ('seg_24BC_01.asm', '059B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '05A0', 'je 0x5c6'),
    ('seg_24BC_01.asm', '05A2', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '05A7', 'jne 0x5c6'),
    ('seg_24BC_01.asm', '05A9', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '05AC', 'push ds'),
    ('seg_24BC_01.asm', '05AD', 'push di'),
    ('seg_24BC_01.asm', '05AE', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '05B1', 'shl ax, 1'),
    ('seg_24BC_01.asm', '05B3', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '05B7', 'add di, ax'),
    ('seg_24BC_01.asm', '05B9', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '05BD', 'push es'),
    ('seg_24BC_01.asm', '05BE', 'push di'),
    ('seg_24BC_01.asm', '05BF', 'push 0xa0'),
    ('seg_24BC_01.asm', '05C2', 'push cs'),
    ('seg_24BC_01.asm', '05C3', 'call 0x1c2'),
    ('seg_24BC_01.asm', '05C6', 'leave'),
    ('seg_24BC_01.asm', '05C7', 'retf'),
]
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_01EF_07.asm', '4CB6', "pstr 'Do you want to save the full seasonal information'"),
    ('seg_1B55_12.asm', '7958', "db 01 2E ; .."),
    ('seg_1B55_12.asm', '798F', "db 01 2E ; .."),
    ('seg_1B55_01.asm', '00BF', "db 01 30 ; .0"),
    ('seg_232A_01.asm', '0548', "db 01 20 02 2E 2E ; . ..."),
    ('seg_232A_01.asm', '054D', "pstr '? (Y/N)'"),
    ('seg_232A_01.asm', '06DD', "pstr '? (Y/N)'"),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T216.T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    for name, addr, text in DATA_LINES:
        lines = [' '.join(ln.split()) for ln in (T216.T189.CODE / name).read_text().splitlines() if ln.startswith(addr + ' ')]
        if lines != [addr + ' ' + text]:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


# ---------------------------------------------------------------- the model

T242 = _load(242)
SCREEN_ROWS, SCREEN_COLS = 25, 80
ROW = T239.ROW                                  # 06FD ... 073D: the 0-based row of the one-row messages
SEASON_END, SAVED_WEEK_STEP = 0x3A, 1           # 4E78 (cmp es:[di], 0x3a) and 7A57 (the byte written back); 79A1 (dec byte ptr es:[di])
QUESTION = 'Do you want to save the full seasonal information'      # cs:4CB6 (4E7E ... 4E83)
POINT = '.'                                     # cs:7958 (7960 ... 796E, the search), cs:798F (79D1 ... 79D6, the append)
NAME_LIMIT, FILE_LIMIT, YEAR_LIMIT, PATH_LIMIT = 15, 12, 10, 0x50     # 7986 (push 0xf), 79FF (push 0xc), 00E4 (push 0xa), 7A25 (push 0x50)
CENTURY, ZERO = 100, '0'                        # 00D0 (mov cx, 0x64), cs:00BF (the string '0')
EXTENSION = T242.EXTENSION                      # F238: cs:0307
RECORD_FILES = ROOT / 'runs/T61/new-season-game-files-r0001.json'
LABEL = re.compile(r'SEASON\s+(\d{4})/(\d\d)')   # F224 item 6: the label of the season of the main screen's left panel


def clip(s, n):
    """26C9:0B6D(s, n): the string kept to n characters."""
    return s[:n]


def two_digits(year):
    """1B55:00C1(year): the decimal of year mod 100 (a word: 00CB ... 00D5), with a leading 0 when it has one character (00EB ... 0117)."""
    text = clip(str(year % CENTURY), YEAR_LIMIT)
    return clip(ZERO + text, YEAR_LIMIT) if len(text) == 1 else text


def name_part(file_name):
    """1B55:795A: the file name up to the first point (26C9:0BFE finds it, 0B91 copies), at most 15 characters; nothing without a point (as 1B55:0258, F238)."""
    at = file_name.find(POINT) + 1
    return clip(file_name[:at - 1] if at else '', NAME_LIMIT)


def season_year(base_year, season):
    """79E5 ... 79F0: byte 1 of the week-state record plus [DS:DCDA] less one, as a word."""
    return (season + base_year - 1) & 0xFFFF


def seasonal_name(file_name, year):
    """1B55:7991 79C7 ... 7A01: the name part, a point and the two digits of the year, at most 12 characters (the new DS:D731)."""
    return clip(name_part(file_name) + POINT + two_digits(year), FILE_LIMIT)


def seasonal_save(state, base_year):
    """1B55:7991: (the file written, the week byte in it, the state afterwards). `state` holds the week byte, the season (byte 1), DS:D731 ('part'), DS:D6EC ('path') and DS:D73E ('file').
    The 82 bytes of DS:D6EC put back at 7A30 ... 7A3C hold DS:D731 (its name part: the splitter 24BC:14EE stores it at +0x45, F242), so the name part is the one it was; only the week byte changes."""
    name = seasonal_name(state['part'], season_year(base_year, state['season']))
    written = clip(state['path'] + name, PATH_LIMIT)
    after = dict(state, week=SEASON_END)
    return written, (state['week'] - SAVED_WEEK_STEP) & 0xFF, after


def week_end_events(week, answer):
    """01EF:4E5D ... 4EC3: what the week advance does at the end of a week with the byte 0 of the record `week`: it asks at 0x3A, saves on yes, and goes on to the new season; any other week goes on with the week."""
    if week != SEASON_END:
        return ['week']
    events = [('ask', QUESTION)]
    if answer:
        events.append('seasonal save')
    return events + ['new season']


def question_screen(before):
    """01EF:4E7E ... 4E83 over the screen of the week: the 25th row is the question."""
    return before[:ROW] + [T239.question_row(QUESTION).rstrip()]


def season_of(lines):
    """The label of the season of a main screen: (the first year, the two digits), or None."""
    for line in lines:
        m = LABEL.search(line)
        if m:
            return int(m.group(1)), m.group(2)
    return None


def questions(sessions_):
    """[(folder, step index, the game's file name, the first year of the label)] of the question screens: the game and the label come from the last main screen before it."""
    out = []
    for folder, steps in sessions_:
        for i, (path, st) in enumerate(steps):
            lines = T242.rows_of(st)
            if len(lines) != SCREEN_ROWS or QUESTION not in lines[ROW]:
                continue
            game = label = None
            for _, earlier in reversed(steps[:i]):
                before = T242.rows_of(earlier)
                if T242.is_menu(before):
                    game, label = T242.game_of(before) + EXTENSION, season_of(before)
                    break
            out.append((folder, i, game, label))
    return out


def invariants(sessions_, record):
    """(the counts, the failures): the question screens are the week's screen with the question, the answers are yes, and the file the record lists next to the game's is the one the rule names."""
    c, bad = collections.Counter(), []
    by_folder = dict(sessions_)
    for folder, i, game, label in questions(sessions_):
        steps = by_folder[folder]
        lines, before = T242.rows_of(steps[i][1]), T242.rows_of(steps[i - 1][1])
        c['questions'] += 1
        if lines == question_screen(before):
            c['questions drawn'] += 1
        else:
            bad.append((steps[i][0], 'drawn'))
        nxt = next(iter(steps[i + 1:]), None)
        answer = None if nxt is None else T239.decide(nxt[1]['keys'])
        if answer is None:
            bad.append((steps[i][0], 'no answer'))
            continue
        c['answered ' + ('yes' if answer else 'no')] += 1
    capture = record['capture']
    folder = capture.rsplit('/', 1)[0]
    number = int(capture.rsplit('-', 1)[1][:4])
    last = {q[0]: q for q in questions(sessions_) if q[1] < number}.get(folder)
    if last is None or None in last:
        bad.append((capture, 'no question before the capture'))
        return {k: v for k, v in sorted(c.items()) if v}, bad
    _, _, game, label = last
    want = seasonal_name(game, label[0] + 1)
    files = record['files']
    if want in files and game in files:
        c['seasonal file named by the rule'] += 1
    else:
        bad.append((capture, 'file', want, sorted(files)))
    c['files of the size of a save'] += sum(1 for f in files.values() if f['bytes'] == SAVE.SIZE)
    if label[1] != two_digits(label[0] + 1):
        bad.append((capture, 'label', label))
    return {k: v for k, v in sorted(c.items()) if v}, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T243 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T243 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, the {len(TABLE_SHAS)} tables')
    counts, bad = invariants(T242.all_sessions(), json.loads(RECORD_FILES.read_text()))
    if bad or not counts:
        raise SystemExit(f'T243 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T243 screens ok: {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T243 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T243', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
