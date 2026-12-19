#!/usr/bin/env python3
"""T333: the match engine's per-team set-up loop `0AB9:1539`: the listing it is run from, the rule the finding states (`model.py`) and the routine's machine code.

    python3 runs/T333/check.py --check       the listing (digest of the routine, every instruction), the rule against the machine code on the named calls, on seeded random data segments and scripts and on the
                                             boundary calls (the calls to the seven stubs, the data segment, the stack)
    python3 runs/T333/check.py --record      write setup-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't333_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'setup-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1539'): ('seg_0AB9_02.asm', '058ebf7381a80d6a697df0cde1824915f145d791f4c7444b418b32436bce6fab', 114),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_02.asm', '1539', 'enter 0xc, 0'),
    ('seg_0AB9_02.asm', '153D', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_02.asm', '1541', 'jmp 0x1546'),
    ('seg_0AB9_02.asm', '1543', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '1546', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '1549', 'cwde'),
    ('seg_0AB9_02.asm', '154A', 'mov di, ax'),
    ('seg_0AB9_02.asm', '154C', 'shl di, 1'),
    ('seg_0AB9_02.asm', '154E', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '1553', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '1557', 'add di, ax'),
    ('seg_0AB9_02.asm', '1559', 'add di, 0xffc2'),
    ('seg_0AB9_02.asm', '155D', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '1560', 'cwde'),
    ('seg_0AB9_02.asm', '1561', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1563', 'shl di, 1'),
    ('seg_0AB9_02.asm', '1565', 'push word ptr [di - 0x291c]'),
    ('seg_0AB9_02.asm', '1569', 'call far 1B55:0E7A'),
    ('seg_0AB9_02.asm', '156E', 'mov byte ptr [bp - 2], al'),
    ('seg_0AB9_02.asm', '1571', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_02.asm', '1575', 'je 0x157e'),
    ('seg_0AB9_02.asm', '1577', 'cmp byte ptr [0xd18], 0'),
    ('seg_0AB9_02.asm', '157C', 'jne 0x15be'),
    ('seg_0AB9_02.asm', '157E', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0AB9_02.asm', '1582', 'jne 0x1598'),
    ('seg_0AB9_02.asm', '1584', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '1587', 'push ax'),
    ('seg_0AB9_02.asm', '1588', 'call 0x13b8'),
    ('seg_0AB9_02.asm', '158B', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '158D', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '1590', 'cwde'),
    ('seg_0AB9_02.asm', '1591', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '1594', 'mov word ptr [di - 0x30a2], dx'),
    ('seg_0AB9_02.asm', '1598', 'mov word ptr [bp - 4], 2'),
    ('seg_0AB9_02.asm', '159D', 'jmp 0x15a2'),
    ('seg_0AB9_02.asm', '159F', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '15A2', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '15A5', 'push ax'),
    ('seg_0AB9_02.asm', '15A6', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '15A9', 'mov al, byte ptr [di + 0x9f6]'),
    ('seg_0AB9_02.asm', '15AD', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '15AF', 'push ax'),
    ('seg_0AB9_02.asm', '15B0', 'push word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '15B3', 'call 0x1455'),
    ('seg_0AB9_02.asm', '15B6', 'cmp word ptr [bp - 4], 5'),
    ('seg_0AB9_02.asm', '15BA', 'jne 0x159f'),
    ('seg_0AB9_02.asm', '15BC', 'jmp 0x15fd'),
    ('seg_0AB9_02.asm', '15BE', 'cmp byte ptr [0xd18], 0'),
    ('seg_0AB9_02.asm', '15C3', 'je 0x15fd'),
    ('seg_0AB9_02.asm', '15C5', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '15C8', 'cwde'),
    ('seg_0AB9_02.asm', '15C9', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '15CC', 'push word ptr [di - 0x30a2]'),
    ('seg_0AB9_02.asm', '15D0', 'call far 1B55:4F89'),
    ('seg_0AB9_02.asm', '15D5', 'or al, al'),
    ('seg_0AB9_02.asm', '15D7', 'jne 0x15e7'),
    ('seg_0AB9_02.asm', '15D9', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '15DC', 'push ax'),
    ('seg_0AB9_02.asm', '15DD', 'push 1'),
    ('seg_0AB9_02.asm', '15DF', 'call 0x577f'),
    ('seg_0AB9_02.asm', '15E2', 'cmp ax, 0xb'),
    ('seg_0AB9_02.asm', '15E5', 'jbe 0x15fd'),
    ('seg_0AB9_02.asm', '15E7', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '15EA', 'push ax'),
    ('seg_0AB9_02.asm', '15EB', 'push 1'),
    ('seg_0AB9_02.asm', '15ED', 'call 0xffffb6bd'),
    ('seg_0AB9_02.asm', '15F0', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '15F2', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '15F5', 'cwde'),
    ('seg_0AB9_02.asm', '15F6', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '15F9', 'mov word ptr [di - 0x30a2], dx'),
    ('seg_0AB9_02.asm', '15FD', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_02.asm', '1602', 'jmp 0x1607'),
    ('seg_0AB9_02.asm', '1604', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1607', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '160A', 'cwde'),
    ('seg_0AB9_02.asm', '160B', 'mov di, ax'),
    ('seg_0AB9_02.asm', '160D', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '1611', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1613', 'add ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1616', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '1619', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '161D', 'push ds'),
    ('seg_0AB9_02.asm', '161E', 'pop es'),
    ('seg_0AB9_02.asm', '161F', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_02.asm', '1622', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_02.asm', '1625', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_02.asm', '1628', 'cwde'),
    ('seg_0AB9_02.asm', '1629', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '162C', 'push word ptr [di - 0x30a2]'),
    ('seg_0AB9_02.asm', '1630', 'call far 1B55:4EBF'),
    ('seg_0AB9_02.asm', '1635', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '1637', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_02.asm', '163A', 'add byte ptr es:[di + 0x12], al'),
    ('seg_0AB9_02.asm', '163E', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_02.asm', '1642', 'jne 0x1604'),
    ('seg_0AB9_02.asm', '1644', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_02.asm', '1648', 'je 0x164d'),
    ('seg_0AB9_02.asm', '164A', 'jmp 0x1543'),
    ('seg_0AB9_02.asm', '164D', 'leave'),
    ('seg_0AB9_02.asm', '164E', 'ret'),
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
        BASE.append(ORACLE.initial_data())
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, script)


def compare(name, args, ds, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the stack."""
    want = machine(name, args, ds, script)
    try:
        calls, d2 = model.rule(name, list(args), ds, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} stack {want["balanced"]}'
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

WORDS = [0, 1, 2, 0xB, 0xC, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F, 0xFFFF]        # answers with a stale high byte
BYTES = [0, 1, 2, 5, 0x7F, 0x80, 0xFF]


def case(name='1539', args=(), put=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, tuple(args), bytes(ds), {k: list(v) for k, v in (script or {}).items()}


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def random_case(rng, name=None):
    put = {0xD18: rng.choice([0, 1, 1, 0xFF]), 0xD56: rng.choice([0, 1, 20, 0xFF, rng.randrange(256)]), 0xD57: rng.choice([0, 3, 30, 0xFF, rng.randrange(256)])}
    for k in range(0x9F6, 0x9FC):
        put[k] = rng.randrange(256)
    for t in (0, 1):
        word(put, 0xD6E4 + 2 * t, rng.choice(WORDS))
        word(put, 0xCF5E + 10 * t, rng.choice(WORDS))
    for at in range(0xCCEF, 0xCCEF + 0x19 * 70):
        put[at] = rng.randrange(256)
    script = {'0E7A': [rng.choice(WORDS) for _ in range(2)], '4F89': [rng.choice(WORDS) for _ in range(2)], '577F': [rng.choice(WORDS) for _ in range(2)], '13B8': [rng.choice(WORDS) for _ in range(2)],
              'B6BD': [rng.choice(WORDS) for _ in range(2)], '4EBF': [rng.choice(WORDS) for _ in range(rng.choice([0, 5, 22]))]}
    return case('1539', (), put, script)


NAMED = []          # (claim, routine, args, ds, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('1539: both teams not human (0E7A = 0): the pick 13B8(t) is stored at DS:CF5E + 10 t, 1455(t, DS:09F6 + k, k) for k = 2 ... 5, then 4EBF(pick) is added twice over to byte +0x12 of the eleven records', *case(script={'0E7A': [0, 0], '13B8': [0x1234, 0x5678], '4EBF': [1] * 22}))
named('1539: a human team without the second test (DS:0D18 = 0): the pick is kept, 1455 is called, no 13B8', *case(put={0xD18: 0}, script={'0E7A': [1, 1]}))
named('1539: a human team with DS:0D18 set and 4F89 non-zero: B6BD(t, 1) is stored', *case(put={0xD18: 1}, script={'0E7A': [1, 1], '4F89': [1, 1], 'B6BD': [0xAAAA, 0xBBBB]}))
named('1539: 4F89 zero and 577F above 0xB: B6BD(t, 1) is stored', *case(put={0xD18: 1}, script={'0E7A': [1, 1], '4F89': [0, 0], '577F': [0xC, 0xC], 'B6BD': [0xAAAA, 0xBBBB]}))
named('1539: 4F89 zero and 577F at most 0xB: the pick is kept', *case(put={0xD18: 1}, script={'0E7A': [1, 1], '4F89': [0, 0], '577F': [0xB, 0xB], 'B6BD': [0xAAAA, 0xBBBB]}))
named('1539: the record bonus byte wraps (byte + 2 * 4EBF)', *case(put={0xD56: 0, 0xCCEF + 0x19 + 0x12: 0xFF}, script={'0E7A': [0, 0], '4EBF': [0x81] * 22}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(300)]
    for human in (0, 1, 0x100, 0x101):
        for flag in (0, 1):
            for fourf in (0, 1, 0x100):
                for limit in (0xA, 0xB, 0xC, 0x100, 0xFFFF):
                    cases.append(case(put={0xD18: flag}, script={'0E7A': [human, human ^ 1], '4F89': [fourf, fourf], '577F': [limit, limit], '13B8': [3, 4], 'B6BD': [0x55AA, 0x66BB], '4EBF': [0x80, 0x7F, 0xFF, 1] * 6}))
    for first in (0, 1, 0xFF):                       # the record addresses wrap in the segment
        cases.append(case(put={0xD56: first, 0xD57: 0xFF}, script={'0E7A': [0, 0], '4EBF': [0xFF] * 22}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, ds, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, ds, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, ds, script in NAMED:
        want = machine(routine, args, ds, script)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'calls': want['calls'], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T333', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:1539 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T333 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
