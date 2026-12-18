#!/usr/bin/env python3
"""T281: six routines of the match engine's penalty shoot-out and its screens (`0AB9:7E73`, `7EBE`, `88DA`, `8256`, `8354`, `95D1`): the listing they are run from, the rule against the machine code,
the record.

    python3 runs/T281/check.py --check       the listing (digests of the routines, every instruction of the six and of the swap `24BC:0203`, the `ret` of the stubbed callees), the rule against the
                                             machine code on the named calls and on seeded random states (the parent's frame, the rows, the data windows, the calls to the routines outside the batch, the stack)
    python3 runs/T281/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't281_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '7E73'): ('seg_0AB9_13.asm', '2980b5946aeeae1f44a02c64b42fe8477f792f4d7722fde386ae322a9e006ddc', 27),
    ('0AB9', '7EBE'): ('seg_0AB9_13.asm', 'a84d9eced4e5440946292de369bbd011581bcab02b5c69691a1aeaf4ab06e2df', 23),
    ('0AB9', '88DA'): ('seg_0AB9_14.asm', '69ab0d76272879873e9471bad420a0b9945cd438284200942cceef5d03cd6cdb', 60),
    ('0AB9', '8256'): ('seg_0AB9_13.asm', '0b93e52ebfd7eeec252c3e1916de2f47ab89c7c76f10b56fd99b15014d12bfb1', 110),
    ('0AB9', '8354'): ('seg_0AB9_14.asm', 'e14b318240493b77ab3e6b75cd9140a3aa840ee101b66324a2e40c21489698ba', 84),
    ('0AB9', '95D1'): ('seg_0AB9_15.asm', '7bafeaa1bf95e7b957e23ef843e7732319a13944382c59badaf0beae67e6df02', 64),
    ('24BC', '0203'): ('seg_24BC_01.asm', '1dcdffc96c9558704fe1a9a668a38237d25b99bb6ebbceda6302bec7cd5063da', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of the six routines and of the swap, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_13.asm', '7E73', 'push bp'),
    ('seg_0AB9_13.asm', '7E74', 'mov bp, sp'),
    ('seg_0AB9_13.asm', '7E76', 'mov word ptr [0xd0ae], 0x1f'),
    ('seg_0AB9_13.asm', '7E7C', 'mov word ptr [0xd0b2], 0x59'),
    ('seg_0AB9_13.asm', '7E82', 'mov byte ptr [0xd0b9], 0'),
    ('seg_0AB9_13.asm', '7E87', 'mov byte ptr [0xd0ac], 0xf'),
    ('seg_0AB9_13.asm', '7E8C', 'xor ax, ax'),
    ('seg_0AB9_13.asm', '7E8E', 'mov word ptr [0xd0b0], ax'),
    ('seg_0AB9_13.asm', '7E91', 'push 0x3e'),
    ('seg_0AB9_13.asm', '7E93', 'call 0x1e14'),
    ('seg_0AB9_13.asm', '7E96', 'mov byte ptr [0xd0ba], 1'),
    ('seg_0AB9_13.asm', '7E9B', 'cmp byte ptr [0xd1cb], 0'),
    ('seg_0AB9_13.asm', '7EA0', 'je 0x7ea7'),
    ('seg_0AB9_13.asm', '7EA2', 'push 1'),
    ('seg_0AB9_13.asm', '7EA4', 'call 0xd5d6'),
    ('seg_0AB9_13.asm', '7EA7', 'mov al, byte ptr [0xd0ad]'),
    ('seg_0AB9_13.asm', '7EAA', 'cwde'),
    ('seg_0AB9_13.asm', '7EAB', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7EAD', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7EB1', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7EB3', 'add ax, 0xa'),
    ('seg_0AB9_13.asm', '7EB6', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_13.asm', '7EB9', 'call 0x7c3f'),
    ('seg_0AB9_13.asm', '7EBC', 'leave'),
    ('seg_0AB9_13.asm', '7EBD', 'ret'),
    ('seg_0AB9_13.asm', '7EBE', 'push bp'),
    ('seg_0AB9_13.asm', '7EBF', 'mov bp, sp'),
    ('seg_0AB9_13.asm', '7EC1', 'mov byte ptr [0xd0ba], 1'),
    ('seg_0AB9_13.asm', '7EC6', 'cmp byte ptr [0xd1cb], 0'),
    ('seg_0AB9_13.asm', '7ECB', 'je 0x7ed2'),
    ('seg_0AB9_13.asm', '7ECD', 'push 1'),
    ('seg_0AB9_13.asm', '7ECF', 'call 0xd5d6'),
    ('seg_0AB9_13.asm', '7ED2', 'cmp byte ptr [0xd0ad], 0'),
    ('seg_0AB9_13.asm', '7ED7', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7ED9', 'jne 0x7edc'),
    ('seg_0AB9_13.asm', '7EDB', 'inc ax'),
    ('seg_0AB9_13.asm', '7EDC', 'cwde'),
    ('seg_0AB9_13.asm', '7EDD', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7EDF', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7EE3', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7EE5', 'add ax, 0xa'),
    ('seg_0AB9_13.asm', '7EE8', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_13.asm', '7EEB', 'call 0x7c3f'),
    ('seg_0AB9_13.asm', '7EEE', 'leave'),
    ('seg_0AB9_13.asm', '7EEF', 'ret'),
    ('seg_0AB9_14.asm', '88DA', 'push bp'),
    ('seg_0AB9_14.asm', '88DB', 'mov bp, sp'),
    ('seg_0AB9_14.asm', '88DD', 'mov di, word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '88E1', 'mov si, di'),
    ('seg_0AB9_14.asm', '88E3', 'shl di, 1'),
    ('seg_0AB9_14.asm', '88E5', 'add di, si'),
    ('seg_0AB9_14.asm', '88E7', 'mov al, byte ptr [di - 0x256d]'),
    ('seg_0AB9_14.asm', '88EB', 'mov byte ptr [0xd0c9], al'),
    ('seg_0AB9_14.asm', '88EE', 'mov di, word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '88F2', 'mov si, di'),
    ('seg_0AB9_14.asm', '88F4', 'shl di, 1'),
    ('seg_0AB9_14.asm', '88F6', 'add di, si'),
    ('seg_0AB9_14.asm', '88F8', 'mov al, byte ptr [di - 0x256b]'),
    ('seg_0AB9_14.asm', '88FC', 'mov byte ptr [0xd0cb], al'),
    ('seg_0AB9_14.asm', '88FF', 'mov di, word ptr [0xd6e4]'),
    ('seg_0AB9_14.asm', '8903', 'mov si, di'),
    ('seg_0AB9_14.asm', '8905', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8907', 'add di, si'),
    ('seg_0AB9_14.asm', '8909', 'mov al, byte ptr [di - 0x256d]'),
    ('seg_0AB9_14.asm', '890D', 'mov byte ptr [0xd0c8], al'),
    ('seg_0AB9_14.asm', '8910', 'mov di, word ptr [0xd6e4]'),
    ('seg_0AB9_14.asm', '8914', 'mov si, di'),
    ('seg_0AB9_14.asm', '8916', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8918', 'add di, si'),
    ('seg_0AB9_14.asm', '891A', 'mov al, byte ptr [di - 0x256b]'),
    ('seg_0AB9_14.asm', '891E', 'mov byte ptr [0xd0ca], al'),
    ('seg_0AB9_14.asm', '8921', 'mov al, byte ptr [0xd0c9]'),
    ('seg_0AB9_14.asm', '8924', 'cmp al, byte ptr [0xd0c8]'),
    ('seg_0AB9_14.asm', '8928', 'jne 0x893d'),
    ('seg_0AB9_14.asm', '892A', 'mov di, word ptr [0xd6e4]'),
    ('seg_0AB9_14.asm', '892E', 'mov si, di'),
    ('seg_0AB9_14.asm', '8930', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8932', 'add di, si'),
    ('seg_0AB9_14.asm', '8934', 'mov al, byte ptr [di - 0x256c]'),
    ('seg_0AB9_14.asm', '8938', 'mov byte ptr [0xd0c8], al'),
    ('seg_0AB9_14.asm', '893B', 'jmp 0x8957'),
    ('seg_0AB9_14.asm', '893D', 'mov al, byte ptr [0xd0c9]'),
    ('seg_0AB9_14.asm', '8940', 'cmp al, byte ptr [0xd0ca]'),
    ('seg_0AB9_14.asm', '8944', 'jne 0x8957'),
    ('seg_0AB9_14.asm', '8946', 'mov di, word ptr [0xd6e4]'),
    ('seg_0AB9_14.asm', '894A', 'mov si, di'),
    ('seg_0AB9_14.asm', '894C', 'shl di, 1'),
    ('seg_0AB9_14.asm', '894E', 'add di, si'),
    ('seg_0AB9_14.asm', '8950', 'mov al, byte ptr [di - 0x256c]'),
    ('seg_0AB9_14.asm', '8954', 'mov byte ptr [0xd0ca], al'),
    ('seg_0AB9_14.asm', '8957', 'mov al, byte ptr [0xd0c8]'),
    ('seg_0AB9_14.asm', '895A', 'cmp al, byte ptr [0xd0cb]'),
    ('seg_0AB9_14.asm', '895E', 'jne 0x8971'),
    ('seg_0AB9_14.asm', '8960', 'mov di, word ptr [0xd6e6]'),
    ('seg_0AB9_14.asm', '8964', 'mov si, di'),
    ('seg_0AB9_14.asm', '8966', 'shl di, 1'),
    ('seg_0AB9_14.asm', '8968', 'add di, si'),
    ('seg_0AB9_14.asm', '896A', 'mov al, byte ptr [di - 0x256c]'),
    ('seg_0AB9_14.asm', '896E', 'mov byte ptr [0xd0cb], al'),
    ('seg_0AB9_14.asm', '8971', 'leave'),
    ('seg_0AB9_14.asm', '8972', 'ret'),
    ('seg_0AB9_13.asm', '8256', 'enter 4, 0'),
    ('seg_0AB9_13.asm', '825A', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_13.asm', '825F', 'jmp 0x8264'),
    ('seg_0AB9_13.asm', '8261', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '8264', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '8267', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '826B', 'cwde'),
    ('seg_0AB9_13.asm', '826C', 'mov di, ax'),
    ('seg_0AB9_13.asm', '826E', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '8272', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '8274', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '8277', 'mov cl, al'),
    ('seg_0AB9_13.asm', '8279', 'mov dx, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '827C', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '827F', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8283', 'cwde'),
    ('seg_0AB9_13.asm', '8284', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8287', 'add di, ax'),
    ('seg_0AB9_13.asm', '8289', 'add di, dx'),
    ('seg_0AB9_13.asm', '828B', 'mov byte ptr ss:[di - 0x1a], cl'),
    ('seg_0AB9_13.asm', '828F', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_13.asm', '8293', 'jne 0x8261'),
    ('seg_0AB9_13.asm', '8295', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_13.asm', '829A', 'jmp 0x829f'),
    ('seg_0AB9_13.asm', '829C', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '829F', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '82A2', 'inc ax'),
    ('seg_0AB9_13.asm', '82A3', 'cmp ax, 0xb'),
    ('seg_0AB9_13.asm', '82A6', 'jbe 0x82ab'),
    ('seg_0AB9_13.asm', '82A8', 'jmp 0x8347'),
    ('seg_0AB9_13.asm', '82AB', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_13.asm', '82AE', 'jmp 0x82b3'),
    ('seg_0AB9_13.asm', '82B0', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '82B3', 'push 0x15'),
    ('seg_0AB9_13.asm', '82B5', 'mov dx, word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '82B8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '82BB', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '82BF', 'cwde'),
    ('seg_0AB9_13.asm', '82C0', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '82C3', 'add di, ax'),
    ('seg_0AB9_13.asm', '82C5', 'add di, dx'),
    ('seg_0AB9_13.asm', '82C7', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_13.asm', '82CB', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '82CD', 'imul di, ax, 0x19'),
    ('seg_0AB9_13.asm', '82D0', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '82D4', 'push ds'),
    ('seg_0AB9_13.asm', '82D5', 'push di'),
    ('seg_0AB9_13.asm', '82D6', 'push cs'),
    ('seg_0AB9_13.asm', '82D7', 'call 0x1ae2'),
    ('seg_0AB9_13.asm', '82DA', 'push ax'),
    ('seg_0AB9_13.asm', '82DB', 'push 0x15'),
    ('seg_0AB9_13.asm', '82DD', 'mov dx, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '82E0', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '82E3', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '82E7', 'cwde'),
    ('seg_0AB9_13.asm', '82E8', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '82EB', 'add di, ax'),
    ('seg_0AB9_13.asm', '82ED', 'add di, dx'),
    ('seg_0AB9_13.asm', '82EF', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_13.asm', '82F3', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '82F5', 'imul di, ax, 0x19'),
    ('seg_0AB9_13.asm', '82F8', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '82FC', 'push ds'),
    ('seg_0AB9_13.asm', '82FD', 'push di'),
    ('seg_0AB9_13.asm', '82FE', 'push cs'),
    ('seg_0AB9_13.asm', '82FF', 'call 0x1ae2'),
    ('seg_0AB9_13.asm', '8302', 'pop dx'),
    ('seg_0AB9_13.asm', '8303', 'cmp ax, dx'),
    ('seg_0AB9_13.asm', '8305', 'jbe 0x833e'),
    ('seg_0AB9_13.asm', '8307', 'mov dx, word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '830A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '830D', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8311', 'cwde'),
    ('seg_0AB9_13.asm', '8312', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '8315', 'add di, ax'),
    ('seg_0AB9_13.asm', '8317', 'add di, dx'),
    ('seg_0AB9_13.asm', '8319', 'add di, 0xffe6'),
    ('seg_0AB9_13.asm', '831D', 'push ss'),
    ('seg_0AB9_13.asm', '831E', 'push di'),
    ('seg_0AB9_13.asm', '831F', 'mov dx, word ptr [bp - 4]'),
    ('seg_0AB9_13.asm', '8322', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_13.asm', '8325', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_13.asm', '8329', 'cwde'),
    ('seg_0AB9_13.asm', '832A', 'imul ax, ax, 0xc'),
    ('seg_0AB9_13.asm', '832D', 'add di, ax'),
    ('seg_0AB9_13.asm', '832F', 'add di, dx'),
    ('seg_0AB9_13.asm', '8331', 'add di, 0xffe6'),
    ('seg_0AB9_13.asm', '8335', 'push ss'),
    ('seg_0AB9_13.asm', '8336', 'push di'),
    ('seg_0AB9_13.asm', '8337', 'push 1'),
    ('seg_0AB9_13.asm', '8339', 'call far 24BC:0203'),
    ('seg_0AB9_13.asm', '833E', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_13.asm', '8342', 'je 0x8347'),
    ('seg_0AB9_13.asm', '8344', 'jmp 0x82b0'),
    ('seg_0AB9_13.asm', '8347', 'cmp word ptr [bp - 4], 0xa'),
    ('seg_0AB9_13.asm', '834B', 'je 0x8350'),
    ('seg_0AB9_13.asm', '834D', 'jmp 0x829c'),
    ('seg_0AB9_13.asm', '8350', 'leave'),
    ('seg_0AB9_13.asm', '8351', 'ret 2'),
    ('seg_0AB9_14.asm', '8354', 'enter 2, 0'),
    ('seg_0AB9_14.asm', '8358', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '835B', 'push word ptr ss:[di - 2]'),
    ('seg_0AB9_14.asm', '835F', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '8363', 'cwde'),
    ('seg_0AB9_14.asm', '8364', 'mov di, ax'),
    ('seg_0AB9_14.asm', '8366', 'mov al, byte ptr [di - 0x2f38]'),
    ('seg_0AB9_14.asm', '836A', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '836C', 'push ax'),
    ('seg_0AB9_14.asm', '836D', 'call 0x100d6'),
    ('seg_0AB9_14.asm', '8370', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8373', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '8377', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '8379', 'neg ax'),
    ('seg_0AB9_14.asm', '837B', 'mov byte ptr [0xd0ac], al'),
    ('seg_0AB9_14.asm', '837E', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '8382', 'cwde'),
    ('seg_0AB9_14.asm', '8383', 'add di, ax'),
    ('seg_0AB9_14.asm', '8385', 'mov al, byte ptr ss:[di - 0x1e]'),
    ('seg_0AB9_14.asm', '8389', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '838B', 'mov dx, ax'),
    ('seg_0AB9_14.asm', '838D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '8390', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '8394', 'cwde'),
    ('seg_0AB9_14.asm', '8395', 'imul ax, ax, 0xc'),
    ('seg_0AB9_14.asm', '8398', 'add di, ax'),
    ('seg_0AB9_14.asm', '839A', 'add di, dx'),
    ('seg_0AB9_14.asm', '839C', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_14.asm', '83A0', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '83A2', 'push ax'),
    ('seg_0AB9_14.asm', '83A3', 'push 0xa'),
    ('seg_0AB9_14.asm', '83A5', 'call 0x57e3'),
    ('seg_0AB9_14.asm', '83A8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '83AB', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '83AF', 'cwde'),
    ('seg_0AB9_14.asm', '83B0', 'add di, ax'),
    ('seg_0AB9_14.asm', '83B2', 'add di, 0xffe2'),
    ('seg_0AB9_14.asm', '83B6', 'push ss'),
    ('seg_0AB9_14.asm', '83B7', 'push di'),
    ('seg_0AB9_14.asm', '83B8', 'push 1'),
    ('seg_0AB9_14.asm', '83BA', 'push 0xb'),
    ('seg_0AB9_14.asm', '83BC', 'push 1'),
    ('seg_0AB9_14.asm', '83BE', 'call far 24BC:048C'),
    ('seg_0AB9_14.asm', '83C3', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '83C6', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '83CA', 'cwde'),
    ('seg_0AB9_14.asm', '83CB', 'add di, ax'),
    ('seg_0AB9_14.asm', '83CD', 'mov al, byte ptr ss:[di - 0x1e]'),
    ('seg_0AB9_14.asm', '83D1', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '83D3', 'mov dx, ax'),
    ('seg_0AB9_14.asm', '83D5', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_14.asm', '83D8', 'mov al, byte ptr ss:[di - 0x1f]'),
    ('seg_0AB9_14.asm', '83DC', 'cwde'),
    ('seg_0AB9_14.asm', '83DD', 'imul ax, ax, 0xc'),
    ('seg_0AB9_14.asm', '83E0', 'add di, ax'),
    ('seg_0AB9_14.asm', '83E2', 'add di, dx'),
    ('seg_0AB9_14.asm', '83E4', 'mov al, byte ptr ss:[di - 0x1a]'),
    ('seg_0AB9_14.asm', '83E8', 'xor ah, ah'),
    ('seg_0AB9_14.asm', '83EA', 'imul di, ax, 0x19'),
    ('seg_0AB9_14.asm', '83ED', 'add di, 0xccef'),
    ('seg_0AB9_14.asm', '83F1', 'push ds'),
    ('seg_0AB9_14.asm', '83F2', 'push di'),
    ('seg_0AB9_14.asm', '83F3', 'push cs'),
    ('seg_0AB9_14.asm', '83F4', 'call 0x1ca1'),
    ('seg_0AB9_14.asm', '83F7', 'or al, al'),
    ('seg_0AB9_14.asm', '83F9', 'jne 0x83a8'),
    ('seg_0AB9_14.asm', '83FB', 'mov byte ptr [0xd0b7], 1'),
    ('seg_0AB9_14.asm', '8400', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_14.asm', '8405', 'call 0x7a02'),
    ('seg_0AB9_14.asm', '8408', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_14.asm', '840D', 'jne 0x8405'),
    ('seg_0AB9_14.asm', '840F', 'push 0'),
    ('seg_0AB9_14.asm', '8411', 'call 0x1c7e'),
    ('seg_0AB9_14.asm', '8414', 'call 0x7a02'),
    ('seg_0AB9_14.asm', '8417', 'cmp word ptr [0xcf51], 0'),
    ('seg_0AB9_14.asm', '841C', 'jne 0x8414'),
    ('seg_0AB9_14.asm', '841E', 'leave'),
    ('seg_0AB9_14.asm', '841F', 'ret 2'),
    ('seg_0AB9_15.asm', '95D1', 'enter 8, 0'),
    ('seg_0AB9_15.asm', '95D5', 'mov ax, word ptr [0xd684]'),
    ('seg_0AB9_15.asm', '95D8', 'shl ax, 3'),
    ('seg_0AB9_15.asm', '95DB', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_15.asm', '95DF', 'add di, ax'),
    ('seg_0AB9_15.asm', '95E1', 'imul ax, word ptr [0xd684], 0xf'),
    ('seg_0AB9_15.asm', '95E6', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_15.asm', '95EA', 'add di, ax'),
    ('seg_0AB9_15.asm', '95EC', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_15.asm', '95EF', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_15.asm', '95F2', 'mov di, 0x145e'),
    ('seg_0AB9_15.asm', '95F5', 'push ds'),
    ('seg_0AB9_15.asm', '95F6', 'push di'),
    ('seg_0AB9_15.asm', '95F7', 'mov di, 0xdd5c'),
    ('seg_0AB9_15.asm', '95FA', 'push ds'),
    ('seg_0AB9_15.asm', '95FB', 'push di'),
    ('seg_0AB9_15.asm', '95FC', 'call far 232A:052F'),
    ('seg_0AB9_15.asm', '9601', 'push word ptr [0xd684]'),
    ('seg_0AB9_15.asm', '9605', 'push cs'),
    ('seg_0AB9_15.asm', '9606', 'call 0x95b3'),
    ('seg_0AB9_15.asm', '9609', 'mov di, 0x2ef0'),
    ('seg_0AB9_15.asm', '960C', 'push ds'),
    ('seg_0AB9_15.asm', '960D', 'push di'),
    ('seg_0AB9_15.asm', '960E', 'mov di, 0xdd5c'),
    ('seg_0AB9_15.asm', '9611', 'push ds'),
    ('seg_0AB9_15.asm', '9612', 'push di'),
    ('seg_0AB9_15.asm', '9613', 'call far 232A:052F'),
    ('seg_0AB9_15.asm', '9618', 'mov al, byte ptr [0xbe8]'),
    ('seg_0AB9_15.asm', '961B', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '961D', 'mov di, ax'),
    ('seg_0AB9_15.asm', '961F', 'mov al, byte ptr [di + 0xbe9]'),
    ('seg_0AB9_15.asm', '9623', 'xor ah, ah'),
    ('seg_0AB9_15.asm', '9625', 'shl ax, 1'),
    ('seg_0AB9_15.asm', '9627', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_15.asm', '962B', 'add di, ax'),
    ('seg_0AB9_15.asm', '962D', 'add di, 0x27e'),
    ('seg_0AB9_15.asm', '9631', 'push es'),
    ('seg_0AB9_15.asm', '9632', 'push di'),
    ('seg_0AB9_15.asm', '9633', 'push 0x70'),
    ('seg_0AB9_15.asm', '9635', 'push 1'),
    ('seg_0AB9_15.asm', '9637', 'call far 24BC:034B'),
    ('seg_0AB9_15.asm', '963C', 'mov di, 0xbe8'),
    ('seg_0AB9_15.asm', '963F', 'push ds'),
    ('seg_0AB9_15.asm', '9640', 'push di'),
    ('seg_0AB9_15.asm', '9641', 'push 4'),
    ('seg_0AB9_15.asm', '9643', 'call far 232A:0F8B'),
    ('seg_0AB9_15.asm', '9648', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_15.asm', '964D', 'jne 0x965c'),
    ('seg_0AB9_15.asm', '964F', 'cmp byte ptr [0x9a2a], 0'),
    ('seg_0AB9_15.asm', '9654', 'mov al, 0'),
    ('seg_0AB9_15.asm', '9656', 'jne 0x9659'),
    ('seg_0AB9_15.asm', '9658', 'inc ax'),
    ('seg_0AB9_15.asm', '9659', 'mov byte ptr [0x9a2a], al'),
    ('seg_0AB9_15.asm', '965C', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_15.asm', '9661', 'jne 0x9601'),
    ('seg_0AB9_15.asm', '9663', 'mov al, byte ptr [0xbe8]'),
    ('seg_0AB9_15.asm', '9666', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_15.asm', '9669', 'mov byte ptr es:[di + 0xc], al'),
    ('seg_0AB9_15.asm', '966D', 'leave'),
    ('seg_0AB9_15.asm', '966E', 'ret'),
    ('seg_24BC_01.asm', '0203', 'push bp'),
    ('seg_24BC_01.asm', '0204', 'mov bp, sp'),
    ('seg_24BC_01.asm', '0206', 'push ds'),
    ('seg_24BC_01.asm', '0207', 'lds si, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '020B', 'les di, ptr [bp + 8]'),
    ('seg_24BC_01.asm', '020F', 'mov cx, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0213', 'cld'),
    ('seg_24BC_01.asm', '0214', 'mov al, byte ptr es:[di]'),
    ('seg_24BC_01.asm', '0217', 'xchg byte ptr [si], al'),
    ('seg_24BC_01.asm', '0219', 'inc si'),
    ('seg_24BC_01.asm', '021A', 'stosb byte ptr es:[di], al'),
    ('seg_24BC_01.asm', '021B', 'loop 0x214'),
    ('seg_24BC_01.asm', '021D', 'pop ds'),
    ('seg_24BC_01.asm', '021E', 'leave'),
    ('seg_24BC_01.asm', '021F', 'retf 0xa'),
    ('seg_0AB9_03.asm', '1E25', 'ret 2'),
    ('seg_0AB9_20.asm', 'D901', 'ret 2'),
    ('seg_0AB9_13.asm', '7CD3', 'ret'),
    ('seg_0AB9_15.asm', '95CE', 'retf 2'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
    ('seg_232A_02.asm', '0FB3', 'retf 6'),
    ('seg_0AB9_03.asm', '1BD3', 'retf 6'),
    ('seg_0AB9_01.asm', '0140', 'ret 4'),
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_0AB9_03.asm', '1CB8', 'retf 4'),
    ('seg_0AB9_09.asm', '58FF', 'ret 4'),
    ('seg_0AB9_13.asm', '7B7A', 'ret'),
    ('seg_24BC_01.asm', '04BD', 'retf 0xa'),
]
FUZZ = [(1, 250), (2, 250), (3, 250)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
LOW, SIZE = ORACLE.FRAME_LOW, ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH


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


def frame(bytes_=None, words=None):
    """The parent's frame (0x90 bytes below and above its pointer): the given bytes {displacement: value} and words."""
    raw = bytearray(SIZE)
    for d, v in (bytes_ or {}).items():
        raw[LOW + d] = v if v < 256 else v & 0xFF
        if v > 255:
            raw[LOW + d + 1] = v >> 8       # a displacement given a value above 255 is a word
    for d, v in (words or {}).items():
        raw[LOW + d], raw[LOW + d + 1] = v & 0xFF, v >> 8
    return bytes(raw)


def random_case(rng):
    """(routine, regions, frame, rows15, rets, effects, ax0)."""
    name = rng.choice(NAMES)
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}

    def put(a, v):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v & 0xFF

    def putw(a, v):
        put(a, v)
        put(a + 1, v >> 8)
    small = lambda: rng.choice([0, 1, 2, 3, 7, 12, 21, 22, rng.randrange(0, 30)])
    put(0xD56, small())
    put(0xD57, small())
    put(0xD0AD, rng.choice([0, 0, 1, 0xFF, 2]))
    put(0xD1CB, rng.choice([0, 1]))
    for a in (0xD0C8, 0xD0C9):
        put(a, small())
    putw(0xD6E4, rng.choice([0, 1, 2, 5, rng.randrange(0, 40)]))
    putw(0xD6E6, rng.choice([0, 1, 2, 5, rng.randrange(0, 40)]))
    putw(0xD684, rng.choice([0, 1, 2, 5, rng.randrange(0, 40)]))
    for i in range(0xDA80, 0xDB80):
        put(i, rng.choice([0, 1, 2, 3, 4]))
    putw(0xCF51, rng.choice([0, 0, 1, 5]))
    putw(0xDD5C, rng.randrange(0x8000))
    putw(0xDD5E, rng.randrange(65536))
    put(0xD0B7, rng.choice([0, 1]))
    put(0xBE8, rng.randrange(0, 20))
    put(0x9A2A, rng.choice([0, 1, 5]))
    fr = bytearray(rng.randrange(256) for _ in range(SIZE))
    for d in range(-0x25, 0):
        fr[LOW + d] = rng.randrange(0, 30)
    fr[LOW - 0x1F] = rng.choice([0, 1])       # the parent's side byte is 0 or 1 (-1 would make its tables overlap it)
    fr[LOW - 0x1E] = rng.randrange(0, 12)
    fr[LOW - 0x1D] = rng.randrange(0, 12)
    rows15 = bytes(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    ah = lambda: 256 * rng.randrange(256)
    rets = {k: [rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) + ah() for _ in range(40)] for k in ORACLE.STUBS}
    rets['1CA1'] = [rng.choice([1, 1, 0]) + ah() for _ in range(40)]
    rets['1AE2'] = [rng.choice([0, 1, 2, 0x100, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(40)]
    effects = {}
    effects['7A02'] = [[(0xD0B7, rng.choice([0, 0, 1])), (0xCF51, rng.choice([0, 0, 3]))] for _ in range(8)] + [[(0xD0B7, 0), (0xCF51, 0)]] * 3
    keys = [rng.choice([0xD, 0x41, 0x1B, 0x4B]) for _ in range(rng.randrange(0, 6))] + [2]
    effects['0F8B'] = [[(0xDE88, k), (0xBE8, rng.randrange(0, 20))] for k in keys]
    return name, {lo: bytes(raw) for lo, raw in regions.items()}, bytes(fr), rows15, rets, effects, rng.randrange(65536)


SCENE = []


def machine(name, regions, frame_, rows15, rets, effects, ax0):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, regions, frame_, rows15, rets, effects, ax0)


def differs(want, got):
    return ('error' in want or want['regions'] != got['regions'] or want['frame'] != got['frame'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls']
            or not want['balanced'])


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: the parent's frame, the rows, every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, regions, fr, rows15, rets, effects, ax0 in cases:
        want = machine(name, regions, fr, rows15, rets, effects, ax0)
        try:
            got = model.rule(name, regions, fr, rows15, rets, effects)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got):
            problems.append(f'{name}: the routine made {want.get("calls", want)}, the rule {got["calls"]}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
T = {0xD56: 5, 0xD57: 6}
TW = {0xD6E4: 2, 0xD6E6: 3, 0xD684: 4, 0xDD5C: 0x0100, 0xDD5E: 0x5500}


def W(b=None, w=None):
    return state({**T, **(b or {})}, {**TW, **(w or {})})


def N(claim, name, regions=None, fr=None, rows15=bytes(16 * 15), rets=NO, effects=NO, ax0=0xBEEF):
    return (claim, name, W() if regions is None else regions, frame() if fr is None else fr, rows15, rets, effects, ax0)


def table(side, values):
    """The parent's table of the side: `values` the bytes of the slots 1 ... 11 at `side * 12 - 0x1A + k`."""
    return {12 * side + k - 0x1A: v for k, v in enumerate(values, 1)}


NAMED = [   # (claim, routine, regions, frame, rows15, rets, effects, ax0)
    N('7E73: the shoot-out set-up: D0AE = 0x1F, D0B2 = 0x59, D0B9 = 0, D0AC = 0xF, D0B0 = 0, 1E14(0x3E), D0BA = 1, the actor is the first slot of the side in D0AD plus 10, then 7C3F', '7E73', W(b={0xD0B9: 1})),
    N('7E73: with D1CB set D5D6(1) is asked before', '7E73', W(b={0xD1CB: 1})),
    N('7E73: D0AD = 1 takes the second side\'s slot', '7E73', W(b={0xD0AD: 1})),
    N('7EBE: the same without the constants; with D0AD = 0 the actor is of side 1', '7EBE', W(b={0xD0AD: 0})),
    N('7EBE: with D0AD non-zero the actor is of side 0', '7EBE', W(b={0xD0AD: 1, 0xD1CB: 1})),
    N('88DA: the four colour bytes of the two clubs; the home club\'s first colour changes when it equals the away club\'s', '88DA', W(b={0xDA93 + 6: 7, 0xDA94 + 6: 8, 0xDA95 + 6: 9, 0xDA93 + 9: 7, 0xDA94 + 9: 4, 0xDA95 + 9: 5}, w={0xD6E4: 2, 0xD6E6: 3})),
    N('88DA: or the second colour when the away club\'s first equals it', '88DA', W(b={0xDA93 + 6: 7, 0xDA94 + 6: 8, 0xDA95 + 6: 9, 0xDA93 + 9: 3, 0xDA94 + 9: 4, 0xDA95 + 9: 3}, w={0xD6E4: 2, 0xD6E6: 3})),
    N('88DA: the away club\'s second colour changes when the home club\'s first equals the away club\'s second', '88DA', W(b={0xDA93 + 6: 7, 0xDA94 + 6: 8, 0xDA95 + 6: 9, 0xDA93 + 9: 1, 0xDA94 + 9: 4, 0xDA95 + 9: 7}, w={0xD6E4: 2, 0xD6E6: 3})),
    N('8256: the slots 1 ... 11 of the side are filled (D56 + k) and sorted by 1AE2(0x15) of their records, the larger first (swapped by 24BC:0203)', '8256',
      fr=frame({-0x1F: 0, **table(0, [0] * 11)}), rets={'1AE2': [1, 2] * 60}),
    N('8256: with an answer order that never swaps the slots stay in order', '8256', fr=frame({-0x1F: 1}), rets={'1AE2': [5, 5] * 60}),
    N('8256: a decreasing answer sequence swaps the first pair', '8256', fr=frame({-0x1F: 0}), rets={'1AE2': [1, 9] + [5, 5] * 60}),
    N('8354: the order of events: 00D6(word, D0C8[side]), D0AC = -side, 57E3(the taker, 0xA), 048C(ss, ptr, 1, 0xB, 1) until 1CA1 says no, D0B7 = 1, D0B8 = 0, the wait loops and 1C7E(0)', '8354',
      W(b={0xD0B7: 0}, w={0xCF51: 3}), frame({-0x1F: 0, -0x1E: 2, -2: 0x1234, **table(0, [4] * 11)}), rets={'1CA1': [1, 0]}, effects={'7A02': [[(0xD0B7, 0)], [(0xCF51, 0)]]}),
    N('8354: the second side', '8354', W(b={0xD0B7: 0, 0xD0C8: 3, 0xD0C9: 4}, w={0xCF51: 0}), frame({-0x1F: 1, -0x1D: 3, -2: 0x4321, **table(1, [6] * 11)}), rets={'1CA1': [0]}, effects={'7A02': [[(0xD0B7, 0)], []]}),
    N('95D1: the key loop: 95B3(club), 052F, 034B(es:di + 0x27E + 2 * the slot), 0F8B(BE8); a key 0xD toggles 9A2A; 2 ends it and the choice BE8 goes to byte +0xC of the club\'s row', '95D1',
      W(b={0xBE8: 1, 0xBE9: 2, 0xBEA: 3, 0x9A2A: 0}), rows15=bytes(16 * 15), effects={'0F8B': [[(0xDE88, 0xD), (0xBE8, 1)], [(0xDE88, 0xD), (0xBE8, 2)], [(0xDE88, 0x41)], [(0xDE88, 2), (0xBE8, 9)]]}),
    N('95D1: a first key 2 ends at once', '95D1', W(b={0xBE8: 1, 0x9A2A: 7}), effects={'0F8B': [[(0xDE88, 2)]]}),
]


def B(name, regions=None, fr=None, rows15=bytes(ORACLE.ROWS_SIZE), rets=NO, effects=NO):
    return N('b', name, regions, fr, rows15, rets, effects)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for d0ad in (0, 1, 2, 0xFF, 0x80):
        for d1cb in (0, 1, 2):
            for name in ('7E73', '7EBE'):
                cases.append(B(name, W(b={0xD0AD: d0ad, 0xD1CB: d1cb, 0xD55: 9, 0xD58: 8, 0xD0B9: 1})))
    for d6e4 in (0, 1, 2, 5):
        for d6e6 in (0, 1, 2, 5):
            for c0, c1, c2 in ((1, 2, 3), (3, 4, 5), (4, 2, 4), (1, 1, 1), (2, 3, 2)):
                for off in (0, 1, 2, 5):
                    colours = {0xDA93 + 3 * k: v for k, v in enumerate([c0, c1, c2, c1, c0, c2], 0)}
                    cases.append(B('88DA', W(b={0xDA93 + 3 * k + j: ((k * 3 + j + off) % 4) for k in range(8) for j in range(3)}, w={0xD6E4: d6e4, 0xD6E6: d6e6})))
    for side in (0, 1):
        for swap_pattern in ([1, 2], [2, 1], [1, 1], [0, 0x100], [0x100, 0], [0x8000, 0x7FFF], [0x7FFF, 0x8000], [0xFFFF, 0]):
            cases.append(B('8256', fr=frame({-0x1F: side}), rets={'1AE2': swap_pattern * 70}))
    for answers in ([0], [3], [3, 4], [0, 9, 9, 0, 1], [1] * 3 + [2]):          # the script runs out: the stub then answers 0
        cases.append(B('8256', fr=frame({-0x1F: 0}), rets={'1AE2': answers}))
    for side in (0, 1, 2):
        cases.append(B('8256', W(b={0xD56: 0xFB, 0xD57: 0xFE}), frame({-0x1F: side if side < 2 else 1}), rets={'1AE2': [3, 4, 4, 3] * 40}))
    for side in (0, 1):
        for repeat in (0, 1, 2):
            for d0b7_now, cf51_now in ((0, 0), (1, 0), (0, 5)):
                cases.append(B('8354', W(b={0xD0B7: d0b7_now, 0xD0C8: 1, 0xD0C9: 2}, w={0xCF51: cf51_now}), frame({-0x1F: side, -0x1E: 3, -0x1D: 4, -2: 0xBEEF, **table(side, [7] * 11)}),
                               rets={'1CA1': [1] * repeat + [0]}, effects={'7A02': [[(0xD0B7, 0), (0xCF51, 0)]]})) if d0b7_now == 0 and cf51_now == 0 else None
    for side in (0, 1):
        for effects in ([[(0xD0B7, 0)], [(0xCF51, 0)]], [[], [(0xD0B7, 0)], [(0xCF51, 0)]], [[(0xD0B7, 0), (0xCF51, 0)]], [[(0xD0B7, 0)], [], [(0xCF51, 0)]]):
            cases.append(B('8354', W(b={0xD0B7: 0, 0xD0C8: 1, 0xD0C9: 2}, w={0xCF51: 5}), frame({-0x1F: side, -0x1E: 1, -0x1D: 2, -2: 0x0102, **table(side, list(range(3, 14)))}), rets={'1CA1': [0x100, 1, 0]}, effects={'7A02': effects}))
    for effects in ([[(0xD0B7, 0)], [(0xCF51, 0), (0xCF52, 1)], [(0xCF52, 0)]], [[(0xD0B7, 0), (0xCF51, 0)], [(0xCF52, 0)]]):
        cases.append(B('8354', W(b={0xD0B7: 1, 0xCF52: 1}, w={0xCF51: 0x100}), frame({-0x1F: 0, -0x1E: 1, -2: 0x0102, **table(0, [3] * 11)}), rets={'1CA1': [0]}, effects={'7A02': effects}))
    for club in (0, 1, 3, 40):
        for keys in ([2], [0xD, 2], [0xD, 0xD, 2], [0x41, 0xD, 2], [0x1B, 2]):
            for choice in (0, 1, 7, 19):
                for t in (0, 1, 5):
                    cases.append(B('95D1', W(b={0xBE8: 3, 0xBE9: 4, 0xBEA: 5, 0xBEB: 6, 0xBEC: 7, 0x9A2A: t}, w={0xD684: club, 0xDD5C: 0x8000, 0xDD5E: 0x1000 + club}),
                                   effects={'0F8B': [[(0xDE88, k), (0xBE8, (choice + i) % 20)] for i, k in enumerate(keys)]}))
    return cases



def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, regions, fr, rows15, rets, effects, ax0 in (NAMED if named is None else named):
        want = machine(name, regions, fr, rows15, rets, effects, ax0)
        got = model.rule(name, regions, fr, rows15, rets, effects)
        if differs(want, got):
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, regions, fr, rows15, rets, effects, ax0 in NAMED:
        out = machine(name, regions, fr, rows15, rets, effects, ax0)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'frame': digest(out['frame']), 'rows15': digest(out['rows15']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T281', 'what': 'the effects of the routines 0AB9:7E73 ... 95D1 run as machine code from the listing bytes (the calls to the stubbed routines, digests of the parent frame, the rows and the data windows after)', 'cases': cases}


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
    print(f'T281 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
