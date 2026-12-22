#!/usr/bin/env python3
"""T475: the competitions' sorts `01EF:3FC3`, `40A1`, `41EC` and `4227`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
Nothing is stubbed."""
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
    spec = importlib.util.spec_from_file_location(f't459_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('sort_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'sorts-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'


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
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


CALL_SITES = {      # the pattern of the operand, the call sites
    '3FC3': ('call (?:far 01EF:3FC3|0x(?:3fc3|13fc3|ffff3fc3))\\b', [('seg_01EF_06.asm', '4085'), ('seg_01EF_06.asm', '409A'), ('seg_01EF_06.asm', '420A')]),
    '40A1': ('call (?:far 01EF:40A1|0x(?:40a1|140a1|ffff40a1))\\b', [('seg_01EF_06.asm', '4218')]),
    '41EC': ('call (?:far 01EF:41EC|0x(?:41ec|141ec|ffff41ec))\\b', [('seg_01EF_07.asm', '4B7E')]),
    '4227': ('call (?:far 01EF:4227|0x(?:4227|14227|ffff4227))\\b', [('seg_01EF_06.asm', '42E9'), ('seg_01EF_06.asm', '42FE'), ('seg_01EF_06.asm', '446E')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems


FUZZ = [(1, 400)]
KINDS = ('quick_groups', 'tie', 'groups_sort', 'quick_table')
ENTRY = {'quick_groups': (0x01EF, 0x3FC3), 'tie': (0x01EF, 0x40A1), 'groups_sort': (0x01EF, 0x41EC), 'quick_table': (0x01EF, 0x4227)}
BASES = {'groups': ORACLE.LAYOUT['groups'][2], 'table': ORACLE.LAYOUT['table'][2]}


def case(kind, rng):
    n_rec = 40
    rec = {}
    for which in ('groups', 'table'):
        buf = bytearray(12 * ORACLE.NREC)
        for cid in range(1, n_rec + 1):
            at = 12 * (cid - 1)
            buf[at + 1] = rng.choice([0, 1, 2, 3, 3, 3, 4, 6, 9, rng.randrange(256)])
            buf[at + 8:at + 10] = rng.choice([0, 1, 5, 10, 0x7F, 0x80, 0xFF, rng.randrange(65536)]).to_bytes(2, 'little')
            buf[at + 10:at + 12] = rng.choice([0, 1, 5, 10, 0x7F, 0x80, 0xFF, rng.randrange(65536)]).to_bytes(2, 'little')
        for cid in range(1, n_rec + 1):                      # many clubs on equal points, some with the same goal difference and different goals for
            at = 12 * (cid - 1)
            if rng.random() < 0.6:
                buf[at + 1] = rng.choice([3, 4])
            if rng.random() < 0.4:
                gf = rng.choice([rng.randrange(65536), rng.randrange(0x300), 0x105, 0x005])
                gd = rng.choice([0, 1, 2, -1, 0x100, 0x101])
                buf[at + 8:at + 10] = gf.to_bytes(2, 'little')
                buf[at + 10:at + 12] = ((gf - gd) & 0xFFFF).to_bytes(2, 'little')
        rec[which] = bytes(buf)
    ds = {}
    if kind in ('quick_groups', 'tie', 'groups_sort'):
        ids = rng.sample(range(1, n_rec + 1), 8) if rng.random() < 0.8 else [rng.randrange(1, n_rec + 1) for _ in range(8)]
        ds[0xDCAD + 1] = bytes(ids)
        a = rng.randrange(1, 9)
        b = rng.choice([min(8, a + 1), min(8, a + 1), rng.randrange(a, 9)])
        args = (a, b)
        if kind == 'groups_sort':
            args = ()
    else:
        n = rng.randrange(2, 20)
        ds[0xD7D5 + 1] = bytes(rng.sample(range(1, n_rec + 1), n) if rng.random() < 0.8 else [rng.randrange(1, n_rec + 1) for _ in range(n)])
        a = rng.randrange(1, n + 1)
        b = rng.randrange(a, n + 1)
        args = (a, b)
    state = {'groups': rec['groups'], 'table': rec['table'], 'ds': ds, 'fill': rng.choice([0, 1, 0x55]), 'bases': BASES}
    return kind, state, {}, args


def run_machine(kind, state, values, args):
    a = list(args) + ([ORACLE.FRAME] if kind in ('quick_groups', 'tie', 'quick_table') else [])
    return ORACLE.call(ENTRY[kind], a, state, values, near=True)


def run_model(kind, state, values, args, model=MODEL):
    return model.run(kind, state, args)


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        s = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    for a, b in s.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    for which in ('groups', 'table'):
        if out[which] != state[which]:
            problems.append(f'{label}: the {which} records changed')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 4 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values, args) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values, args)
        problems += problems_of(kind, state, values, args, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named(kind, ids, rows, args=()):
    """A hand-made state: the order array holds `ids` from position 1 and the clubs' records `rows` {id: (points, goals for, goals against)}."""
    _, state, values, _ = case(kind, random.Random(7))
    groups = bytearray(12 * ORACLE.NREC)
    for cid, (pts, gf, ga) in rows.items():
        at = 12 * (cid - 1)
        groups[at + 1] = pts
        groups[at + 8:at + 10] = gf.to_bytes(2, 'little')
        groups[at + 10:at + 12] = ga.to_bytes(2, 'little')
    state['groups'] = state['table'] = bytes(groups)
    base = 0xDCAD if kind != 'quick_table' else 0xD7D5
    state['ds'] = {base + 1: bytes(ids)}
    return kind, state, {}, args


def order(out, base, n):
    return list(out['ds'][base + 1:base + 1 + n])


CLAIMS = [      # (name, kind, ids, rows, args, the order expected at positions 1 ... n)
    ('the quicksort orders by points, most first: 3, 9, 5 points become the clubs 2 (9), 3 (5), 1 (3)', 'quick_groups', [1, 2, 3, 0, 0, 0, 0, 0], {1: (3, 0, 0), 2: (9, 0, 0), 3: (5, 0, 0)}, (1, 3), [2, 3, 1]),
    ('the quicksort leaves positions outside a ... b alone', 'quick_groups', [1, 2, 3, 4, 5, 6, 7, 8], {k: (k, 0, 0) for k in range(1, 9)}, (2, 4), [1, 4, 3, 2, 5, 6, 7, 8]),
    ('equal points: the better goal difference goes first (40A1)', 'tie', [1, 2, 0, 0, 0, 0, 0, 0], {1: (5, 3, 3), 2: (5, 4, 1)}, (1, 2), [2, 1]),
    ('equal points and goal difference: the more goals for goes first', 'tie', [1, 2, 0, 0, 0, 0, 0, 0], {1: (5, 3, 1), 2: (5, 5, 3)}, (1, 2), [2, 1]),
    ('unequal points are left as the quicksort ordered them (40A1 alone)', 'tie', [1, 2, 0, 0, 0, 0, 0, 0], {1: (4, 3, 1), 2: (5, 9, 0)}, (1, 2), [1, 2]),
    ('the group sort treats positions 1-4 and 5-8 apart', 'groups_sort', [1, 2, 3, 4, 5, 6, 7, 8], {k: (k, 0, 0) for k in range(1, 9)}, (), [4, 3, 2, 1, 8, 7, 6, 5]),
    ('the league table sort (4227) orders the same way over its own array', 'quick_table', [3, 1, 2], {1: (2, 0, 0), 2: (7, 0, 0), 3: (4, 0, 0)}, (1, 3), [2, 3, 1]),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, ids, rows, args, want in CLAIMS:
        kind, state, values, args = named(kind, ids, rows, args)
        out = run_machine(kind, state, values, args)
        if 'error' in out:
            problems.append(f'{name}: the machine stopped: {out["error"]}')
            continue
        base = 0xDCAD if kind != 'quick_table' else 0xD7D5
        if order(out, base, len(want)) != want:
            problems.append(f'{name}: the machine code gives {order(out, base, len(want))}, the claim is {want}')
        problems += problems_of(kind, state, values, args, model, name, out)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 4 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'swaps by the tie pass': 0, 'cases where the tie pass swapped': 0, 'array changed': 0}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        s = run_model(kind, state, values, args)
        hist['swaps by the tie pass'] += len(s.swaps)
        hist['cases where the tie pass swapped'] += int(bool(s.swaps))
        hist['array changed'] += int(any(s.ds[a] != b for a, raw in state['ds'].items() for a, b in [(a + k, raw[k]) for k in range(len(raw))]))
    return {'schema': 'sorts/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T475 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T475 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims')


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
