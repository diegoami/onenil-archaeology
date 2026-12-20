#!/usr/bin/env python3
"""T351: the substitution routine `0AB9:A94B(flag, side, index, list)` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and the routine's own machine code run by
Unicorn (`swap_oracle.py`) with what is another routine's stubbed (the fill and the swap of the runtime run for real).

    python3 runs/T351/check.py --check       the listing (digests, every cited instruction, the call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T351/check.py --record      write substitute-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't343_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('swap_oracle')
MODEL = _load('model')
RECORD = HERE / 'substitute-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'A94B'): ('seg_0AB9_16.asm', 'c5537e82516bc6e99bd052147f26bd8ac5fefdbdfaa8e1a69191a86949423d34', 249),
    ('24BC', '0203'): ('seg_24BC_01.asm', '1dcdffc96c9558704fe1a9a668a38237d25b99bb6ebbceda6302bec7cd5063da', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of A94B
    ('seg_0AB9_16.asm', 'A94B', 'enter 8, 0'),
    ('seg_0AB9_16.asm', 'A94F', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_16.asm', 'A954', 'je 0xa97b'),
    ('seg_0AB9_16.asm', 'A956', 'imul di, word ptr [bp + 8], 0x19'),
    ('seg_0AB9_16.asm', 'A95A', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'A95E', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'A961', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'A965', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A967', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_16.asm', 'A96C', 'jne 0xa97b'),
    ('seg_0AB9_16.asm', 'A96E', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A971', 'cwde'),
    ('seg_0AB9_16.asm', 'A972', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A974', 'cmp byte ptr [di - 0x2922], 0'),
    ('seg_0AB9_16.asm', 'A979', 'je 0xa97f'),
    ('seg_0AB9_16.asm', 'A97B', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A97D', 'jmp 0xa981'),
    ('seg_0AB9_16.asm', 'A97F', 'mov al, 1'),
    ('seg_0AB9_16.asm', 'A981', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_16.asm', 'A984', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_16.asm', 'A987', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A989', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'A98B', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A98E', 'cwde'),
    ('seg_0AB9_16.asm', 'A98F', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A991', 'mov al, byte ptr [di - 0x2920]'),
    ('seg_0AB9_16.asm', 'A995', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A997', 'add ax, dx'),
    ('seg_0AB9_16.asm', 'A999', 'or ax, ax'),
    ('seg_0AB9_16.asm', 'A99B', 'jne 0xa9d7'),
    ('seg_0AB9_16.asm', 'A99D', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A9A0', 'cwde'),
    ('seg_0AB9_16.asm', 'A9A1', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A9A3', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_16.asm', 'A9A7', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A9A9', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'A9AB', 'mov ax, word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'A9AE', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'A9B0', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A9B2', 'les di, ptr [bp + 0xa]'),
    ('seg_0AB9_16.asm', 'A9B5', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A9B7', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_16.asm', 'A9BC', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_16.asm', 'A9C0', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A9C2', 'cmp byte ptr es:[di + 8], 1'),
    ('seg_0AB9_16.asm', 'A9C7', 'jge 0xa9d7'),
    ('seg_0AB9_16.asm', 'A9C9', 'les di, ptr [bp + 0xa]'),
    ('seg_0AB9_16.asm', 'A9CC', 'push es'),
    ('seg_0AB9_16.asm', 'A9CD', 'push di'),
    ('seg_0AB9_16.asm', 'A9CE', 'push word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'A9D1', 'call 0xa837'),
    ('seg_0AB9_16.asm', 'A9D4', 'jmp 0xabb2'),
    ('seg_0AB9_16.asm', 'A9D7', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_16.asm', 'A9DA', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A9DC', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'A9DE', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A9E1', 'cwde'),
    ('seg_0AB9_16.asm', 'A9E2', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A9E4', 'mov al, byte ptr [di - 0x2920]'),
    ('seg_0AB9_16.asm', 'A9E8', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A9EA', 'add ax, dx'),
    ('seg_0AB9_16.asm', 'A9EC', 'or ax, ax'),
    ('seg_0AB9_16.asm', 'A9EE', 'jg 0xa9f3'),
    ('seg_0AB9_16.asm', 'A9F0', 'jmp 0xabb2'),
    ('seg_0AB9_16.asm', 'A9F3', 'mov di, 0xd076'),
    ('seg_0AB9_16.asm', 'A9F6', 'push ds'),
    ('seg_0AB9_16.asm', 'A9F7', 'push di'),
    ('seg_0AB9_16.asm', 'A9F8', 'push 0xe'),
    ('seg_0AB9_16.asm', 'A9FA', 'push 0'),
    ('seg_0AB9_16.asm', 'A9FC', 'call far 24BC:0222'),
    ('seg_0AB9_16.asm', 'AA01', 'push bp'),
    ('seg_0AB9_16.asm', 'AA02', 'call 0xa8a0'),
    ('seg_0AB9_16.asm', 'AA05', 'imul di, word ptr [bp + 8], 0x19'),
    ('seg_0AB9_16.asm', 'AA09', 'push word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'AA0D', 'les di, ptr [bp + 0xa]'),
    ('seg_0AB9_16.asm', 'AA10', 'push es'),
    ('seg_0AB9_16.asm', 'AA11', 'push di'),
    ('seg_0AB9_16.asm', 'AA12', 'push cs'),
    ('seg_0AB9_16.asm', 'AA13', 'call 0x9882'),
    ('seg_0AB9_16.asm', 'AA16', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_16.asm', 'AA19', 'cmp word ptr [bp - 2], 0'),
    ('seg_0AB9_16.asm', 'AA1D', 'jne 0xaa75'),
    ('seg_0AB9_16.asm', 'AA1F', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0AB9_16.asm', 'AA23', 'jne 0xaa4a'),
    ('seg_0AB9_16.asm', 'AA25', 'imul di, word ptr [bp + 8], 0x19'),
    ('seg_0AB9_16.asm', 'AA29', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'AA2D', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'AA30', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'AA34', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AA36', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_16.asm', 'AA3B', 'jne 0xaa75'),
    ('seg_0AB9_16.asm', 'AA3D', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AA40', 'cwde'),
    ('seg_0AB9_16.asm', 'AA41', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'AA43', 'cmp byte ptr [di - 0x2920], 0'),
    ('seg_0AB9_16.asm', 'AA48', 'jbe 0xaa75'),
    ('seg_0AB9_16.asm', 'AA4A', 'les di, ptr [bp + 0xa]'),
    ('seg_0AB9_16.asm', 'AA4D', 'push es'),
    ('seg_0AB9_16.asm', 'AA4E', 'push di'),
    ('seg_0AB9_16.asm', 'AA4F', 'call far 1998:0B76'),
    ('seg_0AB9_16.asm', 'AA54', 'push ax'),
    ('seg_0AB9_16.asm', 'AA55', 'imul di, word ptr [bp + 8], 0x19'),
    ('seg_0AB9_16.asm', 'AA59', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'AA5D', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'AA60', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'AA64', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AA66', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_16.asm', 'AA6A', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'AA6C', 'push ax'),
    ('seg_0AB9_16.asm', 'AA6D', 'call far 1B55:500B'),
    ('seg_0AB9_16.asm', 'AA72', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_16.asm', 'AA75', 'cmp word ptr [bp - 2], 0'),
    ('seg_0AB9_16.asm', 'AA79', 'jne 0xaaa1'),
    ('seg_0AB9_16.asm', 'AA7B', 'imul di, word ptr [bp + 8], 0x19'),
    ('seg_0AB9_16.asm', 'AA7F', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'AA83', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'AA86', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'AA8A', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AA8C', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_16.asm', 'AA91', 'jne 0xaa9e'),
    ('seg_0AB9_16.asm', 'AA93', 'les di, ptr [bp + 0xa]'),
    ('seg_0AB9_16.asm', 'AA96', 'push es'),
    ('seg_0AB9_16.asm', 'AA97', 'push di'),
    ('seg_0AB9_16.asm', 'AA98', 'push word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'AA9B', 'call 0xa837'),
    ('seg_0AB9_16.asm', 'AA9E', 'jmp 0xabb2'),
    ('seg_0AB9_16.asm', 'AAA1', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AAA4', 'cwde'),
    ('seg_0AB9_16.asm', 'AAA5', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'AAA7', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'AAA9', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_16.asm', 'AAAE', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'AAB2', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AAB4', 'add di, 0xffc2'),
    ('seg_0AB9_16.asm', 'AAB8', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_16.asm', 'AABB', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_16.asm', 'AABE', 'imul di, word ptr [bp + 8], 0x19'),
    ('seg_0AB9_16.asm', 'AAC2', 'mov ax, word ptr [di - 0x3303]'),
    ('seg_0AB9_16.asm', 'AAC6', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'AAC9', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'AACD', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AACF', 'mov dl, byte ptr es:[di + 6]'),
    ('seg_0AB9_16.asm', 'AAD3', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'AAD6', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'AAD8', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_16.asm', 'AADB', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AADD', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'AAE1', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'AAE4', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'AAE8', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AAEA', 'mov byte ptr es:[di + 6], dl'),
    ('seg_0AB9_16.asm', 'AAEE', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'AAF1', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'AAF3', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_16.asm', 'AAF6', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AAF8', 'add di, 0xfffe'),
    ('seg_0AB9_16.asm', 'AAFC', 'push es'),
    ('seg_0AB9_16.asm', 'AAFD', 'push di'),
    ('seg_0AB9_16.asm', 'AAFE', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB01', 'cwde'),
    ('seg_0AB9_16.asm', 'AB02', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'AB04', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_16.asm', 'AB08', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'AB0A', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'AB0C', 'mov ax, word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'AB0F', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'AB11', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'AB13', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_16.asm', 'AB16', 'add di, ax'),
    ('seg_0AB9_16.asm', 'AB18', 'add di, 0xfffe'),
    ('seg_0AB9_16.asm', 'AB1C', 'push es'),
    ('seg_0AB9_16.asm', 'AB1D', 'push di'),
    ('seg_0AB9_16.asm', 'AB1E', 'push 2'),
    ('seg_0AB9_16.asm', 'AB20', 'call far 24BC:0203'),
    ('seg_0AB9_16.asm', 'AB25', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'AB28', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'AB2A', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'AB2C', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB2F', 'cwde'),
    ('seg_0AB9_16.asm', 'AB30', 'imul di, ax, 0x28'),
    ('seg_0AB9_16.asm', 'AB33', 'add di, dx'),
    ('seg_0AB9_16.asm', 'AB35', 'add di, 0xd146'),
    ('seg_0AB9_16.asm', 'AB39', 'push ds'),
    ('seg_0AB9_16.asm', 'AB3A', 'push di'),
    ('seg_0AB9_16.asm', 'AB3B', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB3E', 'cwde'),
    ('seg_0AB9_16.asm', 'AB3F', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'AB41', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_16.asm', 'AB45', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'AB47', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'AB49', 'mov ax, word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'AB4C', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'AB4E', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'AB50', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'AB52', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB55', 'cwde'),
    ('seg_0AB9_16.asm', 'AB56', 'imul di, ax, 0x28'),
    ('seg_0AB9_16.asm', 'AB59', 'add di, dx'),
    ('seg_0AB9_16.asm', 'AB5B', 'add di, 0xd146'),
    ('seg_0AB9_16.asm', 'AB5F', 'push ds'),
    ('seg_0AB9_16.asm', 'AB60', 'push di'),
    ('seg_0AB9_16.asm', 'AB61', 'push 2'),
    ('seg_0AB9_16.asm', 'AB63', 'call far 24BC:0203'),
    ('seg_0AB9_16.asm', 'AB68', 'mov dx, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'AB6B', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB6E', 'cwde'),
    ('seg_0AB9_16.asm', 'AB6F', 'imul di, ax, 0x14'),
    ('seg_0AB9_16.asm', 'AB72', 'add di, dx'),
    ('seg_0AB9_16.asm', 'AB74', 'add di, 0xd197'),
    ('seg_0AB9_16.asm', 'AB78', 'push ds'),
    ('seg_0AB9_16.asm', 'AB79', 'push di'),
    ('seg_0AB9_16.asm', 'AB7A', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB7D', 'cwde'),
    ('seg_0AB9_16.asm', 'AB7E', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'AB80', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_16.asm', 'AB84', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'AB86', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'AB88', 'mov ax, word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'AB8B', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'AB8D', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'AB8F', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'AB92', 'cwde'),
    ('seg_0AB9_16.asm', 'AB93', 'imul di, ax, 0x14'),
    ('seg_0AB9_16.asm', 'AB96', 'add di, dx'),
    ('seg_0AB9_16.asm', 'AB98', 'add di, 0xd197'),
    ('seg_0AB9_16.asm', 'AB9C', 'push ds'),
    ('seg_0AB9_16.asm', 'AB9D', 'push di'),
    ('seg_0AB9_16.asm', 'AB9E', 'push 1'),
    ('seg_0AB9_16.asm', 'ABA0', 'call far 24BC:0203'),
    ('seg_0AB9_16.asm', 'ABA5', 'mov al, byte ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'ABA8', 'push ax'),
    ('seg_0AB9_16.asm', 'ABA9', 'push word ptr [bp + 8]'),
    ('seg_0AB9_16.asm', 'ABAC', 'push word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'ABAF', 'call 0xaeb8'),
    ('seg_0AB9_16.asm', 'ABB2', 'leave'),
    ('seg_0AB9_16.asm', 'ABB3', 'ret 0xa'),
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


CALL_SITES = {'A94B': (r'call 0x(?:ffff)?a94b\b', [('seg_0AB9_11.asm', '6760'), ('seg_0AB9_11.asm', '690A'), ('seg_0AB9_11.asm', '6CA5')])}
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


FUZZ = [(1, 500)]
DATA = ORACLE.data()
IDS = list(range(1, 14)) + [256]
CLUBS = (5, 9)
REGIONS = ((0xD076, 0xD086), (0xD146, 0xD1A6), (0xD197, 0xD1BF))


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    side = rng.choice([0, 1])
    club = CLUBS[side]
    base = (0, 11)[side]
    index = base + rng.randrange(1, 12)
    clubs = {}
    for c in CLUBS:
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = rng.choice(IDS).to_bytes(2, 'little')
        clubs[c] = bytes(rec)
    listing = bytearray(0x30)
    for i in range(20):
        listing[2 * i:2 * i + 2] = rng.choice(IDS).to_bytes(2, 'little')
    p8 = {k: bytes([rng.randrange(256), 20, 0, 0, 0, 0, rng.choice([0, 0, 1, 2, 255]), 0]) for k in IDS}
    p15 = {k: bytes([0] * 8 + [rng.choice([0, 1, 2, 0x7F, 0x80, 0xFF])] + [0] * 6) for k in IDS}
    ds = {0xD6DD: bytes([rng.choice([0, 1, 2])]), 0xD6DE: bytes([rng.choice([0, 1]), rng.choice([0, 1])]), 0xD6E0: bytes([rng.choice([0, 1, 2, 255]), rng.choice([0, 1, 2, 255])]),
          0xD56: bytes([0, 11]), 0xD6E4: CLUBS[0].to_bytes(2, 'little') + CLUBS[1].to_bytes(2, 'little'), 0xCCFD + 0x19 * index: rng.choice(IDS).to_bytes(2, 'little'),
          0xD076: bytes(rng.randrange(1, 256) for _ in range(16)), 0xD146: bytes(rng.randrange(256) for _ in range(0x60)), 0xD197: bytes(rng.randrange(256) for _ in range(0x28))}
    values = {'choose': [rng.choice([0, 0, 1, 2, 5, 11])], 'pick': [rng.randrange(65536)], 'find': [rng.choice([0, 0, 3, 7, 11])]}
    return {'p8': p8, 'p15': p15, 'clubs': clubs, 'scene': bytes(listing), 'ds': ds}, rng.choice([0, 1]), side, index, values


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'notice':
            out.append((name, (w[0],)))                    # A837(list far pointer, index)
        elif name == 'frame' or name == 'pick':
            out.append((name, ()))
        elif name == 'choose':
            out.append((name, (w[2],)))                    # 9882(player, list far pointer): the player is the lowest word
        elif name == 'find':
            out.append((name, (w[0], w[1])))
        elif name == 'after':
            out.append((name, (w[0], w[1], w[2] & 0xFF)))  # AEB8(side, index, slot): the side's high byte is not set
        else:
            out.append((name, w))
    return out


def substitute_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, flag, side, index, values) in enumerate(cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]):
        out = ORACLE.substitute(flag, side, index, state, {k: list(v) for k, v in values.items()})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        data = image(state)
        try:
            events, record, byte6, mem = model.substitute(state, data, flag, side, index, {k: list(v) for k, v in values.items()})
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        club = CLUBS[side]
        if out['clubs'][62 * (club - 1):62 * club] != record:
            problems.append(f'case {n}: the club record is {out["clubs"][62 * (club - 1):62 * club].hex()}, the model says {record.hex()}')
        got6 = {k: out['p8'][8 * k + 6] for k in state['p8']}
        if got6 != byte6:
            problems.append(f'case {n}: the bytes +6 are {got6}, the model says {byte6}')
        for lo, hi in REGIONS:
            if out['ds'][lo:hi] != mem[lo:hi]:
                problems.append(f'case {n}: DS:{lo:04X}-{hi:04X} differs from the model')
    return problems


def all_problems(model=MODEL):
    return substitute_problems(model)


def named(**kw):
    side, base = kw.get('side', 0), (0, 11)[kw.get('side', 0)]
    index = base + kw.get('slot', 3)
    rec = bytearray(62)
    for i in range(11):
        rec[2 * i:2 * i + 2] = (i + 1).to_bytes(2, 'little')
    listing = bytearray(0x30)
    for i in range(11):
        listing[2 * i:2 * i + 2] = (i + 1).to_bytes(2, 'little')
    p8 = {k: bytes([5, 20, 0, 0, 0, 0, 0, 0]) for k in range(1, 13)}
    p8[kw.get('player', 3)] = bytes([5, 20, 0, 0, 0, 0, kw.get('in_play', 0), 0])
    p15 = {k: bytes([0] * 8 + [kw.get('fit', 5)] + [0] * 6) for k in range(1, 13)}
    ds = {0xD6DD: bytes([kw.get('d6dd', 1)]), 0xD6DE: bytes([kw.get('d6de', 0)] * 2), 0xD6E0: bytes([kw.get('d6e0', 1)] * 2), 0xD56: bytes([0, 11]),
          0xD6E4: (5).to_bytes(2, 'little') + (9).to_bytes(2, 'little'), 0xCCFD + 0x19 * index: kw.get('player', 3).to_bytes(2, 'little'),
          0xD076: bytes([9] * 16), 0xD146: bytes(range(0x60)), 0xD197: bytes(range(0x28))}
    values = {'choose': [kw.get('chosen', 0)], 'pick': [kw.get('pick', 1)], 'find': [kw.get('found', 0)]}
    return {'p8': p8, 'p15': p15, 'clubs': {5: bytes(rec), 9: bytes(rec)}, 'scene': bytes(listing), 'ds': ds}, kw.get('flag', 0), side, index, values


CLAIMS = [      # (name, the state's arguments, the events' names)
    ('with nothing marked (DS:D6DD 0) and DS:D6E0 0, a tired player (p15[8] below 1) gets the notice A837', dict(d6dd=0, d6e0=0, fit=0), ['notice']),
    ('the same with a fit player: nothing happens', dict(d6dd=0, d6e0=0, fit=5), []),
    ('with DS:D6E0 above 0 the frame and the choice run; a chosen slot swaps and calls AEB8', dict(chosen=5), ['frame', 'choose', 'after']),
    ('no choice, the flag set: the pick and the find routines run', dict(flag=1, found=0), ['frame', 'choose', 'pick', 'find', 'notice']),
    ('no choice, flag 0, entry not in play and DS:D6E0 above 0: the pick and the find routines run; a find swaps', dict(found=7), ['frame', 'choose', 'pick', 'find', 'after']),
    ('no choice, flag 0, the entry in play: no search, the notice is not given either', dict(in_play=1), ['frame', 'choose']),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, names in CLAIMS:
        state, flag, side, index, values = named(**kw)
        out = ORACLE.substitute(flag, side, index, state, {k: list(v) for k, v in values.items()})
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events, _, _, _ = model.substitute(state, image(state), flag, side, index, {k: list(v) for k, v in values.items()})
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += [f'{name}: {p}' for p in substitute_problems(model, [(state, flag, side, index, values)])]
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    counts = {}
    for state, flag, side, index, values in cases:
        events, _, _, _ = MODEL.substitute(state, image(state), flag, side, index, {k: list(v) for k, v in values.items()})
        key = events[-1][0] if events else 'nothing'
        counts[key] = counts.get(key, 0) + 1
    return {'schema': 'substitute/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'last_call': dict(sorted(counts.items())),
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T351 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T351 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the three call sites as stated, {rec["cases"]} random cases against the machine code (last calls {rec["last_call"]}), {len(CLAIMS)} named claims, the record')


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
