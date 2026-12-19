#!/usr/bin/env python3
"""T387: the marking assignment `0AB9:10B9` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`mark_oracle.py`) with what
is another routine's stubbed (`1000` and the runtime fill run for real).""" 
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't387_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('mark_oracle')
MODEL = _load('model')
RECORD = HERE / 'mark-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines); 1000 and 24BC:0222 run for real
    ('0AB9', '10B9'): ('seg_0AB9_02.asm', '02cf923b7c6b3129fc06496f419f8cd4780d26f295be34f62c5eebb783270142', 318),
    ('0AB9', '1000'): ('seg_0AB9_02.asm', 'cca2d7a69575b0a579ef904bc096ed33875802c481bdf82de12aacbdde6fc840', 72),
    ('24BC', '0222'): ('seg_24BC_01.asm', '96abfad49cd3c2385167b08625ba8989f0a7b7e52afc05caf7a48f8991b88041', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of 10B9
    ('seg_0AB9_02.asm', '10B9', 'enter 0x30, 0'),
    ('seg_0AB9_02.asm', '10BD', 'mov byte ptr [bp - 5], 0'),
    ('seg_0AB9_02.asm', '10C1', 'jmp 0x10c6'),
    ('seg_0AB9_02.asm', '10C3', 'inc byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '10C6', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '10C9', 'cwde'),
    ('seg_0AB9_02.asm', '10CA', 'mov di, ax'),
    ('seg_0AB9_02.asm', '10CC', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '10D0', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '10D2', 'inc ax'),
    ('seg_0AB9_02.asm', '10D3', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '10D6', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '10D8', 'mov word ptr [di - 0x32fd], ax'),
    ('seg_0AB9_02.asm', '10DC', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '10DF', 'cwde'),
    ('seg_0AB9_02.asm', '10E0', 'mov di, ax'),
    ('seg_0AB9_02.asm', '10E2', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '10E6', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '10E8', 'inc ax'),
    ('seg_0AB9_02.asm', '10E9', 'inc ax'),
    ('seg_0AB9_02.asm', '10EA', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '10ED', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_02.asm', '10F1', 'shl ax, 3'),
    ('seg_0AB9_02.asm', '10F4', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_02.asm', '10F8', 'add di, ax'),
    ('seg_0AB9_02.asm', '10FA', 'cmp byte ptr es:[di + 6], 1'),
    ('seg_0AB9_02.asm', '10FF', 'jne 0x1118'),
    ('seg_0AB9_02.asm', '1101', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '1104', 'cwde'),
    ('seg_0AB9_02.asm', '1105', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1107', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '110B', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '110D', 'inc ax'),
    ('seg_0AB9_02.asm', '110E', 'inc ax'),
    ('seg_0AB9_02.asm', '110F', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '1112', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '1114', 'mov word ptr [di - 0x32fd], ax'),
    ('seg_0AB9_02.asm', '1118', 'mov byte ptr [bp - 0x10], 0xa'),
    ('seg_0AB9_02.asm', '111C', 'mov byte ptr [bp - 0x1c], 0xa'),
    ('seg_0AB9_02.asm', '1120', 'mov word ptr [bp - 2], 2'),
    ('seg_0AB9_02.asm', '1125', 'jmp 0x112a'),
    ('seg_0AB9_02.asm', '1127', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '112A', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '112D', 'cwde'),
    ('seg_0AB9_02.asm', '112E', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1130', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '1134', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1136', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1139', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '113C', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '1140', 'push ds'),
    ('seg_0AB9_02.asm', '1141', 'pop es'),
    ('seg_0AB9_02.asm', '1142', 'mov word ptr [bp - 0x2c], di'),
    ('seg_0AB9_02.asm', '1145', 'mov word ptr [bp - 0x2a], es'),
    ('seg_0AB9_02.asm', '1148', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_02.asm', '114C', 'shl ax, 3'),
    ('seg_0AB9_02.asm', '114F', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_02.asm', '1153', 'add di, ax'),
    ('seg_0AB9_02.asm', '1155', 'cmp byte ptr es:[di + 6], 1'),
    ('seg_0AB9_02.asm', '115A', 'je 0x1189'),
    ('seg_0AB9_02.asm', '115C', 'push 7'),
    ('seg_0AB9_02.asm', '115E', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '1161', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_02.asm', '1166', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_02.asm', '116A', 'add di, ax'),
    ('seg_0AB9_02.asm', '116C', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_02.asm', '1170', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1172', 'push ax'),
    ('seg_0AB9_02.asm', '1173', 'call far 24BC:0259'),
    ('seg_0AB9_02.asm', '1178', 'or al, al'),
    ('seg_0AB9_02.asm', '117A', 'jne 0x1189'),
    ('seg_0AB9_02.asm', '117C', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '117F', 'push es'),
    ('seg_0AB9_02.asm', '1180', 'push di'),
    ('seg_0AB9_02.asm', '1181', 'push cs'),
    ('seg_0AB9_02.asm', '1182', 'call 0x1ca1'),
    ('seg_0AB9_02.asm', '1185', 'or al, al'),
    ('seg_0AB9_02.asm', '1187', 'je 0x1192'),
    ('seg_0AB9_02.asm', '1189', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '118C', 'mov byte ptr [bp + di - 0x11], 0'),
    ('seg_0AB9_02.asm', '1190', 'jmp 0x11ac'),
    ('seg_0AB9_02.asm', '1192', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '1195', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_02.asm', '1199', 'shl ax, 3'),
    ('seg_0AB9_02.asm', '119C', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_02.asm', '11A0', 'add di, ax'),
    ('seg_0AB9_02.asm', '11A2', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_02.asm', '11A6', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '11A9', 'mov byte ptr [bp + di - 0x11], al'),
    ('seg_0AB9_02.asm', '11AC', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_02.asm', '11B0', 'mov al, 0'),
    ('seg_0AB9_02.asm', '11B2', 'jne 0x11b5'),
    ('seg_0AB9_02.asm', '11B4', 'inc ax'),
    ('seg_0AB9_02.asm', '11B5', 'cwde'),
    ('seg_0AB9_02.asm', '11B6', 'mov di, ax'),
    ('seg_0AB9_02.asm', '11B8', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '11BC', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '11BE', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '11C1', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '11C4', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '11C8', 'push ds'),
    ('seg_0AB9_02.asm', '11C9', 'pop es'),
    ('seg_0AB9_02.asm', '11CA', 'mov word ptr [bp - 0x2c], di'),
    ('seg_0AB9_02.asm', '11CD', 'mov word ptr [bp - 0x2a], es'),
    ('seg_0AB9_02.asm', '11D0', 'push es'),
    ('seg_0AB9_02.asm', '11D1', 'push di'),
    ('seg_0AB9_02.asm', '11D2', 'push cs'),
    ('seg_0AB9_02.asm', '11D3', 'call 0x1ca1'),
    ('seg_0AB9_02.asm', '11D6', 'or al, al'),
    ('seg_0AB9_02.asm', '11D8', 'je 0x11e3'),
    ('seg_0AB9_02.asm', '11DA', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '11DD', 'mov byte ptr [bp + di - 0x1d], 0'),
    ('seg_0AB9_02.asm', '11E1', 'jmp 0x11fd'),
    ('seg_0AB9_02.asm', '11E3', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '11E6', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_02.asm', '11EA', 'shl ax, 3'),
    ('seg_0AB9_02.asm', '11ED', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_02.asm', '11F1', 'add di, ax'),
    ('seg_0AB9_02.asm', '11F3', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_02.asm', '11F7', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '11FA', 'mov byte ptr [bp + di - 0x1d], al'),
    ('seg_0AB9_02.asm', '11FD', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_02.asm', '1201', 'je 0x1206'),
    ('seg_0AB9_02.asm', '1203', 'jmp 0x1127'),
    ('seg_0AB9_02.asm', '1206', 'mov word ptr [bp - 2], 2'),
    ('seg_0AB9_02.asm', '120B', 'jmp 0x1210'),
    ('seg_0AB9_02.asm', '120D', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1210', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '1213', 'cwde'),
    ('seg_0AB9_02.asm', '1214', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1216', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '121A', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '121C', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '121F', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '1222', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '1226', 'push ds'),
    ('seg_0AB9_02.asm', '1227', 'pop es'),
    ('seg_0AB9_02.asm', '1228', 'mov word ptr [bp - 0x2c], di'),
    ('seg_0AB9_02.asm', '122B', 'mov word ptr [bp - 0x2a], es'),
    ('seg_0AB9_02.asm', '122E', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_02.asm', '1233', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_02.asm', '1237', 'add di, ax'),
    ('seg_0AB9_02.asm', '1239', 'push 7'),
    ('seg_0AB9_02.asm', '123B', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_02.asm', '123F', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1241', 'push ax'),
    ('seg_0AB9_02.asm', '1242', 'call far 24BC:0259'),
    ('seg_0AB9_02.asm', '1247', 'or al, al'),
    ('seg_0AB9_02.asm', '1249', 'je 0x1291'),
    ('seg_0AB9_02.asm', '124B', 'mov word ptr [bp - 4], 2'),
    ('seg_0AB9_02.asm', '1250', 'jmp 0x1255'),
    ('seg_0AB9_02.asm', '1252', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1255', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1258', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '125A', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '125C', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_02.asm', '1260', 'mov al, 0'),
    ('seg_0AB9_02.asm', '1262', 'jne 0x1265'),
    ('seg_0AB9_02.asm', '1264', 'inc ax'),
    ('seg_0AB9_02.asm', '1265', 'cwde'),
    ('seg_0AB9_02.asm', '1266', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1268', 'shl di, 1'),
    ('seg_0AB9_02.asm', '126A', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '126F', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '1273', 'add di, ax'),
    ('seg_0AB9_02.asm', '1275', 'add di, dx'),
    ('seg_0AB9_02.asm', '1277', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_02.asm', '127B', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '127E', 'cmp ax, word ptr es:[di + 0x14]'),
    ('seg_0AB9_02.asm', '1282', 'jne 0x128b'),
    ('seg_0AB9_02.asm', '1284', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1287', 'mov byte ptr [bp + di - 0x1d], 0'),
    ('seg_0AB9_02.asm', '128B', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_02.asm', '128F', 'jne 0x1252'),
    ('seg_0AB9_02.asm', '1291', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_02.asm', '1295', 'je 0x129a'),
    ('seg_0AB9_02.asm', '1297', 'jmp 0x120d'),
    ('seg_0AB9_02.asm', '129A', 'lea di, [bp - 0x28]'),
    ('seg_0AB9_02.asm', '129D', 'push ss'),
    ('seg_0AB9_02.asm', '129E', 'push di'),
    ('seg_0AB9_02.asm', '129F', 'push 0xb'),
    ('seg_0AB9_02.asm', '12A1', 'push 0'),
    ('seg_0AB9_02.asm', '12A3', 'call far 24BC:0222'),
    ('seg_0AB9_02.asm', '12A8', 'push 0xc'),
    ('seg_0AB9_02.asm', '12AA', 'push 0xd'),
    ('seg_0AB9_02.asm', '12AC', 'push bp'),
    ('seg_0AB9_02.asm', '12AD', 'call 0x1000'),
    ('seg_0AB9_02.asm', '12B0', 'push 9'),
    ('seg_0AB9_02.asm', '12B2', 'push 0xb'),
    ('seg_0AB9_02.asm', '12B4', 'push bp'),
    ('seg_0AB9_02.asm', '12B5', 'call 0x1000'),
    ('seg_0AB9_02.asm', '12B8', 'push 5'),
    ('seg_0AB9_02.asm', '12BA', 'push 8'),
    ('seg_0AB9_02.asm', '12BC', 'push bp'),
    ('seg_0AB9_02.asm', '12BD', 'call 0x1000'),
    ('seg_0AB9_02.asm', '12C0', 'push 1'),
    ('seg_0AB9_02.asm', '12C2', 'push 1'),
    ('seg_0AB9_02.asm', '12C4', 'push bp'),
    ('seg_0AB9_02.asm', '12C5', 'call 0x1000'),
    ('seg_0AB9_02.asm', '12C8', 'push 2'),
    ('seg_0AB9_02.asm', '12CA', 'push 4'),
    ('seg_0AB9_02.asm', '12CC', 'push bp'),
    ('seg_0AB9_02.asm', '12CD', 'call 0x1000'),
    ('seg_0AB9_02.asm', '12D0', 'mov word ptr [bp - 2], 2'),
    ('seg_0AB9_02.asm', '12D5', 'jmp 0x12da'),
    ('seg_0AB9_02.asm', '12D7', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '12DA', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '12DD', 'cwde'),
    ('seg_0AB9_02.asm', '12DE', 'mov di, ax'),
    ('seg_0AB9_02.asm', '12E0', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '12E4', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '12E6', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '12E9', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '12EC', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '12F0', 'push ds'),
    ('seg_0AB9_02.asm', '12F1', 'pop es'),
    ('seg_0AB9_02.asm', '12F2', 'mov word ptr [bp - 0x2c], di'),
    ('seg_0AB9_02.asm', '12F5', 'mov word ptr [bp - 0x2a], es'),
    ('seg_0AB9_02.asm', '12F8', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_02.asm', '12FD', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_02.asm', '1301', 'add di, ax'),
    ('seg_0AB9_02.asm', '1303', 'mov word ptr [bp - 0x30], di'),
    ('seg_0AB9_02.asm', '1306', 'mov word ptr [bp - 0x2e], es'),
    ('seg_0AB9_02.asm', '1309', 'push 7'),
    ('seg_0AB9_02.asm', '130B', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_02.asm', '130F', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1311', 'push ax'),
    ('seg_0AB9_02.asm', '1312', 'call far 24BC:0259'),
    ('seg_0AB9_02.asm', '1317', 'or al, al'),
    ('seg_0AB9_02.asm', '1319', 'jne 0x1324'),
    ('seg_0AB9_02.asm', '131B', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '131E', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '1320', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_02.asm', '1324', 'push 7'),
    ('seg_0AB9_02.asm', '1326', 'les di, ptr [bp - 0x30]'),
    ('seg_0AB9_02.asm', '1329', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_02.asm', '132D', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '132F', 'push ax'),
    ('seg_0AB9_02.asm', '1330', 'call far 24BC:0259'),
    ('seg_0AB9_02.asm', '1335', 'or al, al'),
    ('seg_0AB9_02.asm', '1337', 'jne 0x13a4'),
    ('seg_0AB9_02.asm', '1339', 'push 8'),
    ('seg_0AB9_02.asm', '133B', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_02.asm', '133E', 'cwde'),
    ('seg_0AB9_02.asm', '133F', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1341', 'shl di, 1'),
    ('seg_0AB9_02.asm', '1343', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '1348', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '134C', 'add di, ax'),
    ('seg_0AB9_02.asm', '134E', 'mov al, byte ptr es:[di - 5]'),
    ('seg_0AB9_02.asm', '1352', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1354', 'push ax'),
    ('seg_0AB9_02.asm', '1355', 'call far 24BC:0259'),
    ('seg_0AB9_02.asm', '135A', 'or al, al'),
    ('seg_0AB9_02.asm', '135C', 'je 0x13a4'),
    ('seg_0AB9_02.asm', '135E', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1361', 'cmp byte ptr [bp + di - 0x29], 0'),
    ('seg_0AB9_02.asm', '1365', 'jbe 0x139b'),
    ('seg_0AB9_02.asm', '1367', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '136A', 'mov al, byte ptr [bp + di - 0x29]'),
    ('seg_0AB9_02.asm', '136D', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '136F', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '1371', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '1373', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0AB9_02.asm', '1377', 'mov al, 0'),
    ('seg_0AB9_02.asm', '1379', 'jne 0x137c'),
    ('seg_0AB9_02.asm', '137B', 'inc ax'),
    ('seg_0AB9_02.asm', '137C', 'cwde'),
    ('seg_0AB9_02.asm', '137D', 'mov di, ax'),
    ('seg_0AB9_02.asm', '137F', 'shl di, 1'),
    ('seg_0AB9_02.asm', '1381', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '1386', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '138A', 'add di, ax'),
    ('seg_0AB9_02.asm', '138C', 'add di, dx'),
    ('seg_0AB9_02.asm', '138E', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_02.asm', '1392', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '1395', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_02.asm', '1399', 'jmp 0x13a4'),
    ('seg_0AB9_02.asm', '139B', 'les di, ptr [bp - 0x2c]'),
    ('seg_0AB9_02.asm', '139E', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '13A0', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_02.asm', '13A4', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_02.asm', '13A8', 'je 0x13ad'),
    ('seg_0AB9_02.asm', '13AA', 'jmp 0x12d7'),
    ('seg_0AB9_02.asm', '13AD', 'cmp byte ptr [bp - 5], 1'),
    ('seg_0AB9_02.asm', '13B1', 'je 0x13b6'),
    ('seg_0AB9_02.asm', '13B3', 'jmp 0x10c3'),
    ('seg_0AB9_02.asm', '13B6', 'leave'),
    ('seg_0AB9_02.asm', '13B7', 'ret'),
]


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


CALL_SITES = {
    '10B9': ('call 0x(?:10b9|110b9|ffff10b9)\\b', [('seg_0AB9_03.asm', '1985'), ('seg_0AB9_15.asm', '96F4'), ('seg_0AB9_17.asm', 'AC4B'), ('seg_0AB9_17.asm', 'AC80'), ('seg_0AB9_17.asm', 'B26A')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems



FUZZ = [(1, 300)]
DATA = ORACLE.data()
MASK = (0xD7BA, 0xD7D6)            # the segment's record pointers, which the oracle writes
ENTRY = 0xCCEF
IDS = [j | h for j in range(1, 30) for h in (0, 0, 0x100)]


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    clubs = {}
    for c in (3, 5):
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = (rng.choice(IDS)).to_bytes(2, 'little')
        rec[57] = rng.randrange(256)
        clubs[c] = bytes(rec)
    p8 = {k: bytes([rng.choice([3, 5]), 20, 0, 0, 0, 0, rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 0xFF]), 0]) for k in [j | h for j in range(0, 30) for h in (0, 0x100)]}
    p15 = {k: bytes(rng.randrange(256) for _ in range(15)) for k in [j | h for j in range(0, 30) for h in (0, 0x100)]}
    ds = {0xD56: bytes([0, 11]), 0xD6E4: bytes([3, 0, 5, 0])}
    for k in range(1, 24):
        entry = bytearray(rng.randrange(256) for _ in range(0x19))
        entry[0xE:0x10] = rng.choice(IDS).to_bytes(2, 'little')
        entry[0x14:0x16] = rng.choice(IDS + [0]).to_bytes(2, 'little')
        ds[ENTRY + 0x19 * k] = bytes(entry)
    state = {'p8': p8, 'p15': p15, 'clubs': clubs, 'game': bytes(0x40), 'ds': ds}
    values = {'count': [rng.choice([0, 0, 1, 2, 0x100]) for _ in range(300)], 'present': [rng.choice([0, 0, 0, 1, 0x100]) for _ in range(100)],
              'pos': [rng.choice([0, 0, 0, 0, 1, 2, 3, 5, 8, 10]) for _ in range(100)]}
    return state, {}, values


def run_machine(state, args, values):
    return ORACLE.mark(state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, model=MODEL):
    return model.mark(state, image(state), {k: list(x) for k, x in values.items()})


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'count':
            out.append((name, (w[0] & 0xFF, w[1])))
        elif name == 'present':
            out.append((name, (w[0],)))
        elif name == 'char':
            out.append((name, (w[0],)))
        else:
            out.append((name, ()))                               # the string pointers are the frame's
    return out


def problems_of(state, args, values, model=MODEL, label=''):
    out = run_machine(state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem = run_model(state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = machine_events(out['events'])
    if got != events:
        problems.append(f'{label}: events {got[:6]}... != model {events[:6]}...')
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        problems += problems_of(state, args, values, model, f'case {n}')
    return problems


CLAIMS = [      # (name, the arguments of `named`, the number of calls by name)
    ('all present and every count 0: 100 counts, 40 presence tests and 20 placements', {'count': 0}, {'count': 100, 'present': 40, 'char': 20, 'pos': 20}),
    ('all counts non-zero: the club byte is never asked (80 counts) and fewer placements', {'count': 1}, {'count': 80, 'present': 20, 'char': 17, 'pos': 17}),
    ('everyone absent: no placement at all', {'count': 0, 'present': 1}, {'count': 100, 'present': 40, 'char': 0}),
]


def named(**kw):
    """A hand-made state: every player is `p8[6] = kw['byte']`, nobody is present (`1CA1` = 0), `0259` answers `kw['count']`."""
    state, args, values = case(random.Random(1))
    for k in state['p8']:
        state['p8'][k] = bytes([state['p8'][k][0], 20, 0, 0, 0, 0, kw.get('byte', 3), 0])
    values['count'] = [kw.get('count', 0)] * 300
    values['present'] = [kw.get('present', 0)] * 100
    values['pos'] = [kw.get('pos', 3)] * 100
    return state, args, values


def claim_problems(model=MODEL):
    problems = []
    for name, kw, expect in CLAIMS:
        state, args, values = named(**kw)
        out = run_machine(state, args, values)
        got = [e[0] for e in out['events']]
        for what, n in expect.items():
            if got.count(what) != n:
                problems.append(f'{name}: the machine code makes {got.count(what)} {what} calls, the claim is {n}')
        events = run_model(state, args, values, model)[0]
        if [e[0] for e in events] != got:
            problems.append(f'{name}: the model calls differ from the machine code')
        problems += problems_of(state, args, values, model, name)
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    hist = {'char events': 0, 'cases that wrote a mark': 0}
    for state, args, values in cases:
        events, mem = run_model(state, args, values)
        hist['char events'] += sum(1 for e in events if e[0] == 'char')
        if any(mem[ENTRY + 0x19 * k + 0x14:ENTRY + 0x19 * k + 0x16] != image(state)[ENTRY + 0x19 * k + 0x14:ENTRY + 0x19 * k + 0x16] for k in range(1, 24)):
            hist['cases that wrote a mark'] += 1
    return {'schema': 'mark/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'reached': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T387 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T387 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims, the record')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
