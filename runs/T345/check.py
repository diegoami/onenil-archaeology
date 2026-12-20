#!/usr/bin/env python3
"""T345: four leaves of the match engine's lineup and condition code, `0AB9:6489`, `6549`, `67D0`, `6A7A`: the listing they are run from (with the runtime's routines), the rules (`model.py`) and the routines' machine code.

    python3 runs/T345/check.py --check       the listing (digests of the four and of the runtime's `01C2`, `03D9`, `04FA`, `232A:00D5`, `00F8`, every instruction of the four), the rules against the machine code on the named calls,
                                             on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the rows, the screen, the stack)
    python3 runs/T345/check.py --record      write leaves-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't345_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'leaves-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6489'): ('seg_0AB9_11.asm', '32cfb9ffe81c7a05fd00c9ce0274663fde8f75a2b3af5ed42bb5218b6e8a2be1', 83),
    ('0AB9', '6549'): ('seg_0AB9_11.asm', '9a9c8795b7a671f6916de47db1218e6f58541383e8f05421c53dc664278c962a', 24),
    ('0AB9', '67D0'): ('seg_0AB9_11.asm', 'c014a5b7bc7ab1a8e1929c42ede88666278dfb859194b9c3f6545bf1666030b9', 53),
    ('0AB9', '6A7A'): ('seg_0AB9_11.asm', '9ad911f6c1cb79959873e2345a318d3ae461f836e5466cfba4c3a1d13866ef16', 73),
    ('24BC', '01C2'): ('seg_24BC_01.asm', '9546986efc5bf9b8f7debc8f1ba67ffe3343121dbafcafcfe1b2b19eeb76738a', 36),
    ('24BC', '03D9'): ('seg_24BC_01.asm', '41e31facf2186b3870e280f7c1d79191072ae37fe1d337ace0dcc9cc5258255f', 19),
    ('24BC', '04FA'): ('seg_24BC_01.asm', '6d5be79953645419b716ebf2761e211287daa64b5673e1aa4c8985fd1bb48cde', 25),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of the four routines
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
    ('seg_0AB9_11.asm', '67D0', 'enter 4, 0'),
    ('seg_0AB9_11.asm', '67D4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '67D7', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_11.asm', '67DC', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_11.asm', '67E0', 'add di, ax'),
    ('seg_0AB9_11.asm', '67E2', 'mov word ptr [bp - 4], di'),
    ('seg_0AB9_11.asm', '67E5', 'mov word ptr [bp - 2], es'),
    ('seg_0AB9_11.asm', '67E8', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_11.asm', '67EC', 'cwde'),
    ('seg_0AB9_11.asm', '67ED', 'add ax, word ptr [bp + 0xc]'),
    ('seg_0AB9_11.asm', '67F0', 'mov word ptr [bp + 0xc], ax'),
    ('seg_0AB9_11.asm', '67F3', 'lea di, [bp + 0xc]'),
    ('seg_0AB9_11.asm', '67F6', 'push ss'),
    ('seg_0AB9_11.asm', '67F7', 'push di'),
    ('seg_0AB9_11.asm', '67F8', 'push 1'),
    ('seg_0AB9_11.asm', '67FA', 'push 0xff'),
    ('seg_0AB9_11.asm', '67FD', 'call far 24BC:03D9'),
    ('seg_0AB9_11.asm', '6802', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_0AB9_11.asm', '6805', 'les di, ptr [bp - 4]'),
    ('seg_0AB9_11.asm', '6808', 'mov byte ptr es:[di + 6], al'),
    ('seg_0AB9_11.asm', '680C', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_0AB9_11.asm', '6810', 'je 0x6845'),
    ('seg_0AB9_11.asm', '6812', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_11.asm', '6816', 'cwde'),
    ('seg_0AB9_11.asm', '6817', 'cdq'),
    ('seg_0AB9_11.asm', '6818', 'push dx'),
    ('seg_0AB9_11.asm', '6819', 'push ax'),
    ('seg_0AB9_11.asm', '681A', 'push 0'),
    ('seg_0AB9_11.asm', '681C', 'push 0x20'),
    ('seg_0AB9_11.asm', '681E', 'call far 24BC:04FA'),
    ('seg_0AB9_11.asm', '6823', 'push ax'),
    ('seg_0AB9_11.asm', '6824', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6827', 'push es'),
    ('seg_0AB9_11.asm', '6828', 'push di'),
    ('seg_0AB9_11.asm', '6829', 'push cs'),
    ('seg_0AB9_11.asm', '682A', 'call 0x1e9f'),
    ('seg_0AB9_11.asm', '682D', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '682F', 'push ax'),
    ('seg_0AB9_11.asm', '6830', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6833', 'push es'),
    ('seg_0AB9_11.asm', '6834', 'push di'),
    ('seg_0AB9_11.asm', '6835', 'push cs'),
    ('seg_0AB9_11.asm', '6836', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '6839', 'cwde'),
    ('seg_0AB9_11.asm', '683A', 'imul di, ax, 0x14'),
    ('seg_0AB9_11.asm', '683D', 'pop ax'),
    ('seg_0AB9_11.asm', '683E', 'add di, ax'),
    ('seg_0AB9_11.asm', '6840', 'pop ax'),
    ('seg_0AB9_11.asm', '6841', 'mov byte ptr [di - 0x2e69], al'),
    ('seg_0AB9_11.asm', '6845', 'leave'),
    ('seg_0AB9_11.asm', '6846', 'retf 8'),
    ('seg_0AB9_11.asm', '6A7A', 'enter 0xa0, 0'),
    ('seg_0AB9_11.asm', '6A7E', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_11.asm', '6A82', 'add di, 0xf00'),
    ('seg_0AB9_11.asm', '6A86', 'push es'),
    ('seg_0AB9_11.asm', '6A87', 'push di'),
    ('seg_0AB9_11.asm', '6A88', 'lea di, [bp - 0xa0]'),
    ('seg_0AB9_11.asm', '6A8C', 'push ss'),
    ('seg_0AB9_11.asm', '6A8D', 'push di'),
    ('seg_0AB9_11.asm', '6A8E', 'push 0xa0'),
    ('seg_0AB9_11.asm', '6A91', 'call far 24BC:01C2'),
    ('seg_0AB9_11.asm', '6A96', 'cmp byte ptr [bp + 6], 0'),
    ('seg_0AB9_11.asm', '6A9A', 'jne 0x6aad'),
    ('seg_0AB9_11.asm', '6A9C', 'mov di, 0x2e06'),
    ('seg_0AB9_11.asm', '6A9F', 'push ds'),
    ('seg_0AB9_11.asm', '6AA0', 'push di'),
    ('seg_0AB9_11.asm', '6AA1', 'mov di, 0xdd5c'),
    ('seg_0AB9_11.asm', '6AA4', 'push ds'),
    ('seg_0AB9_11.asm', '6AA5', 'push di'),
    ('seg_0AB9_11.asm', '6AA6', 'call far 232A:052F'),
    ('seg_0AB9_11.asm', '6AAB', 'jmp 0x6ad1'),
    ('seg_0AB9_11.asm', '6AAD', 'mov di, 0x2e3c'),
    ('seg_0AB9_11.asm', '6AB0', 'push ds'),
    ('seg_0AB9_11.asm', '6AB1', 'push di'),
    ('seg_0AB9_11.asm', '6AB2', 'mov di, 0xdd5c'),
    ('seg_0AB9_11.asm', '6AB5', 'push ds'),
    ('seg_0AB9_11.asm', '6AB6', 'push di'),
    ('seg_0AB9_11.asm', '6AB7', 'call far 232A:052F'),
    ('seg_0AB9_11.asm', '6ABC', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_11.asm', '6ABF', 'cwde'),
    ('seg_0AB9_11.asm', '6AC0', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6AC2', 'shl di, 1'),
    ('seg_0AB9_11.asm', '6AC4', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_11.asm', '6AC8', 'push 0x19'),
    ('seg_0AB9_11.asm', '6ACA', 'push 1'),
    ('seg_0AB9_11.asm', '6ACC', 'call far 1B55:0EE3'),
    ('seg_0AB9_11.asm', '6AD1', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_11.asm', '6AD5', 'add di, 0xf00'),
    ('seg_0AB9_11.asm', '6AD9', 'push es'),
    ('seg_0AB9_11.asm', '6ADA', 'push di'),
    ('seg_0AB9_11.asm', '6ADB', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_11.asm', '6ADF', 'add di, 0xf00'),
    ('seg_0AB9_11.asm', '6AE3', 'push es'),
    ('seg_0AB9_11.asm', '6AE4', 'push di'),
    ('seg_0AB9_11.asm', '6AE5', 'push 0xa0'),
    ('seg_0AB9_11.asm', '6AE8', 'call far 24BC:01C2'),
    ('seg_0AB9_11.asm', '6AED', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6AF0', 'cwde'),
    ('seg_0AB9_11.asm', '6AF1', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6AF3', 'shl di, 1'),
    ('seg_0AB9_11.asm', '6AF5', 'push word ptr [di + 0xb14]'),
    ('seg_0AB9_11.asm', '6AF9', 'call far 24BC:19A6'),
    ('seg_0AB9_11.asm', '6AFE', 'call far 24BC:0C58'),
    ('seg_0AB9_11.asm', '6B03', 'or al, al'),
    ('seg_0AB9_11.asm', '6B05', 'je 0x6b0e'),
    ('seg_0AB9_11.asm', '6B07', 'call far 232A:099B'),
    ('seg_0AB9_11.asm', '6B0C', 'jmp 0x6b13'),
    ('seg_0AB9_11.asm', '6B0E', 'mov byte ptr [0xde8a], 1'),
    ('seg_0AB9_11.asm', '6B13', 'lea di, [bp - 0xa0]'),
    ('seg_0AB9_11.asm', '6B17', 'push ss'),
    ('seg_0AB9_11.asm', '6B18', 'push di'),
    ('seg_0AB9_11.asm', '6B19', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_11.asm', '6B1D', 'add di, 0xf00'),
    ('seg_0AB9_11.asm', '6B21', 'push es'),
    ('seg_0AB9_11.asm', '6B22', 'push di'),
    ('seg_0AB9_11.asm', '6B23', 'push 0xa0'),
    ('seg_0AB9_11.asm', '6B26', 'call far 24BC:01C2'),
    ('seg_0AB9_11.asm', '6B2B', 'leave'),
    ('seg_0AB9_11.asm', '6B2C', 'ret 4'),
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
VALUE = ('6489',)                                     # the routines that return a byte (the high byte of AX is stale)


def machine(name, args, ds, rows15, teams, rec, scr_a, scr_b, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, rows15, teams, rec, scr_a, scr_b, script)


def compare(name, args, ds, rows15, teams, rec, scr_a, scr_b, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the data segment, the rows, the screen, the stack."""
    want = machine(name, args, ds, rows15, teams, rec, scr_a, scr_b, script)
    try:
        value, calls, d2, r2, a2 = model.rule(name, list(args), ds, rows15, teams, rec, scr_a, scr_b, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    got_value = want['ax'] & 0xFF if name in VALUE else None
    if got_value != value or want['calls'] != calls or want['ds'] != d2 or want['rows15'] != r2 or want['scr_a'] != a2 or not want['balanced']:
        return (f'{name}{args}: the routine gives {got_value} calls {want["calls"]}, the rule {value} calls {calls}; data segment {want["ds"] == d2} rows {want["rows15"] == r2} '
                f'screen {want["scr_a"] == a2} stack {want["balanced"]}')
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

WORDS = [0, 1, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F]          # answers with a stale high byte
BYTES = [0, 1, 2, 5, 0x7F, 0x80, 0xFF]


def case(name, args=(), put=None, rows15=None, teams=None, rec=None, scr_a=None, scr_b=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, tuple(args), bytes(ds), bytes(rows15 or b'').ljust(ORACLE.ROWS15_SIZE, b'\0'), bytes(teams or b'').ljust(ORACLE.TEAMS_SIZE, b'\0'), bytes(rec or b'').ljust(ORACLE.REC_SIZE, b'\0'), \
        bytes(scr_a or b'').ljust(ORACLE.SCR_SIZE, b'\0'), bytes(scr_b or b'').ljust(ORACLE.SCR_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    put = {}
    for at in range(0xD0D0, 0xD110):
        put[at] = rng.choice([0, 1, 2, 3, 5, rng.randrange(256)])
    for s in range(-3, 4):
        word(put, 0xD6E4 + 2 * s, rng.choice([1, 2, 3, 4, 0x20]))
        word(put, 0xB14 + 2 * s, rng.randrange(0x10000))
    for at in range(0xD150, 0xD1E0):
        put[at] = rng.randrange(256)
    put[0xDE8A] = rng.choice([0, 7])
    rows15 = bytes(rng.randrange(256) for _ in range(ORACLE.ROWS15_SIZE))
    teams = bytes(rng.choice([0, 1, 2, 7, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.TEAMS_SIZE))
    rec = bytearray(rng.randrange(256) for _ in range(ORACLE.REC_SIZE))
    owner = rng.choice([0, 1, 2, 0x10, 0x100, 0x3FF, rng.randrange(0x400)])
    rec[0xE], rec[0xF] = owner & 0xFF, owner >> 8
    scr_a = bytes(rng.randrange(256) for _ in range(ORACLE.SCR_SIZE))
    scr_b = bytes(rng.randrange(256) for _ in range(ORACLE.SCR_SIZE))
    script = {'0E7A': [rng.choice(WORDS)], '4F89': [rng.choice(WORDS) if rng.random() < 0.4 else 0 for _ in range(rng.choice([0, 7, 20]))], '1E9F': [rng.choice(WORDS)], '1CBB': [rng.choice(WORDS)],
              '0C58': [rng.choice(WORDS)] if rng.random() < 0.7 else []}
    if rng.random() < 0.3:
        script['0E7A'] = []
        script['1E9F'] = []
        script['1CBB'] = []
    if name == '6489':
        args = (rng.choice([0, 1, 2, 3, 0xFF, 0xFE, 0xFD, 0x101, 0x1FF, 0x2FD]),)
    elif name == '6549':
        args = (rng.choice([0, 1, 2, 0xFF, 0x1FF, 0x80]), rng.choice([0, 1, 5, 0x100, 0x3FF, rng.randrange(0x400)]))
    elif name == '67D0':
        args = (rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF, 0xFFFB, 0xFF80, rng.randrange(0x10000)]), rng.choice([0, 1, 0x100, 0x101]))
    else:
        args = (rng.choice([0, 1, 0x100, 0x101, 0xFF, 0x80]), rng.choice([0, 1, 2, 3, 0xFF, 0xFE, 0x80]))
    return case(name, args, put, rows15, teams, bytes(rec), scr_a, scr_b, script)


NAMED = []          # (claim, routine, args, ds, rows15, teams, rec, scr_a, scr_b, script)


def named(claim, *c):
    NAMED.append((claim, *c))


COUNTS_LOW = {0xD0DA: 1, 0xD0DB: 1, 0xD0E4: 5, 0xD0E5: 0}
named('6489: a human side (0E7A non-zero): 1 when its two counters add up to less than 3', *case('6489', (0,), put=COUNTS_LOW, script={'0E7A': [1]}))
named('6489: a human side with the counters at 3 or more: 0', *case('6489', (0,), put={0xD0DA: 2, 0xD0DB: 1}, script={'0E7A': [1]}))
named('6489: a side that is not human: the 20 places are asked (4F89), 1 when more than 11 are usable and the counters are low', *case('6489', (0,), put=COUNTS_LOW, script={'0E7A': [0], '4F89': [0] * 20}))
named('6489: ... with 11 usable only: 0', *case('6489', (0,), put=COUNTS_LOW, script={'0E7A': [0], '4F89': [1] * 9 + [0] * 11}))
named('6549: bit 6 - 1 of the status byte is set, bit 5 - 1 cleared, and the side\'s counter raised', *case('6549', (1, 3), rows15=bytes([0xFF] * ORACLE.ROWS15_SIZE)))
named('67D0: the form 6 + 3 stored and capped by the side\'s table when the flag is set (1E9F, 1CBB)', *case('67D0', (3, 1), rec=bytes(14) + bytes([2, 0]), rows15=bytes([0] * 36 + [6] + [0] * 100), script={'1E9F': [4], '1CBB': [1]}))
named('67D0: a form pushed below 1 is clamped to 1', *case('67D0', (0xFFF0, 0), rec=bytes(14) + bytes([0, 0]), rows15=bytes([0] * 6 + [5] + [0] * 100)))
named('67D0: a form pushed above 0xFF is clamped to 0xFF', *case('67D0', (0x7000, 0), rec=bytes(14) + bytes([0, 0]), rows15=bytes([0] * 6 + [5] + [0] * 100)))
named('6A7A: the flag 0: the first text, the screen window shown (19A6), no key waiting: DS:DE8A := 1', *case('6A7A', (0, 2), script={'0C58': [0]}))
named('6A7A: the flag non-zero: the second text and 0EE3(the club of the slot, 0x19, 1); a key waiting: 099B', *case('6A7A', (1, 2), script={'0C58': [1]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(200)]
    for side in (0, 1, 2, 0xFF, 0xFD):
        for total in (0, 1, 2, 3, 4):
            for usable in (10, 11, 12, 13):
                for human in (0, 1):
                    at = 0xD0DA + 10 * (side if side < 128 else side - 256)
                    cases.append(case('6489', (side,), put={at: total // 2, at + 1: total - total // 2}, script={'0E7A': [human], '4F89': [0] * usable + [1] * (20 - usable)}))
    for delta in (0, 1, 0xFE, 0xFF, 0x100, 0x7F, 0x80, 0xFF80, 0xFF00, 0xFFFF, 0x8000, 0x7FFF):
        for form in (0, 1, 0x7F, 0x80, 0xFF):
            for flag in (0, 1):
                cases.append(case('67D0', (delta, flag), rec=bytes(14) + bytes([2, 0]), rows15=bytes([0] * 36 + [form] + [0] * 100), script={'1E9F': [3], '1CBB': [0xFF]}))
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
    for claim, name, args, ds, rows15, teams, rec, scr_a, scr_b, script in NAMED:
        want = machine(name, args, ds, rows15, teams, rec, scr_a, scr_b, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'value': want['ax'] & 0xFF if name in VALUE else None, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']),
                    'rows_changed': changed(rows15, want['rows15']), 'balanced': want['balanced']})
    return {'task': 'T345', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:6489, 6549, 67D0 and 6A7A run as machine code from the listing bytes', 'cases': out}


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
    print(f'T345 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
