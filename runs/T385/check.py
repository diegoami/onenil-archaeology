#!/usr/bin/env python3
"""T385: the match engine's shown-match routine `0AB9:E1F2`: the listing it is run from (with the runtime's fill and block move), the rule (`model.py`) and the routine's machine code.

    python3 runs/T385/check.py --check       the listing (digests of the routine, `24BC:0222` and `26C9:0A12`, every instruction of `E1F2`), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the calls to the stubs with the state at each, the data segment, the three buffers, the stack)
    python3 runs/T385/check.py --record      write shown-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't385_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'shown-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'E1F2'): ('seg_0AB9_21.asm', '63e15893a21fa27aa96ffd8a0c69754e0ce8e9a5c7bdd474139b5d3340b75de1', 250),
    ('24BC', '0222'): ('seg_24BC_01.asm', '96abfad49cd3c2385167b08625ba8989f0a7b7e52afc05caf7a48f8991b88041', 16),
    ('26C9', '0A12'): ('seg_26C9_02.asm', 'f9169e2b5cd5030a089fabfda3b6bef5d17f77b231d807f2b6cc37249ee99d65', 10),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_21.asm', 'E1F2', 'enter 0xc, 0'),
    ('seg_0AB9_21.asm', 'E1F6', 'call far 1998:00BA'),
    ('seg_0AB9_21.asm', 'E1FB', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_21.asm', 'E1FE', 'mov si, ax'),
    ('seg_0AB9_21.asm', 'E200', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'E202', 'add ax, si'),
    ('seg_0AB9_21.asm', 'E204', 'mov dx, ax'),
    ('seg_0AB9_21.asm', 'E206', 'imul ax, word ptr [bp + 6], 0xae'),
    ('seg_0AB9_21.asm', 'E20B', 'les di, ptr [0xd7ca]'),
    ('seg_0AB9_21.asm', 'E20F', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E211', 'add di, dx'),
    ('seg_0AB9_21.asm', 'E213', 'add di, 0xff4f'),
    ('seg_0AB9_21.asm', 'E217', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_21.asm', 'E21A', 'mov word ptr [0xd6e6], ax'),
    ('seg_0AB9_21.asm', 'E21D', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_21.asm', 'E221', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E223', 'mov word ptr [0xd6e4], ax'),
    ('seg_0AB9_21.asm', 'E226', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_21.asm', 'E22A', 'and al, 0xf0'),
    ('seg_0AB9_21.asm', 'E22C', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E22E', 'shr ax, 4'),
    ('seg_0AB9_21.asm', 'E231', 'cmp ax, 1'),
    ('seg_0AB9_21.asm', 'E234', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'E236', 'jne 0xe239'),
    ('seg_0AB9_21.asm', 'E238', 'inc ax'),
    ('seg_0AB9_21.asm', 'E239', 'mov byte ptr [0xd2a], al'),
    ('seg_0AB9_21.asm', 'E23C', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_21.asm', 'E240', 'and al, 0xf'),
    ('seg_0AB9_21.asm', 'E242', 'cmp al, 1'),
    ('seg_0AB9_21.asm', 'E244', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'E246', 'jne 0xe249'),
    ('seg_0AB9_21.asm', 'E248', 'inc ax'),
    ('seg_0AB9_21.asm', 'E249', 'mov byte ptr [0xd29], al'),
    ('seg_0AB9_21.asm', 'E24C', 'call 0x119ca'),
    ('seg_0AB9_21.asm', 'E24F', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'E251', 'mov word ptr [0xd0c4], ax'),
    ('seg_0AB9_21.asm', 'E254', 'mov word ptr [0xd0c6], 0xffff'),
    ('seg_0AB9_21.asm', 'E25A', 'call 0x88da'),
    ('seg_0AB9_21.asm', 'E25D', 'mov di, 0xd148'),
    ('seg_0AB9_21.asm', 'E260', 'push ds'),
    ('seg_0AB9_21.asm', 'E261', 'push di'),
    ('seg_0AB9_21.asm', 'E262', 'push 0x28'),
    ('seg_0AB9_21.asm', 'E264', 'push 0x37'),
    ('seg_0AB9_21.asm', 'E266', 'call far 232A:026C'),
    ('seg_0AB9_21.asm', 'E26B', 'mov di, 0xd198'),
    ('seg_0AB9_21.asm', 'E26E', 'push ds'),
    ('seg_0AB9_21.asm', 'E26F', 'push di'),
    ('seg_0AB9_21.asm', 'E270', 'push 0x28'),
    ('seg_0AB9_21.asm', 'E272', 'push 0'),
    ('seg_0AB9_21.asm', 'E274', 'call far 24BC:0222'),
    ('seg_0AB9_21.asm', 'E279', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_21.asm', 'E27D', 'jmp 0xe282'),
    ('seg_0AB9_21.asm', 'E27F', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E282', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E285', 'cwde'),
    ('seg_0AB9_21.asm', 'E286', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E288', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'E28A', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_21.asm', 'E28E', 'call far 1B55:0E7A'),
    ('seg_0AB9_21.asm', 'E293', 'or al, al'),
    ('seg_0AB9_21.asm', 'E295', 'jne 0xe2bc'),
    ('seg_0AB9_21.asm', 'E297', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E29A', 'cwde'),
    ('seg_0AB9_21.asm', 'E29B', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E29D', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'E29F', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_21.asm', 'E2A3', 'call 0x9cac'),
    ('seg_0AB9_21.asm', 'E2A6', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E2A9', 'cwde'),
    ('seg_0AB9_21.asm', 'E2AA', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E2AC', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'E2AE', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_21.asm', 'E2B2', 'call 0x9ef3'),
    ('seg_0AB9_21.asm', 'E2B5', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E2B8', 'push ax'),
    ('seg_0AB9_21.asm', 'E2B9', 'call 0xa23c'),
    ('seg_0AB9_21.asm', 'E2BC', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_21.asm', 'E2C0', 'jne 0xe27f'),
    ('seg_0AB9_21.asm', 'E2C2', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'E2C4', 'mov word ptr [0xd142], ax'),
    ('seg_0AB9_21.asm', 'E2C7', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'E2C9', 'mov word ptr [0xd0cc], ax'),
    ('seg_0AB9_21.asm', 'E2CC', 'xor ax, ax'),
    ('seg_0AB9_21.asm', 'E2CE', 'mov word ptr [0xd0ce], ax'),
    ('seg_0AB9_21.asm', 'E2D1', 'call 0x86e9'),
    ('seg_0AB9_21.asm', 'E2D4', 'call far 1B55:284E'),
    ('seg_0AB9_21.asm', 'E2D9', 'call 0xda41'),
    ('seg_0AB9_21.asm', 'E2DC', 'mov byte ptr [0xd91], 1'),
    ('seg_0AB9_21.asm', 'E2E1', 'mov di, 0xcf5e'),
    ('seg_0AB9_21.asm', 'E2E4', 'push ds'),
    ('seg_0AB9_21.asm', 'E2E5', 'push di'),
    ('seg_0AB9_21.asm', 'E2E6', 'push 0x14'),
    ('seg_0AB9_21.asm', 'E2E8', 'push 0'),
    ('seg_0AB9_21.asm', 'E2EA', 'call far 24BC:0222'),
    ('seg_0AB9_21.asm', 'E2EF', 'mov byte ptr [0xd1cc], 0'),
    ('seg_0AB9_21.asm', 'E2F4', 'mov byte ptr [0xd074], 0'),
    ('seg_0AB9_21.asm', 'E2F9', 'mov byte ptr [0xd075], 0'),
    ('seg_0AB9_21.asm', 'E2FE', 'push 1'),
    ('seg_0AB9_21.asm', 'E300', 'call 0xd5d6'),
    ('seg_0AB9_21.asm', 'E303', 'les di, ptr [0xd092]'),
    ('seg_0AB9_21.asm', 'E307', 'push es'),
    ('seg_0AB9_21.asm', 'E308', 'push di'),
    ('seg_0AB9_21.asm', 'E309', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_21.asm', 'E30D', 'push es'),
    ('seg_0AB9_21.asm', 'E30E', 'push di'),
    ('seg_0AB9_21.asm', 'E30F', 'push 0xfa0'),
    ('seg_0AB9_21.asm', 'E312', 'call far 26C9:0A12'),
    ('seg_0AB9_21.asm', 'E317', 'les di, ptr [0xd092]'),
    ('seg_0AB9_21.asm', 'E31B', 'push es'),
    ('seg_0AB9_21.asm', 'E31C', 'push di'),
    ('seg_0AB9_21.asm', 'E31D', 'les di, ptr [0xd096]'),
    ('seg_0AB9_21.asm', 'E321', 'push es'),
    ('seg_0AB9_21.asm', 'E322', 'push di'),
    ('seg_0AB9_21.asm', 'E323', 'push 0xfa0'),
    ('seg_0AB9_21.asm', 'E326', 'call far 26C9:0A12'),
    ('seg_0AB9_21.asm', 'E32B', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_21.asm', 'E32F', 'jmp 0xe334'),
    ('seg_0AB9_21.asm', 'E331', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E334', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_21.asm', 'E339', 'jmp 0xe33e'),
    ('seg_0AB9_21.asm', 'E33B', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E33E', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E341', 'cwde'),
    ('seg_0AB9_21.asm', 'E342', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E344', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'E346', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_21.asm', 'E34B', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_21.asm', 'E34F', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E351', 'add di, 0xffc2'),
    ('seg_0AB9_21.asm', 'E355', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_21.asm', 'E358', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_21.asm', 'E35B', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E35E', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'E360', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E362', 'cmp word ptr es:[di - 2], 0'),
    ('seg_0AB9_21.asm', 'E367', 'je 0xe392'),
    ('seg_0AB9_21.asm', 'E369', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E36C', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'E36E', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_21.asm', 'E371', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E373', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_21.asm', 'E378', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_21.asm', 'E37C', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E37E', 'mov cl, byte ptr es:[di + 6]'),
    ('seg_0AB9_21.asm', 'E382', 'mov dx, word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E385', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E388', 'cwde'),
    ('seg_0AB9_21.asm', 'E389', 'imul di, ax, 0x14'),
    ('seg_0AB9_21.asm', 'E38C', 'add di, dx'),
    ('seg_0AB9_21.asm', 'E38E', 'mov byte ptr [di - 0x2e69], cl'),
    ('seg_0AB9_21.asm', 'E392', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_0AB9_21.asm', 'E396', 'jne 0xe33b'),
    ('seg_0AB9_21.asm', 'E398', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E39B', 'cwde'),
    ('seg_0AB9_21.asm', 'E39C', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E39E', 'mov al, byte ptr [di - 0x2920]'),
    ('seg_0AB9_21.asm', 'E3A2', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E3A4', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_21.asm', 'E3A7', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E3AA', 'cwde'),
    ('seg_0AB9_21.asm', 'E3AB', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E3AD', 'shl di, 1'),
    ('seg_0AB9_21.asm', 'E3AF', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_21.asm', 'E3B4', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_21.asm', 'E3B8', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E3BA', 'add di, 0xffc2'),
    ('seg_0AB9_21.asm', 'E3BE', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_21.asm', 'E3C1', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_21.asm', 'E3C4', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_21.asm', 'E3C7', 'add ax, 0xc'),
    ('seg_0AB9_21.asm', 'E3CA', 'dec ax'),
    ('seg_0AB9_21.asm', 'E3CB', 'mov word ptr [bp - 0xc], ax'),
    ('seg_0AB9_21.asm', 'E3CE', 'mov ax, 0xc'),
    ('seg_0AB9_21.asm', 'E3D1', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_21.asm', 'E3D4', 'ja 0xe414'),
    ('seg_0AB9_21.asm', 'E3D6', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_21.asm', 'E3D9', 'jmp 0xe3de'),
    ('seg_0AB9_21.asm', 'E3DB', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E3DE', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E3E1', 'cwde'),
    ('seg_0AB9_21.asm', 'E3E2', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E3E4', 'cmp byte ptr [di - 0x2920], 0'),
    ('seg_0AB9_21.asm', 'E3E9', 'jbe 0xe40c'),
    ('seg_0AB9_21.asm', 'E3EB', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E3EE', 'shl ax, 1'),
    ('seg_0AB9_21.asm', 'E3F0', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_21.asm', 'E3F3', 'add di, ax'),
    ('seg_0AB9_21.asm', 'E3F5', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_21.asm', 'E3F9', 'call far 1B55:4F89'),
    ('seg_0AB9_21.asm', 'E3FE', 'or al, al'),
    ('seg_0AB9_21.asm', 'E400', 'je 0xe40c'),
    ('seg_0AB9_21.asm', 'E402', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_21.asm', 'E405', 'cwde'),
    ('seg_0AB9_21.asm', 'E406', 'mov di, ax'),
    ('seg_0AB9_21.asm', 'E408', 'dec byte ptr [di - 0x2920]'),
    ('seg_0AB9_21.asm', 'E40C', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_21.asm', 'E40F', 'cmp ax, word ptr [bp - 0xc]'),
    ('seg_0AB9_21.asm', 'E412', 'jne 0xe3db'),
    ('seg_0AB9_21.asm', 'E414', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_21.asm', 'E418', 'je 0xe41d'),
    ('seg_0AB9_21.asm', 'E41A', 'jmp 0xe331'),
    ('seg_0AB9_21.asm', 'E41D', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_21.asm', 'E421', 'cmp byte ptr es:[di + 0xf2], 0'),
    ('seg_0AB9_21.asm', 'E427', 'jne 0xe431'),
    ('seg_0AB9_21.asm', 'E429', 'mov byte ptr [0xd0b8], 1'),
    ('seg_0AB9_21.asm', 'E42E', 'call 0xdb68'),
    ('seg_0AB9_21.asm', 'E431', 'push bp'),
    ('seg_0AB9_21.asm', 'E432', 'call 0xe008'),
    ('seg_0AB9_21.asm', 'E435', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_21.asm', 'E439', 'push es'),
    ('seg_0AB9_21.asm', 'E43A', 'push di'),
    ('seg_0AB9_21.asm', 'E43B', 'les di, ptr [0xd096]'),
    ('seg_0AB9_21.asm', 'E43F', 'push es'),
    ('seg_0AB9_21.asm', 'E440', 'push di'),
    ('seg_0AB9_21.asm', 'E441', 'push 0xfa0'),
    ('seg_0AB9_21.asm', 'E444', 'call far 26C9:0A12'),
    ('seg_0AB9_21.asm', 'E449', 'mov al, byte ptr [0xd084]'),
    ('seg_0AB9_21.asm', 'E44C', 'xor ah, ah'),
    ('seg_0AB9_21.asm', 'E44E', 'cmp ax, word ptr [bp + 6]'),
    ('seg_0AB9_21.asm', 'E451', 'mov al, 0'),
    ('seg_0AB9_21.asm', 'E453', 'je 0xe456'),
    ('seg_0AB9_21.asm', 'E455', 'inc ax'),
    ('seg_0AB9_21.asm', 'E456', 'push ax'),
    ('seg_0AB9_21.asm', 'E457', 'push 0'),
    ('seg_0AB9_21.asm', 'E459', 'call far 1998:045C'),
    ('seg_0AB9_21.asm', 'E45E', 'call 0xb570'),
    ('seg_0AB9_21.asm', 'E461', 'call far 1998:0C7A'),
    ('seg_0AB9_21.asm', 'E466', 'mov byte ptr [0xd18], 0'),
    ('seg_0AB9_21.asm', 'E46B', 'mov byte ptr [0xd91], 0'),
    ('seg_0AB9_21.asm', 'E470', 'call far 1998:00CD'),
    ('seg_0AB9_21.asm', 'E475', 'leave'),
    ('seg_0AB9_21.asm', 'E476', 'ret 4'),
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


def machine(name, args, ds, maps, fixtures, rows, players, table, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, maps, fixtures, rows, players, table, script)


def compare(name, args, ds, maps, fixtures, rows, players, table, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the three buffers, the stack."""
    want = machine(name, args, ds, maps, fixtures, rows, players, table, script)
    try:
        calls, d2, m2 = model.rule(name, list(args), ds, maps, fixtures, rows, players, table, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['exhausted']:
        return f'{name}{args}: the script was exhausted (a case the checker should not hold)'
    if want['calls'] != calls or want['ds'] != d2 or want['maps'] != m2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} buffers {want["maps"] == m2} stack {want["balanced"]}'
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

COUNTS, OWNER = 0xD6E0, 0xD084


def case(club=2, week=5, opponent=7, venue=0x01, counts=(0, 0), managed=0, table_byte=1, rows=None, players=None, script=None, put=None, junk=None):
    """A call: the calendar entry of (club, week) gives the opponent and the venue byte; `counts` the two sides' DS:D6E0 bytes; `managed` DS:D084; `rows` {side club: [twenty-and-more words]}."""
    ds = base_ds()
    ds[COUNTS], ds[COUNTS + 1] = counts
    ds[OWNER] = managed
    for at, v in (put or {}).items():
        ds[at] = v
    fixtures = bytearray(junk or bytes(ORACLE.FIX_SIZE))
    entry = club * 0xAE + week * 3 - 0xB1
    fixtures[entry + 1], fixtures[entry + 2] = opponent, venue
    region = bytearray(ORACLE.ROWS_SIZE)
    for owner, words in (rows or {}).items():
        for k, w in enumerate(words):
            at = owner * 0x3E - 0x3E + 2 * k
            region[at:at + 2] = (w & 0xFFFF).to_bytes(2, 'little')
    table = bytearray(ORACLE.TABLE_SIZE)
    table[0xF2] = table_byte
    maps = [bytes(range(256)) * 16, bytes(reversed(range(256))) * 16, bytes([9]) * ORACLE.MAP_SIZE]
    return 'E1F2', (club, week), bytes(ds), maps, bytes(fixtures), bytes(region), bytes(players or bytes(range(256)) * 32), bytes(table), {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    club = rng.choice([1, 2, 3, 6])
    week = rng.choice([1, 2, 5, 30, 58])
    opponent = rng.choice([1, 2, 3, 7, 120, 255])
    venue = rng.choice([0x00, 0x01, 0x10, 0x11, 0x02, 0x12, 0x80, 0x81, 0xF1, 0x1F, rng.randrange(256)])
    counts = (rng.choice([0, 0, 1, 3, 11, 14, 40]), rng.choice([0, 1, 5, 11, 14, 255]))
    rows = {}
    for owner in (opponent, club):
        rows[owner] = [rng.choice([0, 0, 1, 7, 500, rng.randrange(501)]) for _ in range(40)]
    n = 600
    script = {'0E7A': [rng.choice([0, 1, 0x100, 0x101, 0xFF]) for _ in range(2)], '4F89': [rng.choice([0, 0, 1, 0x100, 0x1FF, 0x80]) for _ in range(n)]}
    put = {OWNER: rng.choice([0, club, opponent, 99]), 0x0D91: rng.randrange(256), 0xD0B8: rng.randrange(256), 0x0D18: rng.randrange(256), 0xD1CC: rng.randrange(256), 0xD074: rng.randrange(256), 0xD075: rng.randrange(256),
           0xD0C4: rng.randrange(256), 0xD0C5: rng.randrange(256), 0xD0C6: rng.randrange(256), 0xD0C7: rng.randrange(256), 0xD142: rng.randrange(256), 0xD143: rng.randrange(256),
           0xD0CC: rng.randrange(256), 0xD0CD: rng.randrange(256), 0xD0CE: rng.randrange(256), 0xD0CF: rng.randrange(256)}
    for at in range(0xD198, 0xD1C0):
        put[at] = rng.randrange(256)
    for at in range(0xCF5E, 0xCF72):
        put[at] = rng.randrange(256)
    junk = rng.randbytes(ORACLE.FIX_SIZE)
    players = rng.randbytes(ORACLE.PLAYERS_SIZE)
    return case(club, week, opponent, venue, counts, put[OWNER], rng.choice([0, 1, 0xFF]), rows, players, script, put, junk)


NAMED = []          # (claim, routine, args, ds, maps, fixtures, rows, players, table, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('E1F2: the calendar entry of (club, week) gives the opponent (side 0) and the venue byte; side 1 is the club argument; the low nibble 1 sets DS:0D29, the high nibble 1 sets DS:0D2A',
      *case(club=2, week=5, opponent=7, venue=0x11, script={'0E7A': [1, 1]}))
named('E1F2: a computer side (0E7A zero) is given 9CAC, 9EF3 and A23C(side): the opponent (side 0) and the argument club (side 1) alike; a human side is given none',
      *case(club=3, week=9, opponent=4, venue=0x00, script={'0E7A': [0, 0]}))
named('E1F2: only the second side is a computer side', *case(club=3, week=9, opponent=4, venue=0x02, script={'0E7A': [1, 0]}))
named('E1F2: the flag of 045C is 0 when DS:D084 is the club argument, else 1 (the managed club is the one the screen is for)', *case(club=3, week=9, opponent=4, managed=3, script={'0E7A': [1, 1]}))
named('E1F2: the squad bytes (the 20 words of each side club\'s row, the byte +6 of the 15-byte player record) are written to DS:D198; a side with a count above 0 asks 4F89 for the words 12 on and lowers the count for each non-zero answer',
      *case(club=2, week=5, opponent=3, counts=(3, 2), rows={3: [1, 2, 3, 0, 5] + [0] * 15 + [9] * 20, 2: [4, 6, 8] + [0] * 17 + [1] * 20}, script={'0E7A': [1, 1], '4F89': [1, 0, 1, 1, 0, 0, 0, 1, 1, 1] + [0] * 50}))
named('E1F2: the table byte +0xF2 zero sets DS:D0B8 and calls DB68', *case(table_byte=0, script={'0E7A': [1, 1]}))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [random_case(rng) for _ in range(400)]
    for venue in range(0x00, 0x30):
        cases.append(case(club=2, week=5, opponent=3, venue=venue, script={'0E7A': [venue & 1, 1]}))
    for managed in (0, 2, 3, 4, 0x102 & 0xFF):
        for club in (2, 3):
            cases.append(case(club=club, week=5, opponent=3, managed=managed, script={'0E7A': [0, 1]}))
    for count in (0, 1, 2, 3, 4, 11, 12, 13, 20):
        for side in (0, 1):
            counts = (count, 0) if side == 0 else (0, count)
            cases.append(case(club=2, week=5, opponent=3, counts=counts, rows={3: [k % 5 for k in range(60)], 2: [(k * 3) % 7 for k in range(60)]},
                              script={'0E7A': [1, 1], '4F89': [1 if k % 2 == 0 else 0 for k in range(40)] + [1] * 40}))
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
    for claim, name, args, ds, maps, fixtures, rows, players, table, script in NAMED:
        want = machine(name, args, ds, maps, fixtures, rows, players, table, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']),
                    'buffers_changed': [changed(a, b) for a, b in zip(maps, want['maps'])], 'balanced': want['balanced']})
    return {'task': 'T385', 'what': 'the calls to the stubs (with the state at each) and the bytes written by the routine 0AB9:E1F2 run as machine code from the listing bytes', 'cases': out}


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
        print('FAIL', p[:600])
    if problems:
        return 1
    print(f'T385 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
