#!/usr/bin/env python3
"""T383: the list-screen loop `0AB9:0B53` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`menu_oracle.py`) with what
is another routine's stubbed.""" 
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
    spec = importlib.util.spec_from_file_location(f't383_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('menu_oracle')
MODEL = _load('model')
RECORD = HERE / 'menu-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '0B53'): ('seg_0AB9_02.asm', '7c78657915f7d78d691aad35438a4c59ce8aa54b2621b046c102f4d183180aef', 251),
}
CITED = [   # (file, address, the listing's text): every instruction of 0B53
    ('seg_0AB9_02.asm', '0B53', 'enter 0xe, 0'),
    ('seg_0AB9_02.asm', '0B57', 'cmp word ptr [0x380], 0'),
    ('seg_0AB9_02.asm', '0B5C', 'jne 0xb61'),
    ('seg_0AB9_02.asm', '0B5E', 'jmp 0xd7c'),
    ('seg_0AB9_02.asm', '0B61', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_02.asm', '0B65', 'push es'),
    ('seg_0AB9_02.asm', '0B66', 'push di'),
    ('seg_0AB9_02.asm', '0B67', 'les di, ptr [0xd096]'),
    ('seg_0AB9_02.asm', '0B6B', 'push es'),
    ('seg_0AB9_02.asm', '0B6C', 'push di'),
    ('seg_0AB9_02.asm', '0B6D', 'push 0xfa0'),
    ('seg_0AB9_02.asm', '0B70', 'call far 26C9:0A12'),
    ('seg_0AB9_02.asm', '0B75', 'mov ax, 0x1a1c'),
    ('seg_0AB9_02.asm', '0B78', 'mov dx, ds'),
    ('seg_0AB9_02.asm', '0B7A', 'mov word ptr [bp - 0xa], ax'),
    ('seg_0AB9_02.asm', '0B7D', 'mov word ptr [bp - 8], dx'),
    ('seg_0AB9_02.asm', '0B80', 'cmp byte ptr [0xcf47], 0'),
    ('seg_0AB9_02.asm', '0B85', 'mov al, 0'),
    ('seg_0AB9_02.asm', '0B87', 'jge 0xb8a'),
    ('seg_0AB9_02.asm', '0B89', 'inc ax'),
    ('seg_0AB9_02.asm', '0B8A', 'cwde'),
    ('seg_0AB9_02.asm', '0B8B', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0B8D', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0B8F', 'mov ax, word ptr [di + 0x976]'),
    ('seg_0AB9_02.asm', '0B93', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_02.asm', '0B96', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_02.asm', '0B99', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0B9C', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_02.asm', '0B9F', 'mov di, 0x1a1c'),
    ('seg_0AB9_02.asm', '0BA2', 'push ds'),
    ('seg_0AB9_02.asm', '0BA3', 'push di'),
    ('seg_0AB9_02.asm', '0BA4', 'mov di, 0xdd58'),
    ('seg_0AB9_02.asm', '0BA7', 'push ds'),
    ('seg_0AB9_02.asm', '0BA8', 'push di'),
    ('seg_0AB9_02.asm', '0BA9', 'call far 232A:052F'),
    ('seg_0AB9_02.asm', '0BAE', 'mov di, 0x1a82'),
    ('seg_0AB9_02.asm', '0BB1', 'push ds'),
    ('seg_0AB9_02.asm', '0BB2', 'push di'),
    ('seg_0AB9_02.asm', '0BB3', 'mov di, 0xdd58'),
    ('seg_0AB9_02.asm', '0BB6', 'push ds'),
    ('seg_0AB9_02.asm', '0BB7', 'push di'),
    ('seg_0AB9_02.asm', '0BB8', 'call far 232A:052F'),
    ('seg_0AB9_02.asm', '0BBD', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0BC0', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_02.asm', '0BC3', 'mov word ptr [bp - 6], 0x11'),
    ('seg_0AB9_02.asm', '0BC8', 'jmp 0xbcd'),
    ('seg_0AB9_02.asm', '0BCA', 'dec word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0BCD', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '0BD0', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0BD2', 'mov si, di'),
    ('seg_0AB9_02.asm', '0BD4', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0BD6', 'add di, si'),
    ('seg_0AB9_02.asm', '0BD8', 'cmp byte ptr [di - 0x5ad6], 0xff'),
    ('seg_0AB9_02.asm', '0BDD', 'mov al, 0'),
    ('seg_0AB9_02.asm', '0BDF', 'jne 0xbe2'),
    ('seg_0AB9_02.asm', '0BE1', 'inc ax'),
    ('seg_0AB9_02.asm', '0BE2', 'mov byte ptr [bp - 0xb], al'),
    ('seg_0AB9_02.asm', '0BE5', 'cmp byte ptr [bp - 0xb], 0'),
    ('seg_0AB9_02.asm', '0BE9', 'je 0xc1b'),
    ('seg_0AB9_02.asm', '0BEB', 'push 0'),
    ('seg_0AB9_02.asm', '0BED', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_02.asm', '0BF0', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_02.asm', '0BF3', 'sub ax, 0x18f'),
    ('seg_0AB9_02.asm', '0BF6', 'push ax'),
    ('seg_0AB9_02.asm', '0BF7', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_02.asm', '0BFA', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_02.asm', '0BFD', 'sub ax, 0x16f'),
    ('seg_0AB9_02.asm', '0C00', 'push ax'),
    ('seg_0AB9_02.asm', '0C01', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0C04', 'add ax, 6'),
    ('seg_0AB9_02.asm', '0C07', 'push ax'),
    ('seg_0AB9_02.asm', '0C08', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0C0B', 'add ax, 6'),
    ('seg_0AB9_02.asm', '0C0E', 'push ax'),
    ('seg_0AB9_02.asm', '0C0F', 'mov di, 0xdd58'),
    ('seg_0AB9_02.asm', '0C12', 'push ds'),
    ('seg_0AB9_02.asm', '0C13', 'push di'),
    ('seg_0AB9_02.asm', '0C14', 'call far 232A:0507'),
    ('seg_0AB9_02.asm', '0C19', 'jmp 0xc43'),
    ('seg_0AB9_02.asm', '0C1B', 'push word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '0C1E', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0C21', 'add ax, 6'),
    ('seg_0AB9_02.asm', '0C24', 'push ax'),
    ('seg_0AB9_02.asm', '0C25', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_02.asm', '0C28', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_02.asm', '0C2B', 'sub ax, 0x18f'),
    ('seg_0AB9_02.asm', '0C2E', 'push ax'),
    ('seg_0AB9_02.asm', '0C2F', 'call 0x9bd'),
    ('seg_0AB9_02.asm', '0C32', 'lea di, [bp - 4]'),
    ('seg_0AB9_02.asm', '0C35', 'push ss'),
    ('seg_0AB9_02.asm', '0C36', 'push di'),
    ('seg_0AB9_02.asm', '0C37', 'push 1'),
    ('seg_0AB9_02.asm', '0C39', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0C3C', 'push -1'),
    ('seg_0AB9_02.asm', '0C3E', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0C43', 'cmp word ptr [bp - 6], 1'),
    ('seg_0AB9_02.asm', '0C47', 'jne 0xbca'),
    ('seg_0AB9_02.asm', '0C49', 'call far 232A:099B'),
    ('seg_0AB9_02.asm', '0C4E', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_02.asm', '0C51', 'cmp al, 5'),
    ('seg_0AB9_02.asm', '0C53', 'je 0xc59'),
    ('seg_0AB9_02.asm', '0C55', 'cmp al, 0xb'),
    ('seg_0AB9_02.asm', '0C57', 'jne 0xca1'),
    ('seg_0AB9_02.asm', '0C59', 'cmp byte ptr [bp - 0xb], 0'),
    ('seg_0AB9_02.asm', '0C5D', 'jne 0xc9e'),
    ('seg_0AB9_02.asm', '0C5F', 'cmp byte ptr [0xde88], 0xb'),
    ('seg_0AB9_02.asm', '0C64', 'mov al, 0'),
    ('seg_0AB9_02.asm', '0C66', 'jne 0xc69'),
    ('seg_0AB9_02.asm', '0C68', 'inc ax'),
    ('seg_0AB9_02.asm', '0C69', 'cwde'),
    ('seg_0AB9_02.asm', '0C6A', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0C6C', 'mov al, byte ptr [di + 0x974]'),
    ('seg_0AB9_02.asm', '0C70', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '0C72', 'mov word ptr [bp - 0xe], ax'),
    ('seg_0AB9_02.asm', '0C75', 'mov ax, 1'),
    ('seg_0AB9_02.asm', '0C78', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_02.asm', '0C7B', 'jg 0xc9e'),
    ('seg_0AB9_02.asm', '0C7D', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_02.asm', '0C80', 'jmp 0xc85'),
    ('seg_0AB9_02.asm', '0C82', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0C85', 'lea di, [bp - 2]'),
    ('seg_0AB9_02.asm', '0C88', 'push ss'),
    ('seg_0AB9_02.asm', '0C89', 'push di'),
    ('seg_0AB9_02.asm', '0C8A', 'push 1'),
    ('seg_0AB9_02.asm', '0C8C', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0C8F', 'push -1'),
    ('seg_0AB9_02.asm', '0C91', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0C96', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0C99', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_02.asm', '0C9C', 'jne 0xc82'),
    ('seg_0AB9_02.asm', '0C9E', 'jmp 0xd52'),
    ('seg_0AB9_02.asm', '0CA1', 'cmp al, 6'),
    ('seg_0AB9_02.asm', '0CA3', 'je 0xca9'),
    ('seg_0AB9_02.asm', '0CA5', 'cmp al, 0xc'),
    ('seg_0AB9_02.asm', '0CA7', 'jne 0xcf3'),
    ('seg_0AB9_02.asm', '0CA9', 'cmp byte ptr [0xde88], 0xc'),
    ('seg_0AB9_02.asm', '0CAE', 'mov al, 0'),
    ('seg_0AB9_02.asm', '0CB0', 'jne 0xcb3'),
    ('seg_0AB9_02.asm', '0CB2', 'inc ax'),
    ('seg_0AB9_02.asm', '0CB3', 'cwde'),
    ('seg_0AB9_02.asm', '0CB4', 'mov di, ax'),
    ('seg_0AB9_02.asm', '0CB6', 'mov al, byte ptr [di + 0x974]'),
    ('seg_0AB9_02.asm', '0CBA', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '0CBC', 'mov word ptr [bp - 0xe], ax'),
    ('seg_0AB9_02.asm', '0CBF', 'mov ax, 1'),
    ('seg_0AB9_02.asm', '0CC2', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_02.asm', '0CC5', 'jg 0xcf1'),
    ('seg_0AB9_02.asm', '0CC7', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_02.asm', '0CCA', 'jmp 0xccf'),
    ('seg_0AB9_02.asm', '0CCC', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0CCF', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0CD2', 'cmp ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0CD6', 'je 0xce9'),
    ('seg_0AB9_02.asm', '0CD8', 'lea di, [bp - 2]'),
    ('seg_0AB9_02.asm', '0CDB', 'push ss'),
    ('seg_0AB9_02.asm', '0CDC', 'push di'),
    ('seg_0AB9_02.asm', '0CDD', 'push 1'),
    ('seg_0AB9_02.asm', '0CDF', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0CE2', 'push 1'),
    ('seg_0AB9_02.asm', '0CE4', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0CE9', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0CEC', 'cmp ax, word ptr [bp - 0xe]'),
    ('seg_0AB9_02.asm', '0CEF', 'jne 0xccc'),
    ('seg_0AB9_02.asm', '0CF1', 'jmp 0xd52'),
    ('seg_0AB9_02.asm', '0CF3', 'cmp al, 9'),
    ('seg_0AB9_02.asm', '0CF5', 'jne 0xd48'),
    ('seg_0AB9_02.asm', '0CF7', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0CFA', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0CFC', 'mov si, di'),
    ('seg_0AB9_02.asm', '0CFE', 'shl di, 1'),
    ('seg_0AB9_02.asm', '0D00', 'add di, si'),
    ('seg_0AB9_02.asm', '0D02', 'cmp byte ptr [di - 0x5ad6], 0xff'),
    ('seg_0AB9_02.asm', '0D07', 'je 0xd1c'),
    ('seg_0AB9_02.asm', '0D09', 'lea di, [bp - 2]'),
    ('seg_0AB9_02.asm', '0D0C', 'push ss'),
    ('seg_0AB9_02.asm', '0D0D', 'push di'),
    ('seg_0AB9_02.asm', '0D0E', 'push 1'),
    ('seg_0AB9_02.asm', '0D10', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0D13', 'push -1'),
    ('seg_0AB9_02.asm', '0D15', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0D1A', 'jmp 0xcf7'),
    ('seg_0AB9_02.asm', '0D1C', 'mov word ptr [bp - 6], 1'),
    ('seg_0AB9_02.asm', '0D21', 'jmp 0xd26'),
    ('seg_0AB9_02.asm', '0D23', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '0D26', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '0D29', 'cmp ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0D2D', 'je 0xd40'),
    ('seg_0AB9_02.asm', '0D2F', 'lea di, [bp - 2]'),
    ('seg_0AB9_02.asm', '0D32', 'push ss'),
    ('seg_0AB9_02.asm', '0D33', 'push di'),
    ('seg_0AB9_02.asm', '0D34', 'push 1'),
    ('seg_0AB9_02.asm', '0D36', 'push 0x6a4'),
    ('seg_0AB9_02.asm', '0D39', 'push 1'),
    ('seg_0AB9_02.asm', '0D3B', 'call far 24BC:042B'),
    ('seg_0AB9_02.asm', '0D40', 'cmp word ptr [bp - 6], 0x11'),
    ('seg_0AB9_02.asm', '0D44', 'jne 0xd23'),
    ('seg_0AB9_02.asm', '0D46', 'jmp 0xd52'),
    ('seg_0AB9_02.asm', '0D48', 'cmp al, 0xa'),
    ('seg_0AB9_02.asm', '0D4A', 'jne 0xd52'),
    ('seg_0AB9_02.asm', '0D4C', 'mov ax, word ptr [0x380]'),
    ('seg_0AB9_02.asm', '0D4F', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_02.asm', '0D52', 'mov al, byte ptr [0xde88]'),
    ('seg_0AB9_02.asm', '0D55', 'cmp al, 1'),
    ('seg_0AB9_02.asm', '0D57', 'jae 0xd5c'),
    ('seg_0AB9_02.asm', '0D59', 'jmp 0xbbd'),
    ('seg_0AB9_02.asm', '0D5C', 'cmp al, 2'),
    ('seg_0AB9_02.asm', '0D5E', 'jbe 0xd63'),
    ('seg_0AB9_02.asm', '0D60', 'jmp 0xbbd'),
    ('seg_0AB9_02.asm', '0D63', 'les di, ptr [0xd096]'),
    ('seg_0AB9_02.asm', '0D67', 'push es'),
    ('seg_0AB9_02.asm', '0D68', 'push di'),
    ('seg_0AB9_02.asm', '0D69', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_02.asm', '0D6D', 'push es'),
    ('seg_0AB9_02.asm', '0D6E', 'push di'),
    ('seg_0AB9_02.asm', '0D6F', 'push 0xfa0'),
    ('seg_0AB9_02.asm', '0D72', 'call far 26C9:0A12'),
    ('seg_0AB9_02.asm', '0D77', 'mov byte ptr [0xde88], 0'),
    ('seg_0AB9_02.asm', '0D7C', 'leave'),
    ('seg_0AB9_02.asm', '0D7D', 'ret'),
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
    '0B53': ('call 0x(?:b53|10b53|ffff0b53)\\b', [('seg_0AB9_13.asm', '7943'), ('seg_0AB9_21.asm', 'E1DA')]),
}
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
MASK = (0xD7BA, 0xD7D6)            # the segment's record pointers, which the oracle writes


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    table = bytearray(6 * 80)
    for i in range(80):
        table[6 * i] = rng.choice([0xFF, 0xFF, 0, 1, 2, 7])
    table[0] = 0xFF                                      # the step to the index 0 ends the search of the key 9
    ds = {0x380: (rng.choice([1, 3, 20, 40])).to_bytes(2, 'little'), 0xCF47: bytes([rng.choice([0, 1, 0x7F, 0x80, 0xFF])]), 0xDE88: bytes([rng.randrange(256)]),
          0x974: bytes([rng.randrange(1, 4), rng.randrange(1, 4)]), 0xA52A: bytes(table), 0x976: bytes(rng.randrange(256) for _ in range(4)),
          0xD08A: bytes(rng.randrange(256) for _ in range(8)), 0xD096: bytes(rng.randrange(256) for _ in range(8))}
    state = {'p8': {}, 'p15': {}, 'clubs': {}, 'game': bytes(0x40), 'ds': ds}
    keys = [rng.choice([0, 3, 5, 5, 6, 6, 9, 10, 10, 11, 11, 12, 12, 13, 8]) for _ in range(rng.randrange(1, 8))] + [rng.choice([1, 2])]
    values = {'key': keys, 'step': [rng.choice([0, 1, 2, 3, 5, 7, 20, 40, 79, 0xFFFF]) for _ in range(1500)]}
    return state, {}, values


def run_machine(state, args, values):
    return ORACLE.menu(state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, model=MODEL):
    return model.menu(image(state), {k: list(x) for k, x in values.items()})


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'move':
            out.append((name, (w[0], w[1], w[3])))              # the count and the two pointers' offsets
        elif name == 'copy':
            out.append((name, (w[0], w[2])))
        elif name == 'fill':
            out.append((name, tuple(w[2:])))
        elif name == 'item':
            out.append((name, tuple(w)))
        elif name == 'step':
            out.append((name, (w[0],)))                          # the direction (the pointer's offset is the routine's frame)
        else:
            out.append((name, ()))
    return out


def problems_of(state, args, values, model=MODEL, label=''):
    out = run_machine(state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem = run_model(state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = machine_events(out['events'])
    if got != events:
        problems.append(f'{label}: events {got[:6]}... != model {events[:6]}...')
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        problems += problems_of(state, args, values, model, f'case {n}')
    return problems


def named(**kw):
    """A hand-made state: the list's first 80 entries all filled (`kw['empty']` false) or empty, the start 3, the keys `kw['keys']`."""
    state, args, values = case(random.Random(1))
    ds = state['ds']
    ds[0x380] = (kw.get('start', 3)).to_bytes(2, 'little')
    ds[0xA52A] = bytes([0xFF if kw.get('empty') else 1] + [0] * 5) * 80
    ds[0x974] = bytes([2, 3])
    ds[0xCF47] = bytes([0])
    values['key'] = list(kw.get('keys', [1]))
    values['step'] = [kw.get('next', 4)] * 1500
    return state, args, values


CLAIMS = [      # (name, the arguments of `named`, the events' names)
    ('a start of 0 does nothing', {'start': 0}, []),
    ('one pass of seventeen filled rows ends on the key 1', {'keys': [1]}, ['move', 'copy', 'copy'] + ['item', 'step'] * 17 + ['key', 'move']),
    ('one pass of empty rows draws rectangles only', {'empty': 1, 'keys': [2]}, ['move', 'copy', 'copy'] + ['fill'] * 17 + ['key', 'move']),
    ('the key 6 steps forward only while the cursor is not at the start (it is at the start)', {'keys': [6, 1], 'next': 5}, ['move', 'copy', 'copy'] + ['item', 'step'] * 17 + ['key'] + ['item', 'step'] * 17 + ['key', 'move']),
    ('the key 5 steps back twice when the last row drawn was filled', {'keys': [5, 1], 'next': 5}, ['move', 'copy', 'copy'] + ['item', 'step'] * 17 + ['key'] + ['step'] * 2 + ['item', 'step'] * 17 + ['key', 'move']),
    ('the key 5 steps nowhere when the last row drawn was empty', {'keys': [5, 1], 'empty': 1}, ['move', 'copy', 'copy'] + ['fill'] * 17 + ['key'] + ['fill'] * 17 + ['key', 'move']),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, names in CLAIMS:
        state, args, values = named(**kw)
        out = run_machine(state, args, values)
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events = run_model(state, args, values, model)[0]
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += problems_of(state, args, values, model, name)
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    keys = {}
    passes = 0
    for state, args, values in cases:
        events, mem = run_model(state, args, values)
        n = sum(1 for e in events if e[0] == 'key')
        passes += n
        keys[str(n)] = keys.get(str(n), 0) + 1
    return {'schema': 'menu/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'passes_per_case': dict(sorted(keys.items())),
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T383 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T383 ok: {len(PINS)} routine pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code (key passes per case {rec["passes_per_case"]}), {len(CLAIMS)} named claims, the record')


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
