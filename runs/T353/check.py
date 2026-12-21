#!/usr/bin/env python3
"""T353: the match engine's event-window routine `0AB9:6305`: the listing it is run from, the rule (`model.py`) and the routine's machine code.

    python3 runs/T353/check.py --check       the listing (digest of the routine, every instruction), the rule against the machine code on the named calls, on seeded random states and on the boundary calls (the calls
                                             to the stubs, the data segment, the stack)
    python3 runs/T353/check.py --record      write window-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't353_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'window-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '6305'): ('seg_0AB9_10.asm', 'a1da170b1a6c42967a0af1ba5b25023ef3ff8ebebec59dee3d695499c4dbe3b7', 86),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_10.asm', '6305', 'enter 8, 0'),
    ('seg_0AB9_10.asm', '6309', 'imul di, word ptr [bp + 4], 0x19'),
    ('seg_0AB9_10.asm', '630D', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '6311', 'push ds'),
    ('seg_0AB9_10.asm', '6312', 'pop es'),
    ('seg_0AB9_10.asm', '6313', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_10.asm', '6316', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_10.asm', '6319', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_10.asm', '631C', 'cmp ax, word ptr [0xd2e]'),
    ('seg_0AB9_10.asm', '6320', 'jne 0x6325'),
    ('seg_0AB9_10.asm', '6322', 'jmp 0x63df'),
    ('seg_0AB9_10.asm', '6325', 'mov byte ptr [0xcf53], 1'),
    ('seg_0AB9_10.asm', '632A', 'mov byte ptr es:[di + 0x13], 0xc'),
    ('seg_0AB9_10.asm', '632F', 'xor ax, ax'),
    ('seg_0AB9_10.asm', '6331', 'mov word ptr es:[di + 0x14], ax'),
    ('seg_0AB9_10.asm', '6335', 'mov ax, word ptr [0xd30]'),
    ('seg_0AB9_10.asm', '6338', 'mov word ptr es:[di + 8], ax'),
    ('seg_0AB9_10.asm', '633C', 'mov al, byte ptr [0xd0b8]'),
    ('seg_0AB9_10.asm', '633F', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_10.asm', '6342', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_10.asm', '6347', 'mov al, byte ptr [0xd0ba]'),
    ('seg_0AB9_10.asm', '634A', 'mov byte ptr [bp - 4], al'),
    ('seg_0AB9_10.asm', '634D', 'mov byte ptr [0xd0ba], 0'),
    ('seg_0AB9_10.asm', '6352', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_10.asm', '6357', 'jne 0x63b5'),
    ('seg_0AB9_10.asm', '6359', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '635C', 'push es'),
    ('seg_0AB9_10.asm', '635D', 'push di'),
    ('seg_0AB9_10.asm', '635E', 'push cs'),
    ('seg_0AB9_10.asm', '635F', 'call 0x72bb'),
    ('seg_0AB9_10.asm', '6362', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_10.asm', '6367', 'jmp 0x636c'),
    ('seg_0AB9_10.asm', '6369', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_10.asm', '636C', 'call 0x79ed'),
    ('seg_0AB9_10.asm', '636F', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_10.asm', '6373', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_10.asm', '6377', 'xor ah, ah'),
    ('seg_0AB9_10.asm', '6379', 'push ax'),
    ('seg_0AB9_10.asm', '637A', 'call far 1998:00D6'),
    ('seg_0AB9_10.asm', '637F', 'call far 24BC:0C58'),
    ('seg_0AB9_10.asm', '6384', 'or al, al'),
    ('seg_0AB9_10.asm', '6386', 'je 0x638d'),
    ('seg_0AB9_10.asm', '6388', 'call far 232A:099B'),
    ('seg_0AB9_10.asm', '638D', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_10.asm', '6391', 'add di, 0xccef'),
    ('seg_0AB9_10.asm', '6395', 'push ds'),
    ('seg_0AB9_10.asm', '6396', 'push di'),
    ('seg_0AB9_10.asm', '6397', 'push cs'),
    ('seg_0AB9_10.asm', '6398', 'call 0x6e28'),
    ('seg_0AB9_10.asm', '639B', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_10.asm', '639F', 'jne 0x6369'),
    ('seg_0AB9_10.asm', '63A1', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '63A4', 'push es'),
    ('seg_0AB9_10.asm', '63A5', 'push di'),
    ('seg_0AB9_10.asm', '63A6', 'push cs'),
    ('seg_0AB9_10.asm', '63A7', 'call 0x1f99'),
    ('seg_0AB9_10.asm', '63AA', 'or al, al'),
    ('seg_0AB9_10.asm', '63AC', 'jne 0x63b5'),
    ('seg_0AB9_10.asm', '63AE', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_10.asm', '63B3', 'je 0x6359'),
    ('seg_0AB9_10.asm', '63B5', 'mov al, byte ptr [bp - 4]'),
    ('seg_0AB9_10.asm', '63B8', 'mov byte ptr [0xd0ba], al'),
    ('seg_0AB9_10.asm', '63BB', 'mov al, byte ptr [bp - 3]'),
    ('seg_0AB9_10.asm', '63BE', 'mov byte ptr [0xd0b8], al'),
    ('seg_0AB9_10.asm', '63C1', 'mov ax, word ptr [0xd2e]'),
    ('seg_0AB9_10.asm', '63C4', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '63C7', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_10.asm', '63CA', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_10.asm', '63CF', 'jne 0x63d7'),
    ('seg_0AB9_10.asm', '63D1', 'push es'),
    ('seg_0AB9_10.asm', '63D2', 'push di'),
    ('seg_0AB9_10.asm', '63D3', 'push cs'),
    ('seg_0AB9_10.asm', '63D4', 'call 0x6e28'),
    ('seg_0AB9_10.asm', '63D7', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_10.asm', '63DA', 'mov byte ptr es:[di + 0x13], 0'),
    ('seg_0AB9_10.asm', '63DF', 'leave'),
    ('seg_0AB9_10.asm', '63E0', 'ret 2'),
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


def machine(name, args, ds, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, table2, script)


def compare(name, args, ds, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the stack."""
    want = machine(name, args, ds, table2, script)
    try:
        calls, d2 = model.rule(name, list(args), ds, table2, script)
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

WORDS = [0, 1, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F]          # answers with a stale high byte
DELAYS = [0, 1, 0x80, 0xFF, 0x100, 0x1FF]


def case(args=(0,), put=None, table2=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return '6305', tuple(args), bytes(ds), bytes(table2 or b'').ljust(ORACLE.TABLE2_SIZE, b'\0'), {k: list(v) for k, v in (script or {}).items()}


def word(put, at, v):
    put[at], put[at + 1] = v & 0xFF, v >> 8


def random_case(rng, name=None):
    put = {}
    i = rng.choice([0, 1, 2, 3, 0x10, 0x20, 0x100, 0xFFFF])
    rec = (0xCCEF + 0x19 * i) & 0xFFFF
    word(put, 0xD2E, rng.choice([0, 1, 0x100, 0xFFFF, 0x5A5A]))
    word(put, 0xD30, rng.choice([0, 1, 0x100, 0xFFFF, 0x1234]))
    word(put, rec, rng.choice([0, 1, 0x100, 0xFFFF, 0x5A5A, put[0xD2E] | put[0xD2F] << 8]))
    word(put, (rec + 0x14) & 0xFFFF, rng.choice(DELAYS))
    word(put, (rec + 8) & 0xFFFF, rng.choice(DELAYS))
    put[(rec + 0x13) & 0xFFFF] = rng.choice([0, 1, 0xC, 0xFF])
    put[0xCF53] = rng.choice([0, 1])
    put[0xD0B8] = rng.choice([0, 1, 0xFF])
    put[0xD0BA] = rng.choice([0, 1, 0xFF])
    put[0xD074] = rng.choice([0, 0, 0, 1, 0xFF])
    table2 = bytes([0, 0, rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF])])
    rounds = rng.choice([1, 2, 3])
    script = {'1F99': [rng.choice([0, 0x100]) for _ in range(rounds - 1)] + [rng.choice([1, 0x101, 0x1FF, 0x7F, 0x80, 0xFF])], '0C58': [rng.choice(WORDS) if rng.random() < 0.4 else 0 for _ in range(rng.choice([0, 22, 66]))]}
    return case((i,), put, table2, script)


NAMED = []          # (claim, routine, args, ds, table2, script)


def named(claim, *c):
    NAMED.append((claim, *c))


def mark(i, shown, current, frozen=0, extra=None):
    put = {0xD074: frozen}
    rec = 0xCCEF + 0x19 * i
    word(put, rec, shown)
    word(put, 0xD2E, current)
    word(put, 0xD30, 0x1234)
    put.update(extra or {})
    return put


named('6305: the record already shows the current mark: nothing', *case((2,), mark(2, 7, 7)))
named('6305: another mark: the record is set (state 0xC, delay 0, the clock), the window redrawn until 1F99 answers non-zero, the mark and the keys restored', *case((2,), mark(2, 1, 7, extra={0xD0B8: 5, 0xD0BA: 6}), script={'1F99': [1]}))
named('6305: 1F99 answers zero twice: the 22 records are redrawn three times', *case((2,), mark(2, 1, 7), script={'1F99': [0, 0, 1]}))
named('6305: a key waiting (0C58 non-zero): 099B is called in that round', *case((2,), mark(2, 1, 7), script={'1F99': [1], '0C58': [1] + [0] * 21}))
named('6305: DS:D074 non-zero: no redraw at all; the mark is set and the state cleared', *case((2,), mark(2, 1, 7, frozen=1)))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(500)]
    for shown, current in ((0, 0), (1, 0), (0, 1), (0x100, 0x100), (0x100, 0x101), (0x1FF, 0x2FF)):
        for frozen in (0, 1):
            cases.append(case((1,), mark(1, shown, current, frozen), script={'1F99': [0x101]}))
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
    for claim, name, args, ds, table2, script in NAMED:
        want = machine(name, args, ds, table2, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T353', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:6305 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T353 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
