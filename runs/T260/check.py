#!/usr/bin/env python3
"""T260: the job application `0006:01D0` and what follows (`1B55:6C6B`, `01EF:38C0`, `368A`, `27E1`): the listing they are run from, the rule the finding states (`model.py`) and the routines' own machine code run by Unicorn (`oracle.py`) with the messages, the question and the large callees stubbed.

    python3 runs/T260/check.py --check       the listing (digests of the routines, every instruction of the five, the caller's site), the rule against the machine code on the named cases and on seeded random states
    python3 runs/T260/check.py --record      write job-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't260_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'job-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0006', '01D0'): ('seg_0006_01.asm', '81eb04f84ae39e87bdfe7bb682fb83d16291a961f4971361142c1834f22782b0', 101),
    ('1B55', '6C6B'): ('seg_1B55_10.asm', '70387bfd491d8f367e9e7a7baa8574d819d2a2242406b3bc915abd49d3b5d9ae', 62),
    ('1B55', '0E7A'): ('seg_1B55_02.asm', 'aab86009d4fae1ef3a4139f5facd3722c0e7f2a193e0fd72e5b638cf4551b8e8', 19),
    ('24BC', '04C0'): ('seg_24BC_01.asm', '56923562277087368a58bdb4a6e3991809986860eb0298c7046fd2a884e6cbbb', 25),
    ('232A', '0098'): ('seg_232A_01.asm', '7ede5d1774ea0c58b162ddf15def4034dc1f85f0c2398edc0c597331e35ab642', 30),
    ('01EF', '38C0'): ('seg_01EF_05.asm', 'f0e3fbc1abfe972aaa1f2bf89853a9169495626c15e1725a6fb901b670dec0de', 41),
    ('01EF', '368A'): ('seg_01EF_05.asm', 'fe2131c51b6e4859c00b1e5f77444b1749ecff66e27fc99e19c0eee20718b664', 27),
    ('01EF', '27E1'): ('seg_01EF_04.asm', 'bf1df2cb21e46f864383003176658d9001310953f3b117953236b87d65ced9c2', 93),
    ('24BC', '0222'): ('seg_24BC_01.asm', '96abfad49cd3c2385167b08625ba8989f0a7b7e52afc05caf7a48f8991b88041', 16),
    ('26C9', '0B53'): ('seg_26C9_02.asm', 'ded06905e65fb7e3b080b0103a84eef2e4b8586fc7accea19204524756f4d191', 13),
    ('26C9', '0BD2'): ('seg_26C9_02.asm', 'f99613e1967fff508407b186cd128d169edd22a64e92d35a3c8440b2e501793f', 21),
}
CITED = [   # (file, address, the listing's text): every instruction of the five routines the finding reads and the caller's sites
    ('seg_0006_01.asm', '01D0', 'enter 0x208, 0'),
    ('seg_0006_01.asm', '01D4', 'les di, ptr [0xd7d2]'),
    ('seg_0006_01.asm', '01D8', 'mov word ptr [bp - 8], di'),
    ('seg_0006_01.asm', '01DB', 'mov word ptr [bp - 6], es'),
    ('seg_0006_01.asm', '01DE', 'mov byte ptr [bp - 1], 0'),
    ('seg_0006_01.asm', '01E2', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_01.asm', '01E6', 'xor ah, ah'),
    ('seg_0006_01.asm', '01E8', 'add di, ax'),
    ('seg_0006_01.asm', '01EA', 'mov al, byte ptr es:[di + 0x18]'),
    ('seg_0006_01.asm', '01EE', 'xor ah, ah'),
    ('seg_0006_01.asm', '01F0', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0006_01.asm', '01F3', 'je 0x212'),
    ('seg_0006_01.asm', '01F5', 'les di, ptr [bp - 8]'),
    ('seg_0006_01.asm', '01F8', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_01.asm', '01FC', 'xor ah, ah'),
    ('seg_0006_01.asm', '01FE', 'shl ax, 1'),
    ('seg_0006_01.asm', '0200', 'add di, ax'),
    ('seg_0006_01.asm', '0202', 'push word ptr es:[di + 3]'),
    ('seg_0006_01.asm', '0206', 'push word ptr [bp + 4]'),
    ('seg_0006_01.asm', '0209', 'call far 1B55:6C6B'),
    ('seg_0006_01.asm', '020E', 'or al, al'),
    ('seg_0006_01.asm', '0210', 'je 0x216'),
    ('seg_0006_01.asm', '0212', 'mov al, 0'),
    ('seg_0006_01.asm', '0214', 'jmp 0x218'),
    ('seg_0006_01.asm', '0216', 'mov al, 1'),
    ('seg_0006_01.asm', '0218', 'push ax'),
    ('seg_0006_01.asm', '0219', 'lea di, [bp - 0x108]'),
    ('seg_0006_01.asm', '021D', 'push ss'),
    ('seg_0006_01.asm', '021E', 'push di'),
    ('seg_0006_01.asm', '021F', 'mov ax, word ptr [bp + 4]'),
    ('seg_0006_01.asm', '0222', 'shl ax, 4'),
    ('seg_0006_01.asm', '0225', 'les di, ptr [0xd7b2]'),
    ('seg_0006_01.asm', '0229', 'add di, ax'),
    ('seg_0006_01.asm', '022B', 'add di, 0xfff0'),
    ('seg_0006_01.asm', '022F', 'push es'),
    ('seg_0006_01.asm', '0230', 'push di'),
    ('seg_0006_01.asm', '0231', 'call far 26C9:0B53'),
    ('seg_0006_01.asm', '0236', 'mov di, 0x1a2'),
    ('seg_0006_01.asm', '0239', 'push cs'),
    ('seg_0006_01.asm', '023A', 'push di'),
    ('seg_0006_01.asm', '023B', 'call far 26C9:0BD2'),
    ('seg_0006_01.asm', '0240', 'call far 232A:0098'),
    ('seg_0006_01.asm', '0245', 'or al, al'),
    ('seg_0006_01.asm', '0247', 'jne 0x279'),
    ('seg_0006_01.asm', '0249', 'lea di, [bp - 0x208]'),
    ('seg_0006_01.asm', '024D', 'push ss'),
    ('seg_0006_01.asm', '024E', 'push di'),
    ('seg_0006_01.asm', '024F', 'mov ax, word ptr [bp + 4]'),
    ('seg_0006_01.asm', '0252', 'shl ax, 4'),
    ('seg_0006_01.asm', '0255', 'les di, ptr [0xd7b2]'),
    ('seg_0006_01.asm', '0259', 'add di, ax'),
    ('seg_0006_01.asm', '025B', 'add di, 0xfff0'),
    ('seg_0006_01.asm', '025F', 'push es'),
    ('seg_0006_01.asm', '0260', 'push di'),
    ('seg_0006_01.asm', '0261', 'call far 26C9:0B53'),
    ('seg_0006_01.asm', '0266', 'mov di, 0x1b6'),
    ('seg_0006_01.asm', '0269', 'push cs'),
    ('seg_0006_01.asm', '026A', 'push di'),
    ('seg_0006_01.asm', '026B', 'call far 26C9:0BD2'),
    ('seg_0006_01.asm', '0270', 'call far 232A:06E5'),
    ('seg_0006_01.asm', '0275', 'or al, al'),
    ('seg_0006_01.asm', '0277', 'jne 0x27b'),
    ('seg_0006_01.asm', '0279', 'jmp 0x2c1'),
    ('seg_0006_01.asm', '027B', 'mov word ptr [bp - 4], 1'),
    ('seg_0006_01.asm', '0280', 'jmp 0x285'),
    ('seg_0006_01.asm', '0282', 'inc word ptr [bp - 4]'),
    ('seg_0006_01.asm', '0285', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_01.asm', '0288', 'les di, ptr [bp - 8]'),
    ('seg_0006_01.asm', '028B', 'add di, ax'),
    ('seg_0006_01.asm', '028D', 'mov al, byte ptr es:[di + 0x18]'),
    ('seg_0006_01.asm', '0291', 'xor ah, ah'),
    ('seg_0006_01.asm', '0293', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0006_01.asm', '0296', 'jne 0x2a5'),
    ('seg_0006_01.asm', '0298', 'mov ax, word ptr [bp - 4]'),
    ('seg_0006_01.asm', '029B', 'les di, ptr [bp - 8]'),
    ('seg_0006_01.asm', '029E', 'add di, ax'),
    ('seg_0006_01.asm', '02A0', 'mov byte ptr es:[di + 0x18], 0'),
    ('seg_0006_01.asm', '02A5', 'cmp word ptr [bp - 4], 2'),
    ('seg_0006_01.asm', '02A9', 'jne 0x282'),
    ('seg_0006_01.asm', '02AB', 'les di, ptr [bp - 8]'),
    ('seg_0006_01.asm', '02AE', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0006_01.asm', '02B2', 'xor ah, ah'),
    ('seg_0006_01.asm', '02B4', 'push ax'),
    ('seg_0006_01.asm', '02B5', 'push word ptr [bp + 4]'),
    ('seg_0006_01.asm', '02B8', 'call far 01EF:38C0'),
    ('seg_0006_01.asm', '02BD', 'mov byte ptr [bp - 1], 1'),
    ('seg_0006_01.asm', '02C1', 'mov al, byte ptr [bp - 1]'),
    ('seg_0006_01.asm', '02C4', 'leave'),
    ('seg_0006_01.asm', '02C5', 'ret 2'),
    ('seg_1B55_10.asm', '6C6B', 'enter 0xa, 0'),
    ('seg_1B55_10.asm', '6C6F', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_10.asm', '6C72', 'shl ax, 2'),
    ('seg_1B55_10.asm', '6C75', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_10.asm', '6C79', 'add di, ax'),
    ('seg_1B55_10.asm', '6C7B', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_10.asm', '6C7E', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_10.asm', '6C81', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_10.asm', '6C85', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_10.asm', '6C89', 'add di, ax'),
    ('seg_1B55_10.asm', '6C8B', 'add di, 0xffc2'),
    ('seg_1B55_10.asm', '6C8F', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_10.asm', '6C92', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_10.asm', '6C95', 'les di, ptr [bp - 6]'),
    ('seg_1B55_10.asm', '6C98', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1B55_10.asm', '6C9C', 'xor ah, ah'),
    ('seg_1B55_10.asm', '6C9E', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6CA1', 'je 0x6cf4'),
    ('seg_1B55_10.asm', '6CA3', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_10.asm', '6CA6', 'cmp byte ptr es:[di + 0x36], 3'),
    ('seg_1B55_10.asm', '6CAB', 'jbe 0x6cf4'),
    ('seg_1B55_10.asm', '6CAD', 'les di, ptr [bp - 6]'),
    ('seg_1B55_10.asm', '6CB0', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_10.asm', '6CB4', 'xor ah, ah'),
    ('seg_1B55_10.asm', '6CB6', 'xor dx, dx'),
    ('seg_1B55_10.asm', '6CB8', 'push dx'),
    ('seg_1B55_10.asm', '6CB9', 'push ax'),
    ('seg_1B55_10.asm', '6CBA', 'push 0'),
    ('seg_1B55_10.asm', '6CBC', 'push 0x20'),
    ('seg_1B55_10.asm', '6CBE', 'call far 24BC:04C0'),
    ('seg_1B55_10.asm', '6CC3', 'mov cx, ax'),
    ('seg_1B55_10.asm', '6CC5', 'mov bx, dx'),
    ('seg_1B55_10.asm', '6CC7', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_10.asm', '6CCA', 'mov ax, word ptr es:[di + 0x28]'),
    ('seg_1B55_10.asm', '6CCE', 'shl ax, 2'),
    ('seg_1B55_10.asm', '6CD1', 'les di, ptr [0xdcc8]'),
    ('seg_1B55_10.asm', '6CD5', 'add di, ax'),
    ('seg_1B55_10.asm', '6CD7', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_10.asm', '6CDB', 'xor ah, ah'),
    ('seg_1B55_10.asm', '6CDD', 'xor dx, dx'),
    ('seg_1B55_10.asm', '6CDF', 'cmp dx, bx'),
    ('seg_1B55_10.asm', '6CE1', 'jl 0x6ce9'),
    ('seg_1B55_10.asm', '6CE3', 'jg 0x6cf4'),
    ('seg_1B55_10.asm', '6CE5', 'cmp ax, cx'),
    ('seg_1B55_10.asm', '6CE7', 'jae 0x6cf4'),
    ('seg_1B55_10.asm', '6CE9', 'push word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6CEC', 'push cs'),
    ('seg_1B55_10.asm', '6CED', 'call 0xe7a'),
    ('seg_1B55_10.asm', '6CF0', 'or al, al'),
    ('seg_1B55_10.asm', '6CF2', 'je 0x6cf8'),
    ('seg_1B55_10.asm', '6CF4', 'mov al, 0'),
    ('seg_1B55_10.asm', '6CF6', 'jmp 0x6cfa'),
    ('seg_1B55_10.asm', '6CF8', 'mov al, 1'),
    ('seg_1B55_10.asm', '6CFA', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_10.asm', '6CFD', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_10.asm', '6D00', 'leave'),
    ('seg_1B55_10.asm', '6D01', 'retf 4'),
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
    ('seg_01EF_05.asm', '38C0', 'enter 6, 0'),
    ('seg_01EF_05.asm', '38C4', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_05.asm', '38C8', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_05.asm', '38CB', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_05.asm', '38CE', 'mov di, word ptr [bp + 8]'),
    ('seg_01EF_05.asm', '38D1', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '38D5', 'xor ah, ah'),
    ('seg_01EF_05.asm', '38D7', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_05.asm', '38DA', 'cmp word ptr [bp - 2], 0'),
    ('seg_01EF_05.asm', '38DE', 'je 0x38e7'),
    ('seg_01EF_05.asm', '38E0', 'push word ptr [bp + 8]'),
    ('seg_01EF_05.asm', '38E3', 'push cs'),
    ('seg_01EF_05.asm', '38E4', 'call 0x368a'),
    ('seg_01EF_05.asm', '38E7', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_01EF_05.asm', '38EB', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_05.asm', '38EF', 'add di, ax'),
    ('seg_01EF_05.asm', '38F1', 'push word ptr es:[di - 0x16]'),
    ('seg_01EF_05.asm', '38F5', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '38F8', 'call 0x2dda'),
    ('seg_01EF_05.asm', '38FB', 'mov ax, word ptr [bp + 8]'),
    ('seg_01EF_05.asm', '38FE', 'shl ax, 1'),
    ('seg_01EF_05.asm', '3900', 'les di, ptr [bp - 6]'),
    ('seg_01EF_05.asm', '3903', 'add di, ax'),
    ('seg_01EF_05.asm', '3905', 'push word ptr es:[di + 3]'),
    ('seg_01EF_05.asm', '3909', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '390C', 'call 0x2e1c'),
    ('seg_01EF_05.asm', '390F', 'mov al, byte ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3912', 'mov di, word ptr [bp + 8]'),
    ('seg_01EF_05.asm', '3915', 'mov byte ptr [di - 0x2347], al'),
    ('seg_01EF_05.asm', '3919', 'cmp word ptr [bp - 2], 0'),
    ('seg_01EF_05.asm', '391D', 'je 0x3925'),
    ('seg_01EF_05.asm', '391F', 'push word ptr [bp - 2]'),
    ('seg_01EF_05.asm', '3922', 'call 0x23b9'),
    ('seg_01EF_05.asm', '3925', 'push word ptr [bp + 8]'),
    ('seg_01EF_05.asm', '3928', 'push cs'),
    ('seg_01EF_05.asm', '3929', 'call 0x27e1'),
    ('seg_01EF_05.asm', '392C', 'leave'),
    ('seg_01EF_05.asm', '392D', 'retf 4'),
    ('seg_01EF_05.asm', '368A', 'push bp'),
    ('seg_01EF_05.asm', '368B', 'mov bp, sp'),
    ('seg_01EF_05.asm', '368D', 'push word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3690', 'call far 1B55:68EB'),
    ('seg_01EF_05.asm', '3695', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '3698', 'shl ax, 1'),
    ('seg_01EF_05.asm', '369A', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_05.asm', '369E', 'add di, ax'),
    ('seg_01EF_05.asm', '36A0', 'push word ptr es:[di + 3]'),
    ('seg_01EF_05.asm', '36A4', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '36A7', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '36AB', 'xor ah, ah'),
    ('seg_01EF_05.asm', '36AD', 'push ax'),
    ('seg_01EF_05.asm', '36AE', 'call 0x2dda'),
    ('seg_01EF_05.asm', '36B1', 'push 0'),
    ('seg_01EF_05.asm', '36B3', 'call 0x2e68'),
    ('seg_01EF_05.asm', '36B6', 'push ax'),
    ('seg_01EF_05.asm', '36B7', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_05.asm', '36BA', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_05.asm', '36BE', 'xor ah, ah'),
    ('seg_01EF_05.asm', '36C0', 'push ax'),
    ('seg_01EF_05.asm', '36C1', 'call 0x2e1c'),
    ('seg_01EF_05.asm', '36C4', 'leave'),
    ('seg_01EF_05.asm', '36C5', 'retf 2'),
    ('seg_01EF_04.asm', '27E1', 'enter 0xa, 0'),
    ('seg_01EF_04.asm', '27E5', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '27E8', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_04.asm', '27EC', 'xor ah, ah'),
    ('seg_01EF_04.asm', '27EE', 'imul ax, ax, 0x3e'),
    ('seg_01EF_04.asm', '27F1', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_04.asm', '27F5', 'add di, ax'),
    ('seg_01EF_04.asm', '27F7', 'add di, 0xffc2'),
    ('seg_01EF_04.asm', '27FB', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_04.asm', '27FE', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_04.asm', '2801', 'mov word ptr [bp - 2], 1'),
    ('seg_01EF_04.asm', '2806', 'jmp 0x280b'),
    ('seg_01EF_04.asm', '2808', 'inc word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '280B', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '280E', 'shl ax, 1'),
    ('seg_01EF_04.asm', '2810', 'les di, ptr [bp - 6]'),
    ('seg_01EF_04.asm', '2813', 'add di, ax'),
    ('seg_01EF_04.asm', '2815', 'cmp word ptr es:[di - 2], 0'),
    ('seg_01EF_04.asm', '281A', 'je 0x2855'),
    ('seg_01EF_04.asm', '281C', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_04.asm', '281F', 'shl ax, 1'),
    ('seg_01EF_04.asm', '2821', 'les di, ptr [bp - 6]'),
    ('seg_01EF_04.asm', '2824', 'add di, ax'),
    ('seg_01EF_04.asm', '2826', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_01EF_04.asm', '282B', 'les di, ptr [0xd7be]'),
    ('seg_01EF_04.asm', '282F', 'add di, ax'),
    ('seg_01EF_04.asm', '2831', 'mov word ptr [bp - 0xa], di'),
    ('seg_01EF_04.asm', '2834', 'mov word ptr [bp - 8], es'),
    ('seg_01EF_04.asm', '2837', 'mov al, byte ptr es:[di + 6]'),
    ('seg_01EF_04.asm', '283B', 'cwde'),
    ('seg_01EF_04.asm', '283C', 'cdq'),
    ('seg_01EF_04.asm', '283D', 'mov cx, 2'),
    ('seg_01EF_04.asm', '2840', 'idiv cx'),
    ('seg_01EF_04.asm', '2842', 'cdq'),
    ('seg_01EF_04.asm', '2843', 'push dx'),
    ('seg_01EF_04.asm', '2844', 'push ax'),
    ('seg_01EF_04.asm', '2845', 'push 0'),
    ('seg_01EF_04.asm', '2847', 'push 1'),
    ('seg_01EF_04.asm', '2849', 'call far 24BC:04C0'),
    ('seg_01EF_04.asm', '284E', 'les di, ptr [bp - 0xa]'),
    ('seg_01EF_04.asm', '2851', 'mov byte ptr es:[di + 6], al'),
    ('seg_01EF_04.asm', '2855', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_01EF_04.asm', '2859', 'jne 0x2808'),
    ('seg_01EF_04.asm', '285B', 'imul ax, word ptr [bp + 6], 0x5e'),
    ('seg_01EF_04.asm', '285F', 'les di, ptr [0xdcc4]'),
    ('seg_01EF_04.asm', '2863', 'add di, ax'),
    ('seg_01EF_04.asm', '2865', 'add di, 0xffa2'),
    ('seg_01EF_04.asm', '2869', 'push es'),
    ('seg_01EF_04.asm', '286A', 'push di'),
    ('seg_01EF_04.asm', '286B', 'push 0x5e'),
    ('seg_01EF_04.asm', '286D', 'push 0'),
    ('seg_01EF_04.asm', '286F', 'call far 24BC:0222'),
    ('seg_01EF_04.asm', '2874', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '2877', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_04.asm', '287B', 'xor ah, ah'),
    ('seg_01EF_04.asm', '287D', 'push ax'),
    ('seg_01EF_04.asm', '287E', 'call far 1B55:357B'),
    ('seg_01EF_04.asm', '2883', 'mov cx, ax'),
    ('seg_01EF_04.asm', '2885', 'mov bx, dx'),
    ('seg_01EF_04.asm', '2887', 'imul ax, word ptr [bp + 6], 0x5e'),
    ('seg_01EF_04.asm', '288B', 'les di, ptr [0xdcc4]'),
    ('seg_01EF_04.asm', '288F', 'add di, ax'),
    ('seg_01EF_04.asm', '2891', 'mov word ptr es:[di - 0xc], cx'),
    ('seg_01EF_04.asm', '2895', 'mov word ptr es:[di - 0xa], bx'),
    ('seg_01EF_04.asm', '2899', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '289C', 'mov si, ax'),
    ('seg_01EF_04.asm', '289E', 'shl ax, 1'),
    ('seg_01EF_04.asm', '28A0', 'add ax, si'),
    ('seg_01EF_04.asm', '28A2', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_04.asm', '28A6', 'add di, ax'),
    ('seg_01EF_04.asm', '28A8', 'add di, 0x18'),
    ('seg_01EF_04.asm', '28AC', 'mov word ptr [bp - 6], di'),
    ('seg_01EF_04.asm', '28AF', 'mov word ptr [bp - 4], es'),
    ('seg_01EF_04.asm', '28B2', 'les di, ptr [0xd7d2]'),
    ('seg_01EF_04.asm', '28B6', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_04.asm', '28B9', 'xor ah, ah'),
    ('seg_01EF_04.asm', '28BB', 'inc ax'),
    ('seg_01EF_04.asm', '28BC', 'les di, ptr [bp - 6]'),
    ('seg_01EF_04.asm', '28BF', 'mov byte ptr es:[di + 2], al'),
    ('seg_01EF_04.asm', '28C3', 'mov byte ptr es:[di + 1], 0'),
    ('seg_01EF_04.asm', '28C8', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_04.asm', '28CB', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_01EF_04.asm', '28CF', 'xor ah, ah'),
    ('seg_01EF_04.asm', '28D1', 'push ax'),
    ('seg_01EF_04.asm', '28D2', 'call far 1B55:26BD'),
    ('seg_01EF_04.asm', '28D7', 'les di, ptr [bp - 6]'),
    ('seg_01EF_04.asm', '28DA', 'mov byte ptr es:[di], al'),
    ('seg_01EF_04.asm', '28DD', 'leave'),
    ('seg_01EF_04.asm', '28DE', 'retf 2'),
    ('seg_0006_01.asm', '09E4', 'cmp byte ptr [bp + 6], 3'),
    ('seg_0006_01.asm', '09F0', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '0A00', 'cmp byte ptr [bp - 5], 0'),
    ('seg_0006_01.asm', '0A04', 'je 0xa14'),
    ('seg_0006_01.asm', '0A09', 'call 0x1d0'),
    ('seg_0006_01.asm', '0A0C', 'or al, al'),
    ('seg_0006_01.asm', '0A10', 'mov byte ptr [bp - 1], 1'),
]
FUZZ = [(1, 120), (2, 120), (3, 120)]       # (seed, cases) of the random states, per routine
CLUBS = 12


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


def random_state(rng, squad=False):
    m = rng.choice([1, 2])
    game = bytearray(rng.randrange(256) for _ in range(0x40))
    game[4] = m
    for i in (1, 2):
        game[0x18 + i] = rng.choice([0, rng.randrange(1, CLUBS + 1)])
    game[3 + 2 * m] = rng.randrange(0, 10)
    game[4 + 2 * m] = rng.choice([0, 0, 0, 0, 1])                       # a manager's index above 255
    clubs = {}
    for c in range(1, CLUBS + 1):
        rec = bytearray(rng.randrange(256) if rng.random() < 0.3 else 0 for _ in range(62))
        rec[0x28], rec[0x29] = rng.randrange(0, 10), rng.choice([0, 0, 0, 1])
        rec[0x36] = rng.choice([0, 3, 4, 5, 7])
        for s in range(20):
            if squad:
                pid = rng.choice([0, rng.randrange(1, 60)])
                rec[2 * s], rec[2 * s + 1] = pid & 255, pid >> 8
            else:
                rec[2 * s] = rec[2 * s + 1] = 0
        clubs[c] = bytes(rec)
    managers = {i: (rng.randrange(256), rng.choice([0, rng.randrange(1, CLUBS + 1)]), rng.choice([0, 20, 31, 32, 33, rng.randrange(256)]), rng.randrange(256))
                for i in range(300)}
    dcb9 = {1: rng.choice([0, rng.randrange(1, CLUBS + 1)]), 2: rng.choice([0, rng.randrange(1, CLUBS + 1)])}
    if rng.random() < 0.7:
        dcb9[m] = rng.choice([0, dcb9[m], rng.randrange(1, CLUBS + 1)])
    state = {'game': bytes(game), 'dcb9': dcb9, 'clubs': clubs, 'managers': managers,
             'names': {c: ''.join(rng.choice('ABCDEFGH ') for _ in range(rng.randrange(1, 15))) for c in range(1, CLUBS + 1)},
             'players': {pid: bytes((rng.choice([0, 1, 2, 3, 127, 128, 129, 255, rng.randrange(256)]) if k == 6 else rng.randrange(256)) for k in range(15)) for pid in range(1, 60)},
             'human': {m_: bytes(rng.randrange(256) for _ in range(94)) for m_ in (1, 2)}}
    return state, m


def snapshot(out, name, size, index=None):
    return out[name]


def apply_problems(model=MODEL, cases=None):
    problems = []
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            for _ in range(count):
                state, m = random_state(rng)
                club = rng.randrange(1, CLUBS + 1)
                if rng.random() < 0.3:
                    state['game'] = bytes(state['game'][:0x18 + m]) + bytes([club]) + bytes(state['game'][0x19 + m:])
                cases.append((state, club, [rng.random() < 0.6]))
    for state, club, answers in cases:
        out = ORACLE.apply(club, state, answers)
        try:
            events, result, game = model.apply(state, club, answers)
        except (KeyError, IndexError, TypeError) as e:
            problems.append(f'apply {club}: the rule fails with {e!r}')
            continue
        got = (out.get('events'), out.get('ax', -1) & 0xFF, out.get('game', b'')[:0x40])
        want = (events, result, bytes(game))
        if 'error' in out or got != want:
            problems.append(f'apply club {club} answers {answers}: the routine gives {got}, the rule {want}')
    return problems


def accept_problems(model=MODEL, cases=None):
    problems = []
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(100 + seed)
            for _ in range(count * 2):
                state, m = random_state(rng)
                cases.append((state, rng.randrange(0, 10), rng.randrange(1, CLUBS + 1)))
    for state, applicant, club in cases:
        out = ORACLE.accept(applicant, club, state)
        want = model.accepts(state, applicant, club)
        if 'error' in out or (out['ax'] & 0xFF) != int(want):
            problems.append(f'6C6B({applicant}, {club}): the routine gives {out.get("ax")}, the rule {want}')
    return problems


def take_problems(model=MODEL, cases=None):
    problems = []
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(200 + seed)
            for _ in range(count):
                state, m = random_state(rng)
                cases.append((state, m, rng.randrange(1, CLUBS + 1)))
    for state, m, club in cases:
        out = ORACLE.take(m, club, state)
        events, dcb9 = model.take(state, m, club)
        want_bytes = bytes(dcb9.get(i, 0) for i in range(8))
        if 'error' in out or out['events'] != events or out['dcb9'] != want_bytes:
            problems.append(f'38C0({m}, {club}): the routine gives {out.get("events")} {out.get("dcb9")}, the rule {events} {want_bytes}')
    return problems


def leave_problems(model=MODEL, cases=None):
    problems = []
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(300 + seed)
            for _ in range(count):
                state, m = random_state(rng)
                cases.append((state, m, rng.randrange(65536)))
    for state, m, pick in cases:
        out = ORACLE.leave(m, state, {'pick': pick})
        events = model.leave(state, m, pick)
        if 'error' in out or out['events'] != events:
            problems.append(f'368A({m}): the routine gives {out.get("events")}, the rule {events}')
    return problems


def setup_problems(model=MODEL, cases=None):
    problems = []
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(400 + seed)
            for _ in range(count):
                state, m = random_state(rng, squad=True)
                if state['dcb9'].get(m, 0) == 0:
                    state['dcb9'][m] = rng.randrange(1, CLUBS + 1)
                cases.append((state, m, rng.randrange(1 << 32), rng.randrange(256)))
    for state, m, value, tag in cases:
        out = ORACLE.setup(m, state, {'value': value, 'tag': tag})
        events, players, human, game = model.setup(state, m, value, tag)
        got_players = {pid: out['players'][15 * pid:15 * pid + 15] for pid in state['players']}
        want_players = {pid: bytes(rec) for pid, rec in players.items()}
        got_human = out['human'][94 * (m - 1):94 * m]
        if ('error' in out or out['events'] != events or got_players != want_players or got_human != bytes(human) or out['game'][:0x40] != bytes(game)):
            bad = [pid for pid in want_players if got_players.get(pid) != want_players[pid]][:3]
            problems.append(f'27E1({m}): the routine and the rule differ (events {out.get("events") == events}, players {bad}, record {got_human == bytes(human)}, game {out["game"][:0x40] == bytes(game)})')
    return problems


CLAIMS = [      # (name, the state's changes, the club, the answer, what the routine does: events kinds and result)
    ('a club whose manager is weaker takes him: the question, then the move', 'accept', ['ask', 'take'], 1),
    ('a club that is not interested only says so', 'refuse', ['notice'], 0),
    ('the answer no leaves everything as it was', 'no', ['ask'], 0),
]


def named_state(kind):
    game = bytearray(0x40)
    game[4], game[0] = 1, 5
    game[3 + 2 * 1] = 2                                  # the applicant: entry 2 of the managers table
    clubs = {c: bytearray(62) for c in (7, 9)}
    for c in clubs:
        clubs[c][0x36] = 5
        clubs[c][0x28] = 3                                # the club's manager: entry 3
    managers = {**{i: (0, 0, 0, 0) for i in range(300)}, 2: (0, 0, 50, 0), 3: (0, 0, 40 if kind != 'refuse' else 60, 0)}
    return {'game': bytes(game), 'dcb9': {1: 9, 2: 0}, 'clubs': {c: bytes(r) for c, r in clubs.items()}, 'managers': managers,
            'names': {7: 'Everton', 9: 'Leeds'}, 'players': {}, 'human': {1: bytes(94), 2: bytes(94)}}


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, kind, kinds, result in (CLAIMS if claims is None else claims):
        state = named_state(kind)
        answers = [kind != 'no']
        out = ORACLE.apply(7, state, answers)
        got = ([e[0] for e in out.get('events', [])], out.get('ax', -1) & 0xFF)
        if got != (kinds, result):
            problems.append(f'{name}: the routine gives {got}, the claim {(kinds, result)}')
        events, res, game = model.apply(state, 7, answers)
        if ([e[0] for e in events], res) != (kinds, result):
            problems.append(f'{name}: the rule gives {[e[0] for e in events], res}, the claim {(kinds, result)}')
    return problems


def build_record():
    rows = []
    for name, kind, kinds, result in CLAIMS:
        state = named_state(kind)
        out = ORACLE.apply(7, state, [kind != 'no'])
        rows.append({'claim': name, 'events': [list(e) for e in out['events']], 'result': out['ax'] & 0xFF, 'game_after': out['game'][:0x40].hex()})
    halved = {}
    for before in (0, 1, 2, 3, 70, 127, 128, 200, 255):
        state = named_state('accept')
        state['players'] = {18: bytes([0] * 6 + [before] + [0] * 8)}
        clubs = {c: bytearray(r) for c, r in state['clubs'].items()}
        clubs[9][0:2] = (18).to_bytes(2, 'little')
        state['clubs'] = {c: bytes(r) for c, r in clubs.items()}
        out = ORACLE.setup(1, state, {'value': 0x00020003, 'tag': 7})
        halved[str(before)] = out['players'][15 * 18 + 6]
    rows.append({'claim': 'the halving of byte +6 of the squad players, read as a signed byte: 70 gives 35, 3 gives 1, 200 (a negative byte) gives 1',
                 'byte6_after': halved})
    return {'task': 'T260', 'what': 'what the stubs see and the bytes left when 0006:01D0 and 01EF:27E1 run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old}, the routine gives {new}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = (listing_problems() + claim_problems() + apply_problems() + accept_problems() + take_problems() + leave_problems()
                + setup_problems() + record_problems())
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T260 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CLAIMS)} claims, {sum(c for _, c in FUZZ)} random states for each of 01D0, 38C0, 368A, 27E1 '
          f'and {2 * sum(c for _, c in FUZZ)} for 6C6B, {len(json.loads(RECORD.read_text())["cases"])} recorded cases')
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
