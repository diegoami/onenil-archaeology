#!/usr/bin/env python3
"""T459: the headless match `0AB9:E8F3`, `0AB9:D904` and `0AB9:D983`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
`232A:076D` (the random number), `24BC:0D1C` (the coin) and `1B55:50EB` (a side's values, F09) are stubbed and their answers scripted."""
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


ORACLE = _load('match_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'match-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
STALE2 = 0xFFDA     # the second ask's leftover when the first went by `1998:022B` (unmapped) and `1A1C`: `1A1C`'s saved bp, D904's frame (E8F3's bp 0xFFEA - 16) in the harness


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
    'E8F3': ('call 0x(?:e8f3|1e8f3|ffffe8f3)\\b', [('seg_0AB9_22.asm', 'EC6C')]),
    'D904': ('call 0x(?:d904|1d904|ffffd904)\\b', [('seg_0AB9_21.asm', 'E0A9'), ('seg_0AB9_21.asm', 'E0F4'), ('seg_0AB9_22.asm', 'EA06'), ('seg_0AB9_22.asm', 'EA55')]),
    'D983': ('call 0x(?:d983|1d983|ffffd983)\\b', [('seg_0AB9_21.asm', 'DD79'), ('seg_0AB9_22.asm', 'E961'), ('seg_0AB9_22.asm', 'EA12')]),
    '022B': ('call far 1998:022B\\b', [('seg_0AB9_09.asm', '553D'), ('seg_0AB9_20.asm', 'D96B')]),
    '1A1C': ('call far 1B55:1A1C\\b', [('seg_0AB9_20.asm', 'D974')]),
    '17C2': ('call far 1B55:17C2\\b', [('seg_0AB9_20.asm', 'D95B')]),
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


FUZZ = [(1, 500)]
KINDS = ('e8f3', 'd904', 'd983')
WEEKS_ = [1, 5, 10, 12, 22, 33, 43, 48, 53, 57, 0x30, 0x39] + list(range(1, 58))


def case(kind, rng):
    clubs = bytearray(62 * ORACLE.NCLUB)
    for c in range(1, ORACLE.NCLUB):
        clubs[62 * (c - 1) + 55] = rng.choice([0, 0, 0, 1, 2])
    cal = bytearray(174 * ORACLE.NCLUB)
    for c in range(1, ORACLE.NCLUB):
        for w in range(1, 58):
            at = 174 * c + 3 * w - 177
            cal[at:at + 3] = bytes([rng.choice([0, 1, 1, 2, 3, 3, 4, 4, 5, 6, 6, 7, 7, 8]), rng.randrange(1, ORACLE.NCLUB + 2), rng.choice([0x11, 0x10, 0x01, 0x00, 0x41, 0x40, 0x81, 0x80, 0x12, 0x02, 0x11, 0x01])])
    scores = bytearray(58 * ORACLE.NCLUB)
    for i in range(len(scores)):
        scores[i] = rng.choice([0, 0x11, 0x22, 0x33, 0x12, 0x21, 0x01, 0x10, rng.randrange(256), (rng.randrange(8) << 4) | rng.randrange(8)])
    c = rng.choice([1, rng.randrange(1, ORACLE.NCLUB), rng.randrange(1, ORACLE.NCLUB)])
    week = rng.choice(WEEKS_)
    if rng.random() < 0.4:
        week = rng.choice(sorted(MODEL.MAPPED))
        at = 174 * c + 3 * week - 177
        cal[at:at + 3] = bytes([1, cal[at + 1], 0x11])
    if week in MODEL.MAPPED:                 # two legs that add up level, so the first leg's week and the away-goals test matter
        first = MODEL.MAPPED[week]
        a, b = rng.randrange(0, 5), rng.randrange(0, 5)
        c2 = rng.randrange(0, 5)
        d2 = a + c2 - b
        if 0 <= d2 < 8:
            scores[58 * c + week - 59] = (b << 4) | a
            scores[58 * c + first - 59] = (d2 << 4) | c2
            at = 174 * c + 3 * first - 177
            cal[at:at + 3] = bytes([1, rng.randrange(1, ORACLE.NCLUB), rng.choice([0x01, 0x00, 0x02, 0x10, 0x11, 0x12])])
    for w in range(1, 58):
        if rng.random() < 0.03:
            cal[174 * c + 3 * w - 177 + 1] = rng.randrange(1, ORACLE.NCLUB + 2)
    ds = {0xD086: bytes([rng.randrange(0, 4), rng.randrange(0, 4)]), 0xD4FB + 5: bytes([c])}
    for a in (0xD674, 0xD676, 0xD678, 0xD67A, 0xD67C, 0xD67E, 0xD680, 0xD682):
        ds[a] = rng.choice([1, 2, 5, 20, 40, rng.randrange(1, 100), rng.randrange(256, 0x7000)]).to_bytes(2, 'little')
    state = {'clubs': bytes(clubs), 'calendar': bytes(cal), 'scores': bytes(scores), 'ds': ds, 'index': 5, 'week': week, 'fill': rng.randrange(1, 58), 'club': c, 'bases': (ORACLE.LAYOUT['calendar'][2], ORACLE.LAYOUT['scores'][2], ORACLE.LAYOUT['clubs'][2])}
    values = {'random': [rng.choice([1, 2, 3, 5, 9, 20, 40, rng.randrange(1, 100)]) for _ in range(200)], 'coin': [rng.choice([0, 1, 2, 0x100, 0xFF01]) for _ in range(4)]}
    return kind, state, values


def stale_of(state):
    return (state['fill'], STALE2)


def run_machine(kind, state, values):
    if kind == 'e8f3':
        return ORACLE.e8f3(state, values)
    if kind == 'd904':
        return ORACLE.d904(state['club'], state['week'], state, values)
    return ORACLE.d983(state['k'] if 'k' in state else 8, state, values)


def run_model(kind, state, values, model=MODEL):
    if kind == 'e8f3':
        x = model.e8f3(state, values, stale_of(state))
        return None, x
    if kind == 'd904':
        return model.d904(state, state['club'], state['week'], values, state['fill'])
    return None, model.d983(state, state['k'] if 'k' in state else 8, values)


def problems_of(kind, state, values, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        ret, x = run_model(kind, state, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = [(n, tuple(w)) for n, w in out['events']]
    if got != x.events:
        problems.append(f'{label}: events {got[:4]}... != model {x.events[:4]}...')
    if kind == 'd904' and out['ax'] & 0xFF != ret:
        problems.append(f'{label}: the machine says {out["ax"] & 0xFF}, the model {ret}')
    if out['d086'] != bytes([x.ds[0xD086], x.ds[0xD087]]):
        problems.append(f'{label}: D086/D087 are {out["d086"].hex()}, the model says {x.ds[0xD086]:02x}{x.ds[0xD087]:02x}')
    if out['scores'] != bytes(x.score):
        problems.append(f'{label}: the score bytes differ')
    if out['calendar'] != bytes(x.cal):
        problems.append(f'{label}: the calendar bytes differ')
    if out['clubs'] != x.club:
        problems.append(f'{label}: the club records changed')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values)
        problems += problems_of(kind, state, values, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named(kind, **kw):
    """A hand-made state: club 1 listed (fixture 5), opponent 2, week `week`, calendar kind `ckind`, status/venue byte `cb`, every strength `s` (a draw of 1 or `rand`)."""
    _, state, values = case(kind, random.Random(1))
    w = kw.get('week', 5)
    cal = bytearray(state['calendar'])
    for c in (1, 2):
        cal[174 * c + 3 * w - 177:174 * c + 3 * w - 174] = bytes([kw.get('ckind', 1), 3 - c, kw.get('cb', 0x11) if c == 1 else kw.get('cb2', 0x00)])
    state['calendar'] = bytes(cal)
    sc = bytearray(state['scores'])
    for k, v in kw.get('scores', {}).items():
        sc[58 * k[0] + k[1] - 59] = v
    state['scores'] = bytes(sc)
    clubs = bytearray(state['clubs'])
    for c in (1, 2):
        clubs[62 * (c - 1) + 55] = kw.get('level', 0)
    state['clubs'] = bytes(clubs)
    state['ds'] = dict(state['ds'])
    state['ds'][0xD4FB + 5] = bytes([1])
    state['ds'][0xD086] = bytes([kw.get('d86', 0), kw.get('d87', 0)])
    for a in (0xD674, 0xD676, 0xD678, 0xD67A, 0xD67C, 0xD67E, 0xD680, 0xD682):
        state['ds'][a] = kw.get('s', 5).to_bytes(2, 'little')
    state['week'], state['club'] = w, 1
    state['fill'] = kw.get('fill', 7)
    if 'k' in kw:
        state['k'] = kw['k']
    values['random'] = list(kw['rand']) if 'rand' in kw else [kw.get('r', 1)] * 200
    values['coin'] = [kw.get('coin', 1)] * 4
    return kind, state, values


def counts(out):
    names = [e[0] for e in out['events']]
    return {n: names.count(n) for n in ('random', 'coin', 'set')}


def score_byte(out, club, week):
    return out['scores'][58 * club + week - 59]


WIN = ([1, 2] * 3 + [2, 1]) * 30          # side 0 wins all three contests every round, side 1 loses its first one
BOTH = [1, 2] * 100                       # every contest of both sides is won


def with_cal(kind, kw, cals, **more):
    kind, state, values = named(kind, **kw)
    cal = bytearray(state['calendar'])
    for (c, w), raw in cals.items():
        cal[174 * c + 3 * w - 177:174 * c + 3 * w - 174] = bytes(raw)
    state['calendar'] = bytes(cal)
    sc = bytearray(state['scores'])
    for (c, w), v in more.get('scores', {}).items():
        sc[58 * c + w - 59] = v
    state['scores'] = bytes(sc)
    return kind, state, values


CLAIMS = [      # (name, kind, the arguments of `named`, the counts expected from the machine code, extra: (callable on the machine's output, what it says) or None)
    ('eight chances in which every first contest is lost draw 2 per side per round: 32 random calls', 'd983', {'k': 8}, {'random': 32, 'coin': 0, 'set': 0}, None),
    ('a contest won (the second draw above the first) goes on to the next: the three contests of a side draw six times, the two sides 12', 'd983', {'k': 1, 'rand': [1, 2] * 40}, {'random': 12, 'coin': 0, 'set': 0}, None),
    ('a zero count of chances draws nothing', 'd983', {'k': 0}, {'random': 0, 'coin': 0, 'set': 0}, None),
    ('a league fixture (status 4) draws 8 chances, sets the two sides, and asks nothing more', 'e8f3', {'cb': 0x41}, {'random': 32, 'coin': 0, 'set': 2}, None),
    ('a cup tie (kind 3) with status 1 that ends level plays 3 more chances and then flips the coin', 'e8f3', {'ckind': 3, 'cb': 0x11}, {'random': 32 + 12, 'coin': 1, 'set': 2}, None),
    ('a cup tie (kind 4) that is not level after the 8 chances is decided: no more chances, no coin', 'e8f3', {'ckind': 4, 'cb': 0x11, 'rand': WIN}, {'random': 64, 'coin': 0, 'set': 2},
     (lambda o: score_byte(o, 1, 5) == 0x08, 'the score byte 0x08')),
    ('both sides with 8 goals and no club of the level (record byte +0x37 = 0) each lose one goal: 7-7', 'e8f3', {'cb': 0x41, 'rand': BOTH}, {'random': 96, 'coin': 0, 'set': 2},
     (lambda o: score_byte(o, 1, 5) == 0x77, 'the score byte 0x77')),
    ('with a club of the level (the byte +0x37 not 0) the 8-8 stands', 'e8f3', {'cb': 0x41, 'rand': BOTH, 'level': 1}, {'random': 96, 'coin': 0, 'set': 2},
     (lambda o: score_byte(o, 1, 5) == 0x88, 'the score byte 0x88')),
    ('the coin on 1 marks the listed club (status nibble 8), on 0 its opponent', 'e8f3', {'ckind': 3, 'cb': 0x11, 'coin': 1}, {'random': 44, 'coin': 1, 'set': 2},
     (lambda o: o['calendar'][174 + 15 - 177 + 2] == 0x81 and o['calendar'][348 + 15 - 177 + 2] == 0x00, 'club 1 byte 2 = 0x81, club 2 unchanged')),
    ('on coin 0 the opponent is marked', 'e8f3', {'ckind': 3, 'cb': 0x11, 'coin': 0}, {'random': 44, 'coin': 1, 'set': 2},
     (lambda o: o['calendar'][174 + 15 - 177 + 2] == 0x11 and o['calendar'][348 + 15 - 177 + 2] == 0x80, 'club 2 byte 2 = 0x80, club 1 unchanged')),
]
D904_CLAIMS = [  # (name, the week, the club's calendar rows {(club, week): bytes}, the scores {(club, week): byte}, the answer)
    ('week 12 is a second leg of the first leg in week 10: level on goals and on away goals asks for a decider', 12, {(1, 10): (1, 2, 0x01), (1, 12): (1, 2, 0x10)}, {(1, 10): 0x21, (1, 12): 0x12}, 1),
    ('the same legs with the away goals unequal do not', 12, {(1, 10): (1, 2, 0x01), (1, 12): (1, 2, 0x10)}, {(1, 10): 0x21, (1, 12): 0x21}, 0),
    ('the same legs with the goals not level over two legs do not', 12, {(1, 10): (1, 2, 0x01), (1, 12): (1, 2, 0x10)}, {(1, 10): 0x21, (1, 12): 0x11}, 0),
    ('kind 6 in week 57 asks the single-leg question: level score', 57, {(1, 57): (6, 2, 0x11)}, {(1, 57): 0x33}, 1),
    ('kind 7 in week 48 likewise', 48, {(1, 48): (7, 2, 0x11)}, {(1, 48): 0x33}, 1),
    ('kind 6 in another week is asked as a two-legged tie', 20, {(1, 20): (6, 2, 0x11)}, {(1, 20): 0x33}, None),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, expect, extra in CLAIMS:
        kind, state, values = named(kind, **kw)
        out = run_machine(kind, state, values)
        got = counts(out)
        for what, n in expect.items():
            if got[what] != n:
                problems.append(f'{name}: the machine code makes {got[what]} {what} calls, the claim is {n}')
        if extra and not extra[0](out):
            problems.append(f'{name}: the machine code does not give {extra[1]}')
        problems += problems_of(kind, state, values, model, name, out)
    for name, week, cals, scores, answer in D904_CLAIMS:
        kind, state, values = with_cal('d904', {'week': week}, cals, scores=scores)
        out = run_machine(kind, state, values)
        if answer is not None and out['ax'] & 0xFF != answer:
            problems.append(f'{name}: the machine code answers {out["ax"] & 0xFF}, the claim is {answer}')
        problems += problems_of(kind, state, values, model, name, out)
    # an unmapped week of a two-legged kind reads the stack's leftover word as the first leg's week (1998:022B returns its uninitialised local)
    answers = set()
    for fill in (5, 6, 7):
        kind, state, values = with_cal('d904', {'week': 20, 'fill': fill}, {(1, 20): (1, 2, 0x11)}, scores={(1, 20): 0x00, (1, 5): 0x00, (1, 6): 0x51, (1, 7): 0x00})
        out = run_machine(kind, state, values)
        answers.add(out['ax'] & 0xFF)
        problems += problems_of(kind, state, values, model, f'unmapped week, leftover {fill}', out)
    if answers != {0, 1}:
        problems.append(f'the unmapped week answers {answers} over leftovers 5, 6, 7: the first leg\'s week is not the stack\'s leftover word')
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'e8f3 with the shave': 0, 'e8f3 with status 1': 0, 'e8f3 that asked the coin': 0, 'e8f3 with 3 more chances': 0, 'd904 true': 0, 'd904 unmapped first leg': 0}
    for kind, state, values in cases:
        hist['cases'][kind] += 1
        ret, x = run_model(kind, state, values)
        if kind == 'e8f3':
            names = [e[0] for e in x.events]
            c = state['ds'][0xD4FB + 5][0]
            hist['e8f3 with status 1'] += int(state['calendar'][174 * c + 3 * state['week'] - 177 + 2] >> 4 == 1)
            hist['e8f3 that asked the coin'] += int('coin' in names)
            hist['e8f3 with 3 more chances'] += int(any(e[0] == 'random' for e in x.events[2 + 0:]) and names.count('random') > 32 + 0 and 'coin' in names or False)
            hist['e8f3 with the shave'] += int(x.shaved)
        elif kind == 'd904':
            hist['d904 true'] += int(ret == 1)
            hist['d904 unmapped first leg'] += int(state['week'] not in MODEL.MAPPED and state['calendar'][174 * state['club'] + 3 * state['week'] - 177] not in (3, 4, 6, 7))
    return {'schema': 'match/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T459 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T459 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS) + len(D904_CLAIMS) + 1} named claims')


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
