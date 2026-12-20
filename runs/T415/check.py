#!/usr/bin/env python3
"""T415: the squad pass `1998:1897` and its step `1998:154E` of the watched engine: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn (`squad_oracle.py`) with
what is another routine's stubbed.""" 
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
    spec = importlib.util.spec_from_file_location(f't415_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('squad_oracle')
MODEL = _load('model')
RECORD = HERE / 'squad-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines); 1B55:0E7A and 232A:00F8 run for real
    ('1998', '1897'): ('seg_1998_03.asm', 'e303a592f760bfbb309d4b2773241f6d84bc8a7e0e8cfcaf7114b37ecc250acb', 289),
    ('1998', '154E'): ('seg_1998_03.asm', 'ef5c7c68138a59fbbb36b993eeed7a0af5b11a008f764223912f034fdd9e5d52', 64),
    ('1B55', '0E7A'): ('seg_1B55_02.asm', 'aab86009d4fae1ef3a4139f5facd3722c0e7f2a193e0fd72e5b638cf4551b8e8', 19),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of 1998:1897 and 154E
    ('seg_1998_03.asm', '1897', 'enter 0x12, 0'),
    ('seg_1998_03.asm', '189B', 'imul ax, word ptr [bp + 0xa], 0x3e'),
    ('seg_1998_03.asm', '189F', 'les di, ptr [0xd7c2]'),
    ('seg_1998_03.asm', '18A3', 'add di, ax'),
    ('seg_1998_03.asm', '18A5', 'add di, 0xffc2'),
    ('seg_1998_03.asm', '18A9', 'mov word ptr [bp - 0xa], di'),
    ('seg_1998_03.asm', '18AC', 'mov word ptr [bp - 8], es'),
    ('seg_1998_03.asm', '18AF', 'push word ptr [bp + 0xa]'),
    ('seg_1998_03.asm', '18B2', 'call far 1B55:0E7A'),
    ('seg_1998_03.asm', '18B7', 'mov byte ptr [bp - 5], al'),
    ('seg_1998_03.asm', '18BA', 'mov word ptr [bp - 2], 1'),
    ('seg_1998_03.asm', '18BF', 'jmp 0x18c4'),
    ('seg_1998_03.asm', '18C1', 'inc word ptr [bp - 2]'),
    ('seg_1998_03.asm', '18C4', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '18C7', 'shl ax, 1'),
    ('seg_1998_03.asm', '18C9', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '18CC', 'add di, ax'),
    ('seg_1998_03.asm', '18CE', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1998_03.asm', '18D3', 'jne 0x18d8'),
    ('seg_1998_03.asm', '18D5', 'jmp 0x1a6f'),
    ('seg_1998_03.asm', '18D8', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '18DB', 'shl ax, 1'),
    ('seg_1998_03.asm', '18DD', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '18E0', 'add di, ax'),
    ('seg_1998_03.asm', '18E2', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_1998_03.asm', '18E7', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '18EB', 'add di, ax'),
    ('seg_1998_03.asm', '18ED', 'mov word ptr [bp - 0xe], di'),
    ('seg_1998_03.asm', '18F0', 'mov word ptr [bp - 0xc], es'),
    ('seg_1998_03.asm', '18F3', 'cmp word ptr [bp - 2], 0xc'),
    ('seg_1998_03.asm', '18F7', 'jb 0x190e'),
    ('seg_1998_03.asm', '18F9', 'push 3'),
    ('seg_1998_03.asm', '18FB', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1998_03.asm', '18FF', 'xor ah, ah'),
    ('seg_1998_03.asm', '1901', 'push ax'),
    ('seg_1998_03.asm', '1902', 'call far 24BC:0259'),
    ('seg_1998_03.asm', '1907', 'or al, al'),
    ('seg_1998_03.asm', '1909', 'jne 0x190e'),
    ('seg_1998_03.asm', '190B', 'jmp 0x19be'),
    ('seg_1998_03.asm', '190E', 'cmp word ptr [bp + 8], 0xff'),
    ('seg_1998_03.asm', '1913', 'je 0x1927'),
    ('seg_1998_03.asm', '1915', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1918', 'shl ax, 1'),
    ('seg_1998_03.asm', '191A', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '191D', 'add di, ax'),
    ('seg_1998_03.asm', '191F', 'push word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1923', 'push cs'),
    ('seg_1998_03.asm', '1924', 'call 0x186c'),
    ('seg_1998_03.asm', '1927', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '192A', 'shl ax, 1'),
    ('seg_1998_03.asm', '192C', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '192F', 'add di, ax'),
    ('seg_1998_03.asm', '1931', 'push word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1935', 'push 1'),
    ('seg_1998_03.asm', '1937', 'call 0x14a5'),
    ('seg_1998_03.asm', '193A', 'cmp byte ptr [bp - 5], 0'),
    ('seg_1998_03.asm', '193E', 'je 0x197c'),
    ('seg_1998_03.asm', '1940', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1943', 'shl ax, 1'),
    ('seg_1998_03.asm', '1945', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1948', 'add di, ax'),
    ('seg_1998_03.asm', '194A', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '194E', 'shl ax, 3'),
    ('seg_1998_03.asm', '1951', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '1955', 'add di, ax'),
    ('seg_1998_03.asm', '1957', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1998_03.asm', '195C', 'jae 0x1969'),
    ('seg_1998_03.asm', '195E', 'cmp byte ptr es:[di + 3], 0xff'),
    ('seg_1998_03.asm', '1963', 'jae 0x1969'),
    ('seg_1998_03.asm', '1965', 'inc byte ptr es:[di + 3]'),
    ('seg_1998_03.asm', '1969', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '196C', 'shl ax, 1'),
    ('seg_1998_03.asm', '196E', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1971', 'add di, ax'),
    ('seg_1998_03.asm', '1973', 'push word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1977', 'push 1'),
    ('seg_1998_03.asm', '1979', 'call 0x154e'),
    ('seg_1998_03.asm', '197C', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1998_03.asm', '1980', 'jbe 0x19bc'),
    ('seg_1998_03.asm', '1982', 'push 3'),
    ('seg_1998_03.asm', '1984', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '1987', 'add di, 0xb'),
    ('seg_1998_03.asm', '198B', 'push es'),
    ('seg_1998_03.asm', '198C', 'push di'),
    ('seg_1998_03.asm', '198D', 'call far 232A:00F8'),
    ('seg_1998_03.asm', '1992', 'push 2'),
    ('seg_1998_03.asm', '1994', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1999', 'push ax'),
    ('seg_1998_03.asm', '199A', 'push 2'),
    ('seg_1998_03.asm', '199C', 'call far 232A:076D'),
    ('seg_1998_03.asm', '19A1', 'mov dx, ax'),
    ('seg_1998_03.asm', '19A3', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '19A6', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_03.asm', '19AA', 'cwde'),
    ('seg_1998_03.asm', '19AB', 'add ax, dx'),
    ('seg_1998_03.asm', '19AD', 'pop dx'),
    ('seg_1998_03.asm', '19AE', 'sub ax, dx'),
    ('seg_1998_03.asm', '19B0', 'push ax'),
    ('seg_1998_03.asm', '19B1', 'push cs'),
    ('seg_1998_03.asm', '19B2', 'call 0xdae'),
    ('seg_1998_03.asm', '19B5', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '19B8', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_03.asm', '19BC', 'jmp 0x1a32'),
    ('seg_1998_03.asm', '19BE', 'push 4'),
    ('seg_1998_03.asm', '19C0', 'call far 232A:076D'),
    ('seg_1998_03.asm', '19C5', 'push ax'),
    ('seg_1998_03.asm', '19C6', 'push 2'),
    ('seg_1998_03.asm', '19C8', 'call far 232A:076D'),
    ('seg_1998_03.asm', '19CD', 'mov dx, ax'),
    ('seg_1998_03.asm', '19CF', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '19D2', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_03.asm', '19D6', 'cwde'),
    ('seg_1998_03.asm', '19D7', 'add ax, dx'),
    ('seg_1998_03.asm', '19D9', 'pop dx'),
    ('seg_1998_03.asm', '19DA', 'sub ax, dx'),
    ('seg_1998_03.asm', '19DC', 'push ax'),
    ('seg_1998_03.asm', '19DD', 'push cs'),
    ('seg_1998_03.asm', '19DE', 'call 0xdae'),
    ('seg_1998_03.asm', '19E1', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '19E4', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_03.asm', '19E8', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '19EB', 'shl ax, 1'),
    ('seg_1998_03.asm', '19ED', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '19F0', 'add di, ax'),
    ('seg_1998_03.asm', '19F2', 'push word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '19F6', 'push 0'),
    ('seg_1998_03.asm', '19F8', 'call 0x14a5'),
    ('seg_1998_03.asm', '19FB', 'cmp byte ptr [bp - 5], 0'),
    ('seg_1998_03.asm', '19FF', 'je 0x1a32'),
    ('seg_1998_03.asm', '1A01', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1A04', 'shl ax, 1'),
    ('seg_1998_03.asm', '1A06', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1A09', 'add di, ax'),
    ('seg_1998_03.asm', '1A0B', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1A0F', 'shl ax, 3'),
    ('seg_1998_03.asm', '1A12', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '1A16', 'add di, ax'),
    ('seg_1998_03.asm', '1A18', 'cmp byte ptr es:[di + 1], 0x13'),
    ('seg_1998_03.asm', '1A1D', 'jbe 0x1a32'),
    ('seg_1998_03.asm', '1A1F', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1A22', 'shl ax, 1'),
    ('seg_1998_03.asm', '1A24', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1A27', 'add di, ax'),
    ('seg_1998_03.asm', '1A29', 'push word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1A2D', 'push 0'),
    ('seg_1998_03.asm', '1A2F', 'call 0x154e'),
    ('seg_1998_03.asm', '1A32', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1A35', 'shl ax, 1'),
    ('seg_1998_03.asm', '1A37', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1A3A', 'add di, ax'),
    ('seg_1998_03.asm', '1A3C', 'push word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1A40', 'push cs'),
    ('seg_1998_03.asm', '1A41', 'call 0x12be'),
    ('seg_1998_03.asm', '1A44', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1998_03.asm', '1A48', 'jbe 0x1a6f'),
    ('seg_1998_03.asm', '1A4A', 'cmp byte ptr [bp - 5], 0'),
    ('seg_1998_03.asm', '1A4E', 'jne 0x1a6f'),
    ('seg_1998_03.asm', '1A50', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1A53', 'shl ax, 1'),
    ('seg_1998_03.asm', '1A55', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1A58', 'add di, ax'),
    ('seg_1998_03.asm', '1A5A', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1A5E', 'shl ax, 3'),
    ('seg_1998_03.asm', '1A61', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '1A65', 'add di, ax'),
    ('seg_1998_03.asm', '1A67', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '1A6B', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_03.asm', '1A6F', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_1998_03.asm', '1A73', 'je 0x1a78'),
    ('seg_1998_03.asm', '1A75', 'jmp 0x18c1'),
    ('seg_1998_03.asm', '1A78', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_1998_03.asm', '1A7D', 'jne 0x1a82'),
    ('seg_1998_03.asm', '1A7F', 'jmp 0x1b95'),
    ('seg_1998_03.asm', '1A82', 'cmp word ptr [bp + 8], 0xff'),
    ('seg_1998_03.asm', '1A87', 'jne 0x1a8c'),
    ('seg_1998_03.asm', '1A89', 'jmp 0x1b95'),
    ('seg_1998_03.asm', '1A8C', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1A8F', 'mov ax, word ptr es:[di]'),
    ('seg_1998_03.asm', '1A92', 'shl ax, 3'),
    ('seg_1998_03.asm', '1A95', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '1A99', 'add di, ax'),
    ('seg_1998_03.asm', '1A9B', 'mov word ptr [bp - 0xe], di'),
    ('seg_1998_03.asm', '1A9E', 'mov word ptr [bp - 0xc], es'),
    ('seg_1998_03.asm', '1AA1', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1AA4', 'imul ax, word ptr es:[di], 0xf'),
    ('seg_1998_03.asm', '1AA8', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '1AAC', 'add di, ax'),
    ('seg_1998_03.asm', '1AAE', 'mov word ptr [bp - 0x12], di'),
    ('seg_1998_03.asm', '1AB1', 'mov word ptr [bp - 0x10], es'),
    ('seg_1998_03.asm', '1AB4', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '1AB7', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1998_03.asm', '1ABC', 'jne 0x1aef'),
    ('seg_1998_03.asm', '1ABE', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_03.asm', '1AC1', 'les di, ptr [bp - 0x12]'),
    ('seg_1998_03.asm', '1AC4', 'add word ptr es:[di + 2], ax'),
    ('seg_1998_03.asm', '1AC8', 'mov al, byte ptr [bp + 6]'),
    ('seg_1998_03.asm', '1ACB', 'add byte ptr es:[di + 5], al'),
    ('seg_1998_03.asm', '1ACF', 'push word ptr [bp + 6]'),
    ('seg_1998_03.asm', '1AD2', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1AD7', 'mov dx, ax'),
    ('seg_1998_03.asm', '1AD9', 'les di, ptr [bp - 0x12]'),
    ('seg_1998_03.asm', '1ADC', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_03.asm', '1AE0', 'cwde'),
    ('seg_1998_03.asm', '1AE1', 'add ax, dx'),
    ('seg_1998_03.asm', '1AE3', 'push ax'),
    ('seg_1998_03.asm', '1AE4', 'push cs'),
    ('seg_1998_03.asm', '1AE5', 'call 0xdae'),
    ('seg_1998_03.asm', '1AE8', 'les di, ptr [bp - 0x12]'),
    ('seg_1998_03.asm', '1AEB', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_03.asm', '1AEF', 'cmp word ptr [bp + 8], 0'),
    ('seg_1998_03.asm', '1AF3', 'jg 0x1af8'),
    ('seg_1998_03.asm', '1AF5', 'jmp 0x1b95'),
    ('seg_1998_03.asm', '1AF8', 'push 0xa'),
    ('seg_1998_03.asm', '1AFA', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1AFF', 'inc ax'),
    ('seg_1998_03.asm', '1B00', 'shl ax, 1'),
    ('seg_1998_03.asm', '1B02', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '1B05', 'add di, ax'),
    ('seg_1998_03.asm', '1B07', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1998_03.asm', '1B0B', 'mov word ptr [bp - 4], ax'),
    ('seg_1998_03.asm', '1B0E', 'mov ax, word ptr [bp - 4]'),
    ('seg_1998_03.asm', '1B11', 'shl ax, 3'),
    ('seg_1998_03.asm', '1B14', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '1B18', 'add di, ax'),
    ('seg_1998_03.asm', '1B1A', 'mov word ptr [bp - 0xe], di'),
    ('seg_1998_03.asm', '1B1D', 'mov word ptr [bp - 0xc], es'),
    ('seg_1998_03.asm', '1B20', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1998_03.asm', '1B25', 'je 0x1b92'),
    ('seg_1998_03.asm', '1B27', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_03.asm', '1B2B', 'xor ah, ah'),
    ('seg_1998_03.asm', '1B2D', 'mov di, ax'),
    ('seg_1998_03.asm', '1B2F', 'shl di, 1'),
    ('seg_1998_03.asm', '1B31', 'push word ptr [di + 0xd74]'),
    ('seg_1998_03.asm', '1B35', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1B3A', 'push ax'),
    ('seg_1998_03.asm', '1B3B', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '1B3E', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '1B42', 'xor ah, ah'),
    ('seg_1998_03.asm', '1B44', 'push ax'),
    ('seg_1998_03.asm', '1B45', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1B4A', 'pop dx'),
    ('seg_1998_03.asm', '1B4B', 'cmp ax, dx'),
    ('seg_1998_03.asm', '1B4D', 'jle 0x1b92'),
    ('seg_1998_03.asm', '1B4F', 'imul ax, word ptr [bp - 4], 0xf'),
    ('seg_1998_03.asm', '1B53', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '1B57', 'add di, ax'),
    ('seg_1998_03.asm', '1B59', 'mov word ptr [bp - 0x12], di'),
    ('seg_1998_03.asm', '1B5C', 'mov word ptr [bp - 0x10], es'),
    ('seg_1998_03.asm', '1B5F', 'inc byte ptr es:[di + 5]'),
    ('seg_1998_03.asm', '1B63', 'inc word ptr es:[di + 2]'),
    ('seg_1998_03.asm', '1B67', 'les di, ptr [bp - 0xe]'),
    ('seg_1998_03.asm', '1B6A', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_03.asm', '1B6E', 'xor ah, ah'),
    ('seg_1998_03.asm', '1B70', 'mov di, ax'),
    ('seg_1998_03.asm', '1B72', 'mov al, byte ptr [di + 0xd1a]'),
    ('seg_1998_03.asm', '1B76', 'cwde'),
    ('seg_1998_03.asm', '1B77', 'mov dx, ax'),
    ('seg_1998_03.asm', '1B79', 'les di, ptr [bp - 0x12]'),
    ('seg_1998_03.asm', '1B7C', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1998_03.asm', '1B80', 'cwde'),
    ('seg_1998_03.asm', '1B81', 'add ax, dx'),
    ('seg_1998_03.asm', '1B83', 'push ax'),
    ('seg_1998_03.asm', '1B84', 'push cs'),
    ('seg_1998_03.asm', '1B85', 'call 0xdae'),
    ('seg_1998_03.asm', '1B88', 'les di, ptr [bp - 0x12]'),
    ('seg_1998_03.asm', '1B8B', 'mov byte ptr es:[di + 6], al'),
    ('seg_1998_03.asm', '1B8F', 'dec word ptr [bp + 8]'),
    ('seg_1998_03.asm', '1B92', 'jmp 0x1aef'),
    ('seg_1998_03.asm', '1B95', 'leave'),
    ('seg_1998_03.asm', '1B96', 'retf 6'),
    ('seg_1998_03.asm', '154E', 'enter 0xa, 0'),
    ('seg_1998_03.asm', '1552', 'mov ax, word ptr [bp + 6]'),
    ('seg_1998_03.asm', '1555', 'shl ax, 3'),
    ('seg_1998_03.asm', '1558', 'les di, ptr [0xd7ba]'),
    ('seg_1998_03.asm', '155C', 'add di, ax'),
    ('seg_1998_03.asm', '155E', 'mov word ptr [bp - 6], di'),
    ('seg_1998_03.asm', '1561', 'mov word ptr [bp - 4], es'),
    ('seg_1998_03.asm', '1564', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1998_03.asm', '1568', 'les di, ptr [0xd7be]'),
    ('seg_1998_03.asm', '156C', 'add di, ax'),
    ('seg_1998_03.asm', '156E', 'mov word ptr [bp - 0xa], di'),
    ('seg_1998_03.asm', '1571', 'mov word ptr [bp - 8], es'),
    ('seg_1998_03.asm', '1574', 'cmp byte ptr [bp + 4], 0'),
    ('seg_1998_03.asm', '1578', 'jne 0x158c'),
    ('seg_1998_03.asm', '157A', 'push 2'),
    ('seg_1998_03.asm', '157C', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1998_03.asm', '1580', 'xor ah, ah'),
    ('seg_1998_03.asm', '1582', 'push ax'),
    ('seg_1998_03.asm', '1583', 'call far 24BC:0259'),
    ('seg_1998_03.asm', '1588', 'or al, al'),
    ('seg_1998_03.asm', '158A', 'je 0x15d0'),
    ('seg_1998_03.asm', '158C', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '158F', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '1593', 'xor ah, ah'),
    ('seg_1998_03.asm', '1595', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_03.asm', '1598', 'push word ptr [bp + 6]'),
    ('seg_1998_03.asm', '159B', 'call far 1B55:5284'),
    ('seg_1998_03.asm', '15A0', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '15A3', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '15A7', 'xor ah, ah'),
    ('seg_1998_03.asm', '15A9', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '15AC', 'jbe 0x15b3'),
    ('seg_1998_03.asm', '15AE', 'inc word ptr [bp - 2]'),
    ('seg_1998_03.asm', '15B1', 'jmp 0x15c4'),
    ('seg_1998_03.asm', '15B3', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '15B6', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '15BA', 'xor ah, ah'),
    ('seg_1998_03.asm', '15BC', 'cmp ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '15BF', 'jae 0x15c4'),
    ('seg_1998_03.asm', '15C1', 'dec word ptr [bp - 2]'),
    ('seg_1998_03.asm', '15C4', 'mov al, byte ptr [bp - 2]'),
    ('seg_1998_03.asm', '15C7', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '15CA', 'mov byte ptr es:[di + 4], al'),
    ('seg_1998_03.asm', '15CE', 'jmp 0x15f6'),
    ('seg_1998_03.asm', '15D0', 'les di, ptr [bp - 0xa]'),
    ('seg_1998_03.asm', '15D3', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_1998_03.asm', '15D8', 'jbe 0x15f6'),
    ('seg_1998_03.asm', '15DA', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '15DD', 'cmp byte ptr es:[di + 4], 0x51'),
    ('seg_1998_03.asm', '15E2', 'jbe 0x15f6'),
    ('seg_1998_03.asm', '15E4', 'push 4'),
    ('seg_1998_03.asm', '15E6', 'call far 24BC:0D1C'),
    ('seg_1998_03.asm', '15EB', 'or al, al'),
    ('seg_1998_03.asm', '15ED', 'je 0x15f6'),
    ('seg_1998_03.asm', '15EF', 'les di, ptr [bp - 6]'),
    ('seg_1998_03.asm', '15F2', 'dec byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '15F6', 'leave'),
    ('seg_1998_03.asm', '15F7', 'ret 4'),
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
    '1897': ('call far 1998:1897\\b', [('seg_0AB9_21.asm', 'E7F9'), ('seg_0AB9_21.asm', 'E819'), ('seg_0AB9_22.asm', 'ED56')]),
    '154E': ('call 0x(?:154e|1154e|ffff154e)\\b', [('seg_1998_03.asm', '1842'), ('seg_1998_03.asm', '1979'), ('seg_1998_03.asm', '1A2F')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_*.asm')):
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
KINDS = ('step', 'pass')
IDS = [j | h for j in range(0, 30) for h in (0, 0x100)]


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(kind, rng):
    clubs = {}
    for c in (3, 5):
        rec = bytearray(rng.randrange(256) for _ in range(62))
        for i in range(20):
            rec[2 * i:2 * i + 2] = (rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]) | rng.choice([0, 0, 0x100])).to_bytes(2, 'little')
        clubs[c] = bytes(rec)
    p8 = {k: bytes([3, rng.choice([17, 18, 19, 20, 21]), 0, rng.choice([0, 100, 254, 255]), rng.randrange(256) if rng.random() < 0.5 else rng.choice([0x50, 0x51, 0x52, 0x60]),
                    0, rng.randrange(0, 16), rng.choice([0, 0, 3, 5, 9])]) for k in IDS}
    p15 = {k: bytes(rng.randrange(256) for _ in range(15)) for k in IDS}
    for k in IDS:
        if rng.random() < 0.3:
            p15[k] = p15[k][:0xC] + b'\0' + p15[k][0xD:]
    ds = {0xDCBA: bytes([rng.choice([3, 5, 9]), rng.choice([3, 5, 4, 6])]), 0xD6DD: bytes([rng.choice([0, 1, 1])]), 0xD74: bytes(rng.randrange(1, 256) if i % 2 == 0 else rng.choice([0, 0, 1]) for i in range(0x20))}
    state = {'p8': p8, 'p15': p15, 'clubs': clubs, 'game': bytes(0x40), 'ds': ds}
    args = {'pid': rng.choice(IDS[1:]), 'flag': rng.choice([0, 1]), 'club': rng.choice([3, 5]), 'x': rng.choice([0xFF, 0, 1, 2, 3, 0x8000]), 'y': rng.choice([0, 1, 2, 5, 40])}
    values = {'count': [rng.choice([0, 1, 2, 0x100]) for _ in range(80)], 'drift': [rng.choice([rng.randrange(256), rng.randrange(256), p8[rng.randrange(1, 26)][4], p8[args['pid']][4]]) for _ in range(30)],
              'chance': [rng.choice([0, 1]) for _ in range(10)], 'random': [rng.randrange(10) for _ in range(400)],
              'adjust': [rng.randrange(256) for _ in range(80)]}
    return kind, state, args, values


def run_machine(kind, state, args, values):
    v = {k: list(x) for k, x in values.items()}
    if kind == 'step':
        return ORACLE.step(args['pid'], args['flag'], state, v)
    return ORACLE.squad_pass(args['club'], args['x'], args['y'], state, v)


def run_model(kind, state, args, values, model=MODEL):
    v = {k: list(x) for k, x in values.items()}
    data = image(state)
    if kind == 'step':
        return model.step(state, data, args['pid'], args['flag'], v)
    return model.squad_pass(state, data, args['club'], args['x'], args['y'], v)


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'count':
            out.append((name, (w[0] & 0xFF, w[1])))
        elif name == 'form':
            out.append((name, (w[1], w[0])))                     # 14A5(player, flag): pushed player then flag
        elif name == 'adjust':
            out.append((name, (w[0],)))
        else:
            out.append((name, tuple(w)))
    return out


def problems_of(kind, state, args, values, model=MODEL, label='', out=None):
    out = run_machine(kind, state, args, values) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem, p8, p15 = run_model(kind, state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = machine_events(out['events'])
    if got != events:
        problems.append(f'{label}: events {got[:5]}... != model {events[:5]}...')
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    for k, rec in p8.items():
        if out['p8'][8 * k:8 * k + 8] != rec:
            problems.append(f'{label}: p8[{k}] is {out["p8"][8 * k:8 * k + 8].hex()}, the model says {rec.hex()}')
            break
    for k, rec in p15.items():
        if out['p15'][15 * k:15 * k + 15] != rec:
            problems.append(f'{label}: p15[{k}] is {out["p15"][15 * k:15 * k + 15].hex()}, the model says {rec.hex()}')
            break
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 2 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, args, values) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, args, values)
        problems += problems_of(kind, state, args, values, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named(kind, **kw):
    """A hand-made state: the player 7 (`p8[4]` 0x60, `p15[+0xC]` 1), the club 3 of the squad 1..20, human when `kw['human']`."""
    _, state, args, values = case(kind, random.Random(1))
    state['p8'][7] = bytes([3, kw.get('age', 20), 0, 100, kw.get('s4', 0x60), 0, 5, 3])
    p15 = bytearray(15)
    p15[0xC] = kw.get('c', 1)
    state['p15'][7] = bytes(p15)
    state['clubs'][3] = b''.join((k).to_bytes(2, 'little') for k in range(1, 21)) + bytes(22)
    for k in range(1, 21):
        state['p8'][k] = bytes([3, 20, 0, 100, 0x40, 0, 5, 3]) if k != 7 else state['p8'][7]
        state['p15'][k] = bytes(15) if k != 7 else state['p15'][7]
    state['ds'][0xDCBA] = bytes([3 if kw.get('human') else 9, 4])
    state['ds'][0xD6DD] = bytes([kw.get('d6dd', 0)])
    args.update(pid=7, flag=kw.get('flag', 0), club=3, x=kw.get('x', 0xFF), y=0)
    values['count'] = [kw.get('count', 0)] * 80
    values['drift'] = [kw.get('drift', 0x70)] * 30
    values['chance'] = [kw.get('chance', 1)] * 10
    values['random'] = [kw.get('rand', 1)] * 18 + [2, 1, 5] * 20
    values['adjust'] = [kw.get('adj', 9)] * 80
    return kind, state, args, values


CLAIMS = [      # (name, kind, the arguments of `named`, the number of calls by name)
    ('the step with the flag 0 and a zero count may only lower a high p8[4]', 'step', {'flag': 0, 'count': 0, 's4': 0x60, 'chance': 1}, {'count': 1, 'chance': 1, 'drift': 0}),
    ('the step with the flag 1 asks the drift and moves p8[4] one step toward it', 'step', {'flag': 1, 'drift': 0x70, 's4': 0x60}, {'count': 0, 'drift': 1, 'chance': 0}),
    ('the step with the flag 0 and a non-zero count also asks the drift', 'step', {'flag': 0, 'count': 1}, {'count': 1, 'drift': 1}),
    ("a computer club's pass over 20 players makes no 154E call", 'pass', {'x': 0xFF}, {'form': 20, 'after': 20, 'drift': 0, 'count': 9, 'random': 18, 'adjust': 9}),
    ("a human club's pass runs 154E for 11 of its 20 players", 'pass', {'x': 0xFF, 'human': 1}, {'form': 20, 'after': 20, 'drift': 11, 'count': 18, 'random': 18, 'adjust': 9}),
    ('a pass with x above 0 and DS:D6DD set picks players of slots 1..10 until x is used up', 'pass', {'x': 2, 'd6dd': 1}, {'form': 20, 'after': 20, 'drift': 0}),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, expect in CLAIMS:
        kind, state, args, values = named(kind, **kw)
        out = run_machine(kind, state, args, values)
        got = [e[0] for e in out['events']]
        for what, n in expect.items():
            if got.count(what) != n:
                problems.append(f'{name}: the machine code makes {got.count(what)} {what} calls, the claim is {n}')
        events = run_model(kind, state, args, values, model)[0]
        if [e[0] for e in events] != got:
            problems.append(f'{name}: the model calls differ from the machine code')
        problems += problems_of(kind, state, args, values, model, name)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 2 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    counts = {k: 0 for k in KINDS}
    hist = {'steps that moved p8[4]': 0, 'passes that picked a player (x > 0)': 0, 'passes with the human path': 0}
    for kind, state, args, values in cases:
        counts[kind] += 1
        events, mem, p8, p15 = run_model(kind, state, args, values)
        if kind == 'step' and p8[args['pid']][4] != state['p8'][args['pid']][4]:
            hist['steps that moved p8[4]'] += 1
        if kind == 'pass':
            hist['passes that picked a player (x > 0)'] += int(any(e[0] == 'random' and e[1] == (10,) for e in events))
            hist['passes with the human path'] += int(any(e[0] == 'drift' for e in events))
    return {'schema': 'squad/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': counts, 'reached': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T415 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T415 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code {rec["cases"]} (reached {rec["reached"]}), {len(CLAIMS)} named claims, the record')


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
