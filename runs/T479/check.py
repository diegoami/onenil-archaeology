#!/usr/bin/env python3
"""T479: the domestic cups' round draw `06E8:0AD1`, `102E`, `106A` and `1081`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
The callees other than `24BC:01C2` are stubbed and their answers scripted."""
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


ORACLE = _load('cups_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'cups-r0001.json'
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
    '0AD1': ('call far 06E8:0AD1\\b', [('seg_01EF_04.asm', '2D43'), ('seg_01EF_04.asm', '2D4C'), ('seg_01EF_07.asm', '4DAA')]),
    '102E': ('call 0x(?:102e|1102e|ffff102e)\\b', [('seg_06E8_02.asm', '1471')]),
    '106A': ('call far 06E8:106A\\b', [('seg_01EF_07.asm', '4D95')]),
    '1081': ('call 0x(?:1081|11081|ffff1081)\\b', [('seg_06E8_02.asm', '13A6'), ('seg_06E8_02.asm', '13B7'), ('seg_06E8_02.asm', '13C8'), ('seg_06E8_02.asm', '13D9')]),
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
KINDS = ('round', 'second', 'table', 'survivors')
ENTRY = {'round': (0x06E8, 0x0AD1), 'second': (0x06E8, 0x102E), 'table': (0x06E8, 0x106A), 'survivors': (0x06E8, 0x1081)}
BASES = {'game': ORACLE.LAYOUT['game'][2], 'calendar': ORACLE.LAYOUT['calendar'][2]}
ROUNDS = [(3, 8), (3, 0xE), (3, 0x12), (3, 0x19), (3, 0x1F), (3, 0x25), (4, 0x17), (4, 0x1D), (4, 0x23), (4, 0x29), (4, 0x2E), (4, 0x33)]
WEEKS = [1, 2, 0xA, 0x14, 0x1B, 0x27, 0x30, 12, 22, 33, 43, 53]


def case(kind, rng):
    game = bytearray(rng.randrange(256) for _ in range(0x100))
    game[3] = rng.choice([0, 1, 2, 3, 4])
    cal = bytearray(rng.choice([0, 0, 3, 4, 5, 7, rng.randrange(256)]) for _ in range(174 * 16))
    ds = {0x2FC: bytes(rng.randrange(256) for _ in range(0x100)), 0x2D6: bytes([0]), 0xD7D6: bytes(rng.randrange(0 if rng.random() < 0.3 else 1, 15) for _ in range(0xB0)), 0xD4FB: bytes(rng.randrange(256) for _ in range(0x210))}
    state = {'game': bytes(game), 'calendar': bytes(cal), 'ds': ds, 'fill': rng.choice([0, 1, 7, 0x55]), 'bases': BASES}
    values = {'draw': [{}] * 4, 'screen': [{}] * 4, 'f1ada': [{'ax': rng.choice([0, 1, 0x100, 0x0201])} for _ in range(300)]}
    args = ()
    if kind == 'round':
        args = rng.choice(ROUNDS)[::-1] if False else rng.choice(ROUNDS)      # (kind, round week)
    elif kind == 'second':
        args = (rng.choice([0x14, 0x1B, 0x27, 0x30, 1, 5, 0x15, 0x16, 0x31, rng.randrange(0x40)]),)
    elif kind == 'table':
        args = (rng.randrange(0, 0x100),)
    else:
        week = rng.choice(WEEKS + [1] * 6)
        count = rng.choice([0, 1, 2, 2, 3, 8, 16, 0x100, 0x102])
        kind_byte = rng.choice([3, 4, 7, 3, 4, 7, 1])
        state['frame'] = {ORACLE.FRAME + 6: bytes([kind_byte, 0]), ORACLE.FRAME - 2: bytes(2)}
        for c in range(1, 15):                          # make the rows of the week name opponents of the frame's kind
            for k in range(2):
                at = 174 * c + 3 * week - 177
                if rng.random() < 0.6 and 0 <= at < len(cal):
                    cal[at] = kind_byte if rng.random() < 0.7 else rng.choice([3, 4, 6])
                    cal[at + 1] = rng.choice([0, 0, rng.randrange(1, 15)])
        if week == 1:
            cal[0:3] = bytes([kind_byte, rng.randrange(1, 15), 0])      # the row of club 1, week 1, is the first byte of the array
        state['calendar'] = bytes(cal)
        args = (count, week, rng.choice([12, 22, 33, 43, 53]))
    return kind, state, values, args


def run_machine(kind, state, values, args):
    if kind == 'round':
        a = [args[1], args[0]]                          # the round's week first, the kind on top
    elif kind == 'survivors':
        a = [args[0], args[1], args[2], ORACLE.FRAME]
    else:
        a = list(args)
    return ORACLE.call(ENTRY[kind], a, state, values, near=kind in ('second', 'survivors'))


def run_model(kind, state, values, args, model=MODEL):
    r = model.Run(state, values)
    if kind == 'round':
        model.draw_round(r, args[1], args[0])
        return None, r
    if kind == 'second':
        return model.second_leg(args[0], r.fill), r
    if kind == 'table':
        return model.table(r, args[0]), r
    model.survivors(r, *args)
    return None, r


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        ret, r = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = [(n, tuple(w)) for n, w in out['events']]
    if got != r.events:
        k = next((i for i, (a, b) in enumerate(zip(got, r.events)) if a != b), min(len(got), len(r.events)))
        problems.append(f'{label}: events differ at {k}: {got[k:k + 2]} != model {r.events[k:k + 2]}')
    if kind in ('second', 'table') and out['ax'] != ret:
        problems.append(f'{label}: the machine says {out["ax"]:#x}, the model {ret:#x}')
    for a, b in r.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    if out['game'] != bytes(r.game):
        problems.append(f'{label}: the game record differs')
    if kind == 'survivors':
        got_ = int.from_bytes(out['stack'][ORACLE.FRAME - 2 - (ORACLE.FRAME - 0x20):ORACLE.FRAME - (ORACLE.FRAME - 0x20)], 'little')
        if got_ != r.fw(ORACLE.FRAME - 2):
            problems.append(f'{label}: the frame word is {got_}, the model says {r.fw(ORACLE.FRAME - 2)}')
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


def names(out):
    return [e[0] for e in out['events']]


def named_round(kind, rw, **kw):
    _, state, values, _ = case('round', random.Random(9))
    game = bytearray(state['game'])
    game[3] = kw.get('n', 2)
    state['game'] = bytes(game)
    return 'round', state, values, (kind, rw)


CLAIMS = [      # (name, kind, round week, claim on the machine's output)
    ('the first round of the League Cup (week 8) is paired by `0926` and drawn, nothing more', 3, 8, lambda o: names(o) == ['round', 'draw']),
    ('the first round of the FA Cup (week 0x17) likewise', 4, 0x17, lambda o: names(o) == ['round', 'draw']),
    ('the League Cup\'s round of week 0xE pairs the 0x20 clubs of week 8 (`0A44(bp, 8, 0x20)`), draws, shows the screens and asks the human managers', 3, 0xE, lambda o: names(o)[:2] == ['pair', 'draw'] and o['events'][0][1][1:] == (8, 0x20) and names(o).count('f34b1') == 2),
    ('week 0xE and the other later rounds also call the draw page `1B55:3D6D(week)`; week 0x25, the final, does not', 3, 0x25, lambda o: names(o).count('f3d6d') == 0),
    ('week 0x12 calls `3D6D`', 3, 0x12, lambda o: names(o).count('f3d6d') == 1),
    ('a week that is not a round of the kind draws only', 3, 0x17, lambda o: names(o)[0] == 'draw'),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, rw, test in CLAIMS:
        kind_, state, values, args = named_round(kind, rw)
        out = run_machine(kind_, state, values, args)
        if 'error' in out:
            problems.append(f'{name}: the machine stopped: {out["error"]}')
            continue
        if not test(out):
            problems.append(f'{name}: the machine code does not give it ({names(out)})')
        problems += problems_of(kind_, state, values, args, model, name, out)
    # the second-leg week: 0x14 -> 0x16, 0x1B -> 0x21, 0x27 -> 0x2B, 0x30 -> 0x35; any other week returns the stack's leftover word
    for week, want in ((0x14, 0x16), (0x1B, 0x21), (0x27, 0x2B), (0x30, 0x35)):
        kind, state, values, args = case('second', random.Random(1))
        out = run_machine(kind, state, values, (week,))
        if out['ax'] != want:
            problems.append(f'102E({week:#x}) is {out["ax"]:#x} in the machine code, the claim is {want:#x}')
    for fill in (0, 3, 0x55):
        kind, state, values, args = case('second', random.Random(1))
        state['fill'] = fill
        out = run_machine(kind, state, values, (0x15,))
        if out['ax'] != fill | fill << 8:
            problems.append(f'102E(0x15) with the stack byte {fill:#x} is {out["ax"]:#x}, not the leftover word')
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 4 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'rounds reached': {}, 'survivors listed': 0, 'payments': 0, 'finalists copied': 0}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        ret, r = run_model(kind, state, values, args)
        if kind == 'round':
            hist['rounds reached'][f'{args[0]}:{args[1]:#x}'] = hist['rounds reached'].get(f'{args[0]}:{args[1]:#x}', 0) + 1
        if kind == 'survivors':
            names_ = [e[0] for e in r.events]
            hist['survivors listed'] += names_.count('f1ada')
            hist['payments'] += names_.count('f4b1c')
            hist['finalists copied'] += int(args[0] == 2)
    hist['rounds reached'] = dict(sorted(hist['rounds reached'].items()))
    return {'schema': 'cups/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T479 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T479 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS) + 2} named claims')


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
