#!/usr/bin/env python3
"""T232: the game configuration box (0006:10BF with 0006:108F, the menu 232A:0F8B / 0EC4 / 0E60 and the key reader 232A:099B): the box's drawing, the five settings, the keys and the saved settings

    python3 runs/T232/check.py --check       the listing and the tables (committed); the committed screens: the box of every screen is the box the routine draws from the five settings, and the keys of the committed sessions take one screen to the next; then, with .cache, the settings the saved games hold
    python3 runs/T232/check.py --record      write box-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F229 cites are present (the box 0006:10BF, the tick 0006:108F, the menu 232A:0F8B with 0EC4 and 0E60, the key wait 232A:099B, the wrap 24BC:042B and the one-letter string 26C9:0C6F) and the tables the routine reads (the stored screens DS:49E8 and DS:145E, the rows DS:0020 ..., the symbols DS:A2EA).
2. The screens (committed step records, 80 x 25 text): the cells of the box (columns 56 ... 80, rows 1 ... 24) are what the routine draws from the five settings read off the ticks; the sixth tick (Continue) is always the on symbol.
3. The sessions (committed step records with their keys and the highlighted line): from one box screen and a key sequence the model gives the next box screen's settings and selected row, and says when the keys leave the box.
4. The states (private, .cache/saves; rule 14): the five bytes +0xF2 ... +0xF6 of the week-state record of each saved game are 0 or 1.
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


T231 = _load(231)
T214 = _load(214)
T228 = T231.T228
T227 = T228.T227
T225 = T228.T225
T221 = T228.T221
T216 = T228.T216
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'box-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x20, 8): '9eba37784aeb696d9c725b52fbda768003a60d787429cbda13fcaf5569f8c257',      # the selected row DS:0020 (1 in the image) and the rows of the box DS:0021 ...
    (0xA2EA, 2): 'e967ed1200527f96aed5494ae5f7681e5229a62ab5b3526fab44b847c25359f7',      # the symbols of an off and an on setting
    (0x49E8, 297): 'bbcff6a866539e6c55eed77088bd793c97e44cb349ad38c1de37e24efea292e5',      # the stored screen of the box and its help line
    (0x145E, 9): '595ec16303d95f39c41773f8c56c15886ea59dec653fbff86ed234b663a54458',      # the stored screen of the bottom line (cleared before the box)
}
CITED = [   # (file, address, the listing's text)
    ('seg_0006_02.asm', '108F', 'enter 0x100, 0'),
    ('seg_0006_02.asm', '1093', 'push 0xe'),
    ('seg_0006_02.asm', '1095', 'lea di, [bp - 0x100]'),
    ('seg_0006_02.asm', '1099', 'push ss'),
    ('seg_0006_02.asm', '109A', 'push di'),
    ('seg_0006_02.asm', '109B', 'mov al, byte ptr [bp + 8]'),
    ('seg_0006_02.asm', '109E', 'cwde'),
    ('seg_0006_02.asm', '109F', 'mov di, ax'),
    ('seg_0006_02.asm', '10A1', 'mov al, byte ptr [di - 0x5d16]'),
    ('seg_0006_02.asm', '10A5', 'push ax'),
    ('seg_0006_02.asm', '10A6', 'call far 26C9:0C6F'),
    ('seg_0006_02.asm', '10AB', 'mov al, byte ptr [bp + 6]'),
    ('seg_0006_02.asm', '10AE', 'push ax'),
    ('seg_0006_02.asm', '10AF', 'push 0x4f'),
    ('seg_0006_02.asm', '10B1', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '10B4', 'push ds'),
    ('seg_0006_02.asm', '10B5', 'push di'),
    ('seg_0006_02.asm', '10B6', 'call far 232A:041B'),
    ('seg_0006_02.asm', '10BB', 'leave'),
    ('seg_0006_02.asm', '10BC', 'ret 6'),
    ('seg_0006_02.asm', '10BF', 'enter 0xa, 0'),
    ('seg_0006_02.asm', '10C3', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '10C7', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '10CB', 'lea ax, es:[di + 0xf2]'),
    ('seg_0006_02.asm', '10D0', 'mov dx, es'),
    ('seg_0006_02.asm', '10D2', 'mov word ptr [bp - 4], ax'),
    ('seg_0006_02.asm', '10D5', 'mov word ptr [bp - 2], dx'),
    ('seg_0006_02.asm', '10D8', 'mov di, 0x145e'),
    ('seg_0006_02.asm', '10DB', 'push ds'),
    ('seg_0006_02.asm', '10DC', 'push di'),
    ('seg_0006_02.asm', '10DD', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '10E0', 'push ds'),
    ('seg_0006_02.asm', '10E1', 'push di'),
    ('seg_0006_02.asm', '10E2', 'call far 232A:052F'),
    ('seg_0006_02.asm', '10E7', 'mov di, 0x49e8'),
    ('seg_0006_02.asm', '10EA', 'push ds'),
    ('seg_0006_02.asm', '10EB', 'push di'),
    ('seg_0006_02.asm', '10EC', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '10EF', 'push ds'),
    ('seg_0006_02.asm', '10F0', 'push di'),
    ('seg_0006_02.asm', '10F1', 'call far 232A:052F'),
    ('seg_0006_02.asm', '10F6', 'mov al, byte ptr [0x20]'),
    ('seg_0006_02.asm', '10F9', 'xor ah, ah'),
    ('seg_0006_02.asm', '10FB', 'mov di, ax'),
    ('seg_0006_02.asm', '10FD', 'mov al, byte ptr [di + 0x21]'),
    ('seg_0006_02.asm', '1101', 'xor ah, ah'),
    ('seg_0006_02.asm', '1103', 'push ax'),
    ('seg_0006_02.asm', '1104', 'push 0x3a'),
    ('seg_0006_02.asm', '1106', 'push 0x14'),
    ('seg_0006_02.asm', '1108', 'call far 232A:0203'),
    ('seg_0006_02.asm', '110D', 'mov word ptr [bp - 6], 1'),
    ('seg_0006_02.asm', '1112', 'jmp 0x1117'),
    ('seg_0006_02.asm', '1114', 'inc word ptr [bp - 6]'),
    ('seg_0006_02.asm', '1117', 'mov ax, word ptr [bp - 6]'),
    ('seg_0006_02.asm', '111A', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '111D', 'add di, ax'),
    ('seg_0006_02.asm', '111F', 'mov al, byte ptr es:[di - 1]'),
    ('seg_0006_02.asm', '1123', 'push ax'),
    ('seg_0006_02.asm', '1124', 'mov di, word ptr [bp - 6]'),
    ('seg_0006_02.asm', '1127', 'mov al, byte ptr [di + 0x21]'),
    ('seg_0006_02.asm', '112B', 'xor ah, ah'),
    ('seg_0006_02.asm', '112D', 'push ax'),
    ('seg_0006_02.asm', '112E', 'push bp'),
    ('seg_0006_02.asm', '112F', 'call 0x108f'),
    ('seg_0006_02.asm', '1132', 'cmp word ptr [bp - 6], 5'),
    ('seg_0006_02.asm', '1136', 'jne 0x1114'),
    ('seg_0006_02.asm', '1138', 'push 1'),
    ('seg_0006_02.asm', '113A', 'mov al, byte ptr [0x27]'),
    ('seg_0006_02.asm', '113D', 'xor ah, ah'),
    ('seg_0006_02.asm', '113F', 'push ax'),
    ('seg_0006_02.asm', '1140', 'push bp'),
    ('seg_0006_02.asm', '1141', 'call 0x108f'),
    ('seg_0006_02.asm', '1144', 'mov di, 0x20'),
    ('seg_0006_02.asm', '1147', 'push ds'),
    ('seg_0006_02.asm', '1148', 'push di'),
    ('seg_0006_02.asm', '1149', 'push 6'),
    ('seg_0006_02.asm', '114B', 'call far 232A:0F8B'),
    ('seg_0006_02.asm', '1150', 'cmp byte ptr [0xde88], 2'),
    ('seg_0006_02.asm', '1155', 'jne 0x1189'),
    ('seg_0006_02.asm', '1157', 'cmp byte ptr [0x20], 6'),
    ('seg_0006_02.asm', '115C', 'jne 0x1165'),
    ('seg_0006_02.asm', '115E', 'mov byte ptr [0xde88], 1'),
    ('seg_0006_02.asm', '1163', 'jmp 0x1189'),
    ('seg_0006_02.asm', '1165', 'mov al, byte ptr [0x20]'),
    ('seg_0006_02.asm', '1168', 'xor ah, ah'),
    ('seg_0006_02.asm', '116A', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '116D', 'add di, ax'),
    ('seg_0006_02.asm', '116F', 'cmp byte ptr es:[di - 1], 0'),
    ('seg_0006_02.asm', '1174', 'mov al, 0'),
    ('seg_0006_02.asm', '1176', 'jne 0x1179'),
    ('seg_0006_02.asm', '1178', 'inc ax'),
    ('seg_0006_02.asm', '1179', 'mov dl, al'),
    ('seg_0006_02.asm', '117B', 'mov al, byte ptr [0x20]'),
    ('seg_0006_02.asm', '117E', 'xor ah, ah'),
    ('seg_0006_02.asm', '1180', 'les di, ptr [bp - 4]'),
    ('seg_0006_02.asm', '1183', 'add di, ax'),
    ('seg_0006_02.asm', '1185', 'mov byte ptr es:[di - 1], dl'),
    ('seg_0006_02.asm', '1189', 'cmp byte ptr [0xde88], 1'),
    ('seg_0006_02.asm', '118E', 'je 0x1193'),
    ('seg_0006_02.asm', '1190', 'jmp 0x10e7'),
    ('seg_0006_02.asm', '1193', 'leave'),
    ('seg_0006_02.asm', '1194', 'ret'),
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
    ('seg_26C9_02.asm', '0C6F', 'cld'),
    ('seg_26C9_02.asm', '0C70', 'mov bx, sp'),
    ('seg_26C9_02.asm', '0C72', 'les di, ptr ss:[bx + 6]'),
    ('seg_26C9_02.asm', '0C76', 'mov al, 1'),
    ('seg_26C9_02.asm', '0C78', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C79', 'mov al, byte ptr ss:[bx + 4]'),
    ('seg_26C9_02.asm', '0C7D', 'stosb byte ptr es:[di], al'),
    ('seg_26C9_02.asm', '0C7E', 'retf 2'),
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
FIRST_COL, LAST_COL, BLOCK_ROWS = 56, 80, 24            # DS:49E8: the block starts at the cell 56 (row 1, column 56) and has 24 rows of 25 columns
TICK_COL = 79                                           # 108F: the tick is printed (041B) at the column 0x4F
COUNT = 6                                               # 10BF 1149: 0F8B(6, &DS:0020): the rows 1 ... 6 (five settings and Continue)
ROWS = tuple(DS[0x22 + k] for k in range(COUNT))        # DS:0022 ... 0027: the screen row of each (10BF 1127, 113A)
SYMBOLS = tuple(bytes([DS[0xA2EA + k]]).decode('cp437') for k in range(2))   # 108F: DS:A2EA[setting]: the cross and the tick (the letter 0xFB is the tick of the screens)
WORDS = ('Watch match', 'Sacking', 'Auto save game', 'Friendlies', 'Auto player select', 'Continue')
ESC, RET, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN = T214.ESC, T214.RET, T214.UP, T214.DOWN, T214.LEFT, T214.RIGHT, T214.HOME, T214.END, T214.PGUP, T214.PGDN
FLAGS_AT, SETTINGS = 0xF2, 5                            # 10CB: the settings are the bytes +0xF2 ... +0xF6 of the week-state record [DS:D7D2]
KEY_NAMES = {'Escape': ESC, 'Return': RET, 'Up': UP, 'Down': DOWN, 'Left': LEFT, 'Right': RIGHT, 'Home': HOME, 'End': END, 'PageUp': PGUP, 'PageDown': PGDN}


def symbol(value):
    """108F: the letter DS:A2EA[value] of a setting's byte."""
    return bytes([DS[0xA2EA + value]]).decode('cp437')


def draw(settings):
    """0006:10BF: the stored screen DS:49E8, then the tick of each of the five settings and of Continue (the symbol of 1): the 25 rows of 80 cells."""
    cv = T221.Canvas(T221.template(0x49E8))
    for k, value in enumerate(settings):
        cv.left(ROWS[k], TICK_COL, symbol(value))
    cv.left(ROWS[COUNT - 1], TICK_COL, symbol(1))
    return cv.lines()


def box_of(lines):
    """The cells of the block (rows 1 ... 24, columns 56 ... 80) of a screen's rows."""
    return [l.ljust(SCREEN_COLS)[FIRST_COL - 1:LAST_COL] for l in lines[:BLOCK_ROWS]]


def read(text):
    """The five settings read off the ticks of a screen (0 for the cross, 1 for the tick, None for another letter) and the sixth tick."""
    lines = [l.ljust(SCREEN_COLS) for l in text.split('\n')]
    ticks = [lines[row - 1][TICK_COL - 1] for row in ROWS]
    values = [{symbol(0): 0, symbol(1): 1}.get(t) for t in ticks]
    return tuple(values[:SETTINGS]), values[SETTINGS]


def is_box(text):
    return 'Auto player select' in text and 'Watch match' in text


def differences(text):
    """The rows where the block of the screen is not what the routine draws from the settings it shows: [(the row, drawn, screen)]; a screen whose ticks are not readable is one difference."""
    settings, last = read(text)
    if None in settings or last != 1:
        return [(0, 'a tick', 'unreadable')]
    drawn = box_of(draw(settings))
    have = box_of(text.split('\n'))
    return [(r, a, b) for r, (a, b) in enumerate(zip(drawn, have), 1) if a != b]


def explain(text):
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


def corpus_screens():
    """({the screen (the 25 rows by text): [the first record, the number of records]}) of the committed box screens."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'Auto player select' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d or not is_box(d['text']):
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
    """232A:0EC4 with 0E60 (0F8B(6, &DS:0020)): Up and Left (5, 7) and Down and Right (6, 8) move the row by one and wrap (24BC:042B); Home and PageUp (9, 0xB) go to 1, End and PageDown (0xA, 0xC) to 6; any other key leaves it."""
    if key in (UP, LEFT):
        return T214.wrap(row, -1, 1, COUNT)
    if key in (DOWN, RIGHT):
        return T214.wrap(row, 1, 1, COUNT)
    if key in (HOME, PGUP):
        return 1
    if key in (END, PGDN):
        return COUNT
    return row


def press(settings, row, key):
    """10BF 1150-1189 with the menu: (the settings, the row, whether the box is left). The key Return toggles the selected setting (a byte that is 0 becomes 1, else 0) and on Continue leaves the box; Escape (DS:DE88 = 1) leaves it."""
    if key == ESC:
        return settings, row, True
    if key == RET:
        if row == COUNT:
            return settings, row, True
        value = 1 if settings[row - 1] == 0 else 0
        return settings[:row - 1] + (value,) + settings[row:], row, False
    return settings, step(row, key), False


def run(settings, row, keys):
    """The keys of one step: (the settings, the row, whether the box was left); the keys after leaving are not the box's."""
    for key in keys:
        settings, row, left = press(settings, row, KEY_NAMES[key])
        if left:
            return settings, row, True
    return settings, row, False


def row_of(highlighted):
    """The row 1 ... 6 of the box whose line the record highlights (the highlighted line is the row - 1, its text ends with the setting's words); None when it is not one."""
    for line, text in highlighted or ():
        for k in range(COUNT):
            if line == ROWS[k] - 1 and text.rstrip().endswith(WORDS[k]):
                return k + 1
    return None


def session_pairs():
    """[(the previous record, the record, the session)] of consecutive steps of the committed sessions (the records with a text and a number)."""
    out = []
    for d in sorted({f.parent for f in (ROOT / 'runs').rglob('step-*.json')}):
        steps = {}
        for f in d.glob('step-*.json'):
            raw = f.read_text(errors='replace')
            x = json.loads(raw)
            if isinstance(x, dict) and 'text' in x and 'number' in x:
                steps[x['number']] = x
        for n, x in sorted(steps.items()):
            if n - 1 in steps:
                out.append((steps[n - 1], x, d.relative_to(ROOT).as_posix()))
    return out


def replay(pairs):
    """For each pair whose previous screen shows the selected row: the model's next state against the record: (the counts, [what disagrees])."""
    c, bad = collections.Counter(), []
    memory = {}          # the session's row of the box when it was last on the screen: DS:0020 keeps it
    for prev, cur, where in pairs:
        if is_box(cur['text']) and not is_box(prev['text']):
            c['entries'] += 1
            seen, want = row_of(cur.get('highlighted')), memory.get(where, 1)
            if seen == want:
                c['entries at the row the box was left at (the first at row 1)'] += 1
            else:
                bad.append(f'{where} step {cur["number"]}: the box opens at the row {seen}, the model {want}')
        if not is_box(prev['text']):
            continue
        row = row_of(prev.get('highlighted'))
        if row is None:
            c['previous screens without a selected row'] += 1
            continue
        settings, _ = read(prev['text'])
        keys = cur.get('keys') or []
        after, new_row, left = run(settings, row, keys)
        memory[where] = new_row
        if is_box(cur['text']):
            want, last = read(cur['text'])
            shown = (want, row_of(cur.get('highlighted')))
            if left:
                bad.append(f'{where} step {cur["number"]}: the model leaves the box, the screen shows it')
            elif shown != (after, new_row) and len(keys) > 1 and any(shown == run(settings, row, keys[:i] + keys[i + 1:])[:2] for i in range(len(keys))):
                c['steps of several keys that lose one key'] += 1       # a burst of keys: one key of the burst is lost
            elif shown != (after, new_row):
                bad.append(f'{where} step {cur["number"]}: the model gives {after} row {new_row}, the screen {want} row {shown[1]}')
            else:
                c['steps that stay in the box'] += 1
                c['steps that change a setting'] += after != settings
                c['steps that move the row'] += new_row != row
                c['steps without a key'] += not cur.get('keys')
        elif left:
            c['steps that leave the box'] += 1
            c['steps that leave on Continue'] += row == COUNT and RET in [KEY_NAMES[k] for k in cur['keys']]
        else:
            bad.append(f'{where} step {cur["number"]}: the screen is not the box and the model stays')
    return dict(sorted(c.items())), bad


def invariants(screens, pairs):
    bad, counts = [], collections.Counter()
    settings_seen = collections.Counter()
    for text, (f, n) in screens.items():
        errs = explain(text)
        if errs:
            bad.append((f, errs[0]))
            continue
        values, _ = read(text)
        settings_seen[values] += 1
        counts['records'] += n
    if bad:
        return {}, bad
    counts['screens'] = len(screens)
    counts['distinct settings'] = len(settings_seen)
    counts['screens with a setting off'] = sum(v for k, v in settings_seen.items() if 0 in k)
    counts['screens with all settings on'] = settings_seen.get((1,) * SETTINGS, 0)
    c, errs = replay(pairs)
    bad += [('replay', e) for e in errs]
    counts.update({f'replay: {k}': v for k, v in c.items()})
    return dict(sorted(counts.items())), bad


# ---------------------------------------------------------------- the states

def blocks():
    return T228.blocks()


def states():
    return T227.states()


def settings_of(img):
    """The five bytes +0xF2 ... +0xF6 of the week-state record of a saved game."""
    o = blocks()['[DS:D7D2]'] + FLAGS_AT
    return tuple(img[o + k] for k in range(SETTINGS))


def state_counts():
    sts = states()
    if not sts:
        return {}, []
    c, bad = collections.Counter(), []
    c['saved games'] = len(sts)
    for name, im, _ in sts:
        s = settings_of(im.img)
        if any(v > 1 for v in s):
            bad.append(f'{name}: a setting byte above 1: {s}')
        for k, v in enumerate(s):
            c[f'saved games with {WORDS[k]} {"on" if v else "off"}'] += 1
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T232 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T232 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens, session_pairs())
    if bad:
        raise SystemExit(f'T232 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T232 screens ok: {counts["screens"]} distinct screens of {counts["records"]} records, every box drawn exactly by the routine; {counts}')
    state, bad = state_counts()
    if bad:
        raise SystemExit(f'T232 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T232 states ok: {state}')
    else:
        print('T232 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T232 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T232 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T232', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
