#!/usr/bin/env python3
"""T235: the club's HISTORY + STATS screen (06E8:1E98 with 1D94, 1E05 and the scratch update 1D4F): the divisional titles, the cups, the record win and defeat, the league bests and the form, the three player records

    python3 runs/T235/check.py --check       the listing and the tables (committed); the committed screens: every HISTORY + STATS screen is the routine's drawing from the values it shows; with the saved games and the league file under .cache: each screen is drawn exactly from one club of one saved game, the controls are refused and the survey of every club finds no contradiction
    python3 runs/T235/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F232 cites are present (the routine 1E98, its helpers 1D4F, 1D94 and 1E05, the club records 6447, the human test 0E7A, the block move 26C9:0A12) and the tables the routine reads (the stored screens DS:72DE and DS:6322, the columns DS:0356 ... 0359).
2. The screens (committed step records, 80 x 25 text): the right part of the screen (columns 22 ... 80) is what the routine draws from the values read off the cells (the titles, the cups, the points, the goals, the form, the record win and defeat, the three player rows); the browser's left list is not this routine's.
3. The saved games (.cache/saves with the league file, when present): the club and the saved game whose history record, raised by the squad as 1D4F offers it, is the screen; the controls (a goalkeeper counting, the squad not offered, the games and goals exchanged, a cell moved) are refused; the survey of every club of the 12 saved games.
Records hold counts (rule 13, 14).
"""
import argparse
import collections
import hashlib
import importlib.util
import json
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
    (0x72DE, 1031): 'a25964f4c79ec91d11264c6226267c971fbcb29465875ce9345720acff11ce3d',      # the stored screen of the frame
    (0x6322, 35): '99cd930c59d549f1899302339fb0b1e9b3117015f2a980bb1187cc369d6e0461',      # the stored screen of the bottom line
    (0x356, 4): '6c889ba3bcbeb51621d25e25a00feb878e95a68e5626e48014a0154676ed64d5',      # the columns of the cups (74, 69) and of the league bests (51, 57)
}
CITED = [   # (file, address, the listing's text)
    ('seg_06E8_03.asm', '1D4F', 'enter 2, 0'),
    ('seg_06E8_03.asm', '1D53', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '1D58', 'jmp 0x1d5d'),
    ('seg_06E8_03.asm', '1D5A', 'inc word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1D5D', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1D60', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1D62', 'les di, ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1D65', 'add di, ax'),
    ('seg_06E8_03.asm', '1D67', 'cmp word ptr es:[di - 2], 0'),
    ('seg_06E8_03.asm', '1D6C', 'je 0x1d8a'),
    ('seg_06E8_03.asm', '1D6E', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1D71', 'shl ax, 1'),
    ('seg_06E8_03.asm', '1D73', 'les di, ptr [bp + 4]'),
    ('seg_06E8_03.asm', '1D76', 'add di, ax'),
    ('seg_06E8_03.asm', '1D78', 'push word ptr es:[di - 2]'),
    ('seg_06E8_03.asm', '1D7C', 'push word ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1D7F', 'push 0'),
    ('seg_06E8_03.asm', '1D81', 'push 0'),
    ('seg_06E8_03.asm', '1D83', 'push 0'),
    ('seg_06E8_03.asm', '1D85', 'call far 1B55:6447'),
    ('seg_06E8_03.asm', '1D8A', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_06E8_03.asm', '1D8E', 'jne 0x1d5a'),
    ('seg_06E8_03.asm', '1D90', 'leave'),
    ('seg_06E8_03.asm', '1D91', 'ret 6'),
    ('seg_06E8_03.asm', '1D94', 'enter 4, 0'),
    ('seg_06E8_03.asm', '1D98', 'les di, ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1D9B', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_03.asm', '1D9E', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_03.asm', '1DA1', 'cmp byte ptr es:[di], 0'),
    ('seg_06E8_03.asm', '1DA5', 'jne 0x1da9'),
    ('seg_06E8_03.asm', '1DA7', 'jmp 0x1dff'),
    ('seg_06E8_03.asm', '1DA9', 'push 0'),
    ('seg_06E8_03.asm', '1DAB', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1DAE', 'push 0x3d'),
    ('seg_06E8_03.asm', '1DB0', 'call far 1B55:0EE3'),
    ('seg_06E8_03.asm', '1DB5', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1DB8', 'mov al, byte ptr es:[di + 1]'),
    ('seg_06E8_03.asm', '1DBC', 'cwde'),
    ('seg_06E8_03.asm', '1DBD', 'mov di, ax'),
    ('seg_06E8_03.asm', '1DBF', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_06E8_03.asm', '1DC3', 'push ax'),
    ('seg_06E8_03.asm', '1DC4', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1DC7', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '1DCA', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1DCC', 'shl ax, 4'),
    ('seg_06E8_03.asm', '1DCF', 'les di, ptr [0xd7b2]'),
    ('seg_06E8_03.asm', '1DD3', 'add di, ax'),
    ('seg_06E8_03.asm', '1DD5', 'add di, 0xfff0'),
    ('seg_06E8_03.asm', '1DD9', 'push es'),
    ('seg_06E8_03.asm', '1DDA', 'push di'),
    ('seg_06E8_03.asm', '1DDB', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1DDE', 'push ax'),
    ('seg_06E8_03.asm', '1DDF', 'push 0x3d'),
    ('seg_06E8_03.asm', '1DE1', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1DE4', 'push ds'),
    ('seg_06E8_03.asm', '1DE5', 'push di'),
    ('seg_06E8_03.asm', '1DE6', 'call far 232A:041B'),
    ('seg_06E8_03.asm', '1DEB', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1DEE', 'mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '1DF2', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1DF4', 'push ax'),
    ('seg_06E8_03.asm', '1DF5', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1DF8', 'push 0x38'),
    ('seg_06E8_03.asm', '1DFA', 'call far 1B55:1542'),
    ('seg_06E8_03.asm', '1DFF', 'leave'),
    ('seg_06E8_03.asm', '1E00', 'ret 8'),
    ('seg_06E8_03.asm', '1E05', 'enter 0x204, 0'),
    ('seg_06E8_03.asm', '1E09', 'les di, ptr [bp + 8]'),
    ('seg_06E8_03.asm', '1E0C', 'mov word ptr [bp - 4], di'),
    ('seg_06E8_03.asm', '1E0F', 'mov word ptr [bp - 2], es'),
    ('seg_06E8_03.asm', '1E12', 'cmp word ptr es:[di + 2], 0'),
    ('seg_06E8_03.asm', '1E17', 'jne 0x1e1b'),
    ('seg_06E8_03.asm', '1E19', 'jmp 0x1e94'),
    ('seg_06E8_03.asm', '1E1B', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1E1E', 'mov al, byte ptr es:[di + 5]'),
    ('seg_06E8_03.asm', '1E22', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1E24', 'mov di, ax'),
    ('seg_06E8_03.asm', '1E26', 'mov al, byte ptr [di - 0x78f8]'),
    ('seg_06E8_03.asm', '1E2A', 'push ax'),
    ('seg_06E8_03.asm', '1E2B', 'lea di, [bp - 0x104]'),
    ('seg_06E8_03.asm', '1E2F', 'push ss'),
    ('seg_06E8_03.asm', '1E30', 'push di'),
    ('seg_06E8_03.asm', '1E31', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1E34', 'mov al, byte ptr es:[di + 4]'),
    ('seg_06E8_03.asm', '1E38', 'push ax'),
    ('seg_06E8_03.asm', '1E39', 'call far 26C9:0C6F'),
    ('seg_06E8_03.asm', '1E3E', 'mov di, 0x1e03'),
    ('seg_06E8_03.asm', '1E41', 'push cs'),
    ('seg_06E8_03.asm', '1E42', 'push di'),
    ('seg_06E8_03.asm', '1E43', 'call far 26C9:0BD2'),
    ('seg_06E8_03.asm', '1E48', 'lea di, [bp - 0x204]'),
    ('seg_06E8_03.asm', '1E4C', 'push ss'),
    ('seg_06E8_03.asm', '1E4D', 'push di'),
    ('seg_06E8_03.asm', '1E4E', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1E51', 'push word ptr es:[di]'),
    ('seg_06E8_03.asm', '1E54', 'call far 1B55:44DC'),
    ('seg_06E8_03.asm', '1E59', 'call far 26C9:0BD2'),
    ('seg_06E8_03.asm', '1E5E', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1E61', 'push ax'),
    ('seg_06E8_03.asm', '1E62', 'push 0x31'),
    ('seg_06E8_03.asm', '1E64', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1E67', 'push ds'),
    ('seg_06E8_03.asm', '1E68', 'push di'),
    ('seg_06E8_03.asm', '1E69', 'call far 232A:041B'),
    ('seg_06E8_03.asm', '1E6E', 'lea di, [bp - 0x104]'),
    ('seg_06E8_03.asm', '1E72', 'push ss'),
    ('seg_06E8_03.asm', '1E73', 'push di'),
    ('seg_06E8_03.asm', '1E74', 'les di, ptr [bp - 4]'),
    ('seg_06E8_03.asm', '1E77', 'mov ax, word ptr es:[di + 2]'),
    ('seg_06E8_03.asm', '1E7B', 'xor dx, dx'),
    ('seg_06E8_03.asm', '1E7D', 'push dx'),
    ('seg_06E8_03.asm', '1E7E', 'push ax'),
    ('seg_06E8_03.asm', '1E7F', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '1E84', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1E87', 'push ax'),
    ('seg_06E8_03.asm', '1E88', 'push 0x42'),
    ('seg_06E8_03.asm', '1E8A', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1E8D', 'push ds'),
    ('seg_06E8_03.asm', '1E8E', 'push di'),
    ('seg_06E8_03.asm', '1E8F', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '1E94', 'leave'),
    ('seg_06E8_03.asm', '1E95', 'ret 8'),
    ('seg_06E8_03.asm', '1E98', 'enter 0x11a, 0'),
    ('seg_06E8_03.asm', '1E9C', 'imul ax, word ptr [bp + 6], 0x2e'),
    ('seg_06E8_03.asm', '1EA0', 'les di, ptr [0xdcc0]'),
    ('seg_06E8_03.asm', '1EA4', 'add di, ax'),
    ('seg_06E8_03.asm', '1EA6', 'add di, 0xffd2'),
    ('seg_06E8_03.asm', '1EAA', 'mov word ptr [bp - 0x1a], di'),
    ('seg_06E8_03.asm', '1EAD', 'mov word ptr [bp - 0x18], es'),
    ('seg_06E8_03.asm', '1EB0', 'mov di, 0x72de'),
    ('seg_06E8_03.asm', '1EB3', 'push ds'),
    ('seg_06E8_03.asm', '1EB4', 'push di'),
    ('seg_06E8_03.asm', '1EB5', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1EB8', 'push ds'),
    ('seg_06E8_03.asm', '1EB9', 'push di'),
    ('seg_06E8_03.asm', '1EBA', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1EBF', 'mov di, 0x6322'),
    ('seg_06E8_03.asm', '1EC2', 'push ds'),
    ('seg_06E8_03.asm', '1EC3', 'push di'),
    ('seg_06E8_03.asm', '1EC4', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1EC7', 'push ds'),
    ('seg_06E8_03.asm', '1EC8', 'push di'),
    ('seg_06E8_03.asm', '1EC9', 'call far 232A:052F'),
    ('seg_06E8_03.asm', '1ECE', 'mov byte ptr [bp - 1], 0'),
    ('seg_06E8_03.asm', '1ED2', 'jmp 0x1ed7'),
    ('seg_06E8_03.asm', '1ED4', 'inc byte ptr [bp - 1]'),
    ('seg_06E8_03.asm', '1ED7', 'mov al, byte ptr [bp - 1]'),
    ('seg_06E8_03.asm', '1EDA', 'cwde'),
    ('seg_06E8_03.asm', '1EDB', 'mov di, ax'),
    ('seg_06E8_03.asm', '1EDD', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_06E8_03.asm', '1EE1', 'push ax'),
    ('seg_06E8_03.asm', '1EE2', 'mov al, byte ptr [bp - 1]'),
    ('seg_06E8_03.asm', '1EE5', 'cwde'),
    ('seg_06E8_03.asm', '1EE6', 'mov di, ax'),
    ('seg_06E8_03.asm', '1EE8', 'shl di, 4'),
    ('seg_06E8_03.asm', '1EEB', 'add di, 0xdce6'),
    ('seg_06E8_03.asm', '1EEF', 'push ds'),
    ('seg_06E8_03.asm', '1EF0', 'push di'),
    ('seg_06E8_03.asm', '1EF1', 'mov al, byte ptr [bp - 1]'),
    ('seg_06E8_03.asm', '1EF4', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1EF6', 'add ax, 4'),
    ('seg_06E8_03.asm', '1EF9', 'push ax'),
    ('seg_06E8_03.asm', '1EFA', 'push 0x1a'),
    ('seg_06E8_03.asm', '1EFC', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1EFF', 'push ds'),
    ('seg_06E8_03.asm', '1F00', 'push di'),
    ('seg_06E8_03.asm', '1F01', 'call far 232A:041B'),
    ('seg_06E8_03.asm', '1F06', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '1F0A', 'push ss'),
    ('seg_06E8_03.asm', '1F0B', 'push di'),
    ('seg_06E8_03.asm', '1F0C', 'mov al, byte ptr [bp - 1]'),
    ('seg_06E8_03.asm', '1F0F', 'cwde'),
    ('seg_06E8_03.asm', '1F10', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '1F13', 'add di, ax'),
    ('seg_06E8_03.asm', '1F15', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_03.asm', '1F18', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1F1A', 'xor dx, dx'),
    ('seg_06E8_03.asm', '1F1C', 'push dx'),
    ('seg_06E8_03.asm', '1F1D', 'push ax'),
    ('seg_06E8_03.asm', '1F1E', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '1F23', 'mov al, byte ptr [bp - 1]'),
    ('seg_06E8_03.asm', '1F26', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1F28', 'add ax, 4'),
    ('seg_06E8_03.asm', '1F2B', 'push ax'),
    ('seg_06E8_03.asm', '1F2C', 'push 0x2e'),
    ('seg_06E8_03.asm', '1F2E', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1F31', 'push ds'),
    ('seg_06E8_03.asm', '1F32', 'push di'),
    ('seg_06E8_03.asm', '1F33', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '1F38', 'cmp byte ptr [bp - 1], 4'),
    ('seg_06E8_03.asm', '1F3C', 'jne 0x1ed4'),
    ('seg_06E8_03.asm', '1F3E', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '1F41', 'push 0xe'),
    ('seg_06E8_03.asm', '1F43', 'push 0x3f'),
    ('seg_06E8_03.asm', '1F45', 'call far 1B55:0EE3'),
    ('seg_06E8_03.asm', '1F4A', 'mov byte ptr [bp - 2], 0'),
    ('seg_06E8_03.asm', '1F4E', 'jmp 0x1f53'),
    ('seg_06E8_03.asm', '1F50', 'inc byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1F53', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '1F57', 'push ss'),
    ('seg_06E8_03.asm', '1F58', 'push di'),
    ('seg_06E8_03.asm', '1F59', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1F5C', 'cwde'),
    ('seg_06E8_03.asm', '1F5D', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '1F60', 'add di, ax'),
    ('seg_06E8_03.asm', '1F62', 'mov al, byte ptr es:[di + 5]'),
    ('seg_06E8_03.asm', '1F66', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1F68', 'xor dx, dx'),
    ('seg_06E8_03.asm', '1F6A', 'push dx'),
    ('seg_06E8_03.asm', '1F6B', 'push ax'),
    ('seg_06E8_03.asm', '1F6C', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '1F71', 'push 3'),
    ('seg_06E8_03.asm', '1F73', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1F76', 'cwde'),
    ('seg_06E8_03.asm', '1F77', 'mov di, ax'),
    ('seg_06E8_03.asm', '1F79', 'mov al, byte ptr [di + 0x356]'),
    ('seg_06E8_03.asm', '1F7D', 'push ax'),
    ('seg_06E8_03.asm', '1F7E', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1F81', 'push ds'),
    ('seg_06E8_03.asm', '1F82', 'push di'),
    ('seg_06E8_03.asm', '1F83', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '1F88', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '1F8C', 'push ss'),
    ('seg_06E8_03.asm', '1F8D', 'push di'),
    ('seg_06E8_03.asm', '1F8E', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1F91', 'cwde'),
    ('seg_06E8_03.asm', '1F92', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '1F95', 'add di, ax'),
    ('seg_06E8_03.asm', '1F97', 'mov al, byte ptr es:[di + 7]'),
    ('seg_06E8_03.asm', '1F9B', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1F9D', 'xor dx, dx'),
    ('seg_06E8_03.asm', '1F9F', 'push dx'),
    ('seg_06E8_03.asm', '1FA0', 'push ax'),
    ('seg_06E8_03.asm', '1FA1', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '1FA6', 'push 4'),
    ('seg_06E8_03.asm', '1FA8', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '1FAB', 'cwde'),
    ('seg_06E8_03.asm', '1FAC', 'mov di, ax'),
    ('seg_06E8_03.asm', '1FAE', 'mov al, byte ptr [di + 0x356]'),
    ('seg_06E8_03.asm', '1FB2', 'push ax'),
    ('seg_06E8_03.asm', '1FB3', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1FB6', 'push ds'),
    ('seg_06E8_03.asm', '1FB7', 'push di'),
    ('seg_06E8_03.asm', '1FB8', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '1FBD', 'cmp byte ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '1FC1', 'jne 0x1f50'),
    ('seg_06E8_03.asm', '1FC3', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '1FC7', 'push ss'),
    ('seg_06E8_03.asm', '1FC8', 'push di'),
    ('seg_06E8_03.asm', '1FC9', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '1FCC', 'mov al, byte ptr es:[di + 9]'),
    ('seg_06E8_03.asm', '1FD0', 'xor ah, ah'),
    ('seg_06E8_03.asm', '1FD2', 'xor dx, dx'),
    ('seg_06E8_03.asm', '1FD4', 'push dx'),
    ('seg_06E8_03.asm', '1FD5', 'push ax'),
    ('seg_06E8_03.asm', '1FD6', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '1FDB', 'push 0xb'),
    ('seg_06E8_03.asm', '1FDD', 'push 0x33'),
    ('seg_06E8_03.asm', '1FDF', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '1FE2', 'push ds'),
    ('seg_06E8_03.asm', '1FE3', 'push di'),
    ('seg_06E8_03.asm', '1FE4', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '1FE9', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '1FED', 'push ss'),
    ('seg_06E8_03.asm', '1FEE', 'push di'),
    ('seg_06E8_03.asm', '1FEF', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '1FF2', 'mov ax, word ptr es:[di + 0xa]'),
    ('seg_06E8_03.asm', '1FF6', 'xor dx, dx'),
    ('seg_06E8_03.asm', '1FF8', 'push dx'),
    ('seg_06E8_03.asm', '1FF9', 'push ax'),
    ('seg_06E8_03.asm', '1FFA', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '1FFF', 'push 0xc'),
    ('seg_06E8_03.asm', '2001', 'push 0x33'),
    ('seg_06E8_03.asm', '2003', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '2006', 'push ds'),
    ('seg_06E8_03.asm', '2007', 'push di'),
    ('seg_06E8_03.asm', '2008', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '200D', 'mov byte ptr [bp - 2], 0'),
    ('seg_06E8_03.asm', '2011', 'jmp 0x2016'),
    ('seg_06E8_03.asm', '2013', 'inc byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '2016', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '201A', 'push ss'),
    ('seg_06E8_03.asm', '201B', 'push di'),
    ('seg_06E8_03.asm', '201C', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '201F', 'cwde'),
    ('seg_06E8_03.asm', '2020', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '2023', 'add di, ax'),
    ('seg_06E8_03.asm', '2025', 'mov al, byte ptr es:[di + 0xc]'),
    ('seg_06E8_03.asm', '2029', 'xor ah, ah'),
    ('seg_06E8_03.asm', '202B', 'xor dx, dx'),
    ('seg_06E8_03.asm', '202D', 'push dx'),
    ('seg_06E8_03.asm', '202E', 'push ax'),
    ('seg_06E8_03.asm', '202F', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '2034', 'push 0xd'),
    ('seg_06E8_03.asm', '2036', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '2039', 'cwde'),
    ('seg_06E8_03.asm', '203A', 'mov di, ax'),
    ('seg_06E8_03.asm', '203C', 'mov al, byte ptr [di + 0x358]'),
    ('seg_06E8_03.asm', '2040', 'push ax'),
    ('seg_06E8_03.asm', '2041', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '2044', 'push ds'),
    ('seg_06E8_03.asm', '2045', 'push di'),
    ('seg_06E8_03.asm', '2046', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '204B', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '204F', 'push ss'),
    ('seg_06E8_03.asm', '2050', 'push di'),
    ('seg_06E8_03.asm', '2051', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '2054', 'cwde'),
    ('seg_06E8_03.asm', '2055', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '2058', 'add di, ax'),
    ('seg_06E8_03.asm', '205A', 'mov al, byte ptr es:[di + 0xe]'),
    ('seg_06E8_03.asm', '205E', 'xor ah, ah'),
    ('seg_06E8_03.asm', '2060', 'xor dx, dx'),
    ('seg_06E8_03.asm', '2062', 'push dx'),
    ('seg_06E8_03.asm', '2063', 'push ax'),
    ('seg_06E8_03.asm', '2064', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '2069', 'push 0xe'),
    ('seg_06E8_03.asm', '206B', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '206E', 'cwde'),
    ('seg_06E8_03.asm', '206F', 'mov di, ax'),
    ('seg_06E8_03.asm', '2071', 'mov al, byte ptr [di + 0x358]'),
    ('seg_06E8_03.asm', '2075', 'push ax'),
    ('seg_06E8_03.asm', '2076', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '2079', 'push ds'),
    ('seg_06E8_03.asm', '207A', 'push di'),
    ('seg_06E8_03.asm', '207B', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '2080', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '2084', 'push ss'),
    ('seg_06E8_03.asm', '2085', 'push di'),
    ('seg_06E8_03.asm', '2086', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '2089', 'cwde'),
    ('seg_06E8_03.asm', '208A', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '208D', 'add di, ax'),
    ('seg_06E8_03.asm', '208F', 'mov al, byte ptr es:[di + 0x10]'),
    ('seg_06E8_03.asm', '2093', 'xor ah, ah'),
    ('seg_06E8_03.asm', '2095', 'xor dx, dx'),
    ('seg_06E8_03.asm', '2097', 'push dx'),
    ('seg_06E8_03.asm', '2098', 'push ax'),
    ('seg_06E8_03.asm', '2099', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '209E', 'push 0xf'),
    ('seg_06E8_03.asm', '20A0', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '20A3', 'cwde'),
    ('seg_06E8_03.asm', '20A4', 'mov di, ax'),
    ('seg_06E8_03.asm', '20A6', 'mov al, byte ptr [di + 0x358]'),
    ('seg_06E8_03.asm', '20AA', 'push ax'),
    ('seg_06E8_03.asm', '20AB', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '20AE', 'push ds'),
    ('seg_06E8_03.asm', '20AF', 'push di'),
    ('seg_06E8_03.asm', '20B0', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '20B5', 'lea di, [bp - 0x11a]'),
    ('seg_06E8_03.asm', '20B9', 'push ss'),
    ('seg_06E8_03.asm', '20BA', 'push di'),
    ('seg_06E8_03.asm', '20BB', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '20BE', 'cwde'),
    ('seg_06E8_03.asm', '20BF', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '20C2', 'add di, ax'),
    ('seg_06E8_03.asm', '20C4', 'mov al, byte ptr es:[di + 0x12]'),
    ('seg_06E8_03.asm', '20C8', 'xor ah, ah'),
    ('seg_06E8_03.asm', '20CA', 'xor dx, dx'),
    ('seg_06E8_03.asm', '20CC', 'push dx'),
    ('seg_06E8_03.asm', '20CD', 'push ax'),
    ('seg_06E8_03.asm', '20CE', 'call far 232A:07C9'),
    ('seg_06E8_03.asm', '20D3', 'push 0x10'),
    ('seg_06E8_03.asm', '20D5', 'mov al, byte ptr [bp - 2]'),
    ('seg_06E8_03.asm', '20D8', 'cwde'),
    ('seg_06E8_03.asm', '20D9', 'mov di, ax'),
    ('seg_06E8_03.asm', '20DB', 'mov al, byte ptr [di + 0x358]'),
    ('seg_06E8_03.asm', '20DF', 'push ax'),
    ('seg_06E8_03.asm', '20E0', 'mov di, 0xdd5c'),
    ('seg_06E8_03.asm', '20E3', 'push ds'),
    ('seg_06E8_03.asm', '20E4', 'push di'),
    ('seg_06E8_03.asm', '20E5', 'call far 232A:0283'),
    ('seg_06E8_03.asm', '20EA', 'cmp byte ptr [bp - 2], 1'),
    ('seg_06E8_03.asm', '20EE', 'je 0x20f3'),
    ('seg_06E8_03.asm', '20F0', 'jmp 0x2013'),
    ('seg_06E8_03.asm', '20F3', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '20F6', 'add di, 0x14'),
    ('seg_06E8_03.asm', '20FA', 'push es'),
    ('seg_06E8_03.asm', '20FB', 'push di'),
    ('seg_06E8_03.asm', '20FC', 'push 7'),
    ('seg_06E8_03.asm', '20FE', 'push bp'),
    ('seg_06E8_03.asm', '20FF', 'call 0x1d94'),
    ('seg_06E8_03.asm', '2102', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '2105', 'add di, 0x18'),
    ('seg_06E8_03.asm', '2109', 'push es'),
    ('seg_06E8_03.asm', '210A', 'push di'),
    ('seg_06E8_03.asm', '210B', 'push 0xa'),
    ('seg_06E8_03.asm', '210D', 'push bp'),
    ('seg_06E8_03.asm', '210E', 'call 0x1d94'),
    ('seg_06E8_03.asm', '2111', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '2114', 'add di, 0x1c'),
    ('seg_06E8_03.asm', '2118', 'push es'),
    ('seg_06E8_03.asm', '2119', 'push di'),
    ('seg_06E8_03.asm', '211A', 'lea di, [bp - 0xa]'),
    ('seg_06E8_03.asm', '211D', 'push ss'),
    ('seg_06E8_03.asm', '211E', 'push di'),
    ('seg_06E8_03.asm', '211F', 'push 6'),
    ('seg_06E8_03.asm', '2121', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '2126', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '2129', 'add di, 0x22'),
    ('seg_06E8_03.asm', '212D', 'push es'),
    ('seg_06E8_03.asm', '212E', 'push di'),
    ('seg_06E8_03.asm', '212F', 'lea di, [bp - 0x10]'),
    ('seg_06E8_03.asm', '2132', 'push ss'),
    ('seg_06E8_03.asm', '2133', 'push di'),
    ('seg_06E8_03.asm', '2134', 'push 6'),
    ('seg_06E8_03.asm', '2136', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '213B', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '213E', 'add di, 0x28'),
    ('seg_06E8_03.asm', '2142', 'push es'),
    ('seg_06E8_03.asm', '2143', 'push di'),
    ('seg_06E8_03.asm', '2144', 'lea di, [bp - 0x16]'),
    ('seg_06E8_03.asm', '2147', 'push ss'),
    ('seg_06E8_03.asm', '2148', 'push di'),
    ('seg_06E8_03.asm', '2149', 'push 6'),
    ('seg_06E8_03.asm', '214B', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '2150', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '2153', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_06E8_03.asm', '2157', 'les di, ptr [0xd7c2]'),
    ('seg_06E8_03.asm', '215B', 'add di, ax'),
    ('seg_06E8_03.asm', '215D', 'add di, 0xffc2'),
    ('seg_06E8_03.asm', '2161', 'push es'),
    ('seg_06E8_03.asm', '2162', 'push di'),
    ('seg_06E8_03.asm', '2163', 'call 0x1d4f'),
    ('seg_06E8_03.asm', '2166', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '2169', 'call far 1B55:0E7A'),
    ('seg_06E8_03.asm', '216E', 'or al, al'),
    ('seg_06E8_03.asm', '2170', 'je 0x2197'),
    ('seg_06E8_03.asm', '2172', 'push word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '2175', 'mov al, byte ptr [0xdcba]'),
    ('seg_06E8_03.asm', '2178', 'xor ah, ah'),
    ('seg_06E8_03.asm', '217A', 'cmp ax, word ptr [bp + 6]'),
    ('seg_06E8_03.asm', '217D', 'mov al, 0'),
    ('seg_06E8_03.asm', '217F', 'je 0x2182'),
    ('seg_06E8_03.asm', '2181', 'inc ax'),
    ('seg_06E8_03.asm', '2182', 'xor ah, ah'),
    ('seg_06E8_03.asm', '2184', 'inc ax'),
    ('seg_06E8_03.asm', '2185', 'imul ax, ax, 0x28'),
    ('seg_06E8_03.asm', '2188', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_03.asm', '218C', 'add di, ax'),
    ('seg_06E8_03.asm', '218E', 'add di, 0x30'),
    ('seg_06E8_03.asm', '2192', 'push es'),
    ('seg_06E8_03.asm', '2193', 'push di'),
    ('seg_06E8_03.asm', '2194', 'call 0x1d4f'),
    ('seg_06E8_03.asm', '2197', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '219A', 'add di, 0x1c'),
    ('seg_06E8_03.asm', '219E', 'push es'),
    ('seg_06E8_03.asm', '219F', 'push di'),
    ('seg_06E8_03.asm', '21A0', 'push 0x13'),
    ('seg_06E8_03.asm', '21A2', 'push bp'),
    ('seg_06E8_03.asm', '21A3', 'call 0x1e05'),
    ('seg_06E8_03.asm', '21A6', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '21A9', 'add di, 0x22'),
    ('seg_06E8_03.asm', '21AD', 'push es'),
    ('seg_06E8_03.asm', '21AE', 'push di'),
    ('seg_06E8_03.asm', '21AF', 'push 0x14'),
    ('seg_06E8_03.asm', '21B1', 'push bp'),
    ('seg_06E8_03.asm', '21B2', 'call 0x1e05'),
    ('seg_06E8_03.asm', '21B5', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '21B8', 'add di, 0x28'),
    ('seg_06E8_03.asm', '21BC', 'push es'),
    ('seg_06E8_03.asm', '21BD', 'push di'),
    ('seg_06E8_03.asm', '21BE', 'push 0x15'),
    ('seg_06E8_03.asm', '21C0', 'push bp'),
    ('seg_06E8_03.asm', '21C1', 'call 0x1e05'),
    ('seg_06E8_03.asm', '21C4', 'lea di, [bp - 0xa]'),
    ('seg_06E8_03.asm', '21C7', 'push ss'),
    ('seg_06E8_03.asm', '21C8', 'push di'),
    ('seg_06E8_03.asm', '21C9', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '21CC', 'add di, 0x1c'),
    ('seg_06E8_03.asm', '21D0', 'push es'),
    ('seg_06E8_03.asm', '21D1', 'push di'),
    ('seg_06E8_03.asm', '21D2', 'push 6'),
    ('seg_06E8_03.asm', '21D4', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '21D9', 'lea di, [bp - 0x10]'),
    ('seg_06E8_03.asm', '21DC', 'push ss'),
    ('seg_06E8_03.asm', '21DD', 'push di'),
    ('seg_06E8_03.asm', '21DE', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '21E1', 'add di, 0x22'),
    ('seg_06E8_03.asm', '21E5', 'push es'),
    ('seg_06E8_03.asm', '21E6', 'push di'),
    ('seg_06E8_03.asm', '21E7', 'push 6'),
    ('seg_06E8_03.asm', '21E9', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '21EE', 'lea di, [bp - 0x16]'),
    ('seg_06E8_03.asm', '21F1', 'push ss'),
    ('seg_06E8_03.asm', '21F2', 'push di'),
    ('seg_06E8_03.asm', '21F3', 'les di, ptr [bp - 0x1a]'),
    ('seg_06E8_03.asm', '21F6', 'add di, 0x28'),
    ('seg_06E8_03.asm', '21FA', 'push es'),
    ('seg_06E8_03.asm', '21FB', 'push di'),
    ('seg_06E8_03.asm', '21FC', 'push 6'),
    ('seg_06E8_03.asm', '21FE', 'call far 26C9:0A12'),
    ('seg_06E8_03.asm', '2203', 'leave'),
    ('seg_06E8_03.asm', '2204', 'retf 2'),
    ('seg_1B55_10.asm', '6447', 'enter 8, 0'),
    ('seg_1B55_10.asm', '644B', 'imul ax, word ptr [bp + 0xc], 0x2e'),
    ('seg_1B55_10.asm', '644F', 'les di, ptr [0xdcc0]'),
    ('seg_1B55_10.asm', '6453', 'add di, ax'),
    ('seg_1B55_10.asm', '6455', 'add di, 0xffd2'),
    ('seg_1B55_10.asm', '6459', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_10.asm', '645C', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_10.asm', '645F', 'imul ax, word ptr [bp + 0xe], 0xf'),
    ('seg_1B55_10.asm', '6463', 'les di, ptr [0xd7be]'),
    ('seg_1B55_10.asm', '6467', 'add di, ax'),
    ('seg_1B55_10.asm', '6469', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_10.asm', '646C', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_10.asm', '646F', 'mov ax, word ptr es:[di]'),
    ('seg_1B55_10.asm', '6472', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '6475', 'cmp ax, word ptr es:[di + 0x2a]'),
    ('seg_1B55_10.asm', '6479', 'jbe 0x648d'),
    ('seg_1B55_10.asm', '647B', 'add di, 0x28'),
    ('seg_1B55_10.asm', '647F', 'push es'),
    ('seg_1B55_10.asm', '6480', 'push di'),
    ('seg_1B55_10.asm', '6481', 'push word ptr [bp + 0xe]'),
    ('seg_1B55_10.asm', '6484', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '6487', 'push word ptr es:[di]'),
    ('seg_1B55_10.asm', '648A', 'call 0x6308'),
    ('seg_1B55_10.asm', '648D', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_1B55_10.asm', '6491', 'je 0x64a3'),
    ('seg_1B55_10.asm', '6493', 'push word ptr [bp + 0xe]'),
    ('seg_1B55_10.asm', '6496', 'push word ptr [bp + 0xc]'),
    ('seg_1B55_10.asm', '6499', 'push word ptr [bp + 8]'),
    ('seg_1B55_10.asm', '649C', 'push word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '649F', 'push cs'),
    ('seg_1B55_10.asm', '64A0', 'call 0x6350'),
    ('seg_1B55_10.asm', '64A3', 'mov ax, word ptr [bp + 0xe]'),
    ('seg_1B55_10.asm', '64A6', 'shl ax, 3'),
    ('seg_1B55_10.asm', '64A9', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_10.asm', '64AD', 'add di, ax'),
    ('seg_1B55_10.asm', '64AF', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_10.asm', '64B4', 'jne 0x64b8'),
    ('seg_1B55_10.asm', '64B6', 'jmp 0x6503'),
    ('seg_1B55_10.asm', '64B8', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '64BB', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_10.asm', '64BF', 'xor ah, ah'),
    ('seg_1B55_10.asm', '64C1', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '64C4', 'cmp ax, word ptr es:[di + 0x1e]'),
    ('seg_1B55_10.asm', '64C8', 'jbe 0x64e0'),
    ('seg_1B55_10.asm', '64CA', 'add di, 0x1c'),
    ('seg_1B55_10.asm', '64CE', 'push es'),
    ('seg_1B55_10.asm', '64CF', 'push di'),
    ('seg_1B55_10.asm', '64D0', 'push word ptr [bp + 0xe]'),
    ('seg_1B55_10.asm', '64D3', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '64D6', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_10.asm', '64DA', 'xor ah, ah'),
    ('seg_1B55_10.asm', '64DC', 'push ax'),
    ('seg_1B55_10.asm', '64DD', 'call 0x6308'),
    ('seg_1B55_10.asm', '64E0', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '64E3', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1B55_10.asm', '64E7', 'les di, ptr [bp - 4]'),
    ('seg_1B55_10.asm', '64EA', 'cmp ax, word ptr es:[di + 0x24]'),
    ('seg_1B55_10.asm', '64EE', 'jbe 0x6503'),
    ('seg_1B55_10.asm', '64F0', 'add di, 0x22'),
    ('seg_1B55_10.asm', '64F4', 'push es'),
    ('seg_1B55_10.asm', '64F5', 'push di'),
    ('seg_1B55_10.asm', '64F6', 'push word ptr [bp + 0xe]'),
    ('seg_1B55_10.asm', '64F9', 'les di, ptr [bp - 8]'),
    ('seg_1B55_10.asm', '64FC', 'push word ptr es:[di + 2]'),
    ('seg_1B55_10.asm', '6500', 'call 0x6308'),
    ('seg_1B55_10.asm', '6503', 'leave'),
    ('seg_1B55_10.asm', '6504', 'retf 0xa'),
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
HISTORY_AT, HISTORY_SIZE = 'DCC0', 46           # 1EA0 ... 1EA6: [DS:DCC0] + 46 (club - 1) - 0x2E
DIVISIONS = 5                                   # 1F38: the titles loop runs the index 0 ... 4
NAMES_AT = 6                                    # F03 R05: DS:DCE6 holds the division names, the league file's bytes from 6 (7 strings of 16)
TITLES, CUPS, POINTS, GOALS, FORM, WIN, DEFEAT = 0, 5, 9, 0xA, 0xC, 0x14, 0x18        # the record's bytes the routine reads (1F13, 1F62, 1FCC, 1FF2, 2025 ..., 20FB, 2118)
RECORDS = (0x1C, 0x22, 0x28)                    # the three best-player records: the season's goals, the club's goals, the club's games (F191, F213)
TITLE_ROW, TITLE_NAME_COL, TITLE_END_COL = 4, 26, 46                # 1EF1 ... 1F33
CUP_ROWS, CUP_COLS = (3, 4), (74, 69)           # 1F71, 1F53 ...: the rows; DS:0356, 0357 (a cup's runner-up count stands in the second box, its wins in the first)
POINTS_ROW, GOALS_ROW, BEST_COL = 11, 12, 51    # 1FDB, 2001; 1FDD: 0x33
FORM_ROW, FORM_COLS = 13, (51, 57)              # 2034 ...: four rows from 0xD; DS:0358, 0359
CLUB_ROW, CLUB_COL = 14, 63                     # 1F41: 0EE3(club, 0xE, 0x3F)
HISTORY_ROWS, HISTORY_COL, SCORE_COL = (7, 10), 61, 56      # 20FC, 210B: 1D94 with 7 and 0xA; 1DAE, 1DF8: 0x3D and 0x38
PLAYER_ROWS, PLAYER_NAME_COL, PLAYER_NAME_LAST, PLAYER_VALUE_COL = (19, 20, 21), 49, 61, 66       # 21A0, 21AF, 21BE: 0x13, 0x14, 0x15; 1E62, 1E88: 0x31 and 0x42; the name's cells end before the box's rule at 62
SURNAME = 10                                    # 44DC cuts a surname at 10 letters (F212)
FIELD = 15                                      # 0EE3: 15 cells
FIRST_LIST = 22                                 # the browser's left list is columns 1 ... 21
WIDTH = 3                                       # the cells a number is read from: its last cell and the two before
HUMAN_LISTS = (0x58, 0x80)                      # 2188 ... 218E: [DS:D7D2] + 0x28 (x + 1) + 0x30, x = 0 for the first human club, 1 for the other
SQUAD_SLOTS = 20                                # 1D8A: the slots 1 ... 20 of a squad list
View = collections.namedtuple('View', 'names club titles cups points goals form win defeat players')
GLYPHS = T234.GLYPHS


def pstr(data, at):
    return data[at + 1:at + 1 + data[at]].decode('latin1')


def division_names(data):
    """The league file's division names (DS:DCE6, 16 bytes each): the five the screen lists."""
    return tuple(pstr(data, NAMES_AT + 16 * i) for i in range(DIVISIONS))


def stored(addr):
    return T234.stored(addr)


def frame():
    """1EB0 ... 1EC9: DS:72DE decoded, DS:6322 over it (the cells that are not blank are written)."""
    cv = T221.Canvas(stored(0x72DE))
    for r, line in enumerate(stored(0x6322), 1):
        for c, ch in enumerate(line, 1):
            if ch != ' ':
                cv.left(r, c, ch)
    return cv


def draw_history(cv, row, entry):
    """1D94: nothing for an empty record; else the club's name over the dashed field and the score (1542: its low nibble ending on the column, its high nibble two cells after)."""
    if entry is None:
        return
    name, byte = entry
    T227.field(cv, row, HISTORY_COL, name)
    cv.right(row, SCORE_COL, str(byte & 15))
    cv.left(row, SCORE_COL + 2, str(byte >> 4))


def draw(view):
    """The routine's drawing: the frame, then the values over it."""
    cv = frame()
    for i, name in enumerate(view.names):
        cv.left(TITLE_ROW + i, TITLE_NAME_COL, name)
        cv.right(TITLE_ROW + i, TITLE_END_COL, str(view.titles[i]))
    T227.field(cv, CLUB_ROW, CLUB_COL, view.club)
    for j, col in enumerate(CUP_COLS):
        for k, row in enumerate(CUP_ROWS):
            cv.right(row, col, str(view.cups[2 * k + j]))
    cv.right(POINTS_ROW, BEST_COL, str(view.points))
    cv.right(GOALS_ROW, BEST_COL, str(view.goals))
    for k in range(4):
        for j, col in enumerate(FORM_COLS):
            cv.right(FORM_ROW + k, col, str(view.form[2 * k + j]))
    draw_history(cv, HISTORY_ROWS[0], view.win)
    draw_history(cv, HISTORY_ROWS[1], view.defeat)
    for row, player in zip(PLAYER_ROWS, view.players):
        if player is not None:
            cv.left(row, PLAYER_NAME_COL, player[0])
            cv.right(row, PLAYER_VALUE_COL, str(player[1]))
    return cv.lines()


def region(lines):
    """The cells of the routine's part of the screen: the columns 22 ... 80 of every row, blanks at the end of a row not counted."""
    return [line.ljust(SCREEN_COLS)[FIRST_LIST - 1:].rstrip() for line in lines]


# ---------------------------------------------------------------- the reading

def number(line, last):
    """The number whose last cell is `last` (right-aligned: 0283), None when the cells hold something else."""
    text = T234.cells(line, last - WIDTH + 1, last).strip()
    return int(text) if text.isdigit() else None


def read_history(line):
    """The record win or defeat of a row: (the club's name, the score byte) or None when the cells are blank; False when they are not a record."""
    low, high = T234.cells(line, SCORE_COL - 1, SCORE_COL).strip(), T234.cells(line, SCORE_COL + 2, SCORE_COL + 3).strip()
    field = T234.cells(line, HISTORY_COL, HISTORY_COL + FIELD - 1)
    if not (low or high or field.strip()):
        return None
    name = field.rstrip().rstrip('-').rstrip()
    if not (low.isdigit() and high.isdigit() and name) or int(low) > 15 or int(high) > 15:
        return False
    return name, int(high) << 4 | int(low)


def read_player(line):
    """The player row: (the text, the number) or None when blank, False when the cells are something else."""
    text, value = T234.cells(line, PLAYER_NAME_COL, PLAYER_NAME_LAST).strip(), number(line, PLAYER_VALUE_COL)
    if not text and T234.cells(line, PLAYER_VALUE_COL - WIDTH + 1, PLAYER_VALUE_COL).strip() == '':
        return None
    return (text, value) if text and value is not None else False


def read(text):
    """The values of a screen read off its cells: a View, or None when a cell holds something the routine does not draw there."""
    lines = text.split('\n')
    if len(lines) != SCREEN_ROWS:
        return None
    row = lambda r: lines[r - 1]
    names = tuple(T234.cells(row(TITLE_ROW + i), TITLE_NAME_COL, TITLE_END_COL - WIDTH - 1).rstrip() for i in range(DIVISIONS))
    titles = tuple(number(row(TITLE_ROW + i), TITLE_END_COL) for i in range(DIVISIONS))
    cups = tuple(number(row(CUP_ROWS[k]), CUP_COLS[j]) for k in range(2) for j in range(2))
    points, goals = number(row(POINTS_ROW), BEST_COL), number(row(GOALS_ROW), BEST_COL)
    form = tuple(number(row(FORM_ROW + k), FORM_COLS[j]) for k in range(4) for j in range(2))
    club = T234.cells(row(CLUB_ROW), CLUB_COL, CLUB_COL + FIELD - 1).rstrip().rstrip('-').rstrip()
    win, defeat = (read_history(row(r)) for r in HISTORY_ROWS)
    players = tuple(read_player(row(r)) for r in PLAYER_ROWS)
    values = titles + cups + form + (points, goals)
    if None in values or False in (win, defeat) + players:
        return None
    return View(names, club, titles, cups, points, goals, form, win, defeat, players)


def drawn_exactly(text):
    """The screen is the routine's drawing of the values it shows."""
    view = read(text)
    return view is not None and region(draw(view)) == region(text.split('\n'))


def corpus_screens():
    """({the screen text: [the first record, the number of records]}) of the committed HISTORY + STATS screens."""
    seen = {}
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'HISTORY + STATS' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != SCREEN_ROWS or 'HISTORY + STATS' not in lines[15] or 'Esc-exit' not in lines[24]:
            continue
        key = '\n'.join(l.rstrip() for l in lines)
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
    return seen


# ---------------------------------------------------------------- the saved games

OFF = T216.T189.OFF
BLOCKS = {'history': OFF['[DS:DCC0]'], 'clubs': OFF['[DS:D7C2]'], 'players8': OFF['[DS:D7BA]'], 'players15': OFF['[DS:D7BE]'], 'initials': OFF['[DS:D7AA]'], 'game': OFF['[DS:D7D2]'], 'humans': OFF['DS:DCBA']}
CLUB_RECORD = 62                                # F03 R28: the club's record, its squad list the words 0 ... 19


def u16(data, at):
    return data[at] | data[at + 1] << 8


def history_record(img, club):
    at = BLOCKS['history'] + HISTORY_SIZE * (club - 1)
    return bytearray(img[at:at + HISTORY_SIZE])


def squad(img, club):
    """1D4F: the ids of the 20 slots of a club's squad list, the empty slots skipped (1D67)."""
    base = BLOCKS['clubs'] + CLUB_RECORD * (club - 1)
    return [pid for pid in (u16(img, base + 2 * k) for k in range(SQUAD_SLOTS)) if pid]


def is_human(img, club):
    """1B55:0E7A: 1 exactly when the club is one of the two human clubs (DS:DCBA, DS:DCBB)."""
    return club in (img[BLOCKS['humans']], img[BLOCKS['humans'] + 1])


def second_squad(img, club):
    """2172 ... 2194: for a human club the list at [DS:D7D2] + 0x58 (the first human club) or + 0x80 (the other)."""
    if not is_human(img, club):
        return []
    at = BLOCKS['game'] + HUMAN_LISTS[0 if img[BLOCKS['humans']] == club else 1]
    return [pid for pid in (u16(img, at + 2 * k) for k in range(SQUAD_SLOTS)) if pid]


def put(record, at, img, pid, value):
    """6308: the entry's id, its value, its name class (the initial: [DS:D7AA] + id) and its position (the player's byte +7)."""
    record[at:at + 6] = struct.pack('<HH', pid, value) + bytes([img[BLOCKS['initials'] + pid], img[BLOCKS['players8'] + 8 * pid + 7]])


def offer(record, img, pid, keepers=False, swap=False, strict=True):
    """1B55:6447 on the record: the games (the 15-byte word +0) for the entry 0x28; then, for a player whose position byte +7 is not 0, the season's goals (byte +5) for 0x1C and the club's goals (word +2) for 0x22. A value takes an entry only when it is above the entry's."""
    w8, w15 = BLOCKS['players8'] + 8 * pid, BLOCKS['players15'] + 15 * pid
    games, goals = u16(img, w15), u16(img, w15 + 2)
    if swap:
        games, goals = goals, games
    above = (lambda a, b: a > b) if strict else (lambda a, b: a >= b)
    if above(games, u16(record, 0x2A)):
        put(record, 0x28, img, pid, games)
    if img[w8 + 7] == 0 and not keepers:
        return
    if above(img[w15 + 5], u16(record, 0x1E)):
        put(record, 0x1C, img, pid, img[w15 + 5])
    if above(goals, u16(record, 0x24)):
        put(record, 0x22, img, pid, goals)


def entry_name(league, record, at):
    return chr(record[at + 4]) + ' ' + league.surname(u16(record, at))[:SURNAME]


def view_of(img, league, club, squads=True, **reading):
    """1E98: the club's history record with the squad offered to it (1D4F: the club's squad, and a human club's second list; the routine saves the three entries first and puts them back after the drawing), as the screen shows it."""
    record = history_record(img, club)
    if squads:
        for pid in squad(img, club) + second_squad(img, club):
            offer(record, img, pid, **reading)

    def history(at):
        return (league.club_name(record[at]), record[at + 2]) if record[at] else None

    players = tuple((entry_name(league, record, at), u16(record, at + 2)) if u16(record, at + 2) else None for at in RECORDS)
    return View(division_names(league.data), league.club_name(club), tuple(record[TITLES:TITLES + DIVISIONS]), tuple(record[CUPS:CUPS + 4]), record[POINTS], u16(record, GOALS),
                tuple(record[FORM:FORM + 8]), history(WIN), history(DEFEAT), players)


def locate(view, states_, league, **reading):
    """[(the saved game's name, the club)] whose view, with the squads offered, is the screen's."""
    return [(name, club) for name, im, _ in states_ for club in range(1, 177) if view_of(im.img, league, club, **reading) == view]


def league_file():
    path = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
    return WORLD.League(path.read_bytes()) if path.exists() else None


CONTROLS = {
    'a goalkeeper takes the scorer rows': dict(keepers=True),
    'the squad is not offered': dict(squads=False),
    'the games and the goals exchanged': dict(swap=True),
}


def survey(states_):
    """Counts over every club of every saved game: the stored records against the rules of 6447 and the form."""
    c = collections.Counter()
    for _, im, _ in states_:
        img = im.img
        for club in range(1, 177):
            record = history_record(img, club)
            c['clubs'] += 1
            for at in RECORDS:
                if u16(record, at + 2):
                    c[f'entries {at:#x}'] += 1
                    c[f'keepers {at:#x}'] += record[at + 5] == 0
            for k in range(4):
                c['form pairs'] += 1
                c['best below now'] += record[FORM + 2 * k] < record[FORM + 2 * k + 1]
            for at, kind in ((WIN, 'win'), (DEFEAT, 'defeat')):
                if record[at]:
                    low, high = record[at + 2] & 15, record[at + 2] >> 4
                    c[kind] += 1
                    c[f'{kind} not ordered'] += (low <= high) if kind == 'win' else (low >= high)
            c['second squads'] += len(second_squad(img, club))
            c['human clubs'] += is_human(img, club)
    return {k: v for k, v in sorted(c.items()) if v or k.endswith('not ordered') or k.startswith('keepers')}


def invariants(screens):
    """(the counts, the failures) of the committed screens: each is the routine's drawing of the values it shows."""
    c, bad = collections.Counter(), []
    for text, (first, records) in screens.items():
        c['screens'] += 1
        c['records'] += records
        if not drawn_exactly(text):
            bad.append(first)
            continue
        view = read(text)
        c['season row blank'] += view.players[0] is None
        c['total row shown'] += view.players[1] is not None
        c['games row shown'] += view.players[2] is not None
        c['record win and defeat blank'] += view.win is None and view.defeat is None
        c['titles, cups and form all 0'] += not any(view.titles + view.cups + view.form + (view.points, view.goals))
    return dict(c), bad


def state_counts(screens):
    """(the counts, the contradictions) of the committed screens against the saved games and the league file; ({}, []) without them."""
    states_, league = T234.states(), league_file()
    if not states_ or league is None:
        return {}, []
    bad, found = [], []
    for text in screens:
        hits = locate(read(text), states_, league)
        if len(hits) == 1:
            found.append(hits[0])
        else:
            bad.append(('located in', len(hits)))
    refused = {}
    for label, reading in CONTROLS.items():
        refused[label] = sum(len(locate(read(text), states_, league, **reading)) != 1 for text in screens)
        if not refused[label]:
            bad.append(('control not refused', label))
    counts = survey(states_)
    for key in ('keepers 0x1c', 'keepers 0x22', 'best below now', 'win not ordered', 'defeat not ordered'):
        if counts.get(key):
            bad.append((key, counts[key]))
    return {'screens located once': len(found), 'saved games': len({name for name, _ in found}), 'clubs': len({club for _, club in found}), 'controls refused': refused, 'survey': counts}, bad


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T235 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T235 listing ok: {len(CITED)} cited instructions, the {len(TABLE_SHAS)} tables')
    screens = corpus_screens()
    counts, bad = invariants(screens)
    if bad or not counts:
        raise SystemExit(f'T235 FAILED: the committed screens contradict the rules: {bad[:5]} ({len(bad)})')
    print(f'T235 screens ok: {counts["screens"]} distinct screens of {counts["records"]} records, every one drawn exactly by the routine from the values it shows; {counts}')
    state, bad = state_counts(screens)
    if bad:
        raise SystemExit(f'T235 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T235 states ok: {state}')
    else:
        print('T235 states skipped: no saved games or league file under .cache')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T235 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T235 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games and the league file under .cache')
        RECORD.write_text(json.dumps({'task': 'T235', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
