#!/usr/bin/env python3
"""T491: the season's end-of-year list moves `06E8:27AA`, `2836`, `28E5`, `2956`, `29E7` and `2A76`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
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


ORACLE = _load('moves_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'moves-r0001.json'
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
    '27AA': ('call 0x(?:27aa|127aa|ffff27aa)\\b', [('seg_06E8_04.asm', '28D2')]),
    '2836': ('call (?:far 06E8:2836|0x(?:2836|12836|ffff2836))\\b', [('seg_06E8_04.asm', '2B1A')]),
    '28E5': ('call 0x(?:28e5|128e5|ffff28e5)\\b', [('seg_06E8_04.asm', '2AEC')]),
    '2956': ('call 0x(?:2956|12956|ffff2956)\\b', [('seg_06E8_04.asm', '2AF3')]),
    '29E7': ('call 0x(?:29e7|129e7|ffff29e7)\\b', [('seg_06E8_04.asm', '2AFA')]),
    '2A76': ('call (?:far 06E8:2A76|0x(?:2a76|12a76|ffff2a76))\\b', [('seg_06E8_04.asm', '2B1E')]),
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
KINDS = ('pair', 'promote', 'tail_first', 'head_fill', 'tail_fill', 'season')
ENTRY = {'pair': 0x27AA, 'promote': 0x2836, 'tail_first': 0x28E5, 'head_fill': 0x2956, 'tail_fill': 0x29E7, 'season': 0x2A76}
FRAME = ORACLE.FRAME
NC = ORACLE.NC
BASES = {k: v[2] for k, v in ORACLE.LAYOUT.items()}


def build_state(rng, kind):
    for _ in range(200):
        game = bytearray(rng.randrange(256) for _ in range(0x40))
        for i in range(1, 7):
            game[8 + i] = rng.choice([0, rng.randrange(1, 0xB1), rng.randrange(1, 0xB1)])
            game[0x12 + i] = rng.randrange(1, 0xB1)
        home = rng.randrange(0, 4)
        share = rng.choice([0.75, 0.85, 0.95, 1.0])
        tab = bytes(home if rng.random() < share else rng.choice([x for x in range(4) if x != home]) for _ in range(NC))
        recs = bytearray(62 * NC)
        for c in range(1, NC):
            recs[62 * c - 7] = rng.choice([0, 0, 1, 2])
        ids = rng.sample(range(1 if rng.random() < 0.5 else 0, NC), 0xB0) if rng.random() < 0.9 else [rng.randrange(0, NC) for _ in range(0xB0)]
        ds = {0xD7D6: bytes(ids), 0xD4FC: bytes(rng.sample(range(1, NC), 0xB0)), 0x2D8: bytes([32, 48, 64]), 0x360: bytes([3, 0xFD]), 0xDCD8: bytes([home])}
        if rng.random() < 0.5:
            ds[0xD4FC] = bytes(ids)                      # the copy `2B01` makes before `2836` permutes it
        state = {'game': bytes(game), 'recs': bytes(recs), 'tab': tab, 'ds': ds, 'fill': rng.choice([0, 1]), 'bases': BASES}
        args = ()
        if kind == 'pair':
            args = (rng.randrange(1, 0xB1), rng.randrange(1, 0xB1))
        try:
            run_model(kind, state, {}, args)
        except MODEL.Stuck:
            continue
        return state, args
    raise RuntimeError('no terminating state found')


def case(kind, rng):
    state, args = build_state(rng, kind)
    return kind, state, {}, args


def run_machine(kind, state, values, args):
    a = [args[0], args[1], FRAME] if kind == 'pair' else [FRAME]
    return ORACLE.call((0x06E8, ENTRY[kind]), a, state, values, near=True)


def run_model(kind, state, values, args, model=MODEL):
    r = model.Run(state)
    if kind == 'pair':
        model.pair(r, args[0], args[1])
    elif kind == 'promote':
        model.promote(r)
    elif kind == 'tail_first':
        model.tail_first(r)
    elif kind == 'head_fill':
        model.head_fill(r)
    elif kind == 'tail_fill':
        model.tail_fill(r)
    else:
        model.season(r)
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
    for a, b in r.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    if out['game'] != bytes(r.game):
        problems.append(f'{label}: the game record differs')
    if out['recs'] != state['recs']:
        problems.append(f'{label}: the club records changed')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 6 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values, args) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values, args)
        problems += problems_of(kind, state, values, args, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named_pair(entries, p8, p6):
    """A hand-made `27AA` state: the six entries, the copy `DS:D4FB` holding the list positions as clubs (club = position)."""
    kind, state, values, _ = case('pair', random.Random(2))
    game = bytearray(state['game'])
    game[9:15] = bytes(entries)
    state['game'] = bytes(game)
    state['ds'] = dict(state['ds'])
    state['ds'][0xD4FC] = bytes(range(1, 0xB1))
    return 'pair', state, {}, (p8, p6)


CLAIMS = [      # (name, entries, p8, p6, the entries expected, the copy positions p6 and p8 expected)
    ('27AA exchanges the copy\'s positions and moves the first entry equal to one of them: an entry at p6 by +3 (`DS:0360`), an entry at p8 by -3', [40, 0, 0, 0, 0, 0], 36, 40, [43, 0, 0, 0, 0, 0], None),
    ('an entry at p8 moves by the second adjustment (-3)', [36, 0, 0, 0, 0, 0], 36, 33, [33, 0, 0, 0, 0, 0], None),
    ('only the first matching entry moves', [33, 33, 0, 0, 0, 0], 36, 33, [36, 33, 0, 0, 0, 0], None),
]


def claim_problems(model=MODEL):
    problems = []
    for name, entries, p8, p6, want, _ in CLAIMS:
        kind, state, values, args = named_pair(entries, p8, p6)
        out = run_machine(kind, state, values, args)
        if 'error' in out:
            problems.append(f'{name}: the machine stopped: {out["error"]}')
            continue
        got = list(out['game'][9:15])
        if got != want:
            problems.append(f'{name}: the machine code gives {got}, the claim is {want}')
        problems += problems_of(kind, state, values, args, model, name, out)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 6 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'cases that changed the list': {k: 0 for k in KINDS}, 'pair moved an entry': 0}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        r = run_model(kind, state, values, args)
        changed = any(r.ds[0xD7D6 + i] != state['ds'][0xD7D6][i] for i in range(0xB0))
        hist['cases that changed the list'][kind] += int(changed)
        if kind == 'pair':
            hist['pair moved an entry'] += int(bytes(r.game[9:15]) != state['game'][9:15])
    return {'schema': 'moves/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T491 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T491 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims')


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
