#!/usr/bin/env python3
"""T284: eight routines of the match engine that findings mention without reading (`0AB9:69B8`, `6DC0`, `7B7B`, `7D53`, `7DD3`, `A3D6`, `A464`, `A837`): the listing they are run from, the rule against the machine code,
the record.

    python3 runs/T284/check.py --check       the listing (digests of the routines, every instruction of the eight and of the bit routines `232A:00D5` and `00F8`, the `ret` of the stubbed callees), the rule against the
                                             machine code on the named calls and on seeded random states (the rows, the club rows, the data windows, the calls to the routines outside the batch, the stack)
    python3 runs/T284/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't284_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '69B8'): ('seg_0AB9_11.asm', '2ef35960f69766400fc6165c52ae59a66c37eca12662a054da678f62dc7d8d9c', 87),
    ('0AB9', '6DC0'): ('seg_0AB9_11.asm', '8a2fc96cbed41776691a4ee4ae9ff4c4f6991ccbfae83e6a9ea8e2b952f1a35c', 51),
    ('0AB9', '7B7B'): ('seg_0AB9_13.asm', '9f5741690482685b1bb4a8079932a549a5ef73a4978556bc20918e851a12f899', 79),
    ('0AB9', '7D53'): ('seg_0AB9_13.asm', 'b02519499f63fa19b8427b53869a87244fffebc54cdf4440b01b46707a473de2', 22),
    ('0AB9', '7DD3'): ('seg_0AB9_13.asm', '27ec322704738a0c0d6f7b5c28d5fd2ffbf154d3d8bd16288209567ac16cbd9f', 63),
    ('0AB9', 'A3D6'): ('seg_0AB9_16.asm', '7a070e0602240fbeb4589ed5725bfea1c2287931febd3465ea0c7f2704cf27b8', 56),
    ('0AB9', 'A464'): ('seg_0AB9_16.asm', 'be09ac971dd57b74d4e25aa51fa91b0c5af67d423eb9936d78705ac3f829f242', 56),
    ('0AB9', 'A837'): ('seg_0AB9_16.asm', '370c6f7f7b8d4365d5014eb9446db6dd84ec88d3ec1a7ff72a1a4a76b7da8db3', 52),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of the eight routines and of the bit routines, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_11.asm', '69B8', 'enter 4, 0'),
    ('seg_0AB9_11.asm', '69BC', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_11.asm', '69BF', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '69C1', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '69C4', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '69C8', 'push ds'),
    ('seg_0AB9_11.asm', '69C9', 'pop es'),
    ('seg_0AB9_11.asm', '69CA', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_11.asm', '69CD', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_11.asm', '69D0', 'call 0x19a0'),
    ('seg_0AB9_11.asm', '69D3', 'cmp ax, 4'),
    ('seg_0AB9_11.asm', '69D6', 'jge 0x6a0e'),
    ('seg_0AB9_11.asm', '69D8', 'push 5'),
    ('seg_0AB9_11.asm', '69DA', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '69DD', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_11.asm', '69E2', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_11.asm', '69E6', 'add di, ax'),
    ('seg_0AB9_11.asm', '69E8', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_0AB9_11.asm', '69EC', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '69EE', 'push ax'),
    ('seg_0AB9_11.asm', '69EF', 'call far 24BC:0259'),
    ('seg_0AB9_11.asm', '69F4', 'or al, al'),
    ('seg_0AB9_11.asm', '69F6', 'je 0x6a03'),
    ('seg_0AB9_11.asm', '69F8', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '69FB', 'push es'),
    ('seg_0AB9_11.asm', '69FC', 'push di'),
    ('seg_0AB9_11.asm', '69FD', 'push cs'),
    ('seg_0AB9_11.asm', '69FE', 'call 0x6589'),
    ('seg_0AB9_11.asm', '6A01', 'jmp 0x6a0c'),
    ('seg_0AB9_11.asm', '6A03', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6A06', 'push es'),
    ('seg_0AB9_11.asm', '6A07', 'push di'),
    ('seg_0AB9_11.asm', '6A08', 'push cs'),
    ('seg_0AB9_11.asm', '6A09', 'call 0x63e3'),
    ('seg_0AB9_11.asm', '6A0C', 'jmp 0x6a22'),
    ('seg_0AB9_11.asm', '6A0E', 'push 0x20'),
    ('seg_0AB9_11.asm', '6A10', 'call far 24BC:0D1C'),
    ('seg_0AB9_11.asm', '6A15', 'or al, al'),
    ('seg_0AB9_11.asm', '6A17', 'je 0x6a22'),
    ('seg_0AB9_11.asm', '6A19', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6A1C', 'push es'),
    ('seg_0AB9_11.asm', '6A1D', 'push di'),
    ('seg_0AB9_11.asm', '6A1E', 'push cs'),
    ('seg_0AB9_11.asm', '6A1F', 'call 0x6589'),
    ('seg_0AB9_11.asm', '6A22', 'call 0x19a0'),
    ('seg_0AB9_11.asm', '6A25', 'cmp ax, 1'),
    ('seg_0AB9_11.asm', '6A28', 'jne 0x6a78'),
    ('seg_0AB9_11.asm', '6A2A', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_11.asm', '6A2D', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6A2F', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6A32', 'push word ptr [di - 0x3303]'),
    ('seg_0AB9_11.asm', '6A36', 'call far 1B55:4E0C'),
    ('seg_0AB9_11.asm', '6A3B', 'push ax'),
    ('seg_0AB9_11.asm', '6A3C', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_11.asm', '6A3F', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6A41', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6A44', 'push word ptr [di - 0x3303]'),
    ('seg_0AB9_11.asm', '6A48', 'call far 1B55:4E0C'),
    ('seg_0AB9_11.asm', '6A4D', 'pop dx'),
    ('seg_0AB9_11.asm', '6A4E', 'cmp al, dl'),
    ('seg_0AB9_11.asm', '6A50', 'jbe 0x6a66'),
    ('seg_0AB9_11.asm', '6A52', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_11.asm', '6A55', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6A57', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6A5A', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6A5E', 'push ds'),
    ('seg_0AB9_11.asm', '6A5F', 'push di'),
    ('seg_0AB9_11.asm', '6A60', 'push cs'),
    ('seg_0AB9_11.asm', '6A61', 'call 0x6849'),
    ('seg_0AB9_11.asm', '6A64', 'jmp 0x6a78'),
    ('seg_0AB9_11.asm', '6A66', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_11.asm', '6A69', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6A6B', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6A6E', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6A72', 'push ds'),
    ('seg_0AB9_11.asm', '6A73', 'push di'),
    ('seg_0AB9_11.asm', '6A74', 'push cs'),
    ('seg_0AB9_11.asm', '6A75', 'call 0x6849'),
    ('seg_0AB9_11.asm', '6A78', 'leave'),
    ('seg_0AB9_11.asm', '6A79', 'ret'),
    ('seg_0AB9_11.asm', '6DC0', 'push bp'),
    ('seg_0AB9_11.asm', '6DC1', 'mov bp, sp'),
    ('seg_0AB9_11.asm', '6DC3', 'call 0x6d83'),
    ('seg_0AB9_11.asm', '6DC6', 'or al, al'),
    ('seg_0AB9_11.asm', '6DC8', 'je 0x6dcc'),
    ('seg_0AB9_11.asm', '6DCA', 'jmp 0x6e26'),
    ('seg_0AB9_11.asm', '6DCC', 'mov al, byte ptr [0xd0a1]'),
    ('seg_0AB9_11.asm', '6DCF', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_11.asm', '6DD2', 'push 0x36'),
    ('seg_0AB9_11.asm', '6DD4', 'call 0x1de2'),
    ('seg_0AB9_11.asm', '6DD7', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_11.asm', '6DDA', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6DDC', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6DDF', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6DE3', 'push ds'),
    ('seg_0AB9_11.asm', '6DE4', 'push di'),
    ('seg_0AB9_11.asm', '6DE5', 'push cs'),
    ('seg_0AB9_11.asm', '6DE6', 'call 0x1ecc'),
    ('seg_0AB9_11.asm', '6DE9', 'or al, al'),
    ('seg_0AB9_11.asm', '6DEB', 'mov al, 0'),
    ('seg_0AB9_11.asm', '6DED', 'jge 0x6df0'),
    ('seg_0AB9_11.asm', '6DEF', 'inc ax'),
    ('seg_0AB9_11.asm', '6DF0', 'push ax'),
    ('seg_0AB9_11.asm', '6DF1', 'call 0x1a18'),
    ('seg_0AB9_11.asm', '6DF4', 'push 0'),
    ('seg_0AB9_11.asm', '6DF6', 'call 0x6935'),
    ('seg_0AB9_11.asm', '6DF9', 'mov ax, word ptr [0xd0aa]'),
    ('seg_0AB9_11.asm', '6DFC', 'mov word ptr [0xcf46], ax'),
    ('seg_0AB9_11.asm', '6DFF', 'cmp byte ptr [0xd0a0], 0xc'),
    ('seg_0AB9_11.asm', '6E04', 'mov al, 0'),
    ('seg_0AB9_11.asm', '6E06', 'jae 0x6e09'),
    ('seg_0AB9_11.asm', '6E08', 'inc ax'),
    ('seg_0AB9_11.asm', '6E09', 'cwde'),
    ('seg_0AB9_11.asm', '6E0A', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6E0C', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_11.asm', '6E10', 'cwde'),
    ('seg_0AB9_11.asm', '6E11', 'imul ax, ax, 0xb'),
    ('seg_0AB9_11.asm', '6E14', 'mov dx, ax'),
    ('seg_0AB9_11.asm', '6E16', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_11.asm', '6E19', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6E1B', 'add ax, dx'),
    ('seg_0AB9_11.asm', '6E1D', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_11.asm', '6E20', 'call 0x21d7'),
    ('seg_0AB9_11.asm', '6E23', 'call 0x5b21'),
    ('seg_0AB9_11.asm', '6E26', 'leave'),
    ('seg_0AB9_11.asm', '6E27', 'ret'),
    ('seg_0AB9_13.asm', '7B7B', 'enter 6, 0'),
    ('seg_0AB9_13.asm', '7B7F', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_13.asm', '7B83', 'cmp byte ptr [0xd0b8], 0'),
    ('seg_0AB9_13.asm', '7B88', 'jne 0x7b8d'),
    ('seg_0AB9_13.asm', '7B8A', 'jmp 0x7c38'),
    ('seg_0AB9_13.asm', '7B8D', 'cmp word ptr [0xd0b0], 0'),
    ('seg_0AB9_13.asm', '7B92', 'jbe 0x7b9b'),
    ('seg_0AB9_13.asm', '7B94', 'dec word ptr [0xd0b0]'),
    ('seg_0AB9_13.asm', '7B98', 'jmp 0x7c38'),
    ('seg_0AB9_13.asm', '7B9B', 'mov ax, word ptr [0xd0ae]'),
    ('seg_0AB9_13.asm', '7B9E', 'add ax, word ptr [0xd0b4]'),
    ('seg_0AB9_13.asm', '7BA2', 'or ax, ax'),
    ('seg_0AB9_13.asm', '7BA4', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7BA6', 'jne 0x7ba9'),
    ('seg_0AB9_13.asm', '7BA8', 'inc ax'),
    ('seg_0AB9_13.asm', '7BA9', 'mov byte ptr [0xd0b9], al'),
    ('seg_0AB9_13.asm', '7BAC', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_13.asm', '7BB1', 'jne 0x7bd0'),
    ('seg_0AB9_13.asm', '7BB3', 'cmp word ptr [0xd0ae], 0'),
    ('seg_0AB9_13.asm', '7BB8', 'jbe 0x7bc0'),
    ('seg_0AB9_13.asm', '7BBA', 'dec word ptr [0xd0ae]'),
    ('seg_0AB9_13.asm', '7BBE', 'jmp 0x7bc4'),
    ('seg_0AB9_13.asm', '7BC0', 'dec word ptr [0xd0b4]'),
    ('seg_0AB9_13.asm', '7BC4', 'cmp word ptr [0xd0b2], 0x80'),
    ('seg_0AB9_13.asm', '7BCA', 'jae 0x7bd0'),
    ('seg_0AB9_13.asm', '7BCC', 'inc word ptr [0xd0b2]'),
    ('seg_0AB9_13.asm', '7BD0', 'push word ptr [0xd0ae]'),
    ('seg_0AB9_13.asm', '7BD4', 'push 3'),
    ('seg_0AB9_13.asm', '7BD6', 'call 0xd6'),
    ('seg_0AB9_13.asm', '7BD9', 'mov al, byte ptr [0xd28]'),
    ('seg_0AB9_13.asm', '7BDC', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7BDE', 'mov word ptr [0xd0b0], ax'),
    ('seg_0AB9_13.asm', '7BE1', 'mov al, byte ptr [0xd0ac]'),
    ('seg_0AB9_13.asm', '7BE4', 'cwde'),
    ('seg_0AB9_13.asm', '7BE5', 'cdq'),
    ('seg_0AB9_13.asm', '7BE6', 'mov cx, ax'),
    ('seg_0AB9_13.asm', '7BE8', 'mov bx, dx'),
    ('seg_0AB9_13.asm', '7BEA', 'mov ax, word ptr [0xd0ae]'),
    ('seg_0AB9_13.asm', '7BED', 'xor dx, dx'),
    ('seg_0AB9_13.asm', '7BEF', 'cmp dx, bx'),
    ('seg_0AB9_13.asm', '7BF1', 'jne 0x7bf7'),
    ('seg_0AB9_13.asm', '7BF3', 'cmp ax, cx'),
    ('seg_0AB9_13.asm', '7BF5', 'je 0x7bfe'),
    ('seg_0AB9_13.asm', '7BF7', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_13.asm', '7BFC', 'je 0x7c38'),
    ('seg_0AB9_13.asm', '7BFE', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_13.asm', '7C03', 'je 0x7c0c'),
    ('seg_0AB9_13.asm', '7C05', 'push 0x3f'),
    ('seg_0AB9_13.asm', '7C07', 'call 0x1e14'),
    ('seg_0AB9_13.asm', '7C0A', 'jmp 0x7c11'),
    ('seg_0AB9_13.asm', '7C0C', 'push 0x40'),
    ('seg_0AB9_13.asm', '7C0E', 'call 0x1e14'),
    ('seg_0AB9_13.asm', '7C11', 'xor ax, ax'),
    ('seg_0AB9_13.asm', '7C13', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_13.asm', '7C16', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_13.asm', '7C1A', 'push 3'),
    ('seg_0AB9_13.asm', '7C1C', 'call far 1998:01E0'),
    ('seg_0AB9_13.asm', '7C21', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_13.asm', '7C25', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_13.asm', '7C29', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7C2B', 'push ax'),
    ('seg_0AB9_13.asm', '7C2C', 'call far 1998:00D6'),
    ('seg_0AB9_13.asm', '7C31', 'push 6'),
    ('seg_0AB9_13.asm', '7C33', 'call far 1998:01E0'),
    ('seg_0AB9_13.asm', '7C38', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_13.asm', '7C3B', 'leave'),
    ('seg_0AB9_13.asm', '7C3C', 'ret 2'),
    ('seg_0AB9_13.asm', '7D53', 'push bp'),
    ('seg_0AB9_13.asm', '7D54', 'mov bp, sp'),
    ('seg_0AB9_13.asm', '7D56', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_13.asm', '7D5B', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7D60', 'jne 0x7d67'),
    ('seg_0AB9_13.asm', '7D62', 'push 3'),
    ('seg_0AB9_13.asm', '7D64', 'call 0x1c7e'),
    ('seg_0AB9_13.asm', '7D67', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_13.asm', '7D6C', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7D71', 'jne 0x7d7f'),
    ('seg_0AB9_13.asm', '7D73', 'call 0x7a02'),
    ('seg_0AB9_13.asm', '7D76', 'push 4'),
    ('seg_0AB9_13.asm', '7D78', 'call 0x1c1e'),
    ('seg_0AB9_13.asm', '7D7B', 'or al, al'),
    ('seg_0AB9_13.asm', '7D7D', 'je 0x7d73'),
    ('seg_0AB9_13.asm', '7D7F', 'call far 232A:022E'),
    ('seg_0AB9_13.asm', '7D84', 'leave'),
    ('seg_0AB9_13.asm', '7D85', 'ret'),
    ('seg_0AB9_13.asm', '7DD3', 'enter 0xa, 0'),
    ('seg_0AB9_13.asm', '7DD7', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_13.asm', '7DDC', 'jmp 0x7de1'),
    ('seg_0AB9_13.asm', '7DDE', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_13.asm', '7DE1', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_13.asm', '7DE5', 'add di, 0xccef'),
    ('seg_0AB9_13.asm', '7DE9', 'push ds'),
    ('seg_0AB9_13.asm', '7DEA', 'pop es'),
    ('seg_0AB9_13.asm', '7DEB', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_13.asm', '7DF0', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_13.asm', '7DF4', 'add di, ax'),
    ('seg_0AB9_13.asm', '7DF6', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_13.asm', '7DFA', 'cmp al, 1'),
    ('seg_0AB9_13.asm', '7DFC', 'jb 0x7e07'),
    ('seg_0AB9_13.asm', '7DFE', 'cmp al, 0x1e'),
    ('seg_0AB9_13.asm', '7E00', 'ja 0x7e07'),
    ('seg_0AB9_13.asm', '7E02', 'add byte ptr es:[di + 8], 2'),
    ('seg_0AB9_13.asm', '7E07', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_13.asm', '7E0B', 'jne 0x7dde'),
    ('seg_0AB9_13.asm', '7E0D', 'mov byte ptr [0xd0ba], 1'),
    ('seg_0AB9_13.asm', '7E12', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_13.asm', '7E16', 'push es'),
    ('seg_0AB9_13.asm', '7E17', 'push di'),
    ('seg_0AB9_13.asm', '7E18', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_13.asm', '7E1C', 'push es'),
    ('seg_0AB9_13.asm', '7E1D', 'push di'),
    ('seg_0AB9_13.asm', '7E1E', 'push 0xfa0'),
    ('seg_0AB9_13.asm', '7E21', 'call far 26C9:0A12'),
    ('seg_0AB9_13.asm', '7E26', 'push 1'),
    ('seg_0AB9_13.asm', '7E28', 'push 0'),
    ('seg_0AB9_13.asm', '7E2A', 'call far 1998:045C'),
    ('seg_0AB9_13.asm', '7E2F', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_13.asm', '7E33', 'push es'),
    ('seg_0AB9_13.asm', '7E34', 'push di'),
    ('seg_0AB9_13.asm', '7E35', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_13.asm', '7E39', 'push es'),
    ('seg_0AB9_13.asm', '7E3A', 'push di'),
    ('seg_0AB9_13.asm', '7E3B', 'push 0xfa0'),
    ('seg_0AB9_13.asm', '7E3E', 'call far 26C9:0A12'),
    ('seg_0AB9_13.asm', '7E43', 'cmp byte ptr [0xd1cb], 0'),
    ('seg_0AB9_13.asm', '7E48', 'je 0x7e4f'),
    ('seg_0AB9_13.asm', '7E4A', 'push 0'),
    ('seg_0AB9_13.asm', '7E4C', 'call 0xd5d6'),
    ('seg_0AB9_13.asm', '7E4F', 'cmp byte ptr [0xd0ad], 0'),
    ('seg_0AB9_13.asm', '7E54', 'mov al, 0'),
    ('seg_0AB9_13.asm', '7E56', 'jne 0x7e59'),
    ('seg_0AB9_13.asm', '7E58', 'inc ax'),
    ('seg_0AB9_13.asm', '7E59', 'cwde'),
    ('seg_0AB9_13.asm', '7E5A', 'mov di, ax'),
    ('seg_0AB9_13.asm', '7E5C', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_13.asm', '7E60', 'xor ah, ah'),
    ('seg_0AB9_13.asm', '7E62', 'add ax, 0xa'),
    ('seg_0AB9_13.asm', '7E65', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_13.asm', '7E68', 'mov word ptr [0xd0be], 0x50'),
    ('seg_0AB9_13.asm', '7E6E', 'call 0x7c3f'),
    ('seg_0AB9_13.asm', '7E71', 'leave'),
    ('seg_0AB9_13.asm', '7E72', 'ret'),
    ('seg_0AB9_16.asm', 'A3D6', 'enter 6, 0'),
    ('seg_0AB9_16.asm', 'A3DA', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A3DD', 'cwde'),
    ('seg_0AB9_16.asm', 'A3DE', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A3E0', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A3E2', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_16.asm', 'A3E7', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'A3EB', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A3ED', 'add di, 0xffc2'),
    ('seg_0AB9_16.asm', 'A3F1', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_16.asm', 'A3F4', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_16.asm', 'A3F7', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A3FA', 'cwde'),
    ('seg_0AB9_16.asm', 'A3FB', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A3FD', 'cmp byte ptr [di - 0x2f34], 0'),
    ('seg_0AB9_16.asm', 'A402', 'je 0xa406'),
    ('seg_0AB9_16.asm', 'A404', 'jmp 0xa460'),
    ('seg_0AB9_16.asm', 'A406', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_16.asm', 'A40B', 'jmp 0xa410'),
    ('seg_0AB9_16.asm', 'A40D', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A410', 'push 5'),
    ('seg_0AB9_16.asm', 'A412', 'call far 232A:076D'),
    ('seg_0AB9_16.asm', 'A417', 'push ax'),
    ('seg_0AB9_16.asm', 'A418', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A41B', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A41F', 'push es'),
    ('seg_0AB9_16.asm', 'A420', 'push di'),
    ('seg_0AB9_16.asm', 'A421', 'call far 232A:00D5'),
    ('seg_0AB9_16.asm', 'A426', 'cmp word ptr [bp - 2], 5'),
    ('seg_0AB9_16.asm', 'A42A', 'jne 0xa40d'),
    ('seg_0AB9_16.asm', 'A42C', 'push 6'),
    ('seg_0AB9_16.asm', 'A42E', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A431', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A435', 'push es'),
    ('seg_0AB9_16.asm', 'A436', 'push di'),
    ('seg_0AB9_16.asm', 'A437', 'call far 232A:00D5'),
    ('seg_0AB9_16.asm', 'A43C', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A43F', 'cwde'),
    ('seg_0AB9_16.asm', 'A440', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A442', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A444', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A448', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A44B', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_16.asm', 'A44F', 'push ax'),
    ('seg_0AB9_16.asm', 'A450', 'call far 1998:0C23'),
    ('seg_0AB9_16.asm', 'A455', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A458', 'cwde'),
    ('seg_0AB9_16.asm', 'A459', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A45B', 'mov byte ptr [di - 0x2f34], 1'),
    ('seg_0AB9_16.asm', 'A460', 'leave'),
    ('seg_0AB9_16.asm', 'A461', 'ret 4'),
    ('seg_0AB9_16.asm', 'A464', 'enter 6, 0'),
    ('seg_0AB9_16.asm', 'A468', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A46B', 'cwde'),
    ('seg_0AB9_16.asm', 'A46C', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A46E', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A470', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_16.asm', 'A475', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'A479', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A47B', 'add di, 0xffc2'),
    ('seg_0AB9_16.asm', 'A47F', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_16.asm', 'A482', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_16.asm', 'A485', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A488', 'cwde'),
    ('seg_0AB9_16.asm', 'A489', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A48B', 'cmp byte ptr [di - 0x2f32], 0'),
    ('seg_0AB9_16.asm', 'A490', 'je 0xa494'),
    ('seg_0AB9_16.asm', 'A492', 'jmp 0xa4ee'),
    ('seg_0AB9_16.asm', 'A494', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_16.asm', 'A499', 'jmp 0xa49e'),
    ('seg_0AB9_16.asm', 'A49B', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A49E', 'push 5'),
    ('seg_0AB9_16.asm', 'A4A0', 'call far 232A:076D'),
    ('seg_0AB9_16.asm', 'A4A5', 'push ax'),
    ('seg_0AB9_16.asm', 'A4A6', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A4A9', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A4AD', 'push es'),
    ('seg_0AB9_16.asm', 'A4AE', 'push di'),
    ('seg_0AB9_16.asm', 'A4AF', 'call far 232A:00F8'),
    ('seg_0AB9_16.asm', 'A4B4', 'cmp word ptr [bp - 2], 5'),
    ('seg_0AB9_16.asm', 'A4B8', 'jne 0xa49b'),
    ('seg_0AB9_16.asm', 'A4BA', 'push 6'),
    ('seg_0AB9_16.asm', 'A4BC', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A4BF', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A4C3', 'push es'),
    ('seg_0AB9_16.asm', 'A4C4', 'push di'),
    ('seg_0AB9_16.asm', 'A4C5', 'call far 232A:00F8'),
    ('seg_0AB9_16.asm', 'A4CA', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A4CD', 'cwde'),
    ('seg_0AB9_16.asm', 'A4CE', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A4D0', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A4D2', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A4D6', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A4D9', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_16.asm', 'A4DD', 'push ax'),
    ('seg_0AB9_16.asm', 'A4DE', 'call far 1998:0C23'),
    ('seg_0AB9_16.asm', 'A4E3', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A4E6', 'cwde'),
    ('seg_0AB9_16.asm', 'A4E7', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A4E9', 'mov byte ptr [di - 0x2f32], 1'),
    ('seg_0AB9_16.asm', 'A4EE', 'leave'),
    ('seg_0AB9_16.asm', 'A4EF', 'ret 4'),
    ('seg_0AB9_16.asm', 'A837', 'push bp'),
    ('seg_0AB9_16.asm', 'A838', 'mov bp, sp'),
    ('seg_0AB9_16.asm', 'A83A', 'imul di, word ptr [bp + 4], 0x19'),
    ('seg_0AB9_16.asm', 'A83E', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'A842', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'A845', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'A849', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A84B', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_16.asm', 'A84F', 'cmp al, 0'),
    ('seg_0AB9_16.asm', 'A851', 'jne 0xa859'),
    ('seg_0AB9_16.asm', 'A853', 'push bp'),
    ('seg_0AB9_16.asm', 'A854', 'call 0xa5be'),
    ('seg_0AB9_16.asm', 'A857', 'jmp 0xa899'),
    ('seg_0AB9_16.asm', 'A859', 'cmp al, 1'),
    ('seg_0AB9_16.asm', 'A85B', 'je 0xa861'),
    ('seg_0AB9_16.asm', 'A85D', 'cmp al, 2'),
    ('seg_0AB9_16.asm', 'A85F', 'jne 0xa87f'),
    ('seg_0AB9_16.asm', 'A861', 'imul di, word ptr [bp + 4], 0x19'),
    ('seg_0AB9_16.asm', 'A865', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'A869', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'A86C', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'A870', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A872', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_16.asm', 'A876', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A878', 'push ax'),
    ('seg_0AB9_16.asm', 'A879', 'push bp'),
    ('seg_0AB9_16.asm', 'A87A', 'call 0xa613'),
    ('seg_0AB9_16.asm', 'A87D', 'jmp 0xa899'),
    ('seg_0AB9_16.asm', 'A87F', 'cmp al, 3'),
    ('seg_0AB9_16.asm', 'A881', 'je 0xa887'),
    ('seg_0AB9_16.asm', 'A883', 'cmp al, 4'),
    ('seg_0AB9_16.asm', 'A885', 'jne 0xa88d'),
    ('seg_0AB9_16.asm', 'A887', 'push bp'),
    ('seg_0AB9_16.asm', 'A888', 'call 0xa741'),
    ('seg_0AB9_16.asm', 'A88B', 'jmp 0xa899'),
    ('seg_0AB9_16.asm', 'A88D', 'cmp al, 0xd'),
    ('seg_0AB9_16.asm', 'A88F', 'je 0xa895'),
    ('seg_0AB9_16.asm', 'A891', 'cmp al, 0xc'),
    ('seg_0AB9_16.asm', 'A893', 'jne 0xa899'),
    ('seg_0AB9_16.asm', 'A895', 'push bp'),
    ('seg_0AB9_16.asm', 'A896', 'call 0xa7bb'),
    ('seg_0AB9_16.asm', 'A899', 'call 0x1164f'),
    ('seg_0AB9_16.asm', 'A89C', 'leave'),
    ('seg_0AB9_16.asm', 'A89D', 'ret 6'),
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
    ('seg_0AB9_03.asm', '1C9E', 'ret 2'),
    ('seg_0AB9_13.asm', '7B7A', 'ret'),
    ('seg_0AB9_03.asm', '1C7B', 'ret 2'),
    ('seg_232A_01.asm', '023F', 'retf'),
    ('seg_0AB9_13.asm', '7CD3', 'ret'),
    ('seg_0AB9_20.asm', 'D901', 'ret 2'),
    ('seg_1998_01.asm', '0818', 'retf 4'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_0AB9_01.asm', '0140', 'ret 4'),
    ('seg_0AB9_03.asm', '1E25', 'ret 2'),
    ('seg_1998_01.asm', '0228', 'retf 2'),
    ('seg_1998_01.asm', '00FD', 'retf 2'),
    ('seg_0AB9_11.asm', '6DBF', 'ret'),
    ('seg_0AB9_03.asm', '1E11', 'ret 2'),
    ('seg_0AB9_03.asm', '1F09', 'retf 4'),
    ('seg_0AB9_03.asm', '1A35', 'ret 2'),
    ('seg_0AB9_11.asm', '69B5', 'ret 2'),
    ('seg_0AB9_04.asm', '2303', 'ret'),
    ('seg_0AB9_10.asm', '5B51', 'ret'),
    ('seg_0AB9_16.asm', 'A610', 'ret 2'),
    ('seg_0AB9_16.asm', 'A73E', 'ret 4'),
    ('seg_0AB9_16.asm', 'A7B8', 'ret 2'),
    ('seg_0AB9_16.asm', 'A834', 'ret 2'),
    ('seg_0AB9_03.asm', '199F', 'ret'),
    ('seg_0AB9_03.asm', '19C9', 'ret'),
    ('seg_24BC_01.asm', '0274', 'retf 4'),
    ('seg_0AB9_11.asm', '67CD', 'retf 4'),
    ('seg_0AB9_11.asm', '6486', 'retf 4'),
    ('seg_0AB9_11.asm', '6932', 'retf 4'),
    ('seg_24BC_02.asm', '0D3C', 'retf 2'),
    ('seg_1B55_08.asm', '4E7E', 'retf 2'),
    ('seg_1998_02.asm', '0C77', 'retf 4'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
]
FUZZ = [(1, 250), (2, 250), (3, 250)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG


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
    """(routine, args, regions, rows8, rows15, clubs, bank, rets, ax0)."""
    name = rng.choice(NAMES)
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}

    def put(a, v):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v & 0xFF

    def putw(a, v):
        put(a, v)
        put(a + 1, v >> 8)
    small = lambda: rng.choice([0, 1, 2, 3, 7, 11, 12, 21, 22, rng.randrange(0, 30)])
    for a in (0xD09F, 0xD0A0, 0xD0A1):
        put(a, small())
    for i in range(0, 40):
        putw(0xCCEF + 25 * i + 0xE, rng.randrange(0x40))
    for a, choices in ((0xD0B8, [0, 1, 1]), (0xD0B9, [0, 1]), (0xD074, [0, 0, 1]), (0xD1CB, [0, 1]), (0xD0AD, [0, 1]), (0xD0AC, [0, 1, 5, 0x1F, 0x80, 0xFF]), (0xD28, [0, 3, 7]),
                       (0xD56, [0, 5, 6, 12]), (0xD57, [0, 5, 6, 12]), (0xD0CC, [0, 0, 1]), (0xD0CD, [0, 0, 1]), (0xD0CE, [0, 0, 1]), (0xD0CF, [0, 0, 1]), (0xD0CB, [0, 1]), (0xD0CA, [0, 1])):
        put(a, rng.choice(choices))
    for a, choices in ((0xD0B0, [0, 0, 1, 5]), (0xD0AE, [0, 0, 1, 2, 0x1F, 0x100, 5]), (0xD0B4, [0, 0, 1]), (0xD0B2, [0, 0x7F, 0x80, 0x81, 5]), (0xD6E4, [1, 2, 5, 9]), (0xD6E6, [1, 2, 5, 9])):
        putw(a, rng.choice(choices))
    if name in ('A3D6', 'A464'):
        putw(0xD6E4, rng.choice([1, 2, 5, 9]))
        putw(0xD6E6, rng.choice([1, 2, 5, 9]))
        putw(0xD6E2, rng.choice([1, 2, 5, 9]))
    rows8 = bytes(rng.choice([0, 1, 2, 3, 4, 5, 0xC, 0xD, rng.randrange(256)]) for _ in range(ORACLE.TABLE_SIZE))
    rows15 = bytes(rng.choice([0, 1, 2, 0x1D, 0x1E, 0x1F, rng.randrange(256)]) for _ in range(ORACLE.TABLE_SIZE))
    clubs = bytes(rng.randrange(256) for _ in range(ORACLE.TABLE_SIZE))
    bank = bytes(rng.randrange(256) for _ in range(ORACLE.BANK_SIZE))
    ah = lambda: 256 * rng.randrange(256)
    rets = {k: [rng.choice([0, 1, 2, 0x80, 0xFF, rng.randrange(256)]) + ah() for _ in range(60)] for k in ORACLE.STUBS}
    for k in ('6D83', '0259', '0D1C', '1ECC'):
        rets[k] = [rng.choice([0, 1, 1, 0x80, 0x100]) + ah() for _ in range(60)]
    rets['1C1E'] = [rng.choice([0, 0, 1]) + ah() for _ in range(60)]
    rets['19A0'] = [rng.choice([0, 1, 1, 2, 3, 4, 5, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(60)]
    rets['076D'] = [rng.randrange(0, 10) for _ in range(60)]
    rets['4E0C'] = [rng.randrange(0, 256) + ah() for _ in range(60)]
    args = [rng.choice([0, 1, 0xFF, 0x100, 0x1FF, rng.randrange(65536)]) for _ in range(3)]
    if name in ('A3D6', 'A464'):
        args[0] = rng.choice([0, 1, 0, 1, 0xFF, 0x100, 0x101])
    if name == 'A837':
        args[2] = rng.randrange(0, 36)
    return name, args, {lo: bytes(raw) for lo, raw in regions.items()}, rows8, rows15, clubs, bank, rets, rng.randrange(65536)


SCENE = []


def machine(name, args, regions, rows8, rows15, clubs, bank, rets, ax0):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rows8, rows15, clubs, bank, rets, ax0)


def value_of(name, out, model=MODEL):
    """The byte `7B7B` leaves in AL (the high byte of AX is stale), none for a procedure."""
    return out['ax'] & 0xFF if name in model.VALUES else None


def differs(want, got, name, model=MODEL):
    return ('error' in want or value_of(name, want, model) != got['value'] or want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['clubs'] != got['clubs']
            or want['calls'] != got['calls'] or not want['balanced'])


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: the value, the rows, the club rows, every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, rows8, rows15, clubs, bank, rets, ax0 in cases:
        want = machine(name, args, regions, rows8, rows15, clubs, bank, rets, ax0)
        try:
            got = model.rule(name, args, regions, rows8, rows15, clubs, bank, rets)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got["calls"]}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
T = {0xD09F: 3, 0xD0A0: 5, 0xD0A1: 7, 0xD56: 5, 0xD57: 6}
TW = {0xD6E4: 2, 0xD6E6: 3}
RECS = {0xCCEF + 25 * i + 0xE: i for i in range(0, 40)}      # the record i names the row i of the 8- and 15-byte tables


def W(b=None, w=None):
    return state({**T, **(b or {})}, {**TW, **RECS, **(w or {})})


def rows(table, size, fill=0):
    """A table of `size` bytes with the given {offset: value}."""
    raw = bytearray([fill]) * size
    for k, v in table.items():
        raw[k] = v
    return bytes(raw)


def N(claim, name, args=(), regions=None, rows8=bytes(0x400), rows15=bytes(0x400), clubs=bytes(0x400), bank=bytes([7, 8, 9] + [0] * 13), rets=NO, ax0=0xBEEF):
    return (claim, name, list(args), W() if regions is None else regions, rows8, rows15, clubs, bank, rets, ax0)


NAMED = [   # (claim, routine, args, regions, rows8, rows15, clubs, bank, rets, ax0)
    N('7D53: with D074 clear: D0B8 := 0, 1C7E(3), CF53 := 0, 7A02() and 1C1E(4) until the latter is true, then 232A:022E', '7D53', regions=W(b={0xD0B8: 1, 0xCF53: 1}), rets={'1C1E': [0, 0, 1]}),
    N('7D53: with D074 set no key is waited for', '7D53', regions=W(b={0xD074: 1, 0xD0B8: 1, 0xCF53: 1})),
    N('7DD3: every record\'s row byte +8 of 1 ... 30 grows by 2 (0 and 31 do not); D0BA := 1; the screen copies 0A12, 045C(1, 0), 0A12 back, D09F, D0BE := 0x50, 7C3F', '7DD3',
      regions=W(b={0xD0AD: 0, 0xD1CB: 0}, w={0xDD58: 0x1111, 0xDD5A: 0x2222, 0xDD60: 0x3333, 0xDD62: 0x4444}), rows15=rows({15 * i + 8: v for i, v in zip(range(1, 8), (0, 1, 2, 0x1D, 0x1E, 0x1F, 0x20))}, 0x400)),
    N('7DD3: with D1CB set D5D6(0) is asked; D0AD set takes the first side\'s slot', '7DD3', regions=W(b={0xD0AD: 1, 0xD1CB: 1}, w={0xDD58: 5, 0xDD5A: 6, 0xDD60: 7, 0xDD62: 8})),
    N('7B7B: while D0B8 is 0 nothing happens and AL is 0', '7B7B', regions=W(b={0xD0B8: 0})),
    N('7B7B: a pause (D0B0 above 0) is counted down', '7B7B', regions=W(b={0xD0B8: 1}, w={0xD0B0: 3, 0xD0AE: 5})),
    N('7B7B: the clock runs: D0AE counts down, D0B2 up (to 0x80), 00D6(D0AE, 3), D0B0 := the byte 0D28, and unless D0AE equals the byte D0AC AL is 0', '7B7B',
      regions=W(b={0xD0B8: 1, 0xD0AC: 9, 0xD28: 6}, w={0xD0AE: 5, 0xD0B2: 7})),
    N('7B7B: D0AE reaching D0AC ends the phase: 1E14(0x40), CF51 := 0, 01E0(3), 00D6(bank byte +2), 01E0(6), AL = 1', '7B7B', regions=W(b={0xD0B8: 1, 0xD0AC: 4, 0xD28: 1, 0xCF51: 9}, w={0xD0AE: 5, 0xD0B2: 7})),
    N('7B7B: with D0AE and D0B4 both 0 D0B9 is set and the end comes with 1E14(0x3F)', '7B7B', regions=W(b={0xD0B8: 1, 0xD0AC: 77}, w={0xD0AE: 0, 0xD0B4: 0})),
    N('7B7B: with D0AE at 0 D0B4 counts down instead', '7B7B', regions=W(b={0xD0B8: 1, 0xD0AC: 0}, w={0xD0AE: 0, 0xD0B4: 3, 0xD0B2: 0x80})),
    N('6DC0: with 6D83 true nothing happens', '6DC0', regions=W(b={0xD0A0: 1}), rets={'6D83': [1]}),
    N('6DC0: the chosen mate D0A1 becomes the target; 1DE2(0x36), 1A18(1ECC < 0), 6935(0), CF46 := the word D0AA, D09F := target - 11 (target 12 or more: +11 below), 21D7, 5B21', '6DC0',
      regions=W(b={0xD0A1: 14}, w={0xD0AA: 0x1234}), rets={'1ECC': [0x80]}),
    N('6DC0: a target below 12 adds 11 to the slot of the other side', '6DC0', regions=W(b={0xD0A1: 5}, w={0xD0AA: 0x4321}), rets={'1ECC': [1]}),
    N('69B8: a fresh (19A0 below 4) target uses 0259(5, the row byte +0xB): true 6589, false 63E3', '69B8', regions=W(b={0xD0A0: 4, 0xD09F: 6}), rows15=rows({15 * 4 + 0xB: 9}, 0x400), rets={'19A0': [2, 2], '0259': [1]}),
    N('69B8: false: 63E3', '69B8', regions=W(b={0xD0A0: 4}), rets={'19A0': [0, 0], '0259': [0]}),
    N('69B8: 19A0 of 4 or more: a draw 0D1C(0x20) true gives 6589', '69B8', regions=W(b={0xD0A0: 4}), rets={'19A0': [4, 4], '0D1C': [1]}),
    N('69B8: 19A0 of 4 or more and the draw false: nothing', '69B8', regions=W(b={0xD0A0: 4}), rets={'19A0': [5, 5], '0D1C': [0]}),
    N('69B8: with the second 19A0 equal to 1 the two records\' 4E0C are compared: the target\'s larger gives 6849(target), else 6849(actor)', '69B8', regions=W(b={0xD0A0: 4, 0xD09F: 6}),
      rets={'19A0': [5, 1], '0D1C': [0], '4E0C': [3, 9]}),
    N('69B8: ... the actor\'s larger: 6849(actor)', '69B8', regions=W(b={0xD0A0: 4, 0xD09F: 6}), rets={'19A0': [5, 1], '0D1C': [0], '4E0C': [9, 3]}),
    N('A3D6: with the side\'s flag (D0CC) set nothing happens', 'A3D6', [0, 0], W(b={0xD0CC: 1})),
    N('A3D6: five draws set bits (232A:00D5) of the club row\'s byte +0x39, then bit 6; 1998:0C23(club, the byte); D0CC := 1', 'A3D6', [0, 0], W(b={0xD0CC: 0}), clubs=rows({62 * 1 + 0x39 - 0: 0x80}, 0x400), rets={'076D': [1, 2, 3, 3, 4]}),
    N('A3D6: the second side', 'A3D6', [1, 0], W(b={0xD0CD: 0}), rets={'076D': [8, 7, 6, 5, 0]}),
    N('A464: the bits are cleared by 232A:00F8 and the flag D0CE is set', 'A464', [0, 0], W(b={0xD0CE: 0}), clubs=rows({62 * 1 + 0x39: 0xFF}, 0x400), rets={'076D': [1, 2, 3, 3, 4]}),
    N('A464: with D0CE set nothing happens', 'A464', [0, 0], W(b={0xD0CE: 1})),
    N('A837: a row of kind 0 asks A5BE; 164F follows every kind', 'A837', [0, 0, 5], W(), rows8=rows({8 * 5 + 6: 0}, 0x400)),
    N('A837: kind 1 and 2 ask A613(kind)', 'A837', [0, 0, 5], W(), rows8=rows({8 * 5 + 6: 2}, 0x400)),
    N('A837: kind 3 and 4 ask A741', 'A837', [0, 0, 5], W(), rows8=rows({8 * 5 + 6: 3}, 0x400)),
    N('A837: kinds 0xC and 0xD ask A7BB', 'A837', [0, 0, 5], W(), rows8=rows({8 * 5 + 6: 0xD}, 0x400)),
    N('A837: another kind asks only 164F', 'A837', [0, 0, 5], W(), rows8=rows({8 * 5 + 6: 5}, 0x400)),
]


def B(name, args=(), regions=None, rows8=bytes(0x400), rows15=bytes(0x400), clubs=bytes(0x400), bank=bytes([7, 8, 9] + [0] * 13), rets=NO):
    return N('b', name, args, regions, rows8, rows15, clubs, bank, rets)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for d074 in (0, 1, 0xFF):
        for wait in ([1], [0, 1], [0x100, 0x1FF, 1]):
            cases.append(B('7D53', regions=W(b={0xD074: d074, 0xD0B8: 1, 0xCF53: 1}), rets={'1C1E': wait}))
    for d1cb in (0, 1):
        for d0ad in (0, 1, 2):
            for byte in (0, 1, 2, 0x1D, 0x1E, 0x1F, 0x20, 0xFF):
                cases.append(B('7DD3', regions=W(b={0xD0AD: d0ad, 0xD1CB: d1cb}, w={0xDD58: 0x8001, 0xDD5A: 0x7002, 0xDD60: 0x9003, 0xDD62: 0x6004}), rows15=rows({15 * i + 8: byte for i in range(1, 23)}, 0x400)))
    for d0b8 in (0, 1):
        for pause in (0, 1, 2, 0x100, 0x101):
            for d0ae, d0b4 in ((0, 0), (1, 0), (0, 1), (5, 5), (0x100, 0)):
                for d0b2 in (0, 0x7F, 0x80, 0x81):
                    for d0ac in (0, 4, 5, 0x80, 0xFB, 0xFF):
                        cases.append(B('7B7B', regions=W(b={0xD0B8: d0b8, 0xD0AC: d0ac, 0xD28: 6, 0xCF51: 7}, w={0xD0B0: pause, 0xD0AE: d0ae, 0xD0B4: d0b4, 0xD0B2: d0b2})))
    for d0ae in (1, 2, 4, 5, 0xFF, 0x100, 0xFFFB):
        for d0ac in (0, 1, 4, 5, 0x80, 0xFB, 0xFF):
            cases.append(B('7B7B', regions=W(b={0xD0B8: 1, 0xD0AC: d0ac, 0xD28: 0}, w={0xD0AE: d0ae + 1, 0xD0B4: 1, 0xD0B2: 5})))
    for six in (0, 1, 0x100):
        for target in (0, 1, 11, 12, 13):
            for mate in (0, 5, 11, 12, 13):
                for ecc in (0, 1, 0x7F, 0x80, 0xFF, 0x180):
                    cases.append(B('6DC0', regions=W(b={0xD0A0: target, 0xD0A1: mate, 0xD09F: 3}, w={0xD0AA: 0x4242}), rets={'6D83': [six], '1ECC': [ecc]}))
    for a in (0, 1, 3, 4, 5, 0x7FFF, 0x8000, 0xFFFF):
        for b in (0, 1, 2):
            for c in (0, 1, 0x100):
                for d in (0, 1, 2, 0x100):
                    cases.append(B('69B8', regions=W(b={0xD0A0: 4, 0xD09F: 6}), rows15=rows({15 * 4 + 0xB: 7}, 0x400), rets={'19A0': [a, d if b else 1], '0259': [c], '0D1C': [c], '4E0C': [b, 3 - b]}))
    for first, second in ((0, 0), (1, 2), (2, 1), (0x1FF, 0x100), (0x100, 0x1FF), (5, 5)):
        for d in (1, 0x101, 2):
            cases.append(B('69B8', regions=W(b={0xD0A0: 4, 0xD09F: 6}), rets={'19A0': [9, d], '4E0C': [first, second]}))
    for name in ('A3D6', 'A464'):
        flag = 0xD0CC if name == 'A3D6' else 0xD0CE
        for side in (0, 1, 0xFF, 0x100, 0x101):
            for f in (0, 1, 0xFF):
                for draws in ([1, 2, 3, 4, 5], [8, 8, 8, 8, 8], [0, 0, 0, 0, 0], [9, 9, 9, 9, 9], [6, 7, 8, 1, 2]):
                    cases.append(B(name, [side, 0], W(b={flag + (side if side < 2 else -1 if side == 0xFF else side & 1): f, 0xD0CB: 0}, w={0xD6E4: 1, 0xD6E6: 2, 0xD6E2: 3}), clubs=bytes(range(256)) * 4, rets={'076D': draws}))
    for kind in (0, 1, 2, 3, 4, 5, 6, 0xB, 0xC, 0xD, 0xE, 0xFF):
        for idx in (0, 5, 35):
            cases.append(B('A837', [1, 2, idx], W(), rows8=rows({8 * (idx & 0x3F) + 6: kind}, 0x400)))
    return cases



def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, rows8, rows15, clubs, bank, rets, ax0 in (NAMED if named is None else named):
        want = machine(name, args, regions, rows8, rows15, clubs, bank, rets, ax0)
        got = model.rule(name, args, regions, rows8, rows15, clubs, bank, rets)
        if differs(want, got, name, model):
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rows8, rows15, clubs, bank, rets, ax0 in NAMED:
        out = machine(name, args, regions, rows8, rows15, clubs, bank, rets, ax0)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'value': value_of(name, out), 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']), 'clubs': digest(out['clubs']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T284', 'what': 'the effects of the routines 0AB9:69B8 ... A837 run as machine code from the listing bytes (the value, the calls to the stubbed routines, digests of the rows, the club rows and the data windows after)', 'cases': cases}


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
    print(f'T284 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
