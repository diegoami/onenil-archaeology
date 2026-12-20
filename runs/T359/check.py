#!/usr/bin/env python3
"""T359: four quick-event routines of the watched engine, `0AB9:63E3` (the caution's effect), `6489` (may a side lose a player), `6549` (the flag swap) and `6305` (the removal of a sent-off scene): the listing they are run from,
the rule the finding states (`model.py`) and their machine code run by Unicorn (`effect_oracle.py`) with what is another routine's stubbed.

    python3 runs/T359/check.py --check       the listing (digests, every cited instruction, the call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T359/check.py --record      write effects-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings and the data segment's hex (static/1-0-exe), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't359_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('effect_oracle')
MODEL = _load('model')
RECORD = HERE / 'effects-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6305'): ('seg_0AB9_10.asm', 'a1da170b1a6c42967a0af1ba5b25023ef3ff8ebebec59dee3d695499c4dbe3b7', 86),
    ('0AB9', '63E3'): ('seg_0AB9_11.asm', '2d559bafddcda04c3fabe882534891a60ac09462926b3affd12117ccdadb708e', 61),
    ('0AB9', '6489'): ('seg_0AB9_11.asm', '32cfb9ffe81c7a05fd00c9ce0274663fde8f75a2b3af5ed42bb5218b6e8a2be1', 83),
    ('0AB9', '6549'): ('seg_0AB9_11.asm', '9a9c8795b7a671f6916de47db1218e6f58541383e8f05421c53dc664278c962a', 24),
    ('1B55', '0E7A'): ('seg_1B55_02.asm', 'aab86009d4fae1ef3a4139f5facd3722c0e7f2a193e0fd72e5b638cf4551b8e8', 19),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of 6305, 63E3, 6489 and 6549
    ('seg_0AB9_10.asm', '6305', 'enter 8, 0'),
    ('seg_0AB9_10.asm', '6309', 'imul di, word ptr [bp + 4], 0x19'),
    ('seg_0AB9_10.asm', '630D', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '6311', 'push ds'),
    ('seg_0AB9_10.asm', '6312', 'pop es'),
    ('seg_0AB9_10.asm', '6313', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_10.asm', '6316', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_10.asm', '6319', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_10.asm', '631C', 'cmp ax, word ptr [0xd2e]'),
    ('seg_0AB9_10.asm', '6320', 'jne 0x6325'),
    ('seg_0AB9_10.asm', '6322', 'jmp 0x63df'),
    ('seg_0AB9_10.asm', '6325', 'mov byte ptr [0xcf53], 1'),
    ('seg_0AB9_10.asm', '632A', 'mov byte ptr es:[di + 0x13], 0xc'),
    ('seg_0AB9_10.asm', '632F', 'xor ax, ax'),
    ('seg_0AB9_10.asm', '6331', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_10.asm', '6335', 'mov ax, word ptr [0xd30]'),
    ('seg_0AB9_10.asm', '6338', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '633C', 'mov al, byte ptr [0xd0b8]'),
    ('seg_0AB9_10.asm', '633F', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_10.asm', '6342', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_10.asm', '6347', 'mov al, byte ptr [0xd0ba]'),
    ('seg_0AB9_10.asm', '634A', 'mov byte ptr [bp - 4], al'),
    ('seg_0AB9_10.asm', '634D', 'mov byte ptr [0xd0ba], 0'),
    ('seg_0AB9_10.asm', '6352', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_10.asm', '6357', 'jne 0x63b5'),
    ('seg_0AB9_10.asm', '6359', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '635C', 'push es'),
    ('seg_0AB9_10.asm', '635D', 'push di'),
    ('seg_0AB9_10.asm', '635E', 'push cs'),
    ('seg_0AB9_10.asm', '635F', 'call 0x72bb'),
    ('seg_0AB9_10.asm', '6362', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_10.asm', '6367', 'jmp 0x636c'),
    ('seg_0AB9_10.asm', '6369', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_10.asm', '636C', 'call 0x79ed'),
    ('seg_0AB9_10.asm', '636F', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_10.asm', '6373', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_10.asm', '6377', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '6379', 'push ax'),
    ('seg_0AB9_10.asm', '637A', 'call far 1998:00D6'),
    ('seg_0AB9_10.asm', '637F', 'call far 24BC:0C58'),
    ('seg_0AB9_10.asm', '6384', 'or al, al'),
    ('seg_0AB9_10.asm', '6386', 'je 0x638d'),
    ('seg_0AB9_10.asm', '6388', 'call far 232A:099B'),
    ('seg_0AB9_10.asm', '638D', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_10.asm', '6391', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '6395', 'push ds'),
    ('seg_0AB9_10.asm', '6396', 'push di'),
    ('seg_0AB9_10.asm', '6397', 'push cs'),
    ('seg_0AB9_10.asm', '6398', 'call 0x6e28'),
    ('seg_0AB9_10.asm', '639B', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_10.asm', '639F', 'jne 0x6369'),
    ('seg_0AB9_10.asm', '63A1', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '63A4', 'push es'),
    ('seg_0AB9_10.asm', '63A5', 'push di'),
    ('seg_0AB9_10.asm', '63A6', 'push cs'),
    ('seg_0AB9_10.asm', '63A7', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '63AA', 'or al, al'),
    ('seg_0AB9_10.asm', '63AC', 'jne 0x63b5'),
    ('seg_0AB9_10.asm', '63AE', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_10.asm', '63B3', 'je 0x6359'),
    ('seg_0AB9_10.asm', '63B5', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '63B8', 'mov byte ptr [0xd0ba], al'),
    ('seg_0AB9_10.asm', '63BB', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_10.asm', '63BE', 'mov byte ptr [0xd0b8], al'),
    ('seg_0AB9_10.asm', '63C1', 'mov ax, word ptr [0xd2e]'),
    ('seg_0AB9_10.asm', '63C4', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '63C7', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_10.asm', '63CA', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_10.asm', '63CF', 'jne 0x63d7'),
    ('seg_0AB9_10.asm', '63D1', 'push es'),
    ('seg_0AB9_10.asm', '63D2', 'push di'),
    ('seg_0AB9_10.asm', '63D3', 'push cs'),
    ('seg_0AB9_10.asm', '63D4', 'call 0x6e28'),
    ('seg_0AB9_10.asm', '63D7', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '63DA', 'mov byte ptr es:[di + 0x13], 0'),
    ('seg_0AB9_10.asm', '63DF', 'leave'),
    ('seg_0AB9_10.asm', '63E0', 'ret 2'),
    ('seg_0AB9_11.asm', '63E3', 'enter 4, 0'),
    ('seg_0AB9_11.asm', '63E7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '63EA', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_11.asm', '63EF', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_11.asm', '63F3', 'add di, ax'),
    ('seg_0AB9_11.asm', '63F5', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_11.asm', '63F8', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_11.asm', '63FB', 'push 0x32'),
    ('seg_0AB9_11.asm', '63FD', 'call 0x1de2'),
    ('seg_0AB9_11.asm', '6400', 'push 0xefe'),
    ('seg_0AB9_11.asm', '6403', 'push word ptr [0xcf3c]'),
    ('seg_0AB9_11.asm', '6407', 'mov di, 0xcf56'),
    ('seg_0AB9_11.asm', '640A', 'push ds'),
    ('seg_0AB9_11.asm', '640B', 'push di'),
    ('seg_0AB9_11.asm', '640C', 'call far 1998:09A3'),
    ('seg_0AB9_11.asm', '6411', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_11.asm', '6415', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_11.asm', '6419', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '641B', 'imul ax, ax, 0x28'),
    ('seg_0AB9_11.asm', '641E', 'push ax'),
    ('seg_0AB9_11.asm', '641F', 'call far 1998:00D6'),
    ('seg_0AB9_11.asm', '6424', 'mov di, 0xcf56'),
    ('seg_0AB9_11.asm', '6427', 'push ds'),
    ('seg_0AB9_11.asm', '6428', 'push di'),
    ('seg_0AB9_11.asm', '6429', 'call far 1998:093F'),
    ('seg_0AB9_11.asm', '642E', 'push 5'),
    ('seg_0AB9_11.asm', '6430', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6433', 'add di, 0xb'),
    ('seg_0AB9_11.asm', '6437', 'push es'),
    ('seg_0AB9_11.asm', '6438', 'push di'),
    ('seg_0AB9_11.asm', '6439', 'call far 232A:00D5'),
    ('seg_0AB9_11.asm', '643E', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6441', 'push es'),
    ('seg_0AB9_11.asm', '6442', 'push di'),
    ('seg_0AB9_11.asm', '6443', 'push cs'),
    ('seg_0AB9_11.asm', '6444', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '6447', 'cwde'),
    ('seg_0AB9_11.asm', '6448', 'imul di, ax, 0xa'),
    ('seg_0AB9_11.asm', '644B', 'inc byte ptr [di - 0x2f27]'),
    ('seg_0AB9_11.asm', '644F', 'cmp word ptr [0xd0b4], 5'),
    ('seg_0AB9_11.asm', '6454', 'jae 0x645a'),
    ('seg_0AB9_11.asm', '6456', 'inc word ptr [0xd0b4]'),
    ('seg_0AB9_11.asm', '645A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '645D', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '6461', 'shl ax, 3'),
    ('seg_0AB9_11.asm', '6464', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_11.asm', '6468', 'add di, ax'),
    ('seg_0AB9_11.asm', '646A', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_11.asm', '646D', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '646F', 'push ax'),
    ('seg_0AB9_11.asm', '6470', 'call far 1B55:0E7A'),
    ('seg_0AB9_11.asm', '6475', 'or al, al'),
    ('seg_0AB9_11.asm', '6477', 'jne 0x6485'),
    ('seg_0AB9_11.asm', '6479', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '647C', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '6480', 'call far 1B55:53C6'),
    ('seg_0AB9_11.asm', '6485', 'leave'),
    ('seg_0AB9_11.asm', '6486', 'retf 4'),
    ('seg_0AB9_11.asm', '6489', 'enter 0xa, 0'),
    ('seg_0AB9_11.asm', '648D', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '6490', 'cwde'),
    ('seg_0AB9_11.asm', '6491', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6493', 'shl di, 1'),
    ('seg_0AB9_11.asm', '6495', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_11.asm', '6499', 'call far 1B55:0E7A'),
    ('seg_0AB9_11.asm', '649E', 'or al, al'),
    ('seg_0AB9_11.asm', '64A0', 'je 0x64cd'),
    ('seg_0AB9_11.asm', '64A2', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '64A5', 'cwde'),
    ('seg_0AB9_11.asm', '64A6', 'imul di, ax, 0xa'),
    ('seg_0AB9_11.asm', '64A9', 'mov al, byte ptr [di - 0x2f26]'),
    ('seg_0AB9_11.asm', '64AD', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '64AF', 'mov dx, ax'),
    ('seg_0AB9_11.asm', '64B1', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '64B4', 'cwde'),
    ('seg_0AB9_11.asm', '64B5', 'imul di, ax, 0xa'),
    ('seg_0AB9_11.asm', '64B8', 'mov al, byte ptr [di - 0x2f25]'),
    ('seg_0AB9_11.asm', '64BC', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '64BE', 'add ax, dx'),
    ('seg_0AB9_11.asm', '64C0', 'cmp ax, 3'),
    ('seg_0AB9_11.asm', '64C3', 'mov al, 0'),
    ('seg_0AB9_11.asm', '64C5', 'jge 0x64c8'),
    ('seg_0AB9_11.asm', '64C7', 'inc ax'),
    ('seg_0AB9_11.asm', '64C8', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_11.asm', '64CB', 'jmp 0x6542'),
    ('seg_0AB9_11.asm', '64CD', 'xor ax, ax'),
    ('seg_0AB9_11.asm', '64CF', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_11.asm', '64D2', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_11.asm', '64D7', 'jmp 0x64dc'),
    ('seg_0AB9_11.asm', '64D9', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '64DC', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '64DF', 'cwde'),
    ('seg_0AB9_11.asm', '64E0', 'mov di, ax'),
    ('seg_0AB9_11.asm', '64E2', 'shl di, 1'),
    ('seg_0AB9_11.asm', '64E4', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_11.asm', '64E9', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_11.asm', '64ED', 'add di, ax'),
    ('seg_0AB9_11.asm', '64EF', 'add di, 0xffc2'),
    ('seg_0AB9_11.asm', '64F3', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '64F6', 'shl ax, 1'),
    ('seg_0AB9_11.asm', '64F8', 'add di, ax'),
    ('seg_0AB9_11.asm', '64FA', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_11.asm', '64FE', 'call far 1B55:4F89'),
    ('seg_0AB9_11.asm', '6503', 'or al, al'),
    ('seg_0AB9_11.asm', '6505', 'jne 0x650a'),
    ('seg_0AB9_11.asm', '6507', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_11.asm', '650A', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_0AB9_11.asm', '650E', 'jne 0x64d9'),
    ('seg_0AB9_11.asm', '6510', 'cmp word ptr [bp - 6], 0xb'),
    ('seg_0AB9_11.asm', '6514', 'jbe 0x6539'),
    ('seg_0AB9_11.asm', '6516', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '6519', 'cwde'),
    ('seg_0AB9_11.asm', '651A', 'imul di, ax, 0xa'),
    ('seg_0AB9_11.asm', '651D', 'mov al, byte ptr [di - 0x2f26]'),
    ('seg_0AB9_11.asm', '6521', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6523', 'mov dx, ax'),
    ('seg_0AB9_11.asm', '6525', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '6528', 'cwde'),
    ('seg_0AB9_11.asm', '6529', 'imul di, ax, 0xa'),
    ('seg_0AB9_11.asm', '652C', 'mov al, byte ptr [di - 0x2f25]'),
    ('seg_0AB9_11.asm', '6530', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6532', 'add ax, dx'),
    ('seg_0AB9_11.asm', '6534', 'cmp ax, 3'),
    ('seg_0AB9_11.asm', '6537', 'jl 0x653d'),
    ('seg_0AB9_11.asm', '6539', 'mov al, 0'),
    ('seg_0AB9_11.asm', '653B', 'jmp 0x653f'),
    ('seg_0AB9_11.asm', '653D', 'mov al, 1'),
    ('seg_0AB9_11.asm', '653F', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_11.asm', '6542', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_11.asm', '6545', 'leave'),
    ('seg_0AB9_11.asm', '6546', 'ret 2'),
    ('seg_0AB9_11.asm', '6549', 'enter 4, 0'),
    ('seg_0AB9_11.asm', '654D', 'imul ax, word ptr [bp + 4], 0xf'),
    ('seg_0AB9_11.asm', '6551', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_11.asm', '6555', 'add di, ax'),
    ('seg_0AB9_11.asm', '6557', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_11.asm', '655A', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_11.asm', '655D', 'push 6'),
    ('seg_0AB9_11.asm', '655F', 'add di, 0xb'),
    ('seg_0AB9_11.asm', '6563', 'push es'),
    ('seg_0AB9_11.asm', '6564', 'push di'),
    ('seg_0AB9_11.asm', '6565', 'call far 232A:00D5'),
    ('seg_0AB9_11.asm', '656A', 'push 5'),
    ('seg_0AB9_11.asm', '656C', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '656F', 'add di, 0xb'),
    ('seg_0AB9_11.asm', '6573', 'push es'),
    ('seg_0AB9_11.asm', '6574', 'push di'),
    ('seg_0AB9_11.asm', '6575', 'call far 232A:00F8'),
    ('seg_0AB9_11.asm', '657A', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '657D', 'cwde'),
    ('seg_0AB9_11.asm', '657E', 'imul di, ax, 0xa'),
    ('seg_0AB9_11.asm', '6581', 'inc byte ptr [di - 0x2f26]'),
    ('seg_0AB9_11.asm', '6585', 'leave'),
    ('seg_0AB9_11.asm', '6586', 'ret 4'),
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


CALL_SITES = {'6305': (r'call 0x(?:ffff)?6305\b', [('seg_0AB9_11.asm', '65E3'), ('seg_0AB9_11.asm', '688F')]),
              '6489': (r'call 0x(?:ffff)?6489\b', [('seg_0AB9_11.asm', '65A5'), ('seg_0AB9_11.asm', '6864')]),
              '6549': (r'call 0x(?:ffff)?6549\b', [('seg_0AB9_11.asm', '65D6')]),
              '63E3': (r'call 0x(?:ffff)?63e3\b', [('seg_0AB9_11.asm', '6A09')])}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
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
KINDS = ('fire', 'may_lose', 'swap_flags', 'remove')
ENTRY = 0xCCEF


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(kind, rng):
    humans = (rng.choice([3, 5, 9]), rng.choice([4, 6, 9]))
    clubs = {}
    for c in (3, 4, 5, 6, 9):
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = (rng.randrange(1, 40) | rng.choice([0, 0, 0x100, 0x200])).to_bytes(2, 'little')
        clubs[c] = bytes(rec)
    p8 = {k: bytes([rng.choice([3, 4, 5, 6, 9]), 20, 0, 0, 0, 0, 0, 0]) for k in range(0, 41)}
    p15 = {k: bytes(rng.randrange(256) for _ in range(15)) for k in range(0, 41)}
    index = rng.randrange(1, 23)
    entry = bytearray(rng.randrange(256) for _ in range(0x19))
    entry[0xE:0x10] = rng.randrange(1, 40).to_bytes(2, 'little')
    if rng.random() < 0.3:
        entry[0:2] = DATA[0xD2E:0xD30]                          # an entry already in place
    ds = {ENTRY + 0x19 * index: bytes(entry), 0xDCBA: bytes(humans), 0xD6E4: bytes([rng.choice([3, 4, 5, 6, 9]), 0, rng.choice([3, 4, 5, 6, 9]), 0]),
          0xD0B4: bytes([rng.randrange(8), rng.choice([0, 0, 1])]), 0xCF3C: bytes([rng.randrange(256), rng.randrange(256)]), 0xD0D9: bytes(rng.randrange(256) for _ in range(30)), 0xD0B8: bytes([rng.randrange(256), 0, rng.randrange(256)]),
          0xD074: bytes([rng.choice([0, 0, 1, 2])]), 0xCF53: bytes([rng.randrange(256)]), 0xD30: bytes([rng.randrange(256), rng.randrange(256)])}
    if rng.random() < 0.5:
        ds[0xD0DA] = bytes([rng.randrange(3), rng.randrange(3)]) + bytes(8) + bytes([rng.randrange(3), rng.randrange(3)])
    game = bytes(rng.randrange(256) for _ in range(0x40))
    state = {'p8': p8, 'p15': p15, 'clubs': clubs, 'game': game, 'ds': ds}
    side = rng.choice([0, 1])
    values = {'side': [rng.choice([0, 1, 255, 254])], 'available': [rng.choice([0, 0, 0, 1, 2, 0x100]) for _ in range(20)],
              'poll': [rng.choice([0, 0, 1, 0x100]) for _ in range(22 * 6)], 'finished': [rng.choice([0, 1, 0x100]) for _ in range(5)] + [1]}
    pid = rng.randrange(0, 41)
    return kind, state, {'index': index, 'side': side, 'pid': pid}, values


def run_machine(kind, state, args, values):
    v = {k: list(x) for k, x in values.items()}
    if kind == 'fire':
        return ORACLE.fire(args['index'], state, v)
    if kind == 'may_lose':
        return ORACLE.may_lose(args['side'], state, v)
    if kind == 'swap_flags':
        return ORACLE.swap_flags(args['pid'], args['side'], state, v)
    return ORACLE.remove(args['index'], state, v)


def run_model(kind, state, args, values, model=MODEL):
    v = {k: list(x) for k, x in values.items()}
    data = image(state)
    if kind == 'fire':
        return model.fire(state, data, args['index'], v)
    if kind == 'may_lose':
        return model.may_lose(state, data, args['side'], v)
    if kind == 'swap_flags':
        return model.swap_flags(state, data, args['pid'], args['side'])
    return model.remove(state, data, args['index'], v)


def machine_events(events):
    """The stubbed calls as the model reports them: a pointer argument is dropped."""
    out = []
    for name, w in events:
        if name == 'event':
            out.append((name, (w[0],)))
        elif name == 'sound':
            out.append((name, (w[2], w[3])))                # 09A3(far DS:CF56, then DS:CF3C and 0x0EFE)
        elif name == 'wait':
            out.append((name, (w[0],)))
        elif name == 'raise' or name == 'available':
            out.append((name, (w[0],)))
        else:
            out.append((name, ()))
    return out


def problems_of(kind, state, args, values, model=MODEL, label=''):
    out = run_machine(kind, state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        got = run_model(kind, state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    events = got[0]
    if machine_events(out['events']) != [(n, w if n in ('event', 'wait', 'raise', 'available', 'sound') else ()) for n, w in events]:
        problems.append(f'{label}: events {machine_events(out["events"])} != model {events}')
    if kind == 'may_lose':
        if out['ax'] & 0xFF != got[1]:
            problems.append(f'{label}: the answer is {out["ax"] & 0xFF}, the model says {got[1]}')
        return problems
    mem = got[1]
    lo, hi = MASK
    a, b = out['ds'], mem
    bad = [at for at in range(0x10000) if not lo <= at < hi and a[at] != b[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    if kind in ('fire', 'swap_flags'):
        for k, rec in got[2].items():
            if out['p15'][15 * k:15 * k + 15] != rec:
                problems.append(f'{label}: p15[{k}] is {out["p15"][15 * k:15 * k + 15].hex()}, the model says {rec.hex()}')
        changed = {k for k in state['p15'] if out['p15'][15 * k:15 * k + 15] != state['p15'][k]}
        if changed - set(got[2]):
            problems.append(f'{label}: p15 records {sorted(changed - set(got[2]))} changed but the model leaves them')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(kind, random.Random(seed * 7919 + i * 4 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, args, values) in enumerate(cases):
        problems += problems_of(kind, state, args, values, model, f'case {n} ({kind})')
    return problems


def named(kind, **kw):
    """A hand-made state: the entry 5 of player 7, the club byte of player 7 as `club`, the humans 3 and 4."""
    rng = random.Random(1)
    _, state, args, values = case(kind, rng)
    ds, p8 = state['ds'], state['p8']
    ds[0xDCBA] = bytes([3, 4])
    ds[0xD074] = bytes([kw.get('quick', 0)])
    ds[0xD6E4] = bytes([kw.get('club0', 5), 0, kw.get('club1', 4), 0])
    ds[0xD0B4] = bytes([kw.get('d0b4', 0), 0])
    ds[0xD0D9] = bytes(30)
    ds[0xD0DA] = bytes([kw.get('taken', 0), kw.get('taken2', 0)]) + bytes(8) + bytes([kw.get('taken_b', 0), 0])
    entry = bytearray(0x19)
    entry[0xE:0x10] = (7).to_bytes(2, 'little')
    entry[0:2] = bytes(DATA[0xD2E:0xD30]) if kw.get('inplace') else (0x1234).to_bytes(2, 'little')
    ds[ENTRY + 0x19 * 5] = bytes(entry)
    ds.pop(ENTRY + 0x19 * args['index'], None)
    ds[ENTRY + 0x19 * 5] = bytes(entry)
    p8[7] = bytes([kw.get('club', 5), 20, 0, 0, 0, 0, 0, 0])
    state['p15'][7] = bytes(15)
    club = kw.get('club0', 5)
    rec = bytearray(62)
    for i in range(20):
        rec[2 * i] = i + 1
    state['clubs'][club] = bytes(rec)
    values['available'] = [kw.get('avail', 0) if i < kw.get('n_avail', 20) else 1 for i in range(20)]
    values['side'] = [kw.get('side', 0)]
    values['poll'] = [kw.get('poll', 0)] * 200
    values['finished'] = [kw.get('finished', 1)] * 5
    return kind, state, {'index': 5, 'side': kw.get('arg_side', 0), 'pid': 7}, values


CLAIMS = [      # (name, kind, the arguments of `named`, the events' names)
    ('a caution on a computer club is shown, counted and the player raised', 'fire', {'club': 5}, ['event', 'sound', 'wait', 'show', 'side', 'raise']),
    ('a caution on a human club is shown and counted but nothing is raised', 'fire', {'club': 3}, ['event', 'sound', 'wait', 'show', 'side']),
    ('a human club may lose a player while fewer than 3 are taken', 'may_lose', {'club0': 3, 'taken': 1, 'taken2': 1}, []),
    ('a human club may not lose one when 3 are taken', 'may_lose', {'club0': 3, 'taken': 2, 'taken2': 1}, []),
    ('a computer club is asked about its 20 players', 'may_lose', {'club0': 5, 'avail': 0}, ['available'] * 20),
    ('the flags of a swapped player are written without a call', 'swap_flags', {}, []),
    ('a scene entry already in place is left alone', 'remove', {'inplace': 1}, []),
    ('a removal in the quick mode draws nothing', 'remove', {'quick': 1}, []),
    ('a removal in the normal mode draws, waits, polls and finishes', 'remove', {'finished': 1}, ['draw'] + ['tick', 'wait', 'poll', 'scene'] * 22 + ['finished', 'scene']),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, names in CLAIMS:
        kind, state, args, values = named(kind, **kw)
        out = run_machine(kind, state, args, values)
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events = run_model(kind, state, args, values, model)[0]
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += problems_of(kind, state, args, values, model, name)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 4 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    counts = {k: 0 for k in KINDS}
    for kind, *_ in cases:
        counts[kind] += 1
    return {'schema': 'effects/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': counts,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T359 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T359 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code {rec["cases"]}, {len(CLAIMS)} named claims, the record')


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
