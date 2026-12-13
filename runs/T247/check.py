#!/usr/bin/env python3
"""T247: the seasonal history viewer on a seasonal file that does not exist (the answer `n` to F240's question): the red bar `ERROR: <file> not found` of the DOS layer, then F241's notice, then the list or the menu (F241, F242).

    python3 runs/T247/check.py --check                       the listing; the model of the failed open; the committed run of the original
    python3 runs/T247/check.py --record <run dir>            write failed-open-r0001.json from a run of runs/T247/run.py (append-only: refuses to overwrite)

1. The listing (committed under static/): the open (`232A:1250`, `24BC:1341`, `24BC:10A4`, `24BC:101C`), the error bar (`24BC:0E82`, `066F`, the row save and restore `0568`/`0598`, the row `05C8`, `0637`),
   the key wait (`24BC:0C17`), the viewer's open test (`0006:14E2`) and the list's loop test (`0006:1B34`), with the messages and the table of the DOS error codes.
2. The model: the events of a failed open (the bar, its key, the notice, its key) and what the key of the notice decides in the list.
3. The run (`failed-open-r0001.json`): the screens' 25th rows at each step of a run of the original, the screenshots' digests, the files of the game directory and the names `DS:D731`, `DS:D73E`, `DS:D6EC`.
Records hold digests, counts and decoded values (rules 13, 14).
"""
import argparse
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


def _load(task, path=None):
    spec = importlib.util.spec_from_file_location(f't{task}_check', path or ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T244 = _load(244)
T246 = _load(246)
DS = T244.DS
RECORD = HERE / 'failed-open-r0001.json'
LISTING = T244.T216.T189.listing
CITED = [   # (file, address, the listing's text)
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
    ('seg_24BC_03.asm', '1341', 'enter 0x52, 0'),
    ('seg_24BC_03.asm', '1345', 'mov bx, ss'),
    ('seg_24BC_03.asm', '1347', 'mov es, bx'),
    ('seg_24BC_03.asm', '1349', 'mov bx, ds'),
    ('seg_24BC_03.asm', '134B', 'cld'),
    ('seg_24BC_03.asm', '134C', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '134F', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_03.asm', '1352', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_03.asm', '1353', 'cmp al, 0x50'),
    ('seg_24BC_03.asm', '1355', 'jb 0x1359'),
    ('seg_24BC_03.asm', '1357', 'mov al, 0x50'),
    ('seg_24BC_03.asm', '1359', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_03.asm', '135A', 'xchg cx, ax'),
    ('seg_24BC_03.asm', '135B', 'xor ch, ch'),
    ('seg_24BC_03.asm', '135D', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_03.asm', '135F', 'mov ds, bx'),
    ('seg_24BC_03.asm', '1361', 'lea di, [bp - 0x52]'),
    ('seg_24BC_03.asm', '1364', 'push ss'),
    ('seg_24BC_03.asm', '1365', 'push di'),
    ('seg_24BC_03.asm', '1366', 'push 0x3d02'),
    ('seg_24BC_03.asm', '1369', 'call 0x10a4'),
    ('seg_24BC_03.asm', '136C', 'cmp word ptr [0xdf02], 0'),
    ('seg_24BC_03.asm', '1371', 'mov al, 0'),
    ('seg_24BC_03.asm', '1373', 'jne 0x1376'),
    ('seg_24BC_03.asm', '1375', 'inc ax'),
    ('seg_24BC_03.asm', '1376', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_03.asm', '1379', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_03.asm', '137C', 'leave'),
    ('seg_24BC_03.asm', '137D', 'retf 4'),
    ('seg_24BC_02.asm', '10A4', 'enter 0x266, 0'),
    ('seg_24BC_02.asm', '10A8', 'mov bx, ss'),
    ('seg_24BC_02.asm', '10AA', 'mov es, bx'),
    ('seg_24BC_02.asm', '10AC', 'mov bx, ds'),
    ('seg_24BC_02.asm', '10AE', 'cld'),
    ('seg_24BC_02.asm', '10AF', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '10B2', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_02.asm', '10B5', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_02.asm', '10B6', 'cmp al, 0x50'),
    ('seg_24BC_02.asm', '10B8', 'jb 0x10bc'),
    ('seg_24BC_02.asm', '10BA', 'mov al, 0x50'),
    ('seg_24BC_02.asm', '10BC', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_02.asm', '10BD', 'xchg cx, ax'),
    ('seg_24BC_02.asm', '10BE', 'xor ch, ch'),
    ('seg_24BC_02.asm', '10C0', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_02.asm', '10C2', 'mov ds, bx'),
    ('seg_24BC_02.asm', '10C4', 'cmp byte ptr [0xa3f1], 0'),
    ('seg_24BC_02.asm', '10C9', 'je 0x10e9'),
    ('seg_24BC_02.asm', '10CB', 'lea di, [bp - 0x266]'),
    ('seg_24BC_02.asm', '10CF', 'push ss'),
    ('seg_24BC_02.asm', '10D0', 'push di'),
    ('seg_24BC_02.asm', '10D1', 'mov di, 0x1077'),
    ('seg_24BC_02.asm', '10D4', 'push cs'),
    ('seg_24BC_02.asm', '10D5', 'push di'),
    ('seg_24BC_02.asm', '10D6', 'call far 26C9:0B53'),
    ('seg_24BC_02.asm', '10DB', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '10DE', 'push ss'),
    ('seg_24BC_02.asm', '10DF', 'push di'),
    ('seg_24BC_02.asm', '10E0', 'call far 26C9:0BD2'),
    ('seg_24BC_02.asm', '10E5', 'push cs'),
    ('seg_24BC_02.asm', '10E6', 'call 0x637'),
    ('seg_24BC_02.asm', '10E9', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '10EC', 'push ss'),
    ('seg_24BC_02.asm', '10ED', 'push di'),
    ('seg_24BC_02.asm', '10EE', 'lea di, [bp - 0x166]'),
    ('seg_24BC_02.asm', '10F2', 'push ss'),
    ('seg_24BC_02.asm', '10F3', 'push di'),
    ('seg_24BC_02.asm', '10F4', 'call 0xfd6'),
    ('seg_24BC_02.asm', '10F7', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '10FA', 'push ss'),
    ('seg_24BC_02.asm', '10FB', 'push di'),
    ('seg_24BC_02.asm', '10FC', 'mov di, 0xdf08'),
    ('seg_24BC_02.asm', '10FF', 'push ds'),
    ('seg_24BC_02.asm', '1100', 'push di'),
    ('seg_24BC_02.asm', '1101', 'push 0x50'),
    ('seg_24BC_02.asm', '1103', 'call far 26C9:0B6D'),
    ('seg_24BC_02.asm', '1108', 'mov ax, ss'),
    ('seg_24BC_02.asm', '110A', 'mov word ptr [bp - 0x58], ax'),
    ('seg_24BC_02.asm', '110D', 'lea ax, [bp - 0x166]'),
    ('seg_24BC_02.asm', '1111', 'mov word ptr [bp - 0x60], ax'),
    ('seg_24BC_02.asm', '1114', 'xor ax, ax'),
    ('seg_24BC_02.asm', '1116', 'mov word ptr [bp - 0x62], ax'),
    ('seg_24BC_02.asm', '1119', 'mov ax, word ptr [bp + 4]'),
    ('seg_24BC_02.asm', '111C', 'mov word ptr [bp - 0x66], ax'),
    ('seg_24BC_02.asm', '111F', 'lea di, [bp - 0x66]'),
    ('seg_24BC_02.asm', '1122', 'push ss'),
    ('seg_24BC_02.asm', '1123', 'push di'),
    ('seg_24BC_02.asm', '1124', 'call far 26B8:00A7'),
    ('seg_24BC_02.asm', '1129', 'lea di, [bp - 0x66]'),
    ('seg_24BC_02.asm', '112C', 'push ss'),
    ('seg_24BC_02.asm', '112D', 'push di'),
    ('seg_24BC_02.asm', '112E', 'call 0x101c'),
    ('seg_24BC_02.asm', '1131', 'cmp byte ptr [0xa3f1], 0'),
    ('seg_24BC_02.asm', '1136', 'jne 0x113a'),
    ('seg_24BC_02.asm', '1138', 'jmp 0x1164'),
    ('seg_24BC_02.asm', '113A', 'cmp word ptr [0xdf02], 0x98'),
    ('seg_24BC_02.asm', '1140', 'je 0x114f'),
    ('seg_24BC_02.asm', '1142', 'mov di, 0xdf08'),
    ('seg_24BC_02.asm', '1145', 'push ds'),
    ('seg_24BC_02.asm', '1146', 'push di'),
    ('seg_24BC_02.asm', '1147', 'push word ptr [0xdf02]'),
    ('seg_24BC_02.asm', '114B', 'push cs'),
    ('seg_24BC_02.asm', '114C', 'call 0xe82'),
    ('seg_24BC_02.asm', '114F', 'cmp word ptr [0xdf02], 0x98'),
    ('seg_24BC_02.asm', '1155', 'jne 0x1164'),
    ('seg_24BC_02.asm', '1157', 'mov di, 0x1080'),
    ('seg_24BC_02.asm', '115A', 'push cs'),
    ('seg_24BC_02.asm', '115B', 'push di'),
    ('seg_24BC_02.asm', '115C', 'push cs'),
    ('seg_24BC_02.asm', '115D', 'call 0x784'),
    ('seg_24BC_02.asm', '1160', 'or al, al'),
    ('seg_24BC_02.asm', '1162', 'jne 0x1108'),
    ('seg_24BC_02.asm', '1164', 'leave'),
    ('seg_24BC_02.asm', '1165', 'ret 6'),
    ('seg_24BC_02.asm', '101C', 'enter 4, 0'),
    ('seg_24BC_02.asm', '1020', 'les di, ptr [bp + 4]'),
    ('seg_24BC_02.asm', '1023', 'mov word ptr [bp - 4], di'),
    ('seg_24BC_02.asm', '1026', 'mov word ptr [bp - 2], es'),
    ('seg_24BC_02.asm', '1029', 'mov ax, word ptr es:[di + 0x12]'),
    ('seg_24BC_02.asm', '102D', 'and ax, 1'),
    ('seg_24BC_02.asm', '1030', 'cmp ax, 1'),
    ('seg_24BC_02.asm', '1033', 'jne 0x1042'),
    ('seg_24BC_02.asm', '1035', 'xor ax, ax'),
    ('seg_24BC_02.asm', '1037', 'mov word ptr [0xdf04], ax'),
    ('seg_24BC_02.asm', '103A', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_02.asm', '103D', 'mov word ptr [0xdf02], ax'),
    ('seg_24BC_02.asm', '1040', 'jmp 0x1050'),
    ('seg_24BC_02.asm', '1042', 'xor ax, ax'),
    ('seg_24BC_02.asm', '1044', 'mov word ptr [0xdf02], ax'),
    ('seg_24BC_02.asm', '1047', 'les di, ptr [bp - 4]'),
    ('seg_24BC_02.asm', '104A', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_02.asm', '104D', 'mov word ptr [0xdf04], ax'),
    ('seg_24BC_02.asm', '1050', 'leave'),
    ('seg_24BC_02.asm', '1051', 'ret 4'),
    ('seg_24BC_02.asm', '0E82', 'enter 0x252, 0'),
    ('seg_24BC_02.asm', '0E86', 'mov bx, ss'),
    ('seg_24BC_02.asm', '0E88', 'mov es, bx'),
    ('seg_24BC_02.asm', '0E8A', 'mov bx, ds'),
    ('seg_24BC_02.asm', '0E8C', 'cld'),
    ('seg_24BC_02.asm', '0E8D', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '0E90', 'lds si, ptr [bp + 8]'),
    ('seg_24BC_02.asm', '0E93', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_02.asm', '0E94', 'cmp al, 0x50'),
    ('seg_24BC_02.asm', '0E96', 'jb 0xe9a'),
    ('seg_24BC_02.asm', '0E98', 'mov al, 0x50'),
    ('seg_24BC_02.asm', '0E9A', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_02.asm', '0E9B', 'xchg cx, ax'),
    ('seg_24BC_02.asm', '0E9C', 'xor ch, ch'),
    ('seg_24BC_02.asm', '0E9E', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_02.asm', '0EA0', 'mov ds, bx'),
    ('seg_24BC_02.asm', '0EA2', 'cmp byte ptr [0xa3f1], 0'),
    ('seg_24BC_02.asm', '0EA7', 'jne 0xeac'),
    ('seg_24BC_02.asm', '0EA9', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EAC', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '0EAF', 'cmp ax, 0'),
    ('seg_24BC_02.asm', '0EB2', 'je 0xeb9'),
    ('seg_24BC_02.asm', '0EB4', 'cmp ax, 1'),
    ('seg_24BC_02.asm', '0EB7', 'jne 0xebc'),
    ('seg_24BC_02.asm', '0EB9', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EBC', 'cmp ax, 2'),
    ('seg_24BC_02.asm', '0EBF', 'jne 0xee2'),
    ('seg_24BC_02.asm', '0EC1', 'lea di, [bp - 0x152]'),
    ('seg_24BC_02.asm', '0EC5', 'push ss'),
    ('seg_24BC_02.asm', '0EC6', 'push di'),
    ('seg_24BC_02.asm', '0EC7', 'lea di, [bp - 0x52]'),
    ('seg_24BC_02.asm', '0ECA', 'push ss'),
    ('seg_24BC_02.asm', '0ECB', 'push di'),
    ('seg_24BC_02.asm', '0ECC', 'call far 26C9:0B53'),
    ('seg_24BC_02.asm', '0ED1', 'mov di, 0xd87'),
    ('seg_24BC_02.asm', '0ED4', 'push cs'),
    ('seg_24BC_02.asm', '0ED5', 'push di'),
    ('seg_24BC_02.asm', '0ED6', 'call far 26C9:0BD2'),
    ('seg_24BC_02.asm', '0EDB', 'push cs'),
    ('seg_24BC_02.asm', '0EDC', 'call 0x66f'),
    ('seg_24BC_02.asm', '0EDF', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EE2', 'cmp ax, 3'),
    ('seg_24BC_02.asm', '0EE5', 'jne 0xef3'),
    ('seg_24BC_02.asm', '0EE7', 'mov di, 0xd92'),
    ('seg_24BC_02.asm', '0EEA', 'push cs'),
    ('seg_24BC_02.asm', '0EEB', 'push di'),
    ('seg_24BC_02.asm', '0EEC', 'push cs'),
    ('seg_24BC_02.asm', '0EED', 'call 0x66f'),
    ('seg_24BC_02.asm', '0EF0', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0EF3', 'cmp ax, 5'),
    ('seg_24BC_02.asm', '0EF6', 'jne 0xf04'),
    ('seg_24BC_02.asm', '0EF8', 'mov di, 0xda1'),
    ('seg_24BC_02.asm', '0EFB', 'push cs'),
    ('seg_24BC_02.asm', '0EFC', 'push di'),
    ('seg_24BC_02.asm', '0EFD', 'push cs'),
    ('seg_24BC_02.asm', '0EFE', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F01', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F04', 'cmp ax, 8'),
    ('seg_24BC_02.asm', '0F07', 'jne 0xf15'),
    ('seg_24BC_02.asm', '0F09', 'mov di, 0xdb4'),
    ('seg_24BC_02.asm', '0F0C', 'push cs'),
    ('seg_24BC_02.asm', '0F0D', 'push di'),
    ('seg_24BC_02.asm', '0F0E', 'push cs'),
    ('seg_24BC_02.asm', '0F0F', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F12', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F15', 'cmp ax, 0x25'),
    ('seg_24BC_02.asm', '0F18', 'jne 0xf26'),
    ('seg_24BC_02.asm', '0F1A', 'mov di, 0xdc6'),
    ('seg_24BC_02.asm', '0F1D', 'push cs'),
    ('seg_24BC_02.asm', '0F1E', 'push di'),
    ('seg_24BC_02.asm', '0F1F', 'push cs'),
    ('seg_24BC_02.asm', '0F20', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F23', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F26', 'cmp ax, 0x64'),
    ('seg_24BC_02.asm', '0F29', 'jne 0xf37'),
    ('seg_24BC_02.asm', '0F2B', 'mov di, 0xdd2'),
    ('seg_24BC_02.asm', '0F2E', 'push cs'),
    ('seg_24BC_02.asm', '0F2F', 'push di'),
    ('seg_24BC_02.asm', '0F30', 'push cs'),
    ('seg_24BC_02.asm', '0F31', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F34', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F37', 'cmp ax, 0x65'),
    ('seg_24BC_02.asm', '0F3A', 'jne 0xf48'),
    ('seg_24BC_02.asm', '0F3C', 'mov di, 0xdfc'),
    ('seg_24BC_02.asm', '0F3F', 'push cs'),
    ('seg_24BC_02.asm', '0F40', 'push di'),
    ('seg_24BC_02.asm', '0F41', 'push cs'),
    ('seg_24BC_02.asm', '0F42', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F45', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F48', 'cmp ax, 0x96'),
    ('seg_24BC_02.asm', '0F4B', 'jne 0xf58'),
    ('seg_24BC_02.asm', '0F4D', 'mov di, 0xe09'),
    ('seg_24BC_02.asm', '0F50', 'push cs'),
    ('seg_24BC_02.asm', '0F51', 'push di'),
    ('seg_24BC_02.asm', '0F52', 'push cs'),
    ('seg_24BC_02.asm', '0F53', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F56', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F58', 'cmp ax, 0x98'),
    ('seg_24BC_02.asm', '0F5B', 'jne 0xf68'),
    ('seg_24BC_02.asm', '0F5D', 'mov di, 0xe21'),
    ('seg_24BC_02.asm', '0F60', 'push cs'),
    ('seg_24BC_02.asm', '0F61', 'push di'),
    ('seg_24BC_02.asm', '0F62', 'push cs'),
    ('seg_24BC_02.asm', '0F63', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F66', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F68', 'cmp ax, 0x99'),
    ('seg_24BC_02.asm', '0F6B', 'jne 0xf78'),
    ('seg_24BC_02.asm', '0F6D', 'mov di, 0xe32'),
    ('seg_24BC_02.asm', '0F70', 'push cs'),
    ('seg_24BC_02.asm', '0F71', 'push di'),
    ('seg_24BC_02.asm', '0F72', 'push cs'),
    ('seg_24BC_02.asm', '0F73', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F76', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F78', 'cmp ax, 0x9c'),
    ('seg_24BC_02.asm', '0F7B', 'jne 0xf88'),
    ('seg_24BC_02.asm', '0F7D', 'mov di, 0xe42'),
    ('seg_24BC_02.asm', '0F80', 'push cs'),
    ('seg_24BC_02.asm', '0F81', 'push di'),
    ('seg_24BC_02.asm', '0F82', 'push cs'),
    ('seg_24BC_02.asm', '0F83', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F86', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F88', 'cmp ax, 0xa0'),
    ('seg_24BC_02.asm', '0F8B', 'jne 0xf98'),
    ('seg_24BC_02.asm', '0F8D', 'mov di, 0xe52'),
    ('seg_24BC_02.asm', '0F90', 'push cs'),
    ('seg_24BC_02.asm', '0F91', 'push di'),
    ('seg_24BC_02.asm', '0F92', 'push cs'),
    ('seg_24BC_02.asm', '0F93', 'call 0x66f'),
    ('seg_24BC_02.asm', '0F96', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0F98', 'cmp ax, 0xa1'),
    ('seg_24BC_02.asm', '0F9B', 'jne 0xfa8'),
    ('seg_24BC_02.asm', '0F9D', 'mov di, 0xe65'),
    ('seg_24BC_02.asm', '0FA0', 'push cs'),
    ('seg_24BC_02.asm', '0FA1', 'push di'),
    ('seg_24BC_02.asm', '0FA2', 'push cs'),
    ('seg_24BC_02.asm', '0FA3', 'call 0x66f'),
    ('seg_24BC_02.asm', '0FA6', 'jmp 0xfd2'),
    ('seg_24BC_02.asm', '0FA8', 'lea di, [bp - 0x252]'),
    ('seg_24BC_02.asm', '0FAC', 'push ss'),
    ('seg_24BC_02.asm', '0FAD', 'push di'),
    ('seg_24BC_02.asm', '0FAE', 'mov di, 0xe77'),
    ('seg_24BC_02.asm', '0FB1', 'push cs'),
    ('seg_24BC_02.asm', '0FB2', 'push di'),
    ('seg_24BC_02.asm', '0FB3', 'call far 26C9:0B53'),
    ('seg_24BC_02.asm', '0FB8', 'lea di, [bp - 0x152]'),
    ('seg_24BC_02.asm', '0FBC', 'push ss'),
    ('seg_24BC_02.asm', '0FBD', 'push di'),
    ('seg_24BC_02.asm', '0FBE', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_02.asm', '0FC1', 'xor dx, dx'),
    ('seg_24BC_02.asm', '0FC3', 'push dx'),
    ('seg_24BC_02.asm', '0FC4', 'push ax'),
    ('seg_24BC_02.asm', '0FC5', 'push cs'),
    ('seg_24BC_02.asm', '0FC6', 'call 0x802'),
    ('seg_24BC_02.asm', '0FC9', 'call far 26C9:0BD2'),
    ('seg_24BC_02.asm', '0FCE', 'push cs'),
    ('seg_24BC_02.asm', '0FCF', 'call 0x66f'),
    ('seg_24BC_02.asm', '0FD2', 'leave'),
    ('seg_24BC_02.asm', '0FD3', 'retf 6'),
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
    ('seg_24BC_01.asm', '0568', 'push bp'),
    ('seg_24BC_01.asm', '0569', 'mov bp, sp'),
    ('seg_24BC_01.asm', '056B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '0570', 'je 0x596'),
    ('seg_24BC_01.asm', '0572', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '0577', 'jne 0x596'),
    ('seg_24BC_01.asm', '0579', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '057C', 'shl ax, 1'),
    ('seg_24BC_01.asm', '057E', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '0582', 'add di, ax'),
    ('seg_24BC_01.asm', '0584', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '0588', 'push es'),
    ('seg_24BC_01.asm', '0589', 'push di'),
    ('seg_24BC_01.asm', '058A', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '058D', 'push ds'),
    ('seg_24BC_01.asm', '058E', 'push di'),
    ('seg_24BC_01.asm', '058F', 'push 0xa0'),
    ('seg_24BC_01.asm', '0592', 'push cs'),
    ('seg_24BC_01.asm', '0593', 'call 0x1c2'),
    ('seg_24BC_01.asm', '0596', 'leave'),
    ('seg_24BC_01.asm', '0597', 'retf'),
    ('seg_24BC_01.asm', '0598', 'push bp'),
    ('seg_24BC_01.asm', '0599', 'mov bp, sp'),
    ('seg_24BC_01.asm', '059B', 'cmp byte ptr [0xa336], 0'),
    ('seg_24BC_01.asm', '05A0', 'je 0x5c6'),
    ('seg_24BC_01.asm', '05A2', 'cmp word ptr [0xf872], 0x19'),
    ('seg_24BC_01.asm', '05A7', 'jne 0x5c6'),
    ('seg_24BC_01.asm', '05A9', 'mov di, 0xf878'),
    ('seg_24BC_01.asm', '05AC', 'push ds'),
    ('seg_24BC_01.asm', '05AD', 'push di'),
    ('seg_24BC_01.asm', '05AE', 'mov ax, word ptr [0xde82]'),
    ('seg_24BC_01.asm', '05B1', 'shl ax, 1'),
    ('seg_24BC_01.asm', '05B3', 'les di, ptr [0xde1e]'),
    ('seg_24BC_01.asm', '05B7', 'add di, ax'),
    ('seg_24BC_01.asm', '05B9', 'add di, 0xfffe'),
    ('seg_24BC_01.asm', '05BD', 'push es'),
    ('seg_24BC_01.asm', '05BE', 'push di'),
    ('seg_24BC_01.asm', '05BF', 'push 0xa0'),
    ('seg_24BC_01.asm', '05C2', 'push cs'),
    ('seg_24BC_01.asm', '05C3', 'call 0x1c2'),
    ('seg_24BC_01.asm', '05C6', 'leave'),
    ('seg_24BC_01.asm', '05C7', 'retf'),
    ('seg_24BC_01.asm', '05C8', 'enter 0x152, 0'),
    ('seg_24BC_01.asm', '05CC', 'mov bx, ss'),
    ('seg_24BC_01.asm', '05CE', 'mov es, bx'),
    ('seg_24BC_01.asm', '05D0', 'mov bx, ds'),
    ('seg_24BC_01.asm', '05D2', 'cld'),
    ('seg_24BC_01.asm', '05D3', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '05D6', 'lds si, ptr [bp + 4]'),
    ('seg_24BC_01.asm', '05D9', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '05DA', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '05DC', 'jb 0x5e0'),
    ('seg_24BC_01.asm', '05DE', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '05E0', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '05E1', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '05E2', 'xor ch, ch'),
    ('seg_24BC_01.asm', '05E4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '05E6', 'mov ds, bx'),
    ('seg_24BC_01.asm', '05E8', 'cmp byte ptr [0xe0de], 0'),
    ('seg_24BC_01.asm', '05ED', 'je 0x612'),
    ('seg_24BC_01.asm', '05EF', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '05F3', 'push ss'),
    ('seg_24BC_01.asm', '05F4', 'push di'),
    ('seg_24BC_01.asm', '05F5', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '05F8', 'push ss'),
    ('seg_24BC_01.asm', '05F9', 'push di'),
    ('seg_24BC_01.asm', '05FA', 'mov al, byte ptr [0xe0dc]'),
    ('seg_24BC_01.asm', '05FD', 'push ax'),
    ('seg_24BC_01.asm', '05FE', 'push cs'),
    ('seg_24BC_01.asm', '05FF', 'call 0x98'),
    ('seg_24BC_01.asm', '0602', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0605', 'xor ah, ah'),
    ('seg_24BC_01.asm', '0607', 'push ax'),
    ('seg_24BC_01.asm', '0608', 'push word ptr [0xde82]'),
    ('seg_24BC_01.asm', '060C', 'push cs'),
    ('seg_24BC_01.asm', '060D', 'call 0x2b2'),
    ('seg_24BC_01.asm', '0610', 'jmp 0x633'),
    ('seg_24BC_01.asm', '0612', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0616', 'push ss'),
    ('seg_24BC_01.asm', '0617', 'push di'),
    ('seg_24BC_01.asm', '0618', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '061B', 'push ss'),
    ('seg_24BC_01.asm', '061C', 'push di'),
    ('seg_24BC_01.asm', '061D', 'mov al, byte ptr [0xe0dc]'),
    ('seg_24BC_01.asm', '0620', 'push ax'),
    ('seg_24BC_01.asm', '0621', 'push cs'),
    ('seg_24BC_01.asm', '0622', 'call 0xe4'),
    ('seg_24BC_01.asm', '0625', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0628', 'xor ah, ah'),
    ('seg_24BC_01.asm', '062A', 'push ax'),
    ('seg_24BC_01.asm', '062B', 'push word ptr [0xde82]'),
    ('seg_24BC_01.asm', '062F', 'push cs'),
    ('seg_24BC_01.asm', '0630', 'call 0x2b2'),
    ('seg_24BC_01.asm', '0633', 'leave'),
    ('seg_24BC_01.asm', '0634', 'ret 6'),
    ('seg_24BC_01.asm', '0637', 'enter 0x52, 0'),
    ('seg_24BC_01.asm', '063B', 'mov bx, ss'),
    ('seg_24BC_01.asm', '063D', 'mov es, bx'),
    ('seg_24BC_01.asm', '063F', 'mov bx, ds'),
    ('seg_24BC_01.asm', '0641', 'cld'),
    ('seg_24BC_01.asm', '0642', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '0645', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0648', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0649', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '064B', 'jb 0x64f'),
    ('seg_24BC_01.asm', '064D', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '064F', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0650', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '0651', 'xor ch, ch'),
    ('seg_24BC_01.asm', '0653', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '0655', 'mov ds, bx'),
    ('seg_24BC_01.asm', '0657', 'mov al, byte ptr [0xa334]'),
    ('seg_24BC_01.asm', '065A', 'push ax'),
    ('seg_24BC_01.asm', '065B', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '065E', 'push ss'),
    ('seg_24BC_01.asm', '065F', 'push di'),
    ('seg_24BC_01.asm', '0660', 'call 0x5c8'),
    ('seg_24BC_01.asm', '0663', 'leave'),
    ('seg_24BC_01.asm', '0664', 'retf 4'),
    ('seg_24BC_01.asm', '066F', 'enter 0x152, 0'),
    ('seg_24BC_01.asm', '0673', 'mov bx, ss'),
    ('seg_24BC_01.asm', '0675', 'mov es, bx'),
    ('seg_24BC_01.asm', '0677', 'mov bx, ds'),
    ('seg_24BC_01.asm', '0679', 'cld'),
    ('seg_24BC_01.asm', '067A', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '067D', 'lds si, ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0680', 'lodsb al, byte ptr [si]'),
    ('seg_24BC_01.asm', '0681', 'cmp al, 0x50'),
    ('seg_24BC_01.asm', '0683', 'jb 0x687'),
    ('seg_24BC_01.asm', '0685', 'mov al, 0x50'),
    ('seg_24BC_01.asm', '0687', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '0688', 'xchg cx, ax'),
    ('seg_24BC_01.asm', '0689', 'xor ch, ch'),
    ('seg_24BC_01.asm', '068B', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_24BC_01.asm', '068D', 'mov ds, bx'),
    ('seg_24BC_01.asm', '068F', 'push cs'),
    ('seg_24BC_01.asm', '0690', 'call 0x568'),
    ('seg_24BC_01.asm', '0693', 'push 0x4f'),
    ('seg_24BC_01.asm', '0695', 'lea di, [bp - 0x152]'),
    ('seg_24BC_01.asm', '0699', 'push ss'),
    ('seg_24BC_01.asm', '069A', 'push di'),
    ('seg_24BC_01.asm', '069B', 'mov di, 0x667'),
    ('seg_24BC_01.asm', '069E', 'push cs'),
    ('seg_24BC_01.asm', '069F', 'push di'),
    ('seg_24BC_01.asm', '06A0', 'call far 26C9:0B53'),
    ('seg_24BC_01.asm', '06A5', 'lea di, [bp - 0x52]'),
    ('seg_24BC_01.asm', '06A8', 'push ss'),
    ('seg_24BC_01.asm', '06A9', 'push di'),
    ('seg_24BC_01.asm', '06AA', 'call far 26C9:0BD2'),
    ('seg_24BC_01.asm', '06AF', 'call 0x5c8'),
    ('seg_24BC_01.asm', '06B2', 'push cs'),
    ('seg_24BC_01.asm', '06B3', 'call 0xc17'),
    ('seg_24BC_01.asm', '06B6', 'push cs'),
    ('seg_24BC_01.asm', '06B7', 'call 0x598'),
    ('seg_24BC_01.asm', '06BA', 'leave'),
    ('seg_24BC_01.asm', '06BB', 'retf 4'),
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
    ('seg_0006_03.asm', '1B34', 'cmp byte ptr [0xde88], 1'),
    ('seg_0006_03.asm', '1B39', 'je 0x1b3e'),
    ('seg_0006_03.asm', '1B3B', 'jmp 0x1ab2'),
    ('seg_0006_03.asm', '1B3E', 'leave'),
    ('seg_0006_03.asm', '1B3F', 'ret'),
]
DATA_LINES = [  # (file, address, the listing's data line)
    ('seg_24BC_02.asm', '0D87', "pstr ' not found'"),
    ('seg_24BC_02.asm', '0D92', "pstr 'Path not found'"),
    ('seg_24BC_02.asm', '0DA1', "pstr 'File access denied'"),
    ('seg_24BC_02.asm', '0DB4', "pstr 'Not enough memory'"),
    ('seg_24BC_02.asm', '0DC6', "pstr 'Write error'"),
    ('seg_24BC_02.asm', '0DD2', "pstr 'Disk read error - read beyond end of file'"),
    ('seg_24BC_02.asm', '0DFC', "pstr 'Disk is full'"),
    ('seg_24BC_02.asm', '0E09', "pstr 'Disk is write-protected'"),
    ('seg_24BC_02.asm', '0E21', "pstr 'Device not ready'"),
    ('seg_24BC_02.asm', '0E32', "pstr 'Unknown command'"),
    ('seg_24BC_02.asm', '0E42', "pstr 'Disk seek error'"),
    ('seg_24BC_02.asm', '0E52', "pstr 'Device write fault'"),
    ('seg_24BC_02.asm', '0E65', "pstr 'Device read fault'"),
    ('seg_24BC_02.asm', '0E77', "pstr 'Dos error '"),
    ('seg_24BC_02.asm', '1077', "pstr 'seeking '"),
    ('seg_24BC_02.asm', '1080', "pstr 'Drive not ready : Retry disk access'"),
    ('seg_24BC_01.asm', '0667', "pstr 'ERROR: '"),
    ('seg_24BC_01.asm', '06F2', "pstr ' : '"),
    ('seg_24BC_01.asm', '06F6', "pstr 'hit any key'"),
]
DATA_BYTES = {0xA3F1: 1, 0xA334: 3, 0xA336: 1}      # the initial values (the unpacked data segment): the error flag, the attribute of the rows, the row save flag


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = LISTING(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    for name, addr, text in DATA_LINES:
        lines = [' '.join(ln.split()) for ln in (T244.T216.T189.CODE / name).read_text().splitlines() if ln.startswith(addr + ' ')]
        if lines != [addr + ' ' + text]:
            errs.append(f'{name} {addr}: {text}')
    errs += [f'DS:{a:X}' for a, v in DATA_BYTES.items() if DS[a] != v]
    return errs


# ---------------------------------------------------------------- the model
OPEN_READ_WRITE = 0x3D02                        # 1366 (push 0x3d02): DOS function 3Dh, access mode 2
DRIVE_NOT_READY = 0x98                          # 113A, 114F: the one error the open does not report with the bar but with a question and a retry
ESCAPE = 1                                      # the key code of Escape (F236): 07D0 ... 07D2, 1B34
ESCAPE_KEY = 'Escape'                           # the driver's name of that key
FILE_ABSENT = 2                                 # the DOS error code of a missing file
ERROR_PREFIX, NOT_FOUND = 'ERROR: ', ' not found'          # cs:0667, cs:0D87
NO_FILE = T244.NO_FILE                          # F241 item 5.2
SCREEN_COLS = T244.SCREEN_COLS
BAR_LIMIT = 0x50                                # the strings are cut to 0x50 characters everywhere on the way (0FE8 ... 0FEC, 0E94 ... 0E98, 0680 ... 0685)
CODE_MESSAGES = {                               # 0EBC ... 0F98: the DOS error code -> the text after `ERROR: `
    3: 'Path not found', 5: 'File access denied', 8: 'Not enough memory', 0x25: 'Write error', 0x64: 'Disk read error - read beyond end of file',
    0x65: 'Disk is full', 0x96: 'Disk is write-protected', 0x98: 'Device not ready', 0x99: 'Unknown command', 0x9C: 'Disk seek error',
    0xA0: 'Device write fault', 0xA1: 'Device read fault'}
OTHER_CODE = 'Dos error '                        # cs:0E77, followed by the number (0FA8 ... 0FCF; the number's text is made by 0802, not read)


def error_text(name, code, flag=True):
    """24BC:0E82(name, code), when the flag DS:A3F1 is not 0: nothing for the codes 0 and 1; `<name> not found` for 2; the table's text for the codes it lists; `Dos error <n>` for the others. None when nothing is shown."""
    if not flag or code in (0, 1):
        return None
    if code == FILE_ABSENT:
        return name[:BAR_LIMIT] + NOT_FOUND
    return CODE_MESSAGES.get(code, OTHER_CODE + str(code))


def bar_row(text):
    """24BC:066F: `ERROR: ` and the text on the 25th row, centred in the 80 cells (the smaller share on the left, F218), in the attribute 0x4F (white on red); it waits for a key and puts the row back."""
    core = (ERROR_PREFIX + text)[:BAR_LIMIT]
    return ' ' * ((SCREEN_COLS - len(core)) // 2) + core


def open_events(name, code, flag=True):
    """232A:1250 -> 24BC:1341 -> 24BC:10A4(name, 0x3D02): (the events on the screen, whether the file opened). With the flag set the row `seeking <name>` is drawn first (10C4 ... 10E5); the DOS call; a failure other than 0x98 is reported
    by the bar (113A ... 114C) and waits for a key; the value is 1 when the error word is 0 (136C ... 1375)."""
    events = [('seeking', name)] if flag else []
    shown = error_text(name, code, flag) if code != DRIVE_NOT_READY else None
    if shown:
        events += [('bar', bar_row(shown)), 'key']
    return events, code == 0


def failed_view(name, notice_key):
    """0006:14E2 on a seasonal file that does not exist: the open fails (the bar and its key), 232A:0098 prints the notice (its key), the viewer returns at once (1522 -> 16B3); the key codes of the waits go to DS:DE88 (0C17: 0C45 ... 0C48),
    which the viewer does not clear on this path, so the list's loop (1B34) ends when the notice's key is Escape and goes on otherwise. Returns (the events, whether the list goes on)."""
    events, _ = open_events(name, FILE_ABSENT)
    return events + [('notice', T244.notice_row(NO_FILE)), 'key'], notice_key != ESCAPE_KEY


# ---------------------------------------------------------------- the run
SHOTS = ['01-history-list.png', '02-error-bar.png', '03-notice.png', '04-list-again.png', '05-error-bar-2.png', '06-notice-2.png', '07-after-escape.png']
STEPS = [('list', 'Return'), ('error', 'Return'), ('notice', 'Escape'), ('list-again', 'space'), ('error-2', 'Return'), ('notice-2', 'space'), ('menu', 'Escape')]
PNGS = {SHOTS[1]: ((170, 0, 0), (239, 239, 239)), SHOTS[2]: ((0, 40, 0), (0, 170, 170))}     # the committed screenshots and the two colours of their 25th row, background then text:
# the bar is the attribute 0x4F (background 4 red, foreground 15 white: 05C8 with the attribute 0x4f pushed at 0693), the notice the row attribute [DS:A334] = 3 (cyan on the screen's background)
GAME_FILE = T246.GAME_FILE
FILE_WANTED = 'SAVE1.95'
TITLE = T244.TITLE
LIST_FOOTER = '↑-next year'                     # the list's last row (F241 item 3)


def run_errors(run):
    """What the run of runs/T247/run.py must show. `run` is the record."""
    errs, steps, rows = [], run['steps'], run['rows']        # rows: tag -> {'first': the 1st row, 'last': the 25th row (right-trimmed), 'menu': whether the main menu is drawn}
    if sorted(rows) != sorted(t for t, _ in STEPS) or run['keys'] != [k for _, k in STEPS]:
        return ['the steps are not the route']
    first = steps[0]['files'].get(GAME_FILE)
    if not first or (first['sha256'], first['bytes'], first['week'], first['season']) != (T246.CRAFTED_SHA, T246.SIZE, 0x39, 1):
        errs.append('the first step is not the crafted save')
    if run['names'] != {'D731': GAME_FILE, 'D73E': 'C:\\' + GAME_FILE, 'D6EC': 'C:\\'} or run['names_after'] != run['names']:
        errs.append('the names are not the game\'s before and after')
    events, goes_on = failed_view(FILE_WANTED, dict(STEPS)['notice-2'])
    bar, notice = events[1][1].rstrip(), events[3][1].rstrip()
    for tag in ('error', 'error-2'):
        if rows[tag]['last'] != bar or not rows[tag]['first'].strip().startswith(TITLE):
            errs.append(f'{tag}: not the red bar over the list')
    for tag in ('notice', 'notice-2'):
        if rows[tag]['last'] != notice or not rows[tag]['first'].strip().startswith(TITLE):
            errs.append(f'{tag}: not the notice over the list')
    if sorted(run['shots']) != sorted(SHOTS):
        return errs + ['the screenshots are not the run\'s']
    shots = run['shots']
    lists = [rows[t]['first'].strip().startswith(TITLE) and rows[t]['last'].lstrip().startswith(LIST_FOOTER) for t in ('list', 'list-again')]
    if lists != [True, True] or shots[SHOTS[0]] != shots[SHOTS[3]]:
        errs.append('the list does not come back after a key that is not Escape')
    if shots[SHOTS[1]] != shots[SHOTS[4]] or shots[SHOTS[2]] != shots[SHOTS[5]] or len({shots[SHOTS[0]], shots[SHOTS[1]], shots[SHOTS[2]]}) != 3:
        errs.append('a second try does not show the same bar and notice')
    if not rows['menu']['menu'] or rows['menu']['first'].strip().startswith(TITLE) or any(rows[t]['menu'] for t in rows if t != 'menu'):
        errs.append('Escape at the notice does not end the list')
    if (goes_on, failed_view(FILE_WANTED, 'Escape')[1]) != (True, False):
        errs.append('the model')
    # the files: the game's file alone (no seasonal file: the answer was n), written once, by the new season, before the list and never after
    if any(sorted(st['files']) != [GAME_FILE] for st in steps):
        errs.append('another file appeared in the game directory')
    if T246.rewrites(steps, GAME_FILE) != ['step010-Escape']:
        errs.append('the game file is not written once, by the new season, before the list')
    return errs


def row_colours(png):
    """The two most common colours (RGB) of the 25th text row of a screenshot: the background, then the text."""
    rows = T246.pixels(png)
    return main_colours(collections.Counter(tuple(rows[y][3 * x:3 * x + 3]) for y in range(24 * T246.CELL[0], T246.HEIGHT) for x in range(T246.WIDTH)))


def main_colours(count):
    """The two most common keys of a Counter, the more common first."""
    return tuple(c for c, _ in count.most_common(2))


def record_errors(record, directory=HERE / 'run-r0001'):
    errs = run_errors(record)
    for name, colours in PNGS.items():
        data = (directory / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != record['shots'][name]:
            errs.append(f'{name}: digest')
        elif row_colours(data) != colours:
            errs.append(f'{name}: the 25th row is not in the colours of the attribute')
    return errs


def make_record(run_dir):
    d = Path(run_dir)
    raw = json.loads((d / 'files.json').read_text())
    rows = {}
    for tag, lines in raw['screens'].items():
        lines = [ln.rstrip() for ln in lines]
        rows[tag] = {'first': lines[0], 'last': lines[24], 'menu': any('PLAY NEXT GAME' in ln for ln in lines)}
    steps = [{'tag': t, 'files': {n: {k: v[k] for k in ('sha256', 'bytes', 'ctime_ns')} | {'week': v['week_byte'], 'season': v['season_byte']} for n, v in f.items()}} for t, f in raw['files'].items()]
    return {'task': 'T247', 'crafted_save_sha256': raw['crafted_save_sha256'], 'keys': [k for _, k in STEPS],
            'emulator': 'DOSBox-X 2024.03.01 under Xvfb, runtime/driver/driver.py; produced by runs/T247/run.py', 'names': raw['before'], 'names_after': raw['after'], 'rows': rows,
            'shots': {s: hashlib.sha256((d / s).read_bytes()).hexdigest() for s in SHOTS}, 'steps': steps}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', metavar='DIR')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T247 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T247 listing ok: {len(CITED)} cited instructions, {len(DATA_LINES)} data lines, {len(DATA_BYTES)} data bytes')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps(make_record(a.record), indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if RECORD.exists():
        errs = record_errors(json.loads(RECORD.read_text()))
        if errs:
            raise SystemExit('T247 FAILED:\n  ' + '\n  '.join(errs))
        print('T247 run ok: the open of the missing seasonal file shows the red bar, then the notice; the list goes on unless the notice\'s key is Escape')
    return 0


if __name__ == '__main__':
    sys.exit(main())
