#!/usr/bin/env python3
"""T224: the MANAGER OF THE MONTH screen and award (1B55:7164, 7090, 4A8F; 01EF:4EC5): the weeks of the award, the winner of each league, his reward and the screen, against the committed screens (F221).

    python3 runs/T224/check.py --check       the listing, the tables (committed); the committed MANAGER OF THE MONTH screens: each is exactly the box the routine draws from the winners it shows (over a blank screen or over the TRANSFER NEWS page of the same week); the winners obey the rules of the award
    python3 runs/T224/check.py --record      write award-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F221 cites are present; the stored screen DS:716A (the box and its dashed field), the prompt row DS:4EDA, the league colours DS:A23C and the set of the weeks of the award (`cs:4CE8`, 32 bytes) are the bytes F221 reads.
2. The screens (committed step records, 80 x 25 text): each distinct screen with the box `MANAGER OF THE MONTH` is parsed into the five lines (the league, the manager, his club) and what lies above it (nothing, or the TRANSFER NEWS page).
3. The rule: at the end of a week in the set {9, 18, 25, 31, 37, 43, 48, 53, 57} (01EF:4EC5) each league's winner is the club of its 16 slots with the highest byte +0x35 of the club record (the first of equals; none above 0 leaves last month's), his first two staff entries are raised by 4 (4A8F, clamped 1 ... 0xB0), the byte +0x35 of the clubs 1 ... 0xB0 is cleared,
   and the box is drawn: rows 17 ... 24 of the stored screen DS:716A, the league's name at (19 + k, 15), the manager's name (11 byte entry of `[DS:DCCC]`) at (19 + k, 32) over the dashed field, the winner club (1B55:0EE3) at (19 + k, 51), and the prompt row DS:4EDA.
Records hold counts and decoded numbers (rule 13, 14); the managers' and the clubs' names are on the screens, not in the record.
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


T223 = _load(223)
T222 = T223.T222
T221 = T223.T221
T220 = T223.T220
T219 = T223.T219
T216 = T223.T216
T215 = T223.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'award-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x716A, 153): 'a452772e7b6ff50039812a6713c49a2cd286cdece17d52de99ef652ff6bfb14d',      # the stored screen of the award
    (0x4EDA, 25): '37d72f4c6ab4174b8983f8d41a7d2ec124c3f64f3469ac1d80051ec4a9d0acf1',       # the prompt row `press any key`
    (0xA23C, 5): '47b347a2f6455987455bf434945f48b056bf9f64ae56fbe7e105f2d7bfbbc1d3',        # the colours of the five leagues' names
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',        # the dashed field of 15 cells
}
BYTES = [   # (file, address, the db bytes): the set of the weeks of the award, 32 bytes in two lines
    ('seg_01EF_07.asm', '4CE8', '00 02 04 82 20 08 21 02 00 00 00 00 00 00 00 00'),
    ('seg_01EF_07.asm', '4CF8', '00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00'),
]
CITED = [   # (file, address, the listing's text)
    ('seg_1B55_11.asm', '7090', 'enter 6, 0'),
    ('seg_1B55_11.asm', '7094', 'mov di, 0x716a'),
    ('seg_1B55_11.asm', '7097', 'push ds'),
    ('seg_1B55_11.asm', '7098', 'push di'),
    ('seg_1B55_11.asm', '7099', 'mov di, 0xdd5c'),
    ('seg_1B55_11.asm', '709C', 'push ds'),
    ('seg_1B55_11.asm', '709D', 'push di'),
    ('seg_1B55_11.asm', '709E', 'call far 232A:052F'),
    ('seg_1B55_11.asm', '70A3', 'mov di, 0x4eda'),
    ('seg_1B55_11.asm', '70A6', 'push ds'),
    ('seg_1B55_11.asm', '70A7', 'push di'),
    ('seg_1B55_11.asm', '70A8', 'mov di, 0xdd5c'),
    ('seg_1B55_11.asm', '70AB', 'push ds'),
    ('seg_1B55_11.asm', '70AC', 'push di'),
    ('seg_1B55_11.asm', '70AD', 'call far 232A:052F'),
    ('seg_1B55_11.asm', '70B2', 'mov byte ptr [bp - 1], 0'),
    ('seg_1B55_11.asm', '70B6', 'jmp 0x70bb'),
    ('seg_1B55_11.asm', '70B8', 'inc byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '70BB', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_11.asm', '70BF', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_11.asm', '70C2', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_11.asm', '70C5', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '70C8', 'cwde'),
    ('seg_1B55_11.asm', '70C9', 'mov di, ax'),
    ('seg_1B55_11.asm', '70CB', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_1B55_11.asm', '70CF', 'push ax'),
    ('seg_1B55_11.asm', '70D0', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '70D3', 'cwde'),
    ('seg_1B55_11.asm', '70D4', 'mov di, ax'),
    ('seg_1B55_11.asm', '70D6', 'shl di, 4'),
    ('seg_1B55_11.asm', '70D9', 'add di, 0xdce6'),
    ('seg_1B55_11.asm', '70DD', 'push ds'),
    ('seg_1B55_11.asm', '70DE', 'push di'),
    ('seg_1B55_11.asm', '70DF', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '70E2', 'xor ah, ah'),
    ('seg_1B55_11.asm', '70E4', 'add ax, 0x13'),
    ('seg_1B55_11.asm', '70E7', 'push ax'),
    ('seg_1B55_11.asm', '70E8', 'push 0xf'),
    ('seg_1B55_11.asm', '70EA', 'mov di, 0xdd5c'),
    ('seg_1B55_11.asm', '70ED', 'push ds'),
    ('seg_1B55_11.asm', '70EE', 'push di'),
    ('seg_1B55_11.asm', '70EF', 'call far 232A:041B'),
    ('seg_1B55_11.asm', '70F4', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '70F7', 'cwde'),
    ('seg_1B55_11.asm', '70F8', 'les di, ptr [bp - 6]'),
    ('seg_1B55_11.asm', '70FB', 'add di, ax'),
    ('seg_1B55_11.asm', '70FD', 'mov al, byte ptr es:[di + 0x21]'),
    ('seg_1B55_11.asm', '7101', 'xor ah, ah'),
    ('seg_1B55_11.asm', '7103', 'push ax'),
    ('seg_1B55_11.asm', '7104', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '7107', 'xor ah, ah'),
    ('seg_1B55_11.asm', '7109', 'add ax, 0x13'),
    ('seg_1B55_11.asm', '710C', 'push ax'),
    ('seg_1B55_11.asm', '710D', 'push 0x33'),
    ('seg_1B55_11.asm', '710F', 'push cs'),
    ('seg_1B55_11.asm', '7110', 'call 0xee3'),
    ('seg_1B55_11.asm', '7113', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '7116', 'cwde'),
    ('seg_1B55_11.asm', '7117', 'shl ax, 1'),
    ('seg_1B55_11.asm', '7119', 'les di, ptr [bp - 6]'),
    ('seg_1B55_11.asm', '711C', 'add di, ax'),
    ('seg_1B55_11.asm', '711E', 'imul ax, word ptr es:[di + 0x26], 0xb'),
    ('seg_1B55_11.asm', '7123', 'les di, ptr [0xdccc]'),
    ('seg_1B55_11.asm', '7127', 'add di, ax'),
    ('seg_1B55_11.asm', '7129', 'push es'),
    ('seg_1B55_11.asm', '712A', 'push di'),
    ('seg_1B55_11.asm', '712B', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_11.asm', '712E', 'xor ah, ah'),
    ('seg_1B55_11.asm', '7130', 'add ax, 0x13'),
    ('seg_1B55_11.asm', '7133', 'push ax'),
    ('seg_1B55_11.asm', '7134', 'push 0x20'),
    ('seg_1B55_11.asm', '7136', 'mov di, 0xdd5c'),
    ('seg_1B55_11.asm', '7139', 'push ds'),
    ('seg_1B55_11.asm', '713A', 'push di'),
    ('seg_1B55_11.asm', '713B', 'call far 232A:039D'),
    ('seg_1B55_11.asm', '7140', 'cmp byte ptr [bp - 1], 4'),
    ('seg_1B55_11.asm', '7144', 'je 0x7149'),
    ('seg_1B55_11.asm', '7146', 'jmp 0x70b8'),
    ('seg_1B55_11.asm', '7149', 'les di, ptr [0xdd5c]'),
    ('seg_1B55_11.asm', '714D', 'push es'),
    ('seg_1B55_11.asm', '714E', 'push di'),
    ('seg_1B55_11.asm', '714F', 'les di, ptr [0xdd58]'),
    ('seg_1B55_11.asm', '7153', 'push es'),
    ('seg_1B55_11.asm', '7154', 'push di'),
    ('seg_1B55_11.asm', '7155', 'push 0xfa0'),
    ('seg_1B55_11.asm', '7158', 'call far 26C9:0A12'),
    ('seg_1B55_11.asm', '715D', 'call far 232A:099B'),
    ('seg_1B55_11.asm', '7162', 'leave'),
    ('seg_1B55_11.asm', '7163', 'ret'),
    ('seg_1B55_11.asm', '7164', 'enter 0xe, 0'),
    ('seg_1B55_11.asm', '7168', 'mov word ptr [bp - 6], 1'),
    ('seg_1B55_11.asm', '716D', 'mov byte ptr [bp - 7], 0'),
    ('seg_1B55_11.asm', '7171', 'jmp 0x7176'),
    ('seg_1B55_11.asm', '7173', 'inc byte ptr [bp - 7]'),
    ('seg_1B55_11.asm', '7176', 'xor ax, ax'),
    ('seg_1B55_11.asm', '7178', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_11.asm', '717B', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_11.asm', '717E', 'add ax, 0xf'),
    ('seg_1B55_11.asm', '7181', 'mov word ptr [bp - 0xa], ax'),
    ('seg_1B55_11.asm', '7184', 'mov ax, word ptr [bp - 6]'),
    ('seg_1B55_11.asm', '7187', 'cmp ax, word ptr [bp - 0xa]'),
    ('seg_1B55_11.asm', '718A', 'ja 0x7201'),
    ('seg_1B55_11.asm', '718C', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_11.asm', '718F', 'jmp 0x7194'),
    ('seg_1B55_11.asm', '7191', 'inc word ptr [bp - 4]'),
    ('seg_1B55_11.asm', '7194', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_11.asm', '7197', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_1B55_11.asm', '719B', 'xor ah, ah'),
    ('seg_1B55_11.asm', '719D', 'imul ax, ax, 0x3e'),
    ('seg_1B55_11.asm', '71A0', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_11.asm', '71A4', 'add di, ax'),
    ('seg_1B55_11.asm', '71A6', 'add di, 0xffc2'),
    ('seg_1B55_11.asm', '71AA', 'mov al, byte ptr es:[di + 0x35]'),
    ('seg_1B55_11.asm', '71AE', 'xor ah, ah'),
    ('seg_1B55_11.asm', '71B0', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1B55_11.asm', '71B3', 'jbe 0x71f9'),
    ('seg_1B55_11.asm', '71B5', 'mov al, byte ptr es:[di + 0x35]'),
    ('seg_1B55_11.asm', '71B9', 'xor ah, ah'),
    ('seg_1B55_11.asm', '71BB', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_11.asm', '71BE', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_11.asm', '71C1', 'mov dl, byte ptr [di - 0x282b]'),
    ('seg_1B55_11.asm', '71C5', 'mov al, byte ptr [bp - 7]'),
    ('seg_1B55_11.asm', '71C8', 'cwde'),
    ('seg_1B55_11.asm', '71C9', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_11.asm', '71CD', 'add di, ax'),
    ('seg_1B55_11.asm', '71CF', 'mov byte ptr es:[di + 0x21], dl'),
    ('seg_1B55_11.asm', '71D3', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_11.asm', '71D6', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_1B55_11.asm', '71DA', 'xor ah, ah'),
    ('seg_1B55_11.asm', '71DC', 'imul ax, ax, 0x3e'),
    ('seg_1B55_11.asm', '71DF', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_11.asm', '71E3', 'add di, ax'),
    ('seg_1B55_11.asm', '71E5', 'mov dx, word ptr es:[di - 0x16]'),
    ('seg_1B55_11.asm', '71E9', 'mov al, byte ptr [bp - 7]'),
    ('seg_1B55_11.asm', '71EC', 'cwde'),
    ('seg_1B55_11.asm', '71ED', 'shl ax, 1'),
    ('seg_1B55_11.asm', '71EF', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_11.asm', '71F3', 'add di, ax'),
    ('seg_1B55_11.asm', '71F5', 'mov word ptr es:[di + 0x26], dx'),
    ('seg_1B55_11.asm', '71F9', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_11.asm', '71FC', 'cmp ax, word ptr [bp - 0xa]'),
    ('seg_1B55_11.asm', '71FF', 'jne 0x7191'),
    ('seg_1B55_11.asm', '7201', 'add word ptr [bp - 6], 0x10'),
    ('seg_1B55_11.asm', '7205', 'mov al, byte ptr [bp - 7]'),
    ('seg_1B55_11.asm', '7208', 'cwde'),
    ('seg_1B55_11.asm', '7209', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_11.asm', '720D', 'add di, ax'),
    ('seg_1B55_11.asm', '720F', 'mov al, byte ptr es:[di + 0x21]'),
    ('seg_1B55_11.asm', '7213', 'xor ah, ah'),
    ('seg_1B55_11.asm', '7215', 'push ax'),
    ('seg_1B55_11.asm', '7216', 'push 4'),
    ('seg_1B55_11.asm', '7218', 'push cs'),
    ('seg_1B55_11.asm', '7219', 'call 0x4a8f'),
    ('seg_1B55_11.asm', '721C', 'cmp byte ptr [bp - 7], 4'),
    ('seg_1B55_11.asm', '7220', 'je 0x7225'),
    ('seg_1B55_11.asm', '7222', 'jmp 0x7173'),
    ('seg_1B55_11.asm', '7225', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_11.asm', '722A', 'jmp 0x722f'),
    ('seg_1B55_11.asm', '722C', 'inc word ptr [bp - 4]'),
    ('seg_1B55_11.asm', '722F', 'imul ax, word ptr [bp - 4], 0x3e'),
    ('seg_1B55_11.asm', '7233', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_11.asm', '7237', 'add di, ax'),
    ('seg_1B55_11.asm', '7239', 'mov byte ptr es:[di - 9], 0'),
    ('seg_1B55_11.asm', '723E', 'cmp word ptr [bp - 4], 0xb0'),
    ('seg_1B55_11.asm', '7243', 'jne 0x722c'),
    ('seg_1B55_11.asm', '7245', 'call 0x7090'),
    ('seg_1B55_11.asm', '7248', 'leave'),
    ('seg_1B55_11.asm', '7249', 'retf'),
    ('seg_1B55_07.asm', '4A8F', 'enter 0xc, 0'),
    ('seg_1B55_07.asm', '4A93', 'imul ax, word ptr [bp + 8], 0x3e'),
    ('seg_1B55_07.asm', '4A97', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '4A9B', 'add di, ax'),
    ('seg_1B55_07.asm', '4A9D', 'add di, 0xffc2'),
    ('seg_1B55_07.asm', '4AA1', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_07.asm', '4AA4', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_07.asm', '4AA7', 'mov byte ptr [bp - 3], 0'),
    ('seg_1B55_07.asm', '4AAB', 'jmp 0x4ab0'),
    ('seg_1B55_07.asm', '4AAD', 'inc byte ptr [bp - 3]'),
    ('seg_1B55_07.asm', '4AB0', 'mov al, byte ptr [bp - 3]'),
    ('seg_1B55_07.asm', '4AB3', 'cwde'),
    ('seg_1B55_07.asm', '4AB4', 'shl ax, 1'),
    ('seg_1B55_07.asm', '4AB6', 'les di, ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4AB9', 'add di, ax'),
    ('seg_1B55_07.asm', '4ABB', 'cmp word ptr es:[di + 0x28], 0'),
    ('seg_1B55_07.asm', '4AC0', 'je 0x4b12'),
    ('seg_1B55_07.asm', '4AC2', 'mov al, byte ptr [bp - 3]'),
    ('seg_1B55_07.asm', '4AC5', 'cwde'),
    ('seg_1B55_07.asm', '4AC6', 'shl ax, 1'),
    ('seg_1B55_07.asm', '4AC8', 'les di, ptr [bp - 8]'),
    ('seg_1B55_07.asm', '4ACB', 'add di, ax'),
    ('seg_1B55_07.asm', '4ACD', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_1B55_07.asm', '4AD1', 'shl ax, 2'),
    ('seg_1B55_07.asm', '4AD4', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_07.asm', '4AD8', 'add di, ax'),
    ('seg_1B55_07.asm', '4ADA', 'mov word ptr [bp - 0xc], di'),
    ('seg_1B55_07.asm', '4ADD', 'mov word ptr [bp - 0xa], es'),
    ('seg_1B55_07.asm', '4AE0', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_07.asm', '4AE4', 'xor ah, ah'),
    ('seg_1B55_07.asm', '4AE6', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_07.asm', '4AE9', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4AEC', 'add word ptr [bp - 2], ax'),
    ('seg_1B55_07.asm', '4AEF', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_07.asm', '4AF3', 'jge 0x4afc'),
    ('seg_1B55_07.asm', '4AF5', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_07.asm', '4AFA', 'jmp 0x4b08'),
    ('seg_1B55_07.asm', '4AFC', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_1B55_07.asm', '4B01', 'jle 0x4b08'),
    ('seg_1B55_07.asm', '4B03', 'mov word ptr [bp - 2], 0xb0'),
    ('seg_1B55_07.asm', '4B08', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_07.asm', '4B0B', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_07.asm', '4B0E', 'mov byte ptr es:[di + 2], al'),
    ('seg_1B55_07.asm', '4B12', 'cmp byte ptr [bp - 3], 1'),
    ('seg_1B55_07.asm', '4B16', 'jne 0x4aad'),
    ('seg_1B55_07.asm', '4B18', 'leave'),
    ('seg_1B55_07.asm', '4B19', 'retf 4'),
    ('seg_01EF_07.asm', '4EC5', 'call 0x3a66'),
    ('seg_01EF_07.asm', '4EC8', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '4ECB', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_07.asm', '4ECE', 'mov ah, 1'),
    ('seg_01EF_07.asm', '4ED0', 'mov dx, 0x20'),
    ('seg_01EF_07.asm', '4ED3', 'call far 26C9:0E1F'),
    ('seg_01EF_07.asm', '4ED8', 'mov di, dx'),
    ('seg_01EF_07.asm', '4EDA', 'test byte ptr cs:[di + 0x4ce8], al'),
    ('seg_01EF_07.asm', '4EDF', 'je 0x4ef8'),
    ('seg_01EF_07.asm', '4EE1', 'call far 1B55:7164'),
    ('seg_01EF_07.asm', '4EE6', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '4EE9', 'cmp byte ptr es:[di], 9'),
    ('seg_01EF_07.asm', '4EED', 'jbe 0x4ef8'),
    ('seg_01EF_07.asm', '4EEF', 'cmp byte ptr es:[di], 0x30'),
    ('seg_01EF_07.asm', '4EF3', 'jae 0x4ef8'),
    ('seg_01EF_07.asm', '4EF5', 'call 0x37a6'),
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


def _db(name, addr):
    return [ln for ln in (CODE / name).read_text().splitlines() if ln.startswith(addr + ' ') and ' db ' in ln]


def bytes_errors():
    errs = []
    for name, addr, want in BYTES:
        lines = _db(name, addr)
        if not lines or not lines[0].split(' db ', 1)[1].startswith(want):
            errs.append(f'{name} {addr}')
    return errs


# ---------------------------------------------------------------- the model: the weeks, the winners, the reward and the box

ROWS, COLS = 25, 80
LEAGUES, SLOTS = 5, 16             # 7164: the five leagues of 16 slots of DS:D7D5, the slots 1 + 16 k ... 16 + 16 k
FIRST_ROW = 19                     # 7090: the row 0x13 + k
LEAGUE_COL, MANAGER_COL, CLUB_COL = 15, 32, 51      # 70E8 (push 0xf), 7134 (push 0x20), 710D (push 0x33)
MANAGER = 10                       # the entries of [DS:DCCC] are 11 bytes: a length and 10 letters
BOX_FIRST = 17                     # the stored screen's box: the rows 17 ... 24
PAGE_ROWS = T223.PAGE_ROWS         # the TRANSFER NEWS page above it: the rows 1 ... 15
REWARD = 4                         # 7219: 4A8F(winner, 4)
RATING_MAX = 0xB0                  # 4AFC
CLEARED = 0xB0                     # 723E: the clubs 1 ... 0xB0
PROMPT = 0x4EDA
template = T221.template


class Canvas(T221.Canvas):
    pass


def month_weeks():
    """The weeks of the set at cs:4CE8 (the bytes of the listing; 26C9:0E1F: the element e is the bit e & 7 of the byte e >> 3 of the 32 bytes)."""
    data = bytes.fromhex(''.join(_db(name, addr)[0].split(' db ', 1)[1].split('   ;')[0] for name, addr, _ in BYTES).replace(' ', ''))
    return [e for e in range(8 * len(data)) if data[e >> 3] >> (e & 7) & 1]


def winner(slots, shown):
    """7164: the club of the 16 slots with the highest byte +0x35 (`slots`: [(club, byte +0x35)] in the order of the slots); the first of equals; with none above 0 the club shown last time stays (`shown`)."""
    best, club = 0, shown
    for c, score in slots:
        if score > best:
            best, club = score, c
    return club


def raised(rating):
    """4A8F: a staff rating raised by 4, within 1 ... 0xB0."""
    return min(max(rating + REWARD, 1), RATING_MAX)


def draw(lines):
    """01EF:7090: the screen the routine draws, as 25 lines, over a blank screen: `lines` the five winners, each (the league's name, the manager's name, the club)."""
    cv = Canvas(template(0x716A))
    cv.left(25, 1, template(PROMPT)[24])
    for k, (league, manager, club) in enumerate(lines):
        row = FIRST_ROW + k
        cv.left(row, LEAGUE_COL, league)
        cv.left(row, MANAGER_COL, manager[:MANAGER])
        cv.left(row, CLUB_COL, T215.pstr(0xF10))
        cv.left(row, CLUB_COL, club)
    return cv.lines()


# ---------------------------------------------------------------- the screens

def corpus_screens():
    """The distinct committed screens with the box of the award: (the text, a record file), by text."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'MANAGER' not in raw or 'MONTH' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) == ROWS and re.fullmatch(r'\s*┌─MANAGER OF THE MONTH─*┐\s*', lines[BOX_FIRST - 1]):
            seen.setdefault(d['text'], f.relative_to(ROOT).as_posix())
    return sorted(seen.items())


def read(text):
    """The five winners of the box: [(the league, the manager, the club)]; the dashes are the fill."""
    rows = [l.ljust(COLS) for l in text.split('\n')]
    return [(rows[FIRST_ROW - 1 + k][LEAGUE_COL - 1:MANAGER_COL - 1].rstrip(), rows[FIRST_ROW - 1 + k][MANAGER_COL - 1:47].rstrip('-'),
             rows[FIRST_ROW - 1 + k][CLUB_COL - 1:CLUB_COL + 14].rstrip('-')) for k in range(LEAGUES)]


def above(text):
    """What lies above the box (the rows 1 ... 16, left from the screen that was shown before it): 'blank', 'transfer news' (the title of the page), 'cash flow' (the title of the cash flow screen) or 'other'."""
    rows = text.split('\n')[:BOX_FIRST - 1]
    if not any(r.strip() for r in rows):
        return 'blank'
    if re.fullmatch(r'\s*┌─TRANSFER─NEWS─*┐\s*', rows[0]):
        return 'transfer news'
    if rows[1].startswith('│ CASH FLOW FOR '):
        return 'cash flow'
    return 'other'


def differences(text):
    """The rows of the box (17 ... 25) that are not what the routine draws from the winners it shows: [(the row, what is drawn, what the screen has)]."""
    drawn = draw(read(text))
    return [(r, a, b) for r, (a, b) in enumerate(zip(drawn, [l.rstrip() for l in text.split('\n')]), 1) if r >= BOX_FIRST and a != b]


def explain(text):
    """What disagrees between the screen and what the routine draws: the box (the rows 17 ... 25) always, the page of the transfer news above it when that is there; empty when nothing."""
    errs = [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]
    kind = above(text)
    if kind == 'other':
        errs.append('rows above the box that are no known screen')
    elif kind == 'transfer news':
        errs += [f'news {e}' for e in T223.explain(text) if int(e.split()[1].rstrip(':')) < BOX_FIRST]
        if any(r.strip() for r in text.split('\n')[T223.PAGE_ROWS:BOX_FIRST - 1]):
            errs.append('rows between the page and the box')
    return errs


def winner_errors(lines):
    errs = []
    for league, manager, club in lines:
        if not league or not manager or not club:
            errs.append('a winner without a league, a manager or a club')
    if len({c for _, _, c in lines}) != len(lines) or len({m for _, m, _ in lines}) != len(lines):
        errs.append('a club or a manager twice on a screen')
    if len({l for l, _, _ in lines}) != len(lines):
        errs.append('a league twice on a screen')
    if any(len(m) > MANAGER for _, m, _ in lines):
        errs.append('a manager longer than 10')
    return errs


def invariants(screens):
    bad, counts = [], collections.Counter()
    for text, f in screens:
        errs = explain(text) + winner_errors(read(text))
        if errs:
            bad.append((f, errs[0]))
    if bad:
        return {}, bad
    clubs, leagues, homes = {}, [], {}
    for text, f in screens:
        lines = read(text)
        leagues.append(tuple(l for l, _, _ in lines))
        counts[f'boxes over {above(text)}'] += 1
        for league, manager, club in lines:
            counts['managers seen with two clubs'] += clubs.setdefault(manager, club) != club
            counts['clubs seen in two leagues'] += homes.setdefault(club, league) != league
            counts['winners'] += 1
    counts['screens'] = len(screens)
    counts['weeks of the award'] = len(month_weeks())
    counts['distinct managers'] = len(clubs)
    counts['distinct clubs'] = len(set(clubs.values()))
    counts['distinct league lists'] = len(set(leagues))
    counts['managers who won again'] = sum(1 for m in clubs if sum(m == mm for text, _ in screens for _, mm, _ in read(text)) > 1)
    return dict(sorted(counts.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + bytes_errors() + table_errors()
    if errs:
        raise SystemExit('T224 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    weeks = month_weeks()
    print(f'T224 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables, the weeks of the award {weeks}')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad:
        raise SystemExit(f'T224 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T224 screens ok: {len(screens)} distinct committed screens, the box of every one drawn exactly by the routine; {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T224 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T224', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
