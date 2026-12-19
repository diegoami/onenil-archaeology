#!/usr/bin/env python3
"""T287: the match clock chain `0AB9:7A02` (the tick of the 22 players), `72BB` (one player's action by its kind) and `60CA` (the action of kind 0xB): the listing they are run from, the rule against
the record.

    python3 runs/T287/check.py --check       the listing (digests of the routines, every instruction of the three, the `ret` of the stubbed callees), the machine code on the named calls and on
                                             seeded random states (the data windows, the rows, the calls to the routines outside the batch, the stack), the record
    python3 runs/T287/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't287_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '7A02'): ('seg_0AB9_13.asm', '5ae8344ff1edd8dce3b57acb933a325b11e25618af20b1049673da646e67e578', 179),
    ('0AB9', '72BB'): ('seg_0AB9_12.asm', 'abeb38bf02d93d09c85114ffcd2ac0b7ee8b2f0ba48090967f11c56c4289f803', 176),
    ('0AB9', '60CA'): ('seg_0AB9_10.asm', '44c2fa3dd5a2942eebf8077315919f7a575126b1d8822a079e0d9f241029e84e', 277),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_13.asm', '7A02', 'enter 8, 0'),
    ('seg_0AB9_13.asm', '7A06', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_13.asm', '7A0B', 'jmp 0x7a10'),
    ('seg_0AB9_13.asm', '7A0D', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7A10', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_13.asm', '7A15', 'jne 0x7a1a'),
    ('seg_0AB9_13.asm', '7A17', 'jmp 0x7b10'),
    ('seg_0AB9_13.asm', '7A1A', 'mov dx, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7A1D', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_13.asm', '7A22', 'je 0x7a2f'),
    ('seg_0AB9_13.asm', '7A24', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_13.asm', '7A27', 'cmp al, 1'),
    ('seg_0AB9_13.asm', '7A29', 'jb 0x7a33'),
    ('seg_0AB9_13.asm', '7A2B', 'cmp al, 4'),
    ('seg_0AB9_13.asm', '7A2D', 'ja 0x7a33'),
    ('seg_0AB9_13.asm', '7A2F', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7A31', 'jmp 0x7a35'),
    ('seg_0AB9_13.asm', '7A33', 'mov al, 1'),
    ('seg_0AB9_13.asm', '7A35', 'cwde'),
    ('seg_0AB9_13.asm', '7A36', 'imul di, ax, 0x16'),
    ('seg_0AB9_13.asm', '7A39', 'add di, dx'),
    ('seg_0AB9_13.asm', '7A3B', 'mov al, byte ptr [di + 0xb2d]'),
    ('seg_0AB9_13.asm', '7A3F', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7A41', 'cmp ax, word ptr [0xcf51]'),
    ('seg_0AB9_13.asm', '7A45', 'jbe 0x7a4a'),
    ('seg_0AB9_13.asm', '7A47', 'jmp 0x7b10'),
    ('seg_0AB9_13.asm', '7A4A', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_13.asm', '7A4F', 'je 0x7a7d'),
    ('seg_0AB9_13.asm', '7A51', 'mov di, 0xcd08'),
    ('seg_0AB9_13.asm', '7A54', 'push ds'),
    ('seg_0AB9_13.asm', '7A55', 'push di'),
    ('seg_0AB9_13.asm', '7A56', 'push cs'),
    ('seg_0AB9_13.asm', '7A57', 'call 0x1ecc'),
    ('seg_0AB9_13.asm', '7A5A', 'mov dl, al'),
    ('seg_0AB9_13.asm', '7A5C', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_13.asm', '7A61', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7A63', 'jle 0x7a66'),
    ('seg_0AB9_13.asm', '7A65', 'inc ax'),
    ('seg_0AB9_13.asm', '7A66', 'cwde'),
    ('seg_0AB9_13.asm', '7A67', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7A69', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_13.asm', '7A6D', 'cmp al, dl'),
    ('seg_0AB9_13.asm', '7A6F', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7A71', 'jne 0x7a74'),
    ('seg_0AB9_13.asm', '7A73', 'inc ax'),
    ('seg_0AB9_13.asm', '7A74', 'cwde'),
    ('seg_0AB9_13.asm', '7A75', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7A77', 'shl di, 1'),
    ('seg_0AB9_13.asm', '7A79', 'inc word ptr [di - 0x2e3c]'),
    ('seg_0AB9_13.asm', '7A7D', 'mov di, 0xcf46'),
    ('seg_0AB9_13.asm', '7A80', 'push ds'),
    ('seg_0AB9_13.asm', '7A81', 'push di'),
    ('seg_0AB9_13.asm', '7A82', 'push cs'),
    ('seg_0AB9_13.asm', '7A83', 'call 0x7423'),
    ('seg_0AB9_13.asm', '7A86', 'call 0x21d7'),
    ('seg_0AB9_13.asm', '7A89', 'call 0x1cd6'),
    ('seg_0AB9_13.asm', '7A8C', 'or al, al'),
    ('seg_0AB9_13.asm', '7A8E', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7A90', 'jne 0x7a93'),
    ('seg_0AB9_13.asm', '7A92', 'inc ax'),
    ('seg_0AB9_13.asm', '7A93', 'cwde'),
    ('seg_0AB9_13.asm', '7A94', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7A96', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7A9A', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7A9C', 'inc ax'),
    ('seg_0AB9_13.asm', '7A9D', 'imul di, ax, 0x19'),
    ('seg_0AB9_13.asm', '7AA0', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '7AA4', 'push ds'),
    ('seg_0AB9_13.asm', '7AA5', 'pop es'),
    ('seg_0AB9_13.asm', '7AA6', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_13.asm', '7AA9', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_13.asm', '7AAC', 'mov al, byte ptr [0xd0bb]'),
    ('seg_0AB9_13.asm', '7AAF', 'cmp al, 1'),
    ('seg_0AB9_13.asm', '7AB1', 'jb 0x7ae4'),
    ('seg_0AB9_13.asm', '7AB3', 'cmp al, 4'),
    ('seg_0AB9_13.asm', '7AB5', 'ja 0x7ae4'),
    ('seg_0AB9_13.asm', '7AB7', 'push es'),
    ('seg_0AB9_13.asm', '7AB8', 'push di'),
    ('seg_0AB9_13.asm', '7AB9', 'push cs'),
    ('seg_0AB9_13.asm', '7ABA', 'call 0x1fb6'),
    ('seg_0AB9_13.asm', '7ABD', 'or al, al'),
    ('seg_0AB9_13.asm', '7ABF', 'jne 0x7ae4'),
    ('seg_0AB9_13.asm', '7AC1', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_13.asm', '7AC4', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_13.asm', '7AC7', 'cmp al, byte ptr [0xcf46]'),
    ('seg_0AB9_13.asm', '7ACB', 'jne 0x7adb'),
    ('seg_0AB9_13.asm', '7ACD', 'push word ptr [0xcf46]'),
    ('seg_0AB9_13.asm', '7AD1', 'push es'),
    ('seg_0AB9_13.asm', '7AD2', 'push di'),
    ('seg_0AB9_13.asm', '7AD3', 'push cs'),
    ('seg_0AB9_13.asm', '7AD4', 'call 0x207f'),
    ('seg_0AB9_13.asm', '7AD7', 'or al, al'),
    ('seg_0AB9_13.asm', '7AD9', 'je 0x7ae4'),
    ('seg_0AB9_13.asm', '7ADB', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_13.asm', '7ADE', 'push es'),
    ('seg_0AB9_13.asm', '7ADF', 'push di'),
    ('seg_0AB9_13.asm', '7AE0', 'push cs'),
    ('seg_0AB9_13.asm', '7AE1', 'call 0x72bb'),
    ('seg_0AB9_13.asm', '7AE4', 'call 0x46d4'),
    ('seg_0AB9_13.asm', '7AE7', 'or al, al'),
    ('seg_0AB9_13.asm', '7AE9', 'jne 0x7b10'),
    ('seg_0AB9_13.asm', '7AEB', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_13.asm', '7AF0', 'jmp 0x7af5'),
    ('seg_0AB9_13.asm', '7AF2', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '7AF5', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_13.asm', '7AFA', 'je 0x7b0a'),
    ('seg_0AB9_13.asm', '7AFC', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_13.asm', '7B00', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '7B04', 'push ds'),
    ('seg_0AB9_13.asm', '7B05', 'push di'),
    ('seg_0AB9_13.asm', '7B06', 'push cs'),
    ('seg_0AB9_13.asm', '7B07', 'call 0x4dff'),
    ('seg_0AB9_13.asm', '7B0A', 'cmp word ptr [bp - 4], 0x16'),
    ('seg_0AB9_13.asm', '7B0E', 'jne 0x7af2'),
    ('seg_0AB9_13.asm', '7B10', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7B13', 'mov al, byte ptr [di + 0xb17]'),
    ('seg_0AB9_13.asm', '7B17', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7B19', 'imul di, ax, 0x19'),
    ('seg_0AB9_13.asm', '7B1C', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '7B20', 'push ds'),
    ('seg_0AB9_13.asm', '7B21', 'pop es'),
    ('seg_0AB9_13.asm', '7B22', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_13.asm', '7B25', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_13.asm', '7B28', 'push es'),
    ('seg_0AB9_13.asm', '7B29', 'push di'),
    ('seg_0AB9_13.asm', '7B2A', 'push cs'),
    ('seg_0AB9_13.asm', '7B2B', 'call 0x1ca1'),
    ('seg_0AB9_13.asm', '7B2E', 'or al, al'),
    ('seg_0AB9_13.asm', '7B30', 'jne 0x7b3b'),
    ('seg_0AB9_13.asm', '7B32', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_13.asm', '7B35', 'push es'),
    ('seg_0AB9_13.asm', '7B36', 'push di'),
    ('seg_0AB9_13.asm', '7B37', 'push cs'),
    ('seg_0AB9_13.asm', '7B38', 'call 0x72bb'),
    ('seg_0AB9_13.asm', '7B3B', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7B3E', 'mov al, byte ptr [di + 0xb17]'),
    ('seg_0AB9_13.asm', '7B42', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_13.asm', '7B46', 'jne 0x7b4b'),
    ('seg_0AB9_13.asm', '7B48', 'call 0x21d7'),
    ('seg_0AB9_13.asm', '7B4B', 'call 0x79ed'),
    ('seg_0AB9_13.asm', '7B4E', 'mov di, 0xcf46'),
    ('seg_0AB9_13.asm', '7B51', 'push ds'),
    ('seg_0AB9_13.asm', '7B52', 'push di'),
    ('seg_0AB9_13.asm', '7B53', 'call far 1998:0A16'),
    ('seg_0AB9_13.asm', '7B58', 'call 0x78b7'),
    ('seg_0AB9_13.asm', '7B5B', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7B60', 'je 0x7b64'),
    ('seg_0AB9_13.asm', '7B62', 'jmp 0x7b79'),
    ('seg_0AB9_13.asm', '7B64', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_13.asm', '7B68', 'je 0x7b6d'),
    ('seg_0AB9_13.asm', '7B6A', 'jmp 0x7a0d'),
    ('seg_0AB9_13.asm', '7B6D', 'cmp word ptr [0xd0be], 0'),
    ('seg_0AB9_13.asm', '7B72', 'jbe 0x7b79'),
    ('seg_0AB9_13.asm', '7B74', 'sub word ptr [0xd0be], 2'),
    ('seg_0AB9_13.asm', '7B79', 'leave'),
    ('seg_0AB9_13.asm', '7B7A', 'ret'),
    ('seg_0AB9_12.asm', '72BB', 'enter 6, 0'),
    ('seg_0AB9_12.asm', '72BF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '72C2', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_12.asm', '72C7', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_12.asm', '72CB', 'add di, ax'),
    ('seg_0AB9_12.asm', '72CD', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_12.asm', '72D0', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_12.asm', '72D3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '72D6', 'mov al, byte ptr es:[di + 0x13]'),
    ('seg_0AB9_12.asm', '72DA', 'cmp al, 5'),
    ('seg_0AB9_12.asm', '72DC', 'jne 0x72e7'),
    ('seg_0AB9_12.asm', '72DE', 'push es'),
    ('seg_0AB9_12.asm', '72DF', 'push di'),
    ('seg_0AB9_12.asm', '72E0', 'push cs'),
    ('seg_0AB9_12.asm', '72E1', 'call 0x448c'),
    ('seg_0AB9_12.asm', '72E4', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '72E7', 'cmp al, 0xd'),
    ('seg_0AB9_12.asm', '72E9', 'jne 0x72f7'),
    ('seg_0AB9_12.asm', '72EB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '72EE', 'push es'),
    ('seg_0AB9_12.asm', '72EF', 'push di'),
    ('seg_0AB9_12.asm', '72F0', 'push cs'),
    ('seg_0AB9_12.asm', '72F1', 'call 0x4613'),
    ('seg_0AB9_12.asm', '72F4', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '72F7', 'cmp al, 1'),
    ('seg_0AB9_12.asm', '72F9', 'jne 0x7306'),
    ('seg_0AB9_12.asm', '72FB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '72FE', 'push es'),
    ('seg_0AB9_12.asm', '72FF', 'push di'),
    ('seg_0AB9_12.asm', '7300', 'push cs'),
    ('seg_0AB9_12.asm', '7301', 'call 0x561e'),
    ('seg_0AB9_12.asm', '7304', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7306', 'cmp al, 2'),
    ('seg_0AB9_12.asm', '7308', 'jne 0x7315'),
    ('seg_0AB9_12.asm', '730A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '730D', 'push es'),
    ('seg_0AB9_12.asm', '730E', 'push di'),
    ('seg_0AB9_12.asm', '730F', 'push cs'),
    ('seg_0AB9_12.asm', '7310', 'call 0x56ee'),
    ('seg_0AB9_12.asm', '7313', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7315', 'cmp al, 3'),
    ('seg_0AB9_12.asm', '7317', 'jne 0x7324'),
    ('seg_0AB9_12.asm', '7319', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '731C', 'push es'),
    ('seg_0AB9_12.asm', '731D', 'push di'),
    ('seg_0AB9_12.asm', '731E', 'push cs'),
    ('seg_0AB9_12.asm', '731F', 'call 0x5728'),
    ('seg_0AB9_12.asm', '7322', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7324', 'cmp al, 6'),
    ('seg_0AB9_12.asm', '7326', 'jne 0x7333'),
    ('seg_0AB9_12.asm', '7328', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '732B', 'push es'),
    ('seg_0AB9_12.asm', '732C', 'push di'),
    ('seg_0AB9_12.asm', '732D', 'push cs'),
    ('seg_0AB9_12.asm', '732E', 'call 0x4eaa'),
    ('seg_0AB9_12.asm', '7331', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7333', 'cmp al, 7'),
    ('seg_0AB9_12.asm', '7335', 'jne 0x7342'),
    ('seg_0AB9_12.asm', '7337', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '733A', 'push es'),
    ('seg_0AB9_12.asm', '733B', 'push di'),
    ('seg_0AB9_12.asm', '733C', 'push cs'),
    ('seg_0AB9_12.asm', '733D', 'call 0x5bc2'),
    ('seg_0AB9_12.asm', '7340', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7342', 'cmp al, 8'),
    ('seg_0AB9_12.asm', '7344', 'jne 0x7351'),
    ('seg_0AB9_12.asm', '7346', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7349', 'push es'),
    ('seg_0AB9_12.asm', '734A', 'push di'),
    ('seg_0AB9_12.asm', '734B', 'push cs'),
    ('seg_0AB9_12.asm', '734C', 'call 0x5da3'),
    ('seg_0AB9_12.asm', '734F', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7351', 'cmp al, 9'),
    ('seg_0AB9_12.asm', '7353', 'jne 0x7360'),
    ('seg_0AB9_12.asm', '7355', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7358', 'push es'),
    ('seg_0AB9_12.asm', '7359', 'push di'),
    ('seg_0AB9_12.asm', '735A', 'push cs'),
    ('seg_0AB9_12.asm', '735B', 'call 0x5ca1'),
    ('seg_0AB9_12.asm', '735E', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '7360', 'cmp al, 0xa'),
    ('seg_0AB9_12.asm', '7362', 'jne 0x736f'),
    ('seg_0AB9_12.asm', '7364', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7367', 'push es'),
    ('seg_0AB9_12.asm', '7368', 'push di'),
    ('seg_0AB9_12.asm', '7369', 'push cs'),
    ('seg_0AB9_12.asm', '736A', 'call 0x5eb3'),
    ('seg_0AB9_12.asm', '736D', 'jmp 0x737c'),
    ('seg_0AB9_12.asm', '736F', 'cmp al, 0xb'),
    ('seg_0AB9_12.asm', '7371', 'jne 0x737c'),
    ('seg_0AB9_12.asm', '7373', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7376', 'push es'),
    ('seg_0AB9_12.asm', '7377', 'push di'),
    ('seg_0AB9_12.asm', '7378', 'push cs'),
    ('seg_0AB9_12.asm', '7379', 'call 0x60ca'),
    ('seg_0AB9_12.asm', '737C', 'push bp'),
    ('seg_0AB9_12.asm', '737D', 'call 0x70d5'),
    ('seg_0AB9_12.asm', '7380', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7383', 'cmp byte ptr es:[di + 0x10], 5'),
    ('seg_0AB9_12.asm', '7388', 'mov al, 0'),
    ('seg_0AB9_12.asm', '738A', 'jae 0x738d'),
    ('seg_0AB9_12.asm', '738C', 'inc ax'),
    ('seg_0AB9_12.asm', '738D', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '738F', 'add word ptr es:[di + 0x17], ax'),
    ('seg_0AB9_12.asm', '7393', 'cmp byte ptr [0xcf53], 0'),
    ('seg_0AB9_12.asm', '7398', 'je 0x73e2'),
    ('seg_0AB9_12.asm', '739A', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '739E', 'cmp al, byte ptr [0xd0a0]'),
    ('seg_0AB9_12.asm', '73A2', 'jne 0x73e2'),
    ('seg_0AB9_12.asm', '73A4', 'push es'),
    ('seg_0AB9_12.asm', '73A5', 'push di'),
    ('seg_0AB9_12.asm', '73A6', 'push cs'),
    ('seg_0AB9_12.asm', '73A7', 'call 0x1fb6'),
    ('seg_0AB9_12.asm', '73AA', 'or al, al'),
    ('seg_0AB9_12.asm', '73AC', 'je 0x73e2'),
    ('seg_0AB9_12.asm', '73AE', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '73B1', 'cmp byte ptr es:[di + 0x13], 0xc'),
    ('seg_0AB9_12.asm', '73B6', 'je 0x73e2'),
    ('seg_0AB9_12.asm', '73B8', 'mov al, byte ptr [0xcf54]'),
    ('seg_0AB9_12.asm', '73BB', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_12.asm', '73BE', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '73C1', 'cmp al, byte ptr [0xd0a0]'),
    ('seg_0AB9_12.asm', '73C5', 'je 0x73d3'),
    ('seg_0AB9_12.asm', '73C7', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_12.asm', '73CC', 'jne 0x73d3'),
    ('seg_0AB9_12.asm', '73CE', 'push 0x19'),
    ('seg_0AB9_12.asm', '73D0', 'call 0x1de2'),
    ('seg_0AB9_12.asm', '73D3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '73D6', 'push es'),
    ('seg_0AB9_12.asm', '73D7', 'push di'),
    ('seg_0AB9_12.asm', '73D8', 'push cs'),
    ('seg_0AB9_12.asm', '73D9', 'call 0x6f6e'),
    ('seg_0AB9_12.asm', '73DC', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_12.asm', '73DF', 'mov byte ptr [0xcf54], al'),
    ('seg_0AB9_12.asm', '73E2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '73E5', 'push es'),
    ('seg_0AB9_12.asm', '73E6', 'push di'),
    ('seg_0AB9_12.asm', '73E7', 'push cs'),
    ('seg_0AB9_12.asm', '73E8', 'call 0x6e28'),
    ('seg_0AB9_12.asm', '73EB', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_12.asm', '73F0', 'je 0x741f'),
    ('seg_0AB9_12.asm', '73F2', 'mov al, byte ptr [0xd28]'),
    ('seg_0AB9_12.asm', '73F5', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '73F7', 'mov si, ax'),
    ('seg_0AB9_12.asm', '73F9', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '73FB', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '73FD', 'add ax, si'),
    ('seg_0AB9_12.asm', '73FF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7402', 'cmp ax, word ptr es:[di + 0x17]'),
    ('seg_0AB9_12.asm', '7406', 'jae 0x741f'),
    ('seg_0AB9_12.asm', '7408', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_12.asm', '740B', 'cmp byte ptr es:[di + 8], 1'),
    ('seg_0AB9_12.asm', '7410', 'jle 0x7416'),
    ('seg_0AB9_12.asm', '7412', 'dec byte ptr es:[di + 8]'),
    ('seg_0AB9_12.asm', '7416', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7419', 'xor ax, ax'),
    ('seg_0AB9_12.asm', '741B', 'mov word ptr es:[di + 0x17], ax'),
    ('seg_0AB9_12.asm', '741F', 'leave'),
    ('seg_0AB9_12.asm', '7420', 'retf 4'),
    ('seg_0AB9_10.asm', '60CA', 'enter 4, 0'),
    ('seg_0AB9_10.asm', '60CE', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '60D1', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_10.asm', '60D5', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '60D9', 'jne 0x60e2'),
    ('seg_0AB9_10.asm', '60DB', 'push bp'),
    ('seg_0AB9_10.asm', '60DC', 'call 0x5fab'),
    ('seg_0AB9_10.asm', '60DF', 'jmp 0x6301'),
    ('seg_0AB9_10.asm', '60E2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '60E5', 'push es'),
    ('seg_0AB9_10.asm', '60E6', 'push di'),
    ('seg_0AB9_10.asm', '60E7', 'push cs'),
    ('seg_0AB9_10.asm', '60E8', 'call 0x1e4e'),
    ('seg_0AB9_10.asm', '60EB', 'or al, al'),
    ('seg_0AB9_10.asm', '60ED', 'je 0x60f2'),
    ('seg_0AB9_10.asm', '60EF', 'jmp 0x6291'),
    ('seg_0AB9_10.asm', '60F2', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '60F5', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '60F7', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '60FA', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '60FE', 'push ds'),
    ('seg_0AB9_10.asm', '60FF', 'push di'),
    ('seg_0AB9_10.asm', '6100', 'push cs'),
    ('seg_0AB9_10.asm', '6101', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '6104', 'cwde'),
    ('seg_0AB9_10.asm', '6105', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '6107', 'mov al, byte ptr [0xd0a9]'),
    ('seg_0AB9_10.asm', '610A', 'cwde'),
    ('seg_0AB9_10.asm', '610B', 'mul dx'),
    ('seg_0AB9_10.asm', '610D', 'or ax, ax'),
    ('seg_0AB9_10.asm', '610F', 'jg 0x6114'),
    ('seg_0AB9_10.asm', '6111', 'jmp 0x6291'),
    ('seg_0AB9_10.asm', '6114', 'mov al, byte ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '6117', 'cwde'),
    ('seg_0AB9_10.asm', '6118', 'cdq'),
    ('seg_0AB9_10.asm', '6119', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '611B', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '611D', 'mov cx, ax'),
    ('seg_0AB9_10.asm', '611F', 'mov al, byte ptr [0xd0a9]'),
    ('seg_0AB9_10.asm', '6122', 'cwde'),
    ('seg_0AB9_10.asm', '6123', 'cdq'),
    ('seg_0AB9_10.asm', '6124', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '6126', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '6128', 'sub ax, cx'),
    ('seg_0AB9_10.asm', '612A', 'cmp ax, 0xa'),
    ('seg_0AB9_10.asm', '612D', 'jg 0x6132'),
    ('seg_0AB9_10.asm', '612F', 'jmp 0x6291'),
    ('seg_0AB9_10.asm', '6132', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '6135', 'push es'),
    ('seg_0AB9_10.asm', '6136', 'push di'),
    ('seg_0AB9_10.asm', '6137', 'push cs'),
    ('seg_0AB9_10.asm', '6138', 'call 0x1e9f'),
    ('seg_0AB9_10.asm', '613B', 'cmp al, 7'),
    ('seg_0AB9_10.asm', '613D', 'jae 0x6142'),
    ('seg_0AB9_10.asm', '613F', 'jmp 0x6291'),
    ('seg_0AB9_10.asm', '6142', 'cmp al, 0xb'),
    ('seg_0AB9_10.asm', '6144', 'jbe 0x6149'),
    ('seg_0AB9_10.asm', '6146', 'jmp 0x6291'),
    ('seg_0AB9_10.asm', '6149', 'mov al, byte ptr [0xd0a9]'),
    ('seg_0AB9_10.asm', '614C', 'cwde'),
    ('seg_0AB9_10.asm', '614D', 'cdq'),
    ('seg_0AB9_10.asm', '614E', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '6150', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '6152', 'cmp ax, 0x1a'),
    ('seg_0AB9_10.asm', '6155', 'jl 0x615a'),
    ('seg_0AB9_10.asm', '6157', 'jmp 0x61dd'),
    ('seg_0AB9_10.asm', '615A', 'cmp byte ptr [0xd0a8], 0'),
    ('seg_0AB9_10.asm', '615F', 'jle 0x6167'),
    ('seg_0AB9_10.asm', '6161', 'mov byte ptr [bp - 4], 1'),
    ('seg_0AB9_10.asm', '6165', 'jmp 0x616b'),
    ('seg_0AB9_10.asm', '6167', 'mov byte ptr [bp - 4], 0xff'),
    ('seg_0AB9_10.asm', '616B', 'mov al, byte ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '616E', 'cwde'),
    ('seg_0AB9_10.asm', '616F', 'cdq'),
    ('seg_0AB9_10.asm', '6170', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '6172', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '6174', 'cmp ax, 4'),
    ('seg_0AB9_10.asm', '6177', 'jle 0x6190'),
    ('seg_0AB9_10.asm', '6179', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '617C', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '617E', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '6181', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '6185', 'push ds'),
    ('seg_0AB9_10.asm', '6186', 'push di'),
    ('seg_0AB9_10.asm', '6187', 'push cs'),
    ('seg_0AB9_10.asm', '6188', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '618B', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_10.asm', '618E', 'jmp 0x6194'),
    ('seg_0AB9_10.asm', '6190', 'mov byte ptr [bp - 3], 0'),
    ('seg_0AB9_10.asm', '6194', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '6197', 'cwde'),
    ('seg_0AB9_10.asm', '6198', 'shl ax, 1'),
    ('seg_0AB9_10.asm', '619A', 'mov bx, ax'),
    ('seg_0AB9_10.asm', '619C', 'mov al, byte ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '619F', 'cwde'),
    ('seg_0AB9_10.asm', '61A0', 'cdq'),
    ('seg_0AB9_10.asm', '61A1', 'mov cx, 2'),
    ('seg_0AB9_10.asm', '61A4', 'idiv cx'),
    ('seg_0AB9_10.asm', '61A6', 'sub ax, bx'),
    ('seg_0AB9_10.asm', '61A8', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_10.asm', '61AB', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_10.asm', '61AE', 'cwde'),
    ('seg_0AB9_10.asm', '61AF', 'shl ax, 1'),
    ('seg_0AB9_10.asm', '61B1', 'push ax'),
    ('seg_0AB9_10.asm', '61B2', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '61B5', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '61B7', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '61BA', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '61BE', 'push ds'),
    ('seg_0AB9_10.asm', '61BF', 'push di'),
    ('seg_0AB9_10.asm', '61C0', 'push cs'),
    ('seg_0AB9_10.asm', '61C1', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '61C4', 'cwde'),
    ('seg_0AB9_10.asm', '61C5', 'mov si, ax'),
    ('seg_0AB9_10.asm', '61C7', 'shl ax, 1'),
    ('seg_0AB9_10.asm', '61C9', 'shl ax, 1'),
    ('seg_0AB9_10.asm', '61CB', 'add ax, si'),
    ('seg_0AB9_10.asm', '61CD', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '61CF', 'mov al, byte ptr [0xd0a9]'),
    ('seg_0AB9_10.asm', '61D2', 'cwde'),
    ('seg_0AB9_10.asm', '61D3', 'add ax, dx'),
    ('seg_0AB9_10.asm', '61D5', 'pop dx'),
    ('seg_0AB9_10.asm', '61D6', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '61D8', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_10.asm', '61DB', 'jmp 0x6236'),
    ('seg_0AB9_10.asm', '61DD', 'mov byte ptr [bp - 4], 0'),
    ('seg_0AB9_10.asm', '61E1', 'mov byte ptr [bp - 3], 1'),
    ('seg_0AB9_10.asm', '61E5', 'cmp byte ptr [0xd0a8], 0'),
    ('seg_0AB9_10.asm', '61EA', 'mov al, 0'),
    ('seg_0AB9_10.asm', '61EC', 'jge 0x61ef'),
    ('seg_0AB9_10.asm', '61EE', 'inc ax'),
    ('seg_0AB9_10.asm', '61EF', 'cwde'),
    ('seg_0AB9_10.asm', '61F0', 'mov di, ax'),
    ('seg_0AB9_10.asm', '61F2', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_10.asm', '61F6', 'cwde'),
    ('seg_0AB9_10.asm', '61F7', 'mov si, ax'),
    ('seg_0AB9_10.asm', '61F9', 'shl ax, 1'),
    ('seg_0AB9_10.asm', '61FB', 'add ax, si'),
    ('seg_0AB9_10.asm', '61FD', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '61FF', 'mov al, byte ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '6202', 'cwde'),
    ('seg_0AB9_10.asm', '6203', 'add ax, dx'),
    ('seg_0AB9_10.asm', '6205', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_10.asm', '6208', 'cmp byte ptr [0xd0a9], 0'),
    ('seg_0AB9_10.asm', '620D', 'mov al, 0'),
    ('seg_0AB9_10.asm', '620F', 'jge 0x6212'),
    ('seg_0AB9_10.asm', '6211', 'inc ax'),
    ('seg_0AB9_10.asm', '6212', 'cwde'),
    ('seg_0AB9_10.asm', '6213', 'mov di, ax'),
    ('seg_0AB9_10.asm', '6215', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_10.asm', '6219', 'cwde'),
    ('seg_0AB9_10.asm', '621A', 'mov bx, ax'),
    ('seg_0AB9_10.asm', '621C', 'mov al, byte ptr [0xd0a9]'),
    ('seg_0AB9_10.asm', '621F', 'cwde'),
    ('seg_0AB9_10.asm', '6220', 'cdq'),
    ('seg_0AB9_10.asm', '6221', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '6223', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '6225', 'add ax, 0xffe6'),
    ('seg_0AB9_10.asm', '6228', 'cdq'),
    ('seg_0AB9_10.asm', '6229', 'mov cx, 2'),
    ('seg_0AB9_10.asm', '622C', 'idiv cx'),
    ('seg_0AB9_10.asm', '622E', 'add ax, 0x1c'),
    ('seg_0AB9_10.asm', '6231', 'mul bx'),
    ('seg_0AB9_10.asm', '6233', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_10.asm', '6236', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '6239', 'push es'),
    ('seg_0AB9_10.asm', '623A', 'push di'),
    ('seg_0AB9_10.asm', '623B', 'push cs'),
    ('seg_0AB9_10.asm', '623C', 'call 0x1e9f'),
    ('seg_0AB9_10.asm', '623F', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '6241', 'sub ax, 7'),
    ('seg_0AB9_10.asm', '6244', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '6246', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_10.asm', '6249', 'cwde'),
    ('seg_0AB9_10.asm', '624A', 'mul dx'),
    ('seg_0AB9_10.asm', '624C', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '624E', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_10.asm', '6251', 'cwde'),
    ('seg_0AB9_10.asm', '6252', 'add ax, dx'),
    ('seg_0AB9_10.asm', '6254', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '6257', 'mov byte ptr es:[di + 9], al'),
    ('seg_0AB9_10.asm', '625B', 'push es'),
    ('seg_0AB9_10.asm', '625C', 'push di'),
    ('seg_0AB9_10.asm', '625D', 'push cs'),
    ('seg_0AB9_10.asm', '625E', 'call 0x1e9f'),
    ('seg_0AB9_10.asm', '6261', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '6263', 'sub ax, 7'),
    ('seg_0AB9_10.asm', '6266', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '6268', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '626B', 'cwde'),
    ('seg_0AB9_10.asm', '626C', 'mul dx'),
    ('seg_0AB9_10.asm', '626E', 'mov dx, ax'),
    ('seg_0AB9_10.asm', '6270', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_10.asm', '6273', 'cwde'),
    ('seg_0AB9_10.asm', '6274', 'add ax, dx'),
    ('seg_0AB9_10.asm', '6276', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '6279', 'mov byte ptr es:[di + 8], al'),
    ('seg_0AB9_10.asm', '627D', 'push es'),
    ('seg_0AB9_10.asm', '627E', 'push di'),
    ('seg_0AB9_10.asm', '627F', 'push cs'),
    ('seg_0AB9_10.asm', '6280', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '6283', 'or al, al'),
    ('seg_0AB9_10.asm', '6285', 'je 0x628f'),
    ('seg_0AB9_10.asm', '6287', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '628A', 'mov byte ptr es:[di + 0x13], 0'),
    ('seg_0AB9_10.asm', '628F', 'jmp 0x6301'),
    ('seg_0AB9_10.asm', '6291', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '6294', 'push es'),
    ('seg_0AB9_10.asm', '6295', 'push di'),
    ('seg_0AB9_10.asm', '6296', 'push cs'),
    ('seg_0AB9_10.asm', '6297', 'call 0x3977'),
    ('seg_0AB9_10.asm', '629A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '629D', 'push es'),
    ('seg_0AB9_10.asm', '629E', 'push di'),
    ('seg_0AB9_10.asm', '629F', 'push cs'),
    ('seg_0AB9_10.asm', '62A0', 'call 0x1e4e'),
    ('seg_0AB9_10.asm', '62A3', 'or al, al'),
    ('seg_0AB9_10.asm', '62A5', 'jne 0x6301'),
    ('seg_0AB9_10.asm', '62A7', 'mov al, byte ptr [0xd0a9]'),
    ('seg_0AB9_10.asm', '62AA', 'cwde'),
    ('seg_0AB9_10.asm', '62AB', 'cdq'),
    ('seg_0AB9_10.asm', '62AC', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '62AE', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '62B0', 'mov cx, ax'),
    ('seg_0AB9_10.asm', '62B2', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '62B5', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_10.asm', '62B9', 'cwde'),
    ('seg_0AB9_10.asm', '62BA', 'cdq'),
    ('seg_0AB9_10.asm', '62BB', 'xor ax, dx'),
    ('seg_0AB9_10.asm', '62BD', 'sub ax, dx'),
    ('seg_0AB9_10.asm', '62BF', 'sub ax, cx'),
    ('seg_0AB9_10.asm', '62C1', 'cmp ax, 4'),
    ('seg_0AB9_10.asm', '62C4', 'jge 0x62e1'),
    ('seg_0AB9_10.asm', '62C6', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_10.asm', '62C9', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '62CB', 'imul di, ax, 0x19'),
    ('seg_0AB9_10.asm', '62CE', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '62D2', 'push ds'),
    ('seg_0AB9_10.asm', '62D3', 'push di'),
    ('seg_0AB9_10.asm', '62D4', 'push cs'),
    ('seg_0AB9_10.asm', '62D5', 'call 0x1ecc'),
    ('seg_0AB9_10.asm', '62D8', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '62DB', 'add byte ptr es:[di + 9], al'),
    ('seg_0AB9_10.asm', '62DF', 'jmp 0x62a7'),
    ('seg_0AB9_10.asm', '62E1', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '62E4', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_10.asm', '62E8', 'cmp al, byte ptr [0xd0a8]'),
    ('seg_0AB9_10.asm', '62EC', 'jne 0x6301'),
    ('seg_0AB9_10.asm', '62EE', 'call far 24BC:0D3F'),
    ('seg_0AB9_10.asm', '62F3', 'cwde'),
    ('seg_0AB9_10.asm', '62F4', 'mov di, ax'),
    ('seg_0AB9_10.asm', '62F6', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_10.asm', '62FA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_10.asm', '62FD', 'add byte ptr es:[di + 8], al'),
    ('seg_0AB9_10.asm', '6301', 'leave'),
    ('seg_0AB9_10.asm', '6302', 'retf 4'),
    ('seg_0AB9_03.asm', '1F09', 'retf 4'),
    ('seg_0AB9_12.asm', '7597', 'retf 4'),
    ('seg_0AB9_04.asm', '2303', 'ret'),
    ('seg_0AB9_03.asm', '1CEB', 'ret'),
    ('seg_0AB9_04.asm', '1FD0', 'retf 4'),
    ('seg_0AB9_04.asm', '20C2', 'retf 6'),
    ('seg_0AB9_08.asm', '474A', 'ret'),
    ('seg_0AB9_08.asm', '4E59', 'retf 4'),
    ('seg_0AB9_03.asm', '1CB8', 'retf 4'),
    ('seg_0AB9_13.asm', '7A01', 'ret'),
    ('seg_0AB9_13.asm', '79EC', 'ret'),
    ('seg_1998_02.asm', '0B3C', 'retf 4'),
    ('seg_0AB9_07.asm', '4610', 'retf 4'),
    ('seg_0AB9_07.asm', '4662', 'retf 4'),
    ('seg_0AB9_09.asm', '56EB', 'retf 4'),
    ('seg_0AB9_09.asm', '5725', 'retf 4'),
    ('seg_0AB9_09.asm', '577C', 'retf 4'),
    ('seg_0AB9_08.asm', '4F92', 'retf 4'),
    ('seg_0AB9_10.asm', '5C45', 'retf 4'),
    ('seg_0AB9_10.asm', '5E06', 'retf 4'),
    ('seg_0AB9_10.asm', '5CC1', 'retf 4'),
    ('seg_0AB9_10.asm', '5FA8', 'retf 4'),
    ('seg_0AB9_12.asm', '72B8', 'ret 2'),
    ('seg_0AB9_03.asm', '1E11', 'ret 2'),
    ('seg_0AB9_12.asm', '6F95', 'retf 4'),
    ('seg_0AB9_12.asm', '6F6B', 'retf 4'),
    ('seg_0AB9_10.asm', '60C7', 'ret 2'),
    ('seg_0AB9_03.asm', '1E6E', 'retf 4'),
    ('seg_0AB9_03.asm', '1EC9', 'retf 4'),
    ('seg_0AB9_03.asm', '1FB3', 'retf 4'),
    ('seg_0AB9_06.asm', '3B1E', 'retf 4'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
]
FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
RECS = 0xCCEF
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


def rec(i):
    return RECS + 25 * i


def random_case(rng):
    """(routine, args, regions, rows15, bank, rets, effects)."""
    name = rng.choice(NAMES)
    regions = {lo: bytearray(ORACLE.REGIONS[lo]) for lo in ORACLE.REGIONS}

    def put(a, v):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v & 0xFF

    def putw(a, v):
        put(a, v)
        put(a + 1, v >> 8)
    for i in range(23):                                    # the 22 records and the empty one: kind, counters, row index (a row of the table below)
        base = rec(i)
        put(base + 0x13, rng.choice([0, 1, 2, 3, 5, 6, 7, 8, 9, 0xA, 0xB, 0xB, 0xC, 0xD, 4, rng.randrange(256)]))
        put(base + 7, rng.choice([0, 1, 2, 5, 7, rng.randrange(0, 23)]))
        put(base + 8, rng.choice([0, 1, 0x7F, 0x80, 0xFF, rng.randrange(256)]))
        put(base + 9, rng.choice([0, 1, 0x7F, 0x80, 0xFF, rng.randrange(256)]))
        put(base + 0x10, rng.choice([0, 4, 5, 6]))
        putw(base + 0xE, rng.randrange(0, 40))
        putw(base + 0x17, rng.choice([0, 1, 5, 6, 20, 21, 25, 26, 0xFFFF, rng.randrange(65536)]))
    for a, choices in ((0xD09F, [0, 1, 2, 5, 7]), (0xD0A0, [0, 1, 2, 5, 7]), (0xD0A8, [0, 1, 3, 4, 5, 0x10, 0x19, 0x1A, 0x80, 0xE0, 0xFB, 0xFF, rng.randrange(256)]),
                       (0xD0A9, [0, 1, 4, 0x0A, 0x0B, 0x0C, 0x19, 0x1A, 0x1B, 0x30, 0x80, 0xE6, 0xFF, rng.randrange(256)]), (0xD0B8, [0, 1, 1]), (0xD0BB, [0, 1, 2, 4, 5, 9]),
                       (0xCF53, [0, 1, 1, 1]), (0xCF54, [0, 0, 1]), (0xCF47, [0, 0x80, 1, 0xFF]), (0xD074, [0, 0, 0, 1])):
        put(a, rng.choice(choices))
    putw(0xCF51, rng.choice([0, 1, 5, 6, 0x100, 0x1FF, rng.randrange(0x300)]))
    putw(0xD0BE, rng.choice([0, 1, 2, 3, 0x50]))
    put(0xD28, rng.choice([0, 1, 2, 3, 4, 255]))
    for i in range(1, 23):
        put(0xB17 + i, rng.randrange(0, 23))
    for k in range(2):
        put(0xD56 + k, rng.randrange(0, 23))
    for k in range(1, 45):
        put(0xB2D + k, rng.choice([0, 1, 2, 5, rng.randrange(256)]))
    rows15 = bytes(rng.choice([0, 1, 2, 5, 0xFF, 0x80]) for _ in range(ORACLE.TABLE_SIZE))
    ah = lambda: 256 * rng.randrange(256)
    rets = {k: [rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) + ah() for _ in range(40)] for k in STUB_NAMES}
    for k in ('1ECC',):
        rets[k] = [rng.choice([1, 2, 3, 0x7F, 0x80, 0xFF, 5, 0xFE]) + ah() for _ in range(40)]
    rets['1E9F'] = [rng.choice([0, 6, 7, 8, 9, 0xA, 0xB, 0xC, rng.randrange(256)]) + ah() for _ in range(40)]
    rets['1E4E'] = [rng.choice([0, 0, 1]) + ah() for _ in range(40)]
    rets['0D3F'] = [rng.choice([0, 1, 0x100, 0x101]) for _ in range(40)]
    rets['1CD6'] = [rng.choice([0, 1, 0x100]) for _ in range(40)]
    effects = {}
    if rng.random() < 0.4:
        effects['4DFF'] = [[(0xCF53, 0)] if rng.random() < 0.3 else [] for _ in range(10)]
    if rng.random() < 0.3:
        effects['78B7'] = [[(0xD074, 1)] if rng.random() < 0.4 else [] for _ in range(10)]
    if rng.random() < 0.3:
        effects['6F6E'] = [[(0xCF54, rng.randrange(0, 2))] for _ in range(6)]
    p = rec(rng.randrange(1, 23))
    args = [DS, p] if name != '7A02' else []
    return name, args, {lo: bytes(raw) for lo, raw in regions.items()}, rows15, bytes(ORACLE.BANK_SIZE), rets, effects


SCENE = []


def machine(name, args, regions, rows15, bank, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rows15, bank, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls'] or not want['balanced']


CALL_LIMIT = 20000      # a wrong rule that loops forever (a mutant) is stopped here, not by the memory of the machine: the right rule makes a few hundred calls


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
    """The rule (`model`) against the machine code: every data window, the rows, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, rows15, bank, rets, effects in cases:
        want = machine(name, args, regions, rows15, bank, rets, effects)
        try:
            got = model.rule(name, args, regions, rows15, bank, rets, effects)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
BASE = {0xD09F: 3, 0xD0A0: 5, 0xD0A1: 7, 0xD56: 5, 0xD57: 6}


def W(b=None, w=None, kinds=None):
    """The data windows: the records' row indexes 0 ... 39 (the record i names the row i), the order of the players 1 .. 22 (the player i), and the given bytes / words."""
    base = {**BASE, **{0xB17 + i: i for i in range(1, 23)}, **{rec(i) + 0x13: 0 for i in range(23)}, **(kinds or {})}
    return state({**base, **(b or {})}, {**{rec(i) + 0xE: i for i in range(0, 40)}, **(w or {})})


def N(claim, name, args=(), regions=None, rows15=bytes(0x400), bank=bytes(16), rets=NO, effects=NO):
    return (claim, name, list(args), W() if regions is None else regions, rows15, bank, rets, effects)


def P(p):
    return [DS, p]


def mv(**kw):
    """The regions of a 60CA call: the actor 5 (the record at CCEF + 125) with the given bytes (d8, d9, p7, p8, p9, kind), the ball carrier 3."""
    b = {0xD0A8: kw.get('d8', 0), 0xD0A9: kw.get('d9', 0), rec(5) + 7: kw.get('p7', 2), rec(5) + 8: kw.get('p8', 0), rec(5) + 9: kw.get('p9', 0), rec(5) + 0x13: 0xB, 0xD09F: 3}
    b.update(kw.get('b', {}))
    return W(b=b)


NAMED = [   # (claim, routine, args, regions, rows15, bank, rets, effects)
    N('60CA: the player who is the ball carrier hands over to 5FAB with the frame and does nothing else', '60CA', P(rec(5)), mv(p7=3)),
    N('60CA: not the carrier, 1E4E false, the carrier\'s speed 3 times |D0A9| 30 over |D0A8| 4 and the reach 8: the move is taken to a point (kind 0 -> kept)', '60CA', P(rec(5)),
      mv(d8=4, d9=30), rets={'1ECC': [3, 3, 3], '1E9F': [8, 8, 8], '1F99': [0]}),
    N('60CA: the move reaching the ball (1F99) sets the kind to 0', '60CA', P(rec(5)), mv(d8=4, d9=30), rets={'1ECC': [3, 3, 3], '1E9F': [8, 8, 8], '1F99': [1]}),
    N('60CA: |D0A8| of 5 or more takes the carrier\'s speed again (a second 1ECC before the third)', '60CA', P(rec(5)), mv(d8=5, d9=30), rets={'1ECC': [3, 2, 4, 5], '1E9F': [9, 10], '1F99': [0]}),
    N('60CA: |D0A9| of 0x1A or more: the table row (A338) decides, no 1ECC after the first', '60CA', P(rec(5)), mv(d8=3, d9=0x1C), rets={'1ECC': [3, 3], '1E9F': [8, 9], '1F99': [0]}),
    N('60CA: a reach of 6 refuses the move: 3977(p), the turns of the loop, then the table step', '60CA', P(rec(5)), mv(d8=4, d9=30, p8=4, p9=26), rets={'1ECC': [3] * 60, '1E9F': [6], '0D3F': [1]}),
    N('60CA: a reach of 0xC refuses the move', '60CA', P(rec(5)), mv(d8=4, d9=30), rets={'1ECC': [3] * 60, '1E9F': [0xC], '0D3F': [0]}),
    N('60CA: |D0A9| - |D0A8| not above 10 refuses the move', '60CA', P(rec(5)), mv(d8=20, d9=30), rets={'1ECC': [3] * 60, '1E9F': [8, 8]}),
    N('60CA: a product of the speed and D0A9 that is not above 0 (a negative D0A9) refuses the move', '60CA', P(rec(5)), mv(d8=4, d9=0xE2), rets={'1ECC': [3] * 60, '1E9F': [8, 8]}),
    N('60CA: 1E4E true at the start refuses the move and, after 3977, stops at the second 1E4E', '60CA', P(rec(5)), mv(d8=4, d9=30), rets={'1E4E': [1, 1]}),
    N('60CA: the byte +9 grows by the carrier\'s speed until it is 4 or more over |D0A9|', '60CA', P(rec(5)), mv(d8=4, d9=30, p9=10), rets={'1E4E': [1, 0], '1ECC': [4, 4, 4, 4, 4, 4]}),
    N('60CA: the byte +8 equal to D0A8 takes the step 0D3F names', '60CA', P(rec(5)), mv(d8=4, d9=30, p8=4, p9=40), rets={'1E4E': [1, 0], '0D3F': [1]}),
    N('72BB: kind 5 calls 448C, kind 0xD 4613, 1 561E, 2 56EE, 3 5728, 6 4EAA, 7 5BC2, 8 5DA3, 9 5CA1, 0xA 5EB3 (each once, with the record)', '72BB', P(rec(5)), W(kinds={rec(5) + 0x13: 5})),
    N('72BB: kind 0xB runs 60CA with the frame 16 below its own', '72BB', P(rec(5)), W(b={rec(5) + 0x13: 0xB, rec(5) + 7: 3, 0xD09F: 3})),
    N('72BB: a kind with no routine (0, 4, 0xC, 0xE) calls none', '72BB', P(rec(5)), W(kinds={rec(5) + 0x13: 4})),
    N('72BB: the counter +17 rises by 1 while the byte +16 is below 5 (and not otherwise)', '72BB', P(rec(5)), W(b={rec(5) + 0x10: 4})),
    N('72BB: the counter +17 stays when the byte +16 is 5', '72BB', P(rec(5)), W(b={rec(5) + 0x10: 5})),
    N('72BB: the player D0A0 with the play on, 1FB6 true and not kind 0xC: 6F6E, with 1DE2(0x19) when the carrier is not D0A0 and CF54 is 0, and CF54 restored', '72BB', P(rec(5)),
      W(b={0xCF53: 1, rec(5) + 7: 5, 0xD0A0: 5, 0xD09F: 3, 0xCF54: 0}), rets={'1FB6': [1]}, effects={'6F6E': [[(0xCF54, 1)]]}),
    N('72BB: the same with CF54 set: no 1DE2', '72BB', P(rec(5)), W(b={0xCF53: 1, rec(5) + 7: 5, 0xD0A0: 5, 0xD09F: 3, 0xCF54: 1}), rets={'1FB6': [1]}),
    N('72BB: the kind 0xC is left out of that', '72BB', P(rec(5)), W(b={0xCF53: 1, rec(5) + 7: 5, 0xD0A0: 5, 0xCF54: 0, rec(5) + 0x13: 0xC}), rets={'1FB6': [1]}),
    N('72BB: with D0B8 set and the counter above 5 D28: the row byte +8 (above 1) falls by 1 and the counter is cleared', '72BB', P(rec(5)),
      W(b={0xD0B8: 1, 0xD28: 2, rec(5) + 0x10: 9}, w={rec(5) + 0x17: 11, rec(5) + 0xE: 3}), rows15=bytes([0] * 53 + [2] + [0] * 100)),
    N('72BB: a row byte +8 of 1 stays (only above 1 falls)', '72BB', P(rec(5)), W(b={0xD0B8: 1, 0xD28: 2, rec(5) + 0x10: 9}, w={rec(5) + 0x17: 11, rec(5) + 0xE: 3}), rows15=bytes([0] * 53 + [1] + [0] * 100)),
    N('72BB: the counter just at 5 D28 is not above it: nothing is cleared', '72BB', P(rec(5)), W(b={0xD0B8: 1, 0xD28: 2, rec(5) + 0x10: 5}, w={rec(5) + 0x17: 10, rec(5) + 0xE: 3}), rows15=bytes([0] * 53 + [2] + [0] * 100)),
    N('7A02: with CF53 clear only the tail runs for each of the 22 players: 1CA1 (and 72BB when it is false), 79ED, 0A16, 78B7; D0BE falls by 2 at the end', '7A02', regions=W(w={0xD0BE: 0x50})),
    N('7A02: the tail with 1CA1 false runs 72BB for the player named in the order', '7A02', regions=W(w={0xD0BE: 3}), rets={'1CA1': [0, 1] * 11}),
    N('7A02: with the play on (CF53) a player at or below CF51 gets the full turn: 7423, 21D7, 1CD6, the record of the order D56[...], 46D4 and the 4DFF of the 22', '7A02',
      regions=W(b={0xCF53: 1, 0xB2D + 1: 0}, w={0xCF51: 5, 0xD0BE: 2}), rets={'1CD6': [0, 1] * 11}),
    N('7A02: a player above CF51 skips the turn and runs only the tail', '7A02', regions=W(b={0xCF53: 1, 0xB2D + 1: 9}, w={0xCF51: 5})),
    N('7A02: D74 set ends after the first player (no D0BE fall)', '7A02', regions=W(b={0xD074: 1}, w={0xD0BE: 9})),
    N('7A02: CF47 counts the carrier: D1C4 or D1C6 rises by 1 by whether 1ECC equals the step table', '7A02', regions=W(b={0xCF53: 1, 0xCF47: 1, 0xB2D + 1: 0}, w={0xCF51: 5}), rets={'1ECC': [1, 0xFF] * 12}),
    N('7A02: with CF54 set and D0BB 1 ... 4 the first row of the table is used', '7A02', regions=W(b={0xCF53: 1, 0xCF54: 1, 0xD0BB: 2, 0xB2D + 1: 0, 0xB2D + 0x17: 9}, w={0xCF51: 5})),
    N('7A02: with CF54 set and D0BB outside 1 ... 4 the second row (+0x16) is used', '7A02', regions=W(b={0xCF53: 1, 0xCF54: 1, 0xD0BB: 9, 0xB2D + 1: 9, 0xB2D + 0x17: 0}, w={0xCF51: 5})),
    N('7A02: in the phases 1 ... 4 the order\'s record moves (72BB) when 1FB6 is false and its byte is not CF46, or 207F is true', '7A02',
      regions=W(b={0xCF53: 1, 0xD0BB: 3, 0xB2D + 1: 0}, w={0xCF51: 5, 0xCF46: 7}), rets={'1FB6': [0] * 20, '207F': [1] * 20}),
    N('7A02: 4DFF stops being called once it clears CF53, the 22 turns of the inner loop go on', '7A02', regions=W(b={0xCF53: 1, 0xB2D + 1: 0}, w={0xCF51: 5}), effects={'4DFF': [[(0xCF53, 0)]]}),
    N('7A02: 46D4 true skips the 4DFF loop', '7A02', regions=W(b={0xCF53: 1, 0xB2D + 1: 0}, w={0xCF51: 5}), rets={'46D4': [1] * 22}),
]


def B(name, args=(), regions=None, rows15=bytes(0x400), bank=bytes(16), rets=NO, effects=NO):
    return N('b', name, args, regions, rows15, bank, rets, effects)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for d8 in (0, 1, 3, 4, 5, 0x10, 0x80, 0xFB, 0xFF):
        for d9 in (0, 1, 0x0A, 0x0B, 0x0C, 0x19, 0x1A, 0x1B, 0x30, 0x80, 0xE6, 0xFF):
            for speed in (0, 1, 0x7F, 0x80, 0xFF):
                for reach in (6, 7, 0xB, 0xC):
                    for stop in (0, 1):
                        cases.append(B('60CA', P(rec(5)), mv(d8=d8, d9=d9, p8=d8, p9=d9), rets={'1ECC': [speed, 1, 1, 1, 1, 1, 1, 1], '1E9F': [reach, 8, 10], '1E4E': [stop, 0], '1F99': [1], '0D3F': [1]}))
    for d8, d9 in ((4, 14), (4, 15), (4, 16), (0x14, 0x1E), (0x13, 0x1E), (0x15, 0x1E), (0, 10), (0, 11), (0, 12), (1, 11), (1, 12), (0xFC, 14), (0xFC, 15), (0xFC, 16)):
        for speed in (1, 0xFF):
            cases.append(B('60CA', P(rec(5)), mv(d8=d8, d9=d9 if speed == 1 else (-d9) & 0xFF), rets={'1ECC': [speed, 2, 2, 2], '1E9F': [8, 8, 10], '1F99': [0]}))
    for p9 in (0, 5, 0x1A, 0x1C, 0x1E, 0x7F, 0x80, 0xE0, 0xFF):
        for d9 in (0, 0x1A, 0xE6, 0x80):
            for inc in (1, 3, 0x80, 0xFF):
                for p8 in (0, 4):
                    cases.append(B('60CA', P(rec(5)), mv(d8=4, d9=d9, p8=p8, p9=p9), rets={'1E4E': [1, 0], '1ECC': [inc] * 80, '0D3F': [p8 & 1, 1]}))
    for kind in range(0, 16):
        for cf53 in (0, 1):
            for fb in (0, 1):
                cases.append(B('72BB', P(rec(5)), W(b={rec(5) + 0x13: kind, 0xCF53: cf53, rec(5) + 7: 5, 0xD0A0: 5, 0xD09F: 3}), rets={'1FB6': [fb]}))
    for c17 in (0, 9, 10, 11):
        for d28 in (0, 2, 3):
            for d0b8 in (0, 1):
                for row in (0, 1, 2, 0x80, 0xFF):
                    cases.append(B('72BB', P(rec(5)), W(b={0xD0B8: d0b8, 0xD28: d28, rec(5) + 0x10: 5}, w={rec(5) + 0x17: c17, rec(5) + 0xE: 3}), rows15=bytes([0] * 53 + [row] + [0] * 100)))
    for b10 in (0, 4, 5, 6):
        for c17 in (0, 0xFFFF):
            cases.append(B('72BB', P(rec(5)), W(b={rec(5) + 0x10: b10}, w={rec(5) + 0x17: c17})))
    for cf51 in (0, 1, 4, 5, 6, 0x100):
        for t in (0, 4, 5, 6, 0xFF):
            for cf54 in (0, 1):
                for d0bb in (0, 1, 4, 5):
                    cases.append(B('7A02', regions=W(b={0xCF53: 1, 0xCF54: cf54, 0xD0BB: d0bb, 0xB2D + 1: t, 0xB2D + 0x17: 3}, w={0xCF51: cf51, 0xD0BE: 0}), rets={'46D4': [1] * 22}))
    for cf47 in (0, 1, 0x80, 0xFF):
        for first in (0, 1, 0xFF, 0x100, 0x101):
            cases.append(B('7A02', regions=W(b={0xCF53: 1, 0xCF47: cf47, 0xB2D + 1: 0}, w={0xCF51: 9}), rets={'1ECC': [first] * 3, '46D4': [1] * 22}))
    for d0be in (0, 1, 2, 3, 0x50):
        for d074 in (0, 1):
            cases.append(B('7A02', regions=W(b={0xD074: d074}, w={0xD0BE: d0be})))
    for slot in (0, 0x100, 1, 0x101):
        for lo in (1, 7, 8):
            cases.append(B('7A02', regions=W(b={0xCF53: 1, 0xD0BB: 2, 0xB2D + 1: 0, rec(6) + 0: lo, rec(7) + 0: lo}, w={0xCF51: 5, 0xCF46: 7}), rets={'1CD6': [slot] * 22, '1FB6': [0] * 22, '207F': [0, 1] * 11, '46D4': [1] * 22}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, rows15, bank, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, rows15, bank, rets, effects)
        got = model.rule(name, args, regions, rows15, bank, rets, effects)
        if differs(want, got, name, model):
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rows15, bank, rets, effects in NAMED:
        out = machine(name, args, regions, rows15, bank, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T287', 'what': 'the effects of the routines 0AB9:7A02, 72BB and 60CA run as machine code from the listing bytes (the calls to the stubbed routines, digests of the rows and the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]}, the routine gives {new["calls"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T287 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
