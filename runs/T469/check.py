#!/usr/bin/env python3
"""T469: two routines of unknown role (`0006:1E82`, `01EF:49EE`): the listing they are run from, the rule (`model.py`) and the routine's machine code.

    python3 runs/T469/check.py --check       the listing (digests of the routine, every instruction of the two), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the answer, the calls to the stubs, the data segment, the regions, the stack)
    python3 runs/T469/check.py --record      write pair-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't469_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'pair-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0006', '1E82'): ('seg_0006_03.asm', 'dbacc1aca75d8eb2602342afc27b3575c4ef2c9cb62a0e16fc5620fcf49c3f56', 7),
    ('01EF', '49EE'): ('seg_01EF_07.asm', 'd8fcf7fedfff140db3ada8f8a3c5fe27bc7b461a397003613d309e8d1f8d84cd', 66),
}
CITED = [   # (file, address, the listing's text): every instruction of the two routines
    ('seg_0006_03.asm', '1E82', 'push bp'),
    ('seg_0006_03.asm', '1E83', 'mov bp, sp'),
    ('seg_0006_03.asm', '1E85', 'leave'),
    ('seg_0006_03.asm', '1E86', 'retf'),
    ('seg_01EF_07.asm', '49EE', 'enter 8, 0'),
    ('seg_01EF_07.asm', '49F2', 'mov di, 0x4e12'),
    ('seg_01EF_07.asm', '49F5', 'push ds'),
    ('seg_01EF_07.asm', '49F6', 'push di'),
    ('seg_01EF_07.asm', '49F7', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '49FA', 'push ds'),
    ('seg_01EF_07.asm', '49FB', 'push di'),
    ('seg_01EF_07.asm', '49FC', 'call far 232A:052F'),
    ('seg_01EF_07.asm', '4A01', 'mov word ptr [bp - 4], 5'),
    ('seg_01EF_07.asm', '4A06', 'mov di, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '4A09', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_07.asm', '4A0D', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4A0F', 'imul ax, ax, 0x3e'),
    ('seg_01EF_07.asm', '4A12', 'les di, ptr [0xd7c2]'),
    ('seg_01EF_07.asm', '4A16', 'add di, ax'),
    ('seg_01EF_07.asm', '4A18', 'add di, 0xffc2'),
    ('seg_01EF_07.asm', '4A1C', 'mov word ptr [bp - 8], di'),
    ('seg_01EF_07.asm', '4A1F', 'mov word ptr [bp - 6], es'),
    ('seg_01EF_07.asm', '4A22', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_01EF_07.asm', '4A26', 'cwde'),
    ('seg_01EF_07.asm', '4A27', 'mov di, ax'),
    ('seg_01EF_07.asm', '4A29', 'mov al, byte ptr [di - 0x5dc4]'),
    ('seg_01EF_07.asm', '4A2D', 'push ax'),
    ('seg_01EF_07.asm', '4A2E', 'les di, ptr [bp - 8]'),
    ('seg_01EF_07.asm', '4A31', 'mov al, byte ptr es:[di + 0x37]'),
    ('seg_01EF_07.asm', '4A35', 'cwde'),
    ('seg_01EF_07.asm', '4A36', 'mov di, ax'),
    ('seg_01EF_07.asm', '4A38', 'shl di, 4'),
    ('seg_01EF_07.asm', '4A3B', 'add di, 0xdce6'),
    ('seg_01EF_07.asm', '4A3F', 'push ds'),
    ('seg_01EF_07.asm', '4A40', 'push di'),
    ('seg_01EF_07.asm', '4A41', 'mov ax, word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4A44', 'dec ax'),
    ('seg_01EF_07.asm', '4A45', 'dec ax'),
    ('seg_01EF_07.asm', '4A46', 'push ax'),
    ('seg_01EF_07.asm', '4A47', 'push 3'),
    ('seg_01EF_07.asm', '4A49', 'mov di, 0xdd5c'),
    ('seg_01EF_07.asm', '4A4C', 'push ds'),
    ('seg_01EF_07.asm', '4A4D', 'push di'),
    ('seg_01EF_07.asm', '4A4E', 'call far 232A:041B'),
    ('seg_01EF_07.asm', '4A53', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '4A56', 'add ax, 0xf'),
    ('seg_01EF_07.asm', '4A59', 'mov word ptr [bp - 6], ax'),
    ('seg_01EF_07.asm', '4A5C', 'mov ax, word ptr [bp + 6]'),
    ('seg_01EF_07.asm', '4A5F', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '4A62', 'ja 0x4a8b'),
    ('seg_01EF_07.asm', '4A64', 'mov word ptr [bp - 2], ax'),
    ('seg_01EF_07.asm', '4A67', 'jmp 0x4a6c'),
    ('seg_01EF_07.asm', '4A69', 'inc word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4A6C', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4A6F', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_01EF_07.asm', '4A73', 'xor ah, ah'),
    ('seg_01EF_07.asm', '4A75', 'push ax'),
    ('seg_01EF_07.asm', '4A76', 'push word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4A79', 'push 3'),
    ('seg_01EF_07.asm', '4A7B', 'call far 1B55:0EE3'),
    ('seg_01EF_07.asm', '4A80', 'inc word ptr [bp - 4]'),
    ('seg_01EF_07.asm', '4A83', 'mov ax, word ptr [bp - 2]'),
    ('seg_01EF_07.asm', '4A86', 'cmp ax, word ptr [bp - 6]'),
    ('seg_01EF_07.asm', '4A89', 'jne 0x4a69'),
    ('seg_01EF_07.asm', '4A8B', 'leave'),
    ('seg_01EF_07.asm', '4A8C', 'retf 2'),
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


def machine(name, args, ds, regions, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, regions, script)


def compare(name, args, ds, regions, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the regions and the stack."""
    want = machine(name, args, ds, regions, script)
    try:
        answer, calls, d2, r2 = model.rule(name, list(args), ds, regions, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['regions'] != r2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"][:3]}, the rule {calls[:3]}; data segment {want["ds"] == d2} regions {want["regions"] == r2} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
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

PLACES, KINDS, BADGES = 0xD7D5, 0xA23C, 0xDCE6


def make(name, args, put=None, rows=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        if not 0xD7C2 <= at < 0xD7C6:                 # the far pointer to the rows is the harness's
            ds[at] = v
    return name, tuple(args), bytes(ds), {'rows': bytes(rows or b'')}, {}


def random_case(rng, name=None):
    name = name or rng.choice(['1E82', '49EE', '49EE', '49EE'])
    if name == '1E82':
        return make(name, [], {rng.randrange(0x10000): rng.randrange(256) for _ in range(20)})
    page = rng.choice([0, 1, 16, 32, 160, 161, 0xFFEC, 0xFFF1, 0xFFFF, 0x8000, rng.randrange(0x10000)])
    put = {(PLACES + page + k) & 0xFFFF: rng.randrange(256) for k in range(-1, 18)}
    put[(PLACES + page) & 0xFFFF] = rng.randrange(1, 256)           # a club (row 0 is outside the table)
    put.update({(KINDS + k) & 0xFFFF: rng.randrange(256) for k in range(-128, 128) if rng.random() < 0.1})
    rows = bytearray(rng.randbytes(0x4000))
    return make(name, [page], put, rows)


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('1E82: an empty far procedure: nothing changes, the stack is balanced', *make('1E82', []))
named('49EE(page): the heading from the first place\'s club (the byte +0x37 of its row selects the kind: DS:A23C + kind and the 16-byte entry DS:DCE6 + 16 kind), then the 16 places page ... page + 15 on the lines 5 ... 20', *make('49EE', [32], {PLACES + 32: 7, PLACES + 33: 8}, bytes(0x400)))
named('49EE: a page whose last place wraps past 0xFFFF draws no place', *make('49EE', [0xFFF1], {(PLACES + 0xFFF1) & 0xFFFF: 3}, bytes(0x400)))


def boundary_cases():
    cases = []
    rng = random.Random(61)
    cases += [random_case(rng) for _ in range(300)]
    for page in list(range(0, 20)) + [0xFFEC, 0xFFF0, 0xFFF1, 0xFFFE, 0xFFFF]:
        rows = bytearray(0x4000)
        cases.append(make('49EE', [page], {(PLACES + page) & 0xFFFF: 2, **{(PLACES + page + k) & 0xFFFF: k + 1 for k in range(1, 16)}}, rows))
    for kind in (0, 1, 5, 127, 128, 200, 255):                 # the kind byte of the heading club's row: signed
        rows = bytearray(0x4000)
        rows[(3 * 0x3E - 0x3E + 0x37)] = kind
        cases.append(make('49EE', [4], {PLACES + 4: 3, KINDS + (kind if kind < 128 else kind - 256): 0x55}, rows))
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
    for claim, name, args, ds, regions, script in NAMED:
        want = machine(name, args, ds, regions, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T469', 'what': 'the calls to the screen stubs and the bytes written by 0006:1E82 and 01EF:49EE run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:2]}, the routine gives {new["calls"][:2]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:600])
    if problems:
        return 1
    print(f'T469 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
