#!/usr/bin/env python3
"""T375: two scene-entry routines of the watched engine, `0AB9:1A4C` (an attribute of the entry's player or club by a number) and `1AE2` (the rating of the entry's player for a number): the listing they are
run from, the rule the finding states (`model.py`) and their machine code run by Unicorn (`scene_oracle.py`) with what is another routine's stubbed.""" 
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
    spec = importlib.util.spec_from_file_location(f't375_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('scene_oracle')
MODEL = _load('model')
RECORD = HERE / 'scene-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1A4C'): ('seg_0AB9_03.asm', '6cf3cb08fae4302cc0eafc976910ec2487e8090f6cc0b4ffa7f20e1e5786c451', 57),
    ('0AB9', '1AE2'): ('seg_0AB9_03.asm', '6f68282d4e72dfac009755b21e695c9f2e9749645f4ef170ba5ca5fda0da83a0', 94),
}
CITED = [   # (file, address, the listing's text): every instruction of 1A4C and 1AE2
    ('seg_0AB9_03.asm', '1A4C', 'enter 2, 0'),
    ('seg_0AB9_03.asm', '1A50', 'cmp word ptr [bp + 0xa], 4'),
    ('seg_0AB9_03.asm', '1A54', 'jne 0x1a63'),
    ('seg_0AB9_03.asm', '1A56', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_03.asm', '1A5B', 'jne 0x1a63'),
    ('seg_0AB9_03.asm', '1A5D', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_03.asm', '1A61', 'jmp 0x1adb'),
    ('seg_0AB9_03.asm', '1A63', 'cmp word ptr [bp + 0xa], 5'),
    ('seg_0AB9_03.asm', '1A67', 'jae 0x1ab0'),
    ('seg_0AB9_03.asm', '1A69', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1A6C', 'add ax, 4'),
    ('seg_0AB9_03.asm', '1A6F', 'push ax'),
    ('seg_0AB9_03.asm', '1A70', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1A73', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_03.asm', '1A78', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_03.asm', '1A7C', 'add di, ax'),
    ('seg_0AB9_03.asm', '1A7E', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_03.asm', '1A82', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1A84', 'push ax'),
    ('seg_0AB9_03.asm', '1A85', 'call far 24BC:0259'),
    ('seg_0AB9_03.asm', '1A8A', 'or al, al'),
    ('seg_0AB9_03.asm', '1A8C', 'je 0x1ab0'),
    ('seg_0AB9_03.asm', '1A8E', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1A91', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1A94', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_03.asm', '1A99', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_03.asm', '1A9D', 'add di, ax'),
    ('seg_0AB9_03.asm', '1A9F', 'mov al, byte ptr es:[di + 0xa]'),
    ('seg_0AB9_03.asm', '1AA3', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1AA5', 'push ax'),
    ('seg_0AB9_03.asm', '1AA6', 'call far 24BC:0259'),
    ('seg_0AB9_03.asm', '1AAB', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1AAE', 'jmp 0x1adb'),
    ('seg_0AB9_03.asm', '1AB0', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1AB3', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1AB6', 'push es'),
    ('seg_0AB9_03.asm', '1AB7', 'push di'),
    ('seg_0AB9_03.asm', '1AB8', 'push cs'),
    ('seg_0AB9_03.asm', '1AB9', 'call 0x1cbb'),
    ('seg_0AB9_03.asm', '1ABC', 'cwde'),
    ('seg_0AB9_03.asm', '1ABD', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1ABF', 'shl di, 1'),
    ('seg_0AB9_03.asm', '1AC1', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_03.asm', '1AC6', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_03.asm', '1ACA', 'add di, ax'),
    ('seg_0AB9_03.asm', '1ACC', 'mov al, byte ptr es:[di - 5]'),
    ('seg_0AB9_03.asm', '1AD0', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1AD2', 'push ax'),
    ('seg_0AB9_03.asm', '1AD3', 'call far 24BC:0259'),
    ('seg_0AB9_03.asm', '1AD8', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_03.asm', '1ADB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_03.asm', '1ADE', 'leave'),
    ('seg_0AB9_03.asm', '1ADF', 'retf 6'),
    ('seg_0AB9_03.asm', '1AE2', 'enter 0xa, 0'),
    ('seg_0AB9_03.asm', '1AE6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1AE9', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_03.asm', '1AEE', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_03.asm', '1AF2', 'add di, ax'),
    ('seg_0AB9_03.asm', '1AF4', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_03.asm', '1AF7', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_03.asm', '1AFA', 'cmp byte ptr es:[di + 6], 0x20'),
    ('seg_0AB9_03.asm', '1AFF', 'jge 0x1b0c'),
    ('seg_0AB9_03.asm', '1B01', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_03.asm', '1B05', 'cwde'),
    ('seg_0AB9_03.asm', '1B06', 'inc ax'),
    ('seg_0AB9_03.asm', '1B07', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1B0A', 'jmp 0x1b3f'),
    ('seg_0AB9_03.asm', '1B0C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1B0F', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_03.asm', '1B13', 'shl ax, 3'),
    ('seg_0AB9_03.asm', '1B16', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_03.asm', '1B1A', 'add di, ax'),
    ('seg_0AB9_03.asm', '1B1C', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_03.asm', '1B1F', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1B21', 'cmp ax, word ptr [0xd6e6]'),
    ('seg_0AB9_03.asm', '1B25', 'mov al, 0'),
    ('seg_0AB9_03.asm', '1B27', 'jne 0x1b2a'),
    ('seg_0AB9_03.asm', '1B29', 'inc ax'),
    ('seg_0AB9_03.asm', '1B2A', 'cwde'),
    ('seg_0AB9_03.asm', '1B2B', 'mov di, ax'),
    ('seg_0AB9_03.asm', '1B2D', 'cmp byte ptr [di - 0x2e32], 0'),
    ('seg_0AB9_03.asm', '1B32', 'jne 0x1b3a'),
    ('seg_0AB9_03.asm', '1B34', 'add word ptr [bp - 4], 0x20'),
    ('seg_0AB9_03.asm', '1B38', 'jmp 0x1b3f'),
    ('seg_0AB9_03.asm', '1B3A', 'xor ax, ax'),
    ('seg_0AB9_03.asm', '1B3C', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1B3F', 'cmp word ptr [bp + 0xa], 0x15'),
    ('seg_0AB9_03.asm', '1B43', 'jb 0x1b4b'),
    ('seg_0AB9_03.asm', '1B45', 'add word ptr [bp - 4], 0x20'),
    ('seg_0AB9_03.asm', '1B49', 'jmp 0x1b56'),
    ('seg_0AB9_03.asm', '1B4B', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_03.asm', '1B4E', 'mov al, byte ptr es:[di + 8]'),
    ('seg_0AB9_03.asm', '1B52', 'cwde'),
    ('seg_0AB9_03.asm', '1B53', 'add word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1B56', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1B59', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_03.asm', '1B5D', 'push word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1B60', 'call 0xffff9f6e'),
    ('seg_0AB9_03.asm', '1B63', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_03.asm', '1B66', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1B69', 'cmp byte ptr es:[di + 0x16], 0'),
    ('seg_0AB9_03.asm', '1B6E', 'je 0x1b78'),
    ('seg_0AB9_03.asm', '1B70', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1B73', 'shr ax, 1'),
    ('seg_0AB9_03.asm', '1B75', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_03.asm', '1B78', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1B7B', 'shr ax, 2'),
    ('seg_0AB9_03.asm', '1B7E', 'mov cx, ax'),
    ('seg_0AB9_03.asm', '1B80', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1B83', 'mul word ptr [bp - 6]'),
    ('seg_0AB9_03.asm', '1B86', 'shr ax, 8'),
    ('seg_0AB9_03.asm', '1B89', 'add ax, cx'),
    ('seg_0AB9_03.asm', '1B8B', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1B8E', 'mov di, word ptr [bp + 0xa]'),
    ('seg_0AB9_03.asm', '1B91', 'cmp byte ptr [di + 0x9fb], 0'),
    ('seg_0AB9_03.asm', '1B96', 'je 0x1ba4'),
    ('seg_0AB9_03.asm', '1B98', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1B9B', 'mov al, byte ptr es:[di + 0x12]'),
    ('seg_0AB9_03.asm', '1B9F', 'xor ah, ah'),
    ('seg_0AB9_03.asm', '1BA1', 'add word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1BA4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_03.asm', '1BA7', 'cmp byte ptr es:[di + 7], 0xc'),
    ('seg_0AB9_03.asm', '1BAC', 'jae 0x1bbe'),
    ('seg_0AB9_03.asm', '1BAE', 'cmp byte ptr [0xd29], 0'),
    ('seg_0AB9_03.asm', '1BB3', 'je 0x1bbe'),
    ('seg_0AB9_03.asm', '1BB5', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1BB8', 'shr ax, 4'),
    ('seg_0AB9_03.asm', '1BBB', 'add word ptr [bp - 4], ax'),
    ('seg_0AB9_03.asm', '1BBE', 'cmp word ptr [bp - 4], 1'),
    ('seg_0AB9_03.asm', '1BC2', 'jae 0x1bc9'),
    ('seg_0AB9_03.asm', '1BC4', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_03.asm', '1BC9', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1BCC', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_03.asm', '1BCF', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_03.asm', '1BD2', 'leave'),
    ('seg_0AB9_03.asm', '1BD3', 'retf 6'),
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
    '1A4C': ('call 0x(?:1a4c|11a4c|ffff1a4c)\\b', [('seg_0AB9_04.asm', '2333'), ('seg_0AB9_05.asm', '3299'), ('seg_0AB9_06.asm', '342F'), ('seg_0AB9_06.asm', '3480'), ('seg_0AB9_06.asm', '34BF'), ('seg_0AB9_06.asm', '34F5'), ('seg_0AB9_06.asm', '352E'), ('seg_0AB9_06.asm', '3542'), ('seg_0AB9_06.asm', '38ED'), ('seg_0AB9_06.asm', '393D'), ('seg_0AB9_06.asm', '3A70'), ('seg_0AB9_06.asm', '3AC5'), ('seg_0AB9_06.asm', '3AD5'), ('seg_0AB9_06.asm', '3B85'), ('seg_0AB9_06.asm', '3C43'), ('seg_0AB9_06.asm', '3C84'), ('seg_0AB9_07.asm', '401F'), ('seg_0AB9_07.asm', '4475'), ('seg_0AB9_20.asm', 'DC8A')]),
    '1AE2': ('call 0x(?:1ae2|11ae2|ffff1ae2)\\b', [('seg_0AB9_02.asm', '14FC'), ('seg_0AB9_02.asm', '1509'), ('seg_0AB9_03.asm', '1BFD'), ('seg_0AB9_04.asm', '27CB'), ('seg_0AB9_05.asm', '2BDC'), ('seg_0AB9_05.asm', '2F49'), ('seg_0AB9_06.asm', '37B9'), ('seg_0AB9_06.asm', '37CE'), ('seg_0AB9_06.asm', '37E2'), ('seg_0AB9_06.asm', '37F7'), ('seg_0AB9_07.asm', '41A4'), ('seg_0AB9_07.asm', '41F5'), ('seg_0AB9_08.asm', '4874'), ('seg_0AB9_08.asm', '4886'), ('seg_0AB9_08.asm', '48AE'), ('seg_0AB9_08.asm', '48C0'), ('seg_0AB9_08.asm', '4977'), ('seg_0AB9_08.asm', '49A2'), ('seg_0AB9_08.asm', '49F0'), ('seg_0AB9_09.asm', '55CB'), ('seg_0AB9_13.asm', '82D7'), ('seg_0AB9_13.asm', '82FF'), ('seg_0AB9_20.asm', 'DC6E'), ('seg_0AB9_20.asm', 'DC7A')]),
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
KINDS = ('attribute', 'strength')
FILL = 0x37


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(kind, rng):
    clubs = {}
    for c in (3, 5, 9):
        rec = bytearray(rng.randrange(256) for _ in range(62))
        clubs[c] = bytes(rec)
    pid = rng.randrange(1, 12) | rng.choice([0, 0x100, 0x200])
    ids = [j | h for j in range(0, 13) for h in (0, 0x100, 0x200)]
    p15 = {k: bytes(rng.randrange(256) for _ in range(15)) for k in ids}
    for k in ids:
        if rng.random() < 0.4:
            p15[k] = p15[k][:6] + bytes([rng.choice([0x1E, 0x1F, 0x20, 0x21, 0x7F, 0x80, 0xFF])]) + p15[k][7:]
    p8 = {k: bytes([rng.choice([3, 5, 9]), 20, 0, 0, 0, 0, 0, 0]) for k in ids}
    index = rng.randrange(1, 23)
    entry = bytearray(rng.randrange(256) for _ in range(0x19))
    entry[0xE:0x10] = pid.to_bytes(2, 'little')
    entry[0x16] = rng.choice([0, 0, 1])
    entry[7] = rng.choice([0, 5, 11, 12, 13, 200])
    ds = {0xCCEF + 0x19 * index: bytes(entry), 0xD6DD: bytes([rng.choice([0, 1])]), 0xD6E4: bytes([rng.choice([3, 5, 9]), 0, rng.choice([3, 5, 9]), 0]),
          0xD6E6: bytes([rng.choice([3, 5, 9]), 0]), 0xD1CE: bytes([rng.choice([0, 1]), rng.choice([0, 1])]), 0xD29: bytes([rng.choice([0, 1])]),
          0x9FB: bytes(rng.choice([0, 0, 1]) for _ in range(40))}
    state = {'p8': p8, 'p15': p15, 'clubs': clubs, 'game': bytes(0x40), 'ds': ds, 'stack': {0: bytes([FILL]) * 0xFFF0}}
    number = rng.choice([0, 1, 2, 3, 4, 5, 6, 0x14, 0x15, 0x16, 30, 39])
    values = {'count': [rng.choice([0, 0, 1, 2, 0x100, rng.randrange(256)]) for _ in range(3)], 'side': [rng.choice([0, 1])], 'rate': [rng.choice([0, 1, 100, 255, 256, 1000, 4000, rng.randrange(65536)])]}
    return kind, state, {'index': index, 'number': number, 'entry': bytes(entry)}, values


def run_machine(kind, state, args, values):
    v = {k: list(x) for k, x in values.items()}
    f = ORACLE.attribute if kind == 'attribute' else ORACLE.strength
    return f(args['index'], args['number'], state, v)


def run_model(kind, state, args, values, model=MODEL):
    v = {k: list(x) for k, x in values.items()}
    data = image(state)
    if kind == 'attribute':
        return model.attribute(state, data, args['entry'], args['number'], v)
    return model.strength(state, data, args['entry'], args['number'], v, FILL * 0x101)


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'count':
            out.append((name, (w[0] & 0xFF, w[1])))           # AL pushed with an unset high byte
        elif name == 'rate':
            out.append((name, (w[0], w[1])))
        else:
            out.append((name, ()))
    return out


def problems_of(kind, state, args, values, model=MODEL, label=''):
    out = run_machine(kind, state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, answer = run_model(kind, state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    if machine_events(out['events']) != events:
        problems.append(f'{label}: events {machine_events(out["events"])} != model {events}')
    got = out['ax'] & (0xFF if kind == 'attribute' else 0xFFFF)
    if got != answer:
        problems.append(f'{label}: the answer is {got}, the model says {answer}')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(kind, random.Random(seed * 7919 + i * 2 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, args, values) in enumerate(cases):
        problems += problems_of(kind, state, args, values, model, f'case {n} ({kind})')
    return problems


def named(kind, **kw):
    """A hand-made state: the player 3 with `p15` bytes `kw`; number `number`."""
    _, state, args, values = case(kind, random.Random(1))
    entry = bytearray(args['entry'])
    entry[0xE:0x10] = (3).to_bytes(2, 'little')
    entry[0x16], entry[7], entry[0x12] = kw.get('half', 0), kw.get('byte7', 20), 5
    state['ds'][0xCCEF + 0x19 * args['index']] = bytes(entry)
    args = dict(args, entry=bytes(entry), number=kw.get('number', 2))
    rec = bytearray(15)
    rec[6], rec[8], rec[0xA] = kw.get('b6', 10), kw.get('b8', 2), 9
    state['p15'][3] = bytes(rec)
    state['p8'][3] = bytes([5, 20, 0, 0, 0, 0, 0, 0])
    state['ds'][0xD6DD] = bytes([kw.get('d6dd', 1)])
    state['ds'][0xD29] = bytes([0])
    state['ds'][0x9FB] = bytes(40)
    values['count'] = [kw.get('first', 1), 77, 88]
    values['rate'] = [kw.get('rate', 256)]
    return kind, state, args, values


CLAIMS = [      # (name, kind, the arguments of `named`, the events' names)
    ('the attribute 4 is 0 while DS:D6DD is 0', 'attribute', {'number': 4, 'd6dd': 0}, []),
    ('a player attribute asks the number + 4 first and the number when that answers', 'attribute', {'number': 2, 'first': 1}, ['count', 'count']),
    ('the club attribute is used when the player one asks nothing', 'attribute', {'number': 2, 'first': 0}, ['count', 'side', 'count']),
    ('a number from 5 is the club attribute', 'attribute', {'number': 7}, ['side', 'count']),
    ('a rating is scaled by the 9F6E value', 'strength', {'rate': 256}, ['rate']),
    ('a rating of a flagged entry halves the value', 'strength', {'half': 1, 'rate': 400}, ['rate']),
    ('a rating is at least 1', 'strength', {'b6': 0xFF, 'rate': 0, 'number': 0x16, 'byte7': 200}, ['rate']),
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
    cases = [case(kind, random.Random(seed * 7919 + i * 2 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    counts = {k: 0 for k in KINDS}
    hist = {'floor 1': 0, 'attribute from the club': 0}
    for kind, state, args, values in cases:
        counts[kind] += 1
        events, answer = run_model(kind, state, args, values)
        if kind == 'strength' and answer == 1:
            hist['floor 1'] += 1
        if kind == 'attribute' and 'side' in [e[0] for e in events]:
            hist['attribute from the club'] += 1
    return {'schema': 'scene/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': counts, 'reached': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T375 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T375 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code {rec["cases"]} (reached {rec["reached"]}), {len(CLAIMS)} named claims, the record')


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
