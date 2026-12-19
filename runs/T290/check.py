#!/usr/bin/env python3
"""T290: the screen routine `0AB9:D5D6` (a two-column menu with a key loop): the listing they are run from, the rule against
the record.

    python3 runs/T290/check.py --check       the listing (digests of the routines, every instruction of `D5D6`, the `ret` of the stubbed callees), the machine code on the named calls and on
                                             seeded random states (the data windows, the rows, the calls to the routines outside the batch, the stack), the record
    python3 runs/T290/check.py --record      write record-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't290_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'D5D6'): ('seg_0AB9_20.asm', 'eace2d9fb2930a8429fde8aab63eafe4e1f51f4f1b938e9ca0944a65032dfe59', 350),
}
CITED = [   # (file, address, the listing's text): every instruction of `D5D6`, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_20.asm', 'D5D6', 'enter 0x106, 0'),
    ('seg_0AB9_20.asm', 'D5DA', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0AB9_20.asm', 'D5DE', 'je 0xd5f4'),
    ('seg_0AB9_20.asm', 'D5E0', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_20.asm', 'D5E4', 'push es'),
    ('seg_0AB9_20.asm', 'D5E5', 'push di'),
    ('seg_0AB9_20.asm', 'D5E6', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_20.asm', 'D5EA', 'push es'),
    ('seg_0AB9_20.asm', 'D5EB', 'push di'),
    ('seg_0AB9_20.asm', 'D5EC', 'push 0xfa0'),
    ('seg_0AB9_20.asm', 'D5EF', 'call far 26C9:0A12'),
    ('seg_0AB9_20.asm', 'D5F4', 'call 0x1164f'),
    ('seg_0AB9_20.asm', 'D5F7', 'mov byte ptr [bp - 5], 3'),
    ('seg_0AB9_20.asm', 'D5FB', 'mov al, byte ptr [0xd6e6]'),
    ('seg_0AB9_20.asm', 'D5FE', 'mov ah, 1'),
    ('seg_0AB9_20.asm', 'D600', 'mov dx, 0x20'),
    ('seg_0AB9_20.asm', 'D603', 'call far 26C9:0E1F'),
    ('seg_0AB9_20.asm', 'D608', 'push dx'),
    ('seg_0AB9_20.asm', 'D609', 'push ax'),
    ('seg_0AB9_20.asm', 'D60A', 'lea di, [bp - 0x26]'),
    ('seg_0AB9_20.asm', 'D60D', 'push ss'),
    ('seg_0AB9_20.asm', 'D60E', 'push di'),
    ('seg_0AB9_20.asm', 'D60F', 'push 0'),
    ('seg_0AB9_20.asm', 'D611', 'call far 26C9:0D94'),
    ('seg_0AB9_20.asm', 'D616', 'mov al, byte ptr [0xdcba]'),
    ('seg_0AB9_20.asm', 'D619', 'push ax'),
    ('seg_0AB9_20.asm', 'D61A', 'call far 26C9:0DAA'),
    ('seg_0AB9_20.asm', 'D61F', 'mov al, byte ptr [0xdcbb]'),
    ('seg_0AB9_20.asm', 'D622', 'push ax'),
    ('seg_0AB9_20.asm', 'D623', 'call far 26C9:0DAA'),
    ('seg_0AB9_20.asm', 'D628', 'pop di'),
    ('seg_0AB9_20.asm', 'D629', 'pop es'),
    ('seg_0AB9_20.asm', 'D62A', 'pop ax'),
    ('seg_0AB9_20.asm', 'D62B', 'pop dx'),
    ('seg_0AB9_20.asm', 'D62C', 'add di, dx'),
    ('seg_0AB9_20.asm', 'D62E', 'test byte ptr es:[di], al'),
    ('seg_0AB9_20.asm', 'D631', 'je 0xd639'),
    ('seg_0AB9_20.asm', 'D633', 'mov byte ptr [bp - 2], 1'),
    ('seg_0AB9_20.asm', 'D637', 'jmp 0xd67b'),
    ('seg_0AB9_20.asm', 'D639', 'mov al, byte ptr [0xd6e4]'),
    ('seg_0AB9_20.asm', 'D63C', 'mov ah, 1'),
    ('seg_0AB9_20.asm', 'D63E', 'mov dx, 0x20'),
    ('seg_0AB9_20.asm', 'D641', 'call far 26C9:0E1F'),
    ('seg_0AB9_20.asm', 'D646', 'push dx'),
    ('seg_0AB9_20.asm', 'D647', 'push ax'),
    ('seg_0AB9_20.asm', 'D648', 'lea di, [bp - 0x46]'),
    ('seg_0AB9_20.asm', 'D64B', 'push ss'),
    ('seg_0AB9_20.asm', 'D64C', 'push di'),
    ('seg_0AB9_20.asm', 'D64D', 'push 0'),
    ('seg_0AB9_20.asm', 'D64F', 'call far 26C9:0D94'),
    ('seg_0AB9_20.asm', 'D654', 'mov al, byte ptr [0xdcba]'),
    ('seg_0AB9_20.asm', 'D657', 'push ax'),
    ('seg_0AB9_20.asm', 'D658', 'call far 26C9:0DAA'),
    ('seg_0AB9_20.asm', 'D65D', 'mov al, byte ptr [0xdcbb]'),
    ('seg_0AB9_20.asm', 'D660', 'push ax'),
    ('seg_0AB9_20.asm', 'D661', 'call far 26C9:0DAA'),
    ('seg_0AB9_20.asm', 'D666', 'pop di'),
    ('seg_0AB9_20.asm', 'D667', 'pop es'),
    ('seg_0AB9_20.asm', 'D668', 'pop ax'),
    ('seg_0AB9_20.asm', 'D669', 'pop dx'),
    ('seg_0AB9_20.asm', 'D66A', 'add di, dx'),
    ('seg_0AB9_20.asm', 'D66C', 'test byte ptr es:[di], al'),
    ('seg_0AB9_20.asm', 'D66F', 'je 0xd677'),
    ('seg_0AB9_20.asm', 'D671', 'mov byte ptr [bp - 2], 0'),
    ('seg_0AB9_20.asm', 'D675', 'jmp 0xd67b'),
    ('seg_0AB9_20.asm', 'D677', 'mov byte ptr [bp - 2], 1'),
    ('seg_0AB9_20.asm', 'D67B', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D67E', 'cwde'),
    ('seg_0AB9_20.asm', 'D67F', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D681', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D683', 'mov al, byte ptr [di - 0x291c]'),
    ('seg_0AB9_20.asm', 'D687', 'mov byte ptr [bp - 4], al'),
    ('seg_0AB9_20.asm', 'D68A', 'cmp byte ptr [0xd18], 0'),
    ('seg_0AB9_20.asm', 'D68F', 'je 0xd6a7'),
    ('seg_0AB9_20.asm', 'D691', 'les di, ptr [0xd096]'),
    ('seg_0AB9_20.asm', 'D695', 'push es'),
    ('seg_0AB9_20.asm', 'D696', 'push di'),
    ('seg_0AB9_20.asm', 'D697', 'les di, ptr [0xd08e]'),
    ('seg_0AB9_20.asm', 'D69B', 'push es'),
    ('seg_0AB9_20.asm', 'D69C', 'push di'),
    ('seg_0AB9_20.asm', 'D69D', 'push 0xfa0'),
    ('seg_0AB9_20.asm', 'D6A0', 'call far 26C9:0A12'),
    ('seg_0AB9_20.asm', 'D6A5', 'jmp 0xd6bb'),
    ('seg_0AB9_20.asm', 'D6A7', 'les di, ptr [0xd092]'),
    ('seg_0AB9_20.asm', 'D6AB', 'push es'),
    ('seg_0AB9_20.asm', 'D6AC', 'push di'),
    ('seg_0AB9_20.asm', 'D6AD', 'les di, ptr [0xd08e]'),
    ('seg_0AB9_20.asm', 'D6B1', 'push es'),
    ('seg_0AB9_20.asm', 'D6B2', 'push di'),
    ('seg_0AB9_20.asm', 'D6B3', 'push 0xfa0'),
    ('seg_0AB9_20.asm', 'D6B6', 'call far 26C9:0A12'),
    ('seg_0AB9_20.asm', 'D6BB', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D6BE', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D6C0', 'push ax'),
    ('seg_0AB9_20.asm', 'D6C1', 'push 0'),
    ('seg_0AB9_20.asm', 'D6C3', 'push cs'),
    ('seg_0AB9_20.asm', 'D6C4', 'call 0x9702'),
    ('seg_0AB9_20.asm', 'D6C7', 'mov di, 0x132e'),
    ('seg_0AB9_20.asm', 'D6CA', 'push ds'),
    ('seg_0AB9_20.asm', 'D6CB', 'push di'),
    ('seg_0AB9_20.asm', 'D6CC', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'D6CF', 'push ds'),
    ('seg_0AB9_20.asm', 'D6D0', 'push di'),
    ('seg_0AB9_20.asm', 'D6D1', 'call far 232A:052F'),
    ('seg_0AB9_20.asm', 'D6D6', 'mov di, 0x25cc'),
    ('seg_0AB9_20.asm', 'D6D9', 'push ds'),
    ('seg_0AB9_20.asm', 'D6DA', 'push di'),
    ('seg_0AB9_20.asm', 'D6DB', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'D6DE', 'push ds'),
    ('seg_0AB9_20.asm', 'D6DF', 'push di'),
    ('seg_0AB9_20.asm', 'D6E0', 'call far 232A:052F'),
    ('seg_0AB9_20.asm', 'D6E5', 'mov byte ptr [bp - 3], 0'),
    ('seg_0AB9_20.asm', 'D6E9', 'jmp 0xd6ee'),
    ('seg_0AB9_20.asm', 'D6EB', 'inc byte ptr [bp - 3]'),
    ('seg_0AB9_20.asm', 'D6EE', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_20.asm', 'D6F1', 'cwde'),
    ('seg_0AB9_20.asm', 'D6F2', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D6F4', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D6F6', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_20.asm', 'D6FA', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_20.asm', 'D6FD', 'cwde'),
    ('seg_0AB9_20.asm', 'D6FE', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D700', 'mov al, byte ptr [di + 0xcdc]'),
    ('seg_0AB9_20.asm', 'D704', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D706', 'push ax'),
    ('seg_0AB9_20.asm', 'D707', 'push 3'),
    ('seg_0AB9_20.asm', 'D709', 'call far 1B55:0EE3'),
    ('seg_0AB9_20.asm', 'D70E', 'cmp byte ptr [bp - 3], 1'),
    ('seg_0AB9_20.asm', 'D712', 'jne 0xd6eb'),
    ('seg_0AB9_20.asm', 'D714', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D717', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D719', 'push ax'),
    ('seg_0AB9_20.asm', 'D71A', 'push 1'),
    ('seg_0AB9_20.asm', 'D71C', 'push 1'),
    ('seg_0AB9_20.asm', 'D71E', 'call far 1B55:0EE3'),
    ('seg_0AB9_20.asm', 'D723', 'push 7'),
    ('seg_0AB9_20.asm', 'D725', 'lea di, [bp - 0x106]'),
    ('seg_0AB9_20.asm', 'D729', 'push ss'),
    ('seg_0AB9_20.asm', 'D72A', 'push di'),
    ('seg_0AB9_20.asm', 'D72B', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_20.asm', 'D72F', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_20.asm', 'D732', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D734', 'mov si, ax'),
    ('seg_0AB9_20.asm', 'D736', 'shl ax, 1'),
    ('seg_0AB9_20.asm', 'D738', 'add ax, si'),
    ('seg_0AB9_20.asm', 'D73A', 'mov dx, ax'),
    ('seg_0AB9_20.asm', 'D73C', 'imul ax, word ptr [0xd6e6], 0xae'),
    ('seg_0AB9_20.asm', 'D742', 'les di, ptr [0xd7ca]'),
    ('seg_0AB9_20.asm', 'D746', 'add di, ax'),
    ('seg_0AB9_20.asm', 'D748', 'add di, dx'),
    ('seg_0AB9_20.asm', 'D74A', 'mov al, byte ptr es:[di - 0xb1]'),
    ('seg_0AB9_20.asm', 'D74F', 'push ax'),
    ('seg_0AB9_20.asm', 'D750', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_20.asm', 'D754', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_20.asm', 'D757', 'push ax'),
    ('seg_0AB9_20.asm', 'D758', 'call far 1B55:142B'),
    ('seg_0AB9_20.asm', 'D75D', 'push 3'),
    ('seg_0AB9_20.asm', 'D75F', 'push 2'),
    ('seg_0AB9_20.asm', 'D761', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'D764', 'push ds'),
    ('seg_0AB9_20.asm', 'D765', 'push di'),
    ('seg_0AB9_20.asm', 'D766', 'call far 232A:041B'),
    ('seg_0AB9_20.asm', 'D76B', 'lea di, [bp - 0x106]'),
    ('seg_0AB9_20.asm', 'D76F', 'push ss'),
    ('seg_0AB9_20.asm', 'D770', 'push di'),
    ('seg_0AB9_20.asm', 'D771', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D774', 'push ax'),
    ('seg_0AB9_20.asm', 'D775', 'call far 1B55:4759'),
    ('seg_0AB9_20.asm', 'D77A', 'xor dx, dx'),
    ('seg_0AB9_20.asm', 'D77C', 'push dx'),
    ('seg_0AB9_20.asm', 'D77D', 'push ax'),
    ('seg_0AB9_20.asm', 'D77E', 'call far 232A:07C9'),
    ('seg_0AB9_20.asm', 'D783', 'push 0xa'),
    ('seg_0AB9_20.asm', 'D785', 'push 0x12'),
    ('seg_0AB9_20.asm', 'D787', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'D78A', 'push ds'),
    ('seg_0AB9_20.asm', 'D78B', 'push di'),
    ('seg_0AB9_20.asm', 'D78C', 'call far 232A:0283'),
    ('seg_0AB9_20.asm', 'D791', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_20.asm', 'D795', 'mov al, 0'),
    ('seg_0AB9_20.asm', 'D797', 'jne 0xd79a'),
    ('seg_0AB9_20.asm', 'D799', 'inc ax'),
    ('seg_0AB9_20.asm', 'D79A', 'cwde'),
    ('seg_0AB9_20.asm', 'D79B', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D79D', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D79F', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_20.asm', 'D7A3', 'mov al, byte ptr [0xcd8]'),
    ('seg_0AB9_20.asm', 'D7A6', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D7A8', 'push ax'),
    ('seg_0AB9_20.asm', 'D7A9', 'push 3'),
    ('seg_0AB9_20.asm', 'D7AB', 'call far 1B55:0EE3'),
    ('seg_0AB9_20.asm', 'D7B0', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D7B3', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D7B5', 'push ax'),
    ('seg_0AB9_20.asm', 'D7B6', 'call far 1B55:0E7A'),
    ('seg_0AB9_20.asm', 'D7BB', 'or al, al'),
    ('seg_0AB9_20.asm', 'D7BD', 'je 0xd7dd'),
    ('seg_0AB9_20.asm', 'D7BF', 'mov al, byte ptr [0xcdb]'),
    ('seg_0AB9_20.asm', 'D7C2', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D7C4', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_20.asm', 'D7C8', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_20.asm', 'D7CC', 'add di, ax'),
    ('seg_0AB9_20.asm', 'D7CE', 'add di, 0xff62'),
    ('seg_0AB9_20.asm', 'D7D2', 'push es'),
    ('seg_0AB9_20.asm', 'D7D3', 'push di'),
    ('seg_0AB9_20.asm', 'D7D4', 'push 0xc'),
    ('seg_0AB9_20.asm', 'D7D6', 'push 0x11'),
    ('seg_0AB9_20.asm', 'D7D8', 'call far 24BC:034B'),
    ('seg_0AB9_20.asm', 'D7DD', 'cmp byte ptr [0xdd56], 0'),
    ('seg_0AB9_20.asm', 'D7E2', 'je 0xd7f9'),
    ('seg_0AB9_20.asm', 'D7E4', 'push 0xe'),
    ('seg_0AB9_20.asm', 'D7E6', 'mov di, 0xd5cc'),
    ('seg_0AB9_20.asm', 'D7E9', 'push cs'),
    ('seg_0AB9_20.asm', 'D7EA', 'push di'),
    ('seg_0AB9_20.asm', 'D7EB', 'push 0x11'),
    ('seg_0AB9_20.asm', 'D7ED', 'push 3'),
    ('seg_0AB9_20.asm', 'D7EF', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'D7F2', 'push ds'),
    ('seg_0AB9_20.asm', 'D7F3', 'push di'),
    ('seg_0AB9_20.asm', 'D7F4', 'call far 232A:041B'),
    ('seg_0AB9_20.asm', 'D7F9', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_20.asm', 'D7FC', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D7FE', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D800', 'mov al, byte ptr [di + 0xcd7]'),
    ('seg_0AB9_20.asm', 'D804', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D806', 'push ax'),
    ('seg_0AB9_20.asm', 'D807', 'push 2'),
    ('seg_0AB9_20.asm', 'D809', 'push 0x11'),
    ('seg_0AB9_20.asm', 'D80B', 'call far 232A:0203'),
    ('seg_0AB9_20.asm', 'D810', 'lea di, [bp - 5]'),
    ('seg_0AB9_20.asm', 'D813', 'push ss'),
    ('seg_0AB9_20.asm', 'D814', 'push di'),
    ('seg_0AB9_20.asm', 'D815', 'push 4'),
    ('seg_0AB9_20.asm', 'D817', 'call far 232A:0F8B'),
    ('seg_0AB9_20.asm', 'D81C', 'cmp byte ptr [0xde88], 1'),
    ('seg_0AB9_20.asm', 'D821', 'jne 0xd82a'),
    ('seg_0AB9_20.asm', 'D823', 'cmp byte ptr [0xd18], 0'),
    ('seg_0AB9_20.asm', 'D828', 'jne 0xd82e'),
    ('seg_0AB9_20.asm', 'D82A', 'mov al, 0'),
    ('seg_0AB9_20.asm', 'D82C', 'jmp 0xd830'),
    ('seg_0AB9_20.asm', 'D82E', 'mov al, 1'),
    ('seg_0AB9_20.asm', 'D830', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_20.asm', 'D833', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_20.asm', 'D838', 'jne 0xd842'),
    ('seg_0AB9_20.asm', 'D83A', 'call far 1B55:3108'),
    ('seg_0AB9_20.asm', 'D83F', 'jmp 0xd8c9'),
    ('seg_0AB9_20.asm', 'D842', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_20.asm', 'D845', 'push ax'),
    ('seg_0AB9_20.asm', 'D846', 'call far 26C9:1986'),
    ('seg_0AB9_20.asm', 'D84B', 'cmp al, 0x54'),
    ('seg_0AB9_20.asm', 'D84D', 'jne 0xd86a'),
    ('seg_0AB9_20.asm', 'D84F', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D852', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D854', 'push ax'),
    ('seg_0AB9_20.asm', 'D855', 'call far 1B55:0E7A'),
    ('seg_0AB9_20.asm', 'D85A', 'or al, al'),
    ('seg_0AB9_20.asm', 'D85C', 'je 0xd86a'),
    ('seg_0AB9_20.asm', 'D85E', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D861', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D863', 'push ax'),
    ('seg_0AB9_20.asm', 'D864', 'push cs'),
    ('seg_0AB9_20.asm', 'D865', 'call 0x966f'),
    ('seg_0AB9_20.asm', 'D868', 'jmp 0xd8c9'),
    ('seg_0AB9_20.asm', 'D86A', 'cmp byte ptr [0xde88], 0x20'),
    ('seg_0AB9_20.asm', 'D86F', 'jne 0xd877'),
    ('seg_0AB9_20.asm', 'D871', 'push bp'),
    ('seg_0AB9_20.asm', 'D872', 'call 0xd1dd'),
    ('seg_0AB9_20.asm', 'D875', 'jmp 0xd8c9'),
    ('seg_0AB9_20.asm', 'D877', 'cmp byte ptr [0xde88], 2'),
    ('seg_0AB9_20.asm', 'D87C', 'jne 0xd8c9'),
    ('seg_0AB9_20.asm', 'D87E', 'mov al, byte ptr [bp - 5]'),
    ('seg_0AB9_20.asm', 'D881', 'cmp al, 1'),
    ('seg_0AB9_20.asm', 'D883', 'jne 0xd893'),
    ('seg_0AB9_20.asm', 'D885', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_20.asm', 'D889', 'mov al, 0'),
    ('seg_0AB9_20.asm', 'D88B', 'jne 0xd88e'),
    ('seg_0AB9_20.asm', 'D88D', 'inc ax'),
    ('seg_0AB9_20.asm', 'D88E', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_20.asm', 'D891', 'jmp 0xd8c9'),
    ('seg_0AB9_20.asm', 'D893', 'cmp al, 2'),
    ('seg_0AB9_20.asm', 'D895', 'jne 0xd8a2'),
    ('seg_0AB9_20.asm', 'D897', 'push 1'),
    ('seg_0AB9_20.asm', 'D899', 'push 0'),
    ('seg_0AB9_20.asm', 'D89B', 'call far 1998:045C'),
    ('seg_0AB9_20.asm', 'D8A0', 'jmp 0xd8c9'),
    ('seg_0AB9_20.asm', 'D8A2', 'cmp al, 3'),
    ('seg_0AB9_20.asm', 'D8A4', 'jne 0xd8ac'),
    ('seg_0AB9_20.asm', 'D8A6', 'mov byte ptr [bp - 1], 1'),
    ('seg_0AB9_20.asm', 'D8AA', 'jmp 0xd8c9'),
    ('seg_0AB9_20.asm', 'D8AC', 'cmp al, 4'),
    ('seg_0AB9_20.asm', 'D8AE', 'jne 0xd8c9'),
    ('seg_0AB9_20.asm', 'D8B0', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D8B3', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D8B5', 'push ax'),
    ('seg_0AB9_20.asm', 'D8B6', 'call far 1B55:0E7A'),
    ('seg_0AB9_20.asm', 'D8BB', 'or al, al'),
    ('seg_0AB9_20.asm', 'D8BD', 'je 0xd8c9'),
    ('seg_0AB9_20.asm', 'D8BF', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D8C2', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'D8C4', 'push ax'),
    ('seg_0AB9_20.asm', 'D8C5', 'push cs'),
    ('seg_0AB9_20.asm', 'D8C6', 'call 0x966f'),
    ('seg_0AB9_20.asm', 'D8C9', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_20.asm', 'D8CD', 'jne 0xd8d2'),
    ('seg_0AB9_20.asm', 'D8CF', 'jmp 0xd67b'),
    ('seg_0AB9_20.asm', 'D8D2', 'push bp'),
    ('seg_0AB9_20.asm', 'D8D3', 'call 0xd29e'),
    ('seg_0AB9_20.asm', 'D8D6', 'or al, al'),
    ('seg_0AB9_20.asm', 'D8D8', 'jne 0xd8dd'),
    ('seg_0AB9_20.asm', 'D8DA', 'jmp 0xd67b'),
    ('seg_0AB9_20.asm', 'D8DD', 'cmp byte ptr [0xd18], 0'),
    ('seg_0AB9_20.asm', 'D8E2', 'je 0xd8f8'),
    ('seg_0AB9_20.asm', 'D8E4', 'les di, ptr [0xdd60]'),
    ('seg_0AB9_20.asm', 'D8E8', 'push es'),
    ('seg_0AB9_20.asm', 'D8E9', 'push di'),
    ('seg_0AB9_20.asm', 'D8EA', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_20.asm', 'D8EE', 'push es'),
    ('seg_0AB9_20.asm', 'D8EF', 'push di'),
    ('seg_0AB9_20.asm', 'D8F0', 'push 0xfa0'),
    ('seg_0AB9_20.asm', 'D8F3', 'call far 26C9:0A12'),
    ('seg_0AB9_20.asm', 'D8F8', 'mov byte ptr [0xd18], 1'),
    ('seg_0AB9_20.asm', 'D8FD', 'call 0x1164f'),
    ('seg_0AB9_20.asm', 'D900', 'leave'),
    ('seg_0AB9_20.asm', 'D901', 'ret 2'),
    ('seg_0AB9_03.asm', '199F', 'ret'),
    ('seg_26C9_02.asm', '0A27', 'retf 0xa'),
    ('seg_26C9_02.asm', '0E39', 'retf'),
    ('seg_26C9_02.asm', '0DA7', 'retf 2'),
    ('seg_26C9_02.asm', '0DC8', 'retf 2'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_1B55_02.asm', '0F38', 'retf 6'),
    ('seg_1B55_02.asm', '153F', 'retf 4'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_1B55_07.asm', '4789', 'retf 2'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
    ('seg_232A_01.asm', '0309', 'retf 0xc'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
    ('seg_232A_01.asm', '022B', 'retf 6'),
    ('seg_232A_02.asm', '0FB3', 'retf 6'),
    ('seg_1B55_05.asm', '311D', 'retf'),
    ('seg_26C9_03.asm', '1996', 'retf 2'),
    ('seg_0AB9_15.asm', '96FF', 'retf 2'),
    ('seg_0AB9_15.asm', '973B', 'retf 4'),
    ('seg_0AB9_20.asm', 'D23B', 'ret 2'),
    ('seg_0AB9_20.asm', 'D5C9', 'ret 2'),
    ('seg_1998_01.asm', '0818', 'retf 4'),
]
FUZZ = [(1, 120), (2, 120), (3, 120)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)
CALL_LIMIT = 20000     # a rule that loops forever is stopped here, not by the memory of the machine: the right rule makes a few hundred calls per turn of the loop; where the machine code loops forever too (the answers are out) both stop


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


def keys(*steps):
    """The menu's answers, one per call of `0F8B`: (key, selection) pairs: the byte `DE88` and the byte `[bp-5]` the call leaves."""
    return [[(0xDE88, key), ('bp', -5, sel)] for key, sel in steps]


def guarded(model):
    """The model's `Machine.call` with a limit on the calls one run may make (set once, outside the rule's source)."""
    call = model.Machine.call
    if not getattr(call, 'guarded', False):
        def limited(self, *args):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return call(self, *args)
        limited.guarded = True
        model.Machine.call = limited
    return model


def random_case(rng):
    """(routine, args, regions, table, bank, rets, effects)."""
    regions = {lo: bytearray(ORACLE.REGIONS[lo]) for lo in ORACLE.REGIONS}

    def put(a, v, n=1):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                for k in range(n):
                    raw[a - lo + k] = (v >> (8 * k)) & 0xFF
    put(0xD6E4, rng.choice([0, 1, 2, 3]), 2)
    put(0xD6E6, rng.choice([1, 2, 3]), 2)
    for a in (0xDCBA, 0xDCBB, 0x0CD8, 0x0CDB, 0x0CDC, 0x0CDD, 0xDD56, 0x0D18):
        put(a, rng.choice([0, 1, 2, 5, 0x80, rng.randrange(256)]))
    for k in range(8):
        put(0x0CD7 + k, rng.randrange(256))
    for a in (0xDD58, 0xDD60, 0xD08E, 0xD092, 0xD096, 0xDD5C):
        put(a, rng.randrange(65536), 2)
        put(a + 2, rng.randrange(65536), 2)
    put(0xDE88, rng.choice([0, 1, 2, 0xD, 0x20, 0x54, 7]))
    table = bytes(rng.randrange(256) for _ in range(ORACLE.TABLE_SIZE))
    bank = bytes([rng.randrange(1, 8)] + [0] * 15)
    rets = {k: [rng.choice([0, 1, 2, 0x54, 0x80, 0xFF, rng.randrange(65536)]) for _ in range(30)] for k in STUB_NAMES}
    rets['0E1F'] = [rng.choice([0, 1, 0xFF, 0x100, rng.randrange(256)]) for _ in range(30)]
    rets['0E1F.dx'] = [rng.randrange(0, 0x10) for _ in range(30)]
    rets['D29E'] = [rng.choice([0, 0, 1]) for _ in range(30)]
    rets['0E7A'] = [rng.choice([0, 1]) for _ in range(30)]
    rets['1986'] = [rng.choice([0, 0x54, 0x20, 1]) for _ in range(30)]
    effects = {'0F8B': keys(*[(rng.choice([0, 1, 2, 0xD, 0x20, 0x54]), rng.choice([1, 2, 3, 4, 5])) for _ in range(rng.randrange(1, 7))])}
    if rng.random() < 0.7:
        effects['0DAA'] = [[('bp', -0x26 + rng.randrange(0, 16), rng.randrange(256))] if rng.random() < 0.5 else [] for _ in range(4)]
        effects['0D94'] = [[('bp', -0x46 + rng.randrange(0, 16), rng.randrange(256))] if rng.random() < 0.5 else [] for _ in range(3)]
    return 'D5D6', [rng.choice([0, 1, 5, 0x100])], {lo: bytes(raw) for lo, raw in regions.items()}, table, bank, rets, effects


SCENE = []


def machine(name, args, regions, table, bank, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, table, bank, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['calls'] != got['calls'] or not want['balanced']


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the calls to the routines outside the batch with their words, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, table, bank, rets, effects in cases:
        want = machine(name, args, regions, table, bank, rets, effects)
        try:
            got = model.rule(args, regions, table, bank, rets, effects)
        except RuntimeError as e:
            got = {'error': str(e)}      # the rule loops forever: the same as the machine code's step limit, a difference when the machine code returns
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
BANK = bytes([3] + [0] * 15)
END = keys((2, 3))                  # the call of `0F8B` that ends the loop: key 2 with the selection 3 (and `D29E` true)
OUT = {'D29E': [1]}


def W(b=None, w=None):
    """The data windows: D6E6 = 1 (the side's table), and the given bytes / words."""
    return state({**{0xD6E6: 1}, **(b or {})}, w)


def N(claim, args=(0,), regions=None, table=bytes(0x400), bank=BANK, rets=None, effects=None):
    return (claim, 'D5D6', list(args), W() if regions is None else regions, table, bank, {**OUT, **(rets or {})}, {'0F8B': END, **(effects or {})})


def member(first, second=False, dx=0, mask=1):
    """The set tables: `0E1F` answers (dx, mask), and the test finds the bit in the first (bp-0x26) or second (bp-0x46) table when the call of `0DAA` wrote it."""
    return {'rets': {'0E1F': [mask, mask], '0E1F.dx': [dx, dx]}, 'effects': {'0D94': [[('bp', -0x26 + dx, mask & 0xFF or 0xFF)] if first else [], [('bp', -0x46 + dx, mask & 0xFF or 0xFF)] if second else []]}}


def NM(claim, first, second, **kw):
    m = member(first, second, kw.pop('dx', 0), kw.pop('mask', 1))
    return N(claim, rets={**m['rets'], **kw.pop('rets', {})}, effects={**m['effects'], **kw.pop('effects', {})}, **kw)


NAMED = [   # (claim, routine, args, regions, table, bank, rets, effects)
    N('with no DX script the runtime answers DX = 0: the bit at the table itself counts', (0,), rets={'0E1F': [1, 1]}, effects={'0D94': [[('bp', -0x26, 1)], []]}),
    N('the side 0 (the second test finds D6E4) turned over by key 2, selection 1 becomes 1', (0,), W(b={0xD6E4: 4, 0xD6E6: 2}), effects={'0D94': [[], [('bp', -0x46, 1)]], '0F8B': keys((2, 1)) + END}, rets={'0E1F': [1, 1]}),
    N('key 2 with selection 5 and D18 set does not leave (only key 1 does)', (0,), W(b={0x0D18: 1}), effects={'0F8B': keys((2, 5)) + END}),
    N('D5D6(1): the screen block DD58 is copied to DD60 first (0A12), then 164F; D5D6(0) copies nothing first', (1,), W(w={0xDD58: 0x1111, 0xDD5A: 0x2222, 0xDD60: 0x3333, 0xDD62: 0x4444})),
    N('D5D6(0): no copy before the first 164F', (0,)),
    NM('the first set test finds D6E6: the side is 1 and the second test is not made', True, False),
    NM('the first test fails, the second finds D6E4: the side is 0', False, True),
    NM('neither finds: the side is 1', False, False),
    NM('the set test reads the byte at the table plus the DX the runtime answered (DX = 5, mask 0x80)', True, False, dx=5, mask=0x80),
    NM('the set test uses the low byte of AX as the mask (0x100 finds nothing)', True, False, mask=0x100),
    N('the side picks the column byte D6E4 + 2 side for 9702', (0,), W(b={0xD6E4: 7, 0xD6E6: 5}, w={}), effects=member(False, True)['effects'], rets=member(False, True)['rets']),
    N('D18 clear: the block comes from D092 to D08E; D18 set: from D096', (0,), W(b={0x0D18: 1}, w={0xD096: 0x5151, 0xD098: 0x5252, 0xD092: 0x6161, 0xD094: 0x6262, 0xD08E: 0x7171, 0xD090: 0x7272})),
    N('the two lines of 0EE3 and the title: D6E4 + 2 k with CDC + k, then the side byte', (0,), W(b={0x0CDC: 5, 0x0CDD: 6}, w={0xD6E4: 0x41, 0xD6E6: 2})),
    N('142B takes the two bytes under the high byte of D6E6 * 0xAE (D6E6 = 3: 0x20A, AH = 2)', (0,), W(w={0xD6E6: 3}), table=bytes(range(256)) * 4),
    N('0E7A true draws the mark: 034B with the block pointer DD5C + CDB * 0xA0 - 0x9E', (0,), W(b={0x0CDB: 3}, w={0xDD5C: 0x2000, 0xDD5E: 0x2864}), rets={'0E7A': [1]}),
    N('0E7A false: no 034B', (0,), W(b={0x0CDB: 3}, w={0xDD5C: 0x2000}), rets={'0E7A': [0]}),
    N('DD56 set: the line at D5CC (041B with 0xE, CS)', (0,), W(b={0xDD56: 1})),
    N('0203 takes the byte CD7 + selection', (0,), W(b={0x0CD7: 1, 0x0CD8: 2, 0x0CD9: 3, 0x0CDA: 4, 0x0CDB: 5})),
    N('key 0xD calls 3108, leaves no exit, the loop goes round again', (0,), effects={'0F8B': keys((0xD, 3)) + END}),
    N('key 1 with D18 set exits through D29E; D29E false goes round', (0,), W(b={0x0D18: 1}), rets={'D29E': [0, 1]}, effects={'0F8B': keys((1, 3), (1, 3))}),
    N('key 1 with D18 clear does not exit', (0,), effects={'0F8B': keys((1, 3)) + END}),
    N('key 0x54 (1986 answers 0x54) with 0E7A true calls 966F', (0,), rets={'1986': [0x54, 0], '0E7A': [0, 1]}, effects={'0F8B': keys((7, 3)) + END}),
    N('key 0x54 with 0E7A false falls to the other keys', (0,), rets={'1986': [0x54, 0], '0E7A': [0, 0]}, effects={'0F8B': keys((0x20, 3)) + END}),
    N('key 0x20 calls D1DD with the frame', (0,), effects={'0F8B': keys((0x20, 3)) + END}),
    N('key 2 with selection 1 toggles the side', (0,), effects={'0F8B': keys((2, 1)) + END}),
    N('key 2 with selection 2 calls 045C(1, 0)', (0,), effects={'0F8B': keys((2, 2)) + END}),
    N('key 2 with selection 4 calls 966F when 0E7A answers', (0,), rets={'0E7A': [0, 1]}, effects={'0F8B': keys((2, 4)) + END}),
    N('key 2 with selection 4 and 0E7A false calls nothing more', (0,), rets={'0E7A': [0, 0]}, effects={'0F8B': keys((2, 4)) + END}),
    N('key 2 with another selection (5) does nothing', (0,), effects={'0F8B': keys((2, 5)) + END}),
    N('at the exit with D18 set the block DD60 is copied back to DD58; D18 := 1', (0,), W(b={0x0D18: 1, 0xDE88: 0}, w={0xDD58: 0x1010, 0xDD60: 0x2020})),
    N('at the exit with D18 clear nothing is copied back, D18 := 1', (0,)),
]


def B(args=(0,), regions=None, table=bytes(0x400), bank=BANK, rets=None, effects=None):
    return N('b', args, regions, table, bank, rets, effects)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for first in (False, True):
        for second in (False, True):
            for dx in (0, 1, 0x0F, 0x10):
                for mask in (0, 1, 0x80, 0xFF, 0x100, 0x1FF):
                    m = member(first, second, dx, mask)
                    cases.append(B(regions=W(b={0xD6E4: 4, 0xD6E6: 2}), rets=m['rets'], effects=m['effects']))
    for k in (1, 2, 3):
        for b0 in (1, 2, 7):
            cases.append(B(regions=W(b={0xD6E6: k}), table=bytes(i & 0xFF for i in range(0x400)), bank=bytes([b0] + [0] * 15)))
    for k in (0, 1, 0x80, 0xFF, 0x100):
        for sel in (1, 2, 3, 4, 5, 0):
            for d18 in (0, 1):
                cases.append(B(regions=W(b={0x0D18: d18, 0xDE88: 0}), effects={'0F8B': keys((k & 0xFF, sel)) + END}, rets={'1986': [0x54, 0, 0], '0E7A': [1, 1, 1, 1]}))
    for cdb in (0, 1, 0x80, 0xFF):
        for base in (0, 0x9F, 0xFF62, 0x2000, 0xFFFF):
            cases.append(B(regions=W(b={0x0CDB: cdb}, w={0xDD5C: base}), rets={'0E7A': [1]}))
    for key in (0xD, 0x20, 0x54, 2, 1, 0, 3):
        for d18 in (0, 1):
            cases.append(B(regions=W(b={0x0D18: d18}), effects={'0F8B': keys((key, 3), (key, 3)) + END}, rets={'D29E': [0, 1], '1986': [0x54, 0x20, 0]}))
    for arg in (0, 1, 0x100, 0x1FF):
        cases.append(B(args=(arg,)))
    for exit_test in ([0x100, 1], [0x101, 0x100, 1], [0xFF00, 1], [1]):
        cases.append(B(regions=W(b={0x0D18: 1}), rets={'D29E': exit_test}, effects={'0F8B': keys((1, 3), (1, 3), (1, 3))}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, table, bank, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, table, bank, rets, effects)
        got = model.rule(args, regions, table, bank, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, table, bank, rets, effects in NAMED:
        out = machine(name, args, regions, table, bank, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'calls': [list(c) for c in out['calls']], 'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()},
                      'balanced': out['balanced']})
    return {'task': 'T290', 'what': 'the effects of the routine 0AB9:D5D6 run as machine code from the listing bytes (the calls to the stubbed routines with the words they pop, digests of the data windows after)', 'cases': cases}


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
    print(f'T290 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
