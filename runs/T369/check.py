#!/usr/bin/env python3
"""T369: the match engine's match driver `0AB9:7C3F`: the listing it is run from, the rule (`model.py`) and the routine's machine code.

    python3 runs/T369/check.py --check       the listing (digest of the routine, every instruction), the rule against the machine code on the named calls, on seeded random states and on the boundary calls (the calls
                                             to the stubs, the data segment, the stack)
    python3 runs/T369/check.py --record      write drive-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't369_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'drive-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '7C3F'): ('seg_0AB9_13.asm', '3e2469142aa6376218b1a86438c42c3bebf0acf50d1b6b0155c172b5024c2b78', 60),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_13.asm', '7C3F', 'enter 6, 0'),
    ('seg_0AB9_13.asm', '7C43', 'mov byte ptr [0xd0ba], 0'),
    ('seg_0AB9_13.asm', '7C48', 'mov byte ptr [0xd0a1], 0'),
    ('seg_0AB9_13.asm', '7C4D', 'call 0x6b2f'),
    ('seg_0AB9_13.asm', '7C50', 'call 0x1d3a'),
    ('seg_0AB9_13.asm', '7C53', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7C58', 'jne 0x7c62'),
    ('seg_0AB9_13.asm', '7C5A', 'push 1'),
    ('seg_0AB9_13.asm', '7C5C', 'call 0x1c7e'),
    ('seg_0AB9_13.asm', '7C5F', 'call 0x75e5'),
    ('seg_0AB9_13.asm', '7C62', 'mov byte ptr [0xcf53], 0'),
    ('seg_0AB9_13.asm', '7C67', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7C6C', 'je 0x7c73'),
    ('seg_0AB9_13.asm', '7C6E', 'call 0xdd02'),
    ('seg_0AB9_13.asm', '7C71', 'jmp 0x7c8e'),
    ('seg_0AB9_13.asm', '7C73', 'call 0x7a02'),
    ('seg_0AB9_13.asm', '7C76', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7C7B', 'jne 0x7c8e'),
    ('seg_0AB9_13.asm', '7C7D', 'call 0x33e'),
    ('seg_0AB9_13.asm', '7C80', 'call 0x760c'),
    ('seg_0AB9_13.asm', '7C83', 'push 0'),
    ('seg_0AB9_13.asm', '7C85', 'mov di, 0xcf3c'),
    ('seg_0AB9_13.asm', '7C88', 'push ds'),
    ('seg_0AB9_13.asm', '7C89', 'push di'),
    ('seg_0AB9_13.asm', '7C8A', 'push cs'),
    ('seg_0AB9_13.asm', '7C8B', 'call 0x770e'),
    ('seg_0AB9_13.asm', '7C8E', 'push bp'),
    ('seg_0AB9_13.asm', '7C8F', 'call 0x7b7b'),
    ('seg_0AB9_13.asm', '7C92', 'or al, al'),
    ('seg_0AB9_13.asm', '7C94', 'je 0x7c67'),
    ('seg_0AB9_13.asm', '7C96', 'cmp byte ptr [0xd074], 0'),
    ('seg_0AB9_13.asm', '7C9B', 'jne 0x7cc8'),
    ('seg_0AB9_13.asm', '7C9D', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_13.asm', '7CA1', 'jmp 0x7ca6'),
    ('seg_0AB9_13.asm', '7CA3', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_13.asm', '7CA6', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_13.asm', '7CA9', 'cwde'),
    ('seg_0AB9_13.asm', '7CAA', 'imul di, ax, 7'),
    ('seg_0AB9_13.asm', '7CAD', 'add di, 0xcf2e'),
    ('seg_0AB9_13.asm', '7CB1', 'push ds'),
    ('seg_0AB9_13.asm', '7CB2', 'push di'),
    ('seg_0AB9_13.asm', '7CB3', 'call far 1998:093F'),
    ('seg_0AB9_13.asm', '7CB8', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_13.asm', '7CBC', 'jne 0x7ca3'),
    ('seg_0AB9_13.asm', '7CBE', 'mov di, 0xcf3c'),
    ('seg_0AB9_13.asm', '7CC1', 'push ds'),
    ('seg_0AB9_13.asm', '7CC2', 'push di'),
    ('seg_0AB9_13.asm', '7CC3', 'call far 1998:093F'),
    ('seg_0AB9_13.asm', '7CC8', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_13.asm', '7CCD', 'call far 232A:022E'),
    ('seg_0AB9_13.asm', '7CD2', 'leave'),
    ('seg_0AB9_13.asm', '7CD3', 'ret'),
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

WORDS = [0, 1, 2, 0x100, 0x101, 0xFF00, 0x1FF, 0x80, 0x7F, 0xFFFF]          # answers with a stale high byte


def case(name='7C3F', put=None, script=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    return name, (), bytes(ds), {k: list(v) for k, v in (script or {}).items()}


def random_case(rng, name=None):
    put = {0xD0BA: rng.choice([0, 1, 7]), 0xD0A1: rng.choice([0, 1, 7]), 0xD074: rng.choice([0, 0, 1, 0xFF]), 0xCF53: rng.choice([0, 1]), 0xD0B8: rng.choice([0, 1, 9])}
    rounds = rng.choice([1, 2, 3, 5])
    answers = [rng.choice([0, 0x100]) for _ in range(rounds - 1)] + [rng.choice([1, 0x101, 0x1FF, 0x80, 0xFF])]       # the loop ends with the last answer (the low byte non-zero)
    script = {'7B7B': answers, '6B2F': [rng.choice(WORDS)], '1D3A': [rng.choice(WORDS)], '7A02': [rng.choice(WORDS)]}
    return case('7C3F', put, script)


NAMED = []          # (claim, routine, args, ds, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('7C3F: DS:D074 zero: 6B2F, 1D3A, 1C7E(1), 75E5; the loop 7A02, 033E, 760C, 770E(0, DS:CF3C) until 7B7B answers non-zero; then 093F for the two line records and the last one; DS:D0B8 := 0; 022E', *case(put={0xD074: 0, 0xD0BA: 5, 0xD0A1: 6, 0xCF53: 1, 0xD0B8: 3}, script={'7B7B': [0, 0, 1]}))
named('7C3F: DS:D074 non-zero: 6B2F, 1D3A; the loop calls DD02 only; no 093F', *case(put={0xD074: 1}, script={'7B7B': [0, 1]}))
named('7C3F: the loop ends at once when 7B7B answers non-zero the first time', *case(put={0xD074: 0}, script={'7B7B': [0x101]}))
named('7C3F: a 7B7B answer whose low byte is zero (0x100) does not end the loop', *case(put={0xD074: 0}, script={'7B7B': [0x100, 1]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(400)]
    for frozen in (0, 1, 0xFF):
        for last in (1, 0x101, 0x80, 0xFF, 0x1FF):
            cases.append(case(put={0xD074: frozen}, script={'7B7B': [last]}))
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
    for claim, name, args, ds, script in NAMED:
        want = machine(name, args, ds, script)
        out.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T369', 'what': 'the calls to the stubs and the bytes written by the routine 0AB9:7C3F run as machine code from the listing bytes', 'cases': out}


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
    print(f'T369 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
