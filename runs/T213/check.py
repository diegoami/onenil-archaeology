#!/usr/bin/env python3
"""T213: the scout's search: the conditions record of the human manager, the filter 01EF:1324 with its six tests, the walk 01EF:13BD and the list 1B55:453D (F210).

    python3 runs/T213/check.py --check       the listing and the tables (committed), the screens of T50 (committed), then (with .cache) the replay on the supplied save
    python3 runs/T213/check.py --record      write scout-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F210 cites are present.
2. The tables (committed, static data dump): the age bounds DS:01E4, the price bounds DS:01EC (ten longs) and the other-manager bytes DS:0210 are pinned by digest.
3. The screens (committed, `runs/T50/session-r0001/step-0048.json`, `-0052`, `-0053`): the conditions screen's 36 marks are the record's flags K[0..0x15], K[0x16..0x1B], K[0x1D..0x24]; the result list holds 15 names; the two details screens
   show the first two players' age, value, contract counter and wage.
4. The save (private, .cache/One-Nil96; rule 14): the supplied `SAVE1.1-0` carries that conditions record; the filter and the walk applied to it return the 15 names of the original's screen, in its order;
   the two details screens' values are the transfer value of F208 (860,000, 985,000), the contract counters are `p15[0xC]` and the wages `2 W[p15[9]]`.
   A changed price band, age band, position index, own-club exclusion or walk order is refused.
Records hold decoded numbers and digests (rule 13, 14).
"""
import argparse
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


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T212 = _load(212)
T211, T205 = T212.T211, T212.T205
T189 = T212.T189
DS = T189.DS
RECORD = HERE / 'scout-r0001.json'
T50 = ROOT / 'runs/T50/session-r0001'
TABLE_SHAS = {
    (0x1E4, 8): '7d276bc8c4e0d2ee0bf8187aeab7abfc6073413bbffaa2f3570b44674254817c',
    (0x1EC, 40): '177924d9f7bb78234d0c94624f0769f7d7ea89d363b7b2f441ae960ce027325f',
    (0x210, 2): None,
}
TABLE_SHAS[(0x210, 2)] = hashlib.sha256(bytes([2, 1])).hexdigest()

CITED = [   # (file, address, the listing's text)
    ('seg_01EF_02.asm', '1043', 'enter 6, 0'),
    ('seg_01EF_02.asm', '1047', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '104B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '104F', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1051', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '1054', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1058', 'add di, ax'),
    ('seg_01EF_02.asm', '105A', 'add di, 0x83'),
    ('seg_01EF_02.asm', '105E', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_02.asm', '1061', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_02.asm', '1064', 'cmp byte ptr es:[di + 0x23], 0'),
    ('seg_01EF_02.asm', '1069', 'je 0x1081'),
    ('seg_01EF_02.asm', '106B', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '106E', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '1072', 'les di, ptr [0xd7ae]'),
    ('seg_01EF_02.asm', '1076', 'add di, ax'),
    ('seg_01EF_02.asm', '1078', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_02.asm', '107B', 'cmp al, byte ptr [0xdcd8]'),
    ('seg_01EF_02.asm', '107F', 'je 0x10a5'),
    ('seg_01EF_02.asm', '1081', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '1084', 'cmp byte ptr es:[di + 0x24], 0'),
    ('seg_01EF_02.asm', '1089', 'je 0x10a1'),
    ('seg_01EF_02.asm', '108B', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '108E', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '1092', 'les di, ptr [0xd7ae]'),
    ('seg_01EF_02.asm', '1096', 'add di, ax'),
    ('seg_01EF_02.asm', '1098', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_02.asm', '109B', 'cmp al, byte ptr [0xdcd8]'),
    ('seg_01EF_02.asm', '109F', 'jne 0x10a5'),
    ('seg_01EF_02.asm', '10A1', 'mov al, 0'),
    ('seg_01EF_02.asm', '10A3', 'jmp 0x10a7'),
    ('seg_01EF_02.asm', '10A5', 'mov al, 1'),
    ('seg_01EF_02.asm', '10A7', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_02.asm', '10AA', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '10AD', 'leave'),
    ('seg_01EF_02.asm', '10AE', 'ret 2'),
    ('seg_01EF_02.asm', '10B1', 'enter 0xc, 0'),
    ('seg_01EF_02.asm', '10B5', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '10B8', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '10BC', 'shl ax, 3'),
    ('seg_01EF_02.asm', '10BF', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_02.asm', '10C3', 'add di, ax'),
    ('seg_01EF_02.asm', '10C5', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_02.asm', '10C8', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_02.asm', '10CB', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '10CF', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '10D3', 'xor ah, ah'),
    ('seg_01EF_02.asm', '10D5', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '10D8', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '10DC', 'add di, ax'),
    ('seg_01EF_02.asm', '10DE', 'add di, 0x83'),
    ('seg_01EF_02.asm', '10E2', 'mov word ptr [bp - 0xc], di'),
    ('seg_01EF_02.asm', '10E5', 'mov word ptr [bp - 0xa], es'),
    ('seg_01EF_02.asm', '10E8', 'mov byte ptr [bp - 1], 0'),
    ('seg_01EF_02.asm', '10EC', 'mov word ptr [bp - 4], 1'),
    ('seg_01EF_02.asm', '10F1', 'jmp 0x10f6'),
    ('seg_01EF_02.asm', '10F3', 'inc word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '10F6', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '10F9', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_02.asm', '10FC', 'add di, ax'),
    ('seg_01EF_02.asm', '10FE', 'cmp byte ptr es:[di + 0x15], 0'),
    ('seg_01EF_02.asm', '1103', 'je 0x112e'),
    ('seg_01EF_02.asm', '1105', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '1108', 'mov al, byte ptr es:[di + 1]'),
    ('seg_01EF_02.asm', '110C', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '110F', 'cmp al, byte ptr [di + 0x1e3]'),
    ('seg_01EF_02.asm', '1113', 'jb 0x112e'),
    ('seg_01EF_02.asm', '1115', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '1118', 'inc ax'),
    ('seg_01EF_02.asm', '1119', 'mov di, ax'),
    ('seg_01EF_02.asm', '111B', 'mov al, byte ptr [di + 0x1e3]'),
    ('seg_01EF_02.asm', '111F', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '1122', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_01EF_02.asm', '1126', 'jbe 0x112e'),
    ('seg_01EF_02.asm', '1128', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_02.asm', '112C', 'jmp 0x1134'),
    ('seg_01EF_02.asm', '112E', 'cmp word ptr [bp - 4], 7'),
    ('seg_01EF_02.asm', '1132', 'jne 0x10f3'),
    ('seg_01EF_02.asm', '1134', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '1137', 'leave'),
    ('seg_01EF_02.asm', '1138', 'ret 2'),
    ('seg_01EF_02.asm', '113B', 'enter 6, 0'),
    ('seg_01EF_02.asm', '113F', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1143', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1147', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1149', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '114C', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1150', 'add di, ax'),
    ('seg_01EF_02.asm', '1152', 'add di, 0x83'),
    ('seg_01EF_02.asm', '1156', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_02.asm', '1159', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_02.asm', '115C', 'cmp byte ptr es:[di + 0x1d], 0'),
    ('seg_01EF_02.asm', '1161', 'je 0x1173'),
    ('seg_01EF_02.asm', '1163', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '1166', 'push word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '116A', 'call far 1B55:4E0C'),
    ('seg_01EF_02.asm', '116F', 'cmp al, 9'),
    ('seg_01EF_02.asm', '1171', 'jb 0x1191'),
    ('seg_01EF_02.asm', '1173', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '1176', 'cmp byte ptr es:[di + 0x1e], 0'),
    ('seg_01EF_02.asm', '117B', 'je 0x118d'),
    ('seg_01EF_02.asm', '117D', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '1180', 'push word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '1184', 'call far 1B55:4E0C'),
    ('seg_01EF_02.asm', '1189', 'cmp al, 9'),
    ('seg_01EF_02.asm', '118B', 'jae 0x1191'),
    ('seg_01EF_02.asm', '118D', 'mov al, 0'),
    ('seg_01EF_02.asm', '118F', 'jmp 0x1193'),
    ('seg_01EF_02.asm', '1191', 'mov al, 1'),
    ('seg_01EF_02.asm', '1193', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_02.asm', '1196', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '1199', 'leave'),
    ('seg_01EF_02.asm', '119A', 'ret 2'),
    ('seg_01EF_02.asm', '119D', 'enter 0xa, 0'),
    ('seg_01EF_02.asm', '11A1', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '11A4', 'imul ax, word ptr ss:[di + 6], 0xf'),
    ('seg_01EF_02.asm', '11A9', 'les di, ptr [0xd7be]'),
    ('seg_01EF_02.asm', '11AD', 'add di, ax'),
    ('seg_01EF_02.asm', '11AF', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_02.asm', '11B2', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_02.asm', '11B5', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '11B9', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '11BD', 'xor ah, ah'),
    ('seg_01EF_02.asm', '11BF', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '11C2', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '11C6', 'add di, ax'),
    ('seg_01EF_02.asm', '11C8', 'add di, 0x83'),
    ('seg_01EF_02.asm', '11CC', 'mov word ptr [bp - 0xa], di'),
    ('seg_01EF_02.asm', '11CF', 'mov word ptr [bp - 8], es'),
    ('seg_01EF_02.asm', '11D2', 'cmp byte ptr es:[di + 0x1f], 0'),
    ('seg_01EF_02.asm', '11D7', 'je 0x11e3'),
    ('seg_01EF_02.asm', '11D9', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '11DC', 'cmp byte ptr es:[di + 6], 0x11'),
    ('seg_01EF_02.asm', '11E1', 'jl 0x11fb'),
    ('seg_01EF_02.asm', '11E3', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_02.asm', '11E6', 'cmp byte ptr es:[di + 0x20], 0'),
    ('seg_01EF_02.asm', '11EB', 'je 0x11f7'),
    ('seg_01EF_02.asm', '11ED', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '11F0', 'cmp byte ptr es:[di + 6], 0x11'),
    ('seg_01EF_02.asm', '11F5', 'jge 0x11fb'),
    ('seg_01EF_02.asm', '11F7', 'mov al, 0'),
    ('seg_01EF_02.asm', '11F9', 'jmp 0x11fd'),
    ('seg_01EF_02.asm', '11FB', 'mov al, 1'),
    ('seg_01EF_02.asm', '11FD', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_02.asm', '1200', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '1203', 'leave'),
    ('seg_01EF_02.asm', '1204', 'ret 2'),
    ('seg_01EF_02.asm', '1207', 'enter 0xa, 0'),
    ('seg_01EF_02.asm', '120B', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '120E', 'imul ax, word ptr ss:[di + 6], 0xf'),
    ('seg_01EF_02.asm', '1213', 'les di, ptr [0xd7be]'),
    ('seg_01EF_02.asm', '1217', 'add di, ax'),
    ('seg_01EF_02.asm', '1219', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_02.asm', '121C', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_02.asm', '121F', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1223', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1227', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1229', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '122C', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1230', 'add di, ax'),
    ('seg_01EF_02.asm', '1232', 'add di, 0x83'),
    ('seg_01EF_02.asm', '1236', 'mov word ptr [bp - 0xa], di'),
    ('seg_01EF_02.asm', '1239', 'mov word ptr [bp - 8], es'),
    ('seg_01EF_02.asm', '123C', 'cmp byte ptr es:[di + 0x21], 0'),
    ('seg_01EF_02.asm', '1241', 'je 0x1254'),
    ('seg_01EF_02.asm', '1243', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '1246', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_01EF_02.asm', '124B', 'je 0x126c'),
    ('seg_01EF_02.asm', '124D', 'cmp byte ptr es:[di + 7], 9'),
    ('seg_01EF_02.asm', '1252', 'jl 0x126c'),
    ('seg_01EF_02.asm', '1254', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_02.asm', '1257', 'cmp byte ptr es:[di + 0x22], 0'),
    ('seg_01EF_02.asm', '125C', 'je 0x1268'),
    ('seg_01EF_02.asm', '125E', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '1261', 'cmp byte ptr es:[di + 7], 9'),
    ('seg_01EF_02.asm', '1266', 'jge 0x126c'),
    ('seg_01EF_02.asm', '1268', 'mov al, 0'),
    ('seg_01EF_02.asm', '126A', 'jmp 0x126e'),
    ('seg_01EF_02.asm', '126C', 'mov al, 1'),
    ('seg_01EF_02.asm', '126E', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_02.asm', '1271', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '1274', 'leave'),
    ('seg_01EF_02.asm', '1275', 'ret 2'),
    ('seg_01EF_02.asm', '1278', 'enter 0xc, 0'),
    ('seg_01EF_02.asm', '127C', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '127F', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '1283', 'shl ax, 3'),
    ('seg_01EF_02.asm', '1286', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_02.asm', '128A', 'add di, ax'),
    ('seg_01EF_02.asm', '128C', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1290', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1294', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1296', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '1299', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '129D', 'add di, ax'),
    ('seg_01EF_02.asm', '129F', 'add di, 0x83'),
    ('seg_01EF_02.asm', '12A3', 'mov word ptr [bp - 0xc], di'),
    ('seg_01EF_02.asm', '12A6', 'mov word ptr [bp - 0xa], es'),
    ('seg_01EF_02.asm', '12A9', 'mov byte ptr [bp - 1], 0'),
    ('seg_01EF_02.asm', '12AD', 'mov word ptr [bp - 4], 1'),
    ('seg_01EF_02.asm', '12B2', 'jmp 0x12b7'),
    ('seg_01EF_02.asm', '12B4', 'inc word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '12B7', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '12BA', 'les di, ptr [bp - 0xc]'),
    ('seg_01EF_02.asm', '12BD', 'add di, ax'),
    ('seg_01EF_02.asm', '12BF', 'cmp byte ptr es:[di - 1], 0'),
    ('seg_01EF_02.asm', '12C4', 'je 0x1317'),
    ('seg_01EF_02.asm', '12C6', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '12C9', 'push word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '12CD', 'call far 1B55:485D'),
    ('seg_01EF_02.asm', '12D2', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '12D5', 'shl di, 2'),
    ('seg_01EF_02.asm', '12D8', 'cmp dx, word ptr [di + 0x1ea]'),
    ('seg_01EF_02.asm', '12DC', 'jg 0x12e6'),
    ('seg_01EF_02.asm', '12DE', 'jl 0x1317'),
    ('seg_01EF_02.asm', '12E0', 'cmp ax, word ptr [di + 0x1e8]'),
    ('seg_01EF_02.asm', '12E4', 'jb 0x1317'),
    ('seg_01EF_02.asm', '12E6', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '12E9', 'push word ptr ss:[di + 6]'),
    ('seg_01EF_02.asm', '12ED', 'call far 1B55:485D'),
    ('seg_01EF_02.asm', '12F2', 'mov cx, ax'),
    ('seg_01EF_02.asm', '12F4', 'mov bx, dx'),
    ('seg_01EF_02.asm', '12F6', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '12F9', 'inc ax'),
    ('seg_01EF_02.asm', '12FA', 'mov di, ax'),
    ('seg_01EF_02.asm', '12FC', 'shl di, 2'),
    ('seg_01EF_02.asm', '12FF', 'mov ax, word ptr [di + 0x1e8]'),
    ('seg_01EF_02.asm', '1303', 'mov dx, word ptr [di + 0x1ea]'),
    ('seg_01EF_02.asm', '1307', 'cmp dx, bx'),
    ('seg_01EF_02.asm', '1309', 'jg 0x1311'),
    ('seg_01EF_02.asm', '130B', 'jl 0x1317'),
    ('seg_01EF_02.asm', '130D', 'cmp ax, cx'),
    ('seg_01EF_02.asm', '130F', 'jbe 0x1317'),
    ('seg_01EF_02.asm', '1311', 'mov byte ptr [bp - 1], 1'),
    ('seg_01EF_02.asm', '1315', 'jmp 0x131d'),
    ('seg_01EF_02.asm', '1317', 'cmp word ptr [bp - 4], 9'),
    ('seg_01EF_02.asm', '131B', 'jne 0x12b4'),
    ('seg_01EF_02.asm', '131D', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '1320', 'leave'),
    ('seg_01EF_02.asm', '1321', 'ret 2'),
    ('seg_01EF_02.asm', '1324', 'enter 0xa, 0'),
    ('seg_01EF_02.asm', '1328', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_02.asm', '132B', 'shl ax, 3'),
    ('seg_01EF_02.asm', '132E', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_02.asm', '1332', 'add di, ax'),
    ('seg_01EF_02.asm', '1334', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_02.asm', '1337', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_02.asm', '133A', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '133E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1342', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1344', 'imul ax, ax, 0x25'),
    ('seg_01EF_02.asm', '1347', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '134B', 'add di, ax'),
    ('seg_01EF_02.asm', '134D', 'add di, 0x83'),
    ('seg_01EF_02.asm', '1351', 'mov word ptr [bp - 0xa], di'),
    ('seg_01EF_02.asm', '1354', 'mov word ptr [bp - 8], es'),
    ('seg_01EF_02.asm', '1357', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '135A', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_02.asm', '135D', 'xor ah, ah'),
    ('seg_01EF_02.asm', '135F', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '1362', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_01EF_02.asm', '1366', 'je 0x13ad'),
    ('seg_01EF_02.asm', '1368', 'les di, ptr [bp - 6]'),
    ('seg_01EF_02.asm', '136B', 'mov al, byte ptr es:[di + 7]'),
    ('seg_01EF_02.asm', '136F', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1371', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_02.asm', '1374', 'add di, ax'),
    ('seg_01EF_02.asm', '1376', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_01EF_02.asm', '137B', 'je 0x13ad'),
    ('seg_01EF_02.asm', '137D', 'push bp'),
    ('seg_01EF_02.asm', '137E', 'call 0x1043'),
    ('seg_01EF_02.asm', '1381', 'or al, al'),
    ('seg_01EF_02.asm', '1383', 'je 0x13ad'),
    ('seg_01EF_02.asm', '1385', 'push bp'),
    ('seg_01EF_02.asm', '1386', 'call 0x10b1'),
    ('seg_01EF_02.asm', '1389', 'or al, al'),
    ('seg_01EF_02.asm', '138B', 'je 0x13ad'),
    ('seg_01EF_02.asm', '138D', 'push bp'),
    ('seg_01EF_02.asm', '138E', 'call 0x113b'),
    ('seg_01EF_02.asm', '1391', 'or al, al'),
    ('seg_01EF_02.asm', '1393', 'je 0x13ad'),
    ('seg_01EF_02.asm', '1395', 'push bp'),
    ('seg_01EF_02.asm', '1396', 'call 0x119d'),
    ('seg_01EF_02.asm', '1399', 'or al, al'),
    ('seg_01EF_02.asm', '139B', 'je 0x13ad'),
    ('seg_01EF_02.asm', '139D', 'push bp'),
    ('seg_01EF_02.asm', '139E', 'call 0x1207'),
    ('seg_01EF_02.asm', '13A1', 'or al, al'),
    ('seg_01EF_02.asm', '13A3', 'je 0x13ad'),
    ('seg_01EF_02.asm', '13A5', 'push bp'),
    ('seg_01EF_02.asm', '13A6', 'call 0x1278'),
    ('seg_01EF_02.asm', '13A9', 'or al, al'),
    ('seg_01EF_02.asm', '13AB', 'jne 0x13b1'),
    ('seg_01EF_02.asm', '13AD', 'mov al, 0'),
    ('seg_01EF_02.asm', '13AF', 'jmp 0x13b3'),
    ('seg_01EF_02.asm', '13B1', 'mov al, 1'),
    ('seg_01EF_02.asm', '13B3', 'mov byte ptr [bp - 1], al'),
    ('seg_01EF_02.asm', '13B6', 'mov al, byte ptr [bp - 1]'),
    ('seg_01EF_02.asm', '13B9', 'leave'),
    ('seg_01EF_02.asm', '13BA', 'ret 4'),
    ('seg_01EF_02.asm', '13BD', 'enter 8, 0'),
    ('seg_01EF_02.asm', '13C1', 'xor ax, ax'),
    ('seg_01EF_02.asm', '13C3', 'mov word ptr [0xd686], ax'),
    ('seg_01EF_02.asm', '13C6', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '13C9', 'mov word ptr ss:[di - 6], 1'),
    ('seg_01EF_02.asm', '13CF', 'mov byte ptr [0x1e3], 1'),
    ('seg_01EF_02.asm', '13D4', 'mov word ptr [bp - 4], 1'),
    ('seg_01EF_02.asm', '13D9', 'jmp 0x13de'),
    ('seg_01EF_02.asm', '13DB', 'inc word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '13DE', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '13E1', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_02.asm', '13E5', 'xor ah, ah'),
    ('seg_01EF_02.asm', '13E7', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '13EA', 'cmp ax, word ptr ss:[di - 4]'),
    ('seg_01EF_02.asm', '13EE', 'je 0x1456'),
    ('seg_01EF_02.asm', '13F0', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_02.asm', '13F5', 'jmp 0x13fa'),
    ('seg_01EF_02.asm', '13F7', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '13FA', 'mov di, word ptr [bp - 4]'),
    ('seg_01EF_02.asm', '13FD', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_02.asm', '1401', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1403', 'imul ax, ax, 0x3e'),
    ('seg_01EF_02.asm', '1406', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_02.asm', '140A', 'add di, ax'),
    ('seg_01EF_02.asm', '140C', 'add di, 0xffc2'),
    ('seg_01EF_02.asm', '1410', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_02.asm', '1413', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_02.asm', '1416', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1419', 'shl ax, 1'),
    ('seg_01EF_02.asm', '141B', 'add di, ax'),
    ('seg_01EF_02.asm', '141D', 'cmp word ptr es:[di - 2], 0'),
    ('seg_01EF_02.asm', '1422', 'je 0x1450'),
    ('seg_01EF_02.asm', '1424', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1427', 'shl ax, 1'),
    ('seg_01EF_02.asm', '1429', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '142C', 'add di, ax'),
    ('seg_01EF_02.asm', '142E', 'push word ptr es:[di - 2]'),
    ('seg_01EF_02.asm', '1432', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '1435', 'push di'),
    ('seg_01EF_02.asm', '1436', 'call 0x1324'),
    ('seg_01EF_02.asm', '1439', 'or al, al'),
    ('seg_01EF_02.asm', '143B', 'je 0x1450'),
    ('seg_01EF_02.asm', '143D', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1440', 'shl ax, 1'),
    ('seg_01EF_02.asm', '1442', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '1445', 'add di, ax'),
    ('seg_01EF_02.asm', '1447', 'push word ptr es:[di - 2]'),
    ('seg_01EF_02.asm', '144B', 'call far 1B55:453D'),
    ('seg_01EF_02.asm', '1450', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_01EF_02.asm', '1454', 'jne 0x13f7'),
    ('seg_01EF_02.asm', '1456', 'cmp word ptr [bp - 4], 0xb0'),
    ('seg_01EF_02.asm', '145B', 'je 0x1460'),
    ('seg_01EF_02.asm', '145D', 'jmp 0x13db'),
    ('seg_01EF_02.asm', '1460', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1464', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '1468', 'xor ah, ah'),
    ('seg_01EF_02.asm', '146A', 'mov di, ax'),
    ('seg_01EF_02.asm', '146C', 'mov al, byte ptr [di + 0x20f]'),
    ('seg_01EF_02.asm', '1470', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1472', 'mov di, ax'),
    ('seg_01EF_02.asm', '1474', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_01EF_02.asm', '1479', 'jne 0x147e'),
    ('seg_01EF_02.asm', '147B', 'jmp 0x1520'),
    ('seg_01EF_02.asm', '147E', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_02.asm', '1482', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_02.asm', '1485', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_02.asm', '1488', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_02.asm', '148D', 'jmp 0x1492'),
    ('seg_01EF_02.asm', '148F', 'inc word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1492', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '1495', 'shl ax, 1'),
    ('seg_01EF_02.asm', '1497', 'mov dx, ax'),
    ('seg_01EF_02.asm', '1499', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '149C', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '14A0', 'xor ah, ah'),
    ('seg_01EF_02.asm', '14A2', 'mov di, ax'),
    ('seg_01EF_02.asm', '14A4', 'mov al, byte ptr [di + 0x20f]'),
    ('seg_01EF_02.asm', '14A8', 'xor ah, ah'),
    ('seg_01EF_02.asm', '14AA', 'imul ax, ax, 0x28'),
    ('seg_01EF_02.asm', '14AD', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '14B0', 'add di, ax'),
    ('seg_01EF_02.asm', '14B2', 'add di, dx'),
    ('seg_01EF_02.asm', '14B4', 'cmp word ptr es:[di + 0x2e], 0'),
    ('seg_01EF_02.asm', '14B9', 'je 0x1517'),
    ('seg_01EF_02.asm', '14BB', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '14BE', 'shl ax, 1'),
    ('seg_01EF_02.asm', '14C0', 'mov dx, ax'),
    ('seg_01EF_02.asm', '14C2', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '14C5', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '14C9', 'xor ah, ah'),
    ('seg_01EF_02.asm', '14CB', 'mov di, ax'),
    ('seg_01EF_02.asm', '14CD', 'mov al, byte ptr [di + 0x20f]'),
    ('seg_01EF_02.asm', '14D1', 'xor ah, ah'),
    ('seg_01EF_02.asm', '14D3', 'imul ax, ax, 0x28'),
    ('seg_01EF_02.asm', '14D6', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '14D9', 'add di, ax'),
    ('seg_01EF_02.asm', '14DB', 'add di, dx'),
    ('seg_01EF_02.asm', '14DD', 'push word ptr es:[di + 0x2e]'),
    ('seg_01EF_02.asm', '14E1', 'mov di, word ptr [bp + 4]'),
    ('seg_01EF_02.asm', '14E4', 'push di'),
    ('seg_01EF_02.asm', '14E5', 'call 0x1324'),
    ('seg_01EF_02.asm', '14E8', 'or al, al'),
    ('seg_01EF_02.asm', '14EA', 'je 0x1517'),
    ('seg_01EF_02.asm', '14EC', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_02.asm', '14EF', 'shl ax, 1'),
    ('seg_01EF_02.asm', '14F1', 'mov dx, ax'),
    ('seg_01EF_02.asm', '14F3', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '14F6', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_02.asm', '14FA', 'xor ah, ah'),
    ('seg_01EF_02.asm', '14FC', 'mov di, ax'),
    ('seg_01EF_02.asm', '14FE', 'mov al, byte ptr [di + 0x20f]'),
    ('seg_01EF_02.asm', '1502', 'xor ah, ah'),
    ('seg_01EF_02.asm', '1504', 'imul ax, ax, 0x28'),
    ('seg_01EF_02.asm', '1507', 'les di, ptr [bp - 8]'),
    ('seg_01EF_02.asm', '150A', 'add di, ax'),
    ('seg_01EF_02.asm', '150C', 'add di, dx'),
    ('seg_01EF_02.asm', '150E', 'push word ptr es:[di + 0x2e]'),
    ('seg_01EF_02.asm', '1512', 'call far 1B55:453D'),
    ('seg_01EF_02.asm', '1517', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_01EF_02.asm', '151B', 'je 0x1520'),
    ('seg_01EF_02.asm', '151D', 'jmp 0x148f'),
    ('seg_01EF_02.asm', '1520', 'leave'),
    ('seg_01EF_02.asm', '1521', 'ret 2'),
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
    ('seg_1B55_07.asm', '453D', 'push bp'),
    ('seg_1B55_07.asm', '453E', 'mov bp, sp'),
    ('seg_1B55_07.asm', '4540', 'cmp word ptr [0xd686], 0x190'),
    ('seg_1B55_07.asm', '4546', 'jae 0x4559'),
    ('seg_1B55_07.asm', '4548', 'inc word ptr [0xd686]'),
    ('seg_1B55_07.asm', '454C', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '454F', 'mov di, word ptr [0xd686]'),
    ('seg_1B55_07.asm', '4553', 'shl di, 1'),
    ('seg_1B55_07.asm', '4555', 'mov word ptr [di - 0x2e26], ax'),
    ('seg_1B55_07.asm', '4559', 'leave'),
    ('seg_1B55_07.asm', '455A', 'retf 2'),
    ('seg_1B55_08.asm', '4E0C', 'enter 8, 0'),
    ('seg_1B55_08.asm', '4E10', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_08.asm', '4E13', 'shl ax, 3'),
    ('seg_1B55_08.asm', '4E16', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_08.asm', '4E1A', 'add di, ax'),
    ('seg_1B55_08.asm', '4E1C', 'mov word ptr [bp - 8], di'),
    ('seg_1B55_08.asm', '4E1F', 'mov word ptr [bp - 6], es'),
    ('seg_1B55_08.asm', '4E22', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1B55_08.asm', '4E27', 'jae 0x4e5d'),
    ('seg_1B55_08.asm', '4E29', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4E2D', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E2F', 'dec ax'),
    ('seg_1B55_08.asm', '4E30', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4E33', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_08.asm', '4E37', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E39', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4E3B', 'mov ax, 0x12'),
    ('seg_1B55_08.asm', '4E3E', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4E40', 'mov si, ax'),
    ('seg_1B55_08.asm', '4E42', 'shl ax, 1'),
    ('seg_1B55_08.asm', '4E44', 'add ax, si'),
    ('seg_1B55_08.asm', '4E46', 'sub word ptr [bp - 4], ax'),
    ('seg_1B55_08.asm', '4E49', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_08.asm', '4E4C', 'cdq'),
    ('seg_1B55_08.asm', '4E4D', 'push dx'),
    ('seg_1B55_08.asm', '4E4E', 'push ax'),
    ('seg_1B55_08.asm', '4E4F', 'push 0'),
    ('seg_1B55_08.asm', '4E51', 'push 0'),
    ('seg_1B55_08.asm', '4E53', 'call far 24BC:04C0'),
    ('seg_1B55_08.asm', '4E58', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4E5B', 'jmp 0x4e7a'),
    ('seg_1B55_08.asm', '4E5D', 'les di, ptr [bp - 8]'),
    ('seg_1B55_08.asm', '4E60', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1B55_08.asm', '4E64', 'shr al, 1'),
    ('seg_1B55_08.asm', '4E66', 'mov al, 0'),
    ('seg_1B55_08.asm', '4E68', 'jae 0x4e6b'),
    ('seg_1B55_08.asm', '4E6A', 'inc ax'),
    ('seg_1B55_08.asm', '4E6B', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E6D', 'mov dx, ax'),
    ('seg_1B55_08.asm', '4E6F', 'mov al, byte ptr es:[di + 5]'),
    ('seg_1B55_08.asm', '4E73', 'xor ah, ah'),
    ('seg_1B55_08.asm', '4E75', 'sub ax, dx'),
    ('seg_1B55_08.asm', '4E77', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_08.asm', '4E7A', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_08.asm', '4E7D', 'leave'),
    ('seg_1B55_08.asm', '4E7E', 'retf 2'),
]

PRICE0, POSITION0, AGE0, DONE, PAIRS0 = 0, 8, 0x16, 0x1C, 0x1D        # K offsets: 8 price bands, 14 positions, 6 age bands (+ DONE), 4 pairs
KSIZE, CAP = 0x25, 0x190
PAIR_NAMES = ['hardness', 'confidence', 'fitness', 'nationality']
PRICE_ROWS, POSITION_ROWS, AGE_ROWS = 8, 14, 6
MARK_COLS = dict(price=25, position=48, age=60, pairs=77)
SOFT_LIMIT, CONFIDENT_LIMIT, FIT_LIMIT = 9, 0x11, 9
YOUNG = 18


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


def _longs():
    out = [None]
    for i in range(1, 11):
        a = 0x1E8 + 4 * i
        out.append(int.from_bytes(bytes(DS[a + j] for j in range(4)), 'little', signed=True))
    return out


LOW = _longs()                                                  # DS:01E8 + 4i, i = 1..10
AGE_BOUND = [None] + [DS[0x1E3 + i] for i in range(1, 9)]       # DS:01E3 + i, i = 1..8
OTHER = [None, DS[0x210], DS[0x211]]                            # DS:020F + manager


def price_ok(value, k, low=None):
    """1278: some price band i (flag K[i - 1], i = 1..9) holds the value, `low[i] <= value < low[i + 1]` (signed 32 bits). The ninth turn reads K[8], the goalkeeper's flag."""
    low = low or LOW
    for i in range(1, 10):
        if k[PRICE0 + i - 1] and low[i] <= value < low[i + 1]:
            return True
    return False


def age_ok(age, k, bound=None):
    """10B1: some age band i = 1..7 (flag K[0x15 + i]) holds the age, `bound[i] <= age < bound[i + 1]` (unsigned bytes); the seventh turn reads DONE and never holds."""
    bound = bound or AGE_BOUND
    for i in range(1, 8):
        if k[AGE0 - 1 + i] and bound[i] <= age < bound[i + 1]:
            return True
    return False


def nationality_ok(nationality, home, k):
    """1043: domestic (K[0x23]) when the player's nationality byte `DS:D7AE[id]` is the league's `DS:DCD8`, foreign (K[0x24]) when it is not."""
    return bool((k[PAIRS0 + 6] and nationality == home) or (k[PAIRS0 + 7] and nationality != home))


def hardness_of(age, count, byte3):
    """1B55:4E0C: under 18, the signed maximum of p8[5] - 1 - 3 (18 - age) and 0, low byte; else p8[5] - (p8[3] & 1)."""
    if age < YOUNG:
        return max(count - 1 - 3 * (YOUNG - age), 0) & 0xFF
    return (count - (byte3 & 1)) & 0xFF


def hardness_ok(hardness, k):
    """113B: soft (K[0x1D]) when the hardness is below 9, hard (K[0x1E]) when it is 9 or more (unsigned)."""
    return bool((k[PAIRS0] and hardness < SOFT_LIMIT) or (k[PAIRS0 + 1] and hardness >= SOFT_LIMIT))


def signed(b):
    return b - 256 if b > 127 else b


def confidence_ok(confidence, k):
    """119D: unconfident (K[0x1F]) when p15[6] < 0x11, confident (K[0x20]) when it is 0x11 or more (signed bytes)."""
    return bool((k[PAIRS0 + 2] and signed(confidence) < CONFIDENT_LIMIT) or (k[PAIRS0 + 3] and signed(confidence) >= CONFIDENT_LIMIT))


def fitness_ok(energy, injury, k):
    """1207: unfit (K[0x21]) when p15[8] is 0 (injured) or p15[7] < 9; fit (K[0x22]) when p15[7] >= 9, injured or not (signed bytes)."""
    return bool((k[PAIRS0 + 4] and (injury == 0 or signed(energy) < FIT_LIMIT)) or (k[PAIRS0 + 5] and signed(energy) >= FIT_LIMIT))


def fits(f, k, human, home):
    """01EF:1324(id): not of the human's club, the position's flag K[8 + p8[7]], then nationality, age, hardness, confidence, fitness and price."""
    return bool(f['club'] != human and k[POSITION0 + f['position']] and nationality_ok(f['nationality'], home, k) and age_ok(f['age'], k) and
                hardness_ok(hardness_of(f['age'], f['count'], f['byte3']), k) and confidence_ok(f['confidence'], k) and fitness_ok(f['energy'], f['injury'], k) and
                price_ok(f['value'], k))


def search(order, human, squads, other_list, accept, cap=CAP):
    """01EF:13BD: the clubs in list order (DS:D7D6), the human's own skipped, each squad's slots 1..20; then the other human manager's own list; appended (1B55:453D) up to 400."""
    out = []

    def take(pid):
        if pid and accept(pid) and len(out) < cap:
            out.append(pid)
    for club in order:
        if club == human:
            continue
        for pid in squads(club):
            take(pid)
    for pid in other_list or []:
        take(pid)
    return out


T193, T197 = T212.T193, T212.T197


def value_of(save, pid):
    """1B55:485D(pid) of the save's player: code p8[4], the level byte of his club (+0x37), age p8[1], the rating byte p8[2], goalkeeper p8[7] = 0, the 15-byte word +2 (F208 item 1)."""
    a, b = T193.p8(save, pid), T197.p15(save, pid)
    level = save[T189.CLUB + 62 * (a[0] - 1) + 0x37]
    return T211.transfer_value(a[4], level, a[1], a[2], a[7] == 0, b[2] | b[3] << 8)


def replay(save, league, k=None, cap=CAP):
    """The supplied save and its league file: K of the current manager, the filter on every player, the walk; the names, the first two players' details."""
    sys.path.insert(0, str(ROOT / 'runs/T156'))
    import world
    w = world.World(save, world.League(league))
    m = save[world.R32 + 4]
    at = world.R32 + 0x83 + KSIZE * m
    k = list(save[at:at + KSIZE]) if k is None else list(k)
    human, other = save[world.R37 + m - 1], save[world.R37 + 2 - m]
    home = save[0]

    def feats(pid):
        a, b = T193.p8(save, pid), T197.p15(save, pid)
        return dict(club=a[0], age=a[1], count=a[5], byte3=a[3], position=a[7], nationality=league[w.league.initials_at + 3921 + pid],
                    confidence=b[6], energy=b[7], injury=b[8], value=value_of(save, pid))
    other_list = w.human_list(OTHER[m] - 1) if other else []
    ids = search(list(save[world.R33:world.R33 + world.CLUBS]), human, w.squad_list, other_list, lambda pid: fits(feats(pid), k, human, home), cap)
    names = [f'{w.initial(i)} {w.name(i)}' for i in ids]
    details = {}
    for n, i in zip(names[:2], ids[:2]):
        a, b = T193.p8(save, i), T197.p15(save, i)
        details[n] = dict(age=a[1], club=w.league.club_name(a[0]), value=value_of(save, i), contract=b[0xC], wage=2 * T211.WORDS[b[9]])
    stages, f_all = {}, {pid: feats(pid) for pid in w.players()}
    pool = {pid: f for pid, f in f_all.items() if f['club'] != human}
    stages['players_of_other_clubs'] = len(pool)
    stages['and_position'] = sum(1 for f in pool.values() if k[POSITION0 + f['position']])
    stages['and_age'] = sum(1 for f in pool.values() if k[POSITION0 + f['position']] and age_ok(f['age'], k))
    stages['and_price'] = sum(1 for f in pool.values() if k[POSITION0 + f['position']] and age_ok(f['age'], k) and price_ok(f['value'], k))
    stages['fits_all'] = sum(1 for f in pool.values() if fits(f, k, human, home))
    return dict(marks=k, names=names, ids=ids, details=details, stages=stages)


def marks(text):
    """The conditions screen's marks: price rows 5, 7 .. 19 (col 25), positions rows 5 .. 18 (col 48), ages rows 5, 7 .. 15 (col 60), the eight pair marks rows 5, 6, 10, 11, 15, 16, 20, 21 (col 77)."""
    rows = text.split('\n')

    def at(r, c):
        return 1 if rows[r][c] == '√' else (0 if rows[r][c] == 'x' else None)
    k = [at(r, MARK_COLS['price']) for r in range(5, 5 + 2 * PRICE_ROWS, 2)]
    k += [at(r, MARK_COLS['position']) for r in range(5, 5 + POSITION_ROWS)]
    k += [at(r, MARK_COLS['age']) for r in range(5, 5 + 2 * AGE_ROWS, 2)]
    k += [0]
    k += [at(r, MARK_COLS['pairs']) for r in (5, 6, 10, 11, 15, 16, 20, 21)]
    return k


def screens():
    t = {n: json.loads((T50 / f'step-{n:04d}.json').read_text())['text'] for n in (48, 52, 53)}
    names = [m.group(1).strip() for m in re.finditer(r'║ (.+?)\s*║\$║', t[52])]
    det = {}
    for n in (52, 53):
        s = t[n]
        det[n] = dict(name=re.search(r'│ (\S .+?)\s+Age (\d+)\s+Team (.+?)-*\s', s).group(1), age=int(re.search(r'Age (\d+)', s).group(1)),
                      club=re.search(r'Team (.+?)(?:-+| {2,})', s).group(1), wage=int(re.search(r'Wage (\d+)', s).group(1)), games=int(re.search(r'Games remaining (\d+)', s).group(1)),
                      value=int(re.search(r'Value ([\d,]+)', s).group(1).replace(',', '')))
    return marks(t[48]), names, det


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T213 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T213 listing ok: {len(CITED)} cited instructions and the three tables')
    flags, names, det = screens()
    want = [0] * 4 + [1] + [0] * 3 + [0] * 13 + [1] + [0, 0, 1, 1, 0, 0] + [0] + [1] * 8
    if flags != want or len(names) != 15 or names[:3] != ['T Sheringham', 'D Holdsworth', 'G Peacock'] or det[52]['value'] != 860000 or det[53]['value'] != 985000:
        raise SystemExit(f'T213 FAILED: the screens: {flags} {names} {det}')
    print(f'T213 screens ok: the conditions screen\'s 36 marks = price band 5 (750,000 to 1,000,000), the striker, ages 24-26 and 27-29, both of every pair; {len(names)} names listed; '
          f"details: {det[52]['name']} {det[52]['age']} {det[52]['value']:,}, {det[53]['name']} {det[53]['age']} {det[53]['value']:,}")
    out = {'marks': flags, 'names': names, 'details': {str(k): v for k, v in det.items()}}
    path = ROOT / '.cache/One-Nil96/SAVE1.1-0'
    if not path.exists():
        print('T213 save skipped: no .cache (rule 14)')
    else:
        rep = replay(path.read_bytes(), (ROOT / '.cache/One-Nil96/ENGL-95.DAT').read_bytes())
        if rep['names'] != names or rep['marks'] != flags:
            raise SystemExit(f"T213 FAILED: the replay: {rep['names']} marks {rep['marks']}")
        print(f"T213 replay ok: the supplied save's record has the screen's marks; the filter and the walk return the screen's {len(names)} names in its order")
        for n in (52, 53):
            d = det[n]
            r = rep['details'][d['name']]
            if (r['age'], r['club'], r['value'], r['contract'], r['wage']) != (d['age'], d['club'], d['value'], d['games'], d['wage']):
                raise SystemExit(f"T213 FAILED: the details of {d['name']}: screen {d}, replay {r}")
        print('T213 details ok: the two details screens (age, club, value, games remaining, wage) = the save\'s p8, 485D, p15[0xC] and 2 W[p15[9]]')
        out['replay'] = {'count': len(rep['ids']), 'details': rep['details'], 'stages': rep['stages']}
        out['save'] = hashlib.sha256(path.read_bytes()).hexdigest()
    if RECORD.exists():
        want = json.loads(RECORD.read_text())['counts']
        if any(want[k] != out[k] for k in out):
            raise SystemExit('T213 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T213', 'counts': out}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
