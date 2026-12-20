#!/usr/bin/env python3
"""T362: the menu `0AB9:B6BD(club, mode)` (the screen where a side's player is picked, with its key loop): the listing it is run from, the rule against the record.

    python3 runs/T362/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees, the keys and the selections they leave), the record
    python3 runs/T362/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't362_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'B6BD'): ('seg_0AB9_18.asm', 'c972ac7481706435b2f46f60cccae094bc2b42fa04df4d4e341ae31866504b88', 442),
}
CITED = [   # (file, address, the listing's text): every instruction of `B6BD` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_18.asm', 'B6BD', 'enter 0xe, 0'),
    ('seg_0AB9_18.asm', 'B6C1', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B6C4', 'cwde'),
    ('seg_0AB9_18.asm', 'B6C5', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'B6C7', 'shl di, 1'),
    ('seg_0AB9_18.asm', 'B6C9', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_18.asm', 'B6CE', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_18.asm', 'B6D2', 'add di, ax'),
    ('seg_0AB9_18.asm', 'B6D4', 'add di, 0xffc2'),
    ('seg_0AB9_18.asm', 'B6D8', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_18.asm', 'B6DB', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_18.asm', 'B6DE', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_18.asm', 'B6E2', 'cmp byte ptr es:[di + 0xf6], 0'),
    ('seg_0AB9_18.asm', 'B6E8', 'je 0xb73d'),
    ('seg_0AB9_18.asm', 'B6EA', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'B6EE', 'jne 0xb706'),
    ('seg_0AB9_18.asm', 'B6F0', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B6F3', 'push ax'),
    ('seg_0AB9_18.asm', 'B6F4', 'call 0x113b8'),
    ('seg_0AB9_18.asm', 'B6F7', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'B6F9', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B6FC', 'cwde'),
    ('seg_0AB9_18.asm', 'B6FD', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'B700', 'mov word ptr [di - 0x30a2], dx'),
    ('seg_0AB9_18.asm', 'B704', 'jmp 0xb721'),
    ('seg_0AB9_18.asm', 'B706', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B709', 'push ax'),
    ('seg_0AB9_18.asm', 'B70A', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B70D', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B70F', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'B711', 'mov al, byte ptr [di + 0x9f6]'),
    ('seg_0AB9_18.asm', 'B715', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B717', 'push ax'),
    ('seg_0AB9_18.asm', 'B718', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B71B', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B71D', 'push ax'),
    ('seg_0AB9_18.asm', 'B71E', 'call 0x11455'),
    ('seg_0AB9_18.asm', 'B721', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B724', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B726', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B728', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'B72A', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B72D', 'cwde'),
    ('seg_0AB9_18.asm', 'B72E', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'B731', 'add di, dx'),
    ('seg_0AB9_18.asm', 'B733', 'mov ax, word ptr [di - 0x30a4]'),
    ('seg_0AB9_18.asm', 'B737', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_18.asm', 'B73A', 'jmp 0xbad4'),
    ('seg_0AB9_18.asm', 'B73D', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_18.asm', 'B741', 'push es'),
    ('seg_0AB9_18.asm', 'B742', 'push di'),
    ('seg_0AB9_18.asm', 'B743', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_18.asm', 'B747', 'push es'),
    ('seg_0AB9_18.asm', 'B748', 'push di'),
    ('seg_0AB9_18.asm', 'B749', 'push 0xfa0'),
    ('seg_0AB9_18.asm', 'B74C', 'call far 26C9:0A12'),
    ('seg_0AB9_18.asm', 'B751', 'mov al, byte ptr [0x9a2a]'),
    ('seg_0AB9_18.asm', 'B754', 'mov byte ptr [bp - 9], al'),
    ('seg_0AB9_18.asm', 'B757', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'B75B', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'B75D', 'je 0xb760'),
    ('seg_0AB9_18.asm', 'B75F', 'inc ax'),
    ('seg_0AB9_18.asm', 'B760', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_18.asm', 'B763', 'mov byte ptr [bp - 4], 0'),
    ('seg_0AB9_18.asm', 'B767', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'B76B', 'jne 0xb7ae'),
    ('seg_0AB9_18.asm', 'B76D', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B770', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B772', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B774', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'B776', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B779', 'cwde'),
    ('seg_0AB9_18.asm', 'B77A', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'B77D', 'add di, dx'),
    ('seg_0AB9_18.asm', 'B77F', 'push word ptr [di - 0x30a4]'),
    ('seg_0AB9_18.asm', 'B783', 'call far 1B55:4F89'),
    ('seg_0AB9_18.asm', 'B788', 'or al, al'),
    ('seg_0AB9_18.asm', 'B78A', 'jne 0xb79a'),
    ('seg_0AB9_18.asm', 'B78C', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B78F', 'push ax'),
    ('seg_0AB9_18.asm', 'B790', 'push 1'),
    ('seg_0AB9_18.asm', 'B792', 'call 0x577f'),
    ('seg_0AB9_18.asm', 'B795', 'cmp ax, 0xb'),
    ('seg_0AB9_18.asm', 'B798', 'jbe 0xb7ae'),
    ('seg_0AB9_18.asm', 'B79A', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B79D', 'push ax'),
    ('seg_0AB9_18.asm', 'B79E', 'call 0x113b8'),
    ('seg_0AB9_18.asm', 'B7A1', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'B7A3', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B7A6', 'cwde'),
    ('seg_0AB9_18.asm', 'B7A7', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'B7AA', 'mov word ptr [di - 0x30a2], dx'),
    ('seg_0AB9_18.asm', 'B7AE', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B7B1', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B7B3', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B7B5', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'B7B7', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B7BA', 'cwde'),
    ('seg_0AB9_18.asm', 'B7BB', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'B7BE', 'add di, dx'),
    ('seg_0AB9_18.asm', 'B7C0', 'push word ptr [di - 0x30a4]'),
    ('seg_0AB9_18.asm', 'B7C4', 'call far 1B55:4F89'),
    ('seg_0AB9_18.asm', 'B7C9', 'or al, al'),
    ('seg_0AB9_18.asm', 'B7CB', 'jne 0xb7df'),
    ('seg_0AB9_18.asm', 'B7CD', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B7D0', 'push ax'),
    ('seg_0AB9_18.asm', 'B7D1', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B7D4', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B7D6', 'push ax'),
    ('seg_0AB9_18.asm', 'B7D7', 'call 0x577f'),
    ('seg_0AB9_18.asm', 'B7DA', 'cmp ax, 0xb'),
    ('seg_0AB9_18.asm', 'B7DD', 'jbe 0xb7fa'),
    ('seg_0AB9_18.asm', 'B7DF', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B7E2', 'push ax'),
    ('seg_0AB9_18.asm', 'B7E3', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B7E6', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B7E8', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'B7EA', 'mov al, byte ptr [di + 0x9f6]'),
    ('seg_0AB9_18.asm', 'B7EE', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B7F0', 'push ax'),
    ('seg_0AB9_18.asm', 'B7F1', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B7F4', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B7F6', 'push ax'),
    ('seg_0AB9_18.asm', 'B7F7', 'call 0x11455'),
    ('seg_0AB9_18.asm', 'B7FA', 'mov word ptr [bp - 8], 1'),
    ('seg_0AB9_18.asm', 'B7FF', 'jmp 0xb804'),
    ('seg_0AB9_18.asm', 'B801', 'inc word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B804', 'mov ax, word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B807', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B809', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'B80C', 'add di, ax'),
    ('seg_0AB9_18.asm', 'B80E', 'mov cx, word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'B812', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B815', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B817', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B819', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'B81B', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B81E', 'cwde'),
    ('seg_0AB9_18.asm', 'B81F', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'B822', 'add di, dx'),
    ('seg_0AB9_18.asm', 'B824', 'mov ax, word ptr [di - 0x30a4]'),
    ('seg_0AB9_18.asm', 'B828', 'cmp ax, cx'),
    ('seg_0AB9_18.asm', 'B82A', 'jne 0xb849'),
    ('seg_0AB9_18.asm', 'B82C', 'mov ax, word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B82F', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B831', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'B834', 'add di, ax'),
    ('seg_0AB9_18.asm', 'B836', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'B83A', 'call far 1B55:4F89'),
    ('seg_0AB9_18.asm', 'B83F', 'or al, al'),
    ('seg_0AB9_18.asm', 'B841', 'jne 0xb849'),
    ('seg_0AB9_18.asm', 'B843', 'mov al, byte ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B846', 'mov byte ptr [bp - 4], al'),
    ('seg_0AB9_18.asm', 'B849', 'cmp word ptr [bp - 8], 0xb'),
    ('seg_0AB9_18.asm', 'B84D', 'jne 0xb801'),
    ('seg_0AB9_18.asm', 'B84F', 'cmp byte ptr [bp - 4], 0'),
    ('seg_0AB9_18.asm', 'B853', 'je 0xb86a'),
    ('seg_0AB9_18.asm', 'B855', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_18.asm', 'B858', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B85A', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B85C', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'B85F', 'add di, ax'),
    ('seg_0AB9_18.asm', 'B861', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'B865', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_18.asm', 'B868', 'jmp 0xb873'),
    ('seg_0AB9_18.asm', 'B86A', 'xor ax, ax'),
    ('seg_0AB9_18.asm', 'B86C', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_18.asm', 'B86F', 'mov byte ptr [bp - 4], 1'),
    ('seg_0AB9_18.asm', 'B873', 'mov byte ptr [0xde88], 0'),
    ('seg_0AB9_18.asm', 'B878', 'mov di, 0x22be'),
    ('seg_0AB9_18.asm', 'B87B', 'push ds'),
    ('seg_0AB9_18.asm', 'B87C', 'push di'),
    ('seg_0AB9_18.asm', 'B87D', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B880', 'push ds'),
    ('seg_0AB9_18.asm', 'B881', 'push di'),
    ('seg_0AB9_18.asm', 'B882', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'B887', 'mov di, 0x6370'),
    ('seg_0AB9_18.asm', 'B88A', 'push ds'),
    ('seg_0AB9_18.asm', 'B88B', 'push di'),
    ('seg_0AB9_18.asm', 'B88C', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B88F', 'push ds'),
    ('seg_0AB9_18.asm', 'B890', 'push di'),
    ('seg_0AB9_18.asm', 'B891', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'B896', 'mov di, 0x25b2'),
    ('seg_0AB9_18.asm', 'B899', 'push ds'),
    ('seg_0AB9_18.asm', 'B89A', 'push di'),
    ('seg_0AB9_18.asm', 'B89B', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B89E', 'push ds'),
    ('seg_0AB9_18.asm', 'B89F', 'push di'),
    ('seg_0AB9_18.asm', 'B8A0', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'B8A5', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'B8A9', 'je 0xb8ba'),
    ('seg_0AB9_18.asm', 'B8AB', 'mov di, 0x23a4'),
    ('seg_0AB9_18.asm', 'B8AE', 'push ds'),
    ('seg_0AB9_18.asm', 'B8AF', 'push di'),
    ('seg_0AB9_18.asm', 'B8B0', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B8B3', 'push ds'),
    ('seg_0AB9_18.asm', 'B8B4', 'push di'),
    ('seg_0AB9_18.asm', 'B8B5', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'B8BA', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'B8BD', 'cwde'),
    ('seg_0AB9_18.asm', 'B8BE', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'B8C0', 'shl di, 1'),
    ('seg_0AB9_18.asm', 'B8C2', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_18.asm', 'B8C6', 'push 0x17'),
    ('seg_0AB9_18.asm', 'B8C8', 'push 0x3c'),
    ('seg_0AB9_18.asm', 'B8CA', 'call far 1B55:0EE3'),
    ('seg_0AB9_18.asm', 'B8CF', 'mov word ptr [bp - 8], 1'),
    ('seg_0AB9_18.asm', 'B8D4', 'jmp 0xb8d9'),
    ('seg_0AB9_18.asm', 'B8D6', 'inc word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B8D9', 'mov ax, word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B8DC', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B8DE', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'B8E1', 'add di, ax'),
    ('seg_0AB9_18.asm', 'B8E3', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'B8E7', 'mov ax, word ptr [bp - 8]'),
    ('seg_0AB9_18.asm', 'B8EA', 'inc ax'),
    ('seg_0AB9_18.asm', 'B8EB', 'push ax'),
    ('seg_0AB9_18.asm', 'B8EC', 'push 0x3c'),
    ('seg_0AB9_18.asm', 'B8EE', 'call far 1B55:1FF1'),
    ('seg_0AB9_18.asm', 'B8F3', 'cmp word ptr [bp - 8], 0xb'),
    ('seg_0AB9_18.asm', 'B8F7', 'jne 0xb8d6'),
    ('seg_0AB9_18.asm', 'B8F9', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_18.asm', 'B8FC', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B8FE', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'B900', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'B903', 'add di, ax'),
    ('seg_0AB9_18.asm', 'B905', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'B909', 'push cs'),
    ('seg_0AB9_18.asm', 'B90A', 'call 0x95b3'),
    ('seg_0AB9_18.asm', 'B90D', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_18.asm', 'B910', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B912', 'inc ax'),
    ('seg_0AB9_18.asm', 'B913', 'push ax'),
    ('seg_0AB9_18.asm', 'B914', 'push 0x3b'),
    ('seg_0AB9_18.asm', 'B916', 'push 0xe'),
    ('seg_0AB9_18.asm', 'B918', 'call far 232A:0203'),
    ('seg_0AB9_18.asm', 'B91D', 'push 3'),
    ('seg_0AB9_18.asm', 'B91F', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B922', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B924', 'imul di, ax, 0xb'),
    ('seg_0AB9_18.asm', 'B927', 'add di, 0xc6b'),
    ('seg_0AB9_18.asm', 'B92B', 'push ds'),
    ('seg_0AB9_18.asm', 'B92C', 'push di'),
    ('seg_0AB9_18.asm', 'B92D', 'push 0x19'),
    ('seg_0AB9_18.asm', 'B92F', 'push 0xb'),
    ('seg_0AB9_18.asm', 'B931', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B934', 'push ds'),
    ('seg_0AB9_18.asm', 'B935', 'push di'),
    ('seg_0AB9_18.asm', 'B936', 'call far 232A:041B'),
    ('seg_0AB9_18.asm', 'B93B', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'B93F', 'jne 0xb954'),
    ('seg_0AB9_18.asm', 'B941', 'mov di, 0xb6b5'),
    ('seg_0AB9_18.asm', 'B944', 'push cs'),
    ('seg_0AB9_18.asm', 'B945', 'push di'),
    ('seg_0AB9_18.asm', 'B946', 'push 0x19'),
    ('seg_0AB9_18.asm', 'B948', 'push 0x13'),
    ('seg_0AB9_18.asm', 'B94A', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B94D', 'push ds'),
    ('seg_0AB9_18.asm', 'B94E', 'push di'),
    ('seg_0AB9_18.asm', 'B94F', 'call far 232A:039D'),
    ('seg_0AB9_18.asm', 'B954', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'B957', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'B959', 'imul di, ax, 0xb'),
    ('seg_0AB9_18.asm', 'B95C', 'add di, 0xc6b'),
    ('seg_0AB9_18.asm', 'B960', 'push ds'),
    ('seg_0AB9_18.asm', 'B961', 'push di'),
    ('seg_0AB9_18.asm', 'B962', 'push 0x14'),
    ('seg_0AB9_18.asm', 'B964', 'push 0x3e'),
    ('seg_0AB9_18.asm', 'B966', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'B969', 'push ds'),
    ('seg_0AB9_18.asm', 'B96A', 'push di'),
    ('seg_0AB9_18.asm', 'B96B', 'call far 232A:039D'),
    ('seg_0AB9_18.asm', 'B970', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_18.asm', 'B974', 'push es'),
    ('seg_0AB9_18.asm', 'B975', 'push di'),
    ('seg_0AB9_18.asm', 'B976', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_18.asm', 'B97A', 'push es'),
    ('seg_0AB9_18.asm', 'B97B', 'push di'),
    ('seg_0AB9_18.asm', 'B97C', 'push 0xfa0'),
    ('seg_0AB9_18.asm', 'B97F', 'call far 26C9:0A12'),
    ('seg_0AB9_18.asm', 'B984', 'push 0xa'),
    ('seg_0AB9_18.asm', 'B986', 'call far 24BC:19A6'),
    ('seg_0AB9_18.asm', 'B98B', 'call far 24BC:0C58'),
    ('seg_0AB9_18.asm', 'B990', 'or al, al'),
    ('seg_0AB9_18.asm', 'B992', 'jne 0xb99a'),
    ('seg_0AB9_18.asm', 'B994', 'mov byte ptr [bp - 3], 1'),
    ('seg_0AB9_18.asm', 'B998', 'jmp 0xb9b6'),
    ('seg_0AB9_18.asm', 'B99A', 'call far 232A:099B'),
    ('seg_0AB9_18.asm', 'B99F', 'cmp byte ptr [0xde88], 1'),
    ('seg_0AB9_18.asm', 'B9A4', 'je 0xb9b1'),
    ('seg_0AB9_18.asm', 'B9A6', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_18.asm', 'B9AB', 'je 0xb9b1'),
    ('seg_0AB9_18.asm', 'B9AD', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'B9AF', 'jmp 0xb9b3'),
    ('seg_0AB9_18.asm', 'B9B1', 'mov al, 1'),
    ('seg_0AB9_18.asm', 'B9B3', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_18.asm', 'B9B6', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_18.asm', 'B9BB', 'jne 0xb9cd'),
    ('seg_0AB9_18.asm', 'B9BD', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_18.asm', 'B9C2', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'B9C4', 'jne 0xb9c7'),
    ('seg_0AB9_18.asm', 'B9C6', 'inc ax'),
    ('seg_0AB9_18.asm', 'B9C7', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_18.asm', 'B9CA', 'jmp 0xba9f'),
    ('seg_0AB9_18.asm', 'B9CD', 'cmp byte ptr [0xde88], 0x20'),
    ('seg_0AB9_18.asm', 'B9D2', 'jne 0xba05'),
    ('seg_0AB9_18.asm', 'B9D4', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'B9D8', 'je 0xba05'),
    ('seg_0AB9_18.asm', 'B9DA', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_18.asm', 'B9DE', 'push es'),
    ('seg_0AB9_18.asm', 'B9DF', 'push di'),
    ('seg_0AB9_18.asm', 'B9E0', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_18.asm', 'B9E4', 'push es'),
    ('seg_0AB9_18.asm', 'B9E5', 'push di'),
    ('seg_0AB9_18.asm', 'B9E6', 'push 0xfa0'),
    ('seg_0AB9_18.asm', 'B9E9', 'call far 26C9:0A12'),
    ('seg_0AB9_18.asm', 'B9EE', 'mov di, 0x4eda'),
    ('seg_0AB9_18.asm', 'B9F1', 'push ds'),
    ('seg_0AB9_18.asm', 'B9F2', 'push di'),
    ('seg_0AB9_18.asm', 'B9F3', 'mov di, 0xdd58'),
    ('seg_0AB9_18.asm', 'B9F6', 'push ds'),
    ('seg_0AB9_18.asm', 'B9F7', 'push di'),
    ('seg_0AB9_18.asm', 'B9F8', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'B9FD', 'call far 232A:099B'),
    ('seg_0AB9_18.asm', 'BA02', 'jmp 0xba9f'),
    ('seg_0AB9_18.asm', 'BA05', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_18.asm', 'BA08', 'push ax'),
    ('seg_0AB9_18.asm', 'BA09', 'call far 26C9:1986'),
    ('seg_0AB9_18.asm', 'BA0E', 'cmp al, 0x43'),
    ('seg_0AB9_18.asm', 'BA10', 'jne 0xba68'),
    ('seg_0AB9_18.asm', 'BA12', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_18.asm', 'BA16', 'jne 0xba2e'),
    ('seg_0AB9_18.asm', 'BA18', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BA1B', 'push ax'),
    ('seg_0AB9_18.asm', 'BA1C', 'call 0x113b8'),
    ('seg_0AB9_18.asm', 'BA1F', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'BA21', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BA24', 'cwde'),
    ('seg_0AB9_18.asm', 'BA25', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'BA28', 'mov word ptr [di - 0x30a2], dx'),
    ('seg_0AB9_18.asm', 'BA2C', 'jmp 0xba49'),
    ('seg_0AB9_18.asm', 'BA2E', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BA31', 'push ax'),
    ('seg_0AB9_18.asm', 'BA32', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BA35', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BA37', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BA39', 'mov al, byte ptr [di + 0x9f6]'),
    ('seg_0AB9_18.asm', 'BA3D', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BA3F', 'push ax'),
    ('seg_0AB9_18.asm', 'BA40', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BA43', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BA45', 'push ax'),
    ('seg_0AB9_18.asm', 'BA46', 'call 0x11455'),
    ('seg_0AB9_18.asm', 'BA49', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BA4C', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BA4E', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'BA50', 'mov dx, ax'),
    ('seg_0AB9_18.asm', 'BA52', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BA55', 'cwde'),
    ('seg_0AB9_18.asm', 'BA56', 'imul di, ax, 0xa'),
    ('seg_0AB9_18.asm', 'BA59', 'add di, dx'),
    ('seg_0AB9_18.asm', 'BA5B', 'mov ax, word ptr [di - 0x30a4]'),
    ('seg_0AB9_18.asm', 'BA5F', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_18.asm', 'BA62', 'mov byte ptr [bp - 3], 1'),
    ('seg_0AB9_18.asm', 'BA66', 'jmp 0xba9f'),
    ('seg_0AB9_18.asm', 'BA68', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_18.asm', 'BA6D', 'jne 0xba9f'),
    ('seg_0AB9_18.asm', 'BA6F', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_18.asm', 'BA72', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BA74', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'BA76', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'BA79', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BA7B', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'BA7F', 'call far 1B55:4F89'),
    ('seg_0AB9_18.asm', 'BA84', 'or al, al'),
    ('seg_0AB9_18.asm', 'BA86', 'jne 0xba9f'),
    ('seg_0AB9_18.asm', 'BA88', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_18.asm', 'BA8B', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BA8D', 'shl ax, 1'),
    ('seg_0AB9_18.asm', 'BA8F', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_18.asm', 'BA92', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BA94', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_18.asm', 'BA98', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_18.asm', 'BA9B', 'mov byte ptr [bp - 3], 1'),
    ('seg_0AB9_18.asm', 'BA9F', 'lea di, [bp - 4]'),
    ('seg_0AB9_18.asm', 'BAA2', 'push ss'),
    ('seg_0AB9_18.asm', 'BAA3', 'push di'),
    ('seg_0AB9_18.asm', 'BAA4', 'push 0xb'),
    ('seg_0AB9_18.asm', 'BAA6', 'call far 232A:0EC4'),
    ('seg_0AB9_18.asm', 'BAAB', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_18.asm', 'BAAF', 'jne 0xbab4'),
    ('seg_0AB9_18.asm', 'BAB1', 'jmp 0xb873'),
    ('seg_0AB9_18.asm', 'BAB4', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_18.asm', 'BAB8', 'push es'),
    ('seg_0AB9_18.asm', 'BAB9', 'push di'),
    ('seg_0AB9_18.asm', 'BABA', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_18.asm', 'BABE', 'push es'),
    ('seg_0AB9_18.asm', 'BABF', 'push di'),
    ('seg_0AB9_18.asm', 'BAC0', 'push 0xfa0'),
    ('seg_0AB9_18.asm', 'BAC3', 'call far 26C9:0A12'),
    ('seg_0AB9_18.asm', 'BAC8', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_18.asm', 'BACB', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_18.asm', 'BACE', 'mov al, byte ptr [bp - 9]'),
    ('seg_0AB9_18.asm', 'BAD1', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_18.asm', 'BAD4', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_18.asm', 'BAD7', 'leave'),
    ('seg_0AB9_18.asm', 'BAD8', 'ret 4'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_0AB9_02.asm', '1452', 'ret 2'),
    ('seg_0AB9_02.asm', '1536', 'ret 6'),
    ('seg_1B55_08.asm', '5008', 'retf 2'),
    ('seg_0AB9_09.asm', '57E0', 'ret 4'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_1B55_02.asm', '0F38', 'retf 6'),
    ('seg_1B55_04.asm', '20AE', 'retf 6'),
    ('seg_0AB9_15.asm', '95CE', 'retf 2'),
    ('seg_232A_01.asm', '022B', 'retf 6'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_232A_01.asm', '0418', 'retf 0xc'),
    ('seg_24BC_03.asm', '19EA', 'retf 2'),
    ('seg_24BC_02.asm', '0C80', 'retf'),
    ('seg_232A_02.asm', '09BE', 'retf'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_232A_02.asm', '0F13', 'retf 6'),
]

FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)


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


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def random_case(rng):
    """(routine, args, regions, record, clubs, rets, effects)."""
    club, mode = rng.choice([0, 1, 5, 0x1F, rng.randrange(0x20)]), rng.choice([0, 1, 1, 1, 2, 3, 5])
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    word = rng.randrange(1, 0x70)
    at = 0xD6E4 - 0xD6E0 + 2 * club
    regions[0xD6E0][at], regions[0xD6E0][at + 1] = word, 0
    clubs = bytearray(0x2000)
    team = [rng.choice([0, 1, 2, rng.randrange(0x10000)]) for _ in range(11)]
    for i, v in enumerate(team, 1):
        pos = 62 * word + 2 * i - 0x40
        clubs[pos], clubs[pos + 1] = v & 0xFF, v >> 8
    if rng.random() < 0.7:         # the club's cell equals one of its team words
        cell = 0xCF5C - 0xCF50 + 10 * club + 2 * mode
        v = rng.choice(team)
        regions[0xCF50][cell], regions[0xCF50][cell + 1] = v & 0xFF, v >> 8
    record = bytearray(0x2000)
    record[0xF6] = rng.choice([0, 0, 0, 0, 1, 0xFF])
    regions[0xDE80][8] = rng.choice([0, 1, 2, 0xD, 0x20, 0x43])
    rets = {'4F89': [rng.choice([0, 0, 1, 0x100]) for _ in range(30)], '577F': [rng.choice([0, 5, 0xB, 0xC, 0x100]) for _ in range(4)], '13B8': [rng.randrange(0x10000) for _ in range(3)],
            '0C58': [rng.choice([0, 1, 1, 1, 0x100]) for _ in range(rng.randrange(0, 6))], '1986': [rng.choice([0, 0x43, 0x63, 0x143, 0x100]) for _ in range(5)]}
    keys = [[('ds', 0xDE88, rng.choice([0, 1, 2, 3, 0xD, 0x20, 0x43, 0xFF]))] for _ in range(6)]
    menu = [[('ss', 0xFFE4, rng.randrange(1, 0xC))] if rng.random() < 0.7 else [] for _ in range(6)]
    return 'B6BD', [club, mode], {lo: bytes(raw) for lo, raw in regions.items()}, bytes(record), bytes(clubs), rets, {'099B': keys, '0EC4': menu}


SCENE = []


def machine(name, args, regions, record, clubs, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, record, clubs, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['ax'] != got['value'] or want['regions'] != got['regions'] or want['calls'] != got['calls'] or want['flags'] != got['flags'] or not want['balanced']


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


def guarded(model):
    """The model's `Machine.stub` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub = model.Machine.stub
    if not getattr(stub, 'guarded', False):
        def limited(self, *args):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub(self, *args)
        limited.guarded = True
        model.Machine.stub = limited
    return model


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the call to the routine outside the batch with its word, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, record, clubs, rets, effects in cases:
        want = machine(name, args, regions, record, clubs, rets, effects)
        try:
            got = model.rule(args, regions, record, clubs, rets, effects)
        except RuntimeError as e:
            got = {'error': str(e)}
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break
    return problems


ROW = 3                      # the club row's number (the word DS:D6E4 + 2 club)


def team_table(words):
    """The club rows `DS:D7C2` points at (0x2000 bytes) with the club row ROW's team words (the words 1 ...)."""
    raw = bytearray(0x2000)
    for i, v in enumerate(words, 1):
        raw[62 * ROW + 2 * i - 0x40], raw[62 * ROW + 2 * i - 0x3F] = v & 0xFF, v >> 8
    return bytes(raw)


def N(claim, club=2, mode=1, b=None, w=None, flag=0, team=(), rets=None, keys=(), menu=()):
    """The named call: `club`, `mode` the words pushed, `b` / `w` the bytes / words of the data windows, `flag` the byte `+0xF6` of the record `DS:D7D2` points at, `team` the club row's words 1 ...,
    `keys` the keys the key reader leaves at its successive calls, `menu` the selections the menu leaves."""
    regions = state(b, {0xD6E4 + 2 * club: ROW, **(w or {})})
    effects = {'099B': [[('ds', 0xDE88, k)] for k in keys], '0EC4': [[('ss', 0xFFE4, s)] if s else [] for s in menu]}
    return (claim, 'B6BD', [club, mode], regions, bytes(0xF6) + bytes([flag]), team_table(team), rets or {}, effects)


def cell(club, mode):
    return 0xCF5C + 10 * club + 2 * mode


NAMED = [   # (claim, routine, args, regions, record, clubs, rets, effects)
    N('B6BD: the record byte +0xF6 non-zero and mode 1: 13B8(club) fills the word DS:CF5E + 10 club and the routine returns the cell word DS:CF5C + 10 club + 2 mode', flag=1, rets={'13B8': [0x1234]}),
    N('B6BD: the same with another mode: 1455(club, the byte DS:09F6 + mode, mode) and the returned cell', mode=3, flag=1, b={0x9F6 + 3: 0x44}, w={cell(2, 3): 0x5678}),
    N('B6BD: the interactive branch: 0A12 (the two screen pointers), the entry byte DS:9A2A saved, the strings, the menu; no key (0C58 answers 0): ends with 0A12 and returns 0', b={0x9A2A: 7}),
    N('B6BD: the cell equals the team word 2 and 4F89 is false: the selection 2 (95B3 with the team word, 0203 with the selection + 1); key 2 returns that word', mode=2, w={cell(2, 2): 0x0222}, team=(0x0111, 0x0222, 0x0333),
      rets={'0C58': [1], '4F89': [0, 0, 0, 0]}, keys=(2,)),
    N('B6BD: key 0xD turns DS:9A2A over and goes round again; the entry byte comes back at the end', b={0x9A2A: 0}, rets={'0C58': [1, 0]}, keys=(0xD,)),
    N('B6BD: key 0x20 with mode 2 calls 0A12, 052F(DS:4EDA) and 099B again', mode=2, rets={'0C58': [1, 0]}, keys=(0x20, 0)),
    N('B6BD: key 0x20 with mode 1 goes to 1986', rets={'0C58': [1, 0]}, keys=(0x20, 0)),
    N('B6BD: 1986 answering 0x43: 13B8 (mode 1) fills the word and the cell is returned', rets={'0C58': [1], '1986': [0x43], '13B8': [0x4321, 0x4321]}, keys=(0x41,)),
    N('B6BD: 1986 answering 0x43 with mode 4: 1455 and the cell is returned', mode=4, w={cell(2, 4): 0x6677}, rets={'0C58': [1], '1986': [0x43]}, keys=(0x41,)),
    N('B6BD: mode 1, 4F89 true: 13B8 fills the cell before the search', rets={'4F89': [1, 0, 0]}),
    N('B6BD: mode 1, 4F89 false and 577F(club, 1) above 0xB: 13B8; at 0xB it does not', rets={'577F': [0xC, 0xB]}),
    N('B6BD: 4F89 false and 577F(club, mode) above 0xB: 1455(club, the byte DS:09F6 + mode, mode)', mode=2, rets={'577F': [0xC]}),
    N('B6BD: the menu leaves the selection 3: the next pass sends the third team word to 95B3', team=(0x0101, 0x0202, 0x0303), rets={'0C58': [1, 0]}, keys=(0xD,), menu=(3, 0)),
    N('B6BD: the key reader\'s key 1 ends the loop without the generic path', rets={'0C58': [1]}, keys=(1,)),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for mode in (1, 2):
        for ans in (0xA, 0xB, 0xC, 0x100):
            cases.append(B(mode=mode, rets={'577F': [ans, ans]}))
        for reply in (0, 1, 0x100):
            cases.append(B(mode=mode, rets={'4F89': [reply] * 4, '577F': [0xC] * 2}))
    for key in (0, 1, 2, 3, 0xD, 0x1F, 0x20, 0x21, 0x43, 0xFF):
        for mode in (1, 2):
            cases.append(B(mode=mode, rets={'0C58': [1, 0], '1986': [0x43, 0x42], '4F89': [0, 1]}, keys=(key, 0)))
    for answer in (0x42, 0x43, 0x44, 0x143):
        cases.append(B(rets={'0C58': [1, 0], '1986': [answer]}, keys=(2, 0)))
    for sel in (1, 5, 0xB):
        cases.append(B(team=tuple(range(0x11, 0x1C)), rets={'0C58': [1, 0], '4F89': [0, 0]}, keys=(2, 0), menu=(sel, 0)))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, record, clubs, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, record, clubs, rets, effects)
        got = model.rule(args, regions, record, clubs, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, record, clubs, rets, effects in NAMED:
        out = machine(name, args, regions, record, clubs, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'ax': out['ax'], 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'flags': out['flags'], 'balanced': out['balanced']})
    return {'task': 'T362', 'what': 'the effects of the routine 0AB9:B6BD run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:4]}, the routine gives {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T362 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
