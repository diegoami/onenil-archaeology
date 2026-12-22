#!/usr/bin/env python3
"""T529 (F524): ten routines (`0AB9:8A0F 8A62 E5EF`, `1B55:2735 478C 5634 6308 6350 791E 7991`).

    python3 runs/T529/check.py --check       the listing (digest of each routine, every instruction), the rules (model.py)
                                             against the machine code on seeded random states, the call sites
    python3 runs/T529/check.py --record      write ten-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'ten-r0001.json'


def _load(name):
    spec = importlib.util.spec_from_file_location(f't529_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
NAMES = list(ORACLE.ENTRIES)
SEGMENTS = {name: f'{entry[0]:04X}' for name, entry in ORACLE.ENTRIES.items()}
FILES = {'8A0F': 'seg_0AB9_14.asm', '8A62': 'seg_0AB9_14.asm', 'E5EF': 'seg_0AB9_21.asm', '2735': 'seg_1B55_04.asm',
         '478C': 'seg_1B55_07.asm', '5634': 'seg_1B55_08.asm', '6308': 'seg_1B55_10.asm', '6350': 'seg_1B55_10.asm',
         '791E': 'seg_1B55_12.asm', '7991': 'seg_1B55_12.asm'}
FRAME = 0xF000

PINS = {    # routine: (sha256 of the routine's listing lines, number of lines)
    '8A0F': ('47ca28eebc16594bcd53c4e91d1d78eaddbcde7b64445456d68fa4ca93215432', 38),
    '8A62': ('dd6d8d3a6049067bd505bcf2d5ca5e76c3cfc7b629ad38efc35f0570a7fe0d74', 71),
    'E5EF': ('a87b2fe30928d973adc8634bd872ab67595920fb8439e0352b739177ae154109', 56),
    '2735': ('d13aab2ade181863a7545c8391a85d50945d08d43787b25cce69f2ebd96f2e23', 108),
    '478C': ('8766831d607949519fc34632ccd67cc1076e13ed0bde6af959f8a77d0016859d', 69),
    '5634': ('c07a1f838c91f811e5bc8bdb8104dc6e2ff25cbd5f4a9cd532c315ccd3ac9ff7', 75),
    '6308': ('fb9c3428f3de44d699cb868da55a4450d4772189ef0472d79b11af0589545690', 26),
    '6350': ('860e574edb3e717ea0070fecbdbc535537d892c25f4b97c6c7125cdeac925c25', 82),
    '791E': ('dca3eb0e5cd579f8f611ae2c65ead6ea97356a066330102aa53dc64033413bb2', 29),
    '7991': ('f8962b60acf3a1f5020db1a96a3f7f75b2f1fca4d30a407dd121d97f0af207a9', 88),
}
CITED = [   # (routine, address, the listing's text): every instruction of the ten
    ('8A0F', '8A0F', 'push bp'),
    ('8A0F', '8A10', 'mov bp, sp'),
    ('8A0F', '8A12', 'cmp byte ptr [0xd91], 0'),
    ('8A0F', '8A17', 'je 0x8a34'),
    ('8A0F', '8A19', 'cmp byte ptr [bp + 6], 0'),
    ('8A0F', '8A1D', 'je 0x8a34'),
    ('8A0F', '8A1F', 'mov di, 0x8a02'),
    ('8A0F', '8A22', 'push cs'),
    ('8A0F', '8A23', 'push di'),
    ('8A0F', '8A24', 'push 0x12'),
    ('8A0F', '8A26', 'push 0x13'),
    ('8A0F', '8A28', 'mov di, 0xdd5c'),
    ('8A0F', '8A2B', 'push ds'),
    ('8A0F', '8A2C', 'push di'),
    ('8A0F', '8A2D', 'call far 232A:039D'),
    ('8A0F', '8A32', 'jmp 0x8a4f'),
    ('8A0F', '8A34', 'mov al, byte ptr [bp + 6]'),
    ('8A0F', '8A37', 'cwde'),
    ('8A0F', '8A38', 'imul di, ax, 0xb'),
    ('8A0F', '8A3B', 'add di, 0xb5a'),
    ('8A0F', '8A3F', 'push ds'),
    ('8A0F', '8A40', 'push di'),
    ('8A0F', '8A41', 'push 0x12'),
    ('8A0F', '8A43', 'push 0x13'),
    ('8A0F', '8A45', 'mov di, 0xdd5c'),
    ('8A0F', '8A48', 'push ds'),
    ('8A0F', '8A49', 'push di'),
    ('8A0F', '8A4A', 'call far 232A:039D'),
    ('8A0F', '8A4F', 'leave'),
    ('8A0F', '8A50', 'ret 4'),
    ('8A62', '8A62', 'enter 8, 0'),
    ('8A62', '8A66', 'mov di, word ptr [bp + 4]'),
    ('8A62', '8A69', 'imul ax, word ptr ss:[di + 4], 0xf'),
    ('8A62', '8A6E', 'les di, ptr [0xd7be]'),
    ('8A62', '8A72', 'add di, ax'),
    ('8A62', '8A74', 'mov word ptr [bp - 4], di'),
    ('8A62', '8A77', 'mov word ptr [bp - 2], es'),
    ('8A62', '8A7A', 'mov di, word ptr [bp + 4]'),
    ('8A62', '8A7D', 'mov ax, word ptr ss:[di + 4]'),
    ('8A62', '8A81', 'shl ax, 3'),
    ('8A62', '8A84', 'les di, ptr [0xd7ba]'),
    ('8A62', '8A88', 'add di, ax'),
    ('8A62', '8A8A', 'cmp byte ptr es:[di + 6], 2'),
    ('8A62', '8A8F', 'jae 0x8a93'),
    ('8A62', '8A91', 'jmp 0x8b05'),
    ('8A62', '8A93', 'push 7'),
    ('8A62', '8A95', 'les di, ptr [bp - 4]'),
    ('8A62', '8A98', 'mov al, byte ptr es:[di + 0xb]'),
    ('8A62', '8A9C', 'xor ah, ah'),
    ('8A62', '8A9E', 'push ax'),
    ('8A62', '8A9F', 'call far 24BC:0259'),
    ('8A62', '8AA4', 'or al, al'),
    ('8A62', '8AA6', 'je 0x8ad0'),
    ('8A62', '8AA8', 'mov di, 0x8a53'),
    ('8A62', '8AAB', 'push cs'),
    ('8A62', '8AAC', 'push di'),
    ('8A62', '8AAD', 'push 0x12'),
    ('8A62', '8AAF', 'push 0x13'),
    ('8A62', '8AB1', 'mov di, 0xdd5c'),
    ('8A62', '8AB4', 'push ds'),
    ('8A62', '8AB5', 'push di'),
    ('8A62', '8AB6', 'call far 232A:039D'),
    ('8A62', '8ABB', 'mov di, 0x8a60'),
    ('8A62', '8ABE', 'push cs'),
    ('8A62', '8ABF', 'push di'),
    ('8A62', '8AC0', 'push 0x12'),
    ('8A62', '8AC2', 'push 0x23'),
    ('8A62', '8AC4', 'mov di, 0xdd5c'),
    ('8A62', '8AC7', 'push ds'),
    ('8A62', '8AC8', 'push di'),
    ('8A62', '8AC9', 'call far 232A:039D'),
    ('8A62', '8ACE', 'jmp 0x8b05'),
    ('8A62', '8AD0', 'mov di, word ptr [bp + 4]'),
    ('8A62', '8AD3', 'mov ax, word ptr ss:[di + 4]'),
    ('8A62', '8AD7', 'shl ax, 3'),
    ('8A62', '8ADA', 'les di, ptr [0xd7ba]'),
    ('8A62', '8ADE', 'add di, ax'),
    ('8A62', '8AE0', 'mov al, byte ptr es:[di]'),
    ('8A62', '8AE3', 'xor ah, ah'),
    ('8A62', '8AE5', 'imul ax, ax, 0x3e'),
    ('8A62', '8AE8', 'les di, ptr [0xd7c2]'),
    ('8A62', '8AEC', 'add di, ax'),
    ('8A62', '8AEE', 'add di, 0xffc2'),
    ('8A62', '8AF2', 'push 8'),
    ('8A62', '8AF4', 'mov al, byte ptr es:[di + 0x39]'),
    ('8A62', '8AF8', 'xor ah, ah'),
    ('8A62', '8AFA', 'push ax'),
    ('8A62', '8AFB', 'call far 24BC:0259'),
    ('8A62', '8B00', 'push ax'),
    ('8A62', '8B01', 'push bp'),
    ('8A62', '8B02', 'call 0x8a0f'),
    ('8A62', '8B05', 'leave'),
    ('8A62', '8B06', 'ret 2'),
    ('E5EF', 'E5EF', 'enter 4, 0'),
    ('E5EF', 'E5F3', 'mov di, word ptr [bp + 4]'),
    ('E5EF', 'E5F6', 'mov ax, word ptr ss:[di + 6]'),
    ('E5EF', 'E5FA', 'mov si, ax'),
    ('E5EF', 'E5FC', 'shl ax, 1'),
    ('E5EF', 'E5FE', 'add ax, si'),
    ('E5EF', 'E600', 'mov dx, ax'),
    ('E5EF', 'E602', 'mov di, word ptr ss:[di - 2]'),
    ('E5EF', 'E606', 'mov al, byte ptr [di - 0x2b05]'),
    ('E5EF', 'E60A', 'xor ah, ah'),
    ('E5EF', 'E60C', 'imul ax, ax, 0xae'),
    ('E5EF', 'E610', 'les di, ptr [0xd7ca]'),
    ('E5EF', 'E614', 'add di, ax'),
    ('E5EF', 'E616', 'add di, dx'),
    ('E5EF', 'E618', 'add di, 0xff4f'),
    ('E5EF', 'E61C', 'mov word ptr [bp - 4], di'),
    ('E5EF', 'E61F', 'mov word ptr [bp - 2], es'),
    ('E5EF', 'E622', 'cmp byte ptr es:[di], 1'),
    ('E5EF', 'E626', 'je 0xe634'),
    ('E5EF', 'E628', 'cmp byte ptr es:[di], 2'),
    ('E5EF', 'E62C', 'je 0xe634'),
    ('E5EF', 'E62E', 'cmp byte ptr es:[di], 9'),
    ('E5EF', 'E632', 'jne 0xe638'),
    ('E5EF', 'E634', 'mov al, 0'),
    ('E5EF', 'E636', 'jmp 0xe63a'),
    ('E5EF', 'E638', 'mov al, 1'),
    ('E5EF', 'E63A', 'mov byte ptr [0xd6dd], al'),
    ('E5EF', 'E63D', 'xor ax, ax'),
    ('E5EF', 'E63F', 'mov word ptr [0xd086], ax'),
    ('E5EF', 'E642', 'mov al, byte ptr [bp + 6]'),
    ('E5EF', 'E645', 'mov di, word ptr [bp + 4]'),
    ('E5EF', 'E648', 'mov byte ptr ss:[di - 7], al'),
    ('E5EF', 'E64C', 'mov di, word ptr ss:[di - 2]'),
    ('E5EF', 'E650', 'mov al, byte ptr [di - 0x2b05]'),
    ('E5EF', 'E654', 'xor ah, ah'),
    ('E5EF', 'E656', 'mov word ptr [0xd6e6], ax'),
    ('E5EF', 'E659', 'les di, ptr [bp - 4]'),
    ('E5EF', 'E65C', 'mov al, byte ptr es:[di + 1]'),
    ('E5EF', 'E660', 'xor ah, ah'),
    ('E5EF', 'E662', 'mov word ptr [0xd6e4], ax'),
    ('E5EF', 'E665', 'mov al, byte ptr es:[di + 2]'),
    ('E5EF', 'E669', 'and al, 0xf'),
    ('E5EF', 'E66B', 'cmp al, 1'),
    ('E5EF', 'E66D', 'mov al, 0'),
    ('E5EF', 'E66F', 'jne 0xe672'),
    ('E5EF', 'E671', 'inc ax'),
    ('E5EF', 'E672', 'mov byte ptr [0xd29], al'),
    ('E5EF', 'E675', 'leave'),
    ('E5EF', 'E676', 'ret 4'),
    ('2735', '2735', 'enter 0x16, 0'),
    ('2735', '2739', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('2735', '273D', 'les di, ptr [0xd7c2]'),
    ('2735', '2741', 'add di, ax'),
    ('2735', '2743', 'add di, 0xffc2'),
    ('2735', '2747', 'mov word ptr [bp - 0x12], di'),
    ('2735', '274A', 'mov word ptr [bp - 0x10], es'),
    ('2735', '274D', 'les di, ptr [0xd7d2]'),
    ('2735', '2751', 'mov al, byte ptr es:[di]'),
    ('2735', '2754', 'xor ah, ah'),
    ('2735', '2756', 'mov si, ax'),
    ('2735', '2758', 'shl ax, 1'),
    ('2735', '275A', 'add ax, si'),
    ('2735', '275C', 'mov dx, ax'),
    ('2735', '275E', 'imul ax, word ptr [bp + 4], 0xae'),
    ('2735', '2763', 'les di, ptr [0xd7ca]'),
    ('2735', '2767', 'add di, ax'),
    ('2735', '2769', 'add di, dx'),
    ('2735', '276B', 'add di, 0xff4f'),
    ('2735', '276F', 'mov word ptr [bp - 0x16], di'),
    ('2735', '2772', 'mov word ptr [bp - 0x14], es'),
    ('2735', '2775', 'mov di, word ptr [bp + 4]'),
    ('2735', '2778', 'mov al, byte ptr [di - 0x26cb]'),
    ('2735', '277C', 'xor ah, ah'),
    ('2735', '277E', 'xor dx, dx'),
    ('2735', '2780', 'mov word ptr [bp - 8], ax'),
    ('2735', '2783', 'mov word ptr [bp - 6], dx'),
    ('2735', '2786', 'cmp byte ptr [0xd6dd], 0'),
    ('2735', '278B', 'jne 0x2794'),
    ('2735', '278D', 'mov word ptr [bp - 0xe], 8'),
    ('2735', '2792', 'jmp 0x27a9'),
    ('2735', '2794', 'les di, ptr [bp - 0x16]'),
    ('2735', '2797', 'cmp byte ptr es:[di], 0'),
    ('2735', '279B', 'jne 0x27a4'),
    ('2735', '279D', 'mov word ptr [bp - 0xe], 0xc'),
    ('2735', '27A2', 'jmp 0x27a9'),
    ('2735', '27A4', 'mov word ptr [bp - 0xe], 0xf'),
    ('2735', '27A9', 'push 0x3e7'),
    ('2735', '27AC', 'call far 232A:076D'),
    ('2735', '27B1', 'cdq'),
    ('2735', '27B2', 'push dx'),
    ('2735', '27B3', 'push ax'),
    ('2735', '27B4', 'push 0'),
    ('2735', '27B6', 'push 0xb'),
    ('2735', '27B8', 'mov ax, word ptr [bp - 8]'),
    ('2735', '27BB', 'mov dx, word ptr [bp - 6]'),
    ('2735', '27BE', 'mov cx, 0x12'),
    ('2735', '27C1', 'xor bx, bx'),
    ('2735', '27C3', 'call far 26C9:0A67'),
    ('2735', '27C8', 'push dx'),
    ('2735', '27C9', 'push ax'),
    ('2735', '27CA', 'call far 24BC:04FA'),
    ('2735', '27CF', 'mov dx, ax'),
    ('2735', '27D1', 'les di, ptr [bp - 0x16]'),
    ('2735', '27D4', 'mov al, byte ptr es:[di + 2]'),
    ('2735', '27D8', 'and al, 0xf'),
    ('2735', '27DA', 'or al, al'),
    ('2735', '27DC', 'mov al, 0'),
    ('2735', '27DE', 'je 0x27e1'),
    ('2735', '27E0', 'inc ax'),
    ('2735', '27E1', 'cwde'),
    ('2735', '27E2', 'imul di, ax, 0xc'),
    ('2735', '27E5', 'add di, dx'),
    ('2735', '27E7', 'mov al, byte ptr [di + 0x1022]'),
    ('2735', '27EB', 'xor ah, ah'),
    ('2735', '27ED', 'xor dx, dx'),
    ('2735', '27EF', 'mov cx, word ptr [bp - 8]'),
    ('2735', '27F2', 'mov bx, word ptr [bp - 6]'),
    ('2735', '27F5', 'call far 26C9:0A2A'),
    ('2735', '27FA', 'mov cx, ax'),
    ('2735', '27FC', 'mov bx, dx'),
    ('2735', '27FE', 'mov ax, word ptr [bp - 0xe]'),
    ('2735', '2801', 'xor dx, dx'),
    ('2735', '2803', 'call far 26C9:0A2A'),
    ('2735', '2808', 'mov cx, ax'),
    ('2735', '280A', 'mov bx, dx'),
    ('2735', '280C', 'les di, ptr [bp - 0x12]'),
    ('2735', '280F', 'mov al, byte ptr es:[di + 0x36]'),
    ('2735', '2813', 'xor ah, ah'),
    ('2735', '2815', 'mov dx, ax'),
    ('2735', '2817', 'mov ax, 0x1f'),
    ('2735', '281A', 'sub ax, dx'),
    ('2735', '281C', 'cdq'),
    ('2735', '281D', 'call far 26C9:0A2A'),
    ('2735', '2822', 'mov cx, 0x1e'),
    ('2735', '2825', 'xor bx, bx'),
    ('2735', '2827', 'call far 26C9:0A67'),
    ('2735', '282C', 'pop cx'),
    ('2735', '282D', 'pop bx'),
    ('2735', '282E', 'add ax, cx'),
    ('2735', '2830', 'adc dx, bx'),
    ('2735', '2832', 'mov word ptr [bp - 0xc], ax'),
    ('2735', '2835', 'mov word ptr [bp - 0xa], dx'),
    ('2735', '2838', 'mov ax, word ptr [bp - 0xc]'),
    ('2735', '283B', 'mov dx, word ptr [bp - 0xa]'),
    ('2735', '283E', 'mov word ptr [bp - 4], ax'),
    ('2735', '2841', 'mov word ptr [bp - 2], dx'),
    ('2735', '2844', 'mov ax, word ptr [bp - 4]'),
    ('2735', '2847', 'mov dx, word ptr [bp - 2]'),
    ('2735', '284A', 'leave'),
    ('2735', '284B', 'ret 2'),
    ('478C', '478C', 'enter 0xa, 0'),
    ('478C', '4790', 'mov di, 0x1d5e'),
    ('478C', '4793', 'push ds'),
    ('478C', '4794', 'push di'),
    ('478C', '4795', 'mov di, 0xdd5c'),
    ('478C', '4798', 'push ds'),
    ('478C', '4799', 'push di'),
    ('478C', '479A', 'call far 232A:052F'),
    ('478C', '479F', 'cmp word ptr [bp + 6], 0'),
    ('478C', '47A3', 'jne 0x47a8'),
    ('478C', '47A5', 'jmp 0x4838'),
    ('478C', '47A8', 'mov ax, word ptr [bp + 6]'),
    ('478C', '47AB', 'shl ax, 3'),
    ('478C', '47AE', 'les di, ptr [0xd7ba]'),
    ('478C', '47B2', 'add di, ax'),
    ('478C', '47B4', 'mov word ptr [bp - 0xa], di'),
    ('478C', '47B7', 'mov word ptr [bp - 8], es'),
    ('478C', '47BA', 'mov word ptr [0xdd64], 0x70'),
    ('478C', '47C0', 'mov al, byte ptr es:[di + 4]'),
    ('478C', '47C4', 'xor ah, ah'),
    ('478C', '47C6', 'mov word ptr [bp - 2], ax'),
    ('478C', '47C9', 'inc word ptr [bp - 2]'),
    ('478C', '47CC', 'mov word ptr [bp - 6], 1'),
    ('478C', '47D1', 'jmp 0x47d6'),
    ('478C', '47D3', 'inc word ptr [bp - 6]'),
    ('478C', '47D6', 'mov dx, word ptr [bp - 6]'),
    ('478C', '47D9', 'les di, ptr [bp - 0xa]'),
    ('478C', '47DC', 'mov al, byte ptr es:[di + 7]'),
    ('478C', '47E0', 'xor ah, ah'),
    ('478C', '47E2', 'imul di, ax, 0x16'),
    ('478C', '47E5', 'add di, dx'),
    ('478C', '47E7', 'mov al, byte ptr [di - 0x6a83]'),
    ('478C', '47EB', 'xor ah, ah'),
    ('478C', '47ED', 'mov dx, ax'),
    ('478C', '47EF', 'les di, ptr [bp - 0xa]'),
    ('478C', '47F2', 'mov al, byte ptr es:[di + 5]'),
    ('478C', '47F6', 'xor ah, ah'),
    ('478C', '47F8', 'imul di, ax, 0x16'),
    ('478C', '47FB', 'add di, dx'),
    ('478C', '47FD', 'mov al, byte ptr [di - 0x694f]'),
    ('478C', '4801', 'xor ah, ah'),
    ('478C', '4803', 'mov word ptr [bp - 4], ax'),
    ('478C', '4806', 'mov ax, word ptr [bp - 4]'),
    ('478C', '4809', 'mul word ptr [bp - 2]'),
    ('478C', '480C', 'shr ax, 8'),
    ('478C', '480F', 'mov word ptr [bp - 4], ax'),
    ('478C', '4812', 'mov ax, word ptr [bp - 6]'),
    ('478C', '4815', 'inc ax'),
    ('478C', '4816', 'imul ax, ax, 0xa0'),
    ('478C', '481A', 'les di, ptr [0xdd5c]'),
    ('478C', '481E', 'add di, ax'),
    ('478C', '4820', 'add di, 0xff8a'),
    ('478C', '4824', 'push es'),
    ('478C', '4825', 'push di'),
    ('478C', '4826', 'mov al, byte ptr [0xdd64]'),
    ('478C', '4829', 'push ax'),
    ('478C', '482A', 'push word ptr [bp - 4]'),
    ('478C', '482D', 'call far 24BC:034B'),
    ('478C', '4832', 'cmp word ptr [bp - 6], 0x16'),
    ('478C', '4836', 'jne 0x47d3'),
    ('478C', '4838', 'leave'),
    ('478C', '4839', 'retf 2'),
    ('5634', '5634', 'enter 0x110, 0'),
    ('5634', '5638', 'mov ax, word ptr [bp + 0xa]'),
    ('5634', '563B', 'or ax, word ptr [bp + 0xc]'),
    ('5634', '563E', 'jne 0x564a'),
    ('5634', '5640', 'xor ax, ax'),
    ('5634', '5642', 'mov word ptr [bp - 4], ax'),
    ('5634', '5645', 'mov word ptr [bp - 2], ax'),
    ('5634', '5648', 'jmp 0x5678'),
    ('5634', '564A', 'push word ptr [bp + 8]'),
    ('5634', '564D', 'push word ptr [bp + 6]'),
    ('5634', '5650', 'push 0'),
    ('5634', '5652', 'push 1'),
    ('5634', '5654', 'call far 24BC:04C0'),
    ('5634', '5659', 'push dx'),
    ('5634', '565A', 'push ax'),
    ('5634', '565B', 'mov ax, word ptr [bp + 0xa]'),
    ('5634', '565E', 'mov dx, word ptr [bp + 0xc]'),
    ('5634', '5661', 'mov cx, 0x64'),
    ('5634', '5664', 'xor bx, bx'),
    ('5634', '5666', 'call far 26C9:0A2A'),
    ('5634', '566B', 'pop cx'),
    ('5634', '566C', 'pop bx'),
    ('5634', '566D', 'call far 26C9:0A67'),
    ('5634', '5672', 'mov word ptr [bp - 4], ax'),
    ('5634', '5675', 'mov word ptr [bp - 2], dx'),
    ('5634', '5678', 'mov ax, word ptr [bp - 4]'),
    ('5634', '567B', 'mov dx, word ptr [bp - 2]'),
    ('5634', '567E', 'mov cx, 0x64'),
    ('5634', '5681', 'xor bx, bx'),
    ('5634', '5683', 'call far 26C9:0A67'),
    ('5634', '5688', 'mov ax, cx'),
    ('5634', '568A', 'mov dx, bx'),
    ('5634', '568C', 'push dx'),
    ('5634', '568D', 'push ax'),
    ('5634', '568E', 'push 2'),
    ('5634', '5690', 'lea di, [bp - 0x10]'),
    ('5634', '5693', 'push ss'),
    ('5634', '5694', 'push di'),
    ('5634', '5695', 'push 0xa'),
    ('5634', '5697', 'call far 26C9:190A'),
    ('5634', '569C', 'cmp byte ptr [bp - 0xf], 0x20'),
    ('5634', '56A0', 'jne 0x56a6'),
    ('5634', '56A2', 'mov byte ptr [bp - 0xf], 0x30'),
    ('5634', '56A6', 'lea di, [bp - 0x110]'),
    ('5634', '56AA', 'push ss'),
    ('5634', '56AB', 'push di'),
    ('5634', '56AC', 'mov ax, word ptr [bp - 4]'),
    ('5634', '56AF', 'mov dx, word ptr [bp - 2]'),
    ('5634', '56B2', 'mov cx, 0x64'),
    ('5634', '56B5', 'xor bx, bx'),
    ('5634', '56B7', 'call far 26C9:0A67'),
    ('5634', '56BC', 'push dx'),
    ('5634', '56BD', 'push ax'),
    ('5634', '56BE', 'call far 232A:07C9'),
    ('5634', '56C3', 'mov di, 0x5632'),
    ('5634', '56C6', 'push cs'),
    ('5634', '56C7', 'push di'),
    ('5634', '56C8', 'call far 26C9:0BD2'),
    ('5634', '56CD', 'lea di, [bp - 0x10]'),
    ('5634', '56D0', 'push ss'),
    ('5634', '56D1', 'push di'),
    ('5634', '56D2', 'call far 26C9:0BD2'),
    ('5634', '56D7', 'les di, ptr [bp + 0xe]'),
    ('5634', '56DA', 'push es'),
    ('5634', '56DB', 'push di'),
    ('5634', '56DC', 'push 0xa'),
    ('5634', '56DE', 'call far 26C9:0B6D'),
    ('5634', '56E3', 'leave'),
    ('5634', '56E4', 'retf 8'),
    ('6308', '6308', 'enter 4, 0'),
    ('6308', '630C', 'les di, ptr [bp + 8]'),
    ('6308', '630F', 'mov word ptr [bp - 4], di'),
    ('6308', '6312', 'mov word ptr [bp - 2], es'),
    ('6308', '6315', 'mov ax, word ptr [bp + 6]'),
    ('6308', '6318', 'les di, ptr [0xd7aa]'),
    ('6308', '631C', 'add di, ax'),
    ('6308', '631E', 'mov al, byte ptr es:[di]'),
    ('6308', '6321', 'les di, ptr [bp - 4]'),
    ('6308', '6324', 'mov byte ptr es:[di + 4], al'),
    ('6308', '6328', 'mov ax, word ptr [bp + 6]'),
    ('6308', '632B', 'mov word ptr es:[di], ax'),
    ('6308', '632E', 'mov ax, word ptr [bp + 4]'),
    ('6308', '6331', 'mov word ptr es:[di + 2], ax'),
    ('6308', '6335', 'mov ax, word ptr [bp + 6]'),
    ('6308', '6338', 'shl ax, 3'),
    ('6308', '633B', 'les di, ptr [0xd7ba]'),
    ('6308', '633F', 'add di, ax'),
    ('6308', '6341', 'mov al, byte ptr es:[di + 7]'),
    ('6308', '6345', 'les di, ptr [bp - 4]'),
    ('6308', '6348', 'mov byte ptr es:[di + 5], al'),
    ('6308', '634C', 'leave'),
    ('6308', '634D', 'ret 8'),
    ('6350', '6350', 'enter 0xc, 0'),
    ('6350', '6354', 'mov ax, word ptr [bp + 0xc]'),
    ('6350', '6357', 'shl ax, 3'),
    ('6350', '635A', 'les di, ptr [0xd7ba]'),
    ('6350', '635E', 'add di, ax'),
    ('6350', '6360', 'mov word ptr [bp - 4], di'),
    ('6350', '6363', 'mov word ptr [bp - 2], es'),
    ('6350', '6366', 'imul ax, word ptr [bp + 0xc], 0xf'),
    ('6350', '636A', 'les di, ptr [0xd7be]'),
    ('6350', '636E', 'add di, ax'),
    ('6350', '6370', 'mov word ptr [bp - 8], di'),
    ('6350', '6373', 'mov word ptr [bp - 6], es'),
    ('6350', '6376', 'imul ax, word ptr [bp + 8], 0x233a'),
    ('6350', '637B', 'les di, ptr [0xdce2]'),
    ('6350', '637F', 'add di, ax'),
    ('6350', '6381', 'add di, 0xdcc6'),
    ('6350', '6385', 'push es'),
    ('6350', '6386', 'push di'),
    ('6350', '6387', 'imul ax, word ptr [bp + 8], 0x233a'),
    ('6350', '638C', 'les di, ptr [0xdce2]'),
    ('6350', '6390', 'add di, ax'),
    ('6350', '6392', 'add di, 0xdcd8'),
    ('6350', '6396', 'push es'),
    ('6350', '6397', 'push di'),
    ('6350', '6398', 'push 0x2316'),
    ('6350', '639B', 'call far 24BC:01C2'),
    ('6350', '63A0', 'imul ax, word ptr [bp + 8], 0x233a'),
    ('6350', '63A5', 'les di, ptr [0xdce2]'),
    ('6350', '63A9', 'add di, ax'),
    ('6350', '63AB', 'add di, 0xdcd8'),
    ('6350', '63AF', 'mov word ptr [bp - 0xc], di'),
    ('6350', '63B2', 'mov word ptr [bp - 0xa], es'),
    ('6350', '63B5', 'mov ax, word ptr [bp + 0xc]'),
    ('6350', '63B8', 'les di, ptr [0xd7aa]'),
    ('6350', '63BC', 'add di, ax'),
    ('6350', '63BE', 'mov al, byte ptr es:[di]'),
    ('6350', '63C1', 'les di, ptr [bp - 0xc]'),
    ('6350', '63C4', 'mov byte ptr es:[di], al'),
    ('6350', '63C7', 'mov ax, word ptr [bp + 0xc]'),
    ('6350', '63CA', 'mov word ptr es:[di + 1], ax'),
    ('6350', '63CE', 'mov di, word ptr [bp + 8]'),
    ('6350', '63D1', 'mov al, byte ptr [di - 0x2347]'),
    ('6350', '63D5', 'xor ah, ah'),
    ('6350', '63D7', 'cmp ax, word ptr [bp + 0xa]'),
    ('6350', '63DA', 'mov al, 0'),
    ('6350', '63DC', 'jne 0x63df'),
    ('6350', '63DE', 'inc ax'),
    ('6350', '63DF', 'les di, ptr [bp - 0xc]'),
    ('6350', '63E2', 'mov byte ptr es:[di + 3], al'),
    ('6350', '63E6', 'mov al, byte ptr [bp + 6]'),
    ('6350', '63E9', 'mov byte ptr es:[di + 4], al'),
    ('6350', '63ED', 'les di, ptr [bp - 4]'),
    ('6350', '63F0', 'mov al, byte ptr es:[di + 1]'),
    ('6350', '63F4', 'les di, ptr [bp - 0xc]'),
    ('6350', '63F7', 'mov byte ptr es:[di + 5], al'),
    ('6350', '63FB', 'les di, ptr [bp - 8]'),
    ('6350', '63FE', 'mov ax, word ptr es:[di]'),
    ('6350', '6401', 'les di, ptr [bp - 0xc]'),
    ('6350', '6404', 'mov word ptr es:[di + 0xb], ax'),
    ('6350', '6408', 'les di, ptr [bp - 8]'),
    ('6350', '640B', 'mov ax, word ptr es:[di + 2]'),
    ('6350', '640F', 'les di, ptr [bp - 0xc]'),
    ('6350', '6412', 'mov word ptr es:[di + 0xd], ax'),
    ('6350', '6416', 'les di, ptr [bp - 4]'),
    ('6350', '6419', 'mov al, byte ptr es:[di + 7]'),
    ('6350', '641D', 'les di, ptr [bp - 0xc]'),
    ('6350', '6420', 'mov byte ptr es:[di + 6], al'),
    ('6350', '6424', 'les di, ptr [0xd7d2]'),
    ('6350', '6428', 'mov al, byte ptr es:[di + 1]'),
    ('6350', '642C', 'xor ah, ah'),
    ('6350', '642E', 'les di, ptr [bp - 0xc]'),
    ('6350', '6431', 'mov word ptr es:[di + 0xf], ax'),
    ('6350', '6435', 'les di, ptr [0xd7d2]'),
    ('6350', '6439', 'mov al, byte ptr es:[di]'),
    ('6350', '643C', 'les di, ptr [bp - 0xc]'),
    ('6350', '643F', 'mov byte ptr es:[di + 0x11], al'),
    ('6350', '6443', 'leave'),
    ('6350', '6444', 'retf 8'),
    ('791E', '791E', 'enter 4, 0'),
    ('791E', '7922', 'push word ptr [bp + 6]'),
    ('791E', '7925', 'push cs'),
    ('791E', '7926', 'call 0x421a'),
    ('791E', '7929', 'mov word ptr [bp - 2], 1'),
    ('791E', '792E', 'jmp 0x7933'),
    ('791E', '7930', 'inc word ptr [bp - 2]'),
    ('791E', '7933', 'mov di, word ptr [bp - 2]'),
    ('791E', '7936', 'mov al, byte ptr [di + 0x1327]'),
    ('791E', '793A', 'xor ah, ah'),
    ('791E', '793C', 'push ax'),
    ('791E', '793D', 'mov di, word ptr [bp - 2]'),
    ('791E', '7940', 'mov al, byte ptr [di + 0x1327]'),
    ('791E', '7944', 'xor ah, ah'),
    ('791E', '7946', 'add ax, 7'),
    ('791E', '7949', 'push ax'),
    ('791E', '794A', 'push bp'),
    ('791E', '794B', 'call 0x7826'),
    ('791E', '794E', 'cmp word ptr [bp - 2], 5'),
    ('791E', '7952', 'jne 0x7930'),
    ('791E', '7954', 'leave'),
    ('791E', '7955', 'retf 2'),
    ('7991', '7991', 'enter 0x2a8, 0'),
    ('7991', '7995', 'les di, ptr [0xd7d2]'),
    ('7991', '7999', 'mov word ptr [bp - 0xa8], di'),
    ('7991', '799D', 'mov word ptr [bp - 0xa6], es'),
    ('7991', '79A1', 'dec byte ptr es:[di]'),
    ('7991', '79A4', 'mov di, 0xd73e'),
    ('7991', '79A7', 'push ds'),
    ('7991', '79A8', 'push di'),
    ('7991', '79A9', 'lea di, [bp - 0xa4]'),
    ('7991', '79AD', 'push ss'),
    ('7991', '79AE', 'push di'),
    ('7991', '79AF', 'push 0x50'),
    ('7991', '79B1', 'call far 26C9:0B6D'),
    ('7991', '79B6', 'mov di, 0xd6ec'),
    ('7991', '79B9', 'push ds'),
    ('7991', '79BA', 'push di'),
    ('7991', '79BB', 'lea di, [bp - 0x52]'),
    ('7991', '79BE', 'push ss'),
    ('7991', '79BF', 'push di'),
    ('7991', '79C0', 'push 0x52'),
    ('7991', '79C2', 'call far 26C9:0A12'),
    ('7991', '79C7', 'lea di, [bp - 0x1a8]'),
    ('7991', '79CB', 'push ss'),
    ('7991', '79CC', 'push di'),
    ('7991', '79CD', 'push cs'),
    ('7991', '79CE', 'call 0x795a'),
    ('7991', '79D1', 'mov di, 0x798f'),
    ('7991', '79D4', 'push cs'),
    ('7991', '79D5', 'push di'),
    ('7991', '79D6', 'call far 26C9:0BD2'),
    ('7991', '79DB', 'lea di, [bp - 0x2a8]'),
    ('7991', '79DF', 'push ss'),
    ('7991', '79E0', 'push di'),
    ('7991', '79E1', 'les di, ptr [bp - 0xa8]'),
    ('7991', '79E5', 'mov al, byte ptr es:[di + 1]'),
    ('7991', '79E9', 'xor ah, ah'),
    ('7991', '79EB', 'add ax, word ptr [0xdcda]'),
    ('7991', '79EF', 'dec ax'),
    ('7991', '79F0', 'push ax'),
    ('7991', '79F1', 'push cs'),
    ('7991', '79F2', 'call 0xc1'),
    ('7991', '79F5', 'call far 26C9:0BD2'),
    ('7991', '79FA', 'mov di, 0xd731'),
    ('7991', '79FD', 'push ds'),
    ('7991', '79FE', 'push di'),
    ('7991', '79FF', 'push 0xc'),
    ('7991', '7A01', 'call far 26C9:0B6D'),
    ('7991', '7A06', 'lea di, [bp - 0x1a8]'),
    ('7991', '7A0A', 'push ss'),
    ('7991', '7A0B', 'push di'),
    ('7991', '7A0C', 'mov di, 0xd6ec'),
    ('7991', '7A0F', 'push ds'),
    ('7991', '7A10', 'push di'),
    ('7991', '7A11', 'call far 26C9:0B53'),
    ('7991', '7A16', 'mov di, 0xd731'),
    ('7991', '7A19', 'push ds'),
    ('7991', '7A1A', 'push di'),
    ('7991', '7A1B', 'call far 26C9:0BD2'),
    ('7991', '7A20', 'mov di, 0xd73e'),
    ('7991', '7A23', 'push ds'),
    ('7991', '7A24', 'push di'),
    ('7991', '7A25', 'push 0x50'),
    ('7991', '7A27', 'call far 26C9:0B6D'),
    ('7991', '7A2C', 'push cs'),
    ('7991', '7A2D', 'call 0xde2'),
    ('7991', '7A30', 'lea di, [bp - 0x52]'),
    ('7991', '7A33', 'push ss'),
    ('7991', '7A34', 'push di'),
    ('7991', '7A35', 'mov di, 0xd6ec'),
    ('7991', '7A38', 'push ds'),
    ('7991', '7A39', 'push di'),
    ('7991', '7A3A', 'push 0x52'),
    ('7991', '7A3C', 'call far 26C9:0A12'),
    ('7991', '7A41', 'lea di, [bp - 0xa4]'),
    ('7991', '7A45', 'push ss'),
    ('7991', '7A46', 'push di'),
    ('7991', '7A47', 'mov di, 0xd73e'),
    ('7991', '7A4A', 'push ds'),
    ('7991', '7A4B', 'push di'),
    ('7991', '7A4C', 'push 0x50'),
    ('7991', '7A4E', 'call far 26C9:0B6D'),
    ('7991', '7A53', 'les di, ptr [bp - 0xa8]'),
    ('7991', '7A57', 'mov byte ptr es:[di], 0x3a'),
    ('7991', '7A5B', 'leave'),
    ('7991', '7A5C', 'retf'),
]
SITES = {
    '8A0F': [('seg_0AB9_14.asm', '8B02')],
    '8A62': [('seg_0AB9_14.asm', '8C48'), ('seg_0AB9_14.asm', '8C69')],
    'E5EF': [('seg_0AB9_22.asm', 'EBC9'), ('seg_0AB9_22.asm', 'EC4E')],
    '2735': [('seg_1B55_04.asm', '287F'), ('seg_1B55_04.asm', '2888')],
    '478C': [('seg_0AB9_15.asm', '95C0')],
    '5634': [('seg_1998_02.asm', '0BCC'), ('seg_1998_02.asm', '0C08')],
    '6308': [('seg_1B55_10.asm', '648A'), ('seg_1B55_10.asm', '64DD'), ('seg_1B55_10.asm', '6500')],
    '6350': [('seg_01EF_01.asm', '098D'), ('seg_1B55_10.asm', '64A0')],
    '791E': [('seg_01EF_06.asm', '3F09'), ('seg_1B55_07.asm', '42F5')],
    '7991': [('seg_01EF_07.asm', '4E8C')],
}


def listing_lines(name):
    lines, on = [], False
    for line in (CODE / FILES[name]).read_text().splitlines():
        if line.startswith('; ---- routine '):
            on = line.startswith(f'; ---- routine {SEGMENTS[name]}:{name} ')
        if on:
            lines.append(line)
    return lines


def instructions(name):
    found = []
    for line in listing_lines(name):
        m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+ *(\S.*)$', line)
        if m:
            found.append((m.group(1), m.group(2)))
    return found


def call_sites(name):
    found = []
    for path in sorted(CODE.glob('seg_*.asm')):
        own = path.name.startswith(f'seg_{SEGMENTS[name]}_')
        for line in path.read_text().splitlines():
            if re.search(rf'call far {SEGMENTS[name]}:{name}\b', line) or (own and re.search(rf'call 0x{int(name, 16):x}$', line)):
                found.append((path.name, line[:4]))
    return found


def listing_problems():
    out = []
    for name in NAMES:
        lines = listing_lines(name)
        digest, count = PINS[name]
        if len(lines) != count or hashlib.sha256('\n'.join(lines).encode()).hexdigest() != digest:
            out.append(f'{name}: the listing changed')
        if instructions(name) != [(a, t) for r, a, t in CITED if r == name]:
            out.append(f'{name}: the cited instructions differ')
        if call_sites(name) != SITES[name]:
            out.append(f'{name}: the call sites differ: {call_sites(name)}')
    return out


def make_memory(rng):
    memory = {region: bytearray(size) for region, (_, size) in ORACLE.REGIONS.items()}
    ds = memory['ds']
    initial = ORACLE.T256.data_bytes(0, 0x10000)
    ds[:len(initial)] = initial[:0x10000]
    for offset, region in ORACLE.POINTERS.items():
        MODEL.put_word(ds, offset, 0)
        MODEL.put_word(ds, offset + 2, ORACLE.REGIONS[region][0])
    for region in ('club', 'p8', 'p15', 'game', 'calendar', 'screen', 'history', 'codes'):
        memory[region][:] = bytes(rng.getrandbits(8) for _ in range(len(memory[region])))
    for pid in range(0, 0x1000 // 15):
        if 8 * pid + 8 <= 0x1000:
            memory['p8'][8 * pid] = rng.randrange(1, 177)
            memory['p8'][8 * pid + 5] = rng.randrange(17)
            memory['p8'][8 * pid + 6] = rng.randrange(14)
            memory['p8'][8 * pid + 7] = rng.randrange(14)
    for offset in range(0x957D, 0x957D + 22 * 14):
        ds[offset] = rng.randrange(22)
    for offset in range(0x96B1, 0x96B1 + 22 * 18):
        ds[offset] = rng.randrange(33)
    for i in range(1, 177):
        ds[0xD935 + i] = rng.choice([0, 17, 18, 197, 198, 216, 255, rng.randrange(256)])
        ds[0xD4FB + i] = rng.randrange(1, 177)
    ds[0x0D91] = rng.choice([0, 1])
    for offset in range(0x1022, 0x1022 + 24):
        ds[offset] = rng.randrange(256)
    ds[0xD6DD] = rng.choice([0, 1])
    MODEL.put_word(ds, 0xDCDA, rng.randrange(1900, 2100))
    for offset in (0xDCB9 + 1, 0xDCB9 + 2, 0xDCB9 + 3):
        ds[offset] = rng.randrange(1, 177)
    for offset in (0xD086, 0xD087, 0xD088, 0xD6DD, 0xD6E4, 0xD6E5, 0xD6E6, 0xD6E7, 0x0D29, 0xDD64, 0xDD65):
        ds[offset] = rng.randrange(256)
    ds[0xD6DD] &= 1
    path = bytes(rng.randrange(65, 90) for _ in range(rng.choice([0, 3, 40, 67, 68])))
    ds[0xD6EC] = len(path)
    ds[0xD6ED:0xD6ED + len(path)] = path
    old = bytes(rng.randrange(65, 90) for _ in range(rng.choice([0, 5, 79, 80, 81])))
    ds[0xD73E] = len(old)
    ds[0xD73F:0xD73F + len(old)] = old
    for k in range(32):
        at = 0x0B5A + 11 * (k - 8)
        ds[at] = rng.randrange(11)
    return memory


def pascal(text):
    return bytes([len(text)]) + bytes(text)


def one(machine, model, name, state):
    """The differences of one call between the machine code and the rule."""
    memory = state['memory']
    want = {region: bytearray(content) for region, content in memory.items()}
    calls, ax, dx, sp, stack, script = [], None, None, 0, [], {}
    frame_byte = None
    if name == '8A0F':
        words = [state['flag'], FRAME]
        calls = model.zone_label(want, state['flag'])
    elif name == '8A62':
        words = [FRAME]
        stack = [(FRAME + 4, struct.pack('<H', state['player']))]
        calls = model.player_zone(want, state['player'])
    elif name == 'E5EF':
        words = [state['value'], FRAME]
        stack = [(FRAME + 6, struct.pack('<H', state['week'])), (FRAME - 2, struct.pack('<H', state['place']))]
        frame_byte = model.fixture(want, state['week'], state['place'], state['value'])
    elif name == '2735':
        words = [state['club']]
        script = {'draw': state['draw']}
        answer, calls = model.crowd(want, state['club'], state['draw'])
        ax, dx = answer & 0xFFFF, answer >> 16
    elif name == '478C':
        words = [state['player']]
        calls = model.attribute_bars(want, state['player'])
    elif name == '5634':
        segment = ORACLE.REGIONS['out'][0]
        words = [segment, 0, state['value'] >> 16, state['value'], state['total'] >> 16, state['total']]
        text, calls = model.percentage(state['value'], state['total'])
        want['out'][:len(text) + 1] = pascal(text)
        sp = -4
    elif name == '6308':
        words = [ORACLE.REGIONS['out'][0], state['record'], state['player'], state['extra']]
        model.player_record(want, state['record'], state['player'], state['extra'])
    elif name == '6350':
        words = [state['player'], state['club'], state['manager'], state['value']]
        model.history_entry(want, state['player'], state['club'], state['manager'], state['value'])
    elif name == '791E':
        words = [state['argument']]
        calls = model.refresh(want, state['argument'])
    else:
        words = []
        script = {'name': state['name']}
        calls = model.save_week(want, state['name'])
    got = machine.run(name, words, memory, script, stack)
    out = []
    if got['calls'] != calls:
        out.append(f'calls {got["calls"]} != {calls}')
    if got['sp'] != sp:
        out.append(f'stack {got["sp"]}')
    if got['ds_register'] != ORACLE.DS:
        out.append('DS not restored')
    if ax is not None and (got['ax'], got['dx']) != (ax, dx):
        out.append(f'answer {got["dx"]:04X}{got["ax"]:04X} != {dx:04X}{ax:04X}')
    if frame_byte is not None and got['frame'][16 - 7] != frame_byte:
        out.append('the byte of the parent frame')
    for region, content in want.items():
        if got['memory'][region] != bytes(content):
            at = [i for i, (a, b) in enumerate(zip(got['memory'][region], content)) if a != b]
            out.append(f'{region} differs at {at[:4]}')
    return out


def states(name, seed, count):
    rng = random.Random(f'{name}-{seed}')
    out = []
    base = None
    for i in range(count):
        if i % 10 == 0:
            base = make_memory(rng)
        memory = {region: bytearray(content) for region, content in base.items()}
        state = {'memory': memory}
        ds = memory['ds']
        if name == '8A0F':
            state['flag'] = rng.choice([0, 1, 0x100, 0xFF, 0x80, 2])
            ds[0x0D91] = rng.choice([0, 1])
        elif name == '8A62':
            state['player'] = rng.randrange(1, 250)
            memory['p8'][8 * state['player'] + 6] = rng.choice([0, 1, 2, 3, 13])
            memory['p15'][15 * state['player'] + 0xB] = rng.choice([0, 0x40, 0xBF, rng.randrange(256)])
        elif name == 'E5EF':
            state.update(value=rng.randrange(65536), week=rng.randrange(1, 60), place=rng.randrange(1, 100))
            club = ds[0xD4FB + state['place']]
            at = 0xAE * club + 3 * state['week'] - 0xB1
            memory['calendar'][at] = rng.choice([0, 1, 2, 3, 9, 10])
            memory['calendar'][at + 2] = rng.choice([0, 1, 0x11, 0x10, 2])
        elif name == '2735':
            state.update(club=rng.randrange(1, 177), draw=rng.choice([0, 500, 998]))
            memory['game'][0] = rng.randrange(1, 60)
            ds[0xD935 + state['club']] = rng.choice([0, 17, 18, 197, 198, 216, 255, rng.randrange(256)])
            at = 0xAE * state['club'] + 3 * memory['game'][0] - 0xB1
            memory['calendar'][at] = rng.choice([0, 1, 3])
            memory['calendar'][at + 2] = rng.choice([0, 1, 0x10, 15])
            memory['club'][62 * state['club'] - 62 + 0x36] = rng.choice([0, 1, 30, 31, 32, 255])
        elif name == '478C':
            state['player'] = rng.choice([0, rng.randrange(1, 250)])
        elif name == '5634':
            total = rng.choice([0, 1, 7, 100, rng.randrange(1, 10 ** 6), 2 ** 32 - 5])
            value = rng.choice([0, 1, 5, total, rng.randrange(0, 10 ** 6), 2 ** 32 - 3, 2 * 10 ** 7,
                                -rng.randrange(1, 10 ** 6), -rng.randrange(1, 10 ** 6)])
            state.update(value=value & 0xFFFFFFFF, total=total)
        elif name == '6308':
            state.update(record=rng.randrange(0, 0x100), player=rng.randrange(1, 250), extra=rng.randrange(65536))
        elif name == '6350':
            state.update(player=rng.randrange(1, 250), manager=rng.choice([1, 2, 3]), value=rng.randrange(65536))
            state['club'] = rng.choice([ds[0xDCB9 + state['manager']], rng.randrange(1, 177)])
        elif name == '791E':
            state['argument'] = rng.randrange(65536)
            for k in range(1, 6):
                ds[0x1327 + k] = rng.randrange(256)
        else:
            old = bytes(rng.randrange(65, 90) for _ in range(rng.choice([0, 5, 79, 80, 81])))
            ds[0xD73E] = len(old)
            ds[0xD73F:0xD73F + len(old)] = old
            state['name'] = bytes(rng.randrange(65, 90) for _ in range(rng.choice([0, 1, 4, 8])))
            memory['game'][0] = rng.choice([0, 1, 30])
            memory['game'][1] = rng.choice([0, 1, 9, 200])
        out.append(state)
    return out


COUNTS = {name: 40 for name in ORACLE.ENTRIES}


def comparison_problems(model=MODEL, seed=529):
    out = []
    machine = ORACLE.Machine()
    for name in NAMES:
        for i, state in enumerate(states(name, seed, COUNTS[name])):
            found = one(machine, model, name, state)
            if found:
                out.append(f'{name}, state {i}: {found[:3]}')
                break
    return out


def build(seed=529):
    return {'schema': 't529-ten/1', 'edition': '96', 'seed': seed, 'calls': COUNTS,
            'call_sites': {name: SITES[name] for name in NAMES}}


def record_problems(record=None):
    record = record if record is not None else json.loads(RECORD.read_text())
    return [] if record == json.loads(json.dumps(build())) else ['the record differs']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        with open(RECORD, 'x') as out:
            json.dump(build(), out, separators=(',', ':'))
            out.write('\n')
        return 0
    problems = listing_problems() + comparison_problems() + record_problems()
    for problem in problems:
        print(problem)
    print('F524 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
