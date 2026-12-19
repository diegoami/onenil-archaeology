#!/usr/bin/env python3
"""T326: three routines of the match engine that draw from the random stream and that no finding reads (`0AB9:19CA`, `A34D`, `86E9`): the listing they are run from, the rule against the record.

    python3 runs/T326/check.py --check       the listing (digests of the routines, every instruction of the three and of the bit routines `232A:00D5` and `00F8`, the `ret` of the stubbed callees),
                                             the machine code on the named calls and on seeded random states (the data windows, the club rows, the calls to the routines outside the batch, the stack), the record
    python3 runs/T326/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't326_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '19CA'): ('seg_0AB9_03.asm', '13b9276f37d1b807507a3dd78aca646672bff12957e48ca2306b6490fb1b708c', 29),
    ('0AB9', '86E9'): ('seg_0AB9_14.asm', '85468048d4b060321a63f9ccee27dcf96461394ffac84352374a6306f947a196', 186),
    ('0AB9', 'A34D'): ('seg_0AB9_16.asm', '0f6e7209a24c436312028b59fbdad14f027c6b7ee2376c7a70654913d29cc366', 54),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines and of the bit routines `232A:00D5` and `00F8`, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_03.asm', '19CA', 'enter 8, 0'),
    ('seg_0AB9_03.asm', '19CE', 'mov word ptr [bp - 4], 0x3a'),
    ('seg_0AB9_03.asm', '19D3', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_03.asm', '19D7', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_03.asm', '19DA', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '19DC', 'mov cx, ax'),
    ('seg_0AB9_03.asm', '19DE', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_03.asm', '19E2', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '19E4', 'mul word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '19E7', 'add ax, cx'),
    ('seg_0AB9_03.asm', '19E9', 'les di, ptr [0xde84]'),
    ('seg_0AB9_03.asm', '19ED', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_03.asm', '19F0', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_03.asm', '19F5', 'jmp 0x19fa'),
    ('seg_0AB9_03.asm', '19F7', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_03.asm', '19FA', 'push 0x10'),
    ('seg_0AB9_03.asm', '19FC', 'call far 232A:076D'),
    ('seg_0AB9_03.asm', '1A01', 'dec ax'),
    ('seg_0AB9_03.asm', '1A02', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_03.asm', '1A05', 'mov byte ptr [di - 0x308f], al'),
    ('seg_0AB9_03.asm', '1A09', 'cmp word ptr [bp - 2], 0xff'),
    ('seg_0AB9_03.asm', '1A0E', 'jne 0x19f7'),
    ('seg_0AB9_03.asm', '1A10', 'mov ax, word ptr [0xd6e6]'),
    ('seg_0AB9_03.asm', '1A13', 'mov word ptr [0xd072], ax'),
    ('seg_0AB9_03.asm', '1A16', 'leave'),
    ('seg_0AB9_03.asm', '1A17', 'ret'),
    ('seg_0AB9_14.asm', '86E9', 'enter 4, 0'),
    ('seg_0AB9_14.asm', '86ED', 'les di, ptr [0xdcc0]'),
    ('seg_0AB9_14.asm', '86F1', 'lea ax, es:[di + 0x17]'),
    ('seg_0AB9_14.asm', '86F5', 'mov dx, es'),
    ('seg_0AB9_14.asm', '86F7', 'mov word ptr [0xd0c0], ax'),
    ('seg_0AB9_14.asm', '86FA', 'mov word ptr [0xd0c2], dx'),
    ('seg_0AB9_14.asm', '86FE', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '8700', 'mov word ptr [0x380], ax'),
    ('seg_0AB9_14.asm', '8703', 'mov di, 0xa530'),
    ('seg_0AB9_14.asm', '8706', 'push ds'),
    ('seg_0AB9_14.asm', '8707', 'push di'),
    ('seg_0AB9_14.asm', '8708', 'push 0x27d8'),
    ('seg_0AB9_14.asm', '870B', 'push 0xff'),
    ('seg_0AB9_14.asm', '870E', 'call far 24BC:0222'),
    ('seg_0AB9_14.asm', '8713', 'mov di, 0xd0d2'),
    ('seg_0AB9_14.asm', '8716', 'push ds'),
    ('seg_0AB9_14.asm', '8717', 'push di'),
    ('seg_0AB9_14.asm', '8718', 'push 0x14'),
    ('seg_0AB9_14.asm', '871A', 'push 0'),
    ('seg_0AB9_14.asm', '871C', 'call far 24BC:0222'),
    ('seg_0AB9_14.asm', '8721', 'mov di, 0xd0e6'),
    ('seg_0AB9_14.asm', '8724', 'push ds'),
    ('seg_0AB9_14.asm', '8725', 'push di'),
    ('seg_0AB9_14.asm', '8726', 'push 0x42'),
    ('seg_0AB9_14.asm', '8728', 'push 0'),
    ('seg_0AB9_14.asm', '872A', 'call far 24BC:0222'),
    ('seg_0AB9_14.asm', '872F', 'mov di, 0xd1c0'),
    ('seg_0AB9_14.asm', '8732', 'push ds'),
    ('seg_0AB9_14.asm', '8733', 'push di'),
    ('seg_0AB9_14.asm', '8734', 'push 4'),
    ('seg_0AB9_14.asm', '8736', 'push 0'),
    ('seg_0AB9_14.asm', '8738', 'call far 24BC:0222'),
    ('seg_0AB9_14.asm', '873D', 'mov di, 0xd1c4'),
    ('seg_0AB9_14.asm', '8740', 'push ds'),
    ('seg_0AB9_14.asm', '8741', 'push di'),
    ('seg_0AB9_14.asm', '8742', 'push 4'),
    ('seg_0AB9_14.asm', '8744', 'push 0'),
    ('seg_0AB9_14.asm', '8746', 'call far 24BC:0222'),
    ('seg_0AB9_14.asm', '874B', 'call far 24BC:0D3F'),
    ('seg_0AB9_14.asm', '8750', 'mov byte ptr [0xd0ad], al'),
    ('seg_0AB9_14.asm', '8753', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_14.asm', '8758', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_14.asm', '875D', 'mov byte ptr [0xd1c8], 0'),
    ('seg_0AB9_14.asm', '8762', 'mov byte ptr [0xd1ca], 0'),
    ('seg_0AB9_14.asm', '8767', 'mov di, 0xcf46'),
    ('seg_0AB9_14.asm', '876A', 'push ds'),
    ('seg_0AB9_14.asm', '876B', 'push di'),
    ('seg_0AB9_14.asm', '876C', 'call far 1998:09E9'),
    ('seg_0AB9_14.asm', '8771', 'mov di, 0xcf3c'),
    ('seg_0AB9_14.asm', '8774', 'push ds'),
    ('seg_0AB9_14.asm', '8775', 'push di'),
    ('seg_0AB9_14.asm', '8776', 'call far 1998:0987'),
    ('seg_0AB9_14.asm', '877B', 'mov di, 0xcf56'),
    ('seg_0AB9_14.asm', '877E', 'push ds'),
    ('seg_0AB9_14.asm', '877F', 'push di'),
    ('seg_0AB9_14.asm', '8780', 'call far 1998:0987'),
    ('seg_0AB9_14.asm', '8785', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_14.asm', '878A', 'jmp 0x878f'),
    ('seg_0AB9_14.asm', '878C', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '878F', 'push word ptr [bp - 2]'),
    ('seg_0AB9_14.asm', '8792', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_14.asm', '8796', 'add di, 0xccef'),
    ('seg_0AB9_14.asm', '879A', 'push ds'),
    ('seg_0AB9_14.asm', '879B', 'push di'),
    ('seg_0AB9_14.asm', '879C', 'push cs'),
    ('seg_0AB9_14.asm', '879D', 'call 0x8663'),
    ('seg_0AB9_14.asm', '87A0', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_14.asm', '87A4', 'jne 0x878c'),
    ('seg_0AB9_14.asm', '87A6', 'mov byte ptr [0xd18], 0'),
    ('seg_0AB9_14.asm', '87AB', 'mov byte ptr [0xd0b9], 0'),
    ('seg_0AB9_14.asm', '87B0', 'mov byte ptr [0xd0ba], 1'),
    ('seg_0AB9_14.asm', '87B5', 'mov byte ptr [0xdd56], 0'),
    ('seg_0AB9_14.asm', '87BA', 'mov word ptr [0xd0ae], 0x5b'),
    ('seg_0AB9_14.asm', '87C0', 'mov byte ptr [0xd0ac], 0x2d'),
    ('seg_0AB9_14.asm', '87C5', 'mov byte ptr [bp - 3], 0'),
    ('seg_0AB9_14.asm', '87C9', 'jmp 0x87ce'),
    ('seg_0AB9_14.asm', '87CB', 'inc byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '87CE', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '87D1', 'cwde'),
    ('seg_0AB9_14.asm', '87D2', 'mov di, ax'),
    ('seg_0AB9_14.asm', '87D4', 'mov byte ptr [di - 0x2ed8], 0'),
    ('seg_0AB9_14.asm', '87D9', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '87DC', 'cwde'),
    ('seg_0AB9_14.asm', '87DD', 'imul di, ax, 7'),
    ('seg_0AB9_14.asm', '87E0', 'add di, 0xcf2e'),
    ('seg_0AB9_14.asm', '87E4', 'push ds'),
    ('seg_0AB9_14.asm', '87E5', 'push di'),
    ('seg_0AB9_14.asm', '87E6', 'call far 1998:0987'),
    ('seg_0AB9_14.asm', '87EB', 'mov al, byte ptr [0xd6dd]'),
    ('seg_0AB9_14.asm', '87EE', 'cwde'),
    ('seg_0AB9_14.asm', '87EF', 'mov di, ax'),
    ('seg_0AB9_14.asm', '87F1', 'mov dl, byte ptr [di + 0xd58]'),
    ('seg_0AB9_14.asm', '87F5', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '87F8', 'cwde'),
    ('seg_0AB9_14.asm', '87F9', 'mov di, ax'),
    ('seg_0AB9_14.asm', '87FB', 'mov byte ptr [di - 0x2920], dl'),
    ('seg_0AB9_14.asm', '87FF', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '8802', 'cwde'),
    ('seg_0AB9_14.asm', '8803', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8805', 'mov byte ptr [di - 0x2922], 0'),
    ('seg_0AB9_14.asm', '880A', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '880D', 'cwde'),
    ('seg_0AB9_14.asm', '880E', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8810', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8812', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_14.asm', '8816', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '881B', 'or al, al'),
    ('seg_0AB9_14.asm', '881D', 'jne 0x886d'),
    ('seg_0AB9_14.asm', '881F', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '8822', 'cwde'),
    ('seg_0AB9_14.asm', '8823', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8825', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8827', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_14.asm', '882C', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_14.asm', '8830', 'add di, ax'),
    ('seg_0AB9_14.asm', '8832', 'cmp byte ptr es:[di - 7], 0'),
    ('seg_0AB9_14.asm', '8837', 'jne 0x886d'),
    ('seg_0AB9_14.asm', '8839', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '883C', 'cwde'),
    ('seg_0AB9_14.asm', '883D', 'mov di, ax'),
    ('seg_0AB9_14.asm', '883F', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8841', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_14.asm', '8845', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '884A', 'or al, al'),
    ('seg_0AB9_14.asm', '884C', 'jne 0x8869'),
    ('seg_0AB9_14.asm', '884E', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_14.asm', '8852', 'mov al, 0'),
    ('seg_0AB9_14.asm', '8854', 'jne 0x8857'),
    ('seg_0AB9_14.asm', '8856', 'inc ax'),
    ('seg_0AB9_14.asm', '8857', 'cwde'),
    ('seg_0AB9_14.asm', '8858', 'mov di, ax'),
    ('seg_0AB9_14.asm', '885A', 'shl di, 1'),
    ('seg_0AB9_14.asm', '885C', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_14.asm', '8860', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '8865', 'or al, al'),
    ('seg_0AB9_14.asm', '8867', 'je 0x886d'),
    ('seg_0AB9_14.asm', '8869', 'mov al, 0'),
    ('seg_0AB9_14.asm', '886B', 'jmp 0x886f'),
    ('seg_0AB9_14.asm', '886D', 'mov al, 1'),
    ('seg_0AB9_14.asm', '886F', 'mov dl, al'),
    ('seg_0AB9_14.asm', '8871', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_14.asm', '8874', 'cwde'),
    ('seg_0AB9_14.asm', '8875', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8877', 'mov byte ptr [di - 0x2e32], dl'),
    ('seg_0AB9_14.asm', '887B', 'cmp byte ptr [bp - 3], 1'),
    ('seg_0AB9_14.asm', '887F', 'je 0x8884'),
    ('seg_0AB9_14.asm', '8881', 'jmp 0x87cb'),
    ('seg_0AB9_14.asm', '8884', 'call 0x164f'),
    ('seg_0AB9_14.asm', '8887', 'mov byte ptr [0xd6e2], 0'),
    ('seg_0AB9_14.asm', '888C', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '888E', 'mov word ptr [0xd0b0], ax'),
    ('seg_0AB9_14.asm', '8891', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '8893', 'mov word ptr [0xd0b2], ax'),
    ('seg_0AB9_14.asm', '8896', 'xor ax, ax'),
    ('seg_0AB9_14.asm', '8898', 'mov word ptr [0xd0b4], ax'),
    ('seg_0AB9_14.asm', '889B', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_14.asm', '88A0', 'mov byte ptr [0xd0b7], 0'),
    ('seg_0AB9_14.asm', '88A5', 'mov byte ptr [0xd0bb], 0'),
    ('seg_0AB9_14.asm', '88AA', 'mov byte ptr [0xd0bc], 0'),
    ('seg_0AB9_14.asm', '88AF', 'mov word ptr [0xd0be], 0x64'),
    ('seg_0AB9_14.asm', '88B5', 'push word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '88B9', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '88BE', 'or al, al'),
    ('seg_0AB9_14.asm', '88C0', 'jne 0x88d3'),
    ('seg_0AB9_14.asm', '88C2', 'push word ptr [0xd6e4]'),
    ('seg_0AB9_14.asm', '88C6', 'call far 1B55:0E7A'),
    ('seg_0AB9_14.asm', '88CB', 'or al, al'),
    ('seg_0AB9_14.asm', '88CD', 'jne 0x88d3'),
    ('seg_0AB9_14.asm', '88CF', 'mov al, 0'),
    ('seg_0AB9_14.asm', '88D1', 'jmp 0x88d5'),
    ('seg_0AB9_14.asm', '88D3', 'mov al, 1'),
    ('seg_0AB9_14.asm', '88D5', 'mov byte ptr [0xd1cb], al'),
    ('seg_0AB9_14.asm', '88D8', 'leave'),
    ('seg_0AB9_14.asm', '88D9', 'ret'),
    ('seg_0AB9_16.asm', 'A34D', 'enter 6, 0'),
    ('seg_0AB9_16.asm', 'A351', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A354', 'cwde'),
    ('seg_0AB9_16.asm', 'A355', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A357', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A359', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_16.asm', 'A35E', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'A362', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A364', 'add di, 0xffc2'),
    ('seg_0AB9_16.asm', 'A368', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_16.asm', 'A36B', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_16.asm', 'A36E', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A371', 'push ax'),
    ('seg_0AB9_16.asm', 'A372', 'call 0xa23c'),
    ('seg_0AB9_16.asm', 'A375', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_16.asm', 'A37A', 'jmp 0xa37f'),
    ('seg_0AB9_16.asm', 'A37C', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A37F', 'cmp byte ptr [bp + 8], 0'),
    ('seg_0AB9_16.asm', 'A383', 'je 0xa39d'),
    ('seg_0AB9_16.asm', 'A385', 'push 6'),
    ('seg_0AB9_16.asm', 'A387', 'call far 232A:076D'),
    ('seg_0AB9_16.asm', 'A38C', 'push ax'),
    ('seg_0AB9_16.asm', 'A38D', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A390', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A394', 'push es'),
    ('seg_0AB9_16.asm', 'A395', 'push di'),
    ('seg_0AB9_16.asm', 'A396', 'call far 232A:00D5'),
    ('seg_0AB9_16.asm', 'A39B', 'jmp 0xa3b3'),
    ('seg_0AB9_16.asm', 'A39D', 'push 6'),
    ('seg_0AB9_16.asm', 'A39F', 'call far 232A:076D'),
    ('seg_0AB9_16.asm', 'A3A4', 'push ax'),
    ('seg_0AB9_16.asm', 'A3A5', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A3A8', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A3AC', 'push es'),
    ('seg_0AB9_16.asm', 'A3AD', 'push di'),
    ('seg_0AB9_16.asm', 'A3AE', 'call far 232A:00F8'),
    ('seg_0AB9_16.asm', 'A3B3', 'cmp word ptr [bp - 2], 3'),
    ('seg_0AB9_16.asm', 'A3B7', 'jne 0xa37c'),
    ('seg_0AB9_16.asm', 'A3B9', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A3BC', 'cwde'),
    ('seg_0AB9_16.asm', 'A3BD', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A3BF', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A3C1', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A3C5', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A3C8', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_16.asm', 'A3CC', 'push ax'),
    ('seg_0AB9_16.asm', 'A3CD', 'call far 1998:0C23'),
    ('seg_0AB9_16.asm', 'A3D2', 'leave'),
    ('seg_0AB9_16.asm', 'A3D3', 'ret 6'),
    ('seg_232A_01.asm', '00D5', 'push bp'),
    ('seg_232A_01.asm', '00D6', 'mov bp, sp'),
    ('seg_232A_01.asm', '00D8', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00DB', 'dec ax'),
    ('seg_232A_01.asm', '00DC', 'mov dx, ax'),
    ('seg_232A_01.asm', '00DE', 'mov ax, 1'),
    ('seg_232A_01.asm', '00E1', 'mov cx, dx'),
    ('seg_232A_01.asm', '00E3', 'shl ax, cl'),
    ('seg_232A_01.asm', '00E5', 'mov dx, ax'),
    ('seg_232A_01.asm', '00E7', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00EA', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '00ED', 'xor ah, ah'),
    ('seg_232A_01.asm', '00EF', 'or ax, dx'),
    ('seg_232A_01.asm', '00F1', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00F4', 'leave'),
    ('seg_232A_01.asm', '00F5', 'retf 6'),
    ('seg_232A_01.asm', '00F8', 'push bp'),
    ('seg_232A_01.asm', '00F9', 'mov bp, sp'),
    ('seg_232A_01.asm', '00FB', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00FE', 'dec ax'),
    ('seg_232A_01.asm', '00FF', 'mov dx, ax'),
    ('seg_232A_01.asm', '0101', 'mov ax, 1'),
    ('seg_232A_01.asm', '0104', 'mov cx, dx'),
    ('seg_232A_01.asm', '0106', 'shl ax, cl'),
    ('seg_232A_01.asm', '0108', 'not ax'),
    ('seg_232A_01.asm', '010A', 'mov dx, ax'),
    ('seg_232A_01.asm', '010C', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '010F', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '0112', 'xor ah, ah'),
    ('seg_232A_01.asm', '0114', 'and ax, dx'),
    ('seg_232A_01.asm', '0116', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0119', 'leave'),
    ('seg_232A_01.asm', '011A', 'retf 6'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
    ('seg_24BC_01.asm', '0240', 'retf 8'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
    ('seg_1998_02.asm', '0A13', 'retf 4'),
    ('seg_1998_01.asm', '09A0', 'retf 4'),
    ('seg_0AB9_14.asm', '86E6', 'retf 6'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
    ('seg_0AB9_03.asm', '199F', 'ret'),
    ('seg_0AB9_16.asm', 'A34A', 'ret 2'),
    ('seg_1998_02.asm', '0C77', 'retf 4'),
]
FUZZ = [(1, 200), (2, 200), (3, 200)]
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


def random_case(rng):
    """(routine, args, regions, clubs, bank, rets)."""
    name = rng.choice(NAMES)
    regions = {lo: bytearray(rng.randrange(256) if rng.random() < 0.3 else 0 for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}

    def put(a, v, n=1):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                for k in range(n):
                    raw[a - lo + k] = (v >> (8 * k)) & 0xFF
    put(0xD6E4, rng.choice([1, 2, 3, 5, 12]), 2)
    put(0xD6E6, rng.choice([1, 2, 3, 5, 12]), 2)
    put(0xD6DD, rng.choice([0, 1, 5, 0x27, 0xFF, 0xF0, 0xA8]))
    clubs = bytes(rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.TABLE_SIZE))
    bank = bytes([rng.randrange(256), rng.randrange(256)] + [0] * 14)
    args = [rng.choice([0, 1, 5, 0x100]), rng.choice([0, 1]), rng.randrange(65536)] if name == 'A34D' else []
    draws = [0, 1, 2, 3, 4, 5] if name == 'A34D' else [0, 1, 2, 5, 15, 16, 0x100]
    rets = {'076D': [rng.choice(draws) for _ in range(300)], '0E7A': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(10)], '0D3F': [rng.choice([0, 1, 0x100, 0x101])]}
    return name, args, {lo: bytes(raw) for lo, raw in regions.items()}, clubs, bank, rets


SCENE = []


def machine(name, args, regions, clubs, bank, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, clubs, bank, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return (want['regions'] != got['regions'] or want['clubs'] != got['clubs'] or want['store'][:2] != got['store'][:2] or want['calls'] != got['calls'] or not want['balanced'])


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the club rows, the word `19CA` stores, the calls to the routines outside the batch with their arguments, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, clubs, bank, rets in cases:
        want = machine(name, args, regions, clubs, bank, rets)
        try:
            got = model.rule(name, args, regions, clubs, bank, rets)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
BANK = bytes([7, 3] + [0] * 14)


def W(b=None, w=None):
    """The data windows: the clubs 2 and 3 of the sides (D6E4, D6E6), and the given bytes / words."""
    return state({**(b or {})}, {**{0xD6E4: 2, 0xD6E6: 3}, **(w or {})})


def N(claim, name, args=(), regions=None, clubs=bytes(0x400), bank=BANK, rets=NO):
    return (claim, name, list(args), W() if regions is None else regions, clubs, bank, rets)


def row(club, at, value, base=None):
    """The club rows: the byte `at` of the row of `club` is `value`."""
    raw = bytearray(base if base is not None else bytes(0x400))
    raw[62 * club - 62 + at] = value
    return bytes(raw)


NAMED = [   # (claim, routine, args, regions, clubs, bank, rets)
    N('19CA: the bank bytes 7 and 3 make the word 7 + 0x3A 3 = 0xB5, stored at DE84; 255 draws of 16 less 1 fill CF72 ... D070; D072 := D6E6', '19CA', rets={'076D': list(range(16)) * 17}),
    N('19CA: a draw of 0 stores 0xFF (the draw less 1, as a byte)', '19CA', rets={'076D': [0] * 255}),
    N('19CA: the high bank byte is multiplied by 0x3A as 16 bits (0xFF: 0x3A * 255 = 0x39A6 + 7)', '19CA', bank=bytes([7, 0xFF] + [0] * 14), rets={'076D': [5] * 255}),
    N('A34D(set, side 0): three draws of 6 set the bits they name (draw n sets bit n - 1) in the byte +0x39 of the club 2\'s row; A23C(side), then 0C23(club, byte)', 'A34D', [1, 0, 0], rets={'076D': [1, 3, 5]}),
    N('A34D(clear): three draws clear the bits (the byte 0xFF loses bits 0, 2, 4)', 'A34D', [0, 0, 0], clubs=row(2, 0x39, 0xFF), rets={'076D': [1, 3, 5]}),
    N('A34D: a draw of 0 changes nothing (the library\'s bit n names n - 1 from 1)', 'A34D', [1, 0, 0], rets={'076D': [0, 0, 0]}),
    N('A34D: side 1 takes the club of D6E6 (3): its row +0x39', 'A34D', [1, 1, 0], clubs=row(3, 0x39, 0x80), rets={'076D': [2, 2, 2]}),
    N('A34D: the mode byte is the low byte of its word (0x100 clears)', 'A34D', [0x100, 0, 0], clubs=row(2, 0x39, 0xFF), rets={'076D': [1, 1, 1]}),
    N('86E9: D0C0 := the word at DCC0 + 0x17, D0C2 := its segment, D0AD := the coin 0D3F answers (low byte), and the 22 calls of 8663 (1 ... 22, the record i)', '86E9', W(w={0xDCC0: 0x1234, 0xDCC2: 0x5678}), rets={'0D3F': [1]}),
    N('86E9: the memory clears: A530 (0x27D8, 0xFF), D0D2 (0x14), D0E6 (0x42), D1C0 (4), D1C4 (4)', '86E9'),
    N('86E9: the match constants: D0AE = 0x5B, D0AC = 0x2D, D0BE = 0x64, D0BA = 1, the zeros', '86E9', W(b={0xD0A0: 9, 0xD0A1: 9, 0xD1C8: 9, 0xD1CA: 9, 0x0D18: 1, 0xD0B9: 1, 0xDD56: 1, 0xD6E2: 9, 0xD0B8: 1, 0xD0B7: 1, 0xD0BB: 9, 0xD0BC: 9}, w={0xD0B0: 5, 0xD0B2: 5, 0xD0B4: 5})),
    N('86E9: D6E0 + k := the byte DS:0D58 + the signed D6DD; D6DE + k := 0; D128 + k := 0', '86E9', W(b={0xD6DD: 3, 0x0D5B: 0x42, 0xD128: 9, 0xD129: 9, 0xD6DE: 9, 0xD6DF: 9})),
    N('86E9: D6DD signed (0xFF reads DS:0D57)', '86E9', W(b={0xD6DD: 0xFF, 0x0D57: 0x24, 0x0D58: 0x11})),
    N('86E9 side k: the human\'s club (0E7A true): D1CE + k := 1', '86E9', rets={'0E7A': [1, 0, 0, 0, 0, 0, 0]}),
    N('86E9 side k: not human, the row byte -7 non-zero: 1', '86E9', clubs=row(2, -7 + 62, 1), rets={'0E7A': [0, 0, 0, 0, 0, 0, 0]}),
    N('86E9 side k: not human, the row byte 0, 0E7A true again: 0', '86E9', rets={'0E7A': [0, 1, 0, 0, 0, 0, 0]}),
    N('86E9 side k: both tests false, the other side human: 0; the other side not human: 1', '86E9', rets={'0E7A': [0, 0, 1, 0, 0, 0, 0, 0, 0]}),
    N('86E9: D1CB := 1 when the human club is D6E6 (or D6E4), else 0', '86E9', rets={'0E7A': [1] * 6 + [1]}),
    N('86E9: D1CB := 0 when neither side is human', '86E9', rets={'0E7A': [0] * 8}),
]


def B(name, args=(), regions=None, clubs=bytes(0x400), bank=BANK, rets=NO):
    return N('b', name, args, regions, clubs, bank, rets)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for b0 in (0, 1, 0xFF):
        for b1 in (0, 1, 0xFF, 0x80):
            for draw in (0, 1, 15, 16, 0x100):
                cases.append(B('19CA', bank=bytes([b0, b1] + [0] * 14), rets={'076D': [draw] * 255}))
    for mode in (0, 1, 0xFF, 0x100, 0x101):
        for side in (0, 1):
            for n in (0, 1, 2, 3, 4, 5):
                for start in (0, 0xFF, 0x55):
                    cases.append(B('A34D', [mode, side, 0], clubs=row(2 + side, 0x39, start, row(2, 0x39, start)), rets={'076D': [n, 5 - n, n]}))
    for own in (1, 2):
        for k0 in (0, 1, 0x100):
            for k1 in (0, 1):
                for k2 in (0, 1):
                    for k3 in (0, 1):
                        cases.append(B('86E9', rets={'0E7A': [k0, k1, k2, k3, k1, k2, k3, k0, k1]}, clubs=row(own, 55, own & 1)))
    for d6dd in (0, 1, 0x27, 0x28, 0x80, 0xA8, 0xFF):
        cases.append(B('86E9', regions=W(b={0xD6DD: d6dd})))
    for coin in (0, 1, 0xFF, 0x100, 0x1FF):
        cases.append(B('86E9', rets={'0D3F': [coin]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, clubs, bank, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, clubs, bank, rets)
        got = model.rule(name, args, regions, clubs, bank, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, clubs, bank, rets in NAMED:
        out = machine(name, args, regions, clubs, bank, rets)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'calls': [list(c) for c in out['calls']], 'clubs': digest(out['clubs']), 'store': out['store'][:2].hex(),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T326', 'what': 'the effects of the routines 0AB9:19CA, A34D and 86E9 run as machine code from the listing bytes (the calls to the stubbed routines with their arguments, digests of the club rows and the data windows after, the word stored)', 'cases': cases}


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
    print(f'T326 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
