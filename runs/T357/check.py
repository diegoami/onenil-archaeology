#!/usr/bin/env python3
"""T357: the match engine's entity placement `0AB9:6E28`: the listing it is run from, the rule (`model.py`) and the routine's machine code.

    python3 runs/T357/check.py --check       the listing (digest of the routine, every instruction), the rule against the machine code on the named calls, on seeded random states and on the boundary calls (the calls
                                             to the stubs, the data segment, the first map, the stack)
    python3 runs/T357/check.py --record      write place-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't357_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'place-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6E28'): ('seg_0AB9_12.asm', '6446119f9e1d5b5de211582df274b6d7b5d3a61f67f2eee5a34eff9731faae75', 140),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_12.asm', '6E28', 'push bp'),
    ('seg_0AB9_12.asm', '6E29', 'mov bp, sp'),
    ('seg_0AB9_12.asm', '6E2B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6E2E', 'push es'),
    ('seg_0AB9_12.asm', '6E2F', 'push di'),
    ('seg_0AB9_12.asm', '6E30', 'push cs'),
    ('seg_0AB9_12.asm', '6E31', 'call 0x2d7'),
    ('seg_0AB9_12.asm', '6E34', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6E37', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '6E3B', 'cmp ax, word ptr [0xd2e]'),
    ('seg_0AB9_12.asm', '6E3F', 'je 0x6e8b'),
    ('seg_0AB9_12.asm', '6E41', 'mov ax, word ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '6E45', 'cmp ax, word ptr es:[di]'),
    ('seg_0AB9_12.asm', '6E48', 'je 0x6e8b'),
    ('seg_0AB9_12.asm', '6E4A', 'mov al, byte ptr es:[di + 3]'),
    ('seg_0AB9_12.asm', '6E4E', 'cwde'),
    ('seg_0AB9_12.asm', '6E4F', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '6E51', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '6E53', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '6E57', 'cwde'),
    ('seg_0AB9_12.asm', '6E58', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '6E5C', 'les di, ptr [0xd092]'),
    ('seg_0AB9_12.asm', '6E60', 'add di, ax'),
    ('seg_0AB9_12.asm', '6E62', 'add di, dx'),
    ('seg_0AB9_12.asm', '6E64', 'mov cx, word ptr es:[di + 0x90e]'),
    ('seg_0AB9_12.asm', '6E69', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6E6C', 'mov al, byte ptr es:[di + 3]'),
    ('seg_0AB9_12.asm', '6E70', 'cwde'),
    ('seg_0AB9_12.asm', '6E71', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '6E73', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '6E75', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_12.asm', '6E79', 'cwde'),
    ('seg_0AB9_12.asm', '6E7A', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '6E7E', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_12.asm', '6E82', 'add di, ax'),
    ('seg_0AB9_12.asm', '6E84', 'add di, dx'),
    ('seg_0AB9_12.asm', '6E86', 'mov word ptr es:[di + 0x90e], cx'),
    ('seg_0AB9_12.asm', '6E8B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6E8E', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_12.asm', '6E91', 'mov word ptr es:[di + 2], ax'),
    ('seg_0AB9_12.asm', '6E95', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_12.asm', '6E98', 'cmp ax, word ptr [0xd2e]'),
    ('seg_0AB9_12.asm', '6E9C', 'je 0x6edd'),
    ('seg_0AB9_12.asm', '6E9E', 'cmp byte ptr es:[di + 4], 1'),
    ('seg_0AB9_12.asm', '6EA3', 'jne 0x6eae'),
    ('seg_0AB9_12.asm', '6EA5', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '6EA8', 'cmp al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '6EAC', 'je 0x6eb2'),
    ('seg_0AB9_12.asm', '6EAE', 'mov al, 0'),
    ('seg_0AB9_12.asm', '6EB0', 'jmp 0x6eb4'),
    ('seg_0AB9_12.asm', '6EB2', 'mov al, 1'),
    ('seg_0AB9_12.asm', '6EB4', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '6EB6', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6EB9', 'add ax, word ptr es:[di + 4]'),
    ('seg_0AB9_12.asm', '6EBD', 'mov cx, ax'),
    ('seg_0AB9_12.asm', '6EBF', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '6EC3', 'cwde'),
    ('seg_0AB9_12.asm', '6EC4', 'shl ax, 1'),
    ('seg_0AB9_12.asm', '6EC6', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '6EC8', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '6ECB', 'cwde'),
    ('seg_0AB9_12.asm', '6ECC', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_12.asm', '6ED0', 'les di, ptr [0xd08a]'),
    ('seg_0AB9_12.asm', '6ED4', 'add di, ax'),
    ('seg_0AB9_12.asm', '6ED6', 'add di, dx'),
    ('seg_0AB9_12.asm', '6ED8', 'mov word ptr es:[di + 0x90e], cx'),
    ('seg_0AB9_12.asm', '6EDD', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6EE0', 'push es'),
    ('seg_0AB9_12.asm', '6EE1', 'push di'),
    ('seg_0AB9_12.asm', '6EE2', 'push cs'),
    ('seg_0AB9_12.asm', '6EE3', 'call 0x1f0c'),
    ('seg_0AB9_12.asm', '6EE6', 'or al, al'),
    ('seg_0AB9_12.asm', '6EE8', 'jne 0x6eed'),
    ('seg_0AB9_12.asm', '6EEA', 'jmp 0x6f6a'),
    ('seg_0AB9_12.asm', '6EED', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6EF0', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_12.asm', '6EF3', 'mov word ptr [0xcf46], ax'),
    ('seg_0AB9_12.asm', '6EF6', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '6EFA', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '6EFC', 'push ax'),
    ('seg_0AB9_12.asm', '6EFD', 'call 0'),
    ('seg_0AB9_12.asm', '6F00', 'or al, al'),
    ('seg_0AB9_12.asm', '6F02', 'je 0x6f14'),
    ('seg_0AB9_12.asm', '6F04', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6F07', 'push word ptr es:[di]'),
    ('seg_0AB9_12.asm', '6F0A', 'push es'),
    ('seg_0AB9_12.asm', '6F0B', 'push di'),
    ('seg_0AB9_12.asm', '6F0C', 'push cs'),
    ('seg_0AB9_12.asm', '6F0D', 'call 0x20f5'),
    ('seg_0AB9_12.asm', '6F10', 'or al, al'),
    ('seg_0AB9_12.asm', '6F12', 'jne 0x6f60'),
    ('seg_0AB9_12.asm', '6F14', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6F17', 'mov al, byte ptr es:[di + 0x10]'),
    ('seg_0AB9_12.asm', '6F1B', 'cmp al, 1'),
    ('seg_0AB9_12.asm', '6F1D', 'je 0x6f27'),
    ('seg_0AB9_12.asm', '6F1F', 'cmp al, 2'),
    ('seg_0AB9_12.asm', '6F21', 'je 0x6f27'),
    ('seg_0AB9_12.asm', '6F23', 'cmp al, 5'),
    ('seg_0AB9_12.asm', '6F25', 'jne 0x6f36'),
    ('seg_0AB9_12.asm', '6F27', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '6F2A', 'push es'),
    ('seg_0AB9_12.asm', '6F2B', 'push di'),
    ('seg_0AB9_12.asm', '6F2C', 'push cs'),
    ('seg_0AB9_12.asm', '6F2D', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '6F30', 'add byte ptr [0xcf47], al'),
    ('seg_0AB9_12.asm', '6F34', 'jmp 0x6f48'),
    ('seg_0AB9_12.asm', '6F36', 'cmp al, 3'),
    ('seg_0AB9_12.asm', '6F38', 'jne 0x6f40'),
    ('seg_0AB9_12.asm', '6F3A', 'dec byte ptr [0xcf47]'),
    ('seg_0AB9_12.asm', '6F3E', 'jmp 0x6f48'),
    ('seg_0AB9_12.asm', '6F40', 'cmp al, 4'),
    ('seg_0AB9_12.asm', '6F42', 'jne 0x6f48'),
    ('seg_0AB9_12.asm', '6F44', 'inc byte ptr [0xcf47]'),
    ('seg_0AB9_12.asm', '6F48', 'cmp byte ptr [0xcf47], 0x26'),
    ('seg_0AB9_12.asm', '6F4D', 'jne 0x6f54'),
    ('seg_0AB9_12.asm', '6F4F', 'mov byte ptr [0xcf47], 0x24'),
    ('seg_0AB9_12.asm', '6F54', 'cmp byte ptr [0xcf47], 0xda'),
    ('seg_0AB9_12.asm', '6F59', 'jne 0x6f60'),
    ('seg_0AB9_12.asm', '6F5B', 'mov byte ptr [0xcf47], 0xdc'),
    ('seg_0AB9_12.asm', '6F60', 'mov di, 0xcf46'),
    ('seg_0AB9_12.asm', '6F63', 'push ds'),
    ('seg_0AB9_12.asm', '6F64', 'push di'),
    ('seg_0AB9_12.asm', '6F65', 'call far 1998:0A16'),
    ('seg_0AB9_12.asm', '6F6A', 'leave'),
    ('seg_0AB9_12.asm', '6F6B', 'retf 4'),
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


def machine(name, args, ds, map_a, map_b, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, map_a, map_b, script)


def compare(name, args, ds, map_a, map_b, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the first map, the second map, the stack."""
    want = machine(name, args, ds, map_a, map_b, script)
    try:
        calls, d2, a2 = model.rule(name, list(args), ds, map_a, map_b, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['map_a'] != a2 or want['map_b'] != map_b or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} map {want["map_a"] == a2} stack {want["balanced"]}'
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
REC = ORACLE.REC_AT
POSITIONS = [0, 1, 2, 5, 0x10, 0x24, 0x25, 0x26, 0x27, 0x7F, 0x80, 0xD9, 0xDA, 0xDB, 0xFF]                 # a byte of a cell: signed
MARKS = [0, 1, 2, 3, 4, 5, 6]
STEPS = [0, 1, 0x24, 0x25, 0x26, 0x27, 0xD9, 0xDA, 0xDB, 0xDC, 0xFF]


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def case(put=None, map_a=None, map_b=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return '6E28', (), bytes(ds), bytes(map_a or b'').ljust(ORACLE.MAP_SIZE, b'\0'), bytes(map_b or b'').ljust(ORACLE.MAP_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    put = {}
    new = (rng.choice(POSITIONS), rng.choice(POSITIONS))
    old = (rng.choice(POSITIONS), rng.choice(POSITIONS))
    mark = rng.choice([0x101, 0x5A5A, 0xFFFF, 0])
    word(put, 0xD2E, mark)
    rec = {0: new[0], 1: new[1], 2: old[0], 3: old[1], 4: rng.choice([0, 1, 2, 3]), 5: rng.randrange(256), 6: rng.randrange(256), 7: rng.choice([0, 1, 2]), 0x10: rng.choice(MARKS)}
    if rng.random() < 0.25:
        rec[0], rec[1] = mark & 0xFF, mark >> 8                       # the new cell is the mark
    if rng.random() < 0.25:
        rec[2], rec[3] = mark & 0xFF, mark >> 8                       # the old cell is the mark
    if rng.random() < 0.2:
        rec[2], rec[3] = rec[0], rec[1]                               # the old cell is the new one
    for k, v in rec.items():
        put[REC + k] = v
    put[0xD09F] = rng.choice([0, 1, 2])
    put[0xCF47] = rng.choice(STEPS)
    put[0xCF46] = rng.randrange(256)
    map_a = rng.randbytes(ORACLE.MAP_SIZE)
    map_b = rng.randbytes(ORACLE.MAP_SIZE)
    script = {'1F0C': [rng.choice(WORDS)], '0000': [rng.choice(WORDS)], '20F5': [rng.choice(WORDS)], '1ECC': [rng.choice([0, 1, 2, 0xFF, 0x101, 0x1FE])]}
    return case(put, map_a, map_b, script)


NAMED = []          # (claim, routine, args, ds, map_a, map_b, script)


def named(claim, *c):
    NAMED.append((claim, *c))


def fields(**kw):
    put = {REC + k: v for k, v in kw.items()}
    return put


MAP_B = bytes(range(256)) * 256
named('6E28: nothing is moved when the old cell is the mark (DS:0D2E) or the new cell; the new cell is drawn: the kind word + 1 for the human side\'s kind-1 record', *case({0xD09F: 1, REC + 4: 1, REC + 7: 1, REC + 0: 3, REC + 1: 4, REC + 2: 3, REC + 3: 4, 0xD2E: 0x77}, script={'1F0C': [0]}))
named('6E28: an old cell elsewhere: the second map\'s cell is copied back to the first', *case({REC + 0: 3, REC + 1: 4, REC + 2: 1, REC + 3: 2, 0xD2E: 0x77}, map_b=MAP_B, script={'1F0C': [0]}))
named('6E28: 1F0C non-zero: the new cell is copied to DS:CF46; 0000(side) zero: the step byte DS:CF47 (the high byte of the word just copied: the record\'s byte +1) moves by the record\'s step mark (1, 2, 5: 1ECC; 3: -1; 4: +1)', *case({REC + 0: 3, REC + 1: 5, REC + 0x10: 1, 0xD2E: 0x77}, script={'1F0C': [1], '1ECC': [2]}))
named('6E28: the step mark 3 lowers the step byte, 4 raises it', *case({REC + 0: 3, REC + 1: 5, REC + 0x10: 3, 0xD2E: 0x77}, script={'1F0C': [1]}))
named('6E28: the step byte 0x26 becomes 0x24 and 0xDA becomes 0xDC', *case({REC + 0: 3, REC + 1: 0x25, REC + 0x10: 4, 0xD2E: 0x77}, script={'1F0C': [1]}))
named('6E28: 0000(side) non-zero and 20F5 non-zero: the step byte is left alone', *case({REC + 0: 3, REC + 1: 0x25, REC + 0x10: 4, 0xD2E: 0x77}, script={'1F0C': [1], '0000': [1], '20F5': [1]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for step in STEPS:
        for mark in MARKS:
            cases.append(case({REC + 0: 3, REC + 1: step - (1 if mark == 4 else -1 if mark == 3 else 0) & 0xFF, REC + 0x10: mark, 0xD2E: 0x77}, script={'1F0C': [1], '1ECC': [0]}))
    for a in (0, 1, 0x7F, 0x80, 0xFF):
        for b in (0, 1, 0x7F, 0x80, 0xFF):
            cases.append(case({REC + 0: a, REC + 1: b, REC + 2: b, REC + 3: a, 0xD2E: 0x77}, map_a=rng.randbytes(ORACLE.MAP_SIZE), map_b=rng.randbytes(ORACLE.MAP_SIZE), script={'1F0C': [0]}))
    for kind in (0, 1, 2, 3):                                        # the kind word + 1 only for kind 1 and the human side's own records
        for side, owner in ((1, 1), (1, 2), (2, 1)):
            cases.append(case({REC + 0: 3, REC + 1: 4, REC + 4: kind, REC + 7: owner, 0xD09F: side, 0xD2E: 0x77}, script={'1F0C': [0]}))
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
    for claim, name, args, ds, map_a, map_b, script in NAMED:
        want = machine(name, args, ds, map_a, map_b, script)
        out.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'map_changed': changed(map_a, want['map_a']), 'balanced': want['balanced']})
    return {'task': 'T357', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:6E28 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T357 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
