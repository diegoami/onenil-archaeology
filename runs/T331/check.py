#!/usr/bin/env python3
"""T331: who makes offers for the human's players: the callers of `06E8:36EA`, the week's list `01EF:01B2` and the squad pass `01EF:0000` that fill it with the human club's players, and the pass `06E8:3A1D` that calls the
offer: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code run by Unicorn (`offer_oracle.py`) with what draws, asks or is another finding's stubbed.

    python3 runs/T331/check.py --check       the listing (digests, every cited instruction, the one call site of 36EA, of 3A1D and of 01B2), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T331/check.py --record      write offers-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
"""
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
    spec = importlib.util.spec_from_file_location(f't331_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('offer_oracle')
MODEL = _load('model')
RECORD = HERE / 'offers-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('01EF', '0000'): ('seg_01EF_01.asm', '6176f41dd10a2405207ce7605d40ef0c9bb31b2b19310964ad7dbf45790eb7f7', 168),
    ('01EF', '01B2'): ('seg_01EF_01.asm', 'c4b2013e892218f3bb5149d8532b4ebf6ea69b2a5142a12c292b08e3b334b0cc', 195),
    ('06E8', '3A1D'): ('seg_06E8_06.asm', '29365cf3e9e9ed47e051e9c094cdf88afcfb73367f981b226e92be3b96742672', 132),
    ('0AB9', 'B42E'): ('seg_0AB9_17.asm', '7168939027144db2fd4d1d7ce377d1fb086aa00d87ffad92d62f7b12695fd711', 104),
    ('1B55', '0E7A'): ('seg_1B55_02.asm', 'aab86009d4fae1ef3a4139f5facd3722c0e7f2a193e0fd72e5b638cf4551b8e8', 19),
}
CITED = [   # (file, address, the listing's text): every instruction of 0000, 01B2 up to its computer clubs' loop, 3A1D, B42E's tail and 0E7A, and the week advance's two calls
    ('seg_01EF_01.asm', '0000', 'enter 0xa, 0'),
    ('seg_01EF_01.asm', '0004', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_01.asm', '0009', 'jmp 0xe'),
    ('seg_01EF_01.asm', '000B', 'inc word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '000E', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0011', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0013', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '0016', 'add di, ax'),
    ('seg_01EF_01.asm', '0018', 'cmp word ptr es:[di - 2], 0'),
    ('seg_01EF_01.asm', '001D', 'jne 0x22'),
    ('seg_01EF_01.asm', '001F', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '0022', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0025', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0027', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '002A', 'add di, ax'),
    ('seg_01EF_01.asm', '002C', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_01EF_01.asm', '0031', 'les di, ptr [0xd7be]'),
    ('seg_01EF_01.asm', '0035', 'add di, ax'),
    ('seg_01EF_01.asm', '0037', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_01.asm', '003A', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_01.asm', '003D', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0040', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0042', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '0045', 'add di, ax'),
    ('seg_01EF_01.asm', '0047', 'mov ax, word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '004B', 'shl ax, 3'),
    ('seg_01EF_01.asm', '004E', 'les di, ptr [0xd7ba]'),
    ('seg_01EF_01.asm', '0052', 'add di, ax'),
    ('seg_01EF_01.asm', '0054', 'mov word ptr [bp - 0xa], di'),
    ('seg_01EF_01.asm', '0057', 'mov word ptr [bp - 8], es'),
    ('seg_01EF_01.asm', '005A', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '005D', 'cmp byte ptr es:[di + 0xd], 2'),
    ('seg_01EF_01.asm', '0062', 'jne 0xcc'),
    ('seg_01EF_01.asm', '0064', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0068', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '006B', 'shr al, 1'),
    ('seg_01EF_01.asm', '006D', 'mov al, 0'),
    ('seg_01EF_01.asm', '006F', 'jae 0x72'),
    ('seg_01EF_01.asm', '0071', 'inc ax'),
    ('seg_01EF_01.asm', '0072', 'mov dl, al'),
    ('seg_01EF_01.asm', '0074', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_01.asm', '0077', 'mov al, byte ptr es:[di + 5]'),
    ('seg_01EF_01.asm', '007B', 'shr al, 1'),
    ('seg_01EF_01.asm', '007D', 'mov al, 0'),
    ('seg_01EF_01.asm', '007F', 'jae 0x82'),
    ('seg_01EF_01.asm', '0081', 'inc ax'),
    ('seg_01EF_01.asm', '0082', 'cmp al, dl'),
    ('seg_01EF_01.asm', '0084', 'jne 0xcc'),
    ('seg_01EF_01.asm', '0086', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_01.asm', '0089', 'cmp al, byte ptr [0xdcba]'),
    ('seg_01EF_01.asm', '008D', 'mov al, 0'),
    ('seg_01EF_01.asm', '008F', 'je 0x92'),
    ('seg_01EF_01.asm', '0091', 'inc ax'),
    ('seg_01EF_01.asm', '0092', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0094', 'inc ax'),
    ('seg_01EF_01.asm', '0095', 'mov di, ax'),
    ('seg_01EF_01.asm', '0097', 'shl di, 1'),
    ('seg_01EF_01.asm', '0099', 'mov dx, word ptr [di - 0x2ebe]'),
    ('seg_01EF_01.asm', '009D', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '00A0', 'shl ax, 1'),
    ('seg_01EF_01.asm', '00A2', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '00A5', 'add di, ax'),
    ('seg_01EF_01.asm', '00A7', 'mov ax, word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '00AB', 'cmp ax, dx'),
    ('seg_01EF_01.asm', '00AD', 'je 0xcc'),
    ('seg_01EF_01.asm', '00AF', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '00B2', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_01EF_01.asm', '00B7', 'jle 0xcc'),
    ('seg_01EF_01.asm', '00B9', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '00BC', 'shl ax, 1'),
    ('seg_01EF_01.asm', '00BE', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '00C1', 'add di, ax'),
    ('seg_01EF_01.asm', '00C3', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '00C7', 'call far 1B55:453D'),
    ('seg_01EF_01.asm', '00CC', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '00CF', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_01EF_01.asm', '00D4', 'ja 0xd9'),
    ('seg_01EF_01.asm', '00D6', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '00D9', 'dec byte ptr es:[di + 0xc]'),
    ('seg_01EF_01.asm', '00DD', 'cmp byte ptr es:[di + 0xc], 0xa'),
    ('seg_01EF_01.asm', '00E2', 'jne 0x11f'),
    ('seg_01EF_01.asm', '00E4', 'mov di, 0x44e4'),
    ('seg_01EF_01.asm', '00E7', 'push ds'),
    ('seg_01EF_01.asm', '00E8', 'push di'),
    ('seg_01EF_01.asm', '00E9', 'mov di, 0x222e'),
    ('seg_01EF_01.asm', '00EC', 'push ds'),
    ('seg_01EF_01.asm', '00ED', 'push di'),
    ('seg_01EF_01.asm', '00EE', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '00F1', 'shl ax, 1'),
    ('seg_01EF_01.asm', '00F3', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '00F6', 'add di, ax'),
    ('seg_01EF_01.asm', '00F8', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '00FC', 'call far 06E8:3082'),
    ('seg_01EF_01.asm', '0101', 'or al, al'),
    ('seg_01EF_01.asm', '0103', 'je 0x11c'),
    ('seg_01EF_01.asm', '0105', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0108', 'shl ax, 1'),
    ('seg_01EF_01.asm', '010A', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '010D', 'add di, ax'),
    ('seg_01EF_01.asm', '010F', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '0113', 'push 0'),
    ('seg_01EF_01.asm', '0115', 'push 0'),
    ('seg_01EF_01.asm', '0117', 'call far 0AB9:C0A3'),
    ('seg_01EF_01.asm', '011C', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '011F', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '0122', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_01EF_01.asm', '0127', 'jne 0x1a5'),
    ('seg_01EF_01.asm', '0129', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_01.asm', '012C', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_01EF_01.asm', '0131', 'jae 0x178'),
    ('seg_01EF_01.asm', '0133', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0136', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0138', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '013B', 'add di, ax'),
    ('seg_01EF_01.asm', '013D', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '0141', 'call far 06E8:3B6B'),
    ('seg_01EF_01.asm', '0146', 'or al, al'),
    ('seg_01EF_01.asm', '0148', 'jne 0x178'),
    ('seg_01EF_01.asm', '014A', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '014D', 'push es'),
    ('seg_01EF_01.asm', '014E', 'push di'),
    ('seg_01EF_01.asm', '014F', 'push word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0152', 'call far 1B55:67BD'),
    ('seg_01EF_01.asm', '0157', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '015B', 'mov al, byte ptr es:[di + 4]'),
    ('seg_01EF_01.asm', '015F', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0161', 'mov di, ax'),
    ('seg_01EF_01.asm', '0163', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0167', 'xor ah, ah'),
    ('seg_01EF_01.asm', '0169', 'imul ax, ax, 0x3e'),
    ('seg_01EF_01.asm', '016C', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '0170', 'add di, ax'),
    ('seg_01EF_01.asm', '0172', 'dec byte ptr es:[di - 0xc]'),
    ('seg_01EF_01.asm', '0176', 'jmp 0x1a5'),
    ('seg_01EF_01.asm', '0178', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_01.asm', '017B', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_01EF_01.asm', '0180', 'jbe 0x1a5'),
    ('seg_01EF_01.asm', '0182', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0185', 'shl ax, 1'),
    ('seg_01EF_01.asm', '0187', 'les di, ptr [bp + 6]'),
    ('seg_01EF_01.asm', '018A', 'add di, ax'),
    ('seg_01EF_01.asm', '018C', 'push word ptr es:[di - 2]'),
    ('seg_01EF_01.asm', '0190', 'push 0'),
    ('seg_01EF_01.asm', '0192', 'push 0'),
    ('seg_01EF_01.asm', '0194', 'call far 0AB9:C0A3'),
    ('seg_01EF_01.asm', '0199', 'or al, al'),
    ('seg_01EF_01.asm', '019B', 'jne 0x1a5'),
    ('seg_01EF_01.asm', '019D', 'les di, ptr [bp - 6]'),
    ('seg_01EF_01.asm', '01A0', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_01EF_01.asm', '01A5', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_01EF_01.asm', '01A9', 'je 0x1ae'),
    ('seg_01EF_01.asm', '01AB', 'jmp 0xb'),
    ('seg_01EF_01.asm', '01AE', 'leave'),
    ('seg_01EF_01.asm', '01AF', 'ret 6'),
    ('seg_01EF_01.asm', '01B2', 'enter 0xbe, 0'),
    ('seg_01EF_01.asm', '01B6', 'lea di, [bp - 0xb6]'),
    ('seg_01EF_01.asm', '01BA', 'push ss'),
    ('seg_01EF_01.asm', '01BB', 'push di'),
    ('seg_01EF_01.asm', '01BC', 'push 0xb1'),
    ('seg_01EF_01.asm', '01BF', 'push 1'),
    ('seg_01EF_01.asm', '01C1', 'call far 24BC:0222'),
    ('seg_01EF_01.asm', '01C6', 'mov al, byte ptr [0xdcba]'),
    ('seg_01EF_01.asm', '01C9', 'xor ah, ah'),
    ('seg_01EF_01.asm', '01CB', 'mov di, ax'),
    ('seg_01EF_01.asm', '01CD', 'mov byte ptr [bp + di - 0xb6], 0'),
    ('seg_01EF_01.asm', '01D2', 'mov al, byte ptr [0xdcbb]'),
    ('seg_01EF_01.asm', '01D5', 'xor ah, ah'),
    ('seg_01EF_01.asm', '01D7', 'mov di, ax'),
    ('seg_01EF_01.asm', '01D9', 'mov byte ptr [bp + di - 0xb6], 0'),
    ('seg_01EF_01.asm', '01DE', 'xor ax, ax'),
    ('seg_01EF_01.asm', '01E0', 'mov word ptr [0xd686], ax'),
    ('seg_01EF_01.asm', '01E3', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '01E7', 'mov al, byte ptr es:[di + 3]'),
    ('seg_01EF_01.asm', '01EB', 'xor ah, ah'),
    ('seg_01EF_01.asm', '01ED', 'mov word ptr [bp - 0xb8], ax'),
    ('seg_01EF_01.asm', '01F1', 'mov ax, 1'),
    ('seg_01EF_01.asm', '01F4', 'cmp ax, word ptr [bp - 0xb8]'),
    ('seg_01EF_01.asm', '01F8', 'ja 0x26a'),
    ('seg_01EF_01.asm', '01FA', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_01.asm', '01FD', 'jmp 0x202'),
    ('seg_01EF_01.asm', '01FF', 'inc word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0202', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0205', 'cmp byte ptr [di - 0x2347], 0'),
    ('seg_01EF_01.asm', '020A', 'je 0x261'),
    ('seg_01EF_01.asm', '020C', 'mov al, byte ptr [bp - 2]'),
    ('seg_01EF_01.asm', '020F', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0213', 'mov byte ptr es:[di + 4], al'),
    ('seg_01EF_01.asm', '0217', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '021A', 'shl di, 1'),
    ('seg_01EF_01.asm', '021C', 'cmp word ptr [di - 0x2ebe], 0'),
    ('seg_01EF_01.asm', '0221', 'je 0x231'),
    ('seg_01EF_01.asm', '0223', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0226', 'shl di, 1'),
    ('seg_01EF_01.asm', '0228', 'push word ptr [di - 0x2ebe]'),
    ('seg_01EF_01.asm', '022C', 'call far 1B55:453D'),
    ('seg_01EF_01.asm', '0231', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0234', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_01.asm', '0238', 'xor ah, ah'),
    ('seg_01EF_01.asm', '023A', 'imul ax, ax, 0x3e'),
    ('seg_01EF_01.asm', '023D', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_01.asm', '0241', 'add di, ax'),
    ('seg_01EF_01.asm', '0243', 'add di, 0xffc2'),
    ('seg_01EF_01.asm', '0247', 'push es'),
    ('seg_01EF_01.asm', '0248', 'push di'),
    ('seg_01EF_01.asm', '0249', 'push bp'),
    ('seg_01EF_01.asm', '024A', 'call 0'),
    ('seg_01EF_01.asm', '024D', 'imul ax, word ptr [bp - 2], 0x28'),
    ('seg_01EF_01.asm', '0251', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_01.asm', '0255', 'add di, ax'),
    ('seg_01EF_01.asm', '0257', 'add di, 0x30'),
    ('seg_01EF_01.asm', '025B', 'push es'),
    ('seg_01EF_01.asm', '025C', 'push di'),
    ('seg_01EF_01.asm', '025D', 'push bp'),
    ('seg_01EF_01.asm', '025E', 'call 0'),
    ('seg_01EF_01.asm', '0261', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_01.asm', '0264', 'cmp ax, word ptr [bp - 0xb8]'),
    ('seg_01EF_01.asm', '0268', 'jne 0x1ff'),
    ('seg_06E8_06.asm', '3A1D', 'enter 0x16, 0'),
    ('seg_06E8_06.asm', '3A21', 'cmp word ptr [0xd686], 0'),
    ('seg_06E8_06.asm', '3A26', 'jne 0x3a2b'),
    ('seg_06E8_06.asm', '3A28', 'jmp 0x3b5e'),
    ('seg_06E8_06.asm', '3A2B', 'xor ax, ax'),
    ('seg_06E8_06.asm', '3A2D', 'mov word ptr [bp - 0xe], ax'),
    ('seg_06E8_06.asm', '3A30', 'mov ax, word ptr [0xd686]'),
    ('seg_06E8_06.asm', '3A33', 'mov word ptr [bp - 0x12], ax'),
    ('seg_06E8_06.asm', '3A36', 'mov ax, 1'),
    ('seg_06E8_06.asm', '3A39', 'cmp ax, word ptr [bp - 0x12]'),
    ('seg_06E8_06.asm', '3A3C', 'jbe 0x3a41'),
    ('seg_06E8_06.asm', '3A3E', 'jmp 0x3b3d'),
    ('seg_06E8_06.asm', '3A41', 'mov word ptr [bp - 4], ax'),
    ('seg_06E8_06.asm', '3A44', 'jmp 0x3a49'),
    ('seg_06E8_06.asm', '3A46', 'inc word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3A49', 'xor ax, ax'),
    ('seg_06E8_06.asm', '3A4B', 'mov word ptr [bp - 0xc], ax'),
    ('seg_06E8_06.asm', '3A4E', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3A51', 'shl di, 1'),
    ('seg_06E8_06.asm', '3A53', 'mov ax, word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3A57', 'shl ax, 3'),
    ('seg_06E8_06.asm', '3A5A', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_06.asm', '3A5E', 'add di, ax'),
    ('seg_06E8_06.asm', '3A60', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_06.asm', '3A63', 'xor ah, ah'),
    ('seg_06E8_06.asm', '3A65', 'push ax'),
    ('seg_06E8_06.asm', '3A66', 'call far 1B55:0E7A'),
    ('seg_06E8_06.asm', '3A6B', 'mov byte ptr [bp - 0xf], al'),
    ('seg_06E8_06.asm', '3A6E', 'cmp byte ptr [bp - 0xf], 0'),
    ('seg_06E8_06.asm', '3A72', 'je 0x3a7b'),
    ('seg_06E8_06.asm', '3A74', 'mov word ptr [bp - 0xa], 9'),
    ('seg_06E8_06.asm', '3A79', 'jmp 0x3a94'),
    ('seg_06E8_06.asm', '3A7B', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_06.asm', '3A7F', 'cmp byte ptr es:[di], 5'),
    ('seg_06E8_06.asm', '3A83', 'mov al, 0'),
    ('seg_06E8_06.asm', '3A85', 'jae 0x3a88'),
    ('seg_06E8_06.asm', '3A87', 'inc ax'),
    ('seg_06E8_06.asm', '3A88', 'cwde'),
    ('seg_06E8_06.asm', '3A89', 'mov di, ax'),
    ('seg_06E8_06.asm', '3A8B', 'mov al, byte ptr [di + 0x378]'),
    ('seg_06E8_06.asm', '3A8F', 'xor ah, ah'),
    ('seg_06E8_06.asm', '3A91', 'mov word ptr [bp - 0xa], ax'),
    ('seg_06E8_06.asm', '3A94', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3A97', 'shl di, 1'),
    ('seg_06E8_06.asm', '3A99', 'push word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3A9D', 'call 0x2ba1'),
    ('seg_06E8_06.asm', '3AA0', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_06.asm', '3AA3', 'inc word ptr [bp - 0xc]'),
    ('seg_06E8_06.asm', '3AA6', 'cmp word ptr [bp - 6], 0'),
    ('seg_06E8_06.asm', '3AAA', 'jne 0x3ab4'),
    ('seg_06E8_06.asm', '3AAC', 'mov ax, word ptr [bp - 0xc]'),
    ('seg_06E8_06.asm', '3AAF', 'cmp ax, word ptr [bp - 0xa]'),
    ('seg_06E8_06.asm', '3AB2', 'jb 0x3a94'),
    ('seg_06E8_06.asm', '3AB4', 'cmp word ptr [bp - 6], 0'),
    ('seg_06E8_06.asm', '3AB8', 'je 0x3b32'),
    ('seg_06E8_06.asm', '3ABA', 'cmp byte ptr [bp - 0xf], 0'),
    ('seg_06E8_06.asm', '3ABE', 'je 0x3acf'),
    ('seg_06E8_06.asm', '3AC0', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3AC3', 'shl di, 1'),
    ('seg_06E8_06.asm', '3AC5', 'push word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3AC9', 'push bp'),
    ('seg_06E8_06.asm', '3ACA', 'call 0x36ea'),
    ('seg_06E8_06.asm', '3ACD', 'jmp 0x3b32'),
    ('seg_06E8_06.asm', '3ACF', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3AD2', 'shl di, 1'),
    ('seg_06E8_06.asm', '3AD4', 'push word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3AD8', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3ADB', 'shl di, 1'),
    ('seg_06E8_06.asm', '3ADD', 'mov ax, word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3AE1', 'shl ax, 3'),
    ('seg_06E8_06.asm', '3AE4', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_06.asm', '3AE8', 'add di, ax'),
    ('seg_06E8_06.asm', '3AEA', 'mov al, byte ptr es:[di]'),
    ('seg_06E8_06.asm', '3AED', 'xor ah, ah'),
    ('seg_06E8_06.asm', '3AEF', 'push ax'),
    ('seg_06E8_06.asm', '3AF0', 'push 0'),
    ('seg_06E8_06.asm', '3AF2', 'push 0'),
    ('seg_06E8_06.asm', '3AF4', 'push 0'),
    ('seg_06E8_06.asm', '3AF6', 'call far 1B55:6447'),
    ('seg_06E8_06.asm', '3AFB', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3AFE', 'shl di, 1'),
    ('seg_06E8_06.asm', '3B00', 'push word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3B04', 'push bp'),
    ('seg_06E8_06.asm', '3B05', 'call 0x3576'),
    ('seg_06E8_06.asm', '3B08', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3B0B', 'shl di, 1'),
    ('seg_06E8_06.asm', '3B0D', 'push word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3B11', 'push word ptr [bp - 8]'),
    ('seg_06E8_06.asm', '3B14', 'push cs'),
    ('seg_06E8_06.asm', '3B15', 'call 0x2dc6'),
    ('seg_06E8_06.asm', '3B18', 'mov di, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3B1B', 'shl di, 1'),
    ('seg_06E8_06.asm', '3B1D', 'mov ax, word ptr [di - 0x2e26]'),
    ('seg_06E8_06.asm', '3B21', 'shl ax, 3'),
    ('seg_06E8_06.asm', '3B24', 'les di, ptr [0xd7ba]'),
    ('seg_06E8_06.asm', '3B28', 'add di, ax'),
    ('seg_06E8_06.asm', '3B2A', 'mov al, byte ptr es:[di + 7]'),
    ('seg_06E8_06.asm', '3B2E', 'mov byte ptr es:[di + 6], al'),
    ('seg_06E8_06.asm', '3B32', 'mov ax, word ptr [bp - 4]'),
    ('seg_06E8_06.asm', '3B35', 'cmp ax, word ptr [bp - 0x12]'),
    ('seg_06E8_06.asm', '3B38', 'je 0x3b3d'),
    ('seg_06E8_06.asm', '3B3A', 'jmp 0x3a46'),
    ('seg_06E8_06.asm', '3B3D', 'cmp word ptr [bp - 0xe], 0'),
    ('seg_06E8_06.asm', '3B41', 'jne 0x3b45'),
    ('seg_06E8_06.asm', '3B43', 'jmp 0x3b5e'),
    ('seg_06E8_06.asm', '3B45', 'les di, ptr [0xdd5c]'),
    ('seg_06E8_06.asm', '3B49', 'push es'),
    ('seg_06E8_06.asm', '3B4A', 'push di'),
    ('seg_06E8_06.asm', '3B4B', 'les di, ptr [0xdd58]'),
    ('seg_06E8_06.asm', '3B4F', 'push es'),
    ('seg_06E8_06.asm', '3B50', 'push di'),
    ('seg_06E8_06.asm', '3B51', 'push 0xfa0'),
    ('seg_06E8_06.asm', '3B54', 'call far 26C9:0A12'),
    ('seg_06E8_06.asm', '3B59', 'call far 232A:099B'),
    ('seg_06E8_06.asm', '3B5E', 'leave'),
    ('seg_06E8_06.asm', '3B5F', 'retf'),
    ('seg_0AB9_17.asm', 'B43B', 'jmp 0xb440'),
    ('seg_0AB9_17.asm', 'B43D', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B440', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_17.asm', 'B445', 'jmp 0xb44a'),
    ('seg_0AB9_17.asm', 'B447', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B44A', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B44D', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B44F', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B451', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B454', 'cwde'),
    ('seg_0AB9_17.asm', 'B455', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B458', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B45A', 'cmp word ptr [di - 0x2eba], 0x1388'),
    ('seg_0AB9_17.asm', 'B460', 'jle 0xb478'),
    ('seg_0AB9_17.asm', 'B462', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B465', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B467', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B469', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B46C', 'cwde'),
    ('seg_0AB9_17.asm', 'B46D', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B470', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B472', 'sub word ptr [di - 0x2eba], 0x2710'),
    ('seg_0AB9_17.asm', 'B478', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B47B', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B47D', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B47F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B482', 'cwde'),
    ('seg_0AB9_17.asm', 'B483', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B486', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B488', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_0AB9_17.asm', 'B48C', 'cmp ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B48F', 'jle 0xb4cb'),
    ('seg_0AB9_17.asm', 'B491', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B494', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B496', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B498', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B49B', 'cwde'),
    ('seg_0AB9_17.asm', 'B49C', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B49E', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B4A0', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_17.asm', 'B4A5', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'B4A9', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B4AB', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B4AD', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_17.asm', 'B4B1', 'mov word ptr [0xd142], ax'),
    ('seg_0AB9_17.asm', 'B4B4', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B4B7', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B4B9', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B4BB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B4BE', 'cwde'),
    ('seg_0AB9_17.asm', 'B4BF', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B4C2', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B4C4', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_0AB9_17.asm', 'B4C8', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_17.asm', 'B4CB', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_0AB9_17.asm', 'B4CF', 'je 0xb4d4'),
    ('seg_0AB9_17.asm', 'B4D1', 'jmp 0xb447'),
    ('seg_0AB9_17.asm', 'B4D4', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_17.asm', 'B4D8', 'je 0xb4dd'),
    ('seg_0AB9_17.asm', 'B4DA', 'jmp 0xb43d'),
    ('seg_0AB9_17.asm', 'B4DD', 'cmp word ptr [0xd142], 0'),
    ('seg_0AB9_17.asm', 'B4E2', 'je 0xb52a'),
    ('seg_0AB9_17.asm', 'B4E4', 'mov ax, word ptr [0xd142]'),
    ('seg_0AB9_17.asm', 'B4E7', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'B4EA', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'B4EE', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B4F0', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_17.asm', 'B4F3', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_17.asm', 'B4F6', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_17.asm', 'B4F9', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B4FB', 'push ax'),
    ('seg_0AB9_17.asm', 'B4FC', 'call far 1B55:0E7A'),
    ('seg_0AB9_17.asm', 'B501', 'or al, al'),
    ('seg_0AB9_17.asm', 'B503', 'je 0xb52a'),
    ('seg_0AB9_17.asm', 'B505', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B508', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_0AB9_17.asm', 'B50D', 'jbe 0xb52a'),
    ('seg_0AB9_17.asm', 'B50F', 'mov dx, word ptr [0xd142]'),
    ('seg_0AB9_17.asm', 'B513', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_17.asm', 'B516', 'cmp al, byte ptr [0xdcba]'),
    ('seg_0AB9_17.asm', 'B51A', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'B51C', 'je 0xb51f'),
    ('seg_0AB9_17.asm', 'B51E', 'inc ax'),
    ('seg_0AB9_17.asm', 'B51F', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B521', 'inc ax'),
    ('seg_0AB9_17.asm', 'B522', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B524', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B526', 'mov word ptr [di - 0x2ebe], dx'),
    ('seg_0AB9_17.asm', 'B52A', 'leave'),
    ('seg_0AB9_17.asm', 'B52B', 'ret'),
    ('seg_1B55_02.asm', '0E7A', 'enter 2, 0'),
    ('seg_1B55_02.asm', '0E7E', 'mov al, byte ptr [0xdcba]'),
    ('seg_1B55_02.asm', '0E81', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0E83', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0E86', 'je 0xe96'),
    ('seg_1B55_02.asm', '0E88', 'mov al, byte ptr [0xdcbb]'),
    ('seg_1B55_02.asm', '0E8B', 'xor ah, ah'),
    ('seg_1B55_02.asm', '0E8D', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_02.asm', '0E90', 'je 0xe96'),
    ('seg_1B55_02.asm', '0E92', 'mov al, 0'),
    ('seg_1B55_02.asm', '0E94', 'jmp 0xe98'),
    ('seg_1B55_02.asm', '0E96', 'mov al, 1'),
    ('seg_1B55_02.asm', '0E98', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_02.asm', '0E9B', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_02.asm', '0E9E', 'leave'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
    ('seg_01EF_07.asm', '4E31', 'call 0x1b2'),
    ('seg_01EF_07.asm', '4E34', 'call far 06E8:3A1D'),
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


CALLERS = {     # (the operand's text, the files it is searched in): the call sites that exist in the whole listing
    'offer 06E8:36EA': (r'call 0x36ea\b', 'seg_06E8_*.asm', [('seg_06E8_06.asm', '3ACA')]),
    'week pass 06E8:3A1D': (r'call far 06E8:3A1D\b', 'seg_*.asm', [('seg_01EF_07.asm', '4E34')]),
    'list builder 01EF:01B2': (r'call 0x1b2\b', 'seg_01EF_*.asm', [('seg_01EF_07.asm', '4E31')]),
    'squad pass 01EF:0000': (r'call 0\b', 'seg_01EF_*.asm', [('seg_01EF_01.asm', '024A'), ('seg_01EF_01.asm', '025E')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(read_all=None):
    """Every instruction of the listing whose operand names the routine: the call sites are exactly the ones the finding says (a far pointer or a jump to the routine would show here too)."""
    problems = []
    for name, (pattern, files, expected) in CALLERS.items():
        found = []
        for path in sorted(CODE.glob(files)):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    far36ea = [p.name for p in sorted(CODE.glob('seg_*.asm')) if re.search(r'06E8:36EA|0x36ea.*06E8', p.read_text().replace('call 0x36ea', ''))]
    if [n for n in far36ea if not n.startswith('seg_06E8_05')]:
        problems.append(f'06E8:36EA is named outside its own routine in {far36ea}')
    return problems


IDS = list(range(1, 22)) + [255, 256, 300]
FUZZ = [(1, 120), (2, 120), (3, 120)]          # (seed, cases) per routine
CLUB1, CLUB2 = 5, 9


def rand_player(rng, human_clubs):
    p8 = bytearray(8)
    p8[0] = rng.choice(list(human_clubs) + [20, 21])
    p8[1] = rng.choice([0, 16, 17, 17, 18, 18, 25, 33, 200])
    p8[5] = rng.randrange(256)
    p8[6], p8[7] = rng.randrange(256), rng.randrange(256)
    p15 = bytearray(rng.randrange(256) for _ in range(15))
    p15[8] = rng.choice([0, 1, 5, 127, 128, 200, 255])
    p15[0xC] = rng.choice([0, 1, 1, 2, 10, 11, 11, 12, 255])
    p15[0xD] = rng.choice([0, 1, 2, 2, 2, 3])
    return bytes(p8), bytes(p15)


def base_state(rng, humans=2):
    club1, club2 = CLUB1, CLUB2
    dcb9 = {1: club1, 2: club2 if rng.random() < 0.8 else 0}
    record = {c: bytes(rng.randrange(256) for _ in range(62)) for c in (club1, club2, 20)}
    game = bytearray(rng.randrange(256) for _ in range(0x40 + 0x28 * 3))
    game[0] = rng.randrange(0, 12)
    game[3] = rng.choice([1, 2])
    game[4] = rng.choice([1, 2])
    p8, p15 = {}, {}
    for pid in IDS:
        p8[pid], p15[pid] = rand_player(rng, [club1, club2])
    d142 = {k: rng.choice([0, 0] + IDS) for k in (1, 2)}
    return {'dcb9': dcb9, 'clubs': record, 'game': bytes(game), 'p8': p8, 'p15': p15, 'd142': d142, 'attempts': (rng.choice([0, 1]), rng.choice([0, 2, 3]))}


def squad_case(rng):
    state = base_state(rng)
    ids = [rng.choice([0, 0] + IDS) if rng.random() < 0.85 else 0 for _ in range(20)]
    answers = {k: [rng.choice([0, 1, 2, 255]) for _ in range(20)] for k in ('notice', 'young', 'renew')}
    return state, ids, answers


def squad_machine(state, ids, answers):
    seg, off = ORACLE.LAYOUT['game'][1], ORACLE.LAYOUT['game'][2]
    scratch = bytearray(state['game'])
    for i, pid in enumerate(ids):
        scratch[0x30 + 2 * i:0x30 + 2 * i + 2] = pid.to_bytes(2, 'little')       # the list lives in the game record's bytes 0x30 ...: 20 words
    st = {**state, 'game': bytes(scratch) if False else state['game']}
    # the list is a far pointer to 20 words: put them in the record of a spare club (record 30)
    record = bytearray(62)
    for i, pid in enumerate(ids):
        record[2 * i:2 * i + 2] = pid.to_bytes(2, 'little')
    st['clubs'] = {**state['clubs'], 30: bytes(record)}
    values = {k: list(v) for k, v in answers.items()}
    out = ORACLE.squad_pass((ORACLE.LAYOUT['clubs'][1], ORACLE.LAYOUT['clubs'][2] + 62 * 29), st, values)
    return out, st


def machine_events(raw):
    out = []
    for name, w in raw:
        if name in ('append', 'young', 'buyer', 'notice'):
            out.append((name, w[0]))
        elif name == 'renew':
            out.append(('renew', w[2]))
        elif name == 'release':
            out.append(('release', w[0]))
        elif name == 'squadcall':
            seg, off = w[2], w[1]
            if seg == ORACLE.LAYOUT['clubs'][1]:
                out.append(('squad', 'club', (off - ORACLE.LAYOUT['clubs'][2]) // 62 + 1))
            else:
                out.append(('squad', 'second', (off - ORACLE.LAYOUT['game'][2] - 0x30) // 0x28))
        elif name == 'offer':
            out.append(('offer', w[1]))
        elif name == 'enter6447':
            out.append(('enter6447', w[4], w[3]))
        elif name == 'arrive':
            out.append(('arrive', w[1]))
        elif name == 'leave':
            out.append(('leave', w[1]))
        else:
            out.append((name,))
    return out


def squad_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, ids, answers) in enumerate(cases if cases is not None else [squad_case(random.Random(seed * 7919 + k)) for seed, count in FUZZ[:1] for k in range(count)]):
        out, st = squad_machine(state, ids, answers)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, p15, released = model.squad_pass(st, ids, answers)
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        for pid in p15:
            if out['p15'][15 * pid:15 * pid + 15] != bytes(p15[pid]):
                problems.append(f'case {n}: player {pid} is {out["p15"][15 * pid:15 * pid + 15].hex()}, the model says {bytes(p15[pid]).hex()}')
                break
        club = st['dcb9'][st['game'][4]] if st['game'][4] in st['dcb9'] else 0
        before = st['clubs'].get(club, bytes(62))[0x32] if club else 0
        after = out['clubs'][62 * (club - 1) + 0x32] if club else 0
        if club and (before - after) % 256 != released % 256:
            problems.append(f'case {n}: the club {club} byte +0x32 fell by {(before - after) % 256}, the model says {released}')
    return problems


def list_case(rng):
    state = base_state(rng)
    state['game'] = bytes(state['game'][:3]) + bytes([rng.choice([1, 2])]) + bytes(state['game'][4:])
    if rng.random() < 0.25:
        state['dcb9'] = {1: 0, 2: 0}          # no human manager with a club: the byte +4 is left as it was
    else:
        state['dcb9'][1] = CLUB1
    return state


def list_problems(model=MODEL, cases=None):
    problems = []
    for n, state in enumerate(cases if cases is not None else [list_case(random.Random(seed * 104729 + k)) for seed, count in FUZZ[1:2] for k in range(count)]):
        st = {**state, 'order': {j: state['dcb9'][1] for j in range(1, 177)}}   # every club of the order is a human club (or 0)
        out = ORACLE.week_list(st, {})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, current = model.week_list(state, {})
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        game = out['game']
        if game[4] != current or out['count'] != 0:
            problems.append(f'case {n}: the byte +4 is {game[4]} (model {current}), the list count {out["count"]}')
    return problems


def offers_case(rng):
    state = base_state(rng)
    n = rng.randrange(0, 7)
    state['list'] = [rng.choice(IDS) for _ in range(n)]
    buyers = [rng.choice([0, 0, 31, 40]) for _ in range(80)]
    flags = [rng.choice([0, 0, 1]) for _ in range(20)]
    return state, buyers, flags


def offers_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, buyers, flags) in enumerate(cases if cases is not None else [offers_case(random.Random(seed * 1299709 + k)) for seed, count in FUZZ[2:3] for k in range(count)]):
        st = {**state, 'p8': {k: bytearray(v) for k, v in state['p8'].items()}}
        out = ORACLE.offers(state, {'buyer': list(buyers), 'flag': list(flags)})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events = model.offers(st, buyers, flags)
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        for pid in st['p8']:
            if out['p8'][8 * pid:8 * pid + 8] != bytes(st['p8'][pid]):
                problems.append(f'case {n}: the 8-byte record of player {pid} is {out["p8"][8 * pid:8 * pid + 8].hex()}, the model says {bytes(st["p8"][pid]).hex()}')
                break
    return problems


def match_case(rng):
    """Two sides' squads (clubs 5 and 9, a human club and a computer club or both), scores around the thresholds 60, 0x1388 and 0x2710."""
    state = base_state(rng)
    sides = {0: rng.choice([CLUB1, CLUB2, 20]), 1: rng.choice([CLUB1, CLUB2, 20])}
    clubs = {}
    for club in set(sides.values()) | set(state['clubs']):
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = rng.choice(IDS).to_bytes(2, 'little')
        clubs[club] = bytes(rec)
    scores = {}
    for side in (0, 1):
        for slot in range(1, 21):
            scores[(side, slot)] = rng.choice([0, 55, 60, 61, 100, 5000, 5001, 10055, 10061, 10100, 15000, 0x8000, 0xFFFF, rng.randrange(0x10000)])
    state.update({'sides': sides, 'clubs': clubs, 'scores': scores})
    state['d142'] = {0: rng.choice([0, 0] + IDS), 1: rng.choice([0] + IDS), 2: rng.choice([0] + IDS)}
    return state


def match_problems(model=MODEL, cases=None):
    problems = []
    for n, state in enumerate(cases if cases is not None else [match_case(random.Random(seed * 15485863 + k)) for seed, count in FUZZ[0:1] for k in range(count)]):
        out = ORACLE.match_best(state)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            words, scores = model.match_best(state)
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if out['d142'] != words:
            problems.append(f'case {n}: DS:D142 ... is {out["d142"]}, the model says {words}')
        for (side, slot), score in scores.items():
            got = int.from_bytes(out['scores'][0x28 * side + 2 * slot:0x28 * side + 2 * slot + 2], 'little')
            if got != score:
                problems.append(f'case {n}: the score of side {side} slot {slot} is {got}, the model says {score}')
                break
    return problems


def sq_state(game0=0, p8age=30, p8_5=0, fit=5, contract=1, mark=2, club=CLUB1, d142=(0, 0), m=1, pid=7):
    """One player `pid` (club `club`), the human club 5 as manager 1 and 9 as manager 2."""
    game = bytearray(0x40 + 0x28 * 3)
    game[0], game[3], game[4] = game0, 2, m
    rec = bytearray(15)
    rec[8], rec[0xC], rec[0xD] = fit, contract, mark
    p8 = bytearray(8)
    p8[0], p8[1], p8[5] = club, p8age, p8_5
    return {'dcb9': {1: CLUB1, 2: CLUB2}, 'clubs': {CLUB1: bytes(62), CLUB2: bytes([0] * 50 + [20] + [0] * 11)}, 'game': bytes(game), 'p8': {pid: bytes(p8)}, 'p15': {pid: bytes(rec)},
            'd142': {1: d142[0], 2: d142[1]}}


SQUAD_CLAIMS = [    # (name, the state's arguments, the answers (notice, young, renew), the events, the player's byte +0xD afterwards, +0xC afterwards)
    ('a marked player, fit, with the week and his byte +5 of one parity, is listed (and his contract counts down)', {}, (1, 1, 1), [('append', 7), ('renew', 7)], 2, 0),
    ('another parity: not listed', dict(p8_5=1), (1, 1, 1), [('renew', 7)], 2, 0),
    ('the odd weeks list the odd byte +5', dict(game0=3, p8_5=5), (1, 1, 1), [('append', 7), ('renew', 7)], 2, 0),
    ('not fit (byte +8 = 0, or above 127: negative)', dict(fit=0), (1, 1, 1), [('renew', 7)], 2, 0),
    ('a byte +8 above 127 is negative: not listed', dict(fit=128), (1, 1, 1), [('renew', 7)], 2, 0),
    ('the player the manager already offered (DS:D142[k]) is not listed again', dict(d142=(7, 0)), (1, 1, 1), [('renew', 7)], 2, 0),
    ('the other manager\'s player: the second manager\'s word', dict(club=CLUB2, d142=(0, 7)), (1, 1, 1), [('renew', 7)], 2, 0),
    ('a player not marked is not listed', dict(mark=0), (1, 1, 1), [('renew', 7)], 0, 0),
    ('no contract left (0): nothing', dict(contract=0, mark=0), (1, 1, 1), [], 0, 0),
    ('a contract of 11 falls to 10: the notice; yes: the renewal screen', dict(contract=11, mark=0), (1, 1, 1), [('notice', 7), ('renew', 7)], 0, 10),
    ('the notice answered no: nothing more', dict(contract=11, mark=0), (0, 1, 1), [('notice', 7)], 0, 10),
    ('a contract of 5 falls to 4: nothing more', dict(contract=5, mark=0), (1, 1, 1), [], 0, 4),
    ('at 0 (from 1), age 18 or more: the renewal screen; refused (answer 0): marked for sale', dict(mark=0), (1, 1, 0), [('renew', 7)], 2, 0),
    ('at 0, the renewal accepted: not marked', dict(mark=0), (1, 1, 1), [('renew', 7)], 0, 0),
    ('at 0, age 17 or less: the young test; passed (answer 1): nothing', dict(mark=0, p8age=17), (1, 1, 1), [('young', 7)], 0, 0),
    ('at 0, age 17 or less, the test answers 0: released from the list, the club\'s count falls', dict(mark=0, p8age=17), (1, 0, 1), [('young', 7), ('release', 1)], 0, 0),
]


def squad_claim_problems(claims=None, model=MODEL):
    problems = []
    for name, args, answers, events, mark, contract in (SQUAD_CLAIMS if claims is None else claims):
        state = sq_state(**args)
        ans = {'notice': [answers[0]] * 3, 'young': [answers[1]] * 3, 'renew': [answers[2]] * 3}
        got, p15, _ = model.squad_pass(state, [7] + [0] * 19, ans)
        if got != events or p15[7][0xD] != mark or p15[7][0xC] != contract:
            problems.append(f'{name}: the model gives {got}, +0xD {p15[7][0xD]}, +0xC {p15[7][0xC]}; the claim is {events}, {mark}, {contract}')
        problems += [f'{name}: {p}' for p in squad_problems(model, [(state, [7] + [0] * 19, ans)])]
    return problems


def list_claim_problems(model=MODEL):
    problems = []
    state = sq_state(d142=(7, 0))
    state['game'] = bytes(3) + bytes([2, 1]) + bytes(len(state['game']) - 5)
    state['dcb9'] = {1: CLUB1, 2: 0}
    expected = [('append', 7), ('squad', 'club', CLUB1), ('squad', 'second', 1)]
    events, current = model.week_list(state, {})
    if events != expected or current != 1:
        problems.append(f'week list: {events}, {current} != {expected}, 1')
    problems += [f'week list: {p}' for p in list_problems(model, [state])]
    return problems


OFFER_CLAIMS = [    # (name, the week, the list's players' clubs, the buyers, the flags, the events)
    ('a human club\'s player: nine attempts at most, the first buyer ends them, the offer to the human', 3, [CLUB1], [0, 0, 31], [0], [('buyer', 7)] * 3 + [('offer', 7)]),
    ('nine attempts without a buyer: no offer', 3, [CLUB1], [0] * 9, [], [('buyer', 7)] * 9),
    ('a computer club\'s player in the first weeks: two attempts', 3, [20], [0, 0], [], [('buyer', 7)] * 2),
    ('a computer club\'s player from the week 5: one attempt (the loop is a do-while)', 5, [20], [0], [], [('buyer', 7)]),
    ('a computer club\'s buyer: the transfer', 9, [20], [31], [0], [('buyer', 7), ('enter6447', 7, 20), ('arrive', 7), ('leave', 7)]),
    ('a notice raised by the arrival ends the pass with a key wait', 9, [20], [31], [1], [('buyer', 7), ('enter6447', 7, 20), ('arrive', 7), ('leave', 7), ('flush',), ('key',)]),
    ('a notice raised by the offer to the human too', 9, [CLUB2], [31], [1], [('buyer', 7), ('offer', 7), ('flush',), ('key',)]),
]


def offer_claim_problems(model=MODEL):
    problems = []
    for name, week, clubs, buyers, flags, expected in OFFER_CLAIMS:
        state = sq_state(game0=week)
        state['p8'] = {7: bytes([clubs[0], 30, 0, 0, 0, 0, 5, 6])}
        state['p15'] = {7: bytes(15)}
        state['list'] = [7]
        state['attempts'] = (0, 2)
        got = model.offers({**state, 'p8': {7: bytearray(state['p8'][7])}}, list(buyers) + [0] * 20, list(flags) + [0] * 5)
        if got != expected:
            problems.append(f'{name}: the model gives {got}, the claim is {expected}')
        problems += [f'{name}: {p}' for p in offers_problems(model, [(state, list(buyers) + [0] * 20, list(flags) + [0] * 5)])]
    return problems


def match_claim_problems(model=MODEL):
    problems = []
    state = {'dcb9': {1: CLUB1, 2: CLUB2}, 'game': bytes(0x40 + 0x28 * 3), 'attempts': (0, 2)}
    rec = bytearray(62)
    rec[0:4] = (7).to_bytes(2, 'little') + (8).to_bytes(2, 'little')
    rec2 = bytearray(62)
    rec2[0:2] = (9).to_bytes(2, 'little')
    state['clubs'] = {CLUB1: bytes(rec), 20: bytes(rec2)}
    state['sides'] = {0: CLUB1, 1: 20}
    state['p8'] = {7: bytes([CLUB1, 30, 0, 0, 0, 0, 0, 0]), 8: bytes([CLUB1, 17, 0, 0, 0, 0, 0, 0]), 9: bytes([20, 30, 0, 0, 0, 0, 0, 0])}
    state['p15'] = {k: bytes(15) for k in (7, 8, 9)}
    cases = [
        ('a score of 60 does not beat the start value 60; 61 does', {(0, 1): 60, (0, 2): 0}, [0, 0, 0]),
        ('61 makes his player the best, a human club\'s player over 17 is stored for his manager', {(0, 1): 61}, [7, 7, 0]),
        ('a player of 17 is not stored (the best stays in DS:D142)', {(0, 2): 61}, [8, 0, 0]),
        ('a computer club\'s best player is not stored', {(1, 1): 61}, [9, 0, 0]),
        ('the biased score 10061 loses 10000 and is 61', {(0, 1): 10061}, [7, 7, 0]),
        ('the higher score wins across the two sides, and only that player is stored (the computer club\'s: nothing stored)', {(0, 1): 61, (1, 1): 70}, [9, 0, 0]),
    ]
    for name, scores, want in cases:
        st = {**state, 'scores': {(side, slot): scores.get((side, slot), 0) for side in (0, 1) for slot in range(1, 21)}, 'd142': {0: 0, 1: 0, 2: 0}}
        words, _ = model.match_best(st)
        if words != want:
            problems.append(f'{name}: the model gives {words}, the claim is {want}')
        problems += [f'{name}: {p}' for p in match_problems(model, [st])]
    return problems


def claim_problems(model=MODEL):
    return squad_claim_problems(model=model) + list_claim_problems(model) + offer_claim_problems(model) + match_claim_problems(model)


def all_problems(model=MODEL):
    return squad_problems(model) + list_problems(model) + offers_problems(model) + match_problems(model)


def build_record():
    stats = {}
    state_cases = [squad_case(random.Random(seed * 7919 + k)) for seed, count in FUZZ[:1] for k in range(count)]
    appended = released = 0
    for state, ids, answers in state_cases:
        events, _, rel = MODEL.squad_pass(state, ids, answers)
        appended += sum(1 for e in events if e[0] == 'append')
        released += rel
    stats['squad'] = {'cases': len(state_cases), 'appends': appended, 'releases': released}
    lists = [list_case(random.Random(seed * 104729 + k)) for seed, count in FUZZ[1:2] for k in range(count)]
    stats['list'] = {'cases': len(lists), 'squad_calls': sum(len([e for e in MODEL.week_list(s, {})[0] if e[0] == 'squad']) for s in lists)}
    offered = []
    for k in range(FUZZ[2][1]):
        state, buyers, flags = offers_case(random.Random(FUZZ[2][0] * 1299709 + k))
        st = {**state, 'p8': {p: bytearray(v) for p, v in state['p8'].items()}}
        offered.append(MODEL.offers(st, buyers, flags))
    stats['offers'] = {'cases': len(offered), 'offers_to_the_human': sum(1 for ev in offered for e in ev if e[0] == 'offer'), 'transfers': sum(1 for ev in offered for e in ev if e[0] == 'enter6447')}
    matches = [match_case(random.Random(seed * 15485863 + k)) for seed, count in FUZZ[0:1] for k in range(count)]
    stats['match'] = {'cases': len(matches), 'stored': sum(1 for s in matches if any(MODEL.match_best(s)[0][1:]))}
    return {'schema': 'offer-producers/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], **stats}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def weeks_problems():
    spec = importlib.util.spec_from_file_location('t331_weeks', HERE / 'weeks.py')
    weeks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(weeks)
    return weeks, weeks.problems(json.loads(weeks.RECORD.read_text()))


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    weeks, bad = weeks_problems()
    problems += bad
    if problems:
        raise SystemExit('T331 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T331 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites of 36EA, 3A1D, 01B2 and 0000 as stated, '
          f'{sum(rec[k]["cases"] for k in ("squad", "list", "offers", "match"))} random cases against the machine code, {len(SQUAD_CLAIMS) + len(OFFER_CLAIMS) + 7} named claims, the records')
    weeks.check()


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
