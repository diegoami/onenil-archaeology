#!/usr/bin/env python3
"""T361: the match engine's per-player action mark `0AB9:293A`: the listing it is run from (with the runtime's draw wrapper and 32-bit product), the rule (`model.py`) and the routine's machine code.

    python3 runs/T361/check.py --check       the listing (digests of the routine, `232A:076D` and `26C9:0A2A`, every instruction of `293A`), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the calls to the stubs, the data segment, the stack)
    python3 runs/T361/check.py --record      write mark-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't361_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'mark-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '293A'): ('seg_0AB9_05.asm', '1583780359982d523f6596b7475c7aba835cfe1639092aedaf45ad75fbf1e9c9', 281),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_05.asm', '293A', 'enter 4, 0'),
    ('seg_0AB9_05.asm', '293E', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_05.asm', '2943', 'jbe 0x294b'),
    ('seg_0AB9_05.asm', '2945', 'call 0x6dc0'),
    ('seg_0AB9_05.asm', '2948', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '294B', 'imul di, word ptr [bp + 0xa], 0x19'),
    ('seg_0AB9_05.asm', '294F', 'mov ax, word ptr [di - 0x3311]'),
    ('seg_0AB9_05.asm', '2953', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2956', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2959', 'imul di, word ptr [bp + 0xa], 0x19'),
    ('seg_0AB9_05.asm', '295D', 'add di, 0xccef'),
    ('seg_0AB9_05.asm', '2961', 'push ds'),
    ('seg_0AB9_05.asm', '2962', 'push di'),
    ('seg_0AB9_05.asm', '2963', 'push cs'),
    ('seg_0AB9_05.asm', '2964', 'call 0x20f5'),
    ('seg_0AB9_05.asm', '2967', 'or al, al'),
    ('seg_0AB9_05.asm', '2969', 'je 0x296e'),
    ('seg_0AB9_05.asm', '296B', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '296E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2971', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_05.asm', '2975', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2977', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '297A', 'jne 0x299e'),
    ('seg_0AB9_05.asm', '297C', 'call 0x19a0'),
    ('seg_0AB9_05.asm', '297F', 'inc ax'),
    ('seg_0AB9_05.asm', '2980', 'push ax'),
    ('seg_0AB9_05.asm', '2981', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2984', 'push es'),
    ('seg_0AB9_05.asm', '2985', 'push di'),
    ('seg_0AB9_05.asm', '2986', 'push cs'),
    ('seg_0AB9_05.asm', '2987', 'call 0x1ecc'),
    ('seg_0AB9_05.asm', '298A', 'cwde'),
    ('seg_0AB9_05.asm', '298B', 'pop dx'),
    ('seg_0AB9_05.asm', '298C', 'mul dx'),
    ('seg_0AB9_05.asm', '298E', 'cdq'),
    ('seg_0AB9_05.asm', '298F', 'mov cx, 2'),
    ('seg_0AB9_05.asm', '2992', 'idiv cx'),
    ('seg_0AB9_05.asm', '2994', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '2997', 'mov byte ptr [0xcf54], 0'),
    ('seg_0AB9_05.asm', '299C', 'jmp 0x29e0'),
    ('seg_0AB9_05.asm', '299E', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_05.asm', '29A1', 'cwde'),
    ('seg_0AB9_05.asm', '29A2', 'cdq'),
    ('seg_0AB9_05.asm', '29A3', 'xor ax, dx'),
    ('seg_0AB9_05.asm', '29A5', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '29A7', 'cmp ax, 0x19'),
    ('seg_0AB9_05.asm', '29AA', 'jge 0x29e0'),
    ('seg_0AB9_05.asm', '29AC', 'imul di, word ptr [bp + 0xa], 0x19'),
    ('seg_0AB9_05.asm', '29B0', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_05.asm', '29B4', 'shl ax, 3'),
    ('seg_0AB9_05.asm', '29B7', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_05.asm', '29BB', 'add di, ax'),
    ('seg_0AB9_05.asm', '29BD', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_05.asm', '29C1', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '29C3', 'push ax'),
    ('seg_0AB9_05.asm', '29C4', 'call far 232A:076D'),
    ('seg_0AB9_05.asm', '29C9', 'push ax'),
    ('seg_0AB9_05.asm', '29CA', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '29CD', 'push es'),
    ('seg_0AB9_05.asm', '29CE', 'push di'),
    ('seg_0AB9_05.asm', '29CF', 'push cs'),
    ('seg_0AB9_05.asm', '29D0', 'call 0x1ecc'),
    ('seg_0AB9_05.asm', '29D3', 'cwde'),
    ('seg_0AB9_05.asm', '29D4', 'pop dx'),
    ('seg_0AB9_05.asm', '29D5', 'mul dx'),
    ('seg_0AB9_05.asm', '29D7', 'cdq'),
    ('seg_0AB9_05.asm', '29D8', 'mov cx, 4'),
    ('seg_0AB9_05.asm', '29DB', 'idiv cx'),
    ('seg_0AB9_05.asm', '29DD', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '29E0', 'imul di, word ptr [bp + 0xa], 0x19'),
    ('seg_0AB9_05.asm', '29E4', 'mov byte ptr [di - 0x32fe], 5'),
    ('seg_0AB9_05.asm', '29E9', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '29EC', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_05.asm', '29EF', 'cmp byte ptr [0xd1c8], 0'),
    ('seg_0AB9_05.asm', '29F4', 'je 0x2a06'),
    ('seg_0AB9_05.asm', '29F6', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '29F9', 'push 0xb'),
    ('seg_0AB9_05.asm', '29FB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '29FE', 'push es'),
    ('seg_0AB9_05.asm', '29FF', 'push di'),
    ('seg_0AB9_05.asm', '2A00', 'push cs'),
    ('seg_0AB9_05.asm', '2A01', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2A04', 'jmp 0x2a14'),
    ('seg_0AB9_05.asm', '2A06', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2A09', 'push 6'),
    ('seg_0AB9_05.asm', '2A0B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2A0E', 'push es'),
    ('seg_0AB9_05.asm', '2A0F', 'push di'),
    ('seg_0AB9_05.asm', '2A10', 'push cs'),
    ('seg_0AB9_05.asm', '2A11', 'call 0x2625'),
    ('seg_0AB9_05.asm', '2A14', 'mov ax, word ptr [0xd0a6]'),
    ('seg_0AB9_05.asm', '2A17', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2A1A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2A1D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_05.asm', '2A21', 'xor ah, ah'),
    ('seg_0AB9_05.asm', '2A23', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_05.asm', '2A26', 'je 0x2a2b'),
    ('seg_0AB9_05.asm', '2A28', 'jmp 0x2b23'),
    ('seg_0AB9_05.asm', '2A2B', 'cmp word ptr [0xcf4f], 0'),
    ('seg_0AB9_05.asm', '2A30', 'jne 0x2a35'),
    ('seg_0AB9_05.asm', '2A32', 'jmp 0x2b23'),
    ('seg_0AB9_05.asm', '2A35', 'push 3'),
    ('seg_0AB9_05.asm', '2A37', 'call far 24BC:0D1C'),
    ('seg_0AB9_05.asm', '2A3C', 'or al, al'),
    ('seg_0AB9_05.asm', '2A3E', 'jne 0x2a43'),
    ('seg_0AB9_05.asm', '2A40', 'jmp 0x2b23'),
    ('seg_0AB9_05.asm', '2A43', 'cmp word ptr [0xcf51], 2'),
    ('seg_0AB9_05.asm', '2A48', 'jbe 0x2a57'),
    ('seg_0AB9_05.asm', '2A4A', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_05.asm', '2A4D', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2A4F', 'mov cx, 3'),
    ('seg_0AB9_05.asm', '2A52', 'div cx'),
    ('seg_0AB9_05.asm', '2A54', 'mov word ptr [0xcf51], ax'),
    ('seg_0AB9_05.asm', '2A57', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_05.asm', '2A5A', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2A5D', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2A62', 'cwde'),
    ('seg_0AB9_05.asm', '2A63', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2A65', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '2A69', 'cwde'),
    ('seg_0AB9_05.asm', '2A6A', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_05.asm', '2A6D', 'cmp word ptr [0xcf4f], 0'),
    ('seg_0AB9_05.asm', '2A72', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2A74', 'jle 0x2a77'),
    ('seg_0AB9_05.asm', '2A76', 'inc ax'),
    ('seg_0AB9_05.asm', '2A77', 'cwde'),
    ('seg_0AB9_05.asm', '2A78', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2A7A', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '2A7E', 'cwde'),
    ('seg_0AB9_05.asm', '2A7F', 'add word ptr [0xcf4f], ax'),
    ('seg_0AB9_05.asm', '2A83', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_05.asm', '2A86', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2A88', 'mov cx, ax'),
    ('seg_0AB9_05.asm', '2A8A', 'mov bx, dx'),
    ('seg_0AB9_05.asm', '2A8C', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_05.asm', '2A8F', 'cdq'),
    ('seg_0AB9_05.asm', '2A90', 'call far 26C9:0A2A'),
    ('seg_0AB9_05.asm', '2A95', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '2A98', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_05.asm', '2A9B', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2A9D', 'mov cx, ax'),
    ('seg_0AB9_05.asm', '2A9F', 'mov bx, dx'),
    ('seg_0AB9_05.asm', '2AA1', 'mov ax, word ptr [0xcf4d]'),
    ('seg_0AB9_05.asm', '2AA4', 'cdq'),
    ('seg_0AB9_05.asm', '2AA5', 'call far 26C9:0A2A'),
    ('seg_0AB9_05.asm', '2AAA', 'add byte ptr [bp - 2], al'),
    ('seg_0AB9_05.asm', '2AAD', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2AB0', 'call far 1998:084B'),
    ('seg_0AB9_05.asm', '2AB5', 'or al, al'),
    ('seg_0AB9_05.asm', '2AB7', 'jne 0x2af3'),
    ('seg_0AB9_05.asm', '2AB9', 'push 0xe'),
    ('seg_0AB9_05.asm', '2ABB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_05.asm', '2ABE', 'push es'),
    ('seg_0AB9_05.asm', '2ABF', 'push di'),
    ('seg_0AB9_05.asm', '2AC0', 'push cs'),
    ('seg_0AB9_05.asm', '2AC1', 'call 0x1bd6'),
    ('seg_0AB9_05.asm', '2AC4', 'or al, al'),
    ('seg_0AB9_05.asm', '2AC6', 'je 0x2af3'),
    ('seg_0AB9_05.asm', '2AC8', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2ACB', 'cwde'),
    ('seg_0AB9_05.asm', '2ACC', 'cdq'),
    ('seg_0AB9_05.asm', '2ACD', 'xor ax, dx'),
    ('seg_0AB9_05.asm', '2ACF', 'sub ax, dx'),
    ('seg_0AB9_05.asm', '2AD1', 'cmp ax, 8'),
    ('seg_0AB9_05.asm', '2AD4', 'jle 0x2add'),
    ('seg_0AB9_05.asm', '2AD6', 'xor ax, ax'),
    ('seg_0AB9_05.asm', '2AD8', 'mov word ptr [0xcf4d], ax'),
    ('seg_0AB9_05.asm', '2ADB', 'jmp 0x2af3'),
    ('seg_0AB9_05.asm', '2ADD', 'cmp word ptr [0xcf4f], 0'),
    ('seg_0AB9_05.asm', '2AE2', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2AE4', 'jge 0x2ae7'),
    ('seg_0AB9_05.asm', '2AE6', 'inc ax'),
    ('seg_0AB9_05.asm', '2AE7', 'cwde'),
    ('seg_0AB9_05.asm', '2AE8', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2AEA', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_05.asm', '2AEE', 'cwde'),
    ('seg_0AB9_05.asm', '2AEF', 'add word ptr [0xcf4f], ax'),
    ('seg_0AB9_05.asm', '2AF3', 'mov ax, word ptr [0xcf46]'),
    ('seg_0AB9_05.asm', '2AF6', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_05.asm', '2AF9', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_05.asm', '2AFC', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2AFE', 'mov cx, ax'),
    ('seg_0AB9_05.asm', '2B00', 'mov bx, dx'),
    ('seg_0AB9_05.asm', '2B02', 'mov ax, word ptr [0xcf4f]'),
    ('seg_0AB9_05.asm', '2B05', 'cdq'),
    ('seg_0AB9_05.asm', '2B06', 'call far 26C9:0A2A'),
    ('seg_0AB9_05.asm', '2B0B', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_05.asm', '2B0E', 'mov ax, word ptr [0xcf51]'),
    ('seg_0AB9_05.asm', '2B11', 'xor dx, dx'),
    ('seg_0AB9_05.asm', '2B13', 'mov cx, ax'),
    ('seg_0AB9_05.asm', '2B15', 'mov bx, dx'),
    ('seg_0AB9_05.asm', '2B17', 'mov ax, word ptr [0xcf4d]'),
    ('seg_0AB9_05.asm', '2B1A', 'cdq'),
    ('seg_0AB9_05.asm', '2B1B', 'call far 26C9:0A2A'),
    ('seg_0AB9_05.asm', '2B20', 'add byte ptr [bp - 2], al'),
    ('seg_0AB9_05.asm', '2B23', 'mov di, 0xcf46'),
    ('seg_0AB9_05.asm', '2B26', 'push ds'),
    ('seg_0AB9_05.asm', '2B27', 'push di'),
    ('seg_0AB9_05.asm', '2B28', 'call far 1998:0B3F'),
    ('seg_0AB9_05.asm', '2B2D', 'cmp ax, 0x14'),
    ('seg_0AB9_05.asm', '2B30', 'ja 0x2b57'),
    ('seg_0AB9_05.asm', '2B32', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_05.asm', '2B35', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_05.asm', '2B39', 'je 0x2b53'),
    ('seg_0AB9_05.asm', '2B3B', 'mov di, 0xcf46'),
    ('seg_0AB9_05.asm', '2B3E', 'push ds'),
    ('seg_0AB9_05.asm', '2B3F', 'push di'),
    ('seg_0AB9_05.asm', '2B40', 'call far 1998:0B3F'),
    ('seg_0AB9_05.asm', '2B45', 'cmp ax, 0xa'),
    ('seg_0AB9_05.asm', '2B48', 'jbe 0x2b53'),
    ('seg_0AB9_05.asm', '2B4A', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2B4F', 'or al, al'),
    ('seg_0AB9_05.asm', '2B51', 'jne 0x2b57'),
    ('seg_0AB9_05.asm', '2B53', 'mov al, 0'),
    ('seg_0AB9_05.asm', '2B55', 'jmp 0x2b59'),
    ('seg_0AB9_05.asm', '2B57', 'mov al, 1'),
    ('seg_0AB9_05.asm', '2B59', 'mov byte ptr [0xcf54], al'),
    ('seg_0AB9_05.asm', '2B5C', 'cmp byte ptr [0xd0a0], 0'),
    ('seg_0AB9_05.asm', '2B61', 'jne 0x2b75'),
    ('seg_0AB9_05.asm', '2B63', 'call far 24BC:0D3F'),
    ('seg_0AB9_05.asm', '2B68', 'cwde'),
    ('seg_0AB9_05.asm', '2B69', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2B6B', 'mov al, byte ptr [di + 0xa22]'),
    ('seg_0AB9_05.asm', '2B6F', 'push ax'),
    ('seg_0AB9_05.asm', '2B70', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2B73', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '2B75', 'mov al, byte ptr [0xd0a0]'),
    ('seg_0AB9_05.asm', '2B78', 'cmp al, byte ptr [0xd09f]'),
    ('seg_0AB9_05.asm', '2B7C', 'jne 0x2b93'),
    ('seg_0AB9_05.asm', '2B7E', 'push word ptr [bp - 2]'),
    ('seg_0AB9_05.asm', '2B81', 'call far 1998:084B'),
    ('seg_0AB9_05.asm', '2B86', 'cwde'),
    ('seg_0AB9_05.asm', '2B87', 'mov di, ax'),
    ('seg_0AB9_05.asm', '2B89', 'mov al, byte ptr [di + 0xa24]'),
    ('seg_0AB9_05.asm', '2B8D', 'push ax'),
    ('seg_0AB9_05.asm', '2B8E', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2B91', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '2B93', 'cmp byte ptr [0xd0bb], 8'),
    ('seg_0AB9_05.asm', '2B98', 'jne 0x2ba1'),
    ('seg_0AB9_05.asm', '2B9A', 'push 3'),
    ('seg_0AB9_05.asm', '2B9C', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2B9F', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '2BA1', 'cmp byte ptr [0xcf54], 0'),
    ('seg_0AB9_05.asm', '2BA6', 'je 0x2baf'),
    ('seg_0AB9_05.asm', '2BA8', 'push 0xa'),
    ('seg_0AB9_05.asm', '2BAA', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2BAD', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '2BAF', 'cmp byte ptr [0xd0bb], 7'),
    ('seg_0AB9_05.asm', '2BB4', 'jne 0x2bbd'),
    ('seg_0AB9_05.asm', '2BB6', 'push 9'),
    ('seg_0AB9_05.asm', '2BB8', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2BBB', 'jmp 0x2bc2'),
    ('seg_0AB9_05.asm', '2BBD', 'push 8'),
    ('seg_0AB9_05.asm', '2BBF', 'call 0x1db7'),
    ('seg_0AB9_05.asm', '2BC2', 'leave'),
    ('seg_0AB9_05.asm', '2BC3', 'retf 6'),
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


BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, rows, rec, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, rows, rec, script)


def compare(name, args, ds, rows, rec, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the stack."""
    want = machine(name, args, ds, rows, rec, script)
    try:
        calls, d2 = model.rule(name, list(args), ds, rows, rec, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [n[1:] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

WORDS = [0, 1, 2, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F, 0xFFFF, 0x8000]          # answers with a stale high byte
SIGNED_BYTES = [0, 1, 2, 3, 0x7F, 0x80, 0xFF, 0xFE, 0x101, 0x1FF, 0xFF80]
LOCALS = [0, 1, 0x18, 0x19, 0x1A, 0x7F, 0x80, 0xE6, 0xE7, 0xE8, 0xFF]
RECORDS = 0xCCEF


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def case(i=3, put=None, rows=None, rec=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return '293A', (i,), bytes(ds), bytes(rows or b'').ljust(ORACLE.ROWS_SIZE, b'\0'), bytes(rec or b'').ljust(ORACLE.REC_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    i = rng.choice([0, 1, 2, 3, 5, 0x20, 0x100, 0x1FF])
    me = (RECORDS + 0x19 * i) & 0xFFFF
    put = {}
    for at in range(0xA2B8, 0xA3B8):                                   # the signed tables the routine indexes
        put[at] = rng.randrange(256)
    for at in range(0x9A0, 0xAA8):
        put[at] = rng.randrange(256)
    put[0xD0A1] = rng.choice([0, 0, 0, 0, 1, 0xFF])
    put[0xD0A0] = rng.choice([0, 1, 2, 7, 0xFF, i & 0xFF])
    put[0xD09F] = rng.choice([0, 1, 2, 7, put[0xD0A0]])
    put[0xD0BB] = rng.choice([0, 7, 8, 9])
    put[0xD1C8] = rng.choice([0, 1])
    put[0xCF54] = rng.choice([0, 1])
    word(put, 0xCF46, rng.choice(WORDS))
    word(put, 0xCF4D, rng.choice(WORDS))
    word(put, 0xCF4F, rng.choice([0, 1, 0xFFFF, 5, 0x80, 0x7FFF, 0x8000, 0xFF, rng.randrange(0x10000)]))
    word(put, 0xCF51, rng.choice([0, 1, 2, 3, 4, 0x30, 0x100, 0x7FFF, rng.randrange(0x10000)]))
    word(put, 0xD0A6, rng.choice(WORDS))
    word(put, me, rng.choice(WORDS))
    word(put, (me + 0xE) & 0xFFFF, rng.choice([0, 1, 2, 0x10, 0x100, 0x3FF, rng.randrange(0x400)]))
    rows = bytes(rng.choice([0, 1, 5, 0x20, 0x7F, 0x80, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.ROWS_SIZE))
    mine = rng.random() < 0.6
    rec = bytearray(rng.randrange(256) for _ in range(ORACLE.REC_SIZE))
    rec[7] = (i & 0xFF) if mine and i < 0x100 else (rng.randrange(256) if (i & 0xFF) != rec[7] else 0x55)
    script = {'20F5': [rng.choice([0, 0, 0, 1, 0x100])], '19A0': [rng.choice(WORDS)], '1ECC': [rng.choice(SIGNED_BYTES) for _ in range(2)], '0D01': [rng.choice(WORDS) for _ in range(2)],
              '0D1C': [rng.choice([0, 1, 0x100, 5])], '0D3F': [rng.choice(SIGNED_BYTES) for _ in range(4)], '084B': [rng.choice(SIGNED_BYTES) for _ in range(3)],
              '1BD6': [rng.choice([0, 1, 0x100])], '0B3F': [rng.choice([0, 5, 0xA, 0xB, 0x14, 0x15, 0x100, 0xFFFF]) for _ in range(3)]}
    return case(i, put, rows, bytes(rec), script)


NAMED = []          # (claim, routine, args, ds, rows, rec, script)


def named(claim, *c):
    NAMED.append((claim, *c))


MINE = bytes([0] * 7 + [3])
named('293A: DS:D0A1 non-zero: only 6DC0() is called', *case(put={0xD0A1: 1}))
named('293A: 20F5(the record\'s mark, rec) non-zero: nothing else', *case(script={'20F5': [1]}))
named('293A: the record is the player\'s (its byte +7 is i): the scale 19A0 + 1 times the step 1ECC, halved, is added to the local; CF54 := 0', *case(3, {0xD0A1: 0}, rec=MINE, script={'20F5': [0], '19A0': [4], '1ECC': [3]}))
named('293A: another side\'s record: the draw random(the row\'s byte +6) times the step, quartered, is added (when the local\'s magnitude is below 0x19)', *case(3, {}, rec=bytes([0] * 7 + [9]), rows=bytes(range(256)) * 8, script={'20F5': [0], '1ECC': [5], '0D01': [7]}))
named('293A: the local at or above the magnitude 0x19: no draw', *case(3, {0xCD3B: 0x19}, rec=bytes([0] * 7 + [9]), script={'20F5': [0], '1ECC': [5]}))
named('293A: the commentary: the last player 0 gets DS:0A22 + the draw 0D3F', *case(3, {0xD0A0: 0, 0xD0A1: 0}, script={'20F5': [0]}))
named('293A: ... the human side\'s player: DS:0A24 + 084B', *case(3, {0xD09F: 3}, script={'20F5': [0]}))
named('293A: ... the match state 8: line 3; the kept mark: line 0xA; the state 7: line 9; else 8', *case(3, {0xD0BB: 8}, script={'20F5': [0]}))
named('293A: the big block (the human side\'s record, DS:CF4F non-zero, the draw 0D1C(3) non-zero): the scale is divided by 3 and the pushes recomputed', *case(3, {0xCF4F: 5, 0xCF51: 9, 0xCF46: 2, 0xCF47: 1}, rec=MINE, script={'20F5': [0], '19A0': [1], '1ECC': [1], '0D1C': [1], '0D3F': [1, 2, 3], '084B': [0], '1BD6': [1]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(500)]
    for local in LOCALS:
        for mine in (False, True):
            cases.append(case(3, {0xD0A1: 0, 0xCD3B: local}, rec=MINE if mine else bytes([0] * 7 + [9]), rows=bytes([5] * ORACLE.ROWS_SIZE), script={'20F5': [0], '19A0': [2], '1ECC': [0xFE], '0D01': [3]}))
    for scale in (0, 1, 2, 3, 4, 5):
        for step_ in (0, 1, 0x7FFF, 0x8000, 0xFFFF, 5, 0xFFFB):
            cases.append(case(3, {0xCF4F: step_ & 0xFF, 0xCF50: step_ >> 8, 0xCF51: scale}, rec=MINE, script={'20F5': [0], '19A0': [1], '1ECC': [1], '0D1C': [1], '0D3F': [2, 1, 0], '084B': [0, 1], '1BD6': [1]}))
    for low in list(range(0, 20)) + list(range(0xEC, 0x100)):          # the swing test: the low byte of the second local against 8 (signed)
        cases.append(case(3, {0xCF4F: 1, 0xCF51: 1, 0xCF46: low, 0xCF47: 0}, rec=MINE, script={'20F5': [0], '19A0': [1], '1ECC': [1], '0D1C': [1], '0D3F': [0], '084B': [0, 1], '1BD6': [1]}))
    for step_ in (1, 2, 0xFFFF, 0xFFFE):                                # DS:CF4F reaches 0 and the sign tests tell 0 from the rest
        for second in (0xFF, 0x01, 0xFE, 0x02, 0):
            for first in (0, 1, 0xFF):
                cases.append(case(3, {0xCF4F: step_ & 0xFF, 0xCF50: step_ >> 8, 0xCF51: 1, 0xCF46: 0, 0xA338: first, 0xA339: second}, rec=MINE, script={'20F5': [0], '19A0': [1], '1ECC': [1], '0D1C': [1], '0D3F': [0], '084B': [0, 1], '1BD6': [1]}))
    for far in (0x13, 0x14, 0x15, 0x9, 0xA, 0xB):
        for last, human in ((3, 3), (3, 4)):
            cases.append(case(3, {0xD0A0: last, 0xD09F: human}, script={'20F5': [0], '0B3F': [far, far], '0D3F': [1, 1]}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, *c in (NAMED if named_ is None else named_):
        p = compare(*c, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, name, args, ds, rows, rec, script in NAMED:
        want = machine(name, args, ds, rows, rec, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T361', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:293A run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["data_changed"]}, the routine gives {new["calls"]} {new["data_changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T361 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
