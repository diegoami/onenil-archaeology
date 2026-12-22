#!/usr/bin/env python3
"""T501: the record finder `1B55:5C6E(list, id)`: the listing it is run from, the rule (`model.py`) and the routine's machine code.

    python3 runs/T501/check.py --check       the listing (the digest of the routine, every instruction), the rule against the machine code on the named calls, on seeded random states and on the boundary calls
    python3 runs/T501/check.py --record      write finder-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't501_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'finder-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '5C6E'): ('seg_1B55_09.asm', '3a0b87aca684dbfd2c13466dff31771920a2c764c8cd1898f262fb555bd1b3ac', 26),
}
CITED = [   # (file, address, the listing's text): every instruction of 5C6E
    ('seg_1B55_09.asm', '5C6E', 'enter 4, 0'),
    ('seg_1B55_09.asm', '5C72', 'xor ax, ax'),
    ('seg_1B55_09.asm', '5C74', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_09.asm', '5C77', 'mov word ptr [bp - 4], 1'),
    ('seg_1B55_09.asm', '5C7C', 'jmp 0x5c81'),
    ('seg_1B55_09.asm', '5C7E', 'inc word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5C81', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5C84', 'shl ax, 1'),
    ('seg_1B55_09.asm', '5C86', 'les di, ptr [bp + 6]'),
    ('seg_1B55_09.asm', '5C89', 'add di, ax'),
    ('seg_1B55_09.asm', '5C8B', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_09.asm', '5C8F', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_1B55_09.asm', '5C92', 'jne 0x5c9c'),
    ('seg_1B55_09.asm', '5C94', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5C97', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_09.asm', '5C9A', 'jmp 0x5ca2'),
    ('seg_1B55_09.asm', '5C9C', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_1B55_09.asm', '5CA0', 'jne 0x5c7e'),
    ('seg_1B55_09.asm', '5CA2', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_09.asm', '5CA5', 'leave'),
    ('seg_1B55_09.asm', '5CA6', 'retf 6'),
    # the sort a swap ends in while DS:0D91 is 1 (a shown match): 0AB9:164F (F496, "What this means")
    ('seg_0AB9_21.asm', 'E2DC', 'mov byte ptr [0xd91], 1'),
    ('seg_0AB9_21.asm', 'E46B', 'mov byte ptr [0xd91], 0'),
    ('seg_0AB9_19.asm', 'C426', 'cmp byte ptr [0xd91], 0'),
    ('seg_0AB9_19.asm', 'C42B', 'je 0xc432'),
    ('seg_0AB9_19.asm', 'C42D', 'call 0x1164f'),
    ('seg_0AB9_03.asm', '1753', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_03.asm', '1756', 'mov byte ptr [bp + di - 0x15], 0xe'),
    ('seg_0AB9_03.asm', '1796', 'cmp al, byte ptr [bp + di - 0x15]'),
    ('seg_0AB9_03.asm', '1799', 'jb 0x179e'),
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
    if want['calls'] != calls or want['ds'] != d2 or want['regions'] != r2 or not want['balanced'] or want['ax'] & 0xFFFF != answer:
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

def make(ident, words, offset=0):
    memory = bytearray(0x400)
    for k, w in enumerate(words):
        memory[offset + 2 * k:offset + 2 * k + 2] = (w & 0xFFFF).to_bytes(2, 'little')
    return '5C6E', (ident, 0x6000, offset), base_ds(), {'memory': bytes(memory)}, {}


def random_case(rng, name=None):
    pool = [rng.randrange(0x10000) for _ in range(4)] + [0, 1, 0xFFFF, 0x100, 0x101]
    words = [rng.choice(pool) for _ in range(rng.choice([0, 5, 20, 20, 25]))]
    ident = rng.choice(pool + [words[0]] if words else pool)
    return make(ident, words, rng.choice([0, 0, 2, 0x20, rng.randrange(0x200)]))


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('5C6E(id, list): the first place from 1 to 20 whose word is the id', *make(7, [3, 5, 7, 9]))
named('5C6E: the first of two equal words', *make(7, [3, 7, 5, 7, 7]))
named('5C6E: an id that is not in the list: 0', *make(8, [3, 5, 7, 9] + [1] * 16))
named('5C6E: the last place, 20', *make(9, [1] * 19 + [9]))
named('5C6E: the place 21 is not read: an id only at the 21st word is not found', *make(9, [1] * 20 + [9]))
named('5C6E: the id 0 finds the first empty place', *make(0, [3, 5, 0, 9, 0]))
named('5C6E: all words are compared whole: 0x0107 is not 7', *make(7, [0x0107, 0x0700, 7]))
named('5C6E: a list at an offset in the segment', *make(5, [1, 2, 5], 0x40))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [random_case(rng) for _ in range(400)]
    for k in range(1, 22):
        cases.append(make(9, [1] * (k - 1) + [9] + [9] * 3))
    for ident in (0, 1, 0xFFFF, 0x8000, 0x7FFF):
        cases.append(make(ident, [ident] + [0] * 19))
        cases.append(make(ident, [(ident + 1) & 0xFFFF] * 20))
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
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'answer': want['ax'] & 0xFFFF, 'balanced': want['balanced']})
    return {'task': 'T501', 'what': 'the answers and the bytes written by 1B55:5C6E run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: answer {old["answer"]}, the routine gives {new["answer"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:700])
    if problems:
        return 1
    print(f'T501 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
        RECORD.write_text(json.dumps(build_record(), separators=(',', ':')) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
