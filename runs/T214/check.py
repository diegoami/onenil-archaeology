#!/usr/bin/env python3
"""T214: the scout's screens (the conditions screen 01EF:1569, the result list, the keys) and the bid-entry gates 01EF:0D49 (F211).

    python3 runs/T214/check.py --check       the listing and the tables (committed), the session of T50 replayed through the model (committed), then (with .cache) the gates on the supplied save and the saves
    python3 runs/T214/check.py --record      write screens-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F211 cites are present, with the four message strings.
2. The tables (committed, static data dump): the cursor graph DS:014B (left) and DS:0171 (right), the highlight cells DS:0125, DS:0197, DS:01BD, the pair offsets DS:A338 and the minimum squads DS:A262 are pinned by digest.
3. The screen (committed, `runs/T50/session-r0001/step-0048.json`): each cursor id's highlight cell (row, column, width) holds the label of one flag and is followed by that flag's mark, K[id - 1].
4. The session (committed, T50 steps 48-63): the model of the conditions screen, the result list and the entry to the bid screen, fed the keys of the steps, shows each step's screen: the marks, the selected player, the bid screen.
5. The gates (private, .cache; rule 14): the supplied save passes the three gates for the players whose bid screens T50 opened; the nine saves' counts show where the gates would refuse.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
import ast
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


T213 = _load(213)
T189, T193, T197, T211 = T213.T189, T213.T193, T213.T197, T213.T211
DS = T189.DS
RECORD = HERE / 'screens-r0001.json'
T50 = ROOT / 'runs/T50/session-r0001'
CODE = ROOT / 'static/1-0-exe/code'
TABLE_SHAS = {
    (0x14B, 38): 'f3b08dd715d6bf4d4303f2f5471f54a3b69ee5de212afc02498fef837f079fa2',
    (0x171, 38): 'c016e822b907415dea88d58f6fe1a774f6d576c324add7c9fdf3620945d9b4b4',
    (0x125, 38): 'a057c19fd71e60420f9345d43650d9f917878e82503bfabad0f654b647ca53f3',
    (0x197, 38): '7d41ab52983106b36327f2316f6238f87eb8715a54147eb8fe87be18ca4e7500',
    (0x1BD, 38): '55263fb793a60ab0903f4087f50af60273eb042c26a54ca2ed560affca856cd6',
    (0xA338, 2): '437cb43a30226e639b33d84533cfc3ddd970a40055b9c8c0bf7e3795cf184eb6',
    (0xA262, 16): 'bbdd83a4cbdd21b7f590a34dbce0d9f5fbad639340f7f3835e6aca541603c25e',
}
TEXTS = [   # (file, address, the string): the messages the screens and the gates print
    ('seg_01EF_01.asm', '0D02', 'Your chairman thinks you have enough players'),
    ('seg_01EF_01.asm', '0D2F', " doesn't want to join you"),
    ('seg_01EF_02.asm', '1524', "You don't have a scout"),
    ('seg_01EF_02.asm', '153B', 'There are no players fitting these conditions'),
]

CITED = [   # (file, address, the listing's text)
    ('seg_01EF_02.asm', '0D49', 'enter 0x100, 0'),
    ('seg_01EF_02.asm', '0D4D', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '0D51', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0D55', 'xor ah, ah'),
    ('seg_01EF_02.asm', '0D57', 'push ax'),
    ('seg_01EF_02.asm', '0D58', 'call far 1B55:5CFB'),
    ('seg_01EF_02.asm', '0D5D', 'or al, al'),
    ('seg_01EF_02.asm', '0D5F', 'jne 0xdae'),
    ('seg_01EF_02.asm', '0D61', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '0D65', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '0D69', 'xor ah, ah'),
    ('seg_01EF_02.asm', '0D6B', 'push ax'),
    ('seg_01EF_02.asm', '0D6C', 'call far 1B55:5DC7'),
    ('seg_01EF_02.asm', '0D71', 'push ax'),
    ('seg_01EF_02.asm', '0D72', 'mov di, 0xd02'),
    ('seg_01EF_02.asm', '0D75', 'push cs'),
    ('seg_01EF_02.asm', '0D76', 'push di'),
    ('seg_01EF_02.asm', '0D77', 'call far 232A:0098'),
    ('seg_01EF_02.asm', '0D7C', 'or al, al'),
    ('seg_01EF_02.asm', '0D7E', 'jne 0xdae'),
    ('seg_01EF_02.asm', '0D80', 'push word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '0D83', 'call 0x6a2'),
    ('seg_01EF_02.asm', '0D86', 'push ax'),
    ('seg_01EF_02.asm', '0D87', 'lea di, [bp - 0x100]'),
    ('seg_01EF_02.asm', '0D8B', 'push ss'),
    ('seg_01EF_02.asm', '0D8C', 'push di'),
    ('seg_01EF_02.asm', '0D8D', 'push word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '0D90', 'call far 1B55:44DC'),
    ('seg_01EF_02.asm', '0D95', 'mov di, 0xd2f'),
    ('seg_01EF_02.asm', '0D98', 'push cs'),
    ('seg_01EF_02.asm', '0D99', 'push di'),
    ('seg_01EF_02.asm', '0D9A', 'call far 26C9:0BD2'),
    ('seg_01EF_02.asm', '0D9F', 'call far 232A:0098'),
    ('seg_01EF_02.asm', '0DA4', 'or al, al'),
    ('seg_01EF_02.asm', '0DA6', 'jne 0xdae'),
    ('seg_01EF_02.asm', '0DA8', 'push word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '0DAB', 'call 0xb1f'),
    ('seg_01EF_02.asm', '0DAE', 'leave'),
    ('seg_01EF_02.asm', '0DAF', 'ret 2'),
    ('seg_01EF_02.asm', '0DB2', 'enter 2, 0'),
    ('seg_01EF_02.asm', '0DB6', 'push word ptr [bp + 0xc]'),
    ('seg_01EF_02.asm', '0DB9', 'push word ptr [bp + 8]'),
    ('seg_01EF_02.asm', '0DBC', 'call 0x626'),
    ('seg_01EF_02.asm', '0DBF', 'mov ax, word ptr [bp + 0xc]'),
    ('seg_01EF_02.asm', '0DC2', 'add ax, word ptr [bp + 0xa]'),
    ('seg_01EF_02.asm', '0DC5', 'dec ax'),
    ('seg_01EF_02.asm', '0DC6', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_02.asm', '0DC9', 'push word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '0DCC', 'push 1'),
    ('seg_01EF_02.asm', '0DCE', 'push word ptr [0xd686]'),
    ('seg_01EF_02.asm', '0DD2', 'push 0x18'),
    ('seg_01EF_02.asm', '0DD4', 'push 0x3c'),
    ('seg_01EF_02.asm', '0DD6', 'call far 232A:0167'),
    ('seg_01EF_02.asm', '0DDB', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_01EF_02.asm', '0DDE', 'add ax, 3'),
    ('seg_01EF_02.asm', '0DE1', 'push ax'),
    ('seg_01EF_02.asm', '0DE2', 'push 0x3b'),
    ('seg_01EF_02.asm', '0DE4', 'push 0xe'),
    ('seg_01EF_02.asm', '0DE6', 'call far 232A:0203'),
    ('seg_01EF_02.asm', '0DEB', 'cmp word ptr [0xd686], 0'),
    ('seg_01EF_02.asm', '0DF0', 'jne 0xdfb'),
    ('seg_01EF_02.asm', '0DF2', 'push 0'),
    ('seg_01EF_02.asm', '0DF4', 'call far 0AB9:95B3'),
    ('seg_01EF_02.asm', '0DF9', 'jmp 0xe09'),
    ('seg_01EF_02.asm', '0DFB', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '0DFE', 'shl di, 1'),
    ('seg_01EF_02.asm', '0E00', 'push word ptr [di - 0x2e26]'),
    ('seg_01EF_02.asm', '0E04', 'call far 0AB9:95B3'),
    ('seg_01EF_02.asm', '0E09', 'mov di, 0x24c4'),
    ('seg_01EF_02.asm', '0E0C', 'push ds'),
    ('seg_01EF_02.asm', '0E0D', 'push di'),
    ('seg_01EF_02.asm', '0E0E', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '0E11', 'push ds'),
    ('seg_01EF_02.asm', '0E12', 'push di'),
    ('seg_01EF_02.asm', '0E13', 'call far 232A:052F'),
    ('seg_01EF_02.asm', '0E18', 'cmp word ptr [bp + 8], 2'),
    ('seg_01EF_02.asm', '0E1C', 'jne 0xe3c'),
    ('seg_01EF_02.asm', '0E1E', 'mov di, 0x2b5a'),
    ('seg_01EF_02.asm', '0E21', 'push ds'),
    ('seg_01EF_02.asm', '0E22', 'push di'),
    ('seg_01EF_02.asm', '0E23', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '0E26', 'push ds'),
    ('seg_01EF_02.asm', '0E27', 'push di'),
    ('seg_01EF_02.asm', '0E28', 'call far 232A:052F'),
    ('seg_01EF_02.asm', '0E2D', 'mov di, 0x2b64'),
    ('seg_01EF_02.asm', '0E30', 'push ds'),
    ('seg_01EF_02.asm', '0E31', 'push di'),
    ('seg_01EF_02.asm', '0E32', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '0E35', 'push ds'),
    ('seg_01EF_02.asm', '0E36', 'push di'),
    ('seg_01EF_02.asm', '0E37', 'call far 232A:052F'),
    ('seg_01EF_02.asm', '0E3C', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_02.asm', '0E40', 'push es'),
    ('seg_01EF_02.asm', '0E41', 'push di'),
    ('seg_01EF_02.asm', '0E42', 'les di, ptr [0xdd58]'),
    ('seg_01EF_02.asm', '0E46', 'push es'),
    ('seg_01EF_02.asm', '0E47', 'push di'),
    ('seg_01EF_02.asm', '0E48', 'push 0xfa0'),
    ('seg_01EF_02.asm', '0E4B', 'call far 26C9:0A12'),
    ('seg_01EF_02.asm', '0E50', 'call far 232A:099B'),
    ('seg_01EF_02.asm', '0E55', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_02.asm', '0E5A', 'mov al, 0'),
    ('seg_01EF_02.asm', '0E5C', 'jne 0xe5f'),
    ('seg_01EF_02.asm', '0E5E', 'inc ax'),
    ('seg_01EF_02.asm', '0E5F', 'les di, ptr [bp + 4]'),
    ('seg_01EF_02.asm', '0E62', 'mov byte ptr es:[di], al'),
    ('seg_01EF_02.asm', '0E65', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_01EF_02.asm', '0E6A', 'jne 0xe79'),
    ('seg_01EF_02.asm', '0E6C', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_01EF_02.asm', '0E71', 'mov al, 0'),
    ('seg_01EF_02.asm', '0E73', 'jne 0xe76'),
    ('seg_01EF_02.asm', '0E75', 'inc ax'),
    ('seg_01EF_02.asm', '0E76', 'mov byte ptr [0x9a2a], al'),
    ('seg_01EF_02.asm', '0E79', 'leave'),
    ('seg_01EF_02.asm', '0E7A', 'ret 0xa'),
    ('seg_01EF_02.asm', '1569', 'enter 0x11c, 0'),
    ('seg_01EF_02.asm', '156D', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1571', 'mov word ptr [bp - 0x18], di'),
    ('seg_01EF_02.asm', '1574', 'mov word ptr [bp - 0x16], es'),
    ('seg_01EF_02.asm', '1577', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '157B', 'xor ah, ah'),
    ('seg_01EF_02.asm', '157D', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '1580', 'add di, ax'),
    ('seg_01EF_02.asm', '1582', 'add di, 0x83'),
    ('seg_01EF_02.asm', '1586', 'mov word ptr [bp - 0x1c], di'),
    ('seg_01EF_02.asm', '1589', 'mov word ptr [bp - 0x1a], es'),
    ('seg_01EF_02.asm', '158C', 'les di, ptr [bp - 0x18]'),
    ('seg_01EF_02.asm', '158F', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1593', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1595', 'mov di, ax'),
    ('seg_01EF_02.asm', '1597', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_02.asm', '159B', 'xor ah, ah'),
    ('seg_01EF_02.asm', '159D', 'mov word ptr [bp - 4], ax'),
    ('seg_01EF_02.asm', '15A0', 'cmp word ptr [bp - 4], 0'),
    ('seg_01EF_02.asm', '15A4', 'je 0x15c9'),
    ('seg_01EF_02.asm', '15A6', 'imul ax, word ptr [bp - 4], 0x3e'),
    ('seg_01EF_02.asm', '15AA', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_02.asm', '15AE', 'add di, ax'),
    ('seg_01EF_02.asm', '15B0', 'cmp word ptr es:[di - 0x10], 0'),
    ('seg_01EF_02.asm', '15B5', 'mov al, 0'),
    ('seg_01EF_02.asm', '15B7', 'jne 0x15ba'),
    ('seg_01EF_02.asm', '15B9', 'inc ax'),
    ('seg_01EF_02.asm', '15BA', 'push ax'),
    ('seg_01EF_02.asm', '15BB', 'mov di, 0x1524'),
    ('seg_01EF_02.asm', '15BE', 'push cs'),
    ('seg_01EF_02.asm', '15BF', 'push di'),
    ('seg_01EF_02.asm', '15C0', 'call far 232A:0098'),
    ('seg_01EF_02.asm', '15C5', 'or al, al'),
    ('seg_01EF_02.asm', '15C7', 'je 0x15cc'),
    ('seg_01EF_02.asm', '15C9', 'jmp 0x198c'),
    ('seg_01EF_02.asm', '15CC', 'mov byte ptr [bp - 0xb], 0'),
    ('seg_01EF_02.asm', '15D0', 'les di, ptr [bp - 0x18]'),
    ('seg_01EF_02.asm', '15D3', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '15D7', 'xor ah, ah'),
    ('seg_01EF_02.asm', '15D9', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '15DC', 'add di, ax'),
    ('seg_01EF_02.asm', '15DE', 'lea ax, es:[di + 0x83]'),
    ('seg_01EF_02.asm', '15E3', 'mov dx, es'),
    ('seg_01EF_02.asm', '15E5', 'mov word ptr [bp - 0x10], ax'),
    ('seg_01EF_02.asm', '15E8', 'mov word ptr [bp - 0xe], dx'),
    ('seg_01EF_02.asm', '15EB', 'mov byte ptr [0x1e3], 0x1d'),
    ('seg_01EF_02.asm', '15F0', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '15F3', 'xor ah, ah'),
    ('seg_01EF_02.asm', '15F5', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_02.asm', '15F8', 'add di, ax'),
    ('seg_01EF_02.asm', '15FA', 'mov byte ptr es:[di - 1], 0'),
    ('seg_01EF_02.asm', '15FF', 'mov di, 0x6322'),
    ('seg_01EF_02.asm', '1602', 'push ds'),
    ('seg_01EF_02.asm', '1603', 'push di'),
    ('seg_01EF_02.asm', '1604', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '1607', 'push ds'),
    ('seg_01EF_02.asm', '1608', 'push di'),
    ('seg_01EF_02.asm', '1609', 'call far 232A:052F'),
    ('seg_01EF_02.asm', '160E', 'mov di, 0x3ebc'),
    ('seg_01EF_02.asm', '1611', 'push ds'),
    ('seg_01EF_02.asm', '1612', 'push di'),
    ('seg_01EF_02.asm', '1613', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '1616', 'push ds'),
    ('seg_01EF_02.asm', '1617', 'push di'),
    ('seg_01EF_02.asm', '1618', 'call far 232A:052F'),
    ('seg_01EF_02.asm', '161D', 'xor ax, ax'),
    ('seg_01EF_02.asm', '161F', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_02.asm', '1622', 'jmp 0x1627'),
    ('seg_01EF_02.asm', '1624', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1627', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '162A', 'mov al, byte ptr [di - 0x78f8]'),
    ('seg_01EF_02.asm', '162E', 'push ax'),
    ('seg_01EF_02.asm', '162F', 'imul di, word ptr [bp - 2], 0x13'),
    ('seg_01EF_02.asm', '1633', 'add di, 0x8724'),
    ('seg_01EF_02.asm', '1637', 'push ds'),
    ('seg_01EF_02.asm', '1638', 'push di'),
    ('seg_01EF_02.asm', '1639', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '163C', 'add ax, 9'),
    ('seg_01EF_02.asm', '163F', 'mov di, ax'),
    ('seg_01EF_02.asm', '1641', 'mov al, byte ptr [di + 0x125]'),
    ('seg_01EF_02.asm', '1645', 'push ax'),
    ('seg_01EF_02.asm', '1646', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1649', 'add ax, 9'),
    ('seg_01EF_02.asm', '164C', 'mov di, ax'),
    ('seg_01EF_02.asm', '164E', 'mov al, byte ptr [di + 0x197]'),
    ('seg_01EF_02.asm', '1652', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1654', 'inc ax'),
    ('seg_01EF_02.asm', '1655', 'push ax'),
    ('seg_01EF_02.asm', '1656', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '1659', 'push ds'),
    ('seg_01EF_02.asm', '165A', 'push di'),
    ('seg_01EF_02.asm', '165B', 'call far 232A:041B'),
    ('seg_01EF_02.asm', '1660', 'cmp word ptr [bp - 2], 0xd'),
    ('seg_01EF_02.asm', '1664', 'jne 0x1624'),
    ('seg_01EF_02.asm', '1666', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_02.asm', '166B', 'jmp 0x1670'),
    ('seg_01EF_02.asm', '166D', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1670', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1673', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '1676', 'add di, ax'),
    ('seg_01EF_02.asm', '1678', 'mov al, byte ptr es:[di + 0x1c]'),
    ('seg_01EF_02.asm', '167C', 'cwde'),
    ('seg_01EF_02.asm', '167D', 'mov di, ax'),
    ('seg_01EF_02.asm', '167F', 'mov al, byte ptr [di + 0x124]'),
    ('seg_01EF_02.asm', '1683', 'push ax'),
    ('seg_01EF_02.asm', '1684', 'lea di, [bp - 0x11c]'),
    ('seg_01EF_02.asm', '1688', 'push ss'),
    ('seg_01EF_02.asm', '1689', 'push di'),
    ('seg_01EF_02.asm', '168A', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '168D', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '1690', 'add di, ax'),
    ('seg_01EF_02.asm', '1692', 'mov al, byte ptr es:[di + 0x1c]'),
    ('seg_01EF_02.asm', '1696', 'cwde'),
    ('seg_01EF_02.asm', '1697', 'mov di, ax'),
    ('seg_01EF_02.asm', '1699', 'mov al, byte ptr [di + 0x122]'),
    ('seg_01EF_02.asm', '169D', 'push ax'),
    ('seg_01EF_02.asm', '169E', 'call far 26C9:0C6F'),
    ('seg_01EF_02.asm', '16A3', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '16A6', 'add ax, 0x1d'),
    ('seg_01EF_02.asm', '16A9', 'mov di, ax'),
    ('seg_01EF_02.asm', '16AB', 'mov al, byte ptr [di + 0x125]'),
    ('seg_01EF_02.asm', '16AF', 'push ax'),
    ('seg_01EF_02.asm', '16B0', 'push 0x4e'),
    ('seg_01EF_02.asm', '16B2', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '16B5', 'push ds'),
    ('seg_01EF_02.asm', '16B6', 'push di'),
    ('seg_01EF_02.asm', '16B7', 'call far 232A:041B'),
    ('seg_01EF_02.asm', '16BC', 'cmp word ptr [bp - 2], 8'),
    ('seg_01EF_02.asm', '16C0', 'jne 0x166d'),
    ('seg_01EF_02.asm', '16C2', 'xor ax, ax'),
    ('seg_01EF_02.asm', '16C4', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_02.asm', '16C7', 'jmp 0x16cc'),
    ('seg_01EF_02.asm', '16C9', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '16CC', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '16CF', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '16D2', 'add di, ax'),
    ('seg_01EF_02.asm', '16D4', 'mov al, byte ptr es:[di + 8]'),
    ('seg_01EF_02.asm', '16D8', 'cwde'),
    ('seg_01EF_02.asm', '16D9', 'mov di, ax'),
    ('seg_01EF_02.asm', '16DB', 'mov al, byte ptr [di + 0x124]'),
    ('seg_01EF_02.asm', '16DF', 'push ax'),
    ('seg_01EF_02.asm', '16E0', 'lea di, [bp - 0x11c]'),
    ('seg_01EF_02.asm', '16E4', 'push ss'),
    ('seg_01EF_02.asm', '16E5', 'push di'),
    ('seg_01EF_02.asm', '16E6', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '16E9', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '16EC', 'add di, ax'),
    ('seg_01EF_02.asm', '16EE', 'mov al, byte ptr es:[di + 8]'),
    ('seg_01EF_02.asm', '16F2', 'cwde'),
    ('seg_01EF_02.asm', '16F3', 'mov di, ax'),
    ('seg_01EF_02.asm', '16F5', 'mov al, byte ptr [di + 0x122]'),
    ('seg_01EF_02.asm', '16F9', 'push ax'),
    ('seg_01EF_02.asm', '16FA', 'call far 26C9:0C6F'),
    ('seg_01EF_02.asm', '16FF', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1702', 'add ax, 9'),
    ('seg_01EF_02.asm', '1705', 'mov di, ax'),
    ('seg_01EF_02.asm', '1707', 'mov al, byte ptr [di + 0x125]'),
    ('seg_01EF_02.asm', '170B', 'push ax'),
    ('seg_01EF_02.asm', '170C', 'push 0x31'),
    ('seg_01EF_02.asm', '170E', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '1711', 'push ds'),
    ('seg_01EF_02.asm', '1712', 'push di'),
    ('seg_01EF_02.asm', '1713', 'call far 232A:041B'),
    ('seg_01EF_02.asm', '1718', 'cmp word ptr [bp - 2], 0xd'),
    ('seg_01EF_02.asm', '171C', 'jne 0x16c9'),
    ('seg_01EF_02.asm', '171E', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_02.asm', '1723', 'jmp 0x1728'),
    ('seg_01EF_02.asm', '1725', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1728', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '172B', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '172E', 'add di, ax'),
    ('seg_01EF_02.asm', '1730', 'mov al, byte ptr es:[di - 1]'),
    ('seg_01EF_02.asm', '1734', 'cwde'),
    ('seg_01EF_02.asm', '1735', 'mov di, ax'),
    ('seg_01EF_02.asm', '1737', 'mov al, byte ptr [di + 0x124]'),
    ('seg_01EF_02.asm', '173B', 'push ax'),
    ('seg_01EF_02.asm', '173C', 'lea di, [bp - 0x11c]'),
    ('seg_01EF_02.asm', '1740', 'push ss'),
    ('seg_01EF_02.asm', '1741', 'push di'),
    ('seg_01EF_02.asm', '1742', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1745', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '1748', 'add di, ax'),
    ('seg_01EF_02.asm', '174A', 'mov al, byte ptr es:[di - 1]'),
    ('seg_01EF_02.asm', '174E', 'cwde'),
    ('seg_01EF_02.asm', '174F', 'mov di, ax'),
    ('seg_01EF_02.asm', '1751', 'mov al, byte ptr [di + 0x122]'),
    ('seg_01EF_02.asm', '1755', 'push ax'),
    ('seg_01EF_02.asm', '1756', 'call far 26C9:0C6F'),
    ('seg_01EF_02.asm', '175B', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '175E', 'mov al, byte ptr [di + 0x125]'),
    ('seg_01EF_02.asm', '1762', 'push ax'),
    ('seg_01EF_02.asm', '1763', 'push 0x1a'),
    ('seg_01EF_02.asm', '1765', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '1768', 'push ds'),
    ('seg_01EF_02.asm', '1769', 'push di'),
    ('seg_01EF_02.asm', '176A', 'call far 232A:041B'),
    ('seg_01EF_02.asm', '176F', 'cmp word ptr [bp - 2], 8'),
    ('seg_01EF_02.asm', '1773', 'jne 0x1725'),
    ('seg_01EF_02.asm', '1775', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_02.asm', '177A', 'jmp 0x177f'),
    ('seg_01EF_02.asm', '177C', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '177F', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1782', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '1785', 'add di, ax'),
    ('seg_01EF_02.asm', '1787', 'mov al, byte ptr es:[di + 0x15]'),
    ('seg_01EF_02.asm', '178B', 'cwde'),
    ('seg_01EF_02.asm', '178C', 'mov di, ax'),
    ('seg_01EF_02.asm', '178E', 'mov al, byte ptr [di + 0x124]'),
    ('seg_01EF_02.asm', '1792', 'push ax'),
    ('seg_01EF_02.asm', '1793', 'lea di, [bp - 0x11c]'),
    ('seg_01EF_02.asm', '1797', 'push ss'),
    ('seg_01EF_02.asm', '1798', 'push di'),
    ('seg_01EF_02.asm', '1799', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '179C', 'les di, ptr [bp - 0x1c]'),
    ('seg_01EF_02.asm', '179F', 'add di, ax'),
    ('seg_01EF_02.asm', '17A1', 'mov al, byte ptr es:[di + 0x15]'),
    ('seg_01EF_02.asm', '17A5', 'cwde'),
    ('seg_01EF_02.asm', '17A6', 'mov di, ax'),
    ('seg_01EF_02.asm', '17A8', 'mov al, byte ptr [di + 0x122]'),
    ('seg_01EF_02.asm', '17AC', 'push ax'),
    ('seg_01EF_02.asm', '17AD', 'call far 26C9:0C6F'),
    ('seg_01EF_02.asm', '17B2', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '17B5', 'add ax, 0x16'),
    ('seg_01EF_02.asm', '17B8', 'mov di, ax'),
    ('seg_01EF_02.asm', '17BA', 'mov al, byte ptr [di + 0x125]'),
    ('seg_01EF_02.asm', '17BE', 'push ax'),
    ('seg_01EF_02.asm', '17BF', 'push 0x3d'),
    ('seg_01EF_02.asm', '17C1', 'mov di, 0xdd5c'),
    ('seg_01EF_02.asm', '17C4', 'push ds'),
    ('seg_01EF_02.asm', '17C5', 'push di'),
    ('seg_01EF_02.asm', '17C6', 'call far 232A:041B'),
    ('seg_01EF_02.asm', '17CB', 'cmp word ptr [bp - 2], 6'),
    ('seg_01EF_02.asm', '17CF', 'jne 0x177c'),
    ('seg_01EF_02.asm', '17D1', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '17D4', 'xor ah, ah'),
    ('seg_01EF_02.asm', '17D6', 'mov di, ax'),
    ('seg_01EF_02.asm', '17D8', 'mov al, byte ptr [di + 0x125]'),
    ('seg_01EF_02.asm', '17DC', 'xor ah, ah'),
    ('seg_01EF_02.asm', '17DE', 'push ax'),
    ('seg_01EF_02.asm', '17DF', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '17E2', 'xor ah, ah'),
    ('seg_01EF_02.asm', '17E4', 'mov di, ax'),
    ('seg_01EF_02.asm', '17E6', 'mov al, byte ptr [di + 0x197]'),
    ('seg_01EF_02.asm', '17EA', 'xor ah, ah'),
    ('seg_01EF_02.asm', '17EC', 'push ax'),
    ('seg_01EF_02.asm', '17ED', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '17F0', 'xor ah, ah'),
    ('seg_01EF_02.asm', '17F2', 'mov di, ax'),
    ('seg_01EF_02.asm', '17F4', 'mov al, byte ptr [di + 0x1bd]'),
    ('seg_01EF_02.asm', '17F8', 'xor ah, ah'),
    ('seg_01EF_02.asm', '17FA', 'push ax'),
    ('seg_01EF_02.asm', '17FB', 'call far 232A:0203'),
    ('seg_01EF_02.asm', '1800', 'les di, ptr [0xdd5c]'),
    ('seg_01EF_02.asm', '1804', 'push es'),
    ('seg_01EF_02.asm', '1805', 'push di'),
    ('seg_01EF_02.asm', '1806', 'les di, ptr [0xdd58]'),
    ('seg_01EF_02.asm', '180A', 'push es'),
    ('seg_01EF_02.asm', '180B', 'push di'),
    ('seg_01EF_02.asm', '180C', 'push 0xfa0'),
    ('seg_01EF_02.asm', '180F', 'call far 26C9:0A12'),
    ('seg_01EF_02.asm', '1814', 'call far 232A:099B'),
    ('seg_01EF_02.asm', '1819', 'cmp byte ptr [0xde88], 7'),
    ('seg_01EF_02.asm', '181E', 'jne 0x1830'),
    ('seg_01EF_02.asm', '1820', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '1823', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1825', 'mov di, ax'),
    ('seg_01EF_02.asm', '1827', 'mov al, byte ptr [di + 0x14b]'),
    ('seg_01EF_02.asm', '182B', 'mov byte ptr [0x1e3], al'),
    ('seg_01EF_02.asm', '182E', 'jmp 0x185f'),
    ('seg_01EF_02.asm', '1830', 'cmp byte ptr [0xde88], 8'),
    ('seg_01EF_02.asm', '1835', 'jne 0x1847'),
    ('seg_01EF_02.asm', '1837', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '183A', 'xor ah, ah'),
    ('seg_01EF_02.asm', '183C', 'mov di, ax'),
    ('seg_01EF_02.asm', '183E', 'mov al, byte ptr [di + 0x171]'),
    ('seg_01EF_02.asm', '1842', 'mov byte ptr [0x1e3], al'),
    ('seg_01EF_02.asm', '1845', 'jmp 0x185f'),
    ('seg_01EF_02.asm', '1847', 'cmp byte ptr [0xde88], 1'),
    ('seg_01EF_02.asm', '184C', 'jne 0x1853'),
    ('seg_01EF_02.asm', '184E', 'jmp 0x198c'),
    ('seg_01EF_02.asm', '1853', 'mov di, 0x1e3'),
    ('seg_01EF_02.asm', '1856', 'push ds'),
    ('seg_01EF_02.asm', '1857', 'push di'),
    ('seg_01EF_02.asm', '1858', 'push 0x25'),
    ('seg_01EF_02.asm', '185A', 'call far 232A:0EC4'),
    ('seg_01EF_02.asm', '185F', 'cmp byte ptr [0xde88], 2'),
    ('seg_01EF_02.asm', '1864', 'jne 0x18dd'),
    ('seg_01EF_02.asm', '1866', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '1869', 'xor ah, ah'),
    ('seg_01EF_02.asm', '186B', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_02.asm', '186E', 'add di, ax'),
    ('seg_01EF_02.asm', '1870', 'cmp byte ptr es:[di - 1], 0'),
    ('seg_01EF_02.asm', '1875', 'mov al, 0'),
    ('seg_01EF_02.asm', '1877', 'jne 0x187a'),
    ('seg_01EF_02.asm', '1879', 'inc ax'),
    ('seg_01EF_02.asm', '187A', 'mov dl, al'),
    ('seg_01EF_02.asm', '187C', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '187F', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1881', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_02.asm', '1884', 'add di, ax'),
    ('seg_01EF_02.asm', '1886', 'mov byte ptr es:[di - 1], dl'),
    ('seg_01EF_02.asm', '188A', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '188D', 'cmp al, 0x1e'),
    ('seg_01EF_02.asm', '188F', 'jb 0x18dd'),
    ('seg_01EF_02.asm', '1891', 'cmp al, 0x25'),
    ('seg_01EF_02.asm', '1893', 'ja 0x18dd'),
    ('seg_01EF_02.asm', '1895', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '1898', 'shr al, 1'),
    ('seg_01EF_02.asm', '189A', 'mov al, 0'),
    ('seg_01EF_02.asm', '189C', 'jae 0x189f'),
    ('seg_01EF_02.asm', '189E', 'inc ax'),
    ('seg_01EF_02.asm', '189F', 'xor ah, ah'),
    ('seg_01EF_02.asm', '18A1', 'mov dx, ax'),
    ('seg_01EF_02.asm', '18A3', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '18A6', 'xor ah, ah'),
    ('seg_01EF_02.asm', '18A8', 'sub ax, dx'),
    ('seg_01EF_02.asm', '18AA', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_02.asm', '18AD', 'add di, ax'),
    ('seg_01EF_02.asm', '18AF', 'mov al, byte ptr es:[di - 1]'),
    ('seg_01EF_02.asm', '18B3', 'cwde'),
    ('seg_01EF_02.asm', '18B4', 'or ax, ax'),
    ('seg_01EF_02.asm', '18B6', 'jne 0x18dd'),
    ('seg_01EF_02.asm', '18B8', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '18BB', 'shr al, 1'),
    ('seg_01EF_02.asm', '18BD', 'mov al, 0'),
    ('seg_01EF_02.asm', '18BF', 'jb 0x18c2'),
    ('seg_01EF_02.asm', '18C1', 'inc ax'),
    ('seg_01EF_02.asm', '18C2', 'cwde'),
    ('seg_01EF_02.asm', '18C3', 'mov di, ax'),
    ('seg_01EF_02.asm', '18C5', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_01EF_02.asm', '18C9', 'cwde'),
    ('seg_01EF_02.asm', '18CA', 'mov dx, ax'),
    ('seg_01EF_02.asm', '18CC', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '18CF', 'xor ah, ah'),
    ('seg_01EF_02.asm', '18D1', 'add ax, dx'),
    ('seg_01EF_02.asm', '18D3', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_02.asm', '18D6', 'add di, ax'),
    ('seg_01EF_02.asm', '18D8', 'mov byte ptr es:[di - 1], 1'),
    ('seg_01EF_02.asm', '18DD', 'les di, ptr [bp - 0x10]'),
    ('seg_01EF_02.asm', '18E0', 'cmp byte ptr es:[di + 0x1c], 0'),
    ('seg_01EF_02.asm', '18E5', 'jne 0x18ea'),
    ('seg_01EF_02.asm', '18E7', 'jmp 0x160e'),
    ('seg_01EF_02.asm', '18EA', 'push bp'),
    ('seg_01EF_02.asm', '18EB', 'call 0x13bd'),
    ('seg_01EF_02.asm', '18EE', 'cmp word ptr [0xd686], 0'),
    ('seg_01EF_02.asm', '18F3', 'mov al, 0'),
    ('seg_01EF_02.asm', '18F5', 'jne 0x18f8'),
    ('seg_01EF_02.asm', '18F7', 'inc ax'),
    ('seg_01EF_02.asm', '18F8', 'push ax'),
    ('seg_01EF_02.asm', '18F9', 'mov di, 0x153b'),
    ('seg_01EF_02.asm', '18FC', 'push cs'),
    ('seg_01EF_02.asm', '18FD', 'push di'),
    ('seg_01EF_02.asm', '18FE', 'call far 232A:0098'),
    ('seg_01EF_02.asm', '1903', 'or al, al'),
    ('seg_01EF_02.asm', '1905', 'je 0x190a'),
    ('seg_01EF_02.asm', '1907', 'jmp 0x1989'),
    ('seg_01EF_02.asm', '190A', 'push word ptr [bp - 6]'),
    ('seg_01EF_02.asm', '190D', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '1910', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1912', 'push ax'),
    ('seg_01EF_02.asm', '1913', 'push 2'),
    ('seg_01EF_02.asm', '1915', 'lea di, [bp - 0xb]'),
    ('seg_01EF_02.asm', '1918', 'push ss'),
    ('seg_01EF_02.asm', '1919', 'push di'),
    ('seg_01EF_02.asm', '191A', 'call 0xdb2'),
    ('seg_01EF_02.asm', '191D', 'cmp byte ptr [0xde88], 2'),
    ('seg_01EF_02.asm', '1922', 'je 0x193b'),
    ('seg_01EF_02.asm', '1924', 'mov di, 0x1e3'),
    ('seg_01EF_02.asm', '1927', 'push ds'),
    ('seg_01EF_02.asm', '1928', 'push di'),
    ('seg_01EF_02.asm', '1929', 'lea di, [bp - 6]'),
    ('seg_01EF_02.asm', '192C', 'push ss'),
    ('seg_01EF_02.asm', '192D', 'push di'),
    ('seg_01EF_02.asm', '192E', 'push 0x14'),
    ('seg_01EF_02.asm', '1930', 'push word ptr [0xd686]'),
    ('seg_01EF_02.asm', '1934', 'call far 232A:0FD7'),
    ('seg_01EF_02.asm', '1939', 'jmp 0x1983'),
    ('seg_01EF_02.asm', '193B', 'cmp word ptr [0xd686], 0'),
    ('seg_01EF_02.asm', '1940', 'jbe 0x1983'),
    ('seg_01EF_02.asm', '1942', 'mov al, byte ptr [0x1e3]'),
    ('seg_01EF_02.asm', '1945', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1947', 'add ax, word ptr [bp - 6]'),
    ('seg_01EF_02.asm', '194A', 'dec ax'),
    ('seg_01EF_02.asm', '194B', 'mov di, ax'),
    ('seg_01EF_02.asm', '194D', 'shl di, 1'),
    ('seg_01EF_02.asm', '194F', 'mov ax, word ptr [di - 0x2e26]'),
    ('seg_01EF_02.asm', '1953', 'mov word ptr [bp - 8], ax'),
    ('seg_01EF_02.asm', '1956', 'push word ptr [bp - 8]'),
    ('seg_01EF_02.asm', '1959', 'call 0xd49'),
    ('seg_01EF_02.asm', '195C', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1960', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1964', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1966', 'mov di, ax'),
    ('seg_01EF_02.asm', '1968', 'mov dl, byte ptr [di - 0x2347]'),
    ('seg_01EF_02.asm', '196C', 'mov ax, word ptr [bp - 8]'),
    ('seg_01EF_02.asm', '196F', 'shl ax, 3'),
    ('seg_01EF_02.asm', '1972', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_02.asm', '1976', 'add di, ax'),
    ('seg_01EF_02.asm', '1978', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_02.asm', '197B', 'cmp al, dl'),
    ('seg_01EF_02.asm', '197D', 'jne 0x1983'),
    ('seg_01EF_02.asm', '197F', 'push bp'),
    ('seg_01EF_02.asm', '1980', 'call 0x13bd'),
    ('seg_01EF_02.asm', '1983', 'cmp byte ptr [bp - 0xb], 0'),
    ('seg_01EF_02.asm', '1987', 'je 0x190a'),
    ('seg_01EF_02.asm', '1989', 'jmp 0x15eb'),
    ('seg_01EF_02.asm', '198C', 'leave'),
    ('seg_01EF_02.asm', '198D', 'retf'),
    ('seg_01EF_01.asm', '0626', 'enter 6, 0'),
    ('seg_01EF_01.asm', '062A', 'mov word ptr [bp - 4], 4'),
    ('seg_01EF_01.asm', '062F', 'mov di, 0x317c'),
    ('seg_01EF_01.asm', '0632', 'push ds'),
    ('seg_01EF_01.asm', '0633', 'push di'),
    ('seg_01EF_01.asm', '0634', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0637', 'push ds'),
    ('seg_01EF_01.asm', '0638', 'push di'),
    ('seg_01EF_01.asm', '0639', 'call far 232A:052F'),
    ('seg_01EF_01.asm', '063E', 'push 7'),
    ('seg_01EF_01.asm', '0640', 'imul di, word ptr [bp + 4], 9'),
    ('seg_01EF_01.asm', '0644', 'add di, 0xe4'),
    ('seg_01EF_01.asm', '0648', 'push ds'),
    ('seg_01EF_01.asm', '0649', 'push di'),
    ('seg_01EF_01.asm', '064A', 'push 2'),
    ('seg_01EF_01.asm', '064C', 'push 0x3c'),
    ('seg_01EF_01.asm', '064E', 'mov di, 0xdd5c'),
    ('seg_01EF_01.asm', '0651', 'push ds'),
    ('seg_01EF_01.asm', '0652', 'push di'),
    ('seg_01EF_01.asm', '0653', 'call far 232A:041B'),
    ('seg_01EF_01.asm', '0658', 'cmp word ptr [bp + 6], 0'),
    ('seg_01EF_01.asm', '065C', 'jbe 0x69e'),
    ('seg_01EF_01.asm', '065E', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '0661', 'add ax, 0x13'),
    ('seg_01EF_01.asm', '0664', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_01.asm', '0667', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_01.asm', '066A', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '066D', 'ja 0x69e'),
    ('seg_01EF_01.asm', '066F', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_01.asm', '0672', 'jmp 0x677'),
    ('seg_01EF_01.asm', '0674', 'inc word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0677', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '067A', 'cmp ax, word ptr [0xd686]'),
    ('seg_01EF_01.asm', '067E', 'ja 0x696'),
    ('seg_01EF_01.asm', '0680', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0683', 'shl di, 1'),
    ('seg_01EF_01.asm', '0685', 'push word ptr [di - 0x2e26]'),
    ('seg_01EF_01.asm', '0689', 'push word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '068C', 'push 0x3c'),
    ('seg_01EF_01.asm', '068E', 'call far 1B55:1FF1'),
    ('seg_01EF_01.asm', '0693', 'inc word ptr [bp - 4]'),
    ('seg_01EF_01.asm', '0696', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0699', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_01.asm', '069C', 'jne 0x674'),
    ('seg_01EF_01.asm', '069E', 'leave'),
    ('seg_01EF_01.asm', '069F', 'ret 4'),
    ('seg_01EF_01.asm', '06A2', 'enter 6, 0'),
    ('seg_01EF_01.asm', '06A6', 'mov ax, word ptr [bp + 4]'),
    ('seg_01EF_01.asm', '06A9', 'shl ax, 3'),
    ('seg_01EF_01.asm', '06AC', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '06B0', 'add di, ax'),
    ('seg_01EF_01.asm', '06B2', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_01.asm', '06B5', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_01.asm', '06B8', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '06BB', 'xor ah, ah'),
    ('seg_01EF_01.asm', '06BD', 'push ax'),
    ('seg_01EF_01.asm', '06BE', 'call far 1B55:0E7A'),
    ('seg_01EF_01.asm', '06C3', 'or al, al'),
    ('seg_01EF_01.asm', '06C5', 'jne 0x6fc'),
    ('seg_01EF_01.asm', '06C7', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '06CA', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '06CD', 'xor ah, ah'),
    ('seg_01EF_01.asm', '06CF', 'imul ax, ax, 0x3e'),
    ('seg_01EF_01.asm', '06D2', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '06D6', 'add di, ax'),
    ('seg_01EF_01.asm', '06D8', 'mov al, byte ptr es:[di - 7]'),
    ('seg_01EF_01.asm', '06DC', 'cwde'),
    ('seg_01EF_01.asm', '06DD', 'mov di, ax'),
    ('seg_01EF_01.asm', '06DF', 'mov dl, byte ptr [di - 0x5d9e]'),
    ('seg_01EF_01.asm', '06E3', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '06E6', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '06E9', 'xor ah, ah'),
    ('seg_01EF_01.asm', '06EB', 'imul ax, ax, 0x3e'),
    ('seg_01EF_01.asm', '06EE', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '06F2', 'add di, ax'),
    ('seg_01EF_01.asm', '06F4', 'mov al, byte ptr es:[di - 0xc]'),
    ('seg_01EF_01.asm', '06F8', 'cmp al, dl'),
    ('seg_01EF_01.asm', '06FA', 'jb 0x700'),
    ('seg_01EF_01.asm', '06FC', 'mov al, 0'),
    ('seg_01EF_01.asm', '06FE', 'jmp 0x702'),
    ('seg_01EF_01.asm', '0700', 'mov al, 1'),
    ('seg_01EF_01.asm', '0702', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_01.asm', '0705', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_01.asm', '0708', 'leave'),
    ('seg_01EF_01.asm', '0709', 'ret 2'),
    ('seg_1B55_09.asm', '5D5D', 'enter 2, 0'),
    ('seg_1B55_09.asm', '5D61', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_09.asm', '5D66', 'jmp 0x5d6b'),
    ('seg_1B55_09.asm', '5D68', 'inc word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5D6B', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5D6E', 'shl ax, 1'),
    ('seg_1B55_09.asm', '5D70', 'les di, ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5D73', 'add di, ax'),
    ('seg_1B55_09.asm', '5D75', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1B55_09.asm', '5D7A', 'je 0x5dbd'),
    ('seg_1B55_09.asm', '5D7C', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5D7F', 'shl ax, 1'),
    ('seg_1B55_09.asm', '5D81', 'les di, ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5D84', 'add di, ax'),
    ('seg_1B55_09.asm', '5D86', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_09.asm', '5D8A', 'shl ax, 3'),
    ('seg_1B55_09.asm', '5D8D', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_09.asm', '5D91', 'add di, ax'),
    ('seg_1B55_09.asm', '5D93', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_1B55_09.asm', '5D98', 'jbe 0x5dbd'),
    ('seg_1B55_09.asm', '5D9A', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5D9D', 'shl ax, 1'),
    ('seg_1B55_09.asm', '5D9F', 'les di, ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5DA2', 'add di, ax'),
    ('seg_1B55_09.asm', '5DA4', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_1B55_09.asm', '5DA9', 'les di, ptr [0xd7be]'),
    ('seg_1B55_09.asm', '5DAD', 'add di, ax'),
    ('seg_1B55_09.asm', '5DAF', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_1B55_09.asm', '5DB4', 'jbe 0x5dbd'),
    ('seg_1B55_09.asm', '5DB6', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_09.asm', '5DB9', 'inc word ptr ss:[di - 4]'),
    ('seg_1B55_09.asm', '5DBD', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_1B55_09.asm', '5DC1', 'jne 0x5d68'),
    ('seg_1B55_09.asm', '5DC3', 'leave'),
    ('seg_1B55_09.asm', '5DC4', 'ret 6'),
    ('seg_1B55_09.asm', '5DC7', 'enter 0xc, 0'),
    ('seg_1B55_09.asm', '5DCB', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_09.asm', '5DCF', 'mov word ptr [bp - 0xc], di'),
    ('seg_1B55_09.asm', '5DD2', 'mov word ptr [bp - 0xa], es'),
    ('seg_1B55_09.asm', '5DD5', 'xor ax, ax'),
    ('seg_1B55_09.asm', '5DD7', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_09.asm', '5DDA', 'mov di, word ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5DDD', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_1B55_09.asm', '5DE1', 'xor ah, ah'),
    ('seg_1B55_09.asm', '5DE3', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_09.asm', '5DE6', 'imul ax, word ptr [bp - 8], 0x3e'),
    ('seg_1B55_09.asm', '5DEA', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_09.asm', '5DEE', 'add di, ax'),
    ('seg_1B55_09.asm', '5DF0', 'add di, 0xffc2'),
    ('seg_1B55_09.asm', '5DF4', 'push es'),
    ('seg_1B55_09.asm', '5DF5', 'push di'),
    ('seg_1B55_09.asm', '5DF6', 'push bp'),
    ('seg_1B55_09.asm', '5DF7', 'call 0x5d5d'),
    ('seg_1B55_09.asm', '5DFA', 'imul ax, word ptr [bp + 6], 0x28'),
    ('seg_1B55_09.asm', '5DFE', 'les di, ptr [bp - 0xc]'),
    ('seg_1B55_09.asm', '5E01', 'add di, ax'),
    ('seg_1B55_09.asm', '5E03', 'add di, 0x30'),
    ('seg_1B55_09.asm', '5E07', 'push es'),
    ('seg_1B55_09.asm', '5E08', 'push di'),
    ('seg_1B55_09.asm', '5E09', 'push bp'),
    ('seg_1B55_09.asm', '5E0A', 'call 0x5d5d'),
    ('seg_1B55_09.asm', '5E0D', 'imul ax, word ptr [bp - 8], 0x3e'),
    ('seg_1B55_09.asm', '5E11', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_09.asm', '5E15', 'add di, ax'),
    ('seg_1B55_09.asm', '5E17', 'mov ax, word ptr es:[di - 0xe]'),
    ('seg_1B55_09.asm', '5E1B', 'shl ax, 2'),
    ('seg_1B55_09.asm', '5E1E', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_09.asm', '5E22', 'add di, ax'),
    ('seg_1B55_09.asm', '5E24', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_09.asm', '5E28', 'xor ah, ah'),
    ('seg_1B55_09.asm', '5E2A', 'add ax, 0xffff'),
    ('seg_1B55_09.asm', '5E2D', 'cdq'),
    ('seg_1B55_09.asm', '5E2E', 'mov cx, 0x10'),
    ('seg_1B55_09.asm', '5E31', 'idiv cx'),
    ('seg_1B55_09.asm', '5E33', 'inc ax'),
    ('seg_1B55_09.asm', '5E34', 'inc ax'),
    ('seg_1B55_09.asm', '5E35', 'add ax, 0x14'),
    ('seg_1B55_09.asm', '5E38', 'cdq'),
    ('seg_1B55_09.asm', '5E39', 'mov cx, ax'),
    ('seg_1B55_09.asm', '5E3B', 'mov bx, dx'),
    ('seg_1B55_09.asm', '5E3D', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5E40', 'xor dx, dx'),
    ('seg_1B55_09.asm', '5E42', 'cmp dx, bx'),
    ('seg_1B55_09.asm', '5E44', 'jg 0x5e50'),
    ('seg_1B55_09.asm', '5E46', 'jl 0x5e4c'),
    ('seg_1B55_09.asm', '5E48', 'cmp ax, cx'),
    ('seg_1B55_09.asm', '5E4A', 'jae 0x5e50'),
    ('seg_1B55_09.asm', '5E4C', 'mov al, 0'),
    ('seg_1B55_09.asm', '5E4E', 'jmp 0x5e52'),
    ('seg_1B55_09.asm', '5E50', 'mov al, 1'),
    ('seg_1B55_09.asm', '5E52', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_09.asm', '5E55', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_09.asm', '5E58', 'leave'),
    ('seg_1B55_09.asm', '5E59', 'retf 2'),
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
    ('seg_232A_02.asm', '0FB6', 'push bp'),
    ('seg_232A_02.asm', '0FB7', 'mov bp, sp'),
    ('seg_232A_02.asm', '0FB9', 'mov al, byte ptr [bp + 8]'),
    ('seg_232A_02.asm', '0FBC', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0FBF', 'les di, ptr ss:[di + 0xe]'),
    ('seg_232A_02.asm', '0FC3', 'mov byte ptr es:[di], al'),
    ('seg_232A_02.asm', '0FC6', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FC9', 'mov di, word ptr [bp + 4]'),
    ('seg_232A_02.asm', '0FCC', 'les di, ptr ss:[di + 0xa]'),
    ('seg_232A_02.asm', '0FD0', 'mov word ptr es:[di], ax'),
    ('seg_232A_02.asm', '0FD3', 'leave'),
    ('seg_232A_02.asm', '0FD4', 'ret 6'),
    ('seg_232A_02.asm', '0FD7', 'enter 2, 0'),
    ('seg_232A_02.asm', '0FDB', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0FDE', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '0FE1', 'xor ah, ah'),
    ('seg_232A_02.asm', '0FE3', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '0FE6', 'add ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '0FE9', 'dec ax'),
    ('seg_232A_02.asm', '0FEA', 'mov word ptr [bp - 2], ax'),
    ('seg_232A_02.asm', '0FED', 'mov al, byte ptr [0xde88]'),
    ('seg_232A_02.asm', '0FF0', 'cmp al, 6'),
    ('seg_232A_02.asm', '0FF2', 'jne 0x1034'),
    ('seg_232A_02.asm', '0FF4', 'mov ax, word ptr [bp - 2]'),
    ('seg_232A_02.asm', '0FF7', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0FFA', 'jae 0x1031'),
    ('seg_232A_02.asm', '0FFC', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '0FFF', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1002', 'xor ah, ah'),
    ('seg_232A_02.asm', '1004', 'cmp ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1007', 'jne 0x101d'),
    ('seg_232A_02.asm', '1009', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '100C', 'xor ah, ah'),
    ('seg_232A_02.asm', '100E', 'push ax'),
    ('seg_232A_02.asm', '100F', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1012', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1015', 'inc ax'),
    ('seg_232A_02.asm', '1016', 'push ax'),
    ('seg_232A_02.asm', '1017', 'push bp'),
    ('seg_232A_02.asm', '1018', 'call 0xfb6'),
    ('seg_232A_02.asm', '101B', 'jmp 0x1031'),
    ('seg_232A_02.asm', '101D', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '1020', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1023', 'xor ah, ah'),
    ('seg_232A_02.asm', '1025', 'inc ax'),
    ('seg_232A_02.asm', '1026', 'push ax'),
    ('seg_232A_02.asm', '1027', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '102A', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '102D', 'push bp'),
    ('seg_232A_02.asm', '102E', 'call 0xfb6'),
    ('seg_232A_02.asm', '1031', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1034', 'cmp al, 5'),
    ('seg_232A_02.asm', '1036', 'jne 0x1072'),
    ('seg_232A_02.asm', '1038', 'cmp word ptr [bp - 2], 1'),
    ('seg_232A_02.asm', '103C', 'jbe 0x106f'),
    ('seg_232A_02.asm', '103E', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '1041', 'cmp byte ptr es:[di], 1'),
    ('seg_232A_02.asm', '1045', 'jne 0x105b'),
    ('seg_232A_02.asm', '1047', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '104A', 'xor ah, ah'),
    ('seg_232A_02.asm', '104C', 'push ax'),
    ('seg_232A_02.asm', '104D', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1050', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1053', 'dec ax'),
    ('seg_232A_02.asm', '1054', 'push ax'),
    ('seg_232A_02.asm', '1055', 'push bp'),
    ('seg_232A_02.asm', '1056', 'call 0xfb6'),
    ('seg_232A_02.asm', '1059', 'jmp 0x106f'),
    ('seg_232A_02.asm', '105B', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '105E', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1061', 'xor ah, ah'),
    ('seg_232A_02.asm', '1063', 'dec ax'),
    ('seg_232A_02.asm', '1064', 'push ax'),
    ('seg_232A_02.asm', '1065', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1068', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '106B', 'push bp'),
    ('seg_232A_02.asm', '106C', 'call 0xfb6'),
    ('seg_232A_02.asm', '106F', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1072', 'cmp al, 0xb'),
    ('seg_232A_02.asm', '1074', 'jne 0x10c1'),
    ('seg_232A_02.asm', '1076', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1079', 'cmp word ptr es:[di], 1'),
    ('seg_232A_02.asm', '107D', 'jbe 0x10b2'),
    ('seg_232A_02.asm', '107F', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1082', 'inc ax'),
    ('seg_232A_02.asm', '1083', 'cmp ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1086', 'ja 0x10a1'),
    ('seg_232A_02.asm', '1088', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '108B', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '108E', 'xor ah, ah'),
    ('seg_232A_02.asm', '1090', 'push ax'),
    ('seg_232A_02.asm', '1091', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1094', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '1097', 'sub ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '109A', 'push ax'),
    ('seg_232A_02.asm', '109B', 'push bp'),
    ('seg_232A_02.asm', '109C', 'call 0xfb6'),
    ('seg_232A_02.asm', '109F', 'jmp 0x10b0'),
    ('seg_232A_02.asm', '10A1', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10A4', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '10A7', 'xor ah, ah'),
    ('seg_232A_02.asm', '10A9', 'push ax'),
    ('seg_232A_02.asm', '10AA', 'push 1'),
    ('seg_232A_02.asm', '10AC', 'push bp'),
    ('seg_232A_02.asm', '10AD', 'call 0xfb6'),
    ('seg_232A_02.asm', '10B0', 'jmp 0x10be'),
    ('seg_232A_02.asm', '10B2', 'push 1'),
    ('seg_232A_02.asm', '10B4', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10B7', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '10BA', 'push bp'),
    ('seg_232A_02.asm', '10BB', 'call 0xfb6'),
    ('seg_232A_02.asm', '10BE', 'jmp 0x1186'),
    ('seg_232A_02.asm', '10C1', 'cmp al, 0xc'),
    ('seg_232A_02.asm', '10C3', 'jne 0x1131'),
    ('seg_232A_02.asm', '10C5', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10C8', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10CB', 'add ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10CE', 'dec ax'),
    ('seg_232A_02.asm', '10CF', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '10D2', 'jae 0x1111'),
    ('seg_232A_02.asm', '10D4', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10D7', 'shl ax, 1'),
    ('seg_232A_02.asm', '10D9', 'add ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10DC', 'cmp ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '10DF', 'ja 0x10fa'),
    ('seg_232A_02.asm', '10E1', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10E4', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '10E7', 'xor ah, ah'),
    ('seg_232A_02.asm', '10E9', 'push ax'),
    ('seg_232A_02.asm', '10EA', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '10ED', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '10F0', 'add ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '10F3', 'push ax'),
    ('seg_232A_02.asm', '10F4', 'push bp'),
    ('seg_232A_02.asm', '10F5', 'call 0xfb6'),
    ('seg_232A_02.asm', '10F8', 'jmp 0x110f'),
    ('seg_232A_02.asm', '10FA', 'les di, ptr [bp + 0xe]'),
    ('seg_232A_02.asm', '10FD', 'mov al, byte ptr es:[di]'),
    ('seg_232A_02.asm', '1100', 'xor ah, ah'),
    ('seg_232A_02.asm', '1102', 'push ax'),
    ('seg_232A_02.asm', '1103', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1106', 'sub ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1109', 'inc ax'),
    ('seg_232A_02.asm', '110A', 'push ax'),
    ('seg_232A_02.asm', '110B', 'push bp'),
    ('seg_232A_02.asm', '110C', 'call 0xfb6'),
    ('seg_232A_02.asm', '110F', 'jmp 0x112f'),
    ('seg_232A_02.asm', '1111', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '1114', 'xor dx, dx'),
    ('seg_232A_02.asm', '1116', 'push dx'),
    ('seg_232A_02.asm', '1117', 'push ax'),
    ('seg_232A_02.asm', '1118', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '111B', 'xor dx, dx'),
    ('seg_232A_02.asm', '111D', 'push dx'),
    ('seg_232A_02.asm', '111E', 'push ax'),
    ('seg_232A_02.asm', '111F', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '1124', 'push ax'),
    ('seg_232A_02.asm', '1125', 'les di, ptr [bp + 0xa]'),
    ('seg_232A_02.asm', '1128', 'push word ptr es:[di]'),
    ('seg_232A_02.asm', '112B', 'push bp'),
    ('seg_232A_02.asm', '112C', 'call 0xfb6'),
    ('seg_232A_02.asm', '112F', 'jmp 0x1186'),
    ('seg_232A_02.asm', '1131', 'cmp al, 9'),
    ('seg_232A_02.asm', '1133', 'jne 0x113f'),
    ('seg_232A_02.asm', '1135', 'push 1'),
    ('seg_232A_02.asm', '1137', 'push 1'),
    ('seg_232A_02.asm', '1139', 'push bp'),
    ('seg_232A_02.asm', '113A', 'call 0xfb6'),
    ('seg_232A_02.asm', '113D', 'jmp 0x1186'),
    ('seg_232A_02.asm', '113F', 'cmp al, 0xa'),
    ('seg_232A_02.asm', '1141', 'jne 0x1186'),
    ('seg_232A_02.asm', '1143', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1146', 'xor dx, dx'),
    ('seg_232A_02.asm', '1148', 'push dx'),
    ('seg_232A_02.asm', '1149', 'push ax'),
    ('seg_232A_02.asm', '114A', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '114D', 'xor dx, dx'),
    ('seg_232A_02.asm', '114F', 'push dx'),
    ('seg_232A_02.asm', '1150', 'push ax'),
    ('seg_232A_02.asm', '1151', 'call far 24BC:04FA'),
    ('seg_232A_02.asm', '1156', 'push ax'),
    ('seg_232A_02.asm', '1157', 'push 0'),
    ('seg_232A_02.asm', '1159', 'push 1'),
    ('seg_232A_02.asm', '115B', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '115E', 'xor dx, dx'),
    ('seg_232A_02.asm', '1160', 'mov cx, ax'),
    ('seg_232A_02.asm', '1162', 'mov bx, dx'),
    ('seg_232A_02.asm', '1164', 'mov ax, word ptr [bp + 8]'),
    ('seg_232A_02.asm', '1167', 'xor dx, dx'),
    ('seg_232A_02.asm', '1169', 'not dx'),
    ('seg_232A_02.asm', '116B', 'neg ax'),
    ('seg_232A_02.asm', '116D', 'sbb dx, -1'),
    ('seg_232A_02.asm', '1170', 'add ax, 1'),
    ('seg_232A_02.asm', '1173', 'adc dx, 0'),
    ('seg_232A_02.asm', '1176', 'add ax, cx'),
    ('seg_232A_02.asm', '1178', 'adc dx, bx'),
    ('seg_232A_02.asm', '117A', 'push dx'),
    ('seg_232A_02.asm', '117B', 'push ax'),
    ('seg_232A_02.asm', '117C', 'call far 24BC:04C0'),
    ('seg_232A_02.asm', '1181', 'push ax'),
    ('seg_232A_02.asm', '1182', 'push bp'),
    ('seg_232A_02.asm', '1183', 'call 0xfb6'),
    ('seg_232A_02.asm', '1186', 'leave'),
    ('seg_232A_02.asm', '1187', 'retf 0xc'),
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
]

ESC, RET, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN = 1, 2, 5, 6, 7, 8, 9, 0xA, 0xB, 0xC      # [DS:DE88] (232A:099B): the codes 1 2 7 8 6 are witnessed by T50, 9 10 by F208, 5 11 12 are derived
KEYS = {'Escape': ESC, 'Return': RET, 'Up': UP, 'Down': DOWN, 'Left': LEFT, 'Right': RIGHT, 'Home': HOME, 'End': END, 'PageUp': PGUP, 'PageDown': PGDN}
IDS, DONE_ID, FIRST_PAIR = 0x25, 0x1D, 0x1E            # the cursor DS:01E3 runs 1 .. 0x25; id k holds the flag K[k - 1]; the DONE cell is id 0x1D
PAGE = 0x14                                             # 0626 and 1569 (192E): the result list's page is twenty names
LEFT_T = [DS[0x14B + i] for i in range(IDS + 1)]
RIGHT_T = [DS[0x171 + i] for i in range(IDS + 1)]
PAIR_STEP = [b - 256 if b > 127 else b for b in (DS[0xA338], DS[0xA339])]
MINIMUM = [DS[0xA262 + i] for i in range(16)]
LABELS = ['up to 150,000', '150,000 to 300,000', '300,000 to ½ million', '½ mill to 3/4 mill', '3/4 mill to 1 mill', '1 mill to 2 mill', '2 mill to 4 mill', 'over 4 million',
          'goalkeeper', 'sweeper', 'centre back', 'left back', 'right back', 'defensive midfield', 'central midfield', 'left midfield', 'right midfield', 'forward midfield', 'left winger',
          'right winger', 'centre forward', 'striker', '18-20', '21-23', '24-26', '27-29', '30-32', 'over 32', 'DONE', 'soft', 'hard', 'unconfident', 'confident', 'unfit', 'fit', 'domestic', 'foreign']
BAND = 0x1C                                             # K[0x1C], the DONE flag


def table_errors():
    return [f'DS:{a:X}' for (a, n), want in TABLE_SHAS.items() if hashlib.sha256(bytes(DS[a + i] for i in range(n))).hexdigest() != want]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def text_errors():
    errs = []
    for name, addr, want in TEXTS:
        lines = [ln for ln in (CODE / name).read_text().splitlines() if ln.startswith(addr + ' ') and ' pstr ' in ln]
        if not lines or ast.literal_eval(lines[0].split(' pstr ', 1)[1]) != want:
            errs.append(f'{name} {addr}')
    return errs


def _h(v):
    return str(v) if v < 10 else hex(v)


def key_code_errors():
    """The numbers of the key constants are the listing's: the conditions screen tests 7 (table DS:014B), 8 (DS:0171), 1, 2; the cursor routine 0EC4 moves -1 on 5 and +1 on 6 and goes to 1 on 9 and 0xB, to the end on 0xA and 0xC (0E60); the list navigator 0FD7 reads 6, 5, 0xB, 0xC, 9, 0xA; the page is 0x14."""
    a, b = T189.listing('seg_01EF_02.asm'), T189.listing('seg_232A_02.asm')
    want = [(a, '1819', f'cmp byte ptr [0xde88], {_h(LEFT)}'), (a, '1827', 'mov al, byte ptr [di + 0x14b]'), (a, '1830', f'cmp byte ptr [0xde88], {_h(RIGHT)}'),
            (a, '183E', 'mov al, byte ptr [di + 0x171]'), (a, '1847', f'cmp byte ptr [0xde88], {_h(ESC)}'), (a, '185F', f'cmp byte ptr [0xde88], {_h(RET)}'),
            (a, '191D', f'cmp byte ptr [0xde88], {_h(RET)}'), (a, '192E', f'push {_h(PAGE)}'),
            (b, '0ECA', f'cmp ax, {_h(UP)}'), (b, '0EDF', 'push -1'), (b, '0EE8', f'cmp ax, {_h(DOWN)}'), (b, '0EFD', 'push 1'),
            (b, '0E9A', f'cmp ax, {_h(HOME)}'), (b, '0E9F', f'cmp ax, {_h(PGUP)}'), (b, '0EA4', 'les di, ptr [bp + 8]'), (b, '0EAD', f'cmp ax, {_h(END)}'), (b, '0EB2', f'cmp ax, {_h(PGDN)}'),
            (b, '0FF0', f'cmp al, {_h(DOWN)}'), (b, '1034', f'cmp al, {_h(UP)}'), (b, '1072', f'cmp al, {_h(PGUP)}'), (b, '10C1', f'cmp al, {_h(PGDN)}'),
            (b, '1131', f'cmp al, {_h(HOME)}'), (b, '113F', f'cmp al, {_h(END)}')]
    return [f'{addr}: {text}' for lst, addr, text in want if lst.get(addr) != text]


def wrap(value, step, low, high):
    """24BC:042B (via 048C): the cursor moved by the step and wrapped into low ... high."""
    if step > 0:
        return value + step if value + step <= high else value + step - high + low - 1
    return value + step if value + step >= low else value + step + high - low + 1


def cursor_after(cursor, key, left=None, right=None):
    """01EF:1569 (1819-185F): Left and Right read the graph DS:014B and DS:0171; the other keys go to 232A:0EC4 (Up and Down wrap, Home and PageUp to 1, End and PageDown to 0x25, all else leaves it)."""
    if key == LEFT:
        return (left or LEFT_T)[cursor]
    if key == RIGHT:
        return (right or RIGHT_T)[cursor]
    if key == UP:
        return wrap(cursor, -1, 1, IDS)
    if key == DOWN:
        return wrap(cursor, 1, 1, IDS)
    if key in (HOME, PGUP):
        return 1
    if key in (END, PGDN):
        return IDS
    return cursor


def flip(flag):
    return 1 if flag == 0 else 0


def pair_rule(k, cursor, step=None):
    """1895-18D8: after Return on one of the eight pair cells, when the pair's first flag (K[cursor - (cursor & 1) - 1]) is 0 the other cell of the pair is set to 1 (the step DS:A338 is -1 from an odd cursor, +1 from an even)."""
    step = step or PAIR_STEP
    if FIRST_PAIR <= cursor <= IDS and k[cursor - (cursor & 1) - 1] == 0:
        k[cursor + step[0 if cursor & 1 else 1] - 1] = 1


def cond_key(cursor, k, key, **kw):
    """01EF:1569 (1819-18E7): Escape leaves; otherwise the cursor moves; Return flips the flag under it and applies the pair rule; the DONE flag K[0x1C] set starts the search."""
    k = list(k)
    if key == ESC:
        return cursor, k, 'exit'
    cursor = cursor_after(cursor, key, **kw)
    if key == RET:
        k[cursor - 1] = flip(k[cursor - 1])
        pair_rule(k, cursor)
    return cursor, k, ('search' if k[BAND] else None)


def fresh(k):
    """01EF:1569 (15EB-1609): the screen opens with the cursor on DONE (id 0x1D) and the DONE flag cleared."""
    k = list(k)
    k[BAND] = 0
    return DONE_ID, k


def navigate(count, page, top, row, key):
    """232A:0FD7: the paged list. top = the first shown (1-based), row = the highlighted row of the page (1-based); the player is number top + row - 1."""
    here = row + top - 1
    if key == DOWN and here < count:
        return (top + 1, row) if row == page else (top, row + 1)
    if key == UP and here > 1:
        return (top - 1, row) if row == 1 else (top, row - 1)
    if key == PGUP:
        if top <= 1:
            return top, 1
        return (1, row) if page + 1 > top else (top - page, row)
    if key == PGDN:
        if top + page - 1 < count:
            return (top + page, row) if 2 * page + top <= count else (count - page + 1, row)
        return top, min(count, page)
    if key == HOME:
        return 1, 1
    if key == END:
        return max(1, count - page + 1), min(count, page)
    return top, row


def list_key(count, top, row, key):
    """01EF:1569 (190A-1989) with 0DB2 (the key is read at 0E50, Escape sets the flag): Return enters the bid for the selected player when there is one; every key goes to the navigator."""
    if key == RET:
        return top, row, ('bid' if count > 0 else None)
    top, row = navigate(count, PAGE, top, row, key)
    return top, row, ('back' if key == ESC else None)


class Session:
    """The scout's screens as one machine: MENU (the main menu on the scout entry), COND, LIST, BID. `count` is what the walk returns (F210)."""

    def __init__(self, k, count, bought=False):
        self.k, self.count, self.state, self.bought = list(k), count, 'MENU', bought
        self.cursor, self.top, self.row = DONE_ID, 1, 1

    def press(self, key):
        if self.state == 'MENU':
            if key == RET:
                self.state = 'COND'
                self.cursor, self.k = fresh(self.k)
            return
        if self.state == 'COND':
            self.cursor, self.k, event = cond_key(self.cursor, self.k, key)
            if event == 'exit':
                self.state = 'MENU'
            elif event == 'search':
                self.top, self.row = 1, 1
                if self.count == 0:
                    self.cursor, self.k = fresh(self.k)
                else:
                    self.state = 'LIST'
            return
        if self.state == 'LIST':
            self.top, self.row, event = list_key(self.count, self.top, self.row, key)
            if event == 'back':
                self.state = 'COND'
                self.cursor, self.k = fresh(self.k)
            elif event == 'bid':
                self.state = 'BID'
            return
        if key == ESC:
            self.state = 'LIST'
            if self.bought:
                self.top, self.row = 1, 1

    def selected(self):
        return self.top + self.row - 2


def screen_kind(text):
    if 'Please select the qualities' in text:
        return 'COND'
    if 'MAKE YOUR' in text:
        return 'BID'
    if 'SCOUT' in text and 'PLAYER DETAILS' in text:
        return 'LIST'
    return 'MENU'


def details_name(text):
    m = re.search(r'│ (\S.*?)\s+Age \d+', text)
    return m.group(1) if m else None


def session_steps():
    out = {}
    for n in range(48, 64):
        d = json.loads((T50 / f'step-{n:04d}.json').read_text())
        out[n] = (d['id'], d['keys'], d['text'])
    return out


def replay_session(steps=None, session_cls=Session):
    """T50 steps 48-63 through the model; returns the number of steps shown right and the list of mismatches."""
    steps = steps or session_steps()
    flags, names, _ = T213.screens()
    s = session_cls(flags, len(names))
    s.state = 'MENU'
    bad, shown = [], 0
    for n, (sid, keys, text) in steps.items():
        for key in keys:
            if key in KEYS:
                s.press(KEYS[key])
            else:
                s.press(None)                                   # 'space': no branch in any handler
        kind = screen_kind(text)
        ok = s.state == kind
        if ok and kind == 'COND':
            ok = T213.marks(text) == s.k
        if ok and kind in ('LIST', 'BID'):
            ok = details_name(text) == names[s.selected()]
        if ok:
            shown += 1
        else:
            bad.append((n, sid, s.state, kind))
    return shown, bad


def geometry_errors(text=None):
    """DS:0125, DS:0197, DS:01BD give the highlight cell of cursor id k: the row, the first column and the width, on the screen; the cell holds the label of the flag and the mark that follows it is K[k - 1]."""
    text = text or json.loads((T50 / 'step-0048.json').read_text())['text']
    rows, flags, errs = text.split('\n'), T213.marks(text), []
    for k in range(1, IDS + 1):
        r, x, w = DS[0x125 + k], DS[0x197 + k], DS[0x1BD + k]
        line = rows[r - 1]
        label, mark = line[x - 1:x - 1 + w].strip(), line[x + w]
        if label != LABELS[k - 1]:
            errs.append(f'id {k}: {label!r}')
        elif k != DONE_ID and {'√': 1, 'x': 0}.get(mark) != flags[k - 1]:
            errs.append(f'id {k}: mark {mark!r}')
    return errs


def graph_errors(left=None, right=None):
    """The cursor graph stays within the ids, and the cell it reaches lies on the side of the key: Left never ends to the right of its start unless it wraps from the first column; Right never ends to the left unless it wraps from the last."""
    left, right = left or LEFT_T, right or RIGHT_T
    col = lambda k: DS[0x197 + k]
    errs = []
    for k in range(1, IDS + 1):
        for name, t, better in (('left', left, lambda a, b: col(b) < col(a)), ('right', right, lambda a, b: col(b) > col(a))):
            if not 1 <= t[k] <= IDS:
                errs.append(f'{name} {k} -> {t[k]}')
            elif not better(k, t[k]) and col(k) not in (3, 63) and not (name == 'left' and col(k) == 28 and col(t[k]) == 63):
                errs.append(f'{name} {k} -> {t[k]} (same or wrong side)')
    return errs


def enough_players(count, rating):
    """1B55:5DC7 (5E17-5E52): the staff entry of the club record's word +0x30 (the chairman, F204) has rating r; the answer is 1 when the count is 22 + (r - 1) / 16 (signed divide) or more."""
    return count >= 22 + T211.trunc_div(rating - 1, 16)


def counts_for_chairman(players):
    """1B55:5D5D: of the nonzero ids of one list of twenty, those of age above 17 (p8[1] > 0x11) whose contract counter p15[0xC] is not 0; `players` = [(age, contract)]."""
    return sum(1 for age, contract in players if age > 0x11 and contract > 0)


def refuses_to_sell(human_club, count, level, minimum=None):
    """01EF:06A2: 0 when the player's club is one of the two human clubs (1B55:0E7A); else 1 when the club's squad count +0x32 is below DS:A262[level] (unsigned byte, level = +0x37)."""
    return 0 if human_club else int(count < (minimum or MINIMUM)[level])


def bid_entry(full, enough, refused):
    """01EF:0D49: the three gates in order, each printing its message (232A:0098 prints when its flag is not 0); only when all three pass does the bid screen 0B1F open."""
    if full:
        return 'full squad'
    if enough:
        return 'chairman'
    if refused:
        return 'wont join'
    return 'bid'


R37 = 144577                                            # DS:DCBA, the human clubs (T156)


def gate_state(img, pid, club_of=None):
    """The three gates of 01EF:0D49 on a save image for the current manager `m` and the player `pid`: the full-squad test (F209), the chairman's count and limit, the player's club's count against its minimum."""
    g = T189.GAME
    m = img[g + 4]
    human = [img[R37], img[R37 + 1]]
    club = human[m - 1]
    rec = lambda c: img[T189.CLUB + 62 * (c - 1):T189.CLUB + 62 * c]
    words = lambda b: [b[2 * i] | b[2 * i + 1] << 8 for i in range(20)]
    own = words(img[g + 0x28 * m + 0x30:g + 0x28 * m + 0x30 + 40])
    first = words(rec(club)[:40])
    eligible = counts_for_chairman([(T193.p8(img, p)[1], T197.p15(img, p)[0xC]) for p in first + own if p])
    chair = rec(club)[0x30] | rec(club)[0x31] << 8
    rating = img[T189.OFF['[DS:DCC8]'] + 4 * chair + 2]
    pclub = T193.p8(img, pid)[0]
    r = rec(pclub)
    full = T213.T212.squad_is_full(first, own)
    enough = enough_players(eligible, rating)
    refused = refuses_to_sell(pclub in human, r[0x32], r[0x37])
    return dict(eligible=eligible, rating=rating, limit=22 + T211.trunc_div(rating - 1, 16), full=bool(full), enough=bool(enough), club_count=r[0x32],
                level=r[0x37], minimum=MINIMUM[r[0x37]], refused=bool(refused), outcome=bid_entry(full, enough, refused))


def survey(games):
    """Per save: the human club's chairman count and limit, and the number of computer clubs whose squad count is below their minimum (the gate would refuse every player of them)."""
    rows = []
    for _, img in games:
        m = img[T189.GAME + 4]
        human = [img[R37], img[R37 + 1]]
        below = 0
        for c in range(1, 177):
            r = img[T189.CLUB + 62 * (c - 1):T189.CLUB + 62 * c]
            below += refuses_to_sell(c in human, r[0x32], r[0x37])
        g = gate_state(img, next(p for p in range(1, 3921) if T193.p8(img, p)[0] not in (0, human[m - 1])))
        rows.append(dict(week=img[T189.GAME], eligible=g['eligible'], limit=g['limit'], full=g['full'], enough=g['enough'], clubs_below_minimum=below))
    return rows


def find_player(save, league, name, age, club):
    """The id of the player the screens show: his name as the screen prints it, his age and the name of his club."""
    sys.path.insert(0, str(ROOT / 'runs/T156'))
    import world
    w = world.World(save, world.League(league))
    hits = [p for p in range(1, 3921) if f'{w.initial(p)} {w.name(p)}' == name and T193.p8(save, p)[1] == age and w.league.club_name(T193.p8(save, p)[0]) == club]
    assert len(hits) == 1, (name, hits)
    return hits[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors() + text_errors() + key_code_errors()
    if errs:
        raise SystemExit('T214 FAILED (listing, tables, texts or key codes):\n  ' + '\n  '.join(errs))
    print(f'T214 listing ok: {len(CITED)} cited instructions, the tables, the four texts and the key codes')
    g = geometry_errors() + graph_errors()
    if g:
        raise SystemExit('T214 FAILED: the highlight cells and the cursor graph:\n  ' + '\n  '.join(g))
    print('T214 screen ok: the 37 highlight cells of the conditions screen hold their labels, the marks after them are the flags K[id - 1]; the cursor graph stays on its side')
    shown, bad = replay_session()
    if bad:
        raise SystemExit(f'T214 FAILED: the session of T50 through the model: {bad}')
    print(f'T214 session ok: T50 steps 48-63 ({shown} screens): the keys, through the model, give the screen of each step: the marks, the selected player, the bid screen')
    out = {'screens_shown': shown, 'graph': {'left': LEFT_T, 'right': RIGHT_T}}
    path = ROOT / '.cache/One-Nil96/SAVE1.1-0'
    if not path.exists():
        print('T214 gates skipped: no .cache (rule 14)')
    else:
        save = path.read_bytes()
        league = (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes()
        gates = {}
        for name, age, club in (('J Gould', 26, 'Coventry City'), ('D Holdsworth', 26, 'Wimbledon')):
            gates[name] = gate_state(save, find_player(save, league, name, age, club))
            if gates[name]['outcome'] != 'bid':
                raise SystemExit(f'T214 FAILED: the gates refuse {name}, whose bid screen T50 opened: {gates[name]}')
        out['gates'] = gates
        games = sorted(T189.games() + [('post-league30', (T189.SAVES / 'post-league30/SAVE1.1-0').read_bytes())], key=lambda t: t[1][T189.GAME])
        out['survey'] = survey(games)
        if len(out['survey']) != 10 or any(r['enough'] or r['full'] for r in out['survey']):
            raise SystemExit(f"T214 FAILED: the human's gates in the saves: {out['survey']}")
        print('T214 gates ok: the supplied save passes the three gates for J Gould and D Holdsworth (their clubs hold 18 players, the minimum of level 1: the test is "below"); '
              f"the ten saves: the chairman's limit is {out['survey'][0]['limit']} and no save is over it, computer clubs below their minimum: {[r['clubs_below_minimum'] for r in out['survey']]}")
        out['save'] = hashlib_sha(save)
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T214 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T214', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


def hashlib_sha(b):
    return hashlib.sha256(b).hexdigest()


if __name__ == '__main__':
    sys.exit(main())
