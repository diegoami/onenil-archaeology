#!/usr/bin/env python3
"""T463: the matchday's random events `0AB9:973E`, `97E6`, `9804`, `9840` and the swap of a starter `0AB9:9A67`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
The random number, the human tests, the injury roll, the card pass and `99C4` are stubbed and their answers scripted."""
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


ORACLE = _load('events_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'events-r0001.json'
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


CALL_SITES = {      # the pattern of the operand (a near call to a target below the caller's offset is listed wrapped), the call sites
    '973E': ('call 0x(?:973e|1973e|ffff973e)\\b', [('seg_0AB9_15.asm', '97ED'), ('seg_0AB9_15.asm', '980B')]),
    '97E6': ('call 0x(?:97e6|197e6|ffff97e6)\\b', [('seg_0AB9_15.asm', '9865')]),
    '9804': ('call 0x(?:9804|19804|ffff9804)\\b', [('seg_0AB9_15.asm', '985B'), ('seg_0AB9_15.asm', '9871')]),
    '9840': ('call 0x(?:9840|19840|ffff9840)\\b', [('seg_0AB9_22.asm', 'ECE5')]),
    '9A67': ('call 0x(?:9a67|19a67|ffff9a67)\\b', [('seg_0AB9_15.asm', '9C1D'), ('seg_0AB9_15.asm', '9C61'), ('seg_0AB9_15.asm', '9C9C')]),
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
KINDS = ('victim', 'injury', 'card', 'round', 'swap')
ENTRY = {'victim': 0x973E, 'injury': 0x97E6, 'card': 0x9804, 'round': 0x9840, 'swap': 0x9A67}
FRAME = ORACLE.FRAME
NCLUB = ORACLE.NCLUB
MAXPID = 40


def case(kind, rng):
    clubs = bytearray(62 * NCLUB)
    for c in range(1, NCLUB):
        for k in range(1, 22):
            clubs[62 * (c - 1) + 2 * k - 2:62 * (c - 1) + 2 * k] = rng.choice([0, 0, rng.randrange(1, MAXPID), rng.randrange(1, MAXPID), 0x100 + rng.randrange(0, 40)]).to_bytes(2, 'little')
    p8 = bytearray(8 * (ORACLE.MAXPID + 1))
    p15 = bytearray(15 * (ORACLE.MAXPID + 1))
    for k in range(ORACLE.MAXPID + 1):
        for i in range(8):
            p8[8 * k + i] = rng.randrange(256) if i < 6 else rng.randrange(0, 14)
        for i in range(15):
            p15[15 * k + i] = rng.randrange(256)
    calendar = bytes(rng.randrange(0, 20) for _ in range(174 * NCLUB))
    game = bytes([rng.randrange(1, 58)]) + bytes(0x3F)
    ds = {0xBEF: bytes([rng.randrange(0, 60) for _ in range(8)]), 0xD7D6: bytes(rng.randrange(0, 20) for _ in range(160)), 0xD076: bytes(rng.randrange(0, 40) for _ in range(14))}
    level = rng.randrange(0, 7)
    frame = {FRAME - 2: level.to_bytes(2, 'little'), FRAME - 6: (rng.randrange(0, 9)).to_bytes(2, 'little'), FRAME + 4: rng.randrange(1, NCLUB).to_bytes(2, 'little')}
    if kind == 'swap':
        frame[FRAME - 2] = rng.randrange(1, 21).to_bytes(2, 'little')
    state = {'clubs': bytes(clubs), 'p8': bytes(p8), 'p15': bytes(p15), 'calendar': calendar, 'game': game, 'ds': ds, 'frame': frame, 'fill': rng.randrange(0, 0x100), 'bases': {k: v[2] for k, v in ORACLE.LAYOUT.items()}}
    values = {'random': [rng.randrange(1, 21) for _ in range(300)], 'human': [rng.choice([0, 0, 0, 1, 0x100, 0xFF01]) for _ in range(120)],
              'opponent': [rng.choice([0, 0, 0, 1, 0x100, 0xFF01]) for _ in range(120)], 'injury': [0] * 60, 'card': [0] * 120, 'best': [0] * 4}
    args = ()
    if kind == 'card':
        args = (rng.choice([5, 6]),)
    elif kind == 'swap':
        args = (rng.randrange(1, 21),)
    return kind, state, values, args


def words_of(state):
    return {k: int.from_bytes(v, 'little') for k, v in state['frame'].items()}


def mstate(state):
    return dict(state, frame=words_of(state))


def run_machine(kind, state, values, args):
    if kind == 'card':
        a = [args[0], FRAME]
    elif kind == 'swap':
        a = [args[0], FRAME]
    elif kind == 'round':
        a = []
    else:
        a = [FRAME]
    return ORACLE.call(ENTRY[kind], a, state, values)


def run_model(kind, state, values, args, model=MODEL):
    return model.run(kind, mstate(state), values, args)


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        ret, x = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = [(n, tuple(w)) for n, w in out['events']]
    if got != x.events:
        problems.append(f'{label}: events {got[:4]}... != model {x.events[:4]}...')
    if kind == 'victim' and (out['ax'] & 0xFF) != ret:
        problems.append(f'{label}: the machine says {out["ax"] & 0xFF}, the model {ret}')
    if kind != 'round':
        v = int.from_bytes(out['frame'][16 - 6:16 - 4], 'little')
        if kind != 'swap' and v != x.frame[FRAME - 6]:
            problems.append(f'{label}: the victim is {v}, the model says {x.frame[FRAME - 6]}')
    for name, mine in (('clubs', x.clubs), ('p8', x.p8), ('p15', x.p15)):
        if out[name] != bytes(mine):
            problems.append(f'{label}: the {name} bytes differ')
    for a, b in x.ds.items():
        if out['ds'][ORACLE.DS_SEG * 0 + a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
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


def named(kind, **kw):
    """A hand-made state: level 1 (every level starts at position 0 unless `starts` says otherwise), the club list `D7D5[k] = k` (from k = 1; the byte D7D5 is the high byte of the game record's pointer), every club's squad 1..20 (ids 1..20), the week 5 whose opponent is club 9, the random answers `rand` (default: 1), nobody the human."""
    _, state, values, args = case(kind, random.Random(2))
    state = dict(state)
    ds = dict(state['ds'])
    ds[0xBEF] = bytes(kw['starts'] if 'starts' in kw else [0] * 8)
    ds[0xD7D6] = bytes(range(1, 161))
    state['ds'] = ds
    clubs = bytearray(state['clubs'])
    for c in range(1, NCLUB):
        for k in range(1, 21):
            clubs[62 * (c - 1) + 2 * k - 2:62 * (c - 1) + 2 * k] = (c * 20 + k).to_bytes(2, 'little')
    state['clubs'] = bytes(clubs)
    state['game'] = bytes([5]) + bytes(0x3F)
    frame = dict(state['frame'])
    frame[FRAME - 2] = kw.get('level', 1).to_bytes(2, 'little')
    frame[FRAME + 4] = kw.get('club', 3).to_bytes(2, 'little')
    state['frame'] = frame
    p15 = bytearray(state['p15'])
    for k in range(ORACLE.MAXPID + 1):
        p15[15 * k + 0xB] = kw.get('flags', 0)
    state['p15'] = bytes(p15)
    values['random'] = list(kw['rand']) if 'rand' in kw else [1] * 300
    values['human'] = [kw.get('human', 0)] * 120
    values['opponent'] = [kw.get('opp', 0)] * 120
    return kind, state, values, kw.get('args', ())


def counts(out):
    names = [e[0] for e in out['events']]
    return {n: names.count(n) for n in ORACLE.STUBS}


CLAIMS = [      # (name, kind, the arguments of `named`, the counts expected from the machine code, extra: (callable on the machine's output, what it says) or None)
    ('a victim: two draws (16 then 10), the human test, the opponent test: the answer is 1 and the squad word is the club\'s word `random(10)+1`', 'victim', {'rand': [3, 4]}, {'random': 2, 'human': 1, 'opponent': 1},
     (lambda o: o['ax'] & 0xFF == 1 and int.from_bytes(o['frame'][10:12], 'little') == 3 * 20 + 5, 'the victim is word 5 of club 3 (65)')),
    ('a human club draws no player: one draw, no opponent test', 'victim', {'human': 1}, {'random': 1, 'human': 1, 'opponent': 0}, (lambda o: o['ax'] & 0xFF == 0, 'the answer 0')),
    ('a club whose opponent is the human\'s draws no player', 'victim', {'opp': 1}, {'random': 1, 'human': 1, 'opponent': 1}, (lambda o: o['ax'] & 0xFF == 0, 'the answer 0')),
    ('a booking sets the bit n-1 of p15[+0xB] and runs the card pass: 5 sets 0x10', 'card', {'args': (5,)}, {'random': 2, 'card': 1}, None),
    ('a sending-off 6 sets 0x20', 'card', {'args': (6,)}, {'random': 2, 'card': 1}, None),
    ('an injury roll draws the victim and calls the injury routine once', 'injury', {}, {'random': 2, 'injury': 1}, None),
    ('the round of events: 5 levels x (4 bookings + 1 injury roll + 2 sendings-off) = 35 victim draws, 70 draws of numbers', 'round', {}, {'random': 70, 'human': 35, 'opponent': 35, 'card': 30, 'injury': 5}, None),
    ('the round with every club the human\'s draws only the club number and picks nobody: 35 draws, no card, no injury', 'round', {'human': 1}, {'random': 35, 'human': 35, 'opponent': 0, 'card': 0, 'injury': 0}, None),
    ('the swap registers the old starter\'s slot with 99C4 and clears the reserve\'s group entry', 'swap', {'args': (4,)}, {'best': 1}, None),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, expect, extra in CLAIMS:
        kind, state, values, args = named(kind, **kw)
        out = run_machine(kind, state, values, args)
        got = counts(out)
        for what, n in expect.items():
            if got[what] != n:
                problems.append(f'{name}: the machine code makes {got[what]} {what} calls, the claim is {n}')
        if extra and not extra[0](out):
            problems.append(f'{name}: the machine code does not give {extra[1]}')
        problems += problems_of(kind, state, values, args, model, name, out)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 5 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'victims chosen': 0, 'human clubs skipped': 0, 'opponent human skipped': 0, 'cards set': 0, 'injury rolls': 0, 'swaps': 0}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        ret, x = run_model(kind, state, values, args)
        names = [e[0] for e in x.events]
        if kind == 'victim':
            hist['victims chosen'] += int(ret == 1)
            hist['human clubs skipped'] += int(names.count('human') and not names.count('opponent'))
            hist['opponent human skipped'] += int(names.count('opponent') and names.count('random') == 1)
        hist['cards set'] += names.count('card')
        hist['injury rolls'] += names.count('injury')
        hist['swaps'] += names.count('best')
    return {'schema': 'events/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T463 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T463 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims')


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
