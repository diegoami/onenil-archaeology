#!/usr/bin/env python3
"""T244: the seasonal history screen (0006:1A67-1B3F) and the viewer of a past season (0006:14E2, 1B55:7A5D): the message when no season is complete, the cursor and the keys, the file name from the history record's year, the load of the seasonal file and the return, against the committed session T53 r0001.

    python3 runs/T244/check.py --check       the listing and the tables (committed); the committed session that opens the screen; the file name against F240's
    python3 runs/T244/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F241 cites are present, and the key table it reads (DS:A33F).
2. The sessions (committed step records under runs/T*/session-r*): every Return on `Seasonal history` of the main menu, the message row and the menu after the key.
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
    (0xa33f, 172): '8fdf9a935a13fb3428e83a468a5d64a3510fb218530a98d5a7caf2491262566c',      # the key table: two planes of 0x56 codes (232A:0F8B, F236)
}
CITED = [   # (file, address, the listing's text)
    ('seg_0006_03.asm', '1A67', 'enter 0x204, 0'),
    ('seg_0006_03.asm', '1A6B', 'mov byte ptr [bp - 2], 0'),
    ('seg_0006_03.asm', '1A6F', 'mov word ptr [bp - 4], 1'),
    ('seg_0006_03.asm', '1A74', 'jmp 0x1a79'),
    ('seg_0006_03.asm', '1A76', 'inc word ptr [bp - 4]'),
    ('seg_0006_03.asm', '1A79', 'imul ax, word ptr [bp - 4], 0x3b'),
    ('seg_0006_03.asm', '1A7D', 'les di, ptr [0xdcbc]'),
    ('seg_0006_03.asm', '1A81', 'add di, ax'),
    ('seg_0006_03.asm', '1A83', 'cmp byte ptr es:[di - 0x23], 0'),
    ('seg_0006_03.asm', '1A88', 'je 0x1a8d'),
    ('seg_0006_03.asm', '1A8A', 'inc byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1A8D', 'cmp word ptr [bp - 4], 0x1e'),
    ('seg_0006_03.asm', '1A91', 'jne 0x1a76'),
    ('seg_0006_03.asm', '1A93', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0006_03.asm', '1A97', 'mov al, 0'),
    ('seg_0006_03.asm', '1A99', 'jne 0x1a9c'),
    ('seg_0006_03.asm', '1A9B', 'inc ax'),
    ('seg_0006_03.asm', '1A9C', 'push ax'),
    ('seg_0006_03.asm', '1A9D', 'mov di, 0x1a2f'),
    ('seg_0006_03.asm', '1AA0', 'push cs'),
    ('seg_0006_03.asm', '1AA1', 'push di'),
    ('seg_0006_03.asm', '1AA2', 'call far 232A:0098'),
    ('seg_0006_03.asm', '1AA7', 'or al, al'),
    ('seg_0006_03.asm', '1AA9', 'je 0x1aae'),
    ('seg_0006_03.asm', '1AAB', 'jmp 0x1b3e'),
    ('seg_0006_03.asm', '1AAE', 'mov byte ptr [bp - 1], 1'),
    ('seg_0006_03.asm', '1AB2', 'mov di, 0x8324'),
    ('seg_0006_03.asm', '1AB5', 'push ds'),
    ('seg_0006_03.asm', '1AB6', 'push di'),
    ('seg_0006_03.asm', '1AB7', 'mov di, 0xdd5c'),
    ('seg_0006_03.asm', '1ABA', 'push ds'),
    ('seg_0006_03.asm', '1ABB', 'push di'),
    ('seg_0006_03.asm', '1ABC', 'call far 232A:052F'),
    ('seg_0006_03.asm', '1AC1', 'push bp'),
    ('seg_0006_03.asm', '1AC2', 'call 0x17dc'),
    ('seg_0006_03.asm', '1AC5', 'les di, ptr [0xdd5c]'),
    ('seg_0006_03.asm', '1AC9', 'push es'),
    ('seg_0006_03.asm', '1ACA', 'push di'),
    ('seg_0006_03.asm', '1ACB', 'les di, ptr [0xdd58]'),
    ('seg_0006_03.asm', '1ACF', 'push es'),
    ('seg_0006_03.asm', '1AD0', 'push di'),
    ('seg_0006_03.asm', '1AD1', 'push 0xfa0'),
    ('seg_0006_03.asm', '1AD4', 'call far 26C9:0A12'),
    ('seg_0006_03.asm', '1AD9', 'call far 232A:099B'),
    ('seg_0006_03.asm', '1ADE', 'cmp byte ptr [0xde88], 2'),
    ('seg_0006_03.asm', '1AE3', 'jne 0x1b24'),
    ('seg_0006_03.asm', '1AE5', 'lea di, [bp - 0x104]'),
    ('seg_0006_03.asm', '1AE9', 'push ss'),
    ('seg_0006_03.asm', '1AEA', 'push di'),
    ('seg_0006_03.asm', '1AEB', 'call far 1B55:795A'),
    ('seg_0006_03.asm', '1AF0', 'mov di, 0x1a65'),
    ('seg_0006_03.asm', '1AF3', 'push cs'),
    ('seg_0006_03.asm', '1AF4', 'push di'),
    ('seg_0006_03.asm', '1AF5', 'call far 26C9:0BD2'),
    ('seg_0006_03.asm', '1AFA', 'lea di, [bp - 0x204]'),
    ('seg_0006_03.asm', '1AFE', 'push ss'),
    ('seg_0006_03.asm', '1AFF', 'push di'),
    ('seg_0006_03.asm', '1B00', 'mov al, byte ptr [bp - 1]'),
    ('seg_0006_03.asm', '1B03', 'xor ah, ah'),
    ('seg_0006_03.asm', '1B05', 'imul ax, ax, 0x3b'),
    ('seg_0006_03.asm', '1B08', 'les di, ptr [0xdcbc]'),
    ('seg_0006_03.asm', '1B0C', 'add di, ax'),
    ('seg_0006_03.asm', '1B0E', 'mov ax, word ptr es:[di - 0x14]'),
    ('seg_0006_03.asm', '1B12', 'dec ax'),
    ('seg_0006_03.asm', '1B13', 'dec ax'),
    ('seg_0006_03.asm', '1B14', 'push ax'),
    ('seg_0006_03.asm', '1B15', 'call far 1B55:00C1'),
    ('seg_0006_03.asm', '1B1A', 'call far 26C9:0BD2'),
    ('seg_0006_03.asm', '1B1F', 'call 0x14e2'),
    ('seg_0006_03.asm', '1B22', 'jmp 0x1b34'),
    ('seg_0006_03.asm', '1B24', 'lea di, [bp - 1]'),
    ('seg_0006_03.asm', '1B27', 'push ss'),
    ('seg_0006_03.asm', '1B28', 'push di'),
    ('seg_0006_03.asm', '1B29', 'mov al, byte ptr [bp - 2]'),
    ('seg_0006_03.asm', '1B2C', 'xor ah, ah'),
    ('seg_0006_03.asm', '1B2E', 'push ax'),
    ('seg_0006_03.asm', '1B2F', 'call far 232A:0E60'),
    ('seg_0006_03.asm', '1B34', 'cmp byte ptr [0xde88], 1'),
    ('seg_0006_03.asm', '1B39', 'je 0x1b3e'),
    ('seg_0006_03.asm', '1B3B', 'jmp 0x1ab2'),
    ('seg_0006_03.asm', '1B3E', 'leave'),
    ('seg_0006_03.asm', '1B3F', 'ret'),
    ('seg_0006_02.asm', '14E2', 'enter 0x110, 0'),
    ('seg_0006_02.asm', '14E6', 'mov bx, ss'),
    ('seg_0006_02.asm', '14E8', 'mov es, bx'),
    ('seg_0006_02.asm', '14EA', 'mov bx, ds'),
    ('seg_0006_02.asm', '14EC', 'cld'),
    ('seg_0006_02.asm', '14ED', 'lea di, [bp - 0xe]'),
    ('seg_0006_02.asm', '14F0', 'lds si, ptr [bp + 4]'),
    ('seg_0006_02.asm', '14F3', 'lodsb al, byte ptr [si]'),
    ('seg_0006_02.asm', '14F4', 'cmp al, 0xc'),
    ('seg_0006_02.asm', '14F6', 'jb 0x14fa'),
    ('seg_0006_02.asm', '14F8', 'mov al, 0xc'),
    ('seg_0006_02.asm', '14FA', 'stosb byte ptr es:[di], al'),
    ('seg_0006_02.asm', '14FB', 'xchg cx, ax'),
    ('seg_0006_02.asm', '14FC', 'xor ch, ch'),
    ('seg_0006_02.asm', '14FE', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_0006_02.asm', '1500', 'mov ds, bx'),
    ('seg_0006_02.asm', '1502', 'lea di, [bp - 0xe]'),
    ('seg_0006_02.asm', '1505', 'push ss'),
    ('seg_0006_02.asm', '1506', 'push di'),
    ('seg_0006_02.asm', '1507', 'call far 232A:1250'),
    ('seg_0006_02.asm', '150C', 'or al, al'),
    ('seg_0006_02.asm', '150E', 'mov al, 0'),
    ('seg_0006_02.asm', '1510', 'jne 0x1513'),
    ('seg_0006_02.asm', '1512', 'inc ax'),
    ('seg_0006_02.asm', '1513', 'push ax'),
    ('seg_0006_02.asm', '1514', 'mov di, 0x14b7'),
    ('seg_0006_02.asm', '1517', 'push cs'),
    ('seg_0006_02.asm', '1518', 'push di'),
    ('seg_0006_02.asm', '1519', 'call far 232A:0098'),
    ('seg_0006_02.asm', '151E', 'or al, al'),
    ('seg_0006_02.asm', '1520', 'je 0x1525'),
    ('seg_0006_02.asm', '1522', 'jmp 0x16b3'),
    ('seg_0006_02.asm', '1525', 'mov byte ptr [bp - 0x10], 0'),
    ('seg_0006_02.asm', '1529', 'call far 1B55:0DE2'),
    ('seg_0006_02.asm', '152E', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '1532', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '1536', 'mov byte ptr [bp - 0xf], al'),
    ('seg_0006_02.asm', '1539', 'lea di, [bp - 0xe]'),
    ('seg_0006_02.asm', '153C', 'push ss'),
    ('seg_0006_02.asm', '153D', 'push di'),
    ('seg_0006_02.asm', '153E', 'call far 1B55:7A5D'),
    ('seg_0006_02.asm', '1543', 'mov al, byte ptr [bp - 0xf]'),
    ('seg_0006_02.asm', '1546', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '154A', 'mov byte ptr es:[di + 4], al'),
    ('seg_0006_02.asm', '154E', 'mov byte ptr [0x8606], 1'),
    ('seg_0006_02.asm', '1553', 'mov di, 0x4c6e'),
    ('seg_0006_02.asm', '1556', 'push ds'),
    ('seg_0006_02.asm', '1557', 'push di'),
    ('seg_0006_02.asm', '1558', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '155B', 'push ds'),
    ('seg_0006_02.asm', '155C', 'push di'),
    ('seg_0006_02.asm', '155D', 'call far 232A:052F'),
    ('seg_0006_02.asm', '1562', 'mov di, 0x4342'),
    ('seg_0006_02.asm', '1565', 'push ds'),
    ('seg_0006_02.asm', '1566', 'push di'),
    ('seg_0006_02.asm', '1567', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '156A', 'push ds'),
    ('seg_0006_02.asm', '156B', 'push di'),
    ('seg_0006_02.asm', '156C', 'call far 232A:052F'),
    ('seg_0006_02.asm', '1571', 'push 0xb'),
    ('seg_0006_02.asm', '1573', 'lea di, [bp - 0x110]'),
    ('seg_0006_02.asm', '1577', 'push ss'),
    ('seg_0006_02.asm', '1578', 'push di'),
    ('seg_0006_02.asm', '1579', 'call far 1B55:795A'),
    ('seg_0006_02.asm', '157E', 'push 2'),
    ('seg_0006_02.asm', '1580', 'push 0x47'),
    ('seg_0006_02.asm', '1582', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '1585', 'push ds'),
    ('seg_0006_02.asm', '1586', 'push di'),
    ('seg_0006_02.asm', '1587', 'call far 232A:041B'),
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
    ('seg_0006_02.asm', '15A6', 'push 0'),
    ('seg_0006_02.asm', '15A8', 'push 1'),
    ('seg_0006_02.asm', '15AA', 'push 0x13'),
    ('seg_0006_02.asm', '15AC', 'push 0xb'),
    ('seg_0006_02.asm', '15AE', 'push 0x17'),
    ('seg_0006_02.asm', '15B0', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '15B3', 'push ds'),
    ('seg_0006_02.asm', '15B4', 'push di'),
    ('seg_0006_02.asm', '15B5', 'call far 232A:0507'),
    ('seg_0006_02.asm', '15BA', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '15BE', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '15C2', 'xor ah, ah'),
    ('seg_0006_02.asm', '15C4', 'mov di, ax'),
    ('seg_0006_02.asm', '15C6', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_0006_02.asm', '15CB', 'jne 0x15d2'),
    ('seg_0006_02.asm', '15CD', 'call 0x144b'),
    ('seg_0006_02.asm', '15D0', 'jmp 0x15ec'),
    ('seg_0006_02.asm', '15D2', 'les di, ptr [0xd7d2]'),
    ('seg_0006_02.asm', '15D6', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_02.asm', '15DA', 'xor ah, ah'),
    ('seg_0006_02.asm', '15DC', 'mov di, ax'),
    ('seg_0006_02.asm', '15DE', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0006_02.asm', '15E2', 'xor ah, ah'),
    ('seg_0006_02.asm', '15E4', 'push ax'),
    ('seg_0006_02.asm', '15E5', 'push 1'),
    ('seg_0006_02.asm', '15E7', 'call far 1B55:345A'),
    ('seg_0006_02.asm', '15EC', 'mov di, 0x6322'),
    ('seg_0006_02.asm', '15EF', 'push ds'),
    ('seg_0006_02.asm', '15F0', 'push di'),
    ('seg_0006_02.asm', '15F1', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '15F4', 'push ds'),
    ('seg_0006_02.asm', '15F5', 'push di'),
    ('seg_0006_02.asm', '15F6', 'call far 232A:052F'),
    ('seg_0006_02.asm', '15FB', 'mov di, 0x4c4a'),
    ('seg_0006_02.asm', '15FE', 'push ds'),
    ('seg_0006_02.asm', '15FF', 'push di'),
    ('seg_0006_02.asm', '1600', 'mov di, 0xdd5c'),
    ('seg_0006_02.asm', '1603', 'push ds'),
    ('seg_0006_02.asm', '1604', 'push di'),
    ('seg_0006_02.asm', '1605', 'call far 232A:052F'),
    ('seg_0006_02.asm', '160A', 'mov di, 0x28'),
    ('seg_0006_02.asm', '160D', 'push ds'),
    ('seg_0006_02.asm', '160E', 'push di'),
    ('seg_0006_02.asm', '160F', 'push 7'),
    ('seg_0006_02.asm', '1611', 'call far 232A:0F8B'),
    ('seg_0006_02.asm', '1616', 'cmp byte ptr [0xde88], 1'),
    ('seg_0006_02.asm', '161B', 'jne 0x1623'),
    ('seg_0006_02.asm', '161D', 'mov byte ptr [bp - 0x10], 1'),
    ('seg_0006_02.asm', '1621', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1623', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0006_02.asm', '1628', 'jne 0x1631'),
    ('seg_0006_02.asm', '162A', 'call far 1B55:3108'),
    ('seg_0006_02.asm', '162F', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1631', 'cmp byte ptr [0xde88], 2'),
    ('seg_0006_02.asm', '1636', 'jne 0x1687'),
    ('seg_0006_02.asm', '1638', 'mov al, byte ptr [0x28]'),
    ('seg_0006_02.asm', '163B', 'cmp al, 1'),
    ('seg_0006_02.asm', '163D', 'jne 0x1648'),
    ('seg_0006_02.asm', '163F', 'push 1'),
    ('seg_0006_02.asm', '1641', 'call far 01EF:4743'),
    ('seg_0006_02.asm', '1646', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1648', 'cmp al, 2'),
    ('seg_0006_02.asm', '164A', 'jne 0x1653'),
    ('seg_0006_02.asm', '164C', 'call far 01EF:48DB'),
    ('seg_0006_02.asm', '1651', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1653', 'cmp al, 3'),
    ('seg_0006_02.asm', '1655', 'jne 0x165f'),
    ('seg_0006_02.asm', '1657', 'push 2'),
    ('seg_0006_02.asm', '1659', 'push cs'),
    ('seg_0006_02.asm', '165A', 'call 0x7a1'),
    ('seg_0006_02.asm', '165D', 'jmp 0x1687'),
    ('seg_0006_02.asm', '165F', 'cmp al, 4'),
    ('seg_0006_02.asm', '1661', 'jne 0x166a'),
    ('seg_0006_02.asm', '1663', 'call far 01EF:1D7A'),
    ('seg_0006_02.asm', '1668', 'jmp 0x1687'),
    ('seg_0006_02.asm', '166A', 'cmp al, 5'),
    ('seg_0006_02.asm', '166C', 'jne 0x1673'),
    ('seg_0006_02.asm', '166E', 'call 0xf7b'),
    ('seg_0006_02.asm', '1671', 'jmp 0x1687'),
    ('seg_0006_02.asm', '1673', 'cmp al, 6'),
    ('seg_0006_02.asm', '1675', 'jne 0x167f'),
    ('seg_0006_02.asm', '1677', 'push 5'),
    ('seg_0006_02.asm', '1679', 'push cs'),
    ('seg_0006_02.asm', '167A', 'call 0x7a1'),
    ('seg_0006_02.asm', '167D', 'jmp 0x1687'),
    ('seg_0006_02.asm', '167F', 'cmp al, 7'),
    ('seg_0006_02.asm', '1681', 'jne 0x1687'),
    ('seg_0006_02.asm', '1683', 'mov byte ptr [bp - 0x10], 1'),
    ('seg_0006_02.asm', '1687', 'cmp byte ptr [bp - 0x10], 0'),
    ('seg_0006_02.asm', '168B', 'jne 0x1690'),
    ('seg_0006_02.asm', '168D', 'jmp 0x1553'),
    ('seg_0006_02.asm', '1690', 'mov byte ptr [0xde88], 0'),
    ('seg_0006_02.asm', '1695', 'mov byte ptr [0xde8a], 0'),
    ('seg_0006_02.asm', '169A', 'call far 24BC:1054'),
    ('seg_0006_02.asm', '169F', 'mov di, 0xd731'),
    ('seg_0006_02.asm', '16A2', 'push ds'),
    ('seg_0006_02.asm', '16A3', 'push di'),
    ('seg_0006_02.asm', '16A4', 'call far 1B55:7A5D'),
    ('seg_0006_02.asm', '16A9', 'call far 24BC:1054'),
    ('seg_0006_02.asm', '16AE', 'mov byte ptr [0x8606], 0'),
    ('seg_0006_02.asm', '16B3', 'leave'),
    ('seg_0006_02.asm', '16B4', 'ret 4'),
    ('seg_1B55_12.asm', '7A5D', 'enter 0x1b6, 0'),
    ('seg_1B55_12.asm', '7A61', 'mov bx, ss'),
    ('seg_1B55_12.asm', '7A63', 'mov es, bx'),
    ('seg_1B55_12.asm', '7A65', 'mov bx, ds'),
    ('seg_1B55_12.asm', '7A67', 'cld'),
    ('seg_1B55_12.asm', '7A68', 'lea di, [bp - 0xe]'),
    ('seg_1B55_12.asm', '7A6B', 'lds si, ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7A6E', 'lodsb al, byte ptr [si]'),
    ('seg_1B55_12.asm', '7A6F', 'cmp al, 0xc'),
    ('seg_1B55_12.asm', '7A71', 'jb 0x7a75'),
    ('seg_1B55_12.asm', '7A73', 'mov al, 0xc'),
    ('seg_1B55_12.asm', '7A75', 'stosb byte ptr es:[di], al'),
    ('seg_1B55_12.asm', '7A76', 'xchg cx, ax'),
    ('seg_1B55_12.asm', '7A77', 'xor ch, ch'),
    ('seg_1B55_12.asm', '7A79', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_1B55_12.asm', '7A7B', 'mov ds, bx'),
    ('seg_1B55_12.asm', '7A7D', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_12.asm', '7A81', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7A84', 'push ds'),
    ('seg_1B55_12.asm', '7A85', 'push di'),
    ('seg_1B55_12.asm', '7A86', 'lea di, [bp - 0xb2]'),
    ('seg_1B55_12.asm', '7A8A', 'push ss'),
    ('seg_1B55_12.asm', '7A8B', 'push di'),
    ('seg_1B55_12.asm', '7A8C', 'push 0x50'),
    ('seg_1B55_12.asm', '7A8E', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7A93', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7A96', 'push ds'),
    ('seg_1B55_12.asm', '7A97', 'push di'),
    ('seg_1B55_12.asm', '7A98', 'lea di, [bp - 0x60]'),
    ('seg_1B55_12.asm', '7A9B', 'push ss'),
    ('seg_1B55_12.asm', '7A9C', 'push di'),
    ('seg_1B55_12.asm', '7A9D', 'push 0x52'),
    ('seg_1B55_12.asm', '7A9F', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '7AA4', 'lea di, [bp - 0xe]'),
    ('seg_1B55_12.asm', '7AA7', 'push ss'),
    ('seg_1B55_12.asm', '7AA8', 'push di'),
    ('seg_1B55_12.asm', '7AA9', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7AAC', 'push ds'),
    ('seg_1B55_12.asm', '7AAD', 'push di'),
    ('seg_1B55_12.asm', '7AAE', 'push 0xc'),
    ('seg_1B55_12.asm', '7AB0', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7AB5', 'lea di, [bp - 0x1b6]'),
    ('seg_1B55_12.asm', '7AB9', 'push ss'),
    ('seg_1B55_12.asm', '7ABA', 'push di'),
    ('seg_1B55_12.asm', '7ABB', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7ABE', 'push ds'),
    ('seg_1B55_12.asm', '7ABF', 'push di'),
    ('seg_1B55_12.asm', '7AC0', 'call far 26C9:0B53'),
    ('seg_1B55_12.asm', '7AC5', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7AC8', 'push ds'),
    ('seg_1B55_12.asm', '7AC9', 'push di'),
    ('seg_1B55_12.asm', '7ACA', 'call far 26C9:0BD2'),
    ('seg_1B55_12.asm', '7ACF', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7AD2', 'push ds'),
    ('seg_1B55_12.asm', '7AD3', 'push di'),
    ('seg_1B55_12.asm', '7AD4', 'push 0x50'),
    ('seg_1B55_12.asm', '7AD6', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7ADB', 'push 1'),
    ('seg_1B55_12.asm', '7ADD', 'push 0'),
    ('seg_1B55_12.asm', '7ADF', 'push cs'),
    ('seg_1B55_12.asm', '7AE0', 'call 0xc3a'),
    ('seg_1B55_12.asm', '7AE3', 'or al, al'),
    ('seg_1B55_12.asm', '7AE5', 'jne 0x7af2'),
    ('seg_1B55_12.asm', '7AE7', 'push 0'),
    ('seg_1B55_12.asm', '7AE9', 'call far 232A:1194'),
    ('seg_1B55_12.asm', '7AEE', 'or al, al'),
    ('seg_1B55_12.asm', '7AF0', 'jne 0x7adb'),
    ('seg_1B55_12.asm', '7AF2', 'lea di, [bp - 0x60]'),
    ('seg_1B55_12.asm', '7AF5', 'push ss'),
    ('seg_1B55_12.asm', '7AF6', 'push di'),
    ('seg_1B55_12.asm', '7AF7', 'mov di, 0xd6ec'),
    ('seg_1B55_12.asm', '7AFA', 'push ds'),
    ('seg_1B55_12.asm', '7AFB', 'push di'),
    ('seg_1B55_12.asm', '7AFC', 'push 0x52'),
    ('seg_1B55_12.asm', '7AFE', 'call far 26C9:0A12'),
    ('seg_1B55_12.asm', '7B03', 'lea di, [bp - 0xb2]'),
    ('seg_1B55_12.asm', '7B07', 'push ss'),
    ('seg_1B55_12.asm', '7B08', 'push di'),
    ('seg_1B55_12.asm', '7B09', 'mov di, 0xd73e'),
    ('seg_1B55_12.asm', '7B0C', 'push ds'),
    ('seg_1B55_12.asm', '7B0D', 'push di'),
    ('seg_1B55_12.asm', '7B0E', 'push 0x50'),
    ('seg_1B55_12.asm', '7B10', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7B15', 'leave'),
    ('seg_1B55_12.asm', '7B16', 'retf 4'),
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
    ('seg_1B55_02.asm', '0C3A', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0C3E', 'cmp byte ptr [bp + 6], 0'),
    ('seg_1B55_02.asm', '0C42', 'je 0xc47'),
    ('seg_1B55_02.asm', '0C44', 'call 0x3a5'),
    ('seg_1B55_02.asm', '0C47', 'mov byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0C4B', 'cmp byte ptr [0xde8a], 1'),
    ('seg_1B55_02.asm', '0C50', 'jne 0xc5a'),
    ('seg_1B55_02.asm', '0C52', 'mov word ptr [0xdf02], 0xff'),
    ('seg_1B55_02.asm', '0C58', 'jmp 0xc7c'),
    ('seg_1B55_02.asm', '0C5A', 'cmp byte ptr [bp + 8], 0'),
    ('seg_1B55_02.asm', '0C5E', 'je 0xc6f'),
    ('seg_1B55_02.asm', '0C60', 'mov di, 0xd73e'),
    ('seg_1B55_02.asm', '0C63', 'push ds'),
    ('seg_1B55_02.asm', '0C64', 'push di'),
    ('seg_1B55_02.asm', '0C65', 'call far 232A:1250'),
    ('seg_1B55_02.asm', '0C6A', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0C6D', 'jmp 0xc7c'),
    ('seg_1B55_02.asm', '0C6F', 'mov di, 0xd73e'),
    ('seg_1B55_02.asm', '0C72', 'push ds'),
    ('seg_1B55_02.asm', '0C73', 'push di'),
    ('seg_1B55_02.asm', '0C74', 'call far 232A:121C'),
    ('seg_1B55_02.asm', '0C79', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0C7C', 'cmp byte ptr [bp - 2], 0'),
    ('seg_1B55_02.asm', '0C80', 'je 0xc8c'),
    ('seg_1B55_02.asm', '0C82', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_02.asm', '0C85', 'push ax'),
    ('seg_1B55_02.asm', '0C86', 'call 0x91d'),
    ('seg_1B55_02.asm', '0C89', 'mov byte ptr [bp - 2], al'),
    ('seg_1B55_02.asm', '0C8C', 'mov al, byte ptr [bp - 2]'),
    ('seg_1B55_02.asm', '0C8F', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0C92', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_02.asm', '0C95', 'leave'),
    ('seg_1B55_02.asm', '0C96', 'retf 4'),
    ('seg_1B55_02.asm', '0DE2', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0DE6', 'push 0'),
    ('seg_1B55_02.asm', '0DE8', 'push 0'),
    ('seg_1B55_02.asm', '0DEA', 'push cs'),
    ('seg_1B55_02.asm', '0DEB', 'call 0xc3a'),
    ('seg_1B55_02.asm', '0DEE', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0DF1', 'cmp byte ptr [bp - 1], 0'),
    ('seg_1B55_02.asm', '0DF5', 'jne 0xe02'),
    ('seg_1B55_02.asm', '0DF7', 'push 0'),
    ('seg_1B55_02.asm', '0DF9', 'call far 232A:1194'),
    ('seg_1B55_02.asm', '0DFE', 'or al, al'),
    ('seg_1B55_02.asm', '0E00', 'jne 0xde6'),
    ('seg_1B55_02.asm', '0E02', 'leave'),
    ('seg_1B55_02.asm', '0E03', 'retf'),
    ('seg_232A_01.asm', '0098', 'enter 0x52, 0'),
    ('seg_232A_01.asm', '009C', 'mov bx, ss'),
    ('seg_232A_01.asm', '009E', 'mov es, bx'),
    ('seg_232A_01.asm', '00A0', 'mov bx, ds'),
    ('seg_232A_01.asm', '00A2', 'cld'),
    ('seg_232A_01.asm', '00A3', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00A6', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00A9', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '00AA', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '00AC', 'jb 0xb0'),
    ('seg_232A_01.asm', '00AE', 'mov al, 0x50'),
    ('seg_232A_01.asm', '00B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '00B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '00B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '00B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '00B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00BB', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '00BE', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_232A_01.asm', '00C2', 'je 0xce'),
    ('seg_232A_01.asm', '00C4', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00C7', 'push ss'),
    ('seg_232A_01.asm', '00C8', 'push di'),
    ('seg_232A_01.asm', '00C9', 'call far 24BC:0702'),
    ('seg_232A_01.asm', '00CE', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '00D1', 'leave'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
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
    ('seg_232A_02.asm', '1194', 'enter 2, 0'),
    ('seg_232A_02.asm', '1198', 'cmp word ptr [0xdf02], 0'),
    ('seg_232A_02.asm', '119D', 'mov al, 0'),
    ('seg_232A_02.asm', '119F', 'je 0x11a2'),
    ('seg_232A_02.asm', '11A1', 'inc ax'),
    ('seg_232A_02.asm', '11A2', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '11A5', 'cmp word ptr [0xdf02], 0'),
    ('seg_232A_02.asm', '11AA', 'jne 0x11ae'),
    ('seg_232A_02.asm', '11AC', 'jmp 0x11dc'),
    ('seg_232A_02.asm', '11AE', 'cmp word ptr [0xdf02], 0xff'),
    ('seg_232A_02.asm', '11B4', 'je 0x11c9'),
    ('seg_232A_02.asm', '11B6', 'mov di, 0x118a'),
    ('seg_232A_02.asm', '11B9', 'push cs'),
    ('seg_232A_02.asm', '11BA', 'push di'),
    ('seg_232A_02.asm', '11BB', 'push cs'),
    ('seg_232A_02.asm', '11BC', 'call 0x6e5'),
    ('seg_232A_02.asm', '11BF', 'or al, al'),
    ('seg_232A_02.asm', '11C1', 'je 0x11c9'),
    ('seg_232A_02.asm', '11C3', 'mov byte ptr [bp - 1], 1'),
    ('seg_232A_02.asm', '11C7', 'jmp 0x11dc'),
    ('seg_232A_02.asm', '11C9', 'cmp byte ptr [bp + 6], 0'),
    ('seg_232A_02.asm', '11CD', 'je 0x11d8'),
    ('seg_232A_02.asm', '11CF', 'xor ax, ax'),
    ('seg_232A_02.asm', '11D1', 'call far 26C9:0116'),
    ('seg_232A_02.asm', '11D6', 'jmp 0x11dc'),
    ('seg_232A_02.asm', '11D8', 'mov byte ptr [bp - 1], 0'),
    ('seg_232A_02.asm', '11DC', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '11DF', 'leave'),
    ('seg_232A_02.asm', '11E0', 'retf 2'),
    ('seg_232A_02.asm', '1250', 'enter 0x52, 0'),
    ('seg_232A_02.asm', '1254', 'mov bx, ss'),
    ('seg_232A_02.asm', '1256', 'mov es, bx'),
    ('seg_232A_02.asm', '1258', 'mov bx, ds'),
    ('seg_232A_02.asm', '125A', 'cld'),
    ('seg_232A_02.asm', '125B', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '125E', 'lds si, ptr [bp + 6]'),
    ('seg_232A_02.asm', '1261', 'lodsb al, byte ptr [si]'),
    ('seg_232A_02.asm', '1262', 'cmp al, 0x50'),
    ('seg_232A_02.asm', '1264', 'jb 0x1268'),
    ('seg_232A_02.asm', '1266', 'mov al, 0x50'),
    ('seg_232A_02.asm', '1268', 'stosb byte ptr es:[di], al'),
    ('seg_232A_02.asm', '1269', 'xchg cx, ax'),
    ('seg_232A_02.asm', '126A', 'xor ch, ch'),
    ('seg_232A_02.asm', '126C', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_02.asm', '126E', 'mov ds, bx'),
    ('seg_232A_02.asm', '1270', 'lea di, [bp - 0x52]'),
    ('seg_232A_02.asm', '1273', 'push ss'),
    ('seg_232A_02.asm', '1274', 'push di'),
    ('seg_232A_02.asm', '1275', 'call far 24BC:1341'),
    ('seg_232A_02.asm', '127A', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_02.asm', '127D', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_02.asm', '1280', 'leave'),
    ('seg_232A_02.asm', '1281', 'retf 4'),
    ('seg_24BC_01.asm', '0702', 'enter 0x152, 0'),
    ('seg_24BC_01.asm', '0706', 'mov bx, ss'),
    ('seg_24BC_01.asm', '0708', 'mov es, bx'),
    ('seg_24BC_01.asm', '070A', 'mov bx, ds'),
    ('seg_24BC_01.asm', '070C', 'cld'),
    ('seg_24BC_01.asm', '070D', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0710', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0713', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0714', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '0716', 'jb 0x71a'),
    ('seg_24BC_01.asm', '0718', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '071A', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '071B', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '071C', 'xor ch, ch'),
    ('seg_24BC_01.asm', '071E', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '0720', 'mov ds, bx'),
    ('seg_24BC_01.asm', '0722', 'push cs'),
    ('seg_24BC_01.asm', '0723', 'call 0x568'),
    ('seg_24BC_01.asm', '0726', 'cmp byte ptr [bp - 0x52], 0'),
    ('seg_24BC_01.asm', '072A', 'je 0x752'),
    ('seg_24BC_01.asm', '072C', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0730', 'push ss'),
    ('seg_24BC_01.asm', '0731', 'push di'),
    ('seg_24BC_01.asm', '0732', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0735', 'push ss'),
    ('seg_24BC_01.asm', '0736', 'push di'),
    ('seg_24BC_01.asm', '0737', 'call far 26C9:0B53'),
    ('seg_24BC_01.asm', '073C', 'mov di, 0x6f2'),
    ('seg_24BC_01.asm', '073F', 'push cs'),
    ('seg_24BC_01.asm', '0740', 'push di'),
    ('seg_24BC_01.asm', '0741', 'call far 26C9:0BD2'),
    ('seg_24BC_01.asm', '0746', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0749', 'push ss'),
    ('seg_24BC_01.asm', '074A', 'push di'),
    ('seg_24BC_01.asm', '074B', 'push 0x50'),
    ('seg_24BC_01.asm', '074D', 'call far 26C9:0B6D'),
    ('seg_24BC_01.asm', '0752', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0756', 'push ss'),
    ('seg_24BC_01.asm', '0757', 'push di'),
    ('seg_24BC_01.asm', '0758', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '075B', 'push ss'),
    ('seg_24BC_01.asm', '075C', 'push di'),
    ('seg_24BC_01.asm', '075D', 'call far 26C9:0B53'),
    ('seg_24BC_01.asm', '0762', 'mov di, 0x6f6'),
    ('seg_24BC_01.asm', '0765', 'push cs'),
    ('seg_24BC_01.asm', '0766', 'push di'),
    ('seg_24BC_01.asm', '0767', 'call far 26C9:0BD2'),
    ('seg_24BC_01.asm', '076C', 'push cs'),
    ('seg_24BC_01.asm', '076D', 'call 0x637'),
    ('seg_24BC_01.asm', '0770', 'push cs'),
    ('seg_24BC_01.asm', '0771', 'call 0xc17'),
    ('seg_24BC_01.asm', '0774', 'push cs'),
    ('seg_24BC_01.asm', '0775', 'call 0x598'),
    ('seg_24BC_01.asm', '0778', 'leave'),
    ('seg_24BC_01.asm', '0779', 'retf 4'),
    ('seg_24BC_02.asm', '1054', 'enter 0x14, 0'),
    ('seg_24BC_02.asm', '1058', 'cmp word ptr [0xdf04], 0'),
    ('seg_24BC_02.asm', '105D', 'jne 0x1061'),
    ('seg_24BC_02.asm', '105F', 'jmp 0x1075'),
    ('seg_24BC_02.asm', '1061', 'mov ax, word ptr [0xdf04]'),
    ('seg_24BC_02.asm', '1064', 'mov word ptr [bp - 0x12], ax'),
    ('seg_24BC_02.asm', '1067', 'mov byte ptr [bp - 0x13], 0x3e'),
    ('seg_24BC_02.asm', '106B', 'lea di, [bp - 0x14]'),
    ('seg_24BC_02.asm', '106E', 'push ss'),
    ('seg_24BC_02.asm', '106F', 'push di'),
    ('seg_24BC_02.asm', '1070', 'call far 26B8:00A7'),
    ('seg_24BC_02.asm', '1075', 'leave'),
    ('seg_24BC_02.asm', '1076', 'retf'),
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
]
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_0006_03.asm', '1A2F', "pstr 'No history available until a full season is completed'"),
    ('seg_0006_03.asm', '1A65', "db 01 2E ; .."),
    ('seg_0006_02.asm', '14B7', "pstr 'Cannot find seasonal info for this year...'"),
    ('seg_24BC_01.asm', '06F2', "pstr ' : '"),
    ('seg_24BC_01.asm', '06F6', "pstr 'hit any key'"),
    ('seg_1B55_12.asm', '7958', "db 01 2E ; .."),
    ('seg_1B55_12.asm', '798F', "db 01 2E ; .."),
    ('seg_1B55_01.asm', '00BF', "db 01 30 ; .0"),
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
T243 = _load(243)
SCREEN_ROWS, SCREEN_COLS = 25, 80
ROW = T239.ROW                                  # the 0-based row of the one-row messages
RECORDS, RECORD_SIZE = 30, 0x3B                 # 1A8D (cmp word ptr [bp - 4], 0x1e), 1A79 (imul ax, [bp - 4], 0x3b): F182
PRESENT_AT, YEAR_AT = 0x18, 0x27                # 1A83 (the byte es:[di - 0x23] of the record n), 1B0E (the word es:[di - 0x14]): F182
YEAR_LESS = 2                                   # 1B12, 1B13 (dec ax twice)
NAME_LIMIT = 12                                 # 14F4 ... 14F8 (cmp al, 0xc; mov al, 0xc), 7A6F ... 7A73
NO_HISTORY = 'No history available until a full season is completed'      # cs:1A2F (1A9D ... 1AA2)
NO_FILE = 'Cannot find seasonal info for this year...'                    # cs:14B7 (1514 ... 1519)
NOTICE_SEP, NOTICE_KEY = ' : ', 'hit any key'                              # cs:06F2, 06F6 (24BC:0702)
ESCAPE, RETURN, INSERT = 1, 2, 13               # the codes of the keys (F236: KEYTAB): 1B34, 1AE3 ... 1B3B; 1631; 1623
UP, DOWN, LEFT, RIGHT, HOME, END, PAGE_UP, PAGE_DOWN = 5, 6, 7, 8, 9, 10, 11, 12     # 232A:0E60
VIEW_ITEMS = 7                                  # 160A ... 160F (0F8B with the selection DS:0028 and 7 items); 1673 ... 1683
TITLE = 'SEASONAL LEAGUE AND CUP HISTORY'       # the stored screen (not read: the sessions' title row)
YEAR_LABEL = re.compile(r'YEAR : (\d{4})/(\d\d)$')
EXTENSION = T242.EXTENSION


def records_in_use(records):
    """1A6F ... 1A91: the records of the block whose byte 0x18 is not 0 (the first club of the first division's champions: F182 item 3)."""
    return sum(1 for record in records if record[PRESENT_AT])


def entry(records):
    """1A93 ... 1AAE: 232A:0098(no record in use, the message) prints the notice when the flag is set and returns it, and the screen ends; otherwise the list opens with the cursor on 1."""
    n = records_in_use(records)
    return ('notice', NO_HISTORY) if n == 0 else ('list', n)


def notice_row(text):
    """232A:0098 -> 24BC:0702: the text, ` : ` and `hit any key`, unpadded, centred in the 80 cells (the left share the smaller): the bar of F218."""
    core = text + NOTICE_SEP + NOTICE_KEY
    return ' ' * ((SCREEN_COLS - len(core)) // 2) + core


def notice_screen(before):
    """The screen of the step before with its 25th row replaced by the notice."""
    return before[:ROW] + [notice_row(NO_HISTORY)]


def cursor(key, pos, count):
    """232A:0E60(count, the cursor): Up and Left one less (not below 1), Down and Right one more (not above the count), Home and PageUp go to 1, End and PageDown to the count; every other key leaves it."""
    if key in (UP, LEFT):
        return pos - 1 if pos > 1 else pos
    if key in (DOWN, RIGHT):
        return pos + 1 if pos < count else pos
    if key in (HOME, PAGE_UP):
        return 1
    if key in (END, PAGE_DOWN):
        return count
    return pos


def screen_events(count, keys):
    """1AAE ... 1B3B: the cursor starts at 1; Return opens the viewer on the cursor's record, every other key goes to the cursor routine, and Escape ends the screen after the routine ran. Returns the events and the cursor."""
    pos, events = 1, []
    for key in keys:
        if key == RETURN:
            events.append(('open', pos))
        else:
            pos = cursor(key, pos, count)
        if key == ESCAPE:
            break
    return events, pos


def record_year(record):
    """1B0E: the word at +0x27 (F182 item 2: the season counter plus the save's year)."""
    return record[YEAR_AT] | record[YEAR_AT + 1] << 8


def viewer_name(game_file, records, pos):
    """1AE5 ... 1B1A: the part of the game's file name before its point, a point and the two digits of the record's year less two (16-bit), as F240's save names the file; the viewer keeps 12 characters (14F4 ... 14FE)."""
    year = (record_year(records[pos - 1]) - YEAR_LESS) & 0xFFFF
    return T243.seasonal_name(game_file, year)


def dispatch(key, item):
    """1616 ... 1687: what a key does in the viewer's menu: Escape ends it; Insert calls one routine; Return depends on the selected item (DS:0028, 1 ... 7): item 7 ends the viewer, the others call a routine (named by their addresses in the listing, not read); any other key does nothing."""
    if key == ESCAPE:
        return 'exit'
    if key == INSERT:
        return 'info'
    if key == RETURN:
        return 'exit' if item == VIEW_ITEMS else ITEM_CALLS.get(item)
    return None


ITEM_CALLS = {1: '01EF:4743(1)', 2: '01EF:48DB', 3: '0006:07A1(2)', 4: '01EF:1D7A', 5: '0006:0F7B', 6: '0006:07A1(5)'}      # 163B ... 1679


def viewer_events(opens, presses):
    """14E2: the events of the viewer on a file name. `opens` is the answer of the open test (232A:1250), `presses` the (key, item) pairs of its menu.
    Without the file: the notice and nothing else. With it: the current game is saved (0DE2), the seasonal file is loaded (7A5D, the byte +4 of the week-state record kept across it), the flag DS:8606 is set, the menu runs until it ends, the flags DS:DE88 and DS:DE8A are cleared, the handle is closed, the game named by DS:D731 is loaded (7A5D), the handle is closed and the flag is cleared."""
    if not opens:
        return [('notice', NO_FILE)]
    events = ['save', 'load seasonal', 'view on']
    for key, item in presses:
        call = dispatch(key, item)
        if call == 'exit':
            break
        if call:
            events.append(call)
    return events + ['keys cleared', 'close', 'load D731', 'close', 'view off']


def loads(name, current):
    """7A5D(name) copies the name into DS:D731 (7AA4 ... 7AB0) and loads the file D73E = D6EC + D731 (7AB5 ... 7AD6); it puts D6EC back (7AF2 ... 7AFE: 82 bytes, with DS:D731 inside it, F242) and D73E.
    The files the viewer loads: the one 14E2 names, then the one DS:D731 names (169F ... 16A4), which is the current game's, as it was before the first load. (T244 read this wrongly: `DS:D731` was taken as not put back; T245's run showed the current game and T246 read why.)"""
    return [T243.clip(name, NAME_LIMIT), T243.clip(current, NAME_LIMIT)]


def season_of(lines):
    return T243.season_of(lines)


def opens(sessions_):
    """[(folder, step index)] of the Returns pressed on the main menu with `Seasonal history` highlighted."""
    out = []
    for folder, steps in sessions_:
        for i, (_, st) in enumerate(steps[1:], 1):
            if st['keys'] == ['Return'] and any(h[1] == 'Seasonal history' for h in steps[i - 1][1]['highlighted']):
                out.append((folder, i))
    return out


def invariants(sessions_, record):
    """(the counts, the failures): what Return on `Seasonal history` gives in the committed sessions, and the file name the history year gives against the T61 record."""
    c, bad = collections.Counter(), []
    by_folder = dict(sessions_)
    files = record['files']
    for folder, i in opens(sessions_):
        steps = by_folder[folder]
        before, lines = T242.rows_of(steps[i - 1][1]), T242.rows_of(steps[i][1])
        after = T242.rows_of(steps[i + 1][1]) if i + 1 < len(steps) else None
        c['opened'] += 1
        if lines == notice_screen(before):
            c['no history message'] += 1
            if after == before:
                c['menu after the key'] += 1
            else:
                bad.append((steps[i + 1][0], 'menu after the key'))
            continue
        label = YEAR_LABEL.search(lines[0].rstrip())
        year = season_of(before)
        if not label or not lines[0].lstrip().startswith(TITLE) or not year:
            bad.append((steps[i][0], 'screen'))
            continue
        c['history screen'] += 1
        if (int(label.group(1)), label.group(2)) == (year[0] - 1, T243.two_digits(year[0])):
            c['year of the first record'] += 1
        else:
            bad.append((steps[i][0], 'year', label.groups(), year))
        if after is not None and steps[i + 1][1]['keys'] == ['Escape']:
            if after == before:
                c['menu after Escape'] += 1
            else:
                bad.append((steps[i + 1][0], 'menu after Escape'))
        if folder == record['capture'].rsplit('/', 1)[0]:
            name = T243.seasonal_name(T242.game_of(before) + EXTENSION, year[0])
            if name in files:
                c['name is the seasonal file'] += 1
            else:
                bad.append((steps[i][0], 'file', name, sorted(files)))
    return {k: v for k, v in sorted(c.items()) if v}, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T244 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T244 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, the {len(TABLE_SHAS)} table')
    counts, bad = invariants(T242.all_sessions(), json.loads(T243.RECORD_FILES.read_text()))
    if bad or not counts:
        raise SystemExit(f'T244 FAILED: the committed screens contradict the rules: {bad[:5]}')
    print(f'T244 screens ok: {counts}')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != counts:
        raise SystemExit('T244 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T244', 'counts': counts}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
