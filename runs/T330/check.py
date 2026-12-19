#!/usr/bin/env python3
"""T330: the goal routine of the match engine `0AB9:5083` (the goal list of the side, the scorers' counters, the coin of the score's side): the listing it is run from, the rule against the record.

    python3 runs/T330/check.py --check       the listing (the digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random states
                                             (the data windows, the 15-byte rows, the calls to the routines outside the batch, the stack), the record
    python3 runs/T330/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't330_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '5083'): ('seg_0AB9_09.asm', 'c5508fa0e62f7f206158ea3e244519403ac577b81fcbfa57981de8c1b191ed3a', 193),
}
CITED = [   # (file, address, the listing's text): every instruction of `5083`, and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_09.asm', '5083', 'enter 0x10, 0'),
    ('seg_0AB9_09.asm', '5087', 'imul di, word ptr [bp + 6], 0x19'),
    ('seg_0AB9_09.asm', '508B', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '508F', 'push ds'),
    ('seg_0AB9_09.asm', '5090', 'pop es'),
    ('seg_0AB9_09.asm', '5091', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_09.asm', '5094', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_09.asm', '5097', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '509C', 'je 0x50a5'),
    ('seg_0AB9_09.asm', '509E', 'push 0x27'),
    ('seg_0AB9_09.asm', '50A0', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '50A3', 'jmp 0x50ec'),
    ('seg_0AB9_09.asm', '50A5', 'push 0x26'),
    ('seg_0AB9_09.asm', '50A7', 'call 0x1db7'),
    ('seg_0AB9_09.asm', '50AA', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_09.asm', '50AF', 'je 0x50ec'),
    ('seg_0AB9_09.asm', '50B1', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '50B4', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_09.asm', '50B8', 'shl ax, 3'),
    ('seg_0AB9_09.asm', '50BB', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_09.asm', '50BF', 'add di, ax'),
    ('seg_0AB9_09.asm', '50C1', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_09.asm', '50C6', 'je 0x50ec'),
    ('seg_0AB9_09.asm', '50C8', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '50CB', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_09.asm', '50D0', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_09.asm', '50D4', 'add di, ax'),
    ('seg_0AB9_09.asm', '50D6', 'inc word ptr es:[di + 2]'),
    ('seg_0AB9_09.asm', '50DA', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '50DD', 'imul ax, word ptr es:[di + 0xe], 0xf'),
    ('seg_0AB9_09.asm', '50E2', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_09.asm', '50E6', 'add di, ax'),
    ('seg_0AB9_09.asm', '50E8', 'inc byte ptr es:[di + 5]'),
    ('seg_0AB9_09.asm', '50EC', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '50F1', 'je 0x5102'),
    ('seg_0AB9_09.asm', '50F3', 'push -1'),
    ('seg_0AB9_09.asm', '50F5', 'push 1'),
    ('seg_0AB9_09.asm', '50F7', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '50FA', 'push es'),
    ('seg_0AB9_09.asm', '50FB', 'push di'),
    ('seg_0AB9_09.asm', '50FC', 'push cs'),
    ('seg_0AB9_09.asm', '50FD', 'call 0x67d0'),
    ('seg_0AB9_09.asm', '5100', 'jmp 0x512b'),
    ('seg_0AB9_09.asm', '5102', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5105', 'mov ax, word ptr es:[di + 0xe]'),
    ('seg_0AB9_09.asm', '5109', 'shl ax, 3'),
    ('seg_0AB9_09.asm', '510C', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_09.asm', '5110', 'add di, ax'),
    ('seg_0AB9_09.asm', '5112', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_09.asm', '5116', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5118', 'mov di, ax'),
    ('seg_0AB9_09.asm', '511A', 'mov al, byte ptr [di + 0xd1a]'),
    ('seg_0AB9_09.asm', '511E', 'cwde'),
    ('seg_0AB9_09.asm', '511F', 'push ax'),
    ('seg_0AB9_09.asm', '5120', 'push 1'),
    ('seg_0AB9_09.asm', '5122', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5125', 'push es'),
    ('seg_0AB9_09.asm', '5126', 'push di'),
    ('seg_0AB9_09.asm', '5127', 'push cs'),
    ('seg_0AB9_09.asm', '5128', 'call 0x67d0'),
    ('seg_0AB9_09.asm', '512B', 'cmp byte ptr [bp + 8], 0'),
    ('seg_0AB9_09.asm', '512F', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5131', 'jne 0x5134'),
    ('seg_0AB9_09.asm', '5133', 'inc ax'),
    ('seg_0AB9_09.asm', '5134', 'cwde'),
    ('seg_0AB9_09.asm', '5135', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5137', 'shl di, 1'),
    ('seg_0AB9_09.asm', '5139', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_09.asm', '513E', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_09.asm', '5142', 'add di, ax'),
    ('seg_0AB9_09.asm', '5144', 'mov ax, word ptr es:[di - 0x3e]'),
    ('seg_0AB9_09.asm', '5148', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_09.asm', '514B', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '514E', 'shl ax, 3'),
    ('seg_0AB9_09.asm', '5151', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_09.asm', '5155', 'add di, ax'),
    ('seg_0AB9_09.asm', '5157', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_09.asm', '515A', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_09.asm', '515D', 'imul ax, word ptr [bp - 2], 0xf'),
    ('seg_0AB9_09.asm', '5161', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_09.asm', '5165', 'add di, ax'),
    ('seg_0AB9_09.asm', '5167', 'mov word ptr [bp - 0x10], di'),
    ('seg_0AB9_09.asm', '516A', 'mov word ptr [bp - 0xe], es'),
    ('seg_0AB9_09.asm', '516D', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_0AB9_09.asm', '5172', 'je 0x5189'),
    ('seg_0AB9_09.asm', '5174', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_09.asm', '5177', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_09.asm', '517C', 'jne 0x5189'),
    ('seg_0AB9_09.asm', '517E', 'les di, ptr [bp - 0x10]'),
    ('seg_0AB9_09.asm', '5181', 'inc byte ptr es:[di + 5]'),
    ('seg_0AB9_09.asm', '5185', 'inc word ptr es:[di + 2]'),
    ('seg_0AB9_09.asm', '5189', 'push -1'),
    ('seg_0AB9_09.asm', '518B', 'call far 24BC:0D3F'),
    ('seg_0AB9_09.asm', '5190', 'push ax'),
    ('seg_0AB9_09.asm', '5191', 'cmp byte ptr [bp + 8], 0'),
    ('seg_0AB9_09.asm', '5195', 'mov al, 0'),
    ('seg_0AB9_09.asm', '5197', 'jne 0x519a'),
    ('seg_0AB9_09.asm', '5199', 'inc ax'),
    ('seg_0AB9_09.asm', '519A', 'cwde'),
    ('seg_0AB9_09.asm', '519B', 'mov di, ax'),
    ('seg_0AB9_09.asm', '519D', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_09.asm', '51A1', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '51A3', 'inc ax'),
    ('seg_0AB9_09.asm', '51A4', 'imul di, ax, 0x19'),
    ('seg_0AB9_09.asm', '51A7', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '51AB', 'push ds'),
    ('seg_0AB9_09.asm', '51AC', 'push di'),
    ('seg_0AB9_09.asm', '51AD', 'push cs'),
    ('seg_0AB9_09.asm', '51AE', 'call 0x67d0'),
    ('seg_0AB9_09.asm', '51B1', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '51B4', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_09.asm', '51B7', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '51BC', 'je 0x51ca'),
    ('seg_0AB9_09.asm', '51BE', 'cmp byte ptr [bp + 8], 0'),
    ('seg_0AB9_09.asm', '51C2', 'mov al, 0'),
    ('seg_0AB9_09.asm', '51C4', 'jne 0x51c7'),
    ('seg_0AB9_09.asm', '51C6', 'inc ax'),
    ('seg_0AB9_09.asm', '51C7', 'mov byte ptr [bp + 8], al'),
    ('seg_0AB9_09.asm', '51CA', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '51CD', 'cwde'),
    ('seg_0AB9_09.asm', '51CE', 'mov di, ax'),
    ('seg_0AB9_09.asm', '51D0', 'cmp byte ptr [di - 0x2ed8], 0xb'),
    ('seg_0AB9_09.asm', '51D5', 'jae 0x51e1'),
    ('seg_0AB9_09.asm', '51D7', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '51DA', 'cwde'),
    ('seg_0AB9_09.asm', '51DB', 'mov di, ax'),
    ('seg_0AB9_09.asm', '51DD', 'inc byte ptr [di - 0x2ed8]'),
    ('seg_0AB9_09.asm', '51E1', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '51E4', 'cwde'),
    ('seg_0AB9_09.asm', '51E5', 'mov di, ax'),
    ('seg_0AB9_09.asm', '51E7', 'mov al, byte ptr [di - 0x2ed8]'),
    ('seg_0AB9_09.asm', '51EB', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '51ED', 'mov si, ax'),
    ('seg_0AB9_09.asm', '51EF', 'shl ax, 1'),
    ('seg_0AB9_09.asm', '51F1', 'add ax, si'),
    ('seg_0AB9_09.asm', '51F3', 'mov dx, ax'),
    ('seg_0AB9_09.asm', '51F5', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '51F8', 'cwde'),
    ('seg_0AB9_09.asm', '51F9', 'imul di, ax, 0x21'),
    ('seg_0AB9_09.asm', '51FC', 'add di, dx'),
    ('seg_0AB9_09.asm', '51FE', 'add di, 0xd0e3'),
    ('seg_0AB9_09.asm', '5202', 'push ds'),
    ('seg_0AB9_09.asm', '5203', 'pop es'),
    ('seg_0AB9_09.asm', '5204', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_09.asm', '5207', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_09.asm', '520A', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '520D', 'push es'),
    ('seg_0AB9_09.asm', '520E', 'push di'),
    ('seg_0AB9_09.asm', '520F', 'push cs'),
    ('seg_0AB9_09.asm', '5210', 'call 0x1e9f'),
    ('seg_0AB9_09.asm', '5213', 'xor ah, ah'),
    ('seg_0AB9_09.asm', '5215', 'shl ax, 1'),
    ('seg_0AB9_09.asm', '5217', 'mov dx, ax'),
    ('seg_0AB9_09.asm', '5219', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_09.asm', '521C', 'cwde'),
    ('seg_0AB9_09.asm', '521D', 'mov di, ax'),
    ('seg_0AB9_09.asm', '521F', 'shl di, 1'),
    ('seg_0AB9_09.asm', '5221', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_09.asm', '5226', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_09.asm', '522A', 'add di, ax'),
    ('seg_0AB9_09.asm', '522C', 'add di, dx'),
    ('seg_0AB9_09.asm', '522E', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_09.asm', '5232', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_09.asm', '5235', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_09.asm', '5238', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_09.asm', '523B', 'mov byte ptr es:[di + 2], al'),
    ('seg_0AB9_09.asm', '523F', 'cmp byte ptr [0xd0b7], 0'),
    ('seg_0AB9_09.asm', '5244', 'jne 0x524d'),
    ('seg_0AB9_09.asm', '5246', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '524B', 'je 0x5255'),
    ('seg_0AB9_09.asm', '524D', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_09.asm', '5250', 'add byte ptr es:[di + 2], 0x80'),
    ('seg_0AB9_09.asm', '5255', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '525A', 'jne 0x5263'),
    ('seg_0AB9_09.asm', '525C', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_09.asm', '525F', 'push ax'),
    ('seg_0AB9_09.asm', '5260', 'call 0x2cb4'),
    ('seg_0AB9_09.asm', '5263', 'leave'),
    ('seg_0AB9_09.asm', '5264', 'ret 6'),
    ('seg_0AB9_03.asm', '1DDF', 'ret 2'),
    ('seg_0AB9_11.asm', '6846', 'retf 8'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
    ('seg_0AB9_03.asm', '1EC9', 'retf 4'),
    ('seg_0AB9_05.asm', '2CCA', 'ret 2'),
]
FUZZ = [(1, 200), (2, 200), (3, 200)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)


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


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def random_case(rng):
    """(routine, args, regions, rows8, rows15, clubs, rets)."""
    regions = {lo: bytearray(ORACLE.REGIONS[lo]) for lo in ORACLE.REGIONS}

    def put(a, v, n=1):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                for k in range(n):
                    raw[a - lo + k] = (v >> (8 * k)) & 0xFF
    for a in (0xD1CA, 0xD6DD, 0xD0B7):
        put(a, rng.choice([0, 1, 1]))
    put(0xD6E4, rng.choice([2, 3, 5]), 2)
    put(0xD6E6, rng.choice([2, 3, 5]), 2)
    for k in range(23):
        put(0xCCEF + 25 * k + 0xE, rng.randrange(0, 40), 2)
    put(0xD128, rng.choice([0, 5, 10, 11, 12]))
    put(0xD129, rng.choice([0, 5, 10, 11, 12]))
    for k in range(0x130):
        if rng.random() < 0.3:
            regions[0x0D00][k] = rng.randrange(256)
    put(0x0D56, rng.randrange(0, 12))
    put(0x0D57, rng.randrange(0, 12))
    rows8 = bytes(rng.choice([0, 0, 1, 2, 5, rng.randrange(256)]) for _ in range(0x400))
    rows15 = bytes(rng.choice([0, 1, 0xFF, rng.randrange(256)]) for _ in range(0x400))
    clubs = bytearray(rng.randrange(256) for _ in range(0x400))
    for i in range(0, 0x400, 2):          # the words the club rows hold name the players' rows: below 0x40
        clubs[i], clubs[i + 1] = rng.randrange(0, 40), 0
    args = [rng.choice([0, 1, 0, 1, 0x100]), rng.randrange(1, 23), rng.randrange(256)]
    rets = {'0D3F': [rng.choice([0, 1, 0x100, 0x101])], '1E9F': [rng.choice([0, 1, 5, 0x1F, 0x100])]}
    return '5083', args, {lo: bytes(raw) for lo, raw in regions.items()}, rows8, rows15, bytes(clubs), rets


SCENE = []


def machine(name, args, regions, rows8, rows15, clubs, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rows8, rows15, clubs, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls'] or not want['balanced']


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the 15-byte rows, the calls to the routines outside the batch with their arguments, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, rows8, rows15, clubs, rets in cases:
        want = machine(name, args, regions, rows8, rows15, clubs, rets)
        try:
            got = model.rule(args, regions, rows8, rows15, clubs, rets)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}


def rows(table, size=0x400, fill=0):
    """A table of `size` bytes with the given {offset: value}."""
    raw = bytearray([fill]) * size
    for k, v in table.items():
        raw[k] = v
    return bytes(raw)


def clubwords(words):
    """The club rows: the word at each offset {offset: value}."""
    raw = bytearray(0x400)
    for k, v in words.items():
        raw[k], raw[k + 1] = v & 0xFF, v >> 8
    return bytes(raw)


def W(b=None, w=None):
    """The data windows: the clubs 2 and 3 of the sides (D6E4, D6E6), the actor 5's record names the player 7 (its word +0xE), the order bytes D56 / D57 name the records 4 and 6."""
    return state({**{0x0D56: 4, 0x0D57: 6}, **(b or {})}, {**{0xD6E4: 2, 0xD6E6: 3, 0xCCEF + 25 * 5 + 0xE: 7}, **(w or {})})


CLUBS = clubwords({62 * 2 - 62: 9, 62 * 3 - 62: 11, 62 * 2 - 0x40 + 2 * 5: 0x1234, 62 * 3 - 0x40 + 2 * 5: 0x5678})      # the club 2's player 9, the club 3's player 11; the words at +2 spot


def N(claim, args=(0, 5, 0xC0), regions=None, rows8=bytes(0x400), rows15=bytes(0x400), clubs=CLUBS, rets=None):
    return (claim, '5083', list(args), W() if regions is None else regions, rows8, rows15, clubs, {'0D3F': [3], '1E9F': [5], **(rets or {})})


NAMED = [   # (claim, routine, args, regions, rows8, rows15, clubs, rets)
    N('5083 (D1CA clear): 1DB7(0x26); the kind byte of the player\'s row (0xD1A + kind, signed) goes to 67D0(value, 1, record); the draw 0D3F; 67D0(-1, draw, the record of the order); 2CB4(side)', rows8=rows(
        {7 * 8 + 6: 2}), regions=W(b={0x0D1C: 0xFD})),
    N('5083 (D1CA set): 1DB7(0x27), 67D0(-1, 1, record), the side is turned over, the entry gets +0x80, no 2CB4', regions=W(b={0xD1CA: 1})),
    N('5083: with D6DD set the player of the record (row byte +7 non-zero) is counted: the word +2 and the byte +5 of its 15-byte row rise', regions=W(b={0xD6DD: 1}), rows8=rows({7 * 8 + 7: 1})),
    N('5083: with D6DD set a player whose row byte +7 is 0 is not counted', regions=W(b={0xD6DD: 1}), rows8=rows({})),
    N('5083: with D6DD set the other club\'s player 9 (row byte +7 zero) is counted (the second block counts when the byte is 0)', regions=W(b={0xD6DD: 1}), rows8=rows({7 * 8 + 7: 1})),
    N('5083: the second block does not count a player whose byte +7 is non-zero', regions=W(b={0xD6DD: 1}), rows8=rows({7 * 8 + 7: 1, 9 * 8 + 7: 1, 11 * 8 + 7: 1})),
    N('5083: the goal list of the side keeps at most 11 entries (a count of 11 stays, 10 rises to 11)', regions=W(b={0xD128: 11, 0xD129: 10})),
    N('5083: the entry of the goal list: the word of the club row at +2 spot (1E9F), the byte +4 of the call, +0x80 when D0B7 is set', regions=W(b={0xD0B7: 1})),
    N('5083: the side 1 uses the club of D6E4 + 0 for the other side, the goal list D129 and the entry D0E3 + 0x21', args=(1, 5, 0x10), regions=W(b={0xD129: 2})),
    N('5083: the order byte D56 + the other side names the record of the second 67D0', regions=W(b={0x0D56: 10, 0x0D57: 12}), args=(1, 5, 0)),
]


def B(args=(0, 5, 0xC0), regions=None, rows8=bytes(0x400), rows15=bytes(0x400), clubs=CLUBS, rets=None):
    return N('b', args, regions, rows8, rows15, clubs, rets)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for d1ca in (0, 1):
        for d6dd in (0, 1):
            for d0b7 in (0, 1):
                for side in (0, 1, 0x100, 0x101):
                    for count in (0, 10, 11, 12):
                        for p7 in (0, 1):
                            cases.append(B([side, 5, 0x7F], W(b={0xD1CA: d1ca, 0xD6DD: d6dd, 0xD0B7: d0b7, 0xD128: count, 0xD129: count}), rows8=rows({7 * 8 + 7: p7, 9 * 8 + 7: p7, 11 * 8 + 7: 1 - p7}),
                                           rows15=bytes([0xFF] * 0x400)))
    for kind in (0, 1, 2, 0x7F, 0x80, 0xFF):
        for v in (0, 1, 0x7F, 0x80, 0xFF):
            cases.append(B(regions=W(b={0x0D1A + kind: v}), rows8=rows({7 * 8 + 6: kind})))
    for draw in (0, 1, 0xFF, 0x100, 0xFFFF):
        for spot in (0, 1, 5, 0x1F, 0x100, 0x1FF):
            cases.append(B(rets={'0D3F': [draw], '1E9F': [spot]}))
    for high in (0x100, 0x101):                       # the words above 0xFF: the player's word +0xE and the club row's word name rows 0x800 and more
        for d6dd in (0, 1):
            cases.append(B(regions=W(b={0xD6DD: d6dd}, w={0xCCEF + 25 * 5 + 0xE: high}), rows8=rows({high * 8 + 7: 1, high * 8 + 6: 3, 7 * 8 + 7: 1}, 0x1000), rows15=bytes([0x7F] * 0x1000),
                           clubs=clubwords({62 * 2 - 62: high, 62 * 3 - 62: high, 62 * 2 - 0x40 + 2 * 5: 0x1234, 62 * 3 - 0x40 + 2 * 5: 0x5678})))
            cases.append(B(regions=W(b={0xD6DD: d6dd}), rows8=rows({high * 8 + 7: 0}, 0x1000), rows15=bytes([0x7F] * 0x1000), clubs=clubwords({62 * 2 - 62: high, 62 * 3 - 62: high})))
    for extra in (0, 1, 0x7F, 0x80, 0xFF, 0x100):
        cases.append(B([0, 5, extra], W(b={0xD0B7: 1})))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, rows8, rows15, clubs, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, rows8, rows15, clubs, rets)
        got = model.rule(args, regions, rows8, rows15, clubs, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rows8, rows15, clubs, rets in NAMED:
        out = machine(name, args, regions, rows8, rows15, clubs, rets)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T330', 'what': 'the effects of the routine 0AB9:5083 run as machine code from the listing bytes (the calls to the stubbed routines with their arguments, digests of the 15-byte rows and the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:4]}, the routine gives {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T330 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
