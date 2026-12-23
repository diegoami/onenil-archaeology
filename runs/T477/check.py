#!/usr/bin/env python3
"""T477: the start-up install check `1B55:7BDE`: the listing it is run from, the rule (`model.py`) and the routine's machine code.

    python3 runs/T477/check.py --check       the listing (digests of the routines, every instruction of 7BDE and of 24BC:13FA), the rule against the machine code on the named calls,
                                             on seeded random states and on the boundary calls (the calls to the stubs, the data segment, the stack)
    python3 runs/T477/check.py --record      write install-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't477_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'install-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '7BDE'): ('seg_1B55_12.asm', 'a3a07ede466f6e7127575067709e95fe62ba7c765ad1ca523d1c110f6f48723a', 25),
    ('24BC', '13FA'): ('seg_24BC_03.asm', '7d2682c8f1c6dfc2a434515671bf2b8c866cef12675c6b0416bcc22763287794', 18),
}
CITED = [   # (file, address, the listing's text): every instruction of 7BDE and of 13FA
    ('seg_1B55_12.asm', '7BDE', 'push bp'),
    ('seg_1B55_12.asm', '7BDF', 'mov bp, sp'),
    ('seg_1B55_12.asm', '7BE1', 'mov di, 0x7baf'),
    ('seg_1B55_12.asm', '7BE4', 'push cs'),
    ('seg_1B55_12.asm', '7BE5', 'push di'),
    ('seg_1B55_12.asm', '7BE6', 'mov di, 0xd731'),
    ('seg_1B55_12.asm', '7BE9', 'push ds'),
    ('seg_1B55_12.asm', '7BEA', 'push di'),
    ('seg_1B55_12.asm', '7BEB', 'push 0xc'),
    ('seg_1B55_12.asm', '7BED', 'call far 26C9:0B6D'),
    ('seg_1B55_12.asm', '7BF2', 'call far 24BC:13FA'),
    ('seg_1B55_12.asm', '7BF7', 'or al, al'),
    ('seg_1B55_12.asm', '7BF9', 'je 0x7c0c'),
    ('seg_1B55_12.asm', '7BFB', 'mov di, 0x7bb9'),
    ('seg_1B55_12.asm', '7BFE', 'push cs'),
    ('seg_1B55_12.asm', '7BFF', 'push di'),
    ('seg_1B55_12.asm', '7C00', 'call far 24BC:0702'),
    ('seg_1B55_12.asm', '7C05', 'xor ax, ax'),
    ('seg_1B55_12.asm', '7C07', 'call far 26C9:0116'),
    ('seg_1B55_12.asm', '7C0C', 'leave'),
    ('seg_1B55_12.asm', '7C0D', 'retf'),
    ('seg_24BC_03.asm', '13FA', 'enter 0x16, 0'),
    ('seg_24BC_03.asm', '13FE', 'mov byte ptr [bp - 0x15], 0x19'),
    ('seg_24BC_03.asm', '1402', 'lea di, [bp - 0x16]'),
    ('seg_24BC_03.asm', '1405', 'push ss'),
    ('seg_24BC_03.asm', '1406', 'push di'),
    ('seg_24BC_03.asm', '1407', 'call far 26B8:00A7'),
    ('seg_24BC_03.asm', '140C', 'cmp byte ptr [bp - 0x16], 2'),
    ('seg_24BC_03.asm', '1410', 'mov al, 0'),
    ('seg_24BC_03.asm', '1412', 'jae 0x1415'),
    ('seg_24BC_03.asm', '1414', 'inc ax'),
    ('seg_24BC_03.asm', '1415', 'mov byte ptr [bp - 1], al'),
    ('seg_24BC_03.asm', '1418', 'mov al, byte ptr [bp - 1]'),
    ('seg_24BC_03.asm', '141B', 'leave'),
    ('seg_24BC_03.asm', '141C', 'retf'),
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
    """The problem the rule has on a call, or None: the calls to the stubs (with the strings), the data segment, the regions and the stack."""
    want = machine(name, args, ds, regions, script)
    try:
        answer, calls, d2, r2 = model.rule(name, list(args), ds, regions, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['regions'] != r2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} regions {want["regions"] == r2} stack {want["balanced"]}'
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

NAME_AT = 0xD731


def make(drive, put=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return '7BDE', (), bytes(ds), {}, {'00A7': [drive]}


def random_case(rng, name=None):
    drive = rng.choice([0, 1, 2, 3, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    put = {NAME_AT + i: rng.randrange(256) for i in range(rng.choice([0, 1, 12, 14]))}
    return make(drive, put)


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('7BDE(): the string `save1.1-0` is assigned to DS:D731 (length 9, ten bytes written, the bytes after them untouched); DOS function 19h (the current drive) is called with the record on the stack', *make(2, {NAME_AT + 10: 0x55, NAME_AT + 12: 0x66}))
named('7BDE(): drive A: (0) is a floppy: the message `Type install to install to hard disk` (cs:7BB9) is shown and the program halts with code 0', *make(0))
named('7BDE(): drive B: (1) is a floppy as well', *make(1))
named('7BDE(): drive C: (2) is a hard disk: no message, no halt, the routine returns', *make(2))
named('7BDE(): a drive byte of 0x80 or 0xFF is not a floppy (the test is unsigned: below 2)', *make(0xFF))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [random_case(rng) for _ in range(200)]
    for drive in range(0, 6):
        cases.append(make(drive, {NAME_AT: 0xAA, NAME_AT + 9: 0xBB, NAME_AT + 10: 0xCC, NAME_AT + 11: 0xDD, NAME_AT + 12: 0xEE}))
    cases.append(make(0x100 and 0xFE))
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
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'calls': [list(c) if not isinstance(c[-1], tuple) else [*c[:-1], list(c[-1])] for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T477', 'what': 'the calls to the stubs and the bytes written by 1B55:7BDE run as machine code from the listing bytes', 'cases': out}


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
        print('FAIL', p[:700])
    if problems:
        return 1
    print(f'T477 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
