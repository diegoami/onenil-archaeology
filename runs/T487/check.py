#!/usr/bin/env python3
"""T487: the season's six-entry list routines `06E8:1BB4`, `1BEE`, `1C24`, `1C86` and the week count `2593`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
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


ORACLE = _load('list_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'lists-r0001.json'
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
    '1BB4': ('call 0x(?:1bb4|11bb4|ffff1bb4)\\b', [('seg_06E8_03.asm', '1D42')]),
    '1BEE': ('call 0x(?:1bee|11bee|ffff1bee)\\b', [('seg_06E8_03.asm', '1C5E')]),
    '1C24': ('call 0x(?:1c24|11c24|ffff1c24)\\b', [('seg_06E8_03.asm', '1D4A')]),
    '1C86': ('call (?:far 06E8:1C86|0x(?:1c86|11c86|ffff1c86))\\b', [('seg_06E8_04.asm', '2B04')]),
    '2593': ('call (?:far 06E8:2593|0x(?:2593|12593|ffff2593))\\b', [('seg_06E8_04.asm', '269D')]),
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
KINDS = ('any_left', 'among', 'targets', 'moves', 'weeks')
ENTRY = {'any_left': 0x1BB4, 'among': 0x1BEE, 'targets': 0x1C24, 'moves': 0x1C86, 'weeks': 0x2593}
FRAME = ORACLE.FRAME
NC = ORACLE.NC
BASES = {k: v[2] for k, v in ORACLE.LAYOUT.items()}


def case(kind, rng):
    game = bytearray(rng.randrange(256) for _ in range(0x40))
    for i in range(1, 7):
        game[8 + i] = rng.choice([0, 0, rng.randrange(1, NC), rng.randrange(1, NC)])
    recs = bytearray(62 * NC)
    for c in range(1, NC):
        recs[62 * c - 7] = rng.choice([0, 0, 1, 2, 3])
    cal = bytearray(174 * 61)
    club = rng.randrange(1, 6)
    for w in range(1, 0x3D):                              # the weeks 1 ... 0x3A are counted, 0x3B and 0x3C are not
        at = club * 0xAE + w * 3 - 0xB1
        cal[at:at + 2] = bytes([rng.choice([0, 3, 4, 5, 6, 7]), rng.choice([0, 0, rng.randrange(1, NC)])])
    saved = [rng.choice([0, rng.randrange(1, NC)]) for _ in range(6)]
    free = rng.sample(range(NC, 60), 12)
    lst = [rng.choice(saved + free[:2] + [rng.randrange(1, NC)]) if rng.random() < 0.5 else free[k % 12] for k in range(16)]
    state = {'game': bytes(game), 'recs': bytes(recs), 'calendar': bytes(cal), 'ds': {0xD7D6: bytes(lst)}, 'fill': rng.choice([0, 1, 0x55]),
             'frame': {FRAME - 0xA: bytes(saved)}, 'bases': BASES}
    args = ()
    if kind == 'among':
        args = (rng.choice(saved + [rng.randrange(0, 60)]),)
    elif kind == 'weeks':
        args = (club, rng.choice([3, 4, 5, 6, 7, 0]))
    return kind, state, {}, args


def run_machine(kind, state, values, args):
    if kind == 'among':
        a = [args[0], FRAME]
    elif kind == 'targets':
        a = [FRAME]
    elif kind == 'weeks':
        a = [args[0], args[1], 0]
    else:
        a = []
    return ORACLE.call((0x06E8, ENTRY[kind]), a, state, values, near=True)


def run_model(kind, state, values, args, model=MODEL):
    r = model.Run(state)
    if kind == 'any_left':
        return model.any_left(r), r
    if kind == 'among':
        return model.among(r, FRAME, args[0]), r
    if kind == 'targets':
        model.targets(r, FRAME)
        return None, r
    if kind == 'moves':
        model.moves(r, 0xFFEC)
        return None, r
    return model.weeks(r, *args), r


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        ret, r = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    if kind in ('any_left', 'among') and out['ax'] & 0xFF != ret:
        problems.append(f'{label}: the machine says {out["ax"] & 0xFF}, the model {ret}')
    if kind == 'weeks' and out['ax'] != ret:
        problems.append(f'{label}: the machine says {out["ax"]}, the model {ret}')
    if out['game'] != bytes(r.game):
        problems.append(f'{label}: the game record differs')
    if kind == 'moves':
        got = tuple(out['mem'][0xFFEC - 0xA:0xFFEC - 4])
        if got != tuple(r.sb(0xFFEC - 0xA + i) for i in range(6)):
            problems.append(f'{label}: the saved entries differ')
    if out['recs'] != state['recs']:
        problems.append(f'{label}: the club records changed')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 5 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values, args) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values, args)
        problems += problems_of(kind, state, values, args, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named(entries, level=None, **kw):
    """A hand-made `1C86` state: the six entries `entries`, the clubs 1-15 of the level `level` (default: all above 0), the list positions 1-16 holding the clubs 20-35 (none saved)."""
    _, state, values, _ = case('moves', random.Random(1))
    game = bytearray(state['game'])
    game[9:15] = bytes(entries)
    state['game'] = bytes(game)
    recs = bytearray(62 * NC)
    for c in range(1, NC):
        recs[62 * c - 7] = (level or {}).get(c, 1)
    state['recs'] = bytes(recs)
    state['ds'] = {0xD7D6: bytes(range(20, 36))}
    return 'moves', state, {}, ()


CLAIMS = [      # (name, entries, level of clubs, the entries and targets expected)
    ('entries of clubs above level 0 stay and take the targets 16, 15, 14 ... (the list positions not among the saved clubs)', [1, 2, 3, 4, 5, 6], None, [1, 2, 3, 4, 5, 6], [16, 15, 14, 13, 12, 11]),
    ('an entry whose club has level 0 is dropped (an empty even place stays empty) and its target is 0', [1, 2, 3, 4, 5, 6], {2: 0}, [1, 0, 3, 4, 5, 6], [16, 0, 15, 14, 13, 12]),
    ('an empty odd place exchanges with the next entry (1 <-> 2, 3 <-> 4, 5 <-> 6)', [1, 2, 3, 4, 5, 6], {1: 0, 3: 0, 5: 0}, [2, 0, 4, 0, 6, 0], [16, 0, 15, 0, 14, 0]),
]


def claim_problems(model=MODEL):
    problems = []
    for name, entries, level, want_entries, want_targets in CLAIMS:
        kind, state, values, args = named(entries, level)
        out = run_machine(kind, state, values, args)
        if 'error' in out:
            problems.append(f'{name}: the machine stopped: {out["error"]}')
            continue
        got_e, got_t = list(out['game'][9:15]), list(out['game'][0x13:0x19])
        if got_e != want_entries or got_t != want_targets:
            problems.append(f'{name}: the machine code gives {got_e} / {got_t}, the claim is {want_entries} / {want_targets}')
        problems += problems_of(kind, state, values, args, model, name, out)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 5 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'moves with a target': 0, 'moves that dropped an entry': 0, 'moves that exchanged': 0, 'weeks counted': 0}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        ret, r = run_model(kind, state, values, args)
        if kind == 'moves':
            hist['moves with a target'] += int(any(r.game[0x13:0x19]))
            hist['moves that dropped an entry'] += int(any(a and not b for a, b in zip(state['game'][9:15], r.game[9:15])))
            hist['moves that exchanged'] += int(any(r.game[9 + i] != state['game'][9 + i] and r.game[9 + i] and not state['game'][9 + i] for i in range(6)))
        if kind == 'weeks':
            hist['weeks counted'] += ret
    return {'schema': 'lists/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T487 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T487 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims')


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
