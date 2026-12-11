#!/usr/bin/env python3
"""T223: the TRANSFER NEWS screen (06E8:346F, 3576, 3A1D): the stored screen, the lines of the week's computer transfers (the player, the seller, the buyer), against the committed screens (F220).

    python3 runs/T223/check.py --check       the listing, the tables (committed); the committed TRANSFER NEWS screens: each is exactly the screen the routines draw from the lines it shows, and the lines obey the rules of the page
    python3 runs/T223/check.py --record      write news-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F220 cites are present; the stored screen DS:2706 (the frame, with the empty lines), the prompt row DS:4EDA and the dashed field DS:0F10 are the bytes F220 reads.
2. The screens (committed step records, 80 x 25 text): each distinct screen whose first row reads `TRANSFER NEWS` is parsed into its lines (the player's initial and surname, the seller, the buyer) and the prompt row.
3. The rule: the screen is the decoded stored screen DS:2706 with the prompt row DS:4EDA, and for the n-th computer transfer of the week (n = 1 ... 12) the row 2 + n shows the player's initial (26C9:0C6F) at the column 12, his surname (1B55:44DC: cut at 10 letters) at the column 14,
   the seller's club over the dashed field of 15 cells at the column 33 and the buyer's at the column 54 (1B55:0EE3); the transfers after the twelfth are not shown, and the page is shown only when a transfer was made.
Records hold counts and decoded numbers (rule 13, 14); the players' and the clubs' names are on the screens, not in the record.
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


T222 = _load(222)
T221 = T222.T221
T220 = T221.T220
T219 = T221.T219
T216 = T221.T216
T215 = T221.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'news-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x2706, 289): '14465d0e8fb402681d16955338f0d5f596e6f994f818534ad488c8ac2fffac25',      # the stored screen of the transfer news
    (0x4EDA, 25): '37d72f4c6ab4174b8983f8d41a7d2ec124c3f64f3469ac1d80051ec4a9d0acf1',       # the prompt row `press any key`
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',        # the dashed field of 15 cells
}
CITED = [   # (file, address, the listing's text)
    ('seg_06E8_05.asm', '346F', 'enter 0x102, 0'),
    ('seg_06E8_05.asm', '3473', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3476', 'inc word ptr ss:[di - 0xe]'),
    ('seg_06E8_05.asm', '347A', 'cmp word ptr ss:[di - 0xe], 1'),
    ('seg_06E8_05.asm', '347F', 'jne 0x34d0'),
    ('seg_06E8_05.asm', '3481', 'mov di, 0x2706'),
    ('seg_06E8_05.asm', '3484', 'push ds'),
    ('seg_06E8_05.asm', '3485', 'push di'),
    ('seg_06E8_05.asm', '3486', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '3489', 'push ds'),
    ('seg_06E8_05.asm', '348A', 'push di'),
    ('seg_06E8_05.asm', '348B', 'call far 232A:052F'),
    ('seg_06E8_05.asm', '3490', 'mov di, 0x4eda'),
    ('seg_06E8_05.asm', '3493', 'push ds'),
    ('seg_06E8_05.asm', '3494', 'push di'),
    ('seg_06E8_05.asm', '3495', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '3498', 'push ds'),
    ('seg_06E8_05.asm', '3499', 'push di'),
    ('seg_06E8_05.asm', '349A', 'call far 232A:052F'),
    ('seg_06E8_05.asm', '349F', 'mov word ptr [bp - 2], 3'),
    ('seg_06E8_05.asm', '34A4', 'jmp 0x34a9'),
    ('seg_06E8_05.asm', '34A6', 'inc word ptr [bp - 2]'),
    ('seg_06E8_05.asm', '34A9', 'push 0'),
    ('seg_06E8_05.asm', '34AB', 'push word ptr [bp - 2]'),
    ('seg_06E8_05.asm', '34AE', 'push 0x21'),
    ('seg_06E8_05.asm', '34B0', 'call far 1B55:0EE3'),
    ('seg_06E8_05.asm', '34B5', 'push 0'),
    ('seg_06E8_05.asm', '34B7', 'push word ptr [bp - 2]'),
    ('seg_06E8_05.asm', '34BA', 'push 0x36'),
    ('seg_06E8_05.asm', '34BC', 'call far 1B55:0EE3'),
    ('seg_06E8_05.asm', '34C1', 'cmp word ptr [bp - 2], 0xe'),
    ('seg_06E8_05.asm', '34C5', 'jne 0x34a6'),
    ('seg_06E8_05.asm', '34C7', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '34CA', 'mov word ptr ss:[di - 2], 2'),
    ('seg_06E8_05.asm', '34D0', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '34D3', 'cmp word ptr ss:[di - 2], 0xe'),
    ('seg_06E8_05.asm', '34D8', 'jb 0x34dd'),
    ('seg_06E8_05.asm', '34DA', 'jmp 0x3572'),
    ('seg_06E8_05.asm', '34DD', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '34E0', 'inc word ptr ss:[di - 2]'),
    ('seg_06E8_05.asm', '34E4', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '34E7', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '34EA', 'shl ax, 3'),
    ('seg_06E8_05.asm', '34ED', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_05.asm', '34F1', 'add di, ax'),
    ('seg_06E8_05.asm', '34F3', 'mov al, byte ptr es:[di + 7]'),
    ('seg_06E8_05.asm', '34F7', 'xor ah, ah'),
    ('seg_06E8_05.asm', '34F9', 'push ax'),
    ('seg_06E8_05.asm', '34FA', 'call far 1B55:724A'),
    ('seg_06E8_05.asm', '34FF', 'push ax'),
    ('seg_06E8_05.asm', '3500', 'lea di, [bp - 0x102]'),
    ('seg_06E8_05.asm', '3504', 'push ss'),
    ('seg_06E8_05.asm', '3505', 'push di'),
    ('seg_06E8_05.asm', '3506', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3509', 'les di, ptr [0xd7aa]'),
    ('seg_06E8_05.asm', '350D', 'add di, ax'),
    ('seg_06E8_05.asm', '350F', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '3512', 'push ax'),
    ('seg_06E8_05.asm', '3513', 'call far 26C9:0C6F'),
    ('seg_06E8_05.asm', '3518', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '351B', 'mov al, byte ptr ss:[di - 2]'),
    ('seg_06E8_05.asm', '351F', 'push ax'),
    ('seg_06E8_05.asm', '3520', 'push 0xc'),
    ('seg_06E8_05.asm', '3522', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '3525', 'push ds'),
    ('seg_06E8_05.asm', '3526', 'push di'),
    ('seg_06E8_05.asm', '3527', 'call far 232A:041B'),
    ('seg_06E8_05.asm', '352C', 'lea di, [bp - 0x102]'),
    ('seg_06E8_05.asm', '3530', 'push ss'),
    ('seg_06E8_05.asm', '3531', 'push di'),
    ('seg_06E8_05.asm', '3532', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3535', 'call far 1B55:44DC'),
    ('seg_06E8_05.asm', '353A', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '353D', 'mov al, byte ptr ss:[di - 2]'),
    ('seg_06E8_05.asm', '3541', 'push ax'),
    ('seg_06E8_05.asm', '3542', 'push 0xe'),
    ('seg_06E8_05.asm', '3544', 'mov di, 0xdd5c'),
    ('seg_06E8_05.asm', '3547', 'push ds'),
    ('seg_06E8_05.asm', '3548', 'push di'),
    ('seg_06E8_05.asm', '3549', 'call far 232A:039D'),
    ('seg_06E8_05.asm', '354E', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3551', 'push word ptr ss:[di - 8]'),
    ('seg_06E8_05.asm', '3555', 'push word ptr ss:[di - 2]'),
    ('seg_06E8_05.asm', '3559', 'push 0x21'),
    ('seg_06E8_05.asm', '355B', 'call far 1B55:0EE3'),
    ('seg_06E8_05.asm', '3560', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '3563', 'push word ptr ss:[di - 6]'),
    ('seg_06E8_05.asm', '3567', 'push word ptr ss:[di - 2]'),
    ('seg_06E8_05.asm', '356B', 'push 0x36'),
    ('seg_06E8_05.asm', '356D', 'call far 1B55:0EE3'),
    ('seg_06E8_05.asm', '3572', 'leave'),
    ('seg_06E8_05.asm', '3573', 'ret 4'),
    ('seg_06E8_05.asm', '3576', 'push bp'),
    ('seg_06E8_05.asm', '3577', 'mov bp, sp'),
    ('seg_06E8_05.asm', '3579', 'mov ax, word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '357C', 'shl ax, 3'),
    ('seg_06E8_05.asm', '357F', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_05.asm', '3583', 'add di, ax'),
    ('seg_06E8_05.asm', '3585', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_05.asm', '3588', 'xor ah, ah'),
    ('seg_06E8_05.asm', '358A', 'mov di, word ptr [bp + 4]'),
    ('seg_06E8_05.asm', '358D', 'mov word ptr ss:[di - 8], ax'),
    ('seg_06E8_05.asm', '3591', 'push word ptr [bp + 6]'),
    ('seg_06E8_05.asm', '3594', 'push di'),
    ('seg_06E8_05.asm', '3595', 'call 0x346f'),
    ('seg_06E8_06.asm', '3AF6', 'call far 1B55:6447'),
    ('seg_06E8_06.asm', '3AFB', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3AFE', 'shl di, 1'),
    ('seg_06E8_06.asm', '3B00', 'push word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3B04', 'push bp'),
    ('seg_06E8_06.asm', '3B05', 'call 0x3576'),
    ('seg_06E8_06.asm', '3B3D', 'cmp word ptr [bp - 0xe], 0'),
    ('seg_06E8_06.asm', '3B41', 'jne 0x3b45'),
    ('seg_06E8_06.asm', '3B43', 'jmp 0x3b5e'),
    ('seg_06E8_06.asm', '3B45', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_06.asm', '3B49', 'push es'),
    ('seg_06E8_06.asm', '3B4A', 'push di'),
    ('seg_06E8_06.asm', '3B4B', 'les di, ptr [0xdd58]'),
    ('seg_06E8_06.asm', '3B4F', 'push es'),
    ('seg_06E8_06.asm', '3B50', 'push di'),
    ('seg_06E8_06.asm', '3B51', 'push 0xfa0'),
    ('seg_06E8_06.asm', '3B54', 'call far 26C9:0A12'),
    ('seg_06E8_06.asm', '3B59', 'call far 232A:099B'),
    ('seg_06E8_06.asm', '3B5E', 'leave'),
    ('seg_06E8_06.asm', '3B5F', 'retf'),
    ('seg_1B55_07.asm', '44DC', 'enter 0x10, 0'),
    ('seg_1B55_07.asm', '44E0', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '44E3', 'shl ax, 1'),
    ('seg_1B55_07.asm', '44E5', 'les di, ptr [0xd7a6]'),
    ('seg_1B55_07.asm', '44E9', 'add di, ax'),
    ('seg_1B55_07.asm', '44EB', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_07.asm', '44EE', 'mov word ptr [bp - 0xe], ax'),
    ('seg_1B55_07.asm', '44F1', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '44F4', 'inc ax'),
    ('seg_1B55_07.asm', '44F5', 'shl ax, 1'),
    ('seg_1B55_07.asm', '44F7', 'les di, ptr [0xd7a6]'),
    ('seg_1B55_07.asm', '44FB', 'add di, ax'),
    ('seg_1B55_07.asm', '44FD', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_07.asm', '4500', 'mov word ptr [bp - 0x10], ax'),
    ('seg_1B55_07.asm', '4503', 'mov ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4506', 'les di, ptr [0xd7a2]'),
    ('seg_1B55_07.asm', '450A', 'add di, ax'),
    ('seg_1B55_07.asm', '450C', 'push es'),
    ('seg_1B55_07.asm', '450D', 'push di'),
    ('seg_1B55_07.asm', '450E', 'lea di, [bp - 0xb]'),
    ('seg_1B55_07.asm', '4511', 'push ss'),
    ('seg_1B55_07.asm', '4512', 'push di'),
    ('seg_1B55_07.asm', '4513', 'mov ax, word ptr [bp - 0x10]'),
    ('seg_1B55_07.asm', '4516', 'sub ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4519', 'push ax'),
    ('seg_1B55_07.asm', '451A', 'call far 24BC:01C2'),
    ('seg_1B55_07.asm', '451F', 'mov ax, word ptr [bp - 0x10]'),
    ('seg_1B55_07.asm', '4522', 'sub ax, word ptr [bp - 0xe]'),
    ('seg_1B55_07.asm', '4525', 'mov byte ptr [bp - 0xc], al'),
    ('seg_1B55_07.asm', '4528', 'lea di, [bp - 0xc]'),
    ('seg_1B55_07.asm', '452B', 'push ss'),
    ('seg_1B55_07.asm', '452C', 'push di'),
    ('seg_1B55_07.asm', '452D', 'les di, ptr [bp + 8]'),
    ('seg_1B55_07.asm', '4530', 'push es'),
    ('seg_1B55_07.asm', '4531', 'push di'),
    ('seg_1B55_07.asm', '4532', 'push 0xa'),
    ('seg_1B55_07.asm', '4534', 'call far 26C9:0B6D'),
    ('seg_1B55_07.asm', '4539', 'leave'),
    ('seg_1B55_07.asm', '453A', 'retf 2'),
    ('seg_26C9_02.asm', '0C6F', 'cld'),
    ('seg_26C9_02.asm', '0C70', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0C72', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0C76', 'mov al, 1'),
    ('seg_26C9_02.asm', '0C78', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C79', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0C7D', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C7E', 'retf 2'),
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


# ---------------------------------------------------------------- the model: the stored screen and the lines

ROWS, COLS = 25, 80
FIRST_ROW, LINES = 3, 12              # 349F-34C5, 34D3: the rows 3 ... 14, the row counter stops at 0xE
INITIAL_COL, NAME_COL = 12, 14        # 3513-3527 (push 0xc), 3542-3549 (push 0xe)
SELLER_COL, BUYER_COL = 33, 54        # 3559 (push 0x21), 356B (push 0x36)
SURNAME = 10                          # 44DC: 26C9:0B6D with the length 10
WIDTH = 15                            # the dashed field DS:0F10
PROMPT = 0x4EDA
PAGE_ROWS = 15                        # the frame: the title, the header, the 12 lines and the bottom rule; the rows below it belong to whatever is drawn after the page
template = T221.template


class Canvas(T221.Canvas):
    pass


def draw(lines):
    """06E8:346F: the screen the routine draws, as 25 lines: `lines` the transfers in the order they were made, each (the initial, the surname, the seller, the buyer)."""
    cv = Canvas(template(0x2706))
    cv.left(25, 1, template(PROMPT)[24])
    for row in range(FIRST_ROW, FIRST_ROW + LINES):         # 349F-34C5: the first transfer clears the rows with the dashed fields (1B55:0EE3 of the club 0)
        for col in (SELLER_COL, BUYER_COL):
            cv.left(row, col, T215.pstr(0xF10))
    for k, (initial, surname, seller, buyer) in enumerate(lines[:LINES]):
        row = FIRST_ROW + k
        cv.left(row, INITIAL_COL, initial)
        cv.left(row, NAME_COL, surname[:SURNAME])
        for col, club in ((SELLER_COL, seller), (BUYER_COL, buyer)):
            cv.left(row, col, T215.pstr(0xF10))
            cv.left(row, col, club)
    return cv.lines()


# ---------------------------------------------------------------- the screens

def corpus_screens():
    """The distinct committed screens of the transfer news: (the text, a record file), by text."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'TRANSFER' not in raw or 'NEWS' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) == ROWS and re.fullmatch(r'\s*┌─TRANSFER─NEWS─*┐\s*', lines[0]):
            seen.setdefault(d['text'], f.relative_to(ROOT).as_posix())
    return sorted(seen.items())


def read(text):
    """The screen read into its lines: [(the initial, the surname, the seller, the buyer)]; the lines are the rows from the row 3 that are not empty, up to the first empty one."""
    rows = [l.ljust(COLS) for l in text.split('\n')]
    blank = draw([])
    lines = []
    for k in range(LINES):
        row = rows[FIRST_ROW - 1 + k]
        if row.rstrip() == blank[FIRST_ROW - 1 + k]:
            break
        lines.append((row[INITIAL_COL - 1], row[NAME_COL - 1:NAME_COL + 11].rstrip('.'),
                      row[SELLER_COL - 1:SELLER_COL + WIDTH - 1].rstrip('-'), row[BUYER_COL - 1:BUYER_COL + WIDTH - 1].rstrip('-')))
    return lines


def differences(text):
    """The rows where the screen is not what the routine draws from the lines it shows: [(the row, what is drawn, what the screen has)]."""
    drawn = draw(read(text))
    return [(r, a, b) for r, (a, b) in enumerate(zip(drawn, [l.rstrip() for l in text.split('\n')]), 1) if a != b]


def explain(text):
    """What disagrees between the page (the rows 1 ... 15) and what the routine draws from the lines it shows (empty when nothing)."""
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text) if r <= PAGE_ROWS]


def overlay(text):
    """The rows below the page that another dialog has drawn over it (the first and the last), or None when there is none."""
    rows = [r for r, _, _ in differences(text) if r > PAGE_ROWS]
    return (rows[0], rows[-1]) if rows else None


def line_errors(lines):
    """The rules of the lines of a page: [what]."""
    errs = []
    if not 1 <= len(lines) <= LINES:
        errs.append('the number of lines')
    for initial, surname, seller, buyer in lines:
        if not initial.isalpha():
            errs.append('the initial is not a letter')
        if not surname or len(surname) > SURNAME:
            errs.append('the surname is empty or longer than 10')
        if not seller or not buyer:
            errs.append('a line without a club')
        if seller == buyer:
            errs.append('a player moves to his own club')
    if len({(i, s) for i, s, _, _ in lines}) != len(lines):
        errs.append('a name twice on a page')
    return errs


def invariants(screens):
    bad, counts = [], collections.Counter()
    for text, f in screens:
        errs = explain(text) + line_errors(read(text))
        if errs:
            bad.append((f, errs[0]))
    if bad:
        return {}, bad
    for text, f in screens:
        lines = read(text)
        counts[f'screens of {len(lines)} lines'] += 1
        counts['lines'] += len(lines)
        counts['longest surname'] = max(counts['longest surname'], max(len(s) for _, s, _, _ in lines))
        counts['clubs filling the field'] += sum(len(c) == WIDTH for _, _, a, b in lines for c in (a, b))
        cover = overlay(text)
        counts['pages shown alone' if cover is None else f'pages under a dialog on the rows {cover[0]} ... {cover[1]}'] += 1
    counts['screens'] = len(screens)
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T223 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T223 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T223 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T223 screens ok: {len(screens)} distinct committed screens, the page of every one drawn exactly by the routine; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T223 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T223', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
