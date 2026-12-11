#!/usr/bin/env python3
"""T236: the line editor of the new-game prompts (232A:0C5C with 0A60, 09BF, 0BBA and the string helpers; the callers 1B55:0AE5 and 0006:0002; the key translation 24BC:0AD8): the keys, the field and the cursor, against the committed sessions and the league files.

    python3 runs/T236/check.py --check       the listing and the tables (committed); the committed sessions: every game-name and manager's-name prompt screen is the editor's drawing of the buffer its keys give, the names returned are the ones the main menu shows; with the league files under .cache: the four defaults
    python3 runs/T236/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F233 cites are present (the editor, the field, the cursor, the character put, the string helpers, the key translation, the two callers) and the tables the editor reads (the stored screens DS:0EC6, DS:226C, DS:49B2 and DS:6AE8, the key table DS:A33F, the insert flag DS:A332).
2. The sessions (committed step records under runs/T42, T43, T44, 80 x 25 text): the keys of a step that follows a prompt screen are the editor's; every prompt screen is the model's drawing (the cursor cell shown as the cursor or as the character); the editor's last key ends it and the screens after show its result (GAME NAME, MANAGER).
3. The league files (.cache, when present): the default of the manager's name of the four committed clubs is the initial and the surname of the club's staff entry.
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
T227 = T234.T227
T221 = T234.T221
T216 = T234.T216
WORLD = _load(156, ROOT / 'runs/T156/world.py')
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'screen-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0xec6, 61): '2dcef4a637858baa47a2c784c7d19c1e431c52aa4e4d675e181a7dd67902dfce',      # the stored screen of the game-name row (1B55:0AE5)
    (0x226c, 64): '2acb9a83fe919c4de686bf3a00d6356277dc2bdccbf669915052a7aadac01aa0',      # the stored screen of the manager box (0006:0AA0)
    (0x49b2, 53): '9187be49ae7f1243f0a0164ab5d426eae7ff2278a259768861f575dd46f08410',      # the stored screen of the manager prompt line (0006:0AB3)
    (0x6ae8, 297): '7846051309fd7dca22b218a2fa1f8aff89c59af645e330ce690b6bab6b89047f',      # the stored title screen (1B55:0CF2)
    (0xa33f, 172): '8fdf9a935a13fb3428e83a468a5d64a3510fb218530a98d5a7caf2491262566c',      # the key table, two planes of 86 scan codes (24BC:0BCB)
    (0xa332, 1): '4bf5122f344554c53bde2ebb8cd2b7e3d1600ad631c385a5d7cce23c7785459a',      # the insert flag (232A:0BCD)
}
CITED = [   # (file, address, the listing's text)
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
    ('seg_232A_02.asm', '09BF', 'enter 2, 0'),
    ('seg_232A_02.asm', '09C3', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '09C6', 'shl ax, 1'),
    ('seg_232A_02.asm', '09C8', 'mov dx, ax'),
    ('seg_232A_02.asm', '09CA', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_232A_02.asm', '09CF', 'les di, ptr [0xdd58]'),
    ('seg_232A_02.asm', '09D3', 'add di, ax'),
    ('seg_232A_02.asm', '09D5', 'add di, dx'),
    ('seg_232A_02.asm', '09D7', 'mov ax, word ptr es:[di - 0xa2]'),
    ('seg_232A_02.asm', '09DC', 'mov word ptr [bp - 2], ax'),
    ('seg_232A_02.asm', '09DF', 'call far 24BC:0C58'),
    ('seg_232A_02.asm', '09E4', 'or al, al'),
    ('seg_232A_02.asm', '09E6', 'jne 0xa3e'),
    ('seg_232A_02.asm', '09E8', 'les di, ptr [0xde26]'),
    ('seg_232A_02.asm', '09EC', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '09EF', 'xor dx, dx'),
    ('seg_232A_02.asm', '09F1', 'mov cx, 3'),
    ('seg_232A_02.asm', '09F4', 'div cx'),
    ('seg_232A_02.asm', '09F6', 'shr al, 1'),
    ('seg_232A_02.asm', '09F8', 'jae 0xa18'),
    ('seg_232A_02.asm', '09FA', 'mov cx, word ptr [bp - 2]'),
    ('seg_232A_02.asm', '09FD', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0A00', 'shl ax, 1'),
    ('seg_232A_02.asm', '0A02', 'mov dx, ax'),
    ('seg_232A_02.asm', '0A04', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_232A_02.asm', '0A09', 'les di, ptr [0xdd58]'),
    ('seg_232A_02.asm', '0A0D', 'add di, ax'),
    ('seg_232A_02.asm', '0A0F', 'add di, dx'),
    ('seg_232A_02.asm', '0A11', 'mov word ptr es:[di - 0xa2], cx'),
    ('seg_232A_02.asm', '0A16', 'jmp 0xa3c'),
    ('seg_232A_02.asm', '0A18', 'mov ax, word ptr [bp - 2]'),
    ('seg_232A_02.asm', '0A1B', 'and ax, 0xf000'),
    ('seg_232A_02.asm', '0A1E', 'or ax, 0xf02'),
    ('seg_232A_02.asm', '0A21', 'mov cx, ax'),
    ('seg_232A_02.asm', '0A23', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0A26', 'shl ax, 1'),
    ('seg_232A_02.asm', '0A28', 'mov dx, ax'),
    ('seg_232A_02.asm', '0A2A', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_232A_02.asm', '0A2F', 'les di, ptr [0xdd58]'),
    ('seg_232A_02.asm', '0A33', 'add di, ax'),
    ('seg_232A_02.asm', '0A35', 'add di, dx'),
    ('seg_232A_02.asm', '0A37', 'mov word ptr es:[di - 0xa2], cx'),
    ('seg_232A_02.asm', '0A3C', 'jmp 0x9df'),
    ('seg_232A_02.asm', '0A3E', 'mov cx, word ptr [bp - 2]'),
    ('seg_232A_02.asm', '0A41', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0A44', 'shl ax, 1'),
    ('seg_232A_02.asm', '0A46', 'mov dx, ax'),
    ('seg_232A_02.asm', '0A48', 'imul ax, word ptr [bp + 8], 0xa0'),
    ('seg_232A_02.asm', '0A4D', 'les di, ptr [0xdd58]'),
    ('seg_232A_02.asm', '0A51', 'add di, ax'),
    ('seg_232A_02.asm', '0A53', 'add di, dx'),
    ('seg_232A_02.asm', '0A55', 'mov word ptr es:[di - 0xa2], cx'),
    ('seg_232A_02.asm', '0A5A', 'leave'),
    ('seg_232A_02.asm', '0A5B', 'ret 6'),
    ('seg_232A_02.asm', '0A60', 'enter 0x100, 0'),
    ('seg_232A_02.asm', '0A64', 'mov word ptr [0xdd64], 6'),
    ('seg_232A_02.asm', '0A6A', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0A6D', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0A71', 'mov al, byte ptr es:[di + 1]'),
    ('seg_232A_02.asm', '0A75', 'push ax'),
    ('seg_232A_02.asm', '0A76', 'call far 26C9:1986'),
    ('seg_232A_02.asm', '0A7B', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0A7E', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0A82', 'mov byte ptr es:[di + 1], al'),
    ('seg_232A_02.asm', '0A86', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0A89', 'mov al, byte ptr ss:[di + 8]'),
    ('seg_232A_02.asm', '0A8D', 'xor ah, ah'),
    ('seg_232A_02.asm', '0A8F', 'mov dx, ax'),
    ('seg_232A_02.asm', '0A91', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0A95', 'sub ax, dx'),
    ('seg_232A_02.asm', '0A97', 'inc ax'),
    ('seg_232A_02.asm', '0A98', 'cdq'),
    ('seg_232A_02.asm', '0A99', 'push dx'),
    ('seg_232A_02.asm', '0A9A', 'push ax'),
    ('seg_232A_02.asm', '0A9B', 'push 0'),
    ('seg_232A_02.asm', '0A9D', 'push 1'),
    ('seg_232A_02.asm', '0A9F', 'call far 24BC:04C0'),
    ('seg_232A_02.asm', '0AA4', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0AA7', 'mov byte ptr ss:[di - 2], al'),
    ('seg_232A_02.asm', '0AAB', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0AAE', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0AB2', 'cmp byte ptr es:[di], 0'),
    ('seg_232A_02.asm', '0AB6', 'jbe 0xaf3'),
    ('seg_232A_02.asm', '0AB8', 'lea di, [bp - 0x100]'),
    ('seg_232A_02.asm', '0ABC', 'push ss'),
    ('seg_232A_02.asm', '0ABD', 'push di'),
    ('seg_232A_02.asm', '0ABE', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0AC1', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0AC5', 'push es'),
    ('seg_232A_02.asm', '0AC6', 'push di'),
    ('seg_232A_02.asm', '0AC7', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0ACA', 'mov al, byte ptr ss:[di - 2]'),
    ('seg_232A_02.asm', '0ACE', 'xor ah, ah'),
    ('seg_232A_02.asm', '0AD0', 'push ax'),
    ('seg_232A_02.asm', '0AD1', 'mov al, byte ptr ss:[di + 8]'),
    ('seg_232A_02.asm', '0AD5', 'xor ah, ah'),
    ('seg_232A_02.asm', '0AD7', 'push ax'),
    ('seg_232A_02.asm', '0AD8', 'call far 26C9:0B91'),
    ('seg_232A_02.asm', '0ADD', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0AE0', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_232A_02.asm', '0AE4', 'push ax'),
    ('seg_232A_02.asm', '0AE5', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0AE9', 'push ax'),
    ('seg_232A_02.asm', '0AEA', 'mov di, 0xdd58'),
    ('seg_232A_02.asm', '0AED', 'push ds'),
    ('seg_232A_02.asm', '0AEE', 'push di'),
    ('seg_232A_02.asm', '0AEF', 'push cs'),
    ('seg_232A_02.asm', '0AF0', 'call 0x39d'),
    ('seg_232A_02.asm', '0AF3', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0AF6', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0AFA', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0AFD', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B00', 'cmp al, byte ptr ss:[di + 8]'),
    ('seg_232A_02.asm', '0B04', 'jae 0xb55'),
    ('seg_232A_02.asm', '0B06', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B09', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0B0D', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0B10', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B12', 'mov dx, ax'),
    ('seg_232A_02.asm', '0B14', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B17', 'mov al, byte ptr ss:[di + 8]'),
    ('seg_232A_02.asm', '0B1B', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B1D', 'sub ax, dx'),
    ('seg_232A_02.asm', '0B1F', 'mov byte ptr ss:[di - 0x204], al'),
    ('seg_232A_02.asm', '0B24', 'add di, 0xfdfc'),
    ('seg_232A_02.asm', '0B28', 'push ss'),
    ('seg_232A_02.asm', '0B29', 'push di'),
    ('seg_232A_02.asm', '0B2A', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B2D', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_232A_02.asm', '0B31', 'push ax'),
    ('seg_232A_02.asm', '0B32', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B35', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0B39', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0B3C', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B3E', 'mov dx, ax'),
    ('seg_232A_02.asm', '0B40', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B43', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0B47', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B49', 'add ax, dx'),
    ('seg_232A_02.asm', '0B4B', 'push ax'),
    ('seg_232A_02.asm', '0B4C', 'mov di, 0xdd58'),
    ('seg_232A_02.asm', '0B4F', 'push ds'),
    ('seg_232A_02.asm', '0B50', 'push di'),
    ('seg_232A_02.asm', '0B51', 'push cs'),
    ('seg_232A_02.asm', '0B52', 'call 0x39d'),
    ('seg_232A_02.asm', '0B55', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B58', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0B5C', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0B5F', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B61', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B64', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0B68', 'jge 0xbb6'),
    ('seg_232A_02.asm', '0B6A', 'mov di, 0xa5e'),
    ('seg_232A_02.asm', '0B6D', 'push cs'),
    ('seg_232A_02.asm', '0B6E', 'push di'),
    ('seg_232A_02.asm', '0B6F', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B72', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_232A_02.asm', '0B76', 'push ax'),
    ('seg_232A_02.asm', '0B77', 'mov al, byte ptr ss:[di + 8]'),
    ('seg_232A_02.asm', '0B7B', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B7D', 'mov dx, ax'),
    ('seg_232A_02.asm', '0B7F', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0B83', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B85', 'add ax, dx'),
    ('seg_232A_02.asm', '0B87', 'dec ax'),
    ('seg_232A_02.asm', '0B88', 'cdq'),
    ('seg_232A_02.asm', '0B89', 'push dx'),
    ('seg_232A_02.asm', '0B8A', 'push ax'),
    ('seg_232A_02.asm', '0B8B', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B8E', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0B92', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0B95', 'xor ah, ah'),
    ('seg_232A_02.asm', '0B97', 'mov dx, ax'),
    ('seg_232A_02.asm', '0B99', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0B9C', 'mov al, byte ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0BA0', 'xor ah, ah'),
    ('seg_232A_02.asm', '0BA2', 'add ax, dx'),
    ('seg_232A_02.asm', '0BA4', 'cdq'),
    ('seg_232A_02.asm', '0BA5', 'push dx'),
    ('seg_232A_02.asm', '0BA6', 'push ax'),
    ('seg_232A_02.asm', '0BA7', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '0BAC', 'push ax'),
    ('seg_232A_02.asm', '0BAD', 'mov di, 0xdd58'),
    ('seg_232A_02.asm', '0BB0', 'push ds'),
    ('seg_232A_02.asm', '0BB1', 'push di'),
    ('seg_232A_02.asm', '0BB2', 'push cs'),
    ('seg_232A_02.asm', '0BB3', 'call 0x39d'),
    ('seg_232A_02.asm', '0BB6', 'leave'),
    ('seg_232A_02.asm', '0BB7', 'ret 2'),
    ('seg_232A_02.asm', '0BBA', 'enter 0x100, 0'),
    ('seg_232A_02.asm', '0BBE', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0BC1', 'mov al, byte ptr ss:[di + 0xc]'),
    ('seg_232A_02.asm', '0BC5', 'xor ah, ah'),
    ('seg_232A_02.asm', '0BC7', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0BCB', 'jle 0xc25'),
    ('seg_232A_02.asm', '0BCD', 'cmp byte ptr [0xa332], 0'),
    ('seg_232A_02.asm', '0BD2', 'jne 0xbe9'),
    ('seg_232A_02.asm', '0BD4', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0BD7', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0BDB', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0BDE', 'xor ah, ah'),
    ('seg_232A_02.asm', '0BE0', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0BE3', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0BE7', 'jge 0xc25'),
    ('seg_232A_02.asm', '0BE9', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0BEC', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0BF0', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0BF3', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0BF6', 'cmp al, byte ptr ss:[di + 0xc]'),
    ('seg_232A_02.asm', '0BFA', 'jae 0xc25'),
    ('seg_232A_02.asm', '0BFC', 'lea di, [bp - 0x100]'),
    ('seg_232A_02.asm', '0C00', 'push ss'),
    ('seg_232A_02.asm', '0C01', 'push di'),
    ('seg_232A_02.asm', '0C02', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0C05', 'push ax'),
    ('seg_232A_02.asm', '0C06', 'call far 26C9:0C6F'),
    ('seg_232A_02.asm', '0C0B', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0C0E', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0C12', 'push es'),
    ('seg_232A_02.asm', '0C13', 'push di'),
    ('seg_232A_02.asm', '0C14', 'push 0xff'),
    ('seg_232A_02.asm', '0C17', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0C1A', 'push word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0C1E', 'call far 26C9:0C9C'),
    ('seg_232A_02.asm', '0C23', 'jmp 0xc3b'),
    ('seg_232A_02.asm', '0C25', 'mov dl, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0C28', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0C2B', 'mov ax, word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0C2F', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0C32', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0C36', 'add di, ax'),
    ('seg_232A_02.asm', '0C38', 'mov byte ptr es:[di], dl'),
    ('seg_232A_02.asm', '0C3B', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0C3E', 'mov al, byte ptr ss:[di + 0xc]'),
    ('seg_232A_02.asm', '0C42', 'xor ah, ah'),
    ('seg_232A_02.asm', '0C44', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_232A_02.asm', '0C48', 'jne 0xc58'),
    ('seg_232A_02.asm', '0C4A', 'mov al, byte ptr ss:[di + 0xc]'),
    ('seg_232A_02.asm', '0C4E', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0C51', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0C55', 'mov byte ptr es:[di], al'),
    ('seg_232A_02.asm', '0C58', 'leave'),
    ('seg_232A_02.asm', '0C59', 'ret 4'),
    ('seg_232A_02.asm', '0C5C', 'enter 0x306, 0'),
    ('seg_232A_02.asm', '0C60', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '0C63', 'xor ah, ah'),
    ('seg_232A_02.asm', '0C65', 'mov dx, ax'),
    ('seg_232A_02.asm', '0C67', 'mov al, byte ptr [bp + 8]'),
    ('seg_232A_02.asm', '0C6A', 'xor ah, ah'),
    ('seg_232A_02.asm', '0C6C', 'sub ax, dx'),
    ('seg_232A_02.asm', '0C6E', 'mov byte ptr [bp + 8], al'),
    ('seg_232A_02.asm', '0C71', 'lea di, [bp - 0x203]'),
    ('seg_232A_02.asm', '0C75', 'push ss'),
    ('seg_232A_02.asm', '0C76', 'push di'),
    ('seg_232A_02.asm', '0C77', 'push 0xff'),
    ('seg_232A_02.asm', '0C7A', 'push 0xb1'),
    ('seg_232A_02.asm', '0C7D', 'call far 24BC:0222'),
    ('seg_232A_02.asm', '0C82', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0C85', 'push es'),
    ('seg_232A_02.asm', '0C86', 'push di'),
    ('seg_232A_02.asm', '0C87', 'lea di, [bp - 0x104]'),
    ('seg_232A_02.asm', '0C8B', 'push ss'),
    ('seg_232A_02.asm', '0C8C', 'push di'),
    ('seg_232A_02.asm', '0C8D', 'push 0xff'),
    ('seg_232A_02.asm', '0C90', 'call far 26C9:0B6D'),
    ('seg_232A_02.asm', '0C95', 'mov word ptr [bp - 4], 1'),
    ('seg_232A_02.asm', '0C9A', 'mov byte ptr [bp - 0x205], 1'),
    ('seg_232A_02.asm', '0C9F', 'push bp'),
    ('seg_232A_02.asm', '0CA0', 'call 0xa60'),
    ('seg_232A_02.asm', '0CA3', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0CA6', 'xor ah, ah'),
    ('seg_232A_02.asm', '0CA8', 'push ax'),
    ('seg_232A_02.asm', '0CA9', 'mov al, byte ptr [bp - 2]'),
    ('seg_232A_02.asm', '0CAC', 'xor ah, ah'),
    ('seg_232A_02.asm', '0CAE', 'mov dx, ax'),
    ('seg_232A_02.asm', '0CB0', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '0CB3', 'xor ah, ah'),
    ('seg_232A_02.asm', '0CB5', 'add ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0CB8', 'sub ax, dx'),
    ('seg_232A_02.asm', '0CBA', 'push ax'),
    ('seg_232A_02.asm', '0CBB', 'push bp'),
    ('seg_232A_02.asm', '0CBC', 'call 0x9bf'),
    ('seg_232A_02.asm', '0CBF', 'push cs'),
    ('seg_232A_02.asm', '0CC0', 'call 0x99b'),
    ('seg_232A_02.asm', '0CC3', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0CC6', 'cmp al, 0x20'),
    ('seg_232A_02.asm', '0CC8', 'jb 0xd30'),
    ('seg_232A_02.asm', '0CCA', 'cmp al, 0x7e'),
    ('seg_232A_02.asm', '0CCC', 'ja 0xd30'),
    ('seg_232A_02.asm', '0CCE', 'cmp byte ptr [bp - 0x205], 0'),
    ('seg_232A_02.asm', '0CD3', 'je 0xcf9'),
    ('seg_232A_02.asm', '0CD5', 'lea di, [bp - 0x306]'),
    ('seg_232A_02.asm', '0CD9', 'push ss'),
    ('seg_232A_02.asm', '0CDA', 'push di'),
    ('seg_232A_02.asm', '0CDB', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0CDE', 'push ax'),
    ('seg_232A_02.asm', '0CDF', 'call far 26C9:1986'),
    ('seg_232A_02.asm', '0CE4', 'push ax'),
    ('seg_232A_02.asm', '0CE5', 'call far 26C9:0C6F'),
    ('seg_232A_02.asm', '0CEA', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0CED', 'push es'),
    ('seg_232A_02.asm', '0CEE', 'push di'),
    ('seg_232A_02.asm', '0CEF', 'push 0xff'),
    ('seg_232A_02.asm', '0CF2', 'call far 26C9:0B6D'),
    ('seg_232A_02.asm', '0CF7', 'jmp 0xd20'),
    ('seg_232A_02.asm', '0CF9', 'mov ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0CFC', 'dec ax'),
    ('seg_232A_02.asm', '0CFD', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0D00', 'add di, ax'),
    ('seg_232A_02.asm', '0D02', 'cmp byte ptr es:[di], 0x20'),
    ('seg_232A_02.asm', '0D06', 'jne 0xd18'),
    ('seg_232A_02.asm', '0D08', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0D0B', 'push ax'),
    ('seg_232A_02.asm', '0D0C', 'call far 26C9:1986'),
    ('seg_232A_02.asm', '0D11', 'push ax'),
    ('seg_232A_02.asm', '0D12', 'push bp'),
    ('seg_232A_02.asm', '0D13', 'call 0xbba'),
    ('seg_232A_02.asm', '0D16', 'jmp 0xd20'),
    ('seg_232A_02.asm', '0D18', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0D1B', 'push ax'),
    ('seg_232A_02.asm', '0D1C', 'push bp'),
    ('seg_232A_02.asm', '0D1D', 'call 0xbba'),
    ('seg_232A_02.asm', '0D20', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_02.asm', '0D23', 'xor ah, ah'),
    ('seg_232A_02.asm', '0D25', 'cmp ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0D28', 'jle 0xd2d'),
    ('seg_232A_02.asm', '0D2A', 'inc word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0D2D', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0D30', 'cmp al, 0xe'),
    ('seg_232A_02.asm', '0D32', 'jne 0xd46'),
    ('seg_232A_02.asm', '0D34', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0D37', 'push es'),
    ('seg_232A_02.asm', '0D38', 'push di'),
    ('seg_232A_02.asm', '0D39', 'push word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0D3C', 'push 1'),
    ('seg_232A_02.asm', '0D3E', 'call far 26C9:0CFB'),
    ('seg_232A_02.asm', '0D43', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0D46', 'cmp al, 0xf'),
    ('seg_232A_02.asm', '0D48', 'jne 0xd65'),
    ('seg_232A_02.asm', '0D4A', 'cmp word ptr [bp - 4], 1'),
    ('seg_232A_02.asm', '0D4E', 'jle 0xd53'),
    ('seg_232A_02.asm', '0D50', 'dec word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0D53', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0D56', 'push es'),
    ('seg_232A_02.asm', '0D57', 'push di'),
    ('seg_232A_02.asm', '0D58', 'push word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0D5B', 'push 1'),
    ('seg_232A_02.asm', '0D5D', 'call far 26C9:0CFB'),
    ('seg_232A_02.asm', '0D62', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0D65', 'cmp al, 1'),
    ('seg_232A_02.asm', '0D67', 'jne 0xd7f'),
    ('seg_232A_02.asm', '0D69', 'lea di, [bp - 0x104]'),
    ('seg_232A_02.asm', '0D6D', 'push ss'),
    ('seg_232A_02.asm', '0D6E', 'push di'),
    ('seg_232A_02.asm', '0D6F', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0D72', 'push es'),
    ('seg_232A_02.asm', '0D73', 'push di'),
    ('seg_232A_02.asm', '0D74', 'push 0xff'),
    ('seg_232A_02.asm', '0D77', 'call far 26C9:0B6D'),
    ('seg_232A_02.asm', '0D7C', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0D7F', 'cmp al, 0xd'),
    ('seg_232A_02.asm', '0D81', 'jne 0xd93'),
    ('seg_232A_02.asm', '0D83', 'cmp byte ptr [0xa332], 0'),
    ('seg_232A_02.asm', '0D88', 'mov al, 0'),
    ('seg_232A_02.asm', '0D8A', 'jne 0xd8d'),
    ('seg_232A_02.asm', '0D8C', 'inc ax'),
    ('seg_232A_02.asm', '0D8D', 'mov byte ptr [0xa332], al'),
    ('seg_232A_02.asm', '0D90', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0D93', 'cmp al, 7'),
    ('seg_232A_02.asm', '0D95', 'jne 0xdc0'),
    ('seg_232A_02.asm', '0D97', 'cmp word ptr [bp - 4], 1'),
    ('seg_232A_02.asm', '0D9B', 'jle 0xdbe'),
    ('seg_232A_02.asm', '0D9D', 'dec word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0DA0', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0DA3', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0DA6', 'xor ah, ah'),
    ('seg_232A_02.asm', '0DA8', 'cmp ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0DAB', 'jne 0xdbe'),
    ('seg_232A_02.asm', '0DAD', 'mov ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0DB0', 'add di, ax'),
    ('seg_232A_02.asm', '0DB2', 'cmp byte ptr es:[di], 0x20'),
    ('seg_232A_02.asm', '0DB6', 'jne 0xdbe'),
    ('seg_232A_02.asm', '0DB8', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0DBB', 'dec byte ptr es:[di]'),
    ('seg_232A_02.asm', '0DBE', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0DC0', 'cmp al, 8'),
    ('seg_232A_02.asm', '0DC2', 'jne 0xde7'),
    ('seg_232A_02.asm', '0DC4', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_02.asm', '0DC7', 'xor ah, ah'),
    ('seg_232A_02.asm', '0DC9', 'cmp ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0DCC', 'jle 0xde5'),
    ('seg_232A_02.asm', '0DCE', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0DD1', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0DD4', 'xor ah, ah'),
    ('seg_232A_02.asm', '0DD6', 'inc ax'),
    ('seg_232A_02.asm', '0DD7', 'cmp ax, word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0DDA', 'jne 0xde2'),
    ('seg_232A_02.asm', '0DDC', 'push 0x20'),
    ('seg_232A_02.asm', '0DDE', 'push bp'),
    ('seg_232A_02.asm', '0DDF', 'call 0xbba'),
    ('seg_232A_02.asm', '0DE2', 'inc word ptr [bp - 4]'),
    ('seg_232A_02.asm', '0DE5', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0DE7', 'cmp al, 9'),
    ('seg_232A_02.asm', '0DE9', 'jne 0xdf2'),
    ('seg_232A_02.asm', '0DEB', 'mov word ptr [bp - 4], 1'),
    ('seg_232A_02.asm', '0DF0', 'jmp 0xe13'),
    ('seg_232A_02.asm', '0DF2', 'cmp al, 0xa'),
    ('seg_232A_02.asm', '0DF4', 'jne 0xe13'),
    ('seg_232A_02.asm', '0DF6', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0DF9', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0DFC', 'xor ah, ah'),
    ('seg_232A_02.asm', '0DFE', 'inc ax'),
    ('seg_232A_02.asm', '0DFF', 'cdq'),
    ('seg_232A_02.asm', '0E00', 'push dx'),
    ('seg_232A_02.asm', '0E01', 'push ax'),
    ('seg_232A_02.asm', '0E02', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_02.asm', '0E05', 'xor ah, ah'),
    ('seg_232A_02.asm', '0E07', 'xor dx, dx'),
    ('seg_232A_02.asm', '0E09', 'push dx'),
    ('seg_232A_02.asm', '0E0A', 'push ax'),
    ('seg_232A_02.asm', '0E0B', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '0E10', 'mov word ptr [bp - 4], ax'),
    ('seg_232A_02.asm', '0E13', 'mov byte ptr [bp - 0x205], 0'),
    ('seg_232A_02.asm', '0E18', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0E1B', 'cmp al, 1'),
    ('seg_232A_02.asm', '0E1D', 'jae 0xe22'),
    ('seg_232A_02.asm', '0E1F', 'jmp 0xc9f'),
    ('seg_232A_02.asm', '0E22', 'cmp al, 2'),
    ('seg_232A_02.asm', '0E24', 'jbe 0xe29'),
    ('seg_232A_02.asm', '0E26', 'jmp 0xc9f'),
    ('seg_232A_02.asm', '0E29', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0E2C', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0E2F', 'xor ah, ah'),
    ('seg_232A_02.asm', '0E31', 'add di, ax'),
    ('seg_232A_02.asm', '0E33', 'cmp byte ptr es:[di], 0x20'),
    ('seg_232A_02.asm', '0E37', 'jne 0xe47'),
    ('seg_232A_02.asm', '0E39', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0E3C', 'cmp byte ptr es:[di], 0'),
    ('seg_232A_02.asm', '0E40', 'jbe 0xe47'),
    ('seg_232A_02.asm', '0E42', 'dec byte ptr es:[di]'),
    ('seg_232A_02.asm', '0E45', 'jmp 0xe29'),
    ('seg_232A_02.asm', '0E47', 'mov word ptr [bp - 4], 1'),
    ('seg_232A_02.asm', '0E4C', 'push bp'),
    ('seg_232A_02.asm', '0E4D', 'call 0xa60'),
    ('seg_232A_02.asm', '0E50', 'cmp byte ptr [0xde88], 1'),
    ('seg_232A_02.asm', '0E55', 'jne 0xe5c'),
    ('seg_232A_02.asm', '0E57', 'mov byte ptr [0xde88], 0'),
    ('seg_232A_02.asm', '0E5C', 'leave'),
    ('seg_232A_02.asm', '0E5D', 'retf 0xc'),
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
    ('seg_26C9_02.asm', '0CFB', 'push bp'),
    ('seg_26C9_02.asm', '0CFC', 'mov bp, sp'),
    ('seg_26C9_02.asm', '0CFE', 'sub sp, 0x200'),
    ('seg_26C9_02.asm', '0D02', 'cmp word ptr [bp + 6], 0'),
    ('seg_26C9_02.asm', '0D06', 'jle 0xd64'),
    ('seg_26C9_02.asm', '0D08', 'cmp word ptr [bp + 8], 0'),
    ('seg_26C9_02.asm', '0D0C', 'jle 0xd64'),
    ('seg_26C9_02.asm', '0D0E', 'cmp word ptr [bp + 8], 0xff'),
    ('seg_26C9_02.asm', '0D13', 'jg 0xd64'),
    ('seg_26C9_02.asm', '0D15', 'cmp word ptr [bp + 6], 0xff'),
    ('seg_26C9_02.asm', '0D1A', 'jle 0xd21'),
    ('seg_26C9_02.asm', '0D1C', 'mov word ptr [bp + 6], 0xff'),
    ('seg_26C9_02.asm', '0D21', 'lea di, [bp - 0x100]'),
    ('seg_26C9_02.asm', '0D25', 'push ss'),
    ('seg_26C9_02.asm', '0D26', 'push di'),
    ('seg_26C9_02.asm', '0D27', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0D2A', 'push es'),
    ('seg_26C9_02.asm', '0D2B', 'push di'),
    ('seg_26C9_02.asm', '0D2C', 'mov ax, 1'),
    ('seg_26C9_02.asm', '0D2F', 'push ax'),
    ('seg_26C9_02.asm', '0D30', 'mov ax, word ptr [bp + 8]'),
    ('seg_26C9_02.asm', '0D33', 'dec ax'),
    ('seg_26C9_02.asm', '0D34', 'push ax'),
    ('seg_26C9_02.asm', '0D35', 'push cs'),
    ('seg_26C9_02.asm', '0D36', 'call 0xb91'),
    ('seg_26C9_02.asm', '0D39', 'lea di, [bp - 0x200]'),
    ('seg_26C9_02.asm', '0D3D', 'push ss'),
    ('seg_26C9_02.asm', '0D3E', 'push di'),
    ('seg_26C9_02.asm', '0D3F', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0D42', 'push es'),
    ('seg_26C9_02.asm', '0D43', 'push di'),
    ('seg_26C9_02.asm', '0D44', 'mov ax, word ptr [bp + 8]'),
    ('seg_26C9_02.asm', '0D47', 'add ax, word ptr [bp + 6]'),
    ('seg_26C9_02.asm', '0D4A', 'push ax'),
    ('seg_26C9_02.asm', '0D4B', 'mov ax, 0xff'),
    ('seg_26C9_02.asm', '0D4E', 'push ax'),
    ('seg_26C9_02.asm', '0D4F', 'push cs'),
    ('seg_26C9_02.asm', '0D50', 'call 0xb91'),
    ('seg_26C9_02.asm', '0D53', 'push cs'),
    ('seg_26C9_02.asm', '0D54', 'call 0xbd2'),
    ('seg_26C9_02.asm', '0D57', 'les di, ptr [bp + 0xa]'),
    ('seg_26C9_02.asm', '0D5A', 'push es'),
    ('seg_26C9_02.asm', '0D5B', 'push di'),
    ('seg_26C9_02.asm', '0D5C', 'mov ax, 0xff'),
    ('seg_26C9_02.asm', '0D5F', 'push ax'),
    ('seg_26C9_02.asm', '0D60', 'push cs'),
    ('seg_26C9_02.asm', '0D61', 'call 0xb6d'),
    ('seg_26C9_02.asm', '0D64', 'mov sp, bp'),
    ('seg_26C9_02.asm', '0D66', 'pop bp'),
    ('seg_26C9_02.asm', '0D67', 'retf 8'),
    ('seg_26C9_03.asm', '1986', 'mov bx, sp'),
    ('seg_26C9_03.asm', '1988', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_03.asm', '198C', 'cmp al, 0x61'),
    ('seg_26C9_03.asm', '198E', 'jb 0x1996'),
    ('seg_26C9_03.asm', '1990', 'cmp al, 0x7a'),
    ('seg_26C9_03.asm', '1992', 'ja 0x1996'),
    ('seg_26C9_03.asm', '1994', 'sub al, 0x20'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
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
    ('seg_24BC_02.asm', '0AD8', 'enter 6, 0'),
    ('seg_24BC_02.asm', '0ADC', 'mov ax, 0x2864   ; relocated segment word 2864'),
    ('seg_24BC_02.asm', '0ADF', 'mov ds, ax'),
    ('seg_24BC_02.asm', '0AE1', 'sti'),
    ('seg_24BC_02.asm', '0AE2', 'in al, 0x60'),
    ('seg_24BC_02.asm', '0AE4', 'xor ah, ah'),
    ('seg_24BC_02.asm', '0AE6', 'mov word ptr [bp - 2], ax'),
    ('seg_24BC_02.asm', '0AE9', 'in al, 0x61'),
    ('seg_24BC_02.asm', '0AEB', 'xor ah, ah'),
    ('seg_24BC_02.asm', '0AED', 'mov word ptr [bp - 4], ax'),
    ('seg_24BC_02.asm', '0AF0', 'mov ax, word ptr [bp - 4]'),
    ('seg_24BC_02.asm', '0AF3', 'or ax, 0x80'),
    ('seg_24BC_02.asm', '0AF6', 'out 0x61, al'),
    ('seg_24BC_02.asm', '0AF8', 'mov al, byte ptr [bp - 4]'),
    ('seg_24BC_02.asm', '0AFB', 'out 0x61, al'),
    ('seg_24BC_02.asm', '0AFD', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0B00', 'mov word ptr [0xdefe], ax'),
    ('seg_24BC_02.asm', '0B03', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0B06', 'and ax, 0x7f'),
    ('seg_24BC_02.asm', '0B09', 'cmp ax, 0x56'),
    ('seg_24BC_02.asm', '0B0C', 'jbe 0xb11'),
    ('seg_24BC_02.asm', '0B0E', 'jmp 0xc09'),
    ('seg_24BC_02.asm', '0B11', 'cmp word ptr [bp - 2], 0x80'),
    ('seg_24BC_02.asm', '0B16', 'jb 0xb1b'),
    ('seg_24BC_02.asm', '0B18', 'jmp 0xbfc'),
    ('seg_24BC_02.asm', '0B1B', 'mov di, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0B1E', 'mov byte ptr [di - 0x215d], 1'),
    ('seg_24BC_02.asm', '0B23', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0B26', 'cmp ax, 0x3a'),
    ('seg_24BC_02.asm', '0B29', 'jne 0xb3a'),
    ('seg_24BC_02.asm', '0B2B', 'cmp byte ptr [0xa3ec], 0'),
    ('seg_24BC_02.asm', '0B30', 'mov al, 0'),
    ('seg_24BC_02.asm', '0B32', 'jne 0xb35'),
    ('seg_24BC_02.asm', '0B34', 'inc ax'),
    ('seg_24BC_02.asm', '0B35', 'mov byte ptr [0xa3ec], al'),
    ('seg_24BC_02.asm', '0B38', 'jmp 0xb74'),
    ('seg_24BC_02.asm', '0B3A', 'cmp ax, 0x45'),
    ('seg_24BC_02.asm', '0B3D', 'jne 0xb4e'),
    ('seg_24BC_02.asm', '0B3F', 'cmp byte ptr [0xa3ed], 0'),
    ('seg_24BC_02.asm', '0B44', 'mov al, 0'),
    ('seg_24BC_02.asm', '0B46', 'jne 0xb49'),
    ('seg_24BC_02.asm', '0B48', 'inc ax'),
    ('seg_24BC_02.asm', '0B49', 'mov byte ptr [0xa3ed], al'),
    ('seg_24BC_02.asm', '0B4C', 'jmp 0xb74'),
    ('seg_24BC_02.asm', '0B4E', 'cmp ax, 0x46'),
    ('seg_24BC_02.asm', '0B51', 'jne 0xb62'),
    ('seg_24BC_02.asm', '0B53', 'cmp byte ptr [0xa3ef], 0'),
    ('seg_24BC_02.asm', '0B58', 'mov al, 0'),
    ('seg_24BC_02.asm', '0B5A', 'jne 0xb5d'),
    ('seg_24BC_02.asm', '0B5C', 'inc ax'),
    ('seg_24BC_02.asm', '0B5D', 'mov byte ptr [0xa3ef], al'),
    ('seg_24BC_02.asm', '0B60', 'jmp 0xb74'),
    ('seg_24BC_02.asm', '0B62', 'cmp ax, 0x52'),
    ('seg_24BC_02.asm', '0B65', 'jne 0xb74'),
    ('seg_24BC_02.asm', '0B67', 'cmp byte ptr [0xa3ee], 0'),
    ('seg_24BC_02.asm', '0B6C', 'mov al, 0'),
    ('seg_24BC_02.asm', '0B6E', 'jne 0xb71'),
    ('seg_24BC_02.asm', '0B70', 'inc ax'),
    ('seg_24BC_02.asm', '0B71', 'mov byte ptr [0xa3ee], al'),
    ('seg_24BC_02.asm', '0B74', 'cmp byte ptr [0xdecd], 0'),
    ('seg_24BC_02.asm', '0B79', 'jne 0xb86'),
    ('seg_24BC_02.asm', '0B7B', 'cmp byte ptr [0xded9], 0'),
    ('seg_24BC_02.asm', '0B80', 'jne 0xb86'),
    ('seg_24BC_02.asm', '0B82', 'mov al, 0'),
    ('seg_24BC_02.asm', '0B84', 'jmp 0xb88'),
    ('seg_24BC_02.asm', '0B86', 'mov al, 1'),
    ('seg_24BC_02.asm', '0B88', 'mov byte ptr [bp - 5], al'),
    ('seg_24BC_02.asm', '0B8B', 'cmp word ptr [bp - 2], 0x47'),
    ('seg_24BC_02.asm', '0B8F', 'jb 0xb9d'),
    ('seg_24BC_02.asm', '0B91', 'cmp word ptr [bp - 2], 0x53'),
    ('seg_24BC_02.asm', '0B95', 'ja 0xb9d'),
    ('seg_24BC_02.asm', '0B97', 'mov byte ptr [bp - 5], 0'),
    ('seg_24BC_02.asm', '0B9B', 'jmp 0xbbf'),
    ('seg_24BC_02.asm', '0B9D', 'cmp byte ptr [0xa3ec], 0'),
    ('seg_24BC_02.asm', '0BA2', 'je 0xbbf'),
    ('seg_24BC_02.asm', '0BA4', 'mov di, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0BA7', 'mov al, byte ptr [di - 0x5cc1]'),
    ('seg_24BC_02.asm', '0BAB', 'cmp al, 0x61'),
    ('seg_24BC_02.asm', '0BAD', 'jb 0xbbf'),
    ('seg_24BC_02.asm', '0BAF', 'cmp al, 0x7a'),
    ('seg_24BC_02.asm', '0BB1', 'ja 0xbbf'),
    ('seg_24BC_02.asm', '0BB3', 'cmp byte ptr [bp - 5], 0'),
    ('seg_24BC_02.asm', '0BB7', 'mov al, 0'),
    ('seg_24BC_02.asm', '0BB9', 'jne 0xbbc'),
    ('seg_24BC_02.asm', '0BBB', 'inc ax'),
    ('seg_24BC_02.asm', '0BBC', 'mov byte ptr [bp - 5], al'),
    ('seg_24BC_02.asm', '0BBF', 'mov dx, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0BC2', 'mov al, byte ptr [bp - 5]'),
    ('seg_24BC_02.asm', '0BC5', 'cwde'),
    ('seg_24BC_02.asm', '0BC6', 'imul di, ax, 0x56'),
    ('seg_24BC_02.asm', '0BC9', 'add di, dx'),
    ('seg_24BC_02.asm', '0BCB', 'mov al, byte ptr [di - 0x5cc1]'),
    ('seg_24BC_02.asm', '0BCF', 'xor ah, ah'),
    ('seg_24BC_02.asm', '0BD1', 'mov word ptr [bp - 2], ax'),
    ('seg_24BC_02.asm', '0BD4', 'cmp word ptr [bp - 2], 0'),
    ('seg_24BC_02.asm', '0BD8', 'je 0xbfa'),
    ('seg_24BC_02.asm', '0BDA', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0BDD', 'mov word ptr [0xde8c], ax'),
    ('seg_24BC_02.asm', '0BE0', 'cmp byte ptr [0xdedb], 0'),
    ('seg_24BC_02.asm', '0BE5', 'je 0xbed'),
    ('seg_24BC_02.asm', '0BE7', 'add word ptr [0xde8c], 0x200'),
    ('seg_24BC_02.asm', '0BED', 'cmp byte ptr [0xdec0], 0'),
    ('seg_24BC_02.asm', '0BF2', 'je 0xbfa'),
    ('seg_24BC_02.asm', '0BF4', 'add word ptr [0xde8c], 0x100'),
    ('seg_24BC_02.asm', '0BFA', 'jmp 0xc09'),
    ('seg_24BC_02.asm', '0BFC', 'mov ax, word ptr [bp - 2]'),
    ('seg_24BC_02.asm', '0BFF', 'and ax, 0x7f'),
    ('seg_24BC_02.asm', '0C02', 'mov di, ax'),
    ('seg_24BC_02.asm', '0C04', 'mov byte ptr [di - 0x215d], 0'),
    ('seg_24BC_02.asm', '0C09', 'mov al, 0x20'),
    ('seg_24BC_02.asm', '0C0B', 'out 0x20, al'),
    ('seg_24BC_02.asm', '0C0D', 'leave'),
    ('seg_24BC_02.asm', '0C0E', 'pop es'),
    ('seg_24BC_02.asm', '0C0F', 'pop ds'),
    ('seg_24BC_02.asm', '0C10', 'pop di'),
    ('seg_24BC_02.asm', '0C11', 'pop si'),
    ('seg_24BC_02.asm', '0C12', 'pop dx'),
    ('seg_24BC_02.asm', '0C13', 'pop cx'),
    ('seg_24BC_02.asm', '0C14', 'pop bx'),
    ('seg_24BC_02.asm', '0C15', 'pop ax'),
    ('seg_24BC_02.asm', '0C16', 'iret'),
    ('seg_24BC_02.asm', '0C17', 'push bp'),
    ('seg_24BC_02.asm', '0C18', 'mov bp, sp'),
    ('seg_24BC_02.asm', '0C1A', 'cmp word ptr [0xde8e], 0'),
    ('seg_24BC_02.asm', '0C1F', 'jbe 0xc3d'),
    ('seg_24BC_02.asm', '0C21', 'mov ax, word ptr [0xde90]'),
    ('seg_24BC_02.asm', '0C24', 'mov word ptr [0xde88], ax'),
    ('seg_24BC_02.asm', '0C27', 'mov di, 0xde92'),
    ('seg_24BC_02.asm', '0C2A', 'push ds'),
    ('seg_24BC_02.asm', '0C2B', 'push di'),
    ('seg_24BC_02.asm', '0C2C', 'mov di, 0xde90'),
    ('seg_24BC_02.asm', '0C2F', 'push ds'),
    ('seg_24BC_02.asm', '0C30', 'push di'),
    ('seg_24BC_02.asm', '0C31', 'push 0x12'),
    ('seg_24BC_02.asm', '0C33', 'push cs'),
    ('seg_24BC_02.asm', '0C34', 'call 0x1c2'),
    ('seg_24BC_02.asm', '0C37', 'dec word ptr [0xde8e]'),
    ('seg_24BC_02.asm', '0C3B', 'jmp 0xc50'),
    ('seg_24BC_02.asm', '0C3D', 'push cs'),
    ('seg_24BC_02.asm', '0C3E', 'call 0xc58'),
    ('seg_24BC_02.asm', '0C41', 'or al, al'),
    ('seg_24BC_02.asm', '0C43', 'je 0xc3d'),
    ('seg_24BC_02.asm', '0C45', 'mov ax, word ptr [0xde8c]'),
    ('seg_24BC_02.asm', '0C48', 'mov word ptr [0xde88], ax'),
    ('seg_24BC_02.asm', '0C4B', 'xor ax, ax'),
    ('seg_24BC_02.asm', '0C4D', 'mov word ptr [0xde8c], ax'),
    ('seg_24BC_02.asm', '0C50', 'mov ax, word ptr [0xde88]'),
    ('seg_24BC_02.asm', '0C53', 'mov word ptr [0xde8a], ax'),
    ('seg_24BC_02.asm', '0C56', 'leave'),
    ('seg_24BC_02.asm', '0C57', 'retf'),
    ('seg_24BC_02.asm', '0C58', 'enter 2, 0'),
    ('seg_24BC_02.asm', '0C5C', 'mov di, 0xf918'),
    ('seg_24BC_02.asm', '0C5F', 'push ds'),
    ('seg_24BC_02.asm', '0C60', 'push di'),
    ('seg_24BC_02.asm', '0C61', 'push cs'),
    ('seg_24BC_02.asm', '0C62', 'call 0x98f'),
    ('seg_24BC_02.asm', '0C65', 'cmp word ptr [0xde8c], 0'),
    ('seg_24BC_02.asm', '0C6A', 'ja 0xc77'),
    ('seg_24BC_02.asm', '0C6C', 'cmp word ptr [0xde8e], 0'),
    ('seg_24BC_02.asm', '0C71', 'ja 0xc77'),
    ('seg_24BC_02.asm', '0C73', 'mov al, 0'),
    ('seg_24BC_02.asm', '0C75', 'jmp 0xc79'),
    ('seg_24BC_02.asm', '0C77', 'mov al, 1'),
    ('seg_24BC_02.asm', '0C79', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_02.asm', '0C7C', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_02.asm', '0C7F', 'leave'),
    ('seg_24BC_02.asm', '0C80', 'retf'),
    ('seg_1B55_02.asm', '0AE5', 'enter 0x100, 0'),
    ('seg_1B55_02.asm', '0AE9', 'mov di, 0xec6'),
    ('seg_1B55_02.asm', '0AEC', 'push ds'),
    ('seg_1B55_02.asm', '0AED', 'push di'),
    ('seg_1B55_02.asm', '0AEE', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0AF1', 'push ds'),
    ('seg_1B55_02.asm', '0AF2', 'push di'),
    ('seg_1B55_02.asm', '0AF3', 'call far 232A:052F'),
    ('seg_1B55_02.asm', '0AF8', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_02.asm', '0AFC', 'add di, 0xf00'),
    ('seg_1B55_02.asm', '0B00', 'push es'),
    ('seg_1B55_02.asm', '0B01', 'push di'),
    ('seg_1B55_02.asm', '0B02', 'les di, ptr [0xdd58]'),
    ('seg_1B55_02.asm', '0B06', 'add di, 0xf00'),
    ('seg_1B55_02.asm', '0B0A', 'push es'),
    ('seg_1B55_02.asm', '0B0B', 'push di'),
    ('seg_1B55_02.asm', '0B0C', 'push 0xa0'),
    ('seg_1B55_02.asm', '0B0F', 'call far 24BC:01C2'),
    ('seg_1B55_02.asm', '0B14', 'lea di, [bp - 0x100]'),
    ('seg_1B55_02.asm', '0B18', 'push ss'),
    ('seg_1B55_02.asm', '0B19', 'push di'),
    ('seg_1B55_02.asm', '0B1A', 'mov di, 0xd731'),
    ('seg_1B55_02.asm', '0B1D', 'push ds'),
    ('seg_1B55_02.asm', '0B1E', 'push di'),
    ('seg_1B55_02.asm', '0B1F', 'push 1'),
    ('seg_1B55_02.asm', '0B21', 'mov di, 0xade'),
    ('seg_1B55_02.asm', '0B24', 'push cs'),
    ('seg_1B55_02.asm', '0B25', 'push di'),
    ('seg_1B55_02.asm', '0B26', 'mov di, 0xd731'),
    ('seg_1B55_02.asm', '0B29', 'push ds'),
    ('seg_1B55_02.asm', '0B2A', 'push di'),
    ('seg_1B55_02.asm', '0B2B', 'call far 26C9:0BFE'),
    ('seg_1B55_02.asm', '0B30', 'dec ax'),
    ('seg_1B55_02.asm', '0B31', 'push ax'),
    ('seg_1B55_02.asm', '0B32', 'call far 26C9:0B91'),
    ('seg_1B55_02.asm', '0B37', 'mov di, 0xd73e'),
    ('seg_1B55_02.asm', '0B3A', 'push ds'),
    ('seg_1B55_02.asm', '0B3B', 'push di'),
    ('seg_1B55_02.asm', '0B3C', 'push 0x50'),
    ('seg_1B55_02.asm', '0B3E', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '0B43', 'mov di, 0xd73e'),
    ('seg_1B55_02.asm', '0B46', 'push ds'),
    ('seg_1B55_02.asm', '0B47', 'push di'),
    ('seg_1B55_02.asm', '0B48', 'push 0x50'),
    ('seg_1B55_02.asm', '0B4A', 'push 0x24'),
    ('seg_1B55_02.asm', '0B4C', 'push 0x2d'),
    ('seg_1B55_02.asm', '0B4E', 'push 0x19'),
    ('seg_1B55_02.asm', '0B50', 'call far 232A:0C5C'),
    ('seg_1B55_02.asm', '0CF2', 'enter 4, 0'),
    ('seg_1B55_02.asm', '0CF6', 'mov di, 0x6ae8'),
    ('seg_1B55_02.asm', '0CF9', 'push ds'),
    ('seg_1B55_02.asm', '0CFA', 'push di'),
    ('seg_1B55_02.asm', '0CFB', 'mov di, 0xdd5c'),
    ('seg_1B55_02.asm', '0CFE', 'push ds'),
    ('seg_1B55_02.asm', '0CFF', 'push di'),
    ('seg_1B55_02.asm', '0D00', 'call far 232A:052F'),
    ('seg_1B55_02.asm', '0D05', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_02.asm', '0D09', 'push es'),
    ('seg_1B55_02.asm', '0D0A', 'push di'),
    ('seg_1B55_02.asm', '0D0B', 'les di, ptr [0xdd58]'),
    ('seg_1B55_02.asm', '0D0F', 'push es'),
    ('seg_1B55_02.asm', '0D10', 'push di'),
    ('seg_1B55_02.asm', '0D11', 'push 0xfa0'),
    ('seg_1B55_02.asm', '0D14', 'call far 26C9:0A12'),
    ('seg_1B55_02.asm', '0D19', 'mov di, 0xc99'),
    ('seg_1B55_02.asm', '0D1C', 'push cs'),
    ('seg_1B55_02.asm', '0D1D', 'push di'),
    ('seg_1B55_02.asm', '0D1E', 'call far 232A:06E5'),
    ('seg_1B55_02.asm', '0D23', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0D26', 'mov al, 0'),
    ('seg_1B55_02.asm', '0D28', 'or al, al'),
    ('seg_1B55_02.asm', '0D2A', 'je 0xd32'),
    ('seg_1B55_02.asm', '0D2C', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D30', 'jne 0xd36'),
    ('seg_1B55_02.asm', '0D32', 'mov al, 0'),
    ('seg_1B55_02.asm', '0D34', 'jmp 0xd38'),
    ('seg_1B55_02.asm', '0D36', 'mov al, 1'),
    ('seg_1B55_02.asm', '0D38', 'push ax'),
    ('seg_1B55_02.asm', '0D39', 'mov di, 0xcba'),
    ('seg_1B55_02.asm', '0D3C', 'push cs'),
    ('seg_1B55_02.asm', '0D3D', 'push di'),
    ('seg_1B55_02.asm', '0D3E', 'call far 232A:0098'),
    ('seg_1B55_02.asm', '0D43', 'or al, al'),
    ('seg_1B55_02.asm', '0D45', 'je 0xd4b'),
    ('seg_1B55_02.asm', '0D47', 'mov byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D4B', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0D4F', 'jne 0xd5c'),
    ('seg_1B55_02.asm', '0D51', 'call 0xae5'),
    ('seg_1B55_02.asm', '0D54', 'push 1'),
    ('seg_1B55_02.asm', '0D56', 'push cs'),
    ('seg_1B55_02.asm', '0D57', 'call 0x730'),
    ('seg_1B55_02.asm', '0D5A', 'jmp 0xd90'),
    ('seg_0006_01.asm', '0002', 'enter 0x11c, 0'),
    ('seg_0006_01.asm', '0006', 'mov bx, ss'),
    ('seg_0006_01.asm', '0008', 'mov es, bx'),
    ('seg_0006_01.asm', '000A', 'mov bx, ds'),
    ('seg_0006_01.asm', '000C', 'cld'),
    ('seg_0006_01.asm', '000D', 'lea di, [bp - 0xe]'),
    ('seg_0006_01.asm', '0010', 'lds si, ptr [bp + 6]'),
    ('seg_0006_01.asm', '0013', 'lodsb al, byte ptr [si]'),
    ('seg_0006_01.asm', '0014', 'cmp al, 0xc'),
    ('seg_0006_01.asm', '0016', 'jb 0x1a'),
    ('seg_0006_01.asm', '0018', 'mov al, 0xc'),
    ('seg_0006_01.asm', '001A', 'stosb byte ptr es:[di], al'),
    ('seg_0006_01.asm', '001B', 'xchg cx, ax'),
    ('seg_0006_01.asm', '001C', 'xor ch, ch'),
    ('seg_0006_01.asm', '001E', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_0006_01.asm', '0020', 'mov ds, bx'),
    ('seg_0006_01.asm', '0022', 'lea di, [bp - 0x11c]'),
    ('seg_0006_01.asm', '0026', 'push ss'),
    ('seg_0006_01.asm', '0027', 'push di'),
    ('seg_0006_01.asm', '0028', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_0006_01.asm', '002B', 'les di, ptr [0xdcd4]'),
    ('seg_0006_01.asm', '002F', 'add di, ax'),
    ('seg_0006_01.asm', '0031', 'mov al, byte ptr es:[di]'),
    ('seg_0006_01.asm', '0034', 'push ax'),
    ('seg_0006_01.asm', '0035', 'call far 26C9:0C6F'),
    ('seg_0006_01.asm', '003A', 'mov di, 0'),
    ('seg_0006_01.asm', '003D', 'push cs'),
    ('seg_0006_01.asm', '003E', 'push di'),
    ('seg_0006_01.asm', '003F', 'call far 26C9:0BD2'),
    ('seg_0006_01.asm', '0044', 'imul ax, word ptr [bp + 0xe], 0xb'),
    ('seg_0006_01.asm', '0048', 'les di, ptr [0xdccc]'),
    ('seg_0006_01.asm', '004C', 'add di, ax'),
    ('seg_0006_01.asm', '004E', 'push es'),
    ('seg_0006_01.asm', '004F', 'push di'),
    ('seg_0006_01.asm', '0050', 'call far 26C9:0BD2'),
    ('seg_0006_01.asm', '0055', 'lea di, [bp - 0x1c]'),
    ('seg_0006_01.asm', '0058', 'push ss'),
    ('seg_0006_01.asm', '0059', 'push di'),
    ('seg_0006_01.asm', '005A', 'push 0xc'),
    ('seg_0006_01.asm', '005C', 'call far 26C9:0B6D'),
    ('seg_0006_01.asm', '0061', 'cmp word ptr [bp + 0xc], 0'),
    ('seg_0006_01.asm', '0065', 'jne 0x7a'),
    ('seg_0006_01.asm', '0067', 'lea di, [bp - 0xe]'),
    ('seg_0006_01.asm', '006A', 'push ss'),
    ('seg_0006_01.asm', '006B', 'push di'),
    ('seg_0006_01.asm', '006C', 'lea di, [bp - 0x1c]'),
    ('seg_0006_01.asm', '006F', 'push ss'),
    ('seg_0006_01.asm', '0070', 'push di'),
    ('seg_0006_01.asm', '0071', 'push 0xc'),
    ('seg_0006_01.asm', '0073', 'call far 26C9:0B6D'),
    ('seg_0006_01.asm', '0078', 'jmp 0x95'),
    ('seg_0006_01.asm', '007A', 'lea di, [bp - 0x1c]'),
    ('seg_0006_01.asm', '007D', 'push ss'),
    ('seg_0006_01.asm', '007E', 'push di'),
    ('seg_0006_01.asm', '007F', 'push 0xc'),
    ('seg_0006_01.asm', '0081', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0006_01.asm', '0084', 'push ax'),
    ('seg_0006_01.asm', '0085', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0006_01.asm', '0088', 'add ax, 0xc'),
    ('seg_0006_01.asm', '008B', 'push ax'),
    ('seg_0006_01.asm', '008C', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_0006_01.asm', '008F', 'push ax'),
    ('seg_0006_01.asm', '0090', 'call far 232A:0C5C'),
    ('seg_0006_01.asm', '0095', 'mov dl, byte ptr [bp - 0x1b]'),
    ('seg_0006_01.asm', '0098', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_0006_01.asm', '009B', 'les di, ptr [0xdcd4]'),
    ('seg_0006_01.asm', '009F', 'add di, ax'),
    ('seg_0006_01.asm', '00A1', 'mov byte ptr es:[di], dl'),
    ('seg_0006_01.asm', '00A4', 'lea di, [bp - 0x1c]'),
    ('seg_0006_01.asm', '00A7', 'push ss'),
    ('seg_0006_01.asm', '00A8', 'push di'),
    ('seg_0006_01.asm', '00A9', 'push 1'),
    ('seg_0006_01.asm', '00AB', 'cmp byte ptr [bp - 0x1a], 0x20'),
    ('seg_0006_01.asm', '00AF', 'mov al, 0'),
    ('seg_0006_01.asm', '00B1', 'jne 0xb4'),
    ('seg_0006_01.asm', '00B3', 'inc ax'),
    ('seg_0006_01.asm', '00B4', 'xor ah, ah'),
    ('seg_0006_01.asm', '00B6', 'inc ax'),
    ('seg_0006_01.asm', '00B7', 'push ax'),
    ('seg_0006_01.asm', '00B8', 'call far 26C9:0CFB'),
    ('seg_0006_01.asm', '00BD', 'imul ax, word ptr [bp + 0xe], 0xb'),
    ('seg_0006_01.asm', '00C1', 'les di, ptr [0xdccc]'),
    ('seg_0006_01.asm', '00C5', 'add di, ax'),
    ('seg_0006_01.asm', '00C7', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0006_01.asm', '00CB', 'push ax'),
    ('seg_0006_01.asm', '00CC', 'call far 26C9:1986'),
    ('seg_0006_01.asm', '00D1', 'mov dl, al'),
    ('seg_0006_01.asm', '00D3', 'imul ax, word ptr [bp + 0xe], 0xb'),
    ('seg_0006_01.asm', '00D7', 'les di, ptr [0xdccc]'),
    ('seg_0006_01.asm', '00DB', 'add di, ax'),
    ('seg_0006_01.asm', '00DD', 'mov byte ptr es:[di + 1], dl'),
    ('seg_0006_01.asm', '00E1', 'lea di, [bp - 0x1c]'),
    ('seg_0006_01.asm', '00E4', 'push ss'),
    ('seg_0006_01.asm', '00E5', 'push di'),
    ('seg_0006_01.asm', '00E6', 'imul ax, word ptr [bp + 0xe], 0xb'),
    ('seg_0006_01.asm', '00EA', 'les di, ptr [0xdccc]'),
    ('seg_0006_01.asm', '00EE', 'add di, ax'),
    ('seg_0006_01.asm', '00F0', 'push es'),
    ('seg_0006_01.asm', '00F1', 'push di'),
    ('seg_0006_01.asm', '00F2', 'push 0xa'),
    ('seg_0006_01.asm', '00F4', 'call far 26C9:0B6D'),
    ('seg_0006_01.asm', '00F9', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0006_01.asm', '00FD', 'je 0x10e'),
    ('seg_0006_01.asm', '00FF', 'mov dl, byte ptr [bp + 4]'),
    ('seg_0006_01.asm', '0102', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_0006_01.asm', '0105', 'les di, ptr [0xdcd0]'),
    ('seg_0006_01.asm', '0109', 'add di, ax'),
    ('seg_0006_01.asm', '010B', 'mov byte ptr es:[di], dl'),
    ('seg_0006_01.asm', '010E', 'leave'),
    ('seg_0006_01.asm', '010F', 'ret 0xc'),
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
KEYTAB_AT, PLANE = 0xA33F, 0x56                 # 0B9D ... 0BCB: the table [DS:A33F + 0x56 * plane + scan code], two planes
INSERT_AT = 0xA332                              # 0BCD: the insert flag [DS:A332]
KEYPAD = (0x47, 0x53)                           # 0B8B ... 0B97: the scan codes of the cursor keys always read the plane 0
SCAN_CAPS, SCAN_SHIFT = 0x3A, (0x2A, 0x36)      # 0B26: Caps Lock toggles [DS:A3EC]; [DS:DECD], [DS:DED9] are the shift keys' states
FILL = 0xB1                                     # 0C7A: 24BC:0222 fills a buffer of 255 bytes with 0xB1 (the shaded block of the empty cells)
BLANK, CURSOR_CELL = 0x20, 0x02                 # 0A5E (the pstr ' '); 0A1E: the cursor cell is character 2 in white on the cell's background
WHITE = 0xF                                     # 0A1E: or ax, 0xF02
FIELD_COLOUR = 6                                # 0A64: mov [DS:DD64], 6: the attribute 039D paints
ESC, RETURN, LEFT, RIGHT, HOME, END, INSERT, DELETE, BACKSPACE = 1, 2, 7, 8, 9, 0xA, 0xD, 0xE, 0xF   # F211 and the table
UNDO_MAX, STRING_MAX = 0xFF, 0xFF               # 0C77, 0C90: the saved copy and every string operation are 255 bytes
GAME_PROMPT = dict(name='game', row=25, c0=36, c1=45, maxlen=0x50)         # 0B3C ... 0B50: 232A:0C5C(DS:D73E, 0x50, 0x24, 0x2D, 0x19)
MANAGER_PROMPT = dict(name='manager', row=23, c0=4, c1=16, maxlen=12)      # 0AD6 ... 0AE4: 0006:0002(.., row 0x17, column 4, ..) and 0050 ... 0090: 232A:0C5C(buf, 0xC, column, column + 0xC, row)
GAME_DEFAULT = 'Save1'                          # the screens' default: DS:D731 holds 'Save1.1-0' when the prompt opens (its assignment is not read here)
MANAGER_WIDTH = 12                              # 0006:0014 ... 0018: the default is cut at 12 letters
SURNAME_MAX = 10                                # 0006:00F2: the entry holds 10 letters
GLYPH = {0x10: '►', 0x1B: '←', 0x1A: '→', 0xB1: '▒', 0x02: '☻'}
KEYTAB = bytes(DS[KEYTAB_AT + i] for i in range(2 * PLANE))
INSERT_DEFAULT = DS[INSERT_AT]

NAMED_SCANS = {'Escape': 0x01, 'BackSpace': 0x0E, 'Tab': 0x0F, 'Return': 0x1C, 'space': 0x39, 'Home': 0x47, 'Up': 0x48, 'Prior': 0x49, 'Left': 0x4B, 'Right': 0x4D,
               'End': 0x4F, 'Down': 0x50, 'Next': 0x51, 'Insert': 0x52, 'Delete': 0x53}


def up(b):
    """26C9:1986: a to z become capitals, nothing else changes."""
    return b - 0x20 if 0x61 <= b <= 0x7A else b


def translate(scan, shift=False, caps=False):
    """24BC:0B8B ... 0BD1: the key's code. The plane is 1 when a shift key is down; the cursor keys (scan codes 0x47 ... 0x53) always read the plane 0; Caps Lock changes the plane of a letter."""
    plane = 1 if shift else 0
    if KEYPAD[0] <= scan <= KEYPAD[1]:
        plane = 0
    elif caps and 0x61 <= KEYTAB[scan] <= 0x7A:
        plane ^= 1
    return KEYTAB[PLANE * plane + scan]


def scan_of(name):
    """(the scan code, shift) of a key as the committed sessions name it: a named key, or the character it types."""
    if name in NAMED_SCANS:
        return NAMED_SCANS[name], False
    if len(name) == 1:
        b = ord(name)
        for plane in (0, 1):
            for scan in range(PLANE):
                if KEYTAB[PLANE * plane + scan] == b and (plane == 0 or b not in KEYTAB[:PLANE]):
                    return scan, plane == 1
    raise KeyError(name)


def code_of(name):
    """The byte the editor sees ([DS:DE88], read as a byte at 0C60 ... 0D31): the code of the key."""
    scan, shift = scan_of(name)
    return translate(scan, shift) & 0xFF


def pas_copy(s, i, n):
    """26C9:0B91: the characters i ... i + n - 1 of a string (an index below 1 is 1, a count below 0 is 0, nothing past the end)."""
    i = max(i, 1)
    avail = s[0] - i + 1 if s[0] >= i else 0
    return bytes(s[i:i + min(avail, max(n, 0))])


class Editor:
    """232A:0C5C on a string of bytes (length byte, 255 characters): the buffer, the cursor p (from 1), the first-key flag, the insert flag and the saved copy."""

    def __init__(self, text, maxlen, width, ins=INSERT_DEFAULT):
        data = text.encode('latin1')
        self.s = bytearray(256)
        self.s[0] = len(data)
        self.s[1:1 + len(data)] = data
        self.undo = bytes(self.s[:self.s[0] + 1])         # 0C82 ... 0C90: 26C9:0B6D(buf, copy, 0xFF) copies the length and the characters only
        self.maxlen, self.width, self.ins = maxlen, width, ins
        self.p, self.first, self.done = 1, True, False

    @property
    def text(self):
        return bytes(self.s[1:1 + self.s[0]]).decode('latin1')

    def _set(self, t):
        """26C9:0B6D(t, buf, 0xFF): the length and the characters (the bytes past the end stay)."""
        t = t[:STRING_MAX]
        self.s[0] = len(t)
        self.s[1:1 + len(t)] = t

    def _delete(self, idx, cnt):
        """26C9:0CFB: Delete(buf, idx, cnt) (nothing when the count or the index is below 1 or the index above 255)."""
        if cnt <= 0 or idx <= 0 or idx > 0xFF:
            return
        cnt = min(cnt, 0xFF)
        self._set((pas_copy(self.s, 1, idx - 1) + pas_copy(self.s, idx + cnt, 0xFF)))

    def _insert(self, ch, pos):
        """26C9:0C9C: Insert(ch, buf, pos) (a position below 1 is 1; a string of 255 is cut)."""
        pos = max(pos, 1)
        self._set(pas_copy(self.s, 1, pos - 1) + bytes([ch]) + pas_copy(self.s, pos, 0xFF))

    def _put(self, ch):
        """232A:0BBA: a character at the cursor: inserted when there is room (and the insert flag is set or the cursor is past the end), else written over the cell; the length is the maximum when the cursor stands on it."""
        s, p = self.s, self.p
        if self.maxlen > p and not (self.ins == 0 and s[0] >= p) and s[0] < self.maxlen:
            self._insert(ch, p)
        else:
            s[p] = ch
        if self.maxlen == p:
            s[0] = self.maxlen

    def redraw(self):
        """232A:0A60: the first character in capitals; the cells of the field (the text from the scroll, the shaded cells, a blank after the text under the cursor) and the cursor's cell index."""
        s = self.s
        s[1] = up(s[1])
        scroll = max(self.p - self.width + 1, 1)
        cells = [None] * self.width
        if s[0] > 0:
            for i, b in enumerate(pas_copy(s, scroll, self.width)):
                cells[i] = b
        if s[0] < self.width:
            for i in range(s[0], self.width):
                cells[i] = FILL
        if s[0] < self.p:
            cells[min(self.width - 1, s[0])] = BLANK
        assert None not in cells
        return bytes(cells), self.p - scroll

    def press(self, code):
        """232A:0CC6 ... 0E1F: one key; True when the editor ends (Escape or Return)."""
        s, p = self.s, self.p
        if 0x20 <= code <= 0x7E:
            if self.first:
                self._set(bytes([up(code)]))
            elif s[p - 1] == BLANK:
                self._put(up(code))
            else:
                self._put(code)
            if self.maxlen > self.p:
                self.p += 1
        elif code == DELETE:
            self._delete(p, 1)
        elif code == BACKSPACE:
            if p > 1:
                self.p -= 1
            self._delete(self.p, 1)
        elif code == ESC:
            self._set(self.undo[1:])
        elif code == INSERT:
            self.ins = 0 if self.ins else 1
        elif code == LEFT:
            if p > 1:
                self.p -= 1
                if s[0] == self.p and s[self.p] == BLANK:
                    s[0] -= 1
        elif code == RIGHT:
            if self.maxlen > p:
                if s[0] + 1 == p:
                    self._put(BLANK)
                self.p += 1
        elif code == HOME:
            self.p = 1
        elif code == END:
            self.p = min(s[0] + 1, self.maxlen)
        self.first = False
        if code in (ESC, RETURN):
            self.finish()
        return self.done

    def finish(self):
        """232A:0E29 ... 0E4D: the blanks at the end are dropped, the cursor goes to 1 and the field is drawn once more."""
        s = self.s
        while s[s[0]] == BLANK and s[0] > 0:
            s[0] -= 1
        self.p, self.done = 1, True
        self.redraw()


def manager_default(initial, surname):
    """0006:0020 ... 005C: the initial, a blank and the surname, cut at 12 letters."""
    return (chr(initial) + ' ' + surname)[:MANAGER_WIDTH]


def manager_entry(ed):
    """0006:0095 ... 00F4: (the initial: the byte 1 of the string, whatever it holds; the surname: the string without the initial and the blank after it, cut at 10)."""
    t = copy_of(ed)
    t._delete(1, 1 + (1 if ed.s[2] == BLANK else 0))
    return ed.s[1], t.text[:SURNAME_MAX]


# ---------------------------------------------------------------- the screens

def stored(addr):
    return [r.replace('\x10', GLYPH[0x10]) for r in T234.stored(addr)]


def field_text(cells):
    return ''.join(GLYPH.get(b, chr(b)) for b in cells)


def game_screen(ed, cursor_on):
    """232A:0C5C's drawing for the game name: the title screen (DS:6AE8), the row 25 of DS:0EC6 over it, the field in the cells 36 ... 44."""
    lines = [r.ljust(SCREEN_COLS) for r in stored(0x6AE8)]
    row = stored(0xEC6)[24].ljust(SCREEN_COLS)
    cells, at = ed.redraw()
    text = list(field_text(cells))
    if cursor_on:
        text[at] = GLYPH[CURSOR_CELL]
    c0, width = GAME_PROMPT['c0'], ed.width
    lines[24] = row[:c0 - 1] + ''.join(text) + row[c0 - 1 + width:]
    return [l.rstrip() for l in lines]


def manager_rows(ed, cursor_on):
    """The rows 21 ... 23 of the columns 1 ... 19 and the row 25 (0006:0AA0 decodes DS:226C and DS:49B2 over the browser; the editor draws the field in the cells 4 ... 15 of the row 23)."""
    box = [r.ljust(SCREEN_COLS)[:19] for r in stored(0x226C)[20:23]]
    cells, at = ed.redraw()
    text = list(field_text(cells))
    if cursor_on:
        text[at] = GLYPH[CURSOR_CELL]
    c0, width = MANAGER_PROMPT['c0'], ed.width
    box[2] = box[2][:c0 - 1] + ''.join(text) + box[2][c0 - 1 + width:]
    return [b.rstrip() for b in box], stored(0x49B2)[24].rstrip()


def prompt_of(lines):
    """'game' or 'manager' for the screens of the two prompts, else None."""
    if len(lines) != SCREEN_ROWS:
        return None
    if lines[24].startswith('Please enter name of new game'):
        return 'game'
    if 'Type in an initial followed by your surname' in lines[24]:
        return 'manager'
    return None


def screen_matches(kind, ed, lines):
    """(the screen is the editor's drawing: whether the cursor cell is drawn ('shown', 'hidden') or None)."""
    lines = [l.rstrip() for l in lines]
    if kind == 'game':
        for on, label in ((False, 'hidden'), (True, 'shown')):
            if game_screen(copy_of(ed), on) == lines:
                return label
        return None
    for on, label in ((False, 'hidden'), (True, 'shown')):
        box, bar = manager_rows(copy_of(ed), on)
        if [l[:19].rstrip() for l in lines[20:23]] == box and lines[24].rstrip() == bar:
            return label
    return None


def copy_of(ed):
    c = Editor('', ed.maxlen, ed.width, ed.ins)
    c.s, c.undo, c.p, c.first, c.done = bytearray(ed.s), ed.undo, ed.p, ed.first, ed.done
    return c


def club_of(lines):
    """The club of the browser screen the manager's prompt stands over: the title of the box from the column 21."""
    return lines[0].lstrip(' ┌─').split('─')[0].rstrip('-').rstrip()


# ---------------------------------------------------------------- the committed sessions

COMMITTED_DEFAULTS = {'Blackburn R': 'K Dalglish', 'Manchester Utd': 'A Ferguson', 'AC Milan': 'F Capello', 'Rangers': 'W Smith'}
LEAGUE_FILES = {'Blackburn R': ('ENGL-94.DAT', 'ENGL-95.DAT'), 'Manchester Utd': ('ENGL-94.DAT', 'ENGL-95.DAT'), 'AC Milan': ('ITAL-94.DAT',), 'Rangers': ('SCOT-94.DAT',)}
INITIALS_AT, NAMES_AT, STAFF = 3286, 4287, 1001      # F03 R09, R10: the league file's 1001 initials and 1001 string[10] names


def sessions():
    """[(the session's folder, [(the step's path, the step)])] of the committed new-game sessions with steps."""
    out = []
    for d in sorted((ROOT / 'runs').glob('T4[234]/session-r*')):
        steps = []
        for f in sorted(d.glob('step-*.json')):
            steps.append((f.relative_to(ROOT).as_posix(), json.loads(f.read_text(errors='replace'))))
        if steps:
            out.append((d.relative_to(ROOT).as_posix(), steps))
    return out


def new_editor(kind, lines):
    if kind == 'game':
        return Editor(GAME_DEFAULT, GAME_PROMPT['maxlen'], GAME_PROMPT['c1'] - GAME_PROMPT['c0']), None
    club = club_of(lines)
    return Editor(COMMITTED_DEFAULTS[club], MANAGER_PROMPT['maxlen'], MANAGER_PROMPT['c1'] - MANAGER_PROMPT['c0']), club


def apply_keys(ed, keys):
    done = False
    for name in keys:
        done = ed.press(code_of(name))
        if done:
            break
    return done


def game_name_on(lines):
    m = re.search(r'GAME NAME: (.*?)\s*│', lines[1])
    return m.group(1) if m else None


def manager_on(lines):
    """(the club, the manager) of the main menu's own team box (rows 3 and 5, from the column 3)."""
    team = lines[2][2:17].rstrip().rstrip('-').rstrip()
    return team, lines[4][2:17].rstrip()


def walk_session(steps):
    """The prompts of one session: [{'kind', 'club', 'text', 'screens': [(path, 'shown' | 'hidden' | None)], 'ended', 'later'}]; the keys of a step that follows a prompt screen are the editor's."""
    found, ed, kind, club, current = [], None, None, None, None
    for i, (path, st) in enumerate(steps):
        lines = st['text'].split('\n')
        k = prompt_of(lines)
        if k:
            if k == kind and ed is not None:
                apply_keys(ed, st['keys'])
            else:
                ed, club = new_editor(k, lines)
                current = {'kind': k, 'club': club, 'screens': []}
                found.append(current)
            current['screens'].append((path, screen_matches(k, ed, lines)))
            kind = k
        elif ed is not None:
            ended = apply_keys(ed, st['keys'])
            current.update(ended=ended, text=ed.text, entry=manager_entry(ed), later=[(p, s['text'].split('\n')) for p, s in steps[i:]])
            ed, kind = None, None
    return found


def downstream(prompt):
    """True when the screens after a prompt show what the editor returned (GAME NAME is the typed name in capitals; the MANAGER of the club's box is the surname), False when one shows something else, None when no later screen shows it."""
    for _, lines in prompt['later']:
        if len(lines) != SCREEN_ROWS:
            continue
        if prompt['kind'] == 'game' and game_name_on(lines) is not None:
            return game_name_on(lines) == prompt['text'].upper()
        if prompt['kind'] == 'manager' and 'GAME NAME' in lines[1] and manager_on(lines)[0] == prompt['club']:
            return manager_on(lines)[1] == prompt['entry'][1]
    return None


def invariants(sessions_):
    """(the counts, the failures) of the committed prompts: every screen is the editor's drawing, every name returned is the one the main menu shows."""
    c, bad = collections.Counter(), []
    for folder, steps in sessions_:
        for prompt in walk_session(steps):
            c['prompts ' + prompt['kind']] += 1
            for path, label in prompt['screens']:
                c['screens ' + prompt['kind']] += 1
                if label is None:
                    bad.append(path)
                else:
                    c['cursor ' + label] += 1
            if 'ended' not in prompt:
                bad.append((folder, prompt['kind'], 'not ended'))
                continue
            if not prompt['ended']:
                bad.append((folder, prompt['kind'], 'keys do not end it'))
                continue
            shown = downstream(prompt)
            c['names ' + prompt['kind']] += 1
            if shown is None:
                c['names not shown ' + prompt['kind']] += 1
            elif shown:
                c['names shown ' + prompt['kind']] += 1
            else:
                bad.append((folder, prompt['kind'], 'name'))
            if len(prompt['screens']) > 1:
                c['edited ' + prompt['kind']] += 1
            if prompt['kind'] == 'manager' and not prompt['entry'][1]:
                c['empty surname'] += 1
    return dict(sorted(c.items())), bad


# ---------------------------------------------------------------- the league files

def league_bytes(name):
    path = ROOT / '.cache/One-Nil96' / name
    return path.read_bytes() if path.exists() else None


def staff_entry(data, club):
    """(the initial, the surname) of the staff entry of the club's number (F03 R09, R10; the clubs' staff words are their numbers in the first saved games)."""
    n = data[NAMES_AT + 11 * club]
    return data[INITIALS_AT + club], data[NAMES_AT + 11 * club + 1:NAMES_AT + 11 * club + 1 + n].decode('latin1')


def league_counts():
    """(the counts, the failures) of the league files against the four committed defaults; ({}, []) without the files."""
    c, bad = collections.Counter(), []
    for club, files in LEAGUE_FILES.items():
        for name in files:
            data = league_bytes(name)
            if data is None:
                return {}, []
            league = WORLD.League(data)
            number = [k for k in range(1, 177) if league.club_name(k) == club]
            if len(number) != 1 or manager_default(*staff_entry(data, number[0])) != COMMITTED_DEFAULTS[club]:
                bad.append((club, name))
            c['defaults checked'] += 1
    for name in sorted({f for fs in LEAGUE_FILES.values() for f in fs}):
        data = league_bytes(name)
        for k in range(1, 177):
            initial, surname = staff_entry(data, k)
            c['defaults'] += 1
            c['defaults cut'] += len(chr(initial) + ' ' + surname) > MANAGER_WIDTH
            c['initials not capitals'] += not (65 <= initial <= 90)
            c['names not printable'] += not all(0x20 <= ord(ch) <= 0x7E for ch in chr(initial) + surname)
    return dict(sorted(c.items())), bad


EARLY_SAVES = ('interrupted-week-file', 'league-one-verified', 'league-four-reloaded', 'league8')    # the weeks 1 ... 8 of the first season
OFF = T216.T189.OFF
MANAGER_WORD = 0x28                             # F226: the word +0x28 of the club's 62-byte record is its manager's staff entry


def u16(data, at):
    return data[at] | data[at + 1] << 8


def saved_counts():
    """(the counts, the failures) of the saved games: the clubs whose manager's staff entry is not the club's own number; ({}, []) without the saved games."""
    states_ = T234.states()
    if not states_:
        return {}, []
    differ = {}
    for name, im, _ in states_:
        differ[name] = sum(u16(im.img, OFF['[DS:D7C2]'] + 62 * (club - 1) + MANAGER_WORD) != club for club in range(1, 177))
    bad = [name for name in EARLY_SAVES if differ.get(name) != 0]
    return {'saved games': len(differ), 'clubs not on their own number': dict(sorted(differ.items()))}, bad


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T236 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T236 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    counts, bad = invariants(sessions())
    if bad or not counts:
        raise SystemExit(f'T236 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T236 screens ok: {counts}')
    leagues, bad = league_counts()
    if bad:
        raise SystemExit(f'T236 FAILED: the league files contradict the defaults: {bad[:5]}')
    if leagues:
        print(f'T236 leagues ok: {leagues}')
    else:
        print('T236 leagues skipped: no league files under .cache')
    saved, bad = saved_counts()
    if bad:
        raise SystemExit(f'T236 FAILED: the first saved games hold managers off their clubs: {bad}')
    if saved:
        print(f'T236 saved games ok: {saved}')
    else:
        print('T236 saved games skipped: none under .cache')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T236 FAILED: differs from the record')
    if RECORD.exists() and leagues and json.loads(RECORD.read_text())['leagues'] != leagues:
        raise SystemExit('T236 FAILED: the league files differ from the record')
    if RECORD.exists() and saved and json.loads(RECORD.read_text())['saved'] != saved:
        raise SystemExit('T236 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not leagues or not saved:
            raise SystemExit('--record needs the league files and the saved games under .cache')
        RECORD.write_text(json.dumps({'task': 'T236', 'counts': counts, 'leagues': leagues, 'saved': saved}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
