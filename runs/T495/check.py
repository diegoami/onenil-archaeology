#!/usr/bin/env python3
"""T495: the finance screens `1B55:38EF`, `2DB9` and `2B43`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
Their callees other than `26C9:0A2A` are stubbed and their answers and effects scripted."""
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


ORACLE = _load('finance_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'finance-r0001.json'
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
    '38EF': ('call (?:far 1B55:38EF|0x(?:38ef|138ef|ffff38ef))\\b', [('seg_0006_03.asm', '1E78'), ('seg_06E8_01.asm', '0891')]),
    '2DB9': ('call 0x(?:2db9|12db9|ffff2db9)\\b', [('seg_1B55_06.asm', '3AFD')]),
    '2B43': ('call 0x(?:2b43|12b43|ffff2b43)\\b', [('seg_1B55_05.asm', '2EEC')]),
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


FUZZ = [(1, 300)]
KINDS = ('cash_flow', 'work', 'stadium')
ENTRY = {'cash_flow': 0x38EF, 'work': 0x2DB9, 'stadium': 0x2B43}
FRAME = ORACLE.FRAME
SEGS = {'ds': ORACLE.DS_SEG, 'ss': ORACLE.SS_SEG}


def exact(ov, k):
    """the cash for which `cash - 500000 * k` is exactly the negated overdraft (the borderline of the affordability test)"""
    neg = (-((ov[0] << 16) | ov[1])) & 0xFFFFFFFF
    c = (neg + 500000 * k) & 0xFFFFFFFF
    return {'ax': c & 0xFFFF, 'dx': c >> 16}


def case(kind, rng):
    nm = ORACLE.NM
    game = bytearray(rng.randrange(256) for _ in range(0x40))
    m = rng.randrange(1, nm)
    game[4] = m
    fin = bytearray(rng.randrange(256) for _ in range(0x5E * nm))
    for mm in range(1, nm):
        base = 0x5E * (mm - 1)
        fin[base + 2:base + 4] = rng.choice([0, 0, 0, 1, 2, 5]).to_bytes(2, 'little')
    clubs = bytes([0] + [rng.choice([0, rng.randrange(1, 40), rng.randrange(1, 40), rng.randrange(1, 40)]) for _ in range(nm - 1)])
    if kind != 'work':
        clubs = bytes([0] + [rng.randrange(1, 40) for _ in range(nm - 1)])
    caps = bytes(rng.choice([0, 0x20, 0x95, 0x96, 0x97, 0xFF, rng.randrange(256)]) for _ in range(60))
    ds = {0xDCB9: clubs, 0xD9E5: caps, 0xDE88: bytes([rng.choice([0xD, 0xD, 0xD, 0xD, 0, 5, 6, 1, 2])]), 0xDD58: bytes(rng.randrange(256) for _ in range(8))}
    state = {'game': bytes(game), 'fin': bytes(fin), 'ds': ds, 'fill': rng.choice([0, 1]), 'segs': SEGS, 'frame': {}}
    ov = rng.choice([(0, 0), (0, 0x5000), (0xA, 0), (0, 0x0001), (0xFFFF, 0xFFFF)])             # (dx, ax) of the overdraft
    ovs = [{'ax': ov[1], 'dx': ov[0]} for _ in range(400)]
    cashes = [rng.choice([{'ax': rng.choice([0, 0x1000, 0xA120, 0xFFFF]), 'dx': rng.choice([0, 0, 7, 0x100, 0xFFF0])}, exact(ov, rng.randrange(0, 4))])] * 400
    values = {'overdraft': ovs, 'cash': cashes, 'ask': [{'ax': rng.choice([0, 0, 0, 1, 0x100])} for _ in range(10)],
              'cursor': [rng.choice([{}, {'ptr': rng.randrange(1, 0x97)}, {'ptr': rng.randrange(1, 0x97)}, {'ptr': 1}]) for _ in range(30)],
              'getkey': [{'ds': {0xDE88: rng.choice([1, 2, 5, 6, 3])}} for _ in range(30)]}
    args = ()
    if kind == 'work':
        args = (m,)
        if rng.random() < 0.4:
            state['fin'] = bytes(fin[:0x5E * (m - 1) + 2]) + (rng.choice([0, 1, 3]).to_bytes(2, 'little')) + bytes(fin[0x5E * (m - 1) + 4:])
    elif kind == 'stadium':
        state['frame'] = {FRAME + 6: m.to_bytes(2, 'little')}
        args = (m,)
        values['cash'] = [rng.choice([{'ax': rng.choice([0, 0x1000, 0xA120, 0xFFFF, 0x8000]), 'dx': rng.choice([7, 0x40, 0x100, 0x7FFF, 0xFFF0])}, exact(ov, rng.randrange(0, 4))])] * 400
    return kind, state, values, args


def run_machine(kind, state, values, args):
    if kind == 'work':
        a, near = [args[0]], False
    elif kind == 'stadium':
        a, near = [FRAME], True
    else:
        a, near = [], False
    return ORACLE.call((0x1B55, ENTRY[kind]), a, state, values, near=near, drop={'work': ('handler',), 'stadium': ('stadium',)}.get(kind, ()))


def run_model(kind, state, values, args, model=MODEL):
    r = model.Run(state, values)
    if kind == 'cash_flow':
        model.cash_flow(r)
    elif kind == 'work':
        model.work(r, args[0])
    else:
        model.stadium(r, FRAME)
    return r


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        r = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = [(n, () if kind == 'work' and n == 'f0702' else tuple(w)) for n, w in out['events']]          # `2DB9` calls `24BC:0702` with nothing pushed: its two words are leftovers
    mine = list(r.events)
    got, mine = [(n, w[:2] + (w[2] & 0xFF,) if n == 'ask' else w) for n, w in got], [(n, w[:2] + (w[2] & 0xFF,) if n == 'ask' else w) for n, w in mine]          # the flag word's high byte is what AX held (`mov al, 0; ...; push ax`)
    if got != mine:
        k = next((i for i, (a, b) in enumerate(zip(got, mine)) if a != b), min(len(got), len(mine)))
        problems.append(f'{label}: events differ at {k}: {got[k:k + 2]} != model {mine[k:k + 2]}')
    for a, b in r.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    if out['fin'] != bytes(r.fin):
        problems.append(f'{label}: the finance records differ')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values, args) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values, args)
        problems += problems_of(kind, state, values, args, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def names(out):
    return [e[0] for e in out['events']]


def claim_problems(model=MODEL):
    problems = []
    # the cash-flow screen prints 17 numbers and the overdraft, then waits for a key and hands the manager to 2DB9
    kind, state, values, args = case('cash_flow', random.Random(3))
    out = run_machine(kind, state, values, args)
    if names(out).count('number') != 19 or names(out)[-2:] != ['getkey', 'handler']:
        problems.append(f'the cash-flow screen: {names(out).count("number")} numbers, ends with {names(out)[-2:]}')
    problems += problems_of(kind, state, values, args, model, 'the cash-flow screen', out)
    # a manager without a club: the cash-flow screen and the work both do nothing
    kind, state, values, args = case('cash_flow', random.Random(4))
    ds = dict(state['ds'])
    ds[0xDCB9] = bytes(4)
    state['ds'] = ds
    out = run_machine(kind, state, values, args)
    if out['events']:
        problems.append('a manager without a club still draws the cash-flow screen')
    problems += problems_of(kind, state, values, args, model, 'no club', out)
    # the stadium purchase: Return buys `count` stands at 500,000 each and sets the countdown to 0x1D
    for seed in range(30):
        kind, state, values, args = case('stadium', random.Random(seed))
        values['getkey'] = [{'ds': {0xDE88: 2}}] * 4
        out = run_machine(kind, state, values, args)
        if 'f0702' in names(out):
            m = args[0]
            if int.from_bytes(out['fin'][0x5E * (m - 1) + 2:0x5E * (m - 1) + 4], 'little') != 0x1D:
                problems.append(f'stadium seed {seed}: the countdown is not 0x1D after a purchase')
            break
    else:
        problems.append('no stadium purchase reached')
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'purchases made': 0, 'works that finished': 0, 'works that asked': 0, 'works that opened the stadium screen': 0}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        r = run_model(kind, state, values, args)
        names_ = [e[0] for e in r.events]
        hist['purchases made'] += names_.count('f0702') if kind == 'stadium' else 0
        if kind == 'work':
            hist['works that finished'] += int('end' in names_)
            hist['works that asked'] += int('ask' in names_)
            hist['works that opened the stadium screen'] += int('stadium' in names_)
    return {'schema': 'finance/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T495 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T495 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), 3 groups of named claims')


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
