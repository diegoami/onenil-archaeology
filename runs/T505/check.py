#!/usr/bin/env python3
"""T505 (F500): seven routines of segment `1B55` run (`210F 455D 463B 4694 4A37 6E40 6E74`); the eighth of the task, `2301`, is read whole by F153 and F158.

    python3 runs/T505/check.py --check       the listing (digest of each routine, every instruction), the rules (model.py)
                                             against the machine code on named calls and seeded random states, the call sites
    python3 runs/T505/check.py --record      write segment-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (rule 14).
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
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'segment-r0001.json'


def _load(name):
    spec = importlib.util.spec_from_file_location(f't505_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
NAMES = list(ORACLE.ENTRIES)
HELPERS = ['20B1', '453D', '6DE4', '6D04']          # pinned: run real (the first two) or stubbed
FILES = {'210F': 'seg_1B55_04.asm', '20B1': 'seg_1B55_04.asm', '453D': 'seg_1B55_07.asm', '455D': 'seg_1B55_07.asm',
         '463B': 'seg_1B55_07.asm', '4694': 'seg_1B55_07.asm', '4A37': 'seg_1B55_07.asm', '6E40': 'seg_1B55_11.asm',
         '6E74': 'seg_1B55_11.asm', '6DE4': 'seg_1B55_11.asm', '6D04': 'seg_1B55_11.asm'}
REGION_OF = {segment: region for region, (segment, _) in ORACLE.REGIONS.items()}

PINS = {    # routine: (sha256 of the routine's listing lines, number of lines)
    '210F': ('907e5fefefb4b71bc353a04ef4debe25184a5535262ad384628d53ef01a873eb', 115),
    '455D': ('04de669129eb9c64589a264aaa567e72690801721857d0333e1033eaef266aba', 87),
    '463B': ('8b39203e7584820b17547b0560f6a7af895611e57f5f3914445e3d51b7ab66a3', 37),
    '4694': ('746b8adda731c809d25b3de24ca323435ab11f73cb9704aabacfbded5a23c943', 82),
    '4A37': ('496d8924e7be92ce341a24548301e075728fb0443a123229024269da0b765984', 32),
    '6E40': ('6a024291360e22eafcad25366f037f37e3c4adf871fdedcd18c6031210217420', 28),
    '6E74': ('7cdb87da8c58b548f99a03882649d8103b16bb6e70fb5f541e00e2ef5064d477', 45),
    '20B1': ('8fe4b7cdae70b83a6421c722d72c607965f44f988b6413851da8c78dcd938a84', 34),
    '453D': ('dd249bea9fe6dd1d5010020f0cf45ccfac334a4f2b699df7ea341ec838bed329', 15),
    '6DE4': ('504793695ea04498baa664baf7f0a906051c34706390378334a363d8e3517690', 40),
    '6D04': ('e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 0),
}
CITED = [   # (routine, address, the listing's text): every instruction of the routines run
    ('210F', '210F', 'enter 0xc, 0'),
    ('210F', '2113', 'imul ax, word ptr [bp + 6], 0x2e'),
    ('210F', '2117', 'les di, ptr [0xdcc0]'),
    ('210F', '211B', 'add di, ax'),
    ('210F', '211D', 'add di, 0xffd2'),
    ('210F', '2121', 'mov word ptr [bp - 4], di'),
    ('210F', '2124', 'mov word ptr [bp - 2], es'),
    ('210F', '2127', 'mov al, byte ptr es:[di + 0xd]'),
    ('210F', '212B', 'cmp al, byte ptr es:[di + 0xc]'),
    ('210F', '212F', 'jbe 0x2139'),
    ('210F', '2131', 'mov al, byte ptr es:[di + 0xd]'),
    ('210F', '2135', 'mov byte ptr es:[di + 0xc], al'),
    ('210F', '2139', 'les di, ptr [bp - 4]'),
    ('210F', '213C', 'mov al, byte ptr es:[di + 0xf]'),
    ('210F', '2140', 'cmp al, byte ptr es:[di + 0xe]'),
    ('210F', '2144', 'jbe 0x214e'),
    ('210F', '2146', 'mov al, byte ptr es:[di + 0xf]'),
    ('210F', '214A', 'mov byte ptr es:[di + 0xe], al'),
    ('210F', '214E', 'les di, ptr [bp - 4]'),
    ('210F', '2151', 'mov al, byte ptr es:[di + 0x11]'),
    ('210F', '2155', 'cmp al, byte ptr es:[di + 0x10]'),
    ('210F', '2159', 'jbe 0x2163'),
    ('210F', '215B', 'mov al, byte ptr es:[di + 0x11]'),
    ('210F', '215F', 'mov byte ptr es:[di + 0x10], al'),
    ('210F', '2163', 'les di, ptr [bp - 4]'),
    ('210F', '2166', 'mov al, byte ptr es:[di + 0x13]'),
    ('210F', '216A', 'cmp al, byte ptr es:[di + 0x12]'),
    ('210F', '216E', 'jbe 0x2178'),
    ('210F', '2170', 'mov al, byte ptr es:[di + 0x13]'),
    ('210F', '2174', 'mov byte ptr es:[di + 0x12], al'),
    ('210F', '2178', 'les di, ptr [0xd7d2]'),
    ('210F', '217C', 'mov word ptr [bp - 8], di'),
    ('210F', '217F', 'mov word ptr [bp - 6], es'),
    ('210F', '2182', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('210F', '2186', 'les di, ptr [0xd7c2]'),
    ('210F', '218A', 'add di, ax'),
    ('210F', '218C', 'add di, 0xffc2'),
    ('210F', '2190', 'mov word ptr [bp - 0xc], di'),
    ('210F', '2193', 'mov word ptr [bp - 0xa], es'),
    ('210F', '2196', 'mov al, byte ptr es:[di + 0x37]'),
    ('210F', '219A', 'cwde'),
    ('210F', '219B', 'shl ax, 2'),
    ('210F', '219E', 'les di, ptr [bp - 8]'),
    ('210F', '21A1', 'add di, ax'),
    ('210F', '21A3', 'mov al, byte ptr es:[di + 0x44]'),
    ('210F', '21A7', 'les di, ptr [bp - 4]'),
    ('210F', '21AA', 'cmp al, byte ptr es:[di + 0xd]'),
    ('210F', '21AE', 'jae 0x21bd'),
    ('210F', '21B0', 'mov al, byte ptr es:[di + 0xd]'),
    ('210F', '21B4', 'xor ah, ah'),
    ('210F', '21B6', 'push ax'),
    ('210F', '21B7', 'push 1'),
    ('210F', '21B9', 'push bp'),
    ('210F', '21BA', 'call 0x20b1'),
    ('210F', '21BD', 'les di, ptr [bp - 0xc]'),
    ('210F', '21C0', 'mov al, byte ptr es:[di + 0x37]'),
    ('210F', '21C4', 'cwde'),
    ('210F', '21C5', 'shl ax, 2'),
    ('210F', '21C8', 'les di, ptr [bp - 8]'),
    ('210F', '21CB', 'add di, ax'),
    ('210F', '21CD', 'mov al, byte ptr es:[di + 0x45]'),
    ('210F', '21D1', 'les di, ptr [bp - 4]'),
    ('210F', '21D4', 'cmp al, byte ptr es:[di + 0xf]'),
    ('210F', '21D8', 'jae 0x21e7'),
    ('210F', '21DA', 'mov al, byte ptr es:[di + 0xf]'),
    ('210F', '21DE', 'xor ah, ah'),
    ('210F', '21E0', 'push ax'),
    ('210F', '21E1', 'push 2'),
    ('210F', '21E3', 'push bp'),
    ('210F', '21E4', 'call 0x20b1'),
    ('210F', '21E7', 'les di, ptr [bp - 0xc]'),
    ('210F', '21EA', 'mov al, byte ptr es:[di + 0x37]'),
    ('210F', '21EE', 'cwde'),
    ('210F', '21EF', 'shl ax, 2'),
    ('210F', '21F2', 'les di, ptr [bp - 8]'),
    ('210F', '21F5', 'add di, ax'),
    ('210F', '21F7', 'mov al, byte ptr es:[di + 0x46]'),
    ('210F', '21FB', 'les di, ptr [bp - 4]'),
    ('210F', '21FE', 'cmp al, byte ptr es:[di + 0x11]'),
    ('210F', '2202', 'jae 0x2211'),
    ('210F', '2204', 'mov al, byte ptr es:[di + 0x11]'),
    ('210F', '2208', 'xor ah, ah'),
    ('210F', '220A', 'push ax'),
    ('210F', '220B', 'push 3'),
    ('210F', '220D', 'push bp'),
    ('210F', '220E', 'call 0x20b1'),
    ('210F', '2211', 'les di, ptr [bp - 0xc]'),
    ('210F', '2214', 'mov al, byte ptr es:[di + 0x37]'),
    ('210F', '2218', 'cwde'),
    ('210F', '2219', 'shl ax, 2'),
    ('210F', '221C', 'les di, ptr [bp - 8]'),
    ('210F', '221F', 'add di, ax'),
    ('210F', '2221', 'mov al, byte ptr es:[di + 0x47]'),
    ('210F', '2225', 'les di, ptr [bp - 4]'),
    ('210F', '2228', 'cmp al, byte ptr es:[di + 0x13]'),
    ('210F', '222C', 'jae 0x223b'),
    ('210F', '222E', 'mov al, byte ptr es:[di + 0x13]'),
    ('210F', '2232', 'xor ah, ah'),
    ('210F', '2234', 'push ax'),
    ('210F', '2235', 'push 4'),
    ('210F', '2237', 'push bp'),
    ('210F', '2238', 'call 0x20b1'),
    ('210F', '223B', 'leave'),
    ('210F', '223C', 'ret 4'),
    ('455D', '455D', 'enter 8, 0'),
    ('455D', '4561', 'mov ax, word ptr [bp + 8]'),
    ('455D', '4564', 'mov word ptr [bp - 2], ax'),
    ('455D', '4567', 'mov ax, word ptr [bp + 6]'),
    ('455D', '456A', 'mov word ptr [bp - 4], ax'),
    ('455D', '456D', 'mov ax, word ptr [bp + 8]'),
    ('455D', '4570', 'add ax, word ptr [bp + 6]'),
    ('455D', '4573', 'shr ax, 1'),
    ('455D', '4575', 'mov di, ax'),
    ('455D', '4577', 'shl di, 1'),
    ('455D', '4579', 'imul ax, word ptr [di - 0x2e26], 0xf'),
    ('455D', '457E', 'les di, ptr [0xd7be]'),
    ('455D', '4582', 'add di, ax'),
    ('455D', '4584', 'mov al, byte ptr es:[di + 5]'),
    ('455D', '4588', 'xor ah, ah'),
    ('455D', '458A', 'mov word ptr [bp - 8], ax'),
    ('455D', '458D', 'mov di, word ptr [bp - 2]'),
    ('455D', '4590', 'shl di, 1'),
    ('455D', '4592', 'imul ax, word ptr [di - 0x2e26], 0xf'),
    ('455D', '4597', 'les di, ptr [0xd7be]'),
    ('455D', '459B', 'add di, ax'),
    ('455D', '459D', 'mov al, byte ptr es:[di + 5]'),
    ('455D', '45A1', 'xor ah, ah'),
    ('455D', '45A3', 'cmp ax, word ptr [bp - 8]'),
    ('455D', '45A6', 'jbe 0x45ad'),
    ('455D', '45A8', 'inc word ptr [bp - 2]'),
    ('455D', '45AB', 'jmp 0x458d'),
    ('455D', '45AD', 'mov di, word ptr [bp - 4]'),
    ('455D', '45B0', 'shl di, 1'),
    ('455D', '45B2', 'imul ax, word ptr [di - 0x2e26], 0xf'),
    ('455D', '45B7', 'les di, ptr [0xd7be]'),
    ('455D', '45BB', 'add di, ax'),
    ('455D', '45BD', 'mov al, byte ptr es:[di + 5]'),
    ('455D', '45C1', 'xor ah, ah'),
    ('455D', '45C3', 'cmp ax, word ptr [bp - 8]'),
    ('455D', '45C6', 'jae 0x45cd'),
    ('455D', '45C8', 'dec word ptr [bp - 4]'),
    ('455D', '45CB', 'jmp 0x45ad'),
    ('455D', '45CD', 'mov ax, word ptr [bp - 2]'),
    ('455D', '45D0', 'cmp ax, word ptr [bp - 4]'),
    ('455D', '45D3', 'ja 0x4605'),
    ('455D', '45D5', 'mov di, word ptr [bp - 2]'),
    ('455D', '45D8', 'shl di, 1'),
    ('455D', '45DA', 'mov ax, word ptr [di - 0x2e26]'),
    ('455D', '45DE', 'mov word ptr [bp - 6], ax'),
    ('455D', '45E1', 'mov di, word ptr [bp - 4]'),
    ('455D', '45E4', 'shl di, 1'),
    ('455D', '45E6', 'mov ax, word ptr [di - 0x2e26]'),
    ('455D', '45EA', 'mov di, word ptr [bp - 2]'),
    ('455D', '45ED', 'shl di, 1'),
    ('455D', '45EF', 'mov word ptr [di - 0x2e26], ax'),
    ('455D', '45F3', 'mov ax, word ptr [bp - 6]'),
    ('455D', '45F6', 'mov di, word ptr [bp - 4]'),
    ('455D', '45F9', 'shl di, 1'),
    ('455D', '45FB', 'mov word ptr [di - 0x2e26], ax'),
    ('455D', '45FF', 'inc word ptr [bp - 2]'),
    ('455D', '4602', 'dec word ptr [bp - 4]'),
    ('455D', '4605', 'mov ax, word ptr [bp - 2]'),
    ('455D', '4608', 'cmp ax, word ptr [bp - 4]'),
    ('455D', '460B', 'jbe 0x458d'),
    ('455D', '460D', 'mov ax, word ptr [bp + 8]'),
    ('455D', '4610', 'cmp ax, word ptr [bp - 4]'),
    ('455D', '4613', 'jae 0x4622'),
    ('455D', '4615', 'push word ptr [bp + 8]'),
    ('455D', '4618', 'push word ptr [bp - 4]'),
    ('455D', '461B', 'mov di, word ptr [bp + 4]'),
    ('455D', '461E', 'push di'),
    ('455D', '461F', 'call 0x455d'),
    ('455D', '4622', 'mov ax, word ptr [bp - 2]'),
    ('455D', '4625', 'cmp ax, word ptr [bp + 6]'),
    ('455D', '4628', 'jae 0x4637'),
    ('455D', '462A', 'push word ptr [bp - 2]'),
    ('455D', '462D', 'push word ptr [bp + 6]'),
    ('455D', '4630', 'mov di, word ptr [bp + 4]'),
    ('455D', '4633', 'push di'),
    ('455D', '4634', 'call 0x455d'),
    ('455D', '4637', 'leave'),
    ('455D', '4638', 'ret 6'),
    ('463B', '463B', 'enter 2, 0'),
    ('463B', '463F', 'mov word ptr [bp - 2], 1'),
    ('463B', '4644', 'jmp 0x4649'),
    ('463B', '4646', 'inc word ptr [bp - 2]'),
    ('463B', '4649', 'mov ax, word ptr [bp - 2]'),
    ('463B', '464C', 'shl ax, 1'),
    ('463B', '464E', 'les di, ptr [bp + 6]'),
    ('463B', '4651', 'add di, ax'),
    ('463B', '4653', 'cmp word ptr es:[di - 2], 0'),
    ('463B', '4658', 'je 0x468a'),
    ('463B', '465A', 'mov ax, word ptr [bp - 2]'),
    ('463B', '465D', 'shl ax, 1'),
    ('463B', '465F', 'les di, ptr [bp + 6]'),
    ('463B', '4662', 'add di, ax'),
    ('463B', '4664', 'mov ax, word ptr es:[di - 2]'),
    ('463B', '4668', 'shl ax, 3'),
    ('463B', '466B', 'les di, ptr [0xd7ba]'),
    ('463B', '466F', 'add di, ax'),
    ('463B', '4671', 'cmp byte ptr es:[di + 7], 0'),
    ('463B', '4676', 'je 0x468a'),
    ('463B', '4678', 'mov ax, word ptr [bp - 2]'),
    ('463B', '467B', 'shl ax, 1'),
    ('463B', '467D', 'les di, ptr [bp + 6]'),
    ('463B', '4680', 'add di, ax'),
    ('463B', '4682', 'push word ptr es:[di - 2]'),
    ('463B', '4686', 'push cs'),
    ('463B', '4687', 'call 0x453d'),
    ('463B', '468A', 'cmp word ptr [bp - 2], 0x14'),
    ('463B', '468E', 'jne 0x4646'),
    ('463B', '4690', 'leave'),
    ('463B', '4691', 'ret 6'),
    ('4694', '4694', 'enter 0xa, 0'),
    ('4694', '4698', 'xor ax, ax'),
    ('4694', '469A', 'mov word ptr [0xd686], ax'),
    ('4694', '469D', 'les di, ptr [bp + 6]'),
    ('4694', '46A0', 'mov ax, word ptr es:[di]'),
    ('4694', '46A3', 'add ax, 0xf'),
    ('4694', '46A6', 'mov word ptr [bp - 6], ax'),
    ('4694', '46A9', 'mov ax, word ptr es:[di]'),
    ('4694', '46AC', 'cmp ax, word ptr [bp - 6]'),
    ('4694', '46AF', 'ja 0x4715'),
    ('4694', '46B1', 'mov word ptr [bp - 2], ax'),
    ('4694', '46B4', 'jmp 0x46b9'),
    ('4694', '46B6', 'inc word ptr [bp - 2]'),
    ('4694', '46B9', 'mov di, word ptr [bp - 2]'),
    ('4694', '46BC', 'mov al, byte ptr [di - 0x282b]'),
    ('4694', '46C0', 'xor ah, ah'),
    ('4694', '46C2', 'imul ax, ax, 0x3e'),
    ('4694', '46C5', 'les di, ptr [0xd7c2]'),
    ('4694', '46C9', 'add di, ax'),
    ('4694', '46CB', 'add di, 0xffc2'),
    ('4694', '46CF', 'push es'),
    ('4694', '46D0', 'push di'),
    ('4694', '46D1', 'push bp'),
    ('4694', '46D2', 'call 0x463b'),
    ('4694', '46D5', 'mov di, word ptr [bp - 2]'),
    ('4694', '46D8', 'mov al, byte ptr [di - 0x282b]'),
    ('4694', '46DC', 'cmp al, byte ptr [0xdcba]'),
    ('4694', '46E0', 'jne 0x46f2'),
    ('4694', '46E2', 'les di, ptr [0xd7d2]'),
    ('4694', '46E6', 'add di, 0x58'),
    ('4694', '46EA', 'push es'),
    ('4694', '46EB', 'push di'),
    ('4694', '46EC', 'push bp'),
    ('4694', '46ED', 'call 0x463b'),
    ('4694', '46F0', 'jmp 0x470d'),
    ('4694', '46F2', 'mov di, word ptr [bp - 2]'),
    ('4694', '46F5', 'mov al, byte ptr [di - 0x282b]'),
    ('4694', '46F9', 'cmp al, byte ptr [0xdcbb]'),
    ('4694', '46FD', 'jne 0x470d'),
    ('4694', '46FF', 'les di, ptr [0xd7d2]'),
    ('4694', '4703', 'add di, 0x80'),
    ('4694', '4707', 'push es'),
    ('4694', '4708', 'push di'),
    ('4694', '4709', 'push bp'),
    ('4694', '470A', 'call 0x463b'),
    ('4694', '470D', 'mov ax, word ptr [bp - 2]'),
    ('4694', '4710', 'cmp ax, word ptr [bp - 6]'),
    ('4694', '4713', 'jne 0x46b6'),
    ('4694', '4715', 'push 1'),
    ('4694', '4717', 'push word ptr [0xd686]'),
    ('4694', '471B', 'push bp'),
    ('4694', '471C', 'call 0x455d'),
    ('4694', '471F', 'mov di, 0xd1dc'),
    ('4694', '4722', 'push ds'),
    ('4694', '4723', 'push di'),
    ('4694', '4724', 'les di, ptr [bp + 6]'),
    ('4694', '4727', 'mov di, word ptr es:[di]'),
    ('4694', '472A', 'mov al, byte ptr [di - 0x282b]'),
    ('4694', '472E', 'xor ah, ah'),
    ('4694', '4730', 'imul ax, ax, 0x3e'),
    ('4694', '4733', 'les di, ptr [0xd7c2]'),
    ('4694', '4737', 'add di, ax'),
    ('4694', '4739', 'mov al, byte ptr es:[di - 7]'),
    ('4694', '473D', 'cwde'),
    ('4694', '473E', 'imul di, ax, 0x28'),
    ('4694', '4741', 'add di, 0xd5ac'),
    ('4694', '4745', 'push ds'),
    ('4694', '4746', 'push di'),
    ('4694', '4747', 'push 0x28'),
    ('4694', '4749', 'call far 24BC:01C2'),
    ('4694', '474E', 'les di, ptr [bp + 6]'),
    ('4694', '4751', 'add word ptr es:[di], 0x10'),
    ('4694', '4755', 'leave'),
    ('4694', '4756', 'retf 4'),
    ('4A37', '4A37', 'enter 6, 0'),
    ('4A37', '4A3B', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('4A37', '4A3F', 'les di, ptr [0xd7c2]'),
    ('4A37', '4A43', 'add di, ax'),
    ('4A37', '4A45', 'add di, 0xffc2'),
    ('4A37', '4A49', 'mov word ptr [bp - 6], di'),
    ('4A37', '4A4C', 'mov word ptr [bp - 4], es'),
    ('4A37', '4A4F', 'mov ax, word ptr es:[di + 0x2a]'),
    ('4A37', '4A53', 'shl ax, 2'),
    ('4A37', '4A56', 'les di, ptr [0xdcc8]'),
    ('4A37', '4A5A', 'add di, ax'),
    ('4A37', '4A5C', 'mov al, byte ptr es:[di + 2]'),
    ('4A37', '4A60', 'xor ah, ah'),
    ('4A37', '4A62', 'shr ax, 4'),
    ('4A37', '4A65', 'mov dx, ax'),
    ('4A37', '4A67', 'les di, ptr [bp - 6]'),
    ('4A37', '4A6A', 'mov ax, word ptr es:[di + 0x28]'),
    ('4A37', '4A6E', 'shl ax, 2'),
    ('4A37', '4A71', 'les di, ptr [0xdcc8]'),
    ('4A37', '4A75', 'add di, ax'),
    ('4A37', '4A77', 'mov al, byte ptr es:[di + 2]'),
    ('4A37', '4A7B', 'xor ah, ah'),
    ('4A37', '4A7D', 'shr ax, 5'),
    ('4A37', '4A80', 'add ax, 0x10'),
    ('4A37', '4A83', 'add ax, dx'),
    ('4A37', '4A85', 'mov word ptr [bp - 2], ax'),
    ('4A37', '4A88', 'mov ax, word ptr [bp - 2]'),
    ('4A37', '4A8B', 'leave'),
    ('4A37', '4A8C', 'retf 2'),
    ('6E40', '6E40', 'push bp'),
    ('6E40', '6E41', 'mov bp, sp'),
    ('6E40', '6E43', 'les di, ptr [bp + 6]'),
    ('6E40', '6E46', 'push es'),
    ('6E40', '6E47', 'push di'),
    ('6E40', '6E48', 'mov di, word ptr [bp + 4]'),
    ('6E40', '6E4B', 'push di'),
    ('6E40', '6E4C', 'call 0x6de4'),
    ('6E40', '6E4F', 'les di, ptr [bp + 6]'),
    ('6E40', '6E52', 'push es'),
    ('6E40', '6E53', 'push di'),
    ('6E40', '6E54', 'mov di, word ptr [bp + 4]'),
    ('6E40', '6E57', 'push di'),
    ('6E40', '6E58', 'call 0x6d04'),
    ('6E40', '6E5B', 'mov di, word ptr [bp + 4]'),
    ('6E40', '6E5E', 'add di, 0xffd2'),
    ('6E40', '6E62', 'push ss'),
    ('6E40', '6E63', 'push di'),
    ('6E40', '6E64', 'les di, ptr [bp + 6]'),
    ('6E40', '6E67', 'push es'),
    ('6E40', '6E68', 'push di'),
    ('6E40', '6E69', 'push 0x28'),
    ('6E40', '6E6B', 'call far 24BC:01C2'),
    ('6E40', '6E70', 'leave'),
    ('6E40', '6E71', 'ret 6'),
    ('6E74', '6E74', 'enter 0x2e, 0'),
    ('6E74', '6E78', 'mov word ptr [bp - 4], 1'),
    ('6E74', '6E7D', 'jmp 0x6e82'),
    ('6E74', '6E7F', 'inc word ptr [bp - 4]'),
    ('6E74', '6E82', 'mov di, word ptr [bp - 4]'),
    ('6E74', '6E85', 'cmp byte ptr [di - 0x2347], 0'),
    ('6E74', '6E8A', 'je 0x6ed7'),
    ('6E74', '6E8C', 'xor ax, ax'),
    ('6E74', '6E8E', 'mov word ptr [bp - 2], ax'),
    ('6E74', '6E91', 'mov di, word ptr [bp - 4]'),
    ('6E74', '6E94', 'mov al, byte ptr [di - 0x2347]'),
    ('6E74', '6E98', 'xor ah, ah'),
    ('6E74', '6E9A', 'les di, ptr [0xd7b6]'),
    ('6E74', '6E9E', 'add di, ax'),
    ('6E74', '6EA0', 'mov al, byte ptr es:[di - 1]'),
    ('6E74', '6EA4', 'mov byte ptr [bp - 5], al'),
    ('6E74', '6EA7', 'mov di, word ptr [bp - 4]'),
    ('6E74', '6EAA', 'mov al, byte ptr [di - 0x2347]'),
    ('6E74', '6EAE', 'xor ah, ah'),
    ('6E74', '6EB0', 'imul ax, ax, 0x3e'),
    ('6E74', '6EB3', 'les di, ptr [0xd7c2]'),
    ('6E74', '6EB7', 'add di, ax'),
    ('6E74', '6EB9', 'add di, 0xffc2'),
    ('6E74', '6EBD', 'push es'),
    ('6E74', '6EBE', 'push di'),
    ('6E74', '6EBF', 'push bp'),
    ('6E74', '6EC0', 'call 0x6e40'),
    ('6E74', '6EC3', 'imul ax, word ptr [bp - 4], 0x28'),
    ('6E74', '6EC7', 'les di, ptr [0xd7d2]'),
    ('6E74', '6ECB', 'add di, ax'),
    ('6E74', '6ECD', 'add di, 0x30'),
    ('6E74', '6ED1', 'push es'),
    ('6E74', '6ED2', 'push di'),
    ('6E74', '6ED3', 'push bp'),
    ('6E74', '6ED4', 'call 0x6e40'),
    ('6E74', '6ED7', 'cmp word ptr [bp - 4], 2'),
    ('6E74', '6EDB', 'jne 0x6e7f'),
    ('6E74', '6EDD', 'leave'),
    ('6E74', '6EDE', 'retf'),
    ('20B1', '20B1', 'enter 4, 0'),
    ('20B1', '20B5', 'mov di, word ptr [bp + 4]'),
    ('20B1', '20B8', 'imul ax, word ptr ss:[di + 6], 0x3e'),
    ('20B1', '20BD', 'les di, ptr [0xd7c2]'),
    ('20B1', '20C1', 'add di, ax'),
    ('20B1', '20C3', 'add di, 0xffc2'),
    ('20B1', '20C7', 'mov word ptr [bp - 4], di'),
    ('20B1', '20CA', 'mov word ptr [bp - 2], es'),
    ('20B1', '20CD', 'mov di, word ptr [bp + 4]'),
    ('20B1', '20D0', 'mov cl, byte ptr ss:[di + 6]'),
    ('20B1', '20D4', 'mov dx, word ptr [bp + 6]'),
    ('20B1', '20D7', 'les di, ptr [bp - 4]'),
    ('20B1', '20DA', 'mov al, byte ptr es:[di + 0x37]'),
    ('20B1', '20DE', 'cwde'),
    ('20B1', '20DF', 'shl ax, 2'),
    ('20B1', '20E2', 'les di, ptr [0xd7d2]'),
    ('20B1', '20E6', 'add di, ax'),
    ('20B1', '20E8', 'add di, dx'),
    ('20B1', '20EA', 'mov byte ptr es:[di + 0x2f], cl'),
    ('20B1', '20EE', 'mov cl, byte ptr [bp + 8]'),
    ('20B1', '20F1', 'mov dx, word ptr [bp + 6]'),
    ('20B1', '20F4', 'les di, ptr [bp - 4]'),
    ('20B1', '20F7', 'mov al, byte ptr es:[di + 0x37]'),
    ('20B1', '20FB', 'cwde'),
    ('20B1', '20FC', 'shl ax, 2'),
    ('20B1', '20FF', 'les di, ptr [0xd7d2]'),
    ('20B1', '2103', 'add di, ax'),
    ('20B1', '2105', 'add di, dx'),
    ('20B1', '2107', 'mov byte ptr es:[di + 0x43], cl'),
    ('20B1', '210B', 'leave'),
    ('20B1', '210C', 'ret 6'),
    ('453D', '453D', 'push bp'),
    ('453D', '453E', 'mov bp, sp'),
    ('453D', '4540', 'cmp word ptr [0xd686], 0x190'),
    ('453D', '4546', 'jae 0x4559'),
    ('453D', '4548', 'inc word ptr [0xd686]'),
    ('453D', '454C', 'mov ax, word ptr [bp + 6]'),
    ('453D', '454F', 'mov di, word ptr [0xd686]'),
    ('453D', '4553', 'shl di, 1'),
    ('453D', '4555', 'mov word ptr [di - 0x2e26], ax'),
    ('453D', '4559', 'leave'),
    ('453D', '455A', 'retf 2'),
]
SITES = {
    '210F': [('seg_1B55_04.asm', '24B5'), ('seg_1B55_04.asm', '24BC')],
    '455D': [('seg_1B55_07.asm', '461F'), ('seg_1B55_07.asm', '4634'), ('seg_1B55_07.asm', '471C')],
    '463B': [('seg_1B55_07.asm', '46D2'), ('seg_1B55_07.asm', '46ED'), ('seg_1B55_07.asm', '470A')],
    '4694': [('seg_01EF_03.asm', '1DBB')],
    '4A37': [('seg_0AB9_14.asm', '85EC'), ('seg_1B55_08.asm', '5107')],
    '6E40': [('seg_1B55_11.asm', '6EC0'), ('seg_1B55_11.asm', '6ED4')],
    '6E74': [('seg_01EF_07.asm', '4E70')],
}


def listing_lines(name):
    lines, on = [], False
    for line in (CODE / FILES[name]).read_text().splitlines():
        if line.startswith('; ---- routine '):
            on = line.startswith(f'; ---- routine 1B55:{name} ')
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
        own = path.name.startswith('seg_1B55_')
        for line in path.read_text().splitlines():
            if re.search(rf'call far 1B55:{name}\b', line) or (own and re.search(rf'call 0x{int(name, 16):x}$', line)):
                found.append((path.name, line[:4]))
    return found


def listing_problems():
    out = []
    for name in NAMES + HELPERS:
        lines = listing_lines(name)
        digest, count = PINS[name]
        if len(lines) != count or hashlib.sha256('\n'.join(lines).encode()).hexdigest() != digest:
            out.append(f'{name}: the listing changed')
    for name in NAMES + ['20B1', '453D']:
        if instructions(name) != [(a, t) for r, a, t in CITED if r == name]:
            out.append(f'{name}: the cited instructions differ')
    for name in NAMES:
        if call_sites(name) != SITES[name]:
            out.append(f'{name}: the call sites differ: {call_sites(name)}')
    return out


def blank():
    return {region: bytearray(size) for region, (_, size) in ORACLE.REGIONS.items()}


def make_memory(rng, full=False):
    """A random game state: the far pointers, the clubs' squads, the players, the streaks and the marks."""
    memory = blank()
    ds = memory['ds']
    for offset, region in ORACLE.POINTERS.items():
        MODEL.put_word(ds, offset, 0)
        MODEL.put_word(ds, offset + 2, ORACLE.REGIONS[region][0])
    players = 250
    for club in range(1, 177):
        base = 62 * club - 62
        for slot in range(20):
            pid = rng.choice([0, rng.randrange(1, players)]) if not full else rng.randrange(1, players)
            MODEL.put_word(memory['club'], base + 2 * slot, pid)
        MODEL.put_word(memory['club'], base + 0x28, rng.randrange(200))
        MODEL.put_word(memory['club'], base + 0x2A, rng.randrange(200))
        memory['club'][base + 0x37] = rng.choice([0, 1, 2, 3, 4, 5, 127, 128, 255])
    goals_range = rng.choice([1, 3, 9, 256])
    for pid in range(players):
        memory['p8'][8 * pid + 7] = rng.choice([0, 0, rng.randrange(1, 14)]) if not full else 1
        memory['p15'][15 * pid + 5] = rng.randrange(goals_range)
    for place in range(1, 177 + 16):
        ds[MODEL.ORDER + place] = rng.randrange(1, 177)
    humans = rng.sample(range(1, 177), 2)
    for k in (0, 1):
        ds[MODEL.HUMANS[k]] = rng.choice([0, humans[k], humans[k], ds[MODEL.ORDER + 1]])
    for k in range(0x30, 0x58):
        memory['game'][k] = rng.randrange(1, 100)
    for k in range(-8, 40):
        memory['game'][0x44 + k] = rng.randrange(256) if rng.random() < 0.5 else rng.randrange(8)
    for offset in (0x58, 0x80):                     # the managers' second squads: their places overlap the marks
        for slot in range(20):
            MODEL.put_word(memory['game'], offset + 2 * slot, rng.choice([0, rng.randrange(1, players)]))
    for k in range(0, 0x2100):
        memory['streak'][k] = rng.choice([0, 1, 2, 3, rng.randrange(256)])
    for k in range(0x400):
        memory['staff'][k] = rng.randrange(256)
    for k in range(0x200):
        memory['manager'][k] = rng.randrange(256)
    for k in range(0, 0x3000):
        if k % 62 >= 58 and memory['club'][k] == 0:
            memory['club'][k] = rng.randrange(256)
    return memory


def one(machine, model, name, state):
    """The differences of one call between the machine code and the rule."""
    memory = state['memory']
    want = {region: bytearray(content) for region, content in memory.items()}
    calls, ax = [], None
    if name == '210F':
        words = [state['club'], 0xF000]
        model.records(want, state['club'])
    elif name == '455D':
        words = [state['low'], state['high'], 0xF000]
        model.sort_by_goals(want, state['low'], state['high'])
    elif name == '463B':
        words = [ORACLE.REGIONS['club'][0], state['at'], 0xF000]
        model.add_scorers(want, 'club', state['at'])
    elif name == '4694':
        words = [ORACLE.REGIONS['manager'][0], 0x100]
        model.top_scorers(want, 'manager', 0x100)
    elif name == '4A37':
        words = [state['club']]
        ax = model.staff_bonus(want, state['club'])
    elif name == '6E40':
        words = [ORACLE.REGIONS['game'][0], state['at'], 0xF000]
        calls = model.rework_squad(want, 'game', state['at'], 0, 0)
    else:
        words = []
        calls = model.rework_managers(want)
    got = machine.run(name, words, memory)
    found = [tuple([c[0], REGION_OF.get(c[1], c[1]), *c[2:]]) for c in got['calls']]
    out = []
    if found != calls:
        out.append(f'calls {found} != {calls}')
    if got['sp'] != 0:
        out.append(f'stack {got["sp"]}')
    if got['ds_register'] != ORACLE.DS:
        out.append('DS not restored')
    if ax is not None and got['ax'] != ax:
        out.append(f'answer {got["ax"]} != {ax}')
    for region, content in want.items():
        if got['memory'][region] != bytes(content):
            at = [i for i, (a, b) in enumerate(zip(got['memory'][region], content)) if a != b]
            out.append(f'{region} differs at {at[:4]}')
    return out


def states(name, seed, count):
    rng = random.Random(f'{name}-{seed}')
    out = []
    for i in range(count):
        memory = make_memory(rng, full=(name == '4694' and i == 0))
        state = {'memory': memory}
        if name == '210F':
            state['club'] = rng.choice([1, 2, 176, rng.randrange(1, 177)])
        elif name == '455D':
            n = rng.choice([1, 2, 3, 20, 400, rng.randrange(1, 60)])
            MODEL.put_word(memory['ds'], MODEL.COUNT, n)
            for k in range(1, n + 1):
                MODEL.put_word(memory['ds'], MODEL.LIST + 2 * k, rng.randrange(250))
            state['low'], state['high'] = 1, n
        elif name == '463B':
            state['at'] = 62 * rng.randrange(1, 177) - 62
            MODEL.put_word(memory['ds'], MODEL.COUNT, rng.choice([0, 1, 390, 399, 400, 401, rng.randrange(400)]))
        elif name == '4694':
            MODEL.put_word(memory['manager'], 0x100, rng.choice([1, 17, 161, rng.randrange(1, 177)]))
        elif name == '4A37':
            state['club'] = rng.randrange(1, 177)
        elif name == '6E40':
            state['at'] = 2 * rng.randrange(0x30, 0x100)
        else:
            for m in (1, 2):
                memory['ds'][MODEL.MANAGERS + m] = rng.choice([0, rng.randrange(1, 177)])
        out.append(state)
    return out


COUNTS = {'210F': 150, '455D': 60, '463B': 60, '4694': 30, '4A37': 80, '6E40': 30, '6E74': 30}


def comparison_problems(model=MODEL, seed=505):
    out = []
    machine = ORACLE.Machine()
    for name in NAMES:
        for i, state in enumerate(states(name, seed, COUNTS[name])):
            found = one(machine, model, name, state)
            if found:
                out.append(f'{name}, state {i}: {found[:3]}')
                break
    return out


def build(seed=505):
    return {'schema': 't505-segment/1', 'edition': '96', 'seed': seed, 'calls': COUNTS,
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
    print('F500 check:', 'FAILED' if problems else 'ok')
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
