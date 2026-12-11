#!/usr/bin/env python3
"""T227: the main screen's left panel (0006:1197, drawn after the week's menu at 0006:15A3): the club, the manager, the money, the place, the season, the next opponent, the competition and the venue, against the committed screens and the saved games (F224).

    python3 runs/T227/check.py --check       the listing and the tables (committed); the committed screens: every panel is the panel the routine draws from the values it shows; then, with .cache, the saved games: the panel of each saved game is the committed panel that shows its money
    python3 runs/T227/check.py --record      write panel-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F224 cites are present (the routine, the comma formatter 1B55:0F95, the year 1B55:00C1, the club field 1B55:0EE3, the competition label 1B55:142B with its round names 1B55:1334, the test of the opponent 1B55:40DF);
   the stored screen DS:69C4 and the tables DS:A26A (the class of each game week), DS:8826 (the round labels), DS:0F30 (the kinds' names), DS:A244 (the venues) are the bytes F224 reads, and the strings of the code segment are its text.
2. The screens (committed step records, 80 x 25 text): each distinct left panel (rows 1 ... 23, columns 1 ... 19) of the 1,024 records that show it is read into its values (the club, the manager, the money, the place, the season, the competition and, when there is one, the opponent) and drawn again;
   a panel is explained when the drawing is the panel, cell for cell; the competition label is one `142B` gives for some game week and kind.
3. The states (private, .cache/saves; rule 14): each saved game of the sequence draws its panel from the human club's record, the manager's entry, the money, the calendar entry of the next week and the opponent's record, and the drawing is the committed panel that shows its money;
   the names of the clubs and of the leagues, which the saves do not hold, are read from the screens and must be one to one; the competition labels of every club's calendar number the league matches from #1; each of six changed readings (the week of the label, the week of the opponent, the place, the opponent's league, the opponent's manager, the venues) fails on the same data.
Records hold counts (rule 13, 14); the names of the clubs and of the managers are on the screens, not in the record.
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


T225 = _load(225)
T224 = T225.T224
T223 = T224.T223
T221 = T223.T221
T216 = T225.T216
T215 = T223.T215
DS = T216.DS
CODE = T216.CODE
RECORD = HERE / 'panel-r0001.json'
TABLE_SHAS = {      # (address, length): sha256 of the data segment's bytes
    (0x69C4, 291): '62fc1c2453c0f4045e290c7dc45c54a1e280af544b8c7e9998c62b586a9af874',      # the stored screen of the left panel
    (0xA26A, 59): '8f73cee8a35bcc6ce979ec71e19d5ebe1207af09855c091b2b53f6c909e84232',      # the competition class of each game week
    (0x8826, 472): '16bcf1f5f43144acf826517512f8702ca09a06019c8ca402b64212fd1a888220',      # the round labels of the game weeks
    (0xF30, 176): 'f9394af474bbe1bf0d67f22fd09633ebaeeb006ead21b6660b6d4bc1c108ef4c',      # the names of the eleven match kinds
    (0xA244, 24): 'dae3c73a2434e7d5ffcf7964a69e11eaf03ad09128156a580e8aae1abce9ed9b',      # away, home, neutral
    (0xF10, 16): '110920ad75843cd7e8bdec4d3f47b09192c88f913dbb126063a59fc7db227785',      # the dashed field of 15 cells
}
STRINGS = [   # (file, address, the text): the strings of the code segment, a length byte and its letters
    ('seg_0006_02.asm', '1195', '/'),
    ('seg_1B55_01.asm', '00BF', '0'),
    ('seg_1B55_02.asm', '1429', ' '),
    ('seg_1B55_02.asm', '12F8', 'QF L#1'),
    ('seg_1B55_02.asm', '12FF', 'QF L#2'),
    ('seg_1B55_02.asm', '1306', 'SF L#1'),
    ('seg_1B55_02.asm', '130D', 'SF L#2'),
    ('seg_1B55_02.asm', '1314', 'Final'),
    ('seg_1B55_02.asm', '131A', 'Final L#1'),
    ('seg_1B55_02.asm', '1324', 'Final L#2'),
    ('seg_1B55_02.asm', '132E', 'Group'),
]
CITED = [   # (file, address, the listing's text)
    ('seg_0006_02.asm', '1197', 'enter 0x206, 0'),
    ('seg_0006_02.asm', '119B', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '119F', 'mov word ptr [bp - 6], di'),
    ('seg_0006_02.asm', '11A2', 'mov word ptr [bp - 4], es'),
    ('seg_0006_02.asm', '11A5', 'mov di, 0x69c4'),
    ('seg_0006_02.asm', '11A8', 'push ds'),
    ('seg_0006_02.asm', '11A9', 'push di'),
    ('seg_0006_02.asm', '11AA', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '11AD', 'push ds'),
    ('seg_0006_02.asm', '11AE', 'push di'),
    ('seg_0006_02.asm', '11AF', 'call far 232A:052F'),
    ('seg_0006_02.asm', '11B4', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '11B7', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '11BB', 'xor ah, ah'),
    ('seg_0006_02.asm', '11BD', 'mov di, ax'),
    ('seg_0006_02.asm', '11BF', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0006_02.asm', '11C3', 'xor ah, ah'),
    ('seg_0006_02.asm', '11C5', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_02.asm', '11C8', 'push 7'),
    ('seg_0006_02.asm', '11CA', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '11CD', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '11D1', 'xor ah, ah'),
    ('seg_0006_02.asm', '11D3', 'shl ax, 1'),
    ('seg_0006_02.asm', '11D5', 'add di, ax'),
    ('seg_0006_02.asm', '11D7', 'imul ax, word ptr es:[di + 3], 0xb'),
    ('seg_0006_02.asm', '11DC', 'les di, ptr [0xdccc]'),
    ('seg_0006_02.asm', '11E0', 'add di, ax'),
    ('seg_0006_02.asm', '11E2', 'push es'),
    ('seg_0006_02.asm', '11E3', 'push di'),
    ('seg_0006_02.asm', '11E4', 'push 5'),
    ('seg_0006_02.asm', '11E6', 'push 3'),
    ('seg_0006_02.asm', '11E8', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '11EB', 'push ds'),
    ('seg_0006_02.asm', '11EC', 'push di'),
    ('seg_0006_02.asm', '11ED', 'call far 232A:041B'),
    ('seg_0006_02.asm', '11F2', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '11F5', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '11F9', 'xor ah, ah'),
    ('seg_0006_02.asm', '11FB', 'mov di, ax'),
    ('seg_0006_02.asm', '11FD', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_0006_02.asm', '1202', 'jne 0x1207'),
    ('seg_0006_02.asm', '1204', 'jmp 0x1449'),
    ('seg_0006_02.asm', '1207', 'lea di, [bp - 0x106]'),
    ('seg_0006_02.asm', '120B', 'push ss'),
    ('seg_0006_02.asm', '120C', 'push di'),
    ('seg_0006_02.asm', '120D', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '1210', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '1214', 'xor ah, ah'),
    ('seg_0006_02.asm', '1216', 'imul ax, ax, 0x5e'),
    ('seg_0006_02.asm', '1219', 'les di, ptr [0xdcc4]'),
    ('seg_0006_02.asm', '121D', 'add di, ax'),
    ('seg_0006_02.asm', '121F', 'push word ptr es:[di - 0xa]'),
    ('seg_0006_02.asm', '1223', 'push word ptr es:[di - 0xc]'),
    ('seg_0006_02.asm', '1227', 'call far 1B55:0F95'),
    ('seg_0006_02.asm', '122C', 'push 7'),
    ('seg_0006_02.asm', '122E', 'push 3'),
    ('seg_0006_02.asm', '1230', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '1233', 'push ds'),
    ('seg_0006_02.asm', '1234', 'push di'),
    ('seg_0006_02.asm', '1235', 'call far 232A:039D'),
    ('seg_0006_02.asm', '123A', 'push word ptr [bp - 2]'),
    ('seg_0006_02.asm', '123D', 'push 3'),
    ('seg_0006_02.asm', '123F', 'push 3'),
    ('seg_0006_02.asm', '1241', 'call far 1B55:0EE3'),
    ('seg_0006_02.asm', '1246', 'lea di, [bp - 0x106]'),
    ('seg_0006_02.asm', '124A', 'push ss'),
    ('seg_0006_02.asm', '124B', 'push di'),
    ('seg_0006_02.asm', '124C', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_0006_02.asm', '1250', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '1254', 'add di, ax'),
    ('seg_0006_02.asm', '1256', 'mov al, byte ptr es:[di - 8]'),
    ('seg_0006_02.asm', '125A', 'xor ah, ah'),
    ('seg_0006_02.asm', '125C', 'xor dx, dx'),
    ('seg_0006_02.asm', '125E', 'push dx'),
    ('seg_0006_02.asm', '125F', 'push ax'),
    ('seg_0006_02.asm', '1260', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '1265', 'push 8'),
    ('seg_0006_02.asm', '1267', 'push 0x11'),
    ('seg_0006_02.asm', '1269', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '126C', 'push ds'),
    ('seg_0006_02.asm', '126D', 'push di'),
    ('seg_0006_02.asm', '126E', 'call far 232A:0283'),
    ('seg_0006_02.asm', '1273', 'push 0xb'),
    ('seg_0006_02.asm', '1275', 'lea di, [bp - 0x106]'),
    ('seg_0006_02.asm', '1279', 'push ss'),
    ('seg_0006_02.asm', '127A', 'push di'),
    ('seg_0006_02.asm', '127B', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '127E', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0006_02.asm', '1282', 'xor ah, ah'),
    ('seg_0006_02.asm', '1284', 'add ax, word ptr [0xdcda]'),
    ('seg_0006_02.asm', '1288', 'dec ax'),
    ('seg_0006_02.asm', '1289', 'dec ax'),
    ('seg_0006_02.asm', '128A', 'xor dx, dx'),
    ('seg_0006_02.asm', '128C', 'push dx'),
    ('seg_0006_02.asm', '128D', 'push ax'),
    ('seg_0006_02.asm', '128E', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '1293', 'mov di, 0x1195'),
    ('seg_0006_02.asm', '1296', 'push cs'),
    ('seg_0006_02.asm', '1297', 'push di'),
    ('seg_0006_02.asm', '1298', 'call far 26C9:0BD2'),
    ('seg_0006_02.asm', '129D', 'lea di, [bp - 0x206]'),
    ('seg_0006_02.asm', '12A1', 'push ss'),
    ('seg_0006_02.asm', '12A2', 'push di'),
    ('seg_0006_02.asm', '12A3', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '12A6', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0006_02.asm', '12AA', 'xor ah, ah'),
    ('seg_0006_02.asm', '12AC', 'add ax, word ptr [0xdcda]'),
    ('seg_0006_02.asm', '12B0', 'dec ax'),
    ('seg_0006_02.asm', '12B1', 'push ax'),
    ('seg_0006_02.asm', '12B2', 'call far 1B55:00C1'),
    ('seg_0006_02.asm', '12B7', 'call far 26C9:0BD2'),
    ('seg_0006_02.asm', '12BC', 'push 9'),
    ('seg_0006_02.asm', '12BE', 'push 0x11'),
    ('seg_0006_02.asm', '12C0', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '12C3', 'push ds'),
    ('seg_0006_02.asm', '12C4', 'push di'),
    ('seg_0006_02.asm', '12C5', 'call far 232A:030C'),
    ('seg_0006_02.asm', '12CA', 'push 5'),
    ('seg_0006_02.asm', '12CC', 'lea di, [bp - 0x106]'),
    ('seg_0006_02.asm', '12D0', 'push ss'),
    ('seg_0006_02.asm', '12D1', 'push di'),
    ('seg_0006_02.asm', '12D2', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '12D5', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '12D8', 'xor ah, ah'),
    ('seg_0006_02.asm', '12DA', 'inc ax'),
    ('seg_0006_02.asm', '12DB', 'mov si, ax'),
    ('seg_0006_02.asm', '12DD', 'shl ax, 1'),
    ('seg_0006_02.asm', '12DF', 'add ax, si'),
    ('seg_0006_02.asm', '12E1', 'mov dx, ax'),
    ('seg_0006_02.asm', '12E3', 'imul ax, word ptr [bp - 2], 0xae'),
    ('seg_0006_02.asm', '12E8', 'les di, ptr [0xd7ca]'),
    ('seg_0006_02.asm', '12EC', 'add di, ax'),
    ('seg_0006_02.asm', '12EE', 'add di, dx'),
    ('seg_0006_02.asm', '12F0', 'mov al, byte ptr es:[di - 0xb1]'),
    ('seg_0006_02.asm', '12F5', 'push ax'),
    ('seg_0006_02.asm', '12F6', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '12F9', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '12FC', 'xor ah, ah'),
    ('seg_0006_02.asm', '12FE', 'inc ax'),
    ('seg_0006_02.asm', '12FF', 'push ax'),
    ('seg_0006_02.asm', '1300', 'call far 1B55:142B'),
    ('seg_0006_02.asm', '1305', 'push 0x15'),
    ('seg_0006_02.asm', '1307', 'push 2'),
    ('seg_0006_02.asm', '1309', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '130C', 'push ds'),
    ('seg_0006_02.asm', '130D', 'push di'),
    ('seg_0006_02.asm', '130E', 'call far 232A:041B'),
    ('seg_0006_02.asm', '1313', 'push word ptr [bp - 2]'),
    ('seg_0006_02.asm', '1316', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '1319', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '131C', 'xor ah, ah'),
    ('seg_0006_02.asm', '131E', 'inc ax'),
    ('seg_0006_02.asm', '131F', 'push ax'),
    ('seg_0006_02.asm', '1320', 'call far 1B55:40DF'),
    ('seg_0006_02.asm', '1325', 'or al, al'),
    ('seg_0006_02.asm', '1327', 'je 0x132c'),
    ('seg_0006_02.asm', '1329', 'jmp 0x1449'),
    ('seg_0006_02.asm', '132C', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '132F', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '1332', 'xor ah, ah'),
    ('seg_0006_02.asm', '1334', 'inc ax'),
    ('seg_0006_02.asm', '1335', 'mov si, ax'),
    ('seg_0006_02.asm', '1337', 'shl ax, 1'),
    ('seg_0006_02.asm', '1339', 'add ax, si'),
    ('seg_0006_02.asm', '133B', 'mov dx, ax'),
    ('seg_0006_02.asm', '133D', 'imul ax, word ptr [bp - 2], 0xae'),
    ('seg_0006_02.asm', '1342', 'les di, ptr [0xd7ca]'),
    ('seg_0006_02.asm', '1346', 'add di, ax'),
    ('seg_0006_02.asm', '1348', 'add di, dx'),
    ('seg_0006_02.asm', '134A', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_0006_02.asm', '134F', 'xor ah, ah'),
    ('seg_0006_02.asm', '1351', 'mov word ptr [bp - 2], ax'),
    ('seg_0006_02.asm', '1354', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_0006_02.asm', '1358', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '135C', 'add di, ax'),
    ('seg_0006_02.asm', '135E', 'mov byte ptr es:[di - 4], 1'),
    ('seg_0006_02.asm', '1363', 'push word ptr [bp - 2]'),
    ('seg_0006_02.asm', '1366', 'push 0xd'),
    ('seg_0006_02.asm', '1368', 'push 3'),
    ('seg_0006_02.asm', '136A', 'call far 1B55:0EE3'),
    ('seg_0006_02.asm', '136F', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_0006_02.asm', '1373', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '1377', 'add di, ax'),
    ('seg_0006_02.asm', '1379', 'imul ax, word ptr es:[di - 0x16], 0xb'),
    ('seg_0006_02.asm', '137E', 'les di, ptr [0xdccc]'),
    ('seg_0006_02.asm', '1382', 'add di, ax'),
    ('seg_0006_02.asm', '1384', 'push es'),
    ('seg_0006_02.asm', '1385', 'push di'),
    ('seg_0006_02.asm', '1386', 'push 0xf'),
    ('seg_0006_02.asm', '1388', 'push 3'),
    ('seg_0006_02.asm', '138A', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '138D', 'push ds'),
    ('seg_0006_02.asm', '138E', 'push di'),
    ('seg_0006_02.asm', '138F', 'call far 232A:039D'),
    ('seg_0006_02.asm', '1394', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_0006_02.asm', '1398', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '139C', 'add di, ax'),
    ('seg_0006_02.asm', '139E', 'mov al, byte ptr es:[di - 7]'),
    ('seg_0006_02.asm', '13A2', 'cwde'),
    ('seg_0006_02.asm', '13A3', 'mov di, ax'),
    ('seg_0006_02.asm', '13A5', 'shl di, 4'),
    ('seg_0006_02.asm', '13A8', 'add di, 0xdce6'),
    ('seg_0006_02.asm', '13AC', 'push ds'),
    ('seg_0006_02.asm', '13AD', 'push di'),
    ('seg_0006_02.asm', '13AE', 'push 0x11'),
    ('seg_0006_02.asm', '13B0', 'push 3'),
    ('seg_0006_02.asm', '13B2', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '13B5', 'push ds'),
    ('seg_0006_02.asm', '13B6', 'push di'),
    ('seg_0006_02.asm', '13B7', 'call far 232A:039D'),
    ('seg_0006_02.asm', '13BC', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_0006_02.asm', '13C0', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '13C4', 'add di, ax'),
    ('seg_0006_02.asm', '13C6', 'cmp byte ptr es:[di - 7], 5'),
    ('seg_0006_02.asm', '13CB', 'jge 0x13fa'),
    ('seg_0006_02.asm', '13CD', 'lea di, [bp - 0x106]'),
    ('seg_0006_02.asm', '13D1', 'push ss'),
    ('seg_0006_02.asm', '13D2', 'push di'),
    ('seg_0006_02.asm', '13D3', 'imul ax, word ptr [bp - 2], 0x3e'),
    ('seg_0006_02.asm', '13D7', 'les di, ptr [0xd7c2]'),
    ('seg_0006_02.asm', '13DB', 'add di, ax'),
    ('seg_0006_02.asm', '13DD', 'mov al, byte ptr es:[di - 8]'),
    ('seg_0006_02.asm', '13E1', 'xor ah, ah'),
    ('seg_0006_02.asm', '13E3', 'xor dx, dx'),
    ('seg_0006_02.asm', '13E5', 'push dx'),
    ('seg_0006_02.asm', '13E6', 'push ax'),
    ('seg_0006_02.asm', '13E7', 'call far 232A:07C9'),
    ('seg_0006_02.asm', '13EC', 'push 0x12'),
    ('seg_0006_02.asm', '13EE', 'push 0x11'),
    ('seg_0006_02.asm', '13F0', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '13F3', 'push ds'),
    ('seg_0006_02.asm', '13F4', 'push di'),
    ('seg_0006_02.asm', '13F5', 'call far 232A:0283'),
    ('seg_0006_02.asm', '13FA', 'push 5'),
    ('seg_0006_02.asm', '13FC', 'les di, ptr [bp - 6]'),
    ('seg_0006_02.asm', '13FF', 'mov al, byte ptr es:[di]'),
    ('seg_0006_02.asm', '1402', 'xor ah, ah'),
    ('seg_0006_02.asm', '1404', 'inc ax'),
    ('seg_0006_02.asm', '1405', 'mov si, ax'),
    ('seg_0006_02.asm', '1407', 'shl ax, 1'),
    ('seg_0006_02.asm', '1409', 'add ax, si'),
    ('seg_0006_02.asm', '140B', 'mov dx, ax'),
    ('seg_0006_02.asm', '140D', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '1411', 'xor ah, ah'),
    ('seg_0006_02.asm', '1413', 'mov di, ax'),
    ('seg_0006_02.asm', '1415', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0006_02.asm', '1419', 'xor ah, ah'),
    ('seg_0006_02.asm', '141B', 'imul ax, ax, 0xae'),
    ('seg_0006_02.asm', '141F', 'les di, ptr [0xd7ca]'),
    ('seg_0006_02.asm', '1423', 'add di, ax'),
    ('seg_0006_02.asm', '1425', 'add di, dx'),
    ('seg_0006_02.asm', '1427', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_0006_02.asm', '142C', 'and al, 0xf'),
    ('seg_0006_02.asm', '142E', 'xor ah, ah'),
    ('seg_0006_02.asm', '1430', 'mov di, ax'),
    ('seg_0006_02.asm', '1432', 'shl di, 3'),
    ('seg_0006_02.asm', '1435', 'add di, 0xa244'),
    ('seg_0006_02.asm', '1439', 'push ds'),
    ('seg_0006_02.asm', '143A', 'push di'),
    ('seg_0006_02.asm', '143B', 'push 0x16'),
    ('seg_0006_02.asm', '143D', 'push 0x11'),
    ('seg_0006_02.asm', '143F', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '1442', 'push ds'),
    ('seg_0006_02.asm', '1443', 'push di'),
    ('seg_0006_02.asm', '1444', 'call far 232A:030C'),
    ('seg_0006_02.asm', '1449', 'leave'),
    ('seg_0006_02.asm', '144A', 'ret'),
    ('seg_0006_02.asm', '158C', 'mov al, byte ptr [0x28]'),
    ('seg_0006_02.asm', '158F', 'xor ah, ah'),
    ('seg_0006_02.asm', '1591', 'mov di, ax'),
    ('seg_0006_02.asm', '1593', 'mov al, byte ptr [di + 0x29]'),
    ('seg_0006_02.asm', '1597', 'xor ah, ah'),
    ('seg_0006_02.asm', '1599', 'push ax'),
    ('seg_0006_02.asm', '159A', 'push 0x3b'),
    ('seg_0006_02.asm', '159C', 'push 0x14'),
    ('seg_0006_02.asm', '159E', 'call far 232A:0203'),
    ('seg_0006_02.asm', '15A3', 'call 0x1197'),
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
    ('seg_1B55_02.asm', '1334', 'push bp'),
    ('seg_1B55_02.asm', '1335', 'mov bp, sp'),
    ('seg_1B55_02.asm', '1337', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '133A', 'mov byte ptr es:[di], 0'),
    ('seg_1B55_02.asm', '133E', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_02.asm', '1341', 'cmp byte ptr ss:[di + 8], 6'),
    ('seg_1B55_02.asm', '1346', 'jne 0x134b'),
    ('seg_1B55_02.asm', '1348', 'jmp 0x13f7'),
    ('seg_1B55_02.asm', '134B', 'mov al, byte ptr ss:[di + 6]'),
    ('seg_1B55_02.asm', '134F', 'cmp al, 0x1b'),
    ('seg_1B55_02.asm', '1351', 'jne 0x1367'),
    ('seg_1B55_02.asm', '1353', 'mov di, 0x12f8'),
    ('seg_1B55_02.asm', '1356', 'push cs'),
    ('seg_1B55_02.asm', '1357', 'push di'),
    ('seg_1B55_02.asm', '1358', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '135B', 'push es'),
    ('seg_1B55_02.asm', '135C', 'push di'),
    ('seg_1B55_02.asm', '135D', 'push 0xa'),
    ('seg_1B55_02.asm', '135F', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1364', 'jmp 0x13f5'),
    ('seg_1B55_02.asm', '1367', 'cmp al, 0x21'),
    ('seg_1B55_02.asm', '1369', 'jne 0x137e'),
    ('seg_1B55_02.asm', '136B', 'mov di, 0x12ff'),
    ('seg_1B55_02.asm', '136E', 'push cs'),
    ('seg_1B55_02.asm', '136F', 'push di'),
    ('seg_1B55_02.asm', '1370', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '1373', 'push es'),
    ('seg_1B55_02.asm', '1374', 'push di'),
    ('seg_1B55_02.asm', '1375', 'push 0xa'),
    ('seg_1B55_02.asm', '1377', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '137C', 'jmp 0x13f5'),
    ('seg_1B55_02.asm', '137E', 'cmp al, 0x27'),
    ('seg_1B55_02.asm', '1380', 'jne 0x1395'),
    ('seg_1B55_02.asm', '1382', 'mov di, 0x1306'),
    ('seg_1B55_02.asm', '1385', 'push cs'),
    ('seg_1B55_02.asm', '1386', 'push di'),
    ('seg_1B55_02.asm', '1387', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '138A', 'push es'),
    ('seg_1B55_02.asm', '138B', 'push di'),
    ('seg_1B55_02.asm', '138C', 'push 0xa'),
    ('seg_1B55_02.asm', '138E', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1393', 'jmp 0x13f5'),
    ('seg_1B55_02.asm', '1395', 'cmp al, 0x2b'),
    ('seg_1B55_02.asm', '1397', 'jne 0x13ac'),
    ('seg_1B55_02.asm', '1399', 'mov di, 0x130d'),
    ('seg_1B55_02.asm', '139C', 'push cs'),
    ('seg_1B55_02.asm', '139D', 'push di'),
    ('seg_1B55_02.asm', '139E', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '13A1', 'push es'),
    ('seg_1B55_02.asm', '13A2', 'push di'),
    ('seg_1B55_02.asm', '13A3', 'push 0xa'),
    ('seg_1B55_02.asm', '13A5', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '13AA', 'jmp 0x13f5'),
    ('seg_1B55_02.asm', '13AC', 'cmp al, 0x30'),
    ('seg_1B55_02.asm', '13AE', 'jne 0x13e0'),
    ('seg_1B55_02.asm', '13B0', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_02.asm', '13B3', 'cmp byte ptr ss:[di + 8], 7'),
    ('seg_1B55_02.asm', '13B8', 'jne 0x13cd'),
    ('seg_1B55_02.asm', '13BA', 'mov di, 0x1314'),
    ('seg_1B55_02.asm', '13BD', 'push cs'),
    ('seg_1B55_02.asm', '13BE', 'push di'),
    ('seg_1B55_02.asm', '13BF', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '13C2', 'push es'),
    ('seg_1B55_02.asm', '13C3', 'push di'),
    ('seg_1B55_02.asm', '13C4', 'push 0xa'),
    ('seg_1B55_02.asm', '13C6', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '13CB', 'jmp 0x13de'),
    ('seg_1B55_02.asm', '13CD', 'mov di, 0x131a'),
    ('seg_1B55_02.asm', '13D0', 'push cs'),
    ('seg_1B55_02.asm', '13D1', 'push di'),
    ('seg_1B55_02.asm', '13D2', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '13D5', 'push es'),
    ('seg_1B55_02.asm', '13D6', 'push di'),
    ('seg_1B55_02.asm', '13D7', 'push 0xa'),
    ('seg_1B55_02.asm', '13D9', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '13DE', 'jmp 0x13f5'),
    ('seg_1B55_02.asm', '13E0', 'cmp al, 0x35'),
    ('seg_1B55_02.asm', '13E2', 'jne 0x13f5'),
    ('seg_1B55_02.asm', '13E4', 'mov di, 0x1324'),
    ('seg_1B55_02.asm', '13E7', 'push cs'),
    ('seg_1B55_02.asm', '13E8', 'push di'),
    ('seg_1B55_02.asm', '13E9', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '13EC', 'push es'),
    ('seg_1B55_02.asm', '13ED', 'push di'),
    ('seg_1B55_02.asm', '13EE', 'push 0xa'),
    ('seg_1B55_02.asm', '13F0', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '13F5', 'jmp 0x1425'),
    ('seg_1B55_02.asm', '13F7', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_02.asm', '13FA', 'cmp byte ptr ss:[di + 6], 0x39'),
    ('seg_1B55_02.asm', '13FF', 'je 0x1414'),
    ('seg_1B55_02.asm', '1401', 'mov di, 0x132e'),
    ('seg_1B55_02.asm', '1404', 'push cs'),
    ('seg_1B55_02.asm', '1405', 'push di'),
    ('seg_1B55_02.asm', '1406', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '1409', 'push es'),
    ('seg_1B55_02.asm', '140A', 'push di'),
    ('seg_1B55_02.asm', '140B', 'push 0xa'),
    ('seg_1B55_02.asm', '140D', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1412', 'jmp 0x1425'),
    ('seg_1B55_02.asm', '1414', 'mov di, 0x1314'),
    ('seg_1B55_02.asm', '1417', 'push cs'),
    ('seg_1B55_02.asm', '1418', 'push di'),
    ('seg_1B55_02.asm', '1419', 'les di, ptr [bp + 6]'),
    ('seg_1B55_02.asm', '141C', 'push es'),
    ('seg_1B55_02.asm', '141D', 'push di'),
    ('seg_1B55_02.asm', '141E', 'push 0xa'),
    ('seg_1B55_02.asm', '1420', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '1425', 'leave'),
    ('seg_1B55_02.asm', '1426', 'ret 2'),
    ('seg_1B55_02.asm', '142B', 'enter 0x216, 0'),
    ('seg_1B55_02.asm', '142F', 'lea di, [bp - 0x116]'),
    ('seg_1B55_02.asm', '1433', 'push ss'),
    ('seg_1B55_02.asm', '1434', 'push di'),
    ('seg_1B55_02.asm', '1435', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '1438', 'cwde'),
    ('seg_1B55_02.asm', '1439', 'mov di, ax'),
    ('seg_1B55_02.asm', '143B', 'shl di, 4'),
    ('seg_1B55_02.asm', '143E', 'add di, 0xf30'),
    ('seg_1B55_02.asm', '1442', 'push ds'),
    ('seg_1B55_02.asm', '1443', 'push di'),
    ('seg_1B55_02.asm', '1444', 'call far 26C9:0B53'),
    ('seg_1B55_02.asm', '1449', 'mov di, 0x1429'),
    ('seg_1B55_02.asm', '144C', 'push cs'),
    ('seg_1B55_02.asm', '144D', 'push di'),
    ('seg_1B55_02.asm', '144E', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '1453', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '1456', 'push ss'),
    ('seg_1B55_02.asm', '1457', 'push di'),
    ('seg_1B55_02.asm', '1458', 'push 0x14'),
    ('seg_1B55_02.asm', '145A', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '145F', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '1462', 'xor ah, ah'),
    ('seg_1B55_02.asm', '1464', 'mov di, ax'),
    ('seg_1B55_02.asm', '1466', 'mov al, byte ptr [di - 0x5d96]'),
    ('seg_1B55_02.asm', '146A', 'cmp al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '146D', 'jne 0x14a0'),
    ('seg_1B55_02.asm', '146F', 'lea di, [bp - 0x116]'),
    ('seg_1B55_02.asm', '1473', 'push ss'),
    ('seg_1B55_02.asm', '1474', 'push di'),
    ('seg_1B55_02.asm', '1475', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '1478', 'push ss'),
    ('seg_1B55_02.asm', '1479', 'push di'),
    ('seg_1B55_02.asm', '147A', 'call far 26C9:0B53'),
    ('seg_1B55_02.asm', '147F', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '1482', 'xor ah, ah'),
    ('seg_1B55_02.asm', '1484', 'mov di, ax'),
    ('seg_1B55_02.asm', '1486', 'shl di, 3'),
    ('seg_1B55_02.asm', '1489', 'add di, 0x8826'),
    ('seg_1B55_02.asm', '148D', 'push ds'),
    ('seg_1B55_02.asm', '148E', 'push di'),
    ('seg_1B55_02.asm', '148F', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '1494', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '1497', 'push ss'),
    ('seg_1B55_02.asm', '1498', 'push di'),
    ('seg_1B55_02.asm', '1499', 'push 0x14'),
    ('seg_1B55_02.asm', '149B', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '14A0', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '14A3', 'xor ah, ah'),
    ('seg_1B55_02.asm', '14A5', 'mov di, ax'),
    ('seg_1B55_02.asm', '14A7', 'cmp byte ptr [di - 0x5d96], 5'),
    ('seg_1B55_02.asm', '14AC', 'jne 0x151d'),
    ('seg_1B55_02.asm', '14AE', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '14B1', 'cmp al, 6'),
    ('seg_1B55_02.asm', '14B3', 'jb 0x151d'),
    ('seg_1B55_02.asm', '14B5', 'cmp al, 8'),
    ('seg_1B55_02.asm', '14B7', 'ja 0x151d'),
    ('seg_1B55_02.asm', '14B9', 'cmp byte ptr [bp + 6], 0x16'),
    ('seg_1B55_02.asm', '14BD', 'ja 0x14f2'),
    ('seg_1B55_02.asm', '14BF', 'lea di, [bp - 0x116]'),
    ('seg_1B55_02.asm', '14C3', 'push ss'),
    ('seg_1B55_02.asm', '14C4', 'push di'),
    ('seg_1B55_02.asm', '14C5', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '14C8', 'push ss'),
    ('seg_1B55_02.asm', '14C9', 'push di'),
    ('seg_1B55_02.asm', '14CA', 'call far 26C9:0B53'),
    ('seg_1B55_02.asm', '14CF', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_02.asm', '14D2', 'xor ah, ah'),
    ('seg_1B55_02.asm', '14D4', 'mov di, ax'),
    ('seg_1B55_02.asm', '14D6', 'shl di, 3'),
    ('seg_1B55_02.asm', '14D9', 'add di, 0x8826'),
    ('seg_1B55_02.asm', '14DD', 'push ds'),
    ('seg_1B55_02.asm', '14DE', 'push di'),
    ('seg_1B55_02.asm', '14DF', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '14E4', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '14E7', 'push ss'),
    ('seg_1B55_02.asm', '14E8', 'push di'),
    ('seg_1B55_02.asm', '14E9', 'push 0x14'),
    ('seg_1B55_02.asm', '14EB', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '14F0', 'jmp 0x151d'),
    ('seg_1B55_02.asm', '14F2', 'lea di, [bp - 0x216]'),
    ('seg_1B55_02.asm', '14F6', 'push ss'),
    ('seg_1B55_02.asm', '14F7', 'push di'),
    ('seg_1B55_02.asm', '14F8', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '14FB', 'push ss'),
    ('seg_1B55_02.asm', '14FC', 'push di'),
    ('seg_1B55_02.asm', '14FD', 'call far 26C9:0B53'),
    ('seg_1B55_02.asm', '1502', 'lea di, [bp - 0x116]'),
    ('seg_1B55_02.asm', '1506', 'push ss'),
    ('seg_1B55_02.asm', '1507', 'push di'),
    ('seg_1B55_02.asm', '1508', 'push bp'),
    ('seg_1B55_02.asm', '1509', 'call 0x1334'),
    ('seg_1B55_02.asm', '150C', 'call far 26C9:0BD2'),
    ('seg_1B55_02.asm', '1511', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '1514', 'push ss'),
    ('seg_1B55_02.asm', '1515', 'push di'),
    ('seg_1B55_02.asm', '1516', 'push 0x14'),
    ('seg_1B55_02.asm', '1518', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '151D', 'mov al, byte ptr [bp - 0x16]'),
    ('seg_1B55_02.asm', '1520', 'xor ah, ah'),
    ('seg_1B55_02.asm', '1522', 'mov di, ax'),
    ('seg_1B55_02.asm', '1524', 'cmp byte ptr [bp + di - 0x16], 0x20'),
    ('seg_1B55_02.asm', '1528', 'jne 0x152d'),
    ('seg_1B55_02.asm', '152A', 'dec byte ptr [bp - 0x16]'),
    ('seg_1B55_02.asm', '152D', 'lea di, [bp - 0x16]'),
    ('seg_1B55_02.asm', '1530', 'push ss'),
    ('seg_1B55_02.asm', '1531', 'push di'),
    ('seg_1B55_02.asm', '1532', 'les di, ptr [bp + 0xa]'),
    ('seg_1B55_02.asm', '1535', 'push es'),
    ('seg_1B55_02.asm', '1536', 'push di'),
    ('seg_1B55_02.asm', '1537', 'push 0x14'),
    ('seg_1B55_02.asm', '1539', 'call far 26C9:0B6D'),
    ('seg_1B55_02.asm', '153E', 'leave'),
    ('seg_1B55_02.asm', '153F', 'retf 4'),
    ('seg_1B55_07.asm', '40DF', 'enter 2, 0'),
    ('seg_1B55_07.asm', '40E3', 'cmp word ptr [bp + 6], 0x3a'),
    ('seg_1B55_07.asm', '40E7', 'je 0x410d'),
    ('seg_1B55_07.asm', '40E9', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '40EC', 'mov si, ax'),
    ('seg_1B55_07.asm', '40EE', 'shl ax, 1'),
    ('seg_1B55_07.asm', '40F0', 'add ax, si'),
    ('seg_1B55_07.asm', '40F2', 'mov dx, ax'),
    ('seg_1B55_07.asm', '40F4', 'imul ax, word ptr [bp + 8], 0xae'),
    ('seg_1B55_07.asm', '40F9', 'les di, ptr [0xd7ca]'),
    ('seg_1B55_07.asm', '40FD', 'add di, ax'),
    ('seg_1B55_07.asm', '40FF', 'add di, dx'),
    ('seg_1B55_07.asm', '4101', 'cmp byte ptr es:[di - 0xb0], 0'),
    ('seg_1B55_07.asm', '4107', 'je 0x410d'),
    ('seg_1B55_07.asm', '4109', 'mov al, 0'),
    ('seg_1B55_07.asm', '410B', 'jmp 0x410f'),
    ('seg_1B55_07.asm', '410D', 'mov al, 1'),
    ('seg_1B55_07.asm', '410F', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_07.asm', '4112', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_07.asm', '4115', 'leave'),
    ('seg_1B55_07.asm', '4116', 'retf 4'),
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


# ---------------------------------------------------------------- the model: the strings, the label and the panel

CS = {int(addr, 16): text for _, addr, text in STRINGS}     # the strings of the code segment by their address (the file is the routine's)
ROWS, COLS = 25, 80
WIDTH, PANEL_ROWS = 19, 23           # the box of the stored screen DS:69C4
FIELD = 15                           # the dashed field DS:0F10
LABEL_MAX = 20                       # 142B: the label is cut at 0x14 letters (26C9:0B6D)
LAST_WEEK = 0x3A                     # 40E3: the game week 0x3A has no opponent
WEEKS = LAST_WEEK + 1                # the game weeks 0 ... 0x3A: the tables DS:A26A (59 bytes) and DS:8826 (59 entries of 8)
NAME = 10                            # the 11-byte name entries of DS:DCCC: a length byte and 10 letters
MONEY_MAX = 14                       # the longest money, `-2,147,483,648`, fills the cells 3 ... 16
PLACE_LEAGUES = 5                    # 13C6: the opponent's place is drawn when its league is below 5
CLASS_BASE, ROUND_BASE, KIND_BASE, VENUE_BASE = 0xA26A, 0x8826, 0xF30, 0xA244      # 1466, 1489, 143E, 1435
EURO_CLASS, EURO_KINDS = 5, (6, 7, 8)      # 14A7, 14B1, 14B7
FLAG = 0x3A                          # 135E: the opponent's record byte +0x3A is set to 1
NEUTRAL_ENDS = ('SF', 'Final')          # the labels of the matches on a neutral ground
EURO_SPLIT = 0x16                    # 14B9: from the game week 0x17 the round names are 1334's
PANEL_CELLS = dict(manager=(5, 3), club=(3, 3), money=(7, 3), place=(8, 17), year=(9, 17), label=(21, 2),
                   op_club=(13, 3), op_manager=(15, 3), op_league=(17, 3), op_place=(18, 17), venue=(22, 17))     # the (row, column) of 041B, 0EE3, 039D, 0283 and 030C in 0006:1197


def pstr(a):
    return T215.pstr(a)


def grouped(value):
    """1B55:0F95: the decimal 232A:07C9 gives, with a comma before every third digit from the right (the loop 0FBB ... 1007 counts the characters from the right); none at the front or after the minus."""
    chars = list(str(value))
    count, i = 0, len(chars)
    while i >= 1:
        count += 1
        if count == 3 and i - 1 != 0 and chars[i - 2] != '-':        # 0FD0 ... 0FE8: the character before the third (1-based i - 1)
            chars.insert(i - 1, ',')                                  # 0FF9: 26C9:0C9C inserts the comma before the third
            count = 0
        i -= 1
    return ''.join(chars)


def two_digits(year):
    """1B55:00C1: the year modulo 100 in decimal, with a leading 0 (cs:00BF) when it has one digit."""
    s = str(year % 100)
    return CS[0xBF] + s if len(s) == 1 else s


def season(first_year):
    """128E ... 12BC: the year (game[1] + DS:DCDA - 2), the slash (cs:1195) and the two digits of the next year (1B55:00C1)."""
    return str(first_year) + CS[0x1195] + two_digits(first_year + 1)


def euro_round(week, kind):
    """1B55:1334: the round of a European cup in the game weeks after 0x16, from the kind (6, 7, 8) and the week."""
    if kind == 6:
        return CS[0x1314] if week == 0x39 else CS[0x132E]
    if week == 0x30:
        return CS[0x1314] if kind == 7 else CS[0x131A]
    address = {0x1B: 0x12F8, 0x21: 0x12FF, 0x27: 0x1306, 0x2B: 0x130D, 0x35: 0x1324}.get(week)
    return CS[address] if address else ''


def competition(week, kind):
    """1B55:142B: the label of a match of the calendar's kind in the game week: the kind's name and a space (cut at 20 letters); the round label of the week (DS:8826) when the week's class (DS:A26A) is the kind;
    for a week of the class 5 and a kind 6 ... 8 the round label (up to the week 0x16) or 1334's (after it); then one trailing space dropped."""
    label = (pstr(KIND_BASE + 16 * kind) + CS[0x1429])[:LABEL_MAX]
    cls = DS[CLASS_BASE + week]
    if cls == kind:
        label = (label + pstr(ROUND_BASE + 8 * week))[:LABEL_MAX]
    if cls == EURO_CLASS and kind in EURO_KINDS:
        label = (label + (pstr(ROUND_BASE + 8 * week) if week <= EURO_SPLIT else euro_round(week, kind)))[:LABEL_MAX]
    return label[:-1] if label.endswith(' ') else label


VENUES = tuple(pstr(VENUE_BASE + 8 * n) for n in range(3))      # 1435: DS:A244 + 8 (the calendar's venue nibble): away, home, neutral
Panel = collections.namedtuple('Panel', 'club manager money place year label opponent')
Opponent = collections.namedtuple('Opponent', 'club manager league place venue')      # the place is None when it is not drawn (13C6)


class Canvas(T221.Canvas):
    pass


def draw(p):
    """0006:1197: the panel's 25 rows (the stored screen DS:69C4 decoded by 232A:052F, then the values): the manager first; for the club 0 nothing more (11FD ... 1204)."""
    cv = Canvas(T221.template(0x69C4))
    cv.left(*PANEL_CELLS['manager'], p.manager)
    if p.club is not None:
        field(cv, *PANEL_CELLS['club'], p.club)
        cv.left(*PANEL_CELLS['money'], grouped(p.money))
        cv.right(*PANEL_CELLS['place'], str(p.place))
        cv.right(*PANEL_CELLS['year'], season(p.year))
        cv.left(*PANEL_CELLS['label'], p.label)
        o = p.opponent
        if o is not None:
            field(cv, *PANEL_CELLS['op_club'], o.club)
            cv.left(*PANEL_CELLS['op_manager'], o.manager)
            cv.left(*PANEL_CELLS['op_league'], o.league)
            if o.place is not None:
                cv.right(*PANEL_CELLS['op_place'], str(o.place))
            cv.right(*PANEL_CELLS['venue'], o.venue)
    return cv.lines()


def field(cv, row, col, name):
    """1B55:0EE3: the dashed field of 15 cells, the club's name over it."""
    cv.left(row, col, pstr(0xF10))
    cv.left(row, col, name)


# ---------------------------------------------------------------- the screens

def corpus_panels():
    """The left panels of the committed records: ({the panel's rows 1 ... 23, columns 1 ... 19 by text: [the first record, the number of records]}, the records that show the panel's header with a dialog over it)."""
    seen, hidden = {}, 0
    for f in sorted((ROOT / 'runs').rglob('step-*.json')):
        raw = f.read_text(errors='replace')
        if 'NEXT OPPONENTS' not in raw:
            continue
        d = json.loads(raw)
        if not isinstance(d, dict) or 'text' not in d:
            continue
        lines = d['text'].split('\n')
        if len(lines) != ROWS:
            continue
        if not lines[11].startswith('│ NEXT OPPONENTS  │'):
            hidden += 1
            continue
        key = '\n'.join(l.ljust(COLS)[:WIDTH].rstrip() for l in lines[:PANEL_ROWS])
        entry = seen.setdefault(key, [f.relative_to(ROOT).as_posix(), 0])
        entry[1] += 1
    return seen, hidden


def cells(rows, row, first, last):
    return rows[row - 1][first - 1:last]


def read(text):
    """The panel's values read off its rows (None for a value the panel does not show)."""
    rows = [l.ljust(COLS) for l in text.split('\n')]
    name = lambda row: cells(rows, row, 3, 3 + FIELD - 1).rstrip().rstrip('-').rstrip()
    first = re.fullmatch(r'(\d{4})/\d\d', cells(rows, 9, 11, 17).strip())
    op_club = name(13)
    opponent = None
    if op_club:
        place = cells(rows, 18, 15, 17).strip()
        opponent = Opponent(op_club, cells(rows, 15, 3, 2 + NAME).rstrip(), cells(rows, 17, 3, 17).rstrip(), int(place) if place else None, cells(rows, 22, 11, 17).strip())
    return Panel(name(3), cells(rows, 5, 3, 2 + NAME).rstrip(), int(cells(rows, 7, 3, 2 + MONEY_MAX).strip().replace(',', '')),
                 int(cells(rows, 8, 15, 17).strip()), int(first.group(1)), cells(rows, 21, 2, 18).rstrip(), opponent)


def differences(text):
    """The rows where the panel is not what the routine draws from the values it shows: [(the row, what is drawn, what the screen has)]."""
    drawn = draw(read(text))
    rows = [l[:WIDTH].rstrip() for l in text.split('\n')]
    return [(r, a[:WIDTH], b) for r, (a, b) in enumerate(zip(drawn, rows), 1) if a[:WIDTH] != b]


def explain(text):
    """What disagrees between the panel and the drawing (empty when nothing)."""
    return [f'row {r}: drawn {a!r}, screen {b!r}' for r, a, b in differences(text)]


def labels():
    """Every label 142B can make for a game week and a kind of the calendar (the kinds 0 ... 10 of DS:0F30)."""
    return {competition(week, kind) for week in range(WEEKS) for kind in range(11)}


def panel_rules(p):
    """The rules of a panel's values: [what]."""
    errs = []
    if p.label not in labels():
        errs.append('the label is not one 142B makes')
    if not 1 <= p.place <= 22:
        errs.append('the place')
    o = p.opponent
    if o is not None:
        if o.club == p.club:
            errs.append('the club meets itself')
        if o.venue not in VENUES:
            errs.append('the venue')
        if o.venue == VENUES[2] and not p.label.endswith(NEUTRAL_ENDS):
            errs.append('a neutral ground outside the semi-finals and the finals')
    return errs


def invariants(panels):
    bad, counts = [], collections.Counter()
    for text, (f, n) in panels.items():
        errs = explain(text) + panel_rules(read(text))
        if errs:
            bad.append((f, errs[0]))
    if bad:
        return {}, bad
    for text, (f, n) in panels.items():
        p = read(text)
        counts['panels'] += 1
        counts['records'] += n
        o = p.opponent
        counts['panels without an opponent' if o is None else 'panels with an opponent'] += 1
        counts['panels with a negative sum of money'] += p.money < 0
        counts[f'panels of the season {p.year}'] += 1
        counts['panels of a league match'] += p.label.startswith('League match')
        counts['panels of a friendly'] += p.label.startswith('Friendly')
        counts['panels of a European cup'] += p.label.startswith(('Eurpn', 'Euro'))
        counts['panels of a cup round'] += p.label.startswith(('League Cup', 'FA Cup'))
        counts['panels of the end of the season'] += p.label == 'End of season'
        if o is not None:
            counts[f'panels at the venue {o.venue}'] += 1
            counts['panels with the opponent\'s place'] += o.place is not None
            counts['panels of a European opponent'] += o.place is None
    counts['labels'] = len({read(t).label for t in panels})
    counts['distinct money groups'] = len({len(grouped(abs(read(t).money)).split(',')) for t in panels})
    return dict(sorted(counts.items())), bad


# ---------------------------------------------------------------- the states

EXTRA = ('new-season', 'post-league30-t115')      # the saves of the sequence's neighbours (T225.SEQ has the others)
Facts = collections.namedtuple('Facts', 'club manager money place year week kind opp venue opp_manager opp_league opp_place opp_flag')


def states():
    """[(name, Image, sha256)] of the distinct saved games found under .cache/saves: the sequence of T225 and the two others."""
    out, seen = [], set()
    for name in list(T225.SEQ) + list(EXTRA):
        f = ROOT / '.cache' / 'saves' / name / 'SAVE1.1-0'
        if f.exists():
            sha = hashlib.sha256(f.read_bytes()).hexdigest()
            if sha not in seen:
                seen.add(sha)
                out.append((name, T225.Image(f.read_bytes()), sha))
    return out


def facts(im, label_week=1, entry_week=0, place=0x36, opp_league=0x37, opp_manager=0x28, human=1):
    """What the routine reads from the saved game for the human manager `human` (game[4] = 1): his club (DS:DCB9 + game[4]), the club's record, the manager's entry, the money,
    the calendar entry of the game week + 1 (the entry's kind, opponent and venue) and the opponent's record. The keywords are the readings the controls change."""
    img, blocks = im.img, T225.BLOCKS
    if not blocks:
        T225._offsets()
    g = blocks['[DS:D7D2]']
    club = img[blocks['DS:DCBA'] + human - 1]
    week = img[g]
    base = img[blocks['DS:DCDA']] | img[blocks['DS:DCDA'] + 1] << 8
    word = lambda o: img[o] | img[o + 1] << 8
    name = lambda entry: pstr_of(img, blocks['[DS:DCCC]'] + 11 * entry)
    record = lambda c, o: img[blocks['[DS:D7C2]'] + 62 * (c - 1) + o]
    entry = blocks['[DS:D7CA]'] + 174 * (club - 1) + 3 * (week + entry_week)
    kind, opp, venue = img[entry], img[entry + 1], img[entry + 2] & 0xF
    money = int.from_bytes(img[blocks['[DS:DCC4]'] + 94 * (human - 1) + 82:][:4], 'little', signed=True)
    opp_record = lambda o: record(opp, o) if opp else 0
    return Facts(club, name(word(g + 3 + 2 * human)), money, record(club, place), (img[g + 1] + base - 2), week + label_week, kind, opp, venue,
                 name(word(blocks['[DS:D7C2]'] + 62 * (opp - 1) + opp_manager)) if opp else '', opp_record(opp_league), opp_record(place), opp_record(FLAG))


def pstr_of(img, offset):
    return bytes(img[offset + 1:offset + 1 + img[offset]]).decode('latin1')


def panel_of(f, names, venues=VENUES):
    """The values the panel shows for the facts: the labels of the competition and the venue words by the routine's rules; the names of the clubs and of the leagues are `names` (the saves hold none)."""
    opponent = None
    if f.week != LAST_WEEK and f.opp:       # 40E3, 4101: not the game week 0x3A, and an opponent in the calendar entry
        opponent = Opponent(names['club'].get(f.opp, '?'), f.opp_manager, names['league'].get(f.opp_league, '?'),
                            f.opp_place if f.opp_league < PLACE_LEAGUES else None, venues[f.venue] if f.venue < len(venues) else '?')
    return Panel(names['club'].get(f.club, '?'), f.manager, f.money, f.place, f.year, competition(f.week, f.kind), opponent)


def learn(names, f, p):
    """The names the screen gives to the indexes the saved game holds: the human club, and the opponent's club and league; [what contradicts an earlier name]."""
    pairs = [('club', f.club, p.club)]
    if p.opponent is not None:
        pairs += [('club', f.opp, p.opponent.club), ('league', f.opp_league, p.opponent.league)]
    return [(kind, i, name) for kind, i, name in pairs if names[kind].setdefault(i, name) != name]


def one_to_one(names):
    return all(len(set(d.values())) == len(d) for d in names.values())


CONTROLS = {        # a changed reading of the routine: the same data must refuse it
    'the label of the game week itself': dict(label_week=0),
    'the opponent of the week before': dict(entry_week=-1),
    'the place at +0x35': dict(place=0x35),
    'the opponent\'s league at +0x38': dict(opp_league=0x38),
    'the assistant of the opponent instead of the manager': dict(opp_manager=0x2A),
}
CONTROL_VENUES = (VENUES[1], VENUES[0], VENUES[2])          # home and away exchanged


def explained(states_, panels, **reading):
    """How many saved games draw the panel of the committed screens: [(the name of the state, the drawing is the committed panel)] with the readings changed by `reading` and the names learned from the screens; and the contradictions of the names."""
    names = {'club': {}, 'league': {}}
    out, conflicts = [], []
    venues = reading.pop('venues', VENUES)
    for name, im, _ in states_:
        f = facts(im, **reading)
        hits = [t for t in panels if read(t).money == f.money]
        ok = False
        if len(hits) == 1:
            screen = read(hits[0])
            conflicts += learn(names, f, screen)
            ok = [l[:WIDTH].rstrip() for l in draw(panel_of(f, names, venues))[:PANEL_ROWS]] == hits[0].split('\n')
        out.append((name, ok))
    return out, conflicts + ([] if one_to_one(names) else [('names', 'not one to one', '')])


def calendar_survey(states_):
    """The calendars of every club of every saved game: the labels of the matches, and the numbering of the league matches."""
    c, found = collections.Counter(), set()
    for name, im, sha in states_:
        img, blocks = im.img, T225.BLOCKS
        for club in range(1, 177):
            league = []
            for week in range(LAST_WEEK):
                o = blocks['[DS:D7CA]'] + 174 * (club - 1) + 3 * week
                kind, opp, status = img[o], img[o + 1], img[o + 2]
                label = competition(week + 1, kind)
                found.add(label)
                if opp:
                    c['matches'] += 1
                    c['matches with a venue of the three'] += (status & 0xF) < len(VENUES)
                    c['neutral matches'] += (status & 0xF) == 2
                    c['neutral matches of a semi-final or a final'] += (status & 0xF) == 2 and label.endswith(NEUTRAL_ENDS)
                    if kind == 0:
                        league.append(pstr(ROUND_BASE + 8 * (week + 1)))
            c['clubs with league matches'] += bool(league)
            c['clubs whose league matches are numbered #1, #2 ...'] += bool(league) and league == [f'#{k}' for k in range(1, len(league) + 1)]
    c['labels of the calendars'] = len(found)
    return dict(sorted(c.items())), found


def state_counts(panels):
    """The counts of the saved games (empty when .cache has none) and what contradicts the rules: [what]."""
    sts = states()
    if not sts:
        return {}, []
    bad, c = [], collections.Counter()
    base, conflicts = explained(sts, panels)
    c['saved games'] = len(sts)
    c['saved games drawn as the committed panel'] = sum(ok for _, ok in base)
    bad += [f'{name}: not the committed panel' for name, ok in base if not ok]
    bad += [f'a name: {x}' for x in conflicts]
    for key, reading in CONTROLS.items():
        n = sum(ok for _, ok in explained(sts, panels, **dict(reading))[0])
        c[f'saved games drawn as the committed panel with {key}'] = n
        if n >= c['saved games drawn as the committed panel']:
            bad.append(f'control not refused: {key}')
    n = sum(ok for _, ok in explained(sts, panels, venues=CONTROL_VENUES)[0])
    c['saved games drawn as the committed panel with home and away exchanged'] = n
    if n >= c['saved games drawn as the committed panel']:
        bad.append('control not refused: the venues')
    for name, im, _ in sts:
        f = facts(im)
        c['saved games with an opponent' if f.opp and f.week != LAST_WEEK else 'saved games without an opponent'] += 1
        c['saved games with a European opponent'] += bool(f.opp) and f.opp_league >= PLACE_LEAGUES
        c['saved games whose opponent has the byte +0x3A set'] += bool(f.opp) and f.opp_flag == 1
    cal, found = calendar_survey(sts)
    cal = collections.Counter(cal)
    c.update({f'calendars: {k}': v for k, v in cal.items()})
    shown = {read(t).label for t in panels}
    c['committed labels the calendars make'] = len(shown & found)
    bad += [f'a committed label no calendar makes: {x}' for x in sorted(shown - found)]
    bad += ['a match without one of the three venues'] * (cal['matches'] - cal['matches with a venue of the three'])
    bad += ['a neutral ground outside the semi-finals and the finals'] * (cal['neutral matches'] - cal['neutral matches of a semi-final or a final'])
    return dict(sorted(c.items())), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + string_errors() + table_errors()
    if errs:
        raise SystemExit('T227 FAILED (listing, strings or tables):\n  ' + '\n  '.join(errs))
    print(f'T227 listing ok: {len(CITED)} cited instructions, {len(STRINGS)} strings, the {len(TABLE_SHAS)} tables')
    panels, hidden = corpus_panels()
    counts, bad = invariants(panels)
    if bad:
        raise SystemExit(f'T227 FAILED: the committed panels contradict the rules: {bad[:5]} ({len(bad)})')
    counts['records with a dialog over the panel'] = hidden
    print(f'T227 screens ok: {len(panels)} distinct panels of {counts["records"]} records, every one drawn exactly by the routine; {counts}')
    state, bad = state_counts(panels)
    if bad:
        raise SystemExit(f'T227 FAILED: the saved games contradict the rules: {bad[:6]} ({len(bad)})')
    if state:
        print(f'T227 states ok: {state}')
    else:
        print('T227 states skipped: no saved games under .cache/saves')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T227 FAILED: differs from the record')
    if RECORD.exists() and state and json.loads(RECORD.read_text())['states'] != state:
        raise SystemExit('T227 FAILED: the saved games differ from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        if not state:
            raise SystemExit('--record needs the saved games under .cache/saves')
        RECORD.write_text(json.dumps({'task': 'T227', 'counts': counts, 'states': state}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
