#!/usr/bin/env python3
"""T363: the sent-off handler `0AB9:6589` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`sent_oracle.py`) with what is
another routine's stubbed.

    python3 runs/T363/check.py --check       the listing (digests, every cited instruction, the call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T363/check.py --record      write sent-off-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't363_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('sent_oracle')
MODEL = _load('model')
RECORD = HERE / 'sent-off-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6589'): ('seg_0AB9_11.asm', 'dab49b1fac836cfc5074f27451dc0e40d9d49b6bd1c9c631a555fbe9e330f500', 247),
    ('1B55', '0E7A'): ('seg_1B55_02.asm', 'aab86009d4fae1ef3a4139f5facd3722c0e7f2a193e0fd72e5b638cf4551b8e8', 19),
}
CITED = [   # (file, address, the listing's text): every instruction of 6589
    ('seg_0AB9_11.asm', '6589', 'enter 0xe, 0'),
    ('seg_0AB9_11.asm', '658D', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6590', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_11.asm', '6595', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_11.asm', '6599', 'add di, ax'),
    ('seg_0AB9_11.asm', '659B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '659E', 'push es'),
    ('seg_0AB9_11.asm', '659F', 'push di'),
    ('seg_0AB9_11.asm', '65A0', 'push cs'),
    ('seg_0AB9_11.asm', '65A1', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '65A4', 'push ax'),
    ('seg_0AB9_11.asm', '65A5', 'call 0x6489'),
    ('seg_0AB9_11.asm', '65A8', 'or al, al'),
    ('seg_0AB9_11.asm', '65AA', 'jne 0x65af'),
    ('seg_0AB9_11.asm', '65AC', 'jmp 0x67cc'),
    ('seg_0AB9_11.asm', '65AF', 'push 0x33'),
    ('seg_0AB9_11.asm', '65B1', 'call 0x1de2'),
    ('seg_0AB9_11.asm', '65B4', 'push 0xcfe'),
    ('seg_0AB9_11.asm', '65B7', 'push word ptr [0xcf3c]'),
    ('seg_0AB9_11.asm', '65BB', 'mov di, 0xcf56'),
    ('seg_0AB9_11.asm', '65BE', 'push ds'),
    ('seg_0AB9_11.asm', '65BF', 'push di'),
    ('seg_0AB9_11.asm', '65C0', 'call far 1998:09A3'),
    ('seg_0AB9_11.asm', '65C5', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '65C8', 'push es'),
    ('seg_0AB9_11.asm', '65C9', 'push di'),
    ('seg_0AB9_11.asm', '65CA', 'push cs'),
    ('seg_0AB9_11.asm', '65CB', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '65CE', 'push ax'),
    ('seg_0AB9_11.asm', '65CF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '65D2', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '65D6', 'call 0x6549'),
    ('seg_0AB9_11.asm', '65D9', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '65DC', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_11.asm', '65E0', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '65E2', 'push ax'),
    ('seg_0AB9_11.asm', '65E3', 'call 0x6305'),
    ('seg_0AB9_11.asm', '65E6', 'cmp word ptr [0xd0b4], 5'),
    ('seg_0AB9_11.asm', '65EB', 'jae 0x65f1'),
    ('seg_0AB9_11.asm', '65ED', 'inc word ptr [0xd0b4]'),
    ('seg_0AB9_11.asm', '65F1', 'mov di, 0xcf56'),
    ('seg_0AB9_11.asm', '65F4', 'push ds'),
    ('seg_0AB9_11.asm', '65F5', 'push di'),
    ('seg_0AB9_11.asm', '65F6', 'call far 1998:093F'),
    ('seg_0AB9_11.asm', '65FB', 'push -2'),
    ('seg_0AB9_11.asm', '65FD', 'push 1'),
    ('seg_0AB9_11.asm', '65FF', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6602', 'push es'),
    ('seg_0AB9_11.asm', '6603', 'push di'),
    ('seg_0AB9_11.asm', '6604', 'push cs'),
    ('seg_0AB9_11.asm', '6605', 'call 0x67d0'),
    ('seg_0AB9_11.asm', '6608', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_11.asm', '660D', 'jmp 0x6612'),
    ('seg_0AB9_11.asm', '660F', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '6612', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '6615', 'push es'),
    ('seg_0AB9_11.asm', '6616', 'push di'),
    ('seg_0AB9_11.asm', '6617', 'push cs'),
    ('seg_0AB9_11.asm', '6618', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '661B', 'or al, al'),
    ('seg_0AB9_11.asm', '661D', 'mov al, 0'),
    ('seg_0AB9_11.asm', '661F', 'jne 0x6622'),
    ('seg_0AB9_11.asm', '6621', 'inc ax'),
    ('seg_0AB9_11.asm', '6622', 'cwde'),
    ('seg_0AB9_11.asm', '6623', 'mov di, ax'),
    ('seg_0AB9_11.asm', '6625', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_11.asm', '6629', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '662B', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '662E', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '6631', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '6635', 'push ds'),
    ('seg_0AB9_11.asm', '6636', 'pop es'),
    ('seg_0AB9_11.asm', '6637', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_11.asm', '663A', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_11.asm', '663D', 'push es'),
    ('seg_0AB9_11.asm', '663E', 'push di'),
    ('seg_0AB9_11.asm', '663F', 'push cs'),
    ('seg_0AB9_11.asm', '6640', 'call 0x1ca1'),
    ('seg_0AB9_11.asm', '6643', 'or al, al'),
    ('seg_0AB9_11.asm', '6645', 'jne 0x6654'),
    ('seg_0AB9_11.asm', '6647', 'push 2'),
    ('seg_0AB9_11.asm', '6649', 'push 0'),
    ('seg_0AB9_11.asm', '664B', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_11.asm', '664E', 'push es'),
    ('seg_0AB9_11.asm', '664F', 'push di'),
    ('seg_0AB9_11.asm', '6650', 'push cs'),
    ('seg_0AB9_11.asm', '6651', 'call 0x67d0'),
    ('seg_0AB9_11.asm', '6654', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_11.asm', '6658', 'jne 0x660f'),
    ('seg_0AB9_11.asm', '665A', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '665D', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '6661', 'shl ax, 3'),
    ('seg_0AB9_11.asm', '6664', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_11.asm', '6668', 'add di, ax'),
    ('seg_0AB9_11.asm', '666A', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_11.asm', '666D', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_11.asm', '6670', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_11.asm', '6673', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6675', 'push ax'),
    ('seg_0AB9_11.asm', '6676', 'call far 1B55:0E7A'),
    ('seg_0AB9_11.asm', '667B', 'or al, al'),
    ('seg_0AB9_11.asm', '667D', 'je 0x6682'),
    ('seg_0AB9_11.asm', '667F', 'jmp 0x67bd'),
    ('seg_0AB9_11.asm', '6682', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_11.asm', '6685', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_11.asm', '6688', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '668A', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_11.asm', '668D', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_11.asm', '6691', 'add di, ax'),
    ('seg_0AB9_11.asm', '6693', 'add di, 0xffc2'),
    ('seg_0AB9_11.asm', '6697', 'push es'),
    ('seg_0AB9_11.asm', '6698', 'push di'),
    ('seg_0AB9_11.asm', '6699', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '669C', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_11.asm', '66A0', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '66A2', 'push ax'),
    ('seg_0AB9_11.asm', '66A3', 'call 0xa837'),
    ('seg_0AB9_11.asm', '66A6', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_11.asm', '66AB', 'jmp 0x66b0'),
    ('seg_0AB9_11.asm', '66AD', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '66B0', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_11.asm', '66B3', 'push es'),
    ('seg_0AB9_11.asm', '66B4', 'push di'),
    ('seg_0AB9_11.asm', '66B5', 'push cs'),
    ('seg_0AB9_11.asm', '66B6', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '66B9', 'cwde'),
    ('seg_0AB9_11.asm', '66BA', 'mov di, ax'),
    ('seg_0AB9_11.asm', '66BC', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_11.asm', '66C0', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '66C2', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '66C5', 'imul di, ax, 0x19'),
    ('seg_0AB9_11.asm', '66C8', 'add di, 0xccef'),
    ('seg_0AB9_11.asm', '66CC', 'push ds'),
    ('seg_0AB9_11.asm', '66CD', 'pop es'),
    ('seg_0AB9_11.asm', '66CE', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_11.asm', '66D1', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_11.asm', '66D4', 'push es'),
    ('seg_0AB9_11.asm', '66D5', 'push di'),
    ('seg_0AB9_11.asm', '66D6', 'push cs'),
    ('seg_0AB9_11.asm', '66D7', 'call 0x1ca1'),
    ('seg_0AB9_11.asm', '66DA', 'or al, al'),
    ('seg_0AB9_11.asm', '66DC', 'je 0x66e1'),
    ('seg_0AB9_11.asm', '66DE', 'jmp 0x6765'),
    ('seg_0AB9_11.asm', '66E1', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_11.asm', '66E4', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '66E8', 'shl ax, 3'),
    ('seg_0AB9_11.asm', '66EB', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_11.asm', '66EF', 'add di, ax'),
    ('seg_0AB9_11.asm', '66F1', 'mov dl, byte ptr es:[di + 7]'),
    ('seg_0AB9_11.asm', '66F5', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_11.asm', '66F8', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '66FC', 'shl ax, 3'),
    ('seg_0AB9_11.asm', '66FF', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_11.asm', '6703', 'add di, ax'),
    ('seg_0AB9_11.asm', '6705', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_11.asm', '6709', 'cmp al, dl'),
    ('seg_0AB9_11.asm', '670B', 'je 0x6765'),
    ('seg_0AB9_11.asm', '670D', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_11.asm', '6710', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_11.asm', '6714', 'shl ax, 3'),
    ('seg_0AB9_11.asm', '6717', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_11.asm', '671B', 'add di, ax'),
    ('seg_0AB9_11.asm', '671D', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_11.asm', '6721', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_11.asm', '6724', 'cmp al, byte ptr es:[di + 6]'),
    ('seg_0AB9_11.asm', '6728', 'jne 0x6765'),
    ('seg_0AB9_11.asm', '672A', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_11.asm', '672D', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '672F', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_11.asm', '6732', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_11.asm', '6736', 'add di, ax'),
    ('seg_0AB9_11.asm', '6738', 'add di, 0xffc2'),
    ('seg_0AB9_11.asm', '673C', 'push es'),
    ('seg_0AB9_11.asm', '673D', 'push di'),
    ('seg_0AB9_11.asm', '673E', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_11.asm', '6741', 'push es'),
    ('seg_0AB9_11.asm', '6742', 'push di'),
    ('seg_0AB9_11.asm', '6743', 'push cs'),
    ('seg_0AB9_11.asm', '6744', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '6747', 'cwde'),
    ('seg_0AB9_11.asm', '6748', 'mov di, ax'),
    ('seg_0AB9_11.asm', '674A', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_11.asm', '674E', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6750', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '6753', 'push ax'),
    ('seg_0AB9_11.asm', '6754', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_11.asm', '6757', 'push es'),
    ('seg_0AB9_11.asm', '6758', 'push di'),
    ('seg_0AB9_11.asm', '6759', 'push cs'),
    ('seg_0AB9_11.asm', '675A', 'call 0x1cbb'),
    ('seg_0AB9_11.asm', '675D', 'push ax'),
    ('seg_0AB9_11.asm', '675E', 'push 1'),
    ('seg_0AB9_11.asm', '6760', 'call 0xa94b'),
    ('seg_0AB9_11.asm', '6763', 'jmp 0x676e'),
    ('seg_0AB9_11.asm', '6765', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_11.asm', '6769', 'je 0x676e'),
    ('seg_0AB9_11.asm', '676B', 'jmp 0x66ad'),
    ('seg_0AB9_11.asm', '676E', 'mov word ptr [bp - 2], 0xc'),
    ('seg_0AB9_11.asm', '6773', 'jmp 0x6778'),
    ('seg_0AB9_11.asm', '6775', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '6778', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_11.asm', '677B', 'shl ax, 1'),
    ('seg_0AB9_11.asm', '677D', 'mov dx, ax'),
    ('seg_0AB9_11.asm', '677F', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_11.asm', '6782', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_11.asm', '6785', 'xor ah, ah'),
    ('seg_0AB9_11.asm', '6787', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_11.asm', '678A', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_11.asm', '678E', 'add di, ax'),
    ('seg_0AB9_11.asm', '6790', 'add di, dx'),
    ('seg_0AB9_11.asm', '6792', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_11.asm', '6796', 'shl ax, 3'),
    ('seg_0AB9_11.asm', '6799', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_11.asm', '679D', 'add di, ax'),
    ('seg_0AB9_11.asm', '679F', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_11.asm', '67A4', 'jne 0x67b5'),
    ('seg_0AB9_11.asm', '67A6', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_11.asm', '67AB', 'je 0x67b5'),
    ('seg_0AB9_11.asm', '67AD', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_11.asm', '67B1', 'mov byte ptr es:[di + 6], al'),
    ('seg_0AB9_11.asm', '67B5', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_0AB9_11.asm', '67B9', 'jne 0x6775'),
    ('seg_0AB9_11.asm', '67BB', 'jmp 0x67cc'),
    ('seg_0AB9_11.asm', '67BD', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_11.asm', '67C0', 'cmp byte ptr es:[di + 6], 0'),
    ('seg_0AB9_11.asm', '67C5', 'jne 0x67cc'),
    ('seg_0AB9_11.asm', '67C7', 'mov byte ptr [0xd6e2], 1'),
    ('seg_0AB9_11.asm', '67CC', 'leave'),
    ('seg_0AB9_11.asm', '67CD', 'retf 4'),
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


CALL_SITES = {'6589': (r'call 0x(?:ffff)?6589\b', [('seg_0AB9_11.asm', '69FE'), ('seg_0AB9_11.asm', '6A1F')])}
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


FUZZ = [(1, 600)]
DATA = ORACLE.data()
MASK = (0xD7BA, 0xD7D6)            # the segment's record pointers, which the oracle writes
ENTRY = 0xCCEF


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    humans = (rng.choice([3, 4, 5, 9]), rng.choice([4, 6, 9]))
    clubs = {}
    for c in (3, 4, 5, 6, 9):
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = (rng.randrange(1, 40) | rng.choice([0, 0, 0x100, 0x200])).to_bytes(2, 'little')
        clubs[c] = bytes(rec)
    p8 = {k: bytes([rng.choice([3, 4, 5, 6, 9]), 20, 0, 0, 0, 0, rng.choice([0, 0, 1, 2]), rng.choice([0, 0, 1, 2])]) for k in [j | h for j in range(0, 41) for h in (0, 0x100, 0x200)]}
    index = rng.randrange(1, 23)
    ds = {0xDCBA: bytes(humans), 0xD0B4: bytes([rng.randrange(8), rng.choice([0, 0, 1])]), 0xCF3C: bytes([rng.randrange(256), rng.randrange(256)]),
          0xD6E2: bytes([rng.randrange(2)]), 0xD56: bytes([rng.choice([0, 0, 3]), rng.choice([11, 11, 8])])}
    for k in range(1, 23):
        entry = bytearray(rng.randrange(256) for _ in range(0x19))
        entry[0xE:0xF] = bytes([rng.randrange(1, 40)])
        entry[0xF:0x10] = bytes(1)
        ds[ENTRY + 0x19 * k] = bytes(entry)
    values = {'side': [rng.choice([0, 1]) for _ in range(40)], 'may_lose': [rng.choice([0, 1, 1, 1, 0x100])], 'present': [rng.choice([0, 0, 1, 0x100]) for _ in range(40)]}
    return {'p8': p8, 'clubs': clubs, 'p15': {}, 'game': bytes(0x40), 'ds': ds}, {'index': index}, values


def run_machine(state, args, values):
    return ORACLE.sent_off(args['index'], state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, model=MODEL):
    return model.sent_off(state, image(state), args['index'], {k: list(x) for k, x in values.items()})


def club_of(offset):
    """The club number of a club record's offset in the oracle's club segment."""
    return (offset - ORACLE.LAYOUT['clubs'][2]) // 62 + 1


def machine_events(events):
    """The stubbed calls as the model reports them: a pointer argument is dropped."""
    out = []
    for name, w in events:
        if name in ('event', 'remove', 'may_lose'):
            out.append((name, (w[0],)))
        elif name == 'notice':
            out.append((name, (w[0], club_of(w[1]))))
        elif name == 'present':
            out.append((name, (w[0],)))
        elif name == 'flags':
            out.append((name, (w[0], w[1])))
        elif name == 'sound':
            out.append((name, tuple(w[2:])))
        elif name == 'morale':
            out.append((name, (w[0],) + tuple(w[2:])))
        elif name == 'replace':
            out.append((name, tuple(w[:3]) + (club_of(w[3]),)))
        else:
            out.append((name, ()))
    return out


def problems_of(state, args, values, model=MODEL, label=''):
    out = run_machine(state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem, p8 = run_model(state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    if machine_events(out['events']) != events:
        problems.append(f'{label}: events {machine_events(out["events"])} != model {events}')
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    for k, rec in p8.items():
        if out['p8'][8 * k:8 * k + 8] != bytes(rec):
            problems.append(f'{label}: p8[{k}] is {out["p8"][8 * k:8 * k + 8].hex()}, the model says {bytes(rec).hex()}')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        problems += problems_of(state, args, values, model, f'case {n}')
    return problems


def named(**kw):
    """A hand-made state: the entry 5 of player 7 (club `club`, byte +6 `given_in`), the humans 3 and 4, the other side's entries all absent unless `present`."""
    rng = random.Random(1)
    state, args, values = case(rng)
    ds, p8 = state['ds'], state['p8']
    ds[0xDCBA] = bytes([3, 4])
    ds[0xD0B4] = bytes([kw.get('d0b4', 0), 0])
    ds[0xD6E2] = bytes([0])
    ds[0xD56] = bytes([0, 11])
    for k in range(1, 23):
        entry = bytearray(0x19)
        entry[0xE] = 8 + k % 4
        ds[ENTRY + 0x19 * k] = bytes(entry)
    entry = bytearray(0x19)
    entry[0xE] = 7
    entry[7] = 9
    ds[ENTRY + 0x19 * 5] = bytes(entry)
    for k in [j for j in range(1, 41)]:
        p8[k] = bytes([kw.get('other_club', 5), 20, 0, 0, 0, 0, kw.get('other6', 0), kw.get('other7', 1)])
    p8[7] = bytes([kw.get('club', 5), 20, 0, 0, 0, 0, kw.get('p6', 0), 0])
    values['side'] = [kw.get('side', 0)] * 40
    values['may_lose'] = [kw.get('may', 1)]
    values['present'] = [kw.get('present', 1)] * 40
    return state, {'index': 5}, values


HEAD = ['side', 'may_lose', 'event', 'sound', 'side', 'flags', 'remove', 'show', 'morale']
CLAIMS = [      # (name, the arguments of `named`, the events' names)
    ('a side that may not lose a player ends at the question', {'may': 0}, ['side', 'may_lose']),
    ('a human club is announced, flagged, removed and its mates are lowered, nothing is replaced', {'club': 3}, HEAD + ['side', 'present'] * 11),
    ('a computer club is also told (the notice) and looks for a replacement among present entries', {'club': 5}, HEAD + ['side', 'present'] * 11 + ['notice'] + ['side', 'present'] * 11),
    ('an absent entry of the other side is given the morale change', {'club': 3, 'present': 0}, HEAD + ['side', 'present', 'morale'] * 11),
    ('a computer club replaces the first fit player of the same state', {'club': 5, 'present': 0}, HEAD + ['side', 'present', 'morale'] * 11 + ['notice', 'side', 'present', 'side', 'side', 'replace']),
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
    counts = {}
    for state, args, values in cases:
        events, mem, _ = run_model(state, args, values)
        names = [e[0] for e in events]
        key = 'refused' if names == ['side', 'may_lose'] else 'human' if 'notice' not in names else 'replaced' if 'replace' in names else 'no replacement'
        counts[key] = counts.get(key, 0) + 1
    return {'schema': 'sent-off/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'outcomes': dict(sorted(counts.items())),
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T363 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T363 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code (outcomes {rec["outcomes"]}), {len(CLAIMS)} named claims, the record')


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
