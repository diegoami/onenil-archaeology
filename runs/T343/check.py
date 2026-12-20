#!/usr/bin/env python3
"""T343: the post-score strategy routines `0AB9:A23C(side)` and `0AB9:A4F2(arg)`: the listing they are run from, the rule the finding states (`model.py`) and the routines' own machine code run by Unicorn
(`strategy_oracle.py`) with what is another routine's stubbed.

    python3 runs/T343/check.py --check       the listing (digests, every cited instruction, the call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T343/check.py --record      write strategy-r0001.json (append-only: refuses to overwrite)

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


ORACLE = _load('strategy_oracle')
MODEL = _load('model')
RECORD = HERE / 'strategy-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'A23C'): ('seg_0AB9_16.asm', '766b1757c3b4dd81faa4d7dbbfe6cf98400548eb15df3e4decac1099af94aa62', 109),
    ('0AB9', 'A4F2'): ('seg_0AB9_16.asm', '8968831c01b09c893f447a7c35100029ee501855acb029d6ea780ddeb617d1ea', 103),
    ('1B55', '0E7A'): ('seg_1B55_02.asm', 'aab86009d4fae1ef3a4139f5facd3722c0e7f2a193e0fd72e5b638cf4551b8e8', 19),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
}
CITED = [   # (file, address, the listing's text): every instruction of A23C and A4F2
    ('seg_0AB9_16.asm', 'A23C', 'enter 6, 0'),
    ('seg_0AB9_16.asm', 'A240', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A243', 'cwde'),
    ('seg_0AB9_16.asm', 'A244', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A246', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A248', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_16.asm', 'A24D', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'A251', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A253', 'add di, 0xffc2'),
    ('seg_0AB9_16.asm', 'A257', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_16.asm', 'A25A', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_16.asm', 'A25D', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A260', 'cwde'),
    ('seg_0AB9_16.asm', 'A261', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A263', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A265', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A269', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A26C', 'cwde'),
    ('seg_0AB9_16.asm', 'A26D', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A26F', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A271', 'mov di, word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A275', 'mov al, byte ptr [di - 0x277b]'),
    ('seg_0AB9_16.asm', 'A279', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A27B', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A27D', 'mov al, byte ptr [di - 0x6c09]'),
    ('seg_0AB9_16.asm', 'A281', 'push ax'),
    ('seg_0AB9_16.asm', 'A282', 'call far 1998:0C23'),
    ('seg_0AB9_16.asm', 'A287', 'cmp byte ptr [bp + 4], 1'),
    ('seg_0AB9_16.asm', 'A28B', 'jne 0xa2b6'),
    ('seg_0AB9_16.asm', 'A28D', 'push 1'),
    ('seg_0AB9_16.asm', 'A28F', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A292', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A296', 'push es'),
    ('seg_0AB9_16.asm', 'A297', 'push di'),
    ('seg_0AB9_16.asm', 'A298', 'call far 232A:00D5'),
    ('seg_0AB9_16.asm', 'A29D', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A2A0', 'cwde'),
    ('seg_0AB9_16.asm', 'A2A1', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A2A3', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A2A5', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A2A9', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A2AC', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_16.asm', 'A2B0', 'push ax'),
    ('seg_0AB9_16.asm', 'A2B1', 'call far 1998:0C23'),
    ('seg_0AB9_16.asm', 'A2B6', 'cmp byte ptr [bp + 4], 0'),
    ('seg_0AB9_16.asm', 'A2BA', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A2BC', 'jne 0xa2bf'),
    ('seg_0AB9_16.asm', 'A2BE', 'inc ax'),
    ('seg_0AB9_16.asm', 'A2BF', 'cwde'),
    ('seg_0AB9_16.asm', 'A2C0', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A2C2', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A2C4', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A2C8', 'call far 1B55:265B'),
    ('seg_0AB9_16.asm', 'A2CD', 'push ax'),
    ('seg_0AB9_16.asm', 'A2CE', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A2D1', 'cwde'),
    ('seg_0AB9_16.asm', 'A2D2', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A2D4', 'mov al, byte ptr [di + 0xc66]'),
    ('seg_0AB9_16.asm', 'A2D8', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A2DA', 'push ax'),
    ('seg_0AB9_16.asm', 'A2DB', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A2DE', 'cwde'),
    ('seg_0AB9_16.asm', 'A2DF', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A2E1', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A2E3', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A2E7', 'call far 1B55:265B'),
    ('seg_0AB9_16.asm', 'A2EC', 'pop dx'),
    ('seg_0AB9_16.asm', 'A2ED', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'A2EF', 'pop dx'),
    ('seg_0AB9_16.asm', 'A2F0', 'cmp ax, dx'),
    ('seg_0AB9_16.asm', 'A2F2', 'jle 0xa333'),
    ('seg_0AB9_16.asm', 'A2F4', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_16.asm', 'A2F9', 'jmp 0xa2fe'),
    ('seg_0AB9_16.asm', 'A2FB', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A2FE', 'push 6'),
    ('seg_0AB9_16.asm', 'A300', 'call far 232A:076D'),
    ('seg_0AB9_16.asm', 'A305', 'push ax'),
    ('seg_0AB9_16.asm', 'A306', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A309', 'add di, 0x39'),
    ('seg_0AB9_16.asm', 'A30D', 'push es'),
    ('seg_0AB9_16.asm', 'A30E', 'push di'),
    ('seg_0AB9_16.asm', 'A30F', 'call far 232A:00D5'),
    ('seg_0AB9_16.asm', 'A314', 'cmp word ptr [bp - 2], 2'),
    ('seg_0AB9_16.asm', 'A318', 'jne 0xa2fb'),
    ('seg_0AB9_16.asm', 'A31A', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A31D', 'cwde'),
    ('seg_0AB9_16.asm', 'A31E', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A320', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A322', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A326', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A329', 'mov al, byte ptr es:[di + 0x39]'),
    ('seg_0AB9_16.asm', 'A32D', 'push ax'),
    ('seg_0AB9_16.asm', 'A32E', 'call far 1998:0C23'),
    ('seg_0AB9_16.asm', 'A333', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A336', 'cwde'),
    ('seg_0AB9_16.asm', 'A337', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A339', 'mov byte ptr [di - 0x2f34], 0'),
    ('seg_0AB9_16.asm', 'A33E', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A341', 'cwde'),
    ('seg_0AB9_16.asm', 'A342', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A344', 'mov byte ptr [di - 0x2f32], 0'),
    ('seg_0AB9_16.asm', 'A349', 'leave'),
    ('seg_0AB9_16.asm', 'A34A', 'ret 2'),
    ('seg_0AB9_16.asm', 'A4F2', 'enter 2, 0'),
    ('seg_0AB9_16.asm', 'A4F6', 'mov al, byte ptr [0xd0c5]'),
    ('seg_0AB9_16.asm', 'A4F9', 'cwde'),
    ('seg_0AB9_16.asm', 'A4FA', 'mov dx, ax'),
    ('seg_0AB9_16.asm', 'A4FC', 'mov al, byte ptr [0xd0c4]'),
    ('seg_0AB9_16.asm', 'A4FF', 'cwde'),
    ('seg_0AB9_16.asm', 'A500', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'A502', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_16.asm', 'A505', 'mov byte ptr [bp - 2], 0'),
    ('seg_0AB9_16.asm', 'A509', 'jmp 0xa50e'),
    ('seg_0AB9_16.asm', 'A50B', 'inc byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A50E', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A511', 'cwde'),
    ('seg_0AB9_16.asm', 'A512', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A514', 'shl di, 1'),
    ('seg_0AB9_16.asm', 'A516', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_16.asm', 'A51A', 'call far 1B55:0E7A'),
    ('seg_0AB9_16.asm', 'A51F', 'or al, al'),
    ('seg_0AB9_16.asm', 'A521', 'je 0xa526'),
    ('seg_0AB9_16.asm', 'A523', 'jmp 0xa5b1'),
    ('seg_0AB9_16.asm', 'A526', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_16.asm', 'A529', 'cwde'),
    ('seg_0AB9_16.asm', 'A52A', 'cdq'),
    ('seg_0AB9_16.asm', 'A52B', 'xor ax, dx'),
    ('seg_0AB9_16.asm', 'A52D', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'A52F', 'cmp ax, 2'),
    ('seg_0AB9_16.asm', 'A532', 'jge 0xa53d'),
    ('seg_0AB9_16.asm', 'A534', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A537', 'push ax'),
    ('seg_0AB9_16.asm', 'A538', 'call 0xa23c'),
    ('seg_0AB9_16.asm', 'A53B', 'jmp 0xa5b1'),
    ('seg_0AB9_16.asm', 'A53D', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_16.asm', 'A540', 'cwde'),
    ('seg_0AB9_16.asm', 'A541', 'cdq'),
    ('seg_0AB9_16.asm', 'A542', 'xor ax, dx'),
    ('seg_0AB9_16.asm', 'A544', 'sub ax, dx'),
    ('seg_0AB9_16.asm', 'A546', 'cmp ax, 2'),
    ('seg_0AB9_16.asm', 'A549', 'jne 0xa581'),
    ('seg_0AB9_16.asm', 'A54B', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_16.asm', 'A54F', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A551', 'jne 0xa554'),
    ('seg_0AB9_16.asm', 'A553', 'inc ax'),
    ('seg_0AB9_16.asm', 'A554', 'cwde'),
    ('seg_0AB9_16.asm', 'A555', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A557', 'mov dl, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_16.asm', 'A55B', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A55E', 'cwde'),
    ('seg_0AB9_16.asm', 'A55F', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A561', 'mov al, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_16.asm', 'A565', 'cmp al, dl'),
    ('seg_0AB9_16.asm', 'A567', 'jbe 0xa575'),
    ('seg_0AB9_16.asm', 'A569', 'push 0'),
    ('seg_0AB9_16.asm', 'A56B', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A56E', 'push ax'),
    ('seg_0AB9_16.asm', 'A56F', 'push bp'),
    ('seg_0AB9_16.asm', 'A570', 'call 0xa34d'),
    ('seg_0AB9_16.asm', 'A573', 'jmp 0xa57f'),
    ('seg_0AB9_16.asm', 'A575', 'push 1'),
    ('seg_0AB9_16.asm', 'A577', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A57A', 'push ax'),
    ('seg_0AB9_16.asm', 'A57B', 'push bp'),
    ('seg_0AB9_16.asm', 'A57C', 'call 0xa34d'),
    ('seg_0AB9_16.asm', 'A57F', 'jmp 0xa5b1'),
    ('seg_0AB9_16.asm', 'A581', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_16.asm', 'A585', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A587', 'jne 0xa58a'),
    ('seg_0AB9_16.asm', 'A589', 'inc ax'),
    ('seg_0AB9_16.asm', 'A58A', 'cwde'),
    ('seg_0AB9_16.asm', 'A58B', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A58D', 'mov dl, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_16.asm', 'A591', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A594', 'cwde'),
    ('seg_0AB9_16.asm', 'A595', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A597', 'mov al, byte ptr [di - 0x2f3c]'),
    ('seg_0AB9_16.asm', 'A59B', 'cmp al, dl'),
    ('seg_0AB9_16.asm', 'A59D', 'jbe 0xa5a9'),
    ('seg_0AB9_16.asm', 'A59F', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A5A2', 'push ax'),
    ('seg_0AB9_16.asm', 'A5A3', 'push bp'),
    ('seg_0AB9_16.asm', 'A5A4', 'call 0xa464'),
    ('seg_0AB9_16.asm', 'A5A7', 'jmp 0xa5b1'),
    ('seg_0AB9_16.asm', 'A5A9', 'mov al, byte ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A5AC', 'push ax'),
    ('seg_0AB9_16.asm', 'A5AD', 'push bp'),
    ('seg_0AB9_16.asm', 'A5AE', 'call 0xa3d6'),
    ('seg_0AB9_16.asm', 'A5B1', 'cmp byte ptr [bp - 2], 1'),
    ('seg_0AB9_16.asm', 'A5B5', 'je 0xa5ba'),
    ('seg_0AB9_16.asm', 'A5B7', 'jmp 0xa50b'),
    ('seg_0AB9_16.asm', 'A5BA', 'leave'),
    ('seg_0AB9_16.asm', 'A5BB', 'ret 2'),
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


CALL_SITES = {      # the routine: (the operand's pattern, the sites in the whole listing)
    'A23C': (r'call 0x(?:ffff)?a23c\b', [('seg_0AB9_16.asm', 'A372'), ('seg_0AB9_16.asm', 'A538'), ('seg_0AB9_21.asm', 'E2B9')]),
    'A4F2': (r'call 0x(?:ffff)?a4f2\b', [('seg_0AB9_09.asm', '5303')]),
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


FUZZ = [(1, 200), (2, 200)]
DATA = ORACLE.data()
CLUBS = (5, 9, 20)


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def update_case(rng):
    a, b = rng.sample(CLUBS, 2)
    side = rng.choice([0, 1])
    clubs = {c: bytes(rng.randrange(256) for _ in range(62)) for c in CLUBS}
    ds = {0xD6E4: a.to_bytes(2, 'little') + b.to_bytes(2, 'little'), 0xC66: bytes([rng.choice([0, 1, 5, 40, 200, 255]), rng.choice([0, 1, 5, 40, 200, 255])]),
          0xD885 + a: bytes([rng.randrange(0, 40)]), 0xD885 + b: bytes([rng.randrange(0, 40)]),
          0xD0CC: bytes([rng.randrange(1, 256), rng.randrange(1, 256)]), 0xD0CE: bytes([rng.randrange(1, 256), rng.randrange(1, 256)])}
    pairs = [(0, 0), (100, 100), (300, 100), (100, 300), (65535, 1), (1, 65535), (32767, 0), (0, 32768), (rng.randrange(65536), rng.randrange(65536))]
    opposite, own = rng.choice(pairs)
    values = {'strength': [opposite, own], 'random': [rng.randrange(1, 7), rng.randrange(1, 7)]}
    return {'clubs': clubs, 'ds': ds}, side, values


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'setter':
            out.append((name, (w[0], w[1])))
        elif name == 'step_a':
            out.append((name, (w[2], w[1])))
        elif name in ('step_b', 'step_c'):
            out.append((name, (w[1],)))
        else:
            out.append((name, w))
    return out


def update_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, side, values) in enumerate(cases if cases is not None else [update_case(random.Random(seed * 7919 + i)) for seed, count in FUZZ[:1] for i in range(count)]):
        out = ORACLE.update(side, state, {k: list(v) for k, v in values.items()})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        data = image(state)
        try:
            events, flags, c, e = model.update(state, data, side, {k: list(v) for k, v in values.items()})
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        club = data[0xD6E4 + 2 * side]
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        if out['clubs'][62 * (club - 1) + 0x39] != flags or out['ds'][0xD0CC + side] != c or out['ds'][0xD0CE + side] != e:
            problems.append(f'case {n}: byte +0x39 {out["clubs"][62 * (club - 1) + 0x39]}, D0CC/D0CE {out["ds"][0xD0CC + side]}/{out["ds"][0xD0CE + side]}; the model says {flags}, {c}, {e}')
        other = 1 - side
        if out['ds'][0xD0CC + other] != state['ds'][0xD0CC][other] or out['ds'][0xD0CE + other] != state['ds'][0xD0CE][other]:
            problems.append(f'case {n}: the other side\'s D0CC/D0CE changed')
    return problems


def choose_case(rng):
    a, b = rng.choice([(5, 9), (5, 20), (20, 9), (20, 20)])
    d0 = rng.randrange(256)
    delta = rng.choice([0, 1, 2, 3, 4, 126, 127, 128, 129, 254, 255, rng.randrange(256)])
    d1 = (d0 - delta) & 0xFF
    ds = {0xD6E4: a.to_bytes(2, 'little') + b.to_bytes(2, 'little'), 0xD0C4: bytes([d0, d1]),
          0xDCBA: bytes([rng.choice([5, 0, 20, 9]), rng.choice([0, 9, 5])])}
    return {'ds': ds}


def choose_problems(model=MODEL, cases=None):
    problems = []
    for n, state in enumerate(cases if cases is not None else [choose_case(random.Random(seed * 104729 + i)) for seed, count in FUZZ[1:2] for i in range(count)]):
        out = ORACLE.choose(state)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events = model.choose(image(state))
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
    return problems


def all_problems(model=MODEL):
    return update_problems(model) + choose_problems(model)


def base_update(side=1, club=5, other=9, flags=0, limit=0, strength=(100, 150), draws=(2, 4)):
    rec = bytearray(62)
    rec[0x39] = flags
    cl = {club: bytes(rec), other: bytes(62)}
    order = (club, other) if side == 0 else (other, club)
    ds = {0xD6E4: order[0].to_bytes(2, 'little') + order[1].to_bytes(2, 'little'), 0xC66: bytes([limit, limit]), 0xD885 + club: bytes([3]), 0xD885 + other: bytes([4]),
          0xD0CC: bytes([7, 7]), 0xD0CE: bytes([8, 8])}
    return {'clubs': cl, 'ds': ds}, side, {'strength': list(strength), 'random': list(draws)}


def claim_problems(model=MODEL):
    """Named cases of `A23C`: the side 1 adds the flag 1 first; the strength test is `own - limit > opposite` (signed); a win by more than the limit draws two flags; the counters are cleared.
    And of `A4F2`: the three bands of the score difference, the human sides skipped, the above/below flag."""
    problems = []
    cases = [
        ('side 0: no flag 1, one setter call, no draws (own 150 - 0 > opposite 100 draws twice)', base_update(side=0, strength=(100, 90))),
        ('side 1: the flag 1 is included first (two setter calls) and the strength is not enough', base_update(side=1, strength=(100, 90))),
        ('own - limit = opposite + 1: two random flags and a third setter call', base_update(side=1, limit=10, strength=(100, 111), draws=(6, 3))),
        ('own - limit = opposite: nothing more', base_update(side=1, limit=10, strength=(100, 110))),
        ('the limit makes a negative difference: signed compare', base_update(side=1, limit=200, strength=(65000, 100))),
    ]
    for name, (state, side, values) in cases:
        out = ORACLE.update(side, state, {k: list(v) for k, v in values.items()})
        data = image(state)
        events, flags, _, _ = model.update(state, data, side, {k: list(v) for k, v in values.items()})
        if machine_events(out['events']) != events:
            problems.append(f'{name}: machine {machine_events(out["events"])}, model {events}')
        problems += [f'{name}: {p}' for p in update_problems(model, [(state, side, values)])]
    state, side, values = base_update(side=1, limit=10, strength=(100, 111), draws=(6, 3))
    got = machine_events(ORACLE.update(side, state, values)['events'])
    names = [e[0] for e in got]
    if names != ['setter', 'setter', 'strength', 'strength', 'random', 'random', 'setter']:
        problems.append(f'the winning case calls {names}')
    for delta, want in ((0, ['update', 'update']), (1, ['update', 'update']), (2, ['step_a', 'step_a']), (3, ['step_c', 'step_b']), (255, ['update', 'update']), (254, ['step_a', 'step_a'])):
        ds = {0xD6E4: (5).to_bytes(2, 'little') + (20).to_bytes(2, 'little'), 0xD0C4: bytes([100, (100 - delta) & 0xFF]), 0xDCBA: bytes([0, 0])}
        state = {'ds': ds}
        got = [e[0] for e in machine_events(ORACLE.choose(state)['events'])]
        if got != want:
            problems.append(f'A4F2 with the difference {delta}: {got}, the claim is {want}')
        problems += [f'A4F2 {delta}: {p}' for p in choose_problems(model, [state])]
    human = {'ds': {0xD6E4: (5).to_bytes(2, 'little') + (20).to_bytes(2, 'little'), 0xD0C4: bytes([100, 100]), 0xDCBA: bytes([5, 0])}}
    if [e[0] for e in machine_events(ORACLE.choose(human)['events'])] != ['update']:
        problems.append('a human side is not skipped')
    problems += choose_problems(model, [human])
    return problems


def build_record():
    stats = {}
    cases = [update_case(random.Random(seed * 7919 + i)) for seed, count in FUZZ[:1] for i in range(count)]
    wins = 0
    for state, side, values in cases:
        events, flags, _, _ = MODEL.update(state, image(state), side, {k: list(v) for k, v in values.items()})
        wins += any(e[0] == 'random' for e in events)
    stats['update'] = {'cases': len(cases), 'with_draws': wins}
    cases = [choose_case(random.Random(seed * 104729 + i)) for seed, count in FUZZ[1:2] for i in range(count)]
    counts = {}
    for state in cases:
        for e in MODEL.choose(image(state)):
            counts[e[0]] = counts.get(e[0], 0) + 1
    stats['choose'] = {'cases': len(cases), 'calls': dict(sorted(counts.items()))}
    return {'schema': 'strategy/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], **stats,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T343 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T343 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["update"]["cases"] + rec["choose"]["cases"]} random cases against the machine code '
          f'({rec["update"]["with_draws"]} draw flags), the named claims, the record')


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
