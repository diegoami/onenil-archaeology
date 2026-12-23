#!/usr/bin/env python3
"""T473: the player-name printer `1B55:1FF1`: the listing it is run from (with the runtime's one-character string), the rule (`model.py`) and the routine's machine code.

    python3 runs/T473/check.py --check       the listing (digests of the routine, every instruction of 1FF1), the rule against the machine code on the named calls, on seeded random states
                                             and on the boundary calls (the answer, the calls to the stubs, the data segment, the regions, the stack)
    python3 runs/T473/check.py --record      write name-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't473_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'name-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '1FF1'): ('seg_1B55_04.asm', 'a50b57e2f009587132b48b2226fb9196761fa31130db5a573ffb0768c546db2d', 81),
    ('26C9', '0C6F'): ('seg_26C9_02.asm', 'b3e8697086031abf291296a9ffbe60bbb0f62f1c59b72596b66abf605bbd57b4', 9),
}
CITED = [   # (file, address, the listing's text): every instruction of 1FF1
    ('seg_1B55_04.asm', '1FF1', 'enter 0x104, 0'),
    ('seg_1B55_04.asm', '1FF5', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_04.asm', '1FF8', 'shl ax, 3'),
    ('seg_1B55_04.asm', '1FFB', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_04.asm', '1FFF', 'add di, ax'),
    ('seg_1B55_04.asm', '2001', 'mov word ptr [bp - 4], di'),
    ('seg_1B55_04.asm', '2004', 'mov word ptr [bp - 2], es'),
    ('seg_1B55_04.asm', '2007', 'cmp word ptr [bp + 0xa], 0'),
    ('seg_1B55_04.asm', '200B', 'jne 0x2010'),
    ('seg_1B55_04.asm', '200D', 'jmp 0x20ad'),
    ('seg_1B55_04.asm', '2010', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_04.asm', '2013', 'les di, ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2016', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1B55_04.asm', '201A', 'xor ah, ah'),
    ('seg_1B55_04.asm', '201C', 'push ax'),
    ('seg_1B55_04.asm', '201D', 'push cs'),
    ('seg_1B55_04.asm', '201E', 'call 0x724a'),
    ('seg_1B55_04.asm', '2021', 'push ax'),
    ('seg_1B55_04.asm', '2022', 'lea di, [bp - 0x104]'),
    ('seg_1B55_04.asm', '2026', 'push ss'),
    ('seg_1B55_04.asm', '2027', 'push di'),
    ('seg_1B55_04.asm', '2028', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_1B55_04.asm', '202B', 'les di, ptr [0xd7aa]'),
    ('seg_1B55_04.asm', '202F', 'add di, ax'),
    ('seg_1B55_04.asm', '2031', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_04.asm', '2034', 'push ax'),
    ('seg_1B55_04.asm', '2035', 'call far 26C9:0C6F'),
    ('seg_1B55_04.asm', '203A', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_04.asm', '203D', 'push ax'),
    ('seg_1B55_04.asm', '203E', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_04.asm', '2041', 'push ax'),
    ('seg_1B55_04.asm', '2042', 'mov di, 0xdd5c'),
    ('seg_1B55_04.asm', '2045', 'push ds'),
    ('seg_1B55_04.asm', '2046', 'push di'),
    ('seg_1B55_04.asm', '2047', 'call far 232A:041B'),
    ('seg_1B55_04.asm', '204C', 'lea di, [bp - 0x104]'),
    ('seg_1B55_04.asm', '2050', 'push ss'),
    ('seg_1B55_04.asm', '2051', 'push di'),
    ('seg_1B55_04.asm', '2052', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_04.asm', '2055', 'push cs'),
    ('seg_1B55_04.asm', '2056', 'call 0x44dc'),
    ('seg_1B55_04.asm', '2059', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_04.asm', '205C', 'push ax'),
    ('seg_1B55_04.asm', '205D', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '2060', 'inc ax'),
    ('seg_1B55_04.asm', '2061', 'inc ax'),
    ('seg_1B55_04.asm', '2062', 'push ax'),
    ('seg_1B55_04.asm', '2063', 'mov di, 0xdd5c'),
    ('seg_1B55_04.asm', '2066', 'push ds'),
    ('seg_1B55_04.asm', '2067', 'push di'),
    ('seg_1B55_04.asm', '2068', 'call far 232A:039D'),
    ('seg_1B55_04.asm', '206D', 'les di, ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2070', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1B55_04.asm', '2074', 'xor ah, ah'),
    ('seg_1B55_04.asm', '2076', 'mov di, ax'),
    ('seg_1B55_04.asm', '2078', 'mov al, byte ptr [di - 0x78f8]'),
    ('seg_1B55_04.asm', '207C', 'push ax'),
    ('seg_1B55_04.asm', '207D', 'lea di, [bp - 0x104]'),
    ('seg_1B55_04.asm', '2081', 'push ss'),
    ('seg_1B55_04.asm', '2082', 'push di'),
    ('seg_1B55_04.asm', '2083', 'les di, ptr [bp - 4]'),
    ('seg_1B55_04.asm', '2086', 'mov al, byte ptr es:[di + 6]'),
    ('seg_1B55_04.asm', '208A', 'xor ah, ah'),
    ('seg_1B55_04.asm', '208C', 'mov di, ax'),
    ('seg_1B55_04.asm', '208E', 'mov al, byte ptr [di - 0x78ea]'),
    ('seg_1B55_04.asm', '2092', 'push ax'),
    ('seg_1B55_04.asm', '2093', 'call far 26C9:0C6F'),
    ('seg_1B55_04.asm', '2098', 'mov al, byte ptr [bp + 8]'),
    ('seg_1B55_04.asm', '209B', 'push ax'),
    ('seg_1B55_04.asm', '209C', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_04.asm', '209F', 'add ax, 0xe'),
    ('seg_1B55_04.asm', '20A2', 'push ax'),
    ('seg_1B55_04.asm', '20A3', 'mov di, 0xdd5c'),
    ('seg_1B55_04.asm', '20A6', 'push ds'),
    ('seg_1B55_04.asm', '20A7', 'push di'),
    ('seg_1B55_04.asm', '20A8', 'call far 232A:041B'),
    ('seg_1B55_04.asm', '20AD', 'leave'),
    ('seg_1B55_04.asm', '20AE', 'retf 6'),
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

MARKS, LETTERS = 0x8708, 0x8716


def make(args, put=None, regions=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return '1FF1', tuple(args), bytes(ds), {k: bytes(v) for k, v in (regions or {}).items()}, {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    player = rng.choice([0, 0, 1, 2, 7, 255, 256, 257, 511, 999, rng.randrange(1000)])
    kind = rng.choice([0, 1, 5, 13, 14, 127, 128, 255, rng.randrange(256)])
    records = bytearray(rng.randbytes(0x2000))
    records[(player * 8 + 6) & 0xFFFF] = kind
    put = {MARKS + kind: rng.randrange(256), LETTERS + kind: rng.randrange(256)}
    script = {'724A': [rng.randrange(0x10000)], '44DC': [rng.randbytes(rng.choice([0, 1, 5, 12, 40]))]}
    return make([player, rng.choice([0, 1, 4, 5, 20, 0xFF, 0x100, 0x1FF, 0x1234]), rng.choice([0, 1, 60, 0x3C, 0xFF, 0x100, 0x1FF, 0xFFFE, 0xFFFF])], put,
                {'records': bytes(records), 'initials': rng.randbytes(0x400)}, script)


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('1FF1(0, ...): player 0 prints nothing', *make([0, 4, 60]))
named('1FF1(player, row, column): 724A(player, class) first; the first letter (the byte of the table at DS:D7AA) as a one-character string with that word at (column, row); 44DC fills the name; the name at (column + 2, row); the class\'s second mark (DS:8716 + class) at (column + 14, row)',
      *make([3, 5, 60], {MARKS + 9: 0x41, LETTERS + 9: 0x42}, {'records': bytes([0] * 30 + [9]), 'initials': bytes([0, 0, 0, 0x4A])}, {'724A': [0x1234], '44DC': [b'Hendry']}))
named('1FF1: the high byte of the player word is carried into the first text call\'s column and row (the stale high byte of AH), not into the others', *make([0x102, 5, 60], {}, {'records': bytes(0x2000), 'initials': bytes(0x400)}, {'724A': [7], '44DC': [b'X']}))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [random_case(rng) for _ in range(400)]
    for player in (1, 255, 256, 257, 511, 512, 999):
        for row, column in ((0, 0), (0xFF, 0xFF), (0x100, 0x100), (0x1FF, 0xFFF0)):
            records = bytearray(0x2000)
            records[player * 8 + 6] = 4
            cases.append(make([player, row, column], {MARKS + 4: 0x5A, LETTERS + 4: 0xA5}, {'records': bytes(records), 'initials': bytes(range(256)) * 4}, {'724A': [0xFFFF], '44DC': [bytes(range(1, 30))]}))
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
    return {'task': 'T473', 'what': 'the calls to the stubs (with the strings) and the bytes written by 1B55:1FF1 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T473 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
